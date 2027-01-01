"""N10 B14 §2.2 stand b10 WORLD gates on the deposits (STAND plate 1 of RUN/sliced.3mf): S-FLEX, S-AXIS (world = socket seat + 5 - flex),
STRESS (peg root + every neck section), MASS, TIP, S-HEIGHT, S-STAND (static + sweep), S-PRINT. Every gate has a control that must FAIL.
Seat from OUT/gates-sock.json (g2_gates_b10_sock.py). Gear: --gear DIR (default GEAR_DIR / r9/a).
usage: g2_gates_b10_world.py RUN --out DIR [--gear DIR]"""
import sys, json, zipfile, hashlib, argparse, re, math
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, box
from shapely import affinity
from shapely.geometry.polygon import orient
from scipy.spatial import cKDTree
import manifold3d as MD

sys.path.insert(0, str(Path(__file__).resolve().parent))
from g2_common import *  # noqa
sys.path.insert(0, str(R / "gear/g1/src")); sys.path.insert(0, str(R / "gear/src"))
import n10_g1_slice as G1S  # noqa

ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--out", required=True); ap.add_argument("--gear", default=str(R / "gear/g1/r9/a"))
ap.add_argument("--tip-min", type=float, default=18.0); ap.add_argument("--mass-g", type=float, default=80.0); ap.add_argument("--time-min", type=float, default=None)
ap.add_argument("--prop", action="store_true", help="N11 B15 G-STAND-PROP (a)(b): belly [54.5, 56.5], tyre >= 40.5; controls c1 N10 (-7.08), c2 +5.0, c3 -3.0")
ap.add_argument("--stand-ctl", action="append", default=[], help="N15 F2 G-STAND controls: NAME=GEARDIR (a mk_gear15 dir with its own n15shift.json), "
               "read with the same sweep and heights as the gear under test; each must FAIL G-STAND-PROP(ab)")
A = ap.parse_args()
RUN = Path(A.run).resolve(); OUT = Path(A.out).resolve(); OUT.mkdir(parents=True, exist_ok=True)
B10 = json.loads((RUN / "build.json").read_text()); HM = B10["HM"]
SOCK = json.loads((OUT / "gates-sock.json").read_text())
CG = cg_final(); m_air = CG["total_g"]; cg0 = np.array(CG["CG"], float)
CGX = {"shipping-wc 161.797": 161.797, "stress 166.775": 166.775}
REQ_GEAR = {"bogie": ["%s-bogie-%s" % (g, h) for g in ("WR", "WL", "BR", "BL") for h in "AB"],
            "fixed": ["N-leg", "N-wheel-L", "N-wheel-R"] + ["%s-leg-%s" % (g, u) for g in ("WR", "WL", "BR", "BL") for u in ("upper", "lower")]}
def gear_set_check(gdir):
    gp = gear_parts(Path(gdir)); miss = []
    for kind, names in REQ_GEAR.items():
        for n in names:
            if n not in gp or gp[n][0] != kind or not gp[n][2]: miss.append(n)
            elif kind == "bogie" and not all(Path(str(q).replace("__table__", "__hang__")).exists() for q in gp[n][2]): miss.append(n + "(hang)")
    return len(gp), miss
_ng, _miss = gear_set_check(A.gear)
_msg = "GATE S-STAND-INPUT: gear dir %s: %d registered bodies; required 8 bogie halves (table+hang) + 11 fixed; missing %s -> %s" % (A.gear, _ng, _miss or "none", "FAIL" if _miss else "PASS")
print(_msg, flush=True)
import tempfile
_ed = tempfile.mkdtemp(); (Path(_ed) / "stl/body").mkdir(parents=True)
_ne, _misse = gear_set_check(_ed)
_cmsg = "CONTROL S-STAND-INPUT-empty: empty gear dir (%d bodies): missing %d -> %s" % (_ne, len(_misse), "FAIL (as required) NEGATIVE CONTROL OK" if _misse else "MISSED")
print(_cmsg, flush=True)
if _miss or not _misse:
    (OUT / "gate-lines-world.txt").write_text(_msg + "\n" + _cmsg + "\nEXIT 2 (gear input incomplete: no gate run)\n"); sys.exit(2)
E_MPA = 2400.0; RHO = 1.24e-3; G = 9.81
LINES, BAD = [], []


def log(s):
    print(s, flush=True); LINES.append(s)
LINES += [_msg, _cmsg]


def gate(nm, ok, msg):
    log("GATE %s: %s -> %s" % (nm, msg, "PASS" if ok else "FAIL"))
    if not ok: BAD.append(nm)


def control(nm, failed, msg):
    log("CONTROL %s: %s -> %s" % (nm, msg, "FAIL (as required) NEGATIVE CONTROL OK" if failed else "MISSED"))
    if not failed: BAD.append("ctl " + nm)


def progress(s):
    with open(OUT / "progress-gates.log", "a") as f: f.write(time.strftime("%H:%M ") + s + "\n")


import time
# ------------------------------------------------------------------ deposits
with zipfile.ZipFile(RUN / "sliced.3mf") as z:
    raw1 = z.read("Metadata/plate_1.gcode")
