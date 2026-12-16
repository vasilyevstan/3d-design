#!/usr/bin/env python3
"""Build locally with the installed macOS Bambu Studio. Never sends a print job.

  python3 Antares/scripts/slice.py coupon
  python3 Antares/scripts/slice.py vehicle
  python3 Antares/scripts/inspect_slice.py vehicle [--review]

Inputs: stl/coupon/coupon.stl (or all stl/coupon/*.stl as one single-colour group), and
stl/<group>--<green|black|silver|red>[--<volume>].stl, in assembled mm.
All groups (including captive doors, lids and wheels) form ONE print-in-place
multipart object. Every volume gets exactly the same translation. The coupon
has its own soles and breakaway geometry; automatic supports would contaminate
the gap test. The vehicle uses bed-only manual enforcers under the floor, valances,
rockers and outboard mirrors, not in cabins or pivots. It stays a .review.3mf
pending a successful physical owner coupon and support/bridge review. Wait for the entire
export before slicing: filenames alone cannot identify omitted groups.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
APP = Path("/Applications/BambuStudio.app/Contents")
MACHINE = "Bambu Lab P2S 0.4 nozzle"
PROCESS = "0.12mm High Quality @BBL P2S"
# ruling-c5-d12: 0.08 layers over the upper wheel windows' outer-arc ceilings (hub z 9.45 + 4.05 .. + 7.05, the lip), 0.12
# elsewhere, as a height-range modifier on every vehicle object; the wheel coupon (wheel_slice_probe) slices through the
# same patch(), so the coupon and the car 3MF carry one definition. (min_z, max_z, layer_height), bed z, mm.
LAYER_BANDS = ((13.50, 16.50, 0.08),)
FILAMENT = "Bambu PLA Basic @BBL P2S"
PALETTE = {"green": "#11251C", "black": "#171717", "silver": "#B9BEC2", "red": "#561721"}
# Studio clips each overlapping volume by the volumes listed after it (measured: later wins),
# so the body goes first and every accent prints over it; silver plates win over the black tail band.
PRIORITY = ("green", "black", "red", "silver")
FACET = struct.Struct("<12fH")
IDENT = r"[A-Za-z0-9][A-Za-z0-9_.-]*?"
VOLUME = re.compile(rf"({IDENT})--(green|black|silver|red)(?:--({IDENT}))?\.stl", re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def palette(target):
    return PALETTE if target == "vehicle" else {"green": PALETTE["green"]}


def support(target, group=None):
    auto = target == "vehicle" and group and group.get("diagnostic_auto")
    return {"enable_support": "1", "support_type": "normal(auto)" if auto else "normal(manual)", "support_on_build_plate_only": "1"}


def evidence(path, suffix=".slice.json"):
    """Slice evidence lives in data/, next to the other numeric records."""
    return path.parent / "data" / path.with_suffix(suffix).name


def output(root, target):
    return root / ("Antares-P2S.3mf" if target == "vehicle" else "Antares-coupon-P2S.3mf")


def inputs(root, target):
    if target == "coupon":
        single = root / "stl" / "coupon" / "coupon.stl"
        paths = [single] if single.is_file() else sorted(single.parent.glob("*.[sS][tT][lL]"))
        require(paths, f"Missing coupon inputs: {single} or stl/coupon/*.stl")
        return [("coupon", "green", p) for p in paths]
    paths = sorted((root / "stl").glob("*.[sS][tT][lL]"))
    require(paths, f"Missing vehicle inputs: {root / 'stl'}/<group>--<colour>.stl")
    found = []
    for p in paths:
        m = VOLUME.fullmatch(p.name)
        require(m, f"Unexpected vehicle STL filename: {p.name}")
        found.append((m[1], m[2].lower(), p))
    missing = PALETTE.keys() - {c for _, c, _ in found}
    require(not missing, f"Incomplete vehicle colours: missing {', '.join(sorted(missing))}")
    return sorted(found, key=lambda f: (PRIORITY.index(f[1]), f[2].name))


def facets(path):
    """Stream binary or ASCII STL. Return normal, three vertices and attribute."""
    with path.open("rb") as f:
        header = f.read(84)
        if len(header) == 84 and path.stat().st_size == 84 + 50 * struct.unpack_from("<I", header, 80)[0]:
            for block in iter(lambda: f.read(50 * 4096), b""):
                yield from FACET.iter_unpack(block)
            return
        f.seek(0)
        require(f.readline().lstrip().lower().startswith(b"solid"), f"Invalid or truncated STL: {path.name}")
        points = []
        for line in f:
            row = line.lower().split()
            if row[:1] == [b"vertex"]:
                require(len(row) == 4, f"Invalid ASCII STL vertex: {path.name}")
                points.extend(map(float, row[1:]))
            elif row[:1] == [b"endfacet"]:
                require(len(points) == 9, f"Invalid ASCII STL facet: {path.name}")
                yield (0, 0, 0, *points, 0)
                points.clear()
        require(not points, f"Truncated ASCII STL: {path.name}")


def collapsed(f):
    return f[3:6] == f[6:9] or f[6:9] == f[9:12] or f[9:12] == f[3:6]


VERTS = struct.Struct("<9f")


def placed(f, offset):
    """Facet f translated by offset as the archive stores it (float32): near-coincident vertices can merge there."""
    return (*f[:3], *VERTS.unpack(VERTS.pack(*(v+offset[i % 3] for i, v in enumerate(f[3:12])))), f[-1])


def bounds(path):
    lo, hi, count, duplicates = [math.inf] * 3, [-math.inf] * 3, 0, 0
    for f in facets(path):
        require(all(map(math.isfinite, f[3:12])), f"Nonfinite STL vertex in {path.name}")
        for i in range(3):
            lo[i] = min(lo[i], f[3+i], f[6+i], f[9+i])
            hi[i] = max(hi[i], f[3+i], f[6+i], f[9+i])
        count += 1
        duplicates += collapsed(f)
    require(count and all(a < b for a, b in zip(lo, hi)), f"Empty or flat STL: {path.name}")
    return lo + hi, count, duplicates


def union(boxes):
    return [min(b[i] for b in boxes) if i < 3 else max(b[i] for b in boxes) for i in range(6)]


def translated(box, offset):
    return [v + offset[i % 3] for i, v in enumerate(box)]


def protected_regions(poses):
    # Bay floors: center 8.325, engine 9.14, boot 10.565 mm at their tops.
    # Bulkheads x=-21.5 and +40.1. Count even ambiguous near-wall paths.
    regions = {"bonnet_bay": [-72.5, -24.5, 9.2, -21.5, 24.5, 40],
               "cabin": [-21.5, -25, 8.4, 40.1, 25, 46],
               "boot_bay": [40.1, -24.5, 10.6, 72.5, 24.5, 40]}
    for name, (point, _, _) in poses.items():
        x, y, z = point
        if name.endswith("_wheel"):
            regions[name] = [x-4.6, y-3.5, z-4.6, x+4.6, y+3.5, z+4.6]
        elif name.endswith("_door"):
            regions[name] = [x-3.1, y-3.1, z-5, x+3.1, y+3.1, z+5]
        elif name in ("boot", "bonnet"):
            for cy in (-12, 12):
                regions[f"{name}_shaft_{cy:+d}"] = [x-2.85, cy-4.3, z-2.8, x+2.85, cy+4.3, z+2.8]
    return regions


def exterior_enforcers():
    boxes = {"engine_floor": [-75, -13.6, 0, -26, 13.6, 8.4],
             "cabin_floor": [-30, -17.0, 0, 30, 17.0, 7.8],
             "boot_floor": [43, -13.6, 0, 75, 13.6, 9.4],
             "nose_valance": [-75, -27, 0, -55.6, 27, 8.4],
             # the rear cover's underside lifts to about 10.5 mm at the corners, so supports must reach it
             "tail_valance": [55.5, -27, 0, 75, 27, 10.8]}
    for sign, side in ((-1, "left"), (1, "right")):
        y = sorted([sign*17.8, sign*27.5])
        boxes[f"{side}_rocker"] = [-31.5, y[0], 0, 31.7, y[1], 7.85]
        y = sorted([sign*29.45, sign*31.15])
        boxes[f"{side}_mirror_tip"] = [-22, y[0], 26.4, -19, y[1], 29.5]
    return {f"_enforce_{k}.stl": b for k, b in boxes.items()}


def layout(root, target):
    colours = list(palette(target))
    parts = []
    for group, colour, path in inputs(root, target):
        box, faces, _ = bounds(path)
        parts.append(dict(source_group=group, file=str(path.relative_to(root)), slot=colours.index(colour)+1,
                          bounds=box, faces=faces, sha256=digest(path)))
    whole = union([p["bounds"] for p in parts])
    extra = {}
    if target == "vehicle":
        require(max(abs(whole[0]+75), abs(whole[3]-75), abs(whole[2])) <= 0.10,
                f"Expected assembled x=-75..75, bed z=0 mm; found {whole}")
        manifest = root / "data" / "geometry.json"
        if manifest.is_file():
            spec = json.loads(manifest.read_text())
            expected = {k for k, count in spec["mesh_counts"].items() if count}
            actual = {p["source_group"] for p in parts}
            require(actual == expected, f"geometry.json group mismatch: missing {expected-actual}, extra {actual-expected}")
            declared = [v[i] for i in (0, 1) for v in spec["bounds_mm"]]
            require(len(declared) == 6 and all(abs(a-b) < .02 for a, b in zip(whole, declared)),
                    "STL bounds differ from geometry.json; wait for a complete export")
            if "pivot_and_preview_angles" in spec:
                extra["protected_world_mm"] = protected_regions(spec["pivot_and_preview_angles"])
                extra["support_enforcers"] = exterior_enforcers()
    w, d, h = (whole[i+3] - whole[i] for i in range(3))
    require(w <= 224 and d <= (140 if target == "vehicle" else 212) and h < 256,
            f"Assembly too large for reserved bed area: {whole}")
    shift = [128-(whole[0]+whole[3])/2, (165 if target == "vehicle" else 128)-(whole[1]+whole[4])/2, -whole[2]]
    for p in parts:   # count the facets that collapse once translated, as translate_stl drops them
        duplicates = sum(collapsed(placed(f, shift)) for f in facets(root / p["file"]))
        if duplicates:
            p["repeated_vertex_facets"] = duplicates
    return [dict(group=f"Antares {target}", parts=parts, plate=1, slot=1, offset=shift, **extra)]


def translate_stl(src, dest, part, offset):
    with dest.open("wb") as out:
        out.write(bytes(80) + struct.pack("<I", part["faces"]-part.get("repeated_vertex_facets", 0)))
        for f in facets(src):
            f = placed(f, offset)
            if collapsed(f):
                continue
            normal = f[:3]
            if not any(normal):
                # Some valid STLs omit normals. Studio can misidentify their
                # binary facets as ASCII at particular translated coordinates.
                u = [a-b for a, b in zip(f[6:9], f[3:6])]
                v = [a-b for a, b in zip(f[9:12], f[3:6])]
                cross = [u[(i+1)%3]*v[(i+2)%3]-u[(i+2)%3]*v[(i+1)%3] for i in range(3)]
                length = math.hypot(*cross)
                if length:
                    normal = [c/length for c in cross]
            out.write(FACET.pack(*normal, *f[3:12], f[-1]))


def enforcer_stl(dest, box):
    a, b, c, x, y, z = box
    corners = [(a,b,c), (x,b,c), (x,y,c), (a,y,c), (a,b,z), (x,b,z), (x,y,z), (a,y,z)]
    with dest.open("wb") as out:
        out.write(bytes(80) + struct.pack("<I", 12))
        for quad, normal in [((0,3,2,1),(0,0,-1)), ((4,5,6,7),(0,0,1)), ((0,1,5,4),(0,-1,0)),
                             ((1,2,6,5),(1,0,0)), ((2,3,7,6),(0,1,0)), ((3,0,4,7),(-1,0,0))]:
            i,j,k,l = quad
            for f in ((i,j,k),(i,k,l)):
                out.write(FACET.pack(*normal, *(v for n in f for v in corners[n]), 0))


def preset(kind, name):
    path = APP / "Resources/profiles/BBL" / kind / (name + ".json")
    d = json.loads(path.read_text())
    base = preset(kind, d.pop("inherits")) if "inherits" in d else {}
    for included in d.pop("include", []):
        base.update({k: v for k, v in preset(kind, included).items()
                     if k not in {"type", "instantiation", "name", "from", "setting_id", "description"}})
    return {**base, **d}


def prepare(work, root, target, groups):
    n = max(g["plate"] for g in groups)
    plates = [dict(plate_name=f"Antares {target} {i+1}", need_arrange=False, objects=[]) for i in range(n)]
    for idx, g in enumerate(groups, 1):
        for p in g["parts"]:
            dest = work / Path(p["file"]).name
            translate_stl(root / p["file"], dest, p, g["offset"])
            plates[g["plate"]-1]["objects"].append(
                dict(path=str(dest), count=1, filaments=[p["slot"]], assemble_index=[idx]))
        for name, box in g.get("support_enforcers", {}).items():
            dest = work / name
            enforcer_stl(dest, translated(box, g["offset"]))
            plates[g["plate"]-1]["objects"].append(dict(path=str(dest), count=1, filaments=[1],
                                                        assemble_index=[idx], subtype="support_enforcer"))
    save_json(work / "plates.json", {"plates": plates})
    save_json(work / "machine.json", dict(preset("machine", MACHINE), printer_settings_id=MACHINE))
    save_json(work / "process.json", dict(preset("process", PROCESS), print_settings_id=PROCESS,
              curr_bed_type="Textured PEI Plate", enable_prime_tower=str(int(target == "vehicle")),
              prime_tower_width="40", wipe_tower_x=["105"]*n, wipe_tower_y=["28"]*n, enable_arc_fitting="0", **support(target, groups[0])))
    fil = preset("filament", FILAMENT)
    files = []
    for i, colour in enumerate(palette(target).values(), 1):
        files.append(f"f{i}.json")
        save_json(work / files[-1], dict(fil, filament_colour=[colour], default_filament_colour=[colour],
                                          filament_settings_id=[FILAMENT]))
    return ";".join(files)


def studio(work, label, args):
    log = work / f"{label}.log"
    cmd = ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny network*)",
           str(APP / "MacOS/BambuStudio"), "--datadir", str(work / "local-settings"),
           "--arrange", "0", "--orient", "0", *args]
    print(f"{label} (offline Bambu Studio)...", flush=True)
    with log.open("wb") as f:
        result = subprocess.run(cmd, cwd=work, stdout=f, stderr=subprocess.STDOUT,
                                env={**os.environ, "TMPDIR": str(work)})
    if result.returncode:
        details = work / "result.json"
        reason = json.loads(details.read_text()).get("error_string") if details.is_file() else ""
        raise ValueError(f"{label} failed ({result.returncode}): {reason}\n{log.read_text(errors='replace')[-3500:]}")


def layer_ranges(ids, bands=None):
    """Metadata/layer_config_ranges.xml: every (object id, z offset) gets the same LAYER_BANDS, moved from assembled z
    to the bed by the group's z offset (Bambu's shared reader: <objects><object id><range min_z max_z><option opt_key>).
    The id is the object's 1-based place in the model, not its 3MF resource id: a resource id is silently dropped."""
    bands = LAYER_BANDS if bands is None else bands
    rows = ['<?xml version="1.0" encoding="utf-8"?>', "<objects>"]
    for i, dz in ids:
        rows.append(f' <object id="{i}">')
        for lo, hi, h in bands:
            rows += [f'  <range min_z="{lo + dz:.4f}" max_z="{hi + dz:.4f}">', f'   <option opt_key="layer_height">{h:.2f}</option>', "  </range>"]
        rows.append(" </object>")
    return "\n".join(rows + ["</objects>", ""]).encode()


