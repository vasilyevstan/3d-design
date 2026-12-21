"""R41 C-D "nose": lamp-top / wing re-fair (D1), bumper-corner / fog-zone re-fair (D2), headlamp (D3) and fog (D4)
transfers. Headless Blender, same style as details_cc.py:
  python3 details_cd.py curves OUT.json                               design curves for Blender (no scipy there)
  Blender -b IN.blend -P details_cd.py -- probe OUT.json [ctrl]      K-N kinks per crease (centre references, defects,
                                                                     fail-closed), GC4/GC4a/GB7, crown, GC6 receipt
  Blender -b IN.blend -P details_cd.py -- raymap OUTDIR views         ray maps (CD_HIDE=obj,... hidden; never saved)
Controls (probe ctrl): gc6nc (cage vertex nearest (-50, -27, 22) moved 0.01), bump (1 mm outward bump at the cage
vertex nearest (-67.7, -23, 22.8)), sedan_hide (Sedan collection hidden from render).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
DSG = os.path.join(HERE, '..', 'agents', 'ref', 'design.json')
_CACHE = os.environ.get('CD_CURVES', os.path.join(HERE, '..', 'agents', 'ref', 'cd_curves_eval.json'))

MN = (-58.0, 9.0, 28.5, 6.0, 26.0)                 # x <= x1, |y| lo..hi, z lo..hi (C-D §2 mask)
MN_FADE = (-61.0, -58.0)
CENTRE = (-75.0, -65.0, 8.0)                       # K-N references: x -75..-65, |y| <= 8
WING = (-55.0, -40.0, 20.0, 28.0, 16.0, 26.0)      # off-crease reference zone
CREASES = ('bonnet_front', 'nose_plan_hi', 'fb_plan_hi', 'bumper_front_strip', 'bumper_seam_front')
DEFECTS = {'lamp_top_47': ((-67.7, -23.0, 22.8), 47.0), 'wing_23': ((-63.0, -24.1, 24.7), 23.0)}   # Addendum 2: corner_92_R struck
FOG_NOREG = ((-72.0, -20.0, 10.2), 8.89)          # Addendum 2: fog-recess fold, Booleans off, no-regression <= BASE + 3
STRIP_SIDE = (-58.0, -50.0)                        # Addendum 2: strip-edge reference on the side wrap
CREASE_SAFE_X = ('38-53', '35-50', '34-49', '10-11')   # one end outside the vertex safe set, crease edit verified outer-skin safe
NOREG = []                                         # creases whose limit is the BASE value itself (no +3)
EXCLUDED = ('bumper_seam_front',)                  # Addendum 2: T4 is a designed groove (like bonnet_shut)
CD_WRITE = ('bumper_front_skin', 'spoiler_front', 'strip_front', 'headlamp', 'lamp_frame_in', 'lamp_frame_low',
            'lamp_frame_top', 'indicator', 'ind_frame_low', 'ind_frame_top', 'foglamp', 'cut_fog')
NOSE_BOX = (-76.0, -55.0, 29.0, 5.0, 26.5)         # x0, x1, |y| max, z0, z1 (GC4 / GB7 at the nose)
CURVE_NAMES = CREASES + ('nose_plan_lo', 'fb_plan_lo', 'shoulder', 'bonnet_shut', 'foglamp', 'fog_unit', 'headlamp', 'indicator_split')


MN_FLOOR = (-67.0, -62.5, 5.75)                   # Addendum 4a: MN-lower floor z >= 5.75 at x -67..-62.5


def in_mn(P, pad=0.0):
    x1, y0, y1, z0, z1 = MN; ay = np.abs(P[:, 1])
    zl = np.where((P[:, 0] >= MN_FLOOR[0]) & (P[:, 0] <= MN_FLOOR[1]), MN_FLOOR[2], z0)
    return (P[:, 0] <= x1 + pad) & (ay >= y0 - pad) & (ay <= y1 + pad) & (P[:, 2] >= zl - pad) & (P[:, 2] <= z1 + pad)


def in_gc6(P, pad=0.0):
    """GC6 mask (Addendum 4): MN with the D2 floor, no 3 mm pad; evaluated positions compared as a set."""
    return in_mn(P)


def curve(name, m=400):
    """Evaluated design curve, both sides (the L half and its mirror); inside Blender from the cache."""
    try:
        import design as dz
        D = dz.jload(DSG); dz.CURVES.clear(); dz.CURVES.update(D['curves']); P = dz.evaluate(D['curves'][name], m)
    except ImportError:
        P = np.array(json.load(open(_CACHE))[name][str(m)])
    return np.r_[P, P * [1, -1, 1]]


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'curves':
    json.dump({n: {str(m): curve(n, m)[:m].tolist() for m in (400, 1200)} for n in CURVE_NAMES}, open(sys.argv[2], 'w'))
    print('CURVES ->', sys.argv[2]); sys.exit(0)

import details_cc as CC  # noqa: E402
import details_p1 as P1  # noqa: E402
_KD = CC._KD


def skin(level='render'):
    """Body outer skin as seen: booleans on, solidify off (no inner wall)."""
    return CC.body_eval(level, booleans=True)


def _resample(P, step=0.2):
    out = []
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step)); out += [a + (b - a) * t for t in np.arange(n) / n]
    return np.array(out + [P[-1]])


KN_OBJS = ('body', 'bumper_front_skin', 'spoiler_front')      # the nose surfaces the K-N finder reads (per object normals)


def nose_surfaces(bpy, booleans=True):
    """(name, V, T) per K-N object at render level; body as its outer skin (solidify off, booleans per flag)."""
    out = []; saved = P1._set_levels('render')
    for n in KN_OBJS:
        o = bpy.data.objects.get(n)
        if o is None: continue
        if n == 'body': V, T = CC.body_eval('render', booleans=booleans)
        else: V, T, _ = P1.eval_mesh(o, disable=('SOLIDIFY',))
        out.append((n, V, T))
    for m, v in saved: m.levels = v
    return out


def crease_points(bpy, surf):
    """Per crease the sampled 3-D line (both sides, 0.2 mm), snapped to the nearest K-N surface (the C-C kink_per_crease
    precedent: crease lines snapped to the evaluated skin). bumper_front_strip: its two seated edges, the strip_front
    vertices at the strip's lowest and highest z per 0.5 mm |y| bin, snapped likewise."""
    from mathutils.bvhtree import BVHTree
    Vs = np.concatenate([V for _, V, _ in surf]); off = np.cumsum([0] + [len(V) for _, V, _ in surf])[:-1]
    Ts = np.concatenate([T + o for (_, _, T), o in zip(surf, off)]); bvh = BVHTree.FromPolygons(Vs.tolist(), Ts.tolist(), all_triangles=True)
    snap = lambda P: np.array([bvh.find_nearest(p.tolist())[0] for p in P])
    C = {n: _resample(curve(n, 1200)[:1200]) for n in CREASES if n != 'bumper_front_strip'}
    C = {n: np.r_[P, P * [1, -1, 1]] for n, P in C.items()}
    st = bpy.data.objects.get('strip_front')
    if st is not None:
        S = P1.eval_world(st)[0]; ay = np.abs(S[:, 1]); E = []
        for b in np.arange(0, 29.0, 0.5):
            k = (ay >= b) & (ay < b + 0.5)
            if k.sum() < 2: continue
            Q = S[k]; E += [Q[np.argmin(Q[:, 2])], Q[np.argmax(Q[:, 2])]]
        C['bumper_front_strip'] = np.array(E)
    raw = {n: P for n, P in C.items()}
    if os.environ.get('CD_KN_SNAP', '1') == '1': C = {n: snap(P) for n, P in C.items()}
    return C, {n: round(float(np.median(np.linalg.norm(C[n] - raw[n], axis=1))), 3) for n in C}


