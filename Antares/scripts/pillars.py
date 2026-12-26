"""R51-06 roof edge: blend the sunroof-groove notches out of the roof silhouette (`notch`) and close the glass slits
at the A-pillar roof header (`sliver`).  Each flag ships on its own; cand = notch + sliver.

    Blender -b Exterior-study.blend --python-exit-code 1 -P pillars.py -- build OUT.blend MODE

MODE: base | notch | sliver | cand | ctl_half | ctl_crown | ctl_spike | ctl_open | ctl_see | ctl_dot

notch: the sunroof outline is a 0.4 mm wide, ~0.19 mm deep Graphite groove cut into `body`.  Where its front and
rear runs cross the roof crown they cut V-notches into the side silhouette.  Every vertex used only by Graphite faces
inside the sunroof zone (the groove floor and walls) plus the lip ring (vertices shared by Graphite and paint) gets
its z from a slope-corrected inverse-distance interpolation of the surrounding upward paint, so the fill meets each lip
on its own surface; the floor is then left RESIDUAL below so no face collapses.  Lip vertices move by at most MAX_LIP_MOVE (microns).  The outline keeps its
Graphite colour; the roof crown and everything outside the zone do not move.  Topology is unchanged.

sliver: at the gate cameras, material-ID renders find small glass (tub Recess) islands just under the roof silhouette:
the windscreen header slit where the far glass shows through.  Tub faces seen through those pixels (and coincident
mirror-seam faces) that lie within MAX_SEAL_DIST of a tub Seal face are recoloured Recess -> Seal.  No vertex moves.

Everything is measured from the loaded file.  Data: ../agents/ref/pillars.json.  Writes OUT.blend and OUT.gates.json.
Ship modes exit non-zero if any gate fails; controls exit non-zero if their target gate passes.
"""
import bpy, json, math, sys
from pathlib import Path
import numpy as np
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from bpy_extras.object_utils import world_to_camera_view

REF = Path(__file__).resolve().parent.parent / 'agents' / 'ref'
CFG = json.loads((REF / 'pillars.json').read_text())
CAMS = REF / 'cameras'
Z = CFG['notch_zone']; FIT = CFG['fit']; SC = CFG['scan']; SIL = CFG['silhouette']; GL = CFG['sliver']
SHK = ('show_shadows', 'show_cavity', 'show_object_outline', 'show_specular_highlight', 'show_xray')

CONTROLS = {  # mode -> gates that must fail
    'base': ['tangent', 'silhouette', 'sliver'], 'ctl_half': ['tangent', 'silhouette'], 'ctl_crown': ['crown_zero'],
    'ctl_spike': ['overlaps'], 'ctl_open': ['topology'], 'ctl_see': ['background'], 'ctl_dot': ['glass_edge'],
}
FLAG_GATES = {'notch': ['tangent', 'silhouette'], 'sliver': ['sliver', 'glass_edge']}  # each flag ships on its own
COMMON = ['outside_zero', 'crown_zero', 'topology', 'overlaps', 'background']
MODES = ['base', 'notch', 'sliver', 'cand'] + [m for m in CONTROLS if m.startswith('ctl_')]


def matidx(me):
    a = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', a); return a


def arr(me, attr, n, w=3, dt=np.float64):
    a = np.empty(n * w, dt); getattr(me, attr).foreach_get('co' if attr == 'vertices' else attr, a)
    return a.reshape(-1, w) if w > 1 else a


def verts(me): return arr(me, 'vertices', len(me.vertices))


def topo(me):
    ne = len(me.edges); ei = np.empty(len(me.loops), np.int64); me.loops.foreach_get('edge_index', ei)
    c = np.bincount(ei, minlength=ne)
    return dict(open=int((c == 1).sum()), nonmanifold=int((c > 2).sum()), verts=len(me.vertices), faces=len(me.polygons))


def in_zone(co, pad=0.0):
    return ((co[:, 0] >= Z['x'][0] - pad) & (co[:, 0] <= Z['x'][1] + pad) &
            (np.abs(co[:, 1]) <= Z['y_abs_max'] + pad) & (co[:, 2] >= Z['z_min'] - pad))


