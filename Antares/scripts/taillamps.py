"""Tail-lamp bands (S12a) and lower side-wrap edge (S12b) as material boundaries on the seated lenses.

    Blender -b COPY.blend --python-exit-code 1 -P taillamps.py -- build OUT.blend [a] [b] [ctl_uniform] [ctl_rigid]
    Blender -b COPY.blend --python-exit-code 1 -P taillamps.py -- mid OUT.blend [ctl_dividers] [ctl_wide] [ctl_bright] [ctl_leak]
            [ctl_nojunction] [ctl_notch] [ctl_redcurrent] [ctl_lilac] [ctl_speck]
    Blender -b MID.blend --python-exit-code 1 -P taillamps.py -- smoke OUT.blend [ctl_chrome] [ctl_lightall] [ctl_speck] [ctl_leak]

Writes OUT.blend and OUT.json (numbers and geometric gates). No existing vertex moves; new boundaries are exact
plane cuts (bmesh bisect) of the lens faces, so the lens silhouette, seat and topology class stay as they were.
Everything is measured from the loaded file, so it re-runs on later mains.

a: on `tail_lamp_p1_lens` and `tail_panel_p1_lens` the lower red / smoke boundary (measured, ~z 21.56) rises by
   RAISE, and one RIDGE-wide band of the new 'Lamp ridge' tone (a lighter, low-chroma smoke) sits on top of it,
   so the order down the lamp is red, smoke, ridge, red. The upper red boundary is not touched.
b: on both outer side faces of `tail_lamp_p1_lens` the forward edge of the lens colour moves rearward by SHIFT
   for z <= Z_FULL, easing (cosine) to zero at Z_ZERO; the strip takes the lens border 'Graphite'.
mid (S04, after a): on both lenses the middle tier becomes one smoky grey bar ('Lamp smoke mid'); the vertical
   Graphite dividers inside it take the same tone; the upper Graphite separator and the lower ridge band are cut to
   sep_upper_mm / sep_lower_mm (the lower one in the light 'Lamp sep light'). Plane cuts and face materials only.
   Numbers in agents/ref/taillamps-mid.json. Writes OUT.json with the geometric gates (dividers, separator widths,
   pinned vertices); the luma, column and diff-zone gates are measured on renders (see REVIEW.md).
mid v2: (1) the dark key between the inner and outer units is one straight strip on the lens reds' existing straight
   ends (junction.edge_mm), from z0_mm to z1_above_red_mm above the upper red, colour after plane cuts; (2) tier tone
   above the upper cut joins the upper separator on every face (no notch at the wrap-around outer end); (3) at the
   panel's inner corner fillet the light band is cut in fillet_strip_mm strips so it ends sep_lower_mm above the red;
   (4) both lenses use brighter copies of the reds ('<name> v2', sRGB x red.srgb_scale). Gates: junction_straight,
   separator_no_notch, upper_sep_full_length. Controls: ctl_nojunction (no key), ctl_notch (no (2)), ctl_redcurrent
   (the old reds).
mid v3: (1) the middle tier is a neutral blue-grey (smoke_mid_srgb), not lilac; (2) the base red under the brighter
   tier blocks is raised to red.v3_srgb (block step <= 8 luma) and the scattered single tier-red faces in the outer
   lower red (islands < red.speckle_area_max_mm2) take the surrounding red. Gate: red_no_speckle_islands. Controls:
   ctl_lilac (the v2 middle tone), ctl_speck (v2 reds: no (2)).
smoke (P37, after mid): (1) the light band under the middle tier on both lenses widens to smoke.strip_mm above the
   lower red (fillet strips as mid v2); (2) on block_lens (the outer unit) the middle tier becomes a darker smoke frame
   ('Lamp smoke frame') with a lighter inboard reflector block ('Lamp smoke block', block_w_mm from the junction key,
   from the strip to block_top_mm below the upper separator); the panel tier keeps the mid tone. Plane cuts and face
   materials only; numbers and photo measures in taillamps-mid.json "smoke". Gates: strip_width_geom,
   upper_sep_unchanged, dividers_none, colour_only_nothing_moved, open_nonmanifold_unchanged, block_two_islands,
   no_small_islands. Controls: ctl_chrome (0.6 mm over-bright strip), ctl_lightall (whole lamp tier in the block
   tone), ctl_speck (every speck_every-th frame face in the block tone), ctl_leak (bumper moved).
Controls (negative): ctl_uniform repaints the whole middle band in the ridge tone; ctl_rigid moves both lenses
   0.9 mm rearward as a rigid body instead of b.
"""
import bpy, bmesh, json, math, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

LENSES = ('tail_lamp_p1_lens', 'tail_panel_p1_lens')
RAISE, RIDGE = 0.28, 0.50
RIDGE_RGB = (46, 40, 42)            # sRGB 0-255; low chroma so palette segmentation reads it as not-red
SHIFT, Z_FULL, Z_ZERO = 0.75, 22.3, 25.0
SEAT_AIR = 0.05


def srgb(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def ridge_material():
    m = bpy.data.materials.get('Lamp ridge') or bpy.data.materials.new('Lamp ridge')
    m.diffuse_color = (*[srgb(c) for c in RIDGE_RGB], 1.0)
    m.roughness = bpy.data.materials['Lamp smoke'].roughness
    m.metallic = bpy.data.materials['Lamp smoke'].metallic
    return m


def slot(me, mat):
    for i, m in enumerate(me.materials):
        if m == mat: return i
    me.materials.append(mat); return len(me.materials) - 1


def topo(me):
    ei = np.empty(len(me.loops), np.int64); me.loops.foreach_get('edge_index', ei)
    c = np.bincount(ei, minlength=len(me.edges))
    return dict(open=int((c == 1).sum()), nonmanifold=int((c > 2).sum()), verts=len(me.vertices), faces=len(me.polygons))


def self_overlaps(o, box=((64, -27, 18.5), (73.5, 27, 27.5))):
    me = o.data; lo, hi = Vector(box[0]), Vector(box[1])
    idx = [p.index for p in me.polygons if all(lo[k] <= p.center[k] <= hi[k] for k in range(3))]
    P = [tuple(me.polygons[i].vertices) for i in idx]
    used = sorted({v for p in P for v in p}); m = {v: j for j, v in enumerate(used)}
    t = BVHTree.FromPolygons([tuple(me.vertices[v].co) for v in used], [tuple(m[v] for v in p) for p in P])
    return sum(1 for i, j in t.overlap(t) if i < j and not (set(P[i]) & set(P[j])))


def kinds(me):
    names = [m.name if m else '' for m in me.materials]
    red = {i for i, n in enumerate(names) if n.startswith('Lamp red')}
    smoke = {i for i, n in enumerate(names) if n == 'Lamp smoke'}
    graph = names.index('Graphite')
    return names, red, smoke, graph


def cut(bm, faces, co, no):
    if not faces: return 0
    geom = list({e for f in faces for e in f.edges}) + list(faces) + list({v for f in faces for v in f.verts})
    r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    bm.faces.ensure_lookup_table()
    return len([e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)])


def measure_boundary(me, red, smoke):
    """lower red top / smoke bottom on the outer faces (normal x > 0.3), median over columns"""
    zr, zs, zu = [], [], []
    pc = [(p.center.copy(), p.normal.copy(), p.material_index) for p in me.polygons]
    for c, n, mi in pc:
        if n.x <= 0.3 or not (20.5 < c.z < 26): continue
        if mi in red and c.z < 23: zr.append(c.z)
        if mi in smoke and c.z < 23: zs.append(c.z)
        if mi in smoke and c.z > 23: zu.append(c.z)
    return max(zr), min(zs), max(zu)


