"""G-regress (round 18 final ruling, D03; lead rulings L2.2-c): nothing outside the candidate's scope moved.

  python3 regress.py --before <blend> --after <blend> --out <dir> --scope nose|bonnet|c3 [--controls]

  python3 regress.py --before <c2 blend> --after <blend> --out <dir> --scope c3 --items 3[,2[,4]] [--controls]

  python3 regress.py --before <c4 blend> --after <blend> --out <dir> --scope c5 [--controls]

--scope c5 (ruling-c5-final G-regress; D5a, D5c, D6, D7): agents/ref/guard_c5.json, frozen: the Wheels and Front fore
arch boxes, the allowlist by name and each object's free region (the boxes grown by 0.5; the strut towers' |y| clamp and
the gutter landings' tub floor, in design units through the blend's bake). 0 px silhouette and shade XOR outside the
boxes at every guard camera; everything else hash-identical; allowlisted vertices outside their free region <= 1e-5
(topology changed: two-way nearest <= 0.01, the wing sheets 0.001, the landings 1e-5). --controls: bonnet +0.10; hidden
underbody (Rear floor pan) +0.10; a wing vertex 0.10 outside the boxes in x/z and one set 0.10 outside in |y|; a rear
arch flange point recut 0.20; the wing sheet 0.002 off-box (D5c); added: a tower vertex inside the clamp and a landing
vertex above the floor, 0.05 each; C4 (ruling-c5-d12): the landing's floor-cut vertex at x -49 lifted 0.06 design (0.0612),
off the cut, so the 1e-5 rule holds it. Each must FAIL its named row. The landings' floor rules: see free_mask.

--scope c3 (c3 final ruling, Item 5 and its addendum): --before must be the guard base (ref/guard.json base_blend_sha256);
--items names the variant's item plus the items already accepted. At every guard camera (the four photo views and the
owner views; owner-corner recorded only) the silhouette mask and the shaded render must be identical outside the
projections of the active items' frozen world boxes (0 px); every object's evaluated mesh, world transform, material
slots and render visibility must hash equal unless the object is allowlisted for an active item, whose material and
colour stay exact and whose evaluated vertices outside its item boxes grown by 0.5 move <= 1e-5 (topology changed:
two-way nearest distance <= 0.01). --controls: the boot lid assembly 1.00 up must FAIL the XOR row; the bonnet stiffening
rib 0.10 down (hidden) must FAIL the hash row; the Bonnet skin raised 0.10 at x -50 (crown) must FAIL the vertex row.

Renders exact (no anti-aliasing) model masks of both blends at the four locked photo cameras (compare.py views worker;
shadow floor and "not for print" left out) and counts XOR pixels outside the scope's image box. PASS when, in every view,
XOR outside the box <= 0.05 % of the before model's pixels (the masks are exact: identity gives 0 px).
The scope is set per item, no wider than its declared geometry:
  nose    (L2.2) the model bounding box clipped to x <= -62.717342 (the stitch);
  bonnet  (L2.3, L2.4) the nose box plus the `Bonnet skin` bounding box (union of before and after).
--controls re-renders the after blend with the boot lid assembly (the `boot • pivot` empty and its children) shifted
1 mm aft (+x) and 1 mm up (+z); each must FAIL. A 0.5 mm aft shift is recorded as the gate's sensitivity: if it fails,
the gate detects a lid-sized 0.5 mm silhouette shift, otherwise 1 mm.
Certifies that the silhouette outside the scope did not move, down to that sensitivity, in these four views. NOT surfaces
inside the silhouette, NOT the protected cues themselves (the defender checks those on the pairs), NOT improvement.
The second row of the gate (every changed mesh attributed to the item's generators) is the hash diff, kept beside it.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare as C  # noqa: E402

REF = HERE.parent / "ref"
VIEWS = ("photo-front", "photo-side", "photo-rear-left", "photo-rear-right")
STITCH_X = -62.717342
LIMIT = 0.0005


def worker(job):
    import bpy
    import hashlib
    import re
    from mathutils import Vector
    res = {}
    if job.get("shift"):
        p = bpy.data.objects["boot • pivot"]
        p.location += Vector(job["shift"])
        bpy.context.view_layer.update()
        res["shifted"] = [p.name] + [c.name for c in p.children_recursive]
        bpy.ops.wm.save_as_mainfile(filepath=job["save"], copy=True)
    if job.get("move"):   # c3 control: the named objects moved rigidly
        rx = re.compile(job["move"]["regex"])
        hit = [o for o in bpy.data.objects if rx.search(o.name)]
        if not hit:
            raise SystemExit(f"regress.py: move: no object matches {job['move']['regex']!r}")
        for o in hit:
            o.location += Vector(job["move"]["d"])
        bpy.context.view_layer.update()
        res["shifted"] = [o.name for o in hit]
        bpy.ops.wm.save_as_mainfile(filepath=job["save"], copy=True)
    if job.get("bump"):   # c3 control (lead addendum B): vertices of the named object within |x - x0| <= half raised
        b = job["bump"]
        o = bpy.data.objects[b["name"]]
        if o.data.users > 1:
            o.data = o.data.copy()
        M, Mi = o.matrix_world, o.matrix_world.inverted()
        n = 0
        for v in o.data.vertices:
            w = M @ v.co
            if abs(w.x - b["x0"]) <= b["half"]:
                v.co = Mi @ (w + Vector((0, 0, b["dz"]))); n += 1
        o.data.update(); bpy.context.view_layer.update()
        res["shifted"] = [f"{o.name} ({n} vertices)"]
        bpy.ops.wm.save_as_mainfile(filepath=job["save"], copy=True)
    if job.get("poke"):   # c5 controls: base-mesh vertices of one object inside a world box displaced (d), or set to |y|
        k = job["poke"]; o = bpy.data.objects[k["name"]]
        if o.data.users > 1:
            o.data = o.data.copy()
        M, Mi = o.matrix_world, o.matrix_world.inverted(); lo, hi = Vector(k["lo"]), Vector(k["hi"]); hit = []
        for v in o.data.vertices:
            w = M @ v.co
            if all(lo[i] <= w[i] <= hi[i] for i in range(3)):
                hit.append((v, w))
        if not hit:
            raise SystemExit(f"regress.py: poke: no vertex of {k['name']} in {k['lo']}..{k['hi']}")
        if "at" in k:   # one positively identified vertex: the base-mesh vertex at this world point (within at_tol)
            hit = [t for t in hit if (t[1] - Vector(k["at"])).length <= k.get("at_tol", 1e-4)]
            if len(hit) != 1:
                raise SystemExit(f"regress.py: poke: {len(hit)} vertices of {k['name']} at {k['at']} (want exactly 1)")
        if k.get("pick") == "outermost":
            hit = [max(hit, key=lambda t: abs(t[1].y))]
        elif k.get("pick") == "top":
            hit = [max(hit, key=lambda t: t[1].z)]
        elif k.get("pick") == "lowest":
            hit = [min(hit, key=lambda t: t[1].z)]
        for v, w in hit:
            d = Vector(k.get("d", (0, 0, 0)))
            if "set_abs_y" in k:
                d = Vector((0, (k["set_abs_y"] - abs(w.y)) * (1 if w.y >= 0 else -1), 0))
            v.co = Mi @ (w + d)
        o.data.update(); bpy.context.view_layer.update()
        res["shifted"] = [f"{o.name} ({len(hit)} vertices)"]
        bpy.ops.wm.save_as_mainfile(filepath=job["save"], copy=True)
    if job.get("dump"):   # c3 vertex rule: evaluated world vertices and triangles of the named objects
        dg = bpy.context.evaluated_depsgraph_get()
        res["dump"] = {}
        for i, n in enumerate(job["dump"]["names"]):
            o = bpy.data.objects.get(n)
            if o is None or o.type != "MESH":
                continue
            e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles()
            co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
            tri = np.empty(len(m.loop_triangles) * 3, np.int64); m.loop_triangles.foreach_get("vertices", tri)
            f = Path(job["dump"]["dir"]) / f"{i}.npz"
            np.savez(f, V=co, F=tri.reshape(-1, 3))
            res["dump"][n] = str(f)
            e.to_mesh_clear()
    if job.get("nearest"):   # c3 vertex rule, topology changed: a's vertices outside the grown boxes to b's surface
        from mathutils.bvhtree import BVHTree
        res["nearest"] = []
        for q in job["nearest"]:
            A, B = np.load(q["a"]), np.load(q["b"])
            out = ~np.load(q["free"]) if "free" in q else ~inside(A["V"], q["boxes"])
            d = 0.0
            if out.any() and len(B["F"]):
                t = BVHTree.FromPolygons(B["V"].tolist(), B["F"].tolist())
                d = max(t.find_nearest(Vector(p))[3] for p in A["V"][out].tolist())
            elif out.any():
                d = float("inf")
            res["nearest"].append(float(d))
    if job.get("surfdist"):   # c5 C4: each point's distance to an object's evaluated world surface in this blend
        from mathutils.bvhtree import BVHTree
        dg = bpy.context.evaluated_depsgraph_get(); res["surfdist"] = []
        for q in job["surfdist"]:
            o = bpy.data.objects[q["obj"]]; e = o.evaluated_get(dg); m = e.to_mesh(); m.transform(o.matrix_world)
            t = BVHTree.FromPolygons([tuple(v.co) for v in m.vertices], [tuple(f.vertices) for f in m.polygons]); e.to_mesh_clear()
            P = np.load(q["a"])["V"]; np.save(q["out"], np.array([t.find_nearest(Vector(p))[3] for p in P.tolist()], float))
            res["surfdist"].append(q["out"])
    if job.get("slide"):   # c5 C4-R2 control: a point moved `length` mm along an object's surface (tangent to it, towards
        from mathutils.bvhtree import BVHTree   # `toward`), then put back on it (nearest point)
        q = job["slide"]; o = bpy.data.objects[q["obj"]]; dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg)
        m = e.to_mesh(); m.transform(o.matrix_world)
        t = BVHTree.FromPolygons([tuple(v.co) for v in m.vertices], [tuple(f.vertices) for f in m.polygons]); e.to_mesh_clear()
        p0 = Vector(q["p"]); loc, nrm, _, _ = t.find_nearest(p0); d = Vector(q["toward"]); d = (d - d.dot(nrm) * nrm).normalized()
        res["slide"] = list(t.find_nearest(p0 + d * q["length"])[0])
    if job.get("inside"):   # c5 C4-R2: each point inside, or within `on` mm of, an object's evaluated world surface
        from mathutils.bvhtree import BVHTree
        dg = bpy.context.evaluated_depsgraph_get(); res["inside"] = []
        dirs = [Vector(v).normalized() for v in ((.31, .47, .83), (-.62, .21, -.76), (.12, -.91, .40))]
        for q in job["inside"]:
            o = bpy.data.objects[q["obj"]]; e = o.evaluated_get(dg); m = e.to_mesh(); m.transform(o.matrix_world)
            V_ = [tuple(v.co) for v in m.vertices]; F1, F2 = [], []   # a non-planar quad's surface is either diagonal: "on" uses both
            for f in m.polygons:
                vs = list(f.vertices); F1 += [(vs[0], vs[i], vs[i + 1]) for i in range(1, len(vs) - 1)]
                if len(vs) == 4:
                    F2 += [(vs[1], vs[2], vs[3]), (vs[1], vs[3], vs[0])]
            e.to_mesh_clear(); t, tb = BVHTree.FromPolygons(V_, F1), BVHTree.FromPolygons(V_, F1 + F2)
            def parity(p, d):   # the BVH is float32: step 1e-4 past each hit (1e-6 re-hits the same face at x ~ 50)
                n, o_ = 0, Vector(p)
                for _ in range(256):
                    h = t.ray_cast(o_, d)
                    if h[0] is None:
                        return n % 2
                    n += 1; o_ = h[0] + d * 1e-4
                raise SystemExit(f"regress.py: inside: ray from {tuple(p)} did not leave {q['obj']}")
            P = np.load(q["a"])["V"]
            dist = [0.0 if sum(parity(p, d) for d in dirs) >= 2 else tb.find_nearest(Vector(p))[3] for p in P.tolist()]
            np.save(q["out"], np.array(dist, float)); res["inside"].append(q["out"])   # 0 inside, else mm outside the stock
    if job.get("hashes"):   # c3: evaluated mesh, world transform, material slots and render visibility per object
        dg = bpy.context.evaluated_depsgraph_get()
        hx = lambda b: hashlib.sha256(b).hexdigest()[:16]
        H = {}
        for o in bpy.data.objects:
            h = {"transform": hx(repr([round(x, 6) for r in o.matrix_world for x in r]).encode()),
                 "materials": hx(repr([(m.name, [round(c, 5) for c in m.diffuse_color]) if m else None
                                       for m in (sl.material for sl in o.material_slots)]).encode()),
                 "hide_render": bool(o.hide_render)}
            if o.type == "MESH":
                e = o.evaluated_get(dg); m = e.to_mesh()
                co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", co)
                vi = np.empty(len(m.loops), dtype=np.int32); m.loops.foreach_get("vertex_index", vi)
                h["mesh"] = hx(np.round(co, 5).tobytes() + vi.tobytes())
                e.to_mesh_clear()
            H[o.name] = h
        res["hashes"] = H
    sc = bpy.context.scene
    res["bake"] = [float(sc.get("antares_scale", 0)), float(sc.get("antares_shift_x", 0))]
    o = bpy.data.objects.get("Bonnet skin")
    if o is None:
        raise SystemExit("regress.py: no `Bonnet skin` object (fail closed)")
    w = np.array([list(o.matrix_world @ Vector(c)) for c in o.bound_box])
    res["bonnet"] = [w.min(0).tolist(), w.max(0).tolist()]
    Path(job["result"]).write_text(json.dumps(res))


def inside(P, boxes):
    """Points inside any of the boxes [[lo, hi], ...] (already grown)."""
    P = np.asarray(P, float).reshape(-1, 3)
    ins = np.zeros(len(P), bool)
    for lo, hi in boxes:
        ins |= np.all((P >= np.asarray(lo)) & (P <= np.asarray(hi)), axis=1)
    return ins


def blender(blend, job, wdir):
    wdir.mkdir(parents=True, exist_ok=True)
    job = dict(job, result=str(wdir / "result.json"))
    (wdir / "job.json").write_text(json.dumps(job))
    p = subprocess.run([C.BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--",
                        "_worker", str(wdir / "job.json")], capture_output=True, text=True)
    (wdir / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0 or not (wdir / "result.json").exists():
        sys.exit(f"regress.py: Blender worker failed (exit {p.returncode}); log {wdir / 'blender.log'}")
    return json.loads((wdir / "result.json").read_text())


def cams(views=VIEWS):
    out = []
    for v in views:
        cj = json.loads((REF / "cameras" / f"{v}.json").read_text())
        cj.pop("image", None)
        out.append({"json": cj, "name": v})
    return out


def masks(blend, wdir, views=VIEWS, shade=False):
    res = C.run_worker(blend, {"cameras": cams(views), "render": "views", "out": str(wdir), "mm_per_px": 0.05,
                               "exclude": C.EXCLUDE_DEFAULT, "extract": []}, wdir)
    m = {v: C._load_mask(wdir / f"mask_{v}.png") for v in views}
    if not shade:
        return res, m
    from PIL import Image
    return res, m, {v: np.asarray(Image.open(wdir / f"shade_{v}.png").convert("RGB")) for v in views}


def rect(cam, lo, hi):
    P = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    uv, _ = C.project(cam, P)
    return uv.min(0), uv.max(0)


def judge(before, after, boxes3d, views=VIEWS, sb=None, sa=None):
    """sb/sa (c3): the shaded renders; a pixel whose colour changed counts as XOR too."""
    rows = []
    for spec in cams(views):
        v, cam = spec["name"], spec["json"]
        mb, ma = before[v], after[v]
        H, W = mb.shape
        box = np.zeros_like(mb)
        for lo, hi in boxes3d:
            (u0, v0), (u1, v1) = rect(cam, lo, hi)
            box[max(0, int(np.floor(v0))):min(H, int(np.ceil(v1)) + 1), max(0, int(np.floor(u0))):min(W, int(np.ceil(u1)) + 1)] = True
        x = mb ^ ma
        if sb is not None:
            x |= (sb[v] != sa[v]).any(-1)
        n = int(mb.sum())
        rows.append({"view": v, "model_px": n, "box_share_of_model": float((mb & box).sum() / n),
                     "xor_in_box": int((x & box).sum()), "xor_out": int((x & ~box).sum()),
                     "frac_out": float((x & ~box).sum() / n)})
    return rows


def hash_diff(hb, ha, allowed):
    diff = []
    for n in sorted(set(hb) | set(ha)):
        b, c = hb.get(n), ha.get(n)
        if b != c:
            what = ["added"] if b is None else ["removed"] if c is None else [k for k in sorted(set(b) | set(c)) if b.get(k) != c.get(k)]
            # allowlisted objects may change geometry only (lead addendum B: material and colour exact)
            diff.append({"object": n, "changed": what, "allowed": n in allowed and not {"materials", "hide_render"} & set(what)})
    return diff


def vertex_rule(before, after, out, diff, obj_boxes, vr):
    """Lead addendum B: every evaluated vertex of an allowlisted changed object outside its item boxes grown by
    vr["grow"] moves <= vr["vertex_tol"]; topology changed (or added / removed): two-way nearest distance <= vr["bvh_tol"]."""
    names = [d["object"] for d in diff if d["allowed"]]
    if not names:
        return []
    g = vr["grow"]
    grown = {n: [[[c - g for c in lo], [c + g for c in hi]] for lo, hi in obj_boxes[n]] for n in names}
    db, da = (out / "dump_before", out / "dump_after")
    for d in (db, da):
        d.mkdir(parents=True, exist_ok=True)
    fb = blender(before, {"dump": {"names": names, "dir": str(db)}}, out / "info_dump_before")["dump"]
    fa = blender(after, {"dump": {"names": names, "dir": str(da)}}, out / "info_dump_after")["dump"]
    rows, near = [], []
    for n in names:
        B, A = (np.load(fb[n]) if n in fb else None), (np.load(fa[n]) if n in fa else None)
        if B is not None and A is not None and B["V"].shape == A["V"].shape and np.array_equal(B["F"], A["F"]):
            o = ~(inside(B["V"], grown[n]) & inside(A["V"], grown[n]))
            mv = float(np.linalg.norm(A["V"] - B["V"], axis=1)[o].max()) if o.any() else 0.0
            rows.append({"object": n, "mode": "same topology", "outside": int(o.sum()), "max_move": mv,
                         "tol": vr["vertex_tol"], "pass": mv <= vr["vertex_tol"]})
        elif B is None or A is None:   # added or removed: every vertex must lie inside its grown boxes
            V = (A if B is None else B)["V"]
            o = int((~inside(V, grown[n])).sum())
            rows.append({"object": n, "mode": "added" if B is None else "removed", "outside": o, "max_move": None,
                         "tol": 0, "pass": o == 0})
        else:
            near.append(n)
    if near:
        job = [{"a": fa[n], "b": fb[n], "boxes": grown[n]} for n in near] + [{"a": fb[n], "b": fa[n], "boxes": grown[n]} for n in near]
        d = blender(after, {"nearest": job}, out / "info_nearest")["nearest"]
        for i, n in enumerate(near):
            m = max(d[i], d[i + len(near)])
            rows.append({"object": n, "mode": "topology changed (two-way nearest)", "outside": None, "max_move": m,
                         "tol": vr["bvh_tol"], "pass": m <= vr["bvh_tol"]})
    return rows


def main_c3(before, after, out, a):
    """c3 final ruling Item 5 and its addendum: frozen per-item boxes (ref/guard.json), exact XOR 0 outside the active
    items' projections in the silhouette mask and the shaded render at every guard camera (record_only views recorded),
    object hashes exact outside the active items' allowlist, and the per-vertex rule for the allowlisted objects."""
    import hashlib
    g = json.loads((REF / "guard.json").read_text())
    G = g["regress"]
    if "--items" not in a:
        sys.exit("regress.py: --scope c3 needs --items (the variant's item and the items already accepted, e.g. 3 or 3,2)")
    items = a[a.index("--items") + 1].split(",")
    if not items or any(i not in G["items"] for i in items):
        sys.exit(f"regress.py: --items {items}: each must be one of {sorted(G['items'])}")
    active = [k for i in items for k in G["items"][i]]
    views, boxes = tuple(G["cameras"]), [G["boxes"][k] for k in active]
    rec = set(G.get("record_only", []))
    obj_boxes = {}
    for k in active:
        for n in G["objects"][k]:
            obj_boxes.setdefault(n, []).append(G["boxes"][k])
    allowed = set(obj_boxes)
    sha_b = hashlib.sha256(before.read_bytes()).hexdigest()
    out.mkdir(parents=True, exist_ok=True)
    _, mb, sb = masks(before, out / "before", views, shade=True)
    _, ma, sa = masks(after, out / "after", views, shade=True)
    hb = blender(before, {"hashes": True}, out / "info_before")["hashes"]
    ha = blender(after, {"hashes": True}, out / "info_after")["hashes"]
    rows = judge(mb, ma, boxes, views, sb, sa)
    diff = hash_diff(hb, ha, allowed)
    vrows = vertex_rule(before, after, out, diff, obj_boxes, G["vertex_rule"])

    def failing(rows, diff, vrows):
        return ([f"XOR outside the boxes at {r['view']}: {r['xor_out']} px" for r in rows if r["xor_out"] and r["view"] not in rec] +
                [f"object {d['object']} changed ({', '.join(d['changed'])}), not allowed" for d in diff if not d["allowed"]] +
                [f"vertex rule {v['object']}: {v['mode']}, max {v['max_move']} > {v['tol']} (outside {v['outside']})"
                 for v in vrows if not v["pass"]])
    fails = ([f"before is not the {g['base']} base (sha256 {sha_b[:12]})"] if sha_b != g["base_blend_sha256"] else []) + \
        failing(rows, diff, vrows)
    md = [f"# G-regress c3: {before} -> {after}", "", f"Base {g['base']} sha256 {g['base_blend_sha256'][:12]}: "
          + ("matches" if sha_b == g["base_blend_sha256"] else "DIFFERS"), "", f"Active items {items}: boxes {active}; "
          f"allowlist {sorted(allowed)}", "",
          "Boxes (world mm, frozen in ref/guard.json): " + "; ".join(f"{k} {G['boxes'][k][0]}..{G['boxes'][k][1]}" for k in active), "",
          "| view | model px | box share | XOR in box | XOR outside | result |", "|---|---|---|---|---|---|"]
    md += [f"| {r['view']} | {r['model_px']} | {r['box_share_of_model']:.1%} | {r['xor_in_box']} | {r['xor_out']} | "
           f"{'recorded' if r['view'] in rec else 'PASS' if not r['xor_out'] else 'FAIL'} |" for r in rows]
    md += ["", "Changed objects: " + (", ".join(f"{d['object']} ({'/'.join(d['changed'])}; {'allowed' if d['allowed'] else 'NOT ALLOWED'})"
                                              for d in diff) or "none")]
    md += [f"Vertex rule (grow {G['vertex_rule']['grow']}): {v['object']} {v['mode']}, outside {v['outside']}, max "
           f"{v['max_move']} (tol {v['tol']}) {'PASS' if v['pass'] else 'FAIL'}" for v in vrows]
    rep = {"before": str(before), "after": str(after), "scope": "c3", "items": items,
           "guard_sha256": hashlib.sha256((REF / "guard.json").read_bytes()).hexdigest(),
           "before_sha256": sha_b, "rows": rows, "hash_diff": diff, "vertex_rule": vrows, "fails": fails}
    cok = True
    if "--controls" in a:
        md += ["", "## Controls (each must FAIL on its named row)", ""]
        rep["controls"] = {}
        for tag, job, need in (("visible_part_1.00_up", {"shift": [0, 0, 1.0]}, "xor"),
                               ("interior_rib_0.10_down", {"move": {"regex": r"^Bonnet stiffening rib$", "d": [0, 0, -0.10]}}, "hash"),
                               ("crown_0.10_up_x-50", {"bump": {"name": "Bonnet skin", "x0": -50.0, "half": 1.0, "dz": 0.10}}, "vertex")):
            if need == "vertex" and "Bonnet skin" not in allowed:
                md.append(f"- {tag}: skipped (Bonnet skin not allowlisted for items {items}; the hash row covers it)")
                continue
            cb = out / f"control_{tag}.blend"
            info = blender(after, dict(job, save=str(cb), hashes=True), out / f"info_{tag}")
            _, mc, sc = masks(cb, out / f"control_{tag}", views, shade=True)
            cr = judge(mb, mc, boxes, views, sb, sc)
            cd = hash_diff(hb, info["hashes"], allowed)
            cv = vertex_rule(before, cb, out / f"control_{tag}", cd, obj_boxes, G["vertex_rule"])
            xo = sum(r["xor_out"] for r in cr if r["view"] not in rec)
            hbad = [d["object"] for d in cd if not d["allowed"]]
            vbad = [f"{v['object']} max {v['max_move']:.4f}" for v in cv if not v["pass"]]
            failed = {"xor": bool(xo), "hash": bool(hbad), "vertex": bool(vbad)}[need]
            cok &= failed
            md.append(f"- {tag} ({', '.join(info['shifted'][:3])}{'...' if len(info['shifted']) > 3 else ''}): XOR outside "
                      f"{xo} px; objects not allowed {hbad[:4]}; vertex rule fails {vbad} -> required row `{need}` "
                      + ("FAILS as required" if failed else "PASSED (control broken)"))
            rep["controls"][tag] = {"xor_out": xo, "hash_not_allowed": hbad, "vertex_fails": vbad, "required": need, "failed": failed}
            cb.unlink(missing_ok=True)
    ok = not fails
    md += ["", f"RESULT: {'PASS' if ok else 'FAIL'}" + ("" if cok else " (CONTROLS BROKEN)")] + [f"- {f}" for f in fails[:20]]
    (out / "report.md").write_text("\n".join(md) + "\n")
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    print("\n".join(md))
    sys.exit(0 if ok and cok else 1)


