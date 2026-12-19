#!/usr/bin/env python3
"""Round 19 S1: blueprint and station table for the 150 mm sedan.

Sources (final mm frame: x -75 nose .. +75 tail, y + = car right, z up from ground):
  * factory dimensions          agents/ref/dimensions.json
  * registered photo cameras    agents/ref/cameras/photo-*.json   (photos are untracked)
  * traced photo feature lines  agents/ref/lines/photo-*.json
  * side line drawing of the same body (bp89.jpg, nose right) and a hatchback
    4-view of the same platform (tb92.jpg) on the external drive (never committed).
Writes agents/ref/stations.json, views/r19/blueprint-{side,top,front,rear}.png and,
on the drive only, photo overlays and the drawing-vs-photo side comparison.

    python3 Antares/scripts/blueprint.py [--drive $ANTARES_DRIVE, default /Volumes/BigMac_Ext/copilot_tmp/antares_r19]
"""
import argparse, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy.ndimage import map_coordinates, median_filter

ANT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ANT, 'agents', 'ref')
ap = argparse.ArgumentParser()
ap.add_argument('--drive', default=os.environ.get('ANTARES_DRIVE', '/Volumes/BigMac_Ext/copilot_tmp/antares_r19'))
ARGS = ap.parse_args()
OUT = os.path.join(ARGS.drive, 's1')
os.makedirs(OUT, exist_ok=True)
DIM = json.load(open(os.path.join(REF, 'dimensions.json')))
XF, XR = DIM['axle_x_final']['front'], DIM['axle_x_final']['rear']
ZC, RT = DIM['wheel_centre_height']['final_mm'], DIM['tyre']['outer_radius_final_mm']
HW = DIM['width']['final_mm'] / 2
LOG = []


def log(*a):
    s = ' '.join(str(x) for x in a); print(s); LOG.append(s)


# ---------------------------------------------------------------- cameras (Blender convention)
def qmat(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)],
                     [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])


CAM = {n: json.load(open(os.path.join(REF, 'cameras', n + '.json')))
       for n in ('photo-side', 'photo-front', 'photo-rear-left', 'photo-rear-right')}
LINES = {n: json.load(open(os.path.join(REF, 'lines', n + '.json')))['lines'] for n in CAM}


def project(c, P):
    P = np.atleast_2d(np.asarray(P, float)); R = qmat(c['rotation_quat_wxyz'])
    Pc = (P - np.asarray(c['location'])) @ R; d = -Pc[:, 2]; W = c['width']; k = c['lens_mm']/c['sensor_width_mm']*W
    return np.c_[W/2 + Pc[:, 0]/d*k - c['shift_x']*W, c['height']/2 - Pc[:, 1]/d*k + c['shift_y']*W]


def rays(c, uv):
    uv = np.atleast_2d(np.asarray(uv, float)); R = qmat(c['rotation_quat_wxyz']); W = c['width']
    k = c['lens_mm']/c['sensor_width_mm']*W
    D = np.c_[(uv[:, 0]-W/2+c['shift_x']*W)/k, (c['height']/2-uv[:, 1]+c['shift_y']*W)/k, -np.ones(len(uv))] @ R.T
    return np.asarray(c['location'], float), D/np.linalg.norm(D, axis=1)[:, None]


def hit_plane(c, uv, axis, val):
    """Rays through image points meet the plane coordinate[axis] = val."""
    O, D = rays(c, uv); t = (np.asarray(val, float) - O[axis])/D[:, axis]; return O + D*t[:, None]


def hit_zx(c, uv, curve):
    """Rays meet the surface z = curve(x) (a side-view height line extruded across y)."""
    O, D = rays(c, uv); out = []
    for d in D:
        t = np.linspace(50, 900, 3401); P = O + d*t[:, None]; f = P[:, 2] - curve(P[:, 0])
        i = np.where(np.isfinite(f[:-1]) & np.isfinite(f[1:]) & (np.sign(f[:-1]) != np.sign(f[1:])))[0]
        if not len(i): out.append([np.nan]*3); continue
        i = i[0]; a = f[i]/(f[i]-f[i+1]); out.append(P[i] + a*(P[i+1]-P[i]))
    return np.array(out)


def fn(xs, zs, clamp=False):
    xs, zs = np.asarray(xs, float), np.asarray(zs, float); ok = np.isfinite(xs) & np.isfinite(zs)
    xs, zs = xs[ok], zs[ok]; o = np.argsort(xs); xs, zs = xs[o], zs[o]
    return lambda x: np.interp(x, xs, zs, left=zs[0] if clamp else np.nan, right=zs[-1] if clamp else np.nan)


# ---------------------------------------------------------------- 1. register the side drawing
# Nose on the RIGHT: mirror. Similarity w = A*p + B with p = -u - i*v, w = x + i*z.
DK = 255 - np.asarray(Image.open(os.path.join(ARGS.drive, 'ref', 'bp89.jpg')).convert('L'), float)   # ink = high
WHEEL_PX = {'front': (427.0, 236.7), 'rear': (166.0, 234.3)}       # crosshair centres (hand picked, sub-px)
TYRE_BOTTOM_PX = {'front': (427.0, 265.0), 'rear': (166.0, 263.0)}


def drawing_end(side):
    best = None
    for v in range(205, 235):
        d = np.where(DK[v] > 110)[0]
        if len(d) and (best is None or ((d.max() if side > 0 else d.min()) - best[0])*side > 0):
            best = (d.max() if side > 0 else d.min(), v)
    u, v = best; us = np.arange(u-3, u+1) if side > 0 else np.arange(u, u+4)
    w = np.clip(DK[v, us]-60, 0, None); return (us*w).sum()/w.sum(), v


NOSE_PX, TAIL_PX = drawing_end(1), drawing_end(-1)


def fit(mode):
    E, r = [], []
    def add(uv, x=None, z=None):
        p = complex(-uv[0], -uv[1])
        if x is not None: E.append([p.real, -p.imag, 1, 0]); r.append(x)
        if z is not None: E.append([p.imag, p.real, 0, 1]); r.append(z)
    add(WHEEL_PX['front'], XF, ZC); add(WHEEL_PX['rear'], XR, ZC)
    if mode == 'lsq':
        add(NOSE_PX, x=-75); add(TAIL_PX, x=75)
        add(TYRE_BOTTOM_PX['front'], z=ZC-RT); add(TYRE_BOTTOM_PX['rear'], z=ZC-RT)
    s = np.linalg.lstsq(np.array(E), np.array(r), rcond=None)[0]
    return complex(s[0], s[1]), complex(s[2], s[3]), np.array(E) @ s - np.array(r)


