"""N10 G2 B9 stand gates (B7 gates + the B9 rib peg: PEG-FIT on the non-rib faces, S-YAW with controls c1/c2) on the deposits (STAND plate 1, CTL plate 2 of RUN/sliced.3mf). Each gate has a control that must FAIL.
usage: g2_gates.py RUN [--gear DIR]   (exit 1 on any gate FAIL or control MISSED)"""
import sys, json, zipfile, hashlib, argparse, time
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, Point, box, LineString
from shapely import affinity
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from g2_common import *  # noqa
sys.path.insert(0, str(R / "gear/g1/src")); sys.path.insert(0, str(R / "gear/src"))
import n10_g1_slice as G1S  # noqa

ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--gear", default=None); ap.add_argument("--tag", default="")
ap.add_argument("--out", required=True); ap.add_argument("--rows", default=None)
ap.add_argument("--c1", default=None, help="run1 sliced.3mf (ribless peg, S-YAW control c1)")
A = ap.parse_args()
RUN = Path(A.run).resolve()
OUT = Path(A.out).resolve(); OUT.mkdir(parents=True, exist_ok=True)
B = json.loads((RUN / "build.json").read_text()); HM = B["HM"]
CG = cg_final(); m_air = CG["total_g"]; cg_b = np.array(CG["CG"])
RHO = 1.24e-3                      # g/mm3 PLA (deposited volume -> g)
LINES, BAD = [], []


def log(s):
    print(s, flush=True); LINES.append(s)


def gate(name, ok, msg):
    log("GATE %s: %s -> %s" % (name, msg, "PASS" if ok else "FAIL"))
    if not ok: BAD.append("GATE " + name)


def control(name, failed, msg):
    log("CONTROL %s: %s -> %s" % (name, msg, "FAIL (as required)" if failed else "MISSED (control passed)"))
    if not failed: BAD.append("CONTROL " + name)


def progress(s):
    with open(R / "gear/progress.log", "a") as f:
        f.write("g2 %s %s\n" % (time.strftime("%H:%M"), s))


# ------------------------------------------------------------------ deposits
with zipfile.ZipFile(RUN / "sliced.3mf") as z:
    raw1 = z.read("Metadata/plate_1.gcode"); raw2 = z.read("Metadata/plate_2.gcode")
SHA = dict(sliced_3mf=sha(RUN / "sliced.3mf"), plate1_gcode=hashlib.sha256(raw1).hexdigest(), plate2_gcode=hashlib.sha256(raw2).hexdigest(),
           stand_print_stl=sha(RUN / "stand-print.stl"), stand_body_stl=sha(RUN / "stand-body.stl"))
ST1, ST2 = G1S.plate_stats(raw1), G1S.plate_stats(raw2)
L1, M1 = G1S.read_plate(raw1, {"stand": (np.array([40., 60.]), np.array([216., 196.]))})
L2, M2 = G1S.read_plate(raw2, {"peg": (np.array([155., 120.]), np.array([181., 136.])), "post": (np.array([189., 120.]), np.array([207., 136.])),
                                "ribpeg": (np.array([75., 120.]), np.array([101., 136.]))})
toW = lambda g, c=(128.0, 128.0): affinity.translate(g, -c[0], -c[1])
SL = sorted([(z, h, toW(p)) for (z, h), p in L1["stand"].items()])      # world layers (z top, h, polygon)
CP = sorted([(z, h, toW(p, (168.0, 128.0))) for (z, h), p in L2["peg"].items()])
CQ = sorted([(z, h, toW(p, (198.0, 128.0))) for (z, h), p in L2["post"].items()])
CR = sorted([(z, h, toW(p, (88.0, 128.0))) for (z, h), p in L2["ribpeg"].items()])
SOCK = Polygon(B["socket_poly_world"])


def peg_layers(layers, zmin=-1, zmax=1e9):
    """isolated peg sections: the layer component holding the axis, inside the socket footprint"""
    out = []
    for z, h, p in layers:
        if z < zmin or z > zmax: continue
        for g in getattr(p, "geoms", [p]):
            if g.convex_hull.contains(Point(0, 0)):          # sparse infill: the axis may fall in an infill gap
                if SOCK.buffer(0.10, join_style="mitre").contains(g): out.append((z, h, g))
    return out


PEGL = peg_layers(SL)
z_iso_lo, z_top_dep = PEGL[0][0] - PEGL[0][1], PEGL[-1][0]
straight = [(z, h, g) for z, h, g in PEGL if z <= z_top_dep - 0.55]
pb = np.array([g.bounds for _, _, g in straight])
PEG = dict(minx=pb[:, 0].min(), miny=pb[:, 1].min(), maxx=pb[:, 2].max(), maxy=pb[:, 3].max(), top=z_top_dep, iso_lo=z_iso_lo)
B9 = B["b9"]; RIBS = [tuple(r) for r in B9["ribs"]]; RIBWIN = 0.70          # rib + root fillets + deposit spread, excluded from the non-rib play


def norib(g):
    for side, xc in RIBS:
        g = g.difference(box(xc - RIBWIN, 0.0, xc + RIBWIN, 10.0) if side > 0 else box(xc - RIBWIN, -10.0, xc + RIBWIN, 0.0))
    return g


nb = np.array([norib(g).bounds for _, _, g in straight])
PEG_NR = dict(PEG, miny=nb[:, 1].min(), maxy=nb[:, 3].max())
CPL = peg_layers(CP, 2.5, 12.5); cb = np.array([g.bounds for _, _, g in CPL])
CPEG = dict(minx=cb[:, 0].min(), miny=cb[:, 1].min(), maxx=cb[:, 2].max(), maxy=cb[:, 3].max(), top=PEG["top"])   # same engaged rows as the stand peg


# ------------------------------------------------------------------ socket rows (deposited, body frame) -> corners
def rows(path, lo=8.59, hi=19.76):
    d = json.loads(Path(path).read_text()); out = []
    for r in d["rows"]:
        if lo <= r["z"] <= hi and r["yp"] is not None and r["rear"] - r["front"] > 9 and r["yp"] - r["yn"] > 5:
            out.append((r["z"], r["front"], r["rear"], r["yp"], r["yn"]))
    return np.array(out), d


def corners(rw, h=0.12):
    """per row: front/rear wall corners at the layer top and bottom (x side), and the +-y walls (y side)"""
    z, f, r, yp, yn = rw.T
    xs = np.r_[f, f, r, r]; zs = np.r_[z, z - h, z, z - h]; kind = np.r_[np.zeros(2 * len(z)), np.ones(2 * len(z))]
    ys = np.r_[yp, yp, yn, yn]; zy = np.r_[z, z - h, z, z - h]; ky = np.r_[np.full(2 * len(z), 2), np.full(2 * len(z), 3)]
    xc = np.interp(zy, z, (f + r) / 2)
    P = np.r_[np.c_[xs, np.zeros_like(xs), zs], np.c_[xc, ys, zy]]
    return P, np.r_[kind, ky]


def pose_pts(P, th, dx=0.0, dz=0.0, roll=0.0, yaw=0.0):
    w = (P - M) @ rot(th).T
    if roll:
        c, s = np.cos(np.radians(roll)), np.sin(np.radians(roll)); w = w @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T
    if yaw:
        c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); w = w @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T
    return w + np.array([dx, 0, HM + dz])


