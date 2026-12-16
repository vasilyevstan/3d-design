"""G-rear (c6 Item 1, ruling-c6-final): the rear rows put into service on the unchanged base B0, with their controls.

usage: python3 rear.py --base B0.blend --cand CANDIDATE.blend --out DIR [--controls] [--views-base R.json --views-cand R.json]
       python3 rear.py --freeze --base B0.blend --out DIR      (writes ref/c6-boxes.json masks and ref/c6-deferrals.json)

Every row is one of two kinds:
  no-worse  compared with the frozen B0 value (or B0 itself); it must PASS when the candidate is B0;
  target    an absolute gate that Items 2-5 must meet; on B0 it records the "before" value and is expected to FAIL
            where the ruling says c5/B0 fails it (turn width, G-quarter c/d/f, lamp outer edge, side return width,
            pipe land, flap groove, lid topology).
A row whose evidence is missing is NOT JUDGED with a reason; a NOT JUDGED no-worse row counts as FAIL (1i: a missing
or empty row is a FAIL).  RESULT is PASS when every no-worse row passes (and, with --controls, every control fails its
own row).  The target rows are reported, not part of RESULT, until the build items claim them (TARGET: line).
Frozen references: ref/c6-boxes.json (boxes, roster, equal-hash list, masks), ref/lines/c6-rear.json (the new rear
traces with coverage hashes), ref/c6-deferrals.json (D-1..D-6 on B0), ref/cameras/owner-rear*.json, owner-end-side.json.
"""
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ANT = HERE.parent.parent
REF = ANT / "agents" / "ref"
sys.path.insert(0, str(HERE))
import compare as C  # noqa: E402

BOXES = REF / "c6-boxes.json"
TRACES = REF / "lines" / "c6-rear.json"
DEFER = REF / "c6-deferrals.json"
EXCLUDE = r"(?i)shadow floor|not for print"
ID_CAMS = ["photo-rear-right", "photo-rear-left", "photo-side", "owner-rear", "owner-rear-quarter-R", "owner-end-side"]
SHADE_CAMS = ["photo-rear-left", "owner-end-side", "owner-rear-quarter-R", "owner-rear"]
OUTER = ["lower optic.001", "smoked lamp lens", "upper optic.001"]   # the outer lamp tiers, bottom to top, per side
INNER = ["lower optic", "upper optic"]
CREASE_Y = [round(-22 + 0.5 * i, 3) for i in range(89)]
TURN_Y = [0.0, 12.0, -12.0, 20.0, -20.0, 22.0, -22.0]
Q_X = sorted(set([round(54 + 0.5 * i, 3) for i in range(32)] + [57.08, 57.1, 57.15, 57.2, 68.13]))
Q_Z = (17.0, 34.0, 0.005)
QG_X = [round(54 + 0.1 * i, 3) for i in range(151)]
QG_Z = [24.0, 27.0, 27.5, 28.0, 28.5, 29.0, 29.5, 30.0, 30.5, 31.0]
SEAM_X = [57.085, 57.1, 57.12, 57.145]
FLAP = (52.8655, 21.6755, 2.55)          # centre x, z and radius (finished), right side
LAMP_Y = [19.5, 20.5, 21.5, 22.0]
SLIT = {"y": (15.0, 25.0), "z": (17.0, 29.0), "step": 0.02}
STATIONS = [("vertical leg", 18.19, 24.0, 69.877), ("horizontal leg", 22.40, 27.2, 69.767)]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hx(b):
    return hashlib.sha256(b).hexdigest()[:16]


CAMDIR = REF / "cameras"


def set_ref(ref, profile):
    """c7 C0 §1.1: the lane's ref root and camera directory (legacy-c6 = ref/legacy-c6/cameras, verbatim c6 bytes)."""
    global REF, BOXES, TRACES, DEFER, CAMDIR
    REF = Path(ref).resolve()
    BOXES, TRACES, DEFER = REF / "c6-boxes.json", REF / "lines" / "c6-rear.json", REF / "c6-deferrals.json"
    CAMDIR = REF / ("legacy-c6/cameras" if profile == "legacy-c6" else "cameras")


def load_cam(name):
    return json.loads((CAMDIR / f"{name}.json").read_text())


# ------------------------------------------------------------------------------------------------ Blender worker


def worker(job):
    import bpy
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    out = Path(job["out"])
    ob = bpy.data.objects
    sc = bpy.context.scene

    def wco(o):
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        M = np.array(o.matrix_world)
        return co @ M[:3, :3].T + M[:3, 3]

    def set_wco(o, W):
        Mi = np.array(o.matrix_world.inverted())
        L = W @ Mi[:3, :3].T + Mi[:3, 3]
        o.data.vertices.foreach_set("co", L.ravel()); o.data.update()

    def objs(sel):
        if isinstance(sel, str):
            return [o for o in ob if o.type == "MESH" and re.search(sel, o.name)]
        return [ob[n] for n in sel]

    for m in job.get("mut") or []:
        op = m["op"]
        if op == "delete":
            for n in m["names"]:
                ob.remove(ob[n], do_unlink=True)
        elif op == "move":
            for o in objs(m["names"]):
                o.location = o.location + Vector(m["vec"])
        elif op == "vfunc":   # world-space vertex function: code sees X (n,3) and np, edits X in place
            k = 0
            for o in objs(m["names"]):
                if m.get("bbox"):
                    bb = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
                    lo, hi = m["bbox"]
                    if any(bb[:, i].max() < lo[i] or bb[:, i].min() > hi[i] for i in range(3)):
                        continue
                o.data = o.data.copy(); X = wco(o); X0 = X.copy()
                exec(m["code"], {"np": np}, {"X": X})
                k += int(np.any(np.abs(X - X0) > 1e-9, 1).sum()); set_wco(o, X)
            assert k or m.get("may_be_empty"), f"vfunc moved no vertex: {m}"
        elif op == "delete_faces_box":
            k = 0
            for o in objs(m["names"]):
                o.data = o.data.copy(); bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
                lo, hi = m["box"]
                dead = [f for f in bm.faces if all(lo[i] <= (M @ f.calc_center_median())[i] <= hi[i] for i in range(3))]
                k += len(dead); bmesh.ops.delete(bm, geom=dead, context="FACES"); bm.to_mesh(o.data); bm.free()
            assert k, f"delete_faces_box removed nothing: {m}"
        elif op == "add_degenerate":   # one collapsed triangle sharing an edge with an existing face
            o = ob[m["name"]]; o.data = o.data.copy(); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
            f = bm.faces[0]; a, b = f.verts[0], f.verts[1]
            c = bm.verts.new(a.co.copy()); bm.faces.new((b, a, c)); bm.to_mesh(o.data); bm.free()
        elif op == "add_box":
            lo, hi = np.array(m["box"][0]), np.array(m["box"][1])
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
            for v in bm.verts:
                v.co = Vector((lo + (np.array(v.co) + 0.5) * (hi - lo)).tolist())
            me = bpy.data.meshes.new(m["name"]); bm.to_mesh(me); bm.free()
            o = bpy.data.objects.new(m["name"], me); sc.collection.objects.link(o)
            if m.get("material_of"):
                o.data.materials.append(ob[m["material_of"]].material_slots[0].material)
        elif op == "affine":   # world affine A (4x4) on every unparented object (the children follow)
            from mathutils import Matrix
            A = Matrix(m["A"])
            for o in list(ob):
                if o.parent is None:
                    o.matrix_world = A @ o.matrix_world
        elif op in ("delete_seat_faces", "move_seat_vertex"):   # faces/one interior vertex of n seated on host m
            dg0 = bpy.context.evaluated_depsgraph_get(); hm = ob[m["host"]]; e = hm.evaluated_get(dg0); me = e.to_mesh()
            me.calc_loop_triangles(); Mh = hm.matrix_world
            HV = [Mh @ v.co for v in me.vertices]; HT = [t.vertices[:] for t in me.loop_triangles]; e.to_mesh_clear()
            ht = BVHTree.FromPolygons(HV, HT, all_triangles=True)
            o = ob[m["name"]]
            if m.get("bake", True):   # the seat lives on the evaluated mesh: bake the modifiers, then edit
                me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg0), preserve_all_data_layers=True, depsgraph=dg0)
                o.modifiers.clear(); o.data = me2
            else:
                o.data = o.data.copy()
            bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
            near = {v.index: ht.find_nearest(M @ v.co, 0.002) for v in bm.verts}
            seat = {i for i, h in near.items() if h[0] is not None}
            bm.verts.ensure_lookup_table()
            if op == "delete_seat_faces":
                dead = [f for f in bm.faces if all(v.index in seat for v in f.verts)]
                assert dead, f"no seated face: {m}"
                bmesh.ops.delete(bm, geom=dead, context="FACES")
            else:
                inner = [i for i in seat if len(bm.verts[i].link_edges) >= 4 and
                         all(w.index in seat for ed in bm.verts[i].link_edges for w in ed.verts) and
                         all(w.index in seat for f in bm.verts[i].link_faces for w in f.verts)]
                assert inner, f"no interior seat vertex: {m}"
                i = sorted(inner)[len(inner) // 2]; v = bm.verts[i]; h = near[i]
                nw = (M @ v.co - h[0]).normalized() if (M @ v.co - h[0]).length > 1e-9 else h[1]
                Mi = M.inverted(); v.co = Mi @ (M @ v.co + nw * m["dist"])
            bm.to_mesh(o.data); bm.free()
        elif op == "modifier_set":
            for o in objs(m["names"]):
                for k, v in m["set"].items():
                    setattr(o.modifiers[m["modifier"]], k, v)
        elif op == "smooth_column_normals":   # modifiers applied; one end column's split normals vertex-averaged, no sharp
            o = ob[m["name"]]; dg0 = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg0), preserve_all_data_layers=True, depsgraph=dg0)
            o.modifiers.clear(); o.data = me
            co = np.array([v.co[:] for v in me.vertices]); W = co @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
            col = W[:, 0] < W[:, 0].min() + m.get("band", 0.05)
            vn = np.zeros((len(me.vertices), 3))
            for f in me.polygons:
                for vi in f.vertices:
                    vn[vi] += np.array(f.normal) * f.area
            vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-30)[:, None]
            cn = [None] * len(me.loops)
            base_cn = [tuple(c.vector) for c in me.corner_normals]
            for li, lp in enumerate(me.loops):
                cn[li] = tuple(vn[lp.vertex_index]) if col[lp.vertex_index] else base_cn[li]
            sh = me.attributes.get("sharp_edge")
            if sh is not None:
                for ed in me.edges:
                    if col[ed.vertices[0]] or col[ed.vertices[1]]:
                        sh.data[ed.index].value = False
            me.normals_split_custom_set(cn)
        elif op == "clear_end_marks":   # modifiers before Weighted Normal baked; sharp marks between two face directions cleared
            o = ob[m["name"]]; dg0 = bpy.context.evaluated_depsgraph_get()
            wn = [md for md in o.modifiers if md.type == "WEIGHTED_NORMAL"]
            for md in wn:
                md.show_viewport = md.show_render = False
            dg0 = bpy.context.evaluated_depsgraph_get(); dg0.update()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg0), preserve_all_data_layers=True, depsgraph=dg0)
            # the row's corner scope is set from the Tool radius bevel; keep it after the bake
            trw = [float(md.width) for md in o.modifiers if md.type == "BEVEL" and md.name == "Tool radius" and md.show_render]
            if trw:
                o["baked_tool_radius"] = trw[0]
            for md in [md for md in o.modifiers if md.type != "WEIGHTED_NORMAL"]:
                o.modifiers.remove(md)
            for md in o.modifiers:
                md.show_viewport = md.show_render = True
            o.data = me
            # edit the sharp_edge attribute in place: a bmesh round trip re-encodes the custom normals (measured 25 deg)
            M = o.matrix_world; R3 = M.to_3x3(); sg = m.get("side", 0); nclr = 0
            W = [M @ v.co for v in me.vertices]; ym = max(abs(q.y) for q in W)
            ef = [[] for _ in me.edges]
            for f in me.polygons:
                for li in f.loop_indices:
                    ef[me.loops[li].edge_index].append(f.index)
            sh = me.attributes.get("sharp_edge"); want = sorted(tuple(d) for d in m.get("pair", []))
            if want:
                assert sh is not None, "no sharp_edge attribute"
                for ed in me.edges:
                    if not sh.data[ed.index].value or len(ef[ed.index]) != 2:
                        continue
                    ns = sorted(tuple(int(round(x)) for x in (R3 @ me.polygons[f].normal).normalized()) for f in ef[ed.index])
                    P = [W[i] for i in ed.vertices]
                    if ns == want and min(abs(q.y) for q in P) > ym - 0.6 and (sg == 0 or all(q.y * sg > 0 for q in P)):
                        sh.data[ed.index].value = False; nclr += 1
                assert nclr, f"no mark between {want}"
            print("clear_end_marks cleared", nclr)
        elif op == "mark_sharp_low_dihedral":   # one manifold outer edge of the end column, dihedral in [lo, hi], marked sharp
            o = ob[m["name"]]; o.data = o.data.copy(); bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
            sg = 1.0 if m["name"].startswith("R") else -1.0
            xs = [(M @ v.co).x for v in bm.verts]; x0 = min(xs)
            cand = []
            for ed in bm.edges:
                if not ed.is_manifold or ed.smooth is False:
                    continue
                a = math.degrees(ed.calc_face_angle(0))
                P = [M @ v.co for v in ed.verts]
                if not (m["lo"] <= a <= m["hi"]) or min(p.x for p in P) > x0 + 0.05 or not all(19 < p.z < 32 for p in P):
                    continue
                if all((M.to_3x3() @ f.normal).normalized().y * sg > 0.5 for f in ed.link_faces):
                    cand.append((a, ed.index))
            assert cand, f"no edge with dihedral in range: {m}"
            bm.edges.ensure_lookup_table(); a, i = sorted(cand)[len(cand) // 2]; bm.edges[i].smooth = False
            bm.to_mesh(o.data); bm.free()
        elif op == "props":
            for k, v in m["set"].items():
                sc[k] = v
        else:
            raise SystemExit(f"unknown mutation {op}")
    bpy.context.view_layer.update()
    if job.get("save"):
        bpy.ops.wm.save_as_mainfile(filepath=job["save"], copy=True)
    dg = bpy.context.evaluated_depsgraph_get()

    def world_mesh(o):
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32); me.loop_triangles.foreach_get("vertices", tri)
        vi = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", vi)
        mesh_h = hx(np.round(co, 5).tobytes() + vi.tobytes())
        M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
        e.to_mesh_clear()
        return W, tri.reshape(-1, 3), mesh_h

    # hashes, bounds, roster arrays
    H, B, MESH = {}, {}, {}
    body = [o for o in ob if o.type == "MESH" and not o.hide_render and not re.search(EXCLUDE, o.name)
            and not any(re.search(EXCLUDE, c.name) for c in o.users_collection)]
    for o in ob:
        h = {"transform": hx(repr([round(x, 6) for r in o.matrix_world for x in r]).encode()),
             "materials": hx(repr([(sl.material.name, [round(c, 5) for c in sl.material.diffuse_color]) if sl.material
                                   else None for sl in o.material_slots]).encode()),
             "visibility": hx(repr((bool(o.hide_render), bool(o.hide_viewport),
                                    sorted(c.name for c in o.users_collection))).encode()),
             "modifiers": len(getattr(o, "modifiers", []))}
        if o.type == "MESH":
            W, tri, h["mesh"] = world_mesh(o); MESH[o.name] = (W, tri)
            h["material"] = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else None
            h["tris"] = int(len(tri))
            if len(W):
                B[o.name] = [W.min(0).tolist(), W.max(0).tolist()]
        H[o.name] = h
    xs = [B[o.name] for o in body if o.name in B]
    glob = {"x_min": min(b[0][0] for b in xs), "x_max": max(b[1][0] for b in xs),
            "props": {k: sc[k] for k in ("antares_scale", "antares_shift_x") if k in sc}}
    roster = [n for n in job["roster"] if n in MESH]
    np.savez_compressed(out / "roster.npz", **{f"V {n}": MESH[n][0] for n in roster}, **{f"F {n}": MESH[n][1] for n in roster})
    regress = {}
    if job.get("base_roster"):   # 1g: outside the item boxes, roster objects against B0
        BR = np.load(job["base_roster"]); boxes = [(np.array(b[0]), np.array(b[1])) for b in job["boxes"]]

        def outside(P):
            m = np.ones(len(P), bool)
            for lo, hi in boxes:
                m &= ~np.all((P >= lo) & (P <= hi), 1)
            return m
        for n in job["roster"]:
            if f"V {n}" not in BR.files:
                continue
            if n not in MESH:
                regress[n] = {"missing": True}; continue
            Vb, Fb = BR[f"V {n}"], BR[f"F {n}"]; Vc, Fc = MESH[n]
            e = {}
            if Vb.shape == Vc.shape and Fb.shape == Fc.shape and np.array_equal(Fb, Fc):
                mo = outside(Vb) & outside(Vc)
                e["mode"] = "correspondence"; e["n"] = int(mo.sum())
                e["max"] = float(np.abs(Vc[mo] - Vb[mo]).max()) if mo.any() else 0.0
            else:
                e["mode"] = "two-way surface distance"
                tb = BVHTree.FromPolygons(Vb.tolist(), Fb.tolist(), all_triangles=True)
                tc = BVHTree.FromPolygons(Vc.tolist(), Fc.tolist(), all_triangles=True)

                def samples(V, F):
                    return np.vstack([V, V[F].mean(1)])
                d = []
                for S, t in ((samples(Vc, Fc), tb), (samples(Vb, Fb), tc)):
                    S = S[outside(S)]
                    dd = [t.find_nearest(Vector(q), 1.0) for q in S.tolist()]
                    d.append(np.array([x[3] if x[0] is not None else np.inf for x in dd]))
                e["n_cand"], e["n_base"] = int(len(d[0])), int(len(d[1]))
                e["max_cand_to_base"] = float(d[0].max()) if len(d[0]) else 0.0
                e["max_base_to_cand"] = float(d[1].max()) if len(d[1]) else 0.0
                e["max"] = max(e["max_cand_to_base"], e["max_base_to_cand"])
            regress[n] = e

    # combined BVH of the rendered body
    names = [o.name for o in body]
    Vs, Fs, owner, off = [], [], [], 0
    for i, n in enumerate(names):
        W, tri = MESH[n]
        if not len(tri):
            continue
        Vs.append(W); Fs.append(tri + off); owner.append(np.full(len(tri), i)); off += len(W)
    V = np.vstack(Vs); F = np.vstack(Fs); OWN = np.concatenate(owner)
    bvh = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
    own_bvh = {}

    def obvh(n):
        if n not in own_bvh:
            W, tri = MESH[n]; own_bvh[n] = BVHTree.FromPolygons(W.tolist(), tri.tolist(), all_triangles=True)
        return own_bvh[n]

    def cast(tree, O, d, own=True, far=200.0):
        """Rays from origins O (n,3) along d: hit point, facing normal, object index (-1 miss)."""
        d = Vector(d); n = len(O)
        P = np.full((n, 3), np.nan); N = np.full((n, 3), np.nan); I = np.full(n, -1, dtype=np.int32)
        for k, o in enumerate(O.tolist()):
            loc, nor, idx, _ = tree.ray_cast(Vector(o), d, far)
            if loc is None:
                continue
            if nor.dot(d) > 0:
                nor = -nor
            P[k] = loc; N[k] = nor
            I[k] = OWN[idx] if own else 0
        return P, N, I

    R = {}
    if job.get("probes", True):
        # lid crease sections: rays along -(1,0,1)/sqrt2 on the lid alone; s across the turn
        lid = obvh("Boot lid tail panel")
        dd = np.array([-1.0, 0.0, -1.0]) / math.sqrt(2); ee = np.array([1.0, 0.0, -1.0]) / math.sqrt(2)
        for y in sorted(set(CREASE_Y + TURN_Y)):
            pitch = 0.002 if y in TURN_Y else 0.01
            s = np.arange(-9.0, 9.0 + 1e-9, pitch)
            O = np.array([71.0, y, 31.0]) + s[:, None] * ee - 30 * dd
            O[:, 1] = y
            P, N, _ = cast(lid, O, dd, own=False)
            R[f"crease {y}"] = np.column_stack([s, P, N])
        # quarter sections, both sides: rays along -+y on the full body
        z = np.arange(*Q_Z)
        for side, sg in (("R", 1), ("L", -1)):
            for x in Q_X:
                O = np.column_stack([np.full(len(z), x), np.full(len(z), sg * 45.0), z])
                P, N, I = cast(bvh, O, (0, -sg, 0))
                R[f"q {side} {x}"] = np.column_stack([z, P, N, I])
            X, Z = np.meshgrid(QG_X, QG_Z)
            O = np.column_stack([X.ravel(), np.full(X.size, sg * 45.0), Z.ravel()])
            P, N, I = cast(bvh, O, (0, -sg, 0))
            R[f"qg {side}"] = np.column_stack([O[:, 0], O[:, 2], P, N, I])
            # stock behind the shoulder: from each hit, along -n, to the next surface of the same object
            for x in Q_X:
                q = R[f"q {side} {x}"]
                ok = q[:, 7] >= 0
                st = np.full(len(q), np.nan)
                for k in np.flatnonzero(ok)[::4]:
                    n = names[int(q[k, 7])]
                    p = Vector(q[k, 1:4]); nn = Vector(q[k, 4:7])
                    loc, _, _, dist = obvh(n).ray_cast(p - nn * 1e-4, -nn, 10.0)
                    st[k] = dist if loc is not None else np.inf
                R[f"qstock {side} {x}"] = st
        # the geometric seam: each sheet on its own
        zs = np.arange(20.0, 31.5 + 1e-9, 0.05)
        for side, sg in (("R", 1), ("L", -1)):
            for n in (f"{side} rear quarter", f"{side} rolled rear quarter"):
                if n not in MESH:
                    continue
                for x in SEAM_X:
                    O = np.column_stack([np.full(len(zs), x), np.full(len(zs), sg * 45.0), zs])
                    P, N, _ = cast(obvh(n), O, (0, -sg, 0), own=False)
                    R[f"seam {n} {x}"] = np.column_stack([zs, P, N])
        # G-L slit grid: orthographic rays along -x, both sides
        yy = np.arange(SLIT["y"][0], SLIT["y"][1] + 1e-9, SLIT["step"])
        zz = np.arange(SLIT["z"][0], SLIT["z"][1] + 1e-9, SLIT["step"])
        Y, Z = np.meshgrid(yy, zz)
        for side, sg in (("R", 1), ("L", -1)):
            O = np.column_stack([np.full(Y.size, 90.0), sg * Y.ravel(), Z.ravel()])
            P, N, I = cast(bvh, O, (-1, 0, 0))
            R[f"slit {side}"] = np.column_stack([P[:, 0], I]).reshape(len(zz), len(yy), 2)
        # lamp lines (D-2): rays along -x at fixed |y|
        zl = np.arange(17.0, 29.0 + 1e-9, 0.005)
        for side, sg in (("R", 1), ("L", -1)):
            for y in LAMP_Y:
                O = np.column_stack([np.full(len(zl), 90.0), np.full(len(zl), sg * y), zl])
                P, N, I = cast(bvh, O, (-1, 0, 0))
                R[f"lampz {side} {y}"] = np.column_stack([zl, P[:, 0], I])
        # flap patch plus 3 mm below, right side
        fx, fz, fr = FLAP
        gx = np.arange(fx - fr - 0.5, fx + fr + 0.5 + 1e-9, 0.05); gz = np.arange(fz - fr - 3.0, fz + fr + 0.5 + 1e-9, 0.05)
        GX, GZ = np.meshgrid(gx, gz)
        O = np.column_stack([GX.ravel(), np.full(GX.size, 45.0), GZ.ravel()])
        P, N, I = cast(bvh, O, (0, -1, 0))
        R["flap"] = np.column_stack([O[:, 0], O[:, 2], P, N, I]).reshape(len(gz), len(gx), 9)
        # tailpipe: centre hit along -x
        if "Tailpipe" in MESH:
            W, _ = MESH["Tailpipe"]; tip = W[:, 0].max(); cy = (W[:, 1].min() + W[:, 1].max()) / 2
            cz = (W[:, 2].min() + W[:, 2].max()) / 2
            P, N, I = cast(bvh, np.array([[90.0, cy, cz]]), (-1, 0, 0))
            R["pipe"] = np.array([tip, cy, cz, P[0, 0], I[0]])
        # optic seats: for each fixed outer optic, vertices within 0.002 of every other nearby object
        seats = {}
        for side in "RL":
            for t in OUTER:
                n = f"{side} {t}"
                if n not in MESH:
                    continue
                W, tri = MESH[n]; lo, hi = W.min(0) - 0.01, W.max(0) + 0.01
                for m in names:
                    if m == n or m not in B:
                        continue
                    b = B[m]
                    if any(b[1][i] < lo[i] or b[0][i] > hi[i] for i in range(3)):
                        continue
                    t_ = obvh(m)
                    near = np.array([(t_.find_nearest(Vector(p), 0.002)[0] is not None) for p in W.tolist()])
                    full = int(near[tri].all(1).sum())
                    if near.any():
                        seats.setdefault(n, {})[m] = {"verts": int(near.sum()), "tris": full}
        R_seats = seats
    else:
        R_seats = {}
    PK = {}
    if job.get("packet"):
        PK = packet_probes(bpy, ob, sc, dg, MESH, names, obvh, cast, bvh, R, job, out)
    np.savez_compressed(out / "probes.npz", **R)

    # renders: ID (object colour, flat, no AA, EXR) at every camera; studio shade at SHADE_CAMS
    cam_obj = bpy.data.objects.new("rear camera", bpy.data.cameras.new("rear camera"))
    sc.collection.objects.link(cam_obj); sc.camera = cam_obj
    for o in ob:
        if o.type == "MESH" and o not in body:
            o.hide_render = True
    for i, o in enumerate(body, 1):
        o.color = (((i % 30) + 1) / 32, (((i // 30) % 30) + 1) / 32, ((i // 900) + 1) / 32, 1.0)
    r = sc.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_percentage = 100
    shd = sc.display.shading
    shd.show_cavity = False; shd.show_shadows = False; shd.show_object_outline = False
    sc.view_settings.view_transform = "Standard"
    for name, cam in job["cams"].items():
        C._w_set_camera(bpy, cam_obj, cam)
        sc.display.render_aa = "OFF"; shd.light = "FLAT"; shd.color_type = "OBJECT"; shd.show_specular_highlight = False
        r.film_transparent = True
        r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_mode = "RGBA"; r.image_settings.color_depth = "32"
        p = out / f"id_{name}.exr"; r.filepath = str(p); bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(str(p)); img.colorspace_settings.name = "Non-Color"
        w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)[::-1]; bpy.data.images.remove(img)
        q = np.round(px[..., :3] * 32) - 1
        bad = float(np.abs(px[..., :3] * 32 - np.round(px[..., :3] * 32)).max())
        ids = (q[..., 0] + 30 * q[..., 1] + 900 * q[..., 2]).astype(np.int32)
        ids[px[..., 3] < 0.5] = 0
        np.savez_compressed(out / f"id_{name}.npz", ids=ids.astype(np.uint16), decode_err=bad)
        p.unlink()
        if name in job.get("shade", []):
            sc.display.render_aa = "8"; shd.light = "STUDIO"; shd.color_type = "SINGLE"; shd.single_color = (0.6, 0.6, 0.6)
            shd.show_specular_highlight = True; r.film_transparent = False
            if sc.world is None:
                sc.world = bpy.data.worlds.new("rear grey")
            sc.world.color = (0.05, 0.05, 0.05)
            r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "BW"; r.image_settings.color_depth = "16"
            r.filepath = str(out / f"shade_{name}.png"); bpy.ops.render.render(write_still=True)
    (out / "result.json").write_text(json.dumps({"hashes": H, "bounds": B, "global": glob, "body": names,
                                                 "seats": R_seats, "roster": roster, "regress": regress,
                                                 "packet": PK}))


# ------------------------------------------------------------------------------------------------ packet probes


NORMAL_SCOPE = {   # 1h.normals scope (dispute4 s2): object -> which column/row of the outer exterior faces
    "R rear quarter": "x-ends", "L rear quarter": "x-ends", "R rolled rear quarter": "x-ends",
    "L rolled rear quarter": "x-ends", "Boot lid tail panel": "y-ends", "R tail corner under lid": "all",
    "L tail corner under lid": "all"}
SEAT_HOSTS = ["tail corner under lid", "rolled rear quarter"]
KERF_S = [round(-1.0 + 0.1 * i, 2) for i in range(21)]   # running rows across the crease bevel (s along (1,0,-1)/sqrt2)
KERF_Y = (21.0, 24.5, 0.002)
SHADE_LINE_CAMS = ["photo-rear-left", "photo-rear-right", "owner-rear-quarter-R"]


def packet_probes(bpy, ob, sc, dg, MESH, names, obvh, cast, bvh, R, job, out):
    from mathutils import Vector
    PK = {}
    # seats (dispute3 s1): every outer tier against the other tiers, the tail corner and the rolled quarter, per side;
    # verts within 0.002 (seat) and within 0.002-0.02 (lifted band), seat tris = all three corners seated
    seats = {}
    for side in "RL":
        hosts = [f"{side} {t}" for t in OUTER] + [f"{side} {h}" for h in SEAT_HOSTS]
        for t in OUTER:
            n = f"{side} {t}"
            if n not in MESH:
                continue
            W, tri = MESH[n]
            for m in hosts:
                if m == n or m not in MESH:
                    continue
                tr = obvh(m)
                d = np.array([(lambda h: h[3] if h[0] is not None else np.inf)(tr.find_nearest(Vector(p), 0.05))
                              for p in W.tolist()])
                seat = d <= 0.002
                # (c) a lifted seat vertex: 0.002 < d <= 0.02 with every triangle neighbour seated (inside the patch)
                nb = np.zeros(len(W), int); ns = np.zeros(len(W), int)
                for c in range(3):
                    for c2 in range(3):
                        if c2 != c:
                            np.add.at(nb, tri[:, c], 1); np.add.at(ns, tri[:, c], seat[tri[:, c2]].astype(int))
                lifted = (d > 0.002) & (d <= 0.02) & (nb >= 6) & (ns == nb)
                if seat.any() or lifted.any():
                    seats_l = {"lifted": int(lifted.sum()), "lifted_max": float(d[lifted].max()) if lifted.any() else None}
                else:
                    seats_l = {}
                if seat.any() or ((d > 0.002) & (d <= 0.02)).any():
                    seats[f"{n} | {m}"] = {"verts": int(seat.sum()), "tris": int(seat[tri].all(1).sum()),
                                           "band_0.002_0.02": int(((d > 0.002) & (d <= 0.02)).sum()),
                                           "band_max": float(d[(d > 0.002) & (d <= 0.02)].max()) if ((d > 0.002) & (d <= 0.02)).any() else None,
                                           "seat_tri_vert_max": float(d[np.unique(tri[seat[tri].all(1)])].max()) if seat[tri].all(1).any() else None,
                                           **seats_l}
    PK["seats"] = seats
    rad = {}
    for side in "RL":
        for t in OUTER:
            o = ob.get(f"{side} {t}")
            if o is None:
                continue
            sc_ = max(o.matrix_world.to_scale())
            from mathutils.kdtree import KDTree
            E = MESH[o.name][0]; kd = KDTree(len(E))
            for i, v in enumerate(E.tolist()):
                kd.insert(v, i)
            kd.balance()
            M = np.array(o.matrix_world); raw = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", raw)
            raw = raw.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            dr = np.array([kd.find(v)[2] for v in raw.tolist()])
            rad[o.name] = {"modifiers": [{"name": md.name, "width": float(md.width), "width_x_scale": float(md.width * sc_),
                                          "limit": md.limit_method, "segments": int(md.segments)}
                                         for md in o.modifiers if md.type == "BEVEL"],
                           "realised_max": float(dr.max()), "realised_p90": float(np.percentile(dr, 90))}
    PK["tier_radius"] = rad
    # 1h.shade-line seams: roster pairs in contact (verts of a within 0.002 of b) and the face-normal angle there
    con = {}
    ros = [n for n in dict.fromkeys(job["roster"] + ["R rear quarter", "L rear quarter"]) if n in MESH and n in names]
    for a in ros:
        Wa, Ta = MESH[a]
        if not len(Ta):
            continue
        fa = np.cross(Wa[Ta[:, 1]] - Wa[Ta[:, 0]], Wa[Ta[:, 2]] - Wa[Ta[:, 0]])
        vn = np.zeros_like(Wa)
        for c in range(3):
            np.add.at(vn, Ta[:, c], fa)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-30)[:, None]
        lo, hi = Wa.min(0) - 0.01, Wa.max(0) + 0.01
        for b in names:
            if b == a or f"{b} | {a}" in con:
                continue
            Wb, Tb = MESH[b]
            if not len(Tb) or np.any(Wb.max(0) < lo) or np.any(Wb.min(0) > hi):
                continue
            tb = obvh(b); k, ang = 0, []
            for p_, n_ in zip(Wa.tolist(), vn.tolist()):
                h = tb.find_nearest(Vector(p_), 0.002)
                if h[0] is not None:
                    k += 1; ang.append(math.degrees(math.acos(min(1.0, abs(Vector(n_).dot(h[1]))))))
            if k:
                con[f"{a} | {b}"] = {"verts": k, "angle_median": float(np.median(ang))}
    PK["contacts"] = con
    nrm = {}
    # 1h.normals (dispute4 s2): every corner of the scope objects (evaluated, world): vertex, face normal, face area,
    # split-normal deviation from the face normal, corner-at-sharp-edge; and every sharp edge: midpoint, dihedral
    for n in NORMAL_SCOPE:
        o = ob.get(n)
        if o is None:
            continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        M = np.array(o.matrix_world); R3 = M[:3, :3]
        nv, nl, np_, ne = len(me.vertices), len(me.loops), len(me.polygons), len(me.edges)
        co = np.empty(nv * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ R3.T + M[:3, 3]
        lv = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lv)
        le = np.empty(nl, np.int32); me.loops.foreach_get("edge_index", le)
        ls = np.empty(np_, np.int32); me.polygons.foreach_get("loop_start", ls)
        lt = np.empty(np_, np.int32); me.polygons.foreach_get("loop_total", lt)
        ar = np.empty(np_); me.polygons.foreach_get("area", ar)
        fn = np.empty(np_ * 3); me.polygons.foreach_get("normal", fn); fn = fn.reshape(-1, 3)
        cn = np.empty(nl * 3); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3)
        ev = np.empty(ne * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
        Ri = np.linalg.inv(R3).T
        fn = fn @ Ri.T; fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-30)[:, None]
        cn = cn @ Ri.T; cn /= np.maximum(np.linalg.norm(cn, axis=1), 1e-30)[:, None]
        sh = np.zeros(ne, bool)
        at = me.attributes.get("sharp_edge")
        if at is not None and at.domain == "EDGE":
            at.data.foreach_get("value", sh)
        lf = np.repeat(np.arange(np_), lt)
        prev = np.empty(nl, np.int32)
        for f in range(np_):
            s0, t0 = ls[f], lt[f]
            prev[s0:s0 + t0] = np.r_[s0 + t0 - 1, np.arange(s0, s0 + t0 - 1)]
        dev = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", cn, fn[lf]), -1, 1)))
        at_sharp = sh[le] | sh[le[prev]]
        elen = np.linalg.norm(co[ev[:, 0]] - co[ev[:, 1]], axis=1)
        fmax = np.zeros(np_); np.maximum.at(fmax, lf, elen[le])
        short = ar / np.maximum(fmax, 1e-12)
        R[f"nrm {n}"] = np.column_stack([co[lv], fn[lf], ar[lf], dev, at_sharp, short[lf]])
        tw = [float(md.width) for md in o.modifiers if md.type == "BEVEL" and md.name == "Tool radius" and md.show_render]
        if not tw and "baked_tool_radius" in o:
            tw = [float(o["baked_tool_radius"])]
        ef = [[] for _ in range(ne)]
        for li, ei in enumerate(le.tolist()):
            ef[ei].append(int(lf[li]))
        es = np.flatnonzero(sh)
        dih = np.array([math.degrees(math.acos(float(np.clip(fn[ef[i][0]] @ fn[ef[i][1]], -1, 1)))) if len(ef[i]) == 2
                        else np.nan for i in es])
        mid = (co[ev[es, 0]] + co[ev[es, 1]]) / 2 if len(es) else np.zeros((0, 3))
        # a sharp edge's two faces: normals (for the outer-exterior filter)
        f2 = np.array([np.r_[fn[ef[i][0]], fn[ef[i][1]]] if len(ef[i]) == 2 else np.full(6, np.nan) for i in es]).reshape(-1, 6)
        R[f"sharp {n}"] = np.column_stack([mid, dih, f2, co[ev[es, 0]], co[ev[es, 1]]]) if len(es) else np.zeros((0, 16))
        e.to_mesh_clear()
        nrm[n] = {"corners": int(nl), "sharp_edges": int(len(es)), "tool_radius": tw[0] * max(o.matrix_world.to_scale()) if tw else 0.0}
    PK["normals"] = nrm
    # lower optics, evaluated world vertices (E7b)
    for n in ("R lower optic", "L lower optic"):
        if n in MESH:
            R[f"E7b {n}"] = MESH[n][0]
    # Item 3: stock behind the crease along the inward section normal, on the lid alone, at every crease-section hit
    if "Boot lid tail panel" in MESH:
        lid = obvh("Boot lid tail panel")
        for y in TURN_Y:
            a = R[f"crease {y}"]; st = np.full(len(a), np.nan)
            th = np.degrees(np.arctan2(a[:, 4], a[:, 6]))
            for k in np.flatnonzero(np.isfinite(a[:, 1]) & (th > 10) & (th < 80)):
                p = Vector(a[k, 1:4]); nn = Vector(a[k, 4:7])
                loc, _, _, dist = lid.ray_cast(p - nn * 1e-4, -nn, 10.0)
                st[k] = dist if loc is not None else np.inf
            R[f"stock {y}"] = st
        # lid section stations: the lid mesh cut by the plane y = const (polygon edges only), finished mm
        o = ob["Boot lid tail panel"]; e = o.evaluated_get(dg); me = e.to_mesh()
        M = np.array(o.matrix_world)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
        ek = {tuple(sorted(k)): i for i, k in enumerate(ev.tolist())}
        pe = [[ek[tuple(sorted(k))] for k in p.edge_keys] for p in me.polygons]
        e.to_mesh_clear()
        for y in TURN_Y:
            # the plane y0 + 1.3e-5 (no vertex lies on it): one station per crossed edge, linked through shared faces
            y0 = y + 1.3e-5
            A, B_ = co[ev[:, 0]], co[ev[:, 1]]
            m = (A[:, 1] - y0) * (B_[:, 1] - y0) < 0
            t = (y0 - A[m, 1]) / (B_[m, 1] - A[m, 1])
            R[f"stations {y}"] = A[m] + t[:, None] * (B_[m] - A[m])
            pos = -np.ones(len(ev), np.int64); pos[np.flatnonzero(m)] = np.arange(m.sum())
            lk = []
            for es in pe:
                c = [pos[i] for i in es if pos[i] >= 0]
                if len(c) == 2:
                    lk.append(c)
            R[f"stlinks {y}"] = np.array(lk, np.int64).reshape(-1, 2)
        # closed-study shut kerf: rays along the crease direction at running rows across the bevel, both lid ends
        dd = np.array([-1.0, 0.0, -1.0]) / math.sqrt(2); ee = np.array([1.0, 0.0, -1.0]) / math.sqrt(2)
        yy = np.arange(*KERF_Y)
        for side, sg in (("R", 1), ("L", -1)):
            rows = []
            for s in KERF_S:
                O = np.array([71.0, 0.0, 31.0]) + s * ee - 30 * dd
                O = np.repeat(O[None], len(yy), 0); O[:, 1] = sg * yy
                P, N, I = cast(bvh, O, dd)
                rows.append(np.column_stack([P, I]))
            R[f"kerf {side}"] = np.array(rows)
    # shade renders for 1h.shade-line (dispute4 s2: 50 % Workbench studio MATERIAL, as the s3 pairs)
    cam_obj = bpy.data.objects.new("pk camera", bpy.data.cameras.new("pk camera")); sc.collection.objects.link(cam_obj)
    sc.camera = cam_obj
    hid = []
    for o in ob:
        if o.type == "MESH" and re.search(EXCLUDE, o.name) and not o.hide_render:
            o.hide_render = True; hid.append(o)
    r = sc.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_percentage = 50
    s_ = sc.display.shading; s_.light = "STUDIO"; s_.color_type = "MATERIAL"; s_.show_specular_highlight = True
    s_.show_cavity = False
    sc.display.render_aa = "8"; sc.view_settings.view_transform = "Standard"
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "8"
    for name in SHADE_LINE_CAMS:
        C._w_set_camera(bpy, cam_obj, job["cams"][name])
        r.filepath = str(out / f"mat_{name}.png"); bpy.ops.render.render(write_still=True)
    for o in hid:
        o.hide_render = False
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    return PK


def blender(blend, job, wdir):
    wdir.mkdir(parents=True, exist_ok=True)
    job = dict(job, out=str(wdir))
    (wdir / "job.json").write_text(json.dumps(job))
    p = subprocess.run([C.BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--",
                        "_worker", str(wdir / "job.json")], capture_output=True, text=True)
    (wdir / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0 or not (wdir / "result.json").exists():
        raise RuntimeError(f"rear.py: Blender worker failed (exit {p.returncode}); log {wdir / 'blender.log'}")
    r = json.loads((wdir / "result.json").read_text())
    r["blend_sha256"] = sha(blend) if not job.get("mut") else f"{sha(blend)} + mutation"
    (wdir / "result.json").write_text(json.dumps(r))
    return wdir



# ------------------------------------------------------------------------------------------------ analysis

BRANCH = r"^(R|L) (rear quarter|rolled rear quarter|tail corner under lid)$"   # the frozen flank-to-deck branch
BACKER = r"^Lid side shut web"
LID = r"^Boot lid tail panel$"
STRIP = r"(?i)rubbing strip"
WRITERS = ["R rolled rear quarter", "L rolled rear quarter", "Boot lid tail panel", "R tail corner under lid",
           "L tail corner under lid", "Tailpipe"]
COND_WRITERS = [f"{s} {t}" for s in "RL" for t in OUTER] + ["R rear quarter"]   # writers only if their mesh changes
ROSTER = WRITERS[:5] + COND_WRITERS + ["Tailpipe"]
EQUAL_HASH = ["Rear plate blank", "Rear plate bezel", "Rear plate bezel.001", "Rear plate bezel.002",
              "Rear plate bezel.003", "Boot lock", "R lower optic", "L lower optic", "R upper optic", "L upper optic",
              "Rear bumper cover", "Rear bumper rubbing strip", "Rear bumper rubber moulding", "Tailpipe core"]
ITEM_BOXES = {   # finished mm world boxes [lo, hi], frozen before the build (1g); owner = the objects the item may move
    "item2 quarter R": ([57.08, 18.0, 19.0], [71.8, 28.6, 33.2], ["R rolled rear quarter", "R tail corner under lid"]),
    "item2 quarter L": ([57.08, -28.6, 19.0], [71.8, -18.0, 33.2], ["L rolled rear quarter", "L tail corner under lid"]),
    "item3 crease": ([66.0, -22.7, 27.0], [72.0, 22.7, 33.2], ["Boot lid tail panel", "R tail corner under lid",
                                                              "L tail corner under lid"]),
    "item4 wrap R": ([66.5, 18.3, 19.2], [71.9, 28.1, 27.0], [f"R {t}" for t in OUTER]),
    "item4 wrap L": ([66.5, -28.1, 19.2], [71.9, -18.3, 27.0], [f"L {t}" for t in OUTER]),
    "item5 flap": ([49.9, 27.4, 18.7], [55.9, 28.6, 24.8], ["R rear quarter"]),
    "item5 pipe tip": ([73.4, -20.5, 8.1], [74.5, -17.6, 11.0], ["Tailpipe"]),
}
OWNER_CAMS = ["owner-rear", "owner-rear-quarter-R", "owner-end-side"]


def ok_status(b):
    return "PASS" if b else "FAIL"


class Run:
    """One worker output folder."""

    def __init__(self, d):
        self.d = Path(d)
        self.r = json.loads((self.d / "result.json").read_text())
        z = np.load(self.d / "probes.npz"); self.p = {k: z[k] for k in z.files}
        self.body = self.r["body"]
        self.mat = {n: h.get("material") for n, h in self.r["hashes"].items()}
        self._ids = {}

    def ids(self, cam):
        if cam not in self._ids:
            z = np.load(self.d / f"id_{cam}.npz")
            if float(z["decode_err"]) > 0.02:
                raise SystemExit(f"rear.py: ID decode error {float(z['decode_err'])} at {cam}")
            self._ids[cam] = z["ids"].astype(np.int32)
        return self._ids[cam]

    def idx(self, rx):
        return np.array([i + 1 for i, n in enumerate(self.body) if re.search(rx, n)], dtype=np.int32)

    def mask(self, cam, rx):
        return np.isin(self.ids(cam), self.idx(rx))

    def cat_mask(self, cam, cat):
        idx = [i + 1 for i, n in enumerate(self.body) if C.palette_category(self.mat.get(n)) == cat]
        return np.isin(self.ids(cam), idx)

    def names_img(self, cam):
        return np.array([""] + self.body, dtype=object)[self.ids(cam)]

    def shade(self, cam):
        from PIL import Image
        return np.asarray(Image.open(self.d / f"shade_{cam}.png")).astype(float)

    def is_branch(self, I):
        return np.array([i >= 0 and bool(re.search(BRANCH, self.body[int(i)])) for i in I])


# ---- geometry helpers


def resample(pts, step=1.0):
    P = np.asarray(pts, float)
    if len(P) < 2:
        return P
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.arange(0, L[-1] + 1e-9, step)
    return np.column_stack([np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1])])


