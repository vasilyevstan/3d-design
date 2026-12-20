"""R41 C-A gates measured outside Blender (system python3 with PIL).

Inputs come from details_p1.py: labelled ray maps (ca_raymap), GC6 receipts (ca_hash), GC2 face counts (ca_bright),
GC4 counts (gc4) and grey renders (body.render_views).

  python3 ca_gates.py gc1  RAYDIR RENDERDIR TAG [views]  colour per named cell
  python3 ca_gates.py gc2  RAYDIR BRIGHT.json [views]     no brightwork in the tail band
  python3 ca_gates.py gc3  RAYDIR ROSTER.json             required cells, fail closed
  python3 ca_gates.py gc6  REF.json CAND.json             non-regression outside the write set
  python3 ca_gates.py gap  RAYDIR [view]                  Addendum 3: band-to-pocket gap reads black
  python3 ca_gates.py g8   RAYDIR RENDERDIR TAG [views]   panel / lid-paint luminance

Every command exits 1 on FAIL (and on missing or empty input) and 0 on PASS.
"""
import colorsys
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion

REAR = ('photo-rear-left', 'photo-rear-right', 'silver-rear-left', 'white-5')
TIER_Z = (21.71, 24.47)
LAMP, PANEL = 'tail_lamp_p1_lens', 'tail_panel_p1_lens'
DARK = ('trim_black', 'tail_panel_black')
BRIGHT = ('brightwork', 'wheel_silver', 'strip_front_p1', 'grille_slat', 'chrome')


def load(raydir, view):
    f = Path(raydir) / f'ray-{view}.npz'
    if not f.exists(): raise SystemExit(f'FAIL missing ray map {f}')
    r = np.load(f); names = [str(n) for n in r['names']]; mats = [str(m) for m in r['mats']]
    obj, mat = r['obj'], r['mat']
    on = np.array(names + [''])[np.where(obj >= 0, obj, len(names))]
    mn = np.array(mats + [''])[np.where(mat >= 0, mat, len(mats))]
    return on, mn, np.nan_to_num(r['xyz'])


def cells(on, mn, xyz):
    """First-hit masks of the named cells: 3 tiers x 2 sides (lamp lens, not the dividers' trim_black), the two red
    inboard bands x 2 sides, and the panel. L is y < 0."""
    y, z = xyz[..., 1], xyz[..., 2]
    lens = (on == LAMP) & ~np.isin(mn, ('trim_black', ''))
    pan = on == PANEL; band = pan & (mn == 'lens_red')
    C = {}
    for sd, sm in (('L', y < 0), ('R', y > 0)):
        C[f'tier_top_{sd}'] = lens & sm & (z > TIER_Z[1])
        C[f'tier_mid_{sd}'] = lens & sm & (z > TIER_Z[0]) & (z < TIER_Z[1])
        C[f'tier_low_{sd}'] = lens & sm & (z < TIER_Z[0])
        C[f'band_top_{sd}'] = band & sm & (z > 23.0)
        C[f'band_bot_{sd}'] = band & sm & (z < 23.0)
    C['panel'] = pan & (mn == 'tail_panel_black')
    return C


def render(rdir, tag, view, shape, mode='grey'):
    f = Path(rdir) / 'renders' / f'{tag}_{view}_{mode}.png'
    if not f.exists(): raise SystemExit(f'FAIL missing render {f}')
    im = Image.open(f).convert('RGB').resize((shape[1], shape[0]), Image.BOX)
    return np.asarray(im, float) / 255.0


def hsv(px):
    return np.array([colorsys.rgb_to_hsv(*p) for p in px]).reshape(-1, 3)