def peg_gaps(Pw, kind, peg):
    """min gap per side (front, rear, +y, -y) between socket wall corners and the peg's deposited extremes; corners above the peg top ignored"""
    eng = Pw[:, 2] <= peg["top"]
    g = np.full(len(Pw), np.inf)
    g[kind == 0] = peg["minx"] - Pw[kind == 0, 0]
    g[kind == 1] = Pw[kind == 1, 0] - peg["maxx"]
    g[kind == 2] = Pw[kind == 2, 1] - peg["maxy"]
    g[kind == 3] = peg["miny"] - Pw[kind == 3, 1]
    g[~eng] = np.inf
    return [float(g[kind == k].min()) for k in range(4)]


ROWS = Path(A.rows) if A.rows else AIR / "a2/s-axis-s10.json"
RW, RJ = rows(ROWS)
RJ.setdefault("slice_sha256", CG["slices"]["fore"][1])
RC, RCJ = rows(AIR / "a2/s-axis-ctl-n9-15deg.json")
PC, KC = corners(RW)

# ------------------------------------------------------------------ sockets v2 STAND (A2 10-deg re-cut) vs the build and the deposited rows
import trimesh
SV2 = AIR / "sockets/socket-STAND.stl"
sv2_sha = sha(SV2)
sums = {l.split()[1]: l.split()[0] for l in (AIR / "sockets/SHA256SUMS").read_text().splitlines() if l.strip()}
mv2 = trimesh.load(SV2, force="mesh")
vw = (mv2.vertices - M) @ rot(PITCH).T                  # v2 prism in the stand frame (axis -> +z, mouth centre at 0)
ax_b = None
_n = mv2.face_normals[mv2.face_normals[:, 2] > 0.9]          # roof faces (perpendicular to the axis; the mouth end is the horizontal z 7.3 cut)
ax_b = _n.mean(0) / np.linalg.norm(_n.mean(0))
tilt = float(np.degrees(np.arctan2(-ax_b[0], ax_b[2])))
bot = vw[vw[:, 2] < vw[:, 2].min() + 3.0]; top_ = vw[vw[:, 2] > vw[:, 2].max() - 0.01]
from shapely.geometry import MultiPoint
sec_v2 = MultiPoint([tuple(p) for p in vw[:, :2]]).convex_hull
sock_b = Polygon(B["socket_poly_world"])
hd = float(max(sec_v2.hausdorff_distance(sock_b), 0.0))
depth_v2 = float(top_[:, 2].mean())
# horizontal body-frame section of the v2 prism at each deposited row z -> CAD front/rear/+y/-y; deposited minus CAD
cad = []
for z, f, r, yp, yn in RW:
    s = mv2.section(plane_origin=[0, 0, z - 0.06], plane_normal=[0, 0, 1])
    if s is None: continue
    q = s.vertices; cad.append((z, q[:, 0].min(), q[:, 0].max(), q[:, 1].max(), q[:, 1].min(), f, r, yp, yn))
cad = np.array(cad)
dv = np.c_[cad[:, 5] - cad[:, 1], cad[:, 2] - cad[:, 6], cad[:, 7] - cad[:, 3], cad[:, 4] - cad[:, 8]]   # inward (+) = deposited wall inside CAD
log("INFO SOCKET-v2: %s sha256 %s (SHA256SUMS %s); 10 verts/16 faces watertight %s; axis tilt %.3f deg (body XZ); perp section %.3f x %.3f, "
    "Hausdorff to the run1 build socket_poly_world %.4f; mouth centre M %s, axial depth %.3f (build %.3f); deposited rows %s (%d rows) vs v2 CAD at mid-layer: "
    "wall inset front/rear/+y/-y max %.3f/%.3f/%.3f/%.3f median %.3f/%.3f/%.3f/%.3f mm" % (
        SV2.name, sv2_sha[:12], "match" if sums.get(SV2.name) == sv2_sha else "MISMATCH", mv2.is_watertight, tilt,
        sec_v2.bounds[2] - sec_v2.bounds[0], sec_v2.bounds[3] - sec_v2.bounds[1], hd, M.tolist(), depth_v2, AXIAL_DEPTH,
        ROWS.name, len(RW), *dv.max(0), *np.median(dv, 0)))
SOCKV2 = dict(sha=sv2_sha, tilt=tilt, hausdorff=hd, depth=depth_v2, rows=str(ROWS), n_rows=len(RW), inset_max=dv.max(0).tolist(), inset_med=np.median(dv, 0).tolist())
progress("gates start %s: deposits read (plate1 %s, plate2 %s); peg dep %.3f..%.3f x %.3f..%.3f, z %.2f..%.2f; socket rows %d" % (
    A.tag, SHA["plate1_gcode"][:12], SHA["plate2_gcode"][:12], PEG["minx"], PEG["maxx"], PEG["miny"], PEG["maxy"], PEG["iso_lo"], PEG["top"], len(RW)))

# ------------------------------------------------------------------ PEG-FIT
def fit(peg):
    Pw = pose_pts(PC, PITCH)
    # socket clear width per row (inner corners) vs the peg's extreme width -> centred per-side play
    n = len(RW)
    fx = Pw[KC == 0, 0].reshape(2, n).max(0); rx = Pw[KC == 1, 0].reshape(2, n).min(0)
    yp = Pw[KC == 2, 1].reshape(2, n).min(0); yn = Pw[KC == 3, 1].reshape(2, n).max(0)
    zf = Pw[KC == 0, 2].reshape(2, n).max(0)
    eng = zf <= peg["top"] if peg["top"] < 1e8 else np.ones(n, bool)
    wx = (rx - fx)[eng].min(); wy = (yp - yn)[eng].min()
    px = ((wx - (peg["maxx"] - peg["minx"])) / 2, (wy - (peg["maxy"] - peg["miny"])) / 2)
    return px, wx, wy, peg_gaps(Pw, KC, peg)


(pX, pY), wx, wy, sides = fit(PEG_NR)
(_, pYr), _, _, _ = fit(PEG)
gate("PEG-FIT", 0.15 <= pX <= 0.25 and 0.15 <= pY <= 0.25,
     "deposited peg %.3f x %.3f without the rib windows (x +-%.2f about %s), %.3f across the rib tips (z %.2f..%.2f) in the deposited STAND socket (%s rows %d, perp clear %.3f x %.3f): "
     "play/side X %.3f, non-rib Y %.3f (sides at the CAD-coaxial seat: front %.3f rear %.3f +y %.3f -y %.3f); band 0.15-0.25 (B9: the rest of the peg keeps 0.15-0.25; the ribs are gated in S-YAW; centred Y play across the rib tips %.3f, INFO)" % (
         PEG_NR["maxx"] - PEG_NR["minx"], PEG_NR["maxy"] - PEG_NR["miny"], RIBWIN, ["%+d@%+.2f" % r for r in RIBS], PEG["maxy"] - PEG["miny"], PEG["iso_lo"], PEG["top"], ROWS.name, len(RW), wx, wy, pX, pY, *sides, pYr))
