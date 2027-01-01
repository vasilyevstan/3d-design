#!/usr/bin/env python3
"""N15 F7 plate layout: G1 (5 one-piece units, 3 tools: 1 white, 2 charcoal, 3 alloy; slot 4 empty) and PJ-A15 (the SAME
placed STL files, SHA-256 identical, every volume on tool 1, no prime tower).
gear_plate(): the print STLs of run N (run2/stl/print/<unit>__<colour>.stl, print frame: tyres on bed) are translated once
to their plate position and written to OUT/stl/; both plates load those same files.
Stock is charcoal: the stock band Z 0..1.42 holds only tyres + stock, so it adds no tool change.
usage: layout_a380.py RUN OUT [--shift-pj DX] [--shift-g1 DX]   (controls: PJ-A15 from a copy shifted DX in X; A5 G-SOURCE:
  G1 with its first volume, WR__white, from a copy shifted DX in X)"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
import trimesh

UNITS = ("WR", "WL", "BR", "BL", "N")
TOOL = dict(white=1, charcoal=2, alloy=3, stock=2)
GAP = 6.0
ORIGIN = (40.0, 60.0)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def gear_plate(run, out, shift_pj=0.0, shift_g1=0.0):
    src = Path(run) / "stl/print"
    sd = out / "stl"; sd.mkdir(parents=True, exist_ok=True)
    x = ORIGIN[0]
    objs, parts = [], []
    for ix, u in enumerate(UNITS, 1):
        files = {c: src / ("%s__%s.stl" % (u, c)) for c in TOOL if (src / ("%s__%s.stl" % (u, c))).exists()}
        ms = {c: trimesh.load(f, force="mesh") for c, f in files.items()}
        lo = np.min([m.bounds[0] for m in ms.values()], 0); hi = np.max([m.bounds[1] for m in ms.values()], 0)
        T = np.array([x - lo[0], ORIGIN[1] - 0.5 * (lo[1] + hi[1]), 0.0])
        x += (hi[0] - lo[0]) + GAP
        vols = []
        for c, m in ms.items():
            m = m.copy(); m.apply_translation(T)
            f = sd / ("%s__%s.stl" % (u, c)); m.export(f)
            vols.append(dict(colour=c, tool=TOOL[c], stl=str(f), sha256=sha(f), src_sha256=sha(files[c]),
                             translate=T.round(6).tolist(), bbox=np.round(m.bounds, 4).tolist(), vol=round(float(m.volume), 4)))
        objs.append(dict(unit=u, index=ix, vols=vols))
    plates = []
    for name in ("G1", "PJ-A15"):
        ol = []
        for o in objs:
            for v in o["vols"]:
                path = v["stl"]
                if name == "G1" and shift_g1 and o["index"] == 1 and v["colour"] == "white":
                    m = trimesh.load(path, force="mesh"); m.apply_translation((shift_g1, 0, 0))
                    path = str(sd / ("shift_%s" % Path(path).name)); m.export(path)
                if name == "PJ-A15" and shift_pj:
                    m = trimesh.load(path, force="mesh"); m.apply_translation((shift_pj, 0, 0))
                    path = str(sd / ("shift_%s" % Path(path).name)); m.export(path)
                ol.append(dict(path=path, count=1, filaments=[v["tool"] if name == "G1" else 1], assemble_index=[o["index"]]))
        plates.append(dict(plate_name=name, need_arrange=False, objects=ol))
    for pl in plates:
        d = out / pl["plate_name"]; d.mkdir(parents=True, exist_ok=True)
        (d / "plates.json").write_text(json.dumps(dict(plates=[pl]), indent=1))
    (out / "layout.json").write_text(json.dumps(dict(run=str(run), units=objs, shift_pj=shift_pj, shift_g1=shift_g1), indent=1))
    return objs


PB_PLACE = {"K1": (0.0, 0.0), "F1": (0.0, 0.0), "K0": (55.0, -92.5), "K2": (-92.5, 55.0)}   # bed XY translation; K1 / F1 exact P1F


def proof_plate(coupon, src, dst, segs=("K1", "K0", "K2", "F1"), name="PB-N15: print before P1F", seg_meta=None):
    """A13.4 PB-N15 plate: one Studio project (src's project_settings with enable_prime_tower 0; src object-1000 settings per
    segment object; every volume extruder 1) holding the proof_coupon() segments. K1 / F1 keep the P1F item transform (exact
    P1F XY and rotation); K0 / K2 are translated by PB_PLACE. Meshes are written from the coupon's float64 local-frame npz.
    seg_meta (A17.2 / A18.4 PB-b): {segment: {key: value}} replaces existing object-level settings of that segment's object
    (each key must already exist in the coupon object_meta; nothing is added)."""
    import re, uuid, zipfile
    coupon, src, dst = Path(coupon), Path(src), Path(dst)
    C = json.loads((coupon / "coupon.json").read_text())
    zin = zipfile.ZipFile(src)
    TOP = zin.read("3D/3dmodel.model").decode(); OBJ0 = zin.read("3D/Objects/object_1.model").decode()
    tr = [float(v) for v in re.search(r'<item objectid="1000"[^>]*transform="([^"]+)"', TOP).group(1).split()]
    hdr = OBJ0[:OBJ0.index("<resources>") + len("<resources>")] + "\n"
    del OBJ0
    PS = json.loads(zin.read("Metadata/project_settings.config")); PS["enable_prime_tower"] = "0"
    objs, tops, items, cfg, insts = [], [], [], [], []
    nid = 1; place = {}
    for i, s in enumerate(segs):
        sg = C["segments"][s]; oid = 1000 + i; comps, cparts = [], []
        for p in sg["parts"]:
            q = np.load(coupon / p["npz"]); V, F = q["V"], q["F"]
            typ = "model" if p["subtype"] == "normal_part" else "other"
            vs = "".join('     <vertex x="%.6f" y="%.6f" z="%.6f"/>\n' % tuple(v) for v in V)
            fs = "".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(f) for f in F)
            objs.append('  <object id="%d" p:UUID="%s" type="%s">\n   <mesh>\n    <vertices>\n%s    </vertices>\n    <triangles>\n%s    </triangles>\n   </mesh>\n  </object>\n'
                        % (nid, uuid.uuid4(), typ, vs, fs))
            comps.append('    <component p:path="/3D/Objects/object_1.model" objectid="%d" p:UUID="%s" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n' % (nid, uuid.uuid4()))
            md = "".join('      <metadata key="%s" value="%s"/>\n' % (k, v) for k, v in p["meta"])
            cparts.append('    <part id="%d" subtype="%s">\n      <metadata key="name" value="%s:%s"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                          '      <metadata key="source_file" value="%s.stl"/>\n      <metadata key="source_object_id" value="0"/>\n      <metadata key="source_volume_id" value="0"/>\n%s'
                          '      <mesh_stat face_count="%d" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n'
                          % (nid, p["subtype"], s, p["name"], p["name"], md, len(F)))
            nid += 1
        dx, dy = PB_PLACE[s]; t = list(tr); t[9] += dx; t[10] += dy; place[s] = dict(dx=dx, dy=dy, transform=t)
        tops.append(' <object id="%d" p:UUID="%s" type="model">\n   <components>\n%s   </components>\n  </object>\n' % (oid, uuid.uuid4(), "".join(comps)))
        items.append('  <item objectid="%d" p:UUID="%s" transform="%s" printable="1"/>\n' % (oid, uuid.uuid4(), " ".join("%.6f" % v if k >= 9 else "%g" % v for k, v in enumerate(t))))
        ov = dict((seg_meta or {}).get(s, {})); miss = set(ov) - {k for k, _ in C["object_meta"]}
        assert not miss, ("seg_meta key not in object_meta", s, miss)
        om = "".join('    <metadata key="%s" value="%s"/>\n' % (k, ov.get(k, v)) for k, v in C["object_meta"] if k not in ("name", "extruder"))
        cfg.append('  <object id="%d">\n    <metadata key="name" value="PB-N15-%s"/>\n%s    <metadata key="extruder" value="1"/>\n%s  </object>\n' % (oid, s, om, "".join(cparts)))
        insts.append('    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="%d"/>\n    </model_instance>\n' % (oid, 500 + i))
    OBJ = hdr + "".join(objs) + "</resources>\n <build/>\n</model>\n"
    TOP2 = TOP[:TOP.index(" <resources>")] + " <resources>\n" + "".join(tops) + " </resources>\n <build>\n" + "".join(items) + " </build>\n</model>\n"
    CFG = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "".join(cfg) +
           '  <plate>\n    <metadata key="plater_id" value="1"/>\n    <metadata key="plater_name" value="%s"/>\n    <metadata key="locked" value="false"/>\n'
           '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n    <metadata key="filament_maps" value="1 1 1 1"/>\n%s  </plate>\n  <assemble>\n  </assemble>\n</config>\n'
           % (name, "".join(insts)))
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            d = {"3D/Objects/object_1.model": OBJ, "3D/3dmodel.model": TOP2, "Metadata/model_settings.config": CFG,
                 "Metadata/project_settings.config": json.dumps(PS, indent=4)}.get(it.filename)
            zo.writestr(it.filename, d.encode() if d is not None else zin.read(it.filename))
    info = dict(function="layout_a380.py::proof_plate", coupon=str(coupon), coupon_json_sha256=sha(coupon / "coupon.json"), src=str(src),
                dst=str(dst), dst_sha256=sha(dst), segments=list(segs), place=place, plate_name=name, enable_prime_tower="0", extruder="1 (T0) for every volume",
                seg_meta=seg_meta or {})
    (dst.parent / (dst.stem + "-plate.json")).write_text(json.dumps(info, indent=1))
    return info


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "--proof":                  # layout_a380.py --proof COUPON_DIR SRC.3mf DST.3mf [--segs K1,K0,K2,F1]
        sg = tuple(a[a.index("--segs") + 1].split(",")) if "--segs" in a else ("K1", "K0", "K2", "F1")
        sm = {}                            # --seg-meta K0:enable_support=0,K1:brim_type=outer_and_inner,...
        for tok in (a[a.index("--seg-meta") + 1].split(",") if "--seg-meta" in a else []):
            sgn, kv = tok.split(":", 1); k, v = kv.split("=", 1); sm.setdefault(sgn, {})[k] = v
        nm = a[a.index("--name") + 1] if "--name" in a else "PB-N15: print before P1F"
        print(json.dumps(proof_plate(a[2], a[3], a[4], sg, nm, sm), indent=1)); raise SystemExit(0)
    run, out = Path(a[1]).resolve(), Path(a[2]).resolve()
    sp = float(a[a.index("--shift-pj") + 1]) if "--shift-pj" in a else 0.0
    sg = float(a[a.index("--shift-g1") + 1]) if "--shift-g1" in a else 0.0
    o = gear_plate(run, out, sp, sg)
    for u in o:
        print(u["unit"], [(v["colour"], v["tool"], v["sha256"][:12]) for v in u["vols"]])