# ---------------------------------------------------------------- a
def item_a(rep, uniform=False):
    rid = ridge_material(); out = {}
    for n in LENSES:
        o = bpy.data.objects[n]; me = o.data
        names, red, smoke, graph = kinds(me); r_slot = slot(me, rid)
        zr_top, zs_bot, zu_top = measure_boundary(me, red, smoke)
        z_old = round(0.5 * (zr_top + zs_bot), 2)          # existing lower red / smoke boundary
        z_red = z_old + RAISE; z_rdg = z_red + RIDGE
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        col = red | smoke
        cuts = {}
        for zc in ((z_red, z_rdg) if not uniform else (z_red,)):
            F = [f for f in bm.faces if f.material_index in col and
                 min(v.co.z for v in f.verts) < zc - 1e-6 and max(v.co.z for v in f.verts) > zc + 1e-6]
            cuts[round(zc, 3)] = cut(bm, F, Vector((0, 0, zc)), Vector((0, 0, 1)))
        # lower red material per column: nearest red face just under the old boundary
        kd_src = [(f.calc_center_median(), f.material_index) for f in bm.faces
                  if f.material_index in red and z_old - 0.35 < f.calc_center_median().z < z_old]
        kd = KDTree(len(kd_src))
        for i, (c, _) in enumerate(kd_src): kd.insert(Vector((c.x, c.y, 0)), i)
        kd.balance()
        moved = dict(to_red=0, to_ridge=0)
        for f in bm.faces:
            if f.material_index not in col and f.material_index != r_slot: continue
            z = f.calc_center_median().z
            if not (z_old - 0.05 < z < 24.0): continue
            if z < z_red:
                if f.material_index in smoke:
                    c = f.calc_center_median(); f.material_index = kd_src[kd.find(Vector((c.x, c.y, 0)))[1]][1]; moved['to_red'] += 1
            elif z < z_rdg or uniform:
                if f.material_index in smoke: f.material_index = r_slot; moved['to_ridge'] += 1
        bm.to_mesh(me); bm.free(); me.update()
        out[n] = dict(z_old=z_old, z_red=round(z_red, 3), z_ridge_top=round(z_rdg, 3), upper_smoke_top=round(zu_top, 3),
                      cut_edges=cuts, **moved)
    rep['a'] = dict(raise_mm=RAISE, ridge_mm=RIDGE, ridge_rgb=RIDGE_RGB, uniform_control=uniform, lenses=out)


# ---------------------------------------------------------------- b
def colour_edge(me, side, col):
    """forward x of the lens colour on the outer side face, per z bin; quadratic fit"""
    pts = {}
    for p in me.polygons:
        if p.material_index not in col or p.normal.y * side < 0.6 or p.center.y * side < 24.5: continue
        zb = round(p.center.z / 0.1) * 0.1
        pts[zb] = min(pts.get(zb, 99), min(me.vertices[v].co.x for v in p.vertices))
    a = np.array(sorted(pts.items())); a = a[(a[:, 0] > 19.4) & (a[:, 0] < 26.8)]
    c = np.polyfit(a[:, 0], a[:, 1], 2)
    return c, float(np.abs(a[:, 1] - np.polyval(c, a[:, 0])).max())


def d_of(z):
    if z <= Z_FULL: return SHIFT
    if z >= Z_ZERO: return 0.0
    t = (z - Z_FULL) / (Z_ZERO - Z_FULL); return SHIFT * 0.5 * (1 + math.cos(math.pi * t))


def item_b(rep):
    o = bpy.data.objects['tail_lamp_p1_lens']; me = o.data
    names, red, smoke, graph = kinds(me)
    rid = bpy.data.materials.get('Lamp ridge'); rs = {i for i, m in enumerate(me.materials) if rid and m == rid}
    col = red | smoke | rs; info = []
    for side in (-1, 1):
        c, res = colour_edge(me, side, col)
        xb = lambda z: float(np.polyval(c, z)) + d_of(z)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); ncut = 0
        zs = np.arange(18.9, Z_ZERO + 0.001, 0.2)
        for z0, z1 in zip(zs[:-1], zs[1:]):
            x0, x1 = xb(z0), xb(z1); no = Vector((z1 - z0, 0, -(x1 - x0))).normalized()
            F = [f for f in bm.faces if f.material_index in col and f.normal.y * side > 0.6 and
                 z0 - 0.05 <= f.calc_center_median().z <= z1 + 0.05 and abs(f.calc_center_median().x - xb(f.calc_center_median().z)) < 0.25]
            F = [f for f in F if min((v.co - Vector((x0, 0, z0))).dot(no) for v in f.verts) < -1e-6 < max((v.co - Vector((x0, 0, z0))).dot(no) for v in f.verts)]
            ncut += cut(bm, F, Vector((x0, 0, z0)), no)
        n = 0
        for f in bm.faces:
            if f.material_index not in col or f.normal.y * side < 0.6 or f.calc_center_median().y * side < 24.0: continue
            cc = f.calc_center_median()
            if cc.z < Z_ZERO and cc.x < xb(cc.z): f.material_index = graph; n += 1
        bm.to_mesh(me); bm.free(); me.update()
        info.append(dict(side=side, edge_fit=[float(x) for x in c], fit_resid=res, cut_edges=ncut, repainted=n))
    rep['b'] = dict(shift_mm=SHIFT, z_full=Z_FULL, z_zero=Z_ZERO, to='Graphite', sides=info)


def ctl_rigid(rep):
    for n in LENSES: bpy.data.objects[n].location.x += 0.9
    rep['ctl_rigid'] = 'both lenses +0.9 mm x (rearward), rigid'


# ---------------------------------------------------------------- geometric gates
def side_edges(rows=(19.6, 20.12, 21.23, 22.82, 24.41, 25.75)):
    """lens-colour forward edge x on each outer side face by rays along -y (world), per z row"""
    o = bpy.data.objects['tail_lamp_p1_lens']; dg = bpy.context.evaluated_depsgraph_get()
    eo = o.evaluated_get(dg); me = eo.data; names = [m.name if m else '' for m in me.materials]
    bvh = BVHTree.FromObject(o, dg); M = o.matrix_world; Mi = M.inverted()
    out = {}
    for side in (-1, 1):
        for z in rows:
            x_hit = None
            for x in np.arange(64.8, 68.5, 0.01):
                p = Mi @ Vector((x, side * 35, z)); d = (Mi.to_3x3() @ Vector((0, -side, 0))).normalized()
                h = bvh.ray_cast(p, d)
                if h[0] is None: continue
                if names[me.polygons[h[2]].material_index] != 'Graphite': x_hit = float(x); break
            out[f'{side},{z}'] = x_hit
    return out


