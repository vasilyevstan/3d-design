"""N14 copy of n12/air/stand/g2_build_b10.py (s4a builder); only change: --column (N14 ruling §4, +0.70).
N10 B14 stand b10: tall white swan-neck on a thin oval base, aircraft at +15.0 deg; the b9 peg + conformal pad (+ ribs) unchanged
in the body frame (peg on the unchanged 10 deg socket axis, so 5 deg off world vertical).
usage: g2_build_b10.py OUT [--hm 48.0] [--neck 9.0,7.0] [--foot-x 22.0] [--ctl-lean 0]
Frames: body (table pose); socket frame S = the b9 'world' frame (b9 HM); world W: table z 0, M at (0,0,HM), pitch 15.
Writes OUT/stand-world.stl, stand-print.stl (world + bed centre), stand-body.stl, build.json, the CTL plate coupons."""
import sys, json, argparse, shutil
from pathlib import Path
import numpy as np
import manifold3d as md
import trimesh
from shapely.geometry import Polygon, Point, box
from shapely import affinity

sys.path.insert(0, str(Path(__file__).resolve().parent))
from g2_common import *  # noqa

B9 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/b10/b9s1")   # N11: frozen copy of n10/gear/g2/b9/s1 (byte-identical)
ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--hm", type=float, default=48.0, help="mouth centre height above the base top")
ap.add_argument("--neck", default="9.0,7.0", help="neck section perpendicular X (along the lean) x Y")
ap.add_argument("--foot-x", type=float, default=22.0, help="foot flare centre aft of M (world x)")
ap.add_argument("--flare", type=float, default=8.0, help="pad-to-neck flare length along the socket axis")
ap.add_argument("--base", default="156,64,3.0", help="oval base length, width, thickness")
ap.add_argument("--base-x", type=float, default=-3.0, help="base centre (world x)")
ap.add_argument("--max-lean", type=float, default=38.0)
ap.add_argument("--foot-in", type=float, default=8.0, help="neck bottom centre ahead of the foot centre")
ap.add_argument("--send", type=float, default=0.45, help="centreline slope at the foot")
ap.add_argument("--neck-scale", type=float, default=1.0, help="control: scale the neck section")
ap.add_argument("--s-neck", action="store_true", help="s2 (owner B14 sec 2.1): one continuous-curvature S from the pad bottom (socket axis) to the base top, pad taper and foot flare in one sweep")
ap.add_argument("--s-xb", type=float, default=17.0, help="S-neck: centreline x at the base top (world)")
ap.add_argument("--s-send", type=float, default=0.20, help="S-neck: centreline slope dx/d(-z) at the base top")
ap.add_argument("--s-taper", type=float, default=16.0, help="S-neck: pad -> neck section taper length (z)")
ap.add_argument("--s-flare", type=float, default=11.0, help="S-neck: neck -> foot flare length (z)")
ap.add_argument("--swan", action="store_true", help="s2 (critic r2 sec 3 + lead B14 sec 2.1): C2 swan S in world XZ, tapering elliptic section, pad kept only as a 44-deg saddle above the neck top")
ap.add_argument("--w-xfoot", type=float, default=20.5); ap.add_argument("--w-xtop", type=float, default=-0.5)
ap.add_argument("--w-ztop", type=float, default=47.0, help="neck top / saddle start (world z; belly at M is HM)")
ap.add_argument("--w-ramp", type=float, default=0.40); ap.add_argument("--w-send", type=float, default=0.05)
ap.add_argument("--w-dxtop", type=float, default=9.8); ap.add_argument("--w-dytop", type=float, default=7.0)
ap.add_argument("--w-zdx", type=float, default=40.0, help="N11 B15: dX taper end (world z)"); ap.add_argument("--w-zdy", type=float, default=30.0, help="N11 B15: dY taper end (world z)")
ap.add_argument("--w-cone-root", type=float, default=None, help="N11 S3C-ROOT fb1: cone angle in the root band (deg); default None = s3a")
ap.add_argument("--w-cone-root-h", type=float, default=0.72, help="N11 S3C-ROOT fb1: root band height above ztop")
ap.add_argument("--onpeg-z", type=float, default=54.0, help="N11 B15: hull-fix peg-face z threshold (world)")
ap.add_argument("--fill-deg", type=float, default=40.0, help="hull-fix fill wedge side angle from vertical (peg cuts stay 44)")
ap.add_argument("--w-cone", type=float, default=44.0, help="saddle underside angle from vertical")
ap.add_argument("--hull-fix", action="store_true", help="s2 r2: under every downward face > 45 deg above the bed (b9 rib/pad tunnels, peg ring-rib undersides at +15 pitch) add the prism swept from the face down 44 deg from vertical toward the body (d 0.3/0.5/0.8/1.2, iterated); the prism sides are <= 44 deg and its far cap is buried")
ap.add_argument("--fill-slivers", action="store_true", help="s2: plug the inherited b9 rib/pad sliver tunnels (section holes < 1 mm2)")
ap.add_argument("--column", type=float, default=0.0, help="N14 R-4: rigid column insert (mm). Everything at or above the neck top (mouth M, saddle start, peg-face threshold) rises by COLUMN; base and foot stay; the swan neck between them is stretched by COLUMN. s4a + 0.70 = N14 stand")
a = ap.parse_args()
a.hm += a.column; a.w_ztop += a.column; a.onpeg_z += a.column   # N14 column: the only change vs the N12 s4a builder
OUT = Path(a.out); OUT.mkdir(parents=True, exist_ok=True)
B = json.loads((B9 / "build.json").read_text())
HM9 = B["HM"]
BL, BW, TB = [float(v) for v in a.base.split(",")]
HM = TB + a.hm                                       # world z of M (base on the table, z 0)
NX, NY = [float(v) * a.neck_scale for v in a.neck.split(",")]
RC = 1.5