def poly_dist(Q, poly, interior=False):
    """Distance from points Q to polyline poly; with interior=True, points whose nearest point is a polyline end get NaN."""
    Q = np.asarray(Q, float); A = np.asarray(poly, float)[:-1]; B = np.asarray(poly, float)[1:]
    AB = B - A; L2 = np.maximum((AB ** 2).sum(1), 1e-12)
    t = np.clip(((Q[:, None, :] - A[None]) * AB[None]).sum(2) / L2[None], 0, 1)
    X = A[None] + t[..., None] * AB[None]
    d = np.linalg.norm(Q[:, None, :] - X, axis=2); k = d.argmin(1); dm = d[np.arange(len(Q)), k]
    if interior:
        tk = t[np.arange(len(Q)), k]
        end = ((k == 0) & (tk <= 0)) | ((k == len(A) - 1) & (tk >= 1))
        dm = np.where(end, np.nan, dm)
    return dm


def stats(d):
    d = np.asarray([x for x in np.ravel(d) if np.isfinite(x)])
    if not len(d):
        return {"n": 0, "p95": None, "max": None}
    return {"n": int(len(d)), "p95": float(np.percentile(d, 95)), "max": float(d.max())}


def caps(cam, depth):
    R = C.camera_residual_px(cam); mm = C.mm_per_px(cam, depth)
    return {"residual_px": R, "mm_per_px": mm, "p95": max(0.30 / mm, R), "max": max(0.50 / mm, 2 * R),
            "px_0.30": 0.30 / mm}


def poly_hits_v(poly, u):
    """v where the polyline (open or closed) crosses the vertical line at u."""
    P = np.asarray(poly, float); out = []
    for a, b in zip(P, np.roll(P, -1, 0)[:len(P)]):
        if (a[0] - u) * (b[0] - u) <= 0 and a[0] != b[0]:
            out.append(a[1] + (u - a[0]) / (b[0] - a[0]) * (b[1] - a[1]))
    return out


def poly_hits_u(poly, v):
    P = np.asarray(poly, float); out = []
    for a, b in zip(P, np.roll(P, -1, 0)):
        if (a[1] - v) * (b[1] - v) <= 0 and a[1] != b[1]:
            out.append(a[0] + (v - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
    return out


def col_edges(mask, u, v0=0, v1=None):
    c = mask[v0:v1, int(u)]
    k = np.flatnonzero(c)
    return (None, None) if not len(k) else (v0 + k[0], v0 + k[-1] + 1)


def row_edges(mask, v, u0=0, u1=None):
    r = mask[int(v), u0:u1]
    k = np.flatnonzero(r)
    return (None, None) if not len(k) else (u0 + k[0], u0 + k[-1] + 1)


# ---- 1a/1b crease


def crease_section(a):
    a = a[np.isfinite(a[:, 1])]
    if len(a) < 20:
        return {"ok": False, "n": int(len(a)), "why": "no section hits"}
    P, N = a[:, 1:4], a[:, 4:7]
    th = np.degrees(np.arctan2(N[:, 0], N[:, 2]))
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]

    def up(t, upto):
        k = np.flatnonzero((th[:-1] < t) & (th[1:] >= t))
        return k[k <= upto]
    i70 = np.flatnonzero(th >= 70)
    if not len(i70) or i70[0] == 0:
        return {"ok": False, "n": int(len(a)), "why": "no 70 deg witness"}
    j70 = i70[0] - 1
    k45 = up(45, j70)
    if not len(k45):
        return {"ok": False, "n": int(len(a)), "why": "no 45 deg witness"}
    j45 = k45[-1]; k20 = up(20, j45)
    if not len(k20):
        return {"ok": False, "n": int(len(a)), "why": "no 20 deg witness"}
    j20 = k20[-1]
    mid = lambda j: ((L[j] + L[j + 1]) / 2, (P[j] + P[j + 1]) / 2)
    (l20, p20), (l45, p45), (l70, p70) = mid(j20), mid(j45), mid(j70)
    r45 = int(((th[:-1] - 45) * (th[1:] - 45) < 0).sum())
    return {"ok": True, "n": int(len(a)), "turn": float(l70 - l20), "P20": p20, "P45": p45, "P70": p70,
            "roots45": r45, "L": L, "th": th, "P": P, "j20": int(j20), "j70": int(j70)}


def crease_all(run, synth=None):
    S = {}
    for y in sorted(set(CREASE_Y + TURN_Y)):
        a = run.p[f"crease {y}"]
        if synth and y in synth:
            a = synth[y]
        S[y] = crease_section(a)
    return S


def synth_profile(sec, y, shape, size=None):
    """A section through the extractor with the B0 deck and face lines and a different corner (1b controls)."""
    P, L = sec["P"], sec["L"]
    l20, l70 = L[sec["j20"]], L[sec["j70"] + 1]
    dk = (L > l20 - 3.0) & (L < l20 - 0.5); fc = (L > l70 + 0.5) & (L < l70 + 3.0)
    a, b = np.polyfit(P[dk, 0], P[dk, 2], 1)          # deck z = a x + b
    c, d = np.polyfit(P[fc, 2], P[fc, 0], 1)          # face x = c z + d
    zc = (a * d + b) / (1 - a * c); xc = c * zc + d; K = np.array([xc, zc])
    td = np.array([1.0, a]) / math.hypot(1, a)         # along the deck towards the corner
    tf = -np.array([c, 1.0]) / math.hypot(c, 1)        # down the face, away from the corner
    if shape == "razor":
        V = [K - 4 * td, K, K + 4 * tf]
    elif shape == "chamfer":
        V = [K - 4 * td, K - size * td, K + size * tf, K + 4 * tf]
    elif shape == "arc":
        al = math.acos(np.clip(td @ tf, -1, 1)); t = size * math.tan(al / 2)
        A, B = K - t * td, K + t * tf
        nA = np.array([-td[1], td[0]]); ctr = A - size * nA
        ang0, ang1 = math.atan2(*(A - ctr)[::-1]), math.atan2(*(B - ctr)[::-1])
        arc = [ctr + size * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(ang0, ang1, 400)]
        V = [K - 4 * td] + arc + [K + 4 * tf]
    elif shape == "wedge":   # included deck/face angle `size` deg: the face folds back under the deck (an overhung lip)
        r = math.radians(size); w = np.array([[math.cos(r), math.sin(r)], [-math.sin(r), math.cos(r)]]) @ -td
        w = w if w[1] < 0 else np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]]) @ -td
        V = [K - 4 * td, K, K + 4 * w]
    else:
        raise ValueError(shape)
    Q = resample(np.array(V), 0.002)
    T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    Nn = np.column_stack([-T[:, 1], T[:, 0]])
    if shape != "wedge":
        Nn[Nn[:, 1] < -0.5] *= -1
    out = np.column_stack([np.arange(len(Q)) * 0.002, Q[:, 0], np.full(len(Q), y), Q[:, 1],
                           Nn[:, 0], np.zeros(len(Q)), Nn[:, 1]])
    return out


def crease_uv(run, cam, S):
    ys = [y for y in CREASE_Y if S[y]["ok"]]
    if not ys:
        return np.zeros((0, 2)), np.zeros(0), []
    P = np.array([S[y]["P45"] for y in ys])
    uv, dep = C.project(cam, P)
    ids = run.ids(cam["view"]); lid = set(run.idx(LID).tolist()); H, W = ids.shape
    vis = []
    for (u, v) in uv:
        iu, iv = int(u), int(v)
        win = ids[max(iv - 1, 0):min(iv + 2, H), max(iu - 1, 0):min(iu + 2, W)]
        vis.append(0 <= iu < W and 0 <= iv < H and bool(set(win.ravel().tolist()) & lid))
    vis = np.array(vis)
    return uv[vis], dep[vis], [y for y, k in zip(ys, vis) if k]


def contour_row(run, camname, trace, S):
    cam = load_cam(camname)
    uv, dep, ys = crease_uv(run, cam, S)
    if len(uv) < 5:
        return {"value": None, "why": "no visible model crease witnesses"}
    cp = caps(cam, float(dep.mean()))
    T = resample(trace, 2.0)
    u0, u1 = max(T[:, 0].min(), uv[:, 0].min()), min(T[:, 0].max(), uv[:, 0].max())
    m2t = poly_dist(uv[(uv[:, 0] >= u0) & (uv[:, 0] <= u1)], T)
    t2m = poly_dist(T[(T[:, 0] >= u0) & (T[:, 0] <= u1)], uv)
    st = stats(np.r_[m2t, t2m])
    sv = np.interp(T[:, 0], uv[:, 0], uv[:, 1]) - T[:, 1] if uv[0, 0] < uv[-1, 0] else \
        np.interp(T[:, 0], uv[::-1, 0], uv[::-1, 1]) - T[:, 1]
    st.update(caps=cp, model_to_trace=stats(m2t), trace_to_model=stats(t2m), visible_witnesses=len(uv),
              signed_v_median=float(np.median(sv[(T[:, 0] >= u0) & (T[:, 0] <= u1)])))
    st["pass"] = st["n"] > 0 and st["p95"] <= cp["p95"] and st["max"] <= cp["max"]
    return st