def kinks(surf, r=1.0):
    """Per-vertex kink (largest angle between its normal and any normal of the same object within r mm) over vertices
    in MN (padded 3) or the reference zones. Returns (P, per, obj name per vertex)."""
    Ps, pers, obs = [], [], []
    for name, V, T in surf:
        N = CC.vert_normals(V, T); ay = np.abs(V[:, 1])
        zone = in_mn(V, 3.0) | ((V[:, 0] >= STRIP_SIDE[0]) & (V[:, 0] <= STRIP_SIDE[1]) & (V[:, 2] >= 12) & (V[:, 2] <= 19)) | ((V[:, 0] >= CENTRE[0]) & (V[:, 0] <= CENTRE[1]) & (ay <= CENTRE[2])) | \
            ((V[:, 0] >= WING[0]) & (V[:, 0] <= WING[1]) & (ay >= WING[2]) & (ay <= WING[3]) & (V[:, 2] >= WING[4]) & (V[:, 2] <= WING[5]))
        k = np.where(zone & (V[:, 0] < -35))[0]
        if not len(k): continue
        near = np.where(V[:, 0] < -33)[0]; tr = _KD(V[near])
        pers.append(np.array([np.degrees(np.arccos(np.clip(N[near[tr.ball(V[i], r)]] @ N[i], -1, 1))).max() for i in k]))
        Ps.append(V[k]); obs += [name] * len(k)
    return np.concatenate(Ps), np.concatenate(pers), np.array(obs)


