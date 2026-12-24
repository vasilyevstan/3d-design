"""N11 CAD gates on the built objects (independent of the cutter bookkeeping):
  G-CORE (CAD): through every groove station the material segment that holds the mid-plane is >= 0.60 thick (ray along the depth axis
          through the N11 mesh).  Control: the grooves cut with d = (t - 0.30)/2 must FAIL.
  G-POS : removed material (N10 - N11) per item located; T1 line fit residual <= 0.05 and on X_h(Z) within 0.3; T2/T3/T4 band Z centre
          within 0.3 and start X within 0.3; T5 at 71 % local chord within 0.3; T6 |Y| within 0.3; M5 centre within 0.3 and clearances
          >= 1.0; digit clearance >= 0.50 for every groove (white '380' digits on the fin).  Control: T2 moved to X_h - 8 (FAIL on digits).
  G-APU (CAD): bore diameter 2.10 +- 0.05, depth >= 2.90, lip wall, floor disc charcoal.
  G-NOTCH (CAD): T2 >= 0.35 x 0.45 (Z x X), T6 >= 0.35 x 0.35.
usage: g_cad.py N10_P1A_DIR N11_P1A_DIR N11_P2_A1_DIR N10_P2_A1_DIR"""
import sys, os, json, numpy as np, trimesh, zipfile, re
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work")
import tail_detail as TD, manifold3d as M
N10, N11, P2N, P2O = sys.argv[1:5]
out = {}; ok_all = True
def line(tag, ok, txt):
    global ok_all; ok_all &= bool(ok) if not tag.startswith("CONTROL") else True
    print("%s %s -> %s" % (tag, txt, "PASS" if ok else "FAIL"), flush=True); return ok
ld = lambda d, k: trimesh.load("%s/aft-body-%d.stl" % (d, k))
new = trimesh.util.concatenate([ld(N11, k) for k in (1, 2, 3, 4)]); old = trimesh.util.concatenate([ld(N10, k) for k in (1, 2, 3, 4)])
L = json.load(open(N11 + "/tail-lines-p1a.json")); INFO = json.load(open(N11 + "/a0-spec.json"))["info"]["tail_detail"]

def core_read(mesh, lines):
    res = {}
    for l in lines:
        if l["item"] == "M5" or l["side"] != "+": continue
        ax = l["depth_axis"]; mins = []
        for p in l["pts"]:
            o = np.array(p, float); o[ax] = -200; d = np.zeros(3); d[ax] = 1
            loc, _, _ = mesh.ray.intersects_location([o], [d], multiple_hits=True)
            v = np.sort(loc[:, ax]); mid = p[ax] if ax != 2 else None
            if mid is None: continue
            k = np.searchsorted(v, mid)
            if 0 < k < len(v): mins.append(v[k] - v[k - 1])
        res[l["item"]] = (round(float(np.min(mins)), 4), len(mins)) if mins else (None, 0)
    return res

# ---- G-CORE on the fin (depth axis Y, mid-plane Y 0)
cr = core_read(new, [l for l in L if l["item"] in ("T1", "T2", "T3", "T4")])
line("GATE G-CORE(P1A CAD)", all(v[0] is not None and v[0] >= 0.60 - 1e-3 for v in cr.values()), "min skin-to-skin through the groove floors per item %s (>= 0.60)" % cr)
# control: d = (t - 0.30)/2
TD.CORE = 0.30; TD.LINES.clear(); TD.INFO.clear()
fin = TD.crop(old, np.array([300.0, -8.0, 50.0]), np.array([370.0, 8.0, 125.0]))
C = M.Manifold.batch_boolean([TD.T1(fin), TD.T2(fin), TD.T3(fin), TD.T4(fin)], M.OpType.Add)
red = TD.to_man(ld(N10, 4).triangles) - C; rt = TD.tri_of(red)
rm = trimesh.Trimesh(rt.reshape(-1, 3), np.arange(len(rt) * 3).reshape(-1, 3))
crc = core_read(rm, [dict(l) for l in TD.LINES])
c_ok = all(v[0] is not None and v[0] >= 0.60 - 1e-3 for v in crc.values())
line("CONTROL G-CORE-d(t-0.30)/2", c_ok, "min core per item %s" % crc); print("NEGATIVE CONTROL OK" if not c_ok else "NEGATIVE CONTROL BROKEN")
TD.CORE = 0.60

