"""Boot skin (REVIEW.md Steps 184-186, 189 and 190): the boot end, both rear quarters and the lid's rear face get one clean new skin
over the old body.

    Blender -b IN.blend --python-exit-code 1 -P scripts/bootskin.py -- build OUT.blend [r70|a|s189|f0|s186|s185|s184|ctl_none] [--report OUT.json]
    Blender -b STEP225.blend --python-exit-code 1 -P scripts/bootskin.py -- filler-seat OUT.blend

Needs scipy and scikit-image in Blender's Python: set ANTARES_BPYLIB to a directory made once with
    <Blender's python3> -m pip install --target DIR --no-deps scipy scikit-image lazy_loader

Target solid T: the deck between the lid shut lines; on each rear quarter a convex rolled shoulder (Step 185, round 21
R67) that leaves the deck tangent at U (|y| 23.4, z 32.4-32.55 over x 50-60, falling to 30.8 at x 72) and turns down as
one cubic into a crisp crease C at lamp-top height (z 27.4, radius 0.26, entry slope -3.2); a straight flank from the skin
at z 24 to C; and a rear face x <= x_r(|y|) whose straight hip runs from the lid corner (70.6, 21.5, 31.1) over the knee
(70.5, 23.4, 31.0) to the lamp's outer top corner (69.8, 25.6, 27.6). Variant s184 is Step 184's flat shoulder facet
(chord U-C, about 52 deg) with the sky lobe in the paint. The old body had a 4-10 mm chamfer there (rear face at z 31:
x 66.3 at |y| 23, 60.8 at |y| 24). The deck is the old deck, fitted per |y| column by one quadratic aft of x 60, so the
lid's rear edge is T's own 1.0 mm rounding and runs straight across. Step 186 (variant a): aft of x 68 the deck runs on
straight at its own slope (deck_lin) instead of the quadratic's droop, and the centre rounding of the rear edge is 0.35 mm
(rH_in), so the lid ends in a crisp edge over a taller rear face; tailwarp.py then sets its height and position.
Variant s185 is Step 185.
Field F = (1 - w) D_old + w D_T on a 0.1 mm grid per side (|y| 0-29.5); the patch is its zero level (marching cubes) where
w > w_min, with shading normals from grad F. w is 1 on the quarters, the hips and the whole rear face of the lid; it fades
to the old body over x 45.5-54 on the shoulder, over |y| 13-18.5 and x 62-68 on the deck and over z 23.6-24.4 on the
flank, and the patch is cut at the lamp tops. Where w is small the patch takes the old skin's own shading normals
(nblend) and the old skin is sunk under it gradually (sink_k), so the hand-off shows no ridge and no outline on the lid.
The old skin under the patch is removed; under its fading edges it is sunk below F (at most 0.5 mm). The lid shut-line
strips are laid straight in plan (|y| from 20.74 at x 54 to 20.7 at x 70, Step 189; 21.4 before) and onto the new surface. Variant ctl_none is the no-op
control. Run after finish5.py and before paint2.py; Step 186 runs tailwarp.py after paint2.py.
Step 190 (variant a; s189 rebuilds Step 189): the patch covers the whole deck aft of x 50.5-53 (wy_x); the deck is fitted
(deck_fit) with its rear edge levelled per |y| column (edge_face, edge_corr) and the old shut-line groove left out
(groove_fill, its coefficients smoothed along x, groove_sigma); ahead of x 52-57 the deck is f0's and ahead of x 50.5-53
Step 189's own (x_fade, T_x0), so nothing ahead of x 50.5 changes. The lid's rear-face rounding grows from rH_in at the
centre to rH outboard (rH_in_out), and outboard of the shut line the rear corner's round grows by 0.85 mm over |y|
22.6-23.9 (rH_corner) so the corner rolls down towards the lamp. tailwarp.py levels the edge lane by lane and lidroll.py
then sets the lid's outer band and the rear corner.

Variant r70 retains field 3's rear design (Addenda 1d, 1d-K and 1d-K5) on the immutable Step 190 input, with field 4's
native join represented by Blender mesh proximity. It constructs separate
top and flank branches, the angle-correct plan corner and variable top round, and the ruled smooth quartic face foot.
build_r70(out, rep, preflight=True) returns the production construction before meshing or changing any mesh.
Run paint2.py build with cand3 --boot-only afterwards, but neither tailwarp.py nor lidroll.py: their accepted lower-tail moves are already in the
input. Faces forward of the matched x54 section and below the upper region are retained.
"""
import json, math, os, sys
if os.environ.get('ANTARES_BPYLIB'):
    sys.path.insert(0, os.environ['ANTARES_BPYLIB'])
import bpy
import numpy as np
import mathutils
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
from scipy.interpolate import PchipInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.optimize import brentq, minimize_scalar
from skimage.measure import find_contours
import bmesh
from skimage.measure import marching_cubes

CFG = dict(
    tx=[44, 50, 55, 60, 65, 68, 72], zU=[32.4, 32.4, 32.2, 31.8, 31.4, 31.15, 30.8], yC=[27.2, 27.2, 27.2, 26.9, 26.3, 25.5, 24.9],
    yU=23.4, zC=27.4, z_foot=24.0, y_deck=19.0, rU=0.72, rC=0.26, rH=1.0,
    xr_y=[0, 15, 19, 21.5, 23.4, 25.6, 28.0], xr_x=[72.25, 71.8, 71.1, 70.6, 70.5, 69.8, 69.0],
    xs0=54.0, ys1=21.4, h=0.1, box=(43.0, 74.5, 0.0, 29.5, 22.5, 35.5), wr=(66.0, 68.0), lf_xr=(66.6, 67.4),
    wx=(48.6, 53.0), wy=(14.5, 17.5), wz=(23.6, 24.4), pin=(0.02, 0.15), zl_lamp=27.27, xl=(66.15, 66.4), fin_dot=0.3, lf_x=(64.5, 66.2), lf_z=(27.25, 27.75), zl_trim=27.62, dt_cut=(1.2, 2.2), w_min=0.03, sink=0.25,
    outer_dot=0.25, lift=0.05, lobe=(42.0, 72.5, 0.40), lobe_bins=64, lobe_x=(48.6, 58.0), lean=-0.2, z_lean=28.6, rH_in=1.0, xs_line=48.6, roll=None, sink_k=2.0, nblend=0.0, line_hw=0.13, sink0=0.03, band=1.2, sur=(0.3, 2.5), sink_cap=0.5, cover_w=0.5,
    lines=['seam_core', 'shut_gap'], lamps=['tail_lamp_p1_lens', 'tail_panel_p1_lens', 'tail_lamp_side_trim'])
S185 = dict(roll=(1.0, 3.2), zU=[32.4, 32.4, 32.55, 32.40, 32.06, 31.56, 30.8], lobe=(42.0, 72.5, 0.0), wx=(45.5, 54.0), w_min=0.005,
            wr=(62.0, 68.0), wy=(13.0, 18.5), sink_k=6.0, nblend=0.35)
S186 = dict(S185, rH_in=0.35, deck_lin=68.0)
S189 = dict(S186, ys1_line=20.7)
F1 = dict(S189, deck_fit=dict(x=(47.0, 67.5), deg=(6, 4), x_apply=68.2), shelf_blend=1.5, wy=(-2.0, -1.0))
F0 = dict(S189, shelf_blend=1.5)
E2 = dict(S189, deck_fit=dict(x=(50.5, 68.0), deg=(6, 4), x_apply=68.2), shelf_blend=0.8, wy=(-2.0, -1.0), y_deck=21.5,
          edge_face=(1.0, 12.0), rH_y=(20.7, 23.0))
E3 = dict(E2, deck_fit=dict(x=(50.5, 68.0), deg=(6, 4), x_apply=68.2, keep_centre=True),
          edge_corr=([-0.07691145, 0.79215143, -0.76487107, 0.28790767], 20.7))
E4 = dict(E3, deck_fit=dict(x=(52.0, 68.0), deg=(6, 4), x_apply=68.2, keep_centre='visible', x_blend=(54.0, 56.0)))
E5 = dict(E4, x_fade=dict(base='s189', x=(53.0, 59.0)))
E6 = dict(E4, x_fade=dict(base='s189', x=(52.5, 56.0)))
E7 = dict(E4, groove_fill=(15.0, 44.0, 58.0, 0.015))
E9 = dict(E7, x_fade=dict(base='s189', x=(52.0, 55.5)))
E10 = dict(E9, zU_follow=(52.0, 55.0, 66.0, 68.0))
E11 = dict(E7, x_fade=dict(base='f0', x=(53.0, 59.0)))
E12 = dict(E11, zU_follow=(48.0, 56.0, 66.0, 68.0))
E13 = dict(E11, hip_drop=([20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0, 25.5], [0.0, 0.01, 0.03, 0.17, 0.29, 0.41, 0.53, 0.50, 0.31, 0.10, 0.0], (53.5, 58.0, 62.0, 67.5)))
F2 = dict(E11, wy=(13.0, 18.5), wy_x=(50.5, 53.0), groove_sigma=7.5, x_fade=dict(base='f0', x=(52.0, 57.0), base0='s189', x0=(50.5, 53.0)))
F10G = dict(F2, rH_in_out=(0.10, 18.0, 19.5), hip_roll=dict(mode='ramp0', K=-0.004, k=0.03, lift=0.12, m=(50.5, 57.0, 66.11, 68.36), b=(18.5, 20.75, 25.0, 25.75), fit=(15.0, 19.0)))
F10H = dict(F10G, hip_roll=dict(F10G['hip_roll'], lift=0.1854))
F10I = dict(F10H, T_x0=dict(base='s189', x=(50.5, 53.0)))
F10F = dict(F2, rH_in_out=(0.10, 18.0, 19.5), hip_roll=dict(K=-0.003, k=0.25, m=(50.5, 57.0, 65.5, 67.5), b=(18.5, 20.75, 25.0, 25.75), fit=(15.0, 19.0)))
F10LB = dict({k_: v_ for k_, v_ in F10I.items() if k_ != 'hip_roll'}, rH_corner=(0.85, 22.6, 23.9))
VARIANTS = {'a': F10LB, 'f10i': F10I, 'f10h': F10H, 'f10g': F10G, 'f10f': F10F, 'f2': F2, 'e13': E13, 'e12': E12, 'e11': E11, 'e10': E10, 'e9': E9, 'e7': E7, 'e6': E6, 'e5': E5, 'e4': E4, 'e3': E3, 'e2': E2, 'f1': F1, 'f0': F0, 's189': S189, 's186': S186, 's185': S185, 's184': {}, 'ctl_none': dict(off=True)}


def sstep(a, b, v):
    t = np.clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def arr(me, coll, attr, n, k=3, dt=np.float64):
    a = np.zeros(n * k, dt); getattr(me, coll).foreach_get(attr, a); return a.reshape(-1, k) if k > 1 else a


def rnd_int(a, b, r):
    return np.minimum(-r, np.maximum(a, b)) + np.hypot(np.maximum(r + a, 0), np.maximum(r + b, 0))


def _r70_clip(points, faces, normals, materials, cut, outside, attributes=None):
    p = np.asarray(points, float); f = np.asarray(faces, np.int64)
    if not outside:
        # Clip at Blender's stored x coordinate so a seam vertex cannot spawn two sub-ULP edges.
        p = p.copy()
        p[p[:, 0].astype(np.float32) == 54, 0] = 54.
    dx = p[:, 0] - 54; dz = p[:, 2] - cut(np.abs(p[:, 1]))
    if outside:
        keep = (dx[f] <= 1e-10).all(1) | (dz[f] <= 1e-10).all(1)
        discard = (dx[f] >= -1e-10).all(1) & (dz[f] >= -1e-10).all(1)
    else:
        keep = (dx[f] >= -1e-10).all(1) & (dz[f] >= -1e-10).all(1)
        discard = (dx[f] < -1e-10).all(1) | (dz[f] < -1e-10).all(1)
    mixed = ~(keep | discard)
    vertices = list(p); ff = list(f[keep])
    nn = list(normals[keep]) if normals is not None else None
    mm = list(materials[keep]) if materials is not None else None
    attributes = {} if attributes is None else attributes
    attribute_faces = {key: list(values[keep]) for key, values in attributes.items()}
    edge_cache = {}

    def value(i, axis):
        q = vertices[i]
        return q[0] - 54 if axis == 0 else q[2] - float(cut(abs(q[1])))

    def clip(poly, ns, axis, positive, attrs):
        result, rn = [], [] if ns is not None else None
        result_attrs = {key: [] for key in attrs}
        for j in range(len(poly)):
            a, b = poly[j - 1], poly[j]
            va, vb = value(a, axis), value(b, axis)
            ia = va >= -1e-10 if positive else va <= 1e-10
            ib = vb >= -1e-10 if positive else vb <= 1e-10
            if ia != ib:
                pa, pb = vertices[a], vertices[b]
                t = va / (va - vb)
                if axis == 2:
                    if abs(va) < 1e-9: t = 0.0
                    elif abs(vb) < 1e-9: t = 1.0
                    else:
                        t = brentq(lambda u: (pa[2] + u * (pb[2] - pa[2]))
                                   - float(cut(abs(pa[1] + u * (pb[1] - pa[1])))), 0, 1, xtol=1e-12)
                key = (axis, min(a, b), max(a, b))
                if key not in edge_cache:
                    if t <= 1e-10:
                        edge_cache[key] = a
                    elif t >= 1 - 1e-10:
                        edge_cache[key] = b
                    else:
                        q = pa + t * (pb - pa)
                        if axis == 0: q[0] = 54.0
                        edge_cache[key] = len(vertices); vertices.append(q)
                result.append(edge_cache[key])
                if ns is not None:
                    n = ns[j - 1] + t * (ns[j] - ns[j - 1])
                    rn.append(n / max(np.linalg.norm(n), 1e-12))
                for key, values in attrs.items():
                    result_attrs[key].append(values[j - 1] + t * (values[j] - values[j - 1]))
            if ib:
                result.append(b)
                if ns is not None: rn.append(ns[j])
                for key, values in attrs.items(): result_attrs[key].append(values[j])
        return result, rn, result_attrs

    def emit(poly, ns, material, attrs):
        for j in range(1, len(poly) - 1):
            ids = [poly[0], poly[j], poly[j + 1]]
            if len(set(ids)) < 3: continue
            a, b, c = (vertices[i] for i in ids)
            if np.linalg.norm(np.cross(b - a, c - a)) < 1e-12: continue
            ff.append(ids)
            if nn is not None: nn.append([ns[0], ns[j], ns[j + 1]])
            if mm is not None: mm.append(material)
            for key, values in attrs.items(): attribute_faces[key].append([values[0], values[j], values[j + 1]])

    for i in np.flatnonzero(mixed):
        poly = f[i].tolist(); ns = normals[i] if normals is not None else None
        material = materials[i] if materials is not None else None
        attrs = {key: values[i] for key, values in attributes.items()}
        if outside:
            front, fn, fa = clip(poly, ns, 0, False, attrs); emit(front, fn, material, fa)
            back, bn, ba = clip(poly, ns, 0, True, attrs)
            if len(back) >= 3:
                low, ln, la = clip(back, bn, 2, False, ba); emit(low, ln, material, la)
        else:
            back, bn, ba = clip(poly, ns, 0, True, attrs)
            if len(back) >= 3:
                high, hn, ha = clip(back, bn, 2, True, ba); emit(high, hn, material, ha)
    corner_splits = 0
    if outside:
        # The lower cut subdivides the x54 edge on both sides, including wholly kept faces.
        split_edges = {
            (a, b): mid for (axis, a, b), mid in edge_cache.items()
            if axis == 2 and mid not in (a, b)
            and abs(vertices[a][0] - 54) < 1e-8 and abs(vertices[b][0] - 54) < 1e-8
        }
        plane = np.abs(np.asarray(vertices)[:, 0] - 54) < 1e-8
        for i in np.flatnonzero(plane[np.asarray(ff, np.int64)].sum(1) >= 2):
            tri = ff[i]
            for e in range(3):
                a, b, c = tri[e], tri[(e + 1) % 3], tri[(e + 2) % 3]
                mid = split_edges.get((min(a, b), max(a, b)))
                if mid is None: continue
                ff[i] = [a, mid, c]; ff.append([mid, b, c])
                if nn is not None:
                    old = nn[i]; d = vertices[b] - vertices[a]
                    t = np.dot(vertices[mid] - vertices[a], d) / np.dot(d, d)
                    n = old[e] + t * (old[(e + 1) % 3] - old[e])
                    n /= max(np.linalg.norm(n), 1e-12)
                    nn[i] = [old[e], n, old[(e + 2) % 3]]
                    nn.append([n, old[(e + 1) % 3], old[(e + 2) % 3]])
                if mm is not None: mm.append(mm[i])
                for key, values in attribute_faces.items():
                    old = values[i]; d = vertices[b] - vertices[a]
                    t = np.dot(vertices[mid] - vertices[a], d) / np.dot(d, d)
                    v = old[e] + t * (old[(e + 1) % 3] - old[e])
                    values[i] = [old[e], v, old[(e + 2) % 3]]
                    values.append([v, old[(e + 1) % 3], old[(e + 2) % 3]])
                corner_splits += 1
                break
    stats = dict(whole_faces_kept=int(keep.sum()), whole_faces_removed=int((discard & ~keep).sum()),
                 boundary_faces_split=int(mixed.sum()), cut_corner_splits=corner_splits)
    if attributes:
        stats['corner_attributes'] = {key: np.asarray(values) for key, values in attribute_faces.items()}
    return (np.asarray(vertices), np.asarray(ff, np.int64),
            np.asarray(nn) if nn is not None else None,
            np.asarray(mm, np.int64) if mm is not None else None, stats)


