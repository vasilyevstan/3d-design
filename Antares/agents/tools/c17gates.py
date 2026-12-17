"""c17 gates on the built mesh (first-hit rays through a BVH of every rendered mesh, glass and the shadow floor excluded;
the c15gates / c16slot ray model).
G2 (ruling c17 R2): photo-side two-sided outline over the nose window u300-700. The model silhouette is ray-cast at 0.5 px
over u250-760 v930-1480, contoured (compare._contours) and judged against the traced `outline` (closed, densified 0.5 px)
in both directions, the packet's drop boxes excluded (front mud flap u395-550 v1350-1432, front arch u590-1055 v1100-1440)
and model contour within 2 px of the cast box ignored. mm = px x the camera's finished mm/px at the worst sample.
Gate: max <= 0.50 fin.
G3 (ruling c17 R3): photo-front near (car right) lamp lens: per u column (1 px) the topmost and bottommost first hit on the
lens objects (R headlamp, R indicator) against the traced `lamp_opening_R` top and bottom runs, over the lens's outer two
thirds (u1650-2068; bottom to u2000, the wiper arm crosses it beyond). |dz| = |dv| / (px per finished mm of z at the hit).
Gate: max |dz| <= 0.50 fin. Witness: the inner-arc trace (u >= 2178) two-sided distance, and S1 the black surround's width
under the lens (first hits on R lamp surround directly under the lens bottom, per column) and beside the inner arc.
  blender -b <blend> --python c17gates.py -- <out.json>   (casts the rays, writes <out.json>.raw.npz / .raw.json)
  python3 c17gates.py <out.json>                          (judges them; Blender's Python has no scipy)"""
import sys, json, re
from pathlib import Path
import numpy as np
T0 = Path(__file__).resolve().parent; sys.path.insert(0, str(T0)); import compare as C
REF = T0.parent / "ref"
LENS = ("R headlamp", "R indicator"); SUR = "R lamp surround"
U0, U1, V0, V1, st = 250, 760, 930, 1480, .5
ps = json.load(open(REF / "cameras/photo-side.json")); pf = json.load(open(REF / "cameras/photo-front.json"))
def pxmm(cam, p, ax):
    q = np.array(p, float); dq = np.zeros(3); dq[ax] = .05
    a = C.project(cam, np.array([q - dq, q + dq]))[0]; return float(np.linalg.norm(a[1] - a[0]) / .1)
try:
    import bpy
except ImportError:
    bpy = None