ST1 = G1S.plate_stats(raw1)
L1, M1 = G1S.read_plate(raw1, {"stand": (np.array([20., 60.]), np.array([236., 196.]))})
toW = lambda g: affinity.translate(g, -128.0, -128.0)
SL = sorted([(z, h, toW(p)) for (z, h), p in L1["stand"].items()])
vol = sum(v[0] for v in M1["stand"].values()); mom = sum(v[1] for v in M1["stand"].values())
m_st = vol * RHO; cg_st = mom / vol - np.array([128.0, 128.0, 0.0])
base_top = max(z for z, h, p in SL if p.area > 5000)
log("INFO deposits: %s plate 1 sha %s, %d layers, base top %.3f, stand %.2f g dep at %s; slicer %s g, %s" % (
    RUN.name, hashlib.sha256(raw1).hexdigest()[:12], len(SL), base_top, m_st, cg_st.round(2).tolist(), ST1["grams"], ST1["time"]))


def _cs_evenodd(rings):
    """N15 port: manifold3d 4.0 has no FillRule; even-odd via shapely symmetric difference, then CCW shells / CW holes (Positive)"""
    from functools import reduce
    ps = [Polygon(np.asarray(r)[:, :2]).buffer(0) for r in rings if len(r) >= 3]
    ps = [p for p in ps if not p.is_empty]
    if not ps: return MD.CrossSection()
    g = reduce(lambda a, b: a.symmetric_difference(b), ps)
    loops = []
    for q in getattr(g, "geoms", [g]):
        if q.geom_type != "Polygon" or q.is_empty: continue
        q = orient(q, 1.0)
        loops.append(np.asarray(q.exterior.coords)[:-1]); loops += [np.asarray(i.coords)[:-1] for i in q.interiors]
    return MD.CrossSection(loops)


def solid(layers, zlo, zhi=1e9):
    parts = []
    for z, h, p in layers:
        if z < zlo or z - h > zhi: continue
        for g in getattr(p, "geoms", [p]):
            if g.area < 1e-4: continue
            g = orient(g, 1.0)
            rings = [np.asarray(g.exterior.coords)[:-1]] + [np.asarray(r.coords)[:-1] for r in g.interiors]
            parts.append(_cs_evenodd(rings).extrude(h).translate((0, 0, z - h)))
    return MD.Manifold.batch_boolean(parts, MD.OpType.Add)


MAN = solid(SL, base_top + 1.0)          # neck + pad + peg (the base is checked by TIP/MASS)

# ------------------------------------------------------------------ seat pose (socket frame -> world)
seat_s = SOCK["seat"]; th_ext = sorted(set([min(seat_s["all"].values()), max(seat_s["all"].values())]))
Rsw = rot(PITCH_SOCK) @ rot(PITCH).T       # socket-frame vector -> world vector (v_w = v_s @ rot(10) @ rot(15).T)
off_w = np.array([seat_s["dx"], 0.0, seat_s["dz"]]) @ Rsw


def pose(p, th_w):
    return b2w(p, HM, th_w) + off_w


def cg_w(cx, th_w=PITCH):
    c = cg0.copy(); c[0] = cx
    return pose(c[None], th_w)[0]


# ------------------------------------------------------------------ sections perpendicular to the neck centreline and the socket axis
ax = np.array([np.sin(np.radians(B10["neck"]["socket_axis_lean_deg"])), 0.0, np.cos(np.radians(B10["neck"]["socket_axis_lean_deg"]))])
ax = ax / np.linalg.norm(ax)
Mw = np.array([0.0, 0.0, HM])
cl = np.array(B10["neck"]["centreline"])            # world (x, z), pad end first
CLP = np.c_[cl[:, 0], np.zeros(len(cl)), cl[:, 1]]
# densify: stations every 0.25 along the neck centreline, then up the socket axis to the peg top
stations = []
seg = np.linalg.norm(np.diff(CLP, axis=0), axis=1); s_cum = np.r_[0, np.cumsum(seg)]
for s in np.arange(0.0, s_cum[-1], 0.25):
    i = min(np.searchsorted(s_cum, s, side="right") - 1, len(seg) - 1); f = (s - s_cum[i]) / seg[i]
    p = CLP[i] + f * (CLP[i + 1] - CLP[i]); t = CLP[i] - CLP[i + 1]; t /= np.linalg.norm(t)   # tangent pointing up the neck
    stations.append(("neck", p, t, 0.25))
s_top = float(np.dot(CLP[0] - Mw, ax))
for s in np.arange(s_top, AXIAL_DEPTH - 0.3, 0.12):
    stations.append(("axis", Mw + s * ax, ax, 0.12))


def frame(t):
    t = t / np.linalg.norm(t); u = np.array([t[2], 0.0, -t[0]]); v = np.array([0.0, 1.0, 0.0])
    return t, u, v


def section(p, t):
    t, u, v = frame(t)
    Rm = np.vstack([u, v, t])                        # rows: new x, y, z
    Mt = np.c_[Rm, -Rm @ p]
    sl = MAN.transform(Mt.tolist()).slice(0.0)
    g = Polygon()
    for c in sl.to_polygons():
        if len(c) > 2: g = g.symmetric_difference(Polygon(c).buffer(0))
    if g.is_empty: return None
    comps = list(getattr(g, "geoms", [g]))
    # a section tilted against the 0.12 layers cuts the sparse-infill lattice into islands: keep every island of this member (within 7.0 of the
    # centreline; the neck is 9 x 7) as deposited, not only the nearest one
    near = [q for q in comps if q.distance(sh.Point(0, 0)) <= 7.0]
    if not near: return None
    g = sh.union_all(near)
    return g, Rm