REG = {}
for mode in ('wheels', 'lsq'):
    A, B, res = fit(mode)
    w1 = lambda uv, A=A, B=B: (lambda w: (w.real, w.imag))(A*complex(-uv[0], -uv[1]) + B)
    col_top = [(u, np.where(DK[:360, u] > 110)[0].min()) for u in range(200, 300)]
    REG[mode] = dict(mm_per_px=round(abs(A), 5), rot_deg=round(float(np.degrees(np.angle(A))), 3), residuals=np.round(res, 3).tolist(),
                     nose_x=round(w1(NOSE_PX)[0], 2), tail_x=round(w1(TAIL_PX)[0], 2),
                     wheelbase=round(w1(WHEEL_PX['rear'])[0]-w1(WHEEL_PX['front'])[0], 2), roof_max_z=round(max(w1(q)[1] for q in col_top), 2))
    log('drawing fit %-6s %.5f mm/px rot %.3f deg  nose %.2f tail %.2f WB %.2f (87.30) roof %.2f (45.18)  res %s' % (
        mode, abs(A), REG[mode]['rot_deg'], REG[mode]['nose_x'], REG[mode]['tail_x'], REG[mode]['wheelbase'],
        REG[mode]['roof_max_z'], REG[mode]['residuals']))
A, B, _ = fit('lsq')
REG['lsq']['map'] = 'x + i z = A (-u - i v) + B, (u, v) image px of the 561x392 drawing; A, B = %s' % [round(A.real, 6), round(A.imag, 6), round(B.real, 4), round(B.imag, 4)]


def d2w(pts):
    p = np.asarray(pts, float); w = A*(-p[:, 0] - 1j*p[:, 1]) + B; return np.c_[w.real, w.imag]


# Hand-read drawing lines (original px).  shoulder = max-width crease along the body side.
DRAW_PX = {
    'belt': [(158, 178.6), (300, 178.6), (340, 179.2), (368, 179.8)],
    'shoulder': [(64, 185), (100, 185), (140, 185), (180, 185.5), (220, 186), (250, 187), (290, 188), (320, 188.2),
                 (350, 189.4), (380, 190.4), (400, 191.2), (420, 192.8), (440, 193.2), (460, 194.8), (470, 196)],
    'wing_crease': [(391, 175.5), (407, 179), (423, 181), (439, 184), (455, 187), (471, 190.5), (479, 193.6)],
    'deck_crease': [(60, 175.2), (79, 174), (95, 172), (111, 171), (127, 169.5)],
    'strip_top': [(240, 213.5), (383, 215.7)], 'strip_bottom': [(240, 218.6), (383, 220.4)],
    'sill_crease': [(240, 234.4), (383, 234.4)],
    'shut_B': [(271.5, 135), (271.5, 244)], 'shut_front_door': [(377, 176), (377, 245)], 'shut_rear_door': [(199, 187), (199, 245)],
    'lamp_front': [(472, 198.5), (499, 198.5), (499, 212), (472, 212), (472, 198.5)],
    'arch_front_top': [(423, 203.5)], 'tyre_front_top': [(427, 207.6)],
}
DRAW = {k: d2w(v) for k, v in DRAW_PX.items()}
DRAW['strip'] = (DRAW['strip_top'] + DRAW['strip_bottom'])/2
m = DK > 110; m[360:] = False
DRAW['crown'] = d2w([(u, np.where(m[:, u])[0].min()) for u in range(int(TAIL_PX[0])+1, int(NOSE_PX[0]))])
DRAW['sill_bottom'] = d2w([(u, np.where(m[225:252, u])[0].max()+225) for u in range(200, 384) if m[225:252, u].any()])

# ---------------------------------------------------------------- 2. photo-side back-projection
CS = CAM['photo-side']; LS = LINES['photo-side']
YPLANE = {'roof': 0, 'dlo_L': -23, 'belt_L': -25.5, 'sill_L': -26, 'arch_FL': -27, 'arch_RL': -27, 'lamp_opening_L': -25,
          'bumper_front_top': -27, 'bumper_front_strip': -27.5, 'rubbing_strip_L': -28, 'bumper_rear_strip': -27.5,
          'bumper_rear_top': -27, 'tail_lamp_L': -26, 'shut_door_FL': -27, 'shut_door_RL': -27, 'shut_door_RL_rear': -27,
          'wheel_FL_centre': -27, 'wheel_RL_centre': -27, 'ground_contact': -23.35}
PH = {}
for k, l in LS.items():
    if k in YPLANE:
        P = hit_plane(CS, l['pts'], 1, YPLANE[k]); PH[k] = np.vstack([P, P[:1]]) if l['closed'] else P
o = np.asarray(LS['outline']['pts'], float); o = np.vstack([o, o[:1]])
o = np.vstack([np.linspace(o[i], o[i+1], max(2, int(np.hypot(*(o[i+1]-o[i]))/2)), endpoint=False) for i in range(len(o)-1)])
top = hit_plane(CS, o, 1, 0.0); bot = hit_plane(CS, o, 1, -26.0)
SUN = (o[:, 0] > 1640) & (o[:, 0] < 1915) & (o[:, 1] < 750)            # raised sunroof panel: fixed roof 3 px lower
top[SUN] = hit_plane(CS, o[SUN] + [0, 3], 1, 0.0)
crown, bottom = [], []
for b in np.arange(-75, 75.01, 0.5):
    s = top[np.abs(top[:, 0]-b) < 0.6]; s = s[s[:, 2] > 18]
    if len(s): crown.append((b, s[:, 2].max()))
    s = bot[np.abs(bot[:, 0]-b) < 0.6]; s = s[s[:, 2] < 12]
    if len(s) and min(abs(b-XF), abs(b-XR)) > 11: bottom.append((b, s[:, 2].min()))
PH['crown'] = np.array(crown); PH['bottom'] = np.array(bottom)
for k, sel in (('nose_face', top[:, 0] < -66), ('tail_face', top[:, 0] > 66)):   # end silhouettes = centreline (y 0)
    e = top[sel & (top[:, 2] > 6) & (top[:, 2] < 24)]; e = e[np.argsort(e[:, 2])]
    PH[k] = np.array([(e[np.abs(e[:, 2]-z) < 0.4][:, 0].min() if k == 'nose_face' else e[np.abs(e[:, 2]-z) < 0.4][:, 0].max(), z)
                      for z in np.arange(e[0, 2], e[-1, 2], 0.5) if (np.abs(e[:, 2]-z) < 0.4).any()])
log('end silhouettes at y 0: nose x min %.2f, tail x max %.2f (factory -75/+75)' % (PH['nose_face'][:, 0].min(), PH['tail_face'][:, 0].max()))
# creases found as thin highlight ridges in the photo (px picked by a column ridge search), body side y ~ -24
WING_PX = [(450, 1073), (510, 1027), (540, 1020), (570, 1014), (600, 1007), (630, 1002), (660, 997), (690, 992), (720, 988),
           (750, 984), (840, 992), (960, 960), (990, 959), (1020, 957), (1050, 956), (1140, 945)]