def s2w(v):
    """socket frame (b9 world, HM9) -> body -> b10 world"""
    return b2w(w2b(np.asarray(v, float), HM9, PITCH_SOCK), HM, PITCH)


def w2s(v):
    return b2w(w2b(np.asarray(v, float), HM, PITCH), HM9, PITCH_SOCK)


def cs(poly):
    from shapely.geometry.polygon import orient
    return md.CrossSection([np.array(orient(poly, 1.0).exterior.coords[:-1], dtype=np.float64)])


def load_man(path):
    m = trimesh.load(path, force="mesh")
    return md.Manifold(md.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))


def warp_man(man, f):
    return man.warp_batch(lambda v: f(np.asarray(v, dtype=np.float64)))


def rrect(lx, ly, r=RC, cx=0.0, cy=0.0):
    return box(cx - lx / 2, cy - ly / 2, cx + lx / 2, cy + ly / 2).buffer(-r).buffer(r, quad_segs=12)


def save(man, path, T=None):
    mg = man.to_mesh()
    v = np.array(mg.vert_properties)[:, :3]
    if T is not None: v = T(v)
    trimesh.Trimesh(v, np.array(mg.tri_verts), process=False).export(path)


# ---------------------------------------------------------------- 1. b9 peg + pad + ribs, unchanged in the body frame (socket frame cut at the pad bottom)
PAD = Polygon(B["pad"])
st9 = load_man(B9 / "stand-world.stl")
zlo9 = B["pad_zlo"]
keep = cs(PAD).extrude(60.0).translate((0, 0, zlo9))
top9 = st9 ^ keep
# ---------------------------------------------------------------- 2. flare: pad outline at the pad bottom -> neck section 'flare' below, along the socket axis (socket frame)
NCX = -2.0                                            # neck centre x in the socket frame (pad centre)
sec_s = rrect(NX, NY, cx=NCX)
flare = md.Manifold.batch_hull([cs(PAD).extrude(0.01).translate((0, 0, zlo9 - 0.005)),
                                cs(sec_s).extrude(0.01).translate((0, 0, zlo9 - a.flare))])
upper_s = top9 + flare
upper = warp_man(upper_s, s2w)
# flare bottom section centre (world) and the socket axis direction (world, downward)
c_fb = s2w(np.array([[NCX, 0.0, zlo9 - a.flare]]))[0]
d_ax = s2w(np.array([[0, 0, 0.0]]))[0] - s2w(np.array([[0, 0, 1.0]]))[0]
d_ax = d_ax / np.linalg.norm(d_ax)                   # world, pointing down the socket axis (x < 0: lower end forward)
lean0 = float(np.degrees(np.arctan2(d_ax[0], -d_ax[2])))

# ---------------------------------------------------------------- 3. swan neck centreline (world XZ): from the flare bottom along the axis, one smooth S to the foot
z_ft = TB + 4.0                                       # foot flare top
FL = (24.0, 12.0)                                    # foot flare at the base top
x_ft_top = a.foot_x - a.foot_in                     # neck bottom centre (the flare hull carries it to the foot centre)
z1, x1 = c_fb[2], c_fb[0]
s0 = d_ax[0] / -d_ax[2]                              # dx/d(-z) at the top (tan of the socket-axis lean)
u = np.linspace(0, 1, 401)
sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))