def seat_air(contact_idx=None):
    """lens vertices that touch the host (body) in the base: their max distance to the host now"""
    dg = bpy.context.evaluated_depsgraph_get(); body = bpy.data.objects['body']; bm = body.data
    lo, hi = Vector((60, -29, 16)), Vector((76, 29, 30))
    idx = [p.index for p in bm.polygons if all(lo[k] <= p.center[k] <= hi[k] for k in range(3))]
    P = [tuple(bm.polygons[i].vertices) for i in idx]; used = sorted({v for p in P for v in p}); m = {v: j for j, v in enumerate(used)}
    t = BVHTree.FromPolygons([tuple(body.matrix_world @ bm.vertices[v].co) for v in used], [tuple(m[v] for v in p) for p in P])
    res = {}; new_idx = {}
    for n in LENSES:
        o = bpy.data.objects[n]; me = o.data; Mw = o.matrix_world
        if contact_idx is None:
            ids = [v.index for v in me.vertices if (t.find_nearest(Mw @ v.co)[3] or 9) <= SEAT_AIR]
        else:
            ids = contact_idx[n]
        d = [t.find_nearest(Mw @ me.vertices[i].co)[3] for i in ids]
        res[n] = dict(contacts=len(ids), max_air=float(max(d)) if d else None)
        new_idx[n] = ids
    return res, new_idx


# ---------------------------------------------------------------- mid (S04)
import os
MID = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'agents', 'ref', 'taillamps-mid.json')))
SMK = dict(MID['smoke'], chrome_name='Lamp sep chrome')


def flat_material(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*[srgb(c) for c in rgb], 1.0)
    ref = bpy.data.materials['Lamp smoke']; m.roughness = ref.roughness; m.metallic = ref.metallic
    return m


def mid_classes(me):
    names = [m.name if m else '' for m in me.materials]
    cls = {}
    for i, n in enumerate(names):
        cls[i] = ('smoke' if n in ('Lamp smoke', MID['smoke_mid_name'], SMK['frame_name'], SMK['block_name'])
                  else 'ridge' if n in ('Lamp ridge', MID['sep_light_name'], SMK['chrome_name'])
                  else 'red' if n.startswith('Lamp red') else 'graph' if n == 'Graphite' else 'other')
    return cls


def mid_grid(o, ystep=0.02, zstep=0.01, z0=20.8, z1=25.6):
    """material class of the first lens surface hit by rays along -x, on a (side, y, z) grid"""
    me = o.data; cls = mid_classes(me); bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
    ys = [abs(p.center.y) for p in me.polygons if p.normal.x > MID['rear_normal_x_min'] and cls[p.material_index] == 'smoke']
    ylo, yhi = min(ys), max(ys); Y = np.arange(ylo, yhi + 1e-9, ystep); Z = np.arange(z0, z1 + 1e-9, zstep)
    grid = {}
    for side in (-1, 1):
        C = np.full((len(Y), len(Z)), '', dtype=object); X = np.full((len(Y), len(Z)), np.nan)
        for i, y in enumerate(Y):
            for j, z in enumerate(Z):
                h = bvh.ray_cast(Vector((90, side * y, z)), Vector((-1, 0, 0)))
                if h[0] is not None and h[1].x > MID['rear_normal_x_min']:
                    C[i, j] = cls[me.polygons[h[2]].material_index]; X[i, j] = h[0].x
        grid[side] = (Y, Z, C, X)
    return grid


def mid_columns(grid, ystep_cols=0.1, end_inset=None):
    """per column: lower separator (red top .. smoke bottom) and upper separator (smoke top .. red bottom), surface mm"""
    end_inset = MID['gates']['end_inset_mm'] if end_inset is None else end_inset; out = []
    for side, (Y, Z, C, X) in grid.items():
        every = max(1, int(round(ystep_cols / (Y[1] - Y[0]))))
        for i in range(0, len(Y), every):
            if Y[i] < Y[0] + end_inset or Y[i] > Y[-1] - end_inset: continue
            c = list(C[i]); sm = [j for j, k in enumerate(c) if k == 'smoke']
            if not sm: continue
            jb, jt = sm[0], sm[-1]
            rb = [j for j in range(jb) if c[j] == 'red']; ru = [j for j in range(jt + 1, len(c)) if c[j] == 'red']
            if not rb or not ru: continue
            w = lambda j0, j1: math.hypot(Z[j1] - Z[j0], X[i, j1] - X[i, j0]) - (Z[1] - Z[0])
            out.append(dict(side=side, y=round(float(Y[i]), 2), lower=round(w(rb[-1], jb), 3), upper=round(w(jt, ru[0]), 3)))
    return out


def mid_dividers(grid, max_run=0.6, end_inset=None):
    """rows inside the middle tier: runs of non-smoke between smoke on both sides, no longer than max_run (mm);
    the outer end_inset of each tier end (the frozen outline's corner radius) is left out"""
    end_inset = MID['gates']['end_inset_mm'] if end_inset is None else end_inset
    n = 0; where = []
    for side, (Y, Z, C, X) in grid.items():
        dy = Y[1] - Y[0]; keep = (Y >= Y[0] + end_inset) & (Y <= Y[-1] - end_inset)
        for j in range(len(Z)):
            row = [k == 'smoke' and kk for k, kk in zip(C[:, j], keep)]
            if sum(row) < 10: continue
            idx = [i for i, v in enumerate(row) if v]
            i = idx[0]
            while i < idx[-1]:
                if row[i]: i += 1; continue
                k = i
                while not row[k]: k += 1
                if (k - i) * dy <= max_run: n += 1; where.append((side, round(float(Y[i]), 2), round(float(Z[j]), 2)))
                i = k
    ys = sorted({(s, y) for s, y, z in where})
    return dict(runs=n, columns=[list(t) for t in ys[:12]])


def junction_edges(o, n, dy=0.005, dz=0.01):
    """per row (Z0..Z1 without the upper separator rows), distance from the nominal edge to where the tier or red colour
    meets the junction key, both sides"""
    J = MID['junction']; e, tw = J['edge_mm'][n], J['toward'][n]; me = o.data; cls = mid_classes(me)
    bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); L = rep_z[n]
    rows = [z for z in np.arange(J['z0_mm'] + 0.02, L['z_red_up_bot'] + J['z1_above_red_mm'] - 0.02, dz)
            if not (L['z_upper_cut'] - 0.02 < z < L['z_red_up_bot'] + 0.02)]
    res = []; worst = []
    for sd in (-1, 1):
        for z in rows:
            edge = None
            for t in np.arange(-0.35, 0.35 + 1e-9, dy):
                y = e + tw * t; h = bvh.ray_cast(Vector((90, sd * y, z)), Vector((-1, 0, 0)))
                if h[0] is None or h[1].x <= MID['rear_normal_x_min']: continue
                if cls[me.polygons[h[2]].material_index] == 'graph': edge = y; break
            if edge is None: continue
            r = abs(edge - e); res.append(r); worst.append((round(r, 3), sd, round(float(z), 2)))
    worst.sort(reverse=True)
    return dict(rows=len(res), resid_max=round(max(res), 4) if res else None,
                resid_mean=round(float(np.mean(res)), 4) if res else None, worst=worst[:5])


def sep_profile(cols):
    out = {}
    for k in ('lower', 'upper'):
        r = {}
        for side in (-1, 1):
            C = sorted((c['y'], c[k]) for c in cols if c['side'] == side)
            w = [x for _, x in C]
            r[side] = dict(range=max(w) - min(w), step=max([abs(a - b) for a, b in zip(w, w[1:])] or [0]), at=C[int(np.argmin(w))][0])
        out[k] = dict(range=round(max(v['range'] for v in r.values()), 3), step=round(max(v['step'] for v in r.values()), 3),
                      thinnest_y=r[1]['at'])
    return out


rep_z = {}