DECK_PX = [(2760, 919), (2820, 931), (2880, 935), (2940, 939), (3000, 944), (3060, 948), (3120, 953), (3150, 956)]
PH['wing_crease'] = hit_plane(CS, WING_PX, 1, -24.0); PH['deck_crease'] = hit_plane(CS, DECK_PX, 1, -24.0)
KINK_PX = {'windscreen_base': (1170.8, 891.8), 'windscreen_top': (1528, 688), 'rear_screen_top': (2348.7, 683),
           'rear_screen_base': (2748, 888), 'deck_end': (3184, 960), 'bpillar_gap_front': (1870, 760), 'bpillar_gap_rear': (1900, 760)}
KINK = {k: hit_plane(CS, [v], 1, 0.0 if 'pillar' not in k else -23.0)[0] for k, v in KINK_PX.items()}
for k in ('wheel_FL_centre', 'wheel_RL_centre', 'ground_contact'):
    log('photo-side check %-16s' % k, np.round(PH[k][:, [0, 2]], 2).tolist())


def xz(P):
    P = np.asarray(P); return (P[:, 0], P[:, 2]) if P.shape[1] == 3 else (P[:, 0], P[:, 1])


# ---------------------------------------------------------------- drawing vs photo comparison
PAIRS = [  # (feature, photo curve, drawing curve, decision, reason, x range)
    ('crown: bonnet', 'crown', 'crown', 'photo', 'owner car; drawing bonnet stands higher', (-68, -34)),
    ('crown: windscreen+roof', 'crown', 'crown', 'photo', 'owner car', (-32, 26)),
    ('crown: rear screen', 'crown', 'crown', 'photo', 'owner car', (28, 47)),
    ('crown: deck', 'crown', 'crown', 'photo', 'owner car; drawing deck is lower', (49, 70)),
    ('belt', 'belt_L', 'belt', 'photo', 'drawing belt is flat; photo belt rises 2.6 mm rearwards (wedge) on the owner car', (-99, 99)),
    ('wing top crease', 'wing_crease', 'wing_crease', 'photo', 'photo highlight ridge on the owner car', (-99, 99)),
    ('deck side crease', 'deck_crease', 'deck_crease', 'photo', 'photo highlight ridge on the owner car', (-99, 99)),
    ('rubbing strip', 'rubbing_strip_L', 'strip', 'photo', 'photo chrome insert vs drawing band centre', (-99, 99)),
    ('sill bottom', 'sill_L', 'sill_bottom', 'photo', 'photo sill edge at y -26', (-99, 99)),
]
CMP = []
for name, pk, dk, dec, why, (xa0, xa1) in PAIRS:
    px, pz = xz(PH[pk]); dx_, _ = xz(DRAW[dk]); f = fn(*xz(DRAW[dk]))
    xs = np.arange(np.ceil(max(px.min(), dx_.min(), xa0)), min(px.max(), dx_.max(), xa1) + 0.01, 1.0)
    dz = f(xs) - fn(px, pz)(xs); ok = np.isfinite(dz); bad = xs[ok][np.abs(dz[ok]) > 0.5]
    segs = []
    for x in bad:
        if segs and x - segs[-1][1] <= 2.01: segs[-1][1] = float(x)
        else: segs.append([float(x), float(x)])
    CMP.append(dict(feature=name, x_range=[float(xs[ok].min()), float(xs[ok].max())],
                    mean_drawing_minus_photo=round(float(np.nanmean(dz)), 2), max_abs=round(float(np.nanmax(np.abs(dz))), 2),
                    x_over_0p5=segs, decision=dec, reason=why))
    log('compare %-18s x %s drawing-photo mean %+.2f max|d| %.2f  >0.5 mm at x %s' % (name, CMP[-1]['x_range'],
        CMP[-1]['mean_drawing_minus_photo'], CMP[-1]['max_abs'], segs))
for name, pk, dk in (('shut front door front', 'shut_door_FL', 'shut_front_door'), ('shut B', 'shut_door_RL', 'shut_B'),
                     ('shut rear door rear', 'shut_door_RL_rear', 'shut_rear_door')):
    d = float(DRAW[dk][:, 0].mean() - np.median(PH[pk][:, 0]))
    CMP.append(dict(feature=name, dx_drawing_minus_photo=round(d, 2), decision='photo', reason='photo shut trace' if abs(d) < 1 else
                    'drawing has two vertical lines here (x 33.6 and 27.3, annotations); the photo shut 29.3..31.2 lies between'))
    log('compare %-26s dx %+.2f' % (name, d))
for name, d, p in (('front arch lip top z', DRAW['arch_front_top'][0, 1], PH['arch_FL'][:, 2].max()),
                   ('front lamp top z', DRAW['lamp_front'][:, 1].max(), PH['lamp_opening_L'][:, 2].max()),
                   ('front lamp bottom z', DRAW['lamp_front'][:, 1].min(), PH['lamp_opening_L'][:, 2].min()),
                   ('front lamp front x', DRAW['lamp_front'][:, 0].min(), PH['lamp_opening_L'][:, 0].min()),
                   ('front lamp rear x', DRAW['lamp_front'][:, 0].max(), PH['lamp_opening_L'][:, 0].max())):
    CMP.append(dict(feature=name, drawing=round(float(d), 2), photo=round(float(p), 2), decision='photo',
                    reason='drawing lamp block is the earlier, taller front' if 'lamp' in name else 'photo lip'))
    log('compare %-22s drawing %.2f photo %.2f' % (name, d, p))

# ---------------------------------------------------------------- 3. plan and end views
# Hatchback 4-view (same platform). Top view: nose left at u 28.5, 0.18316 mm/px along x; widths normalised to factory.
TB = np.asarray(Image.open(os.path.join(ARGS.drive, 'ref', 'tb92.jpg')).convert('RGB')).astype(int)
RED = (TB[..., 0]-TB[..., 1]) > 40; INK = (TB.max(2) < 235) | RED


def tbx(u): return -75 + (np.asarray(u, float) - 28.5)*0.18316


edge_t, edge_b, belt_px, roof_px = {}, {}, {}, {}
for u in range(30, 834):
    c = INK[465:800, u]
    if not c.any(): continue
    edge_t[u] = 465 + np.argmax(c); edge_b[u] = 465 + len(c) - 1 - np.argmax(c[::-1])
    if 340 <= u <= 590:
        r = RED[edge_t[u]:edge_t[u]+40, u]; j = np.argmax(r)
        if r.any():
            e = edge_t[u] + j + np.argmax(~r[j:]); belt_px[u] = e
            rr = RED[e+8:600, u]
            if rr.any(): roof_px[u] = e + 8 + np.argmax(rr)