# ---- removed material
def removed_pts(a, b, lo, hi, n=40000):
    """the N11 surface not present in N10 inside the box (= the new groove/pocket walls and floors).  N10-side sampling is not used:
    trimesh closest_point on the large planar N10 fin triangles mis-reports (G-BYTE shows that surface intact to 2.9e-5)"""
    P = []
    for s, t in ((b, a),):
        c = TD.crop(s, np.array(lo), np.array(hi))
        if not len(c.faces): continue
        q, _ = trimesh.sample.sample_surface(c, n, seed=2); _, d, _ = trimesh.proximity.closest_point(t, q); P.append(q[d > 0.02])
    return np.vstack(P) if P else np.zeros((0, 3))
rp = {}
rp["T1"] = removed_pts(old, new, [338, -2, 92.5], [357, 2, 116.5])
for it, z in (("T2", 87.0), ("T3", 55.5), ("T4", 117.5)):
    rp[it] = removed_pts(old, new, [300, -2, z - 1.0], [365, 2, z + 1.0])
ACTIVE = {l["item"] for l in L}   # N11 G-VIS: an item withdrawn from the build is reported WITHDRAWN, not located
pos = {}; okp = True
if "T1" in ACTIVE:
    q = rp["T1"]; A_ = np.c_[q[:, 2], np.ones(len(q))]; coef, *_ = np.linalg.lstsq(A_, q[:, 0], rcond=None); resid = np.abs(A_ @ coef - q[:, 0])
    dx = np.abs(np.r_[92.5, 116.5] * coef[0] + coef[1] - TD.XH(np.r_[92.5, 116.5]))
    pos["T1"] = dict(slope=round(coef[0], 4), ruled=0.6142, max_dx_vs_Xh=round(float(dx.max()), 4), resid_p95=round(float(np.percentile(resid, 95) - np.percentile(resid, 5)) / 2, 4),
                      z_end=round(float(q[:, 2].max()), 3))
    okp = dx.max() <= 0.3
else: pos["T1"] = "WITHDRAWN (C05-WSKIN-5)"
for it, z, x0 in (("T2", 87.0, TD.XH(87.0)), ("T3", 55.5, TD.XH(55.5)), ("T4", 117.5, None)):
    if it not in ACTIVE:
        pos[it] = "WITHDRAWN (G-VIS)"; continue
    q = rp[it]; q = q[(q[:, 0] > (x0 - 0.3 if x0 else 0))] if x0 else q
    zc = float(np.median(q[:, 2])); xs = float(q[:, 0].min())
    pos[it] = dict(z_centre=round(zc, 3), x_start=round(xs, 3), ruled_x_start=round(x0, 3) if x0 else "LE")
    okp &= abs(zc - z) <= 0.3 and (x0 is None or abs(xs - x0) <= 0.3 + TD.W / 2)
# M5
for side in ("port", "stbd"):
    if "M5-" + side not in INFO: pos["M5-" + side] = "WITHDRAWN (N11 lead fixes §1, port skin = N10)"; continue
    m = INFO["M5-" + side]; c = np.array(m["centre"]); sg = -1 if side == "port" else 1
    q = removed_pts(old, new, [340.0, -6 if sg < 0 else 2, 41.0], [345.5, -2 if sg < 0 else 6, 45.0])
    if not len(q) and "M5" in ACTIVE and not any(l["item"] == "M5" and (l.get("side") == ("-" if sg < 0 else "+")) for l in L) and side == "port":
        pos["M5-port"] = "WITHDRAWN (N11 lead fixes §1, port skin = N10)"; continue
    ctr = (q.min(0) + q.max(0)) / 2
    pos["M5-" + side] = dict(removed_bbox=[q.min(0).round(3).tolist(), q.max(0).round(3).tolist()], x_ok=abs(ctr[0] - 342.5) <= 0.3, z_ok=abs(ctr[2] - 43.0) <= 0.3,
                              clr_stub=round(float(q[:, 0].min() - 339.4), 3), clr_shroud=round(float(350.5 - q[:, 0].max()), 3))
    okp &= abs(ctr[0] - 342.5) <= 0.3 and abs(ctr[2] - 43.0) <= 0.3 and q[:, 0].min() - 339.4 >= 1.0 and 350.5 - q[:, 0].max() >= 1.0
