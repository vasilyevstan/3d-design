"""diagnostic for n6fb2_g7s2: where the BR-T / WR-T leg gap minimum and the bar-penetration samples sit (bar-centred coords)."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import n6fb2_g7s2 as S

fb = Path(sys.argv[1]).resolve()
g4 = json.loads((fb/"g4f.json").read_text())["res"]
info = json.loads((fb/"info.json").read_text()); info.pop("_cost", None)
res = json.loads((fb/"g7s2.json").read_text())["res"] if (fb/"g7s2.json").exists() else None
BO = S.C.layers(fb/"bogies/sliced.3mf"); LE = S.C.layers(S.P5F)
for n in ("BR-bogie-T",):
    h = S.O.PLATE[n][0]
    xp, Y = S.O.GK["info"][h]["xp"], S.O.GK["info"][h]["Y"]
    c = np.array([xp, Y, S.G.ZP])
    ang = info[n]["stop"]+g4[n]["tilt"]
    p0 = S.bogie_pts(BO, n, info[n]["offset"], ang, 0., 0.)
    win = (p0.min(0)-1.0, p0.max(0)+1.0)
    LR = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]]); lt = np.array(S.P5L[n[:2]+"-leg"]["offset"])
    legp = S.samples(LE, win, M=LR, t=lt)
    dz, dy, nr = S.seat(BO, LE, n, info[n]["offset"], ang, legp)
    p = S.bogie_pts(BO, n, info[n]["offset"], ang, dz, dy)
    bx = S.key_boxes(h, False)
    lk = legp[~S.inside(legp, bx)]
    d, i = cKDTree(lk).query(p, k=1, distance_upper_bound=.3)
    k = np.isfinite(d)
    o = np.argsort(d[k])[:3]
    print(n, "HB", S.HB, "RC", S.RC, "inner", S.F["inner"], "key boxes rel:", [((lo-c).round(3).tolist(), (hi-c).round(3).tolist()) for lo, hi in bx])
    print(" leg pts", len(legp), "outside key", len(lk), "bar-centred leg extents", (legp-c).min(0).round(3), (legp-c).max(0).round(3))
    for j in o:
        print("  gap %.3f bogie %s leg %s" % (d[k][j], (p[k][j]-c).round(3), (lk[i[k][j]]-c).round(3)))
    near = np.all((p >= bx[0][0]-.1) & (p <= bx[0][1]+.1), 1) | S.inside(p, bx[1:])
    q = p[near]; ins = S.C.stock(LE, LR, lt, q.T.reshape(3, -1, 1, 1)).reshape(-1)
    dd = cKDTree(legp).query(q[ins], k=1)[0]; deep = (q[ins]-c)[dd > .02]
    print(" DEEP", len(deep), "rel extents", deep.min(0).round(3) if len(deep) else None, deep.max(0).round(3) if len(deep) else None, "depth max", dd.max().round(3) if len(dd) else None)
    if len(deep):
        print("  y hist", np.histogram(deep[:, 1], bins=8)[1].round(2), np.histogram(deep[:, 1], bins=8)[0], " z hist", np.histogram(deep[:, 2], bins=6)[1].round(2), np.histogram(deep[:, 2], bins=6)[0])
    continue
    barin = legp[S.inside(legp, [bx[0]])]
    print(" bar stock extents rel", (barin.min(0)-c).round(3), (barin.max(0)-c).round(3))
    lo2, hi2 = barin.min(0)+.02, barin.max(0)-.02
    lo2[1], hi2[1] = bx[0][0][1]+.1, bx[0][1][1]-.1
    m = np.all((p >= lo2) & (p <= hi2), 1)
    q = p[m]-c
    print(" pen samples", m.sum(), "rel extents", q.min(0).round(3) if len(q) else None, q.max(0).round(3) if len(q) else None)
    # is the leg actually solid there? leg samples near the penetrating bogie points
    if len(q):
        dd = cKDTree(legp).query(p[m], k=1)[0]
        print(" pen samples nearest leg-surface distance min/median/max", dd.min().round(3), np.median(dd).round(3), dd.max().round(3))
