#!/usr/bin/env python3
"""Round 20 reference solver: register the new photo cameras and triangulate hard points.

Inputs (final mm frame: nose -x, +y car right, z up from the ground):
  agents/ref/points.json          landmark dictionary (rough guesses, known coordinates)
  agents/ref/picks/<photo>.json   pixel picks per photo ("<feature>_L" / "<feature>_R")
  agents/ref/cameras/<photo>.json cameras registered in round 19 (held fixed: --fixed)
Outputs:
  agents/ref/cameras/<photo>.json for every newly solved camera (same format as round 19)
  agents/ref/points-solved.json   triangulated points with per-view residuals (px, mm) and sigma
  <drive>/refs/<photo>-check.jpg  picks (green) against reprojections (red), never committed

A bundle adjustment (scipy least_squares, soft_l1) solves the free cameras (rotation, position, focal, principal point)
and the points together. Mirror pairs share (x, |y|, z). A point is ACCEPTED only with >= 2 views, every residual
<= 0.3 mm and a 1-sigma position uncertainty <= 0.3 mm (pick noise 1.5 px).

    python3 Antares/scripts/refs.py [--fixed photo-side,photo-front] [--drive DIR]
"""
import argparse, glob, json, os
import numpy as np
from scipy.linalg import rq
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

ANT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--ref', default=os.path.join(ANT, 'agents', 'ref'))
ap.add_argument('--fixed', default='photo-side')
ap.add_argument('--soft', default='', help='registered cameras refined under a prior to their pose')
ap.add_argument('--drive', default=os.environ.get('ANTARES_DRIVE', '/Volumes/BigMac_Ext/copilot_tmp/antares_r20'))
ap.add_argument('--no-images', action='store_true')
ap.add_argument('--accept-mm', type=float, default=0.3)
ap.add_argument('--pick-px', type=float, default=1.5)
ARGS = ap.parse_args()
REF = ARGS.ref
FIXED = [s for s in ARGS.fixed.split(',') if s]
SOFT = [s for s in ARGS.soft.split(',') if s]      # photo-front was registered from near-side wheels only: its far side drifts
FEAT = json.load(open(os.path.join(REF, 'points.json')))['features']
DIM = json.load(open(os.path.join(REF, 'dimensions.json')))
ZC = DIM['wheel_centre_height']['final_mm']
KNOWN_VAL = {'wheel_F': {'x': DIM['axle_x_final']['front'], 'z': ZC}, 'wheel_R': {'x': DIM['axle_x_final']['rear'], 'z': ZC}}


def bl_to_cv(c):
    """Blender camera JSON -> (R_cv world->camera, centre C, f px, cx, cy)."""
    w, x, y, z = c['rotation_quat_wxyz']
    Rb = Rotation.from_quat([x, y, z, w]).as_matrix()
    W = c['width']
    return (Rb @ np.diag([1, -1, -1])).T, np.asarray(c['location'], float), c['lens_mm'] / c['sensor_width_mm'] * W, \
        W / 2 - c['shift_x'] * W, c['height'] / 2 + c['shift_y'] * W


def cv_to_bl(name, image, W, H, R, C, f, cx, cy, fit):
    Rb = R.T @ np.diag([1, -1, -1]); qx, qy, qz, qw = Rotation.from_matrix(Rb).as_quat()
    return {'view': name, 'image': image, 'width': W, 'height': H, 'type': 'PERSP',
            'location': [round(float(v), 4) for v in C], 'rotation_quat_wxyz': [float(qw), float(qx), float(qy), float(qz)],
            'lens_mm': round(float(f / W * 36.0), 4), 'sensor_width_mm': 36.0, 'sensor_fit': 'HORIZONTAL',
            'shift_x': round(float((W / 2 - cx) / W), 6), 'shift_y': round(float((cy - H / 2) / W), 6),
            'ortho_scale': None, 'fit': fit}


def proj(R, C, f, cx, cy, P):
    Xc = (P - C) @ R.T
    return np.c_[cx + f * Xc[:, 0] / Xc[:, 2], cy + f * Xc[:, 1] / Xc[:, 2]], Xc[:, 2]


PER_CAR = ('plate_', 'wheel_')       # differ between cars (plate holders, ride height): one point per car
REF_CAR = 'photo'                    # the car of the fixed cameras: its wheels keep the factory axle x and z


def car_of(cam):
    return cam.split('-')[0]