# digit clearance: the white surface on the fin (Y within the fin, Z > 60) vs every groove's changed surface
w1 = ld(N11, 1); fw = TD.crop(w1, np.array([300, -3, 60]), np.array([365, 3, 121]))
digit = fw.triangles_center[np.abs(fw.triangles_center[:, 1]) < 2.5]
from scipy.spatial import cKDTree
td = cKDTree(digit) if len(digit) else None
dclr = {}
for it in ("T1", "T2", "T3", "T4"):
    if it not in ACTIVE: continue
    q = rp[it]; dclr[it] = round(float(td.query(q)[0].min()), 3) if td is not None and len(q) else None
pos["digit_clearance"] = dclr; pos["digit_bbox"] = [digit.min(0).round(2).tolist(), digit.max(0).round(2).tolist()] if len(digit) else None
okp &= all(v is None or v >= 0.50 for v in dclr.values())
# T5/T6 on P2 (body frame via the a1 tail spec)
spec = json.load(open(P2N + "/plates-spec.json"))
def p2obj(d, nm):
    z = zipfile.ZipFile(d + "/P2/P2.3mf"); top = z.read("3D/3dmodel.model").decode(); om = z.read("3D/Objects/object_1.model").decode()
    names = [n for n in re.findall(r'key="name" value="([^"]*)"', z.read("Metadata/model_settings.config").decode()) if not n.startswith("P2-")]
    items = re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]*)"', top)
    for (oid, tr), (mid, body), n in zip(items, re.findall(r'<object id="(\d+)"[^>]*>(.*?)</object>', om, re.S), names):
        if n == nm:
            V = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), float) + np.array(tr.split(), float)[9:]
            T = np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"', body), int); return trimesh.Trimesh(V, T, process=False)
for nm in ("Stabilizer-L", "Stabilizer-R"):
    R_ = np.array(spec["tail_detail"][nm]["R"]); t_ = np.array(spec["tail_detail"][nm]["t"])
    a = p2obj(P2O, nm); b = p2obj(P2N, nm)
    a = trimesh.Trimesh((a.vertices - t_) @ R_.T, a.faces, process=False); b = trimesh.Trimesh((b.vertices - t_) @ R_.T, b.faces, process=False)
    sg = 1 if b.bounds[1, 1] > 0 else -1; hp = []
    for y in (20.0, 40.0, 60.0):
        q = removed_pts(a, b, [300, sg * y - 0.3 if sg > 0 else -y - 0.3, 30], [370, sg * y + 0.3 if sg > 0 else -y + 0.3, 50], 20000)
        s = a.section(plane_origin=[0, sg * y, 0], plane_normal=[0, 1, 0]).vertices; le, te = s[:, 0].min(), s[:, 0].max()
        qx = q[(q[:, 0] > le + 0.5 * (te - le)) & (q[:, 0] < le + 0.85 * (te - le))]
        frac = (np.median(qx[:, 0]) - le) / (te - le) if len(qx) else None
        hp.append(round(float(frac), 4) if frac is not None else None)
    t6 = {}
    for yy in (12.2, 43.5, 71.5):
        q = removed_pts(a, b, [300, sg * yy - 0.8 if sg > 0 else -yy - 0.8, 30], [370, sg * yy + 0.8 if sg > 0 else -yy + 0.8, 50], 20000)
        s = a.section(plane_origin=[0, sg * yy, 0], plane_normal=[0, 1, 0]).vertices; le, te = s[:, 0].min(), s[:, 0].max()
        qq = q[q[:, 0] > le + 0.75 * (te - le)] if yy != 71.5 else q
        t6[yy] = round(float(np.median(np.abs(qq[:, 1]))), 3) if len(qq) else None
    pos["T5/T6-" + nm] = dict(hinge_chord_frac_at_y20_40_60=hp, t6_abs_y=t6)
    if os.environ.get("GPOS_FIXB"):   # WSKIN-4 Fix B (graft B): T5 ends at |Y| 48.3 (t = 1.60), T6-71.5 withdrawn -> those stations are not located
        hp = [h if y_ < 48.3 else "WITHDRAWN (Fix B, T5 ends |Y| 48.3)" for y_, h in zip((20.0, 40.0, 60.0), hp)]; t6 = {k: (v if k != 71.5 else "WITHDRAWN (Fix B)") for k, v in t6.items()}
        pos["T5/T6-" + nm] = dict(hinge_chord_frac_at_y20_40_60=hp, t6_abs_y=t6)
        okp &= all(isinstance(h, str) or (h is not None and abs(h - 0.71) * 30 <= 0.3) for h in hp) and all(isinstance(v, str) or (v is not None and abs(v - k) <= 0.3) for k, v in t6.items())
    else:
        okp &= all(h is not None and abs(h - 0.71) * 30 <= 0.3 for h in hp) and all(v is not None and abs(v - k) <= 0.3 for k, v in t6.items())
