"""R65 R2 exhaust placement: rigid move of the `exhaust` object so its tip shows below/behind the rear
bumper's left corner as in the photos (P2, P5 owner car; P6 grey car, shape only). Chain: ... bumperform -> exhaustplace -> paint2.

  bl.sh -b IN.blend -P exhaustplace.py -- build OUT.blend [cand|r2x|none]      (cand = owner = delta_mm)
  bl.sh -b BLEND    -P exhaustplace.py -- probe OUT.npz
  bl.sh -b          -P exhaustplace.py -- gates CAND.npz REF.npz [CTL.npz ...]     (REF = the blend before the move)

R2B ruling: the tip sits at the owner-photo (P2+P5+P7) triangulation, delta_mm; the R2X position (212322e) is delta_r2x_mm.
Gates (agents/ref/exhaustplace.json), R2B (c): rim (visible share of the tip rim inside the frame, i.e. at whole-car size,
>= rim_rel_min x the photo's share in rim_cams P2/P5; P6 reported), side (tip end vs the P7 side photo <= side_tol_mm);
length (visible pipe behind the rim vs the photo's) and plan (tip centre vs the P2+P6 triangulation) reported only, clear (no other mesh within clear_min_mm of the exhaust), rigid (every
exhaust vertex moved by delta_mm), others (no other object changed vs REF). Visibility = ray casts from each camera
to the rim/pipe ring points against every other render-visible mesh.
"""
import bpy, sys, json, hashlib, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__)); REF = os.path.join(HERE, '..', 'agents', 'ref')
CFG = json.load(open(os.path.join(REF, 'exhaustplace.json'))); G = CFG['gates']; OB = CFG['object']
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def cameras():
    sc = bpy.context.scene; C = {}
    for n, f in {**CFG['cameras'], **CFG['side_camera']}.items():
        j = json.load(open(os.path.join(REF, 'cameras', f + '.json')))
        cd = bpy.data.cameras.new('xp_' + n); ob = bpy.data.objects.new('xp_' + n, cd); sc.collection.objects.link(ob)
        cd.type = 'PERSP'; cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36; cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
        cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0
        ob.location = j['location']; ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = j['rotation_quat_wxyz']
        C[n] = (ob, j['width'], j['height'], np.array(j['location'], float))
    bpy.context.view_layer.update(); return C


def px(C, n, p):
    sc = bpy.context.scene; ob, W, H, _ = C[n]; sc.render.resolution_x, sc.render.resolution_y = W, H
    c = world_to_camera_view(sc, ob, Vector(p)); return np.array([c.x * W, (1 - c.y) * H])


def triangulate(C):
    obs = {n: np.array(CFG['photo_tip_px'][n], float) for n in CFG['triangulate_from']}
    res = lambda T: np.concatenate([px(C, n, T) - o for n, o in obs.items()]); T = np.array([71.3, -16.0, 9.9])
    for _ in range(20):
        r = res(T); J = np.zeros((len(r), 3))
        for k in range(3):
            d = np.zeros(3); d[k] = 1e-3; J[:, k] = (res(T + d) - r) / 1e-3
        T = T - np.linalg.lstsq(J, r, rcond=None)[0]
    return T


def wverts(o, evaluated=True):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg) if evaluated else o
    me = oe.to_mesh() if evaluated else o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    P = [tuple(p.vertices) for p in me.polygons]
    if evaluated: oe.to_mesh_clear()
    M = np.array(o.matrix_world); return V @ M[:3, :3].T + M[:3, 3], P


def obj_hash(o):
    h = hashlib.sha1(np.array(o.matrix_world, np.float64).tobytes())
    if o.type == 'MESH':
        V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); h.update(np.round(V, 6).tobytes())
        h.update(repr([m.name if m else None for m in o.data.materials]).encode())
    return h.hexdigest()


def cmd_build(inp, out, variant):
    o = bpy.data.objects[OB]
    if o.data.users > 1: o.data = o.data.copy()
    D = np.array({'cand': CFG['delta_mm'], 'owner': CFG['delta_mm'], 'r2x': CFG['delta_r2x_mm']}.get(variant, [0, 0, 0]), float)
    Minv = np.linalg.inv(np.array(o.matrix_world))[:3, :3]; d = Minv @ D      # world delta -> local
    me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) + d
    me.vertices.foreach_set('co', V.ravel()); me.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True); print('built', out, variant, 'delta', D)


