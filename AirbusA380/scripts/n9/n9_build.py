"""N8 R1 tail build (ruling N8-lead-ruling.md section 1).  n8_build.py OUT [prot=0.90|0.60] [port_dia=0.85]
Body frame = Rz(-45deg)*bed.  Zones: X<266.5 from t1r2d (== N6 for X<231.9), cone 266.5..279 = N6 F1, G1 dome 279..281.40,
alloy tube 281.40..exit, bore ID 1.60 blind to floor = exit-2.25 (F1 white beyond the tube), port re-cut normal to N6 skin."""
import sys, json, math
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/scripts")
from t1_common import *
from t1_sect import section_hw
import manifold3d as md
import trimesh
OUT = Path(sys.argv[1]); (OUT/"stl").mkdir(parents=True, exist_ok=True)
V = dict(prot=1.05, port_dia=0.85, port_d=0.50, nth=384, dx=0.10, X0=279.00, XE=281.40, ZA=33.00, rt=1.30, ri=0.80, depth=2.25,
         cone_x=269.50, nobump=0, weld279=5e-4, sig=3.0, fourier=0, Xc=281.00, alloy=1)
for a in sys.argv[2:]:
    k, v = a.split("="); V[k] = float(v)
V["exit"] = V["XE"]+V["prot"]; V["floor"] = V["exit"]-V["depth"]
LOG = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
T2D = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/t1r2d")
M_B2BED = np.eye(4)[:3].copy(); M_B2BED[:3, :3] = RZ.T
def bodyv(v): return np.asarray(v, np.float64)@RZ.T
def B(m): return m.transform(M_B2BED)
def man(tri):
    v, inv = np.unique(np.asarray(tri, np.float32).reshape(-1, 3), axis=0, return_inverse=True)
    m = md.Manifold(md.Mesh(vert_properties=v, tri_verts=inv.reshape(-1, 3).astype(np.uint32)))
    assert m.status() == md.Error.NoError, m.status(); return m
def box(x0, x1, y0=-30, y1=30, z0=-5, z1=40.0):
    return B(md.Manifold.cube([x1-x0, y1-y0, z1-z0]).translate([x0, y0, z0]))
def tris_of(m):
    mm = m.to_mesh(); v = np.asarray(mm.vert_properties)[:, :3]; return v[np.asarray(mm.tri_verts)]
def loft_closed(rings, cap0=True, cap1=True):
    """rings (ns, nr, 3) body frame, outward ordering ccw seen from +X; returns Manifold (bed frame)."""
    R = np.asarray(rings, np.float64); ns, nr = R.shape[:2]; v = list(R.reshape(-1, 3)); f = []
    for i in range(ns-1):
        for k in range(nr):
            a, b = i*nr+k, i*nr+(k+1) % nr; c, d = a+nr, b+nr
            f += [[a, c, b], [b, c, d]]
    c0 = len(v); v.append(R[0].mean(0)); c1 = len(v); v.append(R[-1].mean(0))
    for k in range(nr):
        a, b = k, (k+1) % nr; f.append([c0, a, b])
        a, b = (ns-1)*nr+k, (ns-1)*nr+(k+1) % nr; f.append([c1, b, a])
    v = bodyv(np.array(v)) if False else np.array(v)@RZ          # body -> bed  (bed = body @ RZ)
    m = md.Manifold(md.Mesh(vert_properties=v.astype(np.float32), tri_verts=np.array(f, np.uint32)))
    if m.status() != md.Error.NoError or m.volume() < 0:
        f = [[a, c, b] for a, b, c in f]
        m = md.Manifold(md.Mesh(vert_properties=v.astype(np.float32), tri_verts=np.array(f, np.uint32)))
    assert m.status() == md.Error.NoError and m.volume() > 0, m.status(); return m