def straight_row(run, trace, S):
    cam = load_cam("photo-rear-right")
    uv, dep, ys = crease_uv(run, cam, S)
    sel = np.array([abs(y) <= 18 for y in ys])
    if sel.sum() < 5:
        return {"value": None, "why": "too few visible witnesses over |y| <= 18"}
    M = uv[sel]; M = M[np.argsort(M[:, 0])]
    cp = caps(cam, float(dep[sel].mean()))

    def sag(Pts):
        a, b = Pts[0], Pts[-1]; t = (b - a) / np.linalg.norm(b - a); n = np.array([-t[1], t[0]])
        d = (Pts - a) @ n
        return float(d[np.argmax(np.abs(d))])
    T = resample(trace, 1.0); T = T[(T[:, 0] >= M[0, 0]) & (T[:, 0] <= M[-1, 0])]
    if len(T) < 10:
        return {"value": None, "why": "photo crease trace does not cover the model span"}
    sm, sp = sag(M), sag(T)
    v = abs(sm - sp)
    return {"value": v, "model_sag_px": sm, "photo_sag_px": sp, "cap": cp["p95"], "caps": cp, "pass": v <= cp["p95"]}


# ---- 1c regional outline


def outline_row(run, camname, pts, edge=None):
    """edge: a silhouette-edge mask to judge instead of the run's (synthetic resolution controls)."""
    from scipy import ndimage as NDI
    from scipy.spatial import cKDTree
    cam = load_cam(camname)
    ids = run.ids(camname)
    if edge is None:
        body = NDI.binary_fill_holes(ids > 0); edge = body & ~NDI.binary_erosion(body)
    T = resample(pts, 1.0)
    # depth of the region: the B0 body point that projects nearest is unknown here, so use the camera's car distance
    cp = caps(cam, float(np.linalg.norm(np.array(cam["location"]) - np.array([60.0, 0, 25.0]))))
    M = 3 * cp["max"]
    lo = np.floor(T.min(0) - M).astype(int); hi = np.ceil(T.max(0) + M).astype(int)
    H, W = ids.shape; lo = np.maximum(lo, 0); hi = np.minimum(hi, [W - 1, H - 1])
    vv, uu = np.nonzero(edge[lo[1]:hi[1], lo[0]:hi[0]])
    E = np.column_stack([uu + lo[0] + 0.5, vv + lo[1] + 0.5])
    if not len(E):
        return {"pass": False, "n": 0, "why": "no model silhouette in the region", "caps": cp}
    t2b = cKDTree(E).query(T)[0]
    b2t = poly_dist(E, T, interior=True)
    b2t = b2t[np.isfinite(b2t) & (b2t <= M)]
    st = stats(np.r_[t2b, b2t])
    st.update(caps=cp, trace_to_body=stats(t2b), body_to_trace=stats(b2t), t2b_median=float(np.median(t2b)))
    st["pass"] = bool(st["n"] and st["p95"] <= cp["p95"] and st["max"] <= cp["max"] and len(b2t) > 0)
    return st


# ---- 1d G-quarter


def qsection(run, side, x, synth=None):
    q = synth if synth is not None else run.p[f"q {side} {x}"]
    z, P, N, I = q[:, 0], q[:, 1:4], q[:, 4:7], q[:, 7].astype(int)
    br = run.is_branch(I)
    k = np.flatnonzero(br & (z >= 24.0))
    if not len(k):
        return {"ok": False, "why": "missing branch"}
    i0 = k[0]; i1 = i0
    ay = np.abs(P[:, 1])
    while i1 + 1 < len(z) and br[i1 + 1] and abs(ay[i1 + 1] - ay[i1]) <= 0.2:
        i1 += 1
    s = slice(i0, i1 + 1)
    phi = np.degrees(np.arctan2(N[s, 2], np.abs(N[s, 1])))
    zz = z[s]; cr = []
    for j in range(len(phi) - 1):
        if (phi[j] - 45) * (phi[j + 1] - 45) < 0 or (phi[j] < 45 <= phi[j + 1]):
            zc = zz[j] + (45 - phi[j]) / (phi[j + 1] - phi[j]) * (zz[j + 1] - zz[j]) if phi[j + 1] != phi[j] else zz[j]
            cr.append((float(zc), "up" if phi[j + 1] > phi[j] else "down", j))
    return {"ok": True, "z": zz, "y": ay[s], "phi": phi, "cross": cr, "P": P[s], "I": I[s], "i0": int(i0),
            "zrange": (float(zz[0]), float(zz[-1]))}


def principal(sec):
    if not sec["ok"]:
        return None
    ups = [c for c in sec["cross"] if c[1] == "up"]
    return ups[0][0] if len(sec["cross"]) == 1 and ups else None


def sign_changes(sec, spacing=0.10, noise=2.0):
    Q = np.column_stack([sec["y"], sec["z"]])
    R = resample(Q, spacing)
    if len(R) < 4:
        return 0
    T = np.diff(R, axis=0); a = np.degrees(np.unwrap(np.arctan2(T[:, 1], T[:, 0])))
    k = np.diff(a)
    groups = []
    for v in k:
        sgn = np.sign(v)
        if sgn == 0:
            continue
        if groups and groups[-1][0] == sgn:
            groups[-1][1] += abs(v)
        else:
            groups.append([sgn, abs(v)])
    g = [x for x in groups if x[1] >= noise]
    merged = []
    for x in g:
        if merged and merged[-1] == x[0]:
            continue
        merged.append(x[0])
    return max(len(merged) - 1, 0)


def quarter_rows(run, base, synth=None):
    synth = synth or {}
    rows = {}
    for side in "RL":
        Ssec = {x: qsection(run, side, x, synth.get((side, x))) for x in Q_X}
        pz = {x: principal(s) for x, s in Ssec.items()}
        allc = {x: [round(c[0], 3) for c in s["cross"]] if s["ok"] else None for x, s in Ssec.items()}
        # (a) forward section unchanged and its crossing
        fw = [x for x in Q_X if x <= 57.08]
        dmax = 0.0
        for x in fw:
            a, b = run.p[f"q {side} {x}"], base.p[f"q {side} {x}"]
            m = np.isfinite(a[:, 1]) & np.isfinite(b[:, 1])
            if (np.isfinite(a[:, 1]) != np.isfinite(b[:, 1])).any():
                dmax = np.inf
            elif m.any():
                dmax = max(dmax, float(np.abs(a[m, 1:4] - b[m, 1:4]).max()))
        c56 = [c[0] for c in Ssec[56.0]["cross"] if c[1] == "up"] if Ssec[56.0]["ok"] else []
        rows[f"1d.a {side}"] = {"value": {"forward_max_diff": dmax, "x56_crossings": c56},
                                "pass": dmax <= 1e-5 and len(c56) == 1 and abs(c56[0] - 32.07) <= 0.01,
                                "rule": "x <= 57.08 unchanged <= 1e-5; x56 crossing 32.07 +- 0.01"}
        hb = {x: pz[x] for x in (57.1, 57.15, 57.2)}
        rows[f"1d.b {side}"] = {"value": hb, "pass": all(v is not None and abs(v - 31.98) <= 0.10 for v in hb.values()),
                                "rule": "x 57.1-57.2 crossing 31.98 +- 0.10"}
        xs = [x for x in Q_X if 57.2 <= x <= 69.0 and (x == 57.2 or abs((x * 2) - round(x * 2)) < 1e-9)]
        bad = {x: allc[x] if Ssec[x]["ok"] else "missing branch" for x in xs if pz[x] is None}
        def clusters(cs):
            out = []
            for c in cs:
                if out and c[0] - out[-1][-1][0] <= 0.03:
                    out[-1].append(c)
                else:
                    out.append([c])
            return [{"z": round(g[0][0], 3), "n": len(g), "net": sum(1 if c[1] == "up" else -1 for c in g)} for g in out]
        bad = {x: ({"crossings": allc[x], "roots (clusters <= 0.03)": clusters(Ssec[x]["cross"])} if Ssec[x]["ok"]
                   else "missing branch") for x in xs if pz[x] is None}
        rows[f"1d.c {side}"] = {"value": {"failing_sections": bad, "n_sections": len(xs)}, "pass": not bad,
                                "rule": "exactly one 45 deg crossing (1 forward, 0 reverse) at every x 57.2-69.0 (0.5)"}
        sl, rise = [], []
        for a, b in zip(xs[:-1], xs[1:]):
            if pz[a] is None or pz[b] is None:
                sl.append(np.inf); continue
            sl.append(abs(pz[b] - pz[a]) / (b - a))
            if pz[b] > pz[a] + 0.005:
                rise.append((a, b, float(pz[b] - pz[a])))
        first = {x: (Ssec[x]["cross"][0][0] if Ssec[x]["ok"] and Ssec[x]["cross"] else None) for x in xs}
        f66, f68 = first.get(66.0), first.get(68.0)
        rows[f"1d.d {side}"] = {"value": {"max_slope": max(sl) if sl else None, "rises": rise,
                                          "first_crossing_z": {str(x): v for x, v in first.items()},
                                          "first_crossing_slope_66_68": abs(f68 - f66) / 2 if f66 and f68 else None},
                                "pass": bool(sl) and max(sl) <= 0.25 and not rise,
                                "rule": "crossing z never rises aft; |dz/dx| <= 0.25 between adjacent 0.5 stations"}
        # (f) inward step and (g) tumblehome from the qg grid
        g = run.p[f"qg {side}"]; gx, gz, gy, gI = g[:, 0], g[:, 1], np.abs(g[:, 3]), g[:, 8].astype(int)
        gb = run.is_branch(gI)
        worst = (0.0, None); wreg = {"tr_window": (0.0, None), "outside": (0.0, None), "x66_69_z_le_30.5": (0.0, None), "rest": (0.0, None)}
        for zv in [z for z in QG_Z if 27 <= z <= 31]:
            m = (np.abs(gz - zv) < 1e-6) & gb & (gx >= 54) & (gx <= 69)
            X, Y = gx[m], gy[m]; o = np.argsort(X); X, Y = X[o], Y[o]
            for i in range(len(X)):
                j = (X > X[i]) & (X <= X[i] + 2.0 + 1e-9)
                if j.any():
                    st = float(Y[i] - Y[j].min())
                    if st > worst[0]:
                        worst = (st, (float(X[i]), float(zv)))
                    # D1 window "TR-corner": x 66.0-69.0 and z > 30.5 (the step's start station)
                    inw = 66.0 <= X[i] <= 69.0 and zv > 30.5
                    for rg in (["tr_window"] if inw else ["outside"] + (["x66_69_z_le_30.5"] if 66.0 <= X[i] <= 69.0 else ["rest"])):
                        if st > wreg[rg][0]:
                            wreg[rg] = (st, (float(X[i]), float(zv)))
        m30 = (np.abs(gz - 30.0) < 1e-6) & gb
        y58 = gy[m30 & (np.abs(gx - 58.0) < 1e-6)]; y62 = gy[m30 & (np.abs(gx - 62.0) < 1e-6)]
        rows[f"1d.f {side}"] = {"value": {"max_inward_step": worst[0], "at": worst[1], "regions": wreg,
                                          "z30_x58_to_62": float(y58[0] - y62[0]) if len(y58) and len(y62) else None},
                                "pass": worst[0] <= 0.35,
                                "rule": "inward |y| change over any 2 mm of x <= 0.35 (z 27-31, x 54-69)"}
        th = []
        for xv in [x for x in QG_X if 54 <= x <= 66]:
            a = (np.abs(gx - xv) < 1e-6) & (np.abs(gz - 24.0) < 1e-6) & gb
            b = (np.abs(gx - xv) < 1e-6) & (np.abs(gz - 30.0) < 1e-6) & gb
            th.append(float(gy[a][0] - gy[b][0]) if a.any() and b.any() else np.nan)
        th = np.array(th)
        rows[f"1d.g {side}"] = {"value": {"min": float(np.nanmin(th)) if np.isfinite(th).any() else None,
                                          "max": float(np.nanmax(th)) if np.isfinite(th).any() else None,
                                          "missing": int((~np.isfinite(th)).sum())},
                                "pass": bool(np.isfinite(th).all() and th.min() >= -0.05 and th.max() <= 0.60),
                                "rule": "|y|(z24) - |y|(z30) in -0.05..+0.60 at x 54-66"}
        sc = {x: sign_changes(Ssec[x]) for x in xs if Ssec[x]["ok"]}
        rows[f"1d.h {side}"] = {"value": {"max": max(sc.values()) if sc else None,
                                          "sections_over_1": {x: v for x, v in sc.items() if v > 1}},
                                "pass": bool(sc) and max(sc.values()) <= 1 and len(sc) == len(xs),
                                "rule": "<= 1 curvature sign change per section at 0.10 spacing, < 2 deg not counted"}
        # (i) seam per sheet: at each z, the forward sheet's aft-most flank hit against the rolled sheet's forward-most
        # flank hit within x 57.08-57.15 (sheet end caps, whose normals run along x, are not the visible seam)
        a_n, b_n = f"{side} rear quarter", f"{side} rolled rear quarter"
        sg = 1 if side == "R" else -1
        st, nj, cov = 0.0, 0.0, 0
        A_, B_ = [], []
        for x in SEAM_X:
            for n, L_ in ((a_n, A_), (b_n, B_)):
                k = f"seam {n} {x}"
                if k in run.p:
                    a = run.p[k]; L_.append(np.where((np.isfinite(a[:, 1]) & (sg * a[:, 5] >= 0.7))[:, None], a, np.nan))
        if A_ and B_:
            A3, B3 = np.array(A_), np.array(B_)            # (nx, nz, 7)
            for iz in range(A3.shape[1]):
                ka = [i for i in range(len(A3)) if np.isfinite(A3[i, iz, 1])]
                kb = [i for i in range(len(B3)) if np.isfinite(B3[i, iz, 1])]
                if not ka or not kb:
                    continue
                a, b = A3[ka[-1], iz], B3[kb[0], iz]; cov += 1
                st = max(st, float(abs(abs(a[2]) - abs(b[2]))))
                nj = max(nj, float(np.degrees(np.arccos(np.clip(a[4:7] @ b[4:7], -1, 1)))))
        rows[f"1d.i {side}"] = {"value": {"max_step": st, "max_normal_jump_deg": nj, "samples": cov},
                                "pass": cov > 0 and st <= 0.05 and nj <= 2.0,
                                "rule": "seam x 57.08-57.15, z 20-31.5: step <= 0.05, normal jump <= 2 deg between the sheets' "
                                        "adjacent flank hits (both sheets present)"}
        # (k) stock behind the shoulder at the crossing
        sk = []
        for x in xs:
            if pz[x] is None:
                continue
            st_ = run.p[f"qstock {side} {x}"]; zq = run.p[f"q {side} {x}"][:, 0]
            k = np.flatnonzero(np.isfinite(st_)); k = k[np.argmin(np.abs(zq[k] - pz[x]))] if len(k) else None
            if k is not None and abs(zq[k] - pz[x]) <= 0.03:
                sk.append(float(st_[k]))
        rows[f"1d.k {side}"] = {"value": {"min_stock": min(sk) if sk else None, "n": len(sk)},
                                "pass": bool(sk) and min(sk) >= 1.17, "rule": ">= 1.17 behind the shoulder at the crossing"}
        rows[f"1d.sections {side}"] = {"value": {str(x): allc[x] for x in Q_X}, "info": True}
    # (e) photo landmark, L side, x 68.13
    s = qsection(run, "L", 68.13, synth.get(("L", 68.13)))
    pe = principal(s)
    rows["1d.e L"] = {"value": {"crossings": [round(c[0], 3) for c in s["cross"]] if s["ok"] else None},
                      "pass": pe is not None and abs(pe - 30.9) <= 0.4,
                      "rule": "side shoulder break at x 68.13 (y -27.5 plane) z 30.9 +- 0.4 (conditional)"}
    return rows


HL_X = (58.0, 61.0, 64.0)   # frozen scanlines: the L quarter section (z >= 21 to the shoulder top) at these x


def highlight_row(run, base_run, photo=False):
    """(j) luminance maxima with >= 10 % prominence (of the line maximum) along 3 frozen scanlines across the L quarter,
    between arch and lamp, at photo-rear-left. The lines are the B0 sections, so the same pixels are read on every run."""
    from scipy import ndimage as NDI
    from scipy.signal import find_peaks
    cam = load_cam("photo-rear-left")
    if photo:
        from PIL import Image
        img = np.asarray(Image.open(REF / "photos" / "photo-rear-left.png").convert("L")).astype(float)
    else:
        img = run.shade("photo-rear-left")
    out = {}
    for x in HL_X:
        q = base_run.p[f"q L {x}"]
        m = np.isfinite(q[:, 1]) & base_run.is_branch(q[:, 7].astype(int)) & (q[:, 0] >= 21)
        if m.sum() < 10:
            out[x] = None; continue
        uv, _ = C.project(cam, q[m, 1:4])
        Pp = resample(uv, 1.0)
        lum = NDI.gaussian_filter1d(NDI.map_coordinates(img, [Pp[:, 1], Pp[:, 0]], order=1), 1.5)
        pk, _ = find_peaks(lum, prominence=0.10 * lum.max())
        out[x] = int(len(pk))
    return out


# ---- 1e G-L


def slit_masks(run, side):
    """back = first hit on a backer web (the backed slit, speckle-cleaned); slit = back or a hit recessed 67.5 < x < 70.5;
    deep = no hit or x <= 67.5 (see-through)."""
    a = run.p[f"slit {side}"]; X, I = a[..., 0], a[..., 1].astype(int)
    from scipy import ndimage as NDI
    back = np.isin(I, [i - 1 for i in run.idx(BACKER)])
    lab, n = NDI.label(back)
    if n:   # drop tessellation speckles below 0.01 mm2 (25 grid cells); a 0.60 x 2.0 spur is 1.2 mm2
        sz = NDI.sum(back, lab, range(1, n + 1)) * SLIT["step"] ** 2
        back = np.isin(lab, [k + 1 for k, a in enumerate(sz) if a >= 0.01])
    fin = np.isfinite(X)
    slit = back | (fin & (X > 67.5) & (X < 70.5))
    deep = ~fin | (X <= 67.5)
    return back, deep, X, slit


def gl_rows(run, base):
    from scipy import ndimage as NDI
    st_ = SLIT["step"]; yy = np.arange(SLIT["y"][0], SLIT["y"][1] + 1e-9, st_); zz = np.arange(SLIT["z"][0], SLIT["z"][1] + 1e-9, st_)
    rows, paths = {}, {}
    for side in "RL":
        S, D, X, SL_ = slit_masks(run, side); Sb, Db, Xb, SLb = slit_masks(base, side)
        lab, big = NDI.label(S)
        through = int((NDI.binary_dilation(S, iterations=2) & D).sum())
        through_b = int((NDI.binary_dilation(Sb, iterations=2) & Db).sum())
        rows[f"1e.continuous {side}"] = {"value": {"components": big, "through_px_next_to_slit": through, "B0_through": through_b},
                                         "pass": big == 1 and through <= through_b,
                                         "rule": "one continuous backed slit per side (no new see-through next to it)"}
        # a branch is also any new recess (first hit > 0.10 deeper than B0) within 2.5 mm of the B0 slit: a spur cut
        # into the lens/lid next to the slit exposes whatever lies behind, which need not be the backer
        near = NDI.distance_transform_edt(~Sb) * st_ <= 2.5
        rec = near & np.isfinite(X) & np.isfinite(Xb) & (X < Xb - 0.10)
        xo = NDI.binary_opening((S ^ Sb) | (D ^ Db) | rec)
        lab2, n2 = NDI.label(xo); sz2 = NDI.sum(xo, lab2, range(1, n2 + 1)) * st_ ** 2 if n2 else []
        um = [round(float(a), 3) for a in sz2 if a >= 0.02]
        rows[f"1e.unmatched {side}"] = {"value": {"unmatched_branches": len(um), "areas_mm2": um}, "pass": not um,
                                        "rule": "0 unmatched slit branches against the B0 slit (XOR of backed/see-through, or new recess > 0.10 within 2.5 mm of the B0 slit; blobs >= 0.02 mm2)"}
        st = {}
        for name, ys, zs, xb in STATIONS:
            if name == "vertical leg":
                r = int(round((zs - zz[0]) / st_)); line, coord, other = S[r], yy, X[r]
                bl = Sb[r]
            else:
                c = int(round((ys - yy[0]) / st_)); line, coord, other = S[:, c], zz, X[:, c]
                bl = Sb[:, c]
            tgt = ys if name == "vertical leg" else zs
            runs = []
            k = np.flatnonzero(line)
            if len(k):
                br = np.split(k, np.flatnonzero(np.diff(k) > 1) + 1)
                runs = [(float(coord[b].mean()), float(len(b) * st_), float(np.nanmean(other[b]))) for b in br]
            st[name] = min(runs, key=lambda q: abs(q[0] - tgt)) if runs else None
        paths[side] = st
        rows[f"1e.stations {side}"] = {"value": st, "info": True}
    # path, width and depth against B0 at the stations; mirror path error
    bpaths = {}
    for side in "RL":
        bp = {}
        S, _, X, _ = slit_masks(base, side)
        for name, ys, zs, xb in STATIONS:
            if name == "vertical leg":
                r = int(round((zs - zz[0]) / st_)); line, coord, other = S[r], yy, X[r]
            else:
                c = int(round((ys - yy[0]) / st_)); line, coord, other = S[:, c], zz, X[:, c]
            tgt = ys if name == "vertical leg" else zs
            k = np.flatnonzero(line); br = np.split(k, np.flatnonzero(np.diff(k) > 1) + 1) if len(k) else []
            runs = [(float(coord[b].mean()), float(len(b) * st_), float(np.nanmean(other[b]))) for b in br]
            bp[name] = min(runs, key=lambda q: abs(q[0] - tgt)) if runs else None
        bpaths[side] = bp
    for side in "RL":
        d = {}
        okk = True
        for name in ("vertical leg", "horizontal leg"):
            c, b = paths[side][name], bpaths[side][name]
            if c is None or b is None:
                okk = False; d[name] = None; continue
            d[name] = {"path": c[0] - b[0], "width": c[1] - b[1], "depth": c[2] - b[2], "cand": c, "B0": b}
            okk &= abs(c[0] - b[0]) <= 0.15 and abs(c[1] - b[1]) <= 0.15 and abs(c[2] - b[2]) <= 0.15
        rows[f"1e.path-width-depth {side}"] = {"value": d, "pass": okk,
                                               "rule": "path, unoccluded width and backer depth within +-0.15 of B0 at the two stations"}
    # mirror path error: two-way distance between the R backed slit and the reflected L one (world y -> -y; the L grid
    # is already sampled at -y), on the grid where both are visible
    SR = slit_masks(run, "R")[0]; SL = slit_masks(run, "L")[0]
    if SR.any() and SL.any():
        a = NDI.distance_transform_edt(~SL)[SR] * st_; b = NDI.distance_transform_edt(~SR)[SL] * st_
        err, n = float(max(a.max(), b.max())), int(SR.sum() + SL.sum())
    else:
        err, n = np.inf, 0
    rows["1e.mirror"] = {"value": {"max_mirror_path_error": err, "cells": n}, "pass": n > 0 and err <= 0.20,
                         "rule": "R vs L (y -> -y) slit path error <= 0.20 on mutually visible sections"}
    return rows


# ---- 1f owner cameras


def box_poly(cam, lo, hi):
    from scipy.spatial import ConvexHull
    pts = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    uv, dep = C.project(cam, pts)
    if (dep <= 0).any():
        return None
    return uv[ConvexHull(uv).vertices]


def poly_mask(shape, poly, dilate=0):
    from PIL import Image, ImageDraw
    from scipy import ndimage as NDI
    im = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([tuple(map(float, p)) for p in poly], fill=1)
    m = np.asarray(im).astype(bool)
    return NDI.binary_dilation(m, iterations=dilate) if dilate else m


def owner_rows(run):
    out = {}
    cam = load_cam("owner-rear"); blk = run.cat_mask("owner-rear", "black")
    n = {}
    for side, sg in (("R", 1), ("L", -1)):
        lo, hi = [69.0, min(sg * 17.3, sg * 23.2), 18.9], [72.0, max(sg * 17.3, sg * 23.2), 28.5]
        pm = poly_mask(blk.shape, box_poly(cam, lo, hi)); n[side] = int((blk & pm).sum())
    asym = abs(n["R"] - n["L"]) / max(n["R"], n["L"], 1)
    out["owner-rear"] = {"value": {"black_px": n, "asymmetry": asym}, "fault_shown": asym >= 0.3,
                         "fault": "R17 L-shaped black line at one corner: black pixels in the per-side slit zone differ by >= 30 %"}
    cam = load_cam("owner-rear-quarter-R"); fx, fz, fr = FLAP
    ids = run.ids("owner-rear-quarter-R")
    pm = poly_mask(ids.shape, box_poly(cam, [fx - 1.0, 28.0, fz - 3.0], [fx + 1.0, 28.4, fz]))
    blk = run.cat_mask("owner-rear-quarter-R", "black"); stp = run.mask("owner-rear-quarter-R", STRIP)
    nb, ns = int((blk & pm).sum()), int((stp & pm).sum())
    names = sorted(set(run.names_img("owner-rear-quarter-R")[pm & (blk | stp)].tolist()))
    out["owner-rear-quarter-R"] = {"value": {"black_px": nb, "strip_px": ns, "objects": names, "region_px": int(pm.sum())},
                                   "fault_shown": nb + ns > 0,
                                   "fault": "R15 notch: black or strip-ID pixels within 3 mm below the flap centre"}
    cam = load_cam("owner-end-side"); ids = run.ids("owner-end-side")
    g = run.p["qg L"]; m = (g[:, 0] >= 58) & (g[:, 0] <= 62) & (g[:, 1] >= 29) & (g[:, 1] <= 31) & np.isfinite(g[:, 3])
    uv, _ = C.project(cam, g[m, 2:5]); I = g[m, 8].astype(int)
    H, W = ids.shape; vis = 0
    for (u, v), i in zip(uv, I):
        if 0 <= int(u) < W and 0 <= int(v) < H and ids[int(v), int(u)] == i + 1:
            vis += 1
    q = quarter_rows(run, run)["1d.f L"]["value"]
    out["owner-end-side"] = {"value": {"lump_region_visible": vis / max(int(m.sum()), 1), "L_inward_step": q["max_inward_step"],
                                       "at": q["at"]},
                             "fault_shown": vis / max(int(m.sum()), 1) >= 0.5 and q["max_inward_step"] > 0.35,
                             "fault": "R16 lump: the L quarter step region (x 58-62, z 29-31) is in view and its inward step > 0.35"}
    return out



# ---- deferrals D-1..D-6 and the Item 4/5 before-values


def ref_lines(view):
    return json.loads((REF / "lines" / f"{view}.json").read_text())["lines"]


def lamp_mask(run, cam, side):
    return run.mask(cam, rf"^{side} (lower optic\.001|smoked lamp lens|upper optic\.001)$")


D1_ST = {"lamp": list(range(620, 721, 20)), "plate": list(range(240, 441, 25)), "band": list(range(100, 601, 25))}


def d1_values(run):
    cam = "photo-rear-right"; tr = ref_lines(cam)
    L = lamp_mask(run, cam, "R"); P = run.mask(cam, r"^Rear plate blank$"); lid = run.mask(cam, LID)
    out = {}
    for key, M, line in (("lamp", L, tr["tail_lamp_R"]["pts"]), ("plate", P, tr["plate_rear"]["pts"])):
        d = []
        for u in D1_ST[key]:
            top, bot = col_edges(M, u); ph = poly_hits_v(line, u)
            if top is None or len(ph) < 2:
                continue
            d += [top - min(ph), bot - max(ph)]
        out[key] = d
    d = []
    for u in D1_ST["band"]:
        top, _ = col_edges(lid, u, 360, 480)
        k = np.flatnonzero(lid[360:480, u]); ph = poly_hits_v(tr["tail_band_top"]["pts"], u)
        if not len(k) or not ph:
            continue
        d.append(360 + k[-1] + 1 - ph[0])
    out["band"] = d
    return {k: dict(stats(np.abs(v)), signed=[float(x) for x in v]) for k, v in out.items()}