def kn_gate(surf, bpy, ref=None, tube=0.5, shut_d=0.6, excl=None):
    """K-N (C-D §3): label each vertex by the nearest crease within tube mm (else off-crease); vertices within shut_d of
    the bonnet_shut groove (shut_bonnet object, both sides) excluded. References: centre-stretch peak per crease and the
    wing-zone off-crease peak (frozen at K0 -> CD_KN_REF json). Limits ref + 3; fail closed when a ref >= the BASE defect."""
    P, per, ob = kinks(surf); ay = np.abs(P[:, 1])
    sh = bpy.data.objects.get('shut_bonnet')
    if sh is not None:
        S = P1.eval_world(sh)[0]; keep = _KD(S).dist(P) > shut_d; P, per, ob, ay = P[keep], per[keep], ob[keep], ay[keep]
    if excl is not None:        # Addendum 2 Booleans-on guard: only peaks > 0.5 outside every cutter footprint are judged
        from mathutils import Vector
        keep = np.array([all(bv.find_nearest(Vector(p), GUARD_D)[0] is None for bv in excl) for p in P])
        P, per, ob, ay = P[keep], per[keep], ob[keep], ay[keep]
    CP, snapd = crease_points(bpy, surf); D = np.c_[[_KD(CP[n]).dist(P) for n in CREASES]].T
    lab = np.where(D.min(1) <= tube, D.argmin(1), -1); names = list(CREASES)
    cen = (P[:, 0] >= CENTRE[0]) & (P[:, 0] <= CENTRE[1]) & (ay <= CENTRE[2])
    wing = (P[:, 0] >= WING[0]) & (P[:, 0] <= WING[1]) & (ay >= WING[2]) & (ay <= WING[3]) & (P[:, 2] >= WING[4]) & (P[:, 2] <= WING[5])
    mn = in_mn(P)
    def peak(m):
        if not m.any(): return None
        w = int(np.argmax(np.where(m, per, -1))); return dict(max=round(float(per[w]), 2), at=np.round(P[w], 2).tolist(), n=int(m.sum()), obj=str(ob[w]))
    out = dict(ref={}, mn={}, ref_frozen=ref is not None, snap_median=snapd)
    meas = {n: peak(cen & (lab == j)) for j, n in enumerate(names)}; meas['off'] = peak(wing & (lab == -1))
    js = names.index('bumper_front_strip'); side = (P[:, 0] >= STRIP_SIDE[0]) & (P[:, 0] <= STRIP_SIDE[1]) & (lab == js)
    meas['bumper_front_strip'] = peak(side); out['strip_ref_zone'] = 'x -58..-50 (side wrap)'
    for n in EXCLUDED: meas[n] = None
    out['ref_measured'] = meas
    R = ref if ref is not None else {n: (v['max'] if v else None) for n, v in meas.items()}
    out['ref'] = R
    ok = True
    for j, n in enumerate(names + ['off']):
        m = mn & (lab == (j if n != 'off' else -1)); p = peak(m); lim = None if R.get(n) is None else round(R[n] + (0.0 if n in NOREG else 3.0), 2)
        row = dict(peak=p, limit=lim)
        if n in EXCLUDED: row['state'] = 'excluded (designed groove, Addendum 2)'
        elif p is not None and lim is None: row['state'] = 'INVALID (no reference)'; ok = False
        elif p is not None: row['PASS'] = bool(p['max'] <= lim); ok = ok and row['PASS']
        if m.any():                                    # D1-j (Addendum 3): peak per 1 mm |y| bin (J2) and per 1 mm x bin (J3)
            row['by_y'] = {f'{b:.0f}': round(float(per[m & (ay >= b) & (ay < b + 1)].max()), 2) for b in np.arange(9, 28, 1.0) if (m & (ay >= b) & (ay < b + 1)).any()}
            row['by_x'] = {f'{b:.0f}': round(float(per[m & (P[:, 0] >= b) & (P[:, 0] < b + 1)].max()), 2) for b in np.arange(-75, -58, 1.0) if (m & (P[:, 0] >= b) & (P[:, 0] < b + 1)).any()}
        out['mn'][n] = row
    dfx = {}
    for nm, (at, val) in DEFECTS.items():
        d = np.linalg.norm(P - at, axis=1); m = d <= 1.5
        if not m.any(): dfx[nm] = dict(found=False); continue
        w = np.where(m)[0][np.argmax(per[m])]; ln = names[lab[w]] if lab[w] >= 0 else 'off'; r = R.get(ln)
        dfx[nm] = dict(ruled=val, measured=round(float(per[w]), 2), at=np.round(P[w], 2).tolist(), obj=str(ob[w]), crease=ln, ref=r,
                       limit=None if r is None else round(r + 3.0, 2),
                       fails=None if r is None else bool(per[w] > r + 3.0), ref_ge_defect=None if r is None else bool(r >= per[w]))
    d = np.linalg.norm(P - FOG_NOREG[0], axis=1); m = d <= 1.5
    if m.any():
        w = np.where(m)[0][np.argmax(per[m])]
        dfx['fog_noreg'] = dict(measured=round(float(per[w]), 2), at=np.round(P[w], 2).tolist(), limit=round(FOG_NOREG[1] + 3, 2), PASS=bool(per[w] <= FOG_NOREG[1] + 3))
        ok = ok and dfx['fog_noreg']['PASS']
    out['defects'] = dfx
    out['fail_closed'] = dict(INVALID=bool(any(v.get('ref_ge_defect') for v in dfx.values())),
                              missing_ref=[n for n in names + ['off'] if R.get(n) is None and n not in EXCLUDED])
    out['PASS'] = bool(ok and not out['fail_closed']['INVALID'] and not out['fail_closed']['missing_ref'])
    return out


