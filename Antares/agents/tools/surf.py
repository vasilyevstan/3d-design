"""G-surface numeric (final ruling G-surface; lead L2.3-a box, L2.3 close §3 method): sections of the `Bonnet skin` top.

  python3 surf.py --blend <blend> --out <dir> [--box corner|crown|midcrown] [--controls] [--bump-control X Y ...]
  python3 surf.py --box item3 --blend <blend> --out <dir> [--controls] [--freeze]   (c3 Item 3 gates: see surf3.py)
                  [--bump X Y]   (one control as the main reading: the gate runner inverts it, the row passes on FAIL)

The top z comes from vertical rays (-z from z 60) on `Bonnet skin` only, every 0.25 mm along each section; a section
splits into runs where a ray misses; a section with no hit (x -68 in the corner box: the corner has turned back) is
recorded, and the tool fails closed only if the whole box has none. Per run, at stencil h = 0.5 mm (k = 2 samples):
  d2[i] = z[i+2] - 2 z[i] + z[i-2]                      inflections     = sign changes of d2 over |d2| > EPS2 (2e-3)
  d3[i] = d2[i+2] - d2[i]                                curvature extrema = sign changes of d3 over |d3| > EPS3 (5e-3)
Each section (sum over its runs) must read <= 1 inflection and <= 1 curvature extremum.
The 0.25 mm stencil of the first ruling reads triangulation noise (L and R agree to 4 um, d2 alternates +-3e-3), so the
close ruling set h 0.5 and added the d3 reading, which sees a box-wide dome that an inflection count cannot.

Boxes (blend frame, R = +y):
  corner  x -68..-62, |y| 19-22.6 (L2.3): x-sections at |y| 19, 20, 21, 22 over x -68..-62; y-sections at x -68..-62
          every 1 mm over |y| 19-22.5; both sides. Controls: 0.2 mm Gaussian bump (sigma 1.5) added in memory to the
          skin's vertices at (-65, 20.8) and (-63, 20.8); each must FAIL.
  crown   x -72..-62, |y| <= 18 (L2.4, D7): x-sections on the centreline and at |y| 10 and 18 over x -72..-62, both
          sides. Each section must also read as one continuous run with >= 20 hits. Controls (-66, 0) and (-64, 10).
  midcrown x -62..-46 (L2.4 ruling R-c): x-sections on the centreline and at |y| 10 and 18, both sides. Verdict:
          <= 1 inflection per section and each section one continuous run over the full box; curvature extrema are
          recorded, not judged (facet-row extrema at 0.5 mm spacing). Controls (inflections on the bumped section, C5):
          (-58,0) 4, (-52,0) 2, (-50,10) 2, (-56,18) 7, (-54,-10) 6, (-48,0) 3, (-60,-18) 3. The L2.3 final must FAIL.
          Labelled blind: a bump that adds no inflection; a bump between sections.
--bump-control X Y (repeatable) replaces the box's default controls.

Certifies no ripple or bump of >= 0.05 mm (sigma <= 1.5) that crosses a section in the box. It does NOT certify a bump
that falls between sections in the steep roll (an offline 0.1 mm sigma 0.75 bump at (-66, 21.5) passes): the zebra
renders cover that gap. NOT the absolute shape.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
STEP, K, EPS2, EPS3 = 0.25, 2, 2e-3, 5e-3
BUMP_A, BUMP_S = 0.2, 1.5
CONTROLS = {"corner": [(-65.0, 20.8), (-63.0, 20.8)], "crown": [(-66.0, 0.0), (-64.0, 10.0)],
            "midcrown": [(-58.0, 0.0), (-52.0, 0.0), (-50.0, 10.0), (-56.0, 18.0), (-54.0, -10.0), (-48.0, 0.0),
                         (-60.0, -18.0)]}
CROWN_MIN_HITS = 20


def st(a, b):
    return [round(a + STEP * i, 4) for i in range(int(round((b - a) / STEP)) + 1)]


def sections(box):
    out = {}
    if box == "corner":
        for s, sd in ((1, "R"), (-1, "L")):
            for ay in (19.0, 20.0, 21.0, 22.0):
                out[f"x-sec |y| {ay:g} {sd}"] = [(x, s * ay) for x in st(-68.0, -62.0)]
            for x in (-68.0, -67.0, -66.0, -65.0, -64.0, -63.0, -62.0):
                out[f"y-sec x {x:g} {sd}"] = [(x, s * y) for y in st(19.0, 22.5)]
    elif box in ("crown", "midcrown"):
        x0, x1 = (-72.0, -62.0) if box == "crown" else (-62.0, -46.0)
        out["x-sec centreline"] = [(x, 0.0) for x in st(x0, x1)]
        for s, sd in ((1, "R"), (-1, "L")):
            for ay in (10.0, 18.0):
                out[f"x-sec |y| {ay:g} {sd}"] = [(x, s * ay) for x in st(x0, x1)]
    else:
        sys.exit(f"surf.py: unknown box {box!r}")
    return out


def worker(job):
    import math
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    o = bpy.data.objects.get("Bonnet skin")
    if o is None or o.type != "MESH":
        sys.exit("surf.py worker: no mesh object named 'Bonnet skin'")
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    M = o.matrix_world
    V = [M @ v.co for v in me.vertices]
    if job["bump"]:
        cx, cy = job["bump"]
        V = [Vector((p.x, p.y, p.z + BUMP_A * math.exp(-((p.x - cx) ** 2 + (p.y - cy) ** 2) / (2 * BUMP_S ** 2))))
             for p in V]
    bvh = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(f.vertices) for f in me.polygons])
    res = {}
    for name, pts in job["sections"].items():
        row = []
        for x, y in pts:
            h = bvh.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
            row.append(None if h[0] is None else h[0].z)
        res[name] = row
    Path(job["result"]).write_text(json.dumps(res))


def changes(v, eps, pts):
    keep = [(np.sign(d), p) for d, p in zip(v, pts) if abs(d) > eps]
    return [p for (a, p), (b, _) in zip(keep, keep[1:]) if a != b]


def read(pts, z):
    runs, cur = [], []
    for p, v in zip(pts, z):
        if v is None:
            if cur:
                runs.append(cur)
            cur = []
        else:
            cur.append((p, v))
    if cur:
        runs.append(cur)
    infl, ext, d2max, d3max = [], [], 0.0, 0.0
    for r in runs:
        zz = np.array([v for _, v in r])
        if len(zz) < 2 * K + 1:
            continue
        d2 = zz[2 * K:] - 2 * zz[K:-K] + zz[:-2 * K]
        p2 = [r[i + K][0] for i in range(len(d2))]
        infl += changes(d2, EPS2, p2)
        d2max = max(d2max, float(np.abs(d2).max()))
        if len(d2) > K:
            d3 = d2[K:] - d2[:-K]
            ext += changes(d3, EPS3, [r[i + 2 * K][0] for i in range(len(d3))])
            d3max = max(d3max, float(np.abs(d3).max()))
    return {"inflections": len(infl), "extrema": len(ext), "runs": len(runs), "hits": sum(len(r) for r in runs),
            "stations": len(pts),
            "d2max": round(d2max, 5), "d3max": round(d3max, 5),
            "at_inflections": [[round(c, 2) for c in p] for p in infl[:8]],
            "at_extrema": [[round(c, 2) for c in p] for p in ext[:8]],
            "profile": [[round(p[0], 2), round(p[1], 2), round(v, 5)] for r in runs for p, v in r]}


def run(blend, out, box, bump=None, tag="main"):
    w = Path(out) / f"worker_{tag}"
    w.mkdir(parents=True, exist_ok=True)
    secs = sections(box)
    job = {"bump": bump, "sections": secs, "result": str(w / "result.json")}
    (w / "job.json").write_text(json.dumps(job))
    p = subprocess.run([BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--",
                        "_worker", str(w / "job.json")], capture_output=True, text=True)
    (w / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0 or not (w / "result.json").exists():
        sys.exit(f"surf.py: Blender worker failed (exit {p.returncode}); log {w / 'blender.log'}")
    z = json.loads((w / "result.json").read_text())
    return {n: read(secs[n], z[n]) for n in secs}


def verdict(res, box="corner"):
    if box == "midcrown":
        bad = [n for n, r in res.items() if r["inflections"] > 1 or r["runs"] != 1 or r["hits"] != r["stations"]]
    elif box == "crown":
        bad = [n for n, r in res.items()
               if r["inflections"] > 1 or r["extrema"] > 1 or r["runs"] != 1 or r["hits"] < CROWN_MIN_HITS]
    else:
        bad = [n for n, r in res.items() if r["inflections"] > 1 or r["extrema"] > 1]
    if not sum(r["hits"] for r in res.values()):
        bad.append("no hits in the box")
    return not bad, bad


def main():
    a = sys.argv[1:]
    blend, out = Path(a[a.index("--blend") + 1]), Path(a[a.index("--out") + 1])
    box = a[a.index("--box") + 1] if "--box" in a else "corner"
    ctl = [(float(a[i + 1]), float(a[i + 2])) for i, t in enumerate(a) if t == "--bump-control"] or CONTROLS[box]
    bump = (float(a[a.index("--bump") + 1]), float(a[a.index("--bump") + 2])) if "--bump" in a else None
    out.mkdir(parents=True, exist_ok=True)
    res = run(blend, out, box, bump)
    ok, bad = verdict(res, box)
    rule = {"midcrown": "inflections <= 1 per section, one continuous run over the full box (extrema recorded, not judged)",
            "crown": f"each <= 1 per section, one continuous run with >= {CROWN_MIN_HITS} hits",
            "corner": "each <= 1 per section"}[box]
    md = [f"# G-surface numeric, {box} box: {blend}" + (f" (CONTROL: {BUMP_A} mm bump, sigma {BUMP_S}, at {bump})" if bump else ""), "",
          f"Stencil h {K * STEP} mm; inflections over |d2| > {EPS2:g}, curvature extrema over |d3| > {EPS3:g}; {rule}.", "",
          "| section | runs | hits | inflections | curvature extrema | d2 max | d3 max | result |", "|---|---|---|---|---|---|---|---|"]
    md += [f"| {n} | {r['runs']} | {r['hits']} | {r['inflections']} | {r['extrema']} | {r['d2max']:.4f} | {r['d3max']:.4f} | "
           f"{'FAIL' if n in bad else 'PASS' if r['hits'] else 'no skin (recorded)'} |" for n, r in res.items()]
    md += ["", f"Max inflections {max(r['inflections'] for r in res.values())}, "
           f"max curvature extrema {max(r['extrema'] for r in res.values())}."]
    rep = {"blend": str(blend), "box": box, "bump": bump, "stencil_mm": K * STEP, "eps2": EPS2, "eps3": EPS3, "sections": res,
           "failing": bad}
    cok = True
    if "--controls" in a:
        if not ctl:
            sys.exit(f"surf.py: the {box} box has no ruled controls; pass --bump-control X Y")
        md += ["", f"## Controls (must FAIL): {BUMP_A} mm Gaussian bump, sigma {BUMP_S}, added in memory", ""]
        rep["controls"] = []
        for cx, cy in ctl:
            cr = run(blend, out, box, (cx, cy), f"bump_{cx:g}_{cy:g}")
            cpass, cbad = verdict(cr, box)
            m2 = max(r["inflections"] for r in cr.values())
            m3 = max(r["extrema"] for r in cr.values())
            cok = cok and not cpass
            md.append(f"- bump at ({cx:g}, {cy:g}): max inflections {m2}, max curvature extrema {m3}, failing "
                      f"{len(cbad)} {cbad[:4]} -> {'FAIL as required' if not cpass else 'PASSED (control broken)'}")
            rep["controls"].append({"centre": [cx, cy], "max_inflections": m2, "max_extrema": m3, "failing": cbad,
                                    "failed": not cpass})
    md += ["", f"RESULT: {'PASS' if ok else 'FAIL'}" + ("" if cok else " (CONTROLS BROKEN)")]
    (out / "report.md").write_text("\n".join(md) + "\n")
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    print("\n".join(md))
    sys.exit(0 if ok and cok else 1)


if __name__ == "__main__":
    if "_worker" in sys.argv:
        worker(json.loads(Path(sys.argv[sys.argv.index("_worker") + 1]).read_text()))
    elif "_worker3" in sys.argv:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import surf3
        surf3.worker(json.loads(Path(sys.argv[sys.argv.index("_worker3") + 1]).read_text()))
    elif "--box" in sys.argv and sys.argv[sys.argv.index("--box") + 1] == "item3":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import surf3
        surf3.main(sys.argv[1:])
    else:
        main()