def split(name, cam):
    feat, side = name.rsplit('_', 1)
    assert side in ('L', 'R') and feat in FEAT, name
    if feat.startswith(PER_CAR): feat = f'{feat}@{car_of(cam)}'
    return feat, (-1.0 if side == 'L' else 1.0)


def base(feat):
    return feat.split('@')[0]


# ---------------------------------------------------------------- observations
OBS = []        # (cam, feat, sign, u, v)
CAMS = {}
for fn in sorted(glob.glob(os.path.join(REF, 'picks', '*.json'))):
    p = json.load(open(fn)); cam = os.path.splitext(os.path.basename(fn))[0]
    CAMS[cam] = {'image': p['photo'], 'W': p['width'], 'H': p['height'], 'path': os.path.join(REF, p.get('photo_path') or ('photos/' + p['photo']))}
    for n, q in p['points'].items():
        feat, s = split(n, cam); OBS.append((cam, feat, s, float(q['uv'][0]), float(q['uv'][1])))
nobs = {}
for cam, feat, s, u, v in OBS:
    nobs.setdefault(feat, set()).add((cam, s))
FEATS = sorted(f for f, o in nobs.items() if len(o) >= 2)
ALL = list(OBS)
OBS = [o for o in OBS if o[1] in FEATS]
print(f'{len(CAMS)} photos, {len(OBS)} picks on {len(FEATS)} features (>= 2 observations)')

# ---------------------------------------------------------------- focal length from EXIF (free cameras)
SENSOR = {'Canon EOS 6D': (35.8, 5472), 'PENTAX K-x': (23.6, 4288)}     # body -> (sensor width mm, native width px)
F_PRIOR = 0.02      # relative 1-sigma of an EXIF focal length


def exif_f(cam):
    """Focal length in px from EXIF: sensor width and native pixel pitch (crop-safe) when the body is known, else the
    35 mm-equivalent focal on the frame diagonal. None without EXIF."""
    from PIL import Image, ExifTags
    path = os.path.join(REF, 'photos', CAMS[cam]['image'])
    if not os.path.exists(path): return None
    try:
        ex = Image.open(path).getexif(); t = {ExifTags.TAGS.get(k, k): v for k, v in list(ex.items()) + list(ex.get_ifd(0x8769).items())}
    except Exception: return None
    model = str(t.get('Model', '')).strip()
    if model in SENSOR and t.get('FocalLength'):
        sw, nw = SENSOR[model]; return float(t['FocalLength']) / (sw / nw)
    if t.get('FocalLengthIn35mmFilm'):
        return float(t['FocalLengthIn35mmFilm']) / 43.267 * float(np.hypot(CAMS[cam]['W'], CAMS[cam]['H']))
    return None


F0 = {c: exif_f(c) for c in CAMS}
print('EXIF focal px:', {c: round(v) for c, v in F0.items() if v})


def guess(feat, s):
    g = FEAT[base(feat)]['guess']; return np.array([g[0], s * g[1], g[2]])


def known(fe):
    kn = FEAT[base(fe)].get('known', [])
    if '@' in fe and fe.split('@')[1] != REF_CAR: return [k for k in kn if k == 'x']   # axles are body geometry; ride height is not
    return kn


# ---------------------------------------------------------------- per-camera start (DLT on the rough guesses)
def dlt(cam):
    rows = [(guess(f, s), u, v) for c, f, s, u, v in ALL if c == cam]
    if len(rows) < 6: return None
    X = np.array([r[0] for r in rows]); uv = np.array([[r[1], r[2]] for r in rows])
    m, sd = X.mean(0), X.std() or 1.0; Xn = (X - m) / sd
    um, us = uv.mean(0), uv.std() or 1.0; un = (uv - um) / us
    A = []
    for (x, y, z), (u, v) in zip(Xn, un):
        A.append([x, y, z, 1, 0, 0, 0, 0, -u * x, -u * y, -u * z, -u]); A.append([0, 0, 0, 0, x, y, z, 1, -v * x, -v * y, -v * z, -v])
    Pn = np.linalg.svd(np.array(A))[2][-1].reshape(3, 4)
    T = np.array([[1 / us, 0, -um[0] / us], [0, 1 / us, -um[1] / us], [0, 0, 1]])
    S = np.array([[1 / sd, 0, 0, -m[0] / sd], [0, 1 / sd, 0, -m[1] / sd], [0, 0, 1 / sd, -m[2] / sd], [0, 0, 0, 1]])
    P = np.linalg.inv(T) @ Pn @ S
    if np.linalg.det(P[:, :3]) < 0: P = -P
    K, R = rq(P[:, :3]); D = np.diag(np.sign(np.diag(K))); K, R = K @ D, D @ R
    if np.linalg.det(R) < 0: R = -R; P = -P; K, R = rq(P[:, :3]); D = np.diag(np.sign(np.diag(K))); K, R = K @ D, D @ R
    C = -np.linalg.solve(P[:, :3], P[:, 3]); K = K / K[2, 2]
    Xc = (X - C) @ R.T
    if np.median(Xc[:, 2]) < 0: return None
    return R, C, 0.5 * (K[0, 0] + K[1, 1]), K[0, 2], K[1, 2]