us = np.array(sorted(edge_t)); CL = float(np.median([(edge_t[u]+edge_b[u])/2 for u in us if 340 <= u <= 590]))
half = median_filter(np.array([min(CL - edge_t[u], edge_b[u] - CL) for u in us]), 7)   # min of both sides drops watermark glyphs
mir = (us >= 270) & (us <= 335)                                                          # mirrors stick out in plan
wide = median_filter(half, 35); spk = (half - wide > 2) & (np.abs(tbx(us)) < 25)   # narrow spike at the B-pillar shut (door drawing detail)
half = np.where(spk, wide, half)
KY = HW/half[~mir].max(); log('tb92 top view: centre v %.1f, max half %.1f px, y scale %.5f mm/px' % (CL, half[~mir].max(), KY))
PLAN_BODY = fn(tbx(us[~mir]), half[~mir]*KY)
bu = np.array(sorted(belt_px)); bv = np.array([CL - belt_px[u] for u in bu]); okb = np.abs(bv - np.median(bv)) < 3
BELT_IN = float(np.median(PLAN_BODY(tbx(bu[okb])) - bv[okb]*KY))        # glass sits a constant inset inside the body side
PLAN_BELT = lambda x: PLAN_BODY(x) - BELT_IN
ru = np.array(sorted(roof_px)); rv = np.array([CL - roof_px[u] for u in ru]); okr = np.abs(rv - np.median(rv)) < 3
PLAN_ROOF = fn(tbx(ru[okr]), rv[okr]*KY)
log('tb92 plan: belt hb median %.2f (%d cols, inset %.2f from body side), roof-panel hb median %.2f (%d cols)' % (np.median(bv[okb])*KY, okb.sum(), BELT_IN, np.median(rv[okr])*KY, okr.sum()))
fz, fh = [], []
for v in range(80, 331):                     # front view: rows 80..331 (ground); mirrors at v 138..185 masked
    if 138 <= v <= 185: continue
    c = np.where(RED[v, 860:1260] | (TB[v, 860:1260].max(1) < 170))[0]       # strict mask: the light watermark is out
    if len(c): fz.append(331 - v); fh.append((c.max() - c.min() + 1)/2)
fz, fh = np.array(fz, float), np.array(fh, float); KF = HW/fh.max()
TUMBLE = fn(fz*KF, fh*KF); log('tb92 front view: height %.2f mm, y scale %.5f' % (fz.max()*KF, KF))


def zcurve(name): return fn(*xz(PH[name]))


CF, CRL, CRR = CAM['photo-front'], CAM['photo-rear-left'], CAM['photo-rear-right']
LF, LRL, LRR = LINES['photo-front'], LINES['photo-rear-left'], LINES['photo-rear-right']
STRIP = fn(*np.vstack([PH['bumper_front_strip'], PH['rubbing_strip_L'], PH['bumper_rear_strip']])[:, [0, 2]].T, clamp=True)


def crest_plane(c, uv, curve, x_guess):
    """Cross-car edge seen in a 3/4 photo: the trace point on the centreline (y 0) is intersected with the side-view
    y-0 crown curve; all points are then put on the x-plane through it (rays are steep to x-planes, grazing to z-planes)."""
    y = hit_plane(c, uv, 0, x_guess)[:, 1]; i = int(np.argmin(np.abs(y)))
    x0, _, z0 = hit_zx(c, [uv[i]], curve)[0]; return float(x0), float(z0), hit_plane(c, uv, 0, x0)


# bonnet front edge: straight and level across (owner remark R4); the 3/4 rays fix its plan width and level
P3 = {}
X_BFE, Z_BFE, P3['bonnet_front_edge'] = crest_plane(CF, LF['bonnet_front_edge']['pts'], zcurve('crown'), -71)
P3['grille_opening'] = hit_plane(CF, LF['grille_opening']['pts'], 0, X_BFE + 0.3)
P3['lamp_R'] = hit_plane(CF, LF['lamp_opening_R']['pts'], 0, X_BFE + 0.5)
P3['bumper_front_strip'] = hit_zx(CF, LF['bumper_front_strip']['pts'], STRIP)
P3['belt_R'] = hit_zx(CF, LF['belt_R']['pts'], zcurve('belt_L'))
P3['wing_crease_R'] = hit_zx(CF, LF['shut_bonnet_R']['pts'], zcurve('wing_crease'))
P3['arch_FR'] = hit_plane(CF, LF['arch_FR']['pts'], 1, 27.0)
P3['boot_lid_rear_edge'] = hit_zx(CRL, LRL['boot_lid_rear_edge']['pts'], zcurve('crown'))   # on the deck surface (y-0 crown extruded)
X_DECK, Z_DECK = float(np.nanmax(P3['boot_lid_rear_edge'][:, 0])), float(np.nanmin(P3['boot_lid_rear_edge'][:, 2]))
# rear-right photo (not the owner car): rear-face x-planes; its heights read ~1.9 mm above the side photo, so z is
# shifted to put its outer tail-lamp top on the side-photo tail-lamp top
X_FACE = {'tail_band_top': 73.0, 'tail_lamp_R': 72.5, 'bumper_rear_top': 74.5}
for k, xv in X_FACE.items(): P3[k] = hit_plane(CRR, LRR[k]['pts'], 0, xv)
DZ_RR = float(PH['tail_lamp_L'][:, 2].max() - P3['tail_lamp_R'][:, 2].max())
for k in X_FACE: P3[k][:, 2] += DZ_RR
ROLL = {}
for k in ('bonnet_front_edge', 'grille_opening', 'tail_band_top', 'bumper_rear_top', 'boot_lid_rear_edge'):
    P = P3[k]; ok = np.isfinite(P[:, 2]); b = np.polyfit(P[ok, 1], P[ok, 2], 2)[1] if k != 'boot_lid_rear_edge' else \
        np.polyfit(P[ok, 1], P[ok, 2], 1)[0]
    P3[k][:, 2] -= b*P[:, 1]; ROLL[k] = round(float(np.degrees(np.arctan(b))), 2)   # level, symmetric edges: remove camera roll
log('cross-car tilt removed (deg, camera roll / registration error):', ROLL)
log('3/4 solves: bonnet front edge x %.2f z %.2f; boot lid rear edge x %.2f z %.2f (side deck end %.2f, %.2f); rear-right dz %.2f' % (
    X_BFE, Z_BFE, X_DECK, Z_DECK, KINK['deck_end'][0], KINK['deck_end'][2], DZ_RR))
