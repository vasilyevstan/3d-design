#!/usr/bin/env python3
"""B13 C02 gate G-CONCEAL v3 (depth-tested) on deposited G-code.

  Per camera ray on a raster <= 0.02 mm, the NEAREST actual deposited stock (challenger bead-capsule unions, all assembled
  gear parts of that side: both gears' lower leg, upper leg (+B aft brace), bogie halves A/B posed; no ideal CAD tyre discs,
  no farther halves). Lower-leg stock of the gear under test is split in body XZ:
      tail  = (X > pin X) or (Z < pin Z)   [paddle tail, pad, stub; the strut, links and BTA lie fore-and-above the pin]
      in    = tail stock inside the B10 pivot round r 2.75 about the pin axis (pivot hardware, allowed)
      out   = tail stock outside r 2.75 (the concealed item)
  Gate: exposed 'out' <= 0.05 mm2 per gear per pose (table, hang) in the owner camera and at 3/4 front (45 deg azimuth at the
  owner elevation 11.3 deg, and 3/4 front-low at -11.3 deg: N10 ruling 'side or front, or at 3/4', B8 '3/4 front-low'), and
  0 px in side view. 'in' is reported. 3/4 aft (and aft-low) are measured and reported as evidence, not gated (--gate-cams).
  W trim condition / fallback (B13 C02): if a W hand fails outside r 2.75 (not in side view), every candidate tail stock
  outside r 2.75 except the ruled stop contact patch (d 0.50 at arm 5.23, contact z +0.88) is removed and re-measured on the
  failing cameras. If that patch alone still exposes > 0.05, no trim that keeps G-STOP can pass, and the ruled fallback
  gates the W tail as a disclosed pivot-hardware cue <= 0.75 mm2 (else the W line fails: apply mg_b13.trim_w_tail).
  Cameras (dX/dY, dZ/dY), R hand; L uses the mirror (negated): side (0,0); owner (.169/.966, .196/.966);
  3/4 aft (+1, +.2827), 3/4 front (-1, +.2827), 3/4 aft-low (+1, -.2827), 3/4 front-low (-1, -.2827).
  Poses as the challenger's n10_val_gear3d: table = angle 0, seat q = seat_c*(-.173648, .984808); hang = cal stop hang,
  seat = seat_c*(cos phi, sin phi), phi = resultant_deg (g1-gates.json pivot).
  Controls (must fail): challenger BR dia 0.50 lateral patch Y 12.91..18.86 at (189.355, 3.800);
  B1 W arm 6.77 (WR deposited tail beyond arm 4.0 carried 1.54 further aft along the stop direction (5.23, 0.88)).
usage: $PY gate_c02_conceal.py ROUND [--json OUT] [--cams side,owner,34a,34f,34al,34fl] [--gate-cams side,owner,34f,34fl]
       [--hands WR,WL,BR,BL] [--cut-wkt PADDLE_XZ_WKT (what-if)] [--trim-map WR]               exit 0 PASS, 1 FAIL
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import affinity as af
from shapely.geometry import Point, box

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mg_b13 as MG                                    # noqa: E402

sys.path.insert(0, MG.os.environ.get("N10_VAL", "/Users/stanvasilyev/.copilot/session-state/"
                                     "12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N10"))
from n10_val_deposit import gear_plate                 # noqa: E402
from n10_val_gear3d import slabs as _slabs, shift       # noqa: E402
from n10_val_stance import HANDS, PINX                 # noqa: E402

RPIV, GATE, PIX, STEP, ZP = 2.75, 0.05, 0.02, 0.01, 3.50
KEEP = (5.23, 0.88, 0.25)      # B13 C02 stop contact patch: arm 5.23, contact z +0.88 (paddle frame), kept as a d 0.50 disc
FALLBACK = 0.75                # B13 C02 fallback: W tail disclosed as a pivot-hardware cue <= 0.75 mm2
E34 = 0.196 / math.hypot(0.169, 0.966) / math.sqrt(0.5)          # owner elevation 11.3 deg at 45 deg azimuth
CAMS = {"side": (0.0, 0.0), "owner": (.169 / .966, .196 / .966), "34a": (1.0, E34), "34f": (-1.0, E34),
        "34al": (1.0, -E34), "34fl": (-1.0, -E34)}
TAIL_OUT, TAIL_IN, OTHER = 0, 1, 2


def split_lower(S, C):
    """lower-leg slabs -> [(l, h, poly, class)] with class out / in / other"""
    tail = sh.union_all([sh.box(C[0], -20, C[0] + 40, 30), sh.box(C[0] - 40, -20, C[0] + 40, C[1])])
    disc = sh.Point(C).buffer(RPIV, quad_segs=96)
    out = []
    for l, h, g, z in S:
        for cls, q in ((TAIL_OUT, g.intersection(tail).difference(disc)), (TAIL_IN, g.intersection(tail).intersection(disc)),
                       (OTHER, g.difference(tail))):
            if not q.is_empty and q.area > 1e-7:
                out.append((l, h, q, cls))
    return out


def nearest(entries, U, V, cam, side):
    """per pixel: nearest camera-side hit depth (side*y) and the class of the entry hit"""
    cx, cz = cam
    best = np.full(U.shape, -np.inf)
    who = np.full(U.shape, -1, int)
    for l, h, g, cls in entries:
        ys = (np.array([h if side > 0 else l]) if cx == 0 and cz == 0 else
              np.linspace(h, l, max(2, int(math.ceil((h - l) * math.hypot(cx, cz) / STEP)) + 1)) if side > 0 else
              np.linspace(l, h, max(2, int(math.ceil((h - l) * math.hypot(cx, cz) / STEP)) + 1)))
        x0, z0, x1, z1 = g.bounds
        umin, umax = x0 - max(cx * l, cx * h), x1 - min(cx * l, cx * h)
        vmin, vmax = z0 - max(cz * l, cz * h), z1 - min(cz * l, cz * h)
        idx = np.nonzero((U >= umin) & (U <= umax) & (V >= vmin) & (V <= vmax) & (best < side * ys[0]))[0]
        if not len(idx):
            continue
        sh.prepare(g)
        act = np.ones(len(idx), bool)
        for y in ys:
            a = np.nonzero(act)[0]
            if not len(a):
                break
            d = side * y
            a = a[best[idx[a]] < d]
            if not len(a):
                break
            ins = sh.contains_xy(g, U[idx[a]] + cx * y, V[idx[a]] + cz * y)
            hit = idx[a[ins]]
            best[hit] = d
            who[hit] = cls
            act[a[ins]] = False
    return best, who


def measure(lower, occ, cam, side):
    """exposed tail-out / tail-in areas (mm2) for one gear, pose and camera"""
    cx, cz = cam
    cand = [e for e in lower if e[3] != OTHER]
    if not cand:
        return dict(out=0.0, inside=0.0, px_out=0, px_in=0)
    bb = np.array([[e[2].bounds[0] - max(cx * e[0], cx * e[1]), e[2].bounds[1] - max(cz * e[0], cz * e[1]),
                    e[2].bounds[2] - min(cx * e[0], cx * e[1]), e[2].bounds[3] - min(cz * e[0], cz * e[1])] for e in cand])
    us = np.arange(bb[:, 0].min() - PIX, bb[:, 2].max() + PIX, PIX)
    vs = np.arange(bb[:, 1].min() - PIX, bb[:, 3].max() + PIX, PIX)
    U, V = [a.ravel() for a in np.meshgrid(us, vs)]
    b0, w0 = nearest(cand, U, V, cam, side)
    keep = w0 >= 0
    U, V = U[keep], V[keep]
    b, w = nearest(lower + occ, U, V, cam, side)
    po, pi = int((w == TAIL_OUT).sum()), int((w == TAIL_IN).sum())
    res = dict(out=po * PIX * PIX, inside=pi * PIX * PIX, px_out=po, px_in=pi, candidate=int(keep.sum()) * PIX * PIX)
    if po:
        m = w == TAIL_OUT
        res["out_bbox_uv"] = [float(U[m].min()), float(V[m].min()), float(U[m].max()), float(V[m].max())]
    return res


def exposed_xz(lower, occ, cam, side, pix=PIX):
    """B13 C02 trim map: for each tail-out lower-leg slab, the body-XZ points whose ray toward the camera is not blocked by
    any kept stock (posed bogies, uppers, other gear, the lower leg's strut/links/BTA and its pivot round). [(l, h, X, Z)]"""
    cx, cz = cam
    occ_all = occ + [e for e in lower if e[3] != TAIL_OUT]
    res = []
    for l, h, g, cls in lower:
        if cls != TAIL_OUT:
            continue
        x0, z0, x1, z1 = g.bounds
        X, Z = [q.ravel() for q in np.meshgrid(np.arange(x0, x1 + pix, pix), np.arange(z0, z1 + pix, pix))]
        k = sh.contains_xy(g, X, Z)
        X, Z = X[k], Z[k]
        if not len(X):
            continue
        n = 1 if cx == 0 and cz == 0 else max(2, int(math.ceil((h - l) * math.hypot(cx, cz) / STEP)) + 1)
        exp = np.zeros(len(X), bool)
        for y in np.linspace(h, l, n) if side > 0 else np.linspace(l, h, n):
            b, _ = nearest(occ_all, X - cx * y, Z - cz * y, cam, side)
            exp |= b <= side * y + 1e-9
        if exp.any():
            res.append((l, h, X[exp], Z[exp]))
    return res


def trim_map(G, P, k, PS, occluders, cams, margin=0.08):
    """paddle-frame cut polygon(s) per print-z band for W (B13 C02 geometry); printed for mg_b13.W_TAIL_CUT"""
    C = (PINX[k[0]], ZP)
    side = 1 if k[1] == "R" else -1
    m = np.asarray(P[k + "-leg-lower"]["maps"]["fixed"])
    low = split_lower(slabs_cache(G, P, k + "-leg-lower"), C)
    bands = {}
    for pose in ("table", "hang"):
        occ = occluders(k, pose)
        for cn in cams:
            cam = CAMS[cn] if side > 0 else (-CAMS[cn][0], -CAMS[cn][1])
            for l, h, X, Z in exposed_xz(low, occ, cam, side):
                zp = sorted(((l - m[1, 3]) / m[1, 2], (h - m[1, 3]) / m[1, 2]))
                key = (round(zp[0], 3), round(zp[1], 3))
                pts = sh.multipoints(np.c_[X - C[0], Z - C[1]])
                bands.setdefault(key, []).append(pts.buffer(PIX * 0.75 + margin, quad_segs=8))
                print("  exposed %s %s %s print z %.3f..%.3f: %d px, paddle x %.2f..%.2f z %.2f..%.2f" % (
                    k, pose, cn, zp[0], zp[1], len(X), X.min() - C[0], X.max() - C[0], Z.min() - C[1], Z.max() - C[1]),
                    flush=True)
    return {kk: sh.union_all(v).simplify(0.01) for kk, v in bands.items()}


def posed(S, ang, C, seat):
    return [(l, h, shift(g, ang, *C, seat) if ang else af.translate(g, *seat), OTHER) for l, h, g, z in S]


def poses(cal):
    rad, phi = cal["stop"]["seat_c"], cal["stop"]["resultant_deg"]
    return {"table": (0.0, rad * np.array([-.173648, .984808])),
            "hang": (cal["stop"]["hang"], rad * np.array([math.cos(math.radians(phi)), math.sin(math.radians(phi))]))}


def arm677(S, C, d=1.54, u=(5.23, 0.88)):
    u = np.array(u) / math.hypot(*u)
    far = sh.box(C[0] + 4.0, -20, C[0] + 40, 30)
    out = []
    for l, h, g, z in S:
        q = g.intersection(far)
        if not q.is_empty:
            g = sh.union_all([g] + [af.translate(q, u[0] * s, u[1] * s) for s in np.linspace(0.05, d, 31)])
        out.append((l, h, g, z))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--json", default=None)
    ap.add_argument("--cams", default=",".join(CAMS))
    ap.add_argument("--gate-cams", default="side,owner,34f,34fl",
                    help="cameras that gate (others are reported as evidence only)")
    ap.add_argument("--hands", default=",".join(HANDS))
    ap.add_argument("--cut-wkt", default=None, help="what-if: paddle-frame polygon removed from the W lower-leg deposits")
    ap.add_argument("--trim-map", default=None, help="W hand (WR/WL): print the B13 trim cut per print-z band and exit")
    a = ap.parse_args()
    rd = Path(a.round)
    P = MG.parts(rd)
    G, shas = {}, {}
    for pl, no in (("G1W", 1), ("G1A", 2)):
        sub = {k: v for k, v in P.items() if v["plate"] == pl}
        shas[pl], Lp, _, _ = gear_plate(rd / "sliced.3mf", no, sub)
        G.update(Lp)
    piv = json.loads((rd / "g1-gates.json").read_text())["pivot"]
    cams = a.cams.split(",")
    gcams = set(a.gate_cams.split(","))
    PS = {k: poses(piv[k]) for k in HANDS}
    out, fails = {}, 0
    SL = {}

    def slabs(G, P, name):
        if name not in SL:
            SL[name] = _slabs(G, P, name)
        return SL[name]

    def occluders(k, pose, skip_lower=True):
        occ = []
        for t in "WB":
            gk = t + k[1]
            ang, seat = PS[gk][pose]
            C = (PINX[t], ZP)
            for part in ("-bogie-A", "-bogie-B"):
                occ += posed(slabs(G, P, gk + part), ang, C, seat)
            occ += [(l, h, g, OTHER) for l, h, g, z in slabs(G, P, gk + "-leg-upper")]
            if gk != k or not skip_lower:
                occ += [(l, h, g, OTHER) for l, h, g, z in slabs(G, P, gk + "-leg-lower")]
        return occ

    if a.trim_map:
        global slabs_cache
        slabs_cache = slabs
        tm = trim_map(G, P, a.trim_map, PS, occluders, [c for c in cams if c in gcams])
        for (z0, z1), g in sorted(tm.items()):
            print("TRIM %s print z %.3f..%.3f area %.4f: %s" % (a.trim_map, z0, z1, g.area, g.wkt))
        u = sh.union_all(list(tm.values())) if tm else None
        print("TRIM union: %s" % (u.wkt if u is not None else "none"))
        sys.exit(0)
    for k in a.hands.split(","):
        C = (PINX[k[0]], ZP)
        side = 1 if k[1] == "R" else -1
        S0 = slabs(G, P, k + "-leg-lower")
        if a.cut_wkt and k[0] == "W":
            cut = af.translate(sh.from_wkt(a.cut_wkt), *C)
            S0 = [(l, h, g.difference(cut), z) for l, h, g, z in S0]
        low = split_lower(S0, C)
        print("%s: %d lower-leg entries (out/in/other)%s" % (k, len(low), " [what-if cut]" if a.cut_wkt and k[0] == "W" else ""),
              flush=True)
        kf = []
        for pose in ("table", "hang"):
            occ = occluders(k, pose)
            for cn in cams:
                cam = CAMS[cn] if side > 0 else (-CAMS[cn][0], -CAMS[cn][1])
                r = measure(low, occ, cam, side)
                lim = 1e-9 if cn == "side" else GATE
                ok = r["out"] <= lim
                gated = cn in gcams
                if gated and not ok:
                    kf.append((pose, cn, r["out"]))
                out["%s/%s/%s" % (k, pose, cn)] = dict(r, ok=ok, gated=gated)
                print("G-CONCEAL v3 %s %s %s: exposed tail outside r2.75 %.4f mm2 (%d px), inside r2.75 %.4f mm2 "
                      "(allowed), visible candidate %.4f -> %s" % (k, pose, cn, r["out"], r["px_out"], r["inside"], r["candidate"],
                                                         ("PASS" if ok else "FAIL") if gated else
                                                         "(evidence, not gated: %s)" % ("<= lim" if ok else "> lim")),
                      flush=True)
        if not (k[0] == "W" and kf and not a.cut_wkt and all(cn != "side" for _, cn, _ in kf)):
            fails += len(kf)
            continue
        # B13 C02 trim condition: W fails outside r 2.75. Can a trim that keeps G-STOP pass? Remove every candidate tail
        # stock outside r 2.75 except the ruled stop contact patch (d 0.50 at arm 5.23, contact z +0.88) and re-measure.
        cand = sh.union_all([box(0, -9, 12, 9), box(-12, -9, 0, 0)])
        patch = Point(math.sqrt(KEEP[0] ** 2 - KEEP[1] ** 2), KEEP[1]).buffer(KEEP[2], quad_segs=32)
        cut = af.translate(cand.difference(Point(0, 0).buffer(RPIV, quad_segs=128)).difference(patch), *C)
        lowp = split_lower([(l, h, g.difference(cut), z) for l, h, g, z in S0], C)
        pr = []
        for pose, cn, _ in kf:
            cam = CAMS[cn] if side > 0 else (-CAMS[cn][0], -CAMS[cn][1])
            pr.append((pose, cn, measure(lowp, occluders(k, pose), cam, side)["out"]))
        infeasible = any(v > GATE for _, _, v in pr)
        out["%s/trim_check" % k] = dict(patch_only={"%s/%s" % (p_, c_): v for p_, c_, v in pr}, infeasible=infeasible)
        print("G-CONCEAL v3 %s trim check: stop contact patch alone (d %.2f at arm %.2f, z +%.2f; all other tail stock "
              "outside r2.75 removed) exposes %s mm2 -> %s" % (
                  k, 2 * KEEP[2], KEEP[0], KEEP[1], ", ".join("%s/%s %.4f" % q for q in pr),
                  "> 0.05: no trim that keeps G-STOP can pass, B13 C02 FALLBACK" if infeasible else
                  "<= 0.05: TRIM FEASIBLE - apply mg_b13 trim_w_tail (fallback not allowed)"), flush=True)
        if not infeasible:
            fails += len(kf)
            continue
        worst = max(v for _, _, v in kf)
        okf = worst <= FALLBACK
        fails += not okf
        out["%s/fallback" % k] = dict(disclosed={"%s/%s" % (p_, c_): v for p_, c_, v in kf}, max=worst, lim=FALLBACK, ok=okf)
        print("G-CONCEAL v3 %s FALLBACK (B13 C02): W tail disclosed as a pivot-hardware cue, measured %s mm2 (max %.4f, "
              "<= %.2f; side view 0 px) -> %s" % (k, ", ".join("%s/%s %.4f" % q for q in kf), worst, FALLBACK,
                                                  "PASS (disclosed)" if okf else "FAIL"), flush=True)
    # controls
    for name, k, mod in (("BR dia 0.50 lateral patch Y 12.91..18.86 at (189.355, 3.800)", "BR",
                          lambda S, C: S + [(12.91, 18.86, sh.Point(189.355, 3.800).buffer(0.25, quad_segs=32), -1.0)]),
                         ("B1 W arm 6.77 (WR deposited tail +1.54 along the stop direction)", "WR", arm677)):
        C = (PINX[k[0]], ZP)
        side = 1 if k[1] == "R" else -1
        low = split_lower(mod(slabs(G, P, k + "-leg-lower"), C), C)
        rows, okc = [], True
        for pose in ("table", "hang"):
            occ = occluders(k, pose)
            for cn in ("side", "owner"):
                r = measure(low, occ, CAMS[cn], side)
                okc &= r["out"] <= (1e-9 if cn == "side" else FALLBACK if k[0] == "W" else GATE)   # W: the fallback limit
                rows.append("%s/%s %.4f" % (pose, cn, r["out"]))
        fails += okc
        out["ctl " + name] = rows
        print("CTL %s: %s mm2 -> %s" % (name, ", ".join(rows),
                                        "NEGATIVE CONTROL OK (fails as required)" if not okc else "CONTROL DID NOT FAIL"),
              flush=True)
    out["sha"] = shas
    print("G-CONCEAL v3: %d failure(s)" % fails)
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, default=float))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
