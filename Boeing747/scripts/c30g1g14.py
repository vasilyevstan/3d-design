"""C30 gates G1 (bed/process) and G14 (one layer profile per plate, X9) on the packed kit G-code, with controls (FINAL-F FF10 C11).

G1: every extruding capsule of every plate, raft/support/tower/brim included (half-width from the road width, 0.25 if unknown):
    4 <= x-w/2, x+w/2 <= 252 (same for y), z <= 252;
    wrap zone x153-216 / y235-256: EXACT capsule-to-rectangle test - d(segment, rectangle) <= w is a hit (tangency counts), with
      d = 0 if the segment meets the rectangle (Liang-Barsky), else min(endpoint->rectangle, rectangle corner->segment);
    objects: slice_info plate outside == false; every slice_info object skipped == false; slice_info names == layout names of the plate;
      every layout object has deposited model mass (E > 0, model features only), starts on the plate's first model course, reaches its
      layout top (|max deposit z - (top + raft lift)| <= the plate's top course height), and its deposit centreline bbox sits inside the
      layout bounds (each side inset -0.05 .. 1.00 mm: road half-width + the tilted wing root) - name presence alone is not accepted.
    Controls (each must FAIL): original F2 tower at x 253.319 on P2; P3's outermost deposit moved 25 mm outward; P3 with Wing_R omitted
      from the names; a grazing 0.42 capsule (centre 0.202 from the front-left wrap vertex, endpoints 0.21916 away, length 0.170,
      intrudes 0.008); P3 Wing_R deposits deleted with the name retained.
G14: courses = distinct tops of model roads (raft/support/tower/brim/custom excluded); first course = first top - raft lift (raft lift = top
    of the raft roads below the first course, 0 without a raft).
    First layer: every plate's first course == process initial_layer_print_height (0.20) and its ;HEIGHT == 0.20. Declared initial-layer
      exception: P5 prints a 0.20 first slab, then 0.12.
    P1/P3/P4 every course 0.20; P5 every course after the first 0.12;
    P2: switch bed z = switch_object_z + raft lift; the course ENDING at the switch must exist with h 0.20 (;HEIGHT 0.20), the NEXT course
      must be switch + 0.28 with h 0.28 (;HEIGHT 0.28); every course <= switch 0.20 and every course > switch 0.28 (no course skipped);
      nothing but the aft body on P2.
    Controls (each must FAIL): switch claimed one course early; switch claimed one course late; P3 first course altered to 0.12;
      --g14-control slice (a 0.12 object on P1) or its CLI refusal.
usage: c30g1g14.py PROJECT SLICE_JSON [G14_CTL_PROJECT_OR_SLICE_JSON] [--out=DIR]
"""
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import c30paths as P  # noqa: E402
import c30manifest as MF  # noqa: E402

BED, EDGE, ZMAX = 256.0, 4.0, 252.0
WRAP = (153.0, 216.0, 235.0, 256.0)
MODEL_EXCL = P.SKIP_TEST + ("Brim", "Raft", "Support", "Support interface", "Support transition")
RAFT = ("Support", "Support interface", "Raft", "Support transition")
INSET = (-0.05, 1.00)
TOL = 1e-3


def caps(R):
    m = (R["E"] > 0) & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-6)
    w = np.where(np.isfinite(R["w"][m]), R["w"][m], 0.5) / 2
    return R["x0"][m], R["y0"][m], R["x1"][m], R["y1"][m], R["ztop"][m], np.clip(w, 0.05, 1.0), np.asarray(R["feat"])[m]


def seg_rect_dist(x0, y0, x1, y1, rect):
    """exact distance from segments to the axis-aligned rectangle (0 when they meet)."""
    xa, xb, ya, yb = rect
    x0, y0, x1, y1 = (np.asarray(a, float) for a in (x0, y0, x1, y1))
    dx, dy = x1 - x0, y1 - y0
    # Liang-Barsky: does the segment meet the closed rectangle?
    t0, t1 = np.zeros_like(x0), np.ones_like(x0)
    meet = np.ones(x0.shape, bool)
    for p, q in ((-dx, x0 - xa), (dx, xb - x0), (-dy, y0 - ya), (dy, yb - y0)):
        par = np.abs(p) < 1e-15
        meet &= ~(par & (q < 0))
        with np.errstate(divide="ignore", invalid="ignore"):
            r = np.where(par, 0.0, q / np.where(par, 1.0, p))
        t0 = np.where(~par & (p < 0), np.maximum(t0, r), t0)
        t1 = np.where(~par & (p > 0), np.minimum(t1, r), t1)
    meet &= t0 <= t1

    def pt_rect(px, py):
        return np.hypot(np.maximum(np.maximum(xa - px, 0), px - xb), np.maximum(np.maximum(ya - py, 0), py - yb))
    d = np.minimum(pt_rect(x0, y0), pt_rect(x1, y1))
    L2 = np.maximum(dx * dx + dy * dy, 1e-30)
    for cx, cy in ((xa, ya), (xa, yb), (xb, ya), (xb, yb)):
        t = np.clip(((cx - x0) * dx + (cy - y0) * dy) / L2, 0, 1)
        d = np.minimum(d, np.hypot(x0 + t * dx - cx, y0 + t * dy - cy))
    return np.where(meet, 0.0, d)