def profile(smax, send=None, r0=0.22, r1=0.22):
    send = a.send if send is None else send
    s = s0 + (smax - s0) * sm(u / r0)
    s = np.where(u > 1 - r1, smax + (send - smax) * sm((u - (1 - r1)) / r1), s)
    dz = (z1 - z_ft)
    x = x1 + np.concatenate([[0], np.cumsum((s[1:] + s[:-1]) / 2 * np.diff(u) * dz)])
    return s, x


lo, hi = 0.0, 3.0
for _ in range(60):
    mid = (lo + hi) / 2
    if profile(mid)[1][-1] < x_ft_top: lo = mid
    else: hi = mid
SL_, XL = profile(hi)
ZL = z1 - u * (z1 - z_ft)
LEAN = np.degrees(np.arctan(SL_))
assert LEAN.max() <= a.max_lean + 1e-6, "centreline lean %.2f > %.1f: the S cannot reach the foot" % (LEAN.max(), a.max_lean)
# neck: hull chain of world-horizontal slabs; horizontal X width = perpendicular NX / cos(lean) (perpendicular section stays NX x NY)
secs = []
for i in range(0, len(u), 8):
    lx = NX / np.cos(np.radians(LEAN[i]))
    secs.append(cs(rrect(lx, NY, cx=XL[i])).extrude(0.01).translate((0, 0, ZL[i] - 0.005)))
neck = None
for p, q in zip(secs[:-1], secs[1:]):
    h = md.Manifold.batch_hull([p, q])
    neck = h if neck is None else neck + h