def d2_values(run):
    out = {}
    for side in "RL":
        tier = {f"{side} {t}": i for i, t in enumerate(OUTER)}
        for y in LAMP_Y:
            a = run.p[f"lampz {side} {y}"]; z, I = a[:, 0], a[:, 2].astype(int)
            lab = [tier.get(run.body[i], -1) if i >= 0 else -1 for i in I]
            tr = {}
            for j in range(len(z) - 1):
                if lab[j] != lab[j + 1] and (lab[j] >= 0 or lab[j + 1] >= 0):
                    tr.setdefault(f"{lab[j]}->{lab[j + 1]}", float((z[j] + z[j + 1]) / 2))
            out[f"{side} {y}"] = tr
    return out


def side_lamp(run):
    """photo-side L lamp return: u extents of the outer lamp tiers over the trace's v range. The rear-face datum is the
    aft (max u) edge; width = aft edge - forward edge (Item 4 target 74 px); midpoint offset = D-4 (B0 ~32 px)."""
    m = lamp_mask(run, "photo-side", "L"); tr = np.array(ref_lines("photo-side")["tail_lamp_L"]["pts"])
    v0, v1 = int(tr[:, 1].min()), int(np.ceil(tr[:, 1].max()))
    vv, uu = np.nonzero(m[v0:v1 + 1])
    if not len(uu):
        return None
    a, b = float(uu.min()), float(uu.max() + 1); pa, pb = float(tr[:, 0].min()), float(tr[:, 0].max())
    return {"model_u": [a, b], "photo_u": [pa, pb], "width_px": b - a, "photo_width_px": pb - pa,
            "mid_offset_px": (a + b) / 2 - (pa + pb) / 2, "aft_edge_offset_px": b - pb}


def strip_straight(run):
    """D-5: top edge of the rubbing strip across the rear face at rear-right (u 100-720, v 560-720), max residual from
    a quadratic (the strip is curved in plan; a 1 mm wave is ~17 px here)."""
    m = run.mask("photo-rear-right", STRIP)
    pts = [(u, col_edges(m, u, 560, 720)[0]) for u in range(100, 721, 5)]
    pts = np.array([q for q in pts if q[1] is not None], float)
    if len(pts) < 100:
        return None
    c = np.polyfit(pts[:, 0], pts[:, 1], 2); r = pts[:, 1] - np.polyval(c, pts[:, 0])
    return {"max_dev_px": float(np.abs(r).max()), "p95": float(np.percentile(np.abs(r), 95)), "n": int(len(pts))}


def d6_value(run, S, crease_trace):
    cam = load_cam("photo-rear-right"); L = lamp_mask(run, "photo-rear-right", "R")
    uv, dep, ys = crease_uv(run, cam, S)
    vv, uu = np.nonzero(L)
    if not len(uu) or len(uv) < 5:
        return None
    um = int(uu.min()) + 3; top = col_edges(L, um)[0]
    o = np.argsort(uv[:, 0]); cv = float(np.interp(um, uv[o, 0], uv[o, 1]))
    lp = ref_lines("photo-rear-right")["tail_lamp_R"]["pts"]
    up = int(min(p[0] for p in lp)) + 3; ptop = min(poly_hits_v(lp, up))
    pc = poly_hits_v(crease_trace, up)
    if not pc:
        return None
    return {"model_offset_px": float(top - cv), "photo_offset_px": float(ptop - pc[0]),
            "value": float((top - cv) - (ptop - pc[0])), "u_model": um, "u_photo": up}


LAMP_F = [0.15, 0.30, 0.50, 0.70, 0.85]


def lamp_u(run):
    cam = "photo-rear-right"; M = lamp_mask(run, cam, "R"); tr = ref_lines(cam)["tail_lamp_R"]["pts"]
    vv, uu = np.nonzero(M)
    if not len(vv):
        return None
    t, b = vv.min(), vv.max() + 1; pt, pb = min(p[1] for p in tr), max(p[1] for p in tr)
    inner, outer = [], []
    for f in LAMP_F:
        a, c = row_edges(M, t + f * (b - t)); ph = poly_hits_u(tr, pt + f * (pb - pt))
        if a is None or len(ph) < 2:
            inner.append(None); outer.append(None); continue
        inner.append(float(a - min(ph))); outer.append(float(c - max(ph)))
    return {"inner": inner, "outer": outer}


def pipe_rows(run):
    R = np.load(run.d / "roster.npz")
    if "V Tailpipe" not in R.files:
        return None
    V = R["V Tailpipe"]; tip = V[:, 0].max(); pr = run.p["pipe"]; cy, cz = pr[1], pr[2]
    on = V[V[:, 0] >= tip - 1e-4]
    d = on[:, 1:3] - [cy, cz]; r = np.hypot(d[:, 0], d[:, 1]); th = np.arctan2(d[:, 1], d[:, 0])
    cut = (r.min() + r.max()) / 2
    rings = []
    for m in (r < cut, r >= cut):
        o = np.argsort(th[m]); rings.append(np.column_stack([d[m][o, 0], d[m][o, 1]]))

    def rr(poly, a):
        u = np.array([math.cos(a), math.sin(a)]); best = None
        for p, q in zip(poly, np.roll(poly, -1, 0)):
            e = q - p; M = np.array([u, -e]).T
            if abs(np.linalg.det(M)) < 1e-12:
                continue
            t, s = np.linalg.solve(M, p)
            if t > 0 and -1e-9 <= s <= 1 + 1e-9:
                best = t if best is None else min(best, t)
        return best
    angs = np.r_[np.linspace(-math.pi, math.pi, 1440, endpoint=False), np.arctan2(rings[1][:, 1], rings[1][:, 0])]
    land = min(rr(rings[1], a) - rr(rings[0], a) for a in angs)
    pipes = [n for n in run.body if re.search(r"^Tailpipe(\.\d+)?$", n)]
    side = [("L" if (run.r["bounds"][n][0][1] + run.r["bounds"][n][1][1]) / 2 < 0 else "R") for n in pipes]
    return {"land_min": float(land), "tip_x": float(tip), "centre_recess": float(tip - pr[3]),
            "recess_object": run.body[int(pr[4])] if pr[4] >= 0 else None, "ring_radii": [float(r[r < cut].mean()), float(r[r >= cut].mean())],
            "pipes": list(zip(pipes, side))}


def flap_rows(run):
    g = run.p["flap"]; fx, fz, fr = FLAP
    X, Z, Y, I = g[..., 0], g[..., 1], g[..., 3], g[..., 8].astype(int)
    r = np.hypot(X - fx, Z - fz); az = np.degrees(np.arctan2(Z - fz, X - fx))
    patch = (r <= fr) | ((np.abs(X - fx) <= fr) & (Z >= fz - fr - 3.0) & (Z <= fz))
    ann = (r >= fr - 0.45) & (r <= fr + 0.05)
    gw = np.isin(I, [i - 1 for i in run.idx(r"^Rear groove web")])
    ok = np.isfinite(Y) & patch & ~ann
    st, at = 0.0, None
    for ax in (0, 1):
        a = [slice(None)] * 2; b = [slice(None)] * 2; a[ax] = slice(0, -1); b[ax] = slice(1, None)
        a, b = tuple(a), tuple(b)
        m = ok[a] & ok[b] & ~gw[a] & ~gw[b]
        dd = np.where(m, np.abs(Y[a] - Y[b]), 0)
        if dd.max() > st:
            st = float(dd.max()); k = np.unravel_index(dd.argmax(), dd.shape); at = (float(X[a][k]), float(Z[a][k]))
    dep, wid = [], []
    for a0 in range(-180, 180, 5):
        m = (az >= a0) & (az < a0 + 5) & np.isfinite(Y)
        out_ = m & (r >= 2.65) & (r <= 2.95); inn = m & (r >= 1.5) & (r <= 2.6)
        if out_.sum() < 3 or inn.sum() < 3:
            continue
        ref = np.median(Y[out_]); dmin = ref - Y[inn].min(); dep.append(float(dmin))
        low = inn & (Y < ref - dmin / 2)
        wid.append(float(r[low].max() - r[low].min()) if low.any() else 0.0)
    return {"step_max": st, "step_at": at, "groove_depth": [min(dep), max(dep)] if dep else None,
            "groove_width": [min(wid), max(wid)] if wid else None, "azimuth_bins": len(dep)}



# ---- frozen references


def jhash(o):
    return hx(json.dumps(o, sort_keys=True, default=float).encode())


def load_frozen():
    out = {}
    for k, p in (("boxes", BOXES), ("traces", TRACES), ("defer", DEFER)):
        out[k] = json.loads(p.read_text()) if p.exists() else None
        out[k + "_sha"] = sha(p) if p.exists() else None
    return out


def trace_lines():
    """Trace the rear-right deck_face_crease and the far-corner silhouettes from the photos (1a, 1c)."""
    from PIL import Image
    from scipy import ndimage as NDI
    res = {}
    a = np.asarray(Image.open(REF / "photos" / "photo-rear-right.png").convert("RGB")).astype(float)
    L = NDI.gaussian_filter(a.mean(2), 2)
    prev, pts, rel = 343, [], []
    for u in range(90, 651, 10):
        v0, v1 = prev - 12, prev + 12; k = v0 + int(np.argmax(L[v0:v1, u]))
        seg = L[k - 15:k + 16, u]; con = (L[k, u] - seg.min()) / L[k, u]
        pts.append([float(u), float(k)]); rel.append(round(float(con), 3)); prev = k
    dv = np.abs(np.diff([p[1] for p in pts]))
    reliable = min(rel) >= 0.10 and dv.max() <= 4
    rr = {"deck_face_crease": {
        "pts": pts, "closed": False, "straight": False, "confidence": "medium", "reliable": bool(reliable),
        "method": "luminance ridge (sigma 2) of the deck-to-face highlight, every 10 px, tracked within +-12 px",
        "reliability": {"min_contrast": min(rel), "max_dv_per_10px": float(dv.max()), "rule": "contrast >= 10 %, |dv| <= 4 px per 10 px"},
        "uncertainty_px": 10, "note": "the highlight ridge of the rolled deck/tail crease between the lid shuts (u 85-655); "
        "its geometric angle on the roll is not known, hence +-10 px (about one R0.70 roll); CH v365 +- 8 at u450 agrees (v357)"}}
    g = NDI.gaussian_filter(a, (1.5, 1.5, 0)); dv_ = np.linalg.norm(np.diff(g, axis=0), axis=2)
    b = NDI.gaussian_filter((a[..., 2] - a[..., 0]), 1.0); du = np.abs(np.diff(b, axis=1))
    sh = []
    for u in range(90, 251, 10):
        c = int(335 - (u - 85) * 0.30); k = c - 18 + int(np.argmax(dv_[c - 18:c + 18, u]))
        if dv_[k, u] >= 15:
            sh.append([float(u), k + 0.5])
    co = []
    for v in range(348, 393, 4):
        k = 30 + int(np.argmax(du[v, 30:100]))
        if du[v, k] >= 10:
            co.append([k + 0.5, float(v)])
    gu = np.linalg.norm(np.diff(g, axis=1), axis=2); qu = []
    for v in list(range(400, 431, 10)) + list(range(480, 521, 10)):
        k = 25 + int(np.argmax(gu[v, 25:90]))
        if gu[v, k] >= 15:
            qu.append([k + 0.5, float(v)])
    rr["silhouette_shoulder"] = {"pts": sh[::-1], "closed": False, "confidence": "medium", "method": "max colour gradient per column against the blue car",
                                 "note": "far (car-left) deck/quarter top edge from the lid corner forward"}
    rr["silhouette_corner"] = {"pts": co, "closed": False, "confidence": "medium", "method": "max (B-R) gradient per row against the blue car",
                               "note": "far rounded tail corner, v 348-392"}
    rr["silhouette_quarter"] = {"pts": qu, "closed": False, "confidence": "low", "method": "max colour gradient per row against the shadow",
                                "note": "far quarter / lamp end; v 440-470 dropped (lamp against the dark shadow, contrast < 15)"}
    res["photo-rear-right"] = {"image": "photo-rear-right.png", "camera": "cameras/photo-rear-right.json", "lines": rr}
    res["photo-rear-left"] = {"image": "photo-rear-left.png", "camera": "cameras/photo-rear-left.json", "lines": {
        "silhouette_shoulder": {"pts": [[1700.0, 345.0], [1760.0, 358.0], [1800.0, 368.0], [1830.0, 380.0], [1845.0, 392.0]],
                                "closed": False, "confidence": "medium", "method": "hand-read from 2x/4x crops (reflections and foliage defeat the automatic edge)",
                                "note": "far (car-right) deck edge into the corner against the tarmac"},
        "silhouette_corner": {"pts": [[1851.0, 400.0], [1852.0, 420.0], [1851.0, 460.0], [1849.0, 480.0], [1846.0, 500.0], [1841.0, 520.0]],
                              "closed": False, "confidence": "medium", "method": "hand-read from a 4x crop",
                              "note": "far tail corner against the tarmac, read at 4x; a leaf touches it at v 430-470; below v 520 the plate/bumper shadow hides it"}},
        "not_judged": {"silhouette_quarter": "no quarter silhouette is visible at photo-rear-left: the far quarter is hidden "
                                             "behind the tail and the near quarter is seen face-on (no outline against background)"}}
    for v in res.values():
        for n, l in v["lines"].items():
            l["coverage"] = jhash({"pts": l["pts"], "photo": sha(REF / "photos" / v["image"])})
    return {"_doc": "c6 Item 1 rear traces (rear.py --trace). Trace points are never moved after freezing; 'coverage' is the "
                    "hash of the points and the photo. Not judged where a line cannot be traced reliably; never a fallback.",
            "photos_sha256": {v["image"]: sha(REF / "photos" / v["image"]) for v in res.values()},
            "map": {"photo-rear-left/boot_lid_rear_edge": {"model": "deck_face_crease", "source": "lines/photo-rear-left.json",
                                                           "coverage": jhash(ref_lines("photo-rear-left")["boot_lid_rear_edge"]["pts"])},
                    "photo-rear-right/deck_face_crease": {"model": "deck_face_crease", "source": "lines/c6-rear.json"},
                    "photo-rear-right/tail_band_top": {"model": "band", "deferral": "D-1", "note": "the top of the black lamp/plate "
                                                       "band, about 54 px below the crease at u450; never the crease (1a)"}},
            "traces": res}


def crease_trace(fr, cam, mapping=None):
    """The trace mapped to deck_face_crease at cam, or (None, reason). Never falls back to another camera or the band."""
    T = fr["traces"]
    if T is None:
        return None, "ref/lines/c6-rear.json missing"
    mp = mapping or T["map"]
    if cam == "photo-rear-left":
        key = "photo-rear-left/boot_lid_rear_edge"
        if mp.get(key, {}).get("model") != "deck_face_crease":
            return None, f"{key} is not mapped to deck_face_crease"
        pts = ref_lines("photo-rear-left")["boot_lid_rear_edge"]["pts"]
        if jhash(pts) != mp[key].get("coverage"):
            return None, "rear-left trace coverage hash mismatch"
        return pts, key
    keys = [k for k, v in mp.items() if k.startswith(cam + "/") and v.get("model") == "deck_face_crease"]
    if not keys:
        return None, f"no {cam} trace mapped to deck_face_crease: refused (no fallback to the left trace or the band)"
    key = keys[0]; name = key.split("/", 1)[1]
    line = T["traces"].get(cam, {}).get("lines", {}).get(name)
    if line is None:
        line = ref_lines(cam).get(name)
        if line is None:
            return None, f"{key} mapped but the trace is missing: refused"
        return line["pts"], key
    if not line.get("reliable", True):
        return None, f"{key} not reliably traceable: NOT JUDGED"
    if jhash({"pts": line["pts"], "photo": sha(REF / "photos" / T["traces"][cam]["image"])}) != line["coverage"]:
        return None, f"{key} coverage hash mismatch"
    return line["pts"], key


def lid_lower_edge(run, camname):
    lid = run.mask(camname, LID); H, W = lid.shape; pts = []
    for u in range(0, W, 4):
        k = np.flatnonzero(lid[:, u])
        if len(k):
            pts.append([u + 0.5, k[-1] + 1.0])
    return np.array(pts)


def identity_row(run, fr, cam, S, mapping=None, model_line="deck_face_crease"):
    pts, why = crease_trace(fr, cam, mapping)
    if pts is None:
        return {"status": "NOT JUDGED", "pass": False, "why": why}
    key = why
    camj = load_cam(cam)
    uv, dep, ys = crease_uv(run, camj, S)
    feats = {"deck_face_crease": uv[np.argsort(uv[:, 0])] if len(uv) else None,
             "lid lower edge (band / lamp-top shut)": lid_lower_edge(run, cam)}
    T = resample(pts, 2.0); med = {}
    for n, F in feats.items():
        if F is None or len(F) < 3:
            med[n] = None; continue
        Tm = T[(T[:, 0] >= F[:, 0].min()) & (T[:, 0] <= F[:, 0].max())]
        med[n] = float(np.median(poly_dist(Tm, F))) if len(Tm) else None
    mapped = model_line
    others = [v for n, v in med.items() if n != mapped and v is not None]
    okn = med.get(mapped) is not None and all(med[mapped] < o for o in others)
    struct = mapped == "deck_face_crease" and S[0.0]["ok"]
    name = key.split("/", 1)[1] if "/" in key else key
    if name == "tail_band_top":
        struct = False
    return {"pass": bool(okn and struct), "value": {"trace": key, "mapped_model_line": mapped, "median_px_to": med},
            "why": None if okn and struct else "trace is not nearest to the mapped deck_face_crease, or the mapping is not "
                                               "the crease extractor"}


def frozen_masks(fr):
    p = REF / fr["boxes"]["masks"]["file"]
    if sha(p) != fr["boxes"]["masks"]["sha256"]:
        return None, "mask file hash mismatch (regenerated?)"
    z = np.load(p)
    return {k: z[k] for k in z.files}, None


def make_masks(base):
    out = {}
    for cam in ID_CAMS:
        c = load_cam(cam); H, W = base.ids(cam).shape; m = np.zeros((H, W), bool)
        for n, (lo, hi, own) in ITEM_BOXES.items():
            poly = box_poly(c, lo, hi)
            if poly is not None:
                m |= poly_mask((H, W), poly, dilate=3)
        out[cam] = m
    return out


def regress_rows(run, base, fr, masks_override=None):
    rows = {}
    g = run.r["regress"]; bad = {}
    for n in ROSTER:
        e = g.get(n)
        if e is None:
            bad[n] = "not compared"; continue
        if e.get("missing"):
            bad[n] = "missing"; continue
        lim = 1e-5 if e["mode"] == "correspondence" else 0.01
        if e["max"] > lim:
            bad[n] = f"{e['mode']} {e['max']:.6f} > {lim}"
    rows["1g.roster"] = {"value": {"objects": {n: g.get(n) for n in ROSTER}, "bad": bad}, "pass": not bad,
                         "rule": "roster objects outside the item boxes: correspondences <= 1e-5, else two-way distance <= 0.01"}
    Hc, Hb = run.r["hashes"], base.r["hashes"]
    keys = ("transform", "materials", "visibility", "modifiers", "mesh")
    diff = sorted(n for n in set(Hc) | set(Hb) if n not in ROSTER and (n not in Hc or n not in Hb or
                  any(Hc[n].get(k) != Hb[n].get(k) for k in keys)))
    rows["1g.non-roster"] = {"value": {"changed": diff[:30], "n": len(diff)}, "pass": not diff,
                             "rule": "every object outside the roster hash-equal to B0 (no object added or removed)"}
    eq = [n for n in EQUAL_HASH if n not in Hc or n not in Hb or any(Hc[n].get(k) != Hb[n].get(k) for k in keys)]
    rows["1g.equal-hash"] = {"value": {"changed": eq, "named": EQUAL_HASH}, "pass": not eq,
                             "rule": "plate blank, bezels, Boot lock, inner lamp group, bumper cover/strip, Tailpipe core hash-equal"}
    if masks_override is not None:
        M, err = masks_override
    else:
        M, err = frozen_masks(fr)
    if err:
        rows["1g.xor"] = {"pass": False, "status": "FAIL", "why": err, "value": None,
                          "rule": "ID XOR 0 px outside the masks frozen from B0 and the boxes"}
    else:
        xo = {}
        for cam in ID_CAMS:
            a, b = run.names_img(cam), base.names_img(cam)
            if a.shape != b.shape:
                xo[cam] = -1; continue
            xo[cam] = int(((a != b) & ~M[cam]).sum())
        rows["1g.xor"] = {"value": xo, "pass": all(v == 0 for v in xo.values()),
                          "rule": "ID XOR 0 px outside the masks frozen from B0 and the boxes"}
    G = run.r["global"]; P = G["props"]
    bk = {"antares_scale": P.get("antares_scale"), "antares_shift_x": P.get("antares_shift_x"), "x_min": G["x_min"],
          "x_max": G["x_max"], "length": G["x_max"] - G["x_min"]}
    okb = (P.get("antares_scale") is not None and abs(P["antares_scale"] - 1.0200238726) <= 1e-6 and
           abs(P["antares_shift_x"] + 1.5017904) <= 1e-6 and abs(G["x_min"] + 75) <= 0.001 and abs(G["x_max"] - 75) <= 0.001
           and abs(bk["length"] - 150) <= 0.001)
    rows["1g.bake"] = {"value": bk, "pass": bool(okb), "rule": "scale 1.0200238726, shift -1.5017904 (1e-6); x extrema +-75 (0.001); length 150"}
    return rows


def topology_rows(topo, fr, run, base):
    rows = {}
    if topo is None:
        for k in ("1h.others-no-grow",):
            rows[k] = {"status": "NOT JUDGED", "pass": False, "why": "no topology.json for this candidate (topology.py not run)"}
        for n in WRITERS:
            rows[f"1h.writer {n}"] = {"status": "NOT JUDGED", "pass": False, "why": "no topology.json", "kind": "target"}
    else:
        T = topo["rows"]; B = fr["boxes"]["topology_b0"]
        Hc, Hb = run.r["hashes"], base.r["hashes"]
        writers = WRITERS + [n for n in COND_WRITERS if Hc.get(n, {}).get("mesh") != Hb.get(n, {}).get("mesh")]
        for n in writers:
            t = T.get(n)
            if t is None:
                rows[f"1h.writer {n}"] = {"pass": False, "why": "missing from the export", "kind": "target"}; continue
            rows[f"1h.writer {n}"] = {"value": {k: t[k] for k in ("multi", "collapsed", "tiny", "open", "flipped")},
                                     "pass": all(t[k] == 0 for k in ("multi", "collapsed", "tiny", "open", "flipped")),
                                     "kind": "target", "rule": "rewritten writer: 0 multi-use, 0 collapsed, 0 tiny (and closed)"}
        grow = {}
        for n, b in B.items():
            if n in writers:
                continue
            t = T.get(n)
            if t is None:
                grow[n] = "missing"; continue
            g = {k: (t[k], b.get(k, 0)) for k in ("multi", "collapsed", "tiny") if t[k] > b.get(k, 0)}
            if t["open"] or t["flipped"]:
                g["open/flipped"] = (t["open"], t["flipped"])
            if g:
                grow[n] = g
        new = [n for n in T if n not in B]
        rows["1h.others-no-grow"] = {"value": {"grown": grow, "new_objects": new, "export_fails": topo.get("fails", [])},
                                     "pass": not grow and not new and not [f for f in topo.get("fails", []) if "sha" in f or "stale" in f],
                                     "rule": "objects other than the writers may not grow (multi, collapsed, tiny) and stay closed"}
    seat_b, seat_c = base.r["seats"], run.r["seats"]; lost = {}
    for n, hosts in seat_b.items():
        for h, v in hosts.items():
            if v["tris"] >= 1 and seat_c.get(n, {}).get(h, {}).get("tris", 0) < 1:
                lost[f"{n} on {h}"] = seat_c.get(n, {}).get(h)
    rows["1h.seats"] = {"value": {"lost": lost, "pairs": sum(1 for h in seat_b.values() for v in h.values() if v["tris"] >= 1)},
                        "pass": not lost, "rule": "every fixed optic keeps finite-area contact (whole triangles within 0.002) with each B0 host"}
    return rows



# ---- synthetic probes (controls that a mutation of B0 cannot isolate, because B0 already fails the row)


class PRun(Run):
    """A Run with some probe arrays replaced."""

    def __init__(self, run, over):
        self.__dict__.update(run.__dict__); self.p = {**run.p, **over}


def synth_quarter(run, side, fault=None):
    """Design-like quarter: 0.30 tumblehome (z 24-30) into an R1.0 roll whose 45 deg crossing falls from 31.98 at
    x 57.2 by 0.10 per mm (30.89 at 68.13). Returns probe overrides for q sections x >= 57.1 and the qg grid.
    fault: None | 'chatter' | 'extra_roots' | 'secondary' | 'bump'."""
    sg = 1 if side == "R" else -1
    I = float(run.body.index(f"{side} rolled rear quarter"))
    a0 = math.atan(0.05)

    def zs(x):
        return 31.98 - 0.10 * max(x - 57.2, 0.0)

    def prof(x, z):
        zc = zs(x) - math.sin(math.pi / 4); yc = 27.5 - 0.05 * ((zc + math.sin(a0)) - 24.0) - math.cos(a0)
        zj = zc + math.sin(a0); yj = yc + math.cos(a0)
        top = zc + math.sin(math.radians(85))
        y = np.where(z < zj, yj - 0.05 * (z - zj), yc + np.sqrt(np.clip(1 - (z - zc) ** 2, 0, 1)))
        y = np.where(z <= top, y, np.nan)
        if fault == "chatter":
            y = y + 0.001 * np.sin(2 * math.pi * z / 0.4)
        if fault == "bump":
            y = y + 0.60 * math.exp(-((x - 61.0) / 0.8) ** 2) * np.exp(-((z - 24.5) / 1.0) ** 2)
        return y

    def section(x, z):
        y = prof(x, z); dz = 1e-4
        dy = (prof(x, z + dz) - prof(x, z - dz)) / (2 * dz)
        phi = np.arctan2(-dy, 1.0)
        if fault == "extra_roots" and abs(x - 68.13) < 1e-6 and side == "L":
            k = np.flatnonzero(np.isfinite(phi) & (np.degrees(phi) >= 45))
            zx = z[k[0]] if len(k) else 30.9
            phi = phi + np.radians(4.0) * np.sin(2 * math.pi * (z - zx) / 0.03) * (np.abs(z - zx) < 0.05)
        if fault == "second_root" and abs(x - 68.13) < 1e-6 and side == "L":
            k = np.flatnonzero(np.isfinite(phi) & (np.degrees(phi) >= 45))
            zx = z[k[0]] if len(k) else 30.9
            j = np.argmin(np.abs(z - (zx - 0.2)))
            lift = max(0.0, 45.0 - np.degrees(phi[j])) + 2.0 if np.isfinite(phi[j]) else 0.0
            phi = phi + np.radians(lift) * np.exp(-((z - (zx - 0.2)) / 0.03) ** 2)
        if fault == "secondary" and abs(x - 62.0) < 1e-6:
            phi = np.radians(np.degrees(phi) + 50.0 * np.exp(-((z - 27.0) / 0.15) ** 2))
        ok = np.isfinite(y)
        P = np.column_stack([np.full(len(z), x), sg * y, z]); N = np.column_stack([np.zeros(len(z)), sg * np.cos(phi), np.sin(phi)])
        P[~ok] = np.nan; N[~ok] = np.nan
        return P, N, np.where(ok, I, -1.0)
    over = {}
    z = np.arange(*Q_Z)
    for x in Q_X:
        if x < 57.1:
            continue
        P, N, II = section(x, z)
        over[f"q {side} {x}"] = np.column_stack([z, P, N, II])
    X, Z = np.meshgrid(QG_X, QG_Z); Xr, Zr = X.ravel(), Z.ravel(); rows = []
    for x, zz_ in zip(Xr, Zr):
        P, N, II = section(float(x), np.array([zz_]))
        rows.append(np.r_[x, zz_, P[0], N[0], II[0]])
    over[f"qg {side}"] = np.array(rows)
    return over


