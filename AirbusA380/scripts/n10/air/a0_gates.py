"""N10 A0 gates on deposits. usage: a0_gates.py FORE_DIR AFT_DIR LABEL [--wedge-datum X]"""
import sys, json, numpy as np, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from a0_parse import parse, sample
from shapely.geometry import Polygon, Point
import shapely
FD, AD, LAB = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
WD = float(sys.argv[sys.argv.index("--wedge-datum")+1]) if "--wedge-datum" in sys.argv else None
XC = 263.584
res = dict(label=LAB)
def load(d, part, win):
    a, h, tr, spec = parse(d, part, win)
    m = re.findall(r'transform="([^"]*)"', open(d/("%s.3mf" % part), "rb").read().decode("latin1")) if False else None
    return a, h, tr, spec
fa, fh, ftr, fspec = parse(FD, "fore", (XC-20, XC+1) if WD is None else (WD-3, WD+3))
res["fore_sha256"] = fh; res["fore_items"] = ftr
P = sample(fa)
if WD is None:
    aa, ah, atr, aspec = parse(AD, "aft", (XC-14, XC+20)); res["aft_sha256"] = ah; res["aft_items"] = atr
    Q = sample(aa)
# columns
L_, Z_, H_, T_, AX_, X_, Y_, W_, UX_, UY_ = range(10)
def lines(s): print(s); res.setdefault("lines", []).append(s)

if WD is not None:
    # ---- W-EDGE control: datum plane at WD on the fore deposits (charcoal = T1), both sides of the datum
    c = P[(P[:, T_] == 1) & (P[:, AX_] == 0)]
    fwd = c[c[:, X_] < WD]; aftc = c[c[:, X_] >= WD]
    d1 = WD-(fwd[:, X_]+fwd[:, W_]/2).max() if len(fwd) else 99; d2 = (aftc[:, X_]-aftc[:, W_]/2).min()-WD if len(aftc) else 99
    v = min(d1, d2); ok = v >= .60
    lines("W-EDGE datum X %.3f: charcoal deposit edge to cut fwd %.3f aft %.3f min %.3f (>= 0.60) -> %s" % (WD, d1, d2, v, "PASS" if ok else "FAIL"))
    res["wedge"] = dict(datum=WD, fwd=d1, aft=d2, min=v, pass_=bool(ok))
    json.dump(res, open(FD/("gates-%s.json" % LAB), "w"), indent=1); sys.exit(0)

fs, as_ = fspec, aspec
pocket = Polygon(fs["pocket_poly_yz"]); male = Polygon(as_["male_poly_yz"])
Pm = P[P[:, AX_] == 0]; Qm = Q[Q[:, AX_] == 0]
fz0 = -fs["place"]["fore"]["bed_offset"][2]; az0 = -as_["place"]["aft"]["bed_offset"][2]
lines("registration: fore items %s ; aft items %s" % (ftr, atr))
# ---------------- W-EDGE on the candidate (charcoal T1, both parts)
c1 = Pm[(Pm[:, T_] == 1)]; c2 = Qm[(Qm[:, T_] == 1)]
d1 = XC-(c1[:, X_]+c1[:, W_]/2).max(); d2 = (c2[:, X_]-c2[:, W_]/2).min()-XC
res["wedge"] = dict(fwd=d1, aft=d2, min=min(d1, d2))
lines("W-EDGE cut X %.3f: charcoal deposit edge to cut fore %.3f aft %.3f min %.3f (>= 0.60) -> %s" % (XC, d1, d2, min(d1, d2), "PASS" if min(d1, d2) >= .6 else "FAIL"))

# ---------------- face planes (gap, axis): outermost perimeter bead along the face per (layer, 0.4 y-bin), shoulder only
def face(S, side):
    sel = (np.abs(S[:, UY_]) > .9) & (np.abs(S[:, X_]-XC) < .8)
    F = S[sel]; zc = F[:, Z_]-F[:, H_]/2
    inkey = shapely.contains_xy(pocket.buffer(1.0), F[:, Y_], zc)   # joint interior: 1.0 around the pocket (bead-and-a-half junction band)
    keyzone = pocket.buffer(1.0)
    e = F[:, X_]+side*F[:, W_]/2
    rows = []
    for L in np.unique(F[:, L_]):
        m = F[:, L_] == L; f = F[m]; ee = e[m]
        ylo, yhi = f[:, Y_].min()+.6, f[:, Y_].max()-.6           # drop the rounded corners at the skin
        b = np.floor(f[:, Y_]/.4)
        for k in np.unique(b):
            q = (b == k) & (k*.4 > ylo) & ((k+1)*.4 < yhi)          # whole bin inside the trimmed face
            if keyzone.intersects(shapely.box(k*.4, f[0, Z_]-f[0, H_], (k+1)*.4, f[0, Z_])): continue   # whole bin outside the joint interior
            if q.any():
                v = ee[q].max() if side > 0 else ee[q].min()
                rows.append((f[0, Z_]-f[0, H_]/2, (k+.5)*.4, v))
    return np.array(rows)