def item_mid(rep, flags):
    C = MID['controls']
    smid = flat_material(MID['smoke_mid_name'], C['ctl_bright_srgb'] if 'ctl_bright' in flags else C['ctl_lilac_srgb'] if 'ctl_lilac' in flags
                         else MID['smoke_mid_srgb'])
    slight = flat_material(MID['sep_light_name'], MID['sep_light_srgb'])
    nx = MID['rear_normal_x_min']; out = {}
    for n in MID['lenses']:
        o = bpy.data.objects[n]; me = o.data
        assert all(abs(o.matrix_world[i][j] - (i == j)) < 1e-6 for i in range(4) for j in range(4)), n
        s_mid = slot(me, smid); s_sep = slot(me, slight); cls = mid_classes(me)
        rear = [p for p in me.polygons if p.normal.x > nx]
        zr = [me.vertices[v].co.z for p in rear if cls[p.material_index] == 'ridge' for v in p.vertices]
        z_rl, z_rt = min(zr), max(zr)
        zsm = [me.vertices[v].co.z for p in rear if cls[p.material_index] == 'smoke' and z_rt - 0.01 < p.center.z < z_rt + 3
               for v in p.vertices]
        z_st = max(zsm)
        zre = [me.vertices[v].co.z for p in rear if cls[p.material_index] == 'red' and z_st - 0.01 < p.center.z < z_st + 1
               for v in p.vertices]
        z_gt = min(zre)
        wide = 'ctl_wide' in flags
        z_lo = z_rt if wide else z_rl + MID['sep_lower_mm']
        z_up = z_st if wide else z_gt - MID['sep_upper_mm']
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); cuts = {}
        if not wide:
            for zc in (z_lo, z_up):
                F = [f for f in bm.faces if cls[f.material_index] in ('smoke', 'ridge', 'graph') and
                     min(v.co.z for v in f.verts) < zc - 1e-6 and max(v.co.z for v in f.verts) > zc + 1e-6]
                cuts[round(zc, 3)] = cut(bm, F, Vector((0, 0, zc)), Vector((0, 0, 1)))
        pr, dzp = MID['divider_probe_mm'], MID['divider_probe_dz_mm']
        moved = dict(smoke_to_mid=0, ridge_to_sep=0, ridge_to_mid=0, divider_to_mid=0, divider_to_sep=0, upper_sep_to_mid=0)
        for f in bm.faces:
            k = cls[f.material_index]; c = f.calc_center_median()
            if not (z_rl - 1e-4 < c.z < z_gt + 1e-4): continue
            if k == 'smoke' and f.material_index != s_mid:
                f.material_index = s_mid; moved['smoke_to_mid'] += 1
            elif k == 'ridge' and not wide and f.material_index != s_sep:
                if c.z < z_lo: f.material_index = s_sep; moved['ridge_to_sep'] += 1
                else: f.material_index = s_mid; moved['ridge_to_mid'] += 1
            elif k == 'ridge' and wide:
                f.material_index = s_sep; moved['ridge_to_sep'] += 1
        # Graphite inside the tier: dividers (tier tone on both sides in y) and the part of the upper separator
        # below the cut (tier tone just below at the same y). Repeated so the new tone propagates over split faces.
        for _ in range(MID['graphite_passes']):
            src = [(f.calc_center_median(), cls[f.material_index]) for f in bm.faces
                   if f.normal.x > nx and cls[f.material_index] in ('smoke', 'ridge') and z_rl - 0.05 < f.calc_center_median().z < z_gt + 0.05]
            kd = KDTree(len(src))
            for i, (c, _) in enumerate(src): kd.insert(Vector((c.y, c.z, 0)), i)
            kd.balance(); changed = 0
            for f in bm.faces:
                c = f.calc_center_median()
                if cls[f.material_index] != 'graph' or f.normal.x <= nx or not (z_rl - 1e-4 < c.z < z_up): continue
                near = [src[i] for _, i, _ in kd.find_range(Vector((c.y, c.z, 0)), pr)]
                left = any(q[0].y < c.y - 0.03 and abs(q[0].z - c.z) < dzp for q in near)
                right = any(q[0].y > c.y + 0.03 and abs(q[0].z - c.z) < dzp for q in near)
                below = any(abs(q[0].y - c.y) < 0.06 and c.z - 0.3 < q[0].z < c.z and q[1] == 'smoke' for q in near)
                if left and right and 'ctl_dividers' not in flags:
                    if c.z < z_lo: f.material_index = s_sep; moved['divider_to_sep'] += 1
                    else: f.material_index = s_mid; moved['divider_to_mid'] += 1
                    changed += 1
                elif below and not wide and z_st - 0.05 < c.z:
                    f.material_index = s_mid; moved['upper_sep_to_mid'] += 1; changed += 1
            if not changed: break
        # where the outline's corner fillet (Graphite) sits between the lower red and the light band, the band is
        # shortened so the whole separator (fillet + band) stays sep_lower_mm thick
        if not wide:
            rv = [(v.co.y, v.co.z) for f in bm.faces if cls[f.material_index] == 'red' and f.normal.x > nx
                  and z_rl - 1.0 < f.calc_center_median().z < z_lo for v in f.verts]
            kr = KDTree(len(rv))
            for i, (y, z) in enumerate(rv): kr.insert(Vector((y, 0, 0)), i)
            gv = [(v.co.y, v.co.z) for f in bm.faces if cls[f.material_index] == 'graph' and f.normal.x > nx
                  and z_rl - 0.3 < f.calc_center_median().z < z_rl + 0.01 for v in f.verts]
            kg = KDTree(len(gv))
            for i, (y, z) in enumerate(gv): kg.insert(Vector((y, 0, 0)), i)
            kr.balance(); kg.balance(); moved['fillet_sep_to_mid'] = 0

            def r_top_fillet(c):
                r_top = max([rv[i][1] for _, i, _ in kr.find_range(Vector((c.y, 0, 0)), 0.05) if rv[i][1] < c.z] or [z_rl])
                return r_top, any(r_top < gv[i][1] <= z_rl + 0.01 for _, i, _ in kg.find_range(Vector((c.y, 0, 0)), 0.05))
            v2 = 'ctl_notch' not in flags
            if v2:
                RE = np.array([(e.verts[0].co.y, e.verts[0].co.z, e.verts[1].co.y, e.verts[1].co.z) for f in bm.faces
                               if cls[f.material_index] == 'red' and f.normal.x > nx and z_rl - 1.0 < f.calc_center_median().z < z_lo
                               for e in f.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 1e-7])

                def r_top_at(y, zmax):
                    m = (np.minimum(RE[:, 0], RE[:, 2]) <= y) & (y <= np.maximum(RE[:, 0], RE[:, 2]))
                    z = RE[m, 1] + (y - RE[m, 0]) / (RE[m, 2] - RE[m, 0]) * (RE[m, 3] - RE[m, 1])
                    z = z[z < zmax]
                    return float(z.max()) if len(z) else z_rl

                # v2: over the fillet's y span the band faces are sliced into fillet_strip_mm strips; in each strip the band
                # ends at the strip's red top (at its centre) + sep_lower_mm, so the band edge follows the curve and no
                # tier-tone sliver is left inside the band (v1 assigned whole tall faces: a 0.14 mm column)
                band = lambda sd: [f for f in bm.faces if f.material_index == s_sep and f.normal.x > nx and sd * f.calc_center_median().y > 0]
                moved['fillet_cut_edges'] = 0; strips = []
                for sd in (-1, 1):
                    ys = [sd * v.co.y for f in band(sd) for v in f.verts]
                    if not ys: continue
                    fy = [y for y in np.arange(min(ys), max(ys), 0.01) if r_top_at(sd * y, z_rl + 0.003) < z_rl - 0.005]
                    if not fy: continue
                    st = MID['fillet_strip_mm']; E = np.arange(min(fy) - st, max(fy) + st + 1e-9, st)
                    for yc in E:
                        F = [f for f in band(sd) if min(sd * v.co.y for v in f.verts) < yc - 1e-6 and max(sd * v.co.y for v in f.verts) > yc + 1e-6]
                        moved['fillet_cut_edges'] += cut(bm, F, Vector((0, sd * yc, 0)), Vector((0, 1, 0)))
                    for y0, y1 in zip(E, E[1:]):
                        zc = r_top_at(sd * (y0 + y1) / 2, z_rl + 0.003) + MID['sep_lower_mm']
                        if zc >= z_lo - 1e-4: continue
                        F = [f for f in band(sd) if y0 < sd * f.calc_center_median().y < y1 and
                             min(v.co.z for v in f.verts) < zc - 1e-4 and max(v.co.z for v in f.verts) > zc + 1e-4]
                        moved['fillet_cut_edges'] += cut(bm, F, Vector((0, 0, zc)), Vector((0, 0, 1)))
                        strips.append((sd, y0, y1, zc))
                for f in bm.faces:
                    if f.material_index != s_sep or f.normal.x <= nx: continue
                    c = f.calc_center_median()
                    if any(y0 < sd * c.y < y1 and c.z > zc for sd, y0, y1, zc in strips):
                        f.material_index = s_mid; moved['fillet_sep_to_mid'] += 1
            else:
                for f in bm.faces:
                    if f.material_index != s_sep or f.normal.x <= nx: continue
                    c = f.calc_center_median(); r_top, fillet = r_top_fillet(c)
                    if fillet and r_top < z_rl - 0.005 and max(v.co.z for v in f.verts) > r_top + MID['sep_lower_mm'] + 0.005:
                        f.material_index = s_mid; moved['fillet_sep_to_mid'] += 1
        # v2 notch: tier tone left above the upper cut (where the old smoke reached higher) joins the upper separator,
        # on every face including the wrap-around outer end (normal.x below rear_normal_x_min there)
        g_slot = next(i for i, m in enumerate(me.materials) if m and m.name == 'Graphite')
        moved['notch_to_sep'] = 0
        if 'ctl_notch' not in flags:
            for f in bm.faces:
                c = f.calc_center_median()
                if f.material_index == s_mid and z_up < c.z < z_gt + 1e-4:
                    f.material_index = g_slot; moved['notch_to_sep'] += 1
        # v2 junction: one straight dark key at the inner/outer unit joint, aligned with the red tiers' straight ends
        J = MID['junction']; jrep = {}
        if 'ctl_nojunction' not in flags:
            e, tw = J['edge_mm'][n], J['toward'][n]; Z0, Z1 = J['z0_mm'], z_gt + J['z1_above_red_mm']; W = J['window_mm']
            near = lambda f: f.normal.x > nx and abs(abs(f.calc_center_median().y) - e) < W
            ncut = 0
            for zc in (Z0, z_rl, z_lo, z_up, z_gt, Z1):
                F = [f for f in bm.faces if near(f) and min(v.co.z for v in f.verts) < zc - 1e-6 and max(v.co.z for v in f.verts) > zc + 1e-6]
                ncut += cut(bm, F, Vector((0, 0, zc)), Vector((0, 0, 1)))
            for sd in (-1, 1):
                F = [f for f in bm.faces if near(f) and sd * f.calc_center_median().y > 0 and Z0 - 0.05 < f.calc_center_median().z < Z1 + 0.05
                     and min(sd * v.co.y for v in f.verts) < e - 1e-6 and max(sd * v.co.y for v in f.verts) > e + 1e-6]
                ncut += cut(bm, F, Vector((0, sd * e, 0)), Vector((0, 1, 0)))
            reds = [(f.calc_center_median(), f.material_index) for f in bm.faces if near(f) and cls.get(f.material_index) == 'red']
            kr2 = KDTree(len(reds))
            for i, (c, _) in enumerate(reds): kr2.insert(Vector((abs(c.y), c.z * 4, 0)), i)
            kr2.balance(); cnt = dict(key=0, mid=0, sep=0, red=0)
            for f in bm.faces:
                if not near(f): continue
                c = f.calc_center_median()
                if not (Z0 < c.z < Z1): continue
                if (abs(c.y) - e) * tw > 0: new = g_slot
                elif z_up < c.z < z_gt: new = g_slot
                elif z_lo < c.z < z_up: new = s_mid
                elif z_rl < c.z < z_lo: new = s_sep
                elif cls.get(f.material_index) == 'red': continue
                else: new = reds[kr2.find(Vector((abs(c.y), c.z * 4, 0)))[1]][1]
                if f.material_index != new:
                    f.material_index = new; cnt['key' if new == g_slot else 'mid' if new == s_mid else 'sep' if new == s_sep else 'red'] += 1
            jrep = dict(edge=e, z0=Z0, z1=round(Z1, 3), cut_edges=ncut, **cnt)
        bm.to_mesh(me); bm.free(); me.update()
        rep_z[n] = dict(z_upper_cut=z_up, z_red_up_bot=z_gt)
        out[n] = dict(junction=jrep, z_ridge_bot=round(z_rl, 3), z_ridge_top=round(z_rt, 3), z_smoke_top=round(z_st, 3), z_red_up_bot=round(z_gt, 3),
                      z_lower_cut=round(z_lo, 3), z_upper_cut=round(z_up, 3), cut_edges=cuts, **moved)
    # v2 reds: brighter copies of the lens red materials (other objects keep the originals)
    rr = {}
    if 'ctl_redcurrent' not in flags:
        k = MID['red']['srgb_scale']; lin2s = lambda x: 1.055 * x ** (1 / 2.4) - 0.055 if x > 0.0031308 else 12.92 * x
        for n in MID['lenses']:
            me = bpy.data.objects[n].data; remap = {}
            for i, m in enumerate(list(me.materials)):
                if m and m.name.startswith('Lamp red') and not m.name.endswith(' v2'):
                    nm = m.name + ' v2'; m2 = bpy.data.materials.get(nm)
                    if m2 is None:
                        m2 = m.copy(); m2.name = nm
                        m2.diffuse_color = (*[srgb(min(255.0, 255 * lin2s(c) * k)) for c in m.diffuse_color[:3]], m.diffuse_color[3])
                        rr[nm] = [round(255 * lin2s(c) * k) for c in m.diffuse_color[:3]]
                    remap[i] = slot(me, m2)
            for p in me.polygons:
                if p.material_index in remap: p.material_index = remap[p.material_index]
        if 'ctl_speck' not in flags:
            rep['speckles'] = red_v3(rr)
    rep['red_v2_srgb'] = rr
    if 'ctl_leak' in flags: bpy.data.objects['bumper_rear_skin'].location.x += MID['controls']['ctl_leak_dx_mm']
    rep['mid'] = dict(params={k: MID[k] for k in ('smoke_mid_srgb', 'sep_light_srgb', 'sep_lower_mm', 'sep_upper_mm')},
                      controls=sorted(f for f in flags if f.startswith('ctl_')), lenses=out)


