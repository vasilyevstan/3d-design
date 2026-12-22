"""Locate the fb4 BR/BL-T G7-S2c penetration (diagnostic, no gate). Uses the g7s2c pose (dz, dy) from fb4/g7s2c.json.
Reports samples > 0.02 inside the deposited leg stock: aircraft frame rel. bar centre (xp, Y, ZP), bogie frame (untilted,
rel. bar centre: z >= +0.70 = lug above bar top), which leg key box (bar / cheek+Y / cheek-Y), depth = dist to leg surface."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import n6fb2_g7s2c_a4 as A
O, C, G = A.O, A.C, A.G

fb = Path(sys.argv[1]).resolve()
r = json.loads((fb/"g7s2c.json").read_text())["res"]
g4 = json.loads((fb/"g4f.json").read_text())["res"]
info = json.loads((fb/"info.json").read_text()); info.pop("_cost", None)
BO = C.layers(fb/"bogies/sliced.3mf"); LE = C.layers(A.P5F)
out = {}
for n in ("BR-bogie-T", "BL-bogie-T"):
    h, tl, left, _ = O.PLATE[n]
    sg = -1 if left else 1
    xp, Y = O.GK["info"][h]["xp"], sg*O.GK["info"][h]["Y"]
    ang = info[n]["stop"]+g4[n]["tilt"]
    p = A.bogie_pts(BO, n, info[n]["offset"], ang, r[n]["dz"], r[n]["dy"])
    win = (p.min(0)-1.0, p.max(0)+1.0)
    LR = np.array([[1, 0, 0], [0, 0, sg], [0, -sg, 0.]]); lt = np.array(A.P5L[n[:2]+"-leg"]["offset"])
    legp = A.samples(LE, win, M=LR, t=lt)
    bx = A.key_boxes(h, left)
    near = np.all((p >= bx[0][0]-.1) & (p <= bx[0][1]+.1), 1) | A.inside(p, bx[1:])
    q = p[near]
    ins = C.stock(LE, LR, lt, q.T.reshape(3, -1, 1, 1)).reshape(-1)
    q = q[ins]; dd = cKDTree(legp).query(q, k=1)[0]
    m = dd > .02; q, dd = q[m], dd[m]
    Cn = np.array([xp, Y, G.ZP])
    rel = q-Cn
    # bogie frame: undo dy, dz, tilt (mirror Y for left so +Y = outboard-consistent with the right hand)
    M = A.MY if left else np.eye(3)
    b = (q-np.array([0, r[n]["dy"], 0]))@M.T
    b = b-Cn*np.array([1, sg, 1])@M.T if False else b
    bm = b-np.array([xp, abs(Y), G.ZP])+np.array([0, 0, r[n]["dz"]])
    bm = bm@G.rot_y(-ang).T
    box = ["bar" if np.all((x >= bx[0][0]) & (x <= bx[0][1])) else ("cheek+Y" if A.inside(x[None], [bx[1]])[0] else
           ("cheek-Y" if A.inside(x[None], [bx[2]])[0] else "outside-key")) for x in q]
    kinds = {k: box.count(k) for k in set(box)}
    o = dict(n=int(len(q)), depth_max=float(dd.max()) if len(q) else 0, depth_med=float(np.median(dd)) if len(q) else 0,
             air_rel_min=rel.min(0).round(3).tolist(), air_rel_max=rel.max(0).round(3).tolist(),
             bogie_rel_min=bm.min(0).round(3).tolist(), bogie_rel_max=bm.max(0).round(3).tolist(),
             air_abs_min=q.min(0).round(3).tolist(), air_abs_max=q.max(0).round(3).tolist(), leg_box=kinds,
             lug_above_bar_top=int((bm[:, 2] >= .70).sum()))
    out[n] = o
    print(n, json.dumps(o), flush=True)
(fb/"penloc.json").write_text(json.dumps(out, indent=1))