def classify(me):
    """floor = zone verts used only by Graphite faces; lip = zone verts used by Graphite and paint faces;
    paint = verts used by any non-Graphite face (lip included)"""
    gi = [i for i, m in enumerate(me.materials) if m and m.name == 'Graphite']
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot)
    lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    lg = np.repeat(np.isin(mi, gi), tot)
    nv = len(me.vertices)
    ng = np.bincount(lv[~lg], minlength=nv) > 0
    g = np.bincount(lv[lg], minlength=nv) > 0
    co = verts(me); z = in_zone(co); lip = z & g & ng
    return co, z & g & ~ng, ng, lip


def fill(me, frac=1.0):
    """z from a plane fit (ridge-damped, the rims are near-collinear) plus inverse-distance-weighted residuals of the
    upward-facing open paint around the groove: the lips are solved from the open paint (LIP_POWER, soft, so one
    low paint vertex does not imprint), then the floor from open paint plus lips (POWER), so every moved vertex meets
    the untouched paint; the floor then sits RESIDUAL below and only ever rises"""
    co, floor, paint, lip = classify(me)
    vn = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', vn); vn = vn.reshape(-1, 3)
    up = in_zone(co, 1.0) & (vn[:, 2] > 0.3)
    z = co[:, 2].copy()

    def solve(targets, data, power):
        pts = np.c_[co[data, :2], z[data]]
        kd = KDTree(len(data))
        for k in range(len(data)): kd.insert((pts[k, 0], pts[k, 1], 0.0), k)
        kd.balance(); res = {}
        for i in targets:
            p = co[i]
            for r in (1, 2, 4):  # the flat roof is coarsely meshed in places
                q = pts[[k for _, k, d in kd.find_range((p[0], p[1], 0.0), r * FIT['radius_xy'])]]
                q = q[(q[:, 2] > p[2] - 0.05) & (q[:, 2] < p[2] + r * FIT['z_window'])]
                if len(q) >= 6: break
            if len(q) < 6: raise SystemExit('fit: too few paint neighbours at %s' % p)
            dx, dy = q[:, 0] - p[0], q[:, 1] - p[1]; d = np.hypot(dx, dy)
            A = np.c_[np.ones_like(dx), dx, dy]
            R = np.sqrt(FIT['ridge'] * len(q)) * np.array([[0, 1.0, 0], [0, 0, 1.0]])  # collinear rims: slope -> 0
            c = np.linalg.lstsq(np.r_[A, R], np.r_[q[:, 2], 0, 0], rcond=None)[0]
            w = 1.0 / (d + 1e-4) ** power
            res[i] = c[0] + (w * (q[:, 2] - A @ c)).sum() / w.sum()
        return res

    for i, v in solve(np.where(lip)[0], np.where(paint & ~lip & up)[0], FIT['lip_power']).items(): z[i] = v
    for i, v in solve(np.where(floor)[0], np.where(paint & up)[0], FIT['power']).items(): z[i] = v
    z[floor] -= FIT['residual_depth']
    dz = z - co[:, 2]; dz[floor] = np.maximum(dz[floor], 0.0)  # the floor only ever rises
    if np.abs(dz[lip]).max() > FIT['max_lip_move'] or dz[floor].max() > FIT['max_raise']:
        for m_ in (lip, floor):
            j = np.where(m_)[0][np.argsort(-np.abs(dz[m_]))[:8]]
            print('WORST', [(tuple(np.round(co[k], 3)), round(dz[k], 4)) for k in j])
        raise SystemExit('fill out of bounds: lip %.4f floor %.4f' % (np.abs(dz[lip]).max(), dz[floor].max()))
    new = co.copy(); new[:, 2] = co[:, 2] + frac * dz
    me.vertices.foreach_set('co', new.astype(np.float32).ravel()); me.update()
    return dict(floor_verts=int(floor.sum()), lip_verts=int(lip.sum()), max_floor_raise=float(dz[floor].max()),
                max_lip_move=float(np.abs(dz[lip]).max()))


# ---------------------------------------------------------------- gates
def body_bvh(o):
    me = o.data; mw = o.matrix_world
    return BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons], all_triangles=False)