def floor_h(V, f, bake):
    """Design-unit signed distance of each vertex above the landing's floor cut as built: the regular `facets`-gon of
    radius r about (x0, zc - d), turned half a facet (build.py c5_post_bake), measured along the radius; and |x - x0| < r."""
    V = np.asarray(V, float).reshape(-1, 3); S, sx = bake
    x, z = (V[:, 0] - sx) / S - f["x0"], V[:, 2] / S - (f["zc"] - f["d"]); n = f["facets"]; step = 2 * np.pi / n
    phi = np.arctan2(z, x); mid = np.round(phi / step) * step
    return np.hypot(x, z) - f["r"] * np.cos(step / 2) / np.cos(phi - mid), np.abs(x) < f["r"]


def free_mask(V, spec, boxes, grow, bake, side=None, contact=None):
    """c5: True where an allowlisted object's vertex may move. `boxes`: the ruled boxes grown by `grow`; `clamp_y`
    (D5a): design |y| >= y - tol; `floor` (D6 B3) with `tol`: design |x - x0| < r and z <= zc + sqrt(r^2 - (x - x0)^2) - d + tol.
    `floor` with `above` / `on` (ruling-c5-d12 C4, replacing tol): on the base side (before) a vertex is free only at most
    `above` design over the floor cut (rule 1: c4's vertices above it move <= the vertex tolerance); on the candidate side
    (after) only on the cut, within `on` design of its polygon, or within `contact.tol` mm of `contact.object`'s surface
    (rule 2: the vertices the floor and tub-contact cuts create)."""
    V = np.asarray(V, float).reshape(-1, 3); S, sx = bake; m = np.zeros(len(V), bool)
    if spec.get("boxes") == "all":
        m |= inside(V, [[[c - grow for c in lo], [c + grow for c in hi]] for lo, hi in boxes.values()])
    if "clamp_y" in spec:
        c = spec["clamp_y"]; m |= np.abs(V[:, 1]) / S >= c["y"] - c["tol"]
    if "floor" in spec and "tol" in spec["floor"]:
        f = spec["floor"]; dx = (V[:, 0] - sx) / S - f["x0"]; zd = V[:, 2] / S
        m |= (np.abs(dx) < f["r"]) & (zd <= f["zc"] + np.sqrt(np.clip(f["r"] ** 2 - dx ** 2, 0, None)) - f["d"] + f["tol"])
    elif "floor" in spec:
        f = spec["floor"]; h, inx = floor_h(V, f, bake)
        if side == "before":
            m |= inx & (h <= f["above"])
        elif side == "after":
            m |= inx & (np.abs(h) <= f["on"])
            if "contact" in spec:
                if contact is None or len(contact) != len(V):
                    raise SystemExit("regress.py: floor rule 2 needs the candidate's contact distances")
                m |= contact <= spec["contact"]["tol"]
        else:
            raise SystemExit("regress.py: the floor rule needs the side (before / after)")
    return m