if bpy is not None:
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    out = sys.argv[sys.argv.index("--") + 1]
    dg = bpy.context.evaluated_depsgraph_get()
    V, F, OWN = [], [], []
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.hide_render or "shadow floor" in o.name.lower() or o.name.lower().endswith("glass"): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
        b = len(V); V += [M @ v.co for v in me.vertices]; F += [tuple(i + b for i in t.vertices) for t in me.loop_triangles]
        OWN += [o.name] * len(me.loop_triangles); e.to_mesh_clear()
    B = BVHTree.FromPolygons(V, F, epsilon=0.0)
    # G2 silhouette without the wheels: the traced outline excludes them (line_map photo-side/outline)
    WH = re.compile(r"(?i)tyre|rim lip|perforated wheel face|wheel nuts|brake disc|disc hat")
    k = [i for i, n in enumerate(OWN) if not WH.search(n)]; BW = BVHTree.FromPolygons(V, [F[i] for i in k], epsilon=0.0)
    def first(cam, u, v):
        o, d = C.cam_ray(cam, (u, v)); h = B.ray_cast(Vector(o), Vector(d))
        return (OWN[h[2]], np.array(h[0])) if h[0] is not None else (None, None)
    us, vs = np.arange(U0, U1, st), np.arange(V0, V1, st)
    mask = np.zeros((len(vs), len(us)), bool); xyz = np.full((len(vs), len(us), 3), np.nan, np.float32)
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            o, d = C.cam_ray(ps, (u + st / 2, v + st / 2)); h = BW.ray_cast(Vector(o), Vector(d))
            if h[0] is not None: mask[j, i] = True; xyz[j, i] = np.array(h[0])
    cols, names = [], {}
    for u in range(1640, 2300):
        vv = np.arange(1240, 1530, .25); hs = [first(pf, u + .5, v) for v in vv]
        for h in hs: names[str(h[0])] = names.get(str(h[0]), 0) + 1
        li = [i for i, h in enumerate(hs) if h[0] in LENS]
        if not li: cols.append({"u": u, "lens": False}); continue
        t, b = li[0], li[-1]
        c = {"u": u, "lens": True, "top_v": float(vv[t]), "bot_v": float(vv[b]), "top_xyz": hs[t][1].tolist(), "bot_xyz": hs[b][1].tolist()}
        s = 0
        while b + 1 + s < len(hs) and hs[b + 1 + s][0] == SUR: s += 1
        c["surround_below_px"] = s * .25; c["below_first"] = hs[b + 1 + s][0] if b + 1 + s < len(hs) else None
        cols.append(c)
    last = [c for c in cols if c["lens"]][-1]; side = []
    for v in np.arange(last["top_v"] + 3, last["bot_v"] - 3, 2.0):
        uu = np.arange(last["u"] - 40, last["u"] + 80, .25); hs = [first(pf, u, v) for u in uu]
        li = [i for i, h in enumerate(hs) if h[0] in LENS]
        if not li: continue
        s = 0
        while li[-1] + 1 + s < len(hs) and hs[li[-1] + 1 + s][0] == SUR: s += 1
        side.append({"v": float(v), "lens_end_u": float(uu[li[-1]]), "surround_px": s * .25})
    np.savez_compressed(out + ".raw.npz", mask=mask, xyz=xyz)
    json.dump({"cols": cols, "side": side, "names": names}, open(out + ".raw.json", "w"))
    print("C17GATES rays cast ->", out + ".raw.*; now: python3 c17gates.py", out)
    sys.exit(0)
from scipy.spatial import cKDTree
out = sys.argv[1]; Z = np.load(out + ".raw.npz"); mask, xyz = Z["mask"], Z["xyz"]; RJ = json.load(open(out + ".raw.json"))
cols, side, names = RJ["cols"], RJ["side"], RJ["names"]
for c in cols:
    if c["lens"]: c["top_pxmm"], c["bot_pxmm"] = pxmm(pf, c["top_xyz"], 2), pxmm(pf, c["bot_xyz"], 2)
def first(cam, u, v):   # G2 worst-sample lookup: the nearest hit pixel of the cast mask
    j, i = int(round((v - V0) / st - .5)), int(round((u - U0) / st - .5)); best = None
    for dj in range(-3, 4):
        for di in range(-3, 4):
            jj, ii = j + dj, i + di
            if 0 <= jj < mask.shape[0] and 0 <= ii < mask.shape[1] and mask[jj, ii]:
                d = dj * dj + di * di
                if best is None or d < best[0]: best = (d, xyz[jj, ii])
    return ("hit", np.array(best[1], float)) if best else (None, None)
R = {}
# ---------------------------------------------------------------- G2
cont, _ = C._contours(mask)
DROP = [((395, 550), (1350, 1432)), ((590, 1055), (1100, 1440))]
def keep(P):
    k = (P[:, 0] >= 300) & (P[:, 0] <= 700)
    for (a, b), (c, d) in DROP: k &= ~((P[:, 0] >= a) & (P[:, 0] <= b) & (P[:, 1] >= c) & (P[:, 1] <= d))
    return k
M = []
for L in cont:
    uv = np.column_stack([U0 + L[:, 0] * st, V0 + L[:, 1] * st]); M.append(C.densify(uv, .25))