# join: flare bottom (tilted with the socket frame) to the first horizontal slab
neck = neck + md.Manifold.batch_hull([warp_man(cs(sec_s).extrude(0.01).translate((0, 0, zlo9 - a.flare - 0.005)), s2w), secs[0]])
# foot flare: neck bottom slab -> 24 x 12 rounded rect at the base top, centred foot_x
foot = md.Manifold.batch_hull([secs[-1], cs(rrect(FL[0], FL[1], r=4.0, cx=a.foot_x)).extrude(0.01).translate((0, 0, TB - 0.3))])
if a.swan:
    from scipy.ndimage import gaussian_filter1d
    zb = TB - 0.30; ztop = a.w_ztop; H = ztop - zb
    ZL = np.arange(zb, ztop + 1e-9, 0.10); t = (ZL - zb) / H        # bottom -> top
    sm5 = lambda q: (lambda c: c ** 3 * (10 - 15 * c + 6 * c * c))(np.clip(q, 0, 1))
    shape = np.minimum(sm5(t / a.w_ramp), sm5((1 - t) / a.w_ramp))  # 0 at the ends, 1 on the mid plateau; C2
    integ = lambda f: np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(ZL))])
    # slope dX/dZ (critic sign: negative = leaning forward going up); X(top) - X(foot) fixed
    k = ((a.w_xtop - a.w_xfoot) / H + a.w_send) / np.mean(shape) if False else None
    base_ = -a.w_send * np.ones_like(t)
    kk = ((a.w_xtop - a.w_xfoot) - integ(base_)[-1]) / integ(shape)[-1]
    SLP = base_ + kk * shape
    XL = a.w_xfoot + integ(SLP)
    LEAN = np.degrees(np.arctan(SLP))                               # critic convention
    # horizontal X chord: monotone taper foot -> top, never below 9.0 / cos(lean) perpendicular
    tp = np.clip((ZL - zb) / (a.w_zdx - zb), 0, 1)
    dX = a.w_dxtop + (24.0 - a.w_dxtop) * (1 - tp) ** 2.2
    dX = np.maximum(dX, 9.05 / np.cos(np.radians(LEAN)))
    dX = gaussian_filter1d(dX, 8, mode="nearest"); dX = np.maximum.accumulate(dX[::-1])[::-1]
    dY = a.w_dytop + (14.0 - a.w_dytop) * np.clip(1 - (ZL - zb) / (a.w_zdy - zb), 0, 1) ** 2.2
    LEAN_DIFF = np.abs(np.gradient(LEAN, ZL))
    print("SWAN: foot (%.2f, %.2f) top (%.2f, %.2f); lean min %.2f at z %.2f, at z8 %.2f, z45 %.2f; max |dlean/dz| %.2f deg/mm; dX z4 %.2f z6 %.2f z38 %.2f z40..45 %.2f..%.2f; dY z4 %.2f min %.2f; perp min %.2f" % (
        XL[0], ZL[0], XL[-1], ZL[-1], LEAN.min(), ZL[LEAN.argmin()], np.interp(8, ZL, LEAN), np.interp(45, ZL, LEAN), LEAN_DIFF.max(),
        np.interp(4, ZL, dX), np.interp(6, ZL, dX), np.interp(38, ZL, dX), np.interp(40, ZL, dX), np.interp(45, ZL, dX), np.interp(4, ZL, dY), dY.min(), (dX * np.cos(np.radians(LEAN))).min()))
    assert -LEAN.min() <= min(a.max_lean, 40.0) + 1e-6
    step = 3
    secs = [cs(rrect(dX[i], dY[i], r=min(0.45 * dY[i], 0.49 * dX[i]), cx=XL[i])).extrude(0.01).translate((0, 0, ZL[i] - 0.005)) for i in range(0, len(ZL), step)]
    if (len(ZL) - 1) % step: secs.append(cs(rrect(dX[-1], dY[-1], r=0.45 * dY[-1], cx=XL[-1])).extrude(0.01).translate((0, 0, ZL[-1] - 0.005)))
    neck = md.Manifold.batch_boolean([md.Manifold.batch_hull([p, q]) for p, q in zip(secs[:-1], secs[1:])], md.OpType.Add)
    # saddle: the b9 pad+peg (body frame unchanged) kept only inside a cone that grows from the neck top section at w_cone from vertical
    top_sec = rrect(dX[-1], dY[-1], r=0.45 * dY[-1], cx=XL[-1]); tc = np.tan(np.radians(a.w_cone))
    if a.w_cone_root is None:   # s3a / s2c path, byte-unchanged
        cone = md.Manifold.batch_boolean([md.Manifold.batch_hull([cs(top_sec.buffer(tc * (z0 - ztop), quad_segs=16)).extrude(0.01).translate((0, 0, z0 - 0.005)),
                                                                  cs(top_sec.buffer(tc * (z0 + 0.25 - ztop), quad_segs=16)).extrude(0.01).translate((0, 0, z0 + 0.25 - 0.005))])
                                          for z0 in np.arange(ztop, ztop + 7.0, 0.25)], md.OpType.Add)
    else:   # S3C-ROOT fb1: piecewise cone offset, tan(root) up to ztop + h, then tan(w_cone); the kink z is a hull station
        tr_, hr_ = np.tan(np.radians(a.w_cone_root)), a.w_cone_root_h
        rof = lambda z: (z - ztop) * tr_ if z <= ztop + hr_ + 1e-12 else hr_ * tr_ + (z - ztop - hr_) * tc
        zs_ = np.unique(np.round(np.r_[np.arange(ztop, ztop + 7.0 + 1e-9, 0.25), ztop + hr_], 9))
        cone = md.Manifold.batch_boolean([md.Manifold.batch_hull([cs(top_sec.buffer(rof(z0), quad_segs=16)).extrude(0.01).translate((0, 0, z0 - 0.005)),
                                                                  cs(top_sec.buffer(rof(z1), quad_segs=16)).extrude(0.01).translate((0, 0, z1 - 0.005))])
                                          for z0, z1 in zip(zs_[:-1], zs_[1:])], md.OpType.Add)
    cone = cone + md.Manifold.cube((80, 80, 40)).translate((-40, -40, ztop + 7.0 - 0.01))
    full9 = warp_man(top9, s2w)
    upper = full9 ^ cone
    trimmed = full9 - cone
    tb_ = trimmed.bounding_box() if trimmed.volume() > 1e-6 else None
    print("SWAN saddle: pad+peg vol %.1f -> kept %.1f (trimmed %.1f, bbox %s); kept z %.2f..%.2f" % (full9.volume(), upper.volume(), trimmed.volume(),
          None if tb_ is None else np.round(tb_, 2).tolist(), upper.bounding_box()[2], upper.bounding_box()[5]))
    foot = neck; x_ft_top, z_ft, x1, z1 = XL[0], ZL[0], XL[-1], ZL[-1]
    LEAN = -LEAN[::-1]                                                 # back to the build.json convention (+ = lower end aft)
    XL, ZL = XL[::-1], ZL[::-1]                                        # pad end first
    FL_INFO = dict(swan=True, xfoot=a.w_xfoot, xtop=a.w_xtop, ztop=ztop, ramp=a.w_ramp, send=a.w_send, cone_deg=a.w_cone, **({} if a.w_cone_root is None else dict(cone_root_deg=a.w_cone_root, cone_root_h=a.w_cone_root_h)),
                   dX=np.c_[ZL[::-1][::10], dX[::10]].tolist(), dY=np.c_[ZL[::-1][::10], dY[::10]].tolist(), saddle_trimmed_mm3=trimmed.volume())