def synth_seam(run, side, fault=None):
    """Both seam sheets set to the B0 forward sheet's own section (a perfect seam); fault 'step' offsets the rolled
    sheet 0.10 outward, 'angle' tilts its normals 3 deg."""
    over = {}
    for x in SEAM_X:
        k = f"seam {side} rear quarter {x}"
        if k not in run.p:
            continue
        A = run.p[k].copy(); B = A.copy(); sg = 1 if side == "R" else -1
        if fault == "step":
            B[:, 2] += sg * 0.10
        if fault == "angle":
            t = math.radians(3.0); ny, nz = B[:, 5].copy(), B[:, 6].copy()
            B[:, 5] = ny * math.cos(t) - nz * math.sin(t); B[:, 6] = ny * math.sin(t) + nz * math.cos(t)
        over[k] = A; over[f"seam {side} rolled rear quarter {x}"] = B
    return over   # both sheets present at every x: the seam row pairs the forward sheet's last x with the rolled one's first


# ---- the row table


def R_(kind, value, ok, rule, why=None, status=None):
    st = status or ("PASS" if ok else "FAIL")
    return {"kind": kind, "value": value, "pass": bool(ok) and st == "PASS", "status": st, "rule": rule, "why": why}


def rows_all(run, base, fr, topo=None, views=None, synth_crease=None, mapping=None, synth_packet=None):
    """Every Item 1 row for run against base (= B0). kind: 'no-worse' (must pass on B0), 'target' (the Item 2-5 gate;
    records the before value), 'diag' (reported only)."""
    out = {}
    S = crease_all(run, synth_crease)
    Sb = crease_all(base) if base is not run else S
    # 1a
    wit = {y: (S[y]["ok"], S[y].get("why")) for y in TURN_Y}
    out["1a.extractor"] = R_("no-worse", {str(y): ("ok" if a else w) for y, (a, w) in wit.items()},
                             all(a for a, _ in wit.values()),
                             "one deck-to-face transition per section with ordered 20/45/70 deg witnesses at y 0, +-12, +-20, +-22")
    for cam in ("photo-rear-right", "photo-rear-left"):
        r = identity_row(run, fr, cam, S, mapping)
        out[f"1a.identity {cam}"] = R_("no-worse", r.get("value"), r["pass"], "the trace mapped to deck_face_crease is "
                                       "nearest the model crease (not the lid lower edge / lamp-top shut / band)",
                                       r.get("why"), r.get("status"))
    # 1b
    for cam in ("photo-rear-right", "photo-rear-left"):
        tr, why = crease_trace(fr, cam, mapping)
        if tr is None:
            out[f"1b.contour {cam}"] = R_("target", None, False, "outline caps", why, "NOT JUDGED")
        else:
            c = contour_row(run, cam, tr, S)
            out[f"1b.contour {cam}"] = R_("target", c, c.get("pass", False),
                                          "p95 <= max(0.30 mm, residual), max <= max(0.50 mm, 2 residual) in px",
                                          c.get("why"), None if c.get("n") or c.get("value") else "NOT JUDGED")
    tw = {str(y): (S[y]["turn"] if S[y]["ok"] else None) for y in TURN_Y}
    out["1b.turn-width"] = R_("target", tw, all(v is not None and 0.35 <= v <= 0.75 for v in tw.values()),
                              "20->70 deg arc length 0.35-0.75 at y 0, +-12, +-20, +-22")
    tr, why = crease_trace(fr, "photo-rear-right", mapping)
    if tr is None:
        out["1b.straightness"] = R_("target", None, False, "", why, "NOT JUDGED")
    else:
        st = straight_row(run, tr, S)
        out["1b.straightness"] = R_("target", st, st.get("pass", False), "|model sag - photo sag| over |y| <= 18 <= "
                                    "max(0.30 mm, residual) at rear-right", st.get("why"),
                                    "NOT JUDGED" if st.get("value") is None else None)
    # 1c
    T = fr["traces"]["traces"]
    for cam in ("photo-rear-right", "photo-rear-left"):
        for n in ("silhouette_quarter", "silhouette_shoulder", "silhouette_corner"):
            line = T[cam]["lines"].get(n)
            if line is None:
                out[f"1c.{cam} {n}"] = R_("target", None, False, "", T[cam].get("not_judged", {}).get(n), "NOT JUDGED")
                continue
            o = outline_row(run, cam, line["pts"]); ob = outline_row(base, cam, line["pts"])
            out[f"1c.{cam} {n}"] = R_("target", o, o["pass"], "two-sided trace<->body, outline caps", o.get("why"))
            nw = o["n"] and ob["n"] and o["p95"] <= ob["p95"] + 1.0 and o["max"] <= ob["max"] + 1.0
            out[f"1c.{cam} {n} no-worse"] = R_("no-worse", {"p95": o.get("p95"), "max": o.get("max"), "B0_p95": ob.get("p95"),
                                                           "B0_max": ob.get("max")}, nw, "p95 and max <= B0 + 1 px")
    # 1d
    q = quarter_rows(run, base)
    for k, v in q.items():
        if v.get("info"):
            out[k] = R_("diag", v["value"], True, ""); continue
        kind = "no-worse" if k.startswith("1d.a") else "target"
        out[k] = R_(kind, v["value"], v["pass"], v["rule"])
    hl = highlight_row(run, base)
    out["1d.j highlight"] = R_("target", {"counts": hl, "max": max(v for v in hl.values() if v is not None),
                                         "photo": "1 (reviewer's visual reading; the photo cannot be machine-counted: "
                                                  f"tree/sky reflections give {highlight_row(base, base, photo=True)})"},
                               all(v is not None and v <= 1 for v in hl.values()),
                               "<= 1 highlight maximum (>= 10 % prominence) on each frozen L-quarter scanline at photo-rear-left")
    # 1e
    for k, v in gl_rows(run, base).items():
        out[k] = R_("diag" if v.get("info") else "no-worse", v["value"], v.get("pass", True), v.get("rule", ""))
    # 1f (admission is judged on c5; on other blends the fault is reported)
    for k, v in owner_rows(run).items():
        out[f"1f.{k}"] = R_("diag", v["value"], True, v["fault"], status="SHOWN" if v["fault_shown"] else "NOT SHOWN")
    # 1g
    for k, v in regress_rows(run, base, fr).items():
        out[k] = R_("no-worse", v["value"], v["pass"], v["rule"], v.get("why"))
    bsha = fr["boxes"]["b0_blend_sha256"]
    out["1g.base-is-B0"] = R_("no-worse", base.r.get("blend_sha256"), base.r.get("blend_sha256") == bsha,
                              f"--base is the frozen B0 ({bsha[:12]})")
    # 1h
    for k, v in topology_rows(topo, fr, run, base).items():
        out[k] = R_(v.get("kind", "no-worse"), v.get("value"), v["pass"], v.get("rule", ""), v.get("why"), v.get("status"))
    # 1i deferrals
    D = fr["defer"]["rows"]
    d1 = d1_values(run)
    for key in ("lamp", "plate", "band"):
        c, b = d1[key], D["D-1"][key]
        ok = c["n"] == b["n"] and c["n"] > 0 and c["p95"] <= b["p95"] + 1.0 and c["max"] <= b["max"] + 1.0
        out[f"D-1 {key}"] = R_("no-worse", {"p95": c["p95"], "max": c["max"], "n": c["n"], "B0": [b["p95"], b["max"], b["n"]]},
                               ok, "p95, max <= B0 + 1 px at the same homologous stations (count equal)")
    d2 = d2_values(run); worst, miss = 0.0, []
    for k, tr_ in D["D-2"]["values"].items():
        for t, zb in tr_.items():
            zc_ = d2.get(k, {}).get(t)
            if zc_ is None:
                miss.append(f"{k} {t}")
            else:
                worst = max(worst, abs(zc_ - zb))
    out["D-2"] = R_("no-worse", {"max_drift": worst, "missing": miss}, not miss and worst <= 0.05,
                    "outer lamp tier transitions z within 0.05 of B0 at |y| 19.5-22.0, both sides")
    if views is None:
        out["D-3"] = R_("no-worse", None, False, "", "no views report for the candidate (--views-cand)", "NOT JUDGED")
    else:
        import viewscmp as VC
        rv = {k: v for k, v in VC.rows(views).items() if k.startswith("photo-side/")}; bad = {}
        for k, (p95, mx) in D["D-3"]["rows"].items():
            c = rv.get(k)
            if c is None or c[0] > p95 + 1e-9 or c[1] > mx + 1e-9:
                bad[k] = c
        out["D-3"] = R_("no-worse", {"rows": {k: rv.get(k) for k in D["D-3"]["rows"]}, "worse": bad}, not bad,
                        "photo-side outline pairs (views report) p95/max not above B0")
    sl = side_lamp(run)
    out["D-4"] = R_("no-worse", sl and sl["mid_offset_px"], sl is not None and abs(sl["mid_offset_px"]) <= abs(D["D-4"]["value"]) + 1.0,
                    f"side lamp return midpoint offset |.| <= B0 {D['D-4']['value']:.1f} + 1 px")
    s5 = strip_straight(run)
    out["D-5"] = R_("no-worse", s5, s5 is not None and s5["max_dev_px"] <= D["D-5"]["max_dev_px"] + 1.0,
                    f"rubbing strip top residual max <= B0 {D['D-5']['max_dev_px']:.2f} + 1 px (1 mm ~ 17 px)")
    trr, why = crease_trace(fr, "photo-rear-right", mapping)
    d6 = d6_value(run, S, trr) if trr is not None else None
    out["D-6"] = R_("no-worse", d6, d6 is not None and abs(d6["value"]) <= abs(D["D-6"]["value"]) + 1.0,
                    f"lamp-top-to-crease offset error |.| <= B0 {abs(D['D-6']['value']):.1f} + 1 px (OPEN, not worsened)",
                    None if trr is not None else why)
    # Item 4/5 target rows (the before values)
    lu = lamp_u(run)
    for e in ("inner", "outer"):
        v = lu and lu[e]
        ok = v is not None and None not in v and float(np.percentile(np.abs(v), 95)) <= 7.39 and max(map(abs, v)) <= 14.78
        out[f"4.lamp-u {e}"] = R_("target", v, ok, "rear-right lamp u edge at 15/30/50/70/85 %: p95 <= 7.39, max <= 14.78 px")
    out["4.side-width"] = R_("target", sl, sl is not None and abs(sl["width_px"] - 74) <= 7.82,
                             "photo-side return width 74 +- 7.82 px")
    pr = pipe_rows(run); prb = pipe_rows(base)
    out["5.pipe land"] = R_("target", pr and pr["land_min"], pr is not None and pr["land_min"] >= 0.46,
                            "flat land on the max-x plane >= 0.46")
    pid = pr is not None and abs(pr["centre_recess"] - 0.61) <= 0.05 and pr["recess_object"] == "Tailpipe core" and \
        [s_ for _, s_ in pr["pipes"]] == ["L"]
    out["5.pipe identity"] = R_("no-worse", pr and {k: pr[k] for k in ("centre_recess", "recess_object", "pipes", "tip_x", "ring_radii")},
                                pid, "recessed centre 0.61 +- 0.05 behind the tip on Tailpipe core; one pipe, left")
    fl = flap_rows(run)
    out["5.flap step"] = R_("target", {k: fl[k] for k in ("step_max", "step_at")}, fl["step_max"] <= 0.15,
                            "section step <= 0.15 over the flap patch plus 3 mm below (0.05 grid)")
    gd, gw = fl["groove_depth"], fl["groove_width"]
    out["5.flap groove"] = R_("target", {"depth": gd, "width": gw, "bins": fl["azimuth_bins"]},
                              gd is not None and 0.30 <= gd[0] and gd[1] <= 0.33 and 0.38 <= gw[0] and gw[1] <= 0.42,
                              "groove depth 0.30-0.33, width 0.38-0.42 over all azimuths")
    ow = owner_rows(run)["owner-rear-quarter-R"]
    out["5.flap notch"] = R_("target", ow["value"], not ow["fault_shown"],
                             "owner-rear-quarter-R: no black or strip-ID pixel within 3 mm below the flap centre")
    if run.r.get("packet") and base.r.get("packet"):
        packet_rows(run, base, fr, out, topo, synth={"crease": synth_crease, **(synth_packet or {})})
    return out


# ---- packet (c6 Items 2+3): the bounded exceptions and the gates of dispute 1-4 and Item 3

E7B = {"L lower optic": (10.75, 11.0), "R lower optic": (14.75, 14.75)}   # dispute3 s3 named stations (|y|), +-0.01
E7C = {"photo-rear-right": ([("Boot lid tail panel", "Tail shut strip")], 2, 2),
       "owner-rear": ([("Boot lid tail panel", "Tail shut strip")], 4, 2),
       "photo-rear-left": ([("L lower optic", "Tail lamp bridge")], 1, 2),
       "photo-side": ([("R rolled rear quarter", "Rear bumper cover"), ("L rolled rear quarter", "Rear bumper cover")], 1, 2),
       "owner-rear-quarter-R": ([("R rolled rear quarter", "Rear groove web")], 3, 1)}   # (named pairs, cap px, longest run)
REPLACED = {"1d.a R": "E7a 1d.a", "1g.xor": "E7c 1g.xor", "1g.non-roster": "1g.non-roster (E7b)",
            "1g.equal-hash": "1g.equal-hash (E7b)", "D-3": "D-3 bounded",
            "1c.photo-rear-left silhouette_corner no-worse": "1c rear-left corner bounded",
            "1c.photo-rear-right silhouette_quarter no-worse": "1c rear-right quarter bounded",
            "1b.turn-width": "3.turn-width"}
STITCH_MIN = 0.12 * 1.0200238726   # Item 3: 0.12 design in finished mm
SHADE_CAP = 2.5


def RB(value, ok, rule, why=None):
    """A named, bounded exception (OPEN in REVIEW.md with its measured value): passes only inside its ruled cap."""
    return {"kind": "bounded", "value": value, "pass": bool(ok), "status": "OPEN, bounded" if ok else "FAIL", "rule": rule,
            "why": why}


def RG(value, ok, rule, why=None, status=None):
    st = status or ("PASS" if ok else "FAIL")
    return {"kind": "gate", "value": value, "pass": bool(ok) and st == "PASS", "status": st, "rule": rule, "why": why}


def e7c_row(A, B, M):
    """A, B: candidate and B0 name images per camera; M: frozen masks. Every XOR pixel outside the masks must flip
    between the camera's named pair, touch that pair's boundary (4-adjacent), and lie in a run no longer than allowed."""
    from scipy import ndimage
    out, ok = {}, True
    for cam in ID_CAMS:
        a, b = A[cam], B[cam]
        if a.shape != b.shape:
            out[cam] = {"px": -1}; ok = False; continue
        X = (a != b) & ~M[cam]
        pairs, cap, run_max = E7C.get(cam, ([], 0, 0))
        named = [set(p) for p in pairs]
        lab, n = ndimage.label(X)
        runs = np.bincount(lab.ravel())[1:].tolist() if n else []
        bad = []
        H, W = a.shape
        for c in range(1, n + 1):
            pix = list(zip(*np.nonzero(lab == c)))
            prs = {frozenset((a[y, x], b[y, x])) for y, x in pix}
            q = next((q for q in named if prs == {frozenset(q)}), None)
            nb = set()
            if q is not None:
                for y, x in pix:   # the run must touch the pair's B0 boundary: a B0 pixel of the other label 4-adjacent
                    nb |= {b[yy, xx] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
                           if 0 <= yy < H and 0 <= xx < W and not X[yy, xx]}
            if q is None or not all((set(q) - {b[y, x]}) <= nb for y, x in pix):
                y, x = pix[0]; bad.append([int(y), int(x), sorted(map(str, {a[y, x], b[y, x]})), len(pix)])
        px = int(X.sum())
        c_ok = px <= cap and not bad and all(r <= run_max for r in runs)
        out[cam] = {"px": px, "cap": cap, "runs": runs, "run_max": run_max, "off_pair": bad[:5], "n_off_pair": len(bad)}
        ok &= c_ok
    return out, ok


def e7b_row(run, base):
    out, ok = {}, True
    for n, (y0, y1) in E7B.items():
        k = f"E7b {n}"
        if k not in run.p or k not in base.p or run.p[k].shape != base.p[k].shape:
            out[n] = "vertex correspondence missing"; ok = False; continue
        Xc, Xb = run.p[k], base.p[k]; d = np.linalg.norm(Xc - Xb, axis=1); ay = np.abs(Xb[:, 1])
        st = (ay >= y0 - 0.01) & (ay <= y1 + 0.01)
        zn = ~st & (ay >= y0 - 0.3) & (ay <= y1 + 0.3)
        el = ~st & ~zn
        v = {"station_max": float(d[st].max()) if st.any() else 0.0, "zone_max": float(d[zn].max()) if zn.any() else 0.0,
             "elsewhere_max": float(d[el].max()) if el.any() else 0.0, "n_station_moved": int((d[st] > 1e-4).sum()),
             "n_zone_moved": int((d[zn] > 1e-4).sum())}
        if v["elsewhere_max"] > 1e-4:
            i = np.flatnonzero(el)[np.argmax(d[el])]; v["elsewhere_at"] = Xb[i].round(3).tolist()
        out[n] = v
        ok &= v["station_max"] <= 0.002 and v["zone_max"] <= 5e-4 and v["elsewhere_max"] <= 1e-4
    return out, ok


def seat_rows(run, base):
    rows = {}
    Sc, Sb = run.r["packet"]["seats"], base.r["packet"]["seats"]
    need = sorted({k for k, v in Sb.items() if v["tris"] > 0} | {f"{s} lower optic.001 | {s} tail corner under lid" for s in "RL"})
    got = {k: Sc.get(k, {}).get("tris", 0) for k in need}
    rows["1h.seats (a) pairs"] = RG({"pairs": got, "B0": {k: Sb.get(k, {}).get("tris", 0) for k in need}},
                                    all(v >= 12 for v in got.values()),
                                    "every B0 seat pair plus lower optic.001 / tail corner, >= 12 tris each, both sides (dispute3 a)")
    tot = lambda S, s, t: sum(v["tris"] for k, v in S.items() if k.split(" | ")[0] == f"{s} {t}")
    tt = {f"{s} {t}": [tot(Sc, s, t), tot(Sb, s, t)] for s in "RL" for t in OUTER}
    cap = {"smoked lamp lens": 629, "upper optic.001": 94, "lower optic.001": 148}
    rows["1h.seats (b) tier totals"] = RG(tt, all(tt[f"{s} {t}"][0] >= cap[t] for s in "RL" for t in OUTER),
                                          "tier seat-tri totals >= 629 / 94 / 148 (smoked / upper / lower), both sides "
                                          "[candidate, B0]")
    lf = {k: [v.get("lifted", 0), v.get("lifted_max")] for k, v in Sc.items() if v.get("lifted")}
    stm = max([v.get("seat_tri_vert_max") or 0.0 for v in Sc.values()] or [0.0])
    rows["1h.seats (c) on host"] = RG({"lifted": lf, "seat_tri_vert_max": stm}, not lf,
                                      "no lifted seat vertex: a vertex inside a seat patch (all neighbours seated) at "
                                      "0.002 < d <= 0.02 from its host (dispute3 c, 0.002)")
    rc, rb = run.r["packet"]["tier_radius"], base.r["packet"]["tier_radius"]
    rr = {n: [v["realised_p90"], rb.get(n, {}).get("realised_p90")] for n, v in rc.items()}
    rows["1h.seats (d) radius"] = RG(rr, all(v[0] <= 0.009 for v in rr.values()),
                                     "realised outer-tier radius p90 (raw vertex to nearest evaluated vertex, as in "
                                     "dispute3-t10) <= 0.009 [candidate, B0]")
    pr = lambda s: {k[2:].replace(f" | {s} ", " | ") for k, v in Sc.items() if k.startswith(f"{s} ") and v["tris"] > 0}
    rows["1h.seats mirror"] = RG({"R_only": sorted(pr("R") - pr("L")), "L_only": sorted(pr("L") - pr("R")),
                                  "counts": {k: v["tris"] for k, v in Sc.items() if v["tris"]}}, pr("R") == pr("L"),
                                 "the same seat-pair set on both sides (counts recorded)")
    return rows


def _nscope(n, A, tr):
    x, y, z = A[:, 0], A[:, 1], A[:, 2]; nx, ny, nz = A[:, 3], A[:, 4], A[:, 5]
    sg = 1 if n.startswith("R ") else (-1 if n.startswith("L ") else 0)
    band = 0.05 + tr
    if "quarter" in n:
        return (sg * ny > 0.5) & (np.abs(nx) < 0.5) & ((x < x.min() + band) | (x > x.max() - band)) & (z > 19) & (z < 32)
    if n == "Boot lid tail panel":
        return ((nz > 0.5) | (nx > 0.5)) & (np.abs(y) > np.abs(y).max() - band)
    return (sg * ny > 0.5) | (nz > 0.5) | (nx > 0.5)


def _nouter(n, N):
    nx, ny, nz = N[:, 0], N[:, 1], N[:, 2]
    sg = 1 if n.startswith("R ") else (-1 if n.startswith("L ") else 0)
    if "quarter" in n:
        return (sg * ny > 0.5) & (np.abs(nx) < 0.5)
    if n == "Boot lid tail panel":
        return (nz > 0.5) | (nx > 0.5)
    return (sg * ny > 0.5) | (nz > 0.5) | (nx > 0.5)


STRICT_SHARP = ("Boot lid tail panel", "R rolled rear quarter", "L rolled rear quarter")


def normals_rows(run, base):
    """dispute4 s2: corner split normals within 12 deg of the face normal on the outer faces of the first/last column
    (quarters, rolled quarters), the lid slab's y-end rows and the tail corners, except at sharp edges; a sharp edge on
    those faces is legal only at a dihedral above 30 deg (sharp edges B0 already has at the same place are B0's)."""
    worst, legal, ok1, ok2 = {}, {}, True, True
    for n, inf in run.r["packet"]["normals"].items():
        A = run.p[f"nrm {n}"]; tr = inf["tool_radius"]
        sc = _nscope(n, A, tr) & (A[:, 6] > 1e-6) & (A[:, 9] >= tr)
        j = sc & (A[:, 8] < 0.5)
        if j.any():
            i = np.flatnonzero(j)[np.argmax(A[j, 7])]
            worst[n] = {"max_deg": round(float(A[i, 7]), 2), "at": A[i, :3].round(2).tolist(), "face_n": A[i, 3:6].round(2).tolist(),
                        "judged": int(j.sum()), "n_over_12": int((A[j, 7] > 12).sum()),
                        "all_incl_sharp_max": round(float(A[sc, 7].max()), 2)}
            ok1 &= A[i, 7] <= 12.0
        else:
            worst[n] = {"max_deg": None, "judged": 0, "in_scope": int(sc.sum()),
                        "all_incl_sharp_max": round(float(A[sc, 7].max()), 2) if sc.any() else None}
        S = run.p[f"sharp {n}"]
        if len(S):
            # an edge is in scope when one of its ends is a judged corner's vertex (end column / end row band)
            band = 0.05 + tr; x, y, z = S[:, 0], S[:, 1], S[:, 2]
            xe0, xe1 = np.minimum(S[:, 10], S[:, 13]), np.maximum(S[:, 10], S[:, 13])
            ye = np.maximum(np.abs(S[:, 11]), np.abs(S[:, 14]))
            if "quarter" in n:
                reg = ((xe0 < A[:, 0].min() + band) | (xe1 > A[:, 0].max() - band)) & (z > 19) & (z < 32)
            elif n == "Boot lid tail panel":
                reg = ye > np.abs(A[:, 1]).max() - band
            else:
                reg = np.ones(len(S), bool)
            low = reg & _nouter(n, S[:, 4:7]) & _nouter(n, S[:, 7:10]) & (S[:, 3] <= 30.0)
            Sb = base.p.get(f"sharp {n}", np.zeros((0, 16)))
            new = []
            for k in np.flatnonzero(low):
                if not len(Sb) or np.linalg.norm(Sb[:, :3] - S[k, :3], axis=1).min() > 0.01:
                    new.append([*S[k, :3].round(3).tolist(), round(float(S[k, 3]), 1)])
            strict = n in STRICT_SHARP
            # the post-bake rule covers the whole writer: every outer edge, not only the end band
            lw = (_nouter(n, S[:, 4:7]) | _nouter(n, S[:, 7:10])) & (S[:, 3] <= 30.0)
            allk = [[*S[k, :3].round(3).tolist(), round(float(S[k, 3]), 1)] for k in np.flatnonzero(lw)]
            legal[n] = {"sharp_le_30_on_outer": int(low.sum()), "not_in_B0": len(new), "whole_writer_le_30": len(allk),
                        "rule": "0 at <= 30 deg (dispute5 P2)" if strict else "none new against B0",
                        "at": (allk if strict else new)[:4]}
            ok2 &= (not allk) if strict else (not new)
    return {"1h.normals": RG(worst, ok1, "every judged corner split normal <= 12 deg from its face normal (outer faces "
                                         "of the end columns / lid y-end rows / tail corners; bevel faces and sharp-edge "
                                         "corners excluded)"),
            "1h.normals sharp-legality": RG(legal, ok2, "dispute5 P2: 0 sharp edges at a dihedral <= 30 deg on the lid and "
                                                       "the rolled quarters (the post-bake sharp rule); on the other writers none "
                                                       "that B0 does not already have (midpoint within 0.01)")}


def _shade_depth(im, ids, p, q):
    res = []
    for axis in (0, 1):
        a = ids if axis == 1 else ids.T; g = im if axis == 1 else im.T
        L, R = a[:, :-1], a[:, 1:]
        m = ((L == p) & (R == q)) | ((L == q) & (R == p))
        for r, c in zip(*np.nonzero(m)):
            if c - 5 < 0 or c + 7 > a.shape[1]:
                continue
            w = g[r, c - 5:c + 7]; core = g[r, c - 1:c + 3]; md = np.median(w)
            res.append(max(core.max() - md, md - core.min()))
    return np.array(res)


def shade_rows(run, base, imgs=None):
    """dispute4 s2 1h.shade-line: line depth (8-bit grey; peak of the 4 px across the boundary against the median of
    +-6 px) on the 50 % Workbench studio MATERIAL render, per flush seam of the c6 rewritten writers (same material,
    in contact <= 0.002 on B0 or the candidate), median over the seam's boundary pixels, at the three cameras."""
    from PIL import Image
    con = set()
    for r_ in (run, base):
        con |= {tuple(k.split(" | ")) for k, v in r_.r["packet"].get("contacts", {}).items() if v["verts"] >= 5}
    seams = sorted({tuple(sorted(c)) for c in con if (c[0] in WRITERS or c[1] in WRITERS) and
                    run.mat.get(c[0]) == run.mat.get(c[1])})
    ix = {n: i + 1 for i, n in enumerate(run.body)}
    val, ok, nseen = {}, True, 0
    for cam in SHADE_LINE_CAMS:
        im = imgs[cam] if imgs and cam in imgs else np.asarray(Image.open(run.d / f"mat_{cam}.png").convert("L")).astype(float)
        ids = run.ids(cam)[::2, ::2][:im.shape[0], :im.shape[1]]
        for p, q in seams:
            if p not in ix or q not in ix:
                continue
            d = _shade_depth(im, ids, ix[p], ix[q])
            if len(d) >= 20:
                md = float(np.median(d)); nseen += 1
                val[f"{cam}: {p} / {q}"] = {"median": md, "p90": float(np.percentile(d, 90)), "n": int(len(d))}
                ok &= md <= SHADE_CAP
    if not nseen:
        return {"1h.shade-line": RG(None, False, "", "no seam boundary visible", "NOT JUDGED")}
    return {"1h.shade-line": RG(val, ok, f"seam line depth median <= {SHADE_CAP} grey levels at photo-rear-left, "
                                         "photo-rear-right, owner-rear-quarter-R")}


