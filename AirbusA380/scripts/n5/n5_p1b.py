"""N5 P1 slice (from p0.py): the N5 one-piece body (BODY/parts/Fuselage-.npz, aircraft frame, 1:250) rotated +45, centred.
    n5_p1.py ROOT OUT BODY LAYER [TOWER_X TOWER_Y]
N5 phase 0 (facts only, no design change): the kit-11 airframe scaled uniformly, re-plated for the P2S and sliced
with the kit-11 project/object settings (same assemble_plates preset, same per-object settings).

    p0.py ROOT OUT SCALE PLATE LAYER [TOWER_X TOWER_Y]
    PLATE: body | surfaces | engines | stand          LAYER: 0.12 | 0.16 (layer_height override only)

body: the one-piece P1 (Fuselage, 4 AMS parts) rotated +45 deg about Z (nose to the front-left corner) and centred on
the 256 x 256 bed; tree supports, outer brim and the prime tower as in kit-11 (tower moved to the free rear-left corner).
Other plates: their kit-11 objects scaled and packed in rows (EDGE 12, GAP 7 as c3_kit), no rotation.
Writes OUT/<plate>-<scale>-<layer>/{*.stl, plates.json, objects.json, placed.3mf, sliced.3mf, p0.json}.
"""
import json, re, sys, zipfile
from pathlib import Path

import numpy as np

ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
BODY, PLATE, LH = Path(sys.argv[3]).resolve(), "body", sys.argv[4]
SCALE = 1.45460      # body stored at kit-11 scale (2^-16 grid), scaled at slice time as p0
TOWER = (float(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else (16., 194.)
sys.path.insert(0, str(ROOT/"n4/src/scripts"))
import sys as _s; from pathlib import Path as _P; _s.path.append(str(_P(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from airframe_plates import assemble_plates, run          # noqa: E402  same preset as kit-11 (0.12 HQ P2S, arachne, 3 walls, 15 %)
from c2_issue import plate_costs                           # noqa: E402
from c3_slice import MAIN, SET, SI, groups, putzip, tx, xml   # noqa: E402
from coupon_slice import BS                                # noqa: E402

KIT = ROOT/"kit-11"
BED, EDGE, GAP = 256., 12., 7.
PLATES = {"body": 1, "surfaces": 2, "engines": 3, "stand": 7}


def read_stl(p):
    raw = Path(p).read_bytes(); n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    assert len(raw) == 84+50*n, p
    return raw, np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84).copy()


def write_scaled(src, dst, rot_deg=0.):
    z = np.load(BODY/"parts"/(Path(src).stem+".npz")); tri = z["v"][z["f"]].astype(np.float32)
    nn = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]); nn /= np.maximum(np.linalg.norm(nn, axis=1)[:, None], 1e-30)
    rec = np.zeros(len(tri), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); rec["v"] = tri; rec["n"] = nn
    raw = b"N5 body".ljust(80, b" ")+np.uint32(len(tri)).tobytes()
    v = rec["v"].astype(np.float64)*SCALE
    if rot_deg:
        c, s = np.cos(np.deg2rad(rot_deg)), np.sin(np.deg2rad(rot_deg)); Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
        v = v@Rz.T; rec["n"] = (rec["n"].astype(np.float64)@Rz.T).astype(np.float32)
    rec["v"] = v.astype(np.float32)
    Path(dst).write_bytes(raw[:84]+rec.tobytes())
    w = rec["v"].reshape(-1, 3).astype(float)
    return w.min(0), w.max(0)


# socket centre (aircraft frame, 1:250), half sizes and Z band: socket CAD 1.80 x 2.40 + 0.10 per side, from 1.0 below the
# land (mouth) to 0.40 above the roof; the roof bridges then print unsupported (C02)
BLOCKERS = {"BR": ((147.90, 10.528), (1.0, 1.3), (8.256-1.0, 11.856+.40)),
            "BL": ((147.90, -10.528), (1.0, 1.3), (8.256-1.0, 11.856+.40)),
            "N": ((20.356, 0.), (1.0, 1.3), (15.90-1.0, 19.526+.40))}


def write_blocker(dst, c, h, zb):
    """axis box in the aircraft frame, rotated +45 like the body parts; binary STL"""
    import itertools
    V = np.array([(c[0]+sx*h[0], c[1]+sy*h[1], z) for sx, sy, z in itertools.product((-1, 1), (-1, 1), zb)])
    F = [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)]
    c_, s_ = np.cos(np.pi/4), np.sin(np.pi/4); V = V@np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1.]]).T
    tri = V[np.array(F)].astype(np.float32); nn = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None]
    rec = np.zeros(len(tri), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); rec["v"] = tri; rec["n"] = nn
    Path(dst).write_bytes(b"N5 C02 support blocker".ljust(80, b" ")+np.uint32(len(tri)).tobytes()+rec.tobytes())
    return Path(dst)