def _r70_collapse_slivers(points, faces):
    # Resolve grid-corner coincidences on the generated half before mirroring.
    stored = points.astype(np.float32).astype(float)
    while True:
        tri = stored[faces]
        area2 = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
        small = faces[area2 < 2e-9]
        if not len(small):
            return faces
        remap = np.arange(len(points))
        for ids in small:
            edges = np.linalg.norm(stored[ids] - stored[np.roll(ids, -1)], axis=1)
            i = int(edges.argmin())
            if edges[i] > .00005:
                raise RuntimeError('nonlocal generated sliver')
            a, b = sorted((ids[i], ids[(i + 1) % 3]), key=lambda j: (points[j, 1] != 0, j))
            remap[b] = a
        while not np.array_equal(remap, remap[remap]):
            remap = remap[remap]
        faces = remap[faces]
        faces = faces[(faces != np.roll(faces, 1, axis=1)).all(1)]


def _r70_weld(points, faces, normals, materials, source_vertices, cut, diagnostics=None):
    p = points.copy(); f = faces.copy(); n = normals.copy()
    edges = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    edges, counts = np.unique(edges, axis=0, return_counts=True)
    front = (np.abs(p[edges, 0] - 54) < 1e-8).all(1)
    front &= (p[edges, 2] >= cut(np.abs(p[edges, 1])) - 1e-8).all(1)
    boundary = edges[front & (counts == 1)]
    old_edges = boundary[(boundary < source_vertices).all(1)]
    new_edges = boundary[(boundary >= source_vertices).all(1)]
    ov = np.unique(old_edges); nv = np.unique(new_edges)
    if len(ov) < 4 or len(nv) < 4:
        raise RuntimeError('missing source/new x54 cut boundaries')
    mapping = np.arange(len(p)); parents = np.arange(len(ov))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]; i = parents[i]
        return i

    for i, j in cKDTree(p[ov]).query_pairs(1e-6):
        parents[root(j)] = root(i)
    mapping[ov] = ov[np.array([root(i) for i in range(len(ov))])]
    old_edges = np.unique(np.sort(mapping[old_edges], axis=1), axis=0)
    old_edges = old_edges[old_edges[:, 0] != old_edges[:, 1]]

    def graph(es):
        adjacency = {}
        for a, b in es:
            adjacency.setdefault(int(a), set()).add(int(b)); adjacency.setdefault(int(b), set()).add(int(a))
        return adjacency

    adjacency = graph(old_edges)
    endpoints = [i for i, neighbors in adjacency.items() if len(neighbors) == 1]
    if len(endpoints) == 4:
        middle = sorted(endpoints, key=lambda i: abs(p[i, 1]))[:2]
        if np.linalg.norm(p[middle[0]] - p[middle[1]]) > 0.005:
            raise RuntimeError('source centre split exceeds front-weld tolerance')
        mapping[middle[1]] = middle[0]
        mapping = mapping[mapping]
        old_edges = np.unique(np.sort(mapping[old_edges], axis=1), axis=0)
        old_edges = old_edges[old_edges[:, 0] != old_edges[:, 1]]
        adjacency = graph(old_edges)
        endpoints = [i for i, neighbors in adjacency.items() if len(neighbors) == 1]
    if len(endpoints) != 2 or any(len(v) > 2 for v in adjacency.values()):
        raise RuntimeError('source x54 cut is not one section curve')
    order = [min(endpoints, key=lambda i: p[i, 1])]; previous = None
    while True:
        candidates = adjacency[order[-1]] - ({previous} if previous is not None else set())
        if not candidates: break
        following = next(iter(candidates)); previous = order[-1]; order.append(following)
        if len(order) > len(adjacency): raise RuntimeError('loop in source x54 cut')
    if len(order) != len(adjacency): raise RuntimeError('disconnected source x54 cut')
    order = np.asarray(order); a = p[order[:-1]]; b = p[order[1:]]
    segment = b - a; length = np.linalg.norm(segment, axis=1)
    if (length < 1e-10).any(): raise RuntimeError('zero-length source cut edge')
    ss = np.r_[0, np.cumsum(length)]
    k = min(8, len(a)); nearest = cKDTree((a + b) * 0.5).query(p[nv], k=k)[1]
    nearest = np.asarray(nearest).reshape(len(nv), k)
    aa, dd = a[nearest], segment[nearest]
    t = np.clip(np.sum((p[nv, None] - aa) * dd, axis=2) / np.sum(dd * dd, axis=2), 0, 1)
    q = aa + t[:, :, None] * dd
    distance = np.linalg.norm(p[nv, None] - q, axis=2); best = distance.argmin(1)
    target = q[np.arange(len(nv)), best].copy()
    si = nearest[np.arange(len(nv)), best]; st = t[np.arange(len(nv)), best]
    foot = np.abs(p[nv, 2] - cut(np.abs(p[nv, 1]))) < 1e-8
    ends = p[order[[0, -1]]]
    side = np.linalg.norm(p[nv, None] - ends, axis=2).argmin(1)
    target[foot] = ends[side[foot]]
    si[foot] = np.where(side[foot] == 0, 0, len(segment) - 1); st[foot] = side[foot]
    snap = np.linalg.norm(p[nv] - target, axis=1)
    if snap.max() > 0.005:
        i = int(snap.argmax())
        raise RuntimeError('x54 weld exceeds 0.005 mm: ' + str((float(snap[i]), p[nv[i]].tolist())))
    originals = p[nv].copy(); p[nv] = target
    ns = ss[si] + st * length[si]
    candidates = sorted([(float(s), int(i), 0) for s, i in zip(ss, order)]
                        + [(float(s), int(i), 1) for s, i in zip(ns, nv)])
    union_s, union_v = [], []
    for s, i, kind in candidates:
        if union_s and s - union_s[-1] < 1e-6:
            mapping[i] = union_v[-1]
        else:
            union_s.append(s); union_v.append(i); mapping[i] = i
    union_s, union_v = np.asarray(union_s), np.asarray(union_v)
    mapping = mapping[mapping]; f = mapping[f]
    parameter = np.full(len(p), np.nan); parameter[union_v] = union_s
    on_plane = (np.abs(p[f, 0] - 54) < 1e-8).all(1)
    if on_plane.any():
        ids = np.flatnonzero(on_plane)
        neighbors = {}
        touching = np.flatnonzero(np.isin(f, np.unique(f[ids])).sum(1) >= 2)
        for i in touching:
            for e in range(3):
                edge = tuple(sorted((int(f[i, e]), int(f[i, (e + 1) % 3]))))
                neighbors.setdefault(edge, []).append(int(i))
        captured = []
        for i in ids:
            raw, snapped = points[faces[i]], p[f[i]]
            cr = np.cross(raw[1] - raw[0], raw[2] - raw[0])
            cs = np.cross(snapped[1] - snapped[0], snapped[2] - snapped[0])
            length = np.linalg.norm(cr)
            adjacent = set()
            for e in range(3):
                adjacent.update(neighbors[tuple(sorted((int(f[i, e]), int(f[i, (e + 1) % 3]))))])
            adjacent.discard(int(i))
            captured.append(dict(
                face=int(i), source=bool((faces[i] < source_vertices).all()),
                input_indices=faces[i].tolist(), snapped_indices=f[i].tolist(),
                input_points=raw.tolist(), snapped_points=snapped.tolist(),
                cut_parameters=[float(v) if np.isfinite(v) else None for v in parameter[f[i]]],
                input_area_mm2=float(length / 2), snapped_area_mm2=float(np.linalg.norm(cs) / 2),
                input_normal=(cr / length).tolist() if length else None, neighbors=sorted(adjacent)))
        if diagnostics is not None: diagnostics.write_text(json.dumps(captured, indent=1))
        print('R70_CUT_FACES', len(captured), str(diagnostics), flush=True)
    collinear = np.zeros(len(f), bool)
    candidates = np.flatnonzero(on_plane & (faces >= source_vertices).all(1))
    if len(candidates):
        raw = points[faces[candidates]]
        side_lengths = np.linalg.norm(raw - np.roll(raw, 1, axis=1), axis=2).max(1)
        area2 = np.linalg.norm(np.cross(raw[:, 1] - raw[:, 0], raw[:, 2] - raw[:, 0]), axis=1)
        # A near-plane numerical sliver must be classified before projection can inflate it.
        collinear[candidates] = area2 <= 1e-8 * side_lengths
    collinear_count = int(collinear.sum())
    if collinear_count:
        print('R70_COLLINEAR_CUT_SLIVERS', collinear_count, flush=True)
        welded = _r70_weld(points, faces[~collinear], normals[~collinear], materials[~collinear],
                           source_vertices, cut)
        welded[-1]['collinear_cut_slivers'] += collinear_count
        return welded
    split = np.isfinite(parameter[f]).sum(1) >= 2
    ff, nn, mm = list(f[~split]), list(n[~split]), list(materials[~split])
    for i in np.flatnonzero(split):
        tri, ns_ = f[i], n[i]
        if len(set(tri)) < 3: continue
        es = [e for e in range(3) if np.isfinite(parameter[tri[e]]) and np.isfinite(parameter[tri[(e + 1) % 3]])]
        if len(es) != 1:
            raw = points[faces[i]]
            raise RuntimeError('coplanar face on x54 weld: ' + json.dumps(dict(
                source=bool((faces[i] < source_vertices).all()), input_points=raw.tolist(),
                snapped_points=p[tri].tolist(),
                input_area_mm2=float(np.linalg.norm(np.cross(raw[1] - raw[0], raw[2] - raw[0])) / 2))))
        e = es[0]; ia, ib, ic = e, (e + 1) % 3, (e + 2) % 3
        sa, sb = parameter[tri[ia]], parameter[tri[ib]]
        between = (union_s > min(sa, sb) + 1e-8) & (union_s < max(sa, sb) - 1e-8)
        chain = union_v[between]
        if sb < sa: chain = chain[::-1]
        chain = np.r_[tri[ia], chain, tri[ib]]
        ratio = (parameter[chain] - sa) / (sb - sa)
        cn = ns_[ia] + ratio[:, None] * (ns_[ib] - ns_[ia])
        cn /= np.maximum(np.linalg.norm(cn, axis=1), 1e-12)[:, None]
        for j in range(len(chain) - 1):
            ids = [chain[j], chain[j + 1], tri[ic]]
            if len(set(ids)) < 3: continue
            ff.append(ids); nn.append([cn[j], cn[j + 1], ns_[ic]]); mm.append(materials[i])
    f = np.asarray(ff, np.int64); n = np.asarray(nn); materials = np.asarray(mm, np.int64)
    max_snap = float(np.linalg.norm(originals - p[mapping[nv]], axis=1).max())
    if max_snap > 0.005: raise RuntimeError('merged x54 weld exceeds tolerance')
    edges = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    edges, counts = np.unique(edges, axis=0, return_counts=True)
    joint = (np.isfinite(parameter[edges])).all(1)
    bad = joint & (counts != 2)
    if bad.any():
        ids = np.flatnonzero(bad)
        raise RuntimeError('open or nonmanifold x54 weld: ' + json.dumps(dict(
            incidence_counts=np.unique(counts[bad], return_counts=True)[0].tolist(),
            incidence_totals=np.unique(counts[bad], return_counts=True)[1].tolist(),
            examples=[dict(points=p[edges[i]].tolist(), parameters=parameter[edges[i]].tolist(),
                           incidence=int(counts[i])) for i in ids[:12]])))
    return p, f, n, materials, dict(max_snap_mm=max_snap, section_vertices=len(union_v),
                                   open_edges=0, nonmanifold_edges=0,
                                   collinear_cut_slivers=collinear_count, anchored_endpoints=int(foot.sum()))


def _r70_body_clip(body, p, cutoff):
    me = body.data
    cv = arr(me, 'loops', 'vertex_index', len(me.loops), k=1, dt=np.int64)
    start = arr(me, 'polygons', 'loop_start', len(me.polygons), k=1, dt=np.int64)
    count = arr(me, 'polygons', 'loop_total', len(me.polygons), k=1, dt=np.int64)
    old_normals = arr(me, 'corner_normals', 'vector', len(me.loops))
    old_mi = arr(me, 'polygons', 'material_index', len(me.polygons), k=1, dt=np.int64)
    old_smooth = arr(me, 'polygons', 'use_smooth', len(me.polygons), k=1, dt=bool)
    uv_layers = {layer.name: arr(layer, 'data', 'uv', len(me.loops), k=2) for layer in me.uv_layers}
    whole = np.array([bool((p[cv[s:s + n], 0] <= 54 + 1e-10).all()
                           or (p[cv[s:s + n], 2] <= cutoff(np.abs(p[cv[s:s + n], 1])) + 1e-10).all())
                      for s, n in zip(start, count)])
    me.calc_loop_triangles()
    tl = arr(me, 'loop_triangles', 'loops', len(me.loop_triangles), dt=np.int64)
    ti = arr(me, 'loop_triangles', 'polygon_index', len(me.loop_triangles), k=1, dt=np.int64)
    selected = ~whole[ti]; tl, ti = tl[selected], ti[selected]
    attrs = {key: values[tl] for key, values in uv_layers.items()}
    attrs['__smooth'] = np.repeat(old_smooth[ti, None, None].astype(float), 3, axis=1)
    bp, bf, bn, bmi, report = _r70_clip(
        p, cv[tl], old_normals[tl], old_mi[ti], cutoff, True, attributes=attrs)
    clipped_attrs = report.pop('corner_attributes')
    # Neighboring crossings can coincide once Blender stores the cut in float32.
    _, ids, inverse = np.unique(bp[len(p):].astype(np.float32), axis=0,
                                return_index=True, return_inverse=True)
    generated = bf >= len(p)
    bf[generated] = len(p) + ids[inverse.ravel()[bf[generated] - len(p)]]
    valid = (bf != np.roll(bf, 1, axis=1)).all(1)
    report['coincident_cut_faces'] = int((~valid).sum())
    bf, bn, bmi = bf[valid], bn[valid], bmi[valid]
    clipped_attrs = {key: values[valid] for key, values in clipped_attrs.items()}
    kept = np.flatnonzero(whole)
    kept_faces = [cv[start[i]:start[i] + count[i]].tolist() for i in kept]
    kept_loops = np.concatenate([np.arange(start[i], start[i] + count[i]) for i in kept]) if len(kept) else np.array([], int)
    smooth = np.r_[old_smooth[kept], clipped_attrs.pop('__smooth')[:, 0, 0] > 0.5]
    return dict(points=bp, faces=kept_faces + bf.tolist(),
                normals=np.vstack([old_normals[kept_loops], bn.reshape(-1, 3)]),
                materials=np.r_[old_mi[kept], bmi], smooth=smooth,
                uvs={name: np.vstack([values[kept_loops], clipped_attrs[name].reshape(-1, 2)])
                     for name, values in uv_layers.items()},
                report=report, whole_source_faces=int(whole.sum()), clipped_faces=len(bf))


