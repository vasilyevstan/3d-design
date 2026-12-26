"""air2 G-WALL-DEP (amend4 B20.3): deposited wall >= 0.45 under the closed-normal-band rule, read on the sliced plate.

Per layer (bed frame), near each pocket (crop = whole-void XY footprint + 2.5):
  D = union of the layer's extrusion capsules (width w), support features excluded (support is air for the part);
  gaps = crop - D, split into components;
  pocket air P = components overlapping the CAD void section (on mouth layers, where the pocket gap merges with the outside,
  the pocket part is the component within the void section + 0.25 and the rest is exterior);
  other air = components overlapping CAD air: EXTERIOR (outside the CAD body section's outer rings) or INTERNAL (CAD holes:
  chambers, stand socket, keel, other voids). Components in CAD material only (infill and inter-bead gaps) are not air.
Every air region is sampled (boundary 0.04 + interior grid 0.10) at its layer bottom and top Z (staircase deposit: adjacent layers
touch at the shared plane) and the 3D min distance pocket -> other air is read.
Closed band (B20.1, as the gear's CAD reader implements it): a pocket -> EXTERIOR read <= 0.52 (+0.001) is the band, not a wall.
INFO: the same exterior read with the band taken from the interpolated skin-normal height h_n <= 0.52 instead.
Every other pair binds: >= 0.45 PASS. Prints the min non-band wall and its neighbour per hand; also the mid-plane reading (INFO).
Controls (must read <= 0.50 and FAIL): --ctl K-DEPa (0.40-wide internal groove 0.40 from the pocket wall, all round, Z skin+1.2..
roof-0.5; K-B20a analog), K-DEPb (internal air 0.45 from the pocket wall, all round, 1.0..2.0 above the skin; K-B20b analog:
the skin inner surface thinned to 0.45).
usage: wall_dep.py PKL MODE(P1F|P2) VOIDDIR CADMESH[,CADMESH2] LABEL [--ctl K-DEPa|K-DEPb] [--n12-as-cand]"""
import sys, json, pickle, numpy as np, trimesh, shapely
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import unary_union
from scipy.spatial import cKDTree
from scipy.interpolate import griddata
A = sys.argv; PKL, MODE, VD, CADS, LAB = A[1], A[2], A[3], A[4].split(","), A[5]
CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
R, C = pickle.load(open(PKL, "rb"))
if "--n12-as-cand" in A: C = R
RR = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/"
BAND = 0.52; LIM = 0.45; SUPP = ("Support", "Support interface", "Support transition")
if MODE == "P1F":
    pl = json.load(open(RR + "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); OFF = np.array(pl["bed_offset"])
    HANDS = ("BR", "BL")
    def b2bed(h, b): return np.asarray(b) @ RB + OFF
    def bed2b(h, p): return (np.asarray(p) - OFF) @ RB.T
else:
    info = json.load(open(VD + "/pocket-info.json")); FR = info["frames"]
    TRN = {"WR": np.array([87.013256, 86.359835, 0]), "WL": np.array([87.013256, 145.723194, 0])}; HANDS = ("WR", "WL")
    def b2bed(h, b): return np.asarray(b) @ np.array(FR[h]["R"]).T + np.array(FR[h]["t"]) + TRN[h]
    def bed2b(h, p): return (np.asarray(p) - TRN[h] - np.array(FR[h]["t"])) @ np.array(FR[h]["R"])
VOID = {h: trimesh.load("%s/void-%s.stl" % (VD, h)) for h in HANDS}
cad = [trimesh.load(f) for f in CADS]
H = {}
for h in HANDS:
    vb = VOID[h].bounds; lo, hi = vb[0] - 6, vb[1] + 6
    parts = []
    for m in cad:
        k = np.all((m.triangles_center > lo) & (m.triangles_center < hi), axis=1)
        if k.any(): parts.append(m.submesh([np.nonzero(k)[0]], append=True))
    body = trimesh.util.concatenate(parts)
    # outer-skin height field (body frame, rays up from below; pocket footprint excluded and interpolated)
    gx, gy = np.meshgrid(np.arange(vb[0][0] - 5, vb[1][0] + 5.01, 0.2), np.arange(vb[0][1] - 5, vb[1][1] + 5.01, 0.2))
    org = np.c_[gx.ravel(), gy.ravel(), np.full(gx.size, vb[0][2] - 8)]
    loc, ri, _ = body.ray.intersects_location(org, np.tile([0, 0, 1.0], (len(org), 1)), multiple_hits=False)
    zf = np.full(len(org), np.nan); zf[ri] = loc[:, 2]
    foot = (org[:, 0] > vb[0][0] - 0.3) & (org[:, 0] < vb[1][0] + 0.3) & (org[:, 1] > vb[0][1] - 0.3) & (org[:, 1] < vb[1][1] + 0.3)
    good = ~np.isnan(zf) & ~foot
    full = trimesh.util.concatenate([m for m in cad if np.all(m.bounds[0] < hi) and np.all(m.bounds[1] > lo)])
    mb = full.copy(); M = np.eye(4); bed_o = b2bed(h, np.zeros(3)); M[:3, :3] = (b2bed(h, np.eye(3)) - bed_o).T; M[:3, 3] = bed_o; mb.apply_transform(M)
    vbed = VOID[h].copy(); vbed.apply_transform(M)
    H[h] = dict(org=org[good, :2], zf=zf[good], mesh=mb, void=vbed, vb=vb)
def skin_h(h, b):
    o, z = H[h]["org"], H[h]["zf"]; s = griddata(o, z, b[:, :2], method="linear"); e = 0.05
    zx = (griddata(o, z, b[:, :2] + [e, 0], method="linear") - griddata(o, z, b[:, :2] - [e, 0], method="linear")) / (2 * e)
    zy = (griddata(o, z, b[:, :2] + [0, e], method="linear") - griddata(o, z, b[:, :2] - [0, e], method="linear")) / (2 * e)
    return s, (b[:, 2] - s) / np.sqrt(1 + np.nan_to_num(zx) ** 2 + np.nan_to_num(zy) ** 2)
def sec(mesh, zb):
    s = mesh.section(plane_origin=[0, 0, zb], plane_normal=[0, 0, 1])
    if s is None: return Polygon(), Polygon()
    p2, _ = s.to_2D(to_2D=np.eye(4)); fill, mat = [], []
    for q in p2.polygons_full: fill.append(Polygon(q.exterior.coords).buffer(0)); mat.append(q.buffer(0))
    return unary_union(fill), unary_union(mat)
def geoms(g): return [q for q in getattr(g, "geoms", [g]) if not q.is_empty and q.area > 0]
def samp(g):
    out = []
    for q in geoms(g):
        for ring in [q.exterior] + list(q.interiors):
            L = ring.length; n = max(4, int(np.ceil(L / 0.04))); out.append(np.array([ring.interpolate(t * L).coords[0] for t in np.linspace(0, 1, n, endpoint=False)]))
        b = q.bounds; X, Y = np.meshgrid(np.arange(b[0], b[2], 0.10), np.arange(b[1], b[3], 0.10)); P = np.c_[X.ravel(), Y.ravel()]
        if len(P): out.append(P[shapely.contains_xy(q, P[:, 0], P[:, 1])])
    return np.vstack(out) if out else np.zeros((0, 2))
res = {}
for h in HANDS:
    Hh = H[h]; V = Hh["void"]; zlo, zhi = V.bounds[0][2], V.bounds[1][2]
    foot = unary_union([sec(V, z)[0] for z in np.linspace(zlo + 1e-3, zhi - 1e-3, 40)])
    crop = foot.buffer(2.5)
    PK, OT = [], []   # pocket samples (x,y,z, hband) ; other samples (x,y,z, is_ext)
    nl = 0
    for z in sorted(C):
        segs = C[z]; hl = segs[0][3]; zb, zt = z - hl, z; zm = z - hl / 2
        if zt < zlo - 1.3 or zb > zhi + 1.3: continue
        vs = unary_union([sec(V, q)[0] for q in (zb + 1e-3, zm, zt - 1e-3)])   # the void anywhere in the layer slab
        S_ = [s for s in segs if s[0] not in SUPP and LineString([s[4:6], s[6:8]]).intersects(crop)]
        D = unary_union([LineString([s[4:6], s[6:8]]).buffer(s[2] / 2, quad_segs=4) for s in S_]) if S_ else Polygon()
        fill, mat = sec(Hh["mesh"], zm); fill = fill.intersection(crop.buffer(1.0)); mat = mat.intersection(crop.buffer(1.0))
        ext_air = crop.difference(fill); hole_air = fill.difference(mat)
        # planted controls
        pl_int = Polygon(); pl_ext = Polygon()
        if CTL and not vs.is_empty:
            c_ = shapely.centroid(vs); cb = bed2b(h, [[c_.x, c_.y, zm]])[0]; sk, _ = skin_h(h, cb[None]); hz = cb[2] - sk[0]
            if CTL == "K-DEPa" and 1.2 <= hz and zm <= zhi - 0.5: pl_int = vs.buffer(0.80, join_style=2).difference(vs.buffer(0.40, join_style=2))
            if CTL == "K-DEPb" and 1.0 <= hz <= 2.0: pl_int = vs.buffer(1.05, join_style=2).difference(vs.buffer(0.45, join_style=2))
            pl_int = pl_int.intersection(mat.buffer(-0.20))   # keep the planted void inside the CAD material (not cut through the skin)
            D = D.difference(pl_int).difference(pl_ext)
        gaps = crop.difference(D)
        P_, O_ext, O_int, M_ = [], [], [], []
        for g in geoms(gaps):
            if not vs.is_empty and g.intersection(vs).area > 0.01:
                if not pl_int.is_empty and g.intersection(pl_int).area > 0.005:   # a planted void that breaks into the pocket: wall 0
                    O_int.append(g.intersection(pl_int)); g = g.difference(pl_int.buffer(1e-4))
                    if g.is_empty: continue
                    g = max(geoms(g), key=lambda q: q.intersection(vs).area)
                if g.difference(vs.buffer(0.25)).intersection(ext_air).area > 0.05: M_.append(g)   # mouth-merged: split by the skin below
                else: P_.append(g)
                continue
            ae, ai = g.intersection(ext_air).area, g.intersection(hole_air).area
            if g.intersection(pl_ext).area > 0.005: O_ext.append(g)
            elif g.intersection(pl_int).area > 0.005: O_int.append(g)
            elif ae >= ai and ae > 0.005: O_ext.append(g)
            elif ai > 0.005: O_int.append(g)
        nl += 1
        for zz in (zb, zt):
            for g in P_:
                p = samp(g)
                if len(p): PK.append(np.c_[p, np.full(len(p), zz), np.full(len(p), zm), np.full(len(p), -1.0)])
            for gi, g in enumerate(M_):   # mouth-merged gap: air above the CAD outer skin (or in the void section) is pocket, below it is exterior
                p = samp(g)
                if not len(p): continue
                _, hq = skin_h(h, bed2b(h, np.c_[p, np.full(len(p), zm)])); inv = shapely.contains_xy(vs.buffer(1e-6), p[:, 0], p[:, 1])
                ab = (np.nan_to_num(hq, nan=-1) > 0) | inv
                gid = nl * 1000.0 + gi   # same connected gap: pocket and exterior parts are joined by air, not walls
                PK.append(np.c_[p[ab], np.full(ab.sum(), zz), np.full(ab.sum(), zm), np.full(ab.sum(), gid)])
                OT.append(np.c_[p[~ab], np.full((~ab).sum(), zz), np.ones((~ab).sum()), np.full((~ab).sum(), zm), np.full((~ab).sum(), gid)])
            for lab, L in ((1, O_ext), (0, O_int)):
                for g in L:
                    p = samp(g)
                    if len(p): OT.append(np.c_[p, np.full(len(p), zz), np.full(len(p), lab), np.full(len(p), zm), np.full(len(p), -1.0)])
    PK = np.vstack(PK); OT = np.vstack(OT)
    _, hnm = skin_h(h, bed2b(h, np.c_[PK[:, :2], PK[:, 3]])); _, hns = skin_h(h, bed2b(h, PK[:, :3]))   # h_n at the mid-plane / at the sample's own z
    hn = hnm; band = ~(np.nan_to_num(hn, nan=-1) > BAND)
    out = {}
    for nm, zcol in (("staircase", 2), ("midplane", 4 if True else 3)):
        P3 = np.c_[PK[:, :2], PK[:, 2 if nm == "staircase" else 3]]
        O3 = np.c_[OT[:, :2], OT[:, 2 if nm == "staircase" else 4]]
        isx = OT[:, 3] == 1
        ti, te = cKDTree(O3[~isx]) if (~isx).any() else None, cKDTree(O3[isx]) if isx.any() else None
        di, ii = ti.query(P3) if ti else (np.full(len(P3), np.inf), np.zeros(len(P3), int))
        if te:
            gx_ = OT[isx][:, 5]; de = np.full(len(P3), np.inf); ie = np.zeros(len(P3), int)
            for kk in (64, 1024, 16384):
                todo = np.isinf(de)
                if not todo.any(): break
                dd, jj = te.query(P3[todo], k=min(kk, int(isx.sum())))
                dd = np.atleast_2d(dd); jj = np.atleast_2d(jj)
                same = (PK[todo][:, 4][:, None] >= 0) & (gx_[np.minimum(jj, len(gx_) - 1)] == PK[todo][:, 4][:, None])
                dd = np.where(same, np.inf, dd); a = np.argmin(dd, 1); de[todo] = dd[np.arange(len(a)), a]; ie[todo] = jj[np.arange(len(a)), a]
        else: de, ie = np.full(len(P3), np.inf), np.zeros(len(P3), int)
        de_b = np.where(de <= BAND + 1e-3, np.inf, de)          # closed band (B20.1, gear reader rule): outer-skin reads <= 0.52 are the band
        bnd_ = ~(np.nan_to_num(hns if nm == "staircase" else hnm, nan=-1) > BAND)
        hn_min = float(np.min(np.where(bnd_, np.inf, de)))     # INFO: band by the interpolated skin-normal height instead
        d = np.minimum(di, de_b); k = int(np.argmin(d))
        nb = O3[~isx][ii[k]] if di[k] <= de_b[k] else O3[isx][ie[k]]
        out[nm] = dict(min=float(d[k]), at=bed2b(h, P3[k][None])[0].round(3).tolist(), nb=bed2b(h, nb[None])[0].round(3).tolist(),
                       kind="internal air" if di[k] <= de_b[k] else "exterior (outside band)", hn=float(hn[k]),
                       band_min=float(np.min(de[band])) if band.any() else None, int_min=float(di.min()), hn_read=hn_min)
    res[h] = out
    print("%s %s layers %d pocket samples %d (band %d) other samples %d" % (LAB, h, nl, len(PK), int(band.sum()), len(OT)))
    for nm in ("staircase", "midplane"):
        o = out[nm]
        print("  %s %s min non-band wall %.3f at body %s (h_n %.3f) neighbour %s at %s; internal-air min %.3f; INFO band pocket->exterior min %s; INFO h_n-band exterior read %.3f" % (
            h, nm, o["min"], o["at"], o["hn"], o["kind"], o["nb"], o["int_min"], "%.3f" % o["band_min"] if o["band_min"] is not None else "-", o["hn_read"]))
ok = all(res[h]["staircase"]["min"] >= LIM for h in HANDS)
print("GATE G-WALL-DEP-B20 %s %s%s: %s (deposited, closed 0.52 normal band, staircase read, >= %.2f): %s" % (
    MODE, LAB, " (N12 as candidate)" if "--n12-as-cand" in A else "", "PASS" if ok else "FAIL", LIM, ", ".join("%s %.3f" % (h, res[h]["staircase"]["min"]) for h in HANDS)))
if CTL:
    good = all(res[h]["staircase"]["min"] <= 0.50 for h in HANDS) and not ok
    print("CONTROL %s -> %s (%s) %s" % (CTL, "FAIL" if not ok else "PASS", ", ".join("%s %.3f" % (h, res[h]["staircase"]["min"]) for h in HANDS),
                                         "NEGATIVE CONTROL OK" if good else "NEGATIVE CONTROL BROKEN"))
