"""N4 nose N-2/N-3/N-7: build the n4 leg (published track 2.06 rotor), N-G1 shape numbers, and per-feature fold
clearance vs P1 (U - published bay cutter), the closed doors (stowed) and the open fwd/aft doors over the whole fold.
usage: n4nose.py <tag> <features comma list: pist,boss,link,bar,brace> [nofold]"""
import sys; from pathlib import Path as _P; sys.path[:0] = [str(_P(__file__).resolve().parent), str(_P(__file__).resolve().parents[1])]
import json, time, shutil
import numpy as np
import c3_gear_nose as N
from c2_geometry import array_mesh
t0 = time.time()
tag, feats = sys.argv[1], sys.argv[2].split(",")
nofold = "nofold" in sys.argv
cfg = dict(N.N4_NOSE)
if "bossj" in feats: feats = [f if f != "bossj" else "boss" for f in feats]
if "pist" not in feats: cfg["pist"] = N.N2_PIST_LO
if "boss" not in feats: cfg["boss_r"] = None
for k in ("link", "bar", "brace"):
    if k not in feats:
        cfg[k] = None
        if k == "brace": cfg["knee"] = None
if "noknee" in feats: cfg["knee"] = None
if "bossj" in sys.argv[2].split(","): cfg["boss_at_bore"] = True
if "link030" in feats: cfg["link_r"] = .15  # control: 0.30 link
out = N.R/"n4/N"/f"n4-{tag}"; out.mkdir(parents=True, exist_ok=True)
src = N.R/"sg01-nose/n2-final"
leg, J, Bj = N.n2_leg(n4=cfg if "link" in feats or feats != ["pub"] else None)
N.save_mesh(out/"leg.npz", leg); shutil.copy(src/"rotor.npz", out/"rotor.npz")
pj = json.loads((src/"parts.json").read_text()); pj.update(J=J.tolist(), Bj=Bj.tolist(), n4=dict(tag=tag, feats=feats))
(out/"parts.json").write_text(json.dumps(pj, indent=1))
print(tag, feats, "leg vol %.3f bodies %d" % (leg.volume(), len(leg.decompose())), "[%.0fs]" % (time.time()-t0), flush=True)
res = dict(tag=tag, feats=feats, leg_vol=leg.volume(), bodies=len(leg.decompose()))
inst = leg.translate((0, 0, N.PIN_FIT))
# --- N-G1 ---
core_cfg = dict(cfg, link=None, bar=None, brace=None, knee=None)
st, zc, _ = N.n2_strut(n4=core_cfg) if feats != ["pub"] else N.n2_strut(links=False)
px = []
for z in np.arange(2.70, 3.801, .05):
    b = np.array(st.slice(float(z)).bounds()).reshape(2, 2)
    px.append((round(float(z), 2), round(float(b[1, 0]-b[0, 0]), 3), round(float(b[1, 1]-b[0, 1]), 3)))
res["piston_XY_z270_380"] = px
blk = st ^ N.box((10, -2, -1), (17, 2, 2.62))
v = np.asarray(blk.to_mesh().vert_properties)[:, :3]
res["boss"] = dict(R_max=float(np.hypot(v[:, 0]-N.N2_AXLE[0], v[:, 2]-N.N2_AXLE[2]).max()), zmin=float(v[:, 2].min()))
# x-z section at y=0 of the installed leg: holes = link window
xz = inst.rotate((-90, 0, 0))  # y -> -z ... slice at 0 gives (x, -?) ; use bounds of polygons
sec = xz.slice(0.)
import shapely as sh
polys = [sh.Polygon(np.asarray(p)) for p in sec.to_polygons() if len(p) > 2]
import functools
U_ = functools.reduce(lambda a, b: a.symmetric_difference(b), [p.buffer(0) for p in polys]) if polys else sh.Polygon()  # even-odd: hole contours stay holes
# rotate (-90 about x): (x,y,z) -> (x, z, -y); slice plane z'=0 is y=0 and coords are (x, z) directly
holes = []
for g in getattr(U_, "geoms", [U_]):
    for r in g.interiors:
        h = sh.Polygon(r)
        if h.area > .02: holes.append(h)
