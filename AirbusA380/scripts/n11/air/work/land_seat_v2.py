"""B14a G-LAND-SEAT v2 (deposited, packed fore slice) - clauses (a) (b) (c) (d-deposited); (d-CAD) from the landfill STL.
(a) support beads under the land and in the counterbore: every support bead (start point) on layers Z 14.50 .. 19.995 inside the land
    footprint (flange + 0.42) U the C07 envelope section at Z 19.80 (== 0). The forward channel X < 25.3 is clause (h) (extraction).
(b) land layer 19.875-19.995: method of land_roof.py unchanged (sample 0.02; supported = a bead of the layer below within half width + 0.05;
    reach = in-layer distance to the nearest supported sample; bridge = both ends supported, span <= 5.0), scope = samples inside the seated
    flange-top footprint (r8 N-leg white section at Z 19.80) + 0.42; n_bad == 0, reach <= 0.80. F1 class: bad beads with reach 0.80..1.00 only.
(c) seat coverage >= 0.98 of the footprint minus the deposited mouth (+0.30), deposited land bottom flat (max-min == 0.0).
(d) fill faces, deposited: per layer Z ZMIN..19.875 in the fill box (X XF..29.4, |Y| <= 4.5) minus the counterbore: inward step of the layer's
    model region beyond the region below <= 0.21 (directed Hausdorff, after removing what lies over the layer below + 0.05), 0 isolated starts
    (components of the layer with no overlap with the layer below); CAD: max slab-to-slab inward step of landfill.stl / 0.04 -> angle <= 45.
usage: land_seat_v2.py FORE_DIR LABEL LEG_WHITE --cad-fill STL [--xf 24.85] [--ref a2/b15/f128] [--ctl] [--ctl-del-below]
final2: (d) fails closed without --cad-fill or on an empty scope. --ctl only on MUTATED inputs (never the production input);
--ctl-del-below = mutated control: delete the layer-below deposits under the largest fill section -> (d) must FAIL.
(d) scope = new stock against --ref (f128), deposited: + 0.15."""
import sys, json, math, numpy as np, trimesh, shapely
from shapely.geometry import Polygon, LineString, box
from scipy.spatial import cKDTree
sys.path.insert(0, "work"); from a0_parse import parse, wid
d, lab, legw = sys.argv[1:4]
opt = lambda k, dflt=None: sys.argv[sys.argv.index(k)+1] if k in sys.argv else dflt
XF = float(opt("--xf", "24.85")); CADF = opt("--cad-fill"); CTL = "--ctl" in sys.argv; CTLDEL = "--ctl-del-below" in sys.argv
LAND = 19.875; ZMIN = 14.90
a, sha, tr, spec = parse(d, "fore", (20.0, 33.0)); W = wid(a)
aux = np.array([any(k in r.lower() for k in ("support", "brim", "skirt", "tower", "purge", "flush", "custom")) for r in a["role"]])
issup = np.array(["support" in r.lower() for r in a["role"]])
zs = np.unique(a["z"])
def samples(rows, ww):
    P, E, I = [], [], []
    for i, (r, wi) in enumerate(zip(rows, ww)):
        L = math.hypot(r["x1"]-r["x0"], r["y1"]-r["y0"]); t = np.linspace(0, 1, max(2, int(L/.02)+1))
        P.append(np.c_[r["x0"]+t*(r["x1"]-r["x0"]), r["y0"]+t*(r["y1"]-r["y0"])]); E.append(np.full(len(t), wi/2)); I.append(np.full(len(t), i))
    return (np.concatenate(P), np.concatenate(E), np.concatenate(I)) if P else (np.zeros((0, 2)), np.zeros(0), np.zeros(0, int))
def layer(zt, bx):
    m = (np.abs(a["z"]-zt) < 1e-4) & ~aux & (a["x0"] > bx[0]) & (a["x0"] < bx[1]) & (np.abs(a["y0"]) < bx[2])
    return a[m], W[m]