def roll_start(sec):
    """B0's roll start on a section: the tangent station where the roll leaves the deck (th rises linearly with arc
    length on a constant-radius roll; th 5-30 fitted and extrapolated back to the deck angle)."""
    th, L, P = sec["th"], sec["L"], sec["P"]
    l20 = L[sec["j20"]]; dk = (L > l20 - 3) & (L < l20 - 0.5)
    if dk.sum() < 5:
        return None
    thd = float(np.median(th[dk]))
    m = (th > 5) & (th < 30) & (L > l20 - 1.5) & (L < L[sec["j70"]])
    if m.sum() < 3:
        return None
    k, c0 = np.polyfit(L[m], th[m], 1)
    return float(np.interp((thd - c0) / k, L, P[:, 0]))


def wedge_angle(sec):
    P, L = sec["P"], sec["L"]
    l20, l70 = L[sec["j20"]], L[sec["j70"] + 1]
    dk = (L > l20 - 3.0) & (L < l20 - 0.5); fc = (L > l70 + 0.5) & (L < l70 + 3.0)
    if dk.sum() < 3 or fc.sum() < 3:
        return None
    a, _ = np.polyfit(P[dk, 0], P[dk, 2], 1); c, _ = np.polyfit(P[fc, 2], P[fc, 0], 1)
    td = np.array([1.0, a]) / math.hypot(1, a); tf = -np.array([c, 1.0]) / math.hypot(c, 1)
    return float(math.degrees(math.acos(np.clip(-td @ tf, -1, 1))))


def stitch_value(Q, links, P45, thr=STITCH_MIN):
    """Coincident stations on a lid section: pairs closer than thr whose path along the section chain (stations linked
    through shared faces) is longer than their distance + thr, or on different chains (overlapping strips). Within
    1.5 of the crease P45. Returns (min distance of such a pair or None, n pairs, n stations in the zone)."""
    if len(Q) < 2:
        return None, 0, 0
    zone = np.linalg.norm(Q[:, [0, 2]] - np.array([P45[0], P45[2]]), axis=1) <= 1.5
    adj = {i: [] for i in range(len(Q))}
    for a, b in links:
        w = float(np.linalg.norm(Q[a] - Q[b])); adj[a].append((b, w)); adj[b].append((a, w))
    import heapq
    zi = np.flatnonzero(zone); dmin, npair = None, 0
    for i in zi:
        near = [j for j in zi if j > i and np.linalg.norm(Q[i] - Q[j]) < thr]
        if not near:
            continue
        dist = {i: 0.0}; h = [(0.0, i)]; lim = 3 * thr
        while h:
            dd, u = heapq.heappop(h)
            if dd > dist.get(u, np.inf) or dd > lim:
                continue
            for v, w in adj[u]:
                if dd + w < dist.get(v, np.inf):
                    dist[v] = dd + w; heapq.heappush(h, (dd + w, v))
        for j in near:
            e = float(np.linalg.norm(Q[i] - Q[j]))
            if dist.get(j, np.inf) > e + thr:
                npair += 1; dmin = e if dmin is None else min(dmin, e)
    return dmin, npair, int(zone.sum())


def stock2d(P, N, poly):
    """2D stock: from each outer point P (x, z) along -N to the nearest crossing of the closed section polygon."""
    out = []
    A, B = poly, np.roll(poly, -1, 0)
    for p, n in zip(P, N):
        d = -n; best = np.inf
        for a, b in zip(A, B):
            e = b - a; den = d[0] * (-e[1]) - d[1] * (-e[0])
            if abs(den) < 1e-12:
                continue
            r = a - p; t = (r[0] * (-e[1]) - r[1] * (-e[0])) / den; u = (d[0] * r[1] - d[1] * r[0]) / den
            if t > 1e-6 and 0 <= u <= 1:
                best = min(best, t)
        out.append(best)
    return np.array(out)


def item3_rows(run, base, S, Sb, synth=None):
    synth = synth or {}
    rows = {}
    d45 = {str(y): (float(S[y]["P45"][2] - Sb[y]["P45"][2]) if S[y]["ok"] and Sb[y]["ok"] else None) for y in TURN_Y}
    rows["3.P45"] = RG(d45, all(v is not None and abs(v) <= 0.05 for v in d45.values()),
                       "lid 45 deg crossing z = B0's P45 +- 0.05 at y 0, +-12, +-20, +-22 (D4)")
    worst, nb, nb2, ncov, nfull, at, dn, rs, covat = 0.0, 0, 0, 0, 0, None, None, {}, []
    for y in CREASE_Y:
        if not Sb[y]["ok"]:
            continue
        xr = roll_start(Sb[y]); rs[str(y)] = xr
        if xr is None:
            continue
        a, b = run.p[f"crease {y}"], base.p[f"crease {y}"]
        if y in synth.get("drop_ray", {}):   # control: one cand ray made a miss
            a = a.copy(); a[synth["drop_ray"][y], 1:] = np.nan
        ha, hb = np.isfinite(a[:, 1]), np.isfinite(b[:, 1])
        # a ray is forward when either blend's hit lies forward of B0's roll start (two-way); full coverage = both hit
        fwd = ((hb & (b[:, 1] < xr)) | (ha & (a[:, 1] < xr)))
        full = fwd & ha & hb; ncov += int((fwd & ~(ha & hb)).sum()); nfull += int(full.sum())
        fs = a[ha & hb, 0]
        for i in np.flatnonzero(fwd & ~(ha & hb)):
            q = b[i, 1:4] if hb[i] else a[i, 1:4]
            # section edge = an end of the full-coverage run along the section
            de = float(min(abs(a[i, 0] - fs.min()), abs(a[i, 0] - fs.max()))) if len(fs) else np.inf
            covat.append({"y": y, "s": round(float(a[i, 0]), 4), "at": np.round(q, 3).tolist(),
                          "hit": "B0 only" if hb[i] else "cand only", "edge_dist": round(de, 4)})
        d = np.full(len(a), np.inf); d[ha & hb] = np.abs(a[ha & hb, 1:4] - b[ha & hb, 1:4]).max(1)
        nb += int((full & (d > 1e-5)).sum()); nb2 += int((full & (d > 2e-4)).sum())
        if full.any() and d[full].max() > worst:
            i = np.flatnonzero(full)[np.argmax(d[full])]; worst = float(d[i]); at = b[i, 1:4].round(3).tolist()
            dn = float(np.linalg.norm(a[i, 1:4] - b[i, 1:4]))
    rows["3.deck-forward"] = RB({"max": worst, "at": at, "max_norm_at_worst": dn, "rays_over_1e-5": nb, "rays_over_2e-4": nb2,
                                 "full_coverage_rays": nfull, "coverage_mismatch_rays": ncov, "coverage_mismatch_at": covat[:8],
                                 "roll_start_x": {k: rs[k] for k in ("0.0", "12.0", "20.0", "22.0") if k in rs}},
                                worst <= 2e-4 and nfull > 0,
                                "dispute5 P4 (named tessellation exception, OPEN bounded): forward of B0's RR 2.2 roll start, "
                                "two-way deviation from B0 <= 2e-4 on full-coverage rays (every section); rays hit in one "
                                "blend only are recorded, not judged, only while dispute6 Q3 holds (<= 2, each within 0.05 of "
                                "a section edge, a mirror pair, 3.kerf PASS); any other excluded ray fails")
    a = run.p["crease 0.0"]; m = np.isfinite(a[:, 1]) & (a[:, 3] > 30.0)
    z70 = float(np.interp(70.0, *[v[np.argsort(a[m, 1])] for v in (a[m, 1], a[m, 3])])) if m.sum() > 2 else None
    b_ = base.p["crease 0.0"]; mb = np.isfinite(b_[:, 1]) & (b_[:, 3] > 30.0)
    z70b = float(np.interp(70.0, *[v[np.argsort(b_[mb, 1])] for v in (b_[mb, 1], b_[mb, 3])]))
    rows["3.x70"] = RG({"z": z70, "B0": z70b}, z70 is not None and z70 <= 31.39 + 0.05 + 1e-9,
                       "lid surface at x 70, y 0 <= 31.39 + 0.05 (D4)")
    tw = {str(y): (S[y]["turn"] if S[y]["ok"] else None) for y in TURN_Y}
    rows["3.turn-width"] = RG(tw, all(v is not None and 0.35 <= v <= 0.75 for v in tw.values()),
                              "20->70 deg arc length 0.35-0.75 at y 0, +-12, +-20, +-22 (gate; c5 and B0 fail it)")
    wd = {str(y): (wedge_angle(S[y]) if S[y]["ok"] else None) for y in TURN_Y}
    rows["3.wedge"] = RG(wd, all(v is not None and v >= 60.0 for v in wd.values()),
                         "included deck/face wedge angle >= 60 deg on every section (Item 3)")
    st = {}
    for y in TURN_Y:
        if y in synth.get("stock", {}):
            st[str(y)] = synth["stock"][y]; continue
        arr = run.p.get(f"stock {y}")
        arr = arr[~np.isnan(arr)] if arr is not None else np.zeros(0)
        st[str(y)] = float(arr.min()) if len(arr) else None   # inf (no back face hit) fails
    rows["3.stock"] = RG(st, all(v is not None and np.isfinite(v) and v >= 0.45 for v in st.values()),
                         "lid stock behind the crease along the inward section normal (th 10-80) >= 0.45")
    kf = {}
    for side in "RL":
        vals = []
        for r_ in (run, base):
            K = r_.p.get(f"kerf {side}"); g = []
            if K is None:
                vals.append(None); continue
            for row in K:
                nm = [r_.body[int(i)] if i >= 0 else "" for i in row[:, 3]]
                li = [j for j, n in enumerate(nm) if n == "Boot lid tail panel"]
                qi = [j for j, n in enumerate(nm) if n == f"{side} rolled rear quarter"]
                if li and qi and qi[0] > li[-1]:
                    g.append(float(abs(row[qi[0], 1]) - abs(row[li[-1], 1])))
            vals.append(min(g) if g else None)
        kf[side] = {"min": vals[0], "B0": vals[1]}
    rows["3.kerf"] = RG(kf, all(v["min"] is not None and v["B0"] is not None and v["min"] >= max(v["B0"] - 0.01, 0.32)
                                for v in kf.values()),
                        "closed-study shut kerf: y gap last lid hit -> first rolled-quarter hit along the crease rays, "
                        "running rows s -1..1; >= B0 - 0.01 and >= 0.32")
    df = rows["3.deck-forward"]; v = df["value"]; C = v["coverage_mismatch_at"]
    mir = (len(C) == 2 and abs(C[0]["y"] + C[1]["y"]) < 1e-9 and C[0]["y"] != 0 and abs(C[0]["s"] - C[1]["s"]) <= 0.002
           and C[0]["hit"] == C[1]["hit"]
           and abs(C[0]["at"][0] - C[1]["at"][0]) <= 0.005 and abs(C[0]["at"][2] - C[1]["at"][2]) <= 0.005
           and abs(C[0]["at"][1] + C[1]["at"][1]) <= 0.005)
    q3 = {"n": v["coverage_mismatch_rays"], "all_within_0.05_of_edge": all(c["edge_dist"] <= 0.05 for c in C),
          "mirror_pair": bool(mir) if C else None, "kerf_pass": rows["3.kerf"]["pass"]}
    q3["ok"] = v["coverage_mismatch_rays"] == 0 or (v["coverage_mismatch_rays"] <= 2 and q3["all_within_0.05_of_edge"]
                                                     and bool(mir) and q3["kerf_pass"])
    v["dispute6_Q3"] = q3
    if not q3["ok"]:
        df["pass"] = False; df["status"] = "FAIL"
    sp = {}
    for y in TURN_Y:
        Q, lk = synth.get("stations", {}).get(y) or (run.p.get(f"stations {y}"), run.p.get(f"stlinks {y}"))
        if Q is None or lk is None or not S[y]["ok"]:
            sp[str(y)] = None; continue
        dmin, npair, nz = stitch_value(Q, lk, S[y]["P45"])
        sp[str(y)] = {"coincident_min": dmin, "pairs": npair, "stations": nz}
    rows["3.stitch"] = RG(sp, all(v is not None and v["stations"] > 0 and v["pairs"] == 0 for v in sp.values()),
                          f"no coincident stations (closer than 0.12 design = {STITCH_MIN:.4f} but further apart along "
                          "the section chain, or on another strip) within 1.5 of the crease")
    return rows


def packet_rows(run, base, fr, out, topo=None, synth=None):
    """The packet rows on top of the Item 1 rows. The rows a ruled bound replaces become kind 'replaced'."""
    synth = synth or {}
    S = crease_all(run, synth.get("crease")); Sb = crease_all(base)
    pk = {}
    res = synth.get("residual", {})   # control: px (mm for D-3) added to a bounded row's p95
    p95 = lambda v, k: None if v is None or v.get("p95") is None else v["p95"] + res.get(k, 0.0)
    for side in "RL":
        v = out[f"1d.d {side}"]["value"]
        rs = [r for r in v["rises"]]
        pk[f"1d.d {side} bounded"] = RB({"max_slope": v["max_slope"], "rises": rs},
                                        v["max_slope"] is not None and v["max_slope"] <= 0.28 and len(rs) <= 1 and
                                        all(len(r) > 2 and r[2] <= 0.01 for r in rs),
                                        "slope <= 0.28; <= 1 rise of <= 0.01 (D3 / dispute2)")
        v = out[f"1d.h {side}"]["value"]
        xs = [float(x) for x in v["sections_over_1"]]
        pk[f"1d.h {side} bounded"] = RB(v, v["max"] is not None and v["max"] <= 2 and all(64.0 <= x <= 69.0 for x in xs)
                                        and out[f"1d.h {side}"]["value"]["max"] is not None,
                                        "<= 2 sign changes, confined to x 64-69 (D3)")
        v = out[f"1d.f {side}"]["value"]; rg = v.get("regions", {})
        w, z5, re_ = rg.get("tr_window", (None,))[0], rg.get("x66_69_z_le_30.5", (None,))[0], rg.get("rest", (None,))[0]
        pk[f"1d.f {side} TR window"] = RB({"tr_window": rg.get("tr_window"), "x66_69_z_le_30.5": rg.get("x66_69_z_le_30.5"),
                                           "rest": rg.get("rest"), "outside": rg.get("outside"), "z30_x58_to_62": v["z30_x58_to_62"]},
                                          w is not None and w <= 1.25 and z5 is not None and z5 <= 0.41 and re_ is not None and re_ <= 0.35,
                                          "D1 + dispute5 P3: step <= 1.25 in x 66-69, z > 30.5 (TR window); <= 0.41 in x 66-69, "
                                          "z <= 30.5 (low window, OPEN bounded); <= 0.35 everywhere else in x 54-69, z 27-31")
    for cam, cap in (("photo-rear-right", 55.1), ("photo-rear-left", 82.5)):
        v = out[f"1b.contour {cam}"]["value"]
        q = p95(v, f"1b.contour {cam}")
        pk[f"1b.contour {cam} bounded"] = RB(v and {"p95": q, "max": v.get("max")}, q is not None and q <= cap,
                                             f"D6 deferral, dispute2 cap: p95 <= {cap} px (max recorded)")
    v = out["D-3"]
    if v["status"] == "NOT JUDGED":
        pk["D-3 bounded"] = RB(None, False, "", v["why"]); pk["D-3 bounded"]["status"] = "NOT JUDGED"
    else:
        rws = v["value"]["rows"]; ol = rws.get("photo-side/outline")
        if ol is not None and "D-3" in res:
            ol = [ol[0] + res["D-3"], *ol[1:]]
        oth = {k: c for k, c in v["value"]["worse"].items() if k != "photo-side/outline"}
        pk["D-3 bounded"] = RB({"outline": ol, "other_rows_worse": oth},
                               ol is not None and ol[0] <= 2.4105 + 1e-9 and ol[1] <= 3.1102 + 1e-9 and not oth,
                               "side outline p95 <= 2.4105, max <= 3.1102 (dispute2); the other photo-side rows <= B0")
    for k, nm, cap in (("1c.photo-rear-left silhouette_corner", "1c rear-left corner bounded", 100.3),
                       ("1c.photo-rear-right silhouette_quarter", "1c rear-right quarter bounded", 11.4)):
        v = out.get(k, {}).get("value"); vb = out.get(f"{k} no-worse", {}).get("value") or {}
        q = p95(v, nm)
        pk[nm] = RB(v and {"p95": q, "max": v.get("max"), "B0_p95": vb.get("B0_p95"), "B0_max": vb.get("B0_max")},
                    q is not None and q <= cap,
                    f"dispute2: p95 <= {cap} px (replaces B0 + 1 px; max not ruled, recorded)")
    v = out["D-6"]["value"]
    pk["D-6 bounded"] = RB(v and v.get("value"), v is not None and abs(v["value"]) <= 4.61, "D4: |D-6| <= 4.61 px")
    v = synth.get("e7a") or out["1d.a R"]["value"]; c56 = v["x56_crossings"]
    pk["E7a 1d.a"] = RB(v, v["forward_max_diff"] <= 2e-4 and len(c56) == 1 and abs(c56[0] - 32.07) <= 0.01,
                        "E7a: R x <= 57.08 unchanged <= 2.0e-4 (L stays <= 1e-5 in 1d.a L); x56 crossing 32.07 +- 0.01")
    e7, ok7 = e7b_row(run, base)
    pk["E7b lower optics"] = RB(e7, ok7, "dispute3 s3: at the named station <= 0.002, within 0.3 <= 5e-4, elsewhere <= 1e-4")
    # 1g with the E7b exemption: the lower optics' mesh hash is governed by E7b; every other key stays hash-equal
    Hc, Hb = run.r["hashes"], base.r["hashes"]
    keys = ("transform", "materials", "visibility", "modifiers", "mesh")
    ex = set(E7B)
    dif = lambda n: n not in Hc or n not in Hb or any(Hc[n].get(k) != Hb[n].get(k) for k in keys if not (n in ex and k == "mesh"))
    nr = sorted(n for n in set(Hc) | set(Hb) if n not in ROSTER and dif(n))
    pk["1g.non-roster (E7b)"] = RB({"changed": nr[:30], "n": len(nr), "exempt_mesh": sorted(ex)}, not nr and ok7,
                                   "every non-roster object hash-equal to B0; R/L lower optic mesh under E7b only")
    eq = [n for n in EQUAL_HASH if dif(n)]
    pk["1g.equal-hash (E7b)"] = RB({"changed": eq, "exempt_mesh": sorted(ex)}, not eq and ok7,
                                   "the named objects hash-equal; R/L lower optic mesh under E7b only")
    M, err = frozen_masks(fr)
    if err:
        pk["E7c 1g.xor"] = RB(None, False, "", err)
    else:
        A = synth.get("names") or {c: run.names_img(c) for c in ID_CAMS}
        v, ok = e7c_row(A, {c: base.names_img(c) for c in ID_CAMS}, M)
        pk["E7c 1g.xor"] = RB(v, ok, "E7c / dispute3 s2: XOR px only on the named pair, 4-adjacent to it, runs <= 2 px "
                                     "(owner-rear-quarter-R isolated singles); caps 2 / 4 / 1 / 1 / 3, others 0")
    v = out["1e.unmatched R"]["value"]
    pk["D8 1e.unmatched R"] = RB(v, out["1e.unmatched R"]["pass"] and v["unmatched_branches"] == 0,
                                 "D8 recess recorded OPEN; dispute2 s1: R 0 new recess now")
    pk.update(seat_rows(run, base))
    pk.update(normals_rows(run, base))
    pk.update(shade_rows(run, base, synth.get("shade")))
    pk.update(item3_rows(run, base, S, Sb, synth.get("item3")))
    for k, by in REPLACED.items():
        if k in out:
            out[k] = dict(out[k], kind="replaced", why=f"replaced by the ruled row '{by}'")
    out.update(pk)
    return out


def judge(rows, base_rows=None):
    """RESULT: every no-worse row passes, every packet gate and bounded exception passes inside its ruled cap, and no
    target row that passes on B0 fails here."""
    bad = [k for k, v in rows.items() if v["kind"] in ("no-worse", "gate", "bounded") and not v["pass"]]
    if base_rows:
        bad += [k for k, v in rows.items() if v["kind"] == "target" and base_rows.get(k, {}).get("pass") and not v["pass"]]
    return not bad, bad



# ---- freeze


def freeze(base, topo_base, views_base):
    """Write the frozen references from B0. The traces file is written once and never rewritten (its coverage hashes
    are checked instead); boxes, masks and deferrals are rewritten only from the frozen B0 blend."""
    if not TRACES.exists():
        TRACES.write_text(json.dumps(trace_lines(), indent=1) + "\n")
    else:
        t = json.loads(TRACES.read_text())
        for v in t["traces"].values():
            for n, l in v["lines"].items():
                if jhash({"pts": l["pts"], "photo": sha(REF / "photos" / v["image"])}) != l["coverage"]:
                    raise SystemExit(f"rear.py --freeze: frozen trace {n} coverage mismatch; refusing to refreeze")
    M = make_masks(base); mp = REF / "c6-masks.npz"
    np.savez_compressed(mp, **M)
    tb = json.loads(Path(topo_base).read_text())["rows"]
    H = base.r["hashes"]
    boxes = {"_doc": "c6 Item 1g frozen boxes and scope (rear.py --freeze, from B0). Boxes are finished-mm world [lo, hi] "
                     "with the objects each item may move; masks are the box projections at every ID camera (3 px dilation), "
                     "made from B0 and the boxes, never from a candidate.",
             "b0_blend_sha256": base.r["blend_sha256"],
             "boxes": {k: {"lo": lo, "hi": hi, "owners": own} for k, (lo, hi, own) in ITEM_BOXES.items()},
             "roster": ROSTER, "writers": WRITERS, "conditional_writers": COND_WRITERS,
             "equal_hash": {n: H[n] for n in EQUAL_HASH},
             "masks": {"file": mp.name, "sha256": sha(mp), "cameras": ID_CAMS, "dilate_px": 3},
             "topology_b0": {n: {k: v[k] for k in ("multi", "collapsed", "tiny", "open", "flipped", "triangles")}
                             for n, v in tb.items()}}
    boxes["self_hash"] = jhash(boxes); BOXES.write_text(json.dumps(boxes, indent=1) + "\n")
    fr = load_frozen(); S = crease_all(base)
    d1 = d1_values(base); d2 = d2_values(base); sl = side_lamp(base); s5 = strip_straight(base)
    tr, why = crease_trace(fr, "photo-rear-right")
    d6 = d6_value(base, S, tr) if tr is not None else None
    import viewscmp as VC
    d3 = {k: [v[0], v[1]] for k, v in VC.rows(json.loads(Path(views_base).read_text())).items() if k.startswith("photo-side/")}
    rows = {"D-1": {k: {**{m: d1[k][m] for m in ("p95", "max", "n")}, "stations_u": D1_ST[k], "signed": d1[k]["signed"],
                        "coverage": f"{d1[k]['n']} edges at photo-rear-right"} for k in d1},
            "D-2": {"values": d2, "tolerance": 0.05, "coverage": f"|y| {LAMP_Y}, both sides, z step 0.005"},
            "D-3": {"rows": d3, "source": str(views_base), "coverage": f"{len(d3)} photo-side rows"},
            "D-4": {"value": sl["mid_offset_px"], "detail": sl, "coverage": "photo-side L lamp, trace v range"},
            "D-5": {"max_dev_px": s5["max_dev_px"], "p95": s5["p95"], "n": s5["n"], "coverage": "rear-right strip top u 100-720"},
            "D-6": {"value": d6["value"] if d6 else None, "detail": d6, "status": "OPEN, not worsened",
                    "coverage": "rear-right, inner end of the outer R lamp"}}
    for k, v in rows.items():
        v["hash"] = jhash(v)
    DEFER.write_text(json.dumps({"_doc": "c6 Item 1i deferral rows on B0 (rear.py --freeze); each may not worsen; a missing "
                                         "or empty row is a FAIL.", "b0_blend_sha256": base.r["blend_sha256"], "rows": rows},
                                indent=1, default=float) + "\n")


# ---- controls


def mut_controls():
    """(name, mutations, rows that must FAIL, save) on B0."""
    OUT_N = [f"{s} {t}" for s in "RL" for t in OUTER]
    corner = "w = np.clip((np.abs(X[:,1])-15)/10,0,1)*np.clip((X[:,0]-62)/8,0,1); X[:,1] += np.sign(X[:,1])*({})*w"
    shoulder = ("w = np.clip((X[:,2]-27)/2,0,1)*np.clip((X[:,0]-45)/5,0,1)*np.clip((72-X[:,0])/2,0,1)"
                "*np.clip((np.abs(X[:,1])-15)/5,0,1); X[:,1] += np.sign(X[:,1])*({})*w")
    rear = [[55.0, -40.0, -5.0], [80.0, 40.0, 60.0]]
    k = 150.0 / 150.5
    bake = [[k, 0, 0, -k * 0.25], [0, k, 0, 0], [0, 0, k, 0], [0, 0, 0, 1]]
    c1 = [f"1c.{c} silhouette_corner no-worse" for c in ("photo-rear-right", "photo-rear-left")]
    c2 = [f"1c.{c} silhouette_shoulder no-worse" for c in ("photo-rear-right", "photo-rear-left")]
    spur = lambda sg: {"op": "delete_faces_box", "names": r"^(?!Lid side shut web)", "box": [[70.0, min(sg * 18.4, sg * 20.4), 21.7],
                                                                      [73.0, max(sg * 18.4, sg * 20.4), 22.3]]}
    return [
        ("1c corner -1.5 (inward, bumper centre fixed)", [{"op": "vfunc", "names": ".*", "bbox": rear, "code": corner.format(-1.5)}], c1, False),
        ("1c corner +1.5 (outward, bumper centre fixed)", [{"op": "vfunc", "names": ".*", "bbox": rear, "code": corner.format(1.5)}], c1, False),
        ("1c shoulder -0.80 (deflate)", [{"op": "vfunc", "names": ".*", "bbox": rear, "code": shoulder.format(-0.8)}], c2, False),
        ("1c shoulder +0.80 direction check (dispute5 P6: must lower p95 on both cameras)", [{"op": "vfunc", "names": ".*", "bbox": rear, "code": shoulder.format(0.8)}], c2, False),
        ("1e one-sided 0.60 x 2.0 spur (R)", [spur(1)], ["1e.unmatched R", "D8 1e.unmatched R"], False),
        ("1e the same spur on both sides", [spur(1), spur(-1)], ["1e.unmatched R", "1e.unmatched L"], False),
        ("1e bilateral +0.60 widening (outer lamp and tail corner out 0.60, both sides)",
         [{"op": "move", "names": [n for n in OUT_N if n[0] == "R"] + ["R tail corner under lid"], "vec": [0, 0.6, 0]},
          {"op": "move", "names": [n for n in OUT_N if n[0] == "L"] + ["L tail corner under lid"], "vec": [0, -0.6, 0]}],
         ["1e.path-width-depth R", "1e.path-width-depth L"], False),
        ("1e backer -0.40 x", [{"op": "move", "names": BACKER, "vec": [-0.4, 0, 0]}], ["1e.path-width-depth R", "1e.path-width-depth L"], False),
        ("1g rolled quarter hidden bumper-seat stock +0.10 (z < 18.3)", [{"op": "vfunc", "names": ["R rolled rear quarter"],
                                                                        "code": "m = X[:,2] < 18.3; X[m,1] += 0.10"}], ["1g.roster"], False),
        ("1g hidden rear floor move 0.10", [{"op": "move", "names": ["Rear floor pan"], "vec": [0, 0, 0.10]}], ["1g.non-roster", "1g.non-roster (E7b)"], False),
        ("1g bumper extreme +0.50 before the bake", [{"op": "vfunc", "names": r"^Rear bumper", "code": "m = X[:,0] > 74.0; X[m,0] += 0.5"},
                                                     {"op": "affine", "A": bake},
                                                     {"op": "props", "set": {"antares_scale": 1.0200238726 * k, "antares_shift_x": -1.5017904 * k - k * 0.25}}],
         ["1g.bake"], False),
        ("1h watertight optic disconnected from its seat (R upper optic.001 moved 0.10)", [{"op": "move", "names": ["R upper optic.001"],
                                                                                          "vec": [0.0577, 0.0577, 0.0577]}], ["1h.seats"], False),
        ("1h injected collapsed triangle (Rear plate blank)", [{"op": "add_degenerate", "name": "Rear plate blank"}], ["1h.others-no-grow"], True),
        ("D-2 outer lamps +0.50 up", [{"op": "move", "names": OUT_N, "vec": [0, 0, 0.5]}], ["D-2"], False),
        ("D-5 1 mm wave on the rubbing strip", [{"op": "vfunc", "names": ["Rear bumper rubbing strip"],
                                                 "code": "X[:,2] += 0.5*np.sin(2*np.pi*X[:,1]/16.0)"}], ["D-5"], False),
    ]