for k, P in P3.items():
    log('3/4 rays %-20s x %6.1f..%6.1f  y %6.1f..%6.1f  z %5.1f..%5.1f' % ((k,) + tuple(
        v for i in range(3) for v in (np.nanmin(P[:, i]), np.nanmax(P[:, i])))))
BUMPER_HB_F = float(np.nanmax(np.abs(P3['bumper_front_strip'][:, 1])))
log('photo-front: belt_R hb median %.2f (tb92 %.2f); wing crease hb %.2f..%.2f; bumper strip max hb %.2f' % (
    np.nanmedian(P3['belt_R'][:, 1]), np.nanmedian(PLAN_BELT(P3['belt_R'][:, 0])), np.nanmin(P3['wing_crease_R'][:, 1]),
    np.nanmax(P3['wing_crease_R'][:, 1]), BUMPER_HB_F))

# ---------------------------------------------------------------- 4. stations
LM = {  # name: (x, z or None, source, conf)
    'front_bumper_face': (-75.0, None, 'factory length + drawing end (registered)', 'high'),
    'rear_bumper_face': (75.0, None, 'factory length + drawing end (registered)', 'high'),
    'headlamp_front': (float(PH['lamp_opening_L'][:, 0].min()), None, 'photo-side lamp_opening_L', 'med'),
    'headlamp_rear': (float(PH['lamp_opening_L'][:, 0].max()), None, 'photo-side lamp_opening_L', 'med'),
    'bonnet_front_edge': (X_BFE, Z_BFE, 'photo-front centre ray on the photo-side y 0 crown', 'med'),
    'front_axle': (XF, ZC, 'factory/photo', 'high'), 'rear_axle': (XR, ZC, 'factory/photo', 'high'),
    'windscreen_base': tuple(KINK['windscreen_base'][[0, 2]]) + ('photo-side outline kink (y 0)', 'med'),
    'windscreen_top': tuple(KINK['windscreen_top'][[0, 2]]) + ('photo-side outline kink (y 0)', 'med'),
    'A_pillar_foot': (float(PH['dlo_L'][:, 0].min()), float(PH['belt_L'][0, 2]), 'photo-side DLO front end', 'high'),
    'A_pillar_top': tuple(PH['roof'][0, [0, 2]]) + ('photo-side roof trace start (DLO top front)', 'med'),
    'B_pillar_front': (float(KINK['bpillar_gap_front'][0]), None, 'photo-side DLO gap (y -23)', 'med'),
    'B_pillar_rear': (float(KINK['bpillar_gap_rear'][0]), None, 'photo-side DLO gap (y -23)', 'med'),
    'B_shut': (float(np.median(PH['shut_door_RL'][:, 0])), None, 'photo-side shut', 'high'),
    'C_pillar_foot': (float(PH['dlo_L'][:, 0].max()), float(PH['dlo_L'][np.argmax(PH['dlo_L'][:, 0]), 2]), 'photo-side DLO rear end', 'high'),
    'rear_screen_top': tuple(KINK['rear_screen_top'][[0, 2]]) + ('photo-side outline kink (y 0)', 'med'),
    'rear_screen_base': tuple(KINK['rear_screen_base'][[0, 2]]) + ('photo-side outline kink (y 0)', 'med'),
    'deck_end': tuple(KINK['deck_end'][[0, 2]]) + ('photo-side outline (y 0)', 'med'),
    'tail_lamp_front': (float(PH['tail_lamp_L'][:, 0].min()), None, 'photo-side tail_lamp_L', 'med'),
    'front_arch_lip_top': tuple(PH['arch_FL'][np.argmax(PH['arch_FL'][:, 2]), [0, 2]]) + ('photo-side arch_FL', 'high'),
    'rear_arch_lip_top': tuple(PH['arch_RL'][np.argmax(PH['arch_RL'][:, 2]), [0, 2]]) + ('photo-side arch_RL', 'high'),
}
xw, xa = float(KINK['windscreen_base'][0]), float(KINK['rear_screen_base'][0])
dlo_up = PH['dlo_L'][PH['dlo_L'][:, 2] > 31]
Z = {  # field: (function of x, source, conf)
    'sill_bottom': (fn(*xz(PH['bottom'])), 'photo-side outline bottom at y -26', 'med'),
    'sill_crease': (fn(*xz(DRAW['sill_crease'])), 'drawing', 'med'),
    'rubbing_strip': (fn(*np.vstack([PH['bumper_front_strip'], PH['rubbing_strip_L'], PH['bumper_rear_strip']])[:, [0, 2]].T),
                      'photo-side strips (bumper, wing, doors)', 'high'),
    'belt': (zcurve('belt_L'), 'photo-side belt_L', 'high'),
    'shoulder': (fn(*xz(DRAW['shoulder'])), 'drawing shoulder crease (= max-width line); photo shows it only as a reflection edge', 'med'),
    'wing_crease': (zcurve('wing_crease'), 'photo-side highlight ridge (bonnet/wing top edge)', 'med'),
    'deck_crease': (zcurve('deck_crease'), 'photo-side highlight ridge (boot deck side edge)', 'med'),
    'dlo_top': (fn(*xz(dlo_up)), 'photo-side dlo_L upper', 'high'),
    'crown': (zcurve('crown'), 'photo-side outline top at y 0', 'high'),
}
HB = {
    'max_body': (PLAN_BODY, 'hatchback top view normalised to factory width (x > 60 is the hatch tail)', 'med'),
    'belt': (lambda x: np.where((x > -31) & (x < 43), PLAN_BELT(x), np.nan), 'hatchback top view glass edge = body side minus a constant inset', 'med'),
    'roof_rail': (PLAN_ROOF, 'hatchback top view roof panel edge, normalised', 'low'),
    'dlo_top': (lambda x: TUMBLE(Z['dlo_top'][0](x)), 'hatchback front-view tumblehome at photo DLO-top z', 'low'),
    'bumper': (lambda x: np.where((x < -58) | (x > 50), np.minimum(PLAN_BODY(x), BUMPER_HB_F), np.nan),
               'hatchback plan, capped by photo-front bumper strip half-width', 'low'),
}


def zone(x):
    return 'bonnet' if x < xw else 'windscreen' if x < LM['windscreen_top'][0] else 'roof' if x < LM['rear_screen_top'][0] \
        else 'rear_screen' if x < xa else 'deck'