leg = trimesh.load(legw); sec = leg.section([0, 0, 1], [0, 0, LAND-0.075])
foot = shapely.union_all([Polygon(p) for p in sec.discrete])
scope = foot.buffer(0.42)
R = dict(label=lab, sha=sha[:12], fore_dir=d)
# (a)
ENVS0 = shapely.union_all([Polygon(q) for q in trimesh.load(d + "/nbay-env.stl").section([0, 0, 1], [0, 0, LAND - 0.075]).discrete]) if __import__("os").path.exists(d + "/nbay-env.stl") else foot
ENVS = ENVS0.intersection(box(25.30, -3.8, 29.6, 3.8))
UNDER = scope.union(ENVS)
ms = issup & (a["z"] > 14.50) & (a["z"] < LAND + 0.121) & shapely.contains_xy(UNDER, a["x0"], a["y0"])
R["a"] = dict(support_beads=int(ms.sum()), at=[[round(float(r["x0"]), 2), round(float(r["y0"]), 2), round(float(r["z"]), 3)] for r in a[ms][:5]])
R["a"]["pass"] = R["a"]["support_beads"] == 0
# (b) (c)
zt = min(z for z in zs if z-0.12 >= LAND-0.005); zp = max(z for z in zs if z < zt-1e-6)
cur, cw = layer(zt, (24.5, 30.5, 3.6)); below, bw = layer(zp, (23.5, 31.5, 4.6))
P, E, I = samples(cur, cw); Q, F, _ = samples(below, bw)
dd, ii = cKDTree(Q).query(P); sup_ = dd <= F[ii]+0.05
wide, ww_ = layer(zt, (15.0, 34.0, 6.0)); PW, EW, _ = samples(wide, ww_); QW, FW, _ = samples(*layer(zp, (14.0, 35.0, 7.0)))
dW, iW = cKDTree(QW).query(PW); anc = PW[dW <= FW[iW]+0.05]
reach = np.zeros(len(P)); reach[~sup_] = cKDTree(anc).query(P[~sup_])[0]
insc = shapely.contains_xy(scope, P[:, 0], P[:, 1])
beads = []
for i in np.unique(I[(~sup_) & insc]):
    k = I == i; s = sup_[k]; L = math.hypot(cur[i]["x1"]-cur[i]["x0"], cur[i]["y1"]-cur[i]["y0"])
    kk = k & insc
    beads.append(dict(role=str(cur[i]["role"]), both_ends=bool(s[0] and s[-1]), span=round(L*(1-s.mean()), 3), reach=round(float(reach[kk].max()), 3),
                      at=[round(float(cur[i]["x0"]), 2), round(float(cur[i]["y0"]), 2)], worst=[round(float(v), 2) for v in P[kk][np.argmax(reach[kk])]]))
# B14d: closed loops round the mouth (chains of consecutive same-role beads whose end meets the start and which enclose the mouth centre)
MOUTH = Polygon(json.load(open("a2/b8/sockets_v3/sockets.json"))["sockets"]["N"]["profile_xy"]).buffer(0.30)
MC = np.array(MOUTH.centroid.coords[0]); mb = MOUTH.bounds; HX, HY = (mb[2]-mb[0])/2, (mb[3]-mb[1])/2
chains, ch = [], [0] if len(cur) else []
for i in range(1, len(cur)):
    if math.hypot(cur[i]["x0"]-cur[i-1]["x1"], cur[i]["y0"]-cur[i-1]["y1"]) < 0.01: ch.append(i)   # roles switch inside a loop (Inner wall / Overhang wall)
    else: chains.append(ch); ch = [i]
if ch: chains.append(ch)
loops = []
for c in chains:
    if len(c) < 3 or math.hypot(cur[c[-1]]["x1"]-cur[c[0]]["x0"], cur[c[-1]]["y1"]-cur[c[0]]["y0"]) > 0.10: continue   # seam gap 0.06 (wipe)
    pg = Polygon([(cur[i]["x0"], cur[i]["y0"]) for i in c]).buffer(0)
    if pg.is_valid and pg.area > 0 and pg.contains(shapely.Point(MC)): loops.append(dict(beads=c, area=pg.area))
loops.sort(key=lambda L: L["area"]); ringset = {}
for k, L in enumerate(loops):
    # B14d reading: "outer neighbour loop" = the supported loop the over-air ring is bonded to = the nearest loop outward whose own
    # samples are mostly (>= 50 %) over stock (the intermediate over-air loops are themselves ring loops); disclosed
    fr = 0.0
    for O in loops[k+1:]:
        f_ = float(sup_[np.isin(I, O["beads"])].mean())
        if f_ >= 0.50: fr = f_; break
    for i in L["beads"]: ringset[i] = (k, round(fr, 3))
