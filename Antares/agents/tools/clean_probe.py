"""G-clean (round 18 c5: ruling-c5-final W4, D5a, D6 B3, D7a): the front arch's landing, roll and printed union are clean.

  python3 clean_probe.py --blend <Exterior-study.blend> --out <new dir> [--add NAME,X,Y,Z,DX,DY,DZ] [--move REGEX,DX,DY,DZ]

Left side (the right mirrors it in build.py). Finished mm, the blend's world.

Rows:
  L1  bonnet gutter landing (ruling-c5-d10 item 4): vertical thickness >= 1.000 design (1.020) on every ray (every 0.05)
      outside the edge band; the band is the bevel width as built (the landing's antares_bevel_width, or c4's live
      "Tool radius" width) + 0.05 design from the free edge, measured as the distance to the nearest ray off the
      footprint (an upper bound, so no ray outside the band is excused); the band covers <= 25% of the footprint; the
      rays on the tub-floor cut are listed with their own minimum
  L1e the thin edge is inherited (--c4, required): the whole footprint's minimum (the bevelled edge) equals c4's measured
      the same way within 0.005 design
  L2  the landing is one island and watertight (every edge on exactly 2 triangles) after its tub-contact boolean
  L3  the landing rests on the wheel tub face to face (D6: contact >= 1 face): landing triangles with all three
      vertices within 1e-4 of the tub's surface (the tub-contact boolean leaves exactly such faces), >= 1 of them and
      >= 0.20 mm2 together, one bead square, so the slicer joins a bead to the tub (where the landing's row chords
      merely dip into the round tub they leave specks of a few hundredths of a mm2); elsewhere the 45 deg gusset
      clears the tub
  R1  front rolled arch lip: its last 1 deg (the fore tip) intersects the wing front top (BVH triangle overlap; D7: the
      outer radius stands 0.33 past the wing's cut, so the end cap passes through the wing sheet)
  R2  the roll is one island and watertight
  N1  no standalone neck < 0.45 at the roll's fore end: the printed union (every printed mesh) voxelised at 0.05 within
      3.0 of the tip, opened by a ball 0.45 across; no residue component that holds exposed roll (roll voxels outside
      every host) and stands >= 0.45 clear of the opened body: thinner than a bead and longer than one, so it stands
      alone (a ledge within one bead of the wall prints inside the wall's perimeter and is listed); the exposed roll is
      present there (> 0, so a buried roll fails); thin host sheet nearby is a diagnostic
  N2  no detached print component: every mesh island of every printed object meeting the box is joined to the others
      where they intersect (BVH overlap), touch (<= 0.002) or contain one another; no joined group lies wholly inside the
      ruled front arch box (x -62.5..-46.0, z 0..22.5, |y| >= 16.0)
Controls (each must FAIL):
  --neck X,Y   the landing cut to 0.95 design thick at the 7 x 7 probe rays nearest X,Y (>= 2 bevel widths in)  -> L1
  --band W     the edge band widened to W (over the whole footprint)                                          -> L1 (cap)
  --add 'L front rolled arch lip whisker,...'  a 0.30 x 2.00 green whisker on the roll's fore end  -> N1
  --add 'ribbon,...'   a 0.30 x 8.0 green ribbon floating in the arch                               -> N2
  a variant build with the landing floored 0.05 above the tub                                       -> L3
  a buried roll is not buildable inside a host sheet < 0.9 thick (the roll is 1.53 deep): N1's 'exposed roll present'
  clause and arch_probe's roll-deleted control (A3) stand for it
Certifies the landing, roll and union in the front arch box; NOT the slice (support) rows, NOT the rest of the car.
Exit 0 PASS, 1 FAIL.
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
ROLLRX = r"^L front rolled arch lip"
LAND, TUB, ROLL, WING, LIP = "L bonnet gutter landing", "L front wheel tub", "L front rolled arch lip", "L wing front top", "L front rim lip"
F_D, VOX = 1.02002, .05
BOX = (-66.0, -44.0, 0.0, 23.0, 15.5, 29.5)
RULED = (-62.5, -46.0, 0.0, 22.5, 16.0)


def worker(job_path):
    import bmesh
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    job = json.loads(Path(job_path).read_text()); out = Path(job["out"])
    green = next((o.material_slots[0].material for o in bpy.data.objects if o.name == WING and o.material_slots), None)
    for m in job.get("move", []):
        for o in bpy.context.scene.objects:
            if re.search(m[0], o.name):
                o.location += Vector(m[1:4])
    if job.get("neck"):   # control: a 0.35 x 0.35 neck, every ray in it 0.95 design thick (one cut column per probe ray)
        x, y = job["neck"]; ld = bpy.data.objects[LAND]; dg0 = bpy.context.evaluated_depsgraph_get()
        e0 = ld.evaluated_get(dg0); m0 = e0.to_mesh(); m0.transform(ld.matrix_world)
        V0 = np.array([v.co[:] for v in m0.vertices])
        b0 = BVHTree.FromPolygons([tuple(v.co) for v in m0.vertices], [tuple(p.vertices) for p in m0.polygons]); e0.to_mesh_clear()
        gx_ = np.arange(V0[:, 0].min() - .05, V0[:, 0].max() + .05, VOX); gy_ = np.arange(V0[:, 1].min() - .05, V0[:, 1].max() + .05, VOX)
        ci, cj = int(np.argmin(np.abs(gx_ - x))), int(np.argmin(np.abs(gy_ - y))); vs, fs, w = [], [], .026
        for ii in range(ci - 3, ci + 4):
            for jj in range(cj - 3, cj + 4):
                zs, q = [], Vector((float(gx_[ii]), float(gy_[jj]), 60.0))
                for _ in range(8):
                    loc, _n, _i, _d = b0.ray_cast(q, Vector((0, 0, -1)), 100.0)
                    if loc is None:
                        break
                    zs.append(loc.z); q = loc - Vector((0, 0, 1e-4))
                lo = zs[1] + .95 * F_D; b = len(vs)
                vs += [(gx_[ii] + u * w, gy_[jj] + v * w, z) for z in (lo, zs[0] + 1.0) for v in (-1, 1) for u in (-1, 1)]
                fs += [[b + k for k in f] for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]
        me = bpy.data.meshes.new("ctl neck cutter"); me.from_pydata([tuple(map(float, v)) for v in vs], [], fs)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        cu = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(cu)
        bo = ld.modifiers.new("ctl neck", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.solver = "EXACT"; bo.use_self = True; bo.object = cu
        with bpy.context.temp_override(object=ld, active_object=ld):
            bpy.ops.object.modifier_move_to_index(modifier=bo.name, index=len(ld.modifiers) - 1)
        cu.hide_set(True); cu.hide_render = True
        print(f"CTL neck at ({gx_[ci]:.3f}, {gy_[cj]:.3f}): 7 x 7 probe rays, each cut to {.95 * F_D:.4f} over its own bottom")
    for a in job.get("add", []):
        name, c, d = a[0], Vector(a[1:4]), Vector(a[4:7]) / 2
        vs = [c + Vector((i * d.x, j * d.y, k * d.z)) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in vs], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        me.materials.append(green); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()

    def tris(o):
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); bmesh.ops.triangulate(bm, faces=bm.faces); bm.verts.index_update()
        V = np.array([v.co[:] for v in bm.verts], float); T = np.array([[v.index for v in f.verts] for f in bm.faces], int).reshape(-1, 3)
        bm.free(); ev.to_mesh_clear(); return V, T

    def tree(objs):
        VV, TT, own, off = [], [], [], 0
        for i, o in enumerate(objs):
            V, T = tris(o); VV.append(V); TT.append(T + off); own.append(np.full(len(T), i)); off += len(V)
        V, T = np.vstack(VV), np.vstack(TT)
        return BVHTree.FromPolygons([tuple(v) for v in V], [tuple(t) for t in T], all_triangles=True), np.concatenate(own)

    def cast(bvh, own, o, d, maxd):
        p = o0 = Vector(o); hits = []
        for _ in range(200):
            left = maxd - (p - o0).length
            if left <= 0:
                break
            loc, _n, idx, _d = bvh.ray_cast(p, d, left)
            if loc is None:
                break
            q = int(own[idx]); p = loc + d * 1e-4
            if hits and hits[-1][1] == q and (loc - hits[-1][0]).length < 2e-4:
                continue
            hits.append((loc.copy(), q))
        return hits
    res = {}
    sc = bpy.context.scene; res["bake"] = np.array([sc.get("antares_scale", np.nan), sc.get("antares_shift_x", np.nan)], float)
    ld = bpy.data.objects[LAND]; tr = ld.modifiers.get("Tool radius")
    res["L_bw"] = np.array(float(ld.get("antares_bevel_width", tr.width if tr else np.nan)))
    lipo = bpy.data.objects[LIP]; w = [lipo.matrix_world @ Vector(c) for c in lipo.bound_box]
    res["hub"] = [(min(p.x for p in w) + max(p.x for p in w)) / 2, (min(p.z for p in w) + max(p.z for p in w)) / 2]
    for n in ((LAND, TUB) if job.get("landing_only") else (LAND, ROLL, WING, TUB)):
        V, T = tris(bpy.data.objects[n]); res[f"V {n}"], res[f"T {n}"] = V, T
    # landing / tub vertical rays
    land, tub = bpy.data.objects[LAND], bpy.data.objects[TUB]
    bvh, own = tree([land, tub]); V = res[f"V {LAND}"]
    xs = np.arange(V[:, 0].min() - .05, V[:, 0].max() + .05, VOX); ys = np.arange(V[:, 1].min() - .05, V[:, 1].max() + .05, VOX)
    top = V[:, 2].max() + 1.0; LR = np.full((len(xs), len(ys), 6), np.nan, np.float32); LO = np.full((len(xs), len(ys), 6), -1, np.int8)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            for k, (p, q) in enumerate(cast(bvh, own, (x, y, top), Vector((0, 0, -1)), 30.0)[:6]):
                LR[i, j, k] = p.z; LO[i, j, k] = q
    res["L_xs"], res["L_ys"], res["L_z"], res["L_o"] = xs, ys, LR, LO
    tb, _ = tree([tub]); dv = []   # L3: landing vertices lying on the tub's surface
    for v in V:
        loc, _n, _i, d = tb.find_nearest(Vector(v), .01)
        dv.append(d if loc is not None else 1.0)
    res["L_vdist"] = np.array(dv)
    if job.get("landing_only"):
        np.savez_compressed(out / "data.npz", **res); return
    # the printed union, voxel columns along z
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.visible_get() is not None and "shadow floor" not in o.name.lower()
            and not any("not for print" in c.name.lower() for c in o.users_collection)]
    sel = []
    for o in objs:
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(p.x for p in bb) >= BOX[0] and min(p.x for p in bb) <= BOX[1] and min(p.z for p in bb) <= BOX[3] and min(p.y for p in bb) <= -BOX[4] \
                and max(p.y for p in bb) >= -BOX[5]:
            sel.append(o)
    bvh, own = tree(sel); isroll = [bool(re.search(ROLLRX, o.name)) for o in sel]
    gx = np.arange(BOX[0] + VOX / 2, BOX[1], VOX); gy = np.arange(-BOX[5] + VOX / 2, -BOX[4], VOX)
    starts, ends, cols, rl = [], [], [], []
    for i, x in enumerate(gx):
        for j, y in enumerate(gy):
            hits = cast(bvh, own, (x, y, BOX[3] + 1.0), Vector((0, 0, -1)), BOX[3] - BOX[2] + 2.0)
            inside, ivs = {}, []
            for p, q in hits:   # every object's own inside intervals (parity per object)
                if q in inside:
                    ivs.append((p.z, inside.pop(q), isroll[q]))
                else:
                    inside[q] = p.z
            for lo, hi, r_ in ivs:
                starts.append(lo); ends.append(hi); cols.append(i * len(gy) + j); rl.append(r_)
    res["U_gx"], res["U_gy"], res["U_lo"], res["U_hi"], res["U_col"], res["U_roll"] = gx, gy, np.array(starts), np.array(ends), np.array(cols), np.array(rl)
    # N2: islands of every printed mesh meeting the ruled box, joined where they intersect, touch (<= 0.002) or contain
    isl = []
    for o in sel:
        V, T = tris(o)
        if not len(T):
            continue
        p_ = list(range(len(V)))
        def fnd(i):
            while p_[i] != i:
                p_[i] = p_[p_[i]]; i = p_[i]
            return i
        for a, b, c in T:
            for u, v in ((a, b), (b, c)):
                ru, rv = fnd(u), fnd(v)
                if ru != rv:
                    p_[ru] = rv
        lab = np.array([fnd(v) for v in range(len(V))]); tl = lab[T[:, 0]]
        for r_ in np.unique(tl):
            TT = T[tl == r_]; idx = np.unique(TT); VV = V[idx]; remap = {v: k for k, v in enumerate(idx)}
            TT = np.vectorize(remap.get)(TT)
            isl.append({"name": o.name, "V": VV, "T": TT, "lo": VV.min(0) - .002, "hi": VV.max(0) + .002,
                        "bvh": BVHTree.FromPolygons([tuple(v) for v in VV], [tuple(t) for t in TT], all_triangles=True)})
    def inside_isl(p, B):
        n_ = 0; q = Vector(p); d = Vector((1, .000123, .000457)).normalized()
        for _ in range(400):
            loc, _n, _i, _d = B["bvh"].ray_cast(q, d, 1e3)
            if loc is None:
                break
            n_ += 1; q = loc + d * 1e-4
        return n_ % 2 == 1
    par = list(range(len(isl)))
    def fi(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for a in range(len(isl)):
        for b in range(a + 1, len(isl)):
            A_, B_ = isl[a], isl[b]
            if fi(a) == fi(b) or (A_["lo"] > B_["hi"]).any() or (B_["lo"] > A_["hi"]).any():
                continue
            hit = bool(A_["bvh"].overlap(B_["bvh"]))
            if not hit:
                for X_, Y_ in ((A_, B_), (B_, A_)):
                    for v in X_["V"][:: max(1, len(X_["V"]) // 400)]:
                        loc, _n, _i, d = Y_["bvh"].find_nearest(Vector(v), .002)
                        if loc is not None:
                            hit = True; break
                    if hit:
                        break
            if not hit:
                hit = inside_isl(A_["V"][0], B_) or inside_isl(B_["V"][0], A_)
            if hit:
                par[fi(a)] = fi(b)
    comps = {}
    for i, I in enumerate(isl):
        comps.setdefault(fi(i), []).append(i)
    det = []
    for k, m in comps.items():
        V_ = np.vstack([isl[i]["V"] for i in m])
        if V_[:, 0].min() >= RULED[0] and V_[:, 0].max() <= RULED[1] and V_[:, 2].min() >= RULED[2] and V_[:, 2].max() <= RULED[3] \
                and (-V_[:, 1]).min() >= RULED[4]:
            det.append(sorted({isl[i]["name"] for i in m}))
    res["N2_detached"] = np.array(json.dumps(det)); res["N2_islands"] = np.array(len(isl)); res["N2_comps"] = np.array(len(comps))
    # R1: the roll's last degree against the host paint
    roll = bpy.data.objects[ROLL]; V, T = tris(roll); c_ = V[T].mean(axis=1)
    a_ = np.degrees(np.arctan2(c_[:, 2] - 9.35 * F_D, c_[:, 0] - res["hub"][0])); tipT = T[a_ >= a_.max() - 1.0]
    tb = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(t) for t in tipT], all_triangles=True); touch = []
    for o in sel:
        if re.search(ROLLRX, o.name):
            continue
        Vo, To = tris(o)
        if len(To) and bool(tb.overlap(BVHTree.FromPolygons([tuple(v) for v in Vo], [tuple(t) for t in To], all_triangles=True))):
            touch.append(o.name)
    res["R1_hosts"] = np.array(json.dumps(touch))
    np.savez_compressed(out / "data.npz", **res)


def islands(T):
    p = list(range(int(T.max()) + 1))

    def f(i):
        while p[i] != i:
            p[i] = p[p[i]]; i = p[i]
        return i
    for a, b, c in T:
        for u, v in ((a, b), (b, c)):
            ru, rv = f(u), f(v)
            if ru != rv:
                p[ru] = rv
    return len({f(v) for v in np.unique(T)})


def open_edges(T):
    e = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return int((cnt != 2).sum())


def signed_to_mesh(P, V, T):
    """Signed distance from points to a closed mesh (negative inside): nearest point on triangles, parity along +x."""
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; out = []
    for p in P:
        ab, ac, ap = B - A, C - A, p - A
        d00, d01, d11 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1); d20, d21 = (ap * ab).sum(1), (ap * ac).sum(1)
        den = d00 * d11 - d01 * d01; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
        v, w = np.clip(v, 0, 1), np.clip(w, 0, 1); s = v + w; v, w = np.where(s > 1, v / s, v), np.where(s > 1, w / s, w)
        q = A + v[:, None] * ab + w[:, None] * ac; dmin = np.sqrt(((q - p) ** 2).sum(1)).min()
        # parity: triangles crossed by the ray p + t (1, 0.000123, 0.000457)
        dvec = np.array([1, .000123, .000457]); e1, e2 = ab, ac; h = np.cross(dvec, e2); a = (e1 * h).sum(1)
        ok = np.abs(a) > 1e-12; fa = np.where(ok, 1 / np.where(ok, a, 1), 0); s_ = p - A; u = fa * (s_ * h).sum(1)
        qq = np.cross(s_, e1); vv = fa * (qq * dvec).sum(1); t = fa * (qq * e2).sum(1)
        hit = ok & (u >= 0) & (vv >= 0) & (u + vv <= 1) & (t > 0)
        out.append(-dmin if hit.sum() % 2 else dmin)
    return np.array(out)


def rows_of_landing_edge(D):
    """The whole footprint's minimum vertical landing thickness (L1e), the same rays as rows_of."""
    Lz, Lo = D["L_z"], D["L_o"]; m = np.inf
    for i in range(Lz.shape[0]):
        for j in range(Lz.shape[1]):
            zl = [z for z, o in zip(Lz[i, j], Lo[i, j]) if o == 0]
            if len(zl) >= 2:
                m = min(m, zl[0] - zl[1])
    return None, float(m)