def d1(body):
    """D1 lamp-top / wing re-fair: the solver's cage moves (CD_D1 json: move {vertex: [dx, dy, dz]}, crease {"a-b": c}),
    every moved vertex inside MN-upper (x <= -58, z >= 16.5) and in the outer-skin GC6-safe set."""
    S = json.load(open(os.environ['CD_D1'])); me = body.data; C = np.array([v.co for v in me.vertices])
    ce = me.attributes['crease_edge']; emap = {tuple(sorted(e.vertices)): e.index for e in me.edges}
    for k, c in S.get('crease', {}).items():
        a, b = sorted(map(int, k.split('-'))); e = emap[(a, b)]; print('D1 crease', k, round(ce.data[e].value, 2), '->', c); ce.data[e].value = float(c)
    for v, d in S['move'].items():
        v = int(v); assert C[v, 0] <= -58.0 and C[v, 2] >= 16.5 and in_mn(C[v:v + 1])[0], ('D1 move outside MN-upper', v)
        me.vertices[v].co = (C[v] + np.array(d)).tolist()
    me.update(); print('D1 moved', len(S['move']), 'max', round(float(max(np.linalg.norm(d) for d in S['move'].values())), 3))


def d2_lip(body):
    """D2 seam (T4): the bumper lower-lip cage boundary raised at the outboard stations so the black spoiler shows up to the
    traced seam (CD_D2_LIP json {vertex: [dx, dy, dz]}); every moved vertex inside MN-lower (x <= -58, z 6-17) and MN."""
    S = json.loads(os.environ['CD_D2_LIP']); me = body.data; C = np.array([v.co for v in me.vertices])
    for v, d in S.items():
        v = int(v); assert C[v, 0] <= -58.0 and 6.0 <= C[v, 2] <= 17.0 and in_mn(C[v:v + 1])[0], ('D2 lip move outside MN-lower', v)
        me.vertices[v].co = (C[v] + np.array(d)).tolist()
    me.update(); print('D2 lip moved', S)


