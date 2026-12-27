"""C31 gates G1 (bed / process) and G14 (one layer profile per plate) on the packed Boeing747.gcode.3mf, all 7 plates, with controls.

R13 / Z9 (C30 gate replay at 1:160 on the new bytes, no exception inherited) + R1 packed-3MF bed gates; FV C29 (P3 brim inside the 4 mm
rim) and the conductor's binding addition (G1 / G14 join the sealed case; the y 1.838 P3 slice is the G1 control that must FAIL).

G1 (c30g1g14 replay, unchanged thresholds): every extruding capsule of every plate - raft / support / prime tower / brim included
    (half-width from the road width, 0.25 if unknown): 4 <= x - w/2, x + w/2 <= 252 (same for y), z <= 252; the wrap zone x153-216 /
    y235-256 by the exact capsule-to-rectangle distance (tangency counts); slice_info: plate outside == false, no object skipped,
    names == the container's plate objects; every object has deposited model mass, starts on the plate's first model course, reaches its
    CAD top (|max deposit z - (top + raft lift)| <= the top course height) and its deposit centreline bbox sits inside its CAD bounds
    (each side inset -0.05 .. 1.00).  Layout = the pack container's own CAD (3D/3dmodel.model build items, model_settings plates), so
    G1 also proves the Studio arrangement matches the G-code (C29: P3 CAD moved +2.50 with its slice).
G14 (C31 profile; R14 for P2): the first bed layer (lowest deposit of any feature) == initial_layer_print_height 0.20 with ;HEIGHT
    0.20; the first model course == 0.20 without a raft, == the plate layer height on a raft; P1 / P3 / P4 / PJ-S31 every course 0.24;
    P5 / PJ-T31 every course after the 0.20 first 0.16; P2 every course <= the switch (switch_object_z + raft lift) 0.24, the course
    ending at the switch exists with h 0.24 (;HEIGHT 0.24), the next is switch + 0.28 with h 0.28, every course above 0.28.
Controls (each must FAIL):
  G1: the prior P3 slice (brim y 1.838; its own CAD as layout); the original F2 tower at x 253.319 on P2; P3's outermost deposit moved
      25 mm outward; P3 Wing_R omitted from the names; a grazing 0.42 capsule at the wrap vertex; P3 Wing_R deposits deleted with the
      name retained; P3 container CAD not moved with its slice (layout -DY in y).
  G14: P2 switch claimed one course early; one course late; P3 first course altered to 0.12; P1 one course removed; P5 read as 0.12.
usage: c31g1g14.py PACK SLICE_JSON OUT_JSON --old-p3=GCODE_3MF[:PLATE] [--dy=2.50]
exit 0 only if G1 and G14 PASS and every control FAILs.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import c30g1g14 as G  # noqa: E402
import c30paths as P  # noqa: E402
import c31m3f as X  # noqa: E402

PLATES = (1, 2, 3, 4, 5, 6, 7)
NAMES = {1: "P1", 2: "P2", 3: "P3", 4: "P4", 5: "P5", 6: "PJ-T31", 7: "PJ-S31"}
LH = {1: 0.24, 3: 0.24, 4: 0.24, 5: 0.16, 6: 0.16, 7: 0.24}            # P2: 0.24 -> 0.28 at the R14 switch
TOL = G.TOL


def layout(path, k, dy=0.0):
    """{name: dict(plate, bounds [xmin, ymin, xmax, ymax], top)} from the 3MF's own CAD (bed coordinates)."""
    out = {}
    for n, d in X.bed_parts(path, k).items():
        V = np.vstack([v for v, _ in d.values()])
        out[n] = dict(plate=k, bounds=[float(V[:, 0].min()), float(V[:, 1].min()) + dy, float(V[:, 0].max()), float(V[:, 1].max()) + dy],
                      top=float(V[:, 2].max()))
    return out


def first_bed(R):
    m = (R["E"] > 0) & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-6)
    z0 = float(np.round(R["ztop"][m].min(), 4))
    hh = sorted(set(np.round(R["h"][m & (np.abs(R["ztop"] - z0) < TOL)], 4).tolist()))
    return z0, hh