def vertex_rule_c5(before, after, out, diff, G, bake, mut=None):
    names = [d["object"] for d in diff if d["allowed"]]
    if not names:
        return []
    vr, rows, near = G["vertex_rule"], [], []
    db, da = (out / "dump_before", out / "dump_after")
    for d in (db, da):
        d.mkdir(parents=True, exist_ok=True)
    fb = blender(before, {"dump": {"names": names, "dir": str(db)}}, out / "info_dump_before")["dump"]
    fa = blender(after, {"dump": {"names": names, "dir": str(da)}}, out / "info_dump_after")["dump"]
    cj = [{"obj": G["objects"][n]["contact"]["object"], "a": fa[n], "out": str(out / f"contact_{names.index(n)}.npy")}
          for n in names if n in fa and "contact" in G["objects"][n]]
    cd = dict(zip([n for n in names if n in fa and "contact" in G["objects"][n]],
                  [np.load(p) for p in blender(after, {"surfdist": cj}, out / "info_contact")["surfdist"]])) if cj else {}
    if mut:   # control (ruling-c5-d12c): one created own-tub vertex slid `slide` mm along the tub, across the floor edge
        n = mut["object"]; A, B = np.load(fa[n]), np.load(fb[n]); V = A["V"].copy(); f = G["objects"][n]["floor"]
        created = np.array([np.min(np.linalg.norm(B["V"] - p, axis=1)) for p in V]) > vr["vertex_tol"]
        h, inx = floor_h(V, f, bake); tub = cd[n] <= G["objects"][n]["contact"]["tol"]; only = created & tub & ~(inx & (np.abs(h) <= f["on"]))
        k = int(np.flatnonzero(only)[np.argmin(h[only])])   # a tub-only vertex: the allowance alone admits it
        grad = np.array([(floor_h(V[k] + e_ * 1e-3, f, bake)[0] - h[k])[0] for e_ in np.eye(3)])
        V[k] = blender(after, {"slide": {"obj": G["objects"][n]["contact"]["object"], "p": V[k].tolist(), "toward": (-grad).tolist(),
                                         "length": mut["slide"]}}, out / "info_slide")["slide"]
        fa = dict(fa); fa[n] = str(out / "slid.npz"); np.savez(fa[n], V=V, F=A["F"])
        cd[n] = np.load(blender(after, {"surfdist": [{"obj": G["objects"][n]["contact"]["object"], "a": fa[n],
                                                      "out": str(out / "contact_slid.npy")}]}, out / "info_contact_slid")["surfdist"][0])
        mut["moved"] = {"vertex": k, "floor_h_d": [float(h[k]), float(floor_h(V[k:k + 1], f, bake)[0][0])]}
    fm = lambda V, n, side: free_mask(V, G["objects"][n], G["boxes"], vr["grow"], bake, side, cd.get(n) if side == "after" else None)
    for n in names:
        B, A = (np.load(fb[n]) if n in fb else None), (np.load(fa[n]) if n in fa else None)
        if B is not None and A is not None and B["V"].shape == A["V"].shape and np.array_equal(B["F"], A["F"]):
            o = ~(fm(B["V"], n, "before") & fm(A["V"], n, "after"))
            mv = float(np.linalg.norm(A["V"] - B["V"], axis=1)[o].max()) if o.any() else 0.0
            rows.append({"object": n, "mode": "same topology", "outside": int(o.sum()), "max_move": mv, "tol": vr["vertex_tol"],
                         "pass": mv <= vr["vertex_tol"]})
        elif B is None or A is None:
            V = (A if B is None else B)["V"]; o = int((~fm(V, n, "after" if B is None else "before")).sum())
            rows.append({"object": n, "mode": "added" if B is None else "removed", "outside": o, "max_move": None, "tol": 0, "pass": o == 0})
        else:
            near.append(n)
    c4 = [n for n in names if n in fa and n in fb and "above" in G["objects"][n].get("floor", {})]
    if c4:   # ruling-c5-d12 C4, as split by the d12 challenger (C01): vertex-to-vertex, not to the opposite surface
        ins = [{"obj": n, "a": fa[n], "out": str(out / f"stock_{names.index(n)}.npy")} for n in c4]
        sdist = dict(zip(c4, [np.load(q) for q in blender(before, {"inside": ins}, out / "info_stock")["inside"]]))
        for n in c4:
            B, A, spec = np.load(fb[n]), np.load(fa[n]), G["objects"][n]; f, tol = spec["floor"], vr["vertex_tol"]
            near_v = lambda P, Q: np.array([np.min(np.linalg.norm(Q - p, axis=1)) for p in P]) if len(P) else np.zeros(0)
            prot = ~fm(B["V"], n, "before"); kept = near_v(B["V"][prot], A["V"])
            mk = float(kept.max()) if len(kept) else 0.0
            rows.append({"object": n, "mode": f"C4-R1 protected c4 vertices kept, vertex to vertex ({int(prot.sum())} protected)",
                         "outside": int((kept > tol).sum()), "max_move": mk, "tol": tol, "pass": mk <= tol})
            created = near_v(A["V"], B["V"]) > tol
            h, inx = floor_h(A["V"], f, bake); fl = inx & (np.abs(h) <= f["on"])
            tub = cd[n] <= spec["contact"]["tol"] if "contact" in spec else np.zeros(len(A["V"]), bool)
            # ruling-c5-d12c: an own-tub vertex also lies in the arch span, not under the floor, and on a face L3 counts
            # (a landing triangle with all 3 vertices on the tub): the contact patch, not any nearest point of the tub
            l3 = np.zeros(len(A["V"]), bool); F_ = A["F"]; l3[np.unique(F_[tub[F_].all(1)])] = True
            tub = tub & inx & (h >= -f["on"]) & l3
            son = spec.get("stock_on", 1e-4); stock = sdist[n] <= son
            good = (fl | tub) & stock; bad = created & ~good
            rows.append({"object": n, "mode": f"C4-R2 created vertices on the floor or the own-tub contact, inside or on the c4 stock"
                         f" ({int(created.sum())} created: {int((created & fl).sum())} floor, {int((created & tub & ~fl).sum())} on the tub contact patch only,"
                         f" {int((created & ~stock).sum())} more than {son} mm outside the c4 stock, worst {float(sdist[n][created].max()) if created.any() else 0.0:.6f})",
                         "outside": int(bad.sum()), "max_move": int(bad.sum()),
                         "tol": 0, "pass": not bad.any()})
    if near:
        job = []
        for side, (P, Q) in enumerate(((fa, fb), (fb, fa))):
            for n in near:
                f = out / f"free_{side}_{names.index(n)}.npy"; np.save(f, fm(np.load(P[n])["V"], n, ("after", "before")[side]))
                job.append({"a": P[n], "b": Q[n], "free": str(f)})
        d = blender(after, {"nearest": job}, out / "info_nearest")["nearest"]
        for i, n in enumerate(near):
            m, tol = max(d[i], d[i + len(near)]), G["objects"][n].get("bvh_tol", vr["bvh_tol"])
            rows.append({"object": n, "mode": "topology changed (two-way nearest)", "outside": None, "max_move": m, "tol": tol, "pass": m <= tol})
    return rows