(cX, cY), _, _, _ = fit(CPEG)
control("PEG-FIT-0.10", not (0.15 <= cX <= 0.25 and 0.15 <= cY <= 0.25),
        "CTL plate coupon peg (CAD %.2f/side) %.3f x %.3f in the same rows: play/side X %.3f Y %.3f" % (
            B["ctl_peg_clear_cad"], CPEG["maxx"] - CPEG["minx"], CPEG["maxy"] - CPEG["miny"], cX, cY))
progress("GATE PEG-FIT X %.3f Y %.3f/side; control 0.10 coupon X %.3f Y %.3f" % (pX, pY, cX, cY))

# ------------------------------------------------------------------ S-AXIS seat on the deposits (pad top vs deposited belly)
padP = Polygon(B["pad"])
gx = np.arange(-12.0, 8.0001, 0.1); gy = np.arange(-4.6, 4.6001, 0.1)
GXm, GYm = np.meshgrid(gx, gy, indexing="ij")
excl = SOCK.buffer(0.15, join_style="mitre")
mask = sh.contains_xy(padP.buffer(0.3), GXm.ravel(), GYm.ravel()) & ~sh.contains_xy(excl, GXm.ravel(), GYm.ravel())
ztop = np.full(GXm.size, np.nan)
for z, h, p in reversed(SL):
    if z < HM - 15: break
    need = np.isnan(ztop) & mask
    if not need.any(): break
    cov = sh.contains_xy(p, GXm.ravel()[need], GYm.ravel()[need])
    idx = np.flatnonzero(need)[cov]; ztop[idx] = z
PADZ = ztop.reshape(GXm.shape)
bd = np.load(RUN / "belly-dep.npz")
bx, by, bz = bd["GX"], bd["GY"], bd["zb"]
BX, BY = np.meshgrid(bx, by, indexing="ij")
okb = ~np.isnan(bz)
BELLY = np.c_[BX[okb], BY[okb], bz[okb]]                              # deposited belly bottom points (body)


def pad_lookup(x, y):
    i = np.rint((x - gx[0]) / 0.1).astype(int); j = np.rint((y - gy[0]) / 0.1).astype(int)
    ok = (i >= 0) & (i < len(gx)) & (j >= 0) & (j < len(gy))
    out = np.full(len(x), np.nan)
    out[ok] = PADZ[i[ok], j[ok]]
    return out


def seat_dz(th, dx=0.0, roll=0.0, yaw=0.0):
    """lowest dz with the deposited belly on or above the deposited pad top; returns dz, contact count"""
    Pw = pose_pts(BELLY, th, dx, 0.0, roll, yaw)
    zp = pad_lookup(Pw[:, 0], Pw[:, 1])
    k = ~np.isnan(zp)
    gap = Pw[k, 2] - zp[k]
    dz = -gap.min()
    return dz, int((gap + dz < 0.01).sum()), Pw[k][gap + dz < 0.01]


def cg_z(th, dx, dz, roll=0.0, yaw=0.0):
    return float(pose_pts(cg_b[None], th, dx, dz, roll, yaw)[0, 2])


def seat(rows_corners, th_grid, dx, peg=PEG, lift_max=3.0):
    """gravity seat: per pitch, the lowest dz on the pad, raised (<= lift_max) until the peg fits the socket rows; argmin CG z"""
    Pc, Kc = rows_corners
    best = None
    for th in th_grid:
        dz0, nc, _ = seat_dz(th, dx)
        for dz in np.arange(dz0, dz0 + lift_max + 1e-9, 0.01):
            g = peg_gaps(pose_pts(Pc, th, dx, dz), Kc, peg)
            if min(g) >= -1e-3:
                c = cg_z(th, dx, dz)
                if best is None or c < best[0] - 1e-9:
                    best = (c, th, dz, dz - dz0, g, nc)
                break
    return best


# play extremes at the nominal pitch: aft shift closes the front gap, forward shift closes the rear gap
g0 = peg_gaps(pose_pts(PC, PITCH), KC, PEG)
DX = {"aft (gravity down the 10-deg seat)": g0[0], "centred": 0.0, "fwd": -g0[1]}
TH = np.round(np.arange(9.0, 11.0001, 0.01), 3)
res = {}
for nm, dx in DX.items():
    res[nm] = seat((PC, KC), TH, dx)
ok_all = all(r is not None and abs(r[1] - PITCH) <= 0.5 for r in res.values())
txt = "; ".join("%s dx %+.3f: pitch %.2f (dz %+.3f, peg lift %.3f, pad contacts %d, peg gaps f/r/+y/-y %s)" % (
    nm, DX[nm], r[1], r[2], r[3], r[5], "/".join("%.3f" % v for v in r[4])) if r else "%s: NO SEAT" % nm for nm, r in res.items())
th_s = res["aft (gravity down the 10-deg seat)"][1] if res["aft (gravity down the 10-deg seat)"] else PITCH
dz_s = res["aft (gravity down the 10-deg seat)"][2] if res["aft (gravity down the 10-deg seat)"] else 0.0
dx_s = DX["aft (gravity down the 10-deg seat)"]
# roll and yaw seats (gravity on the conformal pad) at the loaded pitch
RG = np.round(np.arange(-0.6, 0.6001, 0.01), 3)
rl = min(RG, key=lambda r: cg_z(th_s, dx_s, seat_dz(th_s, dx_s, roll=r)[0], roll=r))
YG = np.round(np.arange(-2.5, 2.5001, 0.05), 3)
yw_dz = np.array([seat_dz(th_s, dx_s, yaw=y)[0] for y in YG])
yw_coarse = float(YG[np.argmin(yw_dz)])
# exact yaw: unrounded fine search (0.0005 deg) +-0.1 around the coarse minimum; the minimum-dz set (within 1e-9 mm) is reported whole
cset = YG[yw_dz <= yw_dz.min() + 1e-9]                     # coarse minimum set; its true ends lie within one coarse step
YF = np.arange(cset.min() - 0.05, cset.max() + 0.05 + 1e-12, 0.0005)
yf_dz = np.array([seat_dz(th_s, dx_s, yaw=float(y))[0] for y in YF])
kmin = np.flatnonzero(yf_dz <= yf_dz.min() + 1e-9)
yw = float(YF[kmin[0]]) if len(kmin) == 1 else float(YF[kmin].mean())
yw_set = (float(YF[kmin].min()), float(YF[kmin].max()), len(kmin))
yw_worst = float(max(abs(YF[kmin].min()), abs(YF[kmin].max())))
RF = rl + np.arange(-0.02, 0.02 + 1e-12, 0.0005)
rf_cz = np.array([cg_z(th_s, dx_s, seat_dz(th_s, dx_s, roll=float(r))[0], roll=float(r)) for r in RF])
rmin = np.flatnonzero(rf_cz <= rf_cz.min() + 1e-9)
rl_c = rl; rl = float(RF[rmin].mean())
rl_worst = float(max(abs(RF[rmin].min()), abs(RF[rmin].max())))
log("INFO YAW exact: coarse grid (0.05) first argmin %+.2f (coarse min set %s); fine 0.0005 deg over %+.4f..%+.4f: min seat dz %.6f at yaw %+.5f (set %d pts %+.5f..%+.5f, next node %+.5f above min; worst |yaw| %.5f); "
    "dz at 0.3000 %.6f, at 0.3500 %.6f, at 0.2500 %.6f; ROLL exact %+.5f (set %+.5f..%+.5f, coarse %+.2f)" % (
        yw_coarse, [round(float(v), 3) for v in cset], YF[0], YF[-1], yf_dz.min(), yw, yw_set[2], yw_set[0], yw_set[1], yw_set[1] + 0.0005, yw_worst,
        seat_dz(th_s, dx_s, yaw=0.3)[0], seat_dz(th_s, dx_s, yaw=0.35)[0], seat_dz(th_s, dx_s, yaw=0.25)[0], rl, float(RF[rmin].min()), float(RF[rmin].max()), rl_c))