def build_r70(out, rep, preflight=False):
    import hashlib
    from pathlib import Path
    from scipy.interpolate import CubicSpline, make_smoothing_spline
    from scipy.optimize import root

    body = bpy.data.objects['body']; skin = bpy.data.objects['boot_skin']
    if skin.get('r70_surface'):
        raise RuntimeError('r70 needs the unmodified source stage, not another r70 output')
    source_sha = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    expected_source = 'f9c68ce47248979c9e6a5d9dfda5a912c77db6d0cfba3fc53494bc2cb648ed2a'
    if source_sha != expected_source:
        raise RuntimeError('r70 requires the immutable S190 source; refit needs a ruling: ' + source_sha)
    R = dict(variant='r70', field='4/bvh-native', source_sha256=source_sha, grid=0.08, frozen={}, retained={})
    editable = {'body', 'boot_skin', 'boot_shut', 'seam_core', 'shut_gap'}

    def fingerprint(o):
        p = arr(o.data, 'vertices', 'co', len(o.data.vertices), dt=np.float32)
        return hashlib.sha256(p.tobytes() + np.asarray(o.matrix_world, np.float64).tobytes()).hexdigest()

    frozen = {o.name: fingerprint(o) for o in bpy.data.objects if o.type == 'MESH' and o.name not in editable}
    trees = []; originals = {}
    for o in (body, skin):
        assert np.allclose(np.array(o.matrix_world), np.array(body.matrix_world)), o.name
        me = o.data; p = arr(me, 'vertices', 'co', len(me.vertices))
        me.calc_loop_triangles(); f = arr(me, 'loop_triangles', 'vertices', len(me.loop_triangles), dt=np.int64)
        originals[o.name] = (p, f)
        f = f[((p[f, 0] > 39) & (p[f, 2] > 26)).all(1)]
        used, inv = np.unique(f, return_inverse=True)
        trees.append(BVHTree.FromPolygons(p[used].tolist(), inv.reshape(-1, 3).tolist()))

    def ray(origin, direction, axis):
        origin = mathutils.Vector(origin); direction = mathutils.Vector(direction)
        hits = [t.ray_cast(origin, direction)[0] for t in trees]
        hit = min((p for p in hits if p is not None),
                  key=lambda p: (p - origin).length_squared, default=None)
        return hit[axis] if hit is not None else np.nan

    def top(x, y):
        values = [ray((x, s * y, 80), (0, 0, -1), 2) for s in (1, -1)]
        values = [z for z in values if np.isfinite(z)]
        return float(np.mean(values)) if values else np.nan

    join_y = np.array([0.0, 28.56]); join_x = np.array([54.0, 54.0])

    def xjoin(ay):
        return np.full_like(np.asarray(ay, float), 54.0)

    def cutoff(ay):
        return 27.27 + 0.35 * (1 - sstep(17.6, 18.2, np.asarray(ay)))

    cy = np.arange(0, 21.501, 0.25)
    cx = np.arange(52.5, 62.001, 0.1)
    cz = np.array([top(x, 0) for x in cx])
    ok = np.isfinite(cz)
    if ok.sum() < 80: raise RuntimeError('missing centre deck source')
    front = CubicSpline(cx[ok], cz[ok], bc_type='natural')
    xlo, zlo = cx[ok][0], cz[ok][0]; mlo = float(front.derivative()(xlo))

    def zcentre(x):
        x = np.asarray(x); t = (x - 62.0) / 8.0
        h = 33.56 - 0.96 * t - 1.26 * t * t + 0.36 * t * t * t
        f = front(np.clip(x, xlo, 62.0))
        f = np.where(x < xlo, zlo + mlo * (x - xlo), f)
        return np.where(x <= 62, f, np.where(x <= 70, h, 31.70 - 0.30 * (x - 70)))

    old_front = np.array([top(float(xjoin(y)), y) for y in cy])
    if not np.isfinite(old_front).all():
        raise RuntimeError('source crown join has missing heights at ' + str(cy[~np.isfinite(old_front)].tolist()))
    cf = zcentre(xjoin(cy)) - old_front
    crown_coef = np.linalg.lstsq(np.c_[(cy / 22) ** 2, (cy / 22) ** 4], cf, rcond=None)[0]
    seat_y = np.arange(0, 23.001, 0.05)
    foot_coef = np.array([71.16451, -0.68754, -1.16306])
    foot_delta = 0.0
    # Enforce the exact named crest ordinate; the published c4 is rounded to four places.
    knee_y = 20.705; knee_radius = 0.543
    crest_c2 = -0.9084
    crest_c4 = (69.625 - 70.575 - crest_c2 * (knee_y / 23) ** 2) / (knee_y / 23) ** 4
    crest_coef = np.array([70.575, crest_c2, crest_c4])
    plan_coef = foot_coef

    def crown(ay):
        return crown_coef[0] * (ay / 22) ** 2 + crown_coef[1] * (ay / 22) ** 4

    def foot(ay):
        a = np.abs(np.asarray(ay))
        return foot_coef[0] + foot_coef[1] * (a / 23) ** 2 + foot_coef[2] * (a / 23) ** 4

    def crest(ay):
        a = np.abs(np.asarray(ay))
        return crest_coef[0] + crest_coef[1] * (a / 23) ** 2 + crest_coef[2] * (a / 23) ** 4

    plan = foot

    def radius_at(ay):
        return 0.8 - (0.8 - knee_radius) * sstep(12.0, knee_y, np.abs(np.asarray(ay)))

    def circle_z_at(ay):
        return 31.33 - radius_at(ay) * math.cos(math.radians(65))

    def circle_x(ay):
        return crest(ay) - radius_at(ay) * math.sin(math.radians(65))

    def lean_unheld(ay):
        a = foot(ay) - circle_x(ay); b = circle_z_at(ay) - 27.5
        ratio = radius_at(ay) / np.hypot(a, b)
        if np.any(np.abs(ratio) > 1):
            raise RuntimeError('foot and crest cannot share the ruled circle')
        return np.arccos(ratio) - np.arctan2(b, a)

    hold_y = 21.5
    hold_lean = float(lean_unheld(hold_y))

    def lean(ay):
        a = np.abs(np.asarray(ay)); w = sstep(hold_y, hold_y + 1.0, a)
        return (1 - w) * lean_unheld(np.minimum(a, hold_y + 1.0)) + w * hold_lean

    def rear(ay, z):
        return foot(ay) - np.tan(lean(ay)) * (np.asarray(z) - 27.5)

    body_cut_data = _r70_body_clip(body, originals['body'][0], cutoff)
    foot_reference_y = np.unique(np.r_[np.arange(0, knee_y, 0.05), knee_y])
    foot_reference_z = 28.50
    source_skin_points, source_skin_faces = originals['boot_skin']
    reference_tree = BVHTree.FromPolygons(source_skin_points.tolist(), source_skin_faces.tolist())
    foot_reference_x = []
    for y in foot_reference_y:
        hits = [reference_tree.ray_cast(mathutils.Vector((80, sign * y, foot_reference_z)),
                                        mathutils.Vector((-1, 0, 0)))[0] for sign in (-1, 1)]
        foot_reference_x.append([hit.x if hit is not None and hit.x >= 54 else np.nan for hit in hits])
    foot_reference_x = np.asarray(foot_reference_x)
    base_foot = float(foot_coef[0])

    def set_foot_delta(delta):
        nonlocal hold_lean
        foot_coef[0] = base_foot + delta
        hold_lean = float(lean_unheld(hold_y))

    def foot_balance(delta):
        set_foot_delta(delta)
        difference = rear(foot_reference_y, foot_reference_z)[:, None] - foot_reference_x
        return float(difference.max() + difference.min())

    face_d0 = rear(foot_reference_y, foot_reference_z)[:, None] - foot_reference_x
    delta_bracketed = True
    if np.isfinite(face_d0).all() and np.max(np.abs(face_d0)) > 0.20:
        low_balance, high_balance = foot_balance(-0.10), foot_balance(0.10)
        delta_bracketed = low_balance * high_balance <= 0
        if delta_bracketed:
            foot_delta = float(brentq(foot_balance, -0.10, 0.10, xtol=1e-12))
        set_foot_delta(foot_delta)
    face_d = rear(foot_reference_y, foot_reference_z)[:, None] - foot_reference_x
    face_fit_passed = bool(delta_bracketed and np.isfinite(face_d).all() and
                           np.max(np.abs(face_d)) <= 0.20 + 1e-8 and
                           np.ptp(face_d) <= 0.40 + 1e-8 and abs(foot_delta) <= 0.10)
    lean_profile = np.degrees(lean(seat_y))
    foot_d2 = 2 * foot_coef[1] + 12 * foot_coef[2] * (seat_y / 23) ** 2
    R['seat'] = dict(coefficients=foot_coef.tolist(), crest_coefficients=crest_coef.tolist(),
                     source='1d-K5 smooth quartic; S190 lower face at common z28.50 is a check only',
                     delta_mm=foot_delta, delta_bracketed=bool(delta_bracketed),
                     face_fit_passed=face_fit_passed, reference_z_mm=foot_reference_z,
                     missing_reference_rays=int((~np.isfinite(foot_reference_x)).sum()),
                     face_difference_range_mm=[float(face_d.min()), float(face_d.max())]
                         if np.isfinite(face_d).all() else None,
                     lean_deg=lean_profile.tolist(),
                     no_inflection=bool(np.all(foot_d2 <= 0) or np.all(foot_d2 >= 0)))
    if np.min(lean_profile) < -0.5 or np.max(lean_profile) > 10:
        raise RuntimeError('ruled quartic foot requires inadmissible lean: ' + str(lean_profile.tolist()))
    if not R['seat']['no_inflection']:
        raise RuntimeError('ruled quartic foot has an inflection')
    if not face_fit_passed and not preflight:
        if rep: Path(rep).write_text(json.dumps(R, indent=1))
        raise RuntimeError('1d-K5 common-height face fit requires a dispute before meshing')

    ly = np.unique(np.r_[np.arange(0, 21.501, 0.125), 12.0, knee_y]); lx = []; le = []
    for y in ly:
        xf = float(xjoin(y)); c = float(crown(y)); ccx = float(circle_x(y)); xt = ccx + 0.2
        radius = float(radius_at(y)); circle_z = float(circle_z_at(y))
        for _ in range(3):
            def base(x):
                return zcentre(x) - c * (1 - (x - xf) / (xt - xf))

            def weight(x):
                return sstep(xt - 3.0, xt, x)

            def nearest(e):
                return minimize_scalar(lambda x: (x - ccx) ** 2 + (base(x) + e * weight(x) - circle_z) ** 2,
                                       bounds=(ccx - 2, ccx + 1), method='bounded', options={'xatol': 1e-10})

            lo = float((circle_z - base(ccx)) / max(float(weight(ccx)), 1e-6))
            e = brentq(lambda v: math.sqrt(nearest(v).fun) - radius, lo, lo + 2.5, xtol=1e-11)
            xt = nearest(e).x
        lx.append(xt); le.append(e)
    lx, le = np.asarray(lx), np.asarray(le)
    tangent_spline = CubicSpline(ly, lx)
    correction_spline = CubicSpline(ly, le)
    correction_extrema = correction_spline.derivative().roots(extrapolate=False)
    correction_extrema = correction_extrema[(correction_extrema >= 0) & (correction_extrema <= 21.5)]
    correction_max = float(np.max(np.abs(correction_spline(np.r_[ly, correction_extrema]))))
    R.update(plan_coefficients=plan_coef.tolist(), crest_coefficients=crest_coef.tolist(),
             crown_coefficients=crown_coef.tolist(),
             end_correction_max=correction_max, join=list(zip(join_y.tolist(), join_x.tolist())))
    if correction_max > 0.40:
        if rep: Path(rep).write_text(json.dumps(R, indent=1))
        raise RuntimeError('r70 crest/face inconsistency: end correction exceeds 0.40 mm')
    print('R70_LANES', json.dumps({k: R[k] for k in ('plan_coefficients', 'crown_coefficients', 'end_correction_max')}), flush=True)

    def lane(x, ay):
        a = np.clip(ay, 0, 21.5); xf = xjoin(a); xt = tangent_spline(a)
        return zcentre(x) - crown(a) * (1 - (x - xf) / (xt - xf)) + correction_spline(a) * sstep(xt - 3, xt, x)

    wx = np.arange(54.0, 68.001, 0.1)
    wy = np.array([ray((x, 40, 27.4), (0, -1, 0), 1) for x in wx])
    if not np.isfinite(wy).all():
        raise RuntimeError('missing ruled flank samples at x=' + str(wx[~np.isfinite(wy)].tolist()))
    width_spline = make_smoothing_spline(wx, wy, lam=0.03)
    width_slope = float(width_spline(68.0, 1))
    width_curvature = float(width_spline(68.0, 2))

    def width(x):
        x = np.asarray(x); d = x - 68.0
        return np.where(x <= 68, width_spline(x),
                        width_spline(68.0) + width_slope * d + 0.5 * width_curvature * d * d)

    yo54 = float(ray((54, 40, 27.4), (0, -1, 0), 1))
    uy = np.r_[np.arange(21.5, yo54 - 0.025, 0.05), yo54]
    uz = np.array([top(54, y) for y in uy]); uz[-1] = 27.4
    if not np.isfinite(uz).all(): raise RuntimeError('missing source shoulder section')
    def parametric_section(yy, zz, lam_max=0.1):
        ss = np.r_[0.0, np.cumsum(np.hypot(np.diff(yy), np.diff(zz)))]
        if np.any(np.diff(ss) <= 0): raise RuntimeError('collapsed source section samples')

        def fitted(lam):
            splines = [make_smoothing_spline(ss, v, lam=lam) for v in (yy, zz)]
            corrections = [(float(v[0] - sp(ss[0])), float(v[-1] - sp(ss[-1])))
                           for sp, v in zip(splines, (yy, zz))]
            error = max(float(np.max(np.abs(sp(ss) + d0 + (d1 - d0) * ss / ss[-1] - v)))
                        for sp, v, (d0, d1) in zip(splines, (yy, zz), corrections))
            return splines, corrections, error

        section_lam = lam_max
        if fitted(section_lam)[2] > 0.01:
            section_lam = brentq(lambda v: fitted(v)[2] - 0.01, 0.0, section_lam, xtol=1e-13)
        splines, corrections, residual = fitted(section_lam)

        def evaluate(s, derivative=0):
            s = np.asarray(s); clipped = np.clip(s, 0, ss[-1]); answer = []
            for sp, (d0, d1) in zip(splines, corrections):
                slope0 = float(sp(0, 1)) + (d1 - d0) / ss[-1]
                slope1 = float(sp(ss[-1], 1)) + (d1 - d0) / ss[-1]
                if derivative == 0:
                    v = sp(clipped) + d0 + (d1 - d0) * clipped / ss[-1]
                    v = v + np.minimum(s, 0) * slope0 + np.maximum(s - ss[-1], 0) * slope1
                elif derivative == 1:
                    v = sp(clipped, 1) + (d1 - d0) / ss[-1]
                else:
                    v = np.where((s >= 0) & (s <= ss[-1]), sp(clipped, derivative), 0.0)
                answer.append(v)
            return np.stack(answer, axis=-1)
        return ss, evaluate, section_lam, residual

    shoulder_s, section, shoulder_lam, shoulder_residual = parametric_section(uy, uz)
    shoulder_table_s = np.linspace(0, shoulder_s[-1], 400)
    shoulder_table = section(shoulder_table_s)
    shoulder_tree = cKDTree(shoulder_table)

    def section_z_at_y(y):
        y = np.asarray(y); shape = y.shape
        seeds = np.searchsorted(shoulder_table[:, 0], y.ravel())
        seeds = np.clip(seeds, 0, len(shoulder_table_s) - 1)
        s = shoulder_table_s[seeds]
        for _ in range(4):
            q = section(s); d = section(s, 1)
            s -= (q[:, 0] - y.ravel()) / np.maximum(d[:, 0], 1e-8)
        return section(s)[:, 1].reshape(shape)

    def raw_height(x, ay):
        x, a = np.broadcast_arrays(np.asarray(x, float), np.asarray(ay, float))
        result = np.asarray(lane(x, a)).copy()
        shoulder = a > 21.5
        if not shoulder.any(): return result
        xx, aa = x[shoulder], a[shoulder]
        z21 = lane(xx, np.full_like(aa, 21.5))
        u = (aa - 21.5) * (yo54 - 21.5) / (width(xx) - 21.5)
        zs = section_z_at_y(21.5 + u)
        zq = 27.4 + (z21 - 27.4) * (zs - 27.4) / (uz[0] - 27.4)
        slope = (z21 - lane(xx, np.full_like(aa, 21.49))) / 0.01
        b = sstep(21.5, 22.0, aa)
        result[shoulder] = (1 - b) * (z21 + slope * (aa - 21.5)) + b * zq
        return result

    front_end = ray((54, 40, 27.27), (0, -1, 0), 1)
    if not np.isfinite(front_end): raise RuntimeError('missing bottom of full x54 source section')
    fy = np.r_[np.arange(0, front_end - 0.01, 0.02), front_end]
    fz = np.array([top(54, y) for y in fy]); fz[-1] = 27.27
    fm = np.array([(top(54.08, y) - top(53.92, y)) / 0.16 for y in fy])
    if not np.isfinite(fz).all(): raise RuntimeError('missing full x54 source section')
    ok = np.isfinite(fm)
    if not ok[fy < 21.5].all(): raise RuntimeError('missing x54 deck source slope')
    fm = CubicSpline(fy[ok], fm[ok], bc_type='natural')(fy)
    fzp = CubicSpline(fy, fz, bc_type='natural')
    fmp = CubicSpline(fy, fm, bc_type='natural')

    def front_z(ay):
        a = np.asarray(ay)
        return fzp(np.clip(a, 0, fy[-1])) + np.maximum(a - fy[-1], 0) * float(fzp.derivative()(fy[-1]))

    def front_m(ay):
        return fmp(np.clip(ay, 0, fy[-1]))
    def height(x, ay):
        x, a = np.broadcast_arrays(np.asarray(x, float), np.asarray(ay, float))
        z = raw_height(x, a).copy(); near = x < 56
        # Native endpoint conditions: the kept section supplies both height and slope.
        if near.any():
            xn, an = x[near], a[near]; xx54 = np.full_like(an, 54.0)
            t = np.clip((xn - 54) / 2.0, 0, 1)
            match_z = front_z(an) - raw_height(xx54, an)
            match_m = front_m(an) - (raw_height(xx54 + 0.01, an) - raw_height(xx54 - 0.01, an)) / 0.02
            z[near] += (2 * t ** 3 - 3 * t ** 2 + 1) * match_z
            z[near] += 2 * (t ** 3 - 2 * t ** 2 + t) * match_m
            z[near] = np.where(xn < 54, front_z(an) + front_m(an) * (xn - 54), z[near])
        return z

    xx54 = np.full_like(fy, 54.0)
    endpoint_error = float(np.abs(height(xx54, fy) - fz).max())
    endpoint_slope = (height(xx54 + 0.002, fy) - height(xx54 - 0.002, fy)) / 0.004
    slope_error = float(np.degrees(np.abs(np.arctan(endpoint_slope) - np.arctan(fm))).max())
    R['front_conditions'] = dict(position_mm=endpoint_error, slope_deg=slope_error)
    if endpoint_error > 0.005 or slope_error > 0.2:
        raise RuntimeError('x54 endpoint conditions exceed tolerance: ' + str(R['front_conditions']))

    def inner(x, ay, z):
        a = np.clip(ay, 0, 21.5); xt = tangent_spline(a); cx_ = circle_x(a)
        radius = radius_at(a); circle_z = circle_z_at(a); face_angle = np.pi / 2 - lean(a)
        qt = np.minimum(x, xt)
        for _ in range(3):
            hz = height(qt, a); hp = height(qt + 0.005, a); hm = height(qt - 0.005, a)
            dh = (hp - hm) / 0.01; ddh = (hp - 2 * hz + hm) / 0.000025
            qt -= ((qt - x) + (hz - z) * dh) / np.maximum(0.1, 1 + dh * dh + (hz - z) * ddh)
            qt = np.minimum(np.maximum(qt, xjoin(a) - 0.5), xt)
        hz = height(qt, a); dh = (height(qt + 0.005, a) - height(qt - 0.005, a)) / 0.01
        best2 = (x - qt) ** 2 + (z - hz) ** 2
        signed = np.sign((z - hz) - (x - qt) * dh) * np.sqrt(best2)
        ht = height(xt, a); angle0 = np.arctan2(xt - cx_, ht - circle_z)
        angle = np.clip(np.arctan2(x - cx_, z - circle_z), angle0, face_angle)
        qx = cx_ + radius * np.sin(angle); qz = circle_z + radius * np.cos(angle)
        d2 = (x - qx) ** 2 + (z - qz) ** 2
        take = d2 < best2
        da = np.sign((x - qx) * np.sin(angle) + (z - qz) * np.cos(angle)) * np.sqrt(d2)
        signed = np.where(take, da, signed); best2 = np.minimum(best2, d2)
        zmax = circle_z + radius * np.cos(face_angle); qz = np.minimum(z, zmax)
        for _ in range(3):
            qx = rear(a, qz); dx = (rear(a, qz + 0.005) - rear(a, qz - 0.005)) / 0.01
            qz -= ((qx - x) * dx + qz - z) / (1 + dx * dx)
            qz = np.minimum(qz, zmax)
        qx = rear(a, qz); dx = (rear(a, qz + 0.005) - rear(a, qz - 0.005)) / 0.01
        d2 = (x - qx) ** 2 + (z - qz) ** 2
        df = np.sign((x - qx) - (z - qz) * dx) * np.sqrt(d2)
        return np.where(d2 < best2, df, signed)

    def top_height(x, ay):
        x, a = np.broadcast_arrays(np.asarray(x), np.asarray(ay))
        sy_ = (width(x) - 21.5) / (yo54 - 21.5)
        sz_ = (height(x, np.full_like(a, 21.5)) - 27.4) / (uz[0] - 27.4)
        u = (a - 21.5) / sy_
        fitted = 27.4 + sz_ * (32.5971 - 0.1073 * u - 0.0060 * u * u - 27.4)
        slope = (height(x, np.full_like(a, 21.5)) - height(x, np.full_like(a, 21.49))) / 0.01
        tangent = height(x, np.full_like(a, 21.5)) + slope * (a - 21.5)
        w = sstep(21.5, 22.0, a)
        return np.where(a <= 21.5, height(x, np.minimum(a, 21.5)), (1 - w) * tangent + w * fitted)

    def flank_y(x, z):
        x, z = np.broadcast_arrays(np.asarray(x), np.asarray(z))
        sy_ = (width(x) - 21.5) / (yo54 - 21.5)
        sz_ = (height(x, np.full_like(x, 21.5)) - 27.4) / (uz[0] - 27.4)
        v = (z - 27.4) / sz_
        # Anchor the rounded fit's 27.1188 intercept to the frozen W(x), as ruled.
        return width(x) + sy_ * (-0.1902 * v - 0.0622 * v * v)

    def graph_branch(P, fn, dependent, independent, with_gradient=False):
        i, j = independent; e = 0.005
        a = P[:, i]; b = P[:, j]
        if j == 1: b = np.abs(b)
        f = fn(a, b)
        fp, fm = fn(a + e, b), fn(a - e, b)
        fq, fr = fn(a, b + e), fn(a, b - e)
        fa, fb = (fp - fm) / (2 * e), (fq - fr) / (2 * e)
        scale = np.sqrt(1 + fa * fa + fb * fb)
        delta = (np.abs(P[:, dependent]) if dependent == 1 else P[:, dependent]) - f
        value = delta / scale
        if not with_gradient: return value
        g1 = np.zeros_like(P)
        g1[:, dependent] = 1 / scale
        g1[:, i] = -fa / scale
        g1[:, j] = -fb / scale
        faa, fbb = (fp - 2 * f + fm) / e ** 2, (fq - 2 * f + fr) / e ** 2
        fab = (fn(a + e, b + e) - fn(a + e, b - e)
               - fn(a - e, b + e) + fn(a - e, b - e)) / (4 * e * e)
        g = np.zeros_like(P)
        g[:, dependent] = 1 / scale
        g[:, i] = -fa / scale - delta * (fa * faa + fb * fab) / scale ** 3
        g[:, j] = -fb / scale - delta * (fa * fab + fb * fbb) / scale ** 3
        if dependent == 1 or j == 1:
            g[:, 1] *= np.sign(P[:, 1])
            g1[:, 1] *= np.sign(P[:, 1])
        return value, g, g1

    def top_branch(P):
        return graph_branch(P, top_height, 2, (0, 1))

    def flank_branch(P):
        return graph_branch(P, flank_y, 1, (0, 2))

    def face_branch(P):
        return graph_branch(P, rear, 0, (1, 2))

    def rnd_ang(A, B, r, grad_a, grad_b, with_normal=False):
        na = grad_a / np.maximum(np.linalg.norm(grad_a, axis=1), 1e-12)[:, None]
        nb = grad_b / np.maximum(np.linalg.norm(grad_b, axis=1), 1e-12)[:, None]
        c = np.clip(np.sum(na * nb, axis=1), -1 + 1e-12, 1 - 1e-12)
        a, b = A + r, B + r
        active = (a - b * c >= 0) & (b - a * c >= 0)
        distance = np.sqrt(np.maximum(0, (a * a + b * b - 2 * a * b * c) / (1 - c * c))) - r
        value = np.where(active, distance, np.maximum(A, B))
        if not with_normal: return value
        denominator = np.maximum((1 - c * c) * (distance + r), 1e-12)
        qa, qb = (a - b * c) / denominator, (b - a * c) / denominator
        normal = qa[:, None] * na + qb[:, None] * nb
        normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-12)[:, None]
        branch_normal = np.where((A >= B)[:, None], na, nb)
        return value, np.where(active[:, None], normal, branch_normal)

    def plan_corner(P):
        S, _, ns = graph_branch(P, flank_y, 1, (0, 2), True)
        B, _, nb = graph_branch(P, rear, 0, (1, 2), True)
        return rnd_ang(S, B, 3.5, ns, nb, with_normal=True)

    def corner_equations(q):
        P = np.array([[q[0], q[1], 30.5]])
        return np.array([flank_branch(P)[0] + 3.5, face_branch(P)[0] + 3.5])

    corner_fit = root(corner_equations, [float(rear(22.0, 30.5)) - 3.5,
                                        float(width(68.0)) - 3.5], tol=1e-11)
    if not np.isfinite(corner_fit.x).all() or np.max(np.abs(corner_equations(corner_fit.x))) > 1e-8:
        raise RuntimeError('cannot locate the ruled Q plan-corner centre: ' + str(corner_fit.message))
    xcc, ycc = corner_fit.x

    def top_radius(x, ay):
        a = np.abs(np.asarray(ay))
        sy_ = (width(x) - 21.5) / (yo54 - 21.5)
        sz_ = (height(x, np.full_like(np.asarray(x), 21.5)) - 27.4) / (uz[0] - 27.4)
        if np.any(sy_ * sz_ <= 0): raise RuntimeError('nonpositive ruled section scale')
        rho_c = np.maximum(0.5, 1.995 * np.sqrt(sy_ * sz_))
        phi = np.arctan2(a - ycc, np.asarray(x) - xcc)
        w = sstep(math.radians(15), math.radians(75), phi)
        return radius_at(a) + (rho_c - radius_at(a)) * w

    def outer(P):
        T, _, nt = graph_branch(P, top_height, 2, (0, 1), True)
        Q, nq = plan_corner(P)
        return rnd_ang(T, Q, top_radius(P[:, 0], P[:, 1]), nt, nq)

    native_s, native_evaluate, native_lam, native_residual = parametric_section(fy, fz, lam_max=0.0)
    native_end = float(native_s[-1])

    def native_source(s, derivative=0):
        s = np.asarray(s, float)
        if np.any((s < 0) | (s > native_end)):
            raise RuntimeError('native source extrapolation is forbidden')
        return native_evaluate(s, derivative)

    native_table_s = np.linspace(0, native_end, 4000)
    native_table = native_source(native_table_s)
    native_tree = cKDTree(native_table)

    def native_curve(x, s):
        x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
        q = native_source(np.minimum(np.abs(s), native_end))
        a, zsrc = q[..., 0], q[..., 1]
        x, a, zsrc = np.broadcast_arrays(x, a, zsrc)
        t = np.clip((x - 54) / 2, 0, 1)
        zend = raw_height(np.full_like(a, 56.0), a)
        mend = (raw_height(np.full_like(a, 56.005), a)
                - raw_height(np.full_like(a, 55.995), a)) / 0.01
        zz = ((2 * t ** 3 - 3 * t ** 2 + 1) * zsrc
              + 2 * (t ** 3 - 2 * t ** 2 + t) * front_m(a)
              + (-2 * t ** 3 + 3 * t ** 2) * zend
              + 2 * (t ** 3 - t ** 2) * mend)
        zz = np.where(x < 54, zsrc + (x - 54) * front_m(a), zz)
        zz = np.where(x > 56, raw_height(x, a), zz)
        answer = np.stack([a, zz], axis=-1)
        ray = np.abs(s) > native_end
        if ray.any():
            xr = x[ray]; end = np.full_like(xr, native_end)
            qe = native_curve(xr, end)
            de = (3 * qe - 4 * native_curve(xr, end - 0.001)
                  + native_curve(xr, end - 0.002)) / 0.002
            answer[ray] = qe + (np.abs(s[ray]) - native_end)[..., None] * de
        answer[..., 0] *= np.where(s < 0, -1.0, 1.0)
        return answer

    native_mesh_x = np.unique(np.r_[np.arange(50.0, 53.5, 0.1),
                                    np.arange(53.5, 58.501, 0.02),
                                    np.arange(58.6, 62.001, 0.1), 54.0, 56.0])
    native_mesh_x = native_mesh_x[np.r_[True, np.diff(native_mesh_x) > 1e-6]]
    native_mesh_s = np.unique(np.r_[np.arange(-0.04, native_end, 0.02), native_s,
                                    np.arange(native_end, native_end + 3.001, 0.02)])
    native_mesh_s = native_mesh_s[np.r_[True, np.diff(native_mesh_s) > 1e-5]]
    native_surface_cache = {}
    native_solver_stats = dict(calls=0, points=0, missing_hits=0, boundary_hits=0)

    def native_surface():
        if not native_surface_cache:
            xx, ss = np.meshgrid(native_mesh_x, native_mesh_s, indexing='ij')
            yz = native_curve(xx.ravel(), ss.ravel())
            points = np.c_[xx.ravel(), yz]
            stride = len(native_mesh_s)
            a = (np.arange(len(native_mesh_x) - 1)[:, None] * stride
                 + np.arange(stride - 1)[None, :]).ravel()
            b = a + stride
            faces = np.vstack([np.c_[a, b, b + 1], np.c_[a, b + 1, a + 1]])
            native_surface_cache['tree'] = BVHTree.FromPolygons(
                points.tolist(), faces.tolist(), all_triangles=True)
            native_solver_stats.update(vertices=len(points), triangles=len(faces),
                                        mesh_sha256=hashlib.sha256(
                                            points.astype(np.float32).tobytes() + faces.tobytes()).hexdigest())
            print('R70_NATIVE_BVH', json.dumps(native_solver_stats), flush=True)
        return native_surface_cache['tree']

    def closest_section(P, details=False):
        P = np.asarray(P, float)
        target = P.copy(); target[:, 1] = np.abs(target[:, 1])
        tree = native_surface()
        value = np.empty(len(P))
        nearest = np.empty_like(P) if details else None
        indices = np.empty(len(P), np.int64) if details else None
        for i, point in enumerate(target):
            position, normal, face, distance = tree.find_nearest(mathutils.Vector(point))
            if position is None:
                native_solver_stats['missing_hits'] += 1
                raise RuntimeError('native surface query has no hit: ' + str(point.tolist()))
            if position.x <= native_mesh_x[0] + 0.05 or position.x >= native_mesh_x[-1] - 0.05:
                native_solver_stats['boundary_hits'] += 1
                raise RuntimeError('native surface query reached its remote boundary: ' + str(point.tolist()))
            side = (mathutils.Vector(point) - position).dot(normal)
            value[i] = distance if side >= 0 else -distance
            if details:
                nearest[i], indices[i] = position, face
        native_solver_stats['calls'] += 1
        native_solver_stats['points'] += len(P)
        if details:
            return dict(value=value, nearest=nearest, face=indices)
        return value

    def ruled_field(P):
        x, a, z = P[:, 0], np.abs(P[:, 1]), P[:, 2]
        answer = np.zeros(len(P)); mix = sstep(20.7, 21.5, a)
        mi = mix < 1
        if mi.any(): answer[mi] = inner(x[mi], a[mi], z[mi])
        mo = mix > 0
        if mo.any():
            outer_values = outer(P[mo])
            answer[mo] = np.where(mix[mo] < 1, (1 - mix[mo]) * answer[mo] + mix[mo] * outer_values, outer_values)
        if not np.isfinite(answer).all(): raise RuntimeError('nonfinite r70 field')
        return answer

    def field(P):
        P = np.asarray(P, float)
        answer = np.empty(len(P)); native = P[:, 0] < 58; new = P[:, 0] > 56
        if native.any(): answer[native] = closest_section(P[native])
        if new.any():
            values = ruled_field(P[new]); blend = P[new, 0] < 58
            w = sstep(56, 58, P[new, 0])
            values[blend] = (1 - w[blend]) * answer[new][blend] + w[blend] * values[blend]
            answer[new] = values
        return answer

    def gradient(P):
        P = np.asarray(P, float); e = 0.005; g = []
        for k in range(3):
            d = np.zeros(3); d[k] = e
            g.append((field(P + d) - field(P - d)) / (2 * e))
        return np.stack(g, 1)

    def project(P):
        P = np.asarray(P, float).copy()
        for _ in range(2):
            f = field(P); g = gradient(P)
            P -= f[:, None] * g / np.maximum(np.sum(g * g, axis=1), 1e-12)[:, None]
        return P

    settings = dict(field=R['field'], source_sha256=source_sha,
                    grid=0.08, projection_steps=2, gradient_step=0.005,
                    section_parameter_step=0.001,
                    width_lam=0.03, width_taylor_x=68.0, section_newton_steps=4, section_seeds=400,
                    shoulder_lam=shoulder_lam, native_lam=native_lam,
                    native_solver='blender-bvh-native-surface',
                    native_mesh_x_range=[float(native_mesh_x[0]), float(native_mesh_x[-1])],
                    native_mesh_inner_step=0.02, native_mesh_section_step=0.02,
                    native_mesh_sampling_sha256=hashlib.sha256(
                        native_mesh_x.tobytes() + native_mesh_s.tobytes()).hexdigest(),
                    top_coefficients=[32.5971, -0.1073, -0.0060],
                    flank_coefficients=[27.1188, -0.1902, -0.0622],
                    lean_hold=[hold_y, hold_y + 1.0], round_normals='first-derivative-chain-rule',
                    shoulder_radius=1.995, plan_radius=3.5, knee_y=knee_y, knee_radius=knee_radius,
                    crest=crest_coef.tolist(), foot=foot_coef.tolist(), crown=crown_coef.tolist(),
                    corner_centre=[float(xcc), float(ycc)], native_join=[54.0, 56.0, 58.0],
                    lane_sha256=hashlib.sha256(np.c_[ly, lx, le].tobytes()).hexdigest(),
                    front_sha256=hashlib.sha256(np.c_[fy, fz, fm].tobytes()).hexdigest(),
                    shoulder_sha256=hashlib.sha256(np.c_[uy, uz].tobytes()).hexdigest(),
                    flank_sha256=hashlib.sha256(np.c_[wx, wy].tobytes()).hexdigest(),
                    foot_delta=foot_delta, foot_reference_z=foot_reference_z,
                    foot_fit_sha256=hashlib.sha256(np.c_[foot_reference_y, foot_reference_x].tobytes()).hexdigest())
    R['field_settings'] = settings
    R['field_settings_sha256'] = hashlib.sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest()
    R['source_fits'] = dict(shoulder_residual_mm=shoulder_residual, native_residual_mm=native_residual,
                            width_residual_mm=float(np.max(np.abs(width(wx) - wy))))
    R['native_solver'] = native_solver_stats
    R['implementation'] = dict(
        crest_c4='solved from c2=-0.9084 and exact Lc(20.705)=69.625; published -0.3258 is rounded',
        native_section='natural interpolating arclength splines (lambda=0), preserving x54 samples',
        native_slope='x54 +/-0.08 source rays; natural CubicSpline of finite slopes to the flank endpoint',
        shoulder_section='largest lambda <=0.1 meeting 0.01 mm component residual, endpoints pinned',
        flank_anchor='27.1188 fit intercept translated to W(x), so Yf(x,27.4)=W(x)',
        top_extension='the ruled quadratic is evaluated as a smooth extended branch; no unruled tangent breakpoint',
        foot='1d-K5 quartic; one bounded scalar centring solve with lean recomputed, no per-y seat',
        lean='1d-K6: exact circle tangency through 21.5, hold from 21.5 to 22.5',
        round_normals='1d-K6: first-derivative graph normals and chain-rule Q normal; true F gradient unchanged',
        corner_centre='S=B=-3.5 solved in the z30.5 plane',
        unverified='P1-P5, negative controls, marching, assembly and downstream gates are parent-owned')
    if preflight:
        context = locals().copy()
        context.update(gradient=gradient, project=project, height=height, width=width, rear=rear,
                       radius_at=radius_at, circle_x=circle_x, circle_z_at=circle_z_at,
                       crest=crest, foot=foot, lean=lean, xt=tangent_spline, e=correction_spline,
                       foot_at=foot, lean_at=lean, crest_at=crest, source_ray=ray,
                       cutoff=cutoff, body_clip=body_cut_data,
                       foot_reference_y=foot_reference_y, foot_reference_x=foot_reference_x,
                       source_arrays=dict(centre_x=cx, centre_z=cz, crown_y=cy, crown_z=old_front,
                                          width_x=wx, width_y=wy, shoulder_y=uy, shoulder_z=uz,
                                          shoulder_s=shoulder_s, front_y=fy, front_z=fz, front_m=fm,
                                          seat_y=seat_y, foot=foot(seat_y),
                                          reference_y=foot_reference_y, reference_x=foot_reference_x,
                                          skin_points=source_skin_points, skin_faces=source_skin_faces),
                       R=R, settings=settings)
        return context

    h = 0.08; x0 = math.floor((float(join_x.min()) - 0.24) / h) * h
    gx = np.arange(x0, 73.001, h); gy = np.arange(0, 28.561, h); gz = np.arange(27.0, 35.041, h)
    F = np.empty((len(gx), len(gy), len(gz)), np.float32)
    for i in range(0, len(gx), 8):
        if i % 32 == 0: print('R70_FIELD', i, len(gx), flush=True)
        X, Y, Z = np.meshgrid(gx[i:i + 8], gy, gz, indexing='ij')
        P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
        F[i:i + 8] = field(P).reshape(len(gx[i:i + 8]), len(gy), len(gz))
    vv, ff, _, _ = marching_cubes(F, 0.0, spacing=(h, h, h))
    R['field_sha256'] = hashlib.sha256(F.tobytes()).hexdigest()
    R['marching_cubes_sha256'] = hashlib.sha256(vv.tobytes() + ff.tobytes()).hexdigest()
    print('R70_FIELD_ID', json.dumps({k: R[k] for k in
          ('field_settings_sha256', 'field_sha256', 'marching_cubes_sha256')}), flush=True)
    vv += np.array([x0, 0, 27.0]); vv = project(vv)
    def skin_cut(ay):
        # The frozen outer lens peaks at 27.344; leave the inner seam and flank cuts alone.
        return cutoff(ay) + .08 * sstep(20.9, 21.35, ay) * (1 - sstep(24.8, 25.35, ay))

    vv, ff, _, _, R['new_cut'] = _r70_clip(vv, ff, None, None, skin_cut, False)
    original_count = len(ff)
    ff = _r70_collapse_slivers(vv, ff)
    R['new_cut']['collapsed_sliver_faces_per_side'] = original_count - len(ff)
    used, inv = np.unique(ff, return_inverse=True)
    vv, ff = vv[used], inv.reshape(-1, 3)
    fins = (vv[:, 1] > width(vv[:, 0]) + 0.05) & (vv[:, 2] > 27.42)
    R['outer_fins'] = int(fins.sum())
    if fins.any(): raise RuntimeError('surface escapes the outer flank: ' + str(vv[fins][0].tolist()))
    nn = gradient(vv); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
    fn = np.cross(vv[ff[:, 1]] - vv[ff[:, 0]], vv[ff[:, 2]] - vv[ff[:, 0]])
    if np.mean(np.sum(fn * nn[ff].mean(1), axis=1)) < 0: ff = ff[:, ::-1]
    mid = np.abs(vv[:, 1]) < 1e-7; vv[mid, 1] = 0.0; nn[mid, 1] = 0.0
    vm = vv[~mid].copy(); vm[:, 1] *= -1; nm = nn[~mid].copy(); nm[:, 1] *= -1
    mirrored = np.empty(len(vv), np.int64)
    mirrored[mid] = np.flatnonzero(mid); mirrored[~mid] = len(vv) + np.arange((~mid).sum())
    V = np.vstack([vv, vm]); FF = np.vstack([ff, mirrored[ff[:, ::-1]]]); N = np.vstack([nn, nm])

    for o in (body, skin):
        me = o.data; p, tri = originals[o.name]
        cv = arr(me, 'loops', 'vertex_index', len(me.loops), k=1, dt=np.int64)
        start = arr(me, 'polygons', 'loop_start', len(me.polygons), k=1, dt=np.int64)
        count = arr(me, 'polygons', 'loop_total', len(me.polygons), k=1, dt=np.int64)
        if o is body:
            bm = bpy.data.meshes.new('body_r70_clipped')
            bm.from_pydata(body_cut_data['points'].tolist(), [], body_cut_data['faces'])
            for material in me.materials: bm.materials.append(material)
            bm.polygons.foreach_set('material_index', body_cut_data['materials'])
            bm.polygons.foreach_set('use_smooth', body_cut_data['smooth'])
            for name, values in body_cut_data['uvs'].items():
                layer = bm.uv_layers.new(name=name)
                layer.data.foreach_set('uv', values.ravel())
            if me.uv_layers:
                bm.uv_layers.active_index = me.uv_layers.active_index
                for src_layer, dst_layer in zip(me.uv_layers, bm.uv_layers):
                    dst_layer.active_render = src_layer.active_render
            bm.update(); bm.normals_split_custom_set(body_cut_data['normals'].tolist())
            body.data = bm
            R['body_cut'] = body_cut_data['report']
            R['retained'][o.name] = dict(whole_source_faces=body_cut_data['whole_source_faces'],
                                        faces=len(body_cut_data['faces']), clipped_faces=body_cut_data['clipped_faces'])
        else:
            assert (count == 3).all()
            old_normals = arr(me, 'corner_normals', 'vector', len(me.loops)).reshape(-1, 3, 3)
            old_faces = cv.reshape(-1, 3)
            old_mi = arr(me, 'polygons', 'material_index', len(me.polygons), k=1, dt=np.int64)
            op, of, on, om, R['source_cut'] = _r70_clip(p, old_faces, old_normals, old_mi, cutoff, True)
            R['retained'][o.name] = dict(R['source_cut'])
            P = np.vstack([op, V]); Fout = np.vstack([of, FF + len(op)])
            NL = np.vstack([on, N[FF]])
            MI = np.r_[om, np.full(len(FF), len(me.materials))]
            try:
                P, Fout, NL, MI, R['front_weld'] = _r70_weld(
                    P, Fout, NL, MI, len(op), cutoff, Path(rep).with_suffix('.cut-faces.json') if rep else None)
            except RuntimeError:
                if rep:
                    np.savez_compressed(Path(rep).with_suffix('.join.npz'), points=P, faces=Fout,
                                        normals=NL, materials=MI, source_vertices=len(op))
                raise
            pm = bpy.data.meshes.new('boot_skin_r70')
            pm.from_pydata(P.tolist(), [], Fout.tolist())
            for m in me.materials: pm.materials.append(m)
            paint = next(m for m in body.data.materials if m and m.name == 'Matte')
            pm.materials.append(paint)
            pm.polygons.foreach_set('material_index', MI)
            pm.polygons.foreach_set('use_smooth', np.ones(len(pm.polygons), bool))
            pm.update(); pm.normals_split_custom_set(NL.reshape(-1, 3).tolist())
            skin.data = pm; skin['r70_surface'] = True; skin['r70_source_sha256'] = source_sha

    for name in ('seam_core', 'shut_gap'):
        me = bpy.data.objects[name].data
        bm = bmesh.new(); bm.from_mesh(me)
        dead = [f for f in bm.faces if any(v.co.x > max(48.5, float(xjoin(abs(v.co.y))))
                and 20.45 < abs(v.co.y) < 21.3 and v.co.z > 27.3 for v in f.verts)]
        bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(me); bm.free(); me.update()
    old = bpy.data.objects['boot_shut']; sm = old.data
    sv = arr(sm, 'vertices', 'co', len(sm.vertices))
    scv = arr(sm, 'loops', 'vertex_index', len(sm.loops), k=1, dt=np.int64)
    ss0 = arr(sm, 'polygons', 'loop_start', len(sm.polygons), k=1, dt=np.int64)
    sn0 = arr(sm, 'polygons', 'loop_total', len(sm.polygons), k=1, dt=np.int64)
    if not (sn0 == 4).all():
        raise RuntimeError('source boot_shut is not an all-quad ribbon')
    source_quads = scv.reshape(-1, 4)
    whole_rungs = (sv[source_quads, 0] <= 54 + 1e-10).all(1)
    ribbon_faces = source_quads[whole_rungs].tolist()
    ribbon_materials = arr(sm, 'polygons', 'material_index', len(sm.polygons), k=1, dt=np.int64)[whole_rungs].tolist()
    rung_edges = {}
    for i, quad in enumerate(source_quads):
        for j in range(4):
            a, b = int(quad[j]), int(quad[(j + 1) % 4])
            rung_edges.setdefault(tuple(sorted((a, b))), []).append((i, a, b))
    start_rungs = {}
    for neighbors in rung_edges.values():
        if len(neighbors) != 2 or whole_rungs[neighbors[0][0]] == whole_rungs[neighbors[1][0]]:
            continue
        i, a, b = next(row for row in neighbors if whole_rungs[row[0]])
        if max(sv[a, 0], sv[b, 0]) > 54 + 1e-10: continue
        sign = 1 if (sv[a, 1] + sv[b, 1]) > 0 else -1
        if sign in start_rungs:
            raise RuntimeError('ambiguous last full source ribbon rung on side ' + str(sign))
        start_rungs[sign] = (a, b)
    if set(start_rungs) != {1, -1}:
        raise RuntimeError('missing last full source ribbon rung at or before x54')
    ribbon_vertices = [sv]
    rung_report = {}
    for sign in (1, -1):
        xx = np.arange(54.0, 73.001, 0.02); zz = np.arange(27.27, 35.001, 0.02)
        X, Z = np.meshgrid(xx, zz, indexing='ij')
        Y = np.where(X < 54, np.interp(X, [48, 54], [20.98, 20.74]), 20.74 + (20.7 - 20.74) * (X - 54) / 16)
        P = np.stack([X.ravel(), sign * Y.ravel(), Z.ravel()], 1)
        cs = max(find_contours(field(P).reshape(X.shape), 0.0), key=len)
        xc_ = np.interp(cs[:, 0], np.arange(len(xx)), xx); zc_ = np.interp(cs[:, 1], np.arange(len(zz)), zz)
        yc_ = np.where(xc_ < 54, np.interp(xc_, [48, 54], [20.98, 20.74]), 20.74 + (20.7 - 20.74) * (xc_ - 54) / 16)
        pts = np.stack([xc_, sign * yc_, zc_], 1)
        if pts[0, 0] > pts[-1, 0]: pts = pts[::-1]
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        su = np.unique(np.r_[np.arange(0, seg[-1], 0.05), seg[-1]])
        pts = project(np.stack([np.interp(su, seg, pts[:, k]) for k in range(3)], 1))
        normals = gradient(pts); normals /= np.linalg.norm(normals, axis=1)[:, None]
        tangent = np.gradient(pts, axis=0); tangent /= np.linalg.norm(tangent, axis=1)[:, None]
        across = np.cross(tangent, normals); across /= np.linalg.norm(across, axis=1)[:, None]
        edges = project(np.vstack([pts + 0.13 * across, pts - 0.13 * across]))
        en = gradient(edges); en /= np.linalg.norm(en, axis=1)[:, None]; edges += 0.02 * en
        # The source rung is the first rung, not a coincident duplicate at x54.
        n = len(pts)
        edges = np.vstack([edges[1:n], edges[n + 1:]])
        n -= 1
        if n < 2: raise RuntimeError('new ribbon has too few complete rungs')
        offset = sum(len(p_) for p_ in ribbon_vertices)
        a, b = start_rungs[sign]
        if np.linalg.norm(sv[a] - edges[0]) + np.linalg.norm(sv[b] - edges[n]) > (
                np.linalg.norm(sv[a] - edges[n]) + np.linalg.norm(sv[b] - edges[0])):
            edges = np.vstack([edges[n:], edges[:n]])
        ribbon_vertices.append(edges)
        ribbon_faces.append([b, a, offset, offset + n]); ribbon_materials.append(0)
        ribbon_faces.extend([[offset + n + i, offset + i, offset + i + 1, offset + n + i + 1]
                             for i in range(n - 1)])
        ribbon_materials.extend([0] * (n - 1))
        rung_report[str(sign)] = dict(source_vertices=[a, b], source_points=sv[[a, b]].tolist(),
                                      shared=True, added_rungs=n)
    rm = bpy.data.meshes.new('boot_shut_r70')
    rm.from_pydata(np.vstack(ribbon_vertices).tolist(), [], ribbon_faces)
    for m in sm.materials: rm.materials.append(m)
    rm.polygons.foreach_set('material_index', np.asarray(ribbon_materials, np.int64))
    rm.update(); old.data = rm
    R['shut_source_cut'] = dict(all_quads=True, retained_source_quads=int(whole_rungs.sum()),
                                removed_source_quads=int((~whole_rungs).sum()), joins=rung_report)
    R.update(patch_verts=len(V), patch_faces=len(FF), flank_tangent_slope=float(width_slope))
    for name, sha in frozen.items():
        R['frozen'][name] = fingerprint(bpy.data.objects[name]) == sha
    if not all(R['frozen'].values()): raise RuntimeError('frozen geometry changed')
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    if rep: Path(rep).write_text(json.dumps(R, indent=1))
    print('BOOTSKIN', json.dumps(R), flush=True)


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'filler-seat':
        cmd_filler_seat(*a[1:])
        return
    rep = a[a.index('--report') + 1] if '--report' in a else None
    a = [x for i, x in enumerate(a) if x != '--report' and (i == 0 or a[i - 1] != '--report')]
    out = a[1]; var = a[2] if len(a) > 2 else 'a'
    if var == 'r70':
        build_r70(out, rep)
        return
    C = dict(CFG); C.update(VARIANTS[var]); R = {'variant': var}
    if C.get('off'):
        bpy.ops.wm.save_as_mainfile(filepath=out); print('BOOTSKIN off'); return
    body = bpy.data.objects['body']; me = body.data
    co = arr(me, 'vertices', 'co', len(me.vertices)); nv = arr(me, 'vertices', 'normal', len(me.vertices))
    if C['nblend'] > 0:   # the old skin's rendered normals per vertex, for the patch's hand-off shading
        cnl = arr(me, 'corner_normals', 'vector', len(me.loops)); lvi = arr(me, 'loops', 'vertex_index', len(me.loops), k=1, dt=np.int64)
        ncv = np.zeros((len(me.vertices), 3)); np.add.at(ncv, lvi, cnl); ncv /= np.maximum(np.linalg.norm(ncv, axis=1), 1e-9)[:, None]
    me.calc_loop_triangles(); tri = arr(me, 'loop_triangles', 'vertices', len(me.loop_triangles), dt=np.int64)
    zb = (co[:, 0] > 38) & (co[:, 2] > 22.0)
    bvh = BVHTree.FromPolygons(co.tolist(), tri[zb[tri].all(1)].tolist())
    def make_deck(C):
        # deck height S(x,|y|) for |y| <= y_deck (rays from above, both sides averaged), and its smoothed edge s_d(x)
        hx = 0.2; xs = np.arange(40.0, 76.0 + hx, hx); ys = np.arange(0, C['y_deck'] + 0.25, 0.25)
        S = np.full((len(xs), len(ys)), np.nan)
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                v = [h[0].z for h in (bvh.ray_cast(mathutils.Vector((x, sy * y, 80)), mathutils.Vector((0, 0, -1))) for sy in (1, -1)) if h[0] is not None]
                if v: S[i, j] = np.mean(v)
        S_raw = S.copy()
        if C.get('groove_fill'):   # C10e7: the old shut-line groove is not copied into T (robust quadratic per x row, dips lifted onto it)
            gy0, gx0, gx1, tol = C['groove_fill']; mj = ys >= gy0; nf = 0; yy = ys[mj]
            rows = np.nonzero((xs >= gx0) & (xs <= gx1))[0]; cf = np.full((len(rows), 3), np.nan)
            for r_, i in enumerate(rows):
                z = S[i, mj]; ok = ~np.isnan(z)
                if ok.sum() < 8: continue
                keep = ok.copy()
                for _ in range(4):
                    c2 = np.polyfit(yy[keep], z[keep], 2); f = np.polyval(c2, yy); keep = ok & (z > f - tol)
                cf[r_] = c2
            if C.get('groove_sigma'):   # Step 190 (LEAD11 item 2): the fill's quadratic coefficients smoothed along x
                gk = np.exp(-0.5 * (np.arange(-30, 31) / C['groove_sigma']) ** 2); gk /= gk.sum(); okr = ~np.isnan(cf[:, 0])
                for c_ in range(3):
                    v_ = np.interp(np.arange(len(rows)), np.nonzero(okr)[0], cf[okr, c_])
                    cf[:, c_] = np.convolve(np.pad(v_, 30, mode='edge'), gk, mode='valid')
            for r_, i in enumerate(rows):
                z = S[i, mj]; ok = ~np.isnan(z)
                if np.isnan(cf[r_, 0]) or ok.sum() < 8: continue
                f = np.polyval(cf[r_], yy); low = ok & (z < f - tol); z[low] = f[low]; S[i, mj] = z; nf += int(low.sum())
            R['groove_fill'] = nf
        # the deck is one smooth quadratic per |y| column aft of x 60 (the old rear-edge rounding and its ripples stay out of T)
        fq = (xs >= 58.0) & (xs <= 68.0); bl_ = sstep(58.0, 60.0, xs)
        for j in range(len(ys)):
            ok = fq & ~np.isnan(S[:, j])
            if ok.sum() > 10:
                S[:, j] = np.where(bl_ > 0, (1 - bl_) * np.nan_to_num(S[:, j]) + bl_ * np.polyval(np.polyfit(xs[ok], S[ok, j], 2), xs), S[:, j])
        if C.get('deck_fit'):   # one fair deck: Chebyshev in x times an even polynomial in y, least squares on the old deck heights
            fx0, fx1 = C['deck_fit']['x']; dgx, dgy = C['deck_fit']['deg']
            XX, YY = np.meshgrid(xs, ys, indexing='ij')

            def basis(x, y):
                Tx = np.polynomial.chebyshev.chebvander((2 * x - fx0 - fx1) / (fx1 - fx0), dgx)
                Py = np.stack([(y / C['y_deck']) ** (2 * k) for k in range(dgy + 1)], -1)
                return (Tx[..., :, None] * Py[..., None, :]).reshape(*x.shape, -1)
            ok = ~np.isnan(S) & (XX >= fx0) & (XX <= fx1)
            coef = np.linalg.lstsq(basis(XX[ok], YY[ok]), S[ok], rcond=None)[0]
            Sf = basis(XX, YY) @ coef; res = S[ok] - Sf[ok]
            if C['deck_fit'].get('keep_centre'):   # the centre column keeps its own profile; every column takes the same per-x offset
                tc = S[:, 0]
                if C['deck_fit'].get('keep_centre') == 'visible':   # what Step 189 showed: the old body ahead of x 62, blended into T by x 68
                    W62 = sstep(62.0, 68.0, xs); tc = np.where(np.isnan(S_raw[:, 0]), S[:, 0], S_raw[:, 0] * (1 - W62) + S[:, 0] * W62)
                dc = tc - Sf[:, 0]; Sf = Sf + np.where(np.isnan(dc), 0.0, dc)[:, None]
            R['deck_fit'] = {'rms': round(float(np.sqrt((res ** 2).mean())), 4), 'max': round(float(np.abs(res).max()), 4), 'n': int(ok.sum())}
            xb0, xb1 = C['deck_fit'].get('x_blend', (fx0, fx0 + 2.0)); bx = sstep(xb0, xb1, XX) * (XX <= C['deck_fit']['x_apply'])
            S = np.where(bx > 0, bx * Sf + (1 - bx) * np.nan_to_num(S, nan=0.0), S)
        if C.get('deck_lin'):   # Step 186: the deck runs straight (its own slope at x_l) into the rear edge instead of the quadratic's droop
            xl = float(C['deck_lin']); il = int(round((xl - xs[0]) / hx)); m = xs > xl; R['deck_lin'] = {}
            for j in range(len(ys)):
                if np.isnan(S[il - 2:il + 1, j]).any(): continue
                sl = (S[il, j] - S[il - 2, j]) / (2 * hx); old = S[m, j].copy()
                S[m, j] = S[il, j] + sl * (xs[m] - xl)
                if j % 8 == 0: R['deck_lin'][str(ys[j])] = {'slope': round(float(sl), 3), 'lift_x72': round(float(np.interp(72.0, xs[m], S[m, j] - old)), 3)}
        if C.get('edge_face'):   # C10e2: equal deck height a fixed distance forward of the swept rear face, so the lid edge is level to the shut lines
            se, L = C['edge_face']; XR0 = np.array(C['xr_y']); fx_ = PchipInterpolator(XR0, C['xr_x'])
            xf = fx_(np.clip(ys, XR0[0], XR0[-1])) + C['lean'] * (31.7 - C['z_lean']) * (1 - sstep(17.0, 21.0, ys))
            ze = np.array([np.interp(xf[j] - se, xs[~np.isnan(S[:, j])], S[~np.isnan(S[:, j]), j]) for j in range(len(ys))])
            R['edge_face'] = {'z_ref': round(float(ze[0]), 4), 'dz': {str(ys[j]): round(float(ze[0] - ze[j]), 3) for j in range(0, len(ys), 4)}}
            for j in range(len(ys)):
                sv = xf[j] - se - xs
                phi = np.where(sv >= L, 0.0, np.where(sv >= 0, (1 - np.clip(sv, 0, L) / L) ** 3, 1 + 3 * (-sv) / L))
                corr = 0.0
                if C.get('edge_corr'):   # measured residual of the finished edge (z65 over |y|), fed back once
                    cc, yc = C['edge_corr']; v = min(ys[j], yc) / 20.0; corr = -sum(c_ * v ** (2 * (k + 1)) for k, c_ in enumerate(cc))
                S[:, j] = S[:, j] + (ze[0] - ze[j] + corr) * phi
            mx = (xs >= 54.0) & (xs <= 69.0); dS = np.diff(S[mx], axis=0) / hx
            R['deck_uphill_max'] = round(float(np.nanmax(dS)), 4)
        s_d = S[:, -1].copy(); ok = ~np.isnan(s_d); s_d = np.interp(xs, xs[ok], s_d[ok])
        kk = np.exp(-0.5 * (np.arange(-8, 9) * hx / 0.5) ** 2); kk /= kk.sum()
        s_d = np.convolve(np.pad(s_d, 8, mode='edge'), kk, mode='valid')
        for j in range(len(ys)):
            S[:, j] = np.where(np.isnan(S[:, j]), s_d, S[:, j])
        sl_d = (S[:, -1] - S[:, -5]) / (ys[-1] - ys[-5])
        y24 = np.array([(lambda h: h[0].y if h[0] is not None else np.nan)(bvh.ray_cast(mathutils.Vector((x, 60, C['z_foot'])), mathutils.Vector((0, -1, 0)))) for x in xs])
        ok = ~np.isnan(y24); y24 = np.interp(xs, xs[ok], y24[ok])
        TX = np.array(C['tx']); XR = np.array(C['xr_y'])
        fzU = PchipInterpolator(TX, C['zU'], extrapolate=True); fyC = PchipInterpolator(TX, C['yC'], extrapolate=True)
        fxr = PchipInterpolator(XR, C['xr_x'], extrapolate=True)
        zU_ = lambda x: fzU(np.clip(x, TX[0], TX[-1])); yC_ = lambda x: fyC(np.clip(x, TX[0], TX[-1])); xr_ = lambda ay: fxr(np.clip(ay, XR[0], XR[-1]))
        if C.get('zU_follow'):   # C10e10: the quarter shoulder no higher than the lid's outer deck edge (no trough outboard of the shut line)
            za0, za1, zb0, zb1 = C['zU_follow']; zU0_ = zU_
            zU_ = lambda x, zU0_=zU0_: zU0_(x) - sstep(za0, za1, x) * (1 - sstep(zb0, zb1, x)) * np.maximum(0.0, zU0_(x) - np.interp(x, xs, s_d))

        def ztop(x, ay):
            fx = np.clip((x - xs[0]) / hx, 0, len(xs) - 1.001); i = fx.astype(int); u = fx - i
            fy = np.clip(ay / 0.25, 0, len(ys) - 1.001); j = fy.astype(int); v = fy - j
            sin = S[i, j] * (1 - u) * (1 - v) + S[i + 1, j] * u * (1 - v) + S[i, j + 1] * (1 - u) * v + S[i + 1, j + 1] * u * v
            sd0 = s_d[i] * (1 - u) + s_d[i + 1] * u
            t = (ay - C['y_deck']) / (C['yU'] - C['y_deck'])
            ramp = sd0 + (zU_(x) - sd0) * t
            if C.get('shelf_blend'):   # the deck's crown runs into the shoulder shelf without a slope kink at y_deck
                bw = C['shelf_blend']; sl0 = sl_d[i] * (1 - u) + sl_d[i + 1] * u
                dext = np.where(ay <= C['y_deck'], sin, sd0 + sl0 * (ay - C['y_deck']))
                b = sstep(C['y_deck'] - bw, C['y_deck'] + bw, ay)
                return (1 - b) * dext + b * ramp
            return np.where(ay <= C['y_deck'], sin, ramp)
        return ztop, xs, y24, zU_, yC_, xr_

    ztop_b = None
    if C.get('x_fade'):   # C10e5: the base variant's deck ahead of the levelling zone, this variant's aft of it (window corner unchanged)
        Cb = dict(CFG); Cb.update(VARIANTS[C['x_fade']['base']]); ztop_b = make_deck(Cb)[0]; xf0, xf1 = C['x_fade']['x']
        ztop_b0 = None
        if C['x_fade'].get('base0'):   # Step 190 (LEAD11 item 4): Step 189's own deck ahead of x0, so nothing ahead of x 50.5 changes
            Cb0 = dict(CFG); Cb0.update(VARIANTS[C['x_fade']['base0']]); ztop_b0 = make_deck(Cb0)[0]; xg0, xg1 = C['x_fade']['x0']
    ztop_v, xs, y24, zU_, yC_, xr_ = make_deck(C)

    def ztop(x, ay):
        if ztop_b is None: return ztop_v(x, ay)
        b = sstep(xf0, xf1, x); zt = ztop_b(x, ay) * (1 - b) + ztop_v(x, ay) * b
        if ztop_b0 is None: return zt
        b0 = sstep(xg0, xg1, x); return ztop_b0(x, ay) * (1 - b0) + zt * b0

    def mk_sdf(C, ztop, zU_, yC_, xr_, xs, y24):
      def sdf_T(x, ay, z):
          if C.get('hip_drop'):   # C10e13: the quarter top outboard of the shut line comes down (convex roll across the line)
              hy, hz, (ha0, ha1, hb0, hb1) = C['hip_drop']
              z = z + sstep(ha0, ha1, x) * (1 - sstep(hb0, hb1, x)) * PchipInterpolator(hy, hz)(np.clip(ay, hy[0], hy[-1]))
          d1 = z - ztop(x, ay)
          uy, uz = C['yU'], zU_(x); cy, cz = yC_(x), C['zC']
          ny, nz = uz - cz, cy - uy; nn = np.hypot(ny, nz); d2 = (ny * (ay - uy) + nz * (z - uz)) / nn
          fy0 = np.interp(x, xs, y24); fz0 = C['z_foot']
          my, mz = cz - fz0, -(cy - fy0); mm = np.hypot(my, mz); d3 = (my * (ay - fy0) + mz * (z - fz0)) / mm
          d4 = x - xr_(ay) - C['lean'] * (z - C['z_lean']) * (1 - sstep(17.0, 21.0, ay))
          rHi = C['rH_in'] + (C['rH_in_out'][0] * sstep(C['rH_in_out'][1], C['rH_in_out'][2], ay) if C.get('rH_in_out') else 0.0)
          rH = rHi + (C['rH'] - rHi) * sstep(*C.get('rH_y', (15.0, 19.5)), ay)
          if C.get('rH_corner'): rH = rH + C['rH_corner'][0] * sstep(C['rH_corner'][1], C['rH_corner'][2], ay)   # Step 190 (LEAD12 item 2): larger rear-corner round outboard
          if C['roll']:   # convex shoulder: one cubic from U (tangent to the deck) into the crease at slope -end_slope
              amount, end_slope = C['roll']; wid = cy - uy; drop = uz - cz; t = (ay - uy) / wid
              slope0 = np.maximum(0, (ztop(x, np.zeros_like(ay) + uy - .05) - uz) / .05)
              m0 = np.clip(slope0 * wid / drop, 0, .35); m1 = np.clip(end_slope * wid / drop, 1.65, 2.90 - 2 * m0)
              a2 = 3 - 2 * m0 - m1; a3 = 1 - m0 - a2; tt = np.clip(t, 0, 1)
              eta = m0 * tt + a2 * tt ** 2 + a3 * tt ** 3 + m1 * np.maximum(t - 1, 0); der = m0 + 2 * a2 * tt + 3 * a3 * tt ** 2
              q = amount * eta + (1 - amount) * t; slope = drop / wid * (amount * der + (1 - amount))
              roll = (z - (uz - drop * q)) / np.hypot(1, slope)
              upper = np.where(t < 0, d1, roll) if amount >= 1 else rnd_int(d1, roll, C['rU'])
              return rnd_int(rnd_int(upper, d3, C['rC']), d4, rH)
          return rnd_int(rnd_int(rnd_int(d1, d2, C['rU']), d3, C['rC']), d4, rH)
      return sdf_T

    sdf_v = mk_sdf(C, ztop, zU_, yC_, xr_, xs, y24)
    if C.get('T_x0'):   # Step 190 (LEAD11 item 4): Step 189's whole target field ahead of x 50.5, this variant's aft of x 53
        C0 = dict(CFG); C0.update(VARIANTS[C['T_x0']['base']]); zt0, xs0, y240, zU0, yC0, xr0 = make_deck(C0)
        sdf_0 = mk_sdf(C0, zt0, zU0, yC0, xr0, xs0, y240); tx0, tx1 = C['T_x0']['x']

        def sdf_T(x, ay, z):
            x = np.asarray(x, float); ay = np.broadcast_to(ay, x.shape).astype(float); z = np.broadcast_to(z, x.shape).astype(float)
            b = sstep(tx0, tx1, x); d = sdf_v(x, ay, z); k = b < 1
            if k.any(): d = np.array(d, float); d[k] = (1 - b[k]) * sdf_0(x[k], ay[k], z[k]) + b[k] * d[k]
            return d
    else:
        sdf_T = sdf_v

    # outer skin of the zone (normals agree with T's outward gradient), grooves excluded
    lines = [bpy.data.objects[n] for n in C['lines'] if n in bpy.data.objects]
    lpts = np.vstack([arr(o.data, 'vertices', 'co', len(o.data.vertices)) for o in lines])
    lpts = lpts[(lpts[:, 0] > 40) & (lpts[:, 2] > 26)]
    zone = (co[:, 0] > C['box'][0] - 3) & (np.abs(co[:, 1]) > C['box'][2] - 3) & (co[:, 2] > C['box'][4] - 2)
    zi = np.nonzero(zone)[0]; p = co[zi]
    e = 0.02; f0 = sdf_T(p[:, 0], np.abs(p[:, 1]), p[:, 2])
    g = np.stack([(sdf_T(p[:, 0] + e * (k == 0), np.abs(p[:, 1] + e * (k == 1)), p[:, 2] + e * (k == 2)) - f0) / e for k in range(3)], 1)
    g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
    dln = cKDTree(lpts).query(p)[0]
    outer = ((nv[zi] * g).sum(1) > C['outer_dot']) | ((dln < 0.6) & ((nv[zi] * g).sum(1) > -0.3))
    op, on = p[outer], nv[zi][outer]
    on_r = ncv[zi][outer] if C['nblend'] > 0 else None
    kd_o = cKDTree(op); R['outer_pts'] = int(len(op))
    okeep = np.zeros(len(co), bool); okeep[zi[outer]] = True
    otri = tri[okeep[tri].all(1)]
    bvh_o = BVHTree.FromPolygons(co.tolist(), otri.tolist()); R['outer_tris'] = int(len(otri))
    so = bpy.data.objects.get('rear surround')
    sp = arr(so.data, 'vertices', 'co', len(so.data.vertices)) if so else np.zeros((1, 3)) + 999
    kd_s = cKDTree(sp[(sp[:, 0] > 40) & (sp[:, 2] < 36)])
    lamp = np.vstack([arr(bpy.data.objects[n].data, 'vertices', 'co', len(bpy.data.objects[n].data.vertices)) for n in C['lamps'] if n in bpy.data.objects])
    kd_l = cKDTree(lamp[lamp[:, 2] > 18.5])
    h = C['h']; x0, x1, y0, y1, z0, z1 = C['box']
    gx = np.arange(x0, x1 + h / 2, h); gy = np.arange(y0, y1 + h / 2, h); gz = np.arange(z0, z1 + h / 2, h)
    patches = []; Fs = {}; DL = {}

    def hip_shift(F):
        hr = C['hip_roll']; nz = F.shape[2]; neg = F <= 0
        top = nz - 1 - np.argmax(neg[:, :, ::-1], axis=2); ok = neg.any(2) & (top < nz - 1)
        t0 = np.clip(top, 0, nz - 2); I, J = np.indices(top.shape); f0 = F[I, J, t0]; f1 = F[I, J, t0 + 1]
        hz = np.where(ok, z0 + (t0 + (-f0) / np.where(f1 - f0 == 0, 1e-9, f1 - f0)) * h, np.nan)
        mj = (gy >= hr['fit'][0]) & (gy <= hr['fit'][1]); z19 = np.full(len(gx), np.nan); s19 = np.full(len(gx), np.nan)
        for i in range(len(gx)):
            zz = hz[i, mj]; g_ = ~np.isnan(zz)
            if g_.sum() > 10:
                pp = np.polyfit(gy[mj][g_], zz[g_], 2); z19[i] = np.polyval(pp, hr['fit'][1]); s19[i] = np.polyval(np.polyder(pp), hr['fit'][1])
        gk = np.exp(-0.5 * (np.arange(-30, 31) / 10.0) ** 2); gk /= gk.sum(); okx = ~np.isnan(z19)
        z19 = np.convolve(np.pad(np.interp(np.arange(len(gx)), np.nonzero(okx)[0], z19[okx]), 30, mode='edge'), gk, mode='valid')
        s19 = np.convolve(np.pad(np.interp(np.arange(len(gx)), np.nonzero(okx)[0], s19[okx]), 30, mode='edge'), gk, mode='valid')
        a = gy[None, :] - hr['fit'][1]; c = z19[:, None] + s19[:, None] * a + 0.5 * hr['K'] * a * a
        if hr.get('lift'):   # tailwarp lifts the lid by L(x) and fades it out over |y| 20.7-23.5 afterwards: aim at the lifted line
            s3 = lambda a_, b_, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a_) / (b_ - a_), 0, 1))
            c = c + hr['lift'] * s3(60.0, 72.0, gx)[:, None] * s3(20.7, 23.5, gy)[None, :]
        if hr.get('mode') == 'ramp0':   # C1 ramp onto c: no move where the lid already lies on its tangent line, c beyond
            k_ = hr['k']; dd = hz - c + k_; Dr = np.where(dd <= 0, 0.0, np.where(dd < 2 * k_, dd * dd / (4 * k_), dd - k_)); Th = hz - Dr
        else:
            hh = np.clip(0.5 + 0.5 * (hz - c) / hr['k'], 0, 1); Th = hz * (1 - hh) + c * hh - hr['k'] * hh * (1 - hh)
        m_ = sstep(hr['m'][0], hr['m'][1], gx) * (1 - sstep(hr['m'][2], hr['m'][3], gx))
        b_ = sstep(hr['b'][0], hr['b'][1], gy) * (1 - sstep(hr['b'][2], hr['b'][3], gy))
        guard = 1 - sstep(0.05, 0.15, hz - z19[:, None])
        Dl = np.clip(np.nan_to_num(hz - Th) * np.nan_to_num(guard), 0.0, hr.get('cap', 0.8)) * m_[:, None] * b_[None, :]
        R['hip_max'] = max(R.get('hip_max', 0.0), round(float(Dl.max()), 4))
        kk = np.arange(nz)[None, None, :] + (Dl / h)[:, :, None]; k0 = np.clip(np.floor(kk).astype(np.int64), 0, nz - 1)
        fr = np.clip(kk - k0, 0, 1); k1 = np.clip(k0 + 1, 0, nz - 1)
        return np.take_along_axis(F, k0, 2) * (1 - fr) + np.take_along_axis(F, k1, 2) * fr, Dl

    def fields(P, sg):
        ay = np.abs(P[:, 1])
        dT = sdf_T(P[:, 0], ay, P[:, 2])
        dd, ii = kd_o.query(P, k=1)
        dO = ((P - op[ii]) * on[ii]).sum(1)
        dO = np.where(dd > 0.6, np.sign(dO) * np.maximum(np.abs(dO), dd), dO)
        bi = np.nonzero(np.abs(dO) < C['band'])[0]
        fn = bvh_o.find_nearest; ex = np.empty(len(bi))
        for k_, pp in enumerate(P[bi].tolist()):
            q_, n_, _, d_ = fn(pp)
            ex[k_] = d_ if (pp[0] - q_[0]) * n_[0] + (pp[1] - q_[1]) * n_[1] + (pp[2] - q_[2]) * n_[2] >= 0 else -d_
        dO[bi] = ex
        zl = C['zl_lamp'] + (C['zl_trim'] - C['zl_lamp']) * (1 - sstep(17.6, 18.2, ay))
        zlo = C['wz'][0] + (zl - 0.6 - C['wz'][0]) * sstep(*C['xl'], P[:, 0])
        zhi = C['wz'][1] + (zl - 0.3 - C['wz'][1]) * sstep(*C['xl'], P[:, 0])
        wyr = np.maximum(sstep(*C['wy'], ay), sstep(*C['wr'], P[:, 0]))
        if C.get('wy_x'): wyr = np.maximum(wyr, sstep(*C['wy_x'], P[:, 0]))   # Step 190: the whole deck, taken in over x 50.5-53
        w = sstep(*C['wx'], P[:, 0]) * wyr * sstep(zlo, zhi, P[:, 2]) * (1 - sstep(*C['dt_cut'], dT))
        dl = kd_l.query(P, distance_upper_bound=C['pin'][1] + 0.1)[0]; dl[~np.isfinite(dl)] = 9
        w *= sstep(*C['pin'], dl)
        lf = 1 - sstep(*C['lf_x'], P[:, 0]) * (1 - sstep(*C['lf_z'], P[:, 2])) * (1 - sstep(*C['lf_xr'], P[:, 0]) * (1 - sstep(23.0, 24.5, ay)))
        w *= lf
        ds = kd_s.query(P, distance_upper_bound=C['sur'][1] + 0.1)[0]; ds[~np.isfinite(ds)] = 9
        w *= sstep(*C['sur'], ds)
        return dT, dO, w

    for sg in (1, -1):
        X, Y, Z = np.meshgrid(gx, sg * gy, gz, indexing='ij'); P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1); del X, Y, Z
        parts_ = [fields(P[i_:i_ + 2000000], sg) for i_ in range(0, len(P), 2000000)]; del P
        dT, dO, w = (np.concatenate([p_[k_] for p_ in parts_]) for k_ in range(3)); del parts_; sh = (len(gx), len(gy), len(gz))
        W = w.reshape(sh)
        F = ((1 - w) * dO + w * dT).reshape(sh)
        if C.get('hip_roll'):   # Step 190 (LEAD11 item 1): after the blend, the quarter top comes down into one convex roll across the shut line
            F, DL[sg] = hip_shift(F)
        Fs[sg] = (F, W)
        vv, ff, _, _ = marching_cubes(F, 0.0, spacing=(h, h, h))
        vv = vv + np.array([x0, y0, z0]); vv[:, 1] *= sg
        if sg < 0: ff = ff[:, ::-1]
        idx = (vv - np.array([x0, y0 * sg, z0])) / h; idx[:, 1] *= sg
        wv = map_coordinates(W, idx.T, order=1)
        keep = (wv[ff] > C['w_min']).all(1)
        gF0 = np.stack([map_coordinates(np.gradient(F, axis=k), idx.T, order=1) for k in range(3)], 1); gF0[:, 1] *= sg
        gF0 /= np.maximum(np.linalg.norm(gF0, axis=1), 1e-9)[:, None]
        fn0 = np.cross(vv[ff[:, 1]] - vv[ff[:, 0]], vv[ff[:, 2]] - vv[ff[:, 0]]); fn0 /= np.maximum(np.linalg.norm(fn0, axis=1), 1e-12)[:, None]
        al = np.abs((fn0 * gF0[ff].mean(1)).sum(1)); keep &= al > C['fin_dot']; R['fins_%+d' % sg] = int((al <= C['fin_dot']).sum())
        cen = vv[ff].mean(1); acy = np.abs(cen[:, 1])
        zl_c = C['zl_lamp'] + (C['zl_trim'] - C['zl_lamp']) * (acy < 18.0)
        keep &= ~((cen[:, 0] > C['xl'][0]) & (cen[:, 2] < zl_c))
        ff = ff[keep]
        nf = len(ff); A_ = coo_matrix((np.ones(nf * 3), (np.repeat(np.arange(nf), 3), ff.ravel())), shape=(nf, len(vv))).tocsr()
        ncomp, lab = connected_components(A_ @ A_.T, directed=False)
        big = np.bincount(lab).argmax(); R['islands_%+d' % sg] = int(ncomp - 1); ff = ff[lab == big]
        used = np.unique(ff); remap = -np.ones(len(vv), np.int64); remap[used] = np.arange(len(used))
        vv = vv[used]; ff = remap[ff]; idx = idx[used]
        gF = np.stack([map_coordinates(np.gradient(F, axis=k), idx.T, order=1) for k in range(3)], 1); gF[:, 1] *= sg
        nrm = gF / np.maximum(np.linalg.norm(gF, axis=1), 1e-9)[:, None]
        if C['nblend'] > 0:
            sb = sstep(0.0, C['nblend'], map_coordinates(W, idx.T, order=1))[:, None]
            nrm = (1 - sb) * on_r[kd_o.query(vv)[1]] + sb * nrm; nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-9)[:, None]
        fn = np.cross(vv[ff[:, 1]] - vv[ff[:, 0]], vv[ff[:, 2]] - vv[ff[:, 0]])
        if (fn * nrm[ff].mean(1)).sum(1).mean() < 0: ff = ff[:, ::-1]
        patches.append((vv, ff, nrm)); R['faces_%+d' % sg] = int(len(ff))

    def sample(Pq, what):
        res = np.zeros(len(Pq)); gres = np.zeros((len(Pq), 3))
        for sg in (1, -1):
            m = (np.sign(Pq[:, 1]) == sg) | ((Pq[:, 1] == 0) & (sg == 1))
            if not m.any(): continue
            F, W = Fs[sg]; idx = ((Pq[m] - np.array([x0, y0 * sg, z0])) / h); idx[:, 1] *= sg
            inb = (idx >= 0).all(1) & (idx[:, 0] < F.shape[0] - 1) & (idx[:, 1] < F.shape[1] - 1) & (idx[:, 2] < F.shape[2] - 1)
            src = F if what == 'F' else W
            v = np.where(inb, map_coordinates(src, idx.T, order=1, mode='nearest'), 0.0 if what == 'W' else 9.0)
            res[m] = v
            if what == 'F':
                gg = np.stack([map_coordinates(np.gradient(F, axis=k), idx.T, order=1, mode='nearest') for k in range(3)], 1); gg[:, 1] *= sg
                gres[m] = gg
        return res, gres

    # sink the old skin under the patch
    inz = (co[:, 0] > x0) & (co[:, 0] < x1) & (np.abs(co[:, 1]) > y0) & (np.abs(co[:, 1]) < y1) & (co[:, 2] > z0) & (co[:, 2] < z1)
    vi = np.nonzero(inz)[0]; q = co[vi].copy()
    Wq = sample(q, 'W')[0]; need = np.where(Wq > C['w_min'], C['sink0'] * sstep(C['w_min'], C['sink_k'] * C['w_min'], Wq) + C['sink'] * sstep(0.0, 0.2, Wq), 0.0)
    moved = np.zeros(len(vi), bool)
    for it in range(3):
        Fq, gq = sample(q, 'F'); gn = gq / np.maximum(np.linalg.norm(gq, axis=1), 1e-9)[:, None]
        d = Fq + need; m = (need > 0) & (d > 0)
        q[m] -= gn[m] * d[m][:, None]; moved |= m
    cap = np.full(len(q), C['sink_cap'])
    if DL:   # under the lowered hip the old skin may go down by the move + 0.15
        for sg in (1, -1):
            m_ = np.sign(q[:, 1]) == sg
            if m_.any():
                ix = (q[m_, 0] - x0) / h; iy = (np.abs(q[m_, 1]) - y0) / h
                cap[m_] = np.maximum(cap[m_], map_coordinates(DL[sg], [ix, iy], order=1, mode='nearest') + 0.15)
    dq = q - co[vi]; ln = np.linalg.norm(dq, axis=1); q = co[vi] + dq * np.minimum(1.0, cap / np.maximum(ln, 1e-9))[:, None]
    co2 = co.copy(); co2[vi] = q; me.vertices.foreach_set('co', co2.ravel()); me.update()
    R['sunk'] = int(moved.sum()); R['sink_max'] = float(np.linalg.norm(co2 - co, axis=1).max())
    # where the patch fully covers it, the old skin is removed (no z-fighting, no old crumple poking through)
    Fq = sample(q, 'F')[0]; zl_v = C['zl_lamp'] + (C['zl_trim'] - C['zl_lamp']) * (np.abs(q[:, 1]) < 18.0)
    cov = (Wq > C['cover_w']) & (Fq > -3.0) & ~((q[:, 0] > C['xl'][0]) & (q[:, 2] < zl_v + 0.15))
    flag = np.zeros(len(co), bool); flag[vi[cov]] = True
    cv = arr(me, 'loops', 'vertex_index', len(me.loops), k=1, dt=np.int64); ls_ = arr(me, 'polygons', 'loop_start', len(me.polygons), k=1, dt=np.int64)
    allf = np.logical_and.reduceat(flag[cv], ls_)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    dead = [bm.faces[i] for i in np.nonzero(allf)[0]]
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY'); bm.to_mesh(me); bm.free(); me.update()
    R['covered_faces_removed'] = len(dead)
    # old lid shut-line pieces under the patch are removed; a new dark ribbon runs on the new surface
    for o in lines:
        lm = o.data; lc = arr(lm, 'vertices', 'co', len(lm.vertices)); act = sample(lc, 'W')[0] > 0.5 * C['w_min']
        act &= (lc[:, 0] > C['xs_line']) & (np.abs(lc[:, 1]) > C['wy'][0])
        bm = bmesh.new(); bm.from_mesh(lm); bm.verts.ensure_lookup_table()
        dead = [f for f in bm.faces if any(act[v.index] for v in f.verts)]
        bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(lm); bm.free(); lm.update()
        R['deleted_' + o.name] = len(dead)
    RV, RF = [], []
    for sg in (1, -1):
        xa, xb = C['xs_line'], 72.8; ya, yb = 20.74, C.get('ys1_line') or C['ys1']
        d2 = np.array([16.0, yb - ya]); d2 /= np.linalg.norm(d2)
        p0 = np.array([C['xs0'], ya]); s0 = (xa - C['xs0']) / d2[0]; s1 = (xb - C['xs0']) / d2[0]
        ss = np.arange(s0, s1, 0.02); zz = np.arange(27.3, 34.5, 0.02)
        SS, ZZ = np.meshgrid(ss, zz, indexing='ij')
        xy = p0[None] + SS.ravel()[:, None] * d2[None]
        yy = np.where(xy[:, 0] < C['xs0'], np.interp(xy[:, 0], [48.0, 54.0], [20.98, 20.74]), xy[:, 1])
        Pq = np.stack([xy[:, 0], sg * yy, ZZ.ravel()], 1)
        Fq = sample(Pq, 'F')[0].reshape(SS.shape)
        cs = max(find_contours(Fq, 0.0), key=len)
        cpt = np.stack([np.interp(cs[:, 0], np.arange(len(ss)), ss), np.interp(cs[:, 1], np.arange(len(zz)), zz)], 1)
        xy_ = p0[None] + cpt[:, :1] * d2[None]
        yy_ = np.where(xy_[:, 0] < C['xs0'], np.interp(xy_[:, 0], [48.0, 54.0], [20.98, 20.74]), xy_[:, 1])
        pts = np.stack([xy_[:, 0], sg * yy_, cpt[:, 1]], 1)
        pts = pts[(pts[:, 2] > C['zC'] + 0.08) & (pts[:, 0] >= xa - 0.3)]
        if pts[0, 0] > pts[-1, 0]: pts = pts[::-1]
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        su = np.arange(0, seg[-1], 0.05); pts = np.stack([np.interp(su, seg, pts[:, k]) for k in range(3)], 1)
        Fp, gp = sample(pts, 'F'); nn_ = gp / np.maximum(np.linalg.norm(gp, axis=1), 1e-9)[:, None]
        tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
        bn = np.cross(tg, nn_); bn /= np.maximum(np.linalg.norm(bn, axis=1), 1e-9)[:, None]
        base = len(RV) and sum(len(v) for v in RV)
        L = pts + nn_ * C['lift'] + bn * C['line_hw']; Rr = pts + nn_ * C['lift'] - bn * C['line_hw']
        RV.append(np.vstack([L, Rr])); n_ = len(pts)
        RF += [[base + k, base + k + 1, base + n_ + k + 1, base + n_ + k] for k in range(n_ - 1)]
        R['line_len_%+d' % sg] = float(seg[-1]); R['line_x_%+d' % sg] = [float(pts[0, 0]), float(pts[-1, 0]), float(pts[-1, 2])]
    rm = bpy.data.meshes.new('boot_shut'); rm.from_pydata(np.vstack(RV).tolist(), [], RF); rm.update()
    sgm = bpy.data.objects['shut_gap'].data.materials
    rm.materials.append(sgm.get('Shut gap') if hasattr(sgm, 'get') else next(m for m in sgm if m and m.name == 'Shut gap'))
    ro = bpy.data.objects.new('boot_shut', rm)
    for c in body.users_collection: c.objects.link(ro)
    # the patch object: body paint, shading from grad F
    mat = next(m for m in me.materials if m and m.name == 'Matte')
    V = np.vstack([p_[0] for p_ in patches]); off = np.cumsum([0] + [len(p_[0]) for p_ in patches])[:-1]
    Fc = np.vstack([p_[1] + o_ for p_, o_ in zip(patches, off)]); N = np.vstack([p_[2] for p_ in patches])
    pm = bpy.data.meshes.new('boot_skin'); pm.from_pydata(V.tolist(), [], Fc.tolist()); pm.update()
    nb = C['lobe_bins']
    for k in range(nb):
        bm_ = bpy.data.materials.get('Matte boot %d' % k) or mat.copy(); bm_.name = 'Matte boot %d' % k
        bm_['paint2_gain'] = 1.0; t_ = k / (nb - 1); bm_['paint2_lobe'] = [C['lobe'][0], C['lobe'][1], C['lobe'][2] * t_ * t_ * (3 - 2 * t_)]
        pm.materials.append(bm_)
    pm.polygons.foreach_set('use_smooth', np.ones(len(pm.polygons), bool))
    fx = V[Fc].mean(1)[:, 0]
    mi = np.clip(((fx - C['lobe_x'][0]) / (C['lobe_x'][1] - C['lobe_x'][0]) * nb).astype(int), 0, nb - 1)
    yl = np.interp(fx, [48.0, 54.0, 72.8], [20.98, 20.74, 20.74 + (C['ys1'] - 20.74) * 18.8 / 16.0])
    mi[np.abs(V[Fc].mean(1)[:, 1]) < yl - 0.05] = 0     # the lid inside the shut lines keeps the plain paint; the lobe is for the quarter facets
    pm.polygons.foreach_set('material_index', mi)
    pm.normals_split_custom_set_from_vertices(N.tolist())
    po = bpy.data.objects.new('boot_skin', pm)
    for c in body.users_collection: c.objects.link(po)
    po.matrix_world = body.matrix_world
    R['patch_verts'] = int(len(V)); R['patch_faces'] = int(len(Fc))
    bpy.ops.wm.save_as_mainfile(filepath=out)
    if rep: json.dump(R, open(rep, 'w'), indent=1)
    print('BOOTSKIN', json.dumps(R))


