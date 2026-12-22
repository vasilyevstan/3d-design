"""N5 kit-12: every verified N5 plate in two multi-plate P2S projects, through c3_kit.project() (assemble, place by build
transform only, slice, reopen, re-slice fixpoint; reference plates must make the same print as their verified slice,
the others get the isolated-start / one-body gate).

    n5_kit.py DEST

Plates (6; N5 has no rotors plate: the bogies and wheels are fixed):
  airframe project  P1 body (p1-fb14), P2 flying surfaces (surf/s1, w6 wings), P3 powerplants (p0 engines), P6 stand + nose doors (stand/s7)
  gear project      P4 charcoal bogies + nose wheels (gear/plates4/bogies), P5 alloy legs (gear/plates4/legs)
Each object's move = its verified placed transform - its verified trial transform (the same assemble_plates step),
so it lands where its verified slice put it. Process per project = the verified slices' own process values.
Caps (ruling A): total <= 36 h / 450 g; P1 <= 19 h / 260 g / 300 changes; P3 <= 7 h / 95 g / 190; gear plates <= 3 h /
10 g / 0 changes; stand <= 35 g."""
import sys, json, zipfile, re
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parent)]
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import c3_kit as C
from c2_geometry import read, ref, write
from c3_slice import SET, groups, tx

N5 = Path(__file__).resolve().parents[2]
SRC = {1: N5/"p1-c02/body-n5-0.12", 2: N5/"surf/s1/surfaces-1.45460-0.12", 3: N5/"p0/engines-1.45460-0.12",
       6: N5/"stand/s9", 4: N5/"gear/plates4/bogies", 5: N5/"gear/plates6/legs"}
REFERENCE = (4, 5, 6)       # P1 (C02 blockers) is post-gated on the shipped kit bytes (conductor (a)), not byte-matched
POSTGATED = {1}
ONLY = ("MERIDIAN380-N5-gear-P2S",)
_assemble = C.assemble_plates


def _assemble_blocked(dst):
    """kit assemble + support_blocker subtype on the three C02 socket blockers (P1-Blocker-*.stl)"""
    _assemble(dst)
    from xml.etree import ElementTree as ET
    for f in ("trial.3mf",):
        path = dst/f; tmp = path.with_suffix(".tmp"); found = set()
        if not path.exists():
            continue
        with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for e in zin.infolist():
                data = zin.read(e)
                if e.filename == "Metadata/model_settings.config":
                    root = ET.fromstring(data)
                    for part in root.findall(".//part"):
                        src = part.find("metadata[@key='source_file']")
                        if src is not None and "Blocker-" in src.get("value", ""):
                            part.set("subtype", "support_blocker"); found.add(src.get("value"))
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                zout.writestr(e, data)
        tmp.replace(path)
        if 1 in [int(q) for q in re.findall(r"P(\d) ", str(read(dst/"plates.json")))]:
            assert found == {"P1-Blocker-BR.stl", "P1-Blocker-BL.stl", "P1-Blocker-N.stl"}, found
        print("blockers", sorted(found), flush=True)


C.assemble_plates = _assemble_blocked
C.TITLES = {1: "body", 2: "flying surfaces", 3: "powerplants", 4: "charcoal bogies and nose wheels", 5: "alloy gear legs",
            6: "stand and nose doors"}


def proc(d, keys):
    with zipfile.ZipFile(d/"sliced.3mf") as z:
        p = json.loads(z.read(SET))
    return {k: p[k] for k in keys}


AIR_KEYS = ("wipe_tower_x", "wipe_tower_y", "layer_height")
GEAR_KEYS = ("independent_support_layer_height", "support_interface_spacing", "support_object_xy_distance", "support_on_build_plate_only",
             "support_remove_small_overhang", "support_style", "support_threshold_angle", "support_top_z_distance", "support_type",
             "layer_height", "wipe_tower_x", "wipe_tower_y")
C.PROJECTS = {"MERIDIAN380-N5-P2S": dict(plates=[1, 2, 3, 6], process=proc(SRC[1], AIR_KEYS)),
              "MERIDIAN380-N5-gear-P2S": dict(plates=[4, 5], process=proc(SRC[5], GEAR_KEYS))}
# Per-plate prime-tower lists (indexed by the plate's position in its project): each plate keeps its verified slice's tower.
for lab, js in (("MERIDIAN380-N5-P2S", (1, 2, 3, 6)), ("MERIDIAN380-N5-gear-P2S", (4, 5))):
    for k in ("wipe_tower_x", "wipe_tower_y"):
        C.PROJECTS[lab]["process"][k] = [proc(SRC[j], (k,))[k][0] for j in js]
print("towers", {l: (p["process"]["wipe_tower_x"], p["process"]["wipe_tower_y"]) for l, p in C.PROJECTS.items()}, flush=True)
for j in (2, 3, 6):
    assert all(proc(SRC[j], AIR_KEYS)[k] == C.PROJECTS["MERIDIAN380-N5-P2S"]["process"][k] for k in ("layer_height",)), j
assert proc(SRC[4], GEAR_KEYS) == proc(SRC[5], GEAR_KEYS)


