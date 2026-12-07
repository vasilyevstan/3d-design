"""G-lump (final ruling, S13): no section step or lump along the body.

  python3 lump.py --blend <blend> --out <dir> [--signal centreline|w24|w30 ...] [--x A B] [--kappa K]
                  [--transition X0 X1 CAP] [--mono X0 X1] [--bump X H]
  python3 lump.py --freeze --blend <b3ad38c blend> --out <dir>      (computes kappa once; the ruling freezes it)

Signals, read on body-colour meshes only (material name ~ body|green|pine, as compare.py's role table), so mirrors,
glass, trims and seats never enter:
  centreline  top z at y 0 (vertical ray from z 80)
  w24, w30    half-width |y| at z 24 / 30 (horizontal rays from |y| 80 inward), right and left read separately
Stations every 0.5 mm in x; a signal splits into runs where a ray misses. The w signals first get a 1 mm closing
(max then min over +-1 station), so a ray reading through a shut gap narrower than 1 mm is not a lump. Per run: 2 mm box smoothing (5 stations,
centred), then D2(x) = s(x+2) - 2 s(x) + s(x-2) wherever all three smoothed values exist. The reading is max |D2|.
kappa = 1.5 x p99 of |D2| of b3ad38c over x -20..30 (the doors), frozen in ref/lump_kappa.json; control: b3ad38c rear
shoulder x 56..63 at z 30 (1.9 in 7 mm) must exceed kappa.
Verdict (L2.4 ruling R-b), per signal, all rows must hold:
  (i)   max |D2| <= kappa over --x A B
  (ii)  --transition X0 X1 CAP: every D2 < 0 (convex) and |D2| <= CAP over X0..X1
  (iii) --mono X0 X1: every D2 <= +0.002 and |D2| non-increasing station to station (tolerance 0.002) over X0..X1
With (ii) or (iii) the stations cover the union of the windows; the kappa reading over that union is printed as a
recorded row ("FAIL, transition (see ii/iii)" when it exceeds kappa), never as the verdict.
--bump X H adds a sigma 1.5 mm Gaussian of height H at x X to the centreline rays before D2 (negative controls).
Labelled blind spots (crown, C5): -0.1 mm dips at x -65.5..-64.5 and +0.1 mm bumps at -62 / -61 pass.
Certifies no section step or lump of the signals read. NOT the target shape.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
REF = Path(__file__).resolve().parent.parent / "ref" / "lump_kappa.json"
STEP, SMOOTH, SPAN = 0.5, 5, 4          # 0.5 mm stations; 5-station (2 mm) box; D2 over 4 stations (2 mm)
BUMP_S, MONO_TOL, CONVEX_TOL = 1.5, 0.002, 0.002
BODY = r"body|green|pine"
SIGNALS = ("centreline", "w24", "w30")


def worker(job):
    import re
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    V, F = [], []
    names = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render or not o.data.materials:
            continue
        if not any(m and re.search(BODY, m.name, re.I) for m in o.data.materials):
            continue
        me = o.evaluated_get(dg).to_mesh()
        mats = [bool(m and re.search(BODY, m.name, re.I)) for m in o.data.materials]
        base = len(V)
        V += [tuple(o.matrix_world @ v.co) for v in me.vertices]
        F += [tuple(base + i for i in p.vertices) for p in me.polygons if mats[min(p.material_index, len(mats) - 1)]]
        names.append(o.name)
    if not F:
        sys.exit("lump.py worker: no body-colour faces in the blend")
    bvh = BVHTree.FromPolygons(V, F)
    res = {"objects": len(names)}
    for name, (kind, z, side) in job["signals"].items():
        row = []
        for x in job["xs"]:
            if kind == "centreline":
                h = bvh.ray_cast(Vector((x, 0.0, 80.0)), Vector((0, 0, -1)))
                row.append(None if h[0] is None else h[0].z)
            else:
                h = bvh.ray_cast(Vector((x, side * 80.0, z)), Vector((0, -side, 0)))
                row.append(None if h[0] is None else abs(h[0].y))
        res[name] = row
    Path(job["result"]).write_text(json.dumps(res))


def signal_defs(sel):
    out = {}
    for s in sel:
        if s == "centreline":
            out["centreline"] = ("centreline", None, 0)
        else:
            z = float(s[1:])
            out[f"{s} R"] = ("w", z, 1)
            out[f"{s} L"] = ("w", z, -1)
    return out


def close_w(v):
    """1 mm closing (max then min over +-1 station) per run: bridges shut-gap dips up to 2 stations wide."""
    out, i, n = list(v), 0, len(v)
    while i < n:
        if v[i] is None:
            i += 1
            continue
        j = i
        while j < n and v[j] is not None:
            j += 1
        run = np.array(v[i:j], dtype=float)
        pad = np.pad(run, 1, mode="edge")
        dil = np.maximum.reduce([pad[:-2], pad[1:-1], pad[2:]])
        pad = np.pad(dil, 1, mode="edge")
        out[i:j] = np.minimum.reduce([pad[:-2], pad[1:-1], pad[2:]]).tolist()
        i = j
    return out


def d2_of(xs, v):
    """Per run: 2 mm box smoothing, then the 2 mm second difference. Returns [(x, D2)]."""
    out, run = [], []
    for x, z in list(zip(xs, v)) + [(None, None)]:
        if z is None:
            if len(run) >= SMOOTH + 2 * SPAN:
                rx = np.array([p[0] for p in run])
                rz = np.array([p[1] for p in run])
                s = np.convolve(rz, np.ones(SMOOTH) / SMOOTH, mode="valid")
                sx = rx[SMOOTH // 2: len(rx) - SMOOTH // 2]
                d = s[2 * SPAN:] - 2 * s[SPAN:-SPAN] + s[:-2 * SPAN]
                out += list(zip(sx[SPAN:-SPAN].tolist(), d.tolist()))
            run = []
        else:
            run.append((x, z))
    return out


def measure(blend, out, sel, x0, x1, tag, bump=None):
    w = Path(out) / f"worker_{tag}"
    w.mkdir(parents=True, exist_ok=True)
    pad = (SMOOTH // 2 + SPAN) * STEP
    xs = [round(x0 - pad + STEP * i, 4) for i in range(int(round((x1 - x0 + 2 * pad) / STEP)) + 1)]
    sig = signal_defs(sel)
    job = {"xs": xs, "signals": sig, "result": str(w / "result.json")}
    (w / "job.json").write_text(json.dumps(job))
    p = subprocess.run([BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--",
                        "_worker", str(w / "job.json")], capture_output=True, text=True)
    (w / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0 or not (w / "result.json").exists():
        sys.exit(f"lump.py: Blender worker failed (exit {p.returncode}); log {w / 'blender.log'}")
    r = json.loads((w / "result.json").read_text())
    rows = {}
    for n in sig:
        sv = close_w(r[n]) if sig[n][0] == "w" else r[n]
        if bump and sig[n][0] == "centreline":
            sv = [None if v is None else v + bump[1] * float(np.exp(-(x - bump[0]) ** 2 / (2 * BUMP_S ** 2)))
                  for x, v in zip(xs, sv)]
        d = [(x, v) for x, v in d2_of(xs, sv) if x0 - 1e-9 <= x <= x1 + 1e-9]
        hits = sum(v is not None for x, v in zip(xs, r[n]) if x0 <= x <= x1)
        a = np.abs([v for _, v in d]) if d else np.zeros(0)
        k = int(a.argmax()) if len(a) else None
        rows[n] = {"stations": len([x for x in xs if x0 <= x <= x1]), "hits": hits, "d2_n": len(d),
                   "max": round(float(a.max()), 4) if len(a) else None, "at": d[k][0] if k is not None else None,
                   "p99": round(float(np.percentile(a, 99)), 4) if len(a) else None,
                   "d2": [[x, round(v, 5)] for x, v in d],
                   "raw": [[x, None if v is None else round(v, 4)] for x, v in zip(xs, r[n])]}
    return rows, r["objects"]


def table(rows):
    md = ["| signal | stations | hits | D2 values | max abs(D2) | at x | p99 |", "|---|---|---|---|---|---|---|"]
    md += [f"| {n} | {r['stations']} | {r['hits']} | {r['d2_n']} | {r['max']} | {r['at']} | {r['p99']} |" for n, r in rows.items()]
    return md


def main():
    a = sys.argv[1:]
    blend, out = Path(a[a.index("--blend") + 1]), Path(a[a.index("--out") + 1])
    out.mkdir(parents=True, exist_ok=True)
    if "--freeze" in a:
        rows, nobj = measure(blend, out, SIGNALS, -20.0, 30.0, "doors")
        pool = np.abs([v for r in rows.values() for _, v in r["d2"]])
        p99 = float(np.percentile(pool, 99))
        kappa = round(1.5 * p99, 4)
        ctl, _ = measure(blend, out, ("w30",), 56.0, 63.0, "shoulder")
        cmax = {n: r["max"] for n, r in ctl.items()}
        ok = all(v is not None and v > kappa for v in cmax.values())
        rep = {"source_blend": str(blend), "x": [-20.0, 30.0], "signals": list(rows), "pooled_values": int(len(pool)),
               "p99": round(p99, 4), "kappa": kappa, "per_signal_p99": {n: r["p99"] for n, r in rows.items()},
               "control_rear_shoulder_w30_max": cmax, "control_exceeds_kappa": ok, "body_objects": nobj}
        md = [f"# G-lump kappa freeze: {blend}", "", f"Doors x -20..30, body-colour meshes ({nobj} objects).", ""] + table(rows)
        md += ["", f"Pooled p99 {p99:.4f} over {len(pool)} values -> kappa = 1.5 x p99 = **{kappa}**", "",
               "## Control (must exceed kappa): rear shoulder x 56..63 at z 30", ""] + table(ctl)
        md += ["", f"CONTROL: {'exceeds kappa (OK)' if ok else 'DOES NOT exceed kappa (control broken)'}"]
        (out / "freeze.md").write_text("\n".join(md) + "\n")
        (out / "freeze.json").write_text(json.dumps(rep, indent=1))
        print("\n".join(md))
        sys.exit(0 if ok else 1)
    sel = [a[i + 1] for i, t in enumerate(a) if t == "--signal"] or ["centreline"]
    x0, x1 = (float(a[a.index("--x") + 1]), float(a[a.index("--x") + 2])) if "--x" in a else (-66.0, -38.0)
    if "--kappa" in a:
        kappa = float(a[a.index("--kappa") + 1])
    elif REF.exists():
        kappa = json.loads(REF.read_text())["kappa"]
    else:
        sys.exit(f"lump.py: no frozen kappa ({REF}); run --freeze on b3ad38c and have it ruled, or pass --kappa")
    tr = [float(a[a.index("--transition") + i]) for i in (1, 2, 3)] if "--transition" in a else None
    mo = [float(a[a.index("--mono") + i]) for i in (1, 2)] if "--mono" in a else None
    bump = [float(a[a.index("--bump") + i]) for i in (1, 2)] if "--bump" in a else None
    lo = min([x0] + [w[0] for w in (tr, mo) if w]); hi = max([x1] + [w[1] for w in (tr, mo) if w])
    rows, nobj = measure(blend, out, sel, lo, hi, "main", bump)
    win = lambda d, p, q: [(x, v) for x, v in d if p - 1e-9 <= x <= q + 1e-9]
    checks, bad = [], []
    for n, r in rows.items():
        d = [tuple(p) for p in r["d2"]]
        w = win(d, x0, x1)
        m = max(w, key=lambda p: abs(p[1])) if w else None
        checks.append((n, "(i)", m is not None and abs(m[1]) <= kappa,
                       f"max |D2| over {x0:g}..{x1:g} = {abs(m[1]):.4f} at {m[0]:g} (<= {kappa})" if m else "no D2 values"))
        if tr:
            w = win(d, tr[0], tr[1])
            ok = bool(w) and all(v < 0 and abs(v) <= tr[2] for _, v in w)
            checks.append((n, "(ii)", ok, f"transition {tr[0]:g}..{tr[1]:g}: D2 " + ", ".join(f"{v:+.4f}" for _, v in w)
                           + f" (each < 0 and |D2| <= {tr[2]:g})"))
        if mo:
            w = win(d, mo[0], mo[1])
            up = [(w[i + 1][0], abs(w[i + 1][1]) - abs(w[i][1])) for i in range(len(w) - 1)
                  if abs(w[i + 1][1]) > abs(w[i][1]) + MONO_TOL]
            pos = [(x, v) for x, v in w if v > CONVEX_TOL]
            ok = len(w) > 1 and not up and not pos
            checks.append((n, "(iii)", ok, f"roll {mo[0]:g}..{mo[1]:g}: max D2 {max(v for _, v in w):+.4f} (<= +{CONVEX_TOL}), "
                           f"{len(up)} rearward |D2| increases > {MONO_TOL}" + (f" first at {up[0][0]:g} (+{up[0][1]:.4f})" if up else "")
                           if w else "no D2 values"))
        if tr or mo:
            w = win(d, lo, hi); m = max(w, key=lambda p: abs(p[1]))
            r["recorded_full"] = {"x": [lo, hi], "max": round(abs(m[1]), 4), "at": m[0]}
            r["recorded_text"] = (f"recorded: kappa over the full {lo:g}..{hi:g} = {abs(m[1]):.4f} at {m[0]:g}: "
                                  + ("FAIL, transition (see ii/iii)" if abs(m[1]) > kappa else "<= kappa"))
    bad = sorted({f"{n} {k}" for n, k, ok, _ in checks if not ok})
    md = [f"# G-lump: {blend}", "", f"x {x0:g}..{x1:g}; kappa {kappa}; body-colour meshes ({nobj} objects)."
          + (f" Transition {tr}." if tr else "") + (f" Mono {mo}." if mo else "") + (f" CONTROL bump {bump}." if bump else ""), ""]
    md += table(rows) + ["", "| signal | row | verdict | reading |", "|---|---|---|---|"]
    md += [f"| {n} | {k} | {'PASS' if ok else 'FAIL'} | {t} |" for n, k, ok, t in checks]
    md += [""] + [r["recorded_text"] for r in rows.values() if "recorded_text" in r]
    md += ["", f"RESULT: {'PASS' if not bad else 'FAIL ' + str(bad)}"]
    (out / "report.md").write_text("\n".join(md) + "\n")
    (out / "report.json").write_text(json.dumps({"blend": str(blend), "x": [x0, x1], "kappa": kappa, "transition": tr,
                                                 "mono": mo, "bump": bump, "signals": rows,
                                                 "checks": [{"signal": n, "row": k, "pass": ok, "text": t} for n, k, ok, t in checks],
                                                 "failing": bad}, indent=1))
    print("\n".join(md))
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    if "_worker" in sys.argv:
        worker(json.loads(Path(sys.argv[sys.argv.index("_worker") + 1]).read_text()))
    else:
        main()