def cam_only(cam, init):
    R, C, f, cx, cy = init; W, H = CAMS[cam]['W'], CAMS[cam]['H']
    rows = [(guess(fe, s), u, v) for c, fe, s, u, v in ALL if c == cam]
    X = np.array([r[0] for r in rows]); uv = np.array([[r[1], r[2]] for r in rows])

    def res(p):
        Rm = Rotation.from_rotvec(p[:3]).as_matrix(); q, _ = proj(Rm, p[3:6], p[6], p[7], p[8], X)
        return np.r_[(q - uv).ravel(), (p[7] - W / 2) / (0.05 * W), (p[8] - H / 2) / (0.05 * W)]
    p0 = np.r_[Rotation.from_matrix(R).as_rotvec(), C, f, cx, cy]
    r = least_squares(res, p0, loss='soft_l1', f_scale=20.0)
    return Rotation.from_rotvec(r.x[:3]).as_matrix(), r.x[3:6], r.x[6], r.x[7], r.x[8]


START = {}
for cam in CAMS:
    jf = os.path.join(REF, 'cameras', cam + '.json')
    if os.path.exists(jf):
        START[cam] = bl_to_cv(json.load(open(jf)))
    else:
        d = dlt(cam)
        if d is None: print(f'  {cam}: too few picks for a start, skipped'); continue
        if F0.get(cam): d = d[:2] + (F0[cam],) + d[3:]
        START[cam] = cam_only(cam, d)
START0 = dict(START)
MIN_OBS = 10
PRIOR_MM = 10.0
for c in [c for c in START if c not in FIXED]:
    k = sum(1 for o in OBS if o[0] == c)
    if k < MIN_OBS: print(f'  {c}: {k} shared picks < {MIN_OBS}, left out of the solve'); START.pop(c)
FREE = [c for c in START if c not in FIXED]
FIX = [c for c in START if c in FIXED]
OBS = [o for o in OBS if o[0] in START]
print('fixed:', FIX, ' free:', FREE)

# ---------------------------------------------------------------- joint bundle adjustment
PIDX = {}       # feat -> (param offset, mask of free coords among x, a, z)
n = 9 * len(FREE)
for fe in FEATS:
    kn = known(fe); free = [k for k in ('x', 'a', 'z') if k not in kn]
    PIDX[fe] = (n, free); n += len(free)


def unpack(p):
    cams = {c: START[c] for c in FIX}
    for i, c in enumerate(FREE):
        q = p[9 * i: 9 * i + 9]; cams[c] = (Rotation.from_rotvec(q[:3]).as_matrix(), q[3:6], q[6], q[7], q[8])
    pts = {}
    for fe, (o, free) in PIDX.items():
        g = FEAT[base(fe)]['guess']; v = {'x': g[0], 'a': g[1], 'z': g[2]}
        if known(fe): v.update(KNOWN_VAL.get(base(fe), {}))
        for j, k in enumerate(free): v[k] = p[o + j]
        pts[fe] = np.array([v['x'], v['a'], v['z']])
    return cams, pts


p0 = np.zeros(n)
for i, c in enumerate(FREE):
    R, C, f, cx, cy = START[c]; p0[9 * i: 9 * i + 9] = np.r_[Rotation.from_matrix(R).as_rotvec(), C, f, cx, cy]
for fe, (o, free) in PIDX.items():
    g = dict(zip('xaz', FEAT[base(fe)]['guess']))
    for j, k in enumerate(free): p0[o + j] = g[k]
OC = np.array([FREE.index(o[0]) if o[0] in FREE else -1 for o in OBS])