# ------------------------------------------------------------------ inputs
n6 = {n: read_stl(N6STL/(n+".stl")) for n in NAMES}
t2 = {n: read_stl(T2D/(n+".stl")) for n in NAMES}
TH = np.arange(int(V["nth"]))*(360.0/V["nth"]); THR = np.radians(TH)         # theta from +Y towards +Z, about (Y0, Z 33)
U = np.c_[np.cos(THR), np.sin(THR)]
n6b = bodyv(n6["Fuselage-1"].reshape(-1, 3)).reshape(-1, 3, 3)
n6c = n6b[(n6b[..., 0].max(1) > 260)]
def xsegs(X):
    t = n6c[(n6c[..., 0].min(1) <= X) & (n6c[..., 0].max(1) >= X)]; d = t[..., 0]-X; P = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        da, db = d[:, a], d[:, b]; m = (da*db < 0) | ((da == 0) & (db != 0))
        w = da/np.where(da-db == 0, 1, da-db); p = t[:, a]+(t[:, b]-t[:, a])*w[:, None]
        P.append(np.where(m[:, None], p, np.nan))
    P = np.stack(P, 1); ok = np.isfinite(P[..., 0]).sum(1) == 2
    Q = P[ok]; Q = np.array([q[np.isfinite(q[:, 0])][:2] for q in Q]); return Q[:, :, 1:]   # (n,2,[Y,Z])
def rays(X, ths):
    sg = xsegs(X); a = sg[:, 0]; b = sg[:, 1]-sg[:, 0]; o = np.array([0, V["ZA"]]); out = np.full(len(ths), np.nan)
    for i, t in enumerate(np.atleast_1d(ths)):
        u = np.array([math.cos(t), math.sin(t)]); den = u[0]*b[:, 1]-u[1]*b[:, 0]
        ao = a-o; s = (ao[:, 0]*b[:, 1]-ao[:, 1]*b[:, 0])/np.where(den == 0, np.nan, den)
        w = (ao[:, 0]*u[1]-ao[:, 1]*u[0])/np.where(den == 0, np.nan, den)
        k = (w >= -1e-9) & (w <= 1+1e-9) & (s > 0)
        if k.any(): out[i] = s[k].min()
    return out
def radius_at(X):
    r = rays(X, THR); assert np.isfinite(r).all(), X; return r
r0 = radius_at(V["X0"]); s0 = (radius_at(V["X0"]+0.05)-radius_at(V["X0"]-0.05))/0.10
L = V["XE"]-V["X0"]; A = (V["rt"]-r0-s0*L)/L**2
# N9 D: smoothed end. s0_ls = LS slope of N6 radius over X 278.60-279.00 (9 samples at 0.05); r0, s0_ls smoothed around the circumference
XS = np.arange(278.60, 279.0001, 0.05); RS = np.array([radius_at(x) for x in XS]); assert len(XS) == 9
xm = XS-XS.mean(); s0_ls = (xm[:, None]*(RS-RS.mean(0))).sum(0)/(xm*xm).sum()
def smooth(f):
    if V["fourier"] > 0:
        F = np.fft.rfft(f); F[int(V["fourier"])+1:] = 0; return np.fft.irfft(F, len(f))
    sg = V["sig"]; K = int(round(3*sg)); k = np.arange(-K, K+1); g = np.exp(-0.5*(k/sg)**2); g /= g.sum()
    return sum(g[i]*np.roll(f, -k[i]) for i in range(len(k)))
r0s, s0s = smooth(r0), smooth(s0_ls); As = (V["rt"]-r0s-s0s*L)/L**2
def rN9(t):
    u = t/L; w = 3*u*u-2*u**3; return (1-w)*(r0+s0*t+A*t*t)+w*(r0s+s0s*t+As*t*t)
say("N9 D: sigma %s fourier %s: s0_ls %.3f..%.3f, |r0s-r0| max %.4f, |s0s-s0| max %.4f" % (V["sig"], V["fourier"], s0_ls.min(), s0_ls.max(), np.abs(r0s-r0).max(), np.abs(s0s-s0).max()))
say("G1 N6 at X %.2f: r0 %.3f..%.3f (keel %.3f, crown %.3f, flanks %.3f/%.3f); s0 %.3f..%.3f (all<0: %s); a %.3f..%.3f" % (
    V["X0"], r0.min(), r0.max(), r0[288], r0[96], r0[0], r0[192], s0.min(), s0.max(), (s0 < 0).all(), A.min(), A.max()))
nst = int(math.ceil(L/V["dx"]-1e-9)); ts = np.linspace(0, L, nst+1)
rings = [np.c_[np.full(len(U), V["X0"]-0.10), U[:, 0]*r0, V["ZA"]+U[:, 1]*r0]]   # 0.10 overlap into N6 (inside: N6 is fuller fwd)
for t in ts:
    r = rN9(t)
    if t == ts[-1]: r = np.full(len(U), V["rt"])
    rings.append(np.c_[np.full(len(U), V["X0"]+t), U[:, 0]*r, V["ZA"]+U[:, 1]*r])