def tier_islands(me, tier):
    """edge-connected islands of the inner-block red ('Lamp red tier v2') faces: (faces, area mm2)"""
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen = set(); isl = []
    for f in bm.faces:
        if f.material_index not in tier or f.index in seen: continue
        st = [f]; seen.add(f.index); c = []
        while st:
            g = st.pop(); c.append(g.index)
            for e in g.edges:
                for h in e.link_faces:
                    if h.material_index in tier and h.index not in seen: seen.add(h.index); st.append(h)
        isl.append((c, sum(bm.faces[i].calc_area() for i in c)))
    bm.free(); return isl


def red_v3(rr):
    """v3: the base red under the brighter tier blocks takes red.v3_srgb (block step <= 8 luma on renders), and every
    tier-red island smaller than red.speckle_area_max_mm2 (scattered single faces in the outer lower red) takes the
    surrounding red. Colour on existing faces; reports whether any of them overlaps another coplanar face (z-fight)."""
    R = MID['red']; out = {}
    m = bpy.data.materials['Lamp red v2']; m.diffuse_color = (*[srgb(c) for c in R['v3_srgb']], m.diffuse_color[3])
    rr['Lamp red v2'] = list(R['v3_srgb'])
    for n in MID['lenses']:
        o = bpy.data.objects[n]; me = o.data; names = [x.name if x else '' for x in me.materials]
        tier = {i for i, x in enumerate(names) if x == 'Lamp red tier v2'}; red = names.index('Lamp red v2')
        isl = [c for c in tier_islands(me, tier) if c[1] < R['speckle_area_max_mm2']]
        bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); ov = 0
        for c, _ in isl:
            for i in c:
                p = me.polygons[i]; vs = set(p.vertices)
                for co, nn, j, d in bvh.find_nearest_range(p.center, 0.003):
                    if j != i and not vs & set(me.polygons[j].vertices) and abs(nn.dot(p.normal)) > 0.98: ov += 1; break
                p.material_index = red
        out[n] = dict(islands=len(isl), faces=sum(len(c) for c, _ in isl), area_mm2=round(sum(a for _, a in isl), 4), overlapping=ov)
    return out