def residuals(p):
    cams, pts = unpack(p); out = np.empty(2 * len(OBS))
    for i, (c, fe, s, u, v) in enumerate(OBS):
        P = pts[fe] * [1, s, 1]; q, _ = proj(*cams[c], P[None]); out[2 * i: 2 * i + 2] = q[0] - (u, v)
    pri = []
    for fe, (o, free) in PIDX.items():      # weak prior to the rough guess: stops ill-conditioned points running away
        g = dict(zip('xaz', FEAT[base(fe)]['guess']))
        pri += [(p[o + j] - g[k]) / PRIOR_MM for j, k in enumerate(free)]
    for c in FREE:      # weak principal-point prior (crops allowed); EXIF focal prior (else depth trades for width)
        W, H = CAMS[c]['W'], CAMS[c]['H']; _, _, f, cx, cy = cams[c]
        pcx, pcy, sg = (START0[c][3], START0[c][4], 0.01) if c in SOFT else (W / 2, H / 2, 0.08)
        pri += [(cx - pcx) / (sg * W), (cy - pcy) / (sg * W)]
        if F0.get(c): pri += [(f - F0[c]) / (F_PRIOR * F0[c]) * 3.0]
        if c in SOFT:       # stay near the registered pose: 0.3 deg, 2 mm, 2% focal
            R0, C0, f0, _, _ = START0[c]; Rc, Cc = cams[c][0], cams[c][1]
            pri += list(Rotation.from_matrix(Rc @ R0.T).as_rotvec() / np.radians(0.3) * 3.0) + list((Cc - C0) / 2.0 * 3.0) + [(f - f0) / (0.02 * f0) * 3.0]
    return np.r_[out, pri]


sol = least_squares(residuals, p0, loss='soft_l1', f_scale=3.0, x_scale='jac', max_nfev=400)
for it in range(2):     # drop gross pick errors (> 12 px) once or twice, then re-solve
    r = residuals(sol.x)[:2 * len(OBS)].reshape(-1, 2); e = np.hypot(r[:, 0], r[:, 1])
    bad = e > 12.0
    if not bad.any(): break
    for o, b, ee in zip(OBS, bad, e):
        if b: print(f'  drop {o[0]} {o[1]}_{"L" if o[2] < 0 else "R"}: {ee:.1f} px')
    OBS = [o for o, b in zip(OBS, bad) if not b]
    sol = least_squares(residuals, sol.x, loss='soft_l1', f_scale=3.0, x_scale='jac', max_nfev=400)
cams, pts = unpack(sol.x)

# ---------------------------------------------------------------- report
per = {}
for c, fe, s, u, v in OBS:
    P = pts[fe] * [1, s, 1]; q, d = proj(*cams[c], P[None]); e = float(np.hypot(*(q[0] - (u, v))))
    mm = e * d[0] / cams[c][2]
    per.setdefault(fe, []).append({'cam': c, 'side': 'L' if s < 0 else 'R', 'err_px': round(e, 2), 'err_mm': round(float(mm), 3)})


try:
    Jf = sol.jac.toarray() if hasattr(sol.jac, 'toarray') else sol.jac
    COV = np.linalg.pinv(Jf.T @ Jf) * ARGS.pick_px ** 2
except Exception:
    COV = None


def sigma_full(fe):
    o, free = PIDX[fe]
    if not free or COV is None: return 0.0
    v = np.diag(COV)[o:o + len(free)]; return float(np.sqrt(np.max(np.abs(v))))


HALF_W = DIM['width']['final_mm'] / 2


def sigma(fe):
    """1-sigma position uncertainty (max axis, mm) of a point from its rays, cameras held."""
    o, free = PIDX[fe]
    if not free: return 0.0
    J = []
    for c, f2, s, u, v in OBS:
        if f2 != fe: continue
        for j, k in enumerate(free):
            h = 1e-3; P0 = pts[fe].copy(); P1 = P0.copy(); P1['xaz'.index(k)] += h
            q0, _ = proj(*cams[c], (P0 * [1, s, 1])[None]); q1, _ = proj(*cams[c], (P1 * [1, s, 1])[None])
            J.append((c, s, u, v, j, (q1[0] - q0[0]) / h))
    rows = {}
    for c, s, u, v, j, g in J: rows.setdefault((c, s, u, v), np.zeros((2, len(free))))[:, j] = g
    A = np.vstack(list(rows.values()))
    try: cov = np.linalg.inv(A.T @ A) * ARGS.pick_px ** 2
    except np.linalg.LinAlgError: return 99.0
    return float(np.sqrt(np.max(np.diag(cov))))


