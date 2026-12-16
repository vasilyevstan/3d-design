"""G-J (round 18 c5, ruling-c5-final W5 and section 0): the non-shell build's wheels are the fresh mechanical c4's.

  python3 gj_probe.py --base <mechanical c4 Antares.blend> --cand <non-shell Antares.blend> --out <new dir> [--controls]

Both blends are copied into --out with their data/geometry.json, so scripts/check_motion.py writes its data/motion.json
there and never into the build folders.
Rows:
  J1  every wheel object (the objects of the four wheel collections and the fixed parts named `<L|R>_<front|rear>_wheel
      ...`, e.g. the spindle and the snip-off print stem) is present in both builds, in the same collections, with the
      same world transform, parent and material slots, and its evaluated world vertices are hash-identical, or have the
      same topology and drift <= 0.00001 per vertex.
  J2  check_motion (361 poses per wheel) on the candidate gives exactly the base's intersection pairs with the same
      angle ranges (the 24 wheel-to-fixed pairs, reported OPEN, and the inherited lid and door pairs: no new pair from
      W4), the same independent pair contacts and components; and at rest every wheel pair's BVH-overlapping
      triangle-pair count equals the base's (an identical pair name cannot hide a deeper overlap).
Controls (--controls; each must FAIL its row): a 0.20 d protrusion grown inboard from the back of `L front hub plate`
(same object): J1; `L front perforated wheel face` moved 0.10 deeper into the spindle (inboard): J1; a new fixed tab
0.05 into the top of `L front tyre`: J2.
Certifies that Phase B's wheels and joints are unchanged by c5. NOT that they work: the 24 pairs stay OPEN (DO NOT
PRINT stands; the joint changes in c5J). Exit 0 PASS, 1 FAIL, 2 usage.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "scripts"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
FIN = 1.02002
WHEELS = ("L_front_wheel", "L_rear_wheel", "R_front_wheel", "R_rear_wheel")


def worker(job):
    import bpy
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree
    res = {}
    m = job.get("mutate")
    if m == "protrude":   # 0.20 d bump on the hub plate's back face, nearest the axle, grown inboard
        o = bpy.data.objects["L front hub plate"]
        if o.data.users > 1:
            o.data = o.data.copy()
        M, Mi = o.matrix_world, o.matrix_world.inverted(); W = [(v, M @ v.co) for v in o.data.vertices]
        yb = max(w.y for _, w in W); cx = sum(w.x for _, w in W) / len(W); cz = sum(w.z for _, w in W) / len(W)
        back = sorted((((w.x - cx) ** 2 + (w.z - cz) ** 2, i) for i, (v, w) in enumerate(W) if w.y >= yb - .01))[:6]
        for _, i in back:
            v, w = W[i]; v.co = Mi @ (w + Vector((0, .20 * FIN, 0)))
        o.data.update(); res["mutated"] = f"L front hub plate: {len(back)} back-face vertices +{.20 * FIN:.3f} y (inboard)"
    elif m == "face":     # the face 0.10 deeper into the spindle: inboard is +y on the left
        o = bpy.data.objects["L front perforated wheel face"]
        o.matrix_world = Matrix.Translation((0, .10, 0)) @ o.matrix_world
        res["mutated"] = "L front perforated wheel face +0.10 y (inboard)"
    elif m == "tab":      # a new fixed part touching the tyre's top
        dg = bpy.context.evaluated_depsgraph_get(); t = bpy.data.objects["L front tyre"].evaluated_get(dg)
        P = [t.matrix_world @ v.co for v in t.data.vertices]; top = max(P, key=lambda p: p.z)
        cy = (min(p.y for p in P) + max(p.y for p in P)) / 2
        me = bpy.data.meshes.new("ctl fixed tab"); lo = (top.x - .5, cy - .5, top.z - .05); hi = (top.x + .5, cy + .5, top.z + .95)
        vs = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        me.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new("ctl fixed tab", me); bpy.data.collections["Fixed"].objects.link(ob)
        res["mutated"] = f"ctl fixed tab in Fixed: {[round(c, 3) for c in lo]}..{[round(c, 3) for c in hi]}"
    if m:
        bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=job["save"], copy=True)
    bpy.context.scene.frame_set(1); dg = bpy.context.evaluated_depsgraph_get()
    names = set()
    for g in WHEELS:
        c = bpy.data.collections.get(g.replace("_", " ").title())
        names |= {o.name for o in (c.objects if c else []) if o.type == "MESH"}
    names |= {o.name for o in bpy.data.objects if o.type == "MESH" and o.name.split(" ")[0] in WHEELS}
    objs, trees = {}, {}
    for n in sorted(names):
        o = bpy.data.objects[n]; e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        Mw = np.array(o.matrix_world); co = co @ Mw[:3, :3].T + Mw[:3, 3]
        tri = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
        f = Path(job["dir"]) / f"{len(objs)}.npz"; np.savez(f, V=co, F=tri)
        objs[n] = {"file": str(f), "collections": sorted(c.name for c in o.users_collection), "parent": o.parent.name if o.parent else None,
                   "transform": [round(x, 7) for r in o.matrix_world for x in r],
                   "materials": [s.material.name if s.material else None for s in o.material_slots],
                   "sha": hashlib.sha256(np.round(co, 6).tobytes() + tri.tobytes()).hexdigest()}
        trees[n] = BVHTree.FromPolygons(co.tolist(), tri.tolist(), all_triangles=True)
        e.to_mesh_clear()
    res["objects"] = objs
    over = {}

    def tree(n):
        if n not in trees:
            o = bpy.data.objects.get(n)
            if o is None or o.type != "MESH":
                return None
            e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
            trees[n] = BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(x.vertices) for x in me.loop_triangles], all_triangles=True)
            e.to_mesh_clear()
        return trees[n]
    for a, b in job.get("pairs", []):   # rest-pose overlap of each wheel pair, by triangle pairs
        ta, tb = tree(a), tree(b)
        over[f"{a} | {b}"] = len(ta.overlap(tb)) if ta and tb else None
    res["overlap"] = over
    Path(job["result"]).write_text(json.dumps(res))


def blender(blend, job, wdir, script=None):
    wdir.mkdir(parents=True, exist_ok=True)
    job = dict(job, result=str(wdir / "result.json"), dir=str(wdir))
    (wdir / "job.json").write_text(json.dumps(job))
    p = subprocess.run([BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--", "_worker",
                        str(wdir / "job.json")], capture_output=True, text=True)
    (wdir / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode or not (wdir / "result.json").exists():
        sys.exit(f"gj_probe: Blender worker failed ({p.returncode}); log {wdir / 'blender.log'}")
    return json.loads((wdir / "result.json").read_text())


def stage(blend, dest):
    """A blend in its own folder with data/geometry.json, so check_motion writes there."""
    (dest / "data").mkdir(parents=True, exist_ok=True)
    if blend.resolve() != (dest / "Antares.blend").resolve():
        shutil.copy2(blend, dest / "Antares.blend")
    shutil.copy2(blend.parent / "data" / "geometry.json", dest / "data" / "geometry.json")
    return dest / "Antares.blend"


def motion(blend):
    log = blend.parent / "check_motion.log"; mj = blend.parent / "data" / "motion.json"; mj.unlink(missing_ok=True)
    p = subprocess.run([BLENDER, "-b", str(blend), "--factory-startup", "-P", str(SCRIPTS / "check_motion.py")], capture_output=True, text=True)
    log.write_text(p.stdout + p.stderr)
    if not mj.exists() or "INTERSECTIONS" not in p.stdout:
        sys.exit(f"gj_probe: check_motion produced no motion.json; log {log}")
    return json.loads(mj.read_text())


def pairs_of(m):
    """The wheel pairs of a motion record, as (wheel object, other object)."""
    out = []
    for k in m["intersections"]:
        a, b = (s.split(": ", 1) for s in k.split(" | "))
        if a[0] in WHEELS or b[0] in WHEELS:
            out.append((a[1], b[1]) if a[0] in WHEELS else (b[1], a[1]))
    return out


def j1(ib, ic):
    bad, same, drift = [], 0, []
    for n in sorted(set(ib["objects"]) | set(ic["objects"])):
        b, c = ib["objects"].get(n), ic["objects"].get(n)
        if b is None or c is None:
            bad.append(f"{n}: {'added' if b is None else 'removed'}"); continue
        for k in ("collections", "parent", "materials"):
            if b[k] != c[k]:
                bad.append(f"{n}: {k} {b[k]} -> {c[k]}")
        if max(abs(x - y) for x, y in zip(b["transform"], c["transform"])) > 1e-5:
            bad.append(f"{n}: transform")
        if b["sha"] == c["sha"]:
            same += 1; continue
        B, C = np.load(b["file"]), np.load(c["file"])
        if B["V"].shape != C["V"].shape or not np.array_equal(B["F"], C["F"]):
            bad.append(f"{n}: topology {B['V'].shape[0]}/{len(B['F'])} -> {C['V'].shape[0]}/{len(C['F'])}"); continue
        d = float(np.linalg.norm(B["V"] - C["V"], axis=1).max()); drift.append((n, d))
        if d > 1e-5:
            bad.append(f"{n}: drift {d:.6f}")
    return not bad, f"{len(ib['objects'])} wheel objects: {same} hash-identical, drift {[(n, round(d, 7)) for n, d in drift][:4]}; failing {bad[:6]}"


def j2(mb, mc, ob, oc):
    bad = []
    kb, kc = set(mb["intersections"]), set(mc["intersections"])
    bad += [f"new pair {k}" for k in sorted(kc - kb)] + [f"lost pair {k}" for k in sorted(kb - kc)]
    bad += [f"range {k}: {mb['intersections'][k]} -> {mc['intersections'][k]}" for k in sorted(kb & kc) if mb["intersections"][k] != mc["intersections"][k]]
    for key in ("independent_pair_contacts", "combined_contacts"):
        if mb[key] != mc[key]:
            bad.append(f"{key} differ ({len(mb[key])} -> {len(mc[key])})")
    cb = {g: sorted(len(x) for x in v) for g, v in mb["components"].items()}; cc = {g: sorted(len(x) for x in v) for g, v in mc["components"].items()}
    if cb != cc:
        bad.append(f"components {cb} -> {cc}")
    bad += [f"rest overlap {k}: {ob.get(k)} -> {oc.get(k)}" for k in sorted(set(ob) | set(oc)) if ob.get(k) != oc.get(k)]
    nw = len(pairs_of(mc)); gb, gc = mb["sampled_closed_gaps_below_0.32_mm"], mc["sampled_closed_gaps_below_0.32_mm"]
    gd = [k for k in sorted(set(gb) | set(gc)) if gb.get(k) != gc.get(k)]
    return not bad, (f"{len(kc)} intersection pairs ({nw} wheel pairs, OPEN; base {len(kb)} / {len(pairs_of(mb))}); rest overlaps "
                     f"{sum(v or 0 for v in oc.values())} triangle pairs over {len(oc)} wheel pairs; failing {bad[:6]}; diagnostic: closed gaps"
                     f" < 0.32 {len(gb)} -> {len(gc)}, differing {gd[:3]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", required=True, type=Path); ap.add_argument("--cand", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path); ap.add_argument("--controls", action="store_true")
    a = ap.parse_args()
    if a.out.exists() and any(a.out.iterdir()):
        print(f"gj_probe: {a.out} is not empty; use a new folder"); return 2
    from concurrent.futures import ThreadPoolExecutor
    bb, bc = stage(a.base, a.out / "base"), stage(a.cand, a.out / "cand")
    ctl = [("protrude", "J1"), ("face", "J1"), ("tab", "J2")] if a.controls else []
    blends = {"base": bb, "cand": bc}
    for m, _ in ctl:
        d = a.out / f"ctl_{m}"; stage(a.cand, d); (d / "Antares.blend").unlink()
        blender(bc, {"mutate": m, "save": str(d / "Antares.blend")}, d / "mutate"); blends[m] = d / "Antares.blend"
    with ThreadPoolExecutor(max_workers=4) as ex:
        mo = dict(zip(blends, ex.map(motion, blends.values())))
    pairs = sorted(set(pairs_of(mo["base"])))
    info = {k: blender(b, {"pairs": pairs}, b.parent / "dump") for k, b in blends.items()}
    rows = [("J1 wheel objects identical",) + j1(info["base"], info["cand"]),
            ("J2 motion pairs and overlaps",) + j2(mo["base"], mo["cand"], info["base"]["overlap"], info["cand"]["overlap"])]
    crow = []
    for m, need in ctl:
        r = {"J1": j1(info["base"], info[m]), "J2": j2(mo["base"], mo[m], info["base"]["overlap"], info[m]["overlap"])}[need]
        mut = json.loads((a.out / f"ctl_{m}" / "mutate" / "result.json").read_text())["mutated"]
        crow.append((m, need, not r[0], mut, r[1]))
    sha = {k: hashlib.sha256(b.read_bytes()).hexdigest()[:12] for k, b in (("base", a.base), ("cand", a.cand))}
    ok = all(r[1] for r in rows) and all(c[2] for c in crow)
    lines = [f"# G-J: {'PASS' if ok else 'FAIL'}", "", f"base {a.base} sha {sha['base']}; candidate {a.cand} sha {sha['cand']}", "",
             "| Row | Result | Detail |", "|---|---|---|"] + [f"| {r[0]} | {'PASS' if r[1] else 'FAIL'} | {r[2]} |" for r in rows]
    if crow:
        lines += ["", "| Control | Must fail | Result | Mutation | Detail |", "|---|---|---|---|---|"] + \
                 [f"| {m} | {n} | {'FAILS as required' if f else 'DID NOT FAIL'} | {mu} | {d} |" for m, n, f, mu, d in crow]
    lines += ["", "The wheel pairs (OPEN, inherited; DO NOT PRINT stands):"] + [f"- {x} | {y}: rest overlap {info['cand']['overlap'].get(f'{x} | {y}')}" for x, y in pairs]
    (a.out / "report.md").write_text("\n".join(lines) + "\n")
    (a.out / "report.json").write_text(json.dumps({"sha": sha, "rows": [{"row": r[0], "pass": r[1], "detail": r[2]} for r in rows],
                                                  "controls": [{"name": m, "must_fail": n, "failed": f, "mutation": mu, "detail": d} for m, n, f, mu, d in crow]}, indent=1))
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    if "_worker" in sys.argv:
        worker(json.loads(Path(sys.argv[sys.argv.index("_worker") + 1]).read_text()))
    else:
        sys.exit(main())