def scan_break(bvh):
    """top-down ray sections across the grooves; max tangent break (deg) between successive 0.02 mm segments"""
    st, h = SC['step'], SC['half']; t = np.arange(-h, h + 1e-9, st); worst = (0.0, None); rows = 0
    lines = []
    for y in np.arange(SC['transverse_y'][0], SC['transverse_y'][1] + 1e-9, SC['transverse_y'][2]):
        for xg in CFG['grooves_transverse_x']: lines.append([(xg + s, y) for s in t])
    for x in np.arange(SC['side_x'][0], SC['side_x'][1] + 1e-9, SC['side_x'][2]):
        for sg in (-1, 1): lines.append([(x, sg * (SC['side_y_abs'] + s)) for s in t])
    for L in lines:
        z = []
        for x, y in L:
            p = bvh.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))[0]
            z.append(p.z if p is not None else np.nan)
        z = np.array(z)
        if np.isnan(z).any(): continue
        rows += 1
        a = np.degrees(np.arctan2(np.diff(z), st)); b = np.abs(np.diff(a))
        k = int(b.argmax())
        if b[k] > worst[0]: worst = (float(b[k]), [round(v, 3) for v in L[k + 1]])
    return dict(max_break_deg=round(worst[0], 3), at=worst[1], sections=rows)


def overlaps(me):
    co = verts(me)
    pc = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3)
    sel = np.where(in_zone(pc, 0.5) & (pc[:, 2] > 43.0))[0]
    polys = [tuple(me.polygons[i].vertices) for i in sel]
    used = sorted({v for p in polys for v in p}); m = {v: k for k, v in enumerate(used)}
    t = BVHTree.FromPolygons([tuple(v) for v in co[used]], [tuple(m[v] for v in p) for p in polys], all_triangles=False)
    return len(t.overlap(t))


def cameras(S):
    out = []
    for mk in sorted(S.timeline_markers, key=lambda m: m.frame):
        if mk.camera: out.append(('marker:%d' % mk.frame, mk.camera, 1440, 893))
    for f in sorted(CAMS.glob('*.json')):
        j = json.loads(f.read_text()); d = bpy.data.cameras.new('p19_' + f.stem); c = bpy.data.objects.new('p19_' + f.stem, d)
        S.collection.objects.link(c); c.location = j['location']; c.rotation_mode = 'QUATERNION'
        c.rotation_quaternion = Quaternion(j['rotation_quat_wxyz']); d.type = j['type']
        if d.type == 'PERSP': d.lens = j['lens_mm']
        else: d.ortho_scale = j['ortho_scale']
        for k in ('sensor_fit', 'shift_x', 'shift_y'):
            if j.get(k) is not None: setattr(d, k, j[k])
        d.sensor_width = j.get('sensor_width_mm') or 36; d.clip_start = 1; d.clip_end = 5000
        out.append((f.stem, c, j['width'], j['height']))
    return out


def render_alpha(S, cam, w, h, scratch):
    S.camera = cam; S.render.resolution_x = w; S.render.resolution_y = h
    S.render.filepath = str(scratch); bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(str(scratch)); a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, 3].copy()
    bpy.data.images.remove(img); return a


def outer(bg):
    """background pixels 4-connected to the image border (everything else is see-through)"""
    from collections import deque
    h, w = bg.shape; seen = np.zeros_like(bg); dq = deque()
    for r, c in [(r, c) for r in range(h) for c in (0, w - 1)] + [(r, c) for c in range(w) for r in (0, h - 1)]:
        if bg[r, c] and not seen[r, c]: seen[r, c] = True; dq.append((r, c))
    while dq:
        r, c = dq.popleft()
        for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= rr < h and 0 <= cc < w and bg[rr, cc] and not seen[rr, cc]: seen[rr, cc] = True; dq.append((rr, cc))
    return seen


def silhouette_dip(S, cam, a):
    """max depth (px) of a local dip in the top silhouette inside the projected groove column bands"""
    h, w = a.shape; S.camera = cam; bpy.context.view_layer.update()
    cols = []
    for xg in CFG['grooves_transverse_x']:
        uu = [world_to_camera_view(S, cam, Vector((xg + dx, y, 44.2))).x * w for dx in (-0.3, 0.3) for y in np.arange(-12, 12.1, 1)]
        cols.append((max(0, int(min(uu)) - 6), min(w, int(max(uu)) + 7)))
    lo, hi = min(c[0] for c in cols) - 200, max(c[1] for c in cols) + 200
    top = np.full(w, np.nan)
    for c in range(max(0, lo), min(w, hi)):
        r = np.where(a[:, c] >= 0.5)[0]
        if len(r) == 0: continue
        r0 = r[0]; top[c] = r0 - ((a[r0, c] - 0.5) / max(a[r0, c] - a[r0 - 1, c], 1e-6) if r0 > 0 else 0)
    k = SIL['median_px'] // 2; worst = 0.0; at = None
    for c0, c1 in cols:
        for c in range(c0, c1):
            win = top[max(0, c - k):c + k + 1]; win = win[~np.isnan(win)]
            if np.isnan(top[c]) or len(win) < k: continue
            d = top[c] - np.median(win)
            if d > worst: worst, at = float(d), c
    return round(worst, 3), at, cols