def quarter_trees():
    deps = bpy.context.evaluated_depsgraph_get()
    return [BVHTree.FromObject(bpy.data.objects[key], deps) for key in ('body', 'boot_skin')]


def quarter_surface():
    from scipy.interpolate import RectBivariateSpline, CubicSpline
    from scipy.ndimage import gaussian_filter

    trees = quarter_trees()

    def width(x, z):
        return max((-p.y for t in trees if (p := t.ray_cast((x, -36, z), (0, 1, 0))[0]) is not None),
                   default=np.nan)

    xs = np.arange(38, 68.01, .125)
    zs = np.arange(20, 31.76, .125)
    a = np.array([[width(x, z) for z in zs] for x in xs])
    # The old z=24 datum sampled both walls of the right flap and propagated
    # them up both flanks. Bridge those lanes and the skirt join on the plain side.
    for j, z in enumerate(zs):
        good = ((abs(xs - 49.05) > .72) & (abs(xs - 53.35) > .72)) | (z >= 27.5)
        good &= np.isfinite(a[:, j]) & (a[:, j] > 23)
        if z < 27.5:
            good &= xs <= 65.875
        curve = CubicSpline(xs[good], a[good, j], bc_type='natural')
        a[:, j] = curve(np.minimum(xs, 65.875) if z < 27.5 else xs)
        if z < 27.5:
            a[xs > 65.875, j] -= .28 * (xs[xs > 65.875] - 65.875)
    good = (zs < 23.375) | (zs > 24.375)
    a = CubicSpline(zs[good], a[:, good], axis=1)(zs)
    return RectBivariateSpline(xs, zs, gaussian_filter(a, (11, 3.6), mode='nearest'))


