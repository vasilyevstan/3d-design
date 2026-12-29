"""Rear lamp and tail panel lift with bright trim (R64 PREVIEW10), run after bootwarp.py and before quarternormals.py.

    Blender -b IN.blend --python-exit-code 1 -P lamplift.py -- build OUT.blend [VARIANT] [--report OUT.json]
    Blender -b FINAL.blend --python-exit-code 1 -P lamplift.py -- foldvis REPORT.json OUT.json [CAMERA.json ...]

The owner's rear photos (P2, P5; Step 0 read in model z through the registered cameras) show the tail lamps' top
collar and red ~0.1-0.25 mm higher than Step 172, and the tail panel's top (the dark band under the chrome strip)
and its inset lamps 0.3-0.9 mm higher; the model's lid-grey band between the panel top and the lid's shut then reads
as part of a too-tall lid face.  A pure z field moves them up; nothing moves in x or y:

    dz = Lz(z) * Wx(x) * (A(|y|) * pP(z) + (1 - A(|y|)) * pL(z))

    Lz: smoothstep over z_low (0 at the bumper's top, so the apron above the bumper stretches; the bumpers never move).
    Wx: smoothstep over x_fade (the quarters stretch forward of the lamps' side wrap).
    A:  1 - smoothstep over y_panel (panel column inboard, lamp column outboard).
    pP: dz_lamp + dz_panel below zones.panel[0], smoothstep (C1) to dz_shut at zones.panel[1];
    pL: dz_lamp below zones.lamp[0], smoothstep to dz_shut at zones.lamp[1];
        both then hold dz_shut (the lid foot) and fade to 0 over zones.lid, so the lid face's lower band compresses and
        above zones.lid[1] (< edge_z) nothing moves: the lid edge, lip, top and the side shuts stay put.
    The tail lamp object takes dz_lamp and the tail panel lens (inset lamps) dz_lamp + dz_panel, constant.
The tail lamps (whole lens object), the tail panel's inset lamps and the plate lie inside the uniform zones, so each
moves rigidly (z only, no yaw).

Trim (material only, no paint2 change: paint2 colours only 'Matte' faces): the tail lamps' Graphite surround faces
(top collar, outer end, side wrap; not the slots in the lens) take 'Trim chrome', and a thin ribbon object
(strip.object) is raycast onto the lifted body just above the raised panel top, shut to shut (continuing the lamps'
top collar inboard), offset strip.offset rearward (+x), tapered to end_offset at its ends so they lie flush inside the outline.  Trim faces are
marked with the int face attribute 'trim' (1) for the mask render.

Gates: station z (lamp top, red top, panel top, inset red top at the stations' y; each against the mean of the
P2/P5 targets) <= station_tol; lid edge (every vertex at z > edge_z) moved <= edge_tol; side shuts and bumpers not
moved; each rigid part's shape after best alignment <= shape_tol; seat gaps <= before + gap_tol; no inverted faces;
no new overlaps; new folds (edges in fold_box whose dihedral grows by > fold_deg) are reported by build and split by
`foldvis` on the finished chain's blend: a fold is visible if it is the first hit from one of the study's timeline
cameras or the given photo cameras (in frame); hidden ones (shut slit, seams) are reported, visible ones must be 0; trim strip continuous (a trim face in every
bin across |y| <= y_max).  Control ctl_172 (no lift, Step 172) must fail the station gate.
"""
import json
import sys
from pathlib import Path

import numpy as np
import bpy
import bmesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bootwarp as BW  # noqa: E402  (helpers only)

C = json.loads((HERE.parent / 'agents' / 'ref' / 'lamplift.json').read_text())
sstep = BW.sstep