def cmd_probe(out):
    C = cameras(); ex = bpy.data.objects[OB]; EV, _ = wverts(ex)
    xt = EV[:, 0].max(); tip = EV[EV[:, 0] > xt - 0.3]
    tipc = np.array([xt, 0.5 * (EV[:, 1].min() + EV[:, 1].max()), 0.5 * (tip[:, 2].min() + tip[:, 2].max())]); r = 0.5 * (EV[:, 1].max() - EV[:, 1].min())
    occV, occP, off = [], [], 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name == OB or o.hide_render or not o.visible_get(): continue
        V, P = wverts(o)
        if not len(V): continue
        occV.append(V); occP += [tuple(i + off for i in p) for p in P]; off += len(V)
    occ = BVHTree.FromPolygons([tuple(v) for v in np.concatenate(occV)], occP)
    ang = np.linspace(0, 2 * np.pi, G['ray_ring_n'], endpoint=False); nr = np.c_[np.zeros(len(ang)), np.cos(ang), np.sin(ang)]
    ring = lambda s: np.c_[np.full(len(ang), tipc[0] - s), tipc[1] + r * np.cos(ang), tipc[2] + r * np.sin(ang)]

    def vis(cam, p):
        d = p - cam; L = np.linalg.norm(d); return occ.ray_cast(Vector(cam), Vector(d / L), L - 0.02)[0] is None
    T = triangulate(C); M = {}
    def inframe(n, p):
        q = px(C, n, p); return 0 <= q[0] < C[n][1] and 0 <= q[1] < C[n][2]
    for n in CFG['side_camera']:
        o = np.array(CFG['side_photo_tip_px'][n], float); ppm = np.linalg.norm(px(C, n, tipc + [0, 0, 1]) - px(C, n, tipc))
        M[n + '_tip_px'] = px(C, n, tipc).tolist(); M[n + '_side_err_mm'] = float(np.linalg.norm(px(C, n, tipc) - o) / ppm)
        M[n + '_side_dx_dz_mm'] = ((px(C, n, tipc) - o) / ppm * [1, -1]).tolist()
    for n in CFG['cameras']:
        cam = C[n][3]; M[n + '_rim'] = float(np.mean([vis(cam, p) and inframe(n, p) for p in ring(0.0)])); L = 0.0
        for s in np.arange(0, G['length_max_mm'] + 1e-6, G['length_step_mm']):
            q = ring(s); f = ((cam - q) * nr).sum(1) > 0
            if any(vis(cam, p) for p in q[f]): L = float(s)
            else: break
        M[n + '_len'] = L
        a = px(C, n, T - [1, 0, 0]) - px(C, n, T); o = np.array(CFG['photo_tip_px'][n], float); e = np.array(CFG['photo_visible_end_px'][n], float)
        M[n + '_photo_len'] = float((e - o) @ a / (a @ a))
        ppm = np.linalg.norm(px(C, n, tipc + [0, 1, 0]) - px(C, n, tipc)); M[n + '_img_err_mm'] = float(np.linalg.norm(px(C, n, tipc) - o) / ppm)
        M[n + '_tip_px'] = px(C, n, tipc).tolist()
    clear = min(occ.find_nearest(Vector(p))[3] for p in EV)
    hashes = {o.name: obj_hash(o) for o in bpy.data.objects if not o.name.startswith('xp_')}
    raw, _ = wverts(ex, evaluated=False)
    np.savez(out, tipc=tipc, T=T, clear=clear, raw=raw, M=json.dumps(M), hashes=json.dumps(hashes), blend=bpy.data.filepath)
    print('probe', out, 'tip', tipc.round(3), 'photo T', T.round(3), 'clear %.3f' % clear, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in M.items()}))