names = {round(float(v[0]), 3): k for k, v in LM.items()}
ST = []
for x in sorted(set(np.round(np.arange(-75, 75.01, 2.5), 3)) | set(names)):
    rec = {'x': float(x)}
    if x in names: rec['landmark'] = names[x]
    rec['crown_zone'] = zone(x); xa1 = np.array([x])
    rec['z'] = {k: {'v': round(float(f(xa1)[0]), 2), 's': s, 'c': c} for k, (f, s, c) in Z.items() if np.isfinite(f(xa1)[0])}
    rec['hb'] = {k: {'v': round(float(f(xa1)[0]), 2), 's': s, 'c': c} for k, (f, s, c) in HB.items() if np.isfinite(f(xa1)[0])}
    ST.append(rec)
# S4 ruling (contested point 1): the hatch tail widths are struck; the sedan values are the iteration 24 shell's
# half-widths probed at z 17. The struck values stay only as the frozen S4 build input (no geometry move in S4).
SEDAN_TAIL = ([60.0, 62.5, 65.0, 67.5, 70.0, 72.0], [27.11, 26.81, 26.31, 25.67, 23.75, 20.67])
for rec in ST:
    mb = rec['hb'].get('max_body')
    if mb and rec['x'] >= 60.0:
        rec['hb']['max_body_build'] = dict(mb, s='hatch tail value struck by the S4 ruling; frozen S4 shell build input only')
        rec['hb']['max_body'] = {'v': round(float(np.interp(rec['x'], *SEDAN_TAIL)), 2),
                                 's': 'sedan, derived, iter24, provisional (iter-24 shell half-width at z 17)', 'c': 'low'}


def poly(xs_, zf, yf):
    xs_ = np.asarray(xs_, float); z = zf(xs_); y = -yf(xs_); ok = np.isfinite(z) & np.isfinite(y)
    return np.c_[xs_[ok], y[ok], z[ok]]


g = lambda a, b: np.arange(a, b + 0.01, 1.0)
wc = P3['wing_crease_R']; WCR_HB = fn(wc[:, 0], wc[:, 1])
POLY = {  # left side (y < 0)
    'belt': (poly(g(-30, 41), Z['belt'][0], PLAN_BELT), 'z photo-side, y hatch plan', 'high/med'),
    'shoulder_crease': (poly(g(-70, 71), Z['shoulder'][0], PLAN_BODY), 'z drawing, y hatch plan (max width)', 'med'),
    'bonnet_edge': (poly(g(-70, -33), Z['wing_crease'][0], lambda x: np.where(np.isfinite(WCR_HB(x)), WCR_HB(x), PLAN_BODY(x) - 2.5)),
                    'z photo-side ridge, y photo-front shut_bonnet_R rays on that z', 'med/low'),
    'boot_deck_edge': (poly(g(47, 67), Z['deck_crease'][0], lambda x: PLAN_BODY(x) - 2.5), 'z photo-side ridge, y hatch plan - 2.5', 'med/low'),
    'sill_crease': (poly(g(-37, 28), Z['sill_crease'][0], PLAN_BODY), 'z drawing, y hatch plan', 'med'),
    'dlo': (np.c_[PH['dlo_L'][:, 0], -TUMBLE(PH['dlo_L'][:, 2]), PH['dlo_L'][:, 2]], 'x,z photo-side, y hatch tumblehome', 'high/low'),
}
for k in ('arch_FL', 'arch_RL', 'shut_door_FL', 'shut_door_RL', 'shut_door_RL_rear', 'lamp_opening_L', 'tail_lamp_L',
          'bumper_front_strip', 'rubbing_strip_L', 'bumper_rear_strip', 'bumper_front_top', 'bumper_rear_top'):
    POLY[k.replace('_FL', '_front').replace('_RL', '_rear').replace('_L', '')] = (PH[k], 'photo-side at y %g' % YPLANE[k], 'high')
for k in ('bonnet_front_edge', 'grille_opening', 'lamp_R', 'boot_lid_rear_edge', 'tail_band_top', 'tail_lamp_R'):
    P = P3[k]; POLY[k + '_3d'] = (P[np.isfinite(P[:, 0])], '3/4 photo rays on a plane from the side view',
                                  'low' if k in ('boot_lid_rear_edge', 'tail_band_top', 'tail_lamp_R') else 'med')
POLY['crown_y0'] = (np.c_[PH['crown'][:, 0], np.zeros(len(PH['crown'])), PH['crown'][:, 1]], 'photo-side outline top', 'high')
for k in ('nose_face', 'tail_face'):
    POLY[k + '_y0'] = (np.c_[PH[k][:, 0], np.zeros(len(PH[k])), PH[k][:, 1]], 'photo-side outline end (bumper/grille profile, z 6-24)', 'med')


def sec(x):
    """Half section at station x: (hb, z) pairs from sill up to crown."""
    pts = []; xa1 = np.array([float(x)])
    for zk, hk in (('sill_bottom', 'max_body'), ('sill_crease', 'max_body'), ('rubbing_strip', 'max_body'), ('shoulder', 'max_body'),
                   ('wing_crease', None), ('deck_crease', None), ('belt', 'belt')):
        z = Z[zk][0](xa1)[0]
        h = HB[hk][0](xa1)[0] if hk else (WCR_HB(xa1)[0] if zk == 'wing_crease' else PLAN_BODY(xa1)[0] - 2.5)
        if np.isfinite(z) and np.isfinite(h): pts.append((float(h), float(z)))
    zt = Z['dlo_top'][0](xa1)[0]
    if np.isfinite(zt):
        for zz in np.arange(Z['belt'][0](xa1)[0] + 1, zt + 0.01, 1.0): pts.append((float(TUMBLE(zz)), float(zz)))
    pts.append((0.0, float(Z['crown'][0](xa1)[0]))); return sorted(pts, key=lambda p: p[1])


SECX = [-60, -45, -20, 0, 15, 35, 55, 65]
r2 = lambda P: np.round(np.asarray(P, float), 2).tolist()
J = {'_doc': 'Round 19 S1 station table for the 150 mm sedan, final mm. x -75 nose..+75 tail, y + = car right, z up from ground. '
     'stations: x every 2.5 mm plus named landmarks; z.* = heights on the left body side (crown at y 0, zone in crown_zone), '
     'hb.* = half-breadths |y|. Every value carries v (mm), s (source) and c (confidence high/med/low). '
     'polylines: 3D lines on the left side (y<0) unless named _R or _3d; mirror in y for the other side. sections: half sections [hb, z]. '
     'Sources: photo-side back-projected through its registered camera to per-line y planes (the owner car, primary); '
     'side line drawing of the same body registered to the axles and ends (shoulder, sill crease, checks); '
     'hatchback 4-view of the same platform for plan and tumblehome, normalised to factory width; 3/4 photos for nose and tail. '
     'Generated by Antares/scripts/blueprint.py.',
     'frame': {'axle_x': [XF, XR], 'wheel_centre_z': ZC, 'tyre_r': RT, 'half_width': HW, 'height': DIM['height']['final_mm']},
     'registration': {'drawing': REG, 'photo_side_planes_y': YPLANE, 'tilt_removed_deg': ROLL, 'rear_right_dz': round(DZ_RR, 2)},
     'compare_drawing_vs_photo': CMP,
     'landmarks': {k: {'x': round(float(v[0]), 2), 'z': None if v[1] is None else round(float(v[1]), 2), 's': v[2], 'c': v[3]}
                   for k, v in LM.items()},
     'stations': ST,
     'polylines': {k: {'pts': r2(P), 's': s, 'c': c} for k, (P, s, c) in POLY.items()},
     'sections': {str(x): r2(sec(x)) for x in SECX},
     'tumblehome_hb_z': r2(np.c_[TUMBLE(np.arange(26, 45.1, 1)), np.arange(26, 45.1, 1)])}