def wrap_hits_sampled(x0, y0, x1, y1, w):
    """the pre-FF10 sampler (0.25 mm steps, strict <), kept only to show what the grazing control defeats."""
    hit = 0
    n = np.maximum(2, (np.hypot(x1 - x0, y1 - y0) / 0.25).astype(int) + 2)
    for i in range(len(x0)):
        t = np.linspace(0, 1, n[i])
        px, py = x0[i] + t * (x1[i] - x0[i]), y0[i] + t * (y1[i] - y0[i])
        dx = np.maximum(np.maximum(WRAP[0] - px, 0), px - WRAP[1]); dy = np.maximum(np.maximum(WRAP[2] - py, 0), py - WRAP[3])
        hit += int((np.hypot(dx, dy) < w[i]).any())
    return hit


def g1_plate(c, extra=()):
    x0, y0, x1, y1, z, w, f = c
    for e in extra:                                   # synthetic capsules (controls)
        x0, y0, x1, y1, z, w = (np.append(a, b) for a, b in zip((x0, y0, x1, y1, z, w), e))
    lo = np.minimum(np.minimum(x0, x1), np.minimum(y0, y1)) - w
    hi = np.maximum(np.maximum(x0, x1), np.maximum(y0, y1)) + w
    edge = float(min(lo.min() - EDGE, BED - EDGE - hi.max()))
    zt = float(z.max())
    d = seg_rect_dist(x0, y0, x1, y1, (WRAP[0], WRAP[1], WRAP[2], WRAP[3]))
    hit = d <= w
    dmin = float((d - w).min())
    return dict(edge_margin=round(edge, 4), zmax=round(zt, 4), wrap_hits=int(hit.sum()), wrap_min_clearance=round(dmin, 5),
                ok=bool(edge >= 0 and zt <= ZMAX and not hit.any()))


def slice_info(proj):
    with zipfile.ZipFile(proj) as z:
        s = z.read("Metadata/slice_info.config").decode()
    out = {}
    for blk in re.findall(r"<plate>(.*?)</plate>", s, re.S):
        md = dict(re.findall(r'<metadata key="([^"]+)" value="([^"]*)"', blk))
        objs = [dict(re.findall(r'(\w+)="([^"]*)"', o)) for o in re.findall(r"<object ([^>]*)/?>", blk)]
        out[int(md["index"])] = dict(outside=md.get("outside"), objects=objs)
    return out


def courses(R):
    m = ~P.feat_mask(R, MODEL_EXCL) & (R["E"] > 0)
    z = np.unique(np.round(R["ztop"][m], 4))
    r = P.feat_mask(R, RAFT) & (R["E"] > 0) & (R["ztop"] < z[0] - TOL)
    lift = float(np.round(R["ztop"][r].max(), 4)) if r.any() else 0.0
    return m, z, lift


def hcomment(R, m, zc):
    return sorted(set(np.round(R["h"][m & (np.abs(R["ztop"] - zc) < TOL)], 4).tolist()))