def evaluate(c, ref):
    M = json.loads(str(c['M'])); out = []; T = c['T']; tipc = c['tipc']
    rim = {n: M[n + '_rim'] for n in CFG['cameras']}
    ph = CFG['photo_rim_share']
    rc = G['rim_cams']
    out.append(('rim', all(rim[n] >= G['rim_rel_min'] * ph[n] for n in rc), 'R2B (c) rim share visible in frame, model/photo ' + ' '.join(f'{n} {v:.2f}/{ph[n]:.2f}' for n, v in rim.items()) + f' (>= {G["rim_rel_min"]} x photo in {"/".join(rc)}; others reported)'))
    ln = {n: (M[n + '_len'], M[n + '_photo_len']) for n in CFG['cameras']}
    out.append(('length', True, 'info (R2B ruling: gate c = side + rim): visible pipe mm ' + ' '.join(f'{n} {a:.1f}/{b:.1f} ({100 * (a - b) / b:+.0f}%)' for n, (a, b) in ln.items())))
    dp = tipc[:2] - T[:2]
    out.append(('plan', True, f'info (R2B ruling: the owner-photo position, P6 = grey car, tiebreak only): tip centre ({tipc[0]:.2f}, {tipc[1]:.2f}) vs P2+P6 photo ({T[0]:.2f}, {T[1]:.2f}): dx {dp[0]:+.2f} dy {dp[1]:+.2f} (tol {G["plan_tol_mm"]}); height z {tipc[2]:.2f} vs photo {T[2]:.2f} = {tipc[2] - T[2]:+.2f} reported, image error mm ' + ' '.join(f'{n} {M[n + "_img_err_mm"]:.2f}' for n in CFG['cameras'])))
    for n in CFG['side_camera']:
        out.append(('side', M[n + '_side_err_mm'] <= G['side_tol_mm'], f'{n} side photo: tip end off by {M[n + "_side_err_mm"]:.2f} mm (image dx {M[n + "_side_dx_dz_mm"][0]:+.2f} aft+, dz {M[n + "_side_dx_dz_mm"][1]:+.2f}; tol {G["side_tol_mm"]})'))
    out.append(('clear', float(c['clear']) >= G['clear_min_mm'], f'nearest other mesh {float(c["clear"]):.3f} mm (min {G["clear_min_mm"]})'))
    if ref is not None:
        d = c['raw'] - ref['raw'] if c['raw'].shape == ref['raw'].shape else None
        if d is None: out.append(('rigid', False, 'vertex count changed'))
        else:
            dev = np.abs(d - d.mean(0)).max(); D = np.array(CFG['delta_mm'])
            out.append(('rigid', bool(dev <= G['rigid_tol_mm'] and np.abs(d.mean(0) - D).max() <= G['rigid_tol_mm']), f'exhaust moved by {np.round(d.mean(0), 3).tolist()} (cfg {D.tolist()}), spread {dev:.1e}'))
        hc, hr = json.loads(str(c['hashes'])), json.loads(str(ref['hashes']))
        ch = sorted(k for k in set(hc) | set(hr) if hc.get(k) != hr.get(k) and k != OB)
        out.append(('others', not ch, 'other objects changed: ' + (', '.join(ch) if ch else 'none')))
    return out


def cmd_gates(cand, ref, ctls):
    c = np.load(cand, allow_pickle=True); r = np.load(ref, allow_pickle=True); ok = True
    for g, p, msg in evaluate(c, r):
        ok &= p; print(f'GATE {g:7s} {"PASS" if p else "FAIL"}  {msg}')
    for t in ctls:
        k = np.load(t, allow_pickle=True); res = evaluate(k, None); fails = [g for g, p, _ in res if not p]
        print(f'CONTROL {os.path.basename(t)}: fails {", ".join(fails) if fails else "NOTHING"}  ({"ok" if fails else "CONTROL DID NOT FAIL"})')
        for g, p, msg in res: print(f'    {g:7s} {"pass" if p else "FAIL"}  {msg}')
        ok &= bool(fails)
    print('ALL GATES', 'PASS' if ok else 'FAIL')
    if not ok: sys.exit(1)


if __name__ == '__main__':
    if argv[0] == 'build': cmd_build(bpy.data.filepath, argv[1], argv[2] if len(argv) > 2 else 'cand')
    elif argv[0] == 'probe': cmd_probe(argv[1])
    elif argv[0] == 'gates': cmd_gates(argv[1], argv[2], argv[3:])