json.dump(J, open(os.path.join(REF, 'stations.json'), 'w'), indent=1)
log('stations.json: %d stations, %d landmarks, %d polylines' % (len(ST), len(LM), len(POLY)))

# ---------------------------------------------------------------- 5. blueprints (our own lines only, 10 px/mm)
S = 10
FONT = ImageFont.load_default(size=13); FONTB = ImageFont.load_default(size=20)


class Sheet:
    def __init__(s, x0, x1, y0, y1, title):
        s.x0, s.y1 = x0, y1; s.im = Image.new('RGB', (int((x1-x0)*S), int((y1-y0)*S)), 'white'); s.d = ImageDraw.Draw(s.im)
        for gx in np.arange(np.ceil(x0/5)*5, x1, 5):
            s.d.line([s.p(gx, y0), s.p(gx, y1)], fill=(232, 238, 246) if gx % 25 else (200, 212, 230))
        for gy in np.arange(np.ceil(y0/5)*5, y1, 5):
            s.d.line([s.p(x0, gy), s.p(x1, gy)], fill=(232, 238, 246) if gy % 25 else (200, 212, 230))
        s.d.text((10, s.im.height - 28), title, fill='black', font=FONTB)

    def p(s, a, b): return ((a - s.x0)*S, (s.y1 - b)*S)

    def line(s, P, col='black', w=2):
        P = [s.p(a, b) for a, b in np.asarray(P, float) if np.isfinite(a) and np.isfinite(b)]
        if len(P) > 1: s.d.line(P, fill=col, width=w)

    def label(s, a, b, t, col='black'): s.d.text(s.p(a, b), t, fill=col, font=FONT)

    def save(s, n): s.im.save(os.path.join(ANT, 'views', 'r19', 'blueprint-%s.png' % n))


os.makedirs(os.path.join(ANT, 'views', 'r19'), exist_ok=True)
BLK, BLU, RED_, GRN, GRY = (0, 0, 0), (30, 80, 200), (200, 40, 40), (20, 140, 60), (150, 150, 150)
sd = Sheet(-80, 80, -9, 56, 'SIDE (left side, nose left)  black: photo-side back-projected  green: crease ridges  blue: side drawing  10 px/mm')
sd.line([(-80, 0), (80, 0)], GRY, 1); sd.line([(-80, 45.183), (80, 45.183)], GRY, 1); sd.label(-79, 46.6, 'z 45.18 factory height')
t = np.linspace(0, 2*np.pi, 90)
for xa_ in (XF, XR): sd.line(np.c_[xa_ + RT*np.cos(t), ZC + RT*np.sin(t)], GRY, 1)
sd.line(PH['crown'], BLK, 3); sd.line(PH['nose_face'], BLK, 3); sd.line(PH['tail_face'], BLK, 3)
bt = PH['bottom']
for seg in np.split(bt, np.where(np.diff(bt[:, 0]) > 1.5)[0] + 1): sd.line(seg, BLK, 3)
for k in ('belt_L', 'dlo_L', 'sill_L', 'arch_FL', 'arch_RL', 'lamp_opening_L', 'tail_lamp_L', 'bumper_front_top', 'bumper_rear_top',
          'bumper_front_strip', 'bumper_rear_strip', 'rubbing_strip_L', 'shut_door_FL', 'shut_door_RL', 'shut_door_RL_rear'):
    sd.line(PH[k][:, [0, 2]], BLK, 2)
for k in ('wing_crease', 'deck_crease'): sd.line(PH[k][:, [0, 2]], GRN, 2)
for k in ('shoulder', 'sill_crease', 'crown'): sd.line(DRAW[k], BLU, 1)
for i, (k, v) in enumerate(sorted(LM.items(), key=lambda t: t[1][0])):
    sd.d.line([sd.p(v[0], -6), sd.p(v[0], -4.5)], fill=RED_, width=2)
    if v[1] is not None:
        q = sd.p(v[0], v[1]); sd.d.ellipse([q[0]-4, q[1]-4, q[0]+4, q[1]+4], outline=RED_, width=2)
    sd.label(v[0] - 1, 55 - 1.7*(i % 5), '%s %.1f' % (k, v[0]), RED_)
for k, lab in (('belt', 'belt'), ('shoulder', 'shoulder'), ('wing_crease', 'wing crease'), ('rubbing_strip', 'strip'), ('sill_crease', 'sill crease')):
    xx0 = 12 if k != 'wing_crease' else -60
    sd.label(xx0, Z[k][0](np.array([xx0]))[0] + 1.5, lab, BLU if k in ('shoulder', 'sill_crease') else BLK)
sd.save('side')

tp = Sheet(-80, 80, -40, 36, 'TOP (plan, nose left)  black body max  grey bumper  blue belt  green roof panel  red DLO top / photo edges')
xx = np.arange(-75, 75.01, 0.25)
for sgn in (-1, 1):
    for f, col in ((PLAN_BODY, BLK), (HB['bumper'][0], GRY), (HB['belt'][0], BLU), (PLAN_ROOF, GRN), (HB['dlo_top'][0], RED_)):
        tp.line(np.c_[xx, sgn*f(xx)], col, 2)
    for k in ('bonnet_front_edge', 'boot_lid_rear_edge', 'tail_band_top', 'bumper_front_strip', 'bumper_rear_top', 'wing_crease_R'):
        P = P3[k]; P = P[np.abs(P[:, 1]) <= np.nan_to_num(PLAN_BODY(P[:, 0]), nan=HW) + 0.3]
        tp.line(np.c_[P[:, 0], sgn*np.abs(P[:, 1])], RED_ if 'edge' in k or 'crease' in k else GRY, 2)
    for xa_, tr in ((XF, DIM['track_front']['final_mm']), (XR, DIM['track_rear']['final_mm'])):
        tp.line([(xa_ - RT, sgn*tr/2), (xa_ + RT, sgn*tr/2)], GRY, 4)