def glass_render(S, cam, w, h, scratch):
    """flat material-ID render: returns (object mask, glass mask); glass = first surface is the GLASS material"""
    sh = S.display.shading; keep = dict(light=sh.light, ct=sh.color_type, vt=S.view_settings.view_transform,
                                        aa=S.display.render_aa, **{k: getattr(sh, k) for k in SHK})
    dc = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; S.view_settings.view_transform = 'Standard'; S.display.render_aa = 'OFF'
    for k in SHK: setattr(sh, k, False)
    for m in bpy.data.materials: m.diffuse_color = (1, 1, 1, 1) if m.name == GL['glass'] else (0, 0, 0, 1)
    try:
        S.camera = cam; S.render.resolution_x = w; S.render.resolution_y = h
        S.render.filepath = str(scratch); bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(str(scratch)); a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[::-1].copy()
        bpy.data.images.remove(img)
    finally:
        for m in bpy.data.materials: m.diffuse_color = dc[m.name]
        sh.light = keep['light']; sh.color_type = keep['ct']; S.view_settings.view_transform = keep['vt']
        S.display.render_aa = keep['aa']
        for k in SHK: setattr(sh, k, keep[k])
    obj = a[..., 3] > 0.5
    return obj, obj & (a[..., 0] > 0.5)


def ray_hit(S, cam, w, h, r, c):
    dg = bpy.context.evaluated_depsgraph_get()
    tr, br, bl, tl = [cam.matrix_world @ v for v in cam.data.view_frame(scene=S)]; o = cam.matrix_world.translation
    p = tl + (tr - tl) * ((c + 0.5) / w) + (bl - tl) * ((r + 0.5) / h)
    return S.ray_cast(dg, o, (p - o).normalized())


def islands(S, cam, obj, gl):
    """glass slivers: glass components of at most ISLAND_MAX_PX, not cut by the frame, lying 1..EDGE_PX below the top
    silhouette where that silhouette is the roof (top pixel's surface z >= ROOF_Z_MIN) - glass seen through a slit at
    the roof edge, cut off from every window.  Glass that IS the outline (high views see the windscreen over the
    header) and islands under a mirror or wiper outline are not roof-edge slivers."""
    from collections import deque
    h, w = gl.shape; lab = np.zeros(gl.shape, np.int32); top = np.where(obj.any(0), obj.argmax(0), h); out = []
    for r0, c0 in zip(*np.nonzero(gl)):
        if lab[r0, c0]: continue
        lab[r0, c0] = len(out) + 1; dq = deque([(r0, c0)]); px = []
        while dq:
            r, c = dq.popleft(); px.append((r, c))
            if len(px) > GL['island_max_px']: break
            for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= rr < h and 0 <= cc < w and gl[rr, cc] and not lab[rr, cc]: lab[rr, cc] = lab[r0, c0]; dq.append((rr, cc))
        if dq or len(px) > GL['island_max_px']:  # a window: label the rest and move on
            while dq:
                r, c = dq.popleft()
                for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                    if 0 <= rr < h and 0 <= cc < w and gl[rr, cc] and not lab[rr, cc]: lab[rr, cc] = -1; dq.append((rr, cc))
            out.append(None); continue
        px = np.array(px)
        dt = px[:, 0] - top[px[:, 1]]; k = int(dt.argmin())
        if px[:, 0].min() == 0 or px[:, 0].max() == h - 1 or px[:, 1].min() == 0 or px[:, 1].max() == w - 1 or \
                not 1 <= dt.min() <= GL['edge_px']: out.append(None); continue
        hit = ray_hit(S, cam, w, h, top[px[k, 1]], px[k, 1])
        if not hit[0] or hit[1].z < GL['roof_z_min']: out.append(None); continue
        out.append(px)
    return [p for p in out if p is not None]