elif a.s_neck:   # replaces the flare + strut + foot hulls with one sweep of world-horizontal slabs along a G2 centreline
    upper = warp_man(top9, s2w)
    padw = s2w(np.c_[np.array(PAD.exterior.coords), np.full(len(PAD.exterior.coords), zlo9)])
    zt = padw[:, 2].min() - 0.30                       # first horizontal slab just under the tilted pad bottom
    cpad = s2w(np.array([[NCX, 0.0, zlo9]]))[0]
    xt = cpad[0] + (cpad[2] - zt) * s0                 # on the socket axis
    zb = TB - 0.30
    H = zt - zb
    uu = np.linspace(0, 1, int(H / 0.25) + 1)
    sm5 = lambda t: (lambda c: c ** 3 * (10 - 15 * c + 6 * c * c))(np.clip(t, 0, 1))
    bump = (4 * uu * (1 - uu)) ** 1.5
    base_s = s0 + (a.s_send - s0) * sm5(uu)
    integ = lambda f: np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(uu) * H)])
    Bk = (a.s_xb - xt - integ(base_s)[-1]) / integ(bump)[-1]
    SL_ = base_s + Bk * bump
    XL = xt + integ(SL_); ZL = zt - uu * H
    LEAN = np.degrees(np.arctan(SL_))
    PLX = 19.0; PLY = 8.4                               # pad outline (b9) perpendicular dims, corner r 1.5
    dz_ = zt - ZL
    ft = sm5(dz_ / a.s_taper); ff = np.clip((ZL - zb) / a.s_flare, 0, 1)
    gf = (1 - ff) ** 2.5                                # concave fillet-like flare into the foot
    LXp = PLX + (NX - PLX) * ft + (FL[0] - NX) * gf
    LYp = PLY + (NY - PLY) * ft + (FL[1] - NY) * gf
    RCu = RC + (4.0 - RC) * gf
    LXh = LXp / np.cos(np.radians(LEAN))
    assert LEAN.max() <= a.max_lean + 1e-6, "S lean %.2f > %.1f" % (LEAN.max(), a.max_lean)
    # downward-facing side slopes between slabs (front, rear, +-y), deg from vertical
    xf = XL - LXh / 2; xr = XL + LXh / 2; hy = LYp / 2; dzs = -np.diff(ZL)
    ov = np.degrees(np.arctan(np.max(np.c_[np.diff(xf), -np.diff(xr), -np.diff(hy), np.zeros(len(dzs))], axis=1) / dzs))
    kap = np.gradient(np.arctan(SL_), uu * H)          # curvature along z (rad/mm)
    print("S-NECK: top (%.2f, %.2f) lean %.2f -> base (%.2f, %.2f) lean %.2f; B %.3f; lean max %.2f at z %.2f; min perp section %.2f x %.2f; "
          "downward side max %.2f deg at z %.2f; curvature sign changes %d, max |k| %.4f/mm, max |dk| %.5f" % (
          xt, zt, LEAN[0], XL[-1], ZL[-1], LEAN[-1], Bk, LEAN.max(), ZL[LEAN.argmax()], LXp.min(), LYp.min(), ov.max(), ZL[1:][ov.argmax()],
          int(np.sum(np.diff(np.sign(kap[np.abs(kap) > 1e-5])) != 0)), np.abs(kap).max(), np.abs(np.diff(kap)).max()))
    assert ov.max() <= 44.0, "S-neck downward face %.2f deg > 44" % ov.max()
    assert LXp.min() >= 9.0 - 1e-6 and LYp.min() >= 6.5 - 1e-6
    secs = [cs(rrect(LXh[i], LYp[i], r=RCu[i], cx=XL[i])).extrude(0.01).translate((0, 0, ZL[i] - 0.005)) for i in range(len(uu))]
    neck = md.Manifold.batch_boolean([md.Manifold.batch_hull([p, q]) for p, q in zip(secs[:-1], secs[1:])], md.OpType.Add)
    neck = neck + md.Manifold.batch_hull([cs(PAD).extrude(0.01).translate((0, 0, zlo9 + 0.02)).warp_batch(lambda v: s2w(np.asarray(v, float))), secs[0]])
    foot = neck
    x_ft_top, z_ft, x1, z1 = XL[-1], ZL[-1], xt, zt
    FL_INFO = dict(s_neck=True, xb=a.s_xb, send=a.s_send, taper=a.s_taper, flare=a.s_flare, B=float(Bk), downward_max_deg=float(ov.max()))