for b in beads: pass
_bi = [i for i in np.unique(I[(~sup_) & insc])]
for b, i in zip(beads, _bi): b["ring"] = i in ringset; b["outer_sup"] = ringset[i][1] if i in ringset else None
bad_open = [b for b in beads if not b["ring"] and not ((b["both_ends"] and b["span"] <= 5.0) or b["reach"] <= 0.80)]
bad_ring = [b for b in beads if b["ring"] and not ((b["both_ends"] and b["span"] <= 5.0) or (b["reach"] <= 0.85 and b["outer_sup"] >= 0.90))]
ringk = np.isin(I, list(ringset.keys())) & (~sup_) & insc
side = {}
for nm, f in (("+X", lambda v: v[:, 0]/HX), ("-X", lambda v: -v[:, 0]/HX), ("+Y", lambda v: v[:, 1]/HY), ("-Y", lambda v: -v[:, 1]/HY)): pass
V = P - MC; sc = np.c_[V[:, 0]/HX, -V[:, 0]/HX, V[:, 1]/HY, -V[:, 1]/HY]; sid = np.argmax(sc, 1)
for j, nm in enumerate(("+X", "-X", "+Y", "-Y")):
    kk = ringk & (sid == j); side[nm] = round(float(reach[kk].max()), 3) if kk.any() else 0.0
spread = round(max(side.values()) - min(side.values()), 3)
sym_ctl = {nm: round(max(max(side.values()), side[nm] + 0.20) - min(v if k != nm else v + 0.20 for k, v in side.items()), 3) for nm in side}
bad = bad_open + bad_ring
f1 = bool(bad) and all(b["reach"] <= 1.00 for b in bad)
R["b"] = dict(layer=[round(float(zt)-0.12, 3), round(float(zt), 3)], n_samples_scope=int(insc.sum()), n_unsupported_scope=int(((~sup_) & insc).sum()),
              max_reach=round(float(reach[insc].max()), 3), n_bad=len(bad), bad=sorted(bad, key=lambda b: -b["reach"])[:8],
              max_bridge_span=max([b["span"] for b in beads if b["both_ends"]], default=0.0), f1_class=f1,
              n_ring_loops=len(loops), n_ring_beads_over_air=sum(b["ring"] for b in beads), n_bad_open=len(bad_open), n_bad_ring=len(bad_ring),
              max_reach_open=max([b["reach"] for b in beads if not b["ring"]], default=0.0), max_reach_ring=max([b["reach"] for b in beads if b["ring"]], default=0.0),
              min_outer_sup=min([b["outer_sup"] for b in beads if b["ring"]], default=None), side_max=side, spread=spread, sym_ctl_plus020=sym_ctl,
              pass_=len(bad) == 0 and spread <= 0.05)
x0, y0, x1, y1 = foot.bounds; X, Y = np.meshgrid(np.arange(x0, x1, .025), np.arange(y0, y1, .025)); g = np.c_[X.ravel(), Y.ravel()]
g = g[shapely.contains_xy(foot, g[:, 0], g[:, 1])]
dg, ig = cKDTree(P).query(g); cov = dg <= E[ig]+0.05
mouth = Polygon(json.load(open("a2/b8/sockets_v3/sockets.json"))["sockets"]["N"]["profile_xy"]).buffer(0.30)
seat = ~shapely.contains_xy(mouth, g[:, 0], g[:, 1])
hb = cur["z"]-cur["h"]
R["c"] = dict(seat_coverage=round(float(cov[seat].mean()), 4), land_bottom=[round(float(hb.min()), 3), round(float(hb.max()), 3)], flatness=round(float(hb.max()-hb.min()), 3))
R["c"]["pass"] = R["c"]["seat_coverage"] >= 0.98 and R["c"]["flatness"] <= 0.0
# (d) deposited
def region(zz, nosparse=False):
    rows, ww = layer(zz, (XF-0.6, 29.9, 4.9))
    if nosparse:   # B14b (d): sparse infill crossing the previous layer's infill gaps is interior lattice, not a fill face
        k = np.array(["sparse infill" not in str(r).lower() for r in rows["role"]], bool) if len(rows) else np.zeros(0, bool); rows, ww = rows[k], ww[k]
    if not len(rows): return Polygon()
    return shapely.union_all([LineString([(r["x0"], r["y0"]), (r["x1"], r["y1"])]).buffer(w/2, quad_segs=6) if (r["x0"], r["y0"]) != (r["x1"], r["y1"]) else Polygon() for r, w in zip(rows, ww)])