solved, acc = {}, 0
for fe in FEATS:
    if fe not in per: continue
    views = per[fe]; sg = max(sigma(fe), sigma_full(fe)); worst = max(v['err_mm'] for v in views)
    inside = abs(pts[fe][0]) <= 76.0 and 0.0 <= pts[fe][1] <= HALF_W + 0.5 and 0.0 <= pts[fe][2] <= 46.0
    ok = len({(v['cam'], v['side']) for v in views}) >= 2 and worst <= ARGS.accept_mm and sg <= ARGS.accept_mm and inside
    acc += ok
    solved[fe] = {'xyz_L': [round(float(pts[fe][0]), 3), round(float(-pts[fe][1]), 3), round(float(pts[fe][2]), 3)],
                  'accepted': bool(ok), 'worst_mm': worst, 'sigma_mm': round(sg, 3), 'views': views,
                  'guess': FEAT[base(fe)]['guess']}
camfit = {}
for c in START:
    e = [(v['err_px'], v['err_mm']) for fe in per for v in per[fe] if v['cam'] == c]
    if not e: continue
    e = np.array(e); camfit[c] = {'points': len(e), 'rms_px': round(float(np.sqrt((e[:, 0] ** 2).mean())), 2),
                                  'rms_mm': round(float(np.sqrt((e[:, 1] ** 2).mean())), 3), 'max_mm': round(float(e[:, 1].max()), 3)}
    print(f'  {c:20s} {"fixed" if c in FIX else "free "} n={len(e):2d} rms {camfit[c]["rms_px"]:5.2f} px '
          f'{camfit[c]["rms_mm"]:.3f} mm  max {camfit[c]["max_mm"]:.3f} mm  f={cams[c][2]:.0f}px')
for c in FREE:
    W, H = CAMS[c]['W'], CAMS[c]['H']
    fit = dict(camfit[c], status='R20-BUNDLE', solver='refs.py', fixed_cameras=FIX)
    json.dump(cv_to_bl(c, CAMS[c]['image'], W, H, *cams[c], fit), open(os.path.join(REF, 'cameras', c + '.json'), 'w'), indent=1)
json.dump({'_doc': 'Round 20 triangulated landmarks (refs.py). xyz_L = car-left point (mirror y for the right). '
                   'accepted = >= 2 views, every residual and 1-sigma <= %.2f mm.' % ARGS.accept_mm,
           'fixed_cameras': FIX, 'cameras': camfit, 'points': solved},
          open(os.path.join(REF, 'points-solved.json'), 'w'), indent=1)
print(f'{acc}/{len(solved)} points accepted (<= {ARGS.accept_mm} mm)')
for fe, s in sorted(solved.items(), key=lambda t: -t[1]['worst_mm']):
    g = np.array(s['guess']); x = np.array(s['xyz_L']) * [1, -1, 1]
    print(f'  {fe:17s} {"OK " if s["accepted"] else "-- "} xyz {x[0]:7.2f} {x[1]:6.2f} {x[2]:6.2f}  moved {np.linalg.norm(x - g):5.2f}'
          f'  worst {s["worst_mm"]:.3f}  sigma {s["sigma_mm"]:.3f}  views {len(s["views"])}')

if not ARGS.no_images:
    from PIL import Image, ImageDraw
    out = os.path.join(ARGS.drive, 'refs'); os.makedirs(out, exist_ok=True)
    for c in START:
        path = CAMS[c].get('path') or os.path.join(REF, 'photos', CAMS[c]['image'])
        if not os.path.exists(path): continue
        im = Image.open(path).convert('RGB'); d = ImageDraw.Draw(im); r = max(6, im.width // 300)
        for cc, fe, s, u, v in OBS:
            if cc != c: continue
            q, _ = proj(*cams[c], (pts[fe] * [1, s, 1])[None]); qu, qv = q[0]
            d.ellipse([u - r, v - r, u + r, v + r], outline=(0, 255, 0), width=3)
            d.line([(qu - r, qv), (qu + r, qv)], fill=(255, 0, 0), width=3); d.line([(qu, qv - r), (qu, qv + r)], fill=(255, 0, 0), width=3)
        for fe in pts:     # accepted points not picked in this view (prediction only)
            for s in (-1, 1):
                if solved.get(fe, {}).get('accepted') and not any(o[0] == c and o[1] == fe and o[2] == s for o in OBS):
                    q, dd = proj(*cams[c], (pts[fe] * [1, s, 1])[None])
                    if dd[0] > 0 and 0 <= q[0, 0] < im.width and 0 <= q[0, 1] < im.height:
                        qu, qv = q[0]; d.line([(qu - r, qv - r), (qu + r, qv + r)], fill=(0, 200, 255), width=2)
        im.thumbnail((2400, 2400)); im.save(os.path.join(out, c + '-check.jpg'), quality=88)
    print('check images ->', out)