YAWX = dict(coarse=yw_coarse, fine=yw, set=yw_set, worst=yw_worst, fine_grid=[float(YF[0]), float(YF[-1]), 0.0005],
            dz=dict(zip([round(float(y), 4) for y in YF[::20]], yf_dz[::20].tolist())), roll=rl, roll_set=[float(RF[rmin].min()), float(RF[rmin].max())])
L_peg = PEG["maxx"] - PEG["minx"]; yaw_play = np.degrees(np.arctan(2 * pY / L_peg))
# yaw band ends vs the method resolution (one 0.1 mm pad cell at the governing contact radius) and what the peg key could hold
_c = np.vstack([seat_dz(th_s, dx_s, yaw=float(y))[2] for y in (yw_set[0], yw, yw_set[1])])
r_c = float(np.hypot(_c[:, 0], _c[:, 1]).min()); res_c = float(np.degrees(0.1 / r_c))
yaw_015 = float(np.degrees(np.arctan(2 * 0.15 / (L_peg + 2 * (pX - 0.15)))))
p_need = float(np.tan(np.radians(0.3)) * L_peg / 2)
log("INFO YAW band: gravity seat neutral over yaw %+.4f..%+.4f (centre %+.4f, worst |yaw| %.4f; run1 +0.30 was the 0.05-grid node 0.3 exactly); governing pad contact radius %.2f mm -> "
    "one 0.1 mm pad cell = %.3f deg; peg side-play yaw (peg centred, no face bearing): deposited %.3f/side +-%.2f deg, at the ruled minimum 0.15/side +-%.2f deg; holding +-0.30 by side play alone needs <= %.3f/side "
    "(outside the ruled 0.15-0.25); at the loaded extreme the peg front face bears (gap 0), but the socket rows give each wall at its mid-point, so the front-corner pivot (2.67 mm half-width: 0.014 mm at 0.3 deg) is below the 0.1 mm pad cell and is not resolved by this method" % (
        yw_set[0], yw_set[1], yw, yw_worst, r_c, res_c, pY, yaw_play, yaw_015, p_need))
YAWX.update(contact_radius=r_c, res_deg=res_c, peg_play_deg=float(yaw_play), peg_play_015_deg=yaw_015, play_needed_per_side=p_need)


cgw = pose_pts(cg_b[None], th_s, dx_s, dz_s)[0]
d_h = float(np.hypot(cgw[0], cgw[1]))
gate("S-AXIS", ok_all and rl_worst <= 0.3,
     "pitch/roll (the yaw criterion is now S-YAW per B9; the gravity-seat yaw plateau below is INFO only): moment-loaded seat on the deposits (pad top plate 1 vs fore belly %s, v2 STAND socket deposited rows %s %s): %s; roll %.4f (worst over the min set %.4f); "
     "yaw: gravity seat neutral over %+.5f..%+.5f (centre %+.5f), worst over the min set %.5f; method resolution one 0.1 mm pad cell = %.2f deg "
     "(peg side-play yaw +-%.2f deg disclosed); CG to peg axis d %.2f (fwd) -> |d|>=2: loaded extreme governs; band 10.0+-0.5, roll 0+-0.3" % (
         str(bd["gsha"])[:12], ROWS.name, RJ["slice_sha256"][:12], txt, rl, rl_worst, yw_set[0], yw_set[1], yw, yw_worst, res_c, yaw_play, d_h))
PC15, KC15 = corners(RC)
TH15 = np.round(np.arange(9.0, 16.0001, 0.02), 3)
r15 = seat((PC15, KC15), TH15, 0.0, lift_max=12.0)
control("S-AXIS-15deg", r15 is None or abs(r15[1] - PITCH) > 0.5,
        "N9 15-deg deposited socket rows (%d, %s) on the same peg and pad: %s" % (
            len(RC), RCJ.get("slice_sha256", "?")[:12], ("seat pitch %.2f (peg lift %.3f)" % (r15[1], r15[3])) if r15 else "no seat"))
progress("GATE S-AXIS %s; roll %.2f; yaw plateau %+.4f..%+.4f worst %.4f; control 15deg %s" % (txt[:160], rl, yw_set[0], yw_set[1], yw_worst, ("%.2f" % r15[1]) if r15 else "no seat"))

# ------------------------------------------------------------------ S-YAW (B9): free yaw of the deposited ribbed peg in the deposited socket rows
_o = np.argsort(RW[:, 0]); RZ, RFR, RRR, RYP, RYN = RW[_o].T
ROWZ = RZ - 0.06                                                     # row mid-layer, body z


def to_body(Pw, th, dx, dz):
    return (Pw - np.array([dx, 0.0, HM + dz])) @ rot(th) + M


def row_of(zb):
    i = np.clip(np.searchsorted(ROWZ, zb), 1, len(ROWZ) - 1)
    j = np.where(np.abs(ROWZ[i] - zb) < np.abs(ROWZ[i - 1] - zb), i, i - 1)
    # engaged = inside the deposited rows' body-z extent (no socket wall below the first row: the belly mouth); a missing interior row takes its neighbour
    return j, (np.abs(ROWZ[j] - zb) <= 0.13) & (zb >= RZ[0] - 0.12) & (zb <= RZ[-1])


def wall_pts(layers, zmax):
    """world boundary points (x, y, layer mid z) of the engaged peg layers near the walls, densified to 0.02"""
    out = []
    for z, h, g in layers:
        if z > zmax: continue
        for q in getattr(g, "geoms", [g]):
            c = np.asarray(sh.segmentize(q.exterior, 0.02).coords)[:-1]
            c = c[(np.abs(c[:, 1]) > 2.2) | (np.abs(c[:, 0]) > 4.8)]
            out.append(np.c_[c, np.full(len(c), z - h / 2)])
    return np.vstack(out)


def yaw_slack(P, psi, free=True):
    """>= 0 when the peg points rotated by psi about the socket axis fit every deposited wall row: free = some (tx, ty) exists; else on the CAD-coaxial axis"""
    c, s_ = np.cos(np.radians(psi)), np.sin(np.radians(psi))
    Q = P.copy(); Q[:, 0] = c * P[:, 0] - s_ * P[:, 1]; Q[:, 1] = s_ * P[:, 0] + c * P[:, 1]
    Pb = to_body(Q, th_s, 0.0, dz_s)
    j, ok = row_of(Pb[:, 2]); xb, yb, j = Pb[ok, 0], Pb[ok, 1], j[ok]
    lo_y, hi_y = (RYN[j] - yb).max(), (RYP[j] - yb).min()
    lo_x, hi_x = (RFR[j] - xb).max(), (RRR[j] - xb).min()
    if free:
        return min(hi_y - lo_y, hi_x - lo_x)
    return min(hi_y, -lo_y, hi_x, -lo_x)