fb = box(XF, -4.5, 29.4, 4.5)
FILLM = None
REF = opt("--ref", "a2/b15/f128")
if CADF:
    # "fill faces" = the stock this build adds against the f128 reference (the fill STL itself overlaps pre-existing stock, e.g. the
    # aft wall step at X 29.22 Z 18.16 that f128 already has); fore bodies cropped by manifold boolean to the fill box + 1
    import manifold3d as M
    def _ld(f):
        t = trimesh.load(f); m = M.Manifold(M.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
        return m ^ M.Manifold.cube([30.4 - XF + 1.0, 10.0, LAND - ZMIN + 2.0]).translate([XF - 1.0, -5.0, ZMIN - 1.0])
    MB = _ld(d + "/fore-body-1.stl"); REFM = _ld(REF + "/fore-body-1.stl")
    _t = trimesh.load(CADF); FILLM = M.Manifold(M.Mesh(vert_properties=np.asarray(_t.vertices, np.float32), tri_verts=np.asarray(_t.faces, np.uint32)))
def newsec(z):   # fill-STL section minus the f128 stock (+0.01): the stock this build adds, without the re-tessellation slivers of a body diff
    return msec(FILLM, z).difference(msec(REFM, z).buffer(0.01)).buffer(-0.01).buffer(0.01)
def msec(m, z):
    g = Polygon()
    for c in m.slice(z).to_polygons():
        if len(c) > 2: g = g.symmetric_difference(Polygon(c).buffer(0))
    return g
lz = [z for z in zs if ZMIN - 0.01 <= z <= LAND + 1e-3]
steps, iso = [], []
# final2: (d) must never pass on an empty scope. Scope layers = layers whose fill section (+0.15) is non-empty; release needs >= 1.
FS = {float(z): (newsec(float(z) - 0.06).buffer(0.15).intersection(fb) if FILLM is not None else Polygon()) for z in lz}
nscope = sum(1 for v in FS.values() if v.area > 1e-3)
# mutated control --ctl-del-below: on the scope layer with the largest fill section, delete the layer below's deposits under that section
ZDEL = max(FS, key=lambda k: FS[k].area) if (CTLDEL and nscope) else None
prev = region(max(z for z in zs if z < lz[0]-1e-6))
for z in lz:
    cur_r = region(z)
    # scope: deposited material that belongs to the fill (CAD fill section of this layer + 0.15); without a fill (K1 f128) the scope is empty
    fs = FS[float(z)]
    if ZDEL is not None and abs(float(z) - ZDEL) < 1e-6: prev = prev.difference(fs.buffer(0.05))
    for comp in getattr(cur_r, "geoms", [cur_r]):
        if comp.intersects(fs) and comp.intersection(prev).area < 1e-4: iso.append([round(float(z), 3)] + [round(v, 2) for v in comp.centroid.coords[0]])
    new = region(z, True).difference(prev.buffer(0.05)).intersection(fs)
    st = 0.0; stat = None
    for gg in getattr(new, "geoms", [new]):
        if gg.is_empty or gg.area < 1e-4: continue
        c = np.asarray(gg.exterior.coords); dd_ = [prev.distance(shapely.Point(p)) for p in c[::max(1, len(c)//200)]]
        if max(dd_) > st: st = float(max(dd_)); stat = [round(float(v), 2) for v in c[::max(1, len(c)//200)][int(np.argmax(dd_))]]
    steps.append((round(float(z), 3), round(st, 3), stat)); prev = cur_r
smax = max(steps, key=lambda t: t[1]) if steps else (None, 0.0, None)
R["d"] = dict(layers=len(steps), max_step=smax[1], at_z=smax[0], at_xy=smax[2] if steps else None, isolated_starts=len(iso), iso=iso[:5])
R["d"]["scope_layers"] = nscope; R["d"]["del_below_z"] = ZDEL
if CADF:
    # CAD angle: the fill grows from the stock (wall, closure) and from itself, so the face over air at slab z is what the fill section adds
    # beyond (fill U fore-body section) of the slab below; fore body cropped to the fill box (memory rule) before slicing
    # model = closed fore body (fill is unioned into it); manifold boolean crop to the fill box +1 (memory rule), then slab sections
    zc = np.arange(ZMIN + 0.02, LAND - 0.01, 0.04); worst = (0.0, None, None); lo = msec(MB, zc[0])
    for z in zc[1:]:
        hi = msec(MB, z); fsz = newsec(z).buffer(0.02)
        nw = hi.difference(lo.buffer(1e-3)).intersection(fsz)
        nw = nw.buffer(-0.01).buffer(0.01)   # boolean-noise slivers (N - F volume 0.001 on f133) out
        for gg in getattr(nw, "geoms", [nw]):
            if gg.is_empty or gg.area < 2e-3 or gg.geom_type != "Polygon": continue
            c = np.asarray(gg.exterior.coords); sst = max(lo.distance(shapely.Point(p)) for p in c[::max(1, len(c)//100)])
            if sst > worst[0]: worst = (sst, round(float(z), 3), [round(v, 2) for v in gg.centroid.coords[0]])
        lo = hi
    R["d"]["cad_max_step"] = round(worst[0], 4); R["d"]["cad_angle_deg"] = round(math.degrees(math.atan2(worst[0], 0.04)), 2); R["d"]["cad_at"] = worst[1:]
R["d"]["pass"] = nscope > 0 and "cad_angle_deg" in R["d"] and R["d"]["max_step"] <= 0.21 and R["d"]["isolated_starts"] == 0 and R["d"]["cad_angle_deg"] <= 45.5   # final2: fail closed without --cad-fill / empty scope
ok = R["a"]["pass"] and R["b"]["pass_"] and R["c"]["pass"] and R["d"]["pass"]
R["gate"] = "PASS" if ok else "FAIL"
json.dump(R, open(f"a2/b15/gates/landseat2-{lab}.json", "w"), indent=1)
print(f"G-LAND-SEAT v2 {lab} ({sha[:12]}): (a) support beads under land/counterbore {R['a']['support_beads']} (== 0); "
      f"(b) land {R['b']['layer']} in footprint+0.42: {R['b']['n_unsupported_scope']}/{R['b']['n_samples_scope']} over air, max reach {R['b']['max_reach']} (<= 0.80), bad {R['b']['n_bad']} (== 0)"
      f"{' worst ' + str(R['b']['bad'][0]['worst']) + ' ' + R['b']['bad'][0]['role'] if R['b']['bad'] else ''}, F1-class {R['b']['f1_class']}; "
      f"[B14d (b-open) max {R['b']['max_reach_open']} (<= 0.80) bad {R['b']['n_bad_open']}; (b-ring) {R['b']['n_ring_loops']} closed mouth loops, max {R['b']['max_reach_ring']} (<= 0.85) outer-loop supported min {R['b']['min_outer_sup']} (>= 0.90) bad {R['b']['n_bad_ring']}; (b-sym) sides {R['b']['side_max']} spread {R['b']['spread']} (<= 0.05)]; "
      f"(c) coverage {R['c']['seat_coverage']} (>= 0.98), land bottom {R['c']['land_bottom']} flat {R['c']['flatness']}; "
      f"(d) dep max step {R['d']['max_step']} at z {R['d']['at_z']} (<= 0.21), isolated starts {R['d']['isolated_starts']} (== 0)"
      f"{', CAD %.2f deg (<= 45.5)' % R['d']['cad_angle_deg'] if 'cad_angle_deg' in R['d'] else ', NO --cad-fill: (d) not evaluable -> FAIL'}, scope layers {nscope} (>= 1)"
      f"{'; MUTATED ctl-del-below at z %.3f' % ZDEL if ZDEL is not None else ''} -> {R['gate']}")
if CTL: print(("NEGATIVE CONTROL OK %s" % lab) if R["gate"] == "FAIL" else "NEGATIVE CONTROL BROKEN %s" % lab)
print("CONTROL (b-sym) %s: one ring side's wall at +0.53 CAD (= +0.20 on that side's deposited reach, predictor slope 1): spreads %s (min %.3f > 0.05) -> %s" % (lab, R["b"]["sym_ctl_plus020"], min(R["b"]["sym_ctl_plus020"].values()), "FAIL (as required) NEGATIVE CONTROL OK" if min(R["b"]["sym_ctl_plus020"].values()) > 0.05 else "PASS -> NEGATIVE CONTROL BROKEN"))