Ff = face(Pm, +1); Fa = face(Qm, -1)
def fit(R):
    A = np.c_[np.ones(len(R)), R[:, 1], R[:, 0]]; co, *_ = np.linalg.lstsq(A, R[:, 2], rcond=None); return co, A
cf, Af = fit(Ff); ca, Aa = fit(Fa)
nf = np.array([1, -cf[1], -cf[2]]); na = np.array([1, -ca[1], -ca[2]])
ang = np.degrees(np.arccos(np.dot(nf, na)/np.linalg.norm(nf)/np.linalg.norm(na)))
# seated: faces touch at their most proud bead; gap = recess of fore + recess of aft at the same (z, y-bin)
gf = Ff[:, 2].max()-Ff[:, 2]; ga = Fa[:, 2]-Fa[:, 2].min()
from scipy.interpolate import griddata
gaf = griddata(Fa[:, :2], ga, Ff[:, :2], method="nearest")
gap = gf+gaf
res["seam_gap"] = dict(max=float(gap.max()), p99=float(np.percentile(gap, 99)), at=Ff[np.argmax(gap)].tolist(), fore_recess_max=float(gf.max()), aft_recess_max=float(ga.max()),
                       face_fore_rms=float(np.std(Ff[:, 2]-Af@cf)), face_aft_rms=float(np.std(Fa[:, 2]-Aa@ca)), n=len(Ff))
res["axis_deg"] = float(ang)
# ---------------- skin step: outer deposit edge at x = XC-0.3 (fore) and XC+0.3 (aft), minus the CAD skin taper between those planes
import trimesh
def cad_edge(stl, x):
    m = trimesh.load(stl); sec = m.section([1, 0, 0], [x, 0, 0]); pl, _ = sec.to_planar(to_2D=np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -x], [0, 0, 0, 1.]]))
    return shapely.union_all([shapely.Polygon(p) for p in pl.polygons_full]) if hasattr(pl, "polygons_full") else None
def ext_y(poly, z, sg):
    ln = shapely.LineString([(-40, z), (40, z)]); it = poly.boundary.intersection(ln)
    c = shapely.get_coordinates(it)
    return (c[:, 0].max() if sg > 0 else c[:, 0].min()) if len(c) else np.nan
cadF = cad_edge(FD/"fore-body-1.stl", XC-.3); cadA = cad_edge(AD/"aft-body-1.stl", XC+.3)
def dep_edge(S, x):
    out = {}
    s = S[np.abs(S[:, X_]-x) < .03]
    for L in np.unique(s[:, L_]):
        q = s[s[:, L_] == L]; z = q[0, Z_]-q[0, H_]/2
        for sg in (1, -1):
            r = q[sg*q[:, Y_] > 0]
            if len(r): k = np.argmax(sg*r[:, Y_]+r[:, W_]/2); out[(round(z, 4), sg)] = r[k, Y_]+sg*r[k, W_]/2
    return out
eF = dep_edge(Pm, XC-.3); eA = dep_edge(Qm, XC+.3)
steps = []
for sg in (1, -1):
    za_ = np.array(sorted(z for z, s_ in eA if s_ == sg)); ya_ = np.array([eA[(z, sg)] for z in za_])
    zf_ = np.array(sorted(z for z, s_ in eF if s_ == sg)); yf_ = np.array([eF[(z, sg)] for z in zf_])
    for i, z in enumerate(zf_):
        if z < za_.min() or z > za_.max() or i == 0 or i == len(zf_)-1: continue
        taper = ext_y(cadF, z, sg)-ext_y(cadA, z, sg)
        if np.isnan(taper): continue
        dydz = (yf_[i+1]-yf_[i-1])/(zf_[i+1]-zf_[i-1]); n = 1/np.sqrt(1+dydz**2)
        dy = yf_[i]-np.interp(z, za_, ya_)-taper; steps.append((sg, z, dy, abs(dy)*n, n))