def first_contact(P, sign, free=True, step=0.01, top=6.0):
    """rotate from 0 in 0.01 deg steps to the first contact, then bisect to 0.001 deg; 0 if the peg does not fit at 0 (interference)"""
    s0 = yaw_slack(P, 0.0, free)
    if s0 < 0: return 0.0, s0
    a = 0.0
    while a < top and yaw_slack(P, sign * (a + step), free) >= 0: a += step
    lo, hi = a, a + step
    for _ in range(4):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if yaw_slack(P, sign * m, free) >= 0 else (lo, m)
    return sign * lo, s0


def rib_clear(layers, zmax):
    """per rib and engaged layer: the rib window (|x-xc| <= 0.30) minimum clearance to its deposited wall row, at the CAD-coaxial seat (yaw 0, dx 0, seat dz)"""
    out = {r: [] for r in RIBS}
    for z, h, g in layers:
        if z > zmax: continue
        c = np.vstack([np.asarray(sh.segmentize(q.exterior, 0.02).coords)[:-1] for q in getattr(g, "geoms", [g])])
        for side, xc in RIBS:
            w = c[(np.abs(c[:, 0] - xc) <= 0.30) & (np.sign(c[:, 1]) == side) & (np.abs(c[:, 1]) > 2.0)]
            if not len(w): continue
            Pb = to_body(np.c_[w, np.full(len(w), z - h / 2)], th_s, 0.0, dz_s)
            j, ok = row_of(Pb[:, 2])
            crest = np.abs(w[:, 0] - xc) <= 0.10
            if not ok[crest].all() or not crest.any(): continue          # the rib crest must lie inside the deposited rows (else not engaged at this layer)
            cl = (RYP[j[ok]] - Pb[ok, 1]) if side > 0 else (Pb[ok, 1] - RYN[j[ok]])
            out[(side, xc)].append((z, float(cl.min())))
    return out


def syaw(layers, zmax_pts, zmax_band):
    P = wall_pts(layers, zmax_pts)
    fp, s0 = first_contact(P, +1); fn, _ = first_contact(P, -1)
    xp, x0 = first_contact(P, +1, free=False); xn, _ = first_contact(P, -1, free=False)
    rc = rib_clear(layers, zmax_band)
    return dict(free=(fp, fn), fixed=(xp, xn), slack0=s0, fixed_slack0=x0, n_pts=len(P), layers=len(layers),
                rib={"%+d@%+.2f" % k: v for k, v in rc.items()})


def rib_summary(rc):
    return "; ".join("%s n %d min %+.3f med %+.3f max %+.3f" % (k, len(v), min(c for _, c in v), float(np.median([c for _, c in v])), max(c for _, c in v)) if v else "%s none" % k for k, v in rc.items())


Z_FULL = B9["rib_z"][1]
SY = syaw(straight, PEG["top"] - 0.55, Z_FULL)
band = [c for v in SY["rib"].values() for _, c in v]
band_ok = len(band) > 0 and all(len(v) > 0 for v in SY["rib"].values()) and -0.02 <= min(band) and max(band) <= 0.04
sa = res["aft (gravity down the 10-deg seat)"]
bear = sa is not None and sa[5] >= 1 and abs(sa[3]) < 0.0005
yaw_ok = abs(SY["free"][0]) <= 0.50 and abs(SY["free"][1]) <= 0.50
pairs = {}
for (sp, xp_), (sn, xn_) in (((1, -4.9), (-1, -4.9)), ((1, 4.9), (-1, RIBS[3][1]))):
    a_ = dict(SY["rib"]["%+d@%+.2f" % (sp, xp_)]); b_ = dict(SY["rib"]["%+d@%+.2f" % (sn, xn_)])
    zz = sorted(set(a_) & set(b_)); pairs["%+.2f/%+.2f" % (xp_, xn_)] = float(np.median([(a_[z] + b_[z]) / 2 for z in zz])) if zz else None
gate("S-YAW", yaw_ok and band_ok and bear and ok_all and rl_worst <= 0.3,
     "deposited ribbed peg (%d engaged layers, %d wall points) in the deposited STAND socket rows (%s, %d rows; socket-STAND %s): free yaw to first contact (0.01 deg steps, bisected to 0.001) "
     "psi+ %+.3f psi- %+.3f deg (|psi| <= 0.50); fixed CAD-coaxial axis psi+ %+.3f psi- %+.3f (INFO); deposited rib clearance at the CAD-coaxial seat per engaged layer (z <= %.3f): %s -> all in -0.02..+0.04: %s "
     "(centred per pair, median: %s); seat still bears on the pad: contacts %d, peg lift %.3f; pitch %.2f (10.0+-0.5), roll %.4f (<= 0.3); gravity-seat yaw plateau %+.4f..%+.4f INFO only" % (
         SY["layers"], SY["n_pts"], ROWS.name, len(RW), sv2_sha[:12], SY["free"][0], SY["free"][1], SY["fixed"][0], SY["fixed"][1], Z_FULL, rib_summary(SY["rib"]), band_ok,
         ", ".join("%s %+.3f" % kv for kv in pairs.items() if kv[1] is not None), sa[5] if sa else -1, sa[3] if sa else -1, th_s, rl, yw_set[0], yw_set[1]))
# c1: the run1 ribless deposited peg, same rows, same method
C1 = Path(A.c1) if A.c1 else G2 / "run1/sliced.3mf"
with zipfile.ZipFile(C1) as z:
    rawc1 = z.read("Metadata/plate_1.gcode")
Lc1, _ = G1S.read_plate(rawc1, {"stand": (np.array([40., 60.]), np.array([216., 196.]))})
PEGL1 = peg_layers(sorted([(z, h, toW(p)) for (z, h), p in Lc1["stand"].items()]))
st1 = [(z, h, g) for z, h, g in PEGL1 if z <= PEGL1[-1][0] - 0.55]
SY1 = syaw(st1, PEGL1[-1][0] - 0.55, Z_FULL)
control("S-YAW-c1-ribless", max(abs(SY1["free"][0]), abs(SY1["free"][1])) > 0.50,
        "run1 ribless deposited peg (%s plate 1 sha %s, %d layers): free yaw psi+ %+.3f psi- %+.3f deg (fixed axis %+.3f/%+.3f); B9 expects about +-2.14" % (
            C1.parent.name, hashlib.sha256(rawc1).hexdigest()[:12], SY1["layers"], SY1["free"][0], SY1["free"][1], SY1["fixed"][0], SY1["fixed"][1]))
