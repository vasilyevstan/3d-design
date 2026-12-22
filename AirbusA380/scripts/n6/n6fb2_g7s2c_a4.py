"""N6 k16 fallback-2 G7-S as ruled (N6-lead-final §4): contact solve of the DEPOSITED T-bogie (P4) on the DEPOSITED bar (P5),
clearances between deposited stocks on a <= 0.015 sampling (challenger C03 method: model-bead capsules per layer, mapped by
the item transforms), no allowance.
Stock surface of each part = per layer union of non-auxiliary bead capsules (prism z-h..z); samples: contour points every
<= 0.015 at z steps <= 0.015 through the slab, plus exposed top/bottom faces on a 0.015 grid. Gap = KD-tree min distance.
Seat (glued, by weight): angle = ruled stop + deposited floor tilt (G4F); along the leg axis the deposited bar bottom rests on
the highest deposited notch-floor point (9 rays, stock vs stock); Y = lug centred between the deposited cheeks.
Interference guard: bogie stock inside the deposited bar/cheek stock (key) must be <= 0.005 mm3 equivalent (no point deeper
than 0.02 inside the bar box).
Gates: WR-T 18+-1, BR-T 13.5+-1, diff 3.5..5.5; leg (outside the key) >= 0.15, belly (P1) / wing (P2) >= 0.50.
Stand (P6) and engines: CAD values from g7s (>= 1.9) - not re-measured in stock (disclosed).
Controls (must FAIL): k15 BR-T pose on k15 stock; bogie pressed 0.15 up (bar into the floor); notch +4.70 on WR-T; WR set at
the BR angle.   n6fb2_g7s2.py FB_DIR    exit 1 on a failed gate or a passing control"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

import n6opt2 as O
import n5_c03 as C
from c3_slice import groups, tx

G, F, HB, RC = O.G, O.F, O.HB, O.RC
N5 = O.R/"n5"
P1F = N5/"kit/k13/post-p1/sliced.3mf"          # plate_1 db980900, plate_2 eb4d13c3 (Fuselage / Wing-R/L items)
P5F = N5/"fin/p5k14/sliced.3mf"                # 5095ee85
P5L = json.loads((N5/"gear/plates6/legs/layout.json").read_text())
D = .015
BAR_BOT = -.6964
MY = np.diag([1, -1, 1.])


def samples(Ls, win, M=np.eye(3), t=np.zeros(3)):
    """surface samples of the stock (bed frame) inside an aircraft-frame window, returned in the aircraft frame.
    aircraft p -> bed b = M p + t."""
    lo, hi = win
    cs = np.array(np.meshgrid(*zip(lo, hi), indexing="ij")).reshape(3, -1).T
    bc = cs@M.T+t
    b0, b1 = bc.min(0), bc.max(0)
    polys = []
    for L in Ls:
        if L.z-L.h > b1[2] or L.z < b0[2]:
            polys.append((L, None)); continue
        bs = [b for b in L.beads if not b.auxiliary and b.bbox[0] <= b1[0] and b.bbox[1] <= b1[1] and b.bbox[2] >= b0[0] and b.bbox[3] >= b0[1]]
        u = sh.union_all([sh.buffer(b.path, b.radius, quad_segs=8) for b in bs]) if bs else None
        if u is not None:
            u = sh.intersection(u, sh.box(b0[0], b0[1], b1[0], b1[1]))
            if u.is_empty:
                u = None
        polys.append((L, u))
    pts = []
    for i, (L, u) in enumerate(polys):
        if u is None:
            continue
        ring = sh.segmentize(u.boundary, D)
        xy = sh.get_coordinates(ring)
        zs = np.linspace(L.z-L.h, L.z, max(2, int(np.ceil(L.h/D))+1))
        pts.append(np.c_[np.repeat(xy, len(zs), 0), np.tile(zs, len(xy))])
        for nb, zf in ((polys[i+1][1] if i+1 < len(polys) else None, L.z), (polys[i-1][1] if i else None, L.z-L.h)):
            ex = u if nb is None else sh.difference(u, nb)
            if ex.is_empty:
                continue
            x0, y0, x1, y1 = ex.bounds
            gx, gy = np.meshgrid(np.arange(x0, x1+D, D), np.arange(y0, y1+D, D))
            m = sh.contains_xy(ex, gx.ravel(), gy.ravel())
            if m.any():
                pts.append(np.c_[gx.ravel()[m], gy.ravel()[m], np.full(m.sum(), zf)])
    if not pts:
        return np.zeros((0, 3))
    b = np.concatenate(pts)
    p = (b-t)@np.linalg.inv(M).T
    k = np.all((p >= lo) & (p <= hi), 1)
    return p[k]


def bogie_pts(BO, name, off, ang, dz, dy):
    h, tl, left, _ = O.PLATE[name]
    xp, Y = O.GK["info"][h]["xp"], O.GK["info"][h]["Y"]
    Cn = np.array([xp, Y, G.ZP])
    lo = np.array([xp-7, Y-5, G.ZP-6]); hi = np.array([xp+7, Y+5, G.ZP+3])   # model frame (right hand, untilted) window
    M = MY if left else np.eye(3)
    # bed b = mirror?(m + C) + off  ->  model point m = mirror?(b - off) - C
    pts = samples(BO, (np.minimum(M@lo, M@hi), np.maximum(M@lo, M@hi)), t=np.array(off))
    m = pts@M.T-Cn
    a = m@G.rot_y(ang).T+Cn+np.array([0, 0, -dz])
    return a@M.T+np.array([0, dy, 0])


def key_boxes(h, left):
    xp, Y = O.GK["info"][h]["xp"], O.GK["info"][h]["Y"]
    cz = (G.ZP-HB-.05-.03, G.YOKE_Z+.01)
    bar = (np.array([xp-HB-.03, Y-F["inner"]-.05, G.ZP-HB-.03]), np.array([xp+HB+.03, Y+F["inner"]+.05, G.ZP+HB+.03]))
    # cheek inner faces deposit ~0.06 inboard of CAD (P5 stock: 0.720 vs 0.78): exempt the deposited face (inner - 0.10)
    yb = sorted((Y+(F["inner"]-.10), Y+(F["out_bed"]+.03))); yt = sorted((Y-(F["out_top"]+.03), Y-(F["inner"]-.10)))
    ch = [(np.array([xp-RC-.03, y0, cz[0]]), np.array([xp+RC+.03, y1, cz[1]])) for y0, y1 in (yb, yt)]
    bx = [bar]+ch
    if left:
        bx = [(lo*[1, -1, 1], hi*[1, -1, 1]) for lo, hi in bx]
        bx = [(np.minimum(a, b), np.maximum(a, b)) for a, b in bx]
    return bx


def inside(p, bx):
    return np.any([np.all((p >= lo) & (p <= hi), 1) for lo, hi in bx], 0)


def leg_pts(LE, name):
    h, tl, left, _ = O.PLATE[name]
    sg = -1 if left else 1
    xp, Y = O.GK["info"][h]["xp"], sg*O.GK["info"][h]["Y"]
    LR = np.array([[1, 0, 0], [0, 0, sg], [0, -sg, 0.]]); lt = np.array(P5L[name[:2]+"-leg"]["offset"])
    return samples(LE, (np.array([xp-8, Y-6, G.ZP-6]), np.array([xp+8, Y+6, G.ZP+9])), M=LR, t=lt)


def gap(a, b):
    if not len(a) or not len(b):
        return 9.
    return float(cKDTree(b).query(a, k=1, distance_upper_bound=3.)[0].min())


def seat(BO, LE, name, off, ang, legp):
    """dz from 9 deposited rays (stock vs stock, leg axis = aircraft z at the seat); dy = cheek centring."""
    h, tl, left, _ = O.PLATE[name]
    sg = -1 if left else 1
    xp, Y = O.GK["info"][h]["xp"], sg*O.GK["info"][h]["Y"]
    p0 = bogie_pts(BO, name, off, ang, 0., 0.)
    ds = []
    for dx in (-.3, 0, .3):
        for dyy in (-.45, 0, .45):
            r = .04
            bm = (np.abs(p0[:, 0]-xp-dx) < r) & (np.abs(p0[:, 1]-Y-dyy) < r) & (p0[:, 2] < G.ZP-HB+.3) & (p0[:, 2] > G.ZP-HB-.6)
            lm = (np.abs(legp[:, 0]-xp-dx) < r) & (np.abs(legp[:, 1]-Y-dyy) < r) & (np.abs(legp[:, 2]-(G.ZP-HB)) < .15)
            if bm.any() and lm.any():
                ds.append(legp[lm, 2].min()-p0[bm, 2].max())
    dz = -min(ds) if ds else None          # bogie moves down until its highest floor point is under the bar bottom
    # cheek centring at the bar height
    zb = (p0[:, 2] > G.ZP-HB+.2) & (p0[:, 2] < G.ZP+HB+.4) & (np.abs(p0[:, 0]-xp) < RC)
    ly = p0[zb & (np.abs(p0[:, 1]-Y) < F["inner"]+.2), 1]
    lz = (legp[:, 2] > G.ZP-HB+.2) & (legp[:, 2] < G.ZP+HB+.4) & (np.abs(legp[:, 0]-xp) < RC)
    cy = legp[lz, 1]
    try:
        cin = (cy[cy < Y-.3].max()+cy[cy > Y+.3].min())/2
        dy = cin-(ly.min()+ly.max())/2
    except ValueError:
        dy = 0.
    return dz, dy, len(ds)


def measure(BO, LE, BD, WI, name, off, ang, dz, dy, legp, bodyp, wingp, tag="", pen_only=False):
    h, tl, left, _ = O.PLATE[name]
    p = bogie_pts(BO, name, off, ang, dz, dy)
    bx = key_boxes(h, left)
    gl = None
    if not pen_only:
        lk = legp[~inside(legp, bx)]
        gl = gap(p, lk)
    # interference: bogie samples INSIDE the deposited leg stock (bead capsules, C03 stock()) and deeper than 0.02 from its surface
    near = np.all((p >= bx[0][0]-.1) & (p <= bx[0][1]+.1), 1) | inside(p, bx[1:])
    pen = 0
    if near.any():
        sg = -1 if left else 1
        LR = np.array([[1, 0, 0], [0, 0, sg], [0, -sg, 0.]]); lt = np.array(P5L[name[:2]+"-leg"]["offset"])
        q = p[near]
        ins = C.stock(LE, LR, lt, q.T.reshape(3, -1, 1, 1)).reshape(-1)
        if ins.any():
            dd = cKDTree(legp).query(q[ins], k=1)[0]
            pen = int((dd > .02).sum())
    if pen_only:
        return dict(bar_pen=pen)
    gb = gap(p, bodyp); gw = gap(p, wingp) if len(wingp) else 9.
    return dict(leg=gl, belly=gb, wing=gw, bar_pen=pen, n=len(p))


def main():
    fb = Path(sys.argv[1]).resolve()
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
    res, ok = {}, True
    names = ["WR-bogie-T", "WL-bogie-T", "BR-bogie-T", "BL-bogie-T"]
    cache = {}
    for n in names:
        h, tl, left, _ = O.PLATE[n]
        sg = -1 if left else 1
        xp, Y = O.GK["info"][h]["xp"], sg*O.GK["info"][h]["Y"]
        ang = info[n]["stop"]+g4[n]["tilt"]
        p0 = bogie_pts(BO, n, info[n]["offset"], ang, 0., 0.)
        win = (p0.min(0)-1.0, p0.max(0)+1.0)                     # obstacles only within 1 mm of the bogie (gates <= 0.5)
        print("G7-S2 %s bogie samples %d, window %s..%s" % (n, len(p0), win[0].round(2), win[1].round(2)), flush=True)
        LR = np.array([[1, 0, 0], [0, 0, sg], [0, -sg, 0.]]); lt = np.array(P5L[n[:2]+"-leg"]["offset"])
        legp = samples(LE, win, M=LR, t=lt)
        bodyp = C_body = samples(BD, win, M=C.AZ, t=p1t)
        if h == "WR":
            rr = np.array([[1, 0, 0], [0, 0, -sg], [0, 1, 0.]]); wr = rr.copy(); wr[2, 1] = sg
            wingp = samples(WI, win, M=wr, t=C.obj_lo(P1F, "Wing-"+n[1])-(vR@rr.T).min(0))
        else:
            wingp = np.zeros((0, 3))
        dz, dy, nr = seat(BO, LE, n, info[n]["offset"], ang, legp)
        # contact solve in Y: the lug rests where it does not enter the deposited cheeks (fork faces are asymmetric about Y);
        # smallest |shift| from the centred position with 0 samples > 0.02 inside the leg stock
        dy0 = dy
        pen0 = None
        for k in sorted(range(-15, 16), key=abs):
            q = measure(BO, LE, BD, WI, n, info[n]["offset"], ang, dz, dy0+.01*k, legp, bodyp, wingp, pen_only=True)
            print("G7-S2c %s Y search dy %+.3f: samples > 0.02 inside leg stock %d" % (n, dy0+.01*k, q["bar_pen"]), flush=True)
            if k == 0:
                pen0 = q["bar_pen"]
            if q["bar_pen"] == 0:
                dy = dy0+.01*k
                break
        r = measure(BO, LE, BD, WI, n, info[n]["offset"], ang, dz, dy, legp, bodyp, wingp)
        r["dy_centred"] = dy0; r["pen_centred"] = pen0
        r.update(angle=ang, dz=dz, dy=dy, rays=nr, legpts=len(legp), bodypts=len(bodyp), wingpts=len(wingp), stand_cad=g7[n]["stand"])
        o = r["leg"] >= .15 and r["belly"] >= .50 and r["wing"] >= .50 and r["bar_pen"] == 0 and nr >= 5
        r["ok"] = bool(o); ok &= o; res[n] = r
        cache[n] = (legp, bodyp, wingp, dz, dy)
        print("G7-S2 %s seat: angle %.3f, bar on deposited floor (%d rays) along-leg %+.4f, cheek-centred Y %+.4f | deposited gaps: leg (outside key) %.3f (>= 0.15), belly P1 %.3f (>= 0.50), wing P2 %s (>= 0.50), samples > 0.02 inside leg stock %d, stand CAD %.3f -> %s"
              % (n, ang, nr, -dz, dy, r["leg"], r["belly"], "%.3f" % r["wing"] if len(wingp) else "n/a", r["bar_pen"], g7[n]["stand"], "PASS" if o else "FAIL"), flush=True)
    for s in ("R", "L"):
        w, b = res[f"W{s}-bogie-T"]["angle"], res[f"B{s}-bogie-T"]["angle"]
        o = abs(w-18) <= 1 and abs(b-13.5) <= 1 and 3.5 <= w-b <= 5.5
        ok &= o
        print("G7-S2 seated angles %s: WLG %.3f BLG %.3f diff %.3f -> %s" % (s, w, b, w-b, "PASS" if o else "FAIL"), flush=True)
    # ---- controls
    c_ok = True
    n = "BR-bogie-T"; legp, bodyp, wingp, dz, dy = cache[n]
    r2k = O.R/"n6/o2/r2k"
    i15 = json.loads((r2k/"info.json").read_text()); i15.pop("_cost", None)
    B15 = C.layers(r2k/"bogies/sliced.3mf")
    c = measure(B15, LE, BD, WI, n, i15[n]["offset"], 13.5, 0., 0., legp, bodyp, wingp)
    bad = not (c["leg"] >= .15 and c["belly"] >= .50 and c["bar_pen"] == 0)
    print("CONTROL G7-S2 k15 BR-T pose on k15 P4 stock: leg %.3f belly %.3f bar pen %d -> %s" % (c["leg"], c["belly"], c["bar_pen"], "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"), flush=True); c_ok &= bad
    c = measure(BO, LE, BD, WI, n, info[n]["offset"], res[n]["angle"], dz-.15, dy, legp, bodyp, wingp)
    bad = not (c["leg"] >= .15 and c["belly"] >= .50 and c["bar_pen"] == 0)
    print("CONTROL G7-S2 BR-T pressed 0.15 up (bar into the notch floor): leg %.3f belly %.3f bar pen %d -> %s" % (c["leg"], c["belly"], c["bar_pen"], "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"), flush=True); c_ok &= bad
    w = res["WR-bogie-T"]["angle"]+4.70; b = res["BR-bogie-T"]["angle"]
    n = "WR-bogie-T"; legp, bodyp, wingp, dz, dy = cache[n]
    c = measure(BO, LE, BD, WI, n, info[n]["offset"], w, dz, dy, legp, bodyp, wingp)
    bad = not (abs(w-18) <= 1 and 3.5 <= w-b <= 5.5 and c["leg"] >= .15 and c["belly"] >= .5 and c["wing"] >= .5 and c["bar_pen"] == 0)
    print("CONTROL G7-S2 notch +4.70 on WR-T: angle %.2f diff %.2f leg %.3f -> %s" % (w, w-b, c["leg"], "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"), flush=True); c_ok &= bad
    w = b
    c = measure(BO, LE, BD, WI, n, info[n]["offset"], w, dz, dy, legp, bodyp, wingp)
    bad = not (abs(w-18) <= 1 and 3.5 <= w-b <= 5.5 and c["leg"] >= .15)
    print("CONTROL G7-S2 WR set at the BR angle %.2f: diff %.2f leg %.3f -> %s" % (w, w-b, c["leg"], "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"), flush=True); c_ok &= bad
    # A4 negative control: the fb3 BR-T deposit (pre-A4 lug) through the same seat + Y contact solve must FAIL
    for nn in ("BR-bogie-T", "BL-bogie-T"):
        print("G7-S2c %s centred (info): samples inside leg stock %d" % (nn, res[nn]["pen_centred"]), flush=True)
    f3 = fb.parent/"fb3"
    B3 = C.layers(f3/"bogies/sliced.3mf"); i3 = json.loads((f3/"info.json").read_text()); g43 = json.loads((f3/"g4f.json").read_text())["res"]
    n = "BR-bogie-T"; legp, bodyp, wingp, _, _ = cache[n]
    a3 = i3[n]["stop"]+g43[n]["tilt"]
    dz3, dy3, _ = seat(B3, LE, n, i3[n]["offset"], a3, legp)
    best = min((measure(B3, LE, BD, WI, n, i3[n]["offset"], a3, dz3, dy3+.01*k, legp, bodyp, wingp, pen_only=True)["bar_pen"], dy3+.01*k) for k in range(-15, 16))
    bad = best[0] > 0
    print("CONTROL G7-S2c A4: fb3 BR-T deposit (lug 1.40 to z 1.15), same seat + Y search +-0.15: min samples > 0.02 inside leg stock %d at dy %+.3f -> %s"
          % (best[0], best[1], "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"), flush=True); c_ok &= bad
    print("GATE G7-S2 (glued stand set, deposited stock, ruled seat)", "PASS" if ok else "FAIL", "|", "NEGATIVE CONTROL OK" if c_ok else "NEGATIVE CONTROL FAILED", flush=True)
    (fb/"g7s2c.json").write_text(json.dumps(dict(res=res, ok=bool(ok), controls_ok=bool(c_ok)), indent=1, default=float))
    sys.exit(0 if ok and c_ok else 1)


if __name__ == "__main__":
    main()