def objects_plate(k, R, lay, si):
    """per-object evidence: deposits, bottom, top, movement, skipped/outside."""
    m, zc, lift = courses(R)
    want = sorted(n for n, l in lay.items() if l["plate"] == k)
    pl = si.get(k, {})
    probs = []
    if pl.get("outside") != "false":
        probs.append(f"plate outside={pl.get('outside')}")
    sk = [o.get("name") for o in pl.get("objects", []) if o.get("skipped") != "false"]
    if sk:
        probs.append(f"skipped {sk}")
    sin = sorted(o.get("name") for o in pl.get("objects", []))
    if sin != want:
        probs.append(f"slice_info objects {sin} != layout {want}")
    labelled = {n: i for i, n in R["names"].items() if n}
    rows = {}
    for n in want:
        if labelled:
            if n not in labelled:
                probs.append(f"{n}: no G-code label"); rows[n] = None; continue
            mo = m & (R["obj"] == labelled[n])
        elif len(want) == 1:
            mo = m                                   # single-object plate: the slicer emits no object labels
        else:
            probs.append(f"{n}: unlabelled multi-object plate"); rows[n] = None; continue
        E = float(R["E"][mo].sum()) if mo.any() else 0.0
        if E <= 0:
            probs.append(f"{n}: no deposited mass (name only)"); rows[n] = dict(E=0.0); continue
        x = np.r_[R["x0"][mo], R["x1"][mo]]; y = np.r_[R["y0"][mo], R["y1"][mo]]
        b = lay[n]["bounds"]
        ins = [float(x.min() - b[0]), float(y.min() - b[1]), float(b[2] - x.max()), float(b[3] - y.max())]
        zlo, zhi = float(R["ztop"][mo].min()), float(R["ztop"][mo].max())
        i = int(np.searchsorted(zc, zhi - TOL))
        htop = float(zc[i] - zc[i - 1]) if i > 0 else float(zc[0] - lift)
        dtop = zhi - (lay[n]["top"] + lift)
        r = dict(E=round(E, 2), inset=[round(v, 3) for v in ins], z=[round(zlo, 3), round(zhi, 3)], dtop=round(dtop, 4), htop=round(htop, 3))
        if not all(INSET[0] <= v <= INSET[1] for v in ins):
            probs.append(f"{n}: moved (bbox inset {r['inset']} outside {INSET})")
        if abs(zlo - zc[0]) > TOL:
            probs.append(f"{n}: starts at {zlo:.3f}, not on the first course {zc[0]:.3f}")
        if abs(dtop) > htop + TOL:
            probs.append(f"{n}: top {zhi:.3f} vs layout top {lay[n]['top'] + lift:.3f} (|d| {abs(dtop):.3f} > {htop:.2f})")
        rows[n] = r
    return dict(ok=not probs, problems=probs, objects=rows)


def g14_plate(k, R, sw_obj, ilh, sw_claim=None):
    m, z, lift = courses(R)
    first = round(float(z[0] - lift), 4)
    hf = hcomment(R, m, z[0])
    h = np.diff(z); zt = z[1:]
    probs = []
    if abs(first - ilh) > TOL or hf != [round(ilh, 4)]:
        probs.append(f"first course {first} (;HEIGHT {hf}) != {ilh}")
    if k in (1, 3, 4):
        if not np.allclose(h, 0.20, atol=TOL):
            probs.append(f"courses {sorted(set(np.round(h, 3).tolist()))} != 0.20")
        d = f"first {first}; courses {sorted(set(np.round(h, 3).tolist()))}"
    elif k == 5:
        if not np.allclose(h, 0.12, atol=TOL):
            probs.append(f"courses after the first {sorted(set(np.round(h, 3).tolist()))} != 0.12")
        d = f"first {first} (declared 0.20 initial-layer exception); then {sorted(set(np.round(h, 3).tolist()))}"
    else:
        sw = round((sw_obj + lift) if sw_claim is None else sw_claim, 4)
        below, above = h[zt <= sw + TOL], h[zt > sw + TOL]
        j = np.nonzero(np.abs(zt - sw) <= TOL)[0]
        if not len(j):
            probs.append(f"no course ends at the switch {sw}")
        else:
            j = int(j[0])
            if abs(h[j] - 0.20) > TOL or hcomment(R, m, zt[j]) != [0.2]:
                probs.append(f"last 0.20 course at {sw}: h {h[j]:.3f} ;HEIGHT {hcomment(R, m, zt[j])}")
            if j + 1 >= len(h) or abs(zt[j + 1] - (sw + 0.28)) > TOL or abs(h[j + 1] - 0.28) > TOL or hcomment(R, m, zt[j + 1]) != [0.28]:
                nx = (round(float(zt[j + 1]), 4), round(float(h[j + 1]), 3), hcomment(R, m, zt[j + 1])) if j + 1 < len(h) else None
                probs.append(f"first 0.28 course after {sw}: {nx}")
        if not np.allclose(below, 0.20, atol=TOL):
            probs.append(f"<= {sw}: {sorted(set(np.round(below, 3).tolist()))}")
        if not np.allclose(above, 0.28, atol=TOL):
            probs.append(f"> {sw}: {sorted(set(np.round(above, 3).tolist()))}")
        d = (f"first {first}; switch {sw} (object {sw_obj} + raft {lift}): course {sw} h 0.20 -> {sw + 0.28:.2f} h 0.28; "
             f"<= {sw}: {sorted(set(np.round(below, 3).tolist()))}; > {sw}: {sorted(set(np.round(above, 3).tolist()))}")
    return not probs, f"raft lift {lift}; {d}" + (f"; PROBLEMS {probs}" if probs else "")