M = np.vstack(M)
inner = (M[:, 0] > U0 + 2) & (M[:, 0] < U1 - 2) & (M[:, 1] > V0 + 2) & (M[:, 1] < V1 - 2)
T = np.array(json.load(open(REF / "lines/photo-side.json"))["lines"]["outline"]["pts"], float)
Td = C.densify(T, .5, True); Tk = Td[keep(Td)]; Mk = M[keep(M) & inner]
d1, i1 = cKDTree(M[inner]).query(Tk); d2, i2 = cKDTree(C.densify(T, .1, True)).query(Mk)
w1, w2 = int(np.argmax(d1)), int(np.argmax(d2))
worst_uv = Tk[w1] if d1[w1] >= d2[w2] else Mk[w2]; dpx = float(max(d1.max(), d2.max()))
hit = first(ps, *(M[inner][i1[w1]] if d1[w1] >= d2[w2] else Mk[w2]))
mm = 1.0 / C.px_scale(ps) if hit[1] is None else 1.0 / np.mean([pxmm(ps, hit[1], 0), pxmm(ps, hit[1], 2)])
g2 = {"max_px": dpx, "p95_px": float(max(np.percentile(d1, 95), np.percentile(d2, 95))), "mm_per_px": mm,
      "max_mm": dpx * mm, "p95_mm": float(max(np.percentile(d1, 95), np.percentile(d2, 95))) * mm,
      "trace_to_model_max_mm": float(d1.max()) * mm, "model_to_trace_max_mm": float(d2.max()) * mm,
      "worst_uv": [round(float(c), 1) for c in worst_uv], "worst_on": "trace" if d1[w1] >= d2[w2] else "model",
      "worst_xyz": None if hit[1] is None else [round(float(c), 3) for c in hit[1]], "worst_obj": hit[0],
      "samples": [int(len(Tk)), int(len(Mk))]}
# per-run profile: the worst distance per 20 px of u
g2["by_u"] = {f"{a}-{a+20}": round(float(max([0] + list(d1[(Tk[:, 0] >= a) & (Tk[:, 0] < a + 20)]) + list(d2[(Mk[:, 0] >= a) & (Mk[:, 0] < a + 20)]))) * mm, 3)
              for a in range(300, 700, 20)}
g2["PASS"] = g2["max_mm"] <= .50
R["G2"] = g2
print("C17 G2 photo-side outline u300-700: max %.3f mm (%.2f px), p95 %.3f mm; worst on %s at uv %s xyz %s (%s) -> %s"
      % (g2["max_mm"], dpx, g2["p95_mm"], g2["worst_on"], g2["worst_uv"], g2["worst_xyz"], hit[0], "PASS" if g2["PASS"] else "FAIL"))
print("C17 G2 by u:", g2["by_u"])
for a_ in range(300, 700, 20):
    s1 = (Tk[:, 0] >= a_) & (Tk[:, 0] < a_ + 20); s2 = (Mk[:, 0] >= a_) & (Mk[:, 0] < a_ + 20)
    t_ = (float(d1[s1].max()), Tk[s1][int(np.argmax(d1[s1]))].round(1).tolist()) if s1.any() else (0, None)
    m_ = (float(d2[s2].max()), Mk[s2][int(np.argmax(d2[s2]))].round(1).tolist()) if s2.any() else (0, None)
    g2.setdefault("by_u_where", {})[a_] = {"trace": [round(t_[0] * mm, 3), t_[1]], "model": [round(m_[0] * mm, 3), m_[1]]}
print("C17 G2 where:", g2["by_u_where"])
# ---------------------------------------------------------------- G3 / S1
TL = np.array(json.load(open(REF / "lines/photo-front.json"))["lines"]["lamp_opening_R"]["pts"], float)
top_run, bot_run = TL[0:7], TL[10:17][::-1]   # 1624..2178 over the top; 1626..2277 under the bottom
def tr_v(run, u):
    r = run[np.argsort(run[:, 0])]; return float(np.interp(u, r[:, 0], r[:, 1]))
OUT0, OUT1 = 1650, 1624 + 2 / 3 * (2290 - 1624)
rows = []
for c in cols:
    if not c["lens"] or not (OUT0 <= c["u"] <= OUT1): continue
    dt = (c["top_v"] - tr_v(top_run, c["u"])) / c["top_pxmm"]
    db = (c["bot_v"] - tr_v(bot_run, c["u"])) / c["bot_pxmm"] if c["u"] < 2000 else None
    rows.append((c["u"], dt, db))