def finish_flank(obj, surface, mask):
    from deckwindow import ease, keep_orientation
    import paint2
    from paint2 import arr

    m = obj.data
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
    x, y, z = p.T
    i = np.flatnonzero((x > 39) & (x < 67.625) & (z > 21) & (z < 31.2) & (abs(y) > 23.8))
    x, y, z = p[i].T
    r = np.hypot(x - 51.2, z - 22.9)
    sg = np.sign(y)
    target = surface.ev(x, z)
    dep = target - abs(y)
    w = ease(41.5, 46, x) * ease(30.6, 29.25, z) * ease(21, 23, z)
    w *= ease(65.97 + 1.6 * ease(26.35, 28, z), 64.85 + 1.25 * ease(26.35, 28, z), x)
    w *= ease(.46, .29, dep) * ease(-.32, -.15, dep)
    # Carry the same tangent across both skins, but leave their buried overlap in place.
    shade = w.copy()
    if obj.name == 'body':
        w *= ease(.15, .04, dep) * ease(46.18, 44.5, x)
        shade *= ease(.45, .21, dep)
        lamp = ease(65, 65.63, x) * ease(68.2, 67.29, x) * ease(23.4, 24, z) * ease(27.98, 27.48, z)
        shade = np.maximum(shade, lamp * ease(.73, .34, dep))
        shade *= np.where(y > 0, ease(22.99, 23.5, z) + ease(23.5, 22.99, z) * ease(2.69, 2.97, r), 1)
    else:
        w *= ease(23.68, 23.96, z) * ease(47.28, 48.5, x)
        w *= np.where(y > 0, 1 - ease(3.3, 2.65, r) * ease(24.44, 23.95, z), 1)
        target -= np.where(y > 0, .065 * ease(2.21, 2.4, r) * ease(2.64, 2.46, r), 0)
    move = w * (target - abs(y))
    lv = arr(m, 'loops', 'vertex_index', len(m.loops), np.int32)
    cn = arr(m, 'corner_normals', 'vector', len(lv), k=3)
    enc = arr(m.attributes['custom_normal'], 'data', 'value', len(lv), np.int16, 2)
    f = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    index = np.full(len(p), -1, np.int32)
    index[i[w > 0]] = np.flatnonzero(w > 0)
    f = f[(index[f] >= 0).any(1)]

    def cross():
        a, b, c = p[f].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    old = cross()
    p[i, 1] = (y + sg * move).astype(np.float32)
    keep_orientation(p, f, index, old)
    if np.any(((cross() * old).sum(1) <= 0) & (np.linalg.norm(old, axis=1) > 0)):
        raise ValueError('Folded quarter on ' + obj.name)
    m.vertices.foreach_set('co', p.astype(np.float32).ravel())
    m.update()
    nn = np.column_stack((-surface.ev(x, z, dx=1), sg, -surface.ev(x, z, dy=1)))
    nn /= np.linalg.norm(nn, axis=1)[:, None]
    # The paint at the pocket follows the measured flank tangent, not the lamp's upper ledge.
    g = ease(65.1, 65.78, x) * ease(27.95, 27.43, z) * ease(24.8, 26.6, z)
    nn += (np.column_stack((np.full(len(x), .26), sg * .943, np.full(len(x), .2))) - nn) * g[:, None]
    if obj.name == 'boot_skin':
        shade = np.maximum(shade, g * ease(67.1, 66.5, x))
    index[i[shade > 0]] = np.flatnonzero(shade > 0)
    j = np.flatnonzero(index[lv] >= 0)
    k = index[lv[j]]
    cn[j] += (nn[k] - cn[j]) * shade[k, None]
    cn[j] /= np.linalg.norm(cn[j], axis=1)[:, None]
    m.normals_split_custom_set(cn.tolist())
    m.update()
    layer = m.attributes['custom_normal']
    enc[j] = arr(layer, 'data', 'value', len(lv), np.int16, 2)[j]
    layer.data.foreach_set('value', enc.ravel())
    m.update()
    uv = arr(m.uv_layers['paintgloss'], 'data', 'uv', len(lv), np.float32, 2)
    paint2.paint_uvs([obj], True, len(mask), paint2.CFG['studio3']['uv_grid'], mask)
    layer = m.uv_layers['paintgloss']
    uv[j] = arr(layer, 'data', 'uv', len(lv), np.float32, 2)[j]
    layer.data.foreach_set('uv', uv.ravel())
    m.update()
    return dict(max_mm=float(np.max(abs(move))), finish_loops=len(j))


