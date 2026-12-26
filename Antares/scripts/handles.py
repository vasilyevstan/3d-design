"""Door-handle relief (R48 "detail of the surfaces", critic R51-03): the black handles read as a proud lever.

    Blender -b BASE.blend --python-exit-code 1 -P handles.py -- build OUT.blend <flag>
    Blender -b X.blend    --python-exit-code 1 -P handles.py -- render OUTDIR TAG [VIEW ...]
    Blender -b X.blend    --python-exit-code 1 -P handles.py -- project OUTDIR      (handle boxes in each view, px)

Flags (base = unchanged copy, gated):
  relief  handle_front / handle_rear are rebuilt, each island as a lever unioned onto a near-flush escutcheon plate:
          same footprint (+-5 %) and position.  The lever (rounded box, lever{} in handles.json) stands PROUD mm off a
          smooth quadratic fit of the skin; its rounded top edge catches a thin highlight (`Handle gloss`, a glossier
          copy of the handles' black `Graphite`), its lower edge leaves a dark gap over the plate (`Seal tube`, black).
          No lighter surround ring.  Only the two handle objects (and the new handle material) change.
Controls, each must fail its gate: ctl_flat (the current handles -> proud), ctl_big (relief, footprint +20 % ->
  footprint), ctl_body (relief in the body colour `Matte` -> black), ctl_hole (relief, mirror hidden -> new_bg),
  ctl_spill (relief, wheel colour changed -> diff), ctl_move (relief, one mirror vertex moved -> outside),
  ctl_open (relief, one handle face deleted -> topology), ctl_cross (lever and plate overlapping, not unioned -> self_x).
Gates: proud (independent ray probe: handle surface off the skin, max over z, min over 5 columns at the centre +-1 mm,
  >= 0.8 mm, both handles, both sides), footprint (island length, height and centre within 5 %), black (median luma
  and green excess of the lever pixels at the photo cameras inside the base handle's p5-p95), new_bg (no new
  background pixel at any of 15 cameras), diff (no changed pixel outside the dilated handle masks), outside (no vertex
  of any other object moves), topology (handles closed and manifold), self_x (no new self-crossing triangle pairs).
Inputs come only from the repository (ref/cameras/*.json, ref/handles.json); OUT.gates.json is written per run.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import bpy
import bmesh
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree

REF = Path(__file__).resolve().parents[1] / 'agents' / 'ref'
HANDLES = ('handle_front', 'handle_rear')
MARKERS = ((1, 'c01'), (2, 'c02'), (3, 'c03'), (9, 'c09'), (10, 'c10'), (11, 'c11'))
PHOTO_VIEWS = ('photo-side', 'photo-rear-left', 'photo-rear-right', 'photo-front')
# 1:1 close-ups (location, target, lens, w, h); the left side faces -y
CLOSE = {
    'hF': ((-3.1, -75.0, 27.0), (-3.1, -27.4, 24.0), 300, 1200, 800),
    'hR': ((29.35, -75.0, 28.0), (29.35, -27.6, 25.15), 300, 1200, 800),
    'hFq': ((-28.0, -70.0, 31.0), (-3.1, -27.4, 24.0), 300, 1200, 800),
    'hRq': ((55.0, -70.0, 31.0), (29.35, -27.6, 25.15), 300, 1200, 800),
    'hFr': ((-3.1, 75.0, 27.0), (-3.1, 27.4, 24.0), 300, 1200, 800),
}


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dtype=dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(-1, k) if k > 1 else a


def verts(o):
    return arr(o.data, 'vertices', 'co', len(o.data.vertices), k=3)


def ref():
    return json.loads((REF / 'handles.json').read_text())


# ---------------------------------------------------------------- cameras and renders
def photo_camera(name, max_w=None):
    j = json.loads((REF / 'cameras' / f'{name}.json').read_text())
    cd = bpy.data.cameras.new(name); co = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(co)
    co.matrix_world = Matrix.Translation(Vector(j['location'])) @ Quaternion(j['rotation_quat_wxyz']).to_matrix().to_4x4()
    cd.type = j.get('type', 'PERSP'); cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36.0
    cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
    cd.shift_x = j.get('shift_x') or 0.0; cd.shift_y = j.get('shift_y') or 0.0
    cd.clip_start = 5; cd.clip_end = 3000
    w = j['width'] if not max_w else min(j['width'], max_w); h = round(j['height'] * w / j['width'])
    return co, w, h


def close_camera(name):
    loc, tgt, lens, w, h = CLOSE[name]
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); bpy.context.scene.collection.objects.link(c)
    c.location = loc; c.rotation_mode = 'QUATERNION'
    c.rotation_quaternion = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
    c.data.lens = lens; c.data.sensor_width = 36; c.data.clip_start = 1; c.data.clip_end = 3000
    return c, w, h


def all_views():
    return [n for _, n in MARKERS] + list(PHOTO_VIEWS) + list(CLOSE)


class View:
    """Context manager: scene camera + resolution set for one named view; markers detached meanwhile."""

    def __init__(self, nm):
        self.nm = nm

    def __enter__(self):
        sc = bpy.context.scene; self.sc = sc
        self.keep = (sc.render.resolution_x, sc.render.resolution_y, sc.camera, sc.frame_current)
        mk = {m.frame: m.camera for m in sc.timeline_markers}
        self.saved = [(m.name, m.frame, m.camera) for m in sc.timeline_markers]
        for m in list(sc.timeline_markers):   # camera-bound markers would override sc.camera
            sc.timeline_markers.remove(m)
        self.made = None
        fr = dict((n, f) for f, n in MARKERS)
        w0, h0 = self.keep[:2]
        if self.nm in fr:
            c, w, h = mk[fr[self.nm]], 1440, round(h0 * 1440 / w0)
        elif self.nm in PHOTO_VIEWS:
            c, w, h = photo_camera(self.nm); self.made = c
        else:
            c, w, h = close_camera(self.nm); self.made = c
        sc.camera = c; sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
        self.cam, self.w, self.h = c, w, h
        return self

    def px(self, v):
        from bpy_extras.object_utils import world_to_camera_view
        q = world_to_camera_view(self.sc, self.cam, Vector(v)); return q.x * self.w, (1 - q.y) * self.h

    def __exit__(self, *a):
        sc = self.sc
        sc.render.resolution_x, sc.render.resolution_y, sc.camera = self.keep[:3]; sc.frame_set(self.keep[3])
        if self.made is not None:
            d = self.made.data; bpy.data.objects.remove(self.made, do_unlink=True); bpy.data.cameras.remove(d)
        for name, f, c in self.saved:
            m = sc.timeline_markers.new(name, frame=f); m.camera = c


def cmd_render(outdir, tag, views=None, alpha=False):
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = bool(alpha); sc.render.image_settings.color_mode = 'RGBA' if alpha else 'RGB'
    try:
        for nm in views or all_views():
            with View(nm):
                sc.render.filepath = f'{outdir}/{tag}_{nm}.png'; bpy.ops.render.render(write_still=True)
            print('RENDERED', tag, nm, flush=True)
    finally:
        sc.render.film_transparent = False; sc.render.image_settings.color_mode = 'RGB'


def cmd_mask(outdir, tag, views, colour_of):
    """Flat-lit object-ID render: colour_of(obj, slot material name) -> RGB or None (black); background transparent."""
    sc = bpy.context.scene; sh = sc.display.shading
    keep = dict(light=sh.light, color_type=sh.color_type, show_cavity=sh.show_cavity, show_shadows=sh.show_shadows,
                show_specular_highlight=sh.show_specular_highlight, show_object_outline=sh.show_object_outline)
    vt = sc.view_settings.view_transform
    swaps = []
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        for s in o.material_slots:
            col = colour_of(o, s.material.name if s.material else '') or (0, 0, 0)
            m = bpy.data.materials.new('_mask'); m.diffuse_color = (*col, 1.0)
            swaps.append((s, s.link, s.material, m)); s.link = 'OBJECT'; s.material = m
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_cavity = sh.show_shadows = False
    sh.show_specular_highlight = sh.show_object_outline = False
    sc.view_settings.view_transform = 'Standard'
    try:
        cmd_render(outdir, tag, views, alpha=True)
    finally:
        for s, link, mat, m in reversed(swaps):
            s.material = None; s.link = link
            if link == 'OBJECT':
                s.material = mat
        for m in {sw[3] for sw in swaps}:
            bpy.data.materials.remove(m)
        for k, v in keep.items():
            setattr(sh, k, v)
        sc.view_settings.view_transform = vt


def handle_colour(o, mat=''):
    """Mask codes: lever (or any handle face not in the escutcheon material) red = front, green = rear;
    escutcheon plate blue."""
    if o.name in HANDLES and mat == ref()['lever']['mat_plate']:
        return (0, 0, 1)
    return {'handle_front': (1, 0, 0), 'handle_rear': (0, 1, 0)}.get(o.name)


def handle_boxes(views):
    """Projected pixel box (x0, y0, x1, y1) of every handle island (front/rear x L/R) in each view."""
    out = {}
    for nm in views:
        with View(nm) as V:
            r = {}
            for n in HANDLES:
                p = verts(bpy.data.objects[n])
                for s, side in ((-1, 'L'), (1, 'R')):
                    q = p[s * p[:, 1] > 0]; uv = np.array([V.px(v) for v in q])
                    r[f'{n[7]}{side}'] = [round(float(x), 1) for x in (*uv.min(0), *uv.max(0))]
            out[nm] = dict(boxes=r, w=V.w, h=V.h)
    return out


# ---------------------------------------------------------------- images
def load_px(path):
    """8-bit PNG -> (H, W, 4) float 0..1 in stored (sRGB) values, row 0 at the top."""
    im = bpy.data.images.load(str(path)); w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im); return a


def luma(a):
    return 255.0 * (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])


def chroma(a):
    """Green excess G - (R + B) / 2 in 0-255: the body paint is dark green, a black handle is neutral."""
    return 255.0 * (a[..., 1] - 0.5 * (a[..., 0] + a[..., 2]))


def code_mask(m, code):
    return np.all((m[..., :3] > 0.5) == np.array(code, bool), axis=-1) & (m[..., 3] > 0.5)


def erode(m, k=1):
    o = m.copy()
    for _ in range(k):
        o[1:-1, 1:-1] &= m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]
        o[0, :] = o[-1, :] = o[:, 0] = o[:, -1] = False; m = o.copy()
    return o


def dilate(m, k=1):
    o = m.copy()
    for _ in range(k):
        n = o.copy()
        n[1:, :] |= o[:-1, :]; n[:-1, :] |= o[1:, :]; n[:, 1:] |= o[:, :-1]; n[:, :-1] |= o[:, 1:]
        o = n
    return o


# ---------------------------------------------------------------- geometry


def skin_point(body, x, z, s):
    ok, loc, nr, _ = body.ray_cast(Vector((x, s * 40.0, z)), Vector((0, -s, 0)))
    if not ok:
        raise RuntimeError(f'no skin at x {x:.3f} z {z:.3f} side {s}')
    return np.array(loc), np.array(nr)


def box_lattice(half, n):
    """Closed quad surface of an axis box (half extents, cells per axis): vertices and quads."""
    nu, nv, nw = n
    idx = {}; V = []
    def vid(i, j, k):
        key = (i, j, k)
        if key not in idx:
            idx[key] = len(V)
            V.append((-half[0] + 2 * half[0] * i / nu, -half[1] + 2 * half[1] * j / nv, -half[2] + 2 * half[2] * k / nw))
        return idx[key]
    F = []
    for i in range(nu):
        for j in range(nv):
            F.append((vid(i, j, 0), vid(i, j + 1, 0), vid(i + 1, j + 1, 0), vid(i + 1, j, 0)))
            F.append((vid(i, j, nw), vid(i + 1, j, nw), vid(i + 1, j + 1, nw), vid(i, j + 1, nw)))
    for i in range(nu):
        for k in range(nw):
            F.append((vid(i, 0, k), vid(i + 1, 0, k), vid(i + 1, 0, k + 1), vid(i, 0, k + 1)))
            F.append((vid(i, nv, k), vid(i, nv, k + 1), vid(i + 1, nv, k + 1), vid(i + 1, nv, k)))
    for j in range(nv):
        for k in range(nw):
            F.append((vid(0, j, k), vid(0, j, k + 1), vid(0, j + 1, k + 1), vid(0, j + 1, k)))
            F.append((vid(nu, j, k), vid(nu, j + 1, k), vid(nu, j + 1, k + 1), vid(nu, j, k + 1)))
    return np.array(V), F


def rounded_box(half, r_lo, r_hi, spacing):
    """Box with rounded edges: the Minkowski sum of a box with eight ellipsoid octants, radii r_lo on the -u/-v/-w
    side and r_hi on the +u/+v/+w side of each axis (C1 where the octants meet). half = half extents (u, v, w)."""
    half = np.asarray(half, float); lo = np.asarray(r_lo, float); hi = np.asarray(r_hi, float)
    n = [max(4, int(math.ceil(2 * h / spacing))) for h in half]
    V, F = box_lattice(half, n)
    q = np.clip(V, -half + lo, half - hi); d = V - q
    rad = np.where(d > 0, hi, lo); ds = d / rad
    L = np.linalg.norm(ds, axis=1, keepdims=True); e = np.where(L > 1e-12, ds / np.maximum(L, 1e-12), 0)
    return q + e * rad, F


def handle_part(body, fp, s, part, P, grow=1.0):
    """One part ('lever' or 'plate') of one handle island, mapped onto the skin: world = S(x, z) + n * w."""
    x0, x1, z0, z1 = fp
    xc = 0.5 * (x0 + x1)
    if part == 'plate':
        hu, hv = 0.5 * (x1 - x0), 0.5 * (z1 - z0); zc = 0.5 * (z0 + z1)
        wlo, whi = -P['plate_embed'], P['plate_proud']
        r_lo = r_hi = (P['plate_corner'], P['plate_corner'], P['plate_proud'])
    else:
        hu = 0.5 * (x1 - x0) - P['end_inset']; hv = 0.5 * (P['bottom'] - P['top']); zc = z1 - 0.5 * (P['top'] + P['bottom'])
        wlo, whi = -P['embed'], P['proud']
        r_lo = (P['r_end'], P['r_bottom'], P['r_face'])         # -u (fore end), -v (bottom edge), -w (embedded back)
        r_hi = (P['r_end'], P['r_top'], P['r_face'])            # +u, +v (top edge), +w (outer face)
    hu *= grow; hv *= grow
    zc = 0.5 * (z0 + z1) + (zc - 0.5 * (z0 + z1)) * grow
    hw = 0.5 * (whi - wlo); wc = 0.5 * (whi + wlo)
    V, F = rounded_box((hu, hv, hw), r_lo, r_hi, P['spacing'])
    nbar = mean_normal(body, fp, s)
    out = np.empty_like(V)
    if part == 'lever':                 # the lever's faces follow a smooth quadratic fit of the skin, not its facets
        c = skin_fit(body, fp, s)
        X = xc + V[:, 0]; Z = zc + V[:, 1]
        out[:] = np.stack([X, quad(c, X, Z), Z], axis=1) + nbar * (wc + V[:, 2:3])
        return out, F
    for i, (u, v, w) in enumerate(V):
        S, _ = skin_point(body, xc + u, zc + v, s)
        out[i] = S + nbar * (wc + w)
    return out, F


_FIT = {}


def quad(c, x, z):
    return c[0] + c[1] * x + c[2] * z + c[3] * x * x + c[4] * x * z + c[5] * z * z


def skin_fit(body, fp, s):
    """Least-squares quadratic y(x, z) of the skin over the footprint (+0.3 mm margin); returns coefficients."""
    key = (tuple(fp), s)
    if key not in _FIT:
        x0, x1, z0, z1 = fp
        pts = np.array([skin_point(body, x, z, s)[0] for x in np.linspace(x0 - 0.3, x1 + 0.3, 25)
                        for z in np.linspace(z0 - 0.3, z1 + 0.3, 11)])
        A = np.stack([np.ones(len(pts)), pts[:, 0], pts[:, 2], pts[:, 0] ** 2, pts[:, 0] * pts[:, 2], pts[:, 2] ** 2], 1)
        c = np.linalg.lstsq(A, pts[:, 1], rcond=None)[0]
        res = pts[:, 1] - A @ c
        _FIT[key] = c; print(f'SKINFIT {fp} side {s} rms {np.sqrt(np.mean(res**2)):.4f} max {np.abs(res).max():.4f}', flush=True)
    return _FIT[key]


_NBAR = {}


def mean_normal(body, fp, s):
    key = (tuple(fp), s)
    if key not in _NBAR:
        x0, x1, z0, z1 = fp
        ns = [skin_point(body, x, z, s)[1] for x in np.linspace(x0, x1, 9) for z in np.linspace(z0, z1, 5)]
        n = np.mean(ns, axis=0); _NBAR[key] = n / np.linalg.norm(n)
    return _NBAR[key]


def to_object(name, V, F, mat, mats=()):
    me = bpy.data.meshes.new(name)
    for m in mats:
        me.materials.append(m)
    me.from_pydata(V.tolist(), [], [list(f) for f in F]); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.material_index = mat
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def union(a, b):
    m = a.modifiers.new('u', 'BOOLEAN'); m.operation = 'UNION'; m.solver = 'EXACT'; m.object = b
    m.material_mode = 'INDEX'
    dg = bpy.context.evaluated_depsgraph_get(); ev = a.evaluated_get(dg)
    bm = bmesh.new(); bm.from_mesh(ev.to_mesh()); ev.to_mesh_clear()
    return bm


def material(name):
    """An existing material, or one defined in handles.json 'materials' (a copy of a base material with new
    workbench roughness / specular; colour stays the base's black)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    d = ref()['materials'][name]
    m = bpy.data.materials[d['base']].copy(); m.name = name
    m.roughness = d['roughness']; m.specular_intensity = d['specular']
    return m


def build_handles(P, mode='relief', grow=1.0, mat=None):
    """Rebuild handle_front / handle_rear (both sides) as lever + escutcheon. mode 'relief' unions them (one closed
    manifold per side); 'cross' leaves the two islands overlapping (control)."""
    body = bpy.data.objects['body']; R = ref()
    info = {}
    for n in HANDLES:
        fp = R['footprint'][n]; parts = []
        hm = bpy.data.objects[n].data
        def slot(name):
            names = [m.name if m else None for m in hm.materials]
            if name not in names:
                hm.materials.append(material(name)); names.append(name)
            return names.index(name)
        if mat is None:
            m_lever, m_plate = slot(P.get('mat_lever', 'Graphite')), slot(P.get('mat_plate', 'Shadow'))
        else:
            m_lever = m_plate = slot(mat)
        for s in (-1, 1):
            lv, lf = handle_part(body, fp, s, 'lever', P, grow)
            pv, pf = handle_part(body, fp, s, 'plate', P, grow)
            ol = to_object('_lever', lv, lf, m_lever, hm.materials)
            op = to_object('_plate', pv, pf, m_plate, hm.materials)
            if mode == 'relief':
                bm = union(op, ol)
            else:
                bm = bmesh.new(); bm.from_mesh(op.data); bm.from_mesh(ol.data)
            for o in (ol, op):
                me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
            parts.append(bm)
        o = bpy.data.objects[n]; bm = parts[0]
        tmp = bpy.data.meshes.new('_tmp'); parts[1].to_mesh(tmp); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        parts[1].free()
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
        bm.to_mesh(o.data); bm.free(); o.data.update()
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.set_sharp_from_angle(angle=math.radians(P.get('sharp_deg', 40)))
        info[n] = dict(verts=len(o.data.vertices), faces=len(o.data.polygons),
                       nbar={s: [round(float(x), 4) for x in mean_normal(body, fp, s)] for s in (-1, 1)})
    return info


# ---------------------------------------------------------------- gates
BLACK_VIEWS = ('photo-side', 'photo-rear-left', 'photo-front')     # photo cameras with handles >= 50 px


def topo(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    r = (sum(e.is_boundary for e in bm.edges), sum(not e.is_manifold for e in bm.edges)); bm.free(); return r


def selfx(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:])
    t = BVHTree.FromBMesh(bm, epsilon=0.0); vs = [set(v.index for v in f.verts) for f in bm.faces]
    n = sum(1 for a, b in t.overlap(t) if a < b and not (vs[a] & vs[b])); bm.free(); return n


def islands(o):
    """Bounding box (x0, x1, z0, z1) of each side's island of a handle (side -1 = left / -y)."""
    p = verts(o)
    return {s: [float(p[s * p[:, 1] > 0, 0].min()), float(p[s * p[:, 1] > 0, 0].max()),
                float(p[s * p[:, 1] > 0, 2].min()), float(p[s * p[:, 1] > 0, 2].max())] for s in (-1, 1)}


def probe_proud(fp):
    """Independent probe: rays along -+y onto the handle mesh and onto the body; the handle's standing height off
    the skin is max over z on a column, min over 5 columns at the centre +-1 mm.  Returns {name: {side: mm}}."""
    body = bpy.data.objects['body']; out = {}
    for n in HANDLES:
        o = bpy.data.objects[n]; bm = bmesh.new(); bm.from_mesh(o.data); t = BVHTree.FromBMesh(bm); bm.free()
        x0, x1, z0, z1 = fp[n]; xc = 0.5 * (x0 + x1); out[n] = {}
        for s in (-1, 1):
            cols = []
            for x in np.linspace(xc - 1, xc + 1, 5):
                best = 0.0
                for z in np.linspace(z0, z1, 61):
                    hit = t.ray_cast(Vector((x, s * 40.0, z)), Vector((0, -s, 0)))
                    if hit[0] is None:
                        continue
                    ok, loc, _, _ = body.ray_cast(Vector((x, s * 40.0, z)), Vector((0, -s, 0)))
                    if ok:
                        best = max(best, s * (hit[0].y - loc.y))
                cols.append(best)
            out[n][s] = round(float(min(cols)), 3)
    return out


def handle_pixels(d, tag, mtag, views):
    """Per view: (luma, chroma) of the lever pixels (handle mask without the escutcheon, eroded 1 px)."""
    r = {}
    for v in views:
        m = load_px(f'{d}/{mtag}_{v}.png'); a = load_px(f'{d}/{tag}_{v}.png')
        k = erode(code_mask(m, (1, 0, 0)) | code_mask(m, (0, 1, 0)), 1)
        r[v] = (luma(a)[k], chroma(a)[k])
    return r


def zones(d, tags, views, k):
    out = {}
    for v in views:
        z = None
        for t in tags:
            m = load_px(f'{d}/{t}_{v}.png')
            h = code_mask(m, (1, 0, 0)) | code_mask(m, (0, 1, 0)) | code_mask(m, (0, 0, 1))
            z = h if z is None else (z | h)
        out[v] = dilate(z, k)
    return out


def gate_line(name, label, value, need, ok):
    print(f'GATE {name:<10} {label:<9} {value} (need {need}) {"PASS" if ok else "FAIL"}', flush=True)
    return bool(ok)


FLAGS = ('base', 'relief', 'ctl_flat', 'ctl_big', 'ctl_body', 'ctl_hole', 'ctl_spill', 'ctl_move', 'ctl_open',
         'ctl_cross')
CONTROL_GATE = {'ctl_flat': 'proud', 'ctl_big': 'footprint', 'ctl_body': 'black', 'ctl_hole': 'new_bg',
                'ctl_spill': 'diff', 'ctl_move': 'outside', 'ctl_open': 'topology', 'ctl_cross': 'self_x'}


def cmd_build(out, flag):
    out = Path(out); d = str(out.parent / (out.stem + '_work')); Path(d).mkdir(exist_ok=True)
    R = ref(); GT = R['gate']; res = dict(flag=flag, input=Path(bpy.data.filepath).name, gates={}, info={})
    views = all_views()
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    v0 = {o.name: verts(o).copy() for o in objs if o.name not in HANDLES}
    isl0 = {n: islands(bpy.data.objects[n]) for n in HANDLES}
    t0 = {n: topo(bpy.data.objects[n]) for n in HANDLES}; x0 = {n: selfx(bpy.data.objects[n]) for n in HANDLES}
    cmd_render(d, 'in', views, alpha=True); cmd_mask(d, 'in_mask', views, handle_colour)
    # ---- apply
    P = dict(R['lever'])
    if flag in ('relief', 'ctl_hole', 'ctl_spill', 'ctl_move', 'ctl_open'):
        res['info']['build'] = build_handles(P)
    elif flag == 'ctl_big':       # footprint +20 %
        res['info']['build'] = build_handles(P, grow=1.2)
    elif flag == 'ctl_body':      # lever and plate in the body colour
        res['info']['build'] = build_handles(P, mat='Matte')
    elif flag == 'ctl_cross':     # lever and plate left as overlapping islands, not unioned
        res['info']['build'] = build_handles(P, mode='cross')
    if flag == 'ctl_hole':        # a part disappears -> background shows through
        bpy.data.objects['mirror'].hide_render = True
    if flag == 'ctl_spill':       # a change outside the handle zones
        bpy.data.materials['Wheel silver'].diffuse_color = (0.6, 0.62, 0.63, 1.0)
    if flag == 'ctl_move':        # one vertex of another object moved 0.05 mm
        o = bpy.data.objects['mirror']; p = verts(o); p[int(np.argmin(p[:, 2])), 1] += 0.05
        o.data.vertices.foreach_set('co', p.ravel()); o.data.update()
    if flag == 'ctl_open':        # one face of a handle deleted
        o = bpy.data.objects['handle_front']; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[len(bm.faces) // 2]], context='FACES_ONLY'); bm.to_mesh(o.data); bm.free()
        o.data.update()
    # ---- gates
    G = res['gates']
    pr = probe_proud(R['footprint']); res['info']['proud'] = pr
    pmin = min(v for n in pr for v in pr[n].values())
    G['proud'] = gate_line('proud', flag, f'min {pmin:.3f} mm {pr}', f'>= {GT["proud_min"]} mm', pmin >= GT['proud_min'])
    isl1 = {n: islands(bpy.data.objects[n]) for n in HANDLES}; worst = 0.0; fpd = {}
    for n in HANDLES:
        for s in (-1, 1):
            a, b = isl0[n][s], isl1[n][s]; L0, H0 = a[1] - a[0], a[3] - a[2]
            e = [abs((b[1] - b[0]) / L0 - 1), abs((b[3] - b[2]) / H0 - 1),
                 abs(0.5 * (b[0] + b[1] - a[0] - a[1])) / L0, abs(0.5 * (b[2] + b[3] - a[2] - a[3])) / H0]
            fpd[f'{n}{s:+d}'] = [round(x, 4) for x in e]; worst = max(worst, max(e))
    res['info']['footprint'] = dict(base=isl0, out=isl1, rel=fpd)
    G['footprint'] = gate_line('footprint', flag, f'worst {100 * worst:.1f} % (length, height, centre x, centre z)',
                               f'<= {100 * GT["footprint_tol"]:.0f} %', worst <= GT['footprint_tol'])
    moved = {}
    for o in objs:
        if o.name in HANDLES:
            continue
        p = verts(o); p0 = v0[o.name]
        if len(p) != len(p0) or np.abs(p - p0).max(initial=0) > 0:
            moved[o.name] = 'count' if len(p) != len(p0) else f'{int((np.abs(p - p0).max(1) > 0).sum())} verts'
    G['outside'] = gate_line('outside', flag, f'other objects moved: {moved or "none"}', 'none', not moved)
    t1 = {n: topo(bpy.data.objects[n]) for n in HANDLES}; x1 = {n: selfx(bpy.data.objects[n]) for n in HANDLES}
    G['topology'] = gate_line('topology', flag, f'(open, non-manifold) edges {t0} -> {t1}', '(0, 0)',
                              all(t1[n] == (0, 0) for n in HANDLES))
    G['self_x'] = gate_line('self_x', flag, f'crossing tri pairs {x0} -> {x1}', 'no new',
                            all(x1[n] <= x0[n] for n in HANDLES))
    res['info']['mesh'] = dict(topo=dict(base=t0, out=t1), selfx=dict(base=x0, out=x1),
                               faces={n: len(bpy.data.objects[n].data.polygons) for n in HANDLES})
    cmd_render(d, 'out', views, alpha=True); cmd_mask(d, 'out_mask', views, handle_colour)
    nb = {}
    for v in views:
        nb[v] = int(((load_px(f'{d}/in_{v}.png')[..., 3] >= 0.5) & (load_px(f'{d}/out_{v}.png')[..., 3] < 0.5)).sum())
    G['new_bg'] = gate_line('new_bg', flag, f'{sum(nb.values())} px over {len(views)} views', '0', sum(nb.values()) == 0)
    res['info']['new_bg'] = nb
    Z = zones(d, ('in_mask', 'out_mask'), views, GT['diff_dilate']); spill = {}
    for v in views:
        a = load_px(f'{d}/in_{v}.png'); b = load_px(f'{d}/out_{v}.png')
        ch = (np.abs(a - b).max(-1) * 255 > GT['diff_thr'])
        spill[v] = int((ch & ~Z[v]).sum())
    G['diff'] = gate_line('diff', flag, f'{sum(spill.values())} changed px outside the handle zones', '0',
                          sum(spill.values()) == 0)
    res['info']['diff_spill'] = spill
    hb = handle_pixels(d, 'in', 'in_mask', BLACK_VIEWS); ho = handle_pixels(d, 'out', 'out_mask', BLACK_VIEWS)
    oks = []; bl = {}
    for v in BLACK_VIEWS:
        lo_l, hi_l = np.percentile(hb[v][0], GT['luma_pct']); lo_c, hi_c = np.percentile(hb[v][1], GT['chroma_pct'])
        ml, mc = float(np.median(ho[v][0])), float(np.median(ho[v][1]))
        ok = bool(lo_l <= ml <= hi_l and lo_c <= mc <= hi_c); oks.append(ok)
        bl[v] = dict(luma=round(ml, 1), luma_range=[round(lo_l, 1), round(hi_l, 1)], chroma=round(mc, 2),
                     chroma_range=[round(lo_c, 2), round(hi_c, 2)], px=int(len(ho[v][0])), ok=ok)
        gate_line('black', v, f'median luma {ml:.1f} in base [{lo_l:.1f}, {hi_l:.1f}], green excess {mc:.2f} in '
                  f'[{lo_c:.2f}, {hi_c:.2f}]', 'both inside', ok)
    G['black'] = bool(all(oks)); res['info']['black'] = bl
    res['all_pass'] = bool(all(G.values()))
    if flag in CONTROL_GATE:
        want = CONTROL_GATE[flag]; valid = not G[want]
        print(f'CONTROL {flag} must fail {want}: {"VALID (fails)" if valid else "INVALID (passes)"}', flush=True)
        res['control'] = dict(gate=want, valid=bool(valid))
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True); print('SAVED', out, flush=True)
    out.with_suffix('.gates.json').write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)))
    print('ALL_PASS', res['all_pass'], flush=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'build' and len(a) == 3 and a[2] in FLAGS:
        cmd_build(a[1], a[2])
    elif a[0] == 'render':
        cmd_render(a[1], a[2], a[3:] or None)
    elif a[0] == 'mask':
        cmd_mask(a[1], a[2] + '_mask', a[3:] or None, handle_colour)
    elif a[0] == 'proto':      # proto OUT.blend [key=value ...]: build the relief with overridden lever numbers
        P = dict(ref()['lever']); P.update({k: (v if k.startswith('mat_') else float(v)) for k, v in (t.split('=') for t in a[2:])})
        print(json.dumps(build_handles(P)), flush=True); bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
    elif a[0] == 'project':
        Path(a[1]).mkdir(parents=True, exist_ok=True)
        (Path(a[1]) / 'boxes.json').write_text(json.dumps(handle_boxes(a[2:] or all_views()), indent=1))
    else:
        sys.exit(__doc__)
