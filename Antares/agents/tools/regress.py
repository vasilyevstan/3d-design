"""G-regress (round 18 final ruling, D03; lead rulings L2.2-c): nothing outside the candidate's scope moved.

  python3 regress.py --before <blend> --after <blend> --out <dir> --scope nose|bonnet|c3 [--controls]

  python3 regress.py --before <c2 blend> --after <blend> --out <dir> --scope c3 --items 3[,2[,4]] [--controls]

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
            out = ~inside(A["V"], q["boxes"])
            d = 0.0
            if out.any() and len(B["F"]):
                t = BVHTree.FromPolygons(B["V"].tolist(), B["F"].tolist())
                d = max(t.find_nearest(Vector(p))[3] for p in A["V"][out].tolist())
            elif out.any():
                d = float("inf")
            res["nearest"].append(float(d))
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


def main():
    a = sys.argv[1:]
    before, after, out = (Path(a[a.index(k) + 1]) for k in ("--before", "--after", "--out"))
    scope = a[a.index("--scope") + 1] if "--scope" in a else sys.exit("regress.py: --scope nose|bonnet|c3 is required")
    if scope == "c3":
        return main_c3(before, after, out, a)
    if scope not in ("nose", "bonnet"):
        sys.exit(f"regress.py: unknown scope {scope!r} (nose|bonnet|c3)")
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
