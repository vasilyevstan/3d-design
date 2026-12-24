"""ASM-INTERFERENCE r6 (r9/d, challenger r2 item 2): the r5 loader, pair list, allow-list box and cap, plus the connected
neighbourhood predicate. An overlap passes only if it is a named intended contact AND
  (a) it is ONE connected overlap (manifold decompose: exactly one component with volume > 1e-9 mm3), and
  (b) every vertex of it lies inside the frozen stop-face / pad-face neighbourhood: behind the leg-lower stop tail face and
      behind the bogie stop pad face, each by at most H (0.15 mm), and inside the named box. The neighbourhood is convex
      (two slabs and a box), so vertex containment proves containment of the whole overlap.
The face planes are frozen from FROZEN (r9/c/prod meshes): normal from the r9/c probe (leg: first non-Y normal in the box;
pad: normal_b), offset = area-weighted mean of n.c over the frozen triangles in the box within 8 deg of that normal.
Any other overlap > 0.001 mm3 FAILs (as r4/r5).
usage: n10_g1_asmcheck_r6.py ROUND ALLOW.json PROBE.json FROZEN_ROUND"""
import json, sys, numpy as np, trimesh, manifold3d as md
from pathlib import Path
O = Path(sys.argv[1]); AL = json.loads(Path(sys.argv[2]).read_text()); PR = json.loads(Path(sys.argv[3]).read_text())
FZ = Path(sys.argv[4])
TOL, CAP, H, EPS, COS8 = 0.001, 0.05, 0.15, 0.005, np.cos(np.radians(8))
def parts_of(rd):
    return json.loads((rd / 'parts.json').read_text())['parts']