DOME = loft_closed(rings)
rmin = min(rN9(t).min() for t in ts)
say("G1 dome rings %d (dX %.4f), %d meridians, min r %.3f, vol %.3f" % (len(ts), ts[1]-ts[0], len(U), rmin, DOME.volume()))
V["r0"] = r0.tolist(); V["s0"] = s0.tolist(); V["r0s"] = r0s.tolist(); V["s0s"] = s0s.tolist()
# tube annulus (same theta set) X XE..exit, OD 2.60 / ID 1.60
def annulus(x0, x1, ro, ri):
    o = [np.c_[np.full(len(U), x), U[:, 0]*ro, V["ZA"]+U[:, 1]*ro] for x in (x0, x1)]
    return loft_closed(o)-loft_closed([np.c_[np.full(len(U), x), U[:, 0]*ri, V["ZA"]+U[:, 1]*ri] for x in (x0-0.5, x1+0.5)])
TUBE = annulus(V["XE"]-0.05, V["exit"], V["rt"], V["ri"])   # N9: 0.05 overlap into the dome tip (one part)
BORE = loft_closed([np.c_[np.full(len(U), x), U[:, 0]*V["ri"], V["ZA"]+U[:, 1]*V["ri"]] for x in (V["floor"], V["exit"]+1.0)])

# ------------------------------------------------------------------ F1
T1F, N1F = man(t2["Fuselage-1"]), man(n6["Fuselage-1"])
fwd = T1F ^ box(-50, V["cone_x"], -60, 60, -50, 200)
fin = T1F ^ box(V["cone_x"], 400, -60, 60, 40.0, 200)
cone = N1F ^ box(V["cone_x"], V["X0"], -60, 60, -50, 40.0)
say("F1 parts: fwd vol %.3f, fin(X>=%.1f,Z>40) vol %.4f, N6 cone vol %.3f, N6 aft of %.2f (Z<=40) vol %.4f" % (
    fwd.volume(), V["cone_x"], fin.volume(), cone.volume(), V["X0"], (N1F ^ box(V["X0"], 400, -60, 60, -50, 40)).volume()))
F1 = fwd+fin+cone+DOME
F1 = F1-BORE
# port: same (X, theta) centre as t1r2d, re-cut normal to the N6 skin, recess port_dia x port_d (white)
PX = 276.10; pY, pZ = -1.8302304590054514, 35.0
th = math.atan2(pZ-V["ZA"], pY)
def hit(X, th):
    r = rays(X, [th])[0]; return np.array([X, r*math.cos(th), V["ZA"]+r*math.sin(th)])
S = hit(PX, th); e = 0.03
gx = (hit(PX+e, th)-hit(PX-e, th))/(2*e); gt = (hit(PX, th+e/2)-hit(PX, th-e/2))/(e)
n_out = np.cross(gx, gt); n_out /= np.linalg.norm(n_out)
if n_out@np.array([0, math.cos(th), math.sin(th)]) < 0: n_out = -n_out
def along(r, d0, d1, seg=96):
    c = md.Manifold.cylinder(d1-d0, r, r, seg)
    zax = -n_out; xax = np.cross([1., 0, 0], zax); xax /= np.linalg.norm(xax); yax = np.cross(zax, xax)
    return B(c.transform(np.c_[np.c_[xax, yax, zax], S+zax*d0]))
F1 = F1-along(V["port_dia"]/2, -1.0, V["port_d"])
say("G4 port centre theta %.2f deg (t1r2d skin Y %.3f -> N6 skin Y %.3f Z %.3f, %.3f further out), normal %s, dia %.2f depth %.2f" % (
    math.degrees(th), pY, S[1], S[2], math.hypot(S[1], S[2]-33)-math.hypot(pY, pZ-33), np.round(n_out, 3), V["port_dia"], V["port_d"]))
V["port_skin"] = S.tolist(); V["port_normal"] = n_out.tolist()
# ------------------------------------------------------------------ F3: t1r2d stub (X<272) + tube
T3F = man(t2["Fuselage-3"]); stub = T3F ^ box(-50, 272.0, -60, 60, -50, 200)
say("F3 t1r2d stub vol %.4f (t1r2d total %.4f, N6 %.4f)" % (stub.volume(), T3F.volume(), man(n6["Fuselage-3"]).volume()))
F1 = F1+(TUBE-BORE)          # merge tube into the tail body, then split at the colour plane X_c
F1 = F1-BORE
if V["alloy"]:
    tip = F1 ^ box(V["Xc"], 400, -60, 60, -50, 40.0); F1 = F1 - box(V["Xc"], 400, -60, 60, -50, 40.0)
    F3 = stub+tip
    say("N9 N: alloy tip X>=%.2f vol %.4f (components %d); white F1 aft end X<%.2f" % (V["Xc"], tip.volume(), len(tip.decompose()), V["Xc"]))