def props(g):
    """area, centroid (u, v), I about the v axis (bending in the XZ plane), Z = I / c_max (u)"""
    A_ = 0.0; Su = 0.0; Iu = 0.0
    for q in getattr(g, "geoms", [g]):
        for ring in [orient(q, 1.0).exterior] + list(orient(q, 1.0).interiors):
            c = np.array(ring.coords); x0, y0, x1, y1 = c[:-1, 0], c[:-1, 1], c[1:, 0], c[1:, 1]; cr = x0 * y1 - x1 * y0
            A_ += cr.sum() / 2; Su += ((x0 + x1) * cr).sum() / 6; Iu += ((x0 ** 2 + x0 * x1 + x1 ** 2) * cr).sum() / 12
    uc = Su / A_; I = Iu - A_ * uc ** 2
    xs = sh.get_coordinates(g)[:, 0]
    return A_, uc, I, I / max(xs.max() - uc, uc - xs.min()), g.centroid


SEC = []
for kind, p, t, ds in stations:
    r = section(p, t)
    if r is None: continue
    g, Rm = r; A_, uc, I, Zs, cen = props(g)
    cw = p + Rm.T @ np.array([cen.x, cen.y, 0.0])
    b = g.bounds
    SEC.append(dict(kind=kind, p=p, t=t, ds=ds, A=A_, I=I, Z=Zs, c=cw, du=b[2] - b[0], dv=b[3] - b[1]))
log("INFO sections: %d perpendicular deposited sections (%d neck every 0.25 along the build centreline, %d along the socket axis every 0.12 to %.2f); "
    "min neck section %.2f x %.2f" % (len(SEC), sum(s["kind"] == "neck" for s in SEC), sum(s["kind"] == "axis" for s in SEC), AXIAL_DEPTH - 0.3,
                                       min(s["du"] for s in SEC if s["kind"] == "neck"), min(s["dv"] for s in SEC if s["kind"] == "neck")))
# the peg begins above the mouth (s > 0 along the axis); sections above the peg top are excluded by construction


def flex_stress(cx, iscale=1.0, zscale=1.0, th_w=PITCH):
    """aircraft weight W at the posed CG: signed moment M = W (x_c - x_cg) about +Y at each section (CG forward of the section ->
    nose-down); flex = sum M ds / (E I) over the sections below the mouth (the peg lies inside the socket); sigma = |M| / Z everywhere"""
    cgw = cg_w(cx, th_w); W = m_air / 1000.0 * G
    fl = 0.0; sig = []
    for s in SEC:
        Mn = W * (s["c"][0] - cgw[0])
        if s["kind"] == "neck" or np.dot(s["p"] - Mw, ax) < 0.0:
            fl += Mn * s["ds"] / (E_MPA * s["I"] * iscale)
        sig.append((abs(Mn) / (s["Z"] * zscale), s["kind"], "s %+.2f along the axis from M" % float(np.dot(s["p"] - Mw, ax)) if s["kind"] == "axis" else "x %.2f z %.2f" % (s["p"][0], s["p"][2]), abs(Mn), s["Z"] * zscale))
    return math.degrees(fl), max(sig, key=lambda r: r[0]), cgw


FL = {k: flex_stress(x) for k, x in CGX.items()}
for k, (fl, smax, cgw) in FL.items():
    log("INFO flex %s: CG world %s, pitch change %+.4f deg (nose-down +), worst sigma %.3f MPa at %s %s" % (k, cgw.round(2).tolist(), fl, smax[0], smax[1], smax[2]))
flex_max = max(abs(v[0]) for v in FL.values()); FLEX_CAP = 0.25   # C07 (N11-lead-chal-air): printed cap 0.25
gate("S-FLEX", flex_max <= FLEX_CAP, "int M/(E I) ds, E 2400 MPa, deposited perpendicular sections (sparse infill as deposited), both CGs: %s; max |%.4f| deg; cap %.2f" % (
    ", ".join("%s %+.4f" % (k, v[0]) for k, v in FL.items()), flex_max, FLEX_CAP))
FLc = {k: flex_stress(x, iscale=0.5 ** 4) for k, x in CGX.items()}
control("S-FLEX-sectionx0.5", max(abs(v[0]) for v in FLc.values()) > FLEX_CAP,
        "every neck section scaled x0.5 (I x 0.0625): %s" % ", ".join("%s %+.4f deg" % (k, v[0]) for k, v in FLc.items()))
# S-AXIS world: socket seat (pitch, both extremes) + 5 - flex
ax_vals = {"%s seat %.2f" % (k, ts): ts + (PITCH - PITCH_SOCK) - FL[k][0] for k in CGX for ts in th_ext}
roll = abs(seat_s["roll_worst"])
gate("S-AXIS", all(9.70 <= v <= 10.25 for v in ax_vals.values()) and roll <= 0.3,
     "N12 R1: world pitch = deposited socket seat (B9 moment-loaded, gates-sock.json %s) + (PITCH - PITCH_SOCK = 0) - flex: %s; roll %.4f; band 9.70..10.25, roll <= 0.3 (no peg pre-bias used)" % (
         json.dumps(seat_s["all"]), ", ".join("%s -> %.3f" % (k, v) for k, v in ax_vals.items()), roll))