def g14(k, R, ilh, sw_obj, sw_claim=None, courses=None):
    m, z, lift = courses if courses is not None else G.courses(R)
    z0, h0 = first_bed(R)
    probs = []
    if abs(z0 - ilh) > TOL or h0 != [round(ilh, 4)]:
        probs.append(f"first bed layer {z0} (;HEIGHT {h0}) != {ilh}")
    first = round(float(z[0] - lift), 4)
    hf = G.hcomment(R, m, z[0])
    lh0 = (0.24 if k == 2 else LH[k]) if lift > 0 else ilh
    if abs(first - lh0) > TOL or hf != [round(lh0, 4)]:
        probs.append(f"first model course {first} (;HEIGHT {hf}) != {lh0} ({'raft' if lift > 0 else 'no raft'})")
    h = np.diff(z); zt = z[1:]
    hs = sorted(set(np.round(h, 3).tolist()))
    if k != 2:
        if not np.allclose(h, LH[k], atol=TOL):
            probs.append(f"courses {hs} != {LH[k]}")
        d = f"first bed {z0}; raft lift {lift}; first model course {first}; courses {hs} (n {len(z)})"
    else:
        sw = round((sw_obj + lift) if sw_claim is None else sw_claim, 4)
        below, above = h[zt <= sw + TOL], h[zt > sw + TOL]
        j = np.nonzero(np.abs(zt - sw) <= TOL)[0]
        if not len(j):
            probs.append(f"no course ends at the switch {sw}")
        else:
            j = int(j[0])
            if abs(h[j] - 0.24) > TOL or G.hcomment(R, m, zt[j]) != [0.24]:
                probs.append(f"last 0.24 course at {sw}: h {h[j]:.3f} ;HEIGHT {G.hcomment(R, m, zt[j])}")
            if j + 1 >= len(h) or abs(zt[j + 1] - (sw + 0.28)) > TOL or abs(h[j + 1] - 0.28) > TOL or \
                    G.hcomment(R, m, zt[j + 1]) != [0.28]:
                nx = (round(float(zt[j + 1]), 4), round(float(h[j + 1]), 3), G.hcomment(R, m, zt[j + 1])) if j + 1 < len(h) else None
                probs.append(f"first 0.28 course after {sw}: {nx}")
        if not np.allclose(below, 0.24, atol=TOL):
            probs.append(f"<= {sw}: {sorted(set(np.round(below, 3).tolist()))}")
        if not np.allclose(above, 0.28, atol=TOL):
            probs.append(f"> {sw}: {sorted(set(np.round(above, 3).tolist()))}")
        d = (f"first bed {z0}; raft lift {lift}; first model course {first}; switch {sw} (object {sw_obj} + raft {lift}): course {sw} "
             f"h 0.24 -> {sw + 0.28:.2f} h 0.28; <= {sw}: {sorted(set(np.round(below, 3).tolist()))} (n {len(below)}); > {sw}: "
             f"{sorted(set(np.round(above, 3).tolist()))} (n {len(above)})")
    return not probs, d + (f"; PROBLEMS {probs}" if probs else "")


def tower(R):
    t = P.feat_mask(R, ("Prime tower",)) & (R["E"] > 0)
    if not t.any():
        return None
    x = np.r_[R["x0"][t], R["x1"][t]]; y = np.r_[R["y0"][t], R["y1"][t]]
    return [round(float(x.min()), 2), round(float(y.min()), 2), round(float(x.max()), 2), round(float(y.max()), 2)]