def patch(work, groups, target, bands=None):
    # CLI assembly stores extruders on volumes only. Re-open with real object
    # settings; do not reapply command-line profiles during the final slice.
    # The vehicle also gets LAYER_BANDS (bands: a control's override) as height-range modifiers.
    with zipfile.ZipFile(work / "assembled.3mf") as src, zipfile.ZipFile(work / "project.3mf", "w") as dst:
        cfg = ET.fromstring(src.read("Metadata/model_settings.config"))
        found, oids = set(), []
        for obj in cfg.findall("object"):
            name = obj.find("metadata[@key='name']")
            idx = int(name.get("value").removeprefix("assemble_"))
            require(1 <= idx <= len(groups) and idx not in found, f"Unexpected assembled object: {idx}")
            found.add(idx); oids.append((obj.get("id"), float(groups[idx-1]["offset"][2])))
            g = groups[idx-1]
            name.set("value", g["group"])
            for key, value in {"extruder": str(g["slot"]), **support(target, g)}.items():
                meta = obj.find(f"metadata[@key='{key}']")
                if meta is None:
                    meta = ET.SubElement(obj, "metadata", key=key)
                meta.set("value", value)
        require(len(found) == len(groups), "CLI dropped a group during assembly")
        order = re.findall(rb'<object id="(\d+)"[^>]*type="model"', src.read("3D/3dmodel.model"))
        require([i.encode() for i, _ in oids] == order, f"model_settings objects {[i for i, _ in oids]} not in model order {order}")
        oids = [(n, dz) for n, (_, dz) in enumerate(oids, 1)]
        ranges = target == "vehicle" and (LAYER_BANDS if bands is None else bands)
        for item in src.infolist():
            if re.fullmatch(r"Metadata/plate_\d+\.gcode(?:\.md5)?", item.filename) or (ranges and item.filename == "Metadata/layer_config_ranges.xml"):
                continue
            data = (ET.tostring(cfg, encoding="utf-8", xml_declaration=True)
                    if item.filename == "Metadata/model_settings.config" else src.read(item))
            dst.writestr(item, data)
        if ranges:
            dst.writestr("Metadata/layer_config_ranges.xml", layer_ranges(oids, ranges))