b9log = R / "gear/g2/b9/gates/gate-lines.txt"
b9s = None
if b9log.exists():
    mm = re.search(r"GATE S-AXIS.*?pitch ([\d.]+)", b9log.read_text())
    b9s = float(mm.group(1)) if mm else None
if b9s is None:
    b9s = 10.0
N11J = json.loads(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/b10/s3c/gates/gates-sock.json").read_text())["seat"]
n11v = [t + 5.0 for t in N11J["all"].values()]
control("S-AXIS-N11-s3c", not all(9.70 <= v <= 10.25 for v in n11v), "N12 R5: the N11 s3c assembly (15 CAD, socket seat + 5.0) world pitch %s; band 9.70..10.25" % ", ".join("%.3f" % v for v in n11v))
progress("GATE S-FLEX %.4f; S-AXIS %s" % (flex_max, ", ".join("%.3f" % v for v in ax_vals.values())))

# ------------------------------------------------------------------ STRESS
smax = max((v[1] for v in FL.values()), key=lambda r: r[0])
gate("STRESS", smax[0] <= 8.0, "sigma = W d / Z on every deposited perpendicular section (neck + pad + peg root along the axis), both CGs: max %.3f MPa at %s %s (M %.1f N mm, Z %.2f mm3); %s; cap 8" % (
    smax[0], smax[1], smax[2], smax[3], smax[4], ", ".join("%s %.3f" % (k, v[1][0]) for k, v in FL.items())))
FLs = {k: flex_stress(x, zscale=0.4 ** 3) for k, x in CGX.items()}
ssc = max((v[1] for v in FLs.values()), key=lambda r: r[0])
control("STRESS-neckx0.4", ssc[0] > 8.0, "every section scaled x0.4 (Z x 0.064): max %.2f MPa at %s %s" % (ssc[0], ssc[1], ssc[2]))

# ------------------------------------------------------------------ MASS
_tm = sum(float(v) * {"h": 60, "m": 1, "s": 1 / 60}[u] for v, u in re.findall(r"([0-9.]+)([hms])", str(ST1["time"])))
gate("MASS", float(str(ST1["grams"]).split(",")[0]) <= A.mass_g and m_st <= A.mass_g and (A.time_min is None or _tm <= A.time_min), "stand plate slicer %s g (deposited %.2f g at 1.24 g/cm3); cap %g g; time %s = %.1f min (cap %s min)" % (ST1["grams"], m_st, A.mass_g, ST1["time"], _tm, A.time_min))
log("INFO MASS has no control in B14 §2.2 ('-')")

# ------------------------------------------------------------------ TIP
hull = SL[0][2].convex_hull


def tip(hullp, cx):
    ca = cg_w(cx)
    c = (m_air * ca + m_st * cg_st) / (m_air + m_st)
    pts = np.array(orient(hullp, 1.0).exterior.coords); best = (90.0, None)
    for p0, p1 in zip(pts[:-1], pts[1:]):
        e = p1 - p0; L = np.linalg.norm(e)
        if L < 1e-9: continue
        n = np.array([e[1], -e[0]]) / L
        ang = math.degrees(math.atan2(float(np.dot(p0 - c[:2], n)), c[2]))
        if ang < best[0]: best = (ang, n.round(2).tolist())
    return best, c


TP = {k: tip(hull, x) for k, x in CGX.items()}
gate("TIP", all(v[0][0] >= A.tip_min for v in TP.values()), "first-layer hull %.1f x %.1f, stand %.2f g + aircraft %.2f g: %s" % (
    hull.bounds[2] - hull.bounds[0], hull.bounds[3] - hull.bounds[1], m_st, m_air,
    "; ".join("%s combined CG %s min %.2f deg (edge normal %s)" % (k, v[1].round(2).tolist(), v[0][0], v[0][1]) for k, v in TP.items()) + " (min %g)" % A.tip_min))
cfw = min(TP.values(), key=lambda v: v[1][0])[1]
tc = {k: tip(hull.intersection(box(cfw[0] - 2.0, -500, 500, 500)), x) for k, x in CGX.items()}
control("TIP-front-cut", min(v[0][0] for v in tc.values()) < A.tip_min, "base cut 2.0 in front of the combined CG (x %.2f): %s" % (
    cfw[0] - 2.0, ", ".join("%s %.2f deg" % (k, v[0][0]) for k, v in tc.items())))
progress("GATE STRESS %.3f MPa, TIP %.1f" % (smax[0], min(v[0][0] for v in TP.values())))

# ------------------------------------------------------------------ gear clouds
gd = Path(A.gear); parts = gear_parts(gd)
import trimesh
AH = {}
for nm, (kind, g, paths) in parts.items():
    if kind != "bogie": continue
    tb = trimesh.load(paths[0], force="mesh").vertices
    hv = trimesh.load(Path(str(paths[0]).replace("__table__", "__hang__")), force="mesh").vertices
    xpin = W_PIN if g == "W" else B_PIN; sub = slice(None, None, max(1, len(tb) // 3000))
    rms = lambda al: float(np.sqrt(((bogie_rot(tb[sub], xpin, al) - hv[sub]) ** 2).sum(1).mean()))
    a0 = min(np.arange(-40, 40.001, 0.5), key=rms)
    AH[nm] = min((rms(al), al) for al in np.arange(a0 - 0.6, a0 + 0.6001, 0.01))[::-1]
log("INFO gear %s: hang angles fitted table->hang (deg, rms): %s" % (gd, json.dumps({k: [round(v[0], 2), round(v[1], 4)] for k, v in AH.items()})))
PTS = {nm: load_pts(paths, 4000) for nm, (kind, g, paths) in parts.items()}
SWEEP = {}
for nm, (kind, g, paths) in parts.items():
    if kind == "fixed": SWEEP[nm] = [("fixed", PTS[nm])]; continue
    xpin = W_PIN if g == "W" else B_PIN; ah = AH[nm][0]
    hp = load_pts([Path(str(p).replace("__table__", "__hang__")) for p in paths], 4000)
    SWEEP[nm] = [("hang %.2f" % ah, hp)] + [(round(float(al), 2), bogie_rot(PTS[nm], xpin, al)) for al in np.arange(-7.0, ah + 1.0 + 1e-9, 0.5)]
POSES = [(k, ts + (PITCH - PITCH_SOCK) - FL[k][0]) for k in CGX for ts in th_ext]

# ------------------------------------------------------------------ S-HEIGHT
def heights(hm, th, base, swp=SWEEP, offs=off_w):
    belly = hm + offs[2] - base
    low = 1e9; at = None
    for nm, lst in swp.items():
        if not (nm[0] in "WB" and "bogie" in nm): continue
        for al, p in lst:
            z = (b2w(p, hm, th) + offs)[:, 2].min() - base
            if z < low: low, at = z, (nm, al)
    return belly, low, at


HT = [(k, th) + heights(HM, th, base_top) for k, th in POSES]
hb = min(r[2] for r in HT); ht = min(r[3] for r in HT)
gate("S-HEIGHT", hb >= 45.0 and ht >= 25.0, "belly at M above the deposited base top %.3f: min %.2f (legacy floor; G-STAND-PROP binds [54.5, 56.5]); lowest main tyre over the sweep -7..stop+1 at both seat extremes, both CGs: %.2f at %s; legacy mins 45 / 25 (G-STAND-PROP binds tyre >= 40.5)" % (
    base_top, hb, ht, min(HT, key=lambda r: r[3])[4]))
B9 = json.loads((R / "gear/g2/b9/s1/build.json").read_text())
c9 = heights(B9["HM"], PITCH_SOCK, B9["base"]["thickness"], offs=np.zeros(3))
control("S-HEIGHT-b9", not (c9[0] >= 45 and c9[1] >= 25), "b9 (HM %.2f, pitch 10, base %.1f) with this gear: belly %.2f, lowest tyre %.2f" % (B9["HM"], B9["base"]["thickness"], c9[0], c9[1]))
c36 = heights(36.0 + base_top, POSES[0][1], base_top)
control("S-HEIGHT-M36", not (c36[0] >= 45 and c36[1] >= 25), "b10 with M at 36 above the base top: belly %.2f, lowest tyre %.2f" % (c36[0], c36[1]))
progress("GATE S-HEIGHT belly %.2f tyre %.2f" % (hb, ht))
if A.prop:   # N11 B15-STAND G1 (a)(b); (c) is the side626 render reader (g1c_render.py)
    okp = lambda b_, t_: 54.5 <= b_ <= 56.5 and t_ >= 40.5
    gate("G-STAND-PROP(ab)", okp(hb, ht), "belly at M above the deposited base top %.3f: %.2f in [54.5, 56.5]; lowest main tyre over the full sweep, both seat extremes, both CGs: %.2f at %s (>= 40.5)" % (base_top, hb, ht, min(HT, key=lambda r: r[3])[4]))
    for nm_, dz_ in (("c1-N10(-7.08)", -7.08), ("c2-aircraft+5.0", 5.0), ("c3-aircraft-3.0", -3.0)):
        cc = [(k, th) + heights(HM + dz_, th, base_top) for k, th in POSES]
        cb, ct = min(r[2] for r in cc), min(r[3] for r in cc)
        control("G-STAND-PROP(ab)-" + nm_, not okp(cb, ct), "aircraft world z %+.2f: belly %.2f, lowest tyre %.2f" % (dz_, cb, ct))
    # N15 F2 controls: +3.10 legs (39.52 screen) and the hang at the CAD gaps 0.40/0.40 (40.40 screen), each its own gear dir
    import g2_common as _G2
    _env0 = (_G2.PIV_Z, dict(_G2.N15_SHIFT))
    for _spec in A.stand_ctl:
        _nm, _gd = _spec.split("=", 1); _gd = Path(_gd)
        _env = json.loads((_gd / "n15shift.json").read_text())["env"]
        _G2.PIV_Z = float(_env["N15_PIV_Z"]); _G2.N15_SHIFT = {k: list(v) for k, v in _env["N15_SHIFT"].items()}
        _parts = gear_parts(_gd); _sw = {}; _ah = {}
        for nm, (kind, g, paths) in _parts.items():
            if kind != "bogie": continue
            tb = trimesh.load(paths[0], force="mesh").vertices
            hv = trimesh.load(Path(str(paths[0]).replace("__table__", "__hang__")), force="mesh").vertices
            xpin = W_PIN if g == "W" else B_PIN; sub = slice(None, None, max(1, len(tb) // 3000))
            rms = lambda al: float(np.sqrt(((bogie_rot(tb[sub], xpin, al) - hv[sub]) ** 2).sum(1).mean()))
            a0 = min(np.arange(-40, 40.001, 0.5), key=rms)
            _ah[nm] = min((rms(al), al) for al in np.arange(a0 - 0.6, a0 + 0.6001, 0.01))[::-1]
            pts = load_pts(paths, 4000)
            hp = load_pts([Path(str(p).replace("__table__", "__hang__")) for p in paths], 4000)
            _sw[nm] = [("hang %.2f" % _ah[nm][0], hp)] + [(round(float(al), 2), bogie_rot(pts, xpin, al)) for al in np.arange(-7.0, _ah[nm][0] + 1.0 + 1e-9, 0.5)]
        cc = [(k, th) + heights(HM, th, base_top, swp=_sw) for k, th in POSES]
        cb, ct = min(r[2] for r in cc), min(r[3] for r in cc)
        control("G-STAND-PROP(ab)-F2-" + _nm, not okp(cb, ct), "gear %s (pivot Z %.2f, shift %s; hang fits %s): belly %.2f, lowest tyre %.2f at %s" % (
            _gd.name, _G2.PIV_Z, _G2.N15_SHIFT, {k: round(v[0], 2) for k, v in _ah.items()}, cb, ct, min(cc, key=lambda r: r[3])[4]))
    _G2.PIV_Z, _G2.N15_SHIFT = _env0[0], _env0[1]

# ------------------------------------------------------------------ S-STAND (clearance, deposited stand)
def stand_cloud(layers, step=0.25, grid=0.4, widen=None):
    sol = []
    for z, h, p in layers:
        q = sh.union_all([Polygon(g.exterior) for g in getattr(p, "geoms", [p])])
        if widen is not None and widen[0] <= z <= widen[1] and q.area < 5000:
            b = q.bounds; hw = max(abs(b[1]), abs(b[3]))
            if hw > 1e-3: q = affinity.scale(q, 1.0, widen[2] / hw, origin=(0, 0))
        sol.append((z, h, q))
    P = []
    for i, (z, h, q) in enumerate(sol):
        c = sh.get_coordinates(sh.segmentize(q.boundary, step))
        P.append(np.c_[c, np.full(len(c), z)]); P.append(np.c_[c, np.full(len(c), z - h)])
        for skin, zz in ((q if i + 1 == len(sol) else q.difference(sol[i + 1][2]), z), (None if i == 0 else q.difference(sol[i - 1][2]), z - h)):
            if skin is None or skin.is_empty: continue
            x0, y0, x1, y1 = skin.bounds
            X, Y = np.meshgrid(np.arange(x0, x1 + grid, grid), np.arange(y0, y1 + grid, grid))
            k = sh.contains_xy(skin, X.ravel(), Y.ravel())
            P.append(np.c_[X.ravel()[k], Y.ravel()[k], np.full(k.sum(), zz)])
    return np.vstack(P)


def qmin(tree, w, coarse=16):
    d0, _ = tree.query(w[::coarse], workers=-1)
    dd, ii = tree.query(w, distance_upper_bound=float(d0.min()) + 1e-6, workers=-1)
    k = int(np.argmin(dd)); return float(dd[k]), k, int(ii[k])


def clear(tree):
    st, sw = [], []
    for k, th in POSES:
        for nm, lst in SWEEP.items():
            for j, (al, p) in enumerate(lst):
                w = pose(p, th); d, i, _ = qmin(tree, w)
                (st if j == 0 else sw).append((d, nm, al, k, round(th, 3), w[i].round(2).tolist()))
    return min(st), min(sw + st)


SC = stand_cloud(SL); T = cKDTree(SC)
cs, cw = clear(T)
gate("S-STAND", cs[0] >= 0.50 and cw[0] >= 0.15, "gear %s vs the deposited stand (%d pts), seat poses %s: static (hang STLs, body %s) min %.3f (%s %s, %s, pitch %.3f, at %s); sweep -7..stop+1 min %.3f (%s alpha %s, %s); mins 0.50 / 0.15" % (
    gd.name, len(SC), ["%s %.3f" % p for p in POSES], "/".join("%.2f" % v[0] for v in AH.values()), cs[0], cs[1], cs[2], cs[3], cs[4], cs[5], cw[0], cw[1], cw[2], cw[3]))
gz = (base_top + 20.0, HM)
SCc = stand_cloud(SL, widen=(gz[0], gz[1] - 1.0, 9.5)); ccs, ccw = clear(cKDTree(SCc))
control("S-STAND-neck9.5", not (ccs[0] >= 0.50 and ccw[0] >= 0.15), "neck layers z %.1f..%.1f widened to |Y| 9.5: static %.3f (%s), sweep %.3f (%s %s)" % (gz[0], gz[1] - 1.0, ccs[0], ccs[1], ccw[0], ccw[1], ccw[2]))
hw_gear = max(max(abs(p.bounds[1]), abs(p.bounds[3])) for z, h, p in SL if gz[0] <= z <= gz[1] - 3.0 and p.area < 5000)
log("INFO neck half-width at gear height (z %.1f..%.1f, below the pad flare): max %.3f (B14 2.1 <= 4.0; the pad 4.2 is disclosed)" % (gz[0], gz[1] - 3.0, hw_gear))
progress("GATE S-STAND static %.3f sweep %.3f; ctl %.3f/%.3f" % (cs[0], cw[0], ccs[0], ccw[0]))

# ------------------------------------------------------------------ S-PRINT
def sprint(layers, txt):
    nsup = 0; role = ""
    for line in txt.splitlines():
        if line.startswith("; FEATURE:"): role = line[10:].strip().lower(); continue
        if "support" in role and line.startswith("G1 ") and " E" in line and "E-" not in line: nsup += 1
    iso = []; ov = (0.0, None); lean = (0.0, None)
    sol = [(z, h, sh.union_all([Polygon(g.exterior) for g in getattr(p, "geoms", [p])])) for z, h, p in layers]
    for i in range(1, len(sol)):
        z, h, q = sol[i]
        for c in getattr(q, "geoms", [q]):
            if c.intersection(sol[i - 1][2]).area < 1e-3: iso.append((round(z, 3), round(c.centroid.x, 2), round(c.centroid.y, 2)))
    # overhang: outward step of the outline against the layer 3 below (dz ~0.36; bead quantisation averaged), above the base rim
    for i in range(3, len(sol)):
        z, h, q = sol[i]; zb, _, qb = sol[i - 3]
        if z <= base_top + 0.5: continue
        new = q.difference(qb)
        if new.is_empty: continue
        c = sh.get_coordinates(sh.segmentize(new.exterior if hasattr(new, "exterior") else new.boundary, 0.1))
        if not len(c): continue
        d = sh.distance(qb, sh.points(c)).max()
        ang = math.degrees(math.atan2(d, z - zb))
        if ang > ov[0]: ov = (ang, (round(z, 3), round(float(d), 3)))
    # lean: neck layer centroid track over 1.0 windows, between the foot flare top and the pad
    nk = [(z, q.centroid.x, q.centroid.y) for z, h, q in sol if B10["foot"]["z_top"] + 0.5 <= z <= float(cl[0, 1]) - 0.5]
    for j in range(len(nk)):
        k = j
        while k < len(nk) and nk[k][0] - nk[j][0] < 1.0: k += 1
        if k >= len(nk): break
        a_ = math.degrees(math.atan2(math.hypot(nk[k][1] - nk[j][1], nk[k][2] - nk[j][2]), nk[k][0] - nk[j][0]))
        if a_ > lean[0]: lean = (a_, round(nk[j][0], 2))
    return nsup, iso, ov, lean


txt = raw1.decode(errors="ignore")
# one printed layer per Z: the slicer tags the sparse-infill share of a layer with LAYER_HEIGHT 0.4 (combined infill) and the
# rest 0.12, so the reader yields two keys at one Z (2.48, 52.04, 61.88). Union them; comparing a half layer as "the layer
# 3 below" read a phantom 4.1 mm step (s2 r2 84.95 deg at z 52.4, 79.5 at 62.24).
_zm = {}
for z, h, p in SL: _zm.setdefault(round(z, 3), []).append((h, p))
SLM = [(z, min(h for h, _ in v), sh.union_all([p for _, p in v])) for z, v in sorted(_zm.items())]
log("INFO S-PRINT reader: %d deposited keys -> %d printed layers (merged same-Z keys at %s)" % (len(SL), len(SLM), [z for z, v in sorted(_zm.items()) if len(v) > 1]))
ns, iso, ov, ln = sprint(SLM, txt)
gate("S-PRINT", ns == 0 and not iso and ln[0] <= 40.0 and ov[0] <= 45.0, "support extrusions %d; isolated starts %d %s; neck lean (deposited centroid, 1.0 windows) max %.2f at z %s (<= 40); overhang (outline step vs 3 layers below) max %.2f deg at %s (<= 45)" % (
    ns, len(iso), iso[:3], ln[0], ln[1], ov[0], ov[1]))
# control: a 55-deg segment: the neck layers over a 3.0 band at mid height sheared +X at tan 55 per mm (lean 55, overhang 55 on the trailing face)
zm = 0.5 * (B10["foot"]["z_top"] + float(cl[0, 1])); t55 = math.tan(math.radians(55.0))
SLc = []
for z, h, p in SLM:
    dx = -t55 * min(max(z - zm, 0.0), 3.0)   # sheared WITH the neck's own lean (-X, aft): a +X shear cancels the -37 lean
    SLc.append((z, h, affinity.translate(p, dx, 0.0) if z > zm and p.area < 5000 else p))
nsc, isoc, ovc, lnc = sprint(SLc, "")
control("S-PRINT-55deg", not (lnc[0] <= 40.0 and ovc[0] <= 45.0), "neck layers z %.2f..%.2f sheared 55 deg aft (-X, with the lean; rest shifted rigidly): lean %.2f, overhang %.2f at %s" % (zm, zm + 3.0, lnc[0], ovc[0], ovc[1]))
# control: a one-layer tab: one printed layer at the saddle (z ~52.0) carries an extra 2.0 x 2.0 patch outboard of the +X pad edge
_it = min(range(len(SLM)), key=lambda i: abs(SLM[i][0] - 52.0)); _zt, _ht, _pt = SLM[_it]
_tab = box(_pt.bounds[2] - 0.05, -1.0, _pt.bounds[2] + 1.95, 1.0)
SLt = list(SLM); SLt[_it] = (_zt, _ht, _pt.union(_tab))
_, _, ovt, _ = sprint(SLt, "")
control("S-PRINT-tab", not (ovt[0] <= 45.0), "one deposited layer z %.2f + a 2.0x2.0 tab at the +X pad edge: overhang %.2f at %s" % (_zt, ovt[0], ovt[1]))
# CAD check: downward faces of the print STL above the base, angle from vertical
mp = trimesh.load(RUN / "stand-print.stl", force="mesh"); fz = mp.triangles_center[:, 2]; nz = mp.face_normals[:, 2]
kk = (nz < -1e-6) & (fz > 0.05)
cad_ov = float(np.degrees(np.arcsin(np.clip(-nz[kk], 0, 1))).max()) if kk.any() else 0.0
wv = mp.area_faces[kk][np.degrees(np.arcsin(np.clip(-nz[kk], 0, 1))) > 45.0].sum() if kk.any() else 0.0
def cad_down(m):
    fz_ = m.triangles_center[:, 2]; nz_ = m.face_normals[:, 2]; k_ = (nz_ < -1e-6) & (fz_ > 0.05)
    # faces whose altitude (2*area/longest edge) is < 0.001 mm are boolean sliver residue: their normal is numerical
    # noise and nothing below 1 um is resolvable by the slicer; they are excluded from the gate and reported (INFO)
    T_ = m.triangles; L_ = np.linalg.norm(T_[:, [1, 2, 0]] - T_, axis=2).max(1); alt_ = 2 * m.area_faces / np.maximum(L_, 1e-12)
    k_ = k_ & (alt_ >= 0.001); kd_ = (nz_ < -1e-6) & (fz_ > 0.05) & (alt_ < 0.001)
    ad_ = np.degrees(np.arcsin(np.clip(-nz_[kd_], 0, 1))) > 45.0
    ang_ = np.degrees(np.arcsin(np.clip(-nz_[k_], 0, 1))); bad_ = ang_ > 45.0
    i_ = int(np.argmax(ang_)) if k_.any() else 0
    return (float(ang_.max()) if k_.any() else 0.0, float(m.area_faces[k_][bad_].sum()), int(bad_.sum()),
            m.triangles_center[k_][i_].round(3).tolist() if k_.any() else None, int(ad_.sum()), float(m.area_faces[kd_][ad_].sum()))
cd = cad_down(mp)
gate("S-PRINT-CAD", cd[1] == 0.0, "stand-print.stl downward faces above the bed (z > 0.05): max %.3f deg from vertical at %s; %d faces / %.4f mm2 steeper than 45 (== 0); excluded sub-micron slivers (altitude < 0.001) %d / %.6f mm2 (INFO, disclosed)" % (cd[0], cd[3], cd[2], cd[1], cd[4], cd[5]))
# control: a one-layer tab (2.0 x 2.0 x 0.12) on the neck side at mid height (flat underside = 90 deg)
zt_ = 0.5 * (B10["foot"]["z_top"] + float(cl[0, 1])); sec_ = mp.section([0, 0, 1], [0, 0, zt_]); bx_ = sec_.bounds
tab = trimesh.creation.box(bounds=[[bx_[1][0] - 0.3, -1.0, zt_], [bx_[1][0] + 1.7, 1.0, zt_ + 0.12]])
cdc = cad_down(trimesh.util.concatenate([mp, tab]))
control("S-PRINT-CAD-tab", cdc[1] > 0.0, "one-layer tab 2.0x2.0x0.12 at the neck +X side z %.2f: max %.2f deg, %d faces / %.4f mm2 steeper than 45" % (zt_, cdc[0], cdc[2], cdc[1]))
progress("GATE S-PRINT sup %d iso %d lean %.1f ov %.1f; ctl lean %.1f ov %.1f" % (ns, len(iso), ln[0], ov[0], lnc[0], ovc[0]))

out = dict(run=str(RUN), gear=str(gd), plate1_sha=hashlib.sha256(raw1).hexdigest(), stand=dict(grams=ST1["grams"], time=ST1["time"], dep_g=m_st, cg=cg_st.tolist()),
           flex={k: v[0] for k, v in FL.items()}, s_axis=ax_vals, stress=smax[:3], tip={k: v[0][0] for k, v in TP.items()}, height=[hb, ht], s_stand=[cs[:3], cw[:3]],
           s_print=dict(support=ns, iso=len(iso), lean=ln[0], overhang=ov[0], cad_ov=cad_ov), bad=BAD, lines=LINES)
(OUT / "gates-world.json").write_text(json.dumps(out, indent=1, default=str))
(OUT / "gate-lines-world.txt").write_text("\n".join(LINES) + "\nEXIT %d (%s)\n" % (1 if BAD else 0, ", ".join(BAD) or "all gates PASS, all controls FAIL"))
print("WORLD-DONE bad=%s" % BAD)