def g1(k, R, lay, si):
    r = G.g1_plate(G.caps(R))
    o = G.objects_plate(k, R, lay, si)
    r["objects"] = o
    r["ok"] = bool(r["ok"] and o["ok"])
    return r


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    pack, sj, oj = Path(args[0]), Path(args[1]), Path(args[2])
    dy = float(opt.get("dy", "2.50"))
    log = json.loads(sj.read_text())
    if "body_1" in log["layout"]:
        NAMES[6]="PJ-T32"
    sw_obj = float(log["p2_profile"]["switch_object_z"])
    ilh = float(log["process"]["initial_layer_print_height"])
    si = G.slice_info(pack)
    plates, lays, res = {}, {}, {}
    ok1 = ok14 = True
    for k in PLATES:
        R = P.load(pack, k)
        plates[k], lays[k] = R, layout(pack, k)
        r = g1(k, R, lays[k], si)
        o14, d14 = g14(k, R, ilh, sw_obj)
        r["g14"] = dict(ok=o14, detail=d14)
        r["tower"] = tower(R)
        ok1 &= r["ok"]; ok14 &= o14
        res[k] = r
        objs = "; ".join(f"{n} inset {v['inset']} z {v['z']} dtop {v['dtop']}" for n, v in r["objects"]["objects"].items() if v and "inset" in v)
        print(f"  {NAMES[k]} (plate {k}): edge margin {r['edge_margin']} zmax {r['zmax']} wrap hits {r['wrap_hits']} (min clearance "
              f"{r['wrap_min_clearance']}) tower {r['tower']} objects {'OK' if r['objects']['ok'] else r['objects']['problems']} [{objs}]"
              f" | G14 {'OK' if o14 else 'FAIL'} {d14}", flush=True)
    print(f"GATE G1 bed/process on all 7 packed plates (4 mm rim incl. tower/support/brim, z <= 252, exact wrap-zone distance, slice_info "
          f"not outside / not skipped, every object deposited / on its first course / at its CAD top / inside its container-CAD bbox): "
          f"{'PASS' if ok1 else 'FAIL'} (edge margins {[res[k]['edge_margin'] for k in PLATES]})")
    print(f"GATE G14 one layer profile per plate (first bed layer {ilh}; P1/P3/P4/PJ-S31 0.24; P5/{NAMES[6]} 0.16 after 0.20; P2 R14 0.24 -> "
          f"0.28 at switch_object_z {sw_obj} + raft): {'PASS' if ok14 else 'FAIL'}")
    ctl = {}
    # (0) the prior P3 slice: brim y 1.838 (the C29 finding) - its own CAD as layout
    op = opt["old-p3"]; opath, _, opn = op.partition(":"); opn = int(opn or 3)
    Ro = P.load(opath, opn)
    r = g1(3, Ro, layout(opath, opn), {3: G.slice_info(opath)[opn]})
    ctl[f"prior P3 slice {Path(opath).parent.name}/{Path(opath).name} (brim y 1.838)"] = (
        r["ok"], f"edge margin {r['edge_margin']}; objects {'OK' if r['objects']['ok'] else r['objects']['problems']}")
    # (a) original F2 tower at x 253.319 on P2
    xs = np.array([253.319 - 16 + 0.25 * i for i in range(0, 129, 8)])
    tw = [(xs, np.full(17, 100.0), xs, np.full(17, 132.0), np.full(17, 0.2), np.full(17, 0.25))]
    r = G.g1_plate(G.caps(plates[2]), tw); ctl["original F2 tower x 253.319 on P2"] = (r["ok"], f"edge margin {r['edge_margin']}")
    # (b) P3's outermost deposit moved 25 mm outward
    c = list(G.caps(plates[3]))
    i = int(np.argmin(np.minimum(c[0], c[2])))
    c[0] = c[0].copy(); c[2] = c[2].copy(); c[0][i] -= 25; c[2][i] -= 25
    r = G.g1_plate(tuple(c)); ctl["P3 edge deposit moved 25 mm outward"] = (r["ok"], f"edge margin {r['edge_margin']}")
    # (c) P3 with Wing_R omitted from the names
    R3 = dict(plates[3]); R3["names"] = {i: n for i, n in plates[3]["names"].items() if n != "Wing_R"}
    o = G.objects_plate(3, R3, lays[3], si); ctl["P3 with Wing_R omitted from the names"] = (o["ok"], f"{o['problems']}")
    # (d) grazing capsule at the front-left wrap vertex
    s2 = np.sqrt(0.5)
    cx, cy = G.WRAP[0] - 0.202 * s2, G.WRAP[2] - 0.202 * s2
    ex, ey = 0.085 * s2, -0.085 * s2
    g = (np.array([cx - ex]), np.array([cy - ey]), np.array([cx + ex]), np.array([cy + ey]), np.array([0.2]), np.array([0.21]))
    r = G.g1_plate(G.caps(plates[3]), [g])
    ctl["grazing 0.42 capsule at the wrap vertex (intrudes 0.008)"] = (r["ok"], f"wrap hits {r['wrap_hits']}, clearance "
                                                                                f"{r['wrap_min_clearance']}")
    # (e) P3 Wing_R deposits deleted, name retained
    oid = [i for i, n in plates[3]["names"].items() if n == "Wing_R"][0]
    R3 = G.subset(plates[3], plates[3]["obj"] != oid)
    r = G.g1_plate(G.caps(R3)); o = G.objects_plate(3, R3, lays[3], si)
    ctl["P3 Wing_R deposits deleted, name retained"] = (r["ok"] and o["ok"], f"{o['problems']}")
    # (f) C29: the container CAD left where it was (not moved with the +DY slice)
    o = G.objects_plate(3, plates[3], layout(pack, 3, -dy), si)
    ctl[f"P3 container CAD not moved with its slice (layout -{dy:.2f} y)"] = (o["ok"], f"{o['problems'][:2]}")
    for n, (ok, d) in ctl.items():
        print(f"CONTROL G1 {n}: {'FAIL (as required) - NEGATIVE CONTROL OK' if not ok else 'PASSED - CONTROL BROKEN'} ({d[:300]})")
    c14 = {}
    cs2 = G.courses(plates[2])
    c14["P2 switch claimed one course early"] = g14(2, plates[2], ilh, sw_obj, sw_claim=sw_obj + cs2[2] - 0.24, courses=cs2)
    c14["P2 switch claimed one course late"] = g14(2, plates[2], ilh, sw_obj, sw_claim=sw_obj + cs2[2] + 0.28, courses=cs2)
    m3, z3, _ = G.courses(plates[3])
    R3 = dict(plates[3]); sel = np.abs(plates[3]["ztop"] - z3[0]) < TOL
    R3["ztop"] = np.where(sel, z3[0] - 0.08, plates[3]["ztop"]); R3["h"] = np.where(sel, 0.12, plates[3]["h"])
    c14["P3 first course altered to 0.12"] = g14(3, R3, ilh, sw_obj)
    m1, z1, l1 = G.courses(plates[1]); j = len(z1) // 2
    c14[f"P1 one course removed (z {z1[j]:.2f})"] = g14(1, plates[1], ilh, sw_obj, courses=(m1, np.delete(z1, j), l1))
    m5, z5, l5 = G.courses(plates[5])
    c14["P5 courses read as 0.12"] = g14(5, plates[5], ilh, sw_obj, courses=(m5, np.r_[z5[0], z5[0] + 0.12 * np.arange(1, len(z5))], l5))
    for n, (ok, d) in c14.items():
        print(f"CONTROL G14 {n}: {'FAIL (as required) - NEGATIVE CONTROL OK' if not ok else 'PASSED - CONTROL BROKEN'} ({d[-260:]})")
    allc = all(not o for o, _ in ctl.values()) and all(not o for o, _ in c14.values())
    out = dict(pack=str(pack), g1=bool(ok1), g14=bool(ok14), plates=res,
               controls={n: dict(ok=o, detail=d) for n, (o, d) in ctl.items()},
               g14_controls={n: dict(ok=o, detail=d) for n, (o, d) in c14.items()}, controls_all_fail=bool(allc))
    oj.parent.mkdir(parents=True, exist_ok=True)
    oj.write_text(json.dumps(out, indent=1, default=str))
    print(f"G1 {'PASS' if ok1 else 'FAIL'}, G14 {'PASS' if ok14 else 'FAIL'}; controls "
          f"{sum(not o for o, _ in ctl.values()) + sum(not o for o, _ in c14.values())}/{len(ctl) + len(c14)} FAIL as required "
          f"{'(all)' if allc else '- NOT all failing'} -> {oj}")
    sys.exit(0 if ok1 and ok14 and allc else 1)


if __name__ == "__main__":
    main()
