"""C31 FINAL-G / FINAL-J J-13 R-F1 matched render pairs (stage 1, meshes): the shipped BODY truck without / with the FINAL-F base
channel (the only difference between 'before' and 'after'), same camera, same crop, three gate views (J-13 replaces FINAL-G's
table az 0 el 10, which the nose radome hides: S04 0 gear px):
- table az 15 el 5 (the FINAL-F worst front view);
- table az 240 el 30 (the worst rear quarter);
- stand az 195 el 10 (the see-through);
- table az 0 el 5 INFO only.
J-13: Gear_Nose is in UNITS: the shipped c31geo.nose31 (leg + tyre, placed as c30kit.gear_units31), so no stale C30 nose shows.
The airframe's own Gear_* STLs are skipped by name (all five units).
--ghid PATH: the G-HID-base per-view JSON of the same geometry (ghidb_base.json) whose 'newf_h' cut-face count drives RF1-SHEET.

Usage: PY c31rf1pair.py OUT [--airframe RUN/stl] [--ghid HIDB/ghidb_base.json]
       then Blender -b --factory-startup --python-exit-code 1 -P c31rf1pair_render.py -- OUT
Writes OUT/rf1pair/<pose>/*.stl (aircraft frame) and OUT/rf1pair/rf1pair.json.
- after  = the shipped body truck: truck31(body, stopset=final_stopset) (FB1 stops, floor_v 1.56, base channel, FINAL-H trucks);
- before = the same call with base_ch=False (closed fork, stops unchanged);
- wing units, legs and the airframe (run4a minus its main gear) are the shipped meshes in both;
- INFO pair (the G-HID-base datum): raw (no stops, no channel) -> twin (no stops, channel).
Poses as c31ghidb: table (trucks level, leg + (0, 0, DW_FINAL)); stand (trucks at the G-C4-3D climb, H-nominal; the stand pitch is
applied in the render stage).
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("C31_K", "1.25")
import c31geo as C  # noqa: E402
import c31gstop as GS  # noqa: E402
from c31ghidb import CLIMB_NOM, stand_meta, unit_pose, write  # noqa: E402

UNITS = ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing", "Gear_Nose")
MAIN = UNITS[:4]
# FINAL-J3 J3-4 ctl B2 (the addition-only fixture): after = before U a 0.40 x 0.40 x 0.40 box glued to the OUTER face of a
# body-truck cheek (unit frame: cheek disk r <= CHEEK_R about the pivot, outer face |v| = CHEEK_V1; the boss r <= BOSS_R is
# avoided: box centre r 1.325, axis-aligned, every corner in 1.04..1.61). Candidates on both outer faces x 8 angles; stage 2 picks
# per view the candidate with the most box object-ID px (validity >= 50) on Gear_L_Body. Each union must add exactly the free box
# (0.40^3 = 0.064 mm3 +- 0.002: an addition only, touching nothing but the cheek face) and stay one body.
B2_VIEWS = (("table", 240, 30), ("stand", 195, 10))
B2_BOX, B2_EMBED, B2_R = 0.40, 0.01, 1.325
B2_RX = (1.55, 1.80)                # wider search on the same outer face (|v| = CHEEK_V1), 16 angles: the r 1.325 ring reads 0 px
# in the stand view (run72rf1). The cheek RIM (r = CHEEK_R) is not an outer face: it is buried in the keel / fork prism |v| <= CHEEK_V1
# (run73rf1: 32 rim boxes add 0.000-0.039 mm3, none valid), so the flat |v| = CHEEK_V1 face is the only outer cheek face.


def b2_candidates(before):
    """side-face candidates on the cheek's outer face |v| = CHEEK_V1: b2{p,m}k (r 1.325, 8 angles, the run72rf1 set) and
    b2{p,m}r{i}a{k} (r B2_RX[i], 16 angles). A box centre past CHEEK_R overhangs the rim but stays glued (one body, dv 0.064)."""
    import math
    out = {}

    def add(key, bx, **kw):
        un = C.union([before, bx])
        dv = GS.vol(un) - GS.vol(before)
        nb = len(un.decompose())
        ok = abs(dv - B2_BOX ** 3) <= 0.002 and nb == len(before.decompose())
        out[key] = dict(box=bx, union=un, dv=round(dv, 5), bodies=nb, valid=ok, **kw)

    for sgn, sn in ((1, "p"), (-1, "m")):
        va, vb = sgn * (C.CHEEK_V1 - B2_EMBED), sgn * (C.CHEEK_V1 + B2_BOX)
        rings = [(B2_R, 45.0, 8, lambda k: f"b2{sn}{k}")] + \
                [(r, 22.5, 16, (lambda i: (lambda k: f"b2{sn}r{i}a{k}"))(i)) for i, r in enumerate(B2_RX)]
        for r, step, n, name in rings:
            for k in range(n):
                ph = math.radians(step * k)
                cu, cw = r * math.cos(ph), r * math.sin(ph)
                add(name(k), C.box(cu - B2_BOX / 2, cu + B2_BOX / 2, min(va, vb), max(va, vb), cw - B2_BOX / 2, cw + B2_BOX / 2),
                    phi=step * k, r=r, side=sgn, face="side")
    return out


def main():
    out = Path(sys.argv[1])
    af = Path(sys.argv[sys.argv.index("--airframe") + 1]) if "--airframe" in sys.argv else \
        CP.c31("build/run4a/stl")
    gh = sys.argv[sys.argv.index("--ghid") + 1] if "--ghid" in sys.argv else None
    hd = out / "rf1pair"
    meta = {"airframe": str(af), "stand": stand_meta(af), "files": {},
            "centre": {}, "committed": dict(C.COMMITTED_STOPS), "vol": {}, "ghid": gh, "units": list(UNITS),
            "oleo_nose": list(C.OLEO_NOSE)}
    n, tyre, _ = C.nose31()
    nose = {"leg": C.place_unit(n - tyre, "Gear_Nose"), "tyres": C.place_unit(tyre, "Gear_Nose")}
    parts = {}
    for fam in ("body", "wing"):
        ss = C.final_stopset(fam)
        tr = {"after": C.truck31(fam, stopset=ss)[0]}
        if fam == "body":
            tr["before"] = C.truck31(fam, stopset=ss, base_ch=False)[0]
            # INFO pair = the G-HID-base datum pair (no stops): raw (no channel) -> twin (channel)
            tr["raw"] = C.truck31(fam, base_ch=False)[0]
            tr["twin"] = C.truck31(fam)[0]
            meta["vol"] = {k: GS.vol(m) for k, m in tr.items()}
            meta["vol"]["removed"] = GS.vol(tr["before"] - tr["after"])
            meta["vol"]["removed_twin"] = GS.vol(tr["raw"] - tr["twin"])
        parts[fam] = (tr, C.leg31(GS.G_UNIT[fam], truck=tr["after"], stopset=ss)[0])
    b2 = b2_candidates(parts["body"][0]["before"])
    meta["b2"] = {k: {kk: vv for kk, vv in v.items() if kk not in ("box", "union")} for k, v in b2.items()}
    meta["b2_views"] = [list(v) for v in B2_VIEWS]
    meta["b2_box"] = B2_BOX
    for pose in ("table", "stand"):
        d = hd / pose
        d.mkdir(parents=True, exist_ok=True)
        for k, mm in nose.items():                                   # the nose is the same in both poses (no truck pitch)
            fn = d / f"Gear_Nose_{k}.stl"
            write(mm, fn)
            meta["files"][f"{pose}|Gear_Nose_{k}"] = str(fn)
        for g in MAIN:
            fam = "body" if "Body" in g else "wing"
            th, st = (0.0, (0.0, 0.0, GS.DW_FINAL[fam])) if pose == "table" else (CLIMB_NOM[fam], GS.h_nominal(fam))
            tr, leg = parts[fam]
            items = {"leg": leg}
            for k, m in tr.items():
                items[k] = unit_pose(m, th, st)
            for k, m in items.items():
                mm = C.place_unit(m, g)
                fn = d / f"{g}_{k}.stl"
                write(mm, fn)
                meta["files"][f"{pose}|{g}_{k}"] = str(fn)
                if k == "after":
                    bb = mm.bounding_box()
                    meta["centre"][f"{pose}|{g}"] = [(bb[i] + bb[i + 3]) / 2 for i in range(3)]
            if g == "Gear_L_Body" and pose in {v[0] for v in B2_VIEWS}:
                for kb, c in b2.items():
                    if not c["valid"]:
                        continue
                    for part, m in (("box", c["box"]), ("union", c["union"])):
                        fn = d / f"{g}_{kb}_{part}.stl"
                        write(C.place_unit(unit_pose(m, th, st), g), fn)
                        meta["files"][f"{pose}|{g}_{kb}" + ("" if part == "union" else "_box")] = str(fn)
    (hd / "rf1pair.json").write_text(json.dumps(meta, indent=1))
    print(f"c31rf1pair meshes -> {hd}; body truck vol before {meta['vol']['before']:.4f} after {meta['vol']['after']:.4f} "
          f"removed {meta['vol']['removed']:.4f} mm3 (FINAL-F: 0.344); committed {meta['committed']}")


if __name__ == "__main__":
    main()