def gc1(raydir, rdir, tag, views=REAR):
    ok = True; rows = []
    for v in views:
        on, mn, xyz = load(raydir, v); C = cells(on, mn, xyz); img = render(rdir, tag, v, on.shape)
        lensall = np.zeros(on.shape, bool)
        for k, m in C.items():
            if k == 'panel': continue
            lensall |= m
            e = binary_erosion(m, iterations=2)
            if e.sum() < 20: continue                       # too small to judge here; presence is GC3's job
            H = hsv(img[e]); h = H[:, 0] * 360; s = H[:, 1]; val = H[:, 2]
            hm = float(np.degrees(np.angle(np.exp(1j * np.radians(h)).mean())) % 360)
            red_want = not k.startswith('tier_mid')
            if red_want:
                good = (hm >= 340 or hm <= 15) and np.median(s) >= 0.55 and 0.12 <= np.median(val) <= 0.60
                want = 'red H[340,15] S>=.55 V.12-.60'
            else:
                good = np.median(val) <= 0.12 and np.median(s) <= 0.35
                want = 'smoked V<=.12 S<=.35'
            ok &= good
            rows.append(f'GC1 {v:17s} {k:13s} n {int(e.sum()):5d} H {hm:6.1f} S {np.median(s):.3f} V {np.median(val):.3f}  {want}  {"PASS" if good else "FAIL"}')
        e = binary_erosion(lensall, iterations=2); H = hsv(img[e])
        amb = int(((H[:, 0] * 360 >= 20) & (H[:, 0] * 360 <= 50) & (H[:, 1] > 0.5)).sum()); ok &= amb == 0
        rows.append(f'GC1 {v:17s} amber px in lens masks {amb}  (=0)  {"PASS" if amb == 0 else "FAIL"}')
    return ok, rows


def gc2(raydir, bright_json, views=REAR):
    B = json.load(open(bright_json)); nf = int(sum(B.values())); ok = nf == 0
    rows = [f'GC2 faces {nf} {B}  (=0)  {"PASS" if nf == 0 else "FAIL"}']
    for v in views:
        on, mn, xyz = load(raydir, v); x, y, z = xyz[..., 0], xyz[..., 1], xyz[..., 2]
        br = np.zeros(on.shape, bool)
        for b in BRIGHT: br |= np.char.find(mn.astype(str), b) >= 0
        n = int((br & (on != 'strip_rear_chrome') & (x > 64) & (np.abs(y) <= 27.5) & (z >= 18.5) & (z <= 27.6)).sum())
        ok &= n == 0; rows.append(f'GC2 {v:17s} bright px {n}  (=0)  {"PASS" if n == 0 else "FAIL"}')
    return ok, rows


def gc3(raydir, roster_json):
    R = json.load(open(roster_json)).get('items') or {}
    if not R: return False, ['GC3 FAIL empty roster']
    ok = True; rows = []; seen = set()
    for v, lim in (('photo-rear-right', 200), ('silver-rear-left', 100)):
        C = cells(*load(raydir, v))
        for k, req in R.items():
            if (k, v) in seen: ok = False; rows.append(f'GC3 FAIL duplicate {k}')
            seen.add((k, v))
            n = int(C[k].sum()) if k in C else -1
            good = n >= int(req.get(v, lim)) and np.isfinite(n); ok &= good
            rows.append(f'GC3 {v:17s} {k:13s} {n:6d} px  (>={req.get(v, lim)})  {"PASS" if good else "FAIL " + k}')
    return ok, rows


def gc6(ref_json, cand_json):
    A, B = json.load(open(ref_json)), json.load(open(cand_json)); rows = []
    miss = sorted(set(A) - set(B)); new = sorted(set(B) - set(A))
    diff = sorted(k for k in set(A) & set(B) if A[k] != B[k])
    for k in diff:
        rows.append(f'GC6 changed {k}: ' + ', '.join(f for f in A[k] if A[k][f] != B[k].get(f)))
    ok = not miss and not new and not diff
    rows.append(f'GC6 objects {len(A)} -> {len(B)}; missing {miss} new {new} changed {len(diff)}  {"PASS" if ok else "FAIL"}')
    return ok, rows


BADPX = []