# c2: the CTL rib coupon (ribs cut to a deposited 0.10/side), its straight layers mapped in order onto the stand's engaged layer heights
CRL = peg_layers(CR, 2.6, 12.9)
st2 = [(z, h, CRL[k % len(CRL)][2]) for k, (z, h, _) in enumerate(straight)]
SY2 = syaw(st2, PEG["top"] - 0.55, Z_FULL)
b2 = [c for v in SY2["rib"].values() for _, c in v]
control("S-YAW-c2-rib0.10", max(abs(SY2["free"][0]), abs(SY2["free"][1])) > 0.50,
        "CTL plate rib coupon (CAD h %.2f, %d deposited layers z 2.6..12.9 mapped onto the stand's %d engaged heights): deposited rib clearance %s; free yaw psi+ %+.3f psi- %+.3f deg (fixed axis %+.3f/%+.3f); B9 expects about 1.17" % (
            B9["rib_h_ctl_cad"], len(CRL), len(straight), rib_summary(SY2["rib"]), SY2["free"][0], SY2["free"][1], SY2["fixed"][0], SY2["fixed"][1]))
SYAW = dict(stand=SY, c1=SY1, c2=SY2, band_ok=band_ok, bear=bear, pairs=pairs, c1_path=str(C1))
progress("GATE S-YAW psi %+.3f/%+.3f (fixed %+.3f/%+.3f), ribs %s..%s, bears %s; c1 %+.2f/%+.2f, c2 %+.2f/%+.2f" % (
    SY["free"][0], SY["free"][1], SY["fixed"][0], SY["fixed"][1], "%+.3f" % min(band) if band else "-", "%+.3f" % max(band) if band else "-", bear,
    SY1["free"][0], SY1["free"][1], SY2["free"][0], SY2["free"][1]))

# ------------------------------------------------------------------ STRESS (peg root, bending across layers)
def zmod(poly):
    from shapely.geometry.polygon import orient
    p = orient(poly, 1.0); I = 0.0; Ar = 0.0; Sx = 0.0
    for ring, sgn in [(p.exterior, 1)] + [(r, 1) for r in p.interiors]:
        c = np.array(ring.coords); x0, y0, x1, y1 = c[:-1, 0], c[:-1, 1], c[1:, 0], c[1:, 1]
        cr = x0 * y1 - x1 * y0
        Ar += cr.sum() / 2; Sx += ((x0 + x1) * cr).sum() / 6; I += ((x0 ** 2 + x0 * x1 + x1 ** 2) * cr).sum() / 12
    xc = Sx / Ar; Ic = I - Ar * xc ** 2
    xs = np.array(poly.exterior.coords)[:, 0]
    return Ic / max(xs.max() - xc, xc - xs.min()), Ar


Mom = m_air / 1000 * 9.81 * d_h
zr = [(zmod(g)[0], z) for z, h, g in straight]
Zr, zr_z = min(zr)
Zroot = zr[0][0]                                       # lowest isolated layer (the root, at the pad pocket floor)
sig = Mom / Zr
gate("STRESS", sig <= 8.0, "sigma = m g d / Z_root = %.4f kg x 9.81 x %.2f mm / %.2f mm3 (min over %d straight deposited peg layers z %.2f..%.2f, at z %.2f; root layer Z %.2f; bending about Y across layers; sparse infill as deposited) = %.3f MPa; cap 8" % (
    m_air / 1000, d_h, Zr, len(straight), straight[0][0], straight[-1][0], zr_z, Zroot, sig))
QL = [(z, h, g) for z, h, g in CQ if 3.0 <= z <= 12.0]
Zq = min(zmod(max(getattr(g, "geoms", [g]), key=lambda q: q.area))[0] for z, h, g in QL)
sq = Mom / Zq
qb = np.array([max(getattr(g, "geoms", [g]), key=lambda q: q.area).bounds for _, _, g in QL])
log("CONTROL STRESS-4x3: SUPERSEDED by B7 §2 (deposited 4 x 3 root post %.2f x %.2f, Z %.2f mm3, sigma %.3f MPa at d %.2f is below the 8 MPa cap, so it cannot fail; retired, not counted)" % (
    np.median(qb[:, 2] - qb[:, 0]), np.median(qb[:, 3] - qb[:, 1]), Zq, sq, d_h))
# B7 §2 control: the same deposited post, every root-layer section scaled 0.6x in X and Y about its centroid (2.4 x 1.8; Z x 0.6^3 = 0.216), same CG, d, formula
QS = [affinity.scale(max(getattr(g, "geoms", [g]), key=lambda q: q.area), 0.6, 0.6, origin="centroid") for z, h, g in QL]
Zs = min(zmod(q)[0] for q in QS)
ss = Mom / Zs
sb = np.array([q.bounds for q in QS])
control("STRESS-2.4x1.8", ss > 8.0, "B7 §2: the deposited CTL-plate root post (%d layers z %.2f..%.2f) with each root section scaled 0.6x in X and Y about its centroid -> %.2f x %.2f (Y x X, depth along X), "
        "Z %.4f mm3 = %.4f x the unscaled %.4f; same CG, d and formula: sigma = %.4f kg x 9.81 x %.2f mm / %.4f mm3 = %.2f MPa; cap 8" % (
            len(QL), QL[0][0], QL[-1][0], np.median(sb[:, 3] - sb[:, 1]), np.median(sb[:, 2] - sb[:, 0]), Zs, Zs / Zq, Zq, m_air / 1000, d_h, Zs, ss))
# the alternative reading (the stand's own governing peg section scaled to 2.4 x 1.8, long side kept along X) is reported for information
gsec = min(((zmod(g)[0], g) for z, h, g in straight), key=lambda t: t[0])[1]
gx0, gy0, gx1, gy1 = gsec.bounds
Za = zmod(affinity.scale(gsec, 2.4 / (gx1 - gx0), 1.8 / (gy1 - gy0), origin="centroid"))[0]
log("INFO STRESS-alt: the stand peg's own governing deposited section (z %.2f, %.3f x %.3f) scaled to 2.4 (X) x 1.8 (Y): Z %.4f mm3, sigma %.2f MPa (also > 8)" % (
    zr_z, gx1 - gx0, gy1 - gy0, Za, Mom / Za))
# reconcile the printed STRESS values: cg-final-b4.json (superseded 15:34) vs cg-final.json (c88, current)
CG4 = json.loads((AIR / "a2/cg-final-b4.json").read_text())
cgw4 = pose_pts(np.array(CG4["CG"])[None], th_s, dx_s, dz_s)[0]; d4 = float(np.hypot(cgw4[0], cgw4[1]))
M4 = CG4["total_g"] / 1000 * 9.81 * d4
log("INFO STRESS-reconcile: cg-final-b4 (bal2/d50, superseded 15:34) %.2f g, X_CG %.3f, d %.2f -> peg %.3f MPa, 4x3 %.3f MPa, 2.4x1.8 %.2f MPa; "
    "cg-final c88 (current, sha %s) %.2f g, X_CG %.3f, d %.2f -> peg %.4f MPa (printed 0.30 at 2 dp), 4x3 %.3f, 2.4x1.8 %.2f MPa; final = c88" % (
        CG4["total_g"], CG4["CG"][0], d4, M4 / Zr, M4 / Zq, M4 / Zs, sha(AIR / "a2/cg-final.json")[:12], m_air, cg_b[0], d_h, sig, sq, ss))