def main_c5(before, after, out, a):
    """c5 G-regress (ruling-c5-final; D5a, D5c, D6, D7): agents/ref/guard_c5.json, frozen. Outside the ruled boxes'
    projections 0 px silhouette and shade XOR at every guard camera (owner-corner recorded); every object hash-identical
    unless allowlisted (materials and visibility exact); an allowlisted object's vertices outside its free region move
    <= 1e-5 (topology changed: two-way nearest <= bvh_tol, 0.001 on the wing sheets, 1e-5 on the landings). The landings
    also carry C4-R1 (every protected c4 vertex is in the candidate, vertex to vertex, <= vertex_tol) and C4-R2 (every
    vertex the candidate adds lies on the floor polygon or the own-tub contact, and inside or on the c4 stock)."""
    import hashlib
    G = json.loads((REF / "guard_c5.json").read_text())
    views, rec, boxes = tuple(G["cameras"]), set(G["record_only"]), list(G["boxes"].values())
    allowed = set(G["objects"])
    sha_b = hashlib.sha256(before.read_bytes()).hexdigest()
    out.mkdir(parents=True, exist_ok=True)
    _, mb, sb = masks(before, out / "before", views, shade=True)
    _, ma, sa = masks(after, out / "after", views, shade=True)
    ib, ia = blender(before, {"hashes": True}, out / "info_before"), blender(after, {"hashes": True}, out / "info_after")
    hb, ha = ib["hashes"], ia["hashes"]
    bake = ia["bake"]
    fails = [f"before is not the {G['base']} base (sha256 {sha_b[:12]})"] if sha_b != G["base_blend_sha256"] else []
    if abs(ib["bake"][0] - bake[0]) > 1e-9 or abs(ib["bake"][1] - bake[1]) > 1e-9 or not bake[0]:
        fails.append(f"bake differs or missing: before {ib['bake']}, after {bake} (the clamp rules are in design units)")
    rows = judge(mb, ma, boxes, views, sb, sa)
    diff = hash_diff(hb, ha, allowed)
    vrows = vertex_rule_c5(before, after, out, diff, G, bake)

    def failing(rows, diff, vrows):
        return ([f"XOR outside the boxes at {r['view']}: {r['xor_out']} px" for r in rows if r["xor_out"] and r["view"] not in rec] +
                [f"object {d['object']} changed ({', '.join(d['changed'])}), not allowed" for d in diff if not d["allowed"]] +
                [f"vertex rule {v['object']}: {v['mode']}, max {v['max_move']} > {v['tol']} (outside {v['outside']})"
                 for v in vrows if not v["pass"]])
    fails += failing(rows, diff, vrows)
    gsha = hashlib.sha256((REF / "guard_c5.json").read_bytes()).hexdigest()
    md = [f"# G-regress c5: {before} -> {after}", "", f"Base {G['base']} sha256 {G['base_blend_sha256'][:12]}: "
          + ("matches" if sha_b == G["base_blend_sha256"] else "DIFFERS") + f"; guard_c5.json sha256 {gsha[:12]}; bake {bake}", "",
          "Boxes (finished mm): " + "; ".join(f"{k} {v[0]}..{v[1]}" for k, v in G["boxes"].items()), "",
          f"Allowlist ({len(allowed)}): " + ", ".join(sorted(allowed)), "",
          "| view | model px | box share | XOR in box | XOR outside | result |", "|---|---|---|---|---|---|"]
    md += [f"| {r['view']} | {r['model_px']} | {r['box_share_of_model']:.1%} | {r['xor_in_box']} | {r['xor_out']} | "
           f"{'recorded' if r['view'] in rec else 'PASS' if not r['xor_out'] else 'FAIL'} |" for r in rows]
    md += ["", "Changed objects: " + (", ".join(f"{d['object']} ({'/'.join(d['changed'])}; {'allowed' if d['allowed'] else 'NOT ALLOWED'})"
                                              for d in diff) or "none"), ""]
    md += [f"- vertex rule: {v['object']} {v['mode']}, outside {v['outside']}, max {v['max_move']} (tol {v['tol']}) "
           f"{'PASS' if v['pass'] else 'FAIL'}" for v in vrows]
    rep = {"before": str(before), "after": str(after), "scope": "c5", "guard_sha256": gsha, "before_sha256": sha_b, "bake": bake,
           "rows": rows, "hash_diff": diff, "vertex_rule": vrows, "fails": fails}
    cok = True
    if "--controls" in a:
        md += ["", "## Controls (each must FAIL on its named row)", ""]
        rep["controls"] = {}
        W = "L wing front top"
        ctl = (("bonnet_+0.10", {"move": {"regex": r"^Bonnet skin$", "d": [0, 0, .10]}}, "hash"),
               ("hidden_underbody_+0.10", {"move": {"regex": r"^Rear floor pan$", "d": [0, 0, .10]}}, "hash"),
               ("wing_vertex_outside_x_0.10", {"poke": {"name": W, "lo": [-66.0, -30, 0], "hi": [-64.0, -20, 30], "pick": "outermost", "d": [0, 0, .10]}}, "vertex"),
               ("wing_vertex_outside_y_0.10", {"poke": {"name": W, "lo": [-45.0, -30, 10], "hi": [-36.0, -27.9, 22.5], "pick": "outermost", "set_abs_y": 28.6}}, "vertex"),
               ("rear_arch_point_recut_0.20", {"poke": {"name": "L rear arch flange", "lo": [35.5, -30, 21.8], "hi": [37.5, -20, 30], "pick": "outermost", "d": [0, 0, -.20]}}, "hash"),
               ("wing_sheet_off_box_0.002", {"poke": {"name": W, "lo": [-70.0, -30, 0], "hi": [-64.0, -20, 30], "d": [0, 0, .002]}}, "vertex"),
               ("tower_inside_clamp_0.05 (added)", {"poke": {"name": "L strut tower", "lo": [-52, -19.1, 16.0], "hi": [-43, -15.0, 24.0], "pick": "outermost", "d": [0, .05, 0]}}, "vertex"),
               ("landing_above_floor_0.05 (added)", {"poke": {"name": "L bonnet gutter landing", "lo": [-52, -26.5, 23.5], "hi": [-46, -19, 30], "pick": "top", "d": [0, 0, .05]}}, "vertex"),
               ("landing_floor_vertex_lift_0.06d (C4-R2)", {"poke": {"name": "L bonnet gutter landing", "lo": [-50, -25.0, 21.9], "hi": [-48, -24.0, 22.2], "pick": "lowest", "d": [0, 0, .0612]}}, "C4-R2"),
               # the protected c4 vertex nearest the floor (0.1287 d over it, 0.084 mm off the tub): lifted 0.06 d it stays clear of both cuts
               ("landing_protected_vertex_lift_0.06d (C4-R1)", {"poke": {"name": "L bonnet gutter landing", "lo": [-51, -25.0, 21.6], "hi": [-49.5, -23.5, 22.6],
                "at": [-50.39299, -24.10621, 22.12831], "d": [0, 0, .0612]}}, "C4-R1"),
               # ruling-c5-d12c: the created own-tub vertex nearest the floor, slid 0.06 d along the tub across the floor edge
               ("landing_tub_vertex_slide_0.06d (C4-R2)", {"dumpmut": {"object": "L bonnet gutter landing", "slide": .0612}}, "C4-R2"))
        for tag, job, need in ctl:
            cb = out / f"control_{tag.split()[0]}.blend"
            if "dumpmut" in job:   # the blend is unchanged: the mutation is applied to the candidate's dump in vertex_rule_c5
                import shutil
                shutil.copy(after, cb); info = blender(after, {"hashes": True}, out / f"info_{tag.split()[0]}")
            else:
                info = blender(after, dict(job, save=str(cb), hashes=True), out / f"info_{tag.split()[0]}")
            _, mc, sc = masks(cb, out / f"control_{tag.split()[0]}", views, shade=True)
            cr = judge(mb, mc, boxes, views, sb, sc)
            cd = hash_diff(hb, info["hashes"], allowed)
            mu = dict(job["dumpmut"]) if "dumpmut" in job else None
            cv = vertex_rule_c5(before, cb, out / f"control_{tag.split()[0]}", cd, G, bake, mu)
            if mu:
                info["shifted"] = [f"{mu['object']} created own-tub vertex {mu['moved']['vertex']}, floor h {mu['moved']['floor_h_d'][0]:.5f} ->"
                                   f" {mu['moved']['floor_h_d'][1]:.5f} d"]
            xo = sum(r["xor_out"] for r in cr if r["view"] not in rec)
            hbad = [d["object"] for d in cd if not d["allowed"]]
            vbad = [f"{v['object']} max {v['max_move']}" for v in cv if not v["pass"]]
            failed = ({"xor": bool(xo), "hash": bool(hbad), "vertex": bool(vbad)}[need] if not need.startswith("C4-") else
                      any(not v["pass"] and v["mode"].startswith(need) for v in cv))
            if need.startswith("C4-"):
                vbad = [f"{v['object']} {v['mode'][:5]} max {v['max_move']} (outside {v['outside']})" for v in cv if not v["pass"]]
            cok &= failed
            md.append(f"- {tag} ({', '.join(info['shifted'][:3])}): XOR outside {xo} px; objects not allowed {hbad[:4]}; vertex rule"
                      f" fails {vbad[:3]} -> required row `{need}` " + ("FAILS as required" if failed else "PASSED (control broken)"))
            rep["controls"][tag] = {"xor_out": xo, "hash_not_allowed": hbad, "vertex_fails": vbad, "required": need, "failed": failed}
            cb.unlink(missing_ok=True)
    ok = not fails
    md += ["", f"RESULT: {'PASS' if ok else 'FAIL'}" + ("" if cok else " (CONTROLS BROKEN)")] + [f"- {f}" for f in fails[:20]]
    (out / "report.md").write_text("\n".join(md) + "\n")
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    print("\n".join(md))
    sys.exit(0 if ok and cok else 1)


