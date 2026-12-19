"""S4 metrics M1 (silhouette IoU against frozen photo masks) and M2 (feature-line distance, two-sided p90, mm).
python3 metrics.py <raydir> [--save-masks]   (raydir holds ray-<cam>.npz from raymap.py)
Photo masks: photo-side = filled 'outline' trace; the other cameras = the challenger's manual outlines
(review24/challenger/measure.py, extracted to photo_outlines_manual.json). Both exclude wheels, arch interiors and
mirrors, so the model mask excludes tyres, discs, rims, nuts, liners, mirrors, wipers, exhaust and the interior.
M2 per line: P>M = trace samples (1 px) to the model feature, M>P = model feature pixels to the trace, restricted to
pixels whose nearest trace point is not within 3 % of an open trace's ends and is closer than 3 mm. The line value
is max(p90 P>M, p90 M>P) in mm (pixel * depth / focal at the nearest model hit).
Review37 ruling P0: a line the model does not produce is a FAIL (exit 1), never omitted; M1 is reported full and
region-gated (photo-rear-left quarantined past x 55); 'outline' = two-sided p90 (mm) between the model silhouette and
the photo outline, per camera (the +0.25 mm protect rule)."""
import json, sys, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_fill_holes, binary_erosion, distance_transform_edt
from scipy.spatial import cKDTree

import os
DBG = os.environ.get('M_DEBUG')
REF = Path(__file__).resolve().parent.parent/'agents'/'ref'
MAN = json.loads((REF/'photo_outlines_manual.json').read_text())
NOT_OUTLINE = ('tyre', 'disc', 'rim', 'nut', 'liner', 'wheel_back', 'mirror', 'wiper', 'exhaust', 'tub', 'seat',
               'dash', 'interior')
WINDOW = ('tub', 'seat', 'dash', 'interior')
WHEEL = ('tyre', 'disc', 'rim', 'nut', 'liner', 'wheel_back')
LAMP_F = ('headlamp', 'indicator', 'lamp_')
TAIL = ('tail_',)


def sel(names, pre):
    return np.array([any(n.startswith(p) for p in pre) for n in names] + [False])


def photo_mask(cam, w, h):
    C = json.loads((REF/f'cameras/{cam}.json').read_text()); s = w/C['width']
    if cam == 'photo-side':
        pts = np.array(json.loads((REF/'lines/photo-side.json').read_text())['lines']['outline']['pts'])*s
    else:
        pts = np.array(MAN[cam[6:]][0])*w/1000
    m = Image.new('1', (w, h)); ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=1)
    return np.array(m)


def boundary(m):
    return np.argwhere(m & ~binary_erosion(m))[:, ::-1].astype(float)


def edge_rows(m, top=True):
    """Topmost (or bottommost) pixel of the region per image column."""
    out = []
    for i in np.flatnonzero(m.any(0)):
        js = np.flatnonzero(m[:, i]); out.append((i, js[0] if top else js[-1]))
    return np.array(out, float).reshape(-1, 2)


def resample(a, step=1.0, closed=False):
    a = np.asarray(a, float); a = np.r_[a, a[:1]] if closed else a
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]
    s = np.linspace(0, d[-1], 1 + max(1, int(np.ceil(d[-1]/step))))
    return np.c_[np.interp(s, d, a[:, 0]), np.interp(s, d, a[:, 1])]


