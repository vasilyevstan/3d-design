"""G-topology: closed-surface and size gate on fresh STL exports of every object in the evaluated study.

  python3 topology.py <blend> <out-dir> [--baseline ref/topology_baseline.json] [--write-baseline] [--controls]

Exports each rendered mesh object (shadow floor and "not for print" left out) from the evaluated blend into
<out-dir>/stl with a manifest (blend sha256, per-object STL sha256, bounding box, tiny faces), then checks with
scripts/check_mesh.py. PASS needs, per object, 0 open and 0 flipped edges and no growth over the baseline in
multi-use edges, collapsed triangles and tiny faces (world area < 1e-10 mm^2); no baseline object missing; the export
made from this exact blend and every STL the one written by that export; length 150.000 +- 0.001 mm. Width and height
are recorded. --controls re-checks four broken copies that must FAIL: one face deleted, one object missing, a stale
export, one object's STL swapped for another's, a duplicate face and a three-face shared edge (both on the c5-rewritten
L bonnet gutter landing when present, else the largest object).
Certifies closed topology and size only, NOT self-intersection, overlap between objects or printability.
"""
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ANT = HERE.parent.parent
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
EXCLUDE = r"(?i)shadow floor|not for print"
TINY = 1e-10
LENGTH, LENGTH_TOL = 150.0, 0.001


def export_in_blender(out):
    import bpy
    import struct
    ex = re.compile(EXCLUDE)
    dg = bpy.context.evaluated_depsgraph_get()
    stl = out / "stl"
    stl.mkdir(parents=True, exist_ok=True)
    lo, hi, objs = [1e9] * 3, [-1e9] * 3, {}
    for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if o.type != "MESH" or ex.search(o.name) or any(ex.search(c.name) for c in o.users_collection):
            continue
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        m.calc_loop_triangles()
        V = [o.matrix_world @ v.co for v in m.vertices]
        buf = bytearray(80) + struct.pack("<I", len(m.loop_triangles))
        tiny = 0
        for t in m.loop_triangles:
            a, b, c = (V[i] for i in t.vertices)
            tiny += (b - a).cross(c - a).length / 2 < TINY
            buf += struct.pack("<12fH", 0, 0, 0, *a, *b, *c, 0)
        for v in V:
            for k in range(3):
                lo[k], hi[k] = min(lo[k], v[k]), max(hi[k], v[k])
        f = re.sub(r"[^A-Za-z0-9._-]+", "_", o.name) + ".stl"
        (stl / f).write_bytes(buf)
        objs[o.name] = {"file": f, "sha256": hashlib.sha256(buf).hexdigest(), "tiny": tiny}
        e.to_mesh_clear()
    blend = Path(bpy.data.filepath)
    (out / "manifest.json").write_text(json.dumps({
        "blend": str(blend), "blend_sha256": hashlib.sha256(blend.read_bytes()).hexdigest(),
        "bbox": [lo, hi], "objects": objs}, indent=1))


def check_export(blend, out, base):
    sys.path.insert(0, str(ANT / "scripts"))
    from check_mesh import check
    man = json.loads((out / "manifest.json").read_text())
    fails, rows = [], {}
    if man["blend_sha256"] != hashlib.sha256(Path(blend).read_bytes()).hexdigest():
        fails.append(f"stale export: made from a blend with sha256 {man['blend_sha256'][:12]}, not {blend}")
    for name, o in man["objects"].items():
        p = out / "stl" / o["file"]
        if not p.exists():
            fails.append(f"{name}: STL missing from the export")
            continue
        if hashlib.sha256(p.read_bytes()).hexdigest() != o.get("sha256"):
            fails.append(f"{name}: STL is not the file this export wrote (sha256 mismatch)")
        n, op, mu, fl, co = check(p)
        rows[name] = {"triangles": n, "open": op, "multi": mu, "flipped": fl, "collapsed": co, "tiny": o["tiny"]}
    for name, r in rows.items():
        if r["open"] or r["flipped"]:
            fails.append(f"{name}: open {r['open']}, flipped {r['flipped']}")
        b = (base or {}).get("objects", {}).get(name, {})
        for k in ("multi", "collapsed", "tiny"):
            if r[k] > b.get(k, 0):
                fails.append(f"{name}: {k} {r[k]} > baseline {b.get(k, 0)}")
    if base:
        miss = sorted(set(base["objects"]) - set(rows))
        if miss:
            fails.append(f"{len(rows)} objects, baseline {len(base['objects'])}: missing {miss[:5]}")
    lo, hi = man["bbox"]
    size = [hi[k] - lo[k] for k in range(3)]
    if abs(size[0] - LENGTH) > LENGTH_TOL:
        fails.append(f"length {size[0]:.4f} mm, needs {LENGTH} +- {LENGTH_TOL}")
    return rows, size, fails


def summary(rows, size, fails, label):
    tot = {k: sum(r[k] for r in rows.values()) for k in ("triangles", "open", "multi", "flipped", "collapsed", "tiny")}
    print(f"{label}: {len(rows)} objects, {tot['triangles']} triangles; open {tot['open']}, multi {tot['multi']}, "
          f"flipped {tot['flipped']}, collapsed {tot['collapsed']}, tiny {tot['tiny']}; "
          f"length {size[0]:.4f} width {size[1]:.4f} height {size[2]:.4f} mm")
    for f in fails[:12]:
        print("  FAIL", f)
    if len(fails) > 12:
        print(f"  ... {len(fails) - 12} more")
    return not fails