def run_topology(blend, d):
    d.mkdir(parents=True, exist_ok=True)
    p = subprocess.run([sys.executable, str(HERE / "topology.py"), str(blend), str(d), "--baseline",
                        str(REF / "topology_baseline_c6.json")], capture_output=True, text=True)
    (d.parent / f"{d.name}.log").write_text(p.stdout + p.stderr)
    f = d / "topology.json"
    return json.loads(f.read_text()) if f.exists() else None


def controls(base, fr, outd, job0, b0_blend, c5=None, c5_topo=None, reuse=False, cand=None, cand_blend=None, evid=None,
             cand_kw=None):
    from concurrent.futures import ThreadPoolExecutor
    res = []

    def add(name, rows, want, expect="FAIL", note=None, any_=False):
        got = {k: (rows[k]["status"] if k in rows else "MISSING") for k in want}
        if expect == "FAIL":
            ok = (any if any_ else all)(k in rows and not rows[k]["pass"] for k in want)
            # a control that fails only because the row is NOT JUDGED proves nothing
            if any(k in rows and rows[k]["status"] == "NOT JUDGED" for k in want):
                ok = False; note = (note or "") + " (row NOT JUDGED: the control is not resolved)"
        else:
            ok = all(k in rows and rows[k]["pass"] for k in want)
        res.append({"control": name, "rows": got, "expected": expect, "ok": bool(ok), "note": note,
                    "values": {k: rows[k]["value"] for k in want if k in rows}})
        print(f"CONTROL {name}: {got} -> {'as required' if ok else 'NOT AS REQUIRED'}")
    # mutation controls (parallel Blender workers on B0)
    jobs = mut_controls()

    def go(i, j):
        name, mut, want, save = j; d = outd / "controls" / f"c{i:02d}"
        job = dict(job0, mut=mut)
        if save:
            job["save"] = str(d / "mutated.blend")
        if reuse and (d / "result.json").exists() and (d / "job.json").exists():
            old = json.loads((d / "job.json").read_text()); old.pop("out", None)
            if old == json.loads(json.dumps(job)):
                return d
        blender(b0_blend, job, d)
        return d
    with ThreadPoolExecutor(4) as ex:
        dirs = list(ex.map(lambda a: go(*a), enumerate(jobs)))
    for (name, mut, want, save), d in zip(jobs, dirs):
        r = Run(d); topo = run_topology(d / "mutated.blend", d / "topo") if save else None
        rr_ = rows_all(r, base, fr, topo=topo)
        note = None
        if name.startswith("1c"):   # the 1c gate is both cameras' rows together: the control must fail the gate
            note = "gate = both cameras; " + "; ".join(f"{k.split()[0][3:]} p95 {rr_[k]['value']['p95']:.1f} vs B0 "
                                                       f"{rr_[k]['value']['B0_p95']:.1f} px" for k in want)
        if "direction check" in name:
            low = all(rr_[k]["value"]["p95"] < rr_[k]["value"]["B0_p95"] for k in want)
            add(name, {k: dict(rr_[k], **{"pass": low}) for k in want}, want, "PASS", note=note + " (PASS = p95 below B0's)")
            continue
        add(name, rr_, want, note=note, any_=name.startswith("1c"))
    B = rows_all(base, base, fr)
    # 1c resolution: a synthetic silhouette lying on the photo trace must PASS; the same moved +-0.80 and +-1.5 mm
    # (in px at the camera's scale, along the trace normal) must FAIL. This shows the rows can see the controls even
    # where B0's own misfit is larger than the control.
    from PIL import Image, ImageDraw
    T = fr["traces"]["traces"]
    for cam in ("photo-rear-right", "photo-rear-left"):
        H, W = base.ids(cam).shape
        for n in ("silhouette_shoulder", "silhouette_corner"):
            pts = T[cam]["lines"][n]["pts"]; P = resample(pts, 0.5)
            t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; nrm = np.column_stack([-t[:, 1], t[:, 0]])
            cp = caps(load_cam(cam), float(np.linalg.norm(np.array(load_cam(cam)["location"]) - np.array([60.0, 0, 25.0]))))
            for mm in (0.0, 0.8, -0.8, 1.5, -1.5):
                Q = P + nrm * mm / cp["mm_per_px"]
                im = Image.new("L", (W, H), 0); ImageDraw.Draw(im).line([tuple(q) for q in Q], fill=1, width=1)
                o = outline_row(base, cam, pts, edge=np.asarray(im).astype(bool))
                add(f"1c synthetic {n} at {cam} moved {mm:+.1f} mm ({mm / cp['mm_per_px']:+.1f} px)",
                    {"1c": R_("target", {"p95": o.get("p95"), "max": o.get("max"), "caps": [cp["p95"], cp["max"]]}, o["pass"], "")},
                    ["1c"], "PASS" if mm == 0 else "FAIL")
    # 1a identity
    S = crease_all(base)
    for cam in ("photo-rear-right", "photo-rear-left"):
        r = identity_row(base, fr, cam, S, model_line="lid lower edge (band / lamp-top shut)")
        add(f"1a crease mapped to the lamp-top shut ({cam})", {"1a.identity": R_("no-worse", r.get("value"), r["pass"], "", r.get("why"))},
            ["1a.identity"])
    mp = {k: v for k, v in fr["traces"]["map"].items() if k != "photo-rear-right/deck_face_crease"}
    mp["photo-rear-right/tail_band_top"] = {"model": "deck_face_crease"}
    add("1a band trace mapped to the crease", rows_all(base, base, fr, mapping=mp), ["1a.identity photo-rear-right"])
    mp = {k: v for k, v in fr["traces"]["map"].items() if not k.startswith("photo-rear-right/")}
    rr = rows_all(base, base, fr, mapping=mp)
    ok = rr["1a.identity photo-rear-right"]["status"] == "NOT JUDGED" and rr["1a.identity photo-left" if False else "1a.identity photo-rear-left"]["pass"]
    res.append({"control": "1a right trace missing, the left silently used", "rows": {k: rr[k]["status"] for k in
                ("1a.identity photo-rear-right", "1b.contour photo-rear-right", "1b.straightness", "D-6")},
                "expected": "REFUSED (NOT JUDGED, counted FAIL)", "ok": bool(ok and not rr["1b.contour photo-rear-right"]["pass"]
                                                                          and not rr["D-6"]["pass"]),
                "note": rr["1a.identity photo-rear-right"]["why"], "values": {}})
    print(f"CONTROL right trace missing: {res[-1]['rows']} -> {'as required' if res[-1]['ok'] else 'NOT AS REQUIRED'}")
    # 1b synthetic corners on the B0 sections
    for shape, size, expect in (("razor", None, "FAIL"), ("chamfer", 0.8, "FAIL"), ("arc", 0.70, "PASS")):
        syn = {y: synth_profile(S[y], y, shape, size) for y in TURN_Y}
        r = rows_all(base, base, fr, synth_crease=syn)
        add(f"1b {shape}{'' if size is None else f' {size}'} on the B0 deck/face lines", r, ["1b.turn-width", "3.turn-width"], expect,
            note=f"turn widths {r['1b.turn-width']['value']}")
    # 1b 1.5 mm centre bow, against a reference that passes: the model crease set to the photo trace's own sag
    cam = load_cam("photo-rear-right")
    S2 = {y: dict(v) for y, v in S.items()}
    for y in CREASE_Y:
        if S2[y]["ok"] and abs(y) <= 18:
            S2[y]["P45"] = S2[y]["P45"] + np.array([0, 0, -1.5 * (1 - (y / 18.0) ** 2)])
    tr, _ = crease_trace(fr, "photo-rear-right")
    st0, st1 = straight_row(base, tr, S), straight_row(base, tr, S2)
    add("1b lid-straightness 1.5 mm centre bow", {"1b.straightness": R_("target", st1, st1.get("pass", False), "")},
        ["1b.straightness"], note=f"B0 {st0.get('value')} px, bowed {st1.get('value')} px, cap {st0.get('cap')}"
        + ("" if st0.get("pass") else "; B0 already fails this row, so the bow is judged by the increase")
        + f"; increase {None if st1.get('value') is None else st1['value'] - st0['value']:.2f} px")
    if not st0.get("pass"):
        res[-1]["ok"] = bool(st1.get("value") is not None and st1["value"] - st0["value"] > st0["cap"])
    # 1d synthetic quarters
    clean = {**synth_quarter(base, "R"), **synth_quarter(base, "L"), **synth_seam(base, "R"), **synth_seam(base, "L")}
    qrows = lambda over: {k: R_("target", v["value"], v["pass"], v.get("rule", "")) for k, v in
                          quarter_rows(PRun(base, over), base).items() if not v.get("info")}
    want = [f"1d.{c} {s}" for c in "bcdfghi" for s in "RL"] + ["1d.e L"]
    add("1d clean synthetic quarter (design-like; must PASS)", qrows(clean), want, "PASS")
    add("1d chatter-only synthetic (1 um ripple, < 2 deg; must PASS)",
        qrows({**clean, **synth_quarter(base, "R", "chatter"), **synth_quarter(base, "L", "chatter")}),
        [f"1d.{c} {s}" for c in "ch" for s in "RL"], "PASS")
    add("1d extra roots straddling z 30.9 at x 68.13 (L)", qrows({**clean, **synth_quarter(base, "L", "extra_roots")}), ["1d.e L"])
    add("1d / D3: injected second 45 deg root 0.2 below the root at x 68.13 (L)", qrows({**clean, **synth_quarter(base, "L", "second_root")}), ["1d.e L"])
    add("1d secondary 45 deg crossing at x 62 (z 27)", qrows({**clean, **synth_quarter(base, "R", "secondary")}), ["1d.c R"])
    add("1d +0.60 bump on the 0.30 tumblehome (x 61, z 24.5)", qrows({**clean, **synth_quarter(base, "R", "bump")}), ["1d.g R"])
    add("1d seam 0.10 step", qrows({**clean, **synth_seam(base, "R", "step")}), ["1d.i R"])
    add("1d seam 3 deg mismatch", qrows({**clean, **synth_seam(base, "R", "angle")}), ["1d.i R"])
    # 1g mask regenerated from the candidate
    # the masks regenerated from a candidate that changed things outside the boxes (the bumper-extreme bake run): the frozen
    # masks grown by that candidate's own ID differences, so its XOR would read 0 if the gate accepted them
    fake = outd / "controls" / "regenerated-masks.npz"; fake.parent.mkdir(parents=True, exist_ok=True)
    Mf, _ = frozen_masks(fr); cd = next(d for d, (n, *_) in zip(dirs, jobs) if n.startswith("1g bumper extreme"))
    rc_ = Run(cd)
    np.savez_compressed(fake, **{k: Mf[k] | (rc_.names_img(k) != base.names_img(k)) for k in Mf})
    fr2 = json.loads(json.dumps({k: v for k, v in fr.items() if k == "boxes"})); fr2["boxes"]["masks"]["file"] = str(fake)
    fr3 = dict(fr, boxes=fr2["boxes"])
    add("1g mask regenerated from the candidate (bumper-extreme bake run, masks grown by its own XOR)",
        {k: R_("no-worse", v["value"], v["pass"], v["rule"], v.get("why")) for k, v in regress_rows(rc_, base, fr3).items()},
        ["1g.xor"])
    # c5-based controls
    if c5 is not None:
        rc = rows_all(c5, base, fr, topo=c5_topo)
        x68 = rc["1d.c L"]["value"]["failing_sections"]
        add("1d c5 (x 68 multi-root)", rc, ["1d.c L"], note=f"failing sections {sorted(x68)}")
        add("1h c5 lid posed as rewritten (12 collapsed, 2 tiny)", rc, ["1h.writer Boot lid tail panel"],
            note=str(rc.get("1h.writer Boot lid tail panel", {}).get("value")))
    if cand is not None and cand_blend and cand.r.get("packet") and base.r.get("packet"):
        packet_controls(add, base, fr, outd, job0, b0_blend, cand, cand_blend, evid or {}, B, reuse,
                        rows_all(c5, base, fr, topo=c5_topo) if c5 is not None else None, cand_kw)
    return res, B


# ---- packet controls (c6 Items 2+3: dispute 1-4 and Item 3)


def geometry_equal_row(run, ref, name):
    """dispute4 s1: evaluated vertex positions and topology hash-equal per object (normals may differ)."""
    Hc, Hr = run.r["hashes"], ref.r["hashes"]
    dif = sorted(n for n in set(Hc) | set(Hr) if n not in Hc or n not in Hr or
                 any(Hc[n].get(k) != Hr[n].get(k) for k in ("mesh", "transform")))
    # the modifier count is recorded, not judged: a normals-only modifier (sharp marks) leaves the geometry hash-equal
    mdf = sorted(n for n in set(Hc) & set(Hr) if Hc[n].get("modifiers") != Hr[n].get("modifiers"))
    nm = sum(1 for n in Hc if "mesh" in Hc[n])
    return RG({"differs": dif[:20], "n": len(dif), "objects": len(Hc), "mesh_objects": nm, "modifier_count_differs": mdf},
              not dif,
              f"evaluated positions + topology (and transforms) hash-equal to {name}, per object (dispute4 s1)")


def _e7c_edit(A, B, M, cam, op, pair=None, k=1):
    """Synthetic E7c control images: flip k fresh isolated B0 boundary pixels of `pair` ('add'), make a 2 px run next to
    an existing XOR pixel ('run'), or swap one existing XOR pixel for a flip on an unnamed pair ('unnamed')."""
    a, b = A[cam].copy(), B[cam]; X = (a != b) & ~M[cam]; H, W = a.shape
    nbr = lambda y, x: [(yy, xx) for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)) if 0 <= yy < H and 0 <= xx < W]
    near = lambda y, x: any(X[yy, xx] for yy in range(y - 2, y + 3) for xx in range(x - 2, x + 3) if 0 <= yy < H and 0 <= xx < W)
    if op == "run":
        y, x = map(int, np.argwhere(X)[0])
        for yy, xx in nbr(y, x):
            if not X[yy, xx] and not M[cam][yy, xx] and b[yy, xx] in pair and any(b[p] in pair and b[p] != b[yy, xx] for p in nbr(yy, xx)):
                o = next(b[p] for p in nbr(yy, xx) if b[p] in pair and b[p] != b[yy, xx]); a[yy, xx] = o
                ys = [tuple(p) for p in np.argwhere(X) if tuple(p) != (y, x)]
                if ys:   # keep the count: revert another pixel
                    a[ys[0]] = b[ys[0]]
                return A | {cam: a}, f"run at {(y, x)}+{(yy, xx)}"
        return None, "no run site"
    if op == "unnamed":
        ys = np.argwhere(X)
        if len(ys):
            a[tuple(ys[0])] = b[tuple(ys[0])]
        named = {frozenset(p) for p in E7C.get(cam, ([], 0, 0))[0]}
    done = 0
    for y, x in np.argwhere(~X & ~M[cam]):
        y, x = int(y), int(x)
        if near(y, x) or b[y, x] in ("", None):
            continue
        for p in nbr(y, x):
            o = b[p]
            if o == b[y, x] or o in ("", None) or M[cam][p]:
                continue
            pr = frozenset((b[y, x], o))
            if (op == "add" and pr == frozenset(pair)) or (op == "unnamed" and pr not in named and "" not in pr):
                a[y, x] = o; X[y, x] = True; done += 1
                break
        if done >= k:
            return A | {cam: a}, f"{done} px"
    return None, f"only {done} sites"


def _at_bump(v):
    """the 'outside' worst step is the bump's own (x 59.5-64.5, z 30) and over the 0.35 cap"""
    return v[1] is not None and v[0] > 0.35 and 59.5 <= v[1][0] <= 64.5 and abs(v[1][1] - 30.0) < 0.01


def _in_low(v):
    """the low-window component is over its 0.41 bound and located in x 66-69, z <= 30.5"""
    return v[1] is not None and v[0] > 0.41 and 66.0 <= v[1][0] <= 69.0 and v[1][1] <= 30.5


RETIRED = [
    {"control": "1d.f / D1: -0.60 dent at (67.5, z 31) inside the TR window",
     "reason": "dispute5 P5: ill-posed - the station sits on the TR corner's own fall-off, so the 2 mm inward step cannot "
               "exceed ~0.66 < the 1.25 cap (read 0.626 on T10d); replaced by the -0.60 dent at (68.9, z 31)"},
    {"control": "1c shoulder +0.80 (inflate) as a negative",
     "reason": "dispute5 P6: +0.80 moves the shoulder toward the photograph (rear-right p95 34.0 on B0 -> 30.7), so it cannot "
               "fail; kept as the direction check (must lower p95), the -0.80 deflation is the negative"},
    {"control": "1d.f / dispute5 P3: -0.20 dent at (67, 27) in the low window",
     "reason": "dispute6 Q1: ill-posed - the dent sits on the step's own from-station and lowers the step (read 0.3976 <= "
               "0.41); replaced by the -0.20 dent at (68.9, 27) (0.518)"},
    {"control": "1h / dispute5 P1-P2: B0 with a lid end mark removed at the 90 deg end-to-underside corner",
     "reason": "dispute6 Q2: cannot be built (B0's lid has no sharp mark above 30 deg) and its corners (end / underside faces, "
               "in the shut gap) are out of the dispute4 s2 scope; replaced by clearing the end-to-tail marks on T10e (49.38 deg)"},
]