else:
    FL_INFO = dict(s_neck=False)
# ---------------------------------------------------------------- 4. base: oval BL x BW x TB, top rim rounded r 1.0
E = Point(0, 0).buffer(1.0, quad_segs=96)
RR = 1.0
layers = [cs(affinity.scale(E, BL / 2, BW / 2)).extrude(TB - RR)]
for k in range(1, 9):
    t0, t1 = (k - 1) / 8, k / 8
    i0 = RR * (1 - np.cos(np.arcsin(t0))); i1 = RR * (1 - np.cos(np.arcsin(t1)))
    layers.append(md.Manifold.batch_hull([cs(affinity.scale(E, BL / 2 - i0, BW / 2 - i0)).extrude(0.001).translate((0, 0, TB - RR + RR * t0)),
                                          cs(affinity.scale(E, BL / 2 - i1, BW / 2 - i1)).extrude(0.001).translate((0, 0, TB - RR + RR * t1 - 0.001))]))
base = None
for l in layers:
    base = l if base is None else base + l
base = base.translate((a.base_x, 0, 0))
stand = base + foot + neck + upper
if a.fill_slivers:   # s2: the b9 rib/pad junction carries two 0.2 x 0.3 near-horizontal tunnels (b9 genus 2); in the b10 pose they print as
    # unsupported roofs (S-PRINT s1 overhang 87.6 deg at z 52.4). Plug every section hole < 1 mm2 with fine slabs (internal only; outer surface unchanged)
    zb0, zb1 = stand.bounding_box()[2] + 0.5, stand.bounding_box()[5]
    plugs = []
    for z in np.arange(zb0, zb1, 0.01):
        for c in stand.slice(z).to_polygons():
            pg = Polygon(c)
            if len(c) > 2 and pg.is_valid and pg.area < 1.0 and not pg.exterior.is_ccw:   # holes (CW rings)
                plugs.append(cs(pg.buffer(0.03, join_style="mitre")).extrude(0.014).translate((0, 0, z - 0.007)))
            elif len(c) > 2 and pg.area < 1.0 and pg.exterior.is_ccw is False:
                pass
    if plugs:
        stand = stand + md.Manifold.batch_boolean(plugs, md.OpType.Add)
    print("fill-slivers: %d plugs; genus now %d" % (len(plugs), stand.genus()))