def field(c, n, sc=1.0):
    x, y, z = c[:, 0], np.abs(c[:, 1]), c[:, 2]
    Lz = sstep(*C['z_low'], z); Wx = sstep(*C['x_fade'], x)
    Z = C['zones']; e1 = C['dz_shut']; A = 1 - sstep(*C['y_panel'], y)
    tp = C['dz_lamp'] + C['dz_panel']
    lid = e1 * (1 - sstep(Z['lid'][0], Z['lid'][1], z))
    pP = np.where(z < Z['panel'][0], tp, np.where(z < Z['panel'][1], tp + (e1 - tp) * sstep(*Z['panel'], z), lid))
    pL = np.where(z < Z['lamp'][0], C['dz_lamp'],
                  np.where(z < Z['lamp'][1], C['dz_lamp'] + (e1 - C['dz_lamp']) * sstep(*Z['lamp'], z), lid))
    d = Lz * Wx * (A * pP + (1 - A) * pL)
    if n == C['lamp_obj']:
        d = np.full(len(c), C['dz_lamp'])
    elif n == C['panel_obj']:
        d = np.full(len(c), C['dz_lamp'] + C['dz_panel'])
    return d * sc


def edge_dihedrals(ob, co):
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    for v, p in zip(bm.verts, co):
        v.co = p
    bm.normal_update(); bx = C['fold_box']; out = {}
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        m = (e.verts[0].co + e.verts[1].co) / 2
        if m.x < bx[0] or m.z < bx[1] or m.z > bx[2]:
            continue
        out[e.index] = (tuple(m), np.degrees(e.link_faces[0].normal.angle(e.link_faces[1].normal, 0)))
    bm.free()
    return out


def stations(cos, obs, topos):
    """model z per station: lamp top (lamp object), red top (lamp red), panel top (panel lens), inset red top"""
    res = {}
    lamp = cos[C['lamp_obj']]; pan = cos[C['panel_obj']]
    lm = BW.face_mats(obs[C['lamp_obj']]); pm = BW.face_mats(obs[C['panel_obj']])

    def verts(n, mats_ok):
        ls, lt, lv = topos[n]; f = np.where(mats_ok)[0]
        return np.unique(np.concatenate([lv[ls[i]:ls[i] + lt[i]] for i in f])) if len(f) else np.array([], int)
    red_l = verts(C['lamp_obj'], np.char.startswith(lm.astype(str), 'Lamp red'))
    red_p = verts(C['panel_obj'], np.char.startswith(pm.astype(str), 'Lamp red'))
    for k, s in C['stations'].items():
        r = {}
        for sd in (-1, 1):
            y0 = sd * s['y']
            for q in s:
                if q == 'y':
                    continue
                if q == 'lamp_top':
                    c = lamp
                elif q == 'red_top':
                    c = lamp[red_l]
                elif q == 'panel_top':
                    c = pan
                else:
                    c = pan[red_p]
                m = np.abs(c[:, 1] - y0) < 0.2
                r.setdefault(q, []).append(float(c[m, 2].max()) if m.any() else None)
        res[k] = r
    return res