def gap(raydir, view='photo-rear-right', s_in_shift=None):
    """Addendum 3: pixels between the kept plate_pocket's outer edge and the band's inboard edge, at the band rows,
    are dark (trim_black / tail_panel_black), never paint or red; and the 3D gap |y|band_in - |y|rim is 0.5-2.0."""
    on, mn, xyz = load(raydir, view); y, z = xyz[..., 1], xyz[..., 2]; ok = True; rows = []
    band = (on == PANEL) & (mn == 'lens_red'); pocket = on == 'plate_pocket'
    for sd, sg in (('L', -1), ('R', 1)):
        for nm, z0, z1 in (('top', 24.6, 26.6),):       # the bottom band (z < 21.71) lies below the pocket (z 21.6-26.8)
            rws = sorted(set(np.nonzero(band & (np.sign(y) == sg) & (z > z0) & (z < z1))[0]))
            bad = 0; tot = 0; gaps = []
            for j in rws:
                bi = np.nonzero(band[j] & (np.sign(y[j]) == sg))[0]; pi = np.nonzero(pocket[j] & (np.sign(y[j]) == sg))[0]
                if not len(bi) or not len(pi): continue
                yb = np.abs(y[j, bi]).min(); yr = np.abs(y[j, pi]).max()
                if s_in_shift is not None: yb = yr + s_in_shift
                gaps.append(yb - yr)
                cols = np.nonzero((np.sign(y[j]) == sg) & (np.abs(y[j]) > yr) & (np.abs(y[j]) < yb) & (on[j] != ''))[0]
                tot += len(cols); nd = ~np.isin(mn[j, cols], DARK); bad += int(nd.sum())
                for c in cols[nd]: BADPX.append((view, sd, int(j), int(c), str(on[j, c]), str(mn[j, c]), round(float(abs(y[j, c])), 3)))
            g = float(np.median(gaps)) if gaps else float('nan')
            good = len(gaps) >= 5 and 0.5 <= g <= 2.0 and bad == 0; ok &= good
            rows += [f'GAP   non-dark px {b}' for b in BADPX if b[1] == sd][:8]
            rows.append(f'GAP {view} {nm}_{sd} rows {len(gaps)} gap {g:.3f} (0.5-2.0) gap px {tot} non-dark {bad}  {"PASS" if good else "FAIL"}')
    return ok, rows


def lum(img):
    l = np.where(img <= 0.04045, img / 12.92, ((img + 0.055) / 1.055) ** 2.4)      # linear Y, as P-1's G8
    return 0.2126 * l[..., 0] + 0.7152 * l[..., 1] + 0.0722 * l[..., 2]


def g8(raydir, rdir, tag, views=('silver-rear-left', 'photo-rear-left'), lo=0.066, hi=0.264):
    """P1-G8 live: median luminance of the first-hit black-panel pixels over the lid paint (eroded masks, linear Y
    as in P-1's G8) must be in 0.066-0.264. Lid paint: body paint first hits on the lid, x 60-68,
    |y| <= 12, z 27-30."""
    ok = True; rows = []
    for v in views:
        on, mn, xyz = load(raydir, v); img = render(rdir, tag, v, on.shape); x, y, z = xyz[..., 0], xyz[..., 1], xyz[..., 2]
        pm = binary_erosion((on == PANEL) & (mn == 'tail_panel_black'), iterations=2)
        lm = binary_erosion((on == 'body') & (mn == 'paint') & (x > 66) & (x < 72.3) & (np.abs(y) <= 11) & (z > 28) & (z < 32), iterations=2)
        if pm.sum() < 20 or lm.sum() < 20: ok = False; rows.append(f'G8 {v} FAIL masks {pm.sum()} {lm.sum()}'); continue
        r = float(np.median(lum(img[pm])) / np.median(lum(img[lm]))); good = lo <= r <= hi; ok &= good
        rows.append(f'G8 {v:17s} panel {np.median(lum(img[pm])):.4f} / lid {np.median(lum(img[lm])):.4f} = {r:.3f}  ({lo}-{hi})  {"PASS" if good else "FAIL"}  n {pm.sum()}/{lm.sum()}')
    return ok, rows


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: raise SystemExit(__doc__)
    cmd = a[0]
    try:
        if cmd == 'gc1': ok, rows = gc1(a[1], a[2], a[3], a[4].split(',') if len(a) > 4 else REAR)
        elif cmd == 'gc2': ok, rows = gc2(a[1], a[2], a[3].split(',') if len(a) > 3 else REAR)
        elif cmd == 'gc3': ok, rows = gc3(a[1], a[2])
        elif cmd == 'gc6': ok, rows = gc6(a[1], a[2])
        elif cmd == 'gap': ok, rows = gap(a[1], a[2] if len(a) > 2 else 'photo-rear-right',
                                          float(a[3]) if len(a) > 3 else None)
        elif cmd == 'g8': ok, rows = g8(a[1], a[2], a[3], a[4].split(',') if len(a) > 4 else ('silver-rear-left', 'photo-rear-left'))
        else: raise SystemExit(f'FAIL unknown command {cmd}')
    except (KeyError, ValueError, FileNotFoundError) as e:
        print(f'{cmd.upper()} FAIL {type(e).__name__}: {e}'); sys.exit(1)
    print('\n'.join(rows)); print(f'{cmd.upper()} {"PASS" if ok else "FAIL"}'); sys.exit(0 if ok else 1)