def mid_main(a):
    out = a[1]; flags = set(a[2:]); rep = dict(mode='mid', flags=sorted(flags))
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    snap = {o.name: (o.matrix_world.copy(), np.array([tuple(v.co) for v in o.data.vertices])) for o in objs}
    g0 = {n: mid_grid(bpy.data.objects[n]) for n in MID['lenses']}
    cols0 = {n: mid_columns(g0[n]) for n in g0}; div0 = {n: mid_dividers(g0[n]) for n in g0}
    rep['topo_before'] = {n: topo(bpy.data.objects[n].data) for n in MID['lenses']}
    item_mid(rep, flags)
    bpy.context.view_layer.update()
    rep['topo_after'] = {n: topo(bpy.data.objects[n].data) for n in MID['lenses']}
    g1 = {n: mid_grid(bpy.data.objects[n]) for n in MID['lenses']}
    cols1 = {n: mid_columns(g1[n]) for n in g1}; div1 = {n: mid_dividers(g1[n]) for n in g1}
    rep['dividers_before'], rep['dividers_after'] = div0, div1
    moved = {}
    for o in objs:
        M0, V0 = snap[o.name]; V1 = np.array([tuple(v.co) for v in o.data.vertices[:len(V0)]])
        d = float(np.abs(V1 - V0).max()) if len(V0) else 0.0
        dm = max(abs(x) for r in (o.matrix_world - M0) for x in r)
        if d > 1e-6 or dm > 1e-6 or (o.name not in MID['lenses'] and len(o.data.vertices) != len(V0)): moved[o.name] = dict(vert=d, matrix=dm)
    smax = lambda C, k: max(c[k] for c in C) if C else None
    rep['separators_before'] = {n: dict(columns=len(cols0[n]), lower_max=smax(cols0[n], 'lower'), upper_max=smax(cols0[n], 'upper')) for n in cols0}
    rep['separators_after'] = {n: dict(columns=len(cols1[n]), lower_max=smax(cols1[n], 'lower'), upper_max=smax(cols1[n], 'upper'),
                                       lower_min=min(c['lower'] for c in cols1[n]), upper_min=min(c['upper'] for c in cols1[n])) for n in cols1}
    rep['moved'] = moved
    rep['junction_edges'] = {n: junction_edges(bpy.data.objects[n], n) for n in MID['lenses']}
    rep['separator_profile'] = {n: sep_profile(cols1[n]) for n in cols1}
    rep['mid_top_full'] = {}
    for n in MID['lenses']:
        me = bpy.data.objects[n].data; idx = {i for i, m in enumerate(me.materials) if m and m.name == MID['smoke_mid_name']}
        zmax = max(me.vertices[v].co.z for p in me.polygons if p.material_index in idx for v in p.vertices)
        rep['mid_top_full'][n] = dict(z_mid_max=round(zmax, 4), z_upper_cut=round(rep_z[n]['z_upper_cut'], 4), over=round(zmax - rep_z[n]['z_upper_cut'], 4))
    G = MID['gates']; L = rep['mid']['lenses']; g = {}
    g['dividers_none'] = all(div1[n]['runs'] <= G['divider_runs_max'] for n in L)
    g['separators_le_0.2'] = all(rep['separators_after'][n]['lower_max'] <= G['separator_width_max_mm'] and
                                 rep['separators_after'][n]['upper_max'] <= G['separator_width_max_mm'] for n in L)
    g['separators_present'] = all(rep['separators_after'][n]['lower_min'] > 0.05 and rep['separators_after'][n]['upper_min'] > 0.05 for n in L)
    g['colour_only_nothing_moved'] = not moved
    g['open_nonmanifold_unchanged'] = all(rep['topo_after'][n]['open'] == rep['topo_before'][n]['open'] and
                                          rep['topo_after'][n]['nonmanifold'] == rep['topo_before'][n]['nonmanifold'] for n in L)
    g['junction_straight'] = all(rep['junction_edges'][n]['resid_max'] <= G['junction_resid_max_mm'] for n in L)
    g['separator_no_notch'] = all(rep['separator_profile'][n][k]['range'] <= G['sep_profile_range_max_mm'] and
                                  rep['separator_profile'][n][k]['step'] <= G['sep_profile_step_max_mm'] for n in L for k in ('lower', 'upper'))
    g['upper_sep_full_length'] = all(rep['mid_top_full'][n]['over'] <= G['mid_top_over_max_mm'] for n in L)
    rep['tier_islands'] = {}
    for n in MID['lenses']:
        me = bpy.data.objects[n].data; tier = {i for i, m in enumerate(me.materials) if m and m.name == 'Lamp red tier v2'}
        isl = tier_islands(me, tier); rep['tier_islands'][n] = dict(islands=len(isl), small=sum(1 for _, a_ in isl if a_ < MID['red']['speckle_area_max_mm2']),
                                                                    areas_mm2=sorted(round(a_, 3) for _, a_ in isl)[-6:])
    g['red_no_speckle_islands'] = all(rep['tier_islands'][n]['small'] == 0 for n in L) and all(rep['tier_islands'][n]['islands'] > 0 for n in L)
    rep['gates'] = g
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    json.dump(rep, open(out.rsplit('.', 1)[0] + '.json', 'w'), indent=1)
    print('MID', json.dumps(rep['mid'])); print('SEP', json.dumps(rep['separators_before']), json.dumps(rep['separators_after']))
    print('DIV', json.dumps(div0), json.dumps(div1))
    print('MOVED', json.dumps(moved)); print('GATES', json.dumps(g))