def trim(obs, cos, topos, rep):
    T = C['trim']; mat = bpy.data.materials.get(T['material'])
    if mat is None:
        mat = bpy.data.materials.new(T['material'])
    rgb = T['rgb'] + [1.0]; mat.diffuse_color = rgb; mat.metallic = T['metallic']; mat.roughness = T['roughness']
    mat.use_nodes = True; bsdf = mat.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = rgb; bsdf.inputs['Metallic'].default_value = T['metallic']
        bsdf.inputs['Roughness'].default_value = T['roughness']
    out = {}

    def assign(n, faces):
        ob = obs[n]; me = ob.data
        if T['material'] not in [s.material.name for s in ob.material_slots if s.material]:
            me.materials.append(mat)
        si = [s.material.name if s.material else '' for s in ob.material_slots].index(T['material'])
        mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mi); mi[faces] = si
        me.polygons.foreach_set('material_index', mi)
        at = me.attributes.get('trim') or me.attributes.new('trim', 'INT', 'FACE')
        tv = np.zeros(len(me.polygons), np.int32); at.data.foreach_get('value', tv); tv[faces] = 1
        at.data.foreach_set('value', tv); me.update()
        out[n] = int(len(faces))
    # lamp surrounds
    n = C['lamp_obj']; ls, lt, lv = topos[n]; co = cos[n]
    cen = np.add.reduceat(co[lv], ls) / lt[:, None]; fm = BW.face_mats(obs[n]); ex = T['lamp_exclude']
    slot = (cen[:, 2] > ex['z'][0]) & (cen[:, 2] < ex['z'][1]) & (np.abs(cen[:, 1]) < ex['y_max'])
    # outboard end: the tier dividers that cross the outboard-facing wall keep their material; the surround there is a
    # separate ribbon laid on the wall at its forward edge (a smooth fit), of a width in x that narrows toward the
    # bottom, where the wall turns, so it reads as one even, unbroken band in the rear three-quarter views
    sd = T['side']; nr, _ = BW.face_normals(ls, lt, lv, co); ay = np.abs(cen[:, 1])
    side = (ay > sd['y_min']) & (nr[:, 1] * np.sign(cen[:, 1]) > sd['n_min']) & (cen[:, 2] < sd['z_side'])  # top corner keeps the surround rule
    gm = np.isin(fm, T['lamp_mats'])
    lf = np.where(gm & ~side & ~slot & (cen[:, 2] > ex['z_bottom']))[0]; assign(n, lf)  # no trim along the lamp's lower edge
    hz = np.arange(sd['z_min'], sd['z_max'] + 1e-6, sd['dz']); wz = np.interp(hz, sd['width_z'], sd['width'])
    RV = []; rf = []; rep['trim_side'] = {}
    for s in (-1, 1):
        fs = np.where(side & (np.sign(cen[:, 1]) == s))[0]
        vv = np.unique(lv[np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in fs])]); pv = co[vv]
        zb = np.floor(pv[:, 2] / sd['dz']).astype(int); ks = np.unique(zb)
        zx = np.array([[pv[zb == k, 2].mean(), pv[zb == k, 0].min()] for k in ks])
        zx = zx[(zx[:, 0] > sd['z_min'] - 0.5) & (zx[:, 0] < sd['z_max'] + 0.5)]
        for _ in range(6):  # lower envelope: bins whose vertices all lie behind the edge are dropped
            pc = np.polyfit(zx[:, 0], zx[:, 1], sd['fit_deg']); r = zx[:, 1] - np.polyval(pc, zx[:, 0])
            zx = zx[r < sd['env_tol']] if (r >= sd['env_tol']).any() else zx
        xf = np.polyval(pc, hz)
        tree = BW.sub_bvh(co, ls, lt, lv, fs); cols = np.linspace(sd['x_in'], 1.0, sd['cols'])
        V = np.zeros((len(hz), len(cols), 3)); miss = 0; mz = []
        for i, h in enumerate(hz):
            for j, t in enumerate(cols):
                x = xf[i] + t * wz[i] if t > 0 else xf[i] + sd['x_in']
                for _ in range(25):  # step rearward onto the wall where the fitted edge lies just ahead of it
                    loc, _, _, _ = tree.ray_cast((x, s * sd['y_ray'], h), (0, -s, 0))
                    if loc is not None:
                        break
                    x += 0.01
                if loc is None:
                    miss += 1; mz.append(round(float(h), 2)); V[i, j] = (x, s * 25.5, h); continue
                V[i, j] = np.array(loc) + (0.0, s * sd['offset'], 0.0)
        rep['trim_side']['R' if s < 0 else 'L'] = dict(miss=miss, xf_fit_res=round(float(np.abs(np.polyval(pc, zx[:, 0]) - zx[:, 1]).max()), 4), bins=len(zx), miss_z=sorted(set(mz)))
        o = sum(len(r) for r in RV); nc = len(cols)
        RV.append(V.reshape(-1, 3))
        for i in range(len(hz) - 1):
            for j in range(nc - 1):
                q = (o + i * nc + j, o + (i + 1) * nc + j, o + (i + 1) * nc + j + 1, o + i * nc + j + 1)
                P = V.reshape(-1, 3)[np.array(q) - o]; nq = np.cross(P[2] - P[0], P[3] - P[1])
                rf.append(q if nq[1] * s > 0 else q[::-1])  # outward
    RV = np.concatenate(RV); me = bpy.data.meshes.new(sd['object']); me.from_pydata(RV.tolist(), [], rf); me.update()
    so = bpy.data.objects.new(sd['object'], me)
    (obs[n].users_collection[0] if obs[n].users_collection else bpy.context.scene.collection).objects.link(so)
    me.materials.append(mat); at = me.attributes.new('trim', 'INT', 'FACE'); at.data.foreach_set('value', np.ones(len(rf), np.int32))
    nrr, _ = BW.face_normals(*BW.topo(me), RV)
    rep['trim_side']['outward'] = float((nrr[:, 1] * np.sign(np.add.reduceat(RV[np.array(rf).ravel()], np.arange(0, 4 * len(rf), 4))[:, 1])).min())
    obs[sd['object']] = so
    top = lf[cen[lf, 2] > T['collar_z']]; pts = cen[top[::max(1, len(top) // 300)]].tolist()
    # lid-foot strip: a thin ribbon on the body just above the raised panel top, shut to shut
    S = T['strip']; pan = cos[C['panel_obj']]; pan = pan[pan[:, 2] > S['ptop_min']]; b = S['dy']
    yb = np.arange(-S['y_max'], S['y_max'] + 1e-6, b)
    ptop = np.array([pan[np.abs(pan[:, 1] - yy) < 0.2, 2].max() if (np.abs(pan[:, 1] - yy) < 0.2).any() else np.nan
                     for yy in yb])
    ok = ~np.isnan(ptop); ptop = np.interp(yb, yb[ok], ptop[ok])
    ls, lt, lv = topos['body']; co = cos['body']; cen = np.add.reduceat(co[lv], ls) / lt[:, None]
    f = np.where((cen[:, 0] > S['x_min']) & (np.abs(cen[:, 2] - ptop.mean()) < 1.0) & (np.abs(cen[:, 1]) < S['y_max'] + 1))[0]
    tree = BW.sub_bvh(co, ls, lt, lv, f); hz = np.linspace(S['z'][0], S['z'][1], S['rows'])
    V = np.zeros((len(yb), len(hz), 3)); miss = []
    for i, yy in enumerate(yb):
        for j, h in enumerate(hz):
            loc, nrm, _, _ = tree.ray_cast((S['x_ray'], yy, ptop[i] + h), (-1, 0, 0))
            if loc is None:
                miss.append(round(float(yy), 2)); V[i, j] = (np.nan, yy, ptop[i] + h); continue
            # rearward offset, tapered to end_offset over the last end_taper mm so the end lies flush inside the outline
            k = sstep(S['y_max'], S['y_max'] - S['end_taper'], abs(yy))
            V[i, j] = np.array(loc) + (S['end_offset'] + (S['offset'] - S['end_offset']) * k, 0.0, 0.0)
    if miss:
        rep['trim'] = dict(faces=out, n_miss=len(miss), ptop=[float(ptop.min()), float(ptop.max())], strip_miss=sorted(set(miss))[:10]); return False
    verts = V.reshape(-1, 3).tolist(); nz = len(hz)
    faces = [(i * nz + j, (i + 1) * nz + j, (i + 1) * nz + j + 1, i * nz + j + 1) for i in range(len(yb) - 1) for j in range(nz - 1)]
    me = bpy.data.meshes.new(S['object']); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(S['object'], me); bpy.context.scene.collection.objects.link(ob)
    if obs['body'].users_collection:
        bpy.context.scene.collection.objects.unlink(ob); obs['body'].users_collection[0].objects.link(ob)
    me.materials.append(mat); at = me.attributes.new('trim', 'INT', 'FACE'); at.data.foreach_set('value', np.ones(len(faces), np.int32))
    # rear-facing normals
    nr, _ = BW.face_normals(*BW.topo(me), np.array(verts))
    if nr[:, 0].mean() < 0:
        me.flip_normals()
    pts += V[::4, 1:3].mean(1).tolist()
    rep['trim'] = dict(faces=out, strip_faces=len(faces), points=[[round(v, 3) for v in p] for p in pts], strip_z=[float(V[:, :, 2].min()), float(V[:, :, 2].max())],
                       strip_height=[float((V[:, -1, 2] - V[:, 0, 2]).min()), float((V[:, -1, 2] - V[:, 0, 2]).max())])
    obs[S['object']] = ob
    return True


def run(variant, out, report):
    sc = 0.0 if variant == 'ctl_172' else 1.0
    obs = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in C['skip']:
            continue
        c = BW.world_co(o)
        if len(c) and c[:, 0].max() > C['x_select']:
            obs[o.name] = o
    for b in C['fixed']:
        obs[b] = bpy.data.objects[b]
    before = {n: BW.world_co(o) for n, o in obs.items()}
    topos = {n: BW.topo(o.data) for n, o in obs.items()}
    after = {}
    for n, c in before.items():
        a = c.copy()
        if n not in C['fixed']:
            a[:, 2] += field(c, n, sc)
        after[n] = a
    rep = dict(variant=variant, fail=[], moved=sorted(n for n in after if np.abs(after[n] - before[n]).max() > 0))
    fail = rep['fail']
    # station gate
    st0 = stations(before, obs, topos); st1 = stations(after, obs, topos); rep['stations'] = {}; worst = 0
    for k, s in C['stations'].items():
        for q in s:
            if q == 'y':
                continue
            t = float(np.mean(list(s[q].values())))
            for i, sd in enumerate(('R', 'L')):
                m = st1[k][q][i]; d = m - t; worst = max(worst, abs(d))
                rep['stations']['%s.%s.%s' % (k, q, sd)] = dict(
                    before=round(st0[k][q][i], 3), after=round(m, 3), target=round(t, 3), dev=round(d, 3),
                    per_cam={c: round(m - v, 3) for c, v in s[q].items()})
    rep['station_worst'] = round(worst, 3)
    if worst > C['station_tol']:
        fail.append('station %.3f > %.2f' % (worst, C['station_tol']))
    # lid edge, side shuts, bumpers
    e = max(float(np.abs(after[n] - before[n])[before[n][:, 2] > C['edge_z']].max(initial=0)) for n in after)
    rep['edge_moved'] = e
    if e > C['edge_tol']:
        fail.append('lid edge moved %.3f' % e)
    S = C['side_shut']; c = before[S['obj']]; m = (np.abs(c[:, 1]) > S['y_min']) & (c[:, 2] > S['z_min'])
    rep['side_shut_moved'] = float(np.abs(after[S['obj']] - c)[m].max(initial=0))
    if rep['side_shut_moved'] > S['tol']:
        fail.append('side shut moved')
    rep['bumper_moved'] = max(float(np.abs(after[b] - before[b]).max()) for b in C['fixed'])
    if rep['bumper_moved'] > 0:
        fail.append('bumper moved')
    # rigid parts
    parts = BW.lamp_parts(obs, before, topos); rep['shape'] = {}; rep['lift'] = {}
    for name, n, v in parts:
        rep['shape'][name] = BW.kabsch_dev(before[n][v], after[n][v])
        dd = after[n][v] - before[n][v]
        rep['lift'][name] = [round(float(dd[:, 2].min()), 4), round(float(dd[:, 2].max()), 4)]
        if rep['shape'][name] > C['shape_tol']:
            fail.append('shape %s %.4f' % (name, rep['shape'][name]))
    g = BW.seat_gaps(parts, before, after, topos); rep['seat_gap'] = {}
    for name, (g0, g1, _) in g.items():
        w = float((g1 - g0).max()); rep['seat_gap'][name] = round(w, 4)
        if w > C['gap_tol']:
            fail.append('seat gap %s +%.3f' % (name, w))
    # inverted faces
    inv = {}
    for n in after:
        ls, lt, lv = topos[n]; n0, a0 = BW.face_normals(ls, lt, lv, before[n]); n1, _ = BW.face_normals(ls, lt, lv, after[n])
        k = int(((n0 * n1).sum(1) < 0)[a0 > 1e-12].sum())
        if k:
            inv[n] = k
    rep['inverted'] = inv
    if inv:
        fail.append('inverted %s' % inv)
    # overlaps
    box = (60.0, 17.0, 32.0); pairs = [('body', C['lamp_obj']), ('body', C['panel_obj']), (C['lamp_obj'], C['panel_obj'])]
    pairs += [(b, o) for b in C['fixed'] for o in ('body', C['lamp_obj'], C['panel_obj'])]
    pairs += [('body', o) for o in ('seam_core', 'shut_gap', 'tub') if o in after]
    rep['overlaps'] = {}
    for a_, b_ in pairs:
        o0 = BW.overlaps(before, topos, a_, b_, box); o1 = BW.overlaps(after, topos, a_, b_, box)
        rep['overlaps']['%s|%s' % (a_, b_)] = [o0, o1]
        if o1 > o0:
            fail.append('overlap %s|%s %d>%d' % (a_, b_, o1, o0))
    # folds
    rep['folds'] = {}
    for n in ('body', C['panel_obj']):
        d0 = edge_dihedrals(obs[n], np.array(before[n] @ np.linalg.inv(np.array(obs[n].matrix_world))[:3, :3].T
                                             + np.linalg.inv(np.array(obs[n].matrix_world))[:3, 3]))
        d1 = edge_dihedrals(obs[n], np.array(after[n] @ np.linalg.inv(np.array(obs[n].matrix_world))[:3, :3].T
                                             + np.linalg.inv(np.array(obs[n].matrix_world))[:3, 3]))
        ks = list(d0); inc = np.array([d1[k][1] - d0[k][1] for k in ks]); big = np.argsort(-inc)[:8]
        sm = np.array([d0[k][1] < C['fold_deg'] for k in ks])
        rep['folds'][n] = dict(added=int((inc > C['fold_deg']).sum()), max=round(float(inc.max()), 2),
                               new_creases=int(((inc > C['fold_deg']) & sm).sum()),
                               worst=[[round(float(inc[i]), 1)] + [round(v, 2) for v in d1[ks[i]][0]] for i in big],
                               where=[[round(v, 4) for v in d1[ks[i]][0]] for i in np.where(inc > C['fold_deg'])[0]])
        # gated after the chain by `foldvis` (visible folds only; hidden ones are reported)
    for n in after:
        if n not in C['fixed']:
            BW.set_world_co(obs[n], after[n])
    if variant != 'ctl_172':
        if not trim(obs, after, topos, rep):
            fail.append('trim strip rays missed the body at y %s' % rep['trim']['strip_miss'])
        else:
            sn = C['trim']['strip']['object']; so = bpy.data.objects[sn]
            after[sn] = BW.world_co(so); topos[sn] = BW.topo(so.data); rep['trim']['overlaps'] = {}
            for o in ('body', C['lamp_obj'], C['panel_obj']):
                k = BW.overlaps(after, topos, sn, o, box); rep['trim']['overlaps'][o] = k
                if k:
                    fail.append('overlap %s|%s %d' % (sn, o, k))
            tn = C['trim']['side']['object']; ts = rep['trim_side']; so = bpy.data.objects[tn]
            after[tn] = BW.world_co(so); topos[tn] = BW.topo(so.data)
            for o in ('body', C['lamp_obj'], C['panel_obj']):
                k = BW.overlaps(after, topos, tn, o, box); ts['overlap_' + o] = k
                if k:
                    fail.append('overlap %s|%s %d' % (tn, o, k))
            if ts['R']['miss'] or ts['L']['miss'] or ts['outward'] < 0.5:
                fail.append('side trim ribbon: rays missed or normals inward %s' % ts)
    slim = {k: rep[k] for k in ('variant', 'fail', 'station_worst', 'edge_moved', 'side_shut_moved', 'bumper_moved', 'inverted', 'folds')}
    print('LAMPLIFT', json.dumps(slim))
    if report:
        Path(report).write_text(json.dumps(rep, indent=1))
    if fail and variant == 'cand':
        sys.exit('lamplift audit failed: ' + '; '.join(fail))
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=out)


def cameras(paths):
    """the study's timeline cameras plus the registered photo cameras (json: lens, sensor, shift, pose, size)"""
    sc = bpy.context.scene; cams = [(f'view{m.frame}', m.camera, 1440, 893) for m in sc.timeline_markers if m.camera]
    for p in paths:
        j = json.load(open(p)); cd = bpy.data.cameras.new('fv'); ob = bpy.data.objects.new('fv_' + Path(p).stem, cd)
        sc.collection.objects.link(ob); cd.lens = j['lens_mm']; cd.sensor_width = j['sensor_width_mm']
        cd.sensor_fit = j['sensor_fit']; cd.shift_x = j['shift_x']; cd.shift_y = j['shift_y']
        if j.get('type') == 'ORTHO':
            cd.type = 'ORTHO'; cd.ortho_scale = j['ortho_scale']
        ob.location = j['location']; ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = j['rotation_quat_wxyz']
        cams.append((Path(p).stem, ob, j['width'], j['height']))
    return cams


def foldvis(report, out, cam_paths):
    """split lamplift's new folds into visible (the fold point is the first hit from some camera, in frame) and hidden;
    visible folds must be 0 (Step 173 has none by construction)"""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    R = json.load(open(report)); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    cams = cameras(cam_paths); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    res = dict(cameras=[c[0] for c in cams], fail=[])
    for n, f in R['folds'].items():
        vis = {}; hid = 0
        for p in f['where']:
            P = Vector(p); seen = []
            for name, ob, w, h in cams:
                sc.render.resolution_x, sc.render.resolution_y = w, h
                v = world_to_camera_view(sc, ob, P)
                if not (0 <= v.x <= 1 and 0 <= v.y <= 1 and v.z > 0):
                    continue
                o = ob.matrix_world.translation if ob.data.type != 'ORTHO' else P + (ob.matrix_world.to_3x3() @ Vector((0, 0, 1))) * 500
                d = P - o; L = d.length
                hit, loc, _, _, hob, _ = sc.ray_cast(dg, o, d.normalized(), distance=L + 1)
                if hit and (loc - P).length < C['foldvis_tol']:
                    seen.append([name, round(v.x * w, 1), round((1 - v.y) * h, 1)])
            if seen:
                vis[str(p)] = seen
            else:
                hid += 1
        res[n] = dict(added=f['added'], hidden=hid, visible=len(vis), visible_at=vis)
        if vis:
            res['fail'].append('visible folds %s %d' % (n, len(vis)))
    json.dump(res, open(out, 'w'), indent=1)
    print('FOLDVIS', json.dumps({k: (v if k != 'body' else {kk: vv for kk, vv in v.items() if kk != 'visible_at'}) for k, v in res.items() if k != 'cameras'}), flush=True)


def main(argv):
    rep = argv[argv.index('--report') + 1] if '--report' in argv else None
    argv = [a for i, a in enumerate(argv) if not a.startswith('--') and (i == 0 or not argv[i - 1].startswith('--'))]
    if argv[0] == 'build':
        run(argv[2] if len(argv) > 2 else 'cand', argv[1], rep)
    elif argv[0] == 'foldvis':
        foldvis(argv[1], argv[2], argv[3:] or [str(HERE.parent / 'agents' / 'ref' / 'cameras' / (c + '.json'))
                                                 for c in ('photo-rear-left', 'photo-rear-right', 'photo-side', 'owner-end-side')])
    else:
        sys.exit('unknown command ' + argv[0])


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:])