def controls(blend, out, base):
    ok = True
    with tempfile.TemporaryDirectory() as td:
        def copy():
            d = Path(td) / "c"
            shutil.rmtree(d, ignore_errors=True)
            shutil.copytree(out, d)
            return d
        d = copy()
        man = json.loads((d / "manifest.json").read_text())
        name = max(man["objects"], key=lambda k: (d / "stl" / man["objects"][k]["file"]).stat().st_size)
        p = d / "stl" / man["objects"][name]["file"]
        data = bytearray(p.read_bytes())
        n = int.from_bytes(data[80:84], "little")
        p.write_bytes(data[:80] + (n - 1).to_bytes(4, "little") + data[84:84 + 50 * (n - 1)])
        man["objects"][name]["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()  # isolate the open-edge check
        (d / "manifest.json").write_text(json.dumps(man))
        ok &= expect_fail("deleted face", blend, d, base, f"one triangle removed from {name}")
        d = copy()
        man = json.loads((d / "manifest.json").read_text())
        gone = sorted(man["objects"])[0]
        (d / "stl" / man["objects"].pop(gone)["file"]).unlink()
        (d / "manifest.json").write_text(json.dumps(man))
        ok &= expect_fail("missing part", blend, d, base, f"object {gone} left out")
        d = copy()
        man = json.loads((d / "manifest.json").read_text())
        man["blend_sha256"] = hashlib.sha256(b"another build").hexdigest()
        (d / "manifest.json").write_text(json.dumps(man))
        ok &= expect_fail("stale export", blend, d, base, "export made from another blend")
        d = copy()
        man = json.loads((d / "manifest.json").read_text())
        small = min(man["objects"], key=lambda k: (d / "stl" / man["objects"][k]["file"]).stat().st_size)
        (d / "stl" / man["objects"][name]["file"]).write_bytes((d / "stl" / man["objects"][small]["file"]).read_bytes())
        ok &= expect_fail("swapped STL", blend, d, base, f"{name} replaced by the STL of {small}")

        def appended(what, extra, how):   # one object's STL with triangles appended (its sha re-bound, as for the deleted face)
            d = copy()
            man = json.loads((d / "manifest.json").read_text())
            tgt = "L bonnet gutter landing" if "L bonnet gutter landing" in man["objects"] else name   # c5 rewrote it
            p = d / "stl" / man["objects"][tgt]["file"]
            data = bytearray(p.read_bytes())
            n = int.from_bytes(data[80:84], "little")
            add = extra(bytes(data[84:134]))
            p.write_bytes(data[:80] + (n + len(add) // 50).to_bytes(4, "little") + data[84:84 + 50 * n] + add)
            man["objects"][tgt]["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
            (d / "manifest.json").write_text(json.dumps(man))
            return expect_fail(what, blend, d, base, how.format(tgt))

        def fin(t):   # a closed two-sided fin on the first triangle's first edge (apex 0.5 mm off its plane): only that edge is bad
            a, b, c = (np.array(struct.unpack("<3f", t[12 + 12 * k:24 + 12 * k])) for k in range(3))
            nrm = np.cross(b - a, c - a); apex = (a + b) / 2 + .5 * nrm / np.linalg.norm(nrm)
            return b"".join(struct.pack("<3f", 0, 0, 0) + b"".join(struct.pack("<3f", *v) for v in tri) + b"\0\0"
                           for tri in ((b, a, apex), (a, b, apex)))
        ok &= appended("duplicate face", lambda t: t, "the first triangle of {} written twice")
        ok &= appended("three-face shared edge", fin, "a third triangle on the first edge of {}")
    return ok


def expect_fail(what, blend, d, base, how):
    rows, size, fails = check_export(blend, d, base)
    print(f"CONTROL {what} ({how}): {'FAIL as required' if fails else 'PASSED, the gate is blind'}"
          + (f" - {fails[0]}" if fails else ""))
    return bool(fails)


def main():
    if "--" in sys.argv:  # inside Blender
        export_in_blender(Path(sys.argv[sys.argv.index("--") + 1]))
        return
    bp = Path(sys.argv[sys.argv.index("--baseline") + 1]) if "--baseline" in sys.argv else \
        ANT / "agents/ref/topology_baseline.json"
    args = [a for a in sys.argv[1:] if not a.startswith("--") and not ("--baseline" in sys.argv and a == sys.argv[sys.argv.index("--baseline") + 1])]
    if len(args) != 2:
        raise SystemExit(__doc__)
    blend, out = Path(args[0]).resolve(), Path(args[1]).resolve()
    shutil.rmtree(out / "stl", ignore_errors=True)
    r = subprocess.run([BLENDER, "-b", "--factory-startup", str(blend), "--python-exit-code", "1", "-P", __file__,
                        "--", str(out)], capture_output=True, text=True)
    if r.returncode or not (out / "manifest.json").exists():
        raise SystemExit(f"export failed (rc {r.returncode}): {r.stderr[-800:]}")
    rows, size, fails = check_export(blend, out, None)
    if "--write-baseline" in sys.argv:
        bp.write_text(json.dumps({"_doc": "G-topology baseline: per-object check_mesh counts that may not grow "
                                  "(written by topology.py --write-baseline)", "source": str(blend.name),
                                  "objects": {k: {m: v[m] for m in ("multi", "collapsed", "tiny") if v[m]} | {"triangles": v["triangles"]}
                                              for k, v in rows.items()}}, indent=1) + "\n")
        print(f"baseline written: {bp}")
    base = json.loads(bp.read_text()) if bp.exists() else None
    if base is None:
        raise SystemExit(f"no baseline at {bp}; run with --write-baseline once")
    rows, size, fails = check_export(blend, out, base)
    ok = summary(rows, size, fails, "G-topology")
    (out / "topology.json").write_text(json.dumps({"rows": rows, "size": size, "fails": fails}, indent=1))
    if "--controls" in sys.argv:
        ok = controls(blend, out, base) and ok
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


main()
