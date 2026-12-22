"""N6 k16 G7-S, final form after challenger N6-A4 (review-N5/N6-challenger-A4.md).
Same deposited stocks, sampling (<= 0.015), thresholds and angle bands as n6fb2_g7s2d.py. Changes (measurement only):
- seat: the deposited bar bottom rests on the highest deposited bogie floor point over the WHOLE projected bar footprint
  (0.02 XY cells, |x| <= HB, |y| <= 0.60 about the key), re-solved at every Y; witness reported; contact required
  (min bar-bottom minus floor-top within -0.02 .. +0.005 at the seat);
- bogie stock sampled over the whole printed bogie (X +-13, Y +-6, Z -8..+3 about the key), not X +-7;
- controls (each must FAIL): pre-A4 fb3 BR-T (full seat + Y search); fb4 BR-T at a fixed +0.10 Y error; fb4 BR-T at the
  old nine-ray seat; an off-ray floor boss 0.04 x 0.04 x 0.08 at bar-frame X+0.375 Y+0.22 (full solve must find it, the
  nine-ray seat must penetrate it); a pose lowered 0.05 off the seat (no contact); pressed 0.15 up; notch +4.70 on WR-T;
  WR set at the BR angle.
usage: n6fb2_g7s2e.py FB_DIR [CONTROL_FB_DIR]    exit 1 on a failed gate or a passing control"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from n6fb2_g7s2d import O, C, G, F, HB, N5, P1F, P5F, P5L, MY, samples, key_boxes, inside, gap, groups, tx

YF = .60
CELL = .02


def model_pts(BO, name, off):
    h, tl, left, _ = O.PLATE[name]
    xp, Y = O.GK["info"][h]["xp"], O.GK["info"][h]["Y"]
    Cn = np.array([xp, Y, G.ZP])
    lo = np.array([xp-13, Y-6, G.ZP-8]); hi = np.array([xp+13, Y+6, G.ZP+3])
    M = MY if left else np.eye(3)
    pts = samples(BO, (np.minimum(M@lo, M@hi), np.maximum(M@lo, M@hi)), t=np.array(off))
    return pts@M.T-Cn, Cn, M


def pose(mp, Cn, M, ang, dz, dy):
    a = mp@G.rot_y(ang).T+Cn+np.array([0, 0, -dz])
    return a@M.T+np.array([0, dy, 0])


def floor_bar(p, legp, xp, Y):
    """min over the bar footprint of (deposited bar bottom - deposited bogie floor top); witness xy."""
    zb = G.ZP-HB
    fm = (np.abs(p[:, 0]-xp) <= HB) & (np.abs(p[:, 1]-Y) <= YF) & (p[:, 2] < zb+.3) & (p[:, 2] > zb-.6)
    lm = (np.abs(legp[:, 0]-xp) <= HB) & (np.abs(legp[:, 1]-Y) <= YF) & (np.abs(legp[:, 2]-zb) < .15)
    fp, lp = p[fm], legp[lm]
    if not len(fp) or not len(lp):
        return None, None, 0

    def key(q):
        return np.floor((q[:, 0]-xp)/CELL).astype(np.int64)*100000+np.floor((q[:, 1]-Y)/CELL).astype(np.int64)
    uf, inv = np.unique(key(fp), return_inverse=True); ft = np.full(len(uf), -np.inf); np.maximum.at(ft, inv, fp[:, 2])
    ul, inl = np.unique(key(lp), return_inverse=True); lb = np.full(len(ul), np.inf); np.minimum.at(lb, inl, lp[:, 2])
    cm, i1, i2 = np.intersect1d(uf, ul, return_indices=True)
    d = lb[i2]-ft[i1]
    j = int(np.argmin(d))
    kx, ky = np.floor_divide(cm[j]+50000, 100000), None
    ky = cm[j]-kx*100000
    return float(d[j]), ((kx+.5)*CELL, (ky+.5)*CELL), len(cm)


def nine_ray(p, legp, xp, Y):
    """the superseded c-script seat (rays dx +-0.3, dy +-0.45): min(bar bottom - floor top)."""
    zb = G.ZP-HB; ds = []
    for dx in (-.3, 0, .3):
        for dyy in (-.45, 0, .45):
            r = .04
            bm = (np.abs(p[:, 0]-xp-dx) < r) & (np.abs(p[:, 1]-Y-dyy) < r) & (p[:, 2] < zb+.3) & (p[:, 2] > zb-.6)
            lm = (np.abs(legp[:, 0]-xp-dx) < r) & (np.abs(legp[:, 1]-Y-dyy) < r) & (np.abs(legp[:, 2]-zb) < .15)
            if bm.any() and lm.any():
                ds.append(legp[lm, 2].min()-p[bm, 2].max())
    return min(ds)


def centre_y(p, legp, xp, Y):
    zb = (p[:, 2] > G.ZP-HB+.2) & (p[:, 2] < G.ZP+HB+.4) & (np.abs(p[:, 0]-xp) < O.RC)
    ly = p[zb & (np.abs(p[:, 1]-Y) < F["inner"]+.2), 1]
    lz = (legp[:, 2] > G.ZP-HB+.2) & (legp[:, 2] < G.ZP+HB+.4) & (np.abs(legp[:, 0]-xp) < O.RC)
    cy = legp[lz, 1]
    try:
        return (cy[cy < Y-.3].max()+cy[cy > Y+.3].min())/2-(ly.min()+ly.max())/2
    except ValueError:
        return 0.


class Leg:
    def __init__(s, LE, name, legp):
        h, tl, left, _ = O.PLATE[name]
        sg = -1 if left else 1
        s.LE, s.legp, s.bx = LE, legp, key_boxes(h, left)
        s.LR = np.array([[1, 0, 0], [0, 0, sg], [0, -sg, 0.]]); s.lt = np.array(P5L[name[:2]+"-leg"]["offset"])
        s.tree = cKDTree(legp)
        s.lk = legp[~inside(legp, s.bx)]

    def pen(s, p):
        near = np.all((p >= s.bx[0][0]-.1) & (p <= s.bx[0][1]+.1), 1) | inside(p, s.bx[1:])
        if not near.any():
            return 0
        q = p[near]
        ins = C.stock(s.LE, s.LR, s.lt, q.T.reshape(3, -1, 1, 1)).reshape(-1)
        if not ins.any():
            return 0
        return int((s.tree.query(q[ins], k=1)[0] > .02).sum())


def solve(mp, Cn, M, ang, leg, xp, Y):
    p0 = pose(mp, Cn, M, ang, 0., 0.)
    d0, _, _ = floor_bar(p0, leg.legp, xp, Y)
    dy0 = centre_y(pose(mp, Cn, M, ang, -d0, 0.), leg.legp, xp, Y)
    best = None
    for k in sorted(range(-15, 16), key=abs):
        dy = dy0+.01*k
        d, w, nc = floor_bar(pose(mp, Cn, M, ang, 0., dy), leg.legp, xp, Y)
        dz = -d
        pn = leg.pen(pose(mp, Cn, M, ang, dz, dy))
        if best is None or pn < best[2]:
            best = (dy, dz, pn, w, nc)
        if pn == 0:
            break
    return dy0, best


def main():
    fb = Path(sys.argv[1]).resolve()
    f3 = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else fb.parent/"fb3"
    g4 = json.loads((fb/"g4f.json").read_text())["res"]
    info = json.loads((fb/"info.json").read_text()); info.pop("_cost", None)
    g7 = json.loads((fb/"g7s.json").read_text())["clear"]
    BO = C.layers(fb/"bogies/sliced.3mf")
    LE = C.layers(P5F)
    BD, WI = C.layers(P1F, 1, zmax=16), C.layers(P1F, 2, zmax=34)
    with __import__("zipfile").ZipFile(P1F) as z:
        _, _, ob = groups(z)
        p1t = tx(ob["Fuselage"][2].get("transform"))[:3, 3]
    vR = np.load(N5/"wing/w6/Wing-R-n5.npz")["v"].astype(float)
    res, ok, cache = {}, True, {}
    for n in ["WR-bogie-T", "WL-bogie-T", "BR-bogie-T", "BL-bogie-T"]:
        h, tl, left, _ = O.PLATE[n]
        sg = -1 if left else 1
        xp, Y = O.GK["info"][h]["xp"], sg*O.GK["info"][h]["Y"]
        ang = info[n]["stop"]+g4[n]["tilt"]
        mp, Cn, M = model_pts(BO, n, info[n]["offset"])
        p0 = pose(mp, Cn, M, ang, 0., 0.)
        win = (p0.min(0)-1.0, p0.max(0)+1.0)
        print("G7-S2e %s bogie samples %d (whole printed bogie), window %s..%s" % (n, len(p0), win[0].round(2), win[1].round(2)), flush=True)
        LR = np.array([[1, 0, 0], [0, 0, sg], [0, -sg, 0.]]); lt = np.array(P5L[n[:2]+"-leg"]["offset"])
        legp = samples(LE, win, M=LR, t=lt)
        bodyp = samples(BD, win, M=C.AZ, t=p1t)
        if h == "WR":
            rr = np.array([[1, 0, 0], [0, 0, -sg], [0, 1, 0.]]); wr = rr.copy(); wr[2, 1] = sg
            wingp = samples(WI, win, M=wr, t=C.obj_lo(P1F, "Wing-"+n[1])-(vR@rr.T).min(0))
        else:
            wingp = np.zeros((0, 3))
        leg = Leg(LE, n, legp)
        dy0, (dy, dz, pn, w, nc) = solve(mp, Cn, M, ang, leg, xp, Y)
        p = pose(mp, Cn, M, ang, dz, dy)
        dc, _, _ = floor_bar(p, legp, xp, Y)
        contact = -.02 <= dc <= .005
        r = dict(angle=ang, dz=dz, dy=dy, dy_centred=dy0, pen=pn, contact_gap=dc, witness=w, cells=nc,
                 leg=gap(p, leg.lk), belly=gap(p, bodyp), wing=gap(p, wingp) if len(wingp) else 9., n=len(p),
                 pen_centred=leg.pen(pose(mp, Cn, M, ang, dz, dy0)), stand_cad=g7[n]["stand"])
        o = r["leg"] >= .15 and r["belly"] >= .50 and r["wing"] >= .50 and pn == 0 and contact and nc >= 100
        r["ok"] = bool(o); ok &= o; res[n] = r
        cache[n] = (mp, Cn, M, ang, leg, xp, Y, bodyp, wingp)
        print("G7-S2e %s seat: angle %.3f, full-footprint floor (%d cells) drop %.4f witness bar-frame %s contact gap %+.4f, Y %+.4f (centred %+.4f, pen there %d) | leg (outside key) %.3f (>= 0.15), belly P1 %.3f (>= 0.50), wing P2 %s (>= 0.50), samples > 0.02 inside leg stock %d, stand CAD %.3f -> %s"
              % (n, ang, nc, dz, np.round(w, 3), dc, dy, dy0, r["pen_centred"], r["leg"], r["belly"], "%.3f" % r["wing"] if len(wingp) else "n/a", pn, g7[n]["stand"], "PASS" if o else "FAIL"), flush=True)
    for s in ("R", "L"):
        a, b = res[f"W{s}-bogie-T"]["angle"], res[f"B{s}-bogie-T"]["angle"]
        o = abs(a-18) <= 1 and abs(b-13.5) <= 1 and 3.5 <= a-b <= 5.5
        ok &= o
        print("G7-S2e seated angles %s: WLG %.3f BLG %.3f diff %.3f -> %s" % (s, a, b, a-b, "PASS" if o else "FAIL"), flush=True)

    c_ok = True

    def ctl(label, bad, detail):
        nonlocal c_ok
        print("CONTROL G7-S2e %s: %s -> %s" % (label, detail, "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"), flush=True)
        c_ok &= bool(bad)

    n = "BR-bogie-T"; mp, Cn, M, ang, leg, xp, Y, bodyp, wingp = cache[n]; R = res[n]
    # 1 pre-A4 fb3 BR-T, same solver
    i3 = json.loads((f3/"info.json").read_text()); i3.pop("_cost", None)
    t3 = json.loads((f3/"g4f.json").read_text())["res"]
    mp3, Cn3, M3 = model_pts(C.layers(f3/"bogies/sliced.3mf"), n, i3[n]["offset"])
    _, b3 = solve(mp3, Cn3, M3, i3[n]["stop"]+t3[n]["tilt"], leg, xp, Y)
    ctl("pre-A4 fb3 BR-T (full seat, Y search +-0.15)", b3[2] > 0, "min samples inside leg stock %d" % b3[2])
    # 2 fixed +0.10 Y error from the centred position (no re-centring)
    pn = leg.pen(pose(mp, Cn, M, ang, R["dz"], R["dy_centred"]+.10))
    ctl("fb4 BR-T fixed +0.10 Y error", pn > 0, "samples inside leg stock %d" % pn)
    # 3 old nine-ray seat on fb4
    pz = pose(mp, Cn, M, ang, 0., R["dy"])
    dz9 = -nine_ray(pz, leg.legp, xp, Y)
    pn = leg.pen(pose(mp, Cn, M, ang, dz9, R["dy"]))
    ctl("fb4 BR-T at the superseded nine-ray seat (drop %.4f)" % dz9, pn > 0, "samples inside leg stock %d" % pn)
    # 4 off-ray floor boss
    p = pose(mp, Cn, M, ang, R["dz"], R["dy"])
    bx_, by_ = xp+.375, Y+.22
    col = (np.abs(p[:, 0]-bx_) <= .02) & (np.abs(p[:, 1]-by_) <= .02) & (p[:, 2] < G.ZP-HB+.3) & (p[:, 2] > G.ZP-HB-.6)
    ftop = p[col, 2].max()
    gx, gy, gz = np.meshgrid(np.linspace(bx_-.02, bx_+.02, 5), np.linspace(by_-.02, by_+.02, 5), np.linspace(ftop, ftop+.08, 9))
    boss = np.c_[gx.ravel(), gy.ravel(), gz.ravel()]
    pb = np.vstack([p, boss])
    db, wb, _ = floor_bar(pb, leg.legp, xp, Y)
    found = db <= -.06 and abs(wb[0]-.375) <= .03 and abs(wb[1]-.22) <= .03
    d9 = nine_ray(pb, leg.legp, xp, Y)
    pn9 = leg.pen(boss-np.array([0, 0, -d9]) if d9 < 0 else boss)
    ctl("off-ray floor boss 0.04x0.04x0.08 at bar X+0.375 Y+0.22", found and pn9 > 0,
        "full solve gap %+.4f at %s (found=%s); nine-ray seat gap %+.4f leaves %d boss samples inside leg stock" % (db, np.round(wb, 3), found, d9, pn9))
    # 5 pose lowered 0.05 off the seat
    dl, _, _ = floor_bar(pose(mp, Cn, M, ang, R["dz"]+.05, R["dy"]), leg.legp, xp, Y)
    ctl("fb4 BR-T lowered 0.05 off the seat", not (-.02 <= dl <= .005), "contact gap %+.4f" % dl)
    # 6 pressed 0.15 up
    pn = leg.pen(pose(mp, Cn, M, ang, R["dz"]-.15, R["dy"]))
    ctl("fb4 BR-T pressed 0.15 up", pn > 0, "samples inside leg stock %d" % pn)
    # 7/8 angle controls on WR-T
    a = res["WR-bogie-T"]["angle"]+4.70; b = R["angle"]
    ctl("notch +4.70 on WR-T", not (abs(a-18) <= 1 and 3.5 <= a-b <= 5.5), "angle %.2f diff %.2f" % (a, a-b))
    a = b
    ctl("WR set at the BR angle", not (abs(a-18) <= 1 and 3.5 <= a-b <= 5.5), "angle %.2f diff %.2f" % (a, a-b))
    print("INFO G7-S2e centred fb4 BR/BL-T (positive applicability): pen %d / %d" % (res["BR-bogie-T"]["pen_centred"], res["BL-bogie-T"]["pen_centred"]), flush=True)
    print("GATE G7-S2e (glued stand set, deposited stock, full-footprint seat)", "PASS" if ok else "FAIL", "|", "NEGATIVE CONTROL OK" if c_ok else "NEGATIVE CONTROL FAILED", flush=True)
    (fb/"g7s2e.json").write_text(json.dumps(dict(res=res, ok=bool(ok), controls_ok=bool(c_ok)), indent=1, default=float))
    sys.exit(0 if ok and c_ok else 1)


if __name__ == "__main__":
    main()