if a.hull_fix:
    # s2 r3: under every downward face > 45 deg above the bed hang a tetrahedron: the face's XY projection lifted to a
    # horizontal cap just above the face, inflated about its incentre so it contains the face, apex below the incentre at
    # depth r/tan44. Its three sides are planes at exactly 44 deg; unions only create faces on those planes (no new >45).
    HF = []; t44 = np.tan(np.radians(44.0)); tfill = np.tan(np.radians(a.fill_deg))
    for it in range(5):
        mg = stand.to_mesh(); tm = trimesh.Trimesh(np.array(mg.vert_properties)[:, :3], np.array(mg.tri_verts), process=False)
        nz = tm.face_normals[:, 2]; ang = np.degrees(np.arcsin(np.clip(-nz, 0, 1))); bad = (nz < -1e-6) & (tm.triangles_center[:, 2] > 0.05) & (ang > 45.0)
        print("hull-fix iter %d: %d faces / %.4f mm2 steeper than 45 above the bed" % (it, bad.sum(), tm.area_faces[bad].sum()))
        HF.append([it, int(bad.sum()), round(float(tm.area_faces[bad].sum()), 4)])
        if not bad.any(): break
        adds = []; cuts = []
        for T in tm.triangles[bad]:
            P2 = T[:, :2]; E_ = [P2[1] - P2[0], P2[2] - P2[1], P2[0] - P2[2]]; e_ = max(E_, key=np.linalg.norm)
            if np.linalg.norm(e_) < 1e-6: continue
            e_ = e_ / np.linalg.norm(e_); n_ = np.array([-e_[1], e_[0]])
            # face-following wedge: top = the face lifted 0.002 into the solid and widened by dl in plan; ridge under the
            # face's centre line at hw/tan44 below the face plane; long sides ~44 deg, ends ~vertical
            nrm = np.cross(T[1] - T[0], T[2] - T[0]); nrm = nrm / np.linalg.norm(nrm)
            if np.linalg.norm(nrm[:2]) > 1e-3:      # ridge along the face's fall line (level across n) unless that makes the
                ef = nrm[:2] / np.linalg.norm(nrm[:2]); nf = np.array([-ef[1], ef[0]])   # wedge wide (slivers: keep the longest edge)
                e_, n_ = ef, nf
            zf = lambda xy: T[0, 2] - (nrm[0] * (xy[0] - T[0, 0]) + nrm[1] * (xy[1] - T[0, 1])) / nrm[2]   # face plane z
            onpeg = T[:, 2].min() > a.onpeg_z          # peg faces: plan growth only 0.004 (net +0.002 at the face, shrinking below)
            lift = 0.002
            dl = 0.004 if (onpeg or it == 0) else 0.03; ztop = T[:, 2].max() + lift
            ue, un = P2 @ e_, P2 @ n_; e0, e1 = ue.min() - dl, ue.max() + dl; n0, n1 = un.min() - dl, un.max() + dl
            hw = 0.5 * (n1 - n0); nm = 0.5 * (n0 + n1); depth = hw / (t44 if onpeg else tfill)   # fills 40 deg: deposited bead margin
            cap = [e_ * eu + n_ * nu for eu, nu in ((e0, n0), (e1, n0), (e1, n1), (e0, n1))]
            rid = [e_ * e0 + n_ * nm, e_ * e1 + n_ * nm]
            sgn = 1.0 if onpeg else -1.0            # peg rib end caps: CUT the 44-deg V upward into the rib (the peg never grows)
            pts = [[c[0], c[1], zf(c) - sgn * lift] for c in cap] + [[c[0], c[1], zf(c) - sgn * lift + sgn * depth] for c in rid]
            if hw < 1e-5: continue
            if depth > 3.0: print("hull-fix WARN deep wedge %.2f at %s" % (depth, np.round(T.mean(0), 2).tolist()))
            w_ = md.Manifold.hull_points(pts)
            # clip to the vertical prism over the face's own plan triangle (+0.004 about its incentre): never wider than the face
            Lq = np.array([np.linalg.norm(P2[1] - P2[2]), np.linalg.norm(P2[2] - P2[0]), np.linalg.norm(P2[0] - P2[1])])
            arq = 0.5 * abs((P2[1] - P2[0])[0] * (P2[2] - P2[0])[1] - (P2[1] - P2[0])[1] * (P2[2] - P2[0])[0])
            if arq > 1e-10:
                Iq = (Lq[:, None] * P2).sum(0) / Lq.sum(); rq = 2 * arq / Lq.sum(); Qq = Iq + (P2 - Iq) * (rq + 0.004) / rq
                zlo_ = min(q[2] for q in pts) - 0.1; zhi_ = max(q[2] for q in pts) + 0.1
                w_ = w_ ^ md.Manifold.hull_points([[q[0], q[1], zlo_] for q in Qq] + [[q[0], q[1], zhi_] for q in Qq])
            if w_.volume() > 1e-9: (cuts if onpeg else adds).append(w_)
        if not adds and not cuts: break
        if adds: stand = (stand + md.Manifold.batch_boolean(adds, md.OpType.Add)).trim_by_plane((0, 0, 1), 0.0)
        if cuts: stand = stand - md.Manifold.batch_boolean(cuts, md.OpType.Add)
        print('  pass %d: %d fill wedges, %d peg rib-end V cuts' % (it, len(adds), len(cuts)))
    print("hull-fix passes (iter, faces, mm2):", HF)
parts = stand.decompose()
if a.fill_slivers and len(parts) > 1:
    for p_ in parts: print("comp vol %.4f bbox %s" % (p_.volume(), np.round(p_.bounding_box(), 2).tolist()))
    big = max(parts, key=lambda p_: p_.volume()); print("fill-slivers: dropped %d free plug pieces (vol %.4f)" % (len(parts) - 1, sum(p_.volume() for p_ in parts) - big.volume())); stand = big; parts = [big]