def main():
    a = sys.argv[1:]
    before, after, out = (Path(a[a.index(k) + 1]) for k in ("--before", "--after", "--out"))
    scope = a[a.index("--scope") + 1] if "--scope" in a else sys.exit("regress.py: --scope nose|bonnet|c3|c5 is required")
    if scope == "c3":
        return main_c3(before, after, out, a)
    if scope == "c5":
        return main_c5(before, after, out, a)
    if scope not in ("nose", "bonnet"):
        sys.exit(f"regress.py: unknown scope {scope!r} (nose|bonnet|c3|c5)")
    out.mkdir(parents=True, exist_ok=True)
    rb, mb = masks(before, out / "before")
    ra, ma = masks(after, out / "after")
    ib, ia = blender(before, {}, out / "info_before"), blender(after, {}, out / "info_after")
    lo = np.minimum(np.array(rb["bbox"][0]), np.array(ra["bbox"][0])) - 1.0
    hi = np.maximum(np.array(rb["bbox"][1]), np.array(ra["bbox"][1])) + 1.0
    nose = (lo.tolist(), [STITCH_X, hi[1], hi[2]])
    bon = (np.minimum(ib["bonnet"][0], ia["bonnet"][0]).tolist(), np.maximum(ib["bonnet"][1], ia["bonnet"][1]).tolist())
    boxes = [nose] + ([bon] if scope == "bonnet" else [])
    rows = judge(mb, ma, boxes)
    ok = all(r["frac_out"] <= LIMIT for r in rows)
    md = [f"# G-regress: {before} -> {after}", "",
          f"Scope `{scope}` (world mm): nose x <= {STITCH_X}"
          + (f"; bonnet skin {np.round(bon[0], 2).tolist()} .. {np.round(bon[1], 2).tolist()}" if scope == "bonnet" else ""), "",
          "| view | model px | scope box share | XOR in box | XOR outside | outside / model | limit | result |",
          "|---|---|---|---|---|---|---|---|"]
    md += [f"| {r['view']} | {r['model_px']} | {r['box_share_of_model']:.1%} | {r['xor_in_box']} | {r['xor_out']} | "
           f"{r['frac_out']:.4%} | <= {LIMIT:.2%} | {'PASS' if r['frac_out'] <= LIMIT else 'FAIL'} |" for r in rows]
    rep = {"before": str(before), "after": str(after), "scope": scope, "limit": LIMIT, "boxes": boxes, "rows": rows}
    cok = True
    if "--controls" in a:
        md += ["", "## Controls (1 mm: must FAIL; 0.5 mm: sensitivity record)", ""]
        rep["controls"] = {}
        for tag, sh, need in (("lid_aft_1mm", [1.0, 0, 0], True), ("lid_up_1mm", [0, 0, 1.0], True),
                              ("lid_aft_0.5mm", [0.5, 0, 0], False)):
            cb = out / f"control_{tag}.blend"
            info = blender(after, {"shift": sh, "save": str(cb)}, out / f"info_{tag}")
            _, mc = masks(cb, out / f"control_{tag}")
            cr = judge(mb, mc, boxes)
            worst = max(cr, key=lambda r: r["frac_out"])
            failed = any(r["frac_out"] > LIMIT for r in cr)
            if need:
                cok &= failed
                verdict = "FAIL as required" if failed else "PASSED (control broken)"
            else:
                verdict = "FAIL" if failed else "PASS"
            md.append(f"- boot lid assembly ({len(info['shifted'])} objects) shifted {sh}: "
                      + ", ".join(f"{r['view']} {r['frac_out']:.4%}" for r in cr)
                      + f"; worst {worst['frac_out']:.4%} ({worst['view']}) -> {verdict}")
            rep["controls"][tag] = {"rows": cr, "failed": failed, "required": need}
            cb.unlink(missing_ok=True)
        sens = "0.5 mm" if rep["controls"]["lid_aft_0.5mm"]["failed"] else "1 mm"
        rep["sensitivity"] = sens
        md += ["", f"Sensitivity: G-regress detects a lid-sized {sens} silhouette shift."]
    md += ["", f"RESULT: {'PASS' if ok else 'FAIL'}" + ("" if cok else " (CONTROLS BROKEN)")]
    (out / "report.md").write_text("\n".join(md) + "\n")
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    print("\n".join(md))
    sys.exit(0 if ok and cok else 1)


if __name__ == "__main__":
    if "_worker" in sys.argv:
        worker(json.loads(Path(sys.argv[sys.argv.index("_worker") + 1]).read_text()))
    else:
        main()