def rows_of(D):
    from scipy import ndimage as nd
    rows, diag = [], []
    hub = D["hub"]
    # ---- landing
    xs, ys, Lz, Lo = D["L_xs"], D["L_ys"], D["L_z"], D["L_o"]
    thick = np.full(Lz.shape[:2], np.nan); gap = np.full(Lz.shape[:2], np.nan)
    for i in range(len(xs)):
        for j in range(len(ys)):
            zl = [z for z, o in zip(Lz[i, j], Lo[i, j]) if o == 0]; zt = [z for z, o in zip(Lz[i, j], Lo[i, j]) if o == 1]
            if len(zl) >= 2:
                thick[i, j] = zl[0] - zl[1]
                below = [z for z in zt if z <= zl[1] + .01]
                if below:
                    gap[i, j] = zl[1] - below[0]
    inn = np.isfinite(thick); bw = float(D["L_bw"]); S, sx = D["bake"]
    band = float(D["band"]) if "band" in D else bw + .05 * F_D
    dist = nd.distance_transform_edt(inn) * VOX   # to the nearest ray off the footprint: >= the distance to the free edge
    test = inn & (dist >= band); frac = 1 - test.sum() / inn.sum()
    th = float(np.nanmin(np.where(test, thick, np.nan))) if test.any() else float("nan"); edge = float(np.nanmin(thick))
    X_ = xs[:, None] + 0 * ys[None, :]; cx, R = S * -46.5 + sx, S * 12.0
    zb = np.full(thick.shape, np.nan)
    for i in range(len(xs)):
        for j in range(len(ys)):
            zl = [z for z, o in zip(Lz[i, j], Lo[i, j]) if o == 0]
            if len(zl) >= 2:
                zb[i, j] = zl[1]
    fl = S * 9.65 + np.sqrt(np.clip(R ** 2 - (X_ - cx) ** 2, 0, None))
    onfl = test & (np.abs(X_ - cx) < R) & (np.abs(zb - fl) <= 1e-3)
    thf = float(np.nanmin(np.where(onfl, thick, np.nan))) if onfl.any() else float("nan")
    rows.append(("L1 landing thickness", math.isfinite(bw) and np.isfinite(th) and th >= 1.0 * F_D - 1e-4 and frac <= .25
                 and (not onfl.any() or thf >= 1.0 * F_D - 1e-4),
                 f"vertical thickness min {th:.4f} (>= 1.020, 1.000 design) over {int(test.sum())} rays outside the edge band; bevel width as"
                 f" built {bw:.4f}, band {band:.4f} ({'override' if 'band' in D else 'bevel + 0.05 design'}) covers {frac:.3f} of {int(inn.sum())}"
                 f" footprint rays (<= 0.25); on the tub-floor cut {int(onfl.sum())} rays, min {thf:.4f}; whole footprint (edge) min {edge:.4f}"))
    if "c4_edge" in D:
        c4e = float(D["c4_edge"])
        rows.append(("L1e thin edge inherited", abs(edge - c4e) <= .005 * F_D,
                     f"whole-footprint min {edge:.4f}, c4 measured the same way {c4e:.4f} (c4 bevel width {float(D['c4_bw']):.4f});"
                     f" difference {edge - c4e:+.4f} (<= 0.0051, 0.005 design)"))
    else:
        rows.append(("L1e thin edge inherited", False, "no c4 reference (--c4)"))
    k_ = np.unravel_index(np.argmax(np.where(inn, dist, -1)), dist.shape)
    diag.append(f"deepest footprint ray (for the neck control): x {xs[k_[0]]:.3f} y {ys[k_[1]]:.3f}, {dist[k_]:.3f} from the edge"
                f" ({dist[k_] / bw if bw else float('nan'):.1f} bevel widths)")
    V, T = D[f"V {LAND}"], D[f"T {LAND}"]; ni, oe = islands(T), open_edges(T)
    rows.append(("L2 landing solid", ni == 1 and oe == 0, f"islands {ni} (1); edges not on exactly 2 triangles {oe} (0)"))
    span = np.abs(xs - hub[0]) < 12.0 * F_D
    g = np.where(span[:, None] & inn, gap, np.nan)
    contact = np.isfinite(g) & (np.abs(g) <= .002)
    on = (D["L_vdist"][T] <= 1e-4).all(axis=1); P = V[T[on]]
    area = float(np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum() / 2) if on.any() else 0.0
    fx = (P[:, :, 0].min(), P[:, :, 0].max()) if on.any() else (float("nan"),) * 2
    rows.append(("L3 landing on the tub", int(on.sum()) >= 1 and area >= .45 * .45,
                 f"landing faces lying on the tub (3 vertices within 1e-4 of its surface): {int(on.sum())} (>= 1), area {area:.3f} mm2"
                 f" (>= 0.20, one bead square), x {fx[0]:.2f}..{fx[1]:.2f}"))
    diag.append(f"landing-to-tub vertical rays in the arch span: gap <= 0.002 on {int(contact.sum())}, min {np.nanmin(g) if np.isfinite(g).any() else float('nan'):.4f}")
    # ---- roll
    RV, RT = D[f"V {ROLL}"], D[f"T {ROLL}"]
    cz = 9.35 * F_D; ang = np.degrees(np.arctan2(RV[:, 2] - cz, RV[:, 0] - hub[0]))
    tipv = RV[ang >= ang.max() - .05]; hosts = json.loads(str(D["R1_hosts"]))
    sd = signed_to_mesh(tipv, D[f"V {WING}"], D[f"T {WING}"])
    rows.append(("R1 roll tip on the wing", WING in hosts, f"the roll's last 1 deg (fore tip at {ang.max():.2f} deg) intersects {hosts or 'nothing'}"
                 f" (must include {WING}); tip vertices' min signed distance to the wing {sd.min():.4f}"))
    ni, oe = islands(RT), open_edges(RT)
    rows.append(("R2 roll solid", ni == 1 and oe == 0, f"islands {ni} (1); edges not on exactly 2 triangles {oe} (0)"))
    # ---- voxels
    gx, gy = D["U_gx"], D["U_gy"]; nz = int(round((BOX[3] - BOX[2]) / VOX)); gz = BOX[2] + VOX / 2 + VOX * np.arange(nz)
    occ = np.zeros((len(gx), len(gy), nz), bool)
    for lo, hi, c in zip(D["U_lo"], D["U_hi"], D["U_col"]):
        i, j = divmod(int(c), len(gy)); a, b = np.searchsorted(gz, lo), np.searchsorted(gz, hi)
        occ[i, j, a:b] = True
    rocc = np.zeros_like(occ); hocc = np.zeros_like(occ)
    for lo, hi, c, r_ in zip(D["U_lo"], D["U_hi"], D["U_col"], D["U_roll"]):
        i, j = divmod(int(c), len(gy)); a, b = np.searchsorted(gz, lo), np.searchsorted(gz, hi)
        (rocc if r_ else hocc)[i, j, a:b] = True
    X, Y, Z = np.meshgrid(gx, gy, gz, indexing="ij")
    det = json.loads(str(D["N2_detached"]))
    rows.append(("N2 no detached component", not det, f"{len(det)} components wholly inside the ruled box and touching nothing (0): {det[:4]};"
                 f" {int(D['N2_islands'])} mesh islands in {int(D['N2_comps'])} joined groups"))
    tip = tipv.mean(axis=0); r = 3.0; pad = 1.0
    sl = tuple(slice(max(0, int(np.searchsorted(g_, c - r - pad))), int(np.searchsorted(g_, c + r + pad))) for g_, c in ((gx, tip[0]), (gy, tip[1]), (gz, tip[2])))
    sub = occ[sl]; k = int(round(.225 / VOX)); ball = np.zeros((2 * k + 1,) * 3, bool)
    zz, yy, xx = np.mgrid[-k:k + 1, -k:k + 1, -k:k + 1]; ball[(xx ** 2 + yy ** 2 + zz ** 2) <= (.225 / VOX) ** 2] = True
    opened = nd.binary_opening(sub, structure=ball)
    res_ = sub & ~opened
    sX, sY, sZ = X[sl], Y[sl], Z[sl]; within = (sX - tip[0]) ** 2 + (sY - tip[1]) ** 2 + (sZ - tip[2]) ** 2 <= r * r
    dist = nd.distance_transform_edt(~opened) * VOX
    exposed = rocc[sl] & ~hocc[sl]   # the roll where it stands clear of its host
    rl, rn = nd.label(res_ & within); necks, ledges, hostres = [], [], []
    for q in range(1, rn + 1):
        m = rl == q; dm = float(dist[m].max())
        if dm >= .15:
            (necks if (m & exposed).any() and dm >= .45 else ledges if (m & exposed).any() else hostres).append((round(dm, 3), int(m.sum()), int((m & exposed).sum())))
    nexp = int((exposed & within).sum())
    rows.append(("N1 no neck < 0.45 at the roll's end", not necks and nexp > 0,
                 f"thin residue with exposed roll standing >= 0.45 clear of the 0.45-ball opening within 3.0 of the tip: {necks or 'none'}"
                 f" (depth, voxels, exposed-roll voxels); exposed roll there {nexp} voxels (> 0); ledges within one bead: {ledges or 'none'}"))
    diag.append(f"host-only residue near the roll tip (thin host sheet, not the roll): {hostres or 'none'}")
    return rows, diag