def gcode_extents(raw):
    """Extrusion extents of the printed layers (start/end G-code excluded), per feature class."""
    body = raw.split(b"; CHANGE_LAYER", 1)[-1].split(b"; MACHINE_END_GCODE_START", 1)[0].decode(errors="replace")
    x = y = None; feat = "?"; ext = {}; arcs = 0
    for line in body.splitlines():
        if line.startswith("; FEATURE:"):
            feat = line.split(":", 1)[1].strip(); continue
        code = line.split(";", 1)[0].strip()
        if not code or code[:3] not in ("G0 ", "G1 ", "G2 ", "G3 "):
            continue
        d = dict((t[0], float(t[1:])) for t in code.split()[1:] if t[0] in "XYZEFIJR" and len(t) > 1 and re.fullmatch(r"-?[\d.]+", t[1:]))
        nx, ny = d.get("X", x), d.get("Y", y)
        if d.get("E", 0.) > 0 and nx is not None and ny is not None:
            arcs += code[:2] in ("G2", "G3")
            cls = ("tower" if "Prime tower" in feat else "support" if "upport" in feat else "brim" if feat in ("Brim", "Skirt") else "custom" if feat == "Custom" else "model")
            pts = [(nx, ny)] + ([(x, y)] if x is not None else [])
            if code[:2] in ("G2", "G3") and x is not None and "I" in d and "J" in d:   # arc bulge: cardinal points inside the sweep
                cx, cy = x+d["I"], y+d["J"]; rr = np.hypot(d["I"], d["J"])
                a0, a1 = np.arctan2(y-cy, x-cx), np.arctan2(ny-cy, nx-cx)
                sweep = (a1-a0) % (2*np.pi) if code[:2] == "G3" else (a0-a1) % (2*np.pi)
                for k in range(4):
                    ak = k*np.pi/2
                    off = (ak-a0) % (2*np.pi) if code[:2] == "G3" else (a0-ak) % (2*np.pi)
                    if off <= sweep:
                        pts.append((cx+rr*np.cos(ak), cy+rr*np.sin(ak)))
            e = ext.setdefault(cls, [np.inf, np.inf, -np.inf, -np.inf])
            for px, py in pts:
                e[0], e[1], e[2], e[3] = min(e[0], px), min(e[1], py), max(e[2], px), max(e[3], py)
        x, y = nx, ny
    allx = [np.inf, np.inf, -np.inf, -np.inf]
    for e in ext.values():
        allx = [min(allx[0], e[0]), min(allx[1], e[1]), max(allx[2], e[2]), max(allx[3], e[3])]
    margin = min(allx[0], allx[1], BED-allx[2], BED-allx[3])
    return dict(per_class={k: [round(q, 3) for q in v] for k, v in ext.items()}, all=[round(q, 3) for q in allx],
                min_margin_mm=round(margin, 3), arc_moves_with_E=arcs)


def block_parts(path):
    """set subtype support_blocker on the Blocker-*.stl parts (model_settings.config), in place"""
    from xml.etree import ElementTree as ET
    tmp = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        found = set()
        for e in zin.infolist():
            data = zin.read(e)
            if e.filename == "Metadata/model_settings.config":
                root = ET.fromstring(data)
                for part in root.findall(".//part"):
                    src = part.find("metadata[@key='source_file']")
                    if src is not None and src.get("value", "").startswith("Blocker-"):
                        part.set("subtype", "support_blocker"); found.add(src.get("value"))
                data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
            zout.writestr(e, data)
    assert found == {"Blocker-BR.stl", "Blocker-BL.stl", "Blocker-N.stl"}, found
    tmp.replace(path)
    return found