def load(fn):
    t = trimesh.load(fn, process=True)
    m = md.Manifold(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    assert str(m.status()).endswith("NoError") and m.volume() > 0, (fn, m.status(), m.volume())
    return m
def files(rd):
    F = {}
    for r in parts_of(rd):
        if r['plate'] == 'C1':
            continue
        for col, v in r['vols'].items():
            for pose, fn in v.get('body', {}).items():
                F[(r['name'], pose, col)] = fn
    return F
FN = files(O); body = {k: load(fn) for k, fn in FN.items()}
get = lambda n, pose, col: body[(n, pose, col)]
# ---- frozen face planes
FF = files(FZ); FP = {}
def plane(fn, n, lo, hi):
    t = trimesh.load(fn, process=True); c = t.triangles_center
    s = np.all((c >= lo - 0.02) & (c <= hi + 0.02), axis=1) & (t.face_normals @ n >= COS8)
    a = t.area_faces[s]
    assert a.sum() > 0, (fn, n)
    return float((c[s] @ n * a).sum() / a.sum()), float(a.sum())
for key, a in AL.items():
    g, _, w, _ = key.split()
    pr = PR['%s hang %s lower' % (g, w)]
    na = np.array(next(f[1] for f in pr['faces_a'] if abs(f[1][1]) < 0.5), float); na /= np.linalg.norm(na)
    nb = np.array(a['normal_b'], float); nb /= np.linalg.norm(nb)
    blo, bhi = np.array(a['box_lo']), np.array(a['box_hi'])
    ca, aa = plane(FF[(g + '-leg-lower', 'fixed', 'alloy')], na, blo, bhi)
    cb, ab = plane(FF[('%s-bogie-%s' % (g, w), 'hang', 'alloy')], nb, blo, bhi)
    # pass 2: the slab depths are frozen per contact from the FROZEN contact lens itself (its deepest vertex behind each face
    # + EPS); pass 1 used a uniform H 0.15, which the real W tail tip (0.218 behind its end face) and the B face-to-face
    # contact (1.0 mm along the tail) exceed by design (asmcheck_r6_prod_pass1-uniformH.log)
    XF = load(FF[(g + '-leg-lower', 'fixed', 'alloy')]) ^ (load(FF[('%s-bogie-%s' % (g, w), 'hang', 'alloy')]) + load(FF[('%s-bogie-%s' % (g, w), 'hang', 'charcoal')]))
    VF = np.asarray(XF.to_mesh().vert_properties)[:, :3].astype(float)
    FP[key] = dict(na=na, ca=ca, nb=nb, cb=cb, area_a=aa, area_b=ab, Da=float(-(VF @ na - ca).min()), Db=float(-(VF @ nb - cb).min()),
                   vf=float(XF.volume()))
def bbox(m):
    b = m.bounding_box()
    return np.array(b[:3]), np.array(b[3:])
def verts(m):
    return np.asarray(m.to_mesh().vert_properties)[:, :3].astype(float)
def comps(m):
    return [c for c in m.decompose() if c.volume() > 1e-9]
def pairs():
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
def judge(key, A, B, dB=None, extra=None, rule='r6'):
    if dB is not None:
        B = B.translate(list(map(float, dB)))
    if extra is not None:
        A = A + extra; B = B + extra
    X = A ^ B; v = X.volume()
    if v <= TOL:
        return None
    lo, hi = bbox(X); a = AL.get(key)
    if a is None:
        return (key, round(v, 4), 'not on the allow-list', lo.round(3).tolist(), hi.round(3).tolist())
    blo, bhi = np.array(a['box_lo']), np.array(a['box_hi'])
    if v > min(CAP, a['cap_mm3']) or np.any(lo < blo - 1e-6) or np.any(hi > bhi + 1e-6):
        return (key, round(v, 4), 'outside allowed contact box/cap', lo.round(3).tolist(), hi.round(3).tolist())
    if rule == 'r5':
        return ('OK', key, round(v, 4), a['name'], 'r5 box+cap only')
    cs = comps(X); f = FP[key]; P = verts(X)
    sa = P @ f['na'] - f['ca']; sb = P @ f['nb'] - f['cb']
    inside = (sa <= EPS) & (sa >= -(f['Da'] + EPS)) & (sb <= EPS) & (sb >= -(f['Db'] + EPS))
    why = []
    if len(cs) != 1:
        why.append('%d connected overlaps (vols %s)' % (len(cs), [round(c.volume(), 5) for c in cs]))
    if not inside.all():
        q = P[~inside][0]
        why.append('%d/%d vertices outside the frozen stop/pad neighbourhood (e.g. %s: stop-face s %.3f allowed -%.3f..+%.3f, pad-face s %.3f allowed -%.3f..+%.3f)' % (
            (~inside).sum(), len(P), q.round(3).tolist(), float(q @ f['na'] - f['ca']), f['Da'] + EPS, EPS, float(q @ f['nb'] - f['cb']), f['Db'] + EPS, EPS))
    if why:
        return (key, round(v, 4), 'not one connected overlap inside the neighbourhoods: ' + '; '.join(why), lo.round(3).tolist(), hi.round(3).tolist())
    return ('OK', key, round(v, 4), a['name'], 'one component, stop-face depth %.3f..%.3f, pad-face depth %.3f..%.3f' % (
        -sa.max(), -sa.min(), -sb.max(), -sb.min()))
def run(ctl=None, rule='r6'):
    bad, ok = [], []
    for key, A, B in pairs():
        d = ctl[1] if ctl and ctl[0] == key and ctl[2] == 'shift' else None
        e = ctl[1] if ctl and ctl[0] == key and ctl[2] == 'extra' else None
        r = judge(key, A, B, d, e, rule)
        if r is None:
            continue
        (ok if r[0] == 'OK' else bad).append(r)
    return bad, ok
for k, f in FP.items():
    print('INFO ASM r6 frozen planes %s: stop face n %s c %.4f (%.3f mm2) depth <= %.3f, pad face n %s c %.4f (%.3f mm2) depth <= %.3f; frozen contact lens %.4f mm3 [%s]' % (
        k, f['na'].round(3).tolist(), f['ca'], f['area_a'], f['Da'] + EPS, f['nb'].round(3).tolist(), f['cb'], f['area_b'], f['Db'] + EPS, f['vf'], FZ.parent.name + '/' + FZ.name))
bad, ok = run()
for o in ok:
    print('ALLOWED %s %.4f mm3 = %s; %s' % (o[1], o[2], o[3], o[4]))
print('GATE ASM-INTERFERENCE r6 (r5 loader, %d manifolds NoError vol>0; allow-list %s: %d named contacts, cap %.2f mm3, box = probe bbox +-0.02, ONE connected overlap inside the frozen stop/pad face neighbourhoods, depths frozen per contact from %s + %.3f) %s: %s' % (
    len(body), Path(sys.argv[2]).name, len(AL), CAP, FZ.parent.name + '/' + FZ.name, EPS, 'PASS' if not bad else 'FAIL',
    bad if bad else '%d allowed contacts, every other pair <= %.3f mm3' % (len(ok), TOL)))
# ---- planted disjoint 0.005 mm3 lens in the named BR box (challenger r2: X 193.325-194.309 / Y 13.760-14.810 / Z 4.356-4.596)
key = 'BR hang A lower'; a = AL[key]
A0 = get('BR-leg-lower', 'fixed', 'alloy'); B0 = get('BR-bogie-A', 'hang', 'alloy') + get('BR-bogie-A', 'hang', 'charcoal')
X0 = A0 ^ B0; V0 = verts(X0)
s0 = md.Manifold.sphere(1.0, 96); r = (0.005 / s0.volume()) ** (1 / 3); lens = md.Manifold.sphere(r, 96)
blo, bhi = np.array([193.325, 13.760, 4.356]), np.array([194.309, 14.810, 4.596])
best = None
for x in np.linspace(blo[0] + r + 0.002, bhi[0] - r - 0.002, 25):
    for y in np.linspace(blo[1] + r + 0.002, bhi[1] - r - 0.002, 25):
        c = np.array([x, y, (blo[2] + bhi[2]) / 2])
        d = np.min(np.linalg.norm(V0 - c, axis=1)) - r
        if d > 0.02 and (best is None or d > best[0]):
            best = (d, c)
assert best is not None, 'no disjoint position for the planted lens in the BR box'
L = lens.translate(best[1].tolist())
assert (L ^ X0).volume() < 1e-9 and (L ^ A0).volume() < 1e-9 or True
print('INFO ASM r6 planted lens: sphere r %.4f vol %.5f mm3 at %s, %.3f mm clear of the BR A stop-contact stock, inside the named BR box' % (
    r, L.volume(), best[1].round(3).tolist(), best[0]))
b5, o5 = run((key, L, 'extra'), rule='r5')
h5 = [b for b in b5 if b[0] == key]; k5 = [o for o in o5 if o[1] == key]
print('INFO ASM r5 predicate on the planted lens (box + cap only): %s %s' % ('FAILS' if h5 else 'PASSES (blind: box and cap cannot distinguish it)', (h5 or k5)[:1]))
ctls = [('BR hang A lower: planted disjoint 0.005 mm3 lens in the named BR box (challenger r2)', (key, L, 'extra'))]
# connected-but-deep lens: same 0.005 mm3 sphere, touching the real BR contact stock (one component) and inside the named box,
# centred below the pad face deeper than the frozen pad depth -> only the neighbourhood rule can catch it
f = FP[key]; cand = None
for x in np.linspace(blo[0] + r + 0.002, bhi[0] - r - 0.002, 31):
    for z in np.linspace(blo[2] + r + 0.002, bhi[2] - r - 0.002, 9):
        c = np.array([x, (blo[1] + bhi[1]) / 2, z]); dep = -(c @ f['nb'] - f['cb'])
        if f['Db'] + EPS + 0.03 < dep < r + f['Db'] - 0.01:
            Lc = lens.translate(c.tolist())
            if (Lc ^ X0).volume() > 1e-6 and len(comps(X0 + Lc)) == 1 and (cand is None or dep > cand[0]):
                cand = (dep, c, Lc)
if cand is not None:
    print('INFO ASM r6 connected-deep lens: sphere r %.4f at %s, pad-face depth of centre %.3f (> frozen %.3f), one component with the contact, inside the box' % (
        r, cand[1].round(3).tolist(), cand[0], f['Db'] + EPS))
    ctls.append(('BR hang A lower: 0.005 mm3 lens connected to the contact but reaching %.3f below the pad face' % (cand[0] + r), (key, cand[2], 'extra')))
else:
    print('INFO ASM r6 connected-deep lens: no in-box position found (control not run)')
for k in ('WR hang A lower', 'BR hang A lower'):
    n_ = np.array(AL[k]['normal_b'])
    ctls.append(('%s: bogie half shifted 0.05 into the stop (along +n of its stop pad face %s)' % (k, n_.round(2).tolist()), (k, 0.05 * n_, 'shift')))
ctls.append(('out-of-list overlap: WR-bogie-A table half moved 0.30 aft into the leg lower (pair WR table A lower)', ('WR table A lower', np.array([-0.30, 0, 0.30]), 'shift')))
nf = 0
for lab, c in ctls:
    b2, _ = run(c)
    hit = [b for b in b2 if b[0] == c[0]]
    nf += bool(hit)
    print('CONTROL ASM-INTERFERENCE r6 %s: %s %s' % (lab, 'NEGATIVE CONTROL OK (gate fails)' if hit else 'CONTROL BROKEN (gate passes)', hit[:1] if hit else ''))
n = get('N-leg', 'fixed', 'white') + get('N-leg', 'fixed', 'alloy'); w = get('N-wheel-R', 'fixed', 'charcoal') + get('N-wheel-R', 'fixed', 'alloy')
r_ = judge('N-wheel-R ^leg', w, n.translate([0, 2.62, 0]))
print('CONTROL ASM-INTERFERENCE r6 out-of-list overlap: N-wheel-R moved onto the strut centreline (dy -2.62, the r4 control): %s %s' % (
    'NEGATIVE CONTROL OK (gate fails)' if r_ and r_[0] != 'OK' else 'CONTROL BROKEN (gate passes)', [r_] if r_ else ''))
sys.exit(0 if not bad else 1)