def filler_grid(trees):
    t = np.arange(384) * 2 * np.pi / 384
    r = np.linspace(2.355, 2.495, 5)
    x = 51.2 + np.cos(t[:, None]) * r
    z = 22.9 + np.sin(t[:, None]) * r

    def floor(a, b):
        return max(h.y for tr in trees if (h := tr.ray_cast((a, 33, b), (0, -1, 0))[0]) is not None)

    return t, r, x, z, floor


def filler_shut():
    from scipy.ndimage import maximum_filter

    _, r, x, z, floor = filler_grid(quarter_trees())
    y = np.array([[floor(a, b) for a, b in zip(xx, zz)] for xx, zz in zip(x, z)]) + .016
    # Span the discontinuous floor where the two skins meet; a chord between
    # point samples alone cuts into the higher lip.
    join = (z > 23.4) & (z < 24.35)
    y[join] = maximum_filter(y, size=(5, 5), mode=('wrap', 'nearest'))[join]
    p = np.stack([x, y, z], axis=2).reshape(-1, 3)
    f = [(j, (j + len(r)) % len(p), (j + len(r) + 1) % len(p), j + 1)
         for j in range(len(p)) if j % len(r) != len(r) - 1]
    m = bpy.data.meshes.new('filler_shut')
    m.from_pydata(p.tolist(), [], f)
    m.materials.append(bpy.data.materials['Shut gap'])
    m.update()
    obj = bpy.data.objects.new(m.name, m)
    bpy.data.objects['boot_skin'].users_collection[0].objects.link(obj)