# ---------------------------------------------------------------- smoke (P37, after mid)
def item_smoke(rep, flags):
    C = SMK['controls']; chrome = 'ctl_chrome' in flags
    W = C['ctl_chrome_mm'] if chrome else SMK['strip_mm']
    m_mid = bpy.data.materials[MID['smoke_mid_name']]; m_sep = bpy.data.materials[MID['sep_light_name']]
    m_frame = flat_material(SMK['frame_name'], SMK['block_srgb'] if 'ctl_lightall' in flags else SMK['frame_srgb'])
    m_block = flat_material(SMK['block_name'], SMK['block_srgb'])
    m_strip = flat_material(SMK['chrome_name'], C['ctl_chrome_srgb']) if chrome else m_sep
    nx = MID['rear_normal_x_min']; st = SMK['fillet_strip_mm']; out = {}
    for n in MID['lenses']:
        o = bpy.data.objects[n]; me = o.data
        assert all(abs(o.matrix_world[i][j] - (i == j)) < 1e-6 for i in range(4) for j in range(4)), n
        s_mid, s_sep, s_str = slot(me, m_mid), slot(me, m_sep), slot(me, m_strip)
        cls = mid_classes(me)
        z_sep_top = max(me.vertices[v].co.z for p in me.polygons if p.material_index == s_sep and p.normal.x > nx for v in p.vertices)
        z_rl = z_sep_top - MID['sep_lower_mm']; z_w = z_rl + W
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); ncut = 0
        mids = lambda: [f for f in bm.faces if f.material_index == s_mid]
        crossing = lambda F, k, c: [f for f in F if min(v.co[k] for v in f.verts) < c - 1e-6 and max(v.co[k] for v in f.verts) > c + 1e-6]
        # local red top under the strip (corner fillets), from the red faces' edges as in mid v2
        RE = np.array([(e.verts[0].co.y, e.verts[0].co.z, e.verts[1].co.y, e.verts[1].co.z) for f in bm.faces
                       if cls[f.material_index] == 'red' and f.normal.x > nx and z_rl - 1.0 < f.calc_center_median().z < z_sep_top
                       for e in f.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 1e-7])

        def r_top_at(y):
            m = (np.minimum(RE[:, 0], RE[:, 2]) <= y) & (y <= np.maximum(RE[:, 0], RE[:, 2]))
            z = RE[m, 1] + (y - RE[m, 0]) / (RE[m, 2] - RE[m, 0]) * (RE[m, 3] - RE[m, 1]); z = z[z < z_rl + 0.003]
            return float(z.max()) if len(z) else z_rl
        strips = []
        for sd in (-1, 1):
            ys = [sd * v.co.y for f in bm.faces if f.material_index == s_sep and f.normal.x > nx and sd * f.calc_center_median().y > 0 for v in f.verts]
            fy = [y for y in np.arange(min(ys), max(ys), 0.01) if r_top_at(sd * y) < z_rl - 0.005] if ys else []
            if not fy: continue
            E = np.arange(min(fy) - st, max(fy) + st + 1e-9, st)
            for yc in E:
                F = [f for f in crossing(mids(), 1, sd * yc) if f.normal.x > nx]
                ncut += cut(bm, F, Vector((0, sd * yc, 0)), Vector((0, 1, 0)))
            for y0, y1 in zip(E, E[1:]):
                zc = min(z_w, r_top_at(sd * (y0 + y1) / 2) + W)
                F = [f for f in crossing(mids(), 2, zc) if y0 < sd * f.calc_center_median().y < y1]
                ncut += cut(bm, F, Vector((0, 0, zc)), Vector((0, 0, 1))); strips.append((sd, y0, y1, zc))
        ncut += cut(bm, crossing(mids(), 2, z_w), Vector((0, 0, z_w)), Vector((0, 0, 1)))
        moved = dict(mid_to_strip=0, sep_to_chrome=0, to_block=0, to_frame=0, speck=0)
        for f in bm.faces:
            c = f.calc_center_median()
            if f.material_index == s_mid:
                lim = next((zc for sd, y0, y1, zc in strips if y0 < sd * c.y < y1), z_w)
                if c.z < lim: f.material_index = s_str; moved['mid_to_strip'] += 1
            elif f.material_index == s_sep and chrome:
                f.material_index = s_str; moved['sep_to_chrome'] += 1
        blk = {}
        if n == SMK['block_lens']:
            s_frm, s_blk = slot(me, m_frame), slot(me, m_block)
            e = MID['junction']['edge_mm'][n]; yb = e + SMK['block_w_mm']
            z_up = max(v.co.z for f in mids() if f.normal.x > nx for v in f.verts); zb = z_up - SMK['block_top_mm']
            for sd in (-1, 1):
                ncut += cut(bm, crossing(mids(), 1, sd * yb), Vector((0, sd * yb, 0)), Vector((0, 1, 0)))
            ncut += cut(bm, [f for f in crossing(mids(), 2, zb) if min(abs(v.co.y) for v in f.verts) < yb + 0.01],
                        Vector((0, 0, zb)), Vector((0, 0, 1)))
            k = 0
            for f in mids():
                c = f.calc_center_median()
                if e - 1e-4 < abs(c.y) < yb and z_w < c.z < zb: f.material_index = s_blk; moved['to_block'] += 1
                else:
                    f.material_index = s_frm; moved['to_frame'] += 1
                    if 'ctl_speck' in flags and f.normal.x > nx and z_w + 0.1 < c.z < z_up - 0.1:
                        k += 1
                        if k % C['speck_every'] == 0: f.material_index = s_blk; moved['speck'] += 1
            blk = dict(edge=e, y_block=round(yb, 3), z_up=round(z_up, 3), z_block_top=round(zb, 3),
                       area_plan_mm2=round(SMK['block_w_mm'] * (zb - z_w), 3))
        bm.to_mesh(me); bm.free(); me.update()
        out[n] = dict(z_red_top=round(z_rl, 3), z_sep_top_before=round(z_sep_top, 3), z_strip_top=round(z_w, 3), fillet_strips=len(strips),
                      cut_edges=ncut, block=blk, **moved)
    if 'ctl_leak' in flags: bpy.data.objects['bumper_rear_skin'].location.x += MID['controls']['ctl_leak_dx_mm']
    rep['smoke'] = dict(params={k: SMK[k] for k in ('frame_srgb', 'block_srgb', 'strip_mm', 'block_w_mm', 'block_top_mm')}, strip_mm=W,
                        controls=sorted(f for f in flags if f.startswith('ctl_')), lenses=out)


def mat_islands(name):
    out = {}
    for n in MID['lenses']:
        me = bpy.data.objects[n].data; s = {i for i, m in enumerate(me.materials) if m and m.name == name}
        isl = tier_islands(me, s) if s else []
        out[n] = dict(islands=len(isl), small=sum(1 for _, a_ in isl if a_ < SMK['gates']['island_min_mm2']),
                      areas_mm2=sorted(round(a_, 3) for _, a_ in isl)[-4:])
    return out