progress("GATE STRESS sigma %.4f MPa (Z %.2f, d %.2f, c88 CG); control 2.4x1.8 sigma %.2f -> %s; 4x3 (%.2f) SUPERSEDED by B7 §2" % (sig, Zr, d_h, ss, "FAIL" if ss > 8 else "MISSED", sq))

# ------------------------------------------------------------------ MASS, BED, plate totals
vol = sum(v[0] for v in M1["stand"].values()); mom = sum(v[1] for v in M1["stand"].values())
m_st = vol * RHO; cg_st = mom / vol - np.array([128.0, 128.0, 0.0])
gate("MASS", float(ST1["grams"]) <= 80.0 and m_st <= 80.0, "stand plate slicer %s g (deposited model %.2f g at 1.24 g/cm3); cap 80; plate time %s" % (ST1["grams"], m_st, ST1["time"]))
FORE = CG["slices"]["fore"][0]
with zipfile.ZipFile(AIR / FORE) as z:
    stf = G1S.plate_stats(z.read("Metadata/plate_1.gcode"))
gfore = sum(float(v) for v in str(stf["grams"]).split(","))
control("MASS-fore", gfore > 80.0, "same parser and cap on the chosen fore plate (%s): %s g = %.2f g" % (FORE, stf["grams"], gfore))


def margin(raw, shift=0.0):
    import re
    body = raw.decode(errors="ignore"); body = body.split("; MACHINE_START_GCODE_END")[-1].split("; MACHINE_END_GCODE_START")[0]
    xs = []; role = ""
    for line in body.splitlines():
        if line.startswith("; FEATURE:"): role = line[10:].strip(); continue
        if line.startswith(("G1 ", "G2 ", "G3 ")) and " E" in line and "E-" not in line and "tower" not in role.lower() and "prime" not in role.lower():
            m = re.search(r"X([-\d.]+)", line); n = re.search(r"Y([-\d.]+)", line)
            if m and n: xs.append((float(m[1]) + shift, float(n[1])))
    a = np.array(xs); lo, hi = a.min(0), a.max(0)
    return min(lo.min(), BED - hi.max()), lo, hi


mg, lo, hi = margin(raw1)
gate("BED", mg >= 3.0, "stand plate model+brim+support XY %s..%s, margin %.2f; min 3.0" % (lo.round(2).tolist(), hi.round(2).tolist(), mg))
mgc, _, _ = margin(raw1, shift=BED - hi.max() - 1.0 - 0.0)
control("BED-shift", mgc < 3.0, "same deposits shifted +X to 1.0 from the bed edge: margin %.2f" % mgc)
progress("GATE MASS %s g (dep %.1f), BED margin %.1f; controls fore %.1f g, shift %.2f" % (ST1["grams"], m_st, mg, gfore, mgc))

# ------------------------------------------------------------------ TIP (combined CG aircraft + stand, every foot edge)
first = SL[0][2]; hull = first.convex_hull
def tip(hullp, cgx_body=None):
    cb = cg_b.copy()
    if cgx_body is not None: cb[0] = cgx_body
    ca = pose_pts(cb[None], th_s, dx_s, dz_s)[0]
    c = (m_air * ca + m_st * cg_st) / (m_air + m_st)
    pts = np.array(hullp.exterior.coords)
    from shapely.geometry.polygon import orient
    pts = np.array(orient(hullp, 1.0).exterior.coords)
    best, fwd = 90.0, 90.0
    for p0, p1 in zip(pts[:-1], pts[1:]):
        e = p1 - p0; L = np.linalg.norm(e)
        if L < 1e-9: continue
        n = np.array([e[1], -e[0]]) / L                  # outward for CCW
        dist = float(np.dot(p0 - c[:2], n))
        ang = np.degrees(np.arctan2(dist, c[2]))
        best = min(best, ang)
        if n[0] < -0.5: fwd = min(fwd, ang)
    return best, fwd, c


tips = {nm: tip(hull, x) for nm, x in (("X_CG %.2f" % cg_b[0], None), ("X_CG_wc %.2f" % CG["X_CG_wc"], CG["X_CG_wc"]), ("B5 +0.5 %.2f" % (cg_b[0] + 0.5), cg_b[0] + 0.5))}
gate("TIP", all(v[0] >= 12.0 for v in tips.values()),
     "first-layer hull %.1f x %.1f, stand %.2f g at %s + aircraft %.2f g: " % (hull.bounds[2] - hull.bounds[0], hull.bounds[3] - hull.bounds[1], m_st, cg_st.round(2).tolist(), m_air)
     + "; ".join("%s: min %.1f deg, forward %.1f deg (CG %s)" % (k, v[0], v[1], v[2].round(2).tolist()) for k, v in tips.items()) + "; min 12")
cgc = tips["X_CG %.2f" % cg_b[0]][2]
cut = hull.intersection(box(cgc[0] - 2.0, -500, 500, 500))
tc = tip(cut)
control("TIP-front-cut", tc[0] < 12.0, "hull cut 2.0 in front of the combined CG (x %.2f): forward %.1f deg, min %.1f" % (cgc[0] - 2.0, tc[1], tc[0]))
progress("GATE TIP min %.1f deg (fwd %.1f); control cut %.1f" % (min(v[0] for v in tips.values()), min(v[1] for v in tips.values()), tc[0]))

# ------------------------------------------------------------------ CLEARANCES (gear vs the deposited stand)
def stand_cloud(step=0.25, grid=0.4):
    """deposited stand surface points: layer outlines at the layer top and bottom, up- and down-facing skins (infill gaps are internal)"""
    sol = [sh.union_all([Polygon(g.exterior) for g in getattr(p, "geoms", [p])]) for z, h, p in SL]
    P = []
    for i, (z, h, p) in enumerate(SL):
        q = sh.get_coordinates(sh.segmentize(sol[i].boundary, step))
        P.append(np.c_[q, np.full(len(q), z)]); P.append(np.c_[q, np.full(len(q), z - h)])
        for skin, zz in ((sol[i] if i + 1 == len(SL) else sol[i].difference(sol[i + 1]), z), (None if i == 0 else sol[i].difference(sol[i - 1]), z - h)):
            if skin is None or skin.is_empty: continue
            x0, y0, x1, y1 = skin.bounds
            X, Y = np.meshgrid(np.arange(x0, x1 + grid, grid), np.arange(y0, y1 + grid, grid))
            k = sh.contains_xy(skin, X.ravel(), Y.ravel())
            P.append(np.c_[X.ravel()[k], Y.ravel()[k], np.full(k.sum(), zz)])
    return np.vstack(P)


def qmin(tree, w, coarse=16):
    """exact min nearest distance of w to the tree: an unbounded pass on a 1/coarse subsample bounds the true min from above,
    then an exact pass with distance_upper_bound = that bound (every point at or below the true min is returned exactly)"""
    d0, _ = tree.query(w[::coarse], workers=-1)
    dd, ii = tree.query(w, distance_upper_bound=float(d0.min()) + 1e-6, workers=-1)
    k = int(np.argmin(dd))
    return float(dd[k]), k, int(ii[k])