def d2_spoiler(sp):
    """D2 seam (T4) and lip end: spoiler_front is a swept 4-vertex section (outer-bottom, outer-top, inner-top,
    inner-bottom per station). Its top edge, the visible paint/black seam where the body no longer covers it, follows
    bumper_seam_front z (CD_D2_SEAM=1), blended from the BASE 8.6 at |y| 9 to the curve's start at |y| 11.62. Its last
    CD_D2_TAPER mm at each end taper (smoothstep) to a CD_D2_ENDH tall, CD_D2_ENDW wide tip, outer face kept, so the
    end cap shrinks instead of standing as a square block. CD_D2_FWD mm (ramped over |y| CD_D2_FWDY) brings
    the outer face forward (and CD_D2_TOPUP raises the top) at the outboard stations, where the body corner overhangs the seam curve. Both ends identical (symmetric). Centre |y| < 9 untouched."""
    me = sp.data; V = np.array([v.co for v in me.vertices]); n = len(V) // 4; St = V.reshape(n, 4, 3)
    assert np.allclose(St[:, 1, 2], St[:, 2, 2]) and (St[:, 1, 2] > St[:, 0, 2]).all(), 'spoiler_front section layout changed'
    c = St.mean(1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; se = np.minimum(s, s[-1] - s)
    C = curve('bumper_seam_front', 1200); ay = np.abs(C[:, 1]); o = np.argsort(ay); ay, cz = ay[o], C[o, 2]
    fwd = float(os.environ.get('CD_D2_FWD', '0')); topup = float(os.environ.get('CD_D2_TOPUP', '0')); fy0, fy1 = (float(v) for v in os.environ.get('CD_D2_FWDY', '18,22').split(','))
    L = float(os.environ.get('CD_D2_TAPER', '6.0')); eh = float(os.environ.get('CD_D2_ENDH', '0.2')); ew = float(os.environ.get('CD_D2_ENDW', '0.3'))
    for i in range(n):
        y = abs(c[i, 1])
        if y < 9.0: continue
        top = St[i, 1, 2]
        if os.environ.get('CD_D2_SEAM', '1') == '1':
            zt = float(np.interp(y, ay, cz)); w = np.clip((y - 9.0) / (ay[0] - 9.0), 0, 1); top = (1 - w) * top + w * zt
        f = np.clip(se[i] / L, 0, 1) if L > 0 else 1.0; f = f * f * (3 - 2 * f)
        bot = St[i, [0, 3], 2].mean(); h = top - bot; h = eh + f * (h - eh)
        for k in (1, 2): St[i, k, 2] = bot + h if k in (1, 2) else St[i, k, 2]
        for k in (0, 3): St[i, k, 2] = St[i, k, 2]
        wv = St[i, 2] - St[i, 1]; wv[2] = 0; W = np.linalg.norm(wv); wt = ew + f * (W - ew)
        for ko, ki in ((1, 2), (0, 3)):
            d = St[i, ki, :2] - St[i, ko, :2]; St[i, ki, :2] = St[i, ko, :2] + d / max(np.linalg.norm(d), 1e-9) * wt
        if fwd > 0 or topup != 0:  # outboard: outer face brought forward toward the body lip so the black shows up to the lip
            g = np.clip((y - fy0) / (fy1 - fy0), 0, 1); g = g * g * (3 - 2 * g)
            d = St[i, 1, :2] - St[i, 2, :2]; d = d / max(np.linalg.norm(d), 1e-9)
            for k in (0, 1): St[i, k, :2] += d * fwd * g
            for k in (1, 2): St[i, k, 2] += topup * g
    sink = float(os.environ.get('CD_D2_SINK', '0'))
    if sink > 0:   # Addendum 4 §4 section rule: over the last CD_D2_SINK mm each section's proud part sinks into the skin
        from mathutils import Vector
        bpy = P1._bl()[0]; mw = np.array(sp.matrix_world); A, t = mw[:3, :3], mw[:3, 3]; Ai = np.linalg.inv(A)
        sk = [P1._bvh(*P1.eval_world(bpy.data.objects[nm])[:2]) for nm in ('body', 'bumper_front_skin')]
        def near(p):
            best = None
            for bv in sk:
                loc, nrm, _, d = bv.find_nearest(Vector(p))
                if loc is None: continue
                sd = d if (Vector(p) - loc).dot(nrm) >= 0 else -d
                if best is None or abs(sd) < abs(best[0]): best = (sd, np.array(nrm))
            return best
        mg = float(os.environ.get('CD_D2_SINKM', '0.05'))
        for i in range(n):
            if se[i] >= sink: continue
            f = se[i] / sink; f = f * f * (3 - 2 * f)
            if os.environ.get('CD_D2_COLLAPSE', '1') == '1':   # the section shrinks onto its inner-top corner (no end face)
                g = 0.15 + 0.85 * f
                St[i] = St[i, 2] + g * (St[i] - St[i, 2])
            if os.environ.get('CD_D2_RIGID', '1') == '1':   # one translation per section: the section keeps its shape (no twist)
                P = St[i] @ A.T + t; sd0 = max(near(q)[0] for q in P)
                if sd0 + mg <= 0: continue
                tgt = f * sd0 - (1 - f) * mg
                for _ in range(8):
                    sds = [near(q) for q in P]; kk = int(np.argmax([a[0] for a in sds])); sd, nr = sds[kk]
                    if abs(sd - tgt) < 0.005: break
                    P = P - (sd - tgt) * nr
                St[i] = (P - t) @ Ai.T
                continue
            for k in range(4):
                p = St[i, k] @ A.T + t; sd0, nr = near(p)
                if sd0 + mg <= 0: continue
                tgt = f * sd0 - (1 - f) * mg
                for _ in range(8):                 # nearest surface changes as the point sinks: iterate to the target
                    sd, nr = near(p)
                    if abs(sd - tgt) < 0.005: break
                    p = p - (sd - tgt) * nr
                St[i, k] = (p - t) @ Ai.T
    for j, v in enumerate(me.vertices): v.co = St.reshape(-1, 3)[j].tolist()
    me.update(); print('D2 spoiler stations', n, 'taper', L, 'end h', eh, 'w', ew, 'sink', sink)


def build(items, out):
    bpy = P1._bl()[0]; body = bpy.data.objects['body']
    if 'd1' in items: d1(body)
    if 'd2l' in items: d2_lip(body)
    if 'd2s' in items: d2_spoiler(bpy.data.objects['spoiler_front'])
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILD', items, '->', out)


def _nearest_cage(body, at):
    C = np.array([v.co for v in body.data.vertices]); return int(np.argmin(np.linalg.norm(C - at, axis=1))), C


GUARD_D = 0.5
D4_OBJS = ('foglamp_p1_lens', 'cut_foglamp_p1', 'cut_foglamp_p1_seat')


def cutter_footprints(bpy):
    """BVHs of every Boolean cutter on body (enabled), as designed (frozen before any control moves one)."""
    out = []
    for m in bpy.data.objects['body'].modifiers:
        if m.type == 'BOOLEAN' and m.show_render and m.object is not None:
            V, T, _ = P1.eval_world(m.object); out.append(P1._bvh(V, T))
    return out


def probe(out, ctrl=None):
    bpy = P1._bl()[0]; body = bpy.data.objects['body']; R = {}
    guard = os.environ.get('CD_GUARD') == '1'
    excl = cutter_footprints(bpy) if guard else None
    if ctrl == 'cut_out':      # guard NC: the fog cutters offset 1.0 outboard (|y| + 1), footprint frozen as designed
        for n in ('cut_foglamp_p1', 'cut_foglamp_p1_seat'):
            me = bpy.data.objects[n].data
            for v in me.vertices: v.co.y += 1.0 if v.co.y >= 0 else -1.0
            me.update()
        R['ctrl'] = 'fog cutters |y| +1.0'
    if ctrl == 'lens_tilt':    # GC4 NC: a copy of the fog lens tilted 5 deg about its own (one-side) centroid
        import mathutils
        o = bpy.data.objects['foglamp_p1_lens']; c = o.copy(); c.data = o.data.copy(); c.name = 'foglamp_p1_lens_tilt'
        for col in o.users_collection: col.objects.link(c)
        V = np.array([v.co for v in c.data.vertices]); cen = V.mean(0)
        Rm = np.array(mathutils.Matrix.Rotation(np.radians(5.0), 3, 'Y'))
        for v, x in zip(c.data.vertices, (V - cen) @ Rm.T + cen): v.co = x.tolist()
        c.data.update(); R['ctrl'] = f'foglamp_p1_lens copy tilted 5 deg about Y at {np.round(cen, 2).tolist()}'
    if ctrl == 'bump_in':      # GC4 NC: the BASE bumper moved 0.3 inward (+x at the nose)
        bpy.data.objects['bumper_front_skin'].location.x += 0.3; R['ctrl'] = 'bumper_front_skin x +0.3'
    if ctrl == 'gc6nc':        # GC6 NC: cage vertex nearest (-50, -27, 22) moved 0.01
        i, C = _nearest_cage(body, (-50.0, -27.0, 22.0)); body.data.vertices[i].co.z += 0.01; body.data.update(); R['ctrl'] = f'cage {i} {np.round(C[i], 2).tolist()} z +0.01'
    if ctrl == 'bump':         # K-N NC: 1 mm outward bump at (-67.7, -23, 22.8)
        i, C = _nearest_cage(body, (-67.7, -23.0, 22.8)); body.data.update()
        n = np.array(body.data.vertices[i].normal); body.data.vertices[i].co = (C[i] + n * 1.0).tolist(); body.data.update(); R['ctrl'] = f'cage {i} {np.round(C[i], 2).tolist()} +1.0 normal'
    if ctrl == 'gc6low':       # Addendum 4.3 NC: the cage vertex nearest (-65, -24, 5.5) outside the padded floor, z +0.01
        C = np.array([v.co for v in body.data.vertices]); cand = np.where(~in_mn(C))[0]
        i = int(cand[np.argmin(np.linalg.norm(C[cand] - (-65.0, -24.0, 5.5), axis=1))]); body.data.vertices[i].co.z += 0.01
        body.data.update(); R['ctrl'] = f'cage {i} {np.round(C[i], 3).tolist()} z +0.01'
    if ctrl == 'gc6x57':       # Addendum 4.2 NC: the cage vertex nearest x -57 (side, z 20) moved 0.01
        C = np.array([v.co for v in body.data.vertices]); i = int(np.argmin(np.linalg.norm(C - (-57.0, -24.0, 20.0), axis=1)))
        body.data.vertices[i].co.z += 0.01; body.data.update(); R['ctrl'] = f'cage {i} {np.round(C[i], 3).tolist()} z +0.01'
    if ctrl == 'sedan_hide':
        bpy.data.collections['Sedan'].hide_render = True; R['ctrl'] = 'Sedan collection hide_render True'
    ref = json.load(open(os.environ['CD_KN_REF']))['ref'] if os.environ.get('CD_KN_REF') else None
    if os.environ.get('CD_KN_REF'): NOREG[:] = json.load(open(os.environ['CD_KN_REF'])).get('noreg', [])
    kb = os.environ.get('CD_KN_BOOL', '0') == '1'       # Addendum 2: K-N basis is the skin with Booleans off
    if guard: kb = True
    R['kn'] = kn_gate(nose_surfaces(bpy, kb), bpy, ref, excl=excl); R['kn']['booleans'] = kb; R['kn']['guard'] = guard; print('KN', json.dumps(R['kn'])[:3000])
    if os.environ.get('CD_KN_NOBOOL') == '1':
        R['kn_nobool'] = kn_gate(nose_surfaces(bpy, False), bpy, None); print('KN nobool', json.dumps(R['kn_nobool'])[:2000])
    V, T = skin('render')
    R['crown'] = CC.crown(*CC.body_eval('render', disable=('BOOLEAN',))); print('CROWN', R['crown'])
    Vc = np.array([v.co for v in body.data.vertices]); R['cage_out_mn'] = int((~in_mn(Vc, 3.0)).sum())
    R['gc4a'] = {lv: int((~in_mn(CC.body_eval(lv, booleans=True)[0], 3.0)).sum()) for lv in ('viewport', 'render')}; print('GC4a', R['gc4a'])
    if os.environ.get('CD_COUNTS', '1') == '1':
        new = tuple(n for n in ('bumper_front_skin', 'spoiler_front', 'strip_front', 'headlamp', 'indicator', 'foglamp', 'lamp_frame_low', 'lamp_frame_top', 'ind_frame_low', 'ind_frame_top') + D4_OBJS[:1] + ('foglamp_p1_lens_tilt',)
                    if n in bpy.data.objects and P1.eff_visible(bpy.data.objects[n]))
        R['gc4'] = P1.gc4_counts(new=new, box=NOSE_BOX)
        R['gb7'] = {lv: {k: v for k, v in R['gc4'][lv]['pairs'].items() if k.split('x')[0] == k.split('x')[1]} for lv in R['gc4']}   # per-part self-pairs
    if os.environ.get('CD_FAST') != '1':
        CC.in_k1 = in_gc6; CC.CC_WRITE = CD_WRITE; R['hash'] = CC.gc6_receipt()
    R['cage'] = Vc.tolist(); R['body_eval_nv'] = int(len(V))
    R['body_mods'] = [(m.name, m.type, m.show_viewport, m.show_render) for m in body.modifiers]
    R['body_mats'] = [m.name if m else None for m in body.data.materials]
    json.dump(R, open(out, 'w')); print('PROBE ->', out)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'probe': probe(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'build': build(a[1].split(','), a[2])
    elif a[0] == 'raymap':
        bpy = P1._bl()[0]
        for n in filter(None, os.environ.get('CD_HIDE', '').split(',')):
            if n in bpy.data.objects: bpy.data.objects[n].hide_render = True; print('HIDE', n)
        P1.ca_raymap(a[1], a[2].split(','))