def smoke_main(a):
    out = a[1]; flags = set(a[2:]); rep = dict(mode='smoke', flags=sorted(flags))
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    snap = {o.name: (o.matrix_world.copy(), np.array([tuple(v.co) for v in o.data.vertices])) for o in objs}
    names = (MID['smoke_mid_name'], MID['sep_light_name'], SMK['frame_name'], SMK['block_name'], SMK['chrome_name'])
    isl0 = {k: mat_islands(k) for k in names}
    g0 = {n: mid_grid(bpy.data.objects[n]) for n in MID['lenses']}; cols0 = {n: mid_columns(g0[n]) for n in g0}
    rep['topo_before'] = {n: topo(bpy.data.objects[n].data) for n in MID['lenses']}
    item_smoke(rep, flags)
    bpy.context.view_layer.update()
    rep['topo_after'] = {n: topo(bpy.data.objects[n].data) for n in MID['lenses']}
    g1 = {n: mid_grid(bpy.data.objects[n]) for n in MID['lenses']}; cols1 = {n: mid_columns(g1[n]) for n in g1}
    div1 = {n: mid_dividers(g1[n]) for n in g1}
    moved = {}
    for o in objs:
        M0, V0 = snap[o.name]; V1 = np.array([tuple(v.co) for v in o.data.vertices[:len(V0)]])
        d = float(np.abs(V1 - V0).max()) if len(V0) else 0.0
        dm = max(abs(x) for r in (o.matrix_world - M0) for x in r)
        if d > 1e-6 or dm > 1e-6 or (o.name not in MID['lenses'] and len(o.data.vertices) != len(V0)): moved[o.name] = dict(vert=d, matrix=dm)
    rng = lambda C, k: [min(c[k] for c in C), max(c[k] for c in C)] if C else None
    rep['separators_before'] = {n: dict(columns=len(cols0[n]), lower=rng(cols0[n], 'lower'), upper=rng(cols0[n], 'upper')) for n in cols0}
    rep['separators_after'] = {n: dict(columns=len(cols1[n]), lower=rng(cols1[n], 'lower'), upper=rng(cols1[n], 'upper')) for n in cols1}
    rep['dividers_after'] = div1; rep['moved'] = moved
    isl1 = {k: mat_islands(k) for k in names}; rep['islands_before'], rep['islands_after'] = isl0, isl1
    G = SMK['gates']; L = MID['lenses']; W = rep['smoke']['strip_mm']; g = {}
    g['strip_width_geom'] = all(abs(x - W) <= G['strip_geom_tol_mm'] for n in L for x in rep['separators_after'][n]['lower'])
    g['upper_sep_unchanged'] = all(abs(rep['separators_after'][n]['upper'][i] - rep['separators_before'][n]['upper'][i]) <= 0.005 for n in L for i in (0, 1))
    g['dividers_none'] = all(div1[n]['runs'] <= MID['gates']['divider_runs_max'] for n in L)
    g['colour_only_nothing_moved'] = not moved
    g['open_nonmanifold_unchanged'] = all(rep['topo_after'][n]['open'] == rep['topo_before'][n]['open'] and
                                          rep['topo_after'][n]['nonmanifold'] == rep['topo_before'][n]['nonmanifold'] for n in L)
    bl = isl1[SMK['block_name']][SMK['block_lens']]; plan = rep['smoke']['lenses'][SMK['block_lens']]['block'].get('area_plan_mm2')
    g['block_two_islands'] = bl['islands'] == 2 and bool(plan) and all(abs(a_ / plan - 1) <= G['block_area_tol'] for a_ in bl['areas_mm2'])
    g['no_small_islands'] = (all(isl1[k][n]['small'] == 0 for k in (SMK['block_name'], SMK['frame_name']) for n in L) and
                             all(isl1[k][n]['small'] <= isl0[MID['sep_light_name'] if k == SMK['chrome_name'] else k][n]['small']
                                 for k in (MID['smoke_mid_name'], MID['sep_light_name'], SMK['chrome_name']) for n in L))
    rep['gates'] = g
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    json.dump(rep, open(out.rsplit('.', 1)[0] + '.json', 'w'), indent=1)
    print('SMOKE', json.dumps(rep['smoke'])); print('SEP', json.dumps(rep['separators_before']), json.dumps(rep['separators_after']))
    print('ISL', json.dumps(isl1)); print('MOVED', json.dumps(moved)); print('GATES', json.dumps(g))


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'mid': return mid_main(a)
    if a[0] == 'smoke': return smoke_main(a)
    assert a[0] == 'build', a
    out = a[1]; flags = set(a[2:]); rep = dict(flags=sorted(flags))
    base_v = {n: np.array([tuple(v.co) for v in bpy.data.objects[n].data.vertices]) for n in LENSES}
    rep['topo_before'] = {n: topo(bpy.data.objects[n].data) for n in LENSES}
    rep['overlap_before'] = {n: self_overlaps(bpy.data.objects[n]) for n in LENSES}
    rep['side_before'] = side_edges()
    air0, ids = seat_air()
    rep['seat_before'] = air0
    if 'a' in flags or 'ctl_uniform' in flags: item_a(rep, uniform='ctl_uniform' in flags)
    if 'b' in flags: item_b(rep)
    if 'ctl_rigid' in flags: ctl_rigid(rep)
    bpy.context.view_layer.update()
    rep['topo_after'] = {n: topo(bpy.data.objects[n].data) for n in LENSES}
    rep['overlap_after'] = {n: self_overlaps(bpy.data.objects[n]) for n in LENSES}
    rep['side_after'] = side_edges()
    rep['seat_after'], _ = seat_air(ids)
    rep['orig_vert_move_max'] = {n: float(np.abs(np.array([tuple(bpy.data.objects[n].matrix_world @ v.co) for v in
                                 bpy.data.objects[n].data.vertices[:len(base_v[n])]]) - base_v[n]).max()) for n in LENSES}
    sb, sa = rep['side_before'], rep['side_after']
    rep['side_shift'] = {k: (round(sa[k] - sb[k], 3) if sa[k] is not None and sb[k] is not None else None) for k in sb}
    g = {}
    g['open_nonmanifold_unchanged'] = all(rep['topo_after'][n]['open'] == rep['topo_before'][n]['open'] and
                                          rep['topo_after'][n]['nonmanifold'] == rep['topo_before'][n]['nonmanifold'] for n in LENSES)
    g['no_new_self_intersections'] = all(rep['overlap_after'][n] <= rep['overlap_before'][n] for n in LENSES)
    g['seat_air_le_0.05'] = all((rep['seat_after'][n]['max_air'] or 0) <= SEAT_AIR for n in LENSES)
    g['silhouette_pinned'] = all(v <= 1e-6 for v in rep['orig_vert_move_max'].values())
    sh = rep['side_shift']
    g['b_lower_shift_0.6_0.9'] = all(sh[f'{s},{z}'] is not None and 0.6 <= sh[f'{s},{z}'] <= 0.9 for s in (-1, 1) for z in (20.12, 21.23))
    g['b_upper_held_le_0.2'] = all(sh[f'{s},25.75'] is not None and abs(sh[f'{s},25.75']) <= 0.2 for s in (-1, 1))
    g['b_symmetric'] = all(abs((sh[f'-1,{z}'] or 0) - (sh[f'1,{z}'] or 0)) <= 0.05 for z in (19.6, 20.12, 21.23, 22.82, 24.41, 25.75))
    rep['gates'] = g
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    json.dump(rep, open(out.rsplit('.', 1)[0] + '.json', 'w'), indent=1)
    print('GATES', json.dumps(g)); print('SIDE_SHIFT', json.dumps(sh))
    print('A', json.dumps(rep.get('a'))); print('B', json.dumps(rep.get('b')))
    print('SEAT', json.dumps(rep['seat_before']), json.dumps(rep['seat_after']))
    print('TOPO', json.dumps(rep['topo_before']), json.dumps(rep['topo_after']), json.dumps(rep['overlap_before']), json.dumps(rep['overlap_after']))


if __name__ == '__main__':
    main()