print("status", stand.status(), "vol %.1f genus %d comps %d" % (stand.volume(), stand.genus(), len(parts)))
assert len(parts) == 1, "stand must be one body"
assert stand.bounding_box()[2] >= -1e-6
save(stand, OUT / "stand-world.stl")
save(stand, OUT / "stand-print.stl", lambda v: v + BED_C)
save(stand, OUT / "stand-body.stl", lambda v: w2b(v, HM))
# ---------------------------------------------------------------- 5. CTL plate: peg +0.10/side coupon, tilted 5 deg like the stand peg (same layer basis)
PEG_W = Polygon(B["peg_poly_world"]); SOCK_W = Polygon(B["socket_poly_world"])
PEG_C = SOCK_W.buffer(-(B["peg_clear_cad"] - 0.10), join_style="mitre", mitre_limit=10)
tilt = np.radians(lean0)                              # the stand peg lean in the world (XZ)
R5 = np.array([[np.cos(tilt), 0, np.sin(tilt)], [0, 1, 0], [-np.sin(tilt), 0, np.cos(tilt)]])
cp = cs(PEG_C).extrude(14.0).warp_batch(lambda v: np.asarray(v, float) @ R5.T)   # rotate the coupon prism by the stand peg lean (same sense)
cp = cp.translate((0, 0, 1.6))
cfoot = md.Manifold.cube((24, 12, 2.0)).translate((-12, -6, 0))
ctl_peg = (cfoot + cp).trim_by_plane((0, 0, 1), 0.0)
save(ctl_peg.translate((40, 0, 0)), OUT / "ctl-peg-print.stl", lambda v: v + BED_C)
info = dict(
    frame="world: table z 0, M at (0,0,HM), pitch %.1f; print = world + (128,128,0); body = w2b(p, HM); socket frame = b9 world (HM9 %.4f, pitch 10)" % (PITCH, HM9),
    pitch_deg=PITCH, pitch_socket_deg=PITCH_SOCK, mouth_body=M.tolist(), HM=HM, HM9=HM9, hm_above_base_top=a.hm,
    base=dict(length=BL, width=BW, thickness=TB, rim_r=RR, centre_x=a.base_x), foot=dict(centre_x=a.foot_x, flare=list(FL), z_top=z_ft),
    neck=dict(perp_x=NX, y=NY, corner_r=RC, centre_s=NCX, flare_len=a.flare, centreline=[c for c in np.c_[XL, ZL][::(10 if a.swan else (1 if a.s_neck else 8))].tolist() if (not (a.s_neck or a.swan)) or c[1] >= TB + 1.0], lean_deg_max=float(LEAN.max()),
              lean_deg_top=float(LEAN[0]), socket_axis_lean_deg=lean0, neck_scale=a.neck_scale, s=FL_INFO),
    pad=B["pad"], peg_clear_cad=B["peg_clear_cad"], peg_poly_world=B["peg_poly_world"], socket_poly_world=B["socket_poly_world"],
    peg_top_z9=B["peg_top_z"], peg_bottom_z9=B["peg_bottom_z"], pad_zlo9=zlo9, pad_zhi9=B["pad_zhi"], b9=B["b9"], belly_fit=B["belly_fit"],
    b9_stand_world_sha=sha(B9 / "stand-world.stl"), ctl_peg_clear_cad=B["peg_clear_cad"] - 0.10, ctl_peg_offset=[40, 0, 0], ctl_peg_lean_deg=lean0,
    volume_mm3=stand.volume(), genus=stand.genus(), components=len(parts))
(OUT / "build.json").write_text(json.dumps(info, indent=1))
for f in ("belly.npz", "belly-dep.npz"):
    if (B9 / f).exists(): shutil.copy(B9 / f, OUT / f)
(OUT / "plates.json").write_text(json.dumps(dict(plates=[
    dict(plate_name="STAND", need_arrange=False, objects=[dict(path="stand-print.stl", count=1, filaments=[1], assemble_index=[0])]),
    dict(plate_name="CTL", need_arrange=False, objects=[dict(path="ctl-peg-print.stl", count=1, filaments=[1], assemble_index=[0])])]), indent=1))
print("HM %.3f (M %.2f above the base top); socket axis lean %.2f deg (lower end fwd %s); neck lean max %.2f; flare bottom world (%.2f, %.2f); foot top x %.2f z %.2f; vol %.1f mm3" % (
    HM, a.hm, lean0, d_ax[0] < 0, LEAN.max(), x1, z1, x_ft_top, z_ft, stand.volume()))