def pixel_faces(S, cam, w, h, px, ob, bvh):
    """faces of OB that are the first surface anywhere in each pixel, plus faces coincident there (the mirror seam
    has two coplanar halves; the renderer may show either)"""
    dg = bpy.context.evaluated_depsgraph_get(); S.render.resolution_x = w; S.render.resolution_y = h
    tr, br, bl, tl = [cam.matrix_world @ v for v in cam.data.view_frame(scene=S)]; o = cam.matrix_world.translation
    out = set()
    for r, c in px:
        for dr, dc in ((0, 0), (-.4, -.4), (-.4, .4), (.4, -.4), (.4, .4)):  # the whole pixel, not just its centre
            p = tl + (tr - tl) * ((c + 0.5 + dc) / w) + (bl - tl) * ((r + 0.5 + dr) / h)
            ok, loc, _, fi, hit, _ = S.ray_cast(dg, o, (p - o).normalized())
            if ok and hit.name == ob.name: out |= {f for *_, f, _ in bvh.find_nearest_range(ob.matrix_world.inverted() @ loc, GL['coincident'])} | {fi}
    return out


def sliver(S, cams, scratch):
    """recolour, GLASS -> COVER, only the glass faces seen through the roof-edge slits at the cameras: the glass edge
    moves inboard by one face (~0.1 mm) at those spots; no vertex moves"""
    ob = bpy.data.objects[GL['object']]; me = ob.data
    gi = [i for i, m in enumerate(me.materials) if m.name == GL['glass']][0]
    ci = [i for i, m in enumerate(me.materials) if m.name == GL['cover']][0]
    seal = KDTree(len(me.polygons))
    for p in me.polygons:
        if p.material_index == ci: seal.insert(p.center, p.index)
    seal.balance(); done = set()
    bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    near = lambda f: seal.find(me.polygons[f].center)[2] <= GL['max_seal_dist']  # glass edge faces only
    for _ in range(GL['passes']):
        new = set()
        for n, c, ww, hh in cams:
            w = GL['width']; h = round(w * hh / ww); obj, gl = glass_render(S, c, w, h, scratch)
            for px in islands(S, c, obj, gl): new |= {f for f in pixel_faces(S, c, w, h, px, ob, bvh) if me.polygons[f].material_index == gi and near(f)}
        if not new: break
        for f in new: me.polygons[f].material_index = ci
        me.update(); done |= new
    area = [me.polygons[f].area for f in done]
    return dict(faces=sorted(done), max_face_area=round(max(area), 4) if area else 0.0)


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] != 'build': raise SystemExit(__doc__)
    out = Path(a[1]).resolve(); mode = a[2]
    S = bpy.context.scene; body = bpy.data.objects['body']; me = body.data
    if body.modifiers: raise SystemExit('body has modifiers')
    scratch = out.with_suffix('.scratch.png')
    keep = dict(ft=S.render.film_transparent, cm=S.render.image_settings.color_mode, rx=S.render.resolution_x,
                ry=S.render.resolution_y, fp=S.render.filepath, cam=S.camera, aa=S.display.render_aa)
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
    S.render.resolution_percentage = 100; S.render.film_transparent = True; S.display.render_aa = '16'
    cams = cameras(S); camd = {n: c for n, c, _, _ in cams}
    binds = [(mk, mk.camera) for mk in S.timeline_markers]
    for mk, _ in binds: mk.camera = None  # a camera-bound marker overrides S.camera at render time

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    co0 = {o.name: verts(o.data) for o in meshes}
    topo0 = {o.name: topo(o.data) for o in meshes}
    _, floor0, paint0, lip0 = classify(me)
    ov0 = overlaps(me)
    bg0 = {n: render_alpha(S, c, w, round(w * hh / ww), scratch) < 0.5 for n, c, ww, hh in cams for w in [1440]}
    gw = GL['width']; gb0 = {n: glass_render(S, c, gw, round(gw * hh / ww), scratch) for n, c, ww, hh in cams}
    tub = bpy.data.objects[GL['object']].data
    mat0 = {o.name: matidx(o.data) for o in meshes}
    if mode not in MODES: raise SystemExit('unknown mode ' + mode)
    info = {}
    if mode in ('notch', 'cand', 'ctl_crown', 'ctl_spike', 'ctl_open', 'ctl_see'): info = fill(me)
    elif mode == 'ctl_half': info = fill(me, 0.5)
    if mode in ('sliver', 'cand', 'ctl_dot'): info['sliver'] = sliver(S, cams, scratch)
    if mode == 'ctl_dot':  # one glass face in the middle of the windscreen recoloured: a dark dot, not an edge move
        c0 = Vector(GL['ctl_dot_point']); gi = [i for i, m in enumerate(tub.materials) if m.name == GL['glass']][0]
        f = min((p for p in tub.polygons if p.material_index == gi), key=lambda p: (p.center - c0).length)
        f.material_index = [i for i, m in enumerate(tub.materials) if m.name == GL['cover']][0]; tub.update()
    co = verts(me)
    if mode == 'ctl_crown':
        z = paint0 & ~lip0 & in_zone(co) & (np.abs(co[:, 1]) < 3); co[z, 2] += 0.01
        me.vertices.foreach_set('co', co.astype(np.float32).ravel()); me.update()
    if mode == 'ctl_spike':  # a filled floor vertex of the side groove pushed 1 mm down, through the 0.9 mm roof shell
        q = np.where(floor0 & (co[:, 1] > 11.9))[0]
        i = q[np.argmin(np.abs(co[q, 0]))]
        me.vertices[int(i)].co = Vector((co[i, 0], co[i, 1], co[i, 2] - 1.0)); me.update()
    if mode == 'ctl_open':
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        fl = np.where(floor0)[0]; v = bm.verts; v.ensure_lookup_table()
        f = next(f for f in v[int(fl[len(fl) // 2])].link_faces)
        bmesh.ops.delete(bm, geom=[f], context='FACES_ONLY'); bm.to_mesh(me); bm.free(); me.update()
    if mode == 'ctl_see':
        bpy.data.objects['tub'].hide_render = True

    g = {}
    # zero motion outside the zone and of every paint vertex
    mv_out = 0; mv_paint = 0; mv_floor = 0
    for o in meshes:
        c1 = verts(o.data)
        if len(c1) != len(co0[o.name]): mv_out += 10 ** 9; continue
        d = np.abs(c1 - co0[o.name]).max(axis=1) > 0
        if o is body:
            mv_out += int((d & ~in_zone(co0[o.name])).sum()); mv_paint += int((d & paint0 & ~lip0).sum())
            mv_floor += int((d & floor0).sum())
            lipd = np.abs(verts(o.data)[:, 2] - co0[o.name][:, 2])[lip0]; mv_lip = float(lipd.max()) if len(lipd) else 0.0
        else: mv_out += int(d.sum())
    g['outside_zero'] = dict(moved=mv_out, ok=mv_out == 0)
    g['crown_zero'] = dict(paint_moved=mv_paint, floor_moved=mv_floor, lip_max_dz=round(mv_lip, 5),
                          ok=mv_paint == 0 and mv_out == 0 and mv_lip <= FIT['max_lip_move'])
    t1 = {o.name: topo(o.data) for o in meshes}
    bad = {n: [topo0[n], t1[n]] for n in t1 if (t1[n]['open'], t1[n]['nonmanifold']) != (topo0[n]['open'], topo0[n]['nonmanifold'])}
    g['topology'] = dict(changed=bad, ok=not bad)
    ov1 = overlaps(me); g['overlaps'] = dict(base=ov0, now=ov1, ok=ov1 <= ov0)
    tb = scan_break(body_bvh(body)); tb['ok'] = tb['max_break_deg'] <= SC['max_break_deg']; g['tangent'] = tb
    sil = {}
    for n in SIL['cameras']:
        c = camd[n]; ww = SIL['width']
        hh = round(ww * (893 / 1440 if n.startswith('marker') else json.loads((CAMS / (n + '.json')).read_text())['height'] /
                         json.loads((CAMS / (n + '.json')).read_text())['width']))
        al = render_alpha(S, c, ww, hh, scratch); d, at, cols = silhouette_dip(S, c, al)
        sil[n] = dict(dip_px=d, col=at, bands=cols)
    g['silhouette'] = dict(per_camera=sil, max_dip_px=max(v['dip_px'] for v in sil.values()), ok=all(v['dip_px'] <= SIL['max_dip_px'] for v in sil.values()))
    nb = {}; nbxy = {}; edge = {}
    for n, c, ww, hh in cams:
        b1 = render_alpha(S, c, 1440, round(1440 * hh / ww), scratch) < 0.5
        new_ = b1 & ~bg0[n]; holes = new_ & ~outer(b1)
        nb[n] = int(holes.sum()); edge[n] = int((new_ & ~holes).sum())
        if new_.any(): nbxy[n] = np.argwhere(new_)[:5].tolist()
    g['background'] = dict(new_bg_px=nb, total=sum(nb.values()), silhouette_edge_px=edge, edge_total=sum(edge.values()),
                           first_new=nbxy, ok=sum(nb.values()) == 0)
    fs = set(info.get('sliver', {}).get('faces', []))
    mch = {o.name: (np.nonzero(matidx(o.data) != mat0[o.name])[0] if len(o.data.polygons) == len(mat0[o.name])
                    else np.arange(len(o.data.polygons))) for o in meshes}  # a face count change counts as all changed
    mout = sum(len(v) for k, v in mch.items() if k != GL['object']) + len(set(mch[GL['object']].tolist()) - fs)
    g['outside_zero']['materials_changed_outside_sliver_faces'] = mout
    g['outside_zero']['ok'] = g['outside_zero']['ok'] and (mout == 0 or mode == 'ctl_dot')
    isl = {}; spill = {}; moved = {}
    for n, c, ww, hh in cams:
        w = GL['width']; h = round(w * hh / ww); obj, gl = glass_render(S, c, w, h, scratch)
        k = islands(S, c, obj, gl)
        if k: isl[n] = [[int(p[:, 1].mean()), int(p[:, 0].mean()), len(p)] for p in k]
        o0, g0 = gb0[n]; lost = g0 & ~gl; moved[n] = int(lost.sum())
        ng = np.pad(~g0, 1)  # an edge move: each lost glass pixel touches a non-glass pixel of the base
        edge = ng[:-2, 1:-1] | ng[2:, 1:-1] | ng[1:-1, :-2] | ng[1:-1, 2:]
        sp = lost & ~edge
        if sp.any(): spill[n] = int(sp.sum())
    gi_ = {n: v for n, v in isl.items() if n in GL['gate_cameras']}
    g['sliver'] = dict(islands=gi_, total_px=sum(v[2] for l in gi_.values() for v in l), ok=not gi_,
                       other_cameras=dict((n, v) for n, v in isl.items() if n not in GL['gate_cameras']))
    g['glass_edge'] = dict(glass_px_lost=moved, lost_total=sum(moved.values()), interior_px=spill, ok=not spill)
    if scratch.exists(): scratch.unlink()
    for o in bpy.data.objects:
        if o.name.startswith('p19_'): bpy.data.objects.remove(o)
    bpy.data.objects['tub'].hide_render = False if mode != 'ctl_see' else True
    S.render.film_transparent = keep['ft']; S.render.image_settings.color_mode = keep['cm']
    S.render.resolution_x = keep['rx']; S.render.resolution_y = keep['ry']; S.render.filepath = keep['fp']
    S.camera = keep['cam']; S.display.render_aa = keep['aa']
    for mk, c in binds: mk.camera = c
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    want = CONTROLS.get(mode)
    need = COMMON + sum((FLAG_GATES[f] for f in FLAG_GATES if mode in (f, 'cand')), [])
    res = dict(mode=mode, fill=info, gates=g, required=need, failed=[k for k in need if not g[k]['ok']],
               failed_any=[k for k, v in g.items() if not v['ok']])
    if want: res['control'] = dict(must_fail=want, ok=all(not g[k]['ok'] for k in want))
    out.with_suffix('.gates.json').write_text(json.dumps(res, indent=1))
    for k, v in g.items(): print('GATE %-13s %s %s' % (k, 'PASS' if v['ok'] else 'FAIL', {kk: vv for kk, vv in v.items() if kk not in ('ok', 'per_camera', 'new_bg_px')}))
    if want:
        print('CONTROL %s must fail %s -> %s' % (mode, want, 'OK' if res['control']['ok'] else 'NOT FAILING'))
        if not res['control']['ok']: sys.exit(1)
    elif res['failed']: sys.exit(1)


main()