def packet_controls(add, base, fr, outd, job0, b0_blend, cand, cand_blend, evid, B, reuse, c5rows=None, cand_kw=None):
    from concurrent.futures import ThreadPoolExecutor
    cand_kw = cand_kw or {}
    CR = rows_all(cand, base, fr, **cand_kw)
    ROUT = [f"R {t}" for t in OUTER]
    lid = ["Boot lid tail panel"]
    near = "i = np.argmin(np.linalg.norm(X[:,1:] - np.array([{y}, {z}]), axis=1)); X[i,2] += {d}"
    neary = "i = np.argmin(np.abs(X[:,1] - ({y}))); X[i,2] += {d}"
    dent = ("m = X[:,1] > 0; d = np.hypot(X[:,0]-{x}, X[:,2]-{z}); w = np.clip(1-d/0.8, 0, 1)*m; X[:,1] += ({a})*w")
    quarters = r"^R (rolled )?rear quarter$"
    # (name, blend tag, mutations, rows that must FAIL, check on the values or None, note)
    J = [
        ("1h.normals: B0 L rolled quarter first column smoothed to a 90 deg cap (no sharp)", "b0",
         [{"op": "smooth_column_normals", "name": "L rolled rear quarter", "band": 0.05}], ["1h.normals"], None),
        ("1h.normals: B0 sharp mark on a dihedral < 30 deg (false crease)", "b0",
         [{"op": "mark_sharp_low_dihedral", "name": "L rolled rear quarter", "lo": 2.0, "hi": 25.0}], ["1h.normals sharp-legality"], None),
        ("1h.seats (a): T10d L lower optic.001 / L tail corner seat faces deleted", "cand",
         [{"op": "delete_seat_faces", "name": "L lower optic.001", "host": "L tail corner under lid"}], ["1h.seats (a) pairs"], None),
        ("1h.seats (c): T10d one interior R smoked lens seat vertex lifted 0.005 off R lower optic.001", "cand",
         [{"op": "move_seat_vertex", "name": "R smoked lamp lens", "host": "R lower optic.001", "dist": 0.005}], ["1h.seats (c) on host"], None),
        ("1h.seats (d): T10d R outer tiers Tool radius 0.02", "cand",
         [{"op": "modifier_set", "names": ROUT, "modifier": "Tool radius", "set": {"width": 0.02}}], ["1h.seats (d) radius"], None),
        ("E7b: T10d 0.01 move at the L station (y -10.93, z 21.09)", "cand",
         [{"op": "vfunc", "names": ["L lower optic"], "code": near.format(y=-10.93, z=21.09, d=0.01)}], ["E7b lower optics"], None),
        ("E7b: T10d second station moved 0.002 (R lower optic, y 18)", "cand",
         [{"op": "vfunc", "names": ["R lower optic"], "code": neary.format(y=18.0, d=0.002)}], ["E7b lower optics"], None),
        ("E7b: T10d 2e-4 outside the 0.3 zone (L lower optic, y -13)", "cand",
         [{"op": "vfunc", "names": ["L lower optic"], "code": neary.format(y=-13.0, d=2e-4)}], ["E7b lower optics"], None),
        ("3.P45 / D4: T10d lid crease lowered 0.46 (opposite sign of T7)", "cand",
         [{"op": "vfunc", "names": lid, "code": "w = np.clip((X[:,0]-69.0)/0.3, 0, 1); X[:,2] -= 0.46*w"}], ["3.P45"], None),
        ("3.deck-forward / D4: T10d deck +0.05 forward of the roll start (x < 67, z > 30)", "cand",
         [{"op": "vfunc", "names": lid, "code": "m = (X[:,0] < 67.0) & (X[:,2] > 30.0); X[m,2] += 0.05"}], ["3.deck-forward"],
         lambda r: r["3.deck-forward"]["value"]["max"] >= 0.04),
        ("3.kerf: T10d lid y-ends widened 0.12 into the shut", "cand",
         [{"op": "vfunc", "names": lid, "code": "m = np.abs(X[:,1]) > 21.0; X[m,1] += np.sign(X[m,1])*0.12"}], ["3.kerf"], None),
        ("1d.f / D1 + dispute5 P5: cand -0.60 dent at (68.9, z 31) in the TR window", "cand",
         [{"op": "vfunc", "names": quarters, "code": dent.format(x=68.9, z=31.0, a=-0.6), "may_be_empty": True}], ["1d.f R TR window"],
         lambda r: r["1d.f R TR window"]["value"]["tr_window"][0] > 1.25),
        ("1d.f / D1: T10d +0.6 bump at x 62, z 30", "cand",
         [{"op": "vfunc", "names": quarters, "code": dent.format(x=62.0, z=30.0, a=0.6), "may_be_empty": True}], ["1d.f R TR window"],
         lambda r: _at_bump(r["1d.f R TR window"]["value"]["outside"])),
        ("1d.f / D1: T10d -0.6 bump at x 62, z 30", "cand",
         [{"op": "vfunc", "names": quarters, "code": dent.format(x=62.0, z=30.0, a=-0.6), "may_be_empty": True}], ["1d.f R TR window"],
         lambda r: _at_bump(r["1d.f R TR window"]["value"]["rest"])),
        ("1d.f / dispute6 Q1 (P3): cand -0.20 dent at (68.9, 27), the low window's minimum station", "cand",
         [{"op": "vfunc", "names": quarters, "code": dent.format(x=68.9, z=27.0, a=-0.2), "may_be_empty": True}], ["1d.f R TR window"],
         lambda r: _in_low(r["1d.f R TR window"]["value"]["x66_69_z_le_30.5"])),
        ("3.deck-forward / dispute5 P4: cand lid +5e-4 uniform z offset forward of the roll start (x < 68.7)", "cand",
         [{"op": "vfunc", "names": lid, "code": "m = X[:,0] < 68.7; X[m,2] += 5e-4"}], ["3.deck-forward"],
         lambda r: r["3.deck-forward"]["value"]["max"] >= 4e-4),
        ("1h / dispute6 Q2 (P1-P2): cand lid R end-to-tail marks cleared (the T10d fault site)", "cand",
         [{"op": "clear_end_marks", "name": "Boot lid tail panel", "side": 1, "pair": [[0, 1, 0], [1, 0, 0]]}], ["1h.normals"], None),
        ("1h / dispute5 (sanity, must PASS): cand lid pre-WN modifiers baked, no mark cleared", "cand",
         [{"op": "clear_end_marks", "name": "Boot lid tail panel", "pair": []}], ["1h.normals", "1h.normals sharp-legality"], None, "PASS"),
    ]
    blends = {"b0": b0_blend, "cand": cand_blend}

    def go(i, j):
        name, tag, mut, *_ = j; d = outd / "controls" / f"p{i:02d}"
        job = dict(job0, mut=mut)
        if reuse and (d / "result.json").exists() and (d / "job.json").exists():
            old = json.loads((d / "job.json").read_text()); old.pop("out", None)
            if old == json.loads(json.dumps(job)) and json.loads((d / "result.json").read_text()).get("blend_sha256") == sha(blends[tag]):
                return d, None
        try:
            blender(blends[tag], job, d)
            return d, None
        except BaseException as e:   # a control that cannot be built is reported, never passed
            return d, f"{type(e).__name__}: {e}"[:300]
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(lambda a: go(*a), enumerate(J)))
    for (name, tag, mut, want, chk, *ex_), (d, err) in zip(J, got):
        expect = ex_[0] if ex_ else "FAIL"
        if err:
            add(name, {k: R_("gate", None, False, "", err, "NOT JUDGED") for k in want}, want, expect, note="control not built: " + err)
            continue
        r = rows_all(Run(d), base, fr)
        note = None
        if chk is not None:
            ok = bool(chk(r)); note = ("resolved by its own value" if ok else "row already fails on T10d and the control value "
                                       "does not show the fault") + f": {short({k: r[k]['value'] for k in want}, 300)}"
            if not ok:
                r = {k: dict(r[k], **{"pass": True}) for k in want}   # not resolved: counted NOT AS REQUIRED
        if name.startswith("1h.normals: B0 L rolled") and "1h.shade-line" in r:   # recorded, not a ruled control
            note = (note or "") + "shade-line on this control (not ruled): " + short(r["1h.shade-line"]["value"], 400)
        add(name, r, want, expect, note=note)
    # evidence builds
    def ev_run(tp):
        tag, p = tp; d = outd / "evidence" / tag
        if not ((d / "result.json").exists() and json.loads((d / "result.json").read_text()).get("blend_sha256") == sha(p)
                and json.loads((d / "job.json").read_text()).get("packet")):
            blender(p, dict(job0), d)
        return tag, Run(d)
    with ThreadPoolExecutor(4) as ex:
        ev = dict(ex.map(ev_run, evid.items()))
    E = {t: rows_all(r, base, fr) for t, r in ev.items()}
    if "t10c" in E:
        add("evidence T10c: 1h.normals", E["t10c"], ["1h.normals"])
        add("evidence T10c: 1h.shade-line", E["t10c"], ["1h.shade-line"])
    if "t10d" in E:
        add("evidence T10d (dispute5 P1): 1h.normals", E["t10d"], ["1h.normals"],
            note=short(E["t10d"]["1h.normals"]["value"].get("Boot lid tail panel"), 200))
        add("evidence T10d (dispute5 P2): 1h.normals sharp-legality", E["t10d"], ["1h.normals sharp-legality"],
            note=short(E["t10d"]["1h.normals sharp-legality"]["value"].get("Boot lid tail panel"), 200))
    if "t10b" in E:
        add("evidence T10b: 1h.seats (a)", E["t10b"], ["1h.seats (a) pairs"])
        if "t10c" in ev:
            g = geometry_equal_row(ev["t10b"], ev["t10c"], "T10c")
            add("evidence T10b geometry against T10c (must differ)", {"geom": g}, ["geom"])
    if "t7" in E:
        add("evidence T7 (P45 +0.46): 3.P45", E["t7"], ["3.P45"])
        add("evidence T7: D-6 bounded (8.10)", E["t7"], ["D-6 bounded"])
    if "d_tape40" in E:
        add("evidence TAPE x0.40: 1d.c", E["d_tape40"], ["1d.c R", "1d.c L"], any_=True)
        add("evidence TAPE x0.40: 1d.g", E["d_tape40"], ["1d.g R", "1d.g L"], any_=True)
    if c5rows is not None:
        add("c5 (RR 2.244): 3.turn-width", c5rows, ["3.turn-width"])
    add("B0: 3.turn-width", B, ["3.turn-width"])
    add("B0 on 1d.d / 1d.e / 1d.h (D3)", B, ["1d.d R bounded", "1d.h R bounded", "1d.e L"])
    v = B["1d.f R TR window"]["value"]["x66_69_z_le_30.5"]
    rB = {"1d.f R TR window": dict(B["1d.f R TR window"], **{"pass": not _in_low(v)})}
    add("B0 on the 1d.f low window (dispute5 P3)", rB, ["1d.f R TR window"], note=f"low window {short(v)} (judged on that component)")
    # synthetic: full camera residual on each bounded px row (dispute2 s1)
    mmpx = caps(load_cam("photo-side"), float(np.linalg.norm(np.array(load_cam("photo-side")["location"]) - np.array([0.0, 0, 25.0]))))["mm_per_px"]
    for k, px, row in (("1b.contour photo-rear-left", 15.93, "1b.contour photo-rear-left bounded"),
                       ("1b.contour photo-rear-right", 7.39, "1b.contour photo-rear-right bounded"),
                       ("1c rear-left corner bounded", 15.93, "1c rear-left corner bounded"),
                       ("1c rear-right quarter bounded", 7.39, "1c rear-right quarter bounded"),
                       ("D-3", 7.82 * mmpx, "D-3 bounded")):
        r = rows_all(cand, base, fr, synth_packet={"residual": {k: px}}, **cand_kw)
        add(f"full residual on T10d {k} (+{px:.4g}{' mm = 7.82 px' if k == 'D-3' else ' px'})", r, [row])
    v = dict(CR["E7a 1d.a"]["value"], forward_max_diff=5e-4)
    add("E7a: 1d.a R at 5e-4", rows_all(cand, base, fr, synth_packet={"e7a": v}, **cand_kw), ["E7a 1d.a"])
    M, _ = frozen_masks(fr)
    A = {c: cand.names_img(c) for c in ID_CAMS}; Bm = {c: base.names_img(c) for c in ID_CAMS}
    for name, cam, op, pair, k in (("E7c: 5 px on the named pair (photo-rear-right)", "photo-rear-right", "add",
                                    ("Boot lid tail panel", "Tail shut strip"), 3),
                                   ("E7c: 1 px flip on an unnamed pair (photo-rear-right, count kept)", "photo-rear-right", "unnamed", None, 1),
                                   ("E7c: a 4th px at owner-rear-quarter-R", "owner-rear-quarter-R", "add",
                                    ("R rolled rear quarter", "Rear groove web"), 1),
                                   ("E7c: a 2 px connected run at owner-rear-quarter-R (count kept)", "owner-rear-quarter-R", "run",
                                    ("R rolled rear quarter", "Rear groove web"), 1)):
        A2, how = _e7c_edit(A, Bm, M, cam, op, pair, k)
        if A2 is None:
            add(name, {"E7c 1g.xor": R_("bounded", None, False, "", how, "NOT JUDGED")}, ["E7c 1g.xor"], note=how); continue
        v, ok = e7c_row(A2, Bm, M)
        add(name, {"E7c 1g.xor": RB(v, ok, "")}, ["E7c 1g.xor"], note=f"{how}; {cam}: {short(v[cam], 200)}")
    # Item 3 synthetics on the T10d sections
    S = crease_all(cand)
    for shape, size, want, exp in (("wedge", 30.0, "3.wedge", "FAIL"), ("wedge", 90.0, "3.wedge", "PASS"),
                                   ("arc", 2.2 * 1.0200238726, "3.turn-width", "FAIL")):
        syn = {y: synth_profile(S[y], y, shape, size) for y in TURN_Y}
        r = rows_all(cand, base, fr, synth_crease=syn, **cand_kw)
        add(f"3: synthetic {shape} {size:.4g} on the T10d deck/face lines", r, [want], exp, note=short(r[want]["value"], 200))
    a = cand.p["crease 0.0"]; a = a[np.isfinite(a[:, 1])]
    P, N = a[:, [1, 3]], a[:, [4, 6]]; th = np.degrees(np.arctan2(N[:, 0], N[:, 1])); k = (th >= 10) & (th <= 80)
    for t, exp in ((0.30, "FAIL"), (1.0, "PASS")):
        poly = np.vstack([P, (P - t * N)[::-1]])
        e = max(1, int(k.sum()) // 60)
        st = float(stock2d(P[k][::e], N[k][::e], poly).min())
        r = rows_all(cand, base, fr, synth_packet={"item3": {"stock": {0.0: st}}}, **cand_kw)
        add(f"3.stock: closed {t:.2f} trailing wedge (2D section, y 0)", r, ["3.stock"], exp, note=f"stock {st:.4f}")
    Q, L = cand.p["stations 0.0"], cand.p["stlinks 0.0"]; P45 = S[0.0]["P45"]
    z = np.flatnonzero(np.linalg.norm(Q[:, [0, 2]] - np.array([P45[0], P45[2]]), axis=1) <= 1.0)
    Q2 = np.vstack([Q, Q[z] + np.array([0.008, 0, 0])]); L2 = np.vstack([L, [[len(Q) + i, len(Q) + i + 1] for i in range(len(z) - 1)]])
    r = rows_all(cand, base, fr, synth_packet={"item3": {"stations": {0.0: (Q2, L2)}}}, **cand_kw)
    add("3.stitch: coincident 0.008-pitch overlapping strip at the crease (y 0)", r, ["3.stitch"], note=short(r["3.stitch"]["value"]["0.0"]))
    p0 = np.array([P45[0], 0.0, P45[2]])
    fold = np.array([p0 + np.array([0.008 * i, 0, 0]) for i in range(40)] + [p0 + np.array([0.008 * i, 0, -0.008]) for i in range(39, -1, -1)])
    Q3 = np.vstack([Q, fold]); L3 = np.vstack([L, [[len(Q) + i, len(Q) + i + 1] for i in range(79)]])
    r = rows_all(cand, base, fr, synth_packet={"item3": {"stations": {0.0: (Q3, L3)}}}, **cand_kw)
    add("3.stitch: linked 0.008-pitch hairpin fold at the crease (y 0)", r, ["3.stitch"], note=short(r["3.stitch"]["value"]["0.0"]))
    Q4 = np.array([p0 + np.array([0.008 * i - 0.16, 0, 0]) for i in range(40)]); L4 = np.array([[i, i + 1] for i in range(39)])
    r = rows_all(cand, base, fr, synth_packet={"item3": {"stations": {0.0: (Q4, L4)}}}, **cand_kw)
    add("3.stitch: a lone linked fine (0.008) unfolded chain through the crease (must PASS)", r, ["3.stitch"], "PASS", note=short(r["3.stitch"]["value"]["0.0"]))
    a0, b0 = cand.p["crease 0.0"], base.p["crease 0.0"]
    xr = r["3.deck-forward"]["value"]["roll_start_x"]["0.0"]
    ff = np.flatnonzero(np.isfinite(a0[:, 1]) & np.isfinite(b0[:, 1]) & (b0[:, 1] < xr))
    i = int(ff[len(ff) // 2])
    r = rows_all(cand, base, fr, synth_packet={"item3": {"drop_ray": {0.0: i}}}, **cand_kw)
    add(f"3.deck-forward / dispute6 Q3: one further excluded ray mid-section (y 0, s {a0[i, 0]:.3f}, x {b0[i, 1]:.3f})",
        r, ["3.deck-forward"], note=short(r["3.deck-forward"]["value"]["dispute6_Q3"]))


# ---- report


def short(v, n=150):
    t = json.dumps(v, default=lambda o: round(float(o), 4) if isinstance(o, (float, np.floating)) else str(o))
    t = re.sub(r"(\d+\.\d{4})\d+", r"\1", t)
    return t if len(t) <= n else t[:n - 3] + "..."


def report(outd, rows, brows, ok, bad, ctl, cmd, fr, extra=None):
    L = [f"# G-rear (c6 Item 1) report", "", f"command: `{cmd}`", "",
         f"RESULT: {'PASS' if ok else 'FAIL'}" + ("" if ok else f" (failing no-worse/regressed rows: {', '.join(bad)})"), "",
         "frozen: " + ", ".join(f"{k} {fr[k + '_sha'][:12]}" for k in ("boxes", "traces", "defer") if fr.get(k + "_sha")), "",
         "| row | kind | status | candidate | B0 |", "|---|---|---|---|---|"]
    for k, v in rows.items():
        b = brows.get(k, {})
        L.append(f"| {k} | {v['kind']} | {v['status']} | {short(v['value'])} | {short(b.get('value')) if b else ''} |")
    nj = [(k, v["why"]) for k, v in rows.items() if v["status"] == "NOT JUDGED"]
    if nj:
        L += ["", "NOT JUDGED:", ""] + [f"- {k}: {w}" for k, w in nj]
    if ctl:
        L += ["", "| control | expected | rows | result | note |", "|---|---|---|---|---|"]
        for c in ctl:
            L.append(f"| {c['control']} | {c['expected']} | {short(c['rows'], 200)} | {'as required' if c['ok'] else 'NOT AS REQUIRED'} | {c.get('note') or ''} |")
    (outd / "report.md").write_text("\n".join(L) + "\n")
    (outd / "report.json").write_text(json.dumps({"result": "PASS" if ok else "FAIL", "bad": bad, "rows": rows, "base_rows": brows,
                                                  "controls": ctl, "command": cmd, "frozen": {k: fr.get(k + "_sha") for k in ("boxes", "traces", "defer")},
                                                  **(extra or {})}, indent=1, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o)))


# ---- c7 C0 §1.1-1.3 lanes (ruling-c7-final)

AUD_RL = re.compile(r"rear-left|^1d\.j highlight")
AUD_RR = re.compile(r"rear-right|^D-1 |^D-5|^D-6|^4\.lamp-u|^1b\.straightness")
AUD_MIX = re.compile(r"^1g\.xor|^E7c |^1h\.shade-line|^1f\.|^D-3|^4\.side-width")


def audited_labels(rows):
    """§1.3 in the audited lane: rear-left rows are diagnostic only, rear-right rows legacy only; rows that mix the
    rear cameras, read the c6 masks (projected through the legacy cameras; §1.6 re-map is the auditor's), compare with
    the legacy-camera B0 views (D-3, §1.4) or take their window from a camera residual (4.side-width) are judged in
    legacy-c6 only. None of these is judged here, and none reads PASS."""
    for k, v in rows.items():
        if AUD_RL.search(k):
            v.update(kind="diag", status="DIAGNOSTIC", why="audited lane: rear-left is diagnostic only (c7 §1.3)")
        elif AUD_RR.search(k) or AUD_MIX.search(k):
            v.update(kind="legacy-only", status="LEGACY ONLY",
                     why="audited lane: rear-right / mixed rear-camera / c6-mask row, judged in legacy-c6 only (c7 §1.3)")
        else:
            continue
        v["pass"] = False


def lane_identity(LN, a, ref=None, profile_path=None):
    """§1.1 (a): every legacy pin, the B0 blend and both views reports, before any worker or threshold."""
    ref = Path(ref) if ref else REF
    prof, err = LN.load_profile(ref, path=profile_path)
    if err:
        return None, [err]
    bad = LN.verify_profile(prof, ref)
    if sha(a.base) != prof["b0_blend_sha256"]:
        bad.append(f"--base sha256 {sha(a.base)[:12]} != B0 {prof['b0_blend_sha256'][:12]}")
    if not (a.views_base and a.views_cand):
        bad.append("legacy-c6 needs --views-base and --views-cand")
    else:
        if sha(a.views_base) != prof["views_base_sha256"]:
            bad.append(f"--views-base sha256 {sha(a.views_base)[:12]} != pinned {prof['views_base_sha256'][:12]}")
        okv, why = LN.check_views(json.loads(Path(a.views_cand).read_text()), prof, "views-cand")
        if not okv:
            bad.append("views-cand: " + why)
    return prof, bad


def _norm(v):
    return json.loads(json.dumps(v, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o)))


def lane_rows(LN, prof, rows, cand, cand_blend):
    out = {}
    out["legacy.identity"] = RG({"profile_sha256": LN.sha(REF / LN.PROFILE_FILE), "files": len(prof["files"]),
                                 "functions": sum(len(v) for v in prof["functions"].values())}, True,
                                "every legacy-c6 pin (cameras, traces, line map, boxes, deferrals, masks, photos, B0, views "
                                "reports, legacy row / matcher source) equal, judged before any threshold (c7 §1.1)")
    rok, rv = LN.roster_row(rows, prof)
    out["legacy.roster"] = RG(rv, rok, f"every c6 row ({prof['roster_count']}) present with its c6 kind and rule; c6 PASS / "
                                       "OPEN-bounded / SHOWN rows keep their status; every c6 control present (E9, c7 §1.1)")
    cok, cv = LN.shade_cov_row(rows, prof)
    out["legacy.shade-coverage"] = RG(cv, cok, "every c6 1h.shade-line seam judged with n >= 0.5 x its c6 n "
                                               f"({' / '.join(str(n) for n in prof['shade_seams'].values())}) (c7 §1.1 c)")
    d6 = (rows.get("D-6 bounded") or {}).get("value")
    out["legacy.D-6 raw"] = RG({"c7": d6, "c6": prof["d6_raw_c6"]}, d6 is not None and abs(d6) <= abs(prof["d6_raw_c6"]),
                               f"|D-6| <= |c6 raw| {abs(prof['d6_raw_c6']):.4f} px (c7 §1.1; with D-6 bounded <= 4.61)")
    tw = (rows.get("3.turn-width") or {}).get("value") or {}
    out["legacy.turn-width 0.68-0.72"] = R_("diag", tw, bool(tw) and all(0.68 <= v <= 0.72 for v in tw.values()),
                                            "c7 §1.1 text 0.68-0.72, recorded only: the exact c6 cap is 3.turn-width "
                                            "0.35-0.75 (DISPUTE in the C0 receipt)")
    if cand_blend and sha(cand_blend) == prof.get("c6_cand_blend_sha256"):
        out["legacy.c6-reproduction"] = reproduction_row(rows, prof)
    return out


def reproduction_row(rows, prof):
    diff = [n for n, v in prof["c6_values"].items() if n not in rows or _norm(rows[n]["value"]) != _norm(v)]
    sdiff = [n for n, r in prof["roster"].items() if n in rows and rows[n]["status"] != r["status"]]
    return RG({"rows": len(prof["c6_values"]), "value_diff": diff, "status_diff": sdiff}, not diff and not sdiff,
              "candidate = the c6 blend: every c6 row value and status equal to the c6 receipt exactly (c7 §1.1 positive "
              "check after the default side / rear-left swap)")


def lane_controls(LN, prof, rows, cand, base, a, outd):
    """c7 §1.1 controls (a)-(c) and the controls of the new lane rows."""
    import copy
    ctl = []

    def add(name, rws, expected, ok, note=None, values=None):
        ctl.append({"control": name, "rows": rws, "expected": expected, "ok": bool(ok), "note": note, "values": values})
    cd = outd / "controls" / "lanes"; cd.mkdir(parents=True, exist_ok=True)
    # (a) audited cameras into a legacy --views-cand
    for rp in a.audited_views:
        okv, why = LN.check_views(json.loads(Path(rp).read_text()), prof, "views-cand")
        add(f"c7 (a) audited views report as legacy --views-cand ({Path(rp).parent.parent.name}/{Path(rp).parent.name})",
            {"legacy.identity": "PASS" if okv else "FAIL"}, "FAIL", not okv, why[:300])
    if a.audited_views:
        import time
        d = cd / "a_cli"; t0 = time.time()
        p = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--profile", "legacy-c6", "--base", a.base,
                            "--cand", a.cand or a.base, "--out", str(d), "--views-base", a.views_base, "--views-cand",
                            a.audited_views[0], "--ref", str(REF)], capture_output=True, text=True)
        early = p.returncode == 1 and "before any threshold" in p.stdout and not (d / "base").exists()
        add("c7 (a) CLI: rear.py --profile legacy-c6 with the audited --views-cand", {"legacy.identity": "FAIL" if early else "?"},
            "FAIL", early, f"exit {p.returncode} in {time.time() - t0:.1f} s, no worker run: {not (d / 'base').exists()}; "
            + p.stdout.strip().splitlines()[0][:200] if p.stdout.strip() else p.stderr[-200:])
    # (b) one c6 row omitted
    r2 = {k: v for k, v in rows.items() if k != "1h.shade-line"}
    okb, vb = LN.roster_row(r2, prof)
    add("c7 (b) one c6 row (1h.shade-line) omitted from the rows", {"legacy.roster": "PASS" if okb else "FAIL"}, "FAIL",
        not okb, f"missing {vb['missing']}")
    P = json.loads((REF / LN.PROFILE_FILE).read_text()); P["roster"].pop("1h.shade-line")
    pp = cd / "legacy-c6-minus-row.json"; pp.write_text(json.dumps(P, indent=1, sort_keys=True, default=float) + "\n")
    _, err = LN.load_profile(REF, path=pp)
    vbad = LN.verify_profile(P, REF)
    add("c7 (b) one c6 row deleted from the profile roster", {"legacy.identity": "FAIL" if (err and vbad) else "PASS"},
        "FAIL", bool(err and vbad), f"{err}; {vbad[-1] if vbad else ''}"[:300])
    # (c) one seam hidden from 1h.shade-line
    cam, p_, q_ = "owner-rear-quarter-R", "R rear quarter", "R rolled rear quarter"
    r3 = copy.copy(cand); r3._ids = dict(cand._ids)
    ids = cand.ids(cam).copy(); ix = {n: i + 1 for i, n in enumerate(cand.body)}
    ids[ids == ix[q_]] = ix[p_]; r3._ids[cam] = ids
    sh = shade_rows(r3, base)["1h.shade-line"]
    okc, vc = LN.shade_cov_row({"1h.shade-line": sh}, prof)
    add(f"c7 (c) seam {p_} / {q_} hidden at {cam} (IDs merged)", {"legacy.shade-coverage": "PASS" if okc else "FAIL",
                                                                 "1h.shade-line": sh["status"]}, "FAIL", not okc,
        f"uncovered {vc['uncovered']}; 1h.shade-line alone reads {sh['status']} (why the coverage row is needed)")
    # D-6 raw no-worse
    d6 = abs(prof["d6_raw_c6"]) + 0.01
    r4 = dict(rows); r4["D-6 bounded"] = dict(rows["D-6 bounded"], value=d6)
    ok4 = lane_rows(LN, prof, r4, cand, None)["legacy.D-6 raw"]["pass"]
    add("c7 D-6 raw = |c6| + 0.01 px (inside 4.61)", {"legacy.D-6 raw": "PASS" if ok4 else "FAIL"}, "FAIL", not ok4, f"|D-6| {d6:.4f}")
    # reproduction row sees a 1e-9 change
    if "legacy.c6-reproduction" in rows:
        r5 = dict(rows); k = "D-6 bounded"; r5[k] = dict(rows[k], value=rows[k]["value"] + 1e-9)
        ok5 = reproduction_row(r5, prof)["pass"]
        add("c7 positive-check control: one c6 value moved by 1e-9", {"legacy.c6-reproduction": "PASS" if ok5 else "FAIL"},
            "FAIL", not ok5)
    return ctl


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", required=True); ap.add_argument("--cand"); ap.add_argument("--out", required=True)
    ap.add_argument("--controls", action="store_true"); ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--topo-base", help="topology.json of B0 (topology.py)"); ap.add_argument("--topo-cand")
    ap.add_argument("--views-base", help="views report.json of B0"); ap.add_argument("--views-cand")
    ap.add_argument("--c5", help="c5 blend for the c5-based controls"); ap.add_argument("--c5-topo")
    ap.add_argument("--reuse", action="store_true", help="reuse worker folders whose job and blend hash match")
    ap.add_argument("--evidence", action="append", default=[], metavar="TAG=BLEND",
                    help="packet evidence builds (t10c, t10b, t7, d_tape40); t10c also feeds the T10d = T10c geometry row")
    ap.add_argument("--profile", choices=("legacy-c6", "audited"), required=True,
                    help="c7 C0 §1.1 lane: legacy-c6 = the pinned c6 instrument (ref/profiles/legacy-c6.json); audited = "
                         "the default ref/cameras, rear-left rows diagnostic and rear-right rows legacy only (§1.3)")
    ap.add_argument("--ref", default=str(REF), help="ref root (default agents/ref; a scratch copy for the invariance check)")
    ap.add_argument("--audited-views", action="append", default=[], metavar="REPORT",
                    help="legacy-c6 control (a): views reports made on the audited cameras; each must fail the camera hash")
    a = ap.parse_args()
    set_ref(a.ref, a.profile)
    outd = Path(a.out).resolve(); outd.mkdir(parents=True, exist_ok=True)
    cmd = "python3 " + " ".join([Path(sys.argv[0]).name] + sys.argv[1:])
    import lanes as LN
    prof = None
    if a.profile == "legacy-c6":
        prof, bad_id = lane_identity(LN, a)
        if bad_id:
            print("legacy.identity                                  gate      FAIL        " + "; ".join(bad_id))
            print("RESULT: FAIL (legacy-c6 identity, before any threshold)")
            (outd / "report.json").write_text(json.dumps({"result": "FAIL", "profile": a.profile, "identity": bad_id,
                                                          "command": cmd, "rows": {}}, indent=1))
            (outd / "report.md").write_text(f"# G-rear legacy-c6\n\ncommand: `{cmd}`\n\nRESULT: FAIL (legacy-c6 identity, "
                                            "before any threshold)\n\n" + "\n".join(f"- {b}" for b in bad_id) + "\n")
            sys.exit(1)
    cams = {c: load_cam(c) for c in ID_CAMS}
    job0 = {"cams": cams, "shade": SHADE_CAMS, "roster": ROSTER, "packet": True}

    def work(blend, d, job):
        d = Path(d)
        if a.reuse and (d / "result.json").exists() and (d / "job.json").exists():
            old = json.loads((d / "job.json").read_text()); old.pop("out", None)
            if old == json.loads(json.dumps(job)) and json.loads((d / "result.json").read_text()).get("blend_sha256") == sha(blend):
                return Run(d)
        return Run(blender(blend, job, d))
    base = work(a.base, outd / "base", job0)
    if a.freeze:
        if not (a.topo_base and a.views_base):
            raise SystemExit("--freeze needs --topo-base and --views-base")
        freeze(base, a.topo_base, a.views_base)
        print("frozen:", BOXES, TRACES, DEFER)
    fr = load_frozen()
    if fr["boxes"] is None or fr["traces"] is None or fr["defer"] is None:
        raise SystemExit("rear.py: frozen references missing (run --freeze on B0 first)")
    if fr["boxes"].get("self_hash") != jhash({k: v for k, v in fr["boxes"].items() if k != "self_hash"}):
        raise SystemExit("rear.py: c6-boxes.json self hash mismatch")
    jobc = dict(job0, base_roster=str(outd / "base" / "roster.npz"), boxes=[[b[0], b[1]] for b in ITEM_BOXES.values()])
    jb = jobc
    base2 = work(a.base, outd / "base_vs_base", jb)
    cand = work(a.cand, outd / "cand", jobc) if a.cand else base2
    topo_b = json.loads(Path(a.topo_base).read_text()) if a.topo_base else None
    topo_c = json.loads(Path(a.topo_cand).read_text()) if a.topo_cand else None
    views_b = json.loads(Path(a.views_base).read_text()) if a.views_base else None
    views_c = json.loads(Path(a.views_cand).read_text()) if a.views_cand else None
    if not a.cand:
        topo_c, views_c = topo_c or topo_b, views_c or views_b
    brows = rows_all(base2, base, fr, topo=topo_b, views=views_b)
    rows = rows_all(cand, base, fr, topo=topo_c, views=views_c)
    evid = dict(e.split("=", 1) for e in a.evidence)
    if "t10c" in evid and rows.get("3.P45"):
        ref = work(evid["t10c"], outd / "evidence" / "t10c", jobc)
        rows["D4-1 geometry = T10c"] = geometry_equal_row(cand, ref, "T10c")
    if "t10d" in evid and rows.get("3.P45"):
        ref = work(evid["t10d"], outd / "evidence" / "t10d", jobc)
        rows["dispute5 geometry = T10d"] = geometry_equal_row(cand, ref, "T10d")
    extra = {"profile": a.profile}
    if prof is not None:
        rows.update(lane_rows(LN, prof, rows, cand, a.cand))
        extra["legacy_profile_sha256"] = LN.sha(REF / LN.PROFILE_FILE)
    elif a.profile == "audited":
        audited_labels(rows); audited_labels(brows)
    ok, bad = judge(rows, brows); rows_ok = ok
    ctl = []
    if a.controls:
        c5 = work(a.c5, outd / "c5", jobc) if a.c5 else None
        c5t = json.loads(Path(a.c5_topo).read_text()) if a.c5_topo else None
        ctl, _ = controls(base, fr, outd, jobc, a.base, c5, c5t, a.reuse, cand if a.cand else None, a.cand, evid,
                          {"topo": topo_c, "views": views_c})
        if c5 is not None:
            extra["c5_rows"] = rows_all(c5, base, fr, topo=c5t)
        if prof is not None:
            ctl += lane_controls(LN, prof, rows, cand, base, a, outd)
            rr_ok, rr_v = LN.roster_row(rows, prof, ctl)
            rows["legacy.roster"]["value"]["controls_missing"] = rr_v["controls_missing"]
            if not rr_ok:
                rows["legacy.roster"]["pass"] = False; rows["legacy.roster"]["status"] = "FAIL"
                rows_ok = False; bad.append("legacy.roster")
        ok = rows_ok and all(c["ok"] for c in ctl)
    print(f"{'row':48s} {'kind':9s} {'status':11s} value")
    for k, v in rows.items():
        print(f"{k:48s} {v['kind']:9s} {v['status']:11s} {short(v['value'], 110)}")
    tg = [k for k, v in rows.items() if v["kind"] == "target" and not v["pass"]]
    print(f"TARGET: {len(tg)} target rows not met (the Item 2-5 work): {', '.join(tg)}")
    if ctl:
        print(f"CONTROLS: {sum(c['ok'] for c in ctl)}/{len(ctl)} as required")
    print("ROWS (no-worse + no target regression):", "PASS" if rows_ok else "FAIL" + f" ({', '.join(bad)})")
    if ctl:
        for c in RETIRED:
            print(f"RETIRED control: {c['control']} - {c['reason']}")
        extra["retired_controls"] = RETIRED
    if ctl and not all(c["ok"] for c in ctl):
        print("controls not as required:", "; ".join(c["control"] for c in ctl if not c["ok"]))
    print("RESULT:", "PASS" if ok else "FAIL")
    report(outd, rows, brows, ok, bad, ctl, cmd, fr, extra)
    sys.exit(0 if ok else 1)


if __name__ == "__main__" and "_worker" in sys.argv:
    worker(json.loads(Path(sys.argv[sys.argv.index("_worker") + 1]).read_text()))
    sys.exit(0)

if __name__ == "__main__" and "_worker" not in sys.argv:
    main()
