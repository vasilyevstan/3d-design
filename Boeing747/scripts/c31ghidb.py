"""C31 FINAL-D (cont.) E4 G-HID-b, stage 1 (meshes): the body insertion slot must not show in renders of the assembled aircraft.

Usage: PY c31ghidb.py OUT [--airframe RUN/stl]      (env C31_K=1.25, C31_BASE_GEO=<run4base>/geometry.json)
Then:  Blender -b --factory-startup --python-exit-code 1 -P c31ghidb_render.py -- OUT

Writes OUT/hidb/<pose>/*.stl in the aircraft frame (x aft, y outboard-right, z up) and OUT/hidb/hidb.json:
- poses: 'table' (trucks level, T-nominal: leg + (0, 0, DW_FINAL)) and 'stand' (trucks at the measured climb, H-nominal;
  the aircraft is pitched by the stand pitch in the render stage);
- all four main units with their FINAL stop sets (wing: committed PBW + crossbar + stub; body: aft wedge arm + slot) and legs;
- for each body truck its no-stop twin (same pose) so the render stage can colour every face of the stop truck that is not on the
  no-stop truck's surface (the slot, channel, pocket and walls) in the ID colour;
- the control truck: the slot run 0.50 aft through the brake-pack aft face (E4 control) -> must show at az 180, el 0-15.
The airframe (fuselage, wings, engines, nose gear, stand) comes from the Z2-accepted build (run4a) minus its main-gear STLs.
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("C31_K", "1.25")
import numpy as np  # noqa: E402
import trimesh  # noqa: E402

import c30geo as G  # noqa: E402
import c31geo as C  # noqa: E402
import c31gstop as GS  # noqa: E402
from c30geo import box  # noqa: E402

UNITS = ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing")
CLIMB_NOM = {"body": {7.0: 7.0664, 10.0: 10.0664}[C.CLIMB["body"]], "wing": 53.012}   # C31b body 10.0664 (build/run08gstop/body2)       # G-C4-3D measured H-nominal first contact (FB1 run11fbF/run13fbG body; run8stop wing)
S1_LIM = 1.72                                      # FINAL-G (S1-c): strip body-truck triangles with |v - v_c| > 1.72 (tyres, stubs)


def notch_s2a():
    """FINAL-G (S2a-c): cheek-top notch u 1.30-2.10, 0.80 <= |v| <= 1.70, w 2.006-2.506 (truck frame)."""
    return G.union([box(1.30, 2.10, 0.80, 1.70, 2.006, 2.506), box(1.30, 2.10, -1.70, -0.80, 2.006, 2.506)])


def window_s2b():
    """FINAL-G (S2b-c): through-cheek window u 1.526-1.80, |v| <= 1.75, w 1.236-2.406."""
    return box(1.526, 1.80, -1.75, 1.75, 1.236, 2.406)


def write_stripped(m, th, st, g, vc, path):
    """(S1-c) the posed/placed truck with every triangle whose truck-frame centroid has |v - vc| > S1_LIM removed (open mesh)."""
    v0, f0 = G.mesh_arrays(m)
    v1, f1 = G.mesh_arrays(C.place_unit(unit_pose(m, th, st), g))
    assert len(v0) == len(v1) and len(f0) == len(f1), "vertex order not preserved by the rigid placement"
    A = np.linalg.lstsq(np.c_[v0, np.ones(len(v0))], v1, rcond=None)[0]
    res = np.abs(np.c_[v0, np.ones(len(v0))] @ A - v1).max()
    assert res < 1e-4, f"placement is not the affine map of the truck-frame vertices ({res})"
    keep = np.abs(v0[f0].mean(axis=1)[:, 1] - vc) <= S1_LIM
    trimesh.Trimesh(v1, f1[keep], process=False).export(str(path))
    return int(keep.sum()), int((~keep).sum())


def write(m, path):
    v, f = G.mesh_arrays(m)
    trimesh.Trimesh(v, f, process=False).export(str(path))
    return len(f)


def unit_pose(m, th, st):
    """Truck-frame mesh into the leg (unit) frame: p_L = R(-th) p_T - st (inverse of rot_leg(leg + st, th))."""
    return m.rotate((0, -th, 0)).translate(tuple(-x for x in st))


def brake_aft_ctl(fam):
    """E4 G-HID-b control: the slot run 0.50 aft through the brake-pack aft face (|v| <= CHEEK_V0, the arm-channel band)."""
    u_aft = -C.A - C.BRAKE_R - C.U_P                  # brake-pack aft face, unit frame (-8.155)
    return box(u_aft - 0.50, -3.9, -C.CHEEK_V0, C.CHEEK_V0, 0.30, C.beam_top(fam) + 0.5)


def stand_meta(af):
    """Stand pose for the 'stand' renders. F8-LIFT Z12: when geometry.json has 'stand31' (c31stand.py; the Stand STL is modelled in
    the aircraft frame) use it with the same rigid motion as c31z9views: rotate +pitch about Y around the pivot, then lift the
    Stand bottom to z 0 (base_bottom_mm = that bottom in the pivot frame). Otherwise the legacy C29 'stand' entry."""
    geo = json.loads((af.parent / "geometry.json").read_text())
    s31 = geo.get("stand31")
    if not s31:
        return geo.get("stand")
    v = np.concatenate([trimesh.load(str(p), force="mesh").vertices for p in sorted(af.glob("Stand*.stl"))])
    a = np.radians(s31["pitch_deg"])
    d = v - np.asarray(s31["pivot"])
    zb = float((-d[:, 0] * np.sin(a) + d[:, 2] * np.cos(a)).min())
    return {"src": "stand31", "pivot": list(s31["pivot"]), "pitch_deg": s31["pitch_deg"], "base_bottom_mm": zb}


def main():
    out = Path(sys.argv[1])
    af = Path(sys.argv[sys.argv.index("--airframe") + 1]) if "--airframe" in sys.argv else \
        CP.c31("build/run4a/stl")
    hd = out / "hidb"
    meta = {"airframe": str(af), "units": {}, "files": {}, "climb_nominal": CLIMB_NOM, "removal": {},
            "stand": stand_meta(af)}
    pairs = {}
    for fam in ("body", "wing"):
        ss = C.default_stopset(fam)
        if fam == "body" and "--ss" in sys.argv:                   # the body stop set under test
            ss = json.loads(sys.argv[sys.argv.index("--ss") + 1])
        meta.setdefault("stopsets", {})[fam] = ss
        tr, ti = C.truck31(fam, stopset=ss)
        leg, li = C.leg31(GS.G_UNIT[fam], truck=tr, stopset=ss)
        pairs[fam] = dict(truck=tr, leg=leg)
        if fam == "body":
            # FINAL-F F3(a): datum = the BASE twin (no-stop + base_channel); F3(b) G-HID-base: base twin vs the un-channelled
            # no-stop truck ('raw'); control (2): the primary-arm trial-2 mesh (as built before FINAL-F: no base channel)
            pairs[fam]["twin"] = C.truck31(fam)[0]
            pairs[fam]["raw"] = C.truck31(fam, base_ch=False)[0]
            pairs[fam]["leg0"] = C.leg31(GS.G_UNIT[fam], truck=pairs[fam]["twin"])[0]
            pairs[fam]["ctl"] = tr - brake_aft_ctl(fam)
            # FINAL-G G-HID-base-px controls (each vs the un-channelled raw truck): (S2a-c) notch, (S2b-c) window, (S2c-c) CAD ctl (1)
            pairs[fam]["s2a"] = pairs[fam]["twin"] - notch_s2a()
            pairs[fam]["s2b"] = pairs[fam]["twin"] - window_s2b()
            # (S2c-c) = the CAD control (1) widening |v| <= 1.00 inside the CAD removal box u 1.50-1.81, w 1.20-2.41 (lead c4_widen100;
            # the full hv 1.00 drop channel removes 4.65 mm3 beyond the twin, the ruled control 0.145)
            pairs[fam]["s2c"] = pairs[fam]["twin"] - box(1.50, 1.81, -1.00, 1.00, 1.20, 2.41)
            arm_ss = {"arm": {}}
            pairs[fam]["arm"] = C.truck31(fam, stopset=arm_ss, base_ch=False)[0]
            pairs[fam]["armleg"] = C.leg31(GS.G_UNIT[fam], truck=pairs[fam]["arm"], stopset=arm_ss)[0]
            P = pairs[fam]
            # removal sets R = (twin - candidate): truck part (truck frame) and leg part (leg frame), posed separately
            rem = {"design": (P["twin"] - P["truck"], P["leg0"] - P["leg"]),
                   "base": (P["raw"] - P["twin"], None),
                   "ctl": (P["twin"] - P["ctl"], P["leg0"] - P["leg"]),
                   "arm": (P["twin"] - P["arm"], P["leg0"] - P["armleg"]),
                   "s2a": (P["raw"] - P["s2a"], None), "s2b": (P["raw"] - P["s2b"], None), "s2c": (P["raw"] - P["s2c"], None)}
            for k in ("s2a", "s2b", "s2c"):
                meta["removal"][k + "_beyond_twin"] = GS.vol(P["twin"] - P[k])
                print(f"  FINAL-G control {k}: removal beyond the base twin {meta['removal'][k + '_beyond_twin']:.4f} mm3 "
                      f"(lead s2a 0.360, s2b 0.591, s2c 0.145)")
            for k, (rt, rl) in rem.items():
                rt = None if (rt is None or rt.is_empty()) else rt
                rl = None if (rl is None or rl.is_empty()) else rl
                P["rem_" + k] = (rt, rl)
                meta["removal"][k] = dict(truck_vol=GS.vol(rt) if rt else 0.0, leg_vol=GS.vol(rl) if rl else 0.0,
                                          truck_bbox=list(rt.bounding_box()) if rt else None,
                                          leg_bbox=list(rl.bounding_box()) if rl else None)
                print(f"  removal {k}: truck {meta['removal'][k]['truck_vol']:.6f} mm3 bbox "
                      f"{None if rt is None else np.round(rt.bounding_box(), 4).tolist()}; leg {meta['removal'][k]['leg_vol']:.6f}")
            print(f"  body truck vol {GS.vol(tr):.4f} base twin {GS.vol(P['twin']):.4f} raw {GS.vol(P['raw']):.4f} "
                  f"control {GS.vol(P['ctl']):.4f} arm {GS.vol(P['arm']):.4f}")
    for pose in ("table", "stand"):
        d = hd / pose
        d.mkdir(parents=True, exist_ok=True)
        meta["files"][pose] = {}
        for g in UNITS:
            fam = "body" if "Body" in g else "wing"
            P = pairs[fam]
            th, st = (0.0, (0.0, 0.0, GS.DW_FINAL[fam])) if pose == "table" else (CLIMB_NOM[fam], GS.h_nominal(fam))
            items = {"truck": unit_pose(P["truck"], th, st), "leg": P["leg"]}
            if fam == "body":
                for k in ("twin", "raw", "ctl", "arm", "s2a", "s2b", "s2c"):
                    items[k] = unit_pose(P[k], th, st)
                vc = sum(meta["removal"]["base"]["truck_bbox"][i] for i in (1, 4)) / 2.0
                for k, src in (("sraw", "raw"), ("stwin", "twin")):
                    fn = d / f"{g}_{k}.stl"
                    kept, cut = write_stripped(P[src], th, st, g, vc, fn)
                    meta["files"][pose][f"{g}_{k}"] = str(fn)
                    meta.setdefault("strip", {})[f"{pose}|{g}|{k}"] = dict(vc=vc, kept=kept, stripped=cut)
                items["nostop"] = items["twin"]                     # the cut-face (magenta) datum is the base twin too
                items["leg0"], items["armleg"] = P["leg0"], P["armleg"]
                for k in ("design", "base", "ctl", "arm", "s2a", "s2b", "s2c"):
                    rt, rl = P["rem_" + k]
                    ms = ([unit_pose(rt, th, st)] if rt else []) + ([rl] if rl else [])
                    if ms:
                        items["rem_" + k] = G.union(ms)
                # FINAL-G1 G1-1 NEW (S2c-c1): ONLY Gear_L_Body widened (s2c), Gear_R_Body nominal (the shipped base twin)
                one = "s2c" if g == "Gear_L_Body" else "base"
                items["s2c1"] = unit_pose(P["s2c"] if one == "s2c" else P["twin"], th, st)
                rt, _ = P["rem_" + one]
                if rt:
                    items["rem_s2c1"] = unit_pose(rt, th, st)
            for k, m in items.items():
                mm = C.place_unit(m, g)
                fn = d / f"{g}_{k}.stl"
                n = write(mm, fn)
                meta["files"][pose][f"{g}_{k}"] = str(fn)
                if k == "truck":
                    bb = mm.bounding_box()
                    meta["units"].setdefault(pose, {})[g] = dict(centre=[(bb[i] + bb[i + 3]) / 2 for i in range(3)],
                                                                bbox=list(bb), tris=n, theta=th, st=list(st))
        print(f"  pose {pose}: " + ", ".join(f"{g} c={np.round(meta['units'][pose][g]['centre'], 2).tolist()}"
                                              for g in UNITS))
    (hd / "hidb.json").write_text(json.dumps(meta, indent=1))
    print(f"c31ghidb meshes -> {hd}")


if __name__ == "__main__":
    main()