def run(raydir, save=False):
    res = {}
    for cam in ('photo-side', 'photo-front', 'photo-rear-left', 'photo-rear-right'):
        R = np.load(f'{raydir}/ray-{cam}.npz'); obj, xyz, names = R['obj'], R['xyz'], list(R['names'])
        h, w = obj.shape; Fp = float(R['F']); eye = R['eye']
        hit = obj >= 0
        o = np.where(hit, obj, len(names))
        model = binary_fill_holes(hit & ~sel(names, NOT_OUTLINE)[o])
        pm = photo_mask(cam, w, h)
        if save:
            Image.fromarray(np.uint8(pm)*255).save(f'{raydir}/mask-{cam}.png')
        dep = np.linalg.norm(xyz - eye, axis=2)
        _, (jj, ii) = distance_transform_edt(~hit, return_indices=True)
        mmpx = dep[jj, ii]/Fp                   # mm per pixel at the nearest model hit
        full = (model & pm).sum()/(model | pm).sum(); keep = np.ones_like(model)
        if cam == 'photo-rear-left':            # quarantined past x 55 (ruling 3.2)
            keep = xyz[jj, ii, 0] < 55.0
        iou = (model & pm & keep).sum()/((model | pm) & keep).sum()
        bm, bp = boundary(model), boundary(pm)
        bm = bm[keep[bm[:, 1].astype(int), bm[:, 0].astype(int)]]; bp = bp[keep[bp[:, 1].astype(int), bp[:, 0].astype(int)]]
        s1 = cKDTree(bm).query(bp)[0]*mmpx[bp[:, 1].astype(int), bp[:, 0].astype(int)]
        s2 = cKDTree(bp).query(bm)[0]*mmpx[bm[:, 1].astype(int), bm[:, 0].astype(int)]
        res[cam] = dict(iou=round(float(iou), 4), iou_full=round(float(full), 4),
                        outline_p90=round(float(max(np.quantile(s1, 0.9), np.quantile(s2, 0.9))), 3))
        if cam not in ('photo-side', 'photo-front'):
            continue
        L = json.loads((REF/f'lines/{cam}.json').read_text())['lines']; sc = w/json.loads(
            (REF/f'cameras/{cam}.json').read_text())['width']
        near = -1 if cam == 'photo-side' else 1           # visible side (y sign)
        ys = np.sign(np.nan_to_num(xyz[..., 1]))
        win = model & (~hit | sel(names, WINDOW)[o]) & (np.arange(h)[:, None] < h*0.6)

        def region(pre, side=0):
            m = sel(names, pre)[o] & hit
            return m & (ys == side) if side else m
        F = {}
        if cam == 'photo-side':
            F['belt_L'] = edge_rows(win, top=False); F['dlo_L'] = boundary(win)
            F['rubbing_strip_L'] = edge_rows(region(('strip_side', 'strip_door', 'strip_wing')))
            F['bumper_front_strip'] = edge_rows(region(('strip_front',)))
            F['bumper_rear_strip'] = edge_rows(region(('strip_rear',)))
            F['tail_lamp_L'] = boundary(region(TAIL, near))
            F['lamp_opening_L'] = boundary(region(LAMP_F, near))
            wh = region(WHEEL)
            xs = np.nan_to_num(xyz[..., 0])
            F['arch_FL'] = edge_rows(binary_fill_holes(wh) & (xs < -5)); F['arch_RL'] = edge_rows(binary_fill_holes(wh) & (xs > -5))
        else:
            body = sel(names, ('body',))[o] & hit
            X, Y, Z = (np.nan_to_num(xyz[..., k]) for k in range(3))
            bfe = body & (X < -64.0) & (Z > 19.9) & (np.abs(Y) < 25.0)   # bonnet above the grille and lamps
            F['bonnet_front_edge'] = edge_rows(bfe, top=False)
            F['lamp_opening_R'] = boundary(region(LAMP_F, 1)); F['lamp_opening_L'] = boundary(region(LAMP_F, -1))
            F['grille_opening'] = boundary(region(('grille',)))
            F['bumper_front_strip'] = edge_rows(region(('strip_front',), 1))
            F['foglamp_R'] = boundary(region(('foglamp',), 1)); F['foglamp_L'] = boundary(region(('foglamp',), -1))
        out = {}
        for k, q in F.items():
            if k not in L:
                continue                                    # no trace for this feature in this photo
            if not len(q):
                out[k] = None; continue                     # the model does not show the feature: FAIL
            a = resample(np.array(L[k]['pts'])*sc, 1.0, L[k].get('closed', False))
            ta, tq = cKDTree(a), cKDTree(q)
            d1 = tq.query(a)[0]*mmpx[np.clip(a[:, 1].astype(int), 0, h-1), np.clip(a[:, 0].astype(int), 0, w-1)]
            d2, ia = ta.query(q); s2 = mmpx[q[:, 1].astype(int), q[:, 0].astype(int)]; d2 = d2*s2
            if not L[k].get('closed', False):
                pad = max(2, int(0.03*len(a))); ok = (ia >= pad) & (ia < len(a) - pad)
            else:
                ok = np.ones(len(q), bool)
            d2 = d2[ok & (d2 < 3.0)]
            p1 = float(np.quantile(d1, 0.9)); p2 = float(np.quantile(d2, 0.9)) if len(d2) else p1
            out[k] = round(max(p1, p2), 2)
        if DBG:
            im = Image.open(REF/'photos'/json.loads((REF/f'cameras/{cam}.json').read_text())['image']).convert('RGB').resize((w, h))
            d = ImageDraw.Draw(im)
            for k, q in F.items():
                for x, y in q: d.point((x, y), fill=(255, 0, 0))
                if k in L: d.line([tuple(p) for p in np.array(L[k]['pts'])*sc], fill=(0, 255, 0))
            im.save(f'{raydir}/dbg-lines-{cam}.png')
        res[cam]['lines'] = out; res[cam]['missing'] = sorted(k for k, x in out.items() if x is None)
        v = [x for x in out.values() if x is not None]; res[cam]['M2'] = round(float(np.mean(v)), 3) if v else None
    s, f, rl = res['photo-side']['iou'], res['photo-front']['iou'], res['photo-rear-left']['iou']
    res['M1_weighted'] = round(0.4*s + 0.4*f + 0.2*rl, 4)
    res['M1_weighted_full'] = round(0.4*s + 0.4*f + 0.2*res['photo-rear-left']['iou_full'], 4)
    res['missing_lines'] = [f'{c}:{k}' for c in res if isinstance(res[c], dict) for k in res[c].get('missing', [])]
    return res


if __name__ == '__main__':
    r = run(sys.argv[1], '--save-masks' in sys.argv)
    json.dump(r, open(f'{sys.argv[1]}/metrics.json', 'w'), indent=1)
    print(json.dumps(r, indent=1))
    print('metrics.py sha256', hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:12])
    if r['missing_lines']:
        print('FAIL metrics: missing lines', r['missing_lines']); sys.exit(1)
    print('PASS metrics: every traced line measured')