tp.line([(-80, 0), (80, 0)], GRY, 1)
for i, (k, v) in enumerate(sorted(LM.items(), key=lambda t: t[1][0])):
    if 'pillar' in k or 'screen' in k or k in ('deck_end', 'bonnet_front_edge', 'B_shut'):
        tp.line([(v[0], -30), (v[0], 30)], (235, 190, 190), 1); tp.label(v[0] - 1, -30.5 - 1.6*(i % 3), k, RED_)
tp.label(-79, 33, 'half-width 27.82 (factory), tracks grey bars'); tp.save('top')


def end_sheet(name, xs_sec, feats, title):
    e = Sheet(-34, 34, -4, 52, title); e.line([(-34, 0), (34, 0)], GRY, 1)
    cols = [BLK, BLU, GRN, RED_, (150, 90, 0), (120, 0, 160)]
    for i, x in enumerate(xs_sec):
        P = np.array(sec(x)); e.line(P, cols[i], 1); e.line(np.c_[-P[:, 0], P[:, 1]], cols[i], 1)
        for a, b in P:
            for sg in (-1, 1): q = e.p(sg*a, b); e.d.ellipse([q[0]-3, q[1]-3, q[0]+3, q[1]+3], fill=cols[i])
        e.label(-33, 44 - 1.8*i, 'half section x %+d' % x, cols[i])
    hz = np.arange(26, 45.1, 0.5); e.line(np.c_[TUMBLE(hz), hz], GRY, 1); e.line(np.c_[-TUMBLE(hz), hz], GRY, 1)
    for k in feats:
        P = P3[k]; P = P[np.isfinite(P[:, 0])]; P = P[np.abs(P[:, 1]) <= np.nan_to_num(PLAN_BODY(P[:, 0]), nan=HW) + 0.3]
        e.line(P[:, [1, 2]], RED_, 2)
        if P[:, 1].min() > 0: e.line(np.c_[-P[:, 1], P[:, 2]], RED_, 2)          # one-sided traces are mirrored
    tr = DIM['track_front' if name == 'front' else 'track_rear']['final_mm']/2
    for side in (-1, 1):
        a, b = e.p(side*tr - 3.2, 2*RT), e.p(side*tr + 3.2, 0); e.d.rectangle([min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]], outline=GRY)
    e.label(-33, 48, 'dots: known (hb, z) per station, thin chords between; grey: hatch tumblehome envelope, tyres; red: 3/4-photo features')
    e.save(name)


end_sheet('front', [-60, -45, -20, 0], ['bonnet_front_edge', 'grille_opening', 'lamp_R', 'bumper_front_strip', 'wing_crease_R'],
          'FRONT (looking aft from the nose; car right on the left)')
end_sheet('rear', [15, 35, 55, 65], ['boot_lid_rear_edge', 'tail_band_top', 'tail_lamp_R', 'bumper_rear_top'],
          'REAR (sections, mirrored half sections)')

# ---------------------------------------------------------------- drive-only: photo overlays and side comparison
PHOTOS = os.path.join(REF, 'photos')
L3 = [P for P, _, _ in POLY.values()] + [np.c_[P[:, 0], -P[:, 1], P[:, 2]] for k, (P, _, _) in POLY.items() if 'crown' not in k]
for n, c in CAM.items():
    f = os.path.join(PHOTOS, n + '.png')
    if not os.path.exists(f): continue
    im = Image.open(f).convert('RGB'); d = ImageDraw.Draw(im); w = max(2, im.width // 900)
    for k, l in LINES[n].items():
        if len(l['pts']) > 1: d.line([tuple(q) for q in l['pts']], fill=(0, 255, 0), width=1)
    sg = np.sign(c['location'][1])
    for P in L3:
        if len(P) > 1 and (np.nanmean(P[:, 1])*sg > 0 or np.nanmax(np.abs(P[:, 1])) < 12 or P[:, 1].min() < 0 < P[:, 1].max()): d.line([tuple(q) for q in project(c, P)], fill=(255, 40, 200), width=w)
    im.save(os.path.join(OUT, 'overlay-%s.png' % n.replace('photo-', '')))
f = os.path.join(PHOTOS, 'photo-side.png')
if os.path.exists(f):
    ph = np.asarray(Image.open(f).convert('L'), float); S2 = 10; panels = []
    X, Zg = np.meshgrid(np.arange(-78, 78, 1/S2), np.arange(48, -3, -1/S2))
    w = (X + 1j*Zg - B)/A; dk = map_coordinates(DK, [-w.imag, -w.real], order=1)/255.
    pp = lambda a, b: ((a + 78)*S2, (48 - b)*S2)
    for yp, keys in ((0.0, ('crown', 'wing_crease', 'deck_crease')), (-25.5, [k for k in PH if k not in ('crown', 'bottom')])):
        uv = project(CS, np.c_[X.ravel(), np.full(X.size, yp), Zg.ravel()])
        gimg = map_coordinates(ph, [uv[:, 1], uv[:, 0]], order=1).reshape(X.shape)
        im = ImageOps.autocontrast(Image.fromarray((255*(gimg/255)**0.5).astype(np.uint8)), cutoff=0.5).convert('RGB')
        a2 = np.asarray(im).astype(float); a2[..., 0] = a2[..., 0]*(1-dk) + 255*dk; a2[..., 1] *= 1-.7*dk; a2[..., 2] *= 1-.7*dk
        im = Image.fromarray(a2.astype(np.uint8)); d = ImageDraw.Draw(im)
        for k in keys:
            v = PH[k] if PH[k].shape[1] == 2 else PH[k][:, [0, 2]]
            if len(v) > 1: d.line([pp(a, b) for a, b in v], fill=(0, 255, 255), width=2)
        for gx in range(-75, 76, 5): d.line([pp(gx, -3), pp(gx, -2)], fill=(255, 255, 0)); d.text(pp(gx, -1.6), str(gx), fill=(255, 255, 0))
        for gz in range(0, 48, 5): d.line([pp(-78, gz), pp(-77, gz)], fill=(255, 255, 0)); d.text(pp(-76.8, gz + 0.6), str(gz), fill=(255, 255, 0))
        d.text((10, 10), 'photo-side rectified on plane y %g; red = side drawing (LSQ registered); cyan = back-projected traces on their planes' % yp,
               fill=(255, 255, 0))
        panels.append(im)
    out = Image.new('RGB', (panels[0].width, 2*panels[0].height)); out.paste(panels[0], (0, 0)); out.paste(panels[1], (0, panels[0].height))
    out.save(os.path.join(OUT, 'side-compare.png'))
open(os.path.join(OUT, 'blueprint-log.txt'), 'w').write('\n'.join(LOG) + '\n')