def world_lo(d):
    """name -> lowest world corner of each object in a verified slice (item @ component transforms on the stored mesh)."""
    import re
    out = {}
    with zipfile.ZipFile(d/"sliced.3mf") as z:
        _, _, objs = groups(z)
        for name, (_, _, _, parts) in objs.items():
            lo = np.full(3, np.inf)
            for p in parts.values():
                assert np.allclose(p["tf"][:3, :3], np.eye(3)), (d, name)
                t = z.read(p["path"]).decode()
                m = re.search(r'<object id="%s"[^>]*>.*?<vertices>(.*?)</vertices>' % p["id"], t, re.S)
                v = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', m.group(1)), float)
                lo = np.minimum(lo, v.min(0)+p["tf"][:3, 3])
            out[name] = lo
    return out


def layout(dst):
    """Each object's move puts its raw part files (kit trial = raw + plate offset, identity components) where its verified slice put it."""
    objs = []
    for j, d in SRC.items():
        wl = world_lo(d)
        for name, (parts, settings) in C.verified(d).items():
            o = dict(name=name, plate=j, parts=parts, settings=settings, mirror=False)
            o["files"], lo, hi = [], np.full(3, np.inf), np.full(3, -np.inf)
            for src, slot in parts:
                f = dst/(f"P{j}-{Path(src).stem}.stl" if Path(src).stem.startswith("Blocker-") else f"P{j}-{name}-{slot}.stl")
                a, b = C.write_part(src, f, False)
                lo, hi = np.minimum(lo, a), np.maximum(hi, b)
                o["files"].append((f, slot))
            o["move"] = tuple((wl[name]-lo).tolist())
            o["bounds"] = (lo, hi)
            o["centre"] = ((lo+hi)/2+o["move"])[:2].tolist()
            l2, h2 = lo+o["move"], hi+o["move"]
            if l2[0] < 0 or l2[1] < 0 or h2[0] > C.BED or h2[1] > C.BED or abs(l2[2]) > 1e-3:
                raise ValueError(("off the bed", name, l2.round(3).tolist(), h2.round(3).tolist()))
            objs.append(o)
    return objs


def main(dst):
    dst.mkdir(parents=True, exist_ok=False)
    objs = layout(dst)
    reference = {j: SRC[j]/"sliced.3mf" for j in REFERENCE}
    results = {}
    for label, spec_ in C.PROJECTS.items():
        if label not in ONLY:
            continue          # k14: the airframe project is reused byte for byte from k13
        mine = [o for o in objs if o["plate"] in spec_["plates"]]
        results[label] = C.project(dst/label, mine, spec_, reference)
    rows = {int(p): r for res in results.values() for p, r in res["rows"].items()}
    T = lambda js: (sum(rows[j]["seconds"] for j in js), round(sum(rows[j]["grams"] for j in js), 2), sum(rows[j]["transitions"] for j in js))
    if set(rows) != {1, 2, 3, 4, 5, 6}:
        for j in sorted(rows):
            print("PLATE P%d %s %s %.2f g %d colour changes" % (j, C.TITLES[j], rows[j]["time"], rows[j]["grams"], rows[j]["transitions"]), flush=True)
        ok = all(r["pass"] for r in results.values())
        write(dst/"kit.json", C._finite(dict(scope="N5 k14 gear project only (P4/P5); airframe = k13.", projects=results, rows=rows, pass_=ok)))
        print("KIT14 gear", "PASS" if ok else "FAIL", {k: ref(v["project"][0]) for k, v in results.items()}, flush=True)
        sys.exit(0 if ok else 1)
    caps = {"total": ((1, 2, 3, 4, 5, 6), 36*3600, 450., None), "P1": ((1,), 19*3600, 260., 300), "P3": ((3,), 7*3600, 95., 190),
            "gear plates": ((4, 5), 3*3600, 10., 0), "stand": ((6,), None, 35., None)}
    cap_ok = {}
    for k, (js, s, g, c) in caps.items():
        t = T(js)
        cap_ok[k] = (s is None or t[0] <= s) and t[1] <= g and (c is None or t[2] <= c)
        print("G13 %-11s %dh%02dm%02ds %.2f g %d colour changes (caps %s / %s g / %s) -> %s" % (k, t[0]//3600, t[0] % 3600//60, t[0] % 60, t[1], t[2],
              "-" if s is None else "%d h" % (s//3600), g, "-" if c is None else c, "PASS" if cap_ok[k] else "FAIL"), flush=True)
    for j in sorted(rows):
        r = rows[j]
        print("PLATE P%d %-32s %s %.2f g %d colour changes" % (j, C.TITLES[j], r["time"], r["grams"], r["transitions"]), flush=True)
    ok = all(r["pass"] for r in results.values()) and all(cap_ok.values())
    write(dst/"kit.json", C._finite(dict(scope="N5 kit-12: two P2S projects; physical print not performed.", projects=results,
                                         caps_ok=cap_ok, rows=rows, pass_=ok)))
    print("KIT12", "PASS" if ok else "FAIL", {k: ref(v["project"][0]) for k, v in results.items()}, flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
