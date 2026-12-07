"""G-A3: the wing-front seam step, judged against c1 (c2 lead rulings L2.1 A3 and L2.2-b D4).

  python3 a3.py --blend <blend> --out <dir> [--controls]

Casts vertical rays (-z from z 40) on each side's "wing front top" over |y| 24.00-26.00 every 0.05 at x -62.80, -62.74,
-62.72, -62.715, -62.69, -62.65 (blend frame, the fore/aft sheet seam is at x -62.717).
  riser  = max over |y| 25.10-25.40 of z(x -62.715) - z(x -62.720)          <= c1 + 0.005 = 0.0872
  trough = z(|y| 25.05) - min z over |y| 25.05-25.40, both at x -62.80       <= c1 + 0.002 = 0.0232
c1 measures 0.0822 / 0.0212 (unrounded limits, D4). Worst of L and R. --controls re-measures a copy with the step grown
0.010: the seam-edge vertex nearest |y| 25.25 at x -62.717 of the top sheet hit at x -62.715 (the aft sheet, the step's
upper side; the fore sheet runs under it, so raising a fore-sheet vertex would shrink the step) raised 0.010 on both
sides; its riser row must FAIL.
Certifies only the size of this inherited step (OPEN for the seam rewrite), not the shape around it.
"""
import json
import subprocess
import sys
from pathlib import Path

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
XS = (-62.80, -62.74, -62.72, -62.715, -62.69, -62.65)
RISER_C1, TROUGH_C1 = 0.0822, 0.0212
RISER_MAX, TROUGH_MAX = RISER_C1 + 0.005, TROUGH_C1 + 0.002


def worker(job):
    import bpy
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    res = {}
    for side, sg in (("L", -1), ("R", 1)):
        o = bpy.data.objects[f"{side} wing front top"]
        if job["mutate"] == "raise":
            # the top sheet aft of the seam (the riser's upper side): its seam-edge vertex nearest |y| 25.25 goes up 0.010
            M, Mi = o.matrix_world, o.matrix_world.inverted()
            b0 = bmesh.new()
            b0.from_mesh(o.data)
            b0.transform(M)
            b0.faces.ensure_lookup_table()
            b0.verts.ensure_lookup_table()
            hit = BVHTree.FromBMesh(b0).ray_cast(Vector((-62.715, sg * 25.25, 40)), Vector((0, 0, -1)))
            seam = [v.index for v in b0.faces[hit[2]].verts if abs(v.co.x + 62.717) < 0.002]
            v = o.data.vertices[min(seam, key=lambda i: abs(b0.verts[i].co.y - sg * 25.25))]
            w = M @ v.co
            w.z += 0.010
            v.co = Mi @ w
            o.data.update()
            res[side + "_raised"] = [round(c, 4) for c in w]
        dg = bpy.context.evaluated_depsgraph_get()
        m = o.evaluated_get(dg).to_mesh()
        bm = bmesh.new()
        bm.from_mesh(m)
        bm.transform(o.matrix_world)
        t = BVHTree.FromBMesh(bm)
        rows = []
        for i in range(41):
            y = sg * (24.0 + i * 0.05)
            zs = []
            for x in XS:
                h = t.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)))
                zs.append(h[0].z if h[0] else None)
            rows.append([abs(y)] + zs)
        res[side] = rows
    Path(job["result"]).write_text(json.dumps(res))


def measure(rows):
    c = {x: i + 1 for i, x in enumerate(XS)}
    band = [r for r in rows if 25.10 - 1e-6 <= r[0] <= 25.40 + 1e-6]
    if any(r[c[-62.715]] is None or r[c[-62.72]] is None for r in band):
        return None, None
    riser = max(r[c[-62.715]] - r[c[-62.72]] for r in band)
    tr = [r for r in rows if 25.05 - 1e-6 <= r[0] <= 25.40 + 1e-6]
    if any(r[c[-62.80]] is None for r in tr):
        return riser, None
    trough = tr[0][c[-62.80]] - min(r[c[-62.80]] for r in tr)
    return riser, trough


def run(blend, out, mutate=None, tag="main"):
    w = Path(out) / f"worker_{tag}"
    w.mkdir(parents=True, exist_ok=True)
    job = {"mutate": mutate, "result": str(w / "result.json")}
    (w / "job.json").write_text(json.dumps(job))
    p = subprocess.run([BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--",
                        "_worker", str(w / "job.json")], capture_output=True, text=True)
    (w / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0 or not (w / "result.json").exists():
        sys.exit(f"a3.py: Blender worker failed (exit {p.returncode}); log {w / 'blender.log'}")
    res = json.loads((w / "result.json").read_text())
    m = {s: measure(res[s]) for s in "LR"}
    rs, ts = [m[s][0] for s in "LR"], [m[s][1] for s in "LR"]
    riser = None if None in rs else max(rs)
    trough = None if None in ts else max(ts)
    return res, m, [("A3 riser (x -62.715 vs -62.720, |y| 25.10-25.40)", riser, RISER_MAX),
                    ("A3 trough (x -62.80, |y| 25.05-25.40)", trough, TROUGH_MAX)]


def fmt(v):
    return "no hit" if v is None else f"{v:.4f}"


def main():
    a = sys.argv[1:]
    blend, out = Path(a[a.index("--blend") + 1]), Path(a[a.index("--out") + 1])
    out.mkdir(parents=True, exist_ok=True)
    res, m, rows = run(blend, out)
    ok = all(v is not None and v <= lim for _, v, lim in rows)
    md = [f"# G-A3 seam step: {blend}", "", "| check | value | limit (c1 + tol) | result |", "|---|---|---|---|"]
    md += [f"| {n} | {fmt(v)} | <= {lim:.4f} | {'PASS' if v is not None and v <= lim else 'FAIL'} |" for n, v, lim in rows]
    md += ["", "Per side (riser / trough): " + ", ".join(f"{s} {fmt(m[s][0])} / {fmt(m[s][1])}" for s in "LR")]
    rep = {"blend": str(blend), "rows": [{"check": n, "value": v, "limit": lim} for n, v, lim in rows],
           "per_side": m, "c1": {"riser": RISER_C1, "trough": TROUGH_C1}}
    cok = True
    if "--controls" in a:
        _, cm, crows = run(blend, out, "raise", "control_raise")
        r = crows[0][1]
        cfail = r is None or r > crows[0][2]
        cok = cfail
        md += ["", "## Controls (must FAIL)", "",
               f"- aft sheet's seam vertex nearest |y| 25.25 at x -62.717 raised 0.010: riser {fmt(r)} -> "
               f"{'FAIL as required' if cfail else 'PASSED (control broken)'}"]
        rep["control_raise"] = {"riser": r, "failed": cfail}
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