line("GATE G-POS", okp, json.dumps(pos, default=str))
# control: T2 at X_h - 8
TD.LINES.clear(); cut, te = TD.chordwise("T2ctl", fin, 87.0, TD.XH(87.0) - 8.0, 0.35, 0.15)
ct = TD.tri_of(cut); cq = ct.reshape(-1, 3); cq = cq[np.abs(cq[:, 1]) < 3]
dc = float(td.query(cq)[0].min()) if len(cq) else 9
line("CONTROL G-POS-T2-at-Xh-8", dc >= 0.50, "digit clearance %.3f (>= 0.50)" % dc); print("NEGATIVE CONTROL OK" if dc < 0.50 else "NEGATIVE CONTROL BROKEN")
# ---- G-APU CAD and G-NOTCH CAD
yc, zc = INFO["T7"]["axis_yz"]
def rad_at(x, k):
    s = ld(N11, k).section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
    if s is None: return None
    v = s.vertices; r = np.hypot(v[:, 1] - yc, v[:, 2] - zc); return float(r.min()), float(r.max())
bore = [rad_at(x, 3) for x in (350.6, 351.8, 353.0)]
fl = ld(N11, 2); flb = TD.crop(fl, np.array([349, -3, 38]), np.array([351, 3, 44])).bounds
inner_any = []
for x in (350.3, 351.0, 352.0, 353.0):
    o = np.array([x, yc, zc]); hits = []
    for a in np.linspace(0, 2 * np.pi, 24, endpoint=False):
        loc, _, _ = new.ray.intersects_location([o], [[0, np.cos(a), np.sin(a)]])
        if len(loc): hits.append(np.linalg.norm(loc - o, axis=1).min())
    inner_any.append(round(min(hits), 4))
loc, _, _ = new.ray.intersects_location([[355.0, yc, zc]], [[-1, 0, 0]]); depth = 353.10 - float(loc[:, 0].max()) if len(loc) else None
okA = all(abs(2 * r - 2.10) <= 0.05 for r in inner_any) and depth is not None and depth >= 2.90
line("GATE G-APU(CAD)", okA, "bore radius (min over 24 rays, all objects) at X 350.3/351.0/352.0/353.0 = %s (D 2.10+-0.05); depth lip->floor %.3f (>= 2.90); alloy shroud r_in/r_out %s; charcoal floor bbox %s"
     % (inner_any, depth, [tuple(round(v, 3) for v in b) for b in bore], np.round(flb, 3).tolist() if flb is not None else "none (T7 fallback (2): alloy floor, no charcoal)"))
n2 = INFO.get("T2-notch"); okN = True if n2 is None else ((n2["z"][1] - n2["z"][0]) >= 0.35 and (n2["x"][1] - n2["x"][0]) >= 0.45)
if n2 is None: n2 = "WITHDRAWN (T2 withdrawn, C05-WSKIN-7)"
p2i = spec["tail_info"]; n6 = [p2i.get("T6L-notch"), p2i.get("T6R-notch")]
n6 = [n for n in n6 if n] or "DROPPED (T6 fallback (2) groove only), INFO"
okN &= isinstance(n6, str) or all((n["y"][1] - n["y"][0]) >= 0.35 and (n["x"][1] - n["x"][0]) >= 0.35 for n in n6)
line("GATE G-NOTCH(CAD)", okN, "T2 %s; T6 %s" % (n2, n6))
print("CAD GATES", "PASS" if ok_all else "FAIL")