def cmd_filler_seat(out):
    import hashlib
    from pathlib import Path
    from scipy.ndimage import gaussian_filter1d, median_filter

    dest = Path(out).resolve()
    source = '8572b50d33d6c3a1149e6fe6a6c3c923a36f252956889548b5980c97305b779d'
    if dest.suffix != '.blend' or dest.exists() or hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() != source:
        raise ValueError('Use Step 225 and a new output file')
    obj = bpy.data.objects['filler_shut']
    m = obj.data
    trees = quarter_trees()
    t, r, x, z, floor = filler_grid(trees)
    p = arr(m, 'vertices', 'co', len(m.vertices)).reshape(len(t), len(r), 3)
    if not obj.matrix_world.is_identity or not np.array_equal(p[:, :, [0, 2]], np.stack([x, z], axis=2).astype('f')):
        raise ValueError('Unexpected filler outline')

    # Bridge the groove from the two intact skins, not its variable-depth floor.
    lips = np.array([[floor(51.2 + radius * np.cos(angle), 22.9 + radius * np.sin(angle))
                      for radius in (1.95, 2.95)] for angle in t])
    inner, outer = median_filter(lips, size=(11, 1), mode='wrap').T
    seat = inner[:, None] + (outer - inner)[:, None] * (r - 1.95)
    y = gaussian_filter1d(seat, 7, axis=0, mode='wrap') - .020
    reach = y - p[:, :, 1]
    if not np.isfinite(y).all() or reach.min() <= 0 or reach.max() > .21:
        raise ValueError('Unexpected filler shut travel')
    p[:, :, 1] = y
    m.vertices.foreach_set('co', p.astype('f').ravel())
    m.update()
    bpy.context.view_layer.update()
    shut = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())
    if any(shut.overlap(tree) for tree in trees):
        raise ValueError('Filler shut intersects the quarter')
    print('Filler shut peak travel mm', reach.max(), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)


def finish_quarters(mask):
    surface = quarter_surface()
    result = {key: finish_flank(bpy.data.objects[key], surface, mask) for key in ('boot_skin', 'body')}
    filler_shut()
    return result


if __name__ == '__main__':
    main()