def main():
    if "--worker" in sys.argv:
        worker(sys.argv[sys.argv.index("--worker") + 1]); return
    ap = argparse.ArgumentParser(); ap.add_argument("--blend", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--add", action="append", default=[], help="control: NAME,X,Y,Z,DX,DY,DZ a green box (world, finished)")
    ap.add_argument("--move", action="append", default=[], help="control: REGEX,DX,DY,DZ")
    ap.add_argument("--c4", help="the c4 Exterior-study.blend (L1e reference)")
    ap.add_argument("--neck", help="control: X,Y a 0.95-design neck in the landing")
    ap.add_argument("--band", type=float, help="control: the L1 edge band width override")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    add = [[t.split(",")[0]] + [float(v) for v in t.split(",")[1:]] for t in a.add]
    move = [[t.split(",")[0]] + [float(v) for v in t.split(",")[1:]] for t in a.move]
    neck = [float(v) for v in a.neck.split(",")] if a.neck else None
    env = dict(os.environ); env.setdefault("TMPDIR", "/Volumes/BigMac_Ext/antares_tmp/tmp")

    def run(blend, o, extra):
        o.mkdir(parents=True, exist_ok=True); job = o / "job.json"; job.write_text(json.dumps(dict({"out": str(o)}, **extra)))
        r = subprocess.run([BLENDER, "-b", "--factory-startup", blend, "--python-exit-code", "1", "-P", __file__, "--", "--worker", str(job)],
                           capture_output=True, text=True, env=env)
        (o / "worker.log").write_text(r.stdout + r.stderr)
        if r.returncode or not (o / "data.npz").exists():
            raise SystemExit(f"worker failed; see {o / 'worker.log'}")
        return dict(np.load(o / "data.npz", allow_pickle=False))
    D = run(a.blend, out, {"add": add, "move": move, "neck": neck})
    if a.band is not None:
        D["band"] = np.array(a.band)
    if a.c4:
        C = run(a.c4, out / "c4ref", {"landing_only": True}); C["bake"] = np.array([1.0, 0.0]) if not np.isfinite(C["bake"]).all() else C["bake"]
        _, cd = rows_of_landing_edge(C); D["c4_edge"], D["c4_bw"] = np.array(cd), C["L_bw"]
    rows, diag = rows_of(D)
    ok = all(p for _, p, _ in rows); h = hashlib.sha256(Path(a.blend).read_bytes()).hexdigest()
    lines = [f"# clean_probe: {'PASS' if ok else 'FAIL'}", "", f"blend {a.blend} sha {h[:12]}" + (f"; add {add}" if add else "") + (f"; move {move}" if move else "")
             + (f"; neck {neck}" if neck else "") + (f"; band {a.band}" if a.band is not None else "") + (f"; c4 {a.c4}" if a.c4 else ""),
             "", "| Row | Result | Measured |", "|---|---|---|"] + [f"| {i} | {'PASS' if p else 'FAIL'} | {t} |" for i, p, t in rows]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    (out / "report.json").write_text(json.dumps({"blend": a.blend, "sha256": h, "add": add, "move": move, "rows": [{"id": i, "pass": p, "value": t} for i, p, t in rows]}, indent=1))
    lines += ["", "Diagnostics:"] + [f"- {d}" for d in diag]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines)); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