def build(args):
    from inspect_slice import inspect
    root, target = args.root.resolve(), args.target
    groups = layout(root, target)
    final = output(root, target)
    review = final.with_suffix(".review.3mf")
    if args.diagnose_auto:
        require(target == "vehicle" and not args.approve_exterior, "Automatic baseline is diagnostic only.")
        groups[0].pop("support_enforcers", None)
        groups[0]["diagnostic_auto"] = True
    with tempfile.TemporaryDirectory(prefix=".p2s-", dir=root) as folder:
        work = Path(folder)
        if args.approve_exterior:
            require(target != "vehicle" or args.owner_coupon_passed,
                    "Vehicle remains provisional until the owner's printed coupon passes.")
            require(review.is_file() and digest(review) == args.approve_exterior,
                    "No matching review candidate; check the path and its full SHA-256.")
            previous = json.loads(evidence(review).read_text())
            require(previous["groups"] == groups and previous["archive_sha256"] == args.approve_exterior
                    and previous["support_review"] == "required", "Review evidence or inputs changed; re-slice.")
            candidate = review
        else:
            filaments = prepare(work, root, target, groups)
            studio(work, "Assemble", ["--load-settings", "machine.json;process.json", "--load-filaments", filaments,
                   "--load-assemble-list", "plates.json", "--export-3mf", str(work / "assembled.3mf")])
            patch(work, groups, target)
            candidate = work / "sliced.3mf"
            studio(work, "Reload and slice", ["--slice", "0", "--export-3mf", str(candidate), str(work / "project.3mf")])
        report = inspect(candidate, target, groups)
        if args.approve_exterior and target == "vehicle":
            require(not report["geometry_release_blockers"], "; ".join(report["geometry_release_blockers"]))
        require({(p["source_group"], p["file"], p["sha256"]) for g in groups for p in g["parts"]} ==
                {(g, str(p.relative_to(root)), digest(p)) for g, _, p in inputs(root, target)},
                "Input STLs changed while slicing; not replacing the output.")
        if args.diagnose_auto:
            dest = evidence(final, ".support-baseline.json")
            report["support_review"] = "Automatic diagnostic only; not a release or print archive."
            save_json(work / "baseline.json", report)
            (work / "baseline.json").replace(dest)
            print(dest)
            return 0
        pending = (target == "vehicle" or any(p["support_moves"] for p in report["plates"])) and not args.approve_exterior
        report["support_review"] = ("required" if pending else
                                    "exterior access confirmed by operator" if args.approve_exterior else "no support extrusions")
        dest = review if pending else final
        save_json(work / "evidence.json", report)
        candidate.replace(dest)
        (work / "evidence.json").replace(evidence(dest))
        if not pending:
            review.unlink(missing_ok=True)
            evidence(review).unlink(missing_ok=True)
        print(f"{dest}\n{evidence(dest)}")
        if pending:
            if report["geometry_release_blockers"]:
                print("DO NOT PRINT: " + "; ".join(report["geometry_release_blockers"]), file=sys.stderr)
                return 2
            print("PROVISIONAL: inspect exterior extraction, unsupported islands, all bearings and cabin/lid bridges. "
                  "Review numeric support_audit in the adjacent JSON. Do not print or promote on slice evidence alone. "
                  "After the owner's physical coupon passes and printability/extraction are reviewed, use "
                  f"--owner-coupon-passed --approve-exterior {report['archive_sha256']}. Any previous final was not replaced.",
                  file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("target", choices=("coupon", "vehicle"))
    cli.add_argument("--root", type=Path, default=ROOT, help="directory with the input STLs; also receives outputs")
    cli.add_argument("--approve-exterior", metavar="REVIEWED_SHA256",
                     help="promote this exact local candidate only after confirming all support is accessible from outside")
    cli.add_argument("--owner-coupon-passed", action="store_true", help="owner has physically printed and passed the joint coupon")
    cli.add_argument("--diagnose-auto", action="store_true",
                     help="measure native normal(auto) on this same vehicle; write only baseline evidence, never a project")
    try:
        sys.exit(build(cli.parse_args()))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, ET.ParseError) as e:
        sys.exit(f"Slice failed: {e}")