def subset(R, keep):
    n = len(R["E"])
    S = {k: (v[keep] if isinstance(v, np.ndarray) and v.shape[:1] == (n,) else v) for k, v in R.items()}
    return S


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    proj, sj = Path(args[0]), Path(args[1])
    outdir = Path(opt["out"]) if "out" in opt else proj.parent
    log = json.loads(sj.read_text())
    lay = log["layout"]
    sw_obj = log["p2_profile"]["switch_object_z"]
    ilh = float(log["process"]["initial_layer_print_height"])
    man = MF.Manifest("G1G14", project=proj, slice_json=sj, run=sj.parent)
    if len(args) > 2:
        man.control("g14_control", args[2])
    b_ok, b_probs = man.bind()
    print(f"INPUT binding (manifest): {'OK' if b_ok else 'FAIL'} {b_probs}")
    si = slice_info(proj)
    res, ok1, ok14 = {}, True, True
    plates = {}
    for k in range(1, 6):
        R = P.load(proj, k)
        plates[k] = R
        r = g1_plate(caps(R))
        o = objects_plate(k, R, lay, si)
        r["objects"] = o; r["ok"] = r["ok"] and o["ok"]
        ok1 &= r["ok"]
        o14, d14 = g14_plate(k, R, sw_obj, ilh)
        want = {n for n, l in lay.items() if l["plate"] == k}
        p2only = k != 2 or want == {"Fuselage_Aft"}
        r["g14"] = dict(ok=o14 and p2only, detail=d14, p2_only=p2only)
        ok14 &= o14 and p2only
        res[k] = r
        objs = "; ".join(f"{n} E {v['E']} inset {v['inset']} z {v['z']} dtop {v['dtop']}" for n, v in o["objects"].items() if v and "inset" in v)
        print(f"  P{k}: edge margin {r['edge_margin']} zmax {r['zmax']} wrap hits {r['wrap_hits']} (min clearance {r['wrap_min_clearance']}) "
              f"objects {'OK' if o['ok'] else o['problems']} [{objs}] | G14 {d14}")
    ok1 &= b_ok
    print(f"GATE G1 bed/process (4 mm edges incl. tower/support/brim, z<=252, exact wrap-zone distance, objects deposited/placed/not "
          f"skipped/not outside): {'PASS' if ok1 else 'FAIL'}")
    print(f"GATE G14 one layer profile per plate (X9; both switch courses; first course {ilh}, P5 declared 0.20 first slab): "
          f"{'PASS' if ok14 else 'FAIL'}")
    ctl = {}
    # (a) original F2 tower at x 253.319 (32 mm, on P2's first layer)
    xs = np.array([253.319 - 16 + 0.25 * i for i in range(0, 129, 8)])
    tw = [(xs, np.full(17, 100.0), xs, np.full(17, 132.0), np.full(17, 0.2), np.full(17, 0.25))]
    r = g1_plate(caps(plates[2]), tw); ctl["original F2 tower x 253.319 on P2"] = (r["ok"], f"edge margin {r['edge_margin']}")
    # (b) P3's outermost deposit moved 25 mm outward
    c = list(caps(plates[3]))
    lo = np.minimum(c[0], c[2]); i = int(np.argmin(lo))
    c[0] = c[0].copy(); c[2] = c[2].copy(); c[0][i] -= 25; c[2][i] -= 25
    r = g1_plate(tuple(c)); ctl["P3 edge deposit moved 25 mm outward"] = (r["ok"], f"edge margin {r['edge_margin']}")
    # (c) P3 with Wing_R omitted from the names
    R3 = dict(plates[3]); R3["names"] = {i: n for i, n in plates[3]["names"].items() if n != "Wing_R"}
    o = objects_plate(3, R3, lay, si); ctl["P3 with Wing_R omitted from the names"] = (o["ok"], f"{o['problems']}")
    # (d) grazing capsule at the front-left wrap vertex
    s2 = np.sqrt(0.5)
    cx, cy = WRAP[0] - 0.202 * s2, WRAP[2] - 0.202 * s2
    ex, ey = 0.085 * s2, -0.085 * s2
    g = (np.array([cx - ex]), np.array([cy - ey]), np.array([cx + ex]), np.array([cy + ey]), np.array([0.2]), np.array([0.21]))
    dend = [float(np.hypot(g[0][0] - WRAP[0], g[1][0] - WRAP[2])), float(np.hypot(g[2][0] - WRAP[0], g[3][0] - WRAP[2]))]
    r = g1_plate(caps(plates[3]), [g])
    old = wrap_hits_sampled(g[0], g[1], g[2], g[3], g[5])
    ctl["grazing 0.42 capsule (centre 0.202, ends %.5f/%.5f, len 0.170, intrudes 0.008)" % tuple(dend)] = (
        r["ok"], f"wrap hits {r['wrap_hits']}, clearance {r['wrap_min_clearance']}; pre-FF10 sampler hits {old} (it missed it)")
    # (e) P3 Wing_R deposits deleted, name retained
    oid = [i for i, n in plates[3]["names"].items() if n == "Wing_R"][0]
    R3 = subset(plates[3], plates[3]["obj"] != oid)
    r = g1_plate(caps(R3)); o = objects_plate(3, R3, lay, si)
    ctl["P3 Wing_R deposits deleted, name retained"] = (r["ok"] and o["ok"], f"{o['problems']}")
    for n, (ok, d) in ctl.items():
        print(f"CONTROL G1 {n}: {'FAIL (as required) - NEGATIVE CONTROL OK' if not ok else 'PASSED - CONTROL BROKEN'} ({d})")
    allc = all(not ok for ok, _ in ctl.values())
    c14s = {}
    _, z2, lift2 = courses(plates[2])
    c14s["P2 switch claimed one course early"] = g14_plate(2, plates[2], sw_obj, ilh, sw_claim=sw_obj + lift2 - 0.20)
    c14s["P2 switch claimed one course late"] = g14_plate(2, plates[2], sw_obj, ilh, sw_claim=sw_obj + lift2 + 0.28)
    m3, z3, _ = courses(plates[3])
    R3 = dict(plates[3]); R3["ztop"] = np.where(np.abs(plates[3]["ztop"] - z3[0]) < TOL, z3[0] - 0.08, plates[3]["ztop"])
    R3["h"] = np.where(np.abs(plates[3]["ztop"] - z3[0]) < TOL, 0.12, plates[3]["h"])
    c14s["P3 first course altered to 0.12"] = g14_plate(3, R3, sw_obj, ilh)
    if len(args) > 2:
        cp = Path(args[2])
        if cp.suffix == ".json":
            cl = json.loads(cp.read_text())
            c14s["0.12 object on P1 (g14ctl)"] = (False, f"CLI refused: {str(cl.get('cli_error', cl.get('error')))[:160]}") \
                if (cl.get("cli_error") or cl.get("error")) else (True, "slice log shows no refusal")
        else:
            c14s["0.12 object on P1 (g14ctl)"] = g14_plate(1, P.load(cp, 1), sw_obj, ilh)
    for n, (ok, d) in c14s.items():
        print(f"CONTROL G14 {n}: {'FAIL (as required) - NEGATIVE CONTROL OK' if not ok else 'PASSED - CONTROL BROKEN'} ({d[:300]})")
    allc &= all(not ok for ok, _ in c14s.values())
    out = dict(g1=bool(ok1), g14=bool(ok14), plates=res, controls={n: dict(ok=o, detail=d) for n, (o, d) in ctl.items()},
               g14_controls={n: dict(ok=o, detail=d) for n, (o, d) in c14s.items()}, binding=dict(ok=b_ok, problems=b_probs))
    outdir.mkdir(parents=True, exist_ok=True)
    op = outdir / proj.name.replace(".gcode.3mf", "_g1g14.json")
    op.write_text(json.dumps(out, indent=1, default=str))
    man.write(op.with_suffix(".manifest.json"), result=dict(g1=bool(ok1), g14=bool(ok14), controls_fail=bool(allc)))
    print(f"G1 {'PASS' if ok1 else 'FAIL'}, G14 {'PASS' if ok14 else 'FAIL'}; controls {'all FAIL (OK)' if allc else 'NOT all failing'} -> {op}")
    sys.exit(0 if ok1 and ok14 and allc else 1)


if __name__ == "__main__":
    main()