st = np.array(steps)
# crown and keel: top/bottom deposit z near y=0 at the same planes, minus the CAD difference
def zext(S, x, top):
    s = S[(np.abs(S[:, X_]-x) < .3) & (np.abs(S[:, Y_]) < 1.0)]
    return s[:, Z_].max() if top else (s[:, Z_]-s[:, H_]).min()
def cadz(poly, top):
    c = shapely.get_coordinates(poly.boundary.intersection(shapely.LineString([(0, -10), (0, 200)])))
    return c[:, 1].max() if top else c[:, 1].min()
crown = (zext(Pm, XC-.3, True)-zext(Qm, XC+.3, True))-(cadz(cadF, True)-cadz(cadA, True))
keel = (zext(Pm, XC-.3, False)-zext(Qm, XC+.3, False))-(cadz(cadF, False)-cadz(cadA, False))
res["skin_steps_signed"] = st.tolist()
res["skin_step"] = dict(max=float(max(st[:, 3].max(), abs(crown), abs(keel))), sides_max=float(st[:, 3].max()), sides_p99=float(np.percentile(st[:, 3], 99)),
                        at=st[np.argmax(st[:, 3])].tolist(), crown=float(crown), keel=float(keel), n=len(st))
# ---------------- deposited key clearance (side, floor, roof, chamfer) in the engagement band
def section(S, x0, x1, inside):
    """per layer z-mid: boundary points of the key region: for receiver the innermost deposit edges, for the male the outermost"""
    s = S[(S[:, X_] > x0) & (S[:, X_] < x1)]
    pts = []
    for L in np.unique(s[:, L_]):
        q = s[s[:, L_] == L]; z = q[0, Z_]-q[0, H_]/2; hh = q[0, H_]
        if inside:   # receiver: deposits whose bead lies within 3 mm of the pocket -> nearest edges to the pocket centreline per side
            near = shapely.distance(pocket, shapely.points(np.c_[q[:, Y_], np.full(len(q), z)])) < 3
            r = q[near]
            if len(r) == 0: continue
            for sg in (1, -1):
                rr = r[sg*r[:, Y_] > 0]
                if len(rr): k = np.argmin(sg*rr[:, Y_]-rr[:, W_]/2); pts.append((sg, z, hh, rr[k, Y_]-sg*rr[k, W_]/2))
        else:
            for sg in (1, -1):
                rr = q[sg*q[:, Y_] >= 0]
                if len(rr): k = np.argmax(sg*rr[:, Y_]+rr[:, W_]/2); pts.append((sg, z, hh, rr[k, Y_]+sg*rr[k, W_]/2))
    return np.array(pts)
rec = section(Pm, XC-11.5, XC-1.0, True)
mal = section(Qm, XC-11.5, XC-1.0, False)
# fore pocket layers: rows where the receiver free span exists (pocket z range); male layers: those with male deposits
cl = []
for sg in (1, -1):
    r = rec[rec[:, 0] == sg]; m = mal[mal[:, 0] == sg]
    m = m[np.argsort(m[:, 1])]
    for z, hh, yr in r[:, 1:]:
        if z < m[:, 1].min() or z > m[:, 1].max(): continue
        ym = np.interp(z, m[:, 1], m[:, 3])
        # local wall slope -> normal clearance (roof/chamfer at 45 deg)
        i = np.searchsorted(m[:, 1], z); i = min(max(i, 1), len(m)-1)
        dydz = (m[i, 3]-m[i-1, 3])/max(m[i, 1]-m[i-1, 1], 1e-6); n = 1/np.sqrt(1+dydz**2)
        cl.append((sg, z, sg*(yr-ym)*n))
cl = np.array(cl)
# exclude the glue-groove band and the apex layers where the gable narrows below 2 bead widths
gz = as_["groove"]["z_centre"]; apex = max(p[1] for p in as_["male_poly_yz"])
ok = (np.abs(cl[:, 1]-gz) > .45) & (cl[:, 1] < apex-1.0) & (cl[:, 1] > min(p[1] for p in as_["male_poly_yz"])+.2)
c = cl[ok]
# floor: receiver floor top vs male underside
recfloor = Pm[(Pm[:, X_] > XC-11.5) & (Pm[:, X_] < XC-1) & (np.abs(Pm[:, Y_]) < 5)]
zfl = recfloor[recfloor[:, Z_] < 26][:, Z_].max()
malb = Qm[(Qm[:, X_] > XC-11.5) & (Qm[:, X_] < XC-1) & (np.abs(Qm[:, Y_]) < 5)]
zmb = (malb[:, Z_]-malb[:, H_]).min()
res["key_clearance"] = dict(min=float(c[:, 2].min()), max=float(c[:, 2].max()), n=int(len(c)), floor=float(zmb-zfl),
                            worst=c[np.argmin(c[:, 2])].tolist(), widest=c[np.argmax(c[:, 2])].tolist())