mt = max(abs(r[1]) for r in rows); mb = max(abs(r[2]) for r in rows if r[2] is not None)
wt = max(rows, key=lambda r: abs(r[1])); wb = max((r for r in rows if r[2] is not None), key=lambda r: abs(r[2]))
g3 = {"u_range": [OUT0, OUT1], "columns": len(rows), "missing_lens_columns": [c["u"] for c in cols if not c["lens"] and OUT0 <= c["u"] <= OUT1],
      "top_max_mm": mt, "top_worst": [wt[0], round(wt[1], 3)], "top_mean_mm": float(np.mean([r[1] for r in rows])),
      "bottom_max_mm": mb, "bottom_worst": [wb[0], round(wb[2], 3)], "bottom_mean_mm": float(np.mean([r[2] for r in rows if r[2] is not None])),
      "sign": "dz > 0: the model edge is below the photo's (v larger)",
      "profile": {u: [round(dt, 3), None if db is None else round(db, 3)] for u, dt, db in rows if u % 40 == 10}}
g3["max_mm"] = max(mt, mb); g3["PASS"] = g3["max_mm"] <= .50
# inner-arc witness: model lens contour (column ends) vs the traced inner arc, u >= 2178, two-sided in px -> mm
arcT = C.densify(TL[6:11], .25); mpts = []
for c in cols:
    if c["lens"] and c["u"] >= 2150: mpts += [(c["u"] + .5, c["top_v"]), (c["u"] + .5, c["bot_v"])]
last = [c for c in cols if c["lens"]][-1]
mpts += [(last["u"] + .5, v) for v in np.arange(last["top_v"], last["bot_v"], .5)]
mpts = np.array(mpts); mk = mpts[mpts[:, 0] >= 2178]
a1, _ = cKDTree(C.densify(mpts[np.argsort(mpts[:, 0])], .25)).query(arcT); a2, _ = cKDTree(arcT).query(mk) if len(mk) else (np.array([0.]), None)
mm_f = 1.0 / np.mean([c["top_pxmm"] for c in cols if c["lens"]])
g3["inner_arc"] = {"max_mm": float(max(a1.max(), a2.max())) * mm_f, "p95_mm": float(max(np.percentile(a1, 95), np.percentile(a2, 95))) * mm_f,
                   "model_last_lens_u": last["u"], "mm_per_px": mm_f}
sb = [c["surround_below_px"] / c["bot_pxmm"] for c in cols if c["lens"] and c["surround_below_px"] > 0]
g3["S1_surround_below"] = {"columns": len(sb), "median_mm": float(np.median(sb)) if sb else None,
                           "min_mm": float(min(sb)) if sb else None, "max_mm": float(max(sb)) if sb else None,
                           "median_px": float(np.median([c["surround_below_px"] for c in cols if c["lens"] and c["surround_below_px"] > 0])) if sb else None}
side = [r["surround_px"] for r in side]
g3["S1_surround_inner_side_px"] = {"rows": len(side), "median_px": float(np.median(side)) if side else None,
                                   "median_mm": float(np.median(side)) * mm_f if side else None}
g3["first_hit_names"] = {str(k): v for k, v in sorted(names.items(), key=lambda kv: -kv[1])[:15]}
R["G3"] = g3
print("C17 G3 photo-front near lens u%.0f-%.0f: top max |dz| %.3f (worst u%d %+.3f, mean %+.3f), bottom max |dz| %.3f (worst u%d %+.3f, mean %+.3f) -> %s"
      % (OUT0, OUT1, mt, wt[0], wt[1], g3["top_mean_mm"], mb, wb[0], wb[2], g3["bottom_mean_mm"], "PASS" if g3["PASS"] else "FAIL"))
print("C17 G3 inner-arc witness: max %.3f mm, p95 %.3f mm (model lens ends at u%d)" % (g3["inner_arc"]["max_mm"], g3["inner_arc"]["p95_mm"], last["u"]))
print("C17 S1 surround width: under the lens median %s mm (%s px; %d columns, %s-%s mm), beside the inner arc median %s px (%s mm)"
      % (g3["S1_surround_below"]["median_mm"], g3["S1_surround_below"]["median_px"], len(sb), g3["S1_surround_below"]["min_mm"],
         g3["S1_surround_below"]["max_mm"], g3["S1_surround_inner_side_px"]["median_px"], g3["S1_surround_inner_side_px"]["median_mm"]))
print("C17 G3 first hits:", g3["first_hit_names"])
json.dump(R, open(out, "w"), indent=1, default=float)
