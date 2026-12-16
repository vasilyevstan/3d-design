"""G-owner-rule (c6 Item 0, ruling-c6-final): the owner's trim sheet excludes headlamp wipers and badges.

usage: python3 owner_rule.py --before C5.blend --after CANDIDATE.blend --out DIR [--controls]

Rows, each must PASS on the candidate (before = c5, sha256 5c28effb9f3f...):
  (a) inventory: the candidate's objects are exactly c5's minus REMOVED (the four headlamp-wiper parts and the oval
      badge), with 0 additions;
  (b) every retained object's evaluated mesh, world transform, material slots and visibility hash equals c5's;
  (c) by geometry, not name: no evaluated triangle of any object overlaps the frozen c5 wiper or oval volumes (exact
      triangle/box separating-axis test) beyond the c5 triangles of the retained object of the same name.
  (d) face.py --guard runs in the review packet (review.sh), not here.
--controls evaluates eight mutations, each must FAIL: c5 itself; c5 minus one arm; a blade renamed `R lamp trim`; a blade
merged into the lens; the oval renamed; the oval fused into `Boot lid tail panel`; 0.10 of stock on that retained rear
panel; the lens foot (the `R headlamp` vertices inside the wiper volume) shifted 0.5 in x.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare as C  # noqa: E402

REMOVED = ["L headlamp wiper", "L headlamp wiper arm", "R headlamp wiper", "R headlamp wiper arm", "Rear oval badge"]
WY = (12.01650, 17.44900)
VOLUMES = {   # finished mm, world, frozen from the c5 objects (ruling-c6-final Item 0 (c))
    "wiper R": [[-70.70029, WY[0], 17.03100], [-69.56984, WY[1], 18.57550]],   # R is +y
    "wiper L": [[-70.70029, -WY[1], 17.03100], [-69.56984, -WY[0], 18.57550]],
    "oval": [[71.01598, 13.66832, 21.87951], [71.88591, 17.54441, 23.40955]],
}
# (name, blend: "before" or "after", mutation)
CONTROLS = [
    ("c5_under_excluded", "before", None),
    ("c5_minus_one_arm", "before", {"delete": ["R headlamp wiper arm"]}),
    ("blade_renamed_R_lamp_trim", "before", {"delete": [n for n in REMOVED if n != "R headlamp wiper"],
                                             "rename": ["R headlamp wiper", "R lamp trim"]}),
    ("blade_merged_into_lens", "before", {"delete": [n for n in REMOVED if n != "R headlamp wiper"],
                                          "merge": ["R headlamp wiper", "R headlamp"]}),
    ("oval_renamed", "before", {"delete": [n for n in REMOVED if n != "Rear oval badge"],
                                "rename": ["Rear oval badge", "Rear plate trim"]}),
    ("oval_fused_into_tail_panel", "before", {"delete": [n for n in REMOVED if n != "Rear oval badge"],
                                              "merge": ["Rear oval badge", "Boot lid tail panel"]}),
    ("stock_0.10_on_tail_panel", "after", {"inflate": ["Boot lid tail panel", 0.10]}),
    ("lens_foot_shifted_0.5", "after", {"shift_in": ["R headlamp", "wiper R", [0.5, 0.0, 0.0]]}),
]


def tri_box(T, lo, hi):
    """Exact triangle/AABB overlap (separating axis theorem) for triangles T (n, 3, 3)."""
    c, h = (np.asarray(lo) + np.asarray(hi)) / 2, (np.asarray(hi) - np.asarray(lo)) / 2
    v = T - c
    sep = np.any(v.min(1) > h, 1) | np.any(v.max(1) < -h, 1)
    e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]
    n = np.cross(e[0], e[1])
    sep |= np.abs(np.einsum("ij,ij->i", n, v[:, 0])) > np.abs(n) @ h
    for ei in e:
        for u in np.eye(3):
            a = np.cross(ei, u)
            p = np.einsum("ijk,ik->ij", v, a)
            r = np.abs(a) @ h
            sep |= (p.min(1) > r) | (p.max(1) < -r)
    return ~sep


def worker(job):
    import bpy
    import bmesh
    import hashlib
    from mathutils import Vector
    hx = lambda b: hashlib.sha256(b).hexdigest()[:16]
    m = job.get("mut") or {}
    ob = bpy.data.objects
    dg = bpy.context.evaluated_depsgraph_get()

    def world_mesh(o):
        e = o.evaluated_get(dg); me = e.to_mesh()
        me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32); me.loop_triangles.foreach_get("vertices", tri)
        M = np.array(o.matrix_world)
        W = co @ M[:3, :3].T + M[:3, 3]
        e.to_mesh_clear()
        return W, tri.reshape(-1, 3)

    def merge(src, dst):   # the source's evaluated world mesh appended into the destination's own mesh data
        W, tri = world_mesh(ob[src]); d = ob[dst]
        d.data = d.data.copy()
        inv = d.matrix_world.inverted()
        bm = bmesh.new(); bm.from_mesh(d.data)
        vs = [bm.verts.new(inv @ Vector(p)) for p in W.tolist()]
        for a, b, c in tri.tolist():
            try:
                bm.faces.new((vs[a], vs[b], vs[c]))
            except ValueError:
                pass
        bm.to_mesh(d.data); bm.free()
    for n in m.get("delete", []):
        ob.remove(ob[n], do_unlink=True)
    if m.get("rename"):
        ob[m["rename"][0]].name = m["rename"][1]
        assert m["rename"][1] in ob, m["rename"]
    if m.get("merge"):
        merge(*m["merge"]); ob.remove(ob[m["merge"][0]], do_unlink=True)
    if m.get("inflate"):
        o = ob[m["inflate"][0]]; o.data = o.data.copy()
        s = max(o.matrix_world.to_scale())
        for v in o.data.vertices:
            v.co += v.normal * (m["inflate"][1] / s)
    if m.get("shift_in"):
        name, vol, d = m["shift_in"]; o = ob[name]; o.data = o.data.copy()
        lo, hi = VOLUMES[vol]; inv = o.matrix_world.inverted(); M = o.matrix_world; k = 0
        for v in o.data.vertices:
            p = M @ v.co
            if all(lo[i] <= p[i] <= hi[i] for i in range(3)):
                v.co = inv @ (p + Vector(d)); k += 1
        assert k, f"shift_in: no {name} vertex inside {vol}"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    H, V, B = {}, {}, {}
    for o in ob:
        h = {"transform": hx(repr([round(x, 6) for r in o.matrix_world for x in r]).encode()),
             "materials": hx(repr([(sl.material.name, [round(c, 5) for c in sl.material.diffuse_color]) if sl.material else None
                                   for sl in o.material_slots]).encode()),
             "visibility": hx(repr((bool(o.hide_render), bool(o.hide_viewport), sorted(c.name for c in o.users_collection))).encode())}
        if o.type == "MESH":
            e = o.evaluated_get(dg); me = e.to_mesh()
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
            vi = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", vi)
            h["mesh"] = hx(np.round(co, 5).tobytes() + vi.tobytes())
            e.to_mesh_clear()
            W, tri = world_mesh(o)
            if len(tri):
                T = W[tri]
                for vol, (lo, hi) in VOLUMES.items():
                    hit = tri_box(T, lo, hi)
                    if hit.any():
                        t = np.round(T[hit], 4)
                        t = np.array(sorted(map(tuple, t.reshape(-1, 9).tolist())))
                        V.setdefault(o.name, {})[vol] = {"n": int(hit.sum()), "hash": hx(t.tobytes())}
                B[o.name] = [W.min(0).tolist(), W.max(0).tolist()] if len(W) else None
        H[o.name] = h
    Path(job["result"]).write_text(json.dumps({"hashes": H, "volumes": V, "bounds": B}))


def blender(blend, job, wdir):
    wdir.mkdir(parents=True, exist_ok=True)
    job = dict(job, result=str(wdir / "result.json"))
    (wdir / "job.json").write_text(json.dumps(job))
    p = subprocess.run([C.BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--",
                        "_worker", str(wdir / "job.json")], capture_output=True, text=True)
    (wdir / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0 or not (wdir / "result.json").exists():
        sys.exit(f"owner_rule.py: Blender worker failed (exit {p.returncode}); log {wdir / 'blender.log'}")
    return json.loads((wdir / "result.json").read_text())


def judge(b, a):
    hb, ha = b["hashes"], a["hashes"]
    want = sorted(set(hb) - set(REMOVED))
    added, missing = sorted(set(ha) - set(hb)), sorted(set(want) - set(ha))
    still = sorted(set(REMOVED) & set(ha))
    rows = [{"row": "(a) inventory = c5 minus the 5 removed, 0 additions",
             "detail": f"{len(ha)} objects (want {len(want)}); removed still present {still}; added {added[:4]}; missing {missing[:4]}",
             "pass": not (added or missing or still) and set(REMOVED) <= set(hb)}]
    diff = [(n, [k for k in sorted(set(hb[n]) | set(ha[n])) if hb[n].get(k) != ha[n].get(k)])
            for n in sorted(set(want) & set(ha)) if hb[n] != ha[n]]
    rows.append({"row": "(b) every retained object's mesh, transform, materials and visibility hash = c5",
                 "detail": f"{len(set(want) & set(ha))} retained, {len(diff)} differ {diff[:4]}", "pass": not diff})
    vb, va = b["volumes"], a["volumes"]
    extra = []
    for n, vols in sorted(va.items()):
        for vol, r in sorted(vols.items()):
            ref = vb.get(n, {}).get(vol) if n in want else None
            if ref != r:
                extra.append(f"{n} in {vol}: {r['n']} triangles" + (f" (c5 {ref['n']}, hash differs)" if ref else " (none in c5)"))
    gone = [f"{n} in {vol}" for n in sorted(set(vb) & set(want)) for vol in vb[n] if vol not in va.get(n, {})]
    rows.append({"row": "(c) no evaluated triangle in the frozen wiper/oval volumes beyond c5's retained surfaces",
                 "detail": f"{len(extra)} objects add or change triangles there {extra[:4]}; retained surfaces gone {gone[:4]}",
                 "pass": not extra and not gone})
    return rows


def main():
    a = sys.argv
    before, after, out = (Path(a[a.index(k) + 1]).resolve() for k in ("--before", "--after", "--out"))
    out.mkdir(parents=True, exist_ok=True)
    import hashlib
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    rb = blender(before, {}, out / "before"); ra = blender(after, {}, out / "after")
    # the frozen volumes must hold the c5 objects they stand for
    held = {n: rb["bounds"].get(n) for n in REMOVED}
    vol_of = {"R headlamp wiper": "wiper R", "R headlamp wiper arm": "wiper R", "L headlamp wiper": "wiper L",
              "L headlamp wiper arm": "wiper L", "Rear oval badge": "oval"}
    inside = {n: bool(bb) and all(VOLUMES[vol_of[n]][0][i] - 1e-4 <= bb[0][i] and bb[1][i] <= VOLUMES[vol_of[n]][1][i] + 1e-4
                                  for i in range(3)) for n, bb in held.items()}
    rows = judge(rb, ra)
    rows.insert(0, {"row": "frozen volumes hold the 5 c5 objects", "detail": json.dumps(inside), "pass": all(inside.values())})
    ok = all(r["pass"] for r in rows)
    md = [f"# G-owner-rule (c6 Item 0): {before} -> {after}", "",
          f"before sha256 {sha(before)[:12]}, after sha256 {sha(after)[:12]}; removed {REMOVED}", "",
          "| Row | Result | Detail |", "|---|---|---|"] + [f"| {r['row']} | {'PASS' if r['pass'] else 'FAIL'} | {r['detail']} |" for r in rows]
    ctl = {}
    if "--controls" in a:
        md += ["", "| Control (must FAIL) | Result | Rows failed |", "|---|---|---|"]
        for name, src, mut in CONTROLS:
            rc = blender(before if src == "before" else after, {"mut": mut}, out / f"control_{name}")
            cr = judge(rb, rc)
            failed = [r["row"][:3] for r in cr if not r["pass"]]
            ctl[name] = {"failed": bool(failed), "rows": failed, "detail": [r["detail"] for r in cr if not r["pass"]]}
            md.append(f"| {name} | {'FAILS as required' if failed else 'PASSES: NOT AS REQUIRED'} | {failed} {ctl[name]['detail'][:1]} |")
        ok &= all(c["failed"] for c in ctl.values())
    md += ["", f"RESULT: {'PASS' if ok else 'FAIL'}"]
    (out / "report.md").write_text("\n".join(md) + "\n")
    (out / "report.json").write_text(json.dumps({"before": str(before), "before_sha256": sha(before), "after": str(after),
                                                 "after_sha256": sha(after), "removed": REMOVED, "volumes": VOLUMES,
                                                 "rows": rows, "controls": ctl, "result": "PASS" if ok else "FAIL"}, indent=1))
    print("\n".join(md))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    if "_worker" in sys.argv:
        worker(json.loads(Path(sys.argv[sys.argv.index("_worker") + 1]).read_text()))
    else:
        main()