# ---------------- receiver support: support deposits inside the pocket prism
sup = P[(P[:, AX_] == 1) & (P[:, X_] > XC-12.6) & (P[:, X_] < XC)]
insup = shapely.contains_xy(pocket, sup[:, Y_], sup[:, Z_]-sup[:, H_]/2) if len(sup) else np.zeros(0, bool)
res["receiver_support_points"] = int(insup.sum())
# ---------------- J-STOCK: deposit-section distance between key boundary and outer skin, fore (receiver band) and aft (male root)
def stock(S, x0, x1, keypts):
    s = S[(S[:, X_] > x0) & (S[:, X_] < x1)]
    outer = []
    for L in np.unique(s[:, L_]):
        q = s[s[:, L_] == L]; z = q[0, Z_]-q[0, H_]/2
        for sg in (1, -1):
            rr = q[sg*q[:, Y_] >= 0]
            if len(rr): k = np.argmax(sg*rr[:, Y_]+rr[:, W_]/2); outer.append((rr[k, Y_]+sg*rr[k, W_]/2, z))
    outer = np.array(outer)
    # top/bottom of the section: highest and lowest layer edges across Y
    zs = np.unique(np.round(s[:, Z_], 4)); top = s[np.isclose(s[:, Z_], zs.max())]; bot = s[np.isclose(s[:, Z_], zs.min())]
    outer = np.vstack([outer, np.c_[top[:, Y_], top[:, Z_]], np.c_[bot[:, Y_], bot[:, Z_]-bot[:, H_]]])
    from scipy.spatial import cKDTree
    d, j = cKDTree(outer).query(keypts)
    k = np.argmin(d); return float(d[k]), keypts[k].tolist(), outer[j[k]].tolist()
kp_r = np.c_[rec[:, 3], rec[:, 1]]
# receiver roof/floor points: pocket polygon densified (deposited floor/roof follow the side walls already sampled)
s_rec = stock(Pm, XC-12.3, XC-0.5, np.vstack([kp_r, np.c_[np.zeros(1), [zfl]]]))
kp_m = np.c_[mal[:, 3], mal[:, 1]]
s_mal = stock(Qm, XC+0.3, XC+3.0, kp_m)
res["stock"] = dict(receiver=s_rec, male_root=s_mal)
# ---------------- verdicts
g = res["seam_gap"]["max"]; s = res["skin_step"]["max"]; a = res["axis_deg"]; kc = res["key_clearance"]
seam_ok = g <= .10 and s <= .08 and a <= .10 and kc["min"] >= .10 and kc["max"] <= .22 and .10 <= kc["floor"] <= .22 and res["receiver_support_points"] == 0
lines("J-SEAM %s: gap %.3f (<= 0.10), skin step %.3f (<= 0.08) at %s, axis %.4f deg (<= 0.10), deposited key clearance %.3f..%.3f /side (0.10-0.22, n %d, worst %s), floor %.3f (0.10-0.22), receiver support %d (= 0) -> %s"
      % (LAB, g, s, np.round(res["skin_step"]["at"], 3).tolist(), a, kc["min"], kc["max"], kc["n"], np.round(kc["worst"], 3).tolist(), kc["floor"], res["receiver_support_points"], "PASS" if seam_ok else "FAIL"))
if LAB.startswith("ctl") and not seam_ok: lines("NEGATIVE CONTROL OK J-SEAM %s" % LAB)
stk = min(s_rec[0], s_mal[0])
lines("J-STOCK %s: receiver %.3f at key %s / skin %s, male root %.3f (>= 3.0) -> %s" % (LAB, s_rec[0], np.round(s_rec[1], 2).tolist(), np.round(s_rec[2], 2).tolist(), s_mal[0], "PASS" if stk >= 3.0 else "FAIL"))
res["J-SEAM"] = bool(seam_ok); res["J-STOCK"] = bool(stk >= 3.0); res["W-EDGE"] = bool(min(d1, d2) >= .6)
json.dump(res, open(FD.parent/("gates-%s.json" % LAB), "w"), indent=1, default=float)