SC = stand_cloud()
TREE = cTree = cKDTree(SC)
gd = Path(A.gear) if A.gear else gear_dir()
parts = gear_parts(gd)
# hang angle per bogie part fitted from the G1 table/hang STL pair (rigid rotation about the pin axis)
import trimesh
AH = {}
for nm, (kind, g, paths) in parts.items():
    if kind != "bogie": continue
    tb = trimesh.load(paths[0], force="mesh").vertices
    hv = trimesh.load(Path(str(paths[0]).replace("__table__", "__hang__")), force="mesh").vertices
    xpin = W_PIN if g == "W" else B_PIN
    sub = slice(None, None, max(1, len(tb) // 3000))
    rms = lambda al: float(np.sqrt(((bogie_rot(tb[sub], xpin, al) - hv[sub]) ** 2).sum(1).mean()))
    a0 = min(np.arange(-40, 40.001, 0.5), key=rms)
    best = min((rms(al), al) for al in np.arange(a0 - 0.6, a0 + 0.6001, 0.01))
    AH[nm] = (round(best[1], 2), best[0])
log("INFO hang angles fitted from G1 %s table->hang STLs (deg, rms mm): %s" % (gear_dir().name if not A.gear else Path(A.gear).name, json.dumps(AH)))
static, sweep, nose = [], [], []
lowz = 1e9
for nm, (kind, g, paths) in parts.items():
    pts = load_pts(paths, 4000)
    if kind == "fixed":
        w = b2w(pts, HM, th_s) + np.array([dx_s, 0, dz_s]); dm, k, i = qmin(TREE, w)
        static.append((dm, nm, "fixed", w[k], SC[i])); lowz = min(lowz, w[:, 2].min())
        if nm.startswith("N-wheel"): nose.append((dm, nm))
        continue
    xpin = W_PIN if g == "W" else B_PIN
    ah = AH[nm][0]; sg = 1.0 if ah >= 0 else -1.0
    hp = load_pts([Path(str(p).replace("__table__", "__hang__")) for p in paths], 4000)
    w = b2w(hp, HM, th_s) + np.array([dx_s, 0, dz_s]); dm, k, i = qmin(TREE, w)
    static.append((dm, nm, "hang %.2f" % ah, w[k], SC[i])); lowz = min(lowz, w[:, 2].min())
    for al in list(np.arange(-7.0, abs(ah) + 1.0 + 1e-9, 0.5)):
        w = b2w(bogie_rot(pts, xpin, sg * al), HM, th_s) + np.array([dx_s, 0, dz_s]); dm, k, i = qmin(TREE, w)
        sweep.append((dm, nm, round(float(sg * al), 2), w[k], SC[i])); lowz = min(lowz, w[:, 2].min())
    log("INFO clearance %s: static %.2f, sweep min %.2f" % (nm, static[-1][0], min(r[0] for r in sweep if r[1] == nm)))
smin = min(static, key=lambda r: r[0]); wmin = min(sweep + static, key=lambda r: r[0]); nmin = min(nose)
base_top = max(z for z, h, p in SL if p.area > 5000)
gate("CLEARANCE", smin[0] >= 0.50 and wmin[0] >= 0.15 and nmin[0] >= 5.0 and lowz - base_top >= 0.15,
     "gear %s vs deposited stand (%d pts): static (G1 hang STLs; W %.1f B %.1f nominal) min %.2f at %s; sweep -7..hang+1 (0.5 steps) min %.2f at %s alpha %s; "
     "nose tyre to stand/base %.2f (%s); lowest gear point %.2f above the base top %.2f (bogies hang free)" % (
         gd.name, len(SC), HANG["W"], HANG["B"], smin[0], smin[1], wmin[0], wmin[1], wmin[2], nmin[0], nmin[1], lowz - base_top, base_top))
# S-STAND control: the closest neck witness intrudes 0.25 into the gear part
neck = [r for r in static + sweep if r[4][2] > base_top + 0.3]
cw = min(neck, key=lambda r: r[0])
gpt, spt = cw[3], cw[4]; u = (gpt - spt) / np.linalg.norm(gpt - spt)
wit = spt + np.linspace(0, np.linalg.norm(gpt - spt) + 0.25, 400)[:, None] * u
T2 = cKDTree(np.vstack([SC, wit]))
pts = load_pts(parts[cw[1]][2], 4000)
if parts[cw[1]][0] == "bogie":
    if isinstance(cw[2], str) and cw[2].startswith("hang"):
        pts = load_pts([Path(str(p).replace("__table__", "__hang__")) for p in parts[cw[1]][2]], 4000)
    else:
        pts = bogie_rot(pts, W_PIN if parts[cw[1]][1] == "W" else B_PIN, cw[2])
w = b2w(pts, HM, th_s) + np.array([dx_s, 0, dz_s]); dmin = qmin(T2, w)[0]
control("S-STAND", dmin < 0.15, "neck witness at %s (closest neck point to %s %s, %.2f) extended 0.25 into the part: min clearance %.3f" % (
    spt.round(2).tolist(), cw[1], cw[2], cw[0], dmin))
progress("GATE CLEARANCE static %.2f sweep %.2f nose %.1f low %.1f; S-STAND control %.3f" % (smin[0], wmin[0], nmin[0], lowz - base_top, dmin))

# ------------------------------------------------------------------ summary
out = dict(hang_fit=AH, clearance=dict(static=[smin[0], smin[1], str(smin[2])], sweep=[wmin[0], wmin[1], str(wmin[2])], nose=list(nmin), low_above_base=lowz - base_top, sstand_ctl=dmin), tag=A.tag, run=str(RUN), gear=str(gd), HM=HM, sha=SHA, plate1=ST1, plate2=ST2, stand_mass_dep_g=m_st, stand_cg_world=cg_st.tolist(),
           peg=PEG, seat=dict(pitch=th_s, dx=dx_s, dz=dz_s, roll=rl, yaw=yw, yaw_play_peg_only=yaw_play, d=d_h,
                               all={k: (None if v is None else [v[1], v[2], v[3], v[4], v[5]]) for k, v in res.items()}),
           ctl15=(None if r15 is None else [r15[1], r15[2], r15[3]]), stress=dict(M_Nmm=Mom, Z=Zr, sigma=sig, ctl_4x3_superseded=dict(Z=Zq, sigma=sq), ctl_b7=dict(Z=Zs, sigma=ss, scale=0.6), alt_Z=Za, alt_sigma=Mom / Za, b4=dict(d=d4, sigma=M4 / Zr, ctl_4x3=M4 / Zq)), yaw_exact=YAWX, socket_v2=SOCKV2,
           tip={k: [v[0], v[1], v[2].tolist()] for k, v in tips.items()}, syaw=SYAW, peg_norib=PEG_NR, socket_stand_sha=sv2_sha, bad=BAD, lines=LINES)
(OUT / ("gates%s.json" % A.tag)).write_text(json.dumps(out, indent=1, default=float))
(OUT / ("gate-lines%s.txt" % A.tag)).write_text("\n".join(LINES) + "\nEXIT %d (%s)\n" % (1 if BAD else 0, ", ".join(BAD) or "all gates PASS, all controls FAIL"))
print("EXIT", 1 if BAD else 0, BAD)
sys.exit(1 if BAD else 0)