def main():
    kit = json.loads((KIT/"kit.json").read_text())["projects"]["AirbusA380-P2S"]
    settings = {v["name"]: v["settings"] for v in json.loads((KIT/"AirbusA380-P2S/objects.json").read_text()).values()}
    objs = [o for o in kit["objects"] if o["plate"] == PLATES[PLATE]]
    dst = OUT/f"{PLATE}-n5-{LH}"; dst.mkdir(parents=True, exist_ok=False)
    for o in objs:
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf); o["out"] = []
        for f, slot in o["files"]:
            g = dst/Path(f).name
            a, b = write_scaled(f, g, 45. if PLATE == "body" else 0.)
            lo, hi = np.minimum(lo, a), np.maximum(hi, b); o["out"].append((g, slot))
        o["lo"], o["hi"] = lo, hi
    if PLATE == "body":            # C02: support blockers inside the BR/BL/N sockets only (parts of the Fuselage object, slot 1)
        (o,) = objs
        o["out"] += [(write_blocker(dst/f"Blocker-{k}.stl", *b), 1) for k, b in BLOCKERS.items()]
        o["move"] = np.array([BED/2-(o["lo"][0]+o["hi"][0])/2, BED/2-(o["lo"][1]+o["hi"][1])/2, -o["lo"][2]])
    else:                                     # rows by footprint depth, as c3_kit packs the gear plates
        x, y, row = EDGE, EDGE, 0.
        for o in sorted(objs, key=lambda o: -(o["hi"][1]-o["lo"][1])):
            w, d = (o["hi"]-o["lo"])[:2]
            if x+w > BED-EDGE:
                x, y, row = EDGE, y+row+GAP, 0.
            if y+d > BED-EDGE:
                raise ValueError(("plate full", PLATE, o["name"]))
            o["move"] = np.array([x-o["lo"][0], y-o["lo"][1], -o["lo"][2]]); x, row = x+w+GAP, max(row, d)
    plates, spec = [dict(plate_name=f"N5 p0 {PLATE}", need_arrange=False, objects=[])], {}
    for i, o in enumerate(objs, 1):
        plates[0]["objects"] += [dict(path=str(g), count=1, filaments=[s], assemble_index=[i]) for g, s in o["out"]]
        spec[str(i)] = dict(name=o["name"], extruder=o["out"][0][1], settings=settings[o["name"]])
    (dst/"plates.json").write_text(json.dumps(dict(plates=plates), indent=1)); (dst/"objects.json").write_text(json.dumps(spec, indent=1))
    assemble_plates(dst)
    if PLATE == "body":
        block_parts(dst/"trial.3mf")
    over = {"layer_height": LH}
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        top, _, owners = groups(z)
        for o in objs:
            item = owners[o["name"]][2]; t = tx(item.get("transform"))
            if not np.allclose(t[:3, :3], np.eye(3)):
                raise ValueError(("rotated on assembly", o["name"]))
            t[:3, 3] += o["move"]
            item.set("transform", "1 0 0 0 1 0 0 0 1 "+" ".join(repr(float(v)) for v in t[:3, 3]))
        proc = json.loads(z.read(SET))
        n = max(len(proc.get("wipe_tower_x", [])), 1)
        over.update(wipe_tower_x=[f"{TOWER[0]:g}"]*n, wipe_tower_y=[f"{TOWER[1]:g}"]*n)
        putzip(dst/"placed.3mf", z, {MAIN: xml(top), SET: json.dumps(dict(proc, **over)).encode()})
    run(dst, "sliced", [BS, "--slice", "0", "--export-3mf", dst/"sliced.3mf", dst/"placed.3mf"])
    rows, _ = plate_costs(dst/"sliced.3mf")
    from xml.etree import ElementTree as E
    with zipfile.ZipFile(dst/"sliced.3mf") as z:
        info = [{m.get("key"): m.get("value") for m in p.findall("metadata")} for p in E.fromstring(z.read(SI)).findall("plate")]
        raw = z.read("Metadata/plate_1.gcode"); pj = json.loads(z.read("Metadata/plate_1.json"))
        cfg = json.loads(z.read(SET))
    ex = gcode_extents(raw)
    r = rows[0]
    res = dict(plate=PLATE, scale=SCALE, layer=LH, time=r["time"], seconds=r["seconds"], grams=r["grams"], transitions=r["transitions"],
               spool_grams=r["spool_grams"], flush_grams=round(r.get("flush_grams", 0.), 2), outside=info[0].get("outside"),
               layer_height=cfg.get("layer_height"), tower=[cfg.get("wipe_tower_x"), cfg.get("wipe_tower_y")],
               bbox_all=pj.get("bbox_all"), bbox_objects=[(b["name"], [round(q, 2) for q in b["bbox"]]) for b in pj.get("bbox_objects", [])],
               part_size_mm={o["name"]: (o["hi"]-o["lo"]).round(2).tolist() for o in objs}, gcode=ex)
    (dst/"p0.json").write_text(json.dumps(res, indent=1))
    print(f"P0 {PLATE} s {SCALE:.5f} layer {LH}: {r['time']} ({r['seconds']} s), {r['grams']} g, colour changes {r['transitions']}, "
          f"outside {info[0].get('outside')}; extrusion extents {ex['all']}, min margin to bed edge {ex['min_margin_mm']:.2f} mm; per class {ex['per_class']}", flush=True)


if __name__ == "__main__":
    main()