gap = []
for h in holes:
    b = h.bounds
    if b[0] < 13.6 or b[2] > 16: continue
    for z in np.arange(np.ceil(b[1]*20)/20, b[3], .05):
        ln = h.intersection(sh.LineString([(10, z), (17, z)]))
        if not ln.is_empty: gap.append((round(float(z), 2), round(float(ln.length), 3)))
res["link_window_gap_by_z"] = gap
res["link_window_max"] = max([g[1] for g in gap], default=0.)
res["link_window_z_ge040"] = [g[0] for g in gap if g[1] >= .40]
bb = np.array(inst.bounding_box()).reshape(2, 3)
fwd = inst ^ N.box((10, -2, 3.85), (16.5, 2, 4.55))
res["bar_xmin_z385_455"] = float(np.array(fwd.bounding_box())[0])
res["aft_xmax_z300_320"] = float(np.array((inst ^ N.box((10, -2, 3.0), (17, 2, 3.2))).bounding_box())[3])
print("N-G1", json.dumps({k: res[k] for k in ("boss", "link_window_max", "bar_xmin_z385_455", "aft_xmax_z300_320")}),
      "piston", [p for p in px if p[0] in (2.7, 3.0, 3.3, 3.5, 3.8)], "window>=0.40 z", res["link_window_z_ge040"][:1], res["link_window_z_ge040"][-1:], flush=True)
if nofold:
    (out/"n4nose.json").write_text(json.dumps(res, indent=1)); sys.exit()
# --- fold: new features only, leg frame ---
F = {}
for k in ("link", "bar", "brace"):
    if cfg.get(k):
        F[k] = N.n4_feature(cfg, k).translate((0, 0, -N.PIN_FIT))
        if k == "brace" and cfg.get("knee"): F[k] = F[k]+N.n4_feature(cfg, "knee").translate((0, 0, -N.PIN_FIT))
F["strut_below_hub"] = leg ^ N.box((-50, -5, -5), (50, 5, J[2]-N.HUB_R-.05))
U = N.n2_U_full(); cut = array_mesh(src/"n2-bay-cutter-nopins.npz"); body = U-cut
closed = N.union([array_mesh(src/f"door-{k}.npz") for k in ("stbd", "port")])
opn = {}
for t, f in (("fwd", N.N2A), ("aft", N.N2B)):
    D = N.n2a_doors(pin_x=None, f=f); a, A0, sg = D["ax"]["a"], D["ax"]["A0"], N.n2a_open_sign(D)
    op = N.place(D["door"], N.axis_turn(A0, a, sg*f["open"])); opn[t] = op+op.mirror((0, 1, 0))
print("bodies ready [%.0fs]" % (time.time()-t0), flush=True)
for k, m in F.items():
    w = dict(P1=(9., None), fwd_open=(9., None), aft_open=(9., None))
    for t in list(np.arange(0., N.FOLD, 2.))+[N.FOLD]:
        p = N.place(m, N.turn(J, t))
        ov = p ^ body; vv = 0. if ov.is_empty() else ov.volume()
        g = -vv if vv > 1e-9 else p.min_gap(body, 1.)
        if g < w["P1"][0]: w["P1"] = (g, float(t))
        for d in ("fwd", "aft"):
            g = p.min_gap(opn[d], 1.)
            if g < w[d+"_open"][0]: w[d+"_open"] = (g, float(t))
    w["closed_stowed"] = N.place(m, N.turn(J, N.FOLD)).min_gap(closed, 1.)
    res["fold_"+k] = w
    print("FOLD", k, "P1 raw %.3f at %s | fwd-open %.3f at %s | aft-open %.3f at %s | closed doors stowed %.3f (net = raw - 0.15, gate >= 0.15)" % (
        *w["P1"], *w["fwd_open"], *w["aft_open"], w["closed_stowed"]), "[%.0fs]" % (time.time()-t0), flush=True)
(out/"n4nose.json").write_text(json.dumps(res, indent=1))