else:
    F3 = stub; say("N9 V4: no alloy in the tail (white tube)")
F = {"Fuselage-1": F1, "Fuselage-3": F3}
for n in list(F):      # N9: drop zero-volume sheets left where coincident t1r2d/N6 faces meet at the zone plane
    cs = F[n].decompose(); keep = [c for c in cs if abs(c.volume()) > 1e-4]
    if len(keep) < len(cs): say("  %s dropped %d zero-volume sheet components (max |vol| %.2e)" % (n, len(cs)-len(keep), max(abs(c.volume()) for c in cs if abs(c.volume()) <= 1e-4)))
    F[n] = md.Manifold.compose(keep)
res = {}
for n in NAMES:
    if n in F:
        tri = tris_of(F[n]).astype(np.float32)
        deg = (tri[:, 0] == tri[:, 1]).all(1) | (tri[:, 1] == tri[:, 2]).all(1) | (tri[:, 2] == tri[:, 0]).all(1)
        if deg.any(): say("  %s dropped %d collapsed tris" % (n, deg.sum())); tri = tri[~deg]
        if n == "Fuselage-1" and V["weld279"] > 0:     # collapse sub-micron slivers where the 384-chord ring meets the N6 cut polygon
            from scipy.spatial import cKDTree
            from scipy.sparse import coo_matrix
            from scipy.sparse.csgraph import connected_components
            vv, inv = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True); inv = inv.ravel(); xb = bodyv(vv)[:, 0]
            band = np.nonzero(np.abs(xb-V["X0"]) < 0.01)[0]
            pr = cKDTree(vv[band].astype(np.float64)).query_pairs(V["weld279"], output_type="ndarray")
            g = coo_matrix((np.ones(len(pr)), (band[pr[:, 0]], band[pr[:, 1]])), shape=(len(vv), len(vv)))
            nc, lab = connected_components(g, directed=False); rep = np.zeros(nc, int); rep[lab[::-1]] = np.arange(len(vv))[::-1]
            tri = vv[rep[lab]][inv].reshape(-1, 3, 3)
            deg = (tri[:, 0] == tri[:, 1]).all(1) | (tri[:, 1] == tri[:, 2]).all(1) | (tri[:, 2] == tri[:, 0]).all(1); tri = tri[~deg]
            # cancel coincident opposite triangle pairs
            k = np.sort(np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)[1].reshape(-1, 3), 1)
            _, ii, cc = np.unique(k, axis=0, return_inverse=True, return_counts=True); dup = cc[ii.ravel()] > 1
            say("  F1 X%.2f seam weld %.0e: %d pairs, dropped %d collapsed, %d duplicate-pair tris" % (V["X0"], V["weld279"], len(pr), deg.sum(), dup.sum()))
            tri = tri[~dup]
    else:
        tri = t2[n]
    if n in F:
        cs = man(tri).decompose(); keep = [c for c in cs if abs(c.volume()) > 1e-4]
        if len(keep) < len(cs):
            tri = tris_of(md.Manifold.compose(keep)).astype(np.float32); say("  %s dropped %d zero-volume sheet components (zone-plane coincident faces)" % (n, len(cs)-len(keep)))
    write_stl(OUT/"stl"/(n+".stl"), tri)
    m = man(tri); res[n] = dict(tris=len(tri), vol=m.volume(), genus=m.genus(), comps=len(m.decompose()), sha=sha(OUT/"stl"/(n+".stl")))
    say("%s: tris %d vol %.4f genus %d components %d sha %s" % (n, len(tri), m.volume(), m.genus(), res[n]["comps"], res[n]["sha"][:16]))
    vb = bodyv(tri.reshape(-1, 3)); say("   body X %.3f..%.3f" % (vb[:, 0].min(), vb[:, 0].max()))
(OUT/"build.json").write_text(json.dumps(dict(variant=V, objects=res, log=LOG), indent=1))
say("BUILD DONE", OUT)
