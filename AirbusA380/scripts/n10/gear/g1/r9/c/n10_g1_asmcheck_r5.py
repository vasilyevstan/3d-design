"""ASM-INTERFERENCE r5 (r9/c): the r4 loader and pair list, plus an explicit contact allow-list.
An overlap passes only if it is a named intended contact: its whole overlap bbox lies inside the named box (probe bbox +- 0.02 mm)
and its volume is <= the cap (0.05 mm3). Any other overlap > 0.001 mm3 (TOL, as r4) FAILs.
usage: n10_g1_asmcheck_r5.py ROUND ALLOW.json"""
import json, sys, numpy as np, trimesh, manifold3d as md
from pathlib import Path
O = Path(sys.argv[1]); AL = json.loads(Path(sys.argv[2]).read_text())
P = json.loads((O / 'parts.json').read_text())['parts']
TOL, CAP = 0.001, 0.05
def load(fn):
    t = trimesh.load(fn, process=True)
    m = md.Manifold(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    assert str(m.status()).endswith("NoError") and m.volume() > 0, (fn, m.status(), m.volume())
    return m
body = {}
for r in P:
    if r['plate'] == 'C1':
        continue
    for col, v in r['vols'].items():
        for pose, fn in v.get('body', {}).items():
            body[(r['name'], pose, col)] = load(fn)
get = lambda n, pose, col: body[(n, pose, col)]
def bbox(m):
    b = m.bounding_box()
    return np.array(b[:3]), np.array(b[3:])
def pairs(shift=None):
    """yield (key, manifold A, manifold B); shift = (key, dxyz) moves B of that pair"""
    for g in ('WR', 'WL', 'BR', 'BL'):
        lo = get(g + '-leg-lower', 'fixed', 'alloy'); up = get(g + '-leg-upper', 'fixed', 'white')
        yield '%s lower^upper' % g, lo, up
        for pose in ('table', 'hang'):
            for w in 'AB':
                h = get('%s-bogie-%s' % (g, w), pose, 'alloy') + get('%s-bogie-%s' % (g, w), pose, 'charcoal')
                for nm, x in (('lower', lo), ('upper', up)):
                    yield '%s %s %s %s' % (g, pose, w, nm), x, h
        yield '%s A^B table' % g, get(g + '-bogie-A', 'table', 'alloy'), get(g + '-bogie-B', 'table', 'alloy')
    n = get('N-leg', 'fixed', 'white') + get('N-leg', 'fixed', 'alloy')
    for s in ('N-wheel-R', 'N-wheel-L'):
        yield '%s ^leg' % s, get(s, 'fixed', 'charcoal') + get(s, 'fixed', 'alloy'), n
def judge(key, A, B, dB=None):
    if dB is not None:
        B = B.translate(list(map(float, dB)))
    X = A ^ B; v = X.volume()
    if v <= TOL:
        return None
    lo, hi = bbox(X); a = AL.get(key)
    if a is None:
        return (key, round(v, 4), 'not on the allow-list', lo.round(3).tolist(), hi.round(3).tolist())
    blo, bhi = np.array(a['box_lo']), np.array(a['box_hi'])
    if v > min(CAP, a['cap_mm3']) or np.any(lo < blo - 1e-6) or np.any(hi > bhi + 1e-6):
        return (key, round(v, 4), 'outside allowed contact %s (cap %.2f, box %s..%s)' % (a['name'], min(CAP, a['cap_mm3']), blo.tolist(), bhi.tolist()),
                lo.round(3).tolist(), hi.round(3).tolist())
    return ('OK', key, round(v, 4), a['name'])
def run(ctl=None):
    bad, ok = [], []
    for key, A, B in pairs():
        d = ctl[1] if ctl and ctl[0] == key else None
        r = judge(key, A, B, d)
        if r is None:
            continue
        (ok if r[0] == 'OK' else bad).append(r)
    if ctl and ctl[0] == 'EXTRA':
        r = judge(*ctl[1])
        if r is not None:
            (ok if r[0] == 'OK' else bad).append(r)
    return bad, ok
bad, ok = run()
for o in ok:
    print('ALLOWED %s %.4f mm3 = %s' % (o[1], o[2], o[3]))
print('GATE ASM-INTERFERENCE r5 (r4 loader, %d manifolds NoError vol>0; allow-list %s: %d named contacts, cap %.2f mm3 each, box = probe bbox +-0.02) %s: %s' % (
    len(body), Path(sys.argv[2]).name, len(AL), CAP, 'PASS' if not bad else 'FAIL',
    bad if bad else '%d allowed contacts, every other pair <= %.3f mm3' % (len(ok), TOL)))
# controls
ctls = []
k = 'WR hang A lower'; n_ = np.array(AL[k]['normal_b'])   # bogie stop-pad face normal: push the pad 0.05 into the leg (deeper into the beam contact)
ctls.append(('%s: bogie half shifted 0.05 into the stop (along +n of its stop pad face %s, toward the leg stop tail)' % (k, n_.round(2).tolist()), (k, 0.05 * n_)))
k = 'BR hang A lower'; n_ = np.array(AL[k]['normal_b'])
ctls.append(('%s: bogie half shifted 0.05 into the stop (along +n of its stop pad face %s, toward the leg stop tail)' % (k, n_.round(2).tolist()), (k, 0.05 * n_)))
k = 'WR lower^upper'
if k in AL:
    ctls.append(('%s: upper shifted 0.05 down into the lower (-Z)' % k, (k, np.array([0, 0, -0.05]))))
ctls.append(('out-of-list overlap: WR-bogie-A table half moved 0.30 aft into the leg lower (pair WR table A lower)', ('WR table A lower', np.array([-0.30, 0, 0.30]))))
n = get('N-leg', 'fixed', 'white') + get('N-leg', 'fixed', 'alloy')
w = get('N-wheel-R', 'fixed', 'charcoal') + get('N-wheel-R', 'fixed', 'alloy')
ctls.append(('out-of-list overlap: N-wheel-R moved onto the strut centreline (dy -2.62, the r4 control)', ('N-wheel-R ^leg', np.array([0, -2.62, 0]))))
nf = 0
for lab, c in ctls:
    if c[0] == 'N-wheel-R ^leg':
        r = judge('N-wheel-R ^leg', w, n.translate([0, 2.62, 0]))   # same relative move as the r4 control
        b2 = [r] if r and r[0] != 'OK' else []
    else:
        b2, _ = run(c)
    hit = [b for b in b2 if b[0] == c[0]]
    okc = bool(hit)
    nf += okc
    print('CONTROL ASM-INTERFERENCE r5 %s: %s %s' % (lab, 'NEGATIVE CONTROL OK (gate fails)' if okc else 'CONTROL BROKEN (gate passes)', hit[:1] if hit else ''))
sys.exit(0 if not bad else 1)
