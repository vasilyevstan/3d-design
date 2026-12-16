"""G-clear (round 18 c5, ruling-c5-final W4, D7): certified tyre clearance to every fixed mesh, both builds.

  python3 clearance_probe.py --blend <blend> --out <new dir> [--tab R,ANGLE,WIDTH ...]

The tyre turns, so what must clear is its swept solid of revolution. For each of the 4 wheels the tyre's own profile is
read from its mesh (the lathe row at 90 deg, unclamped: (axial o, radius rho) about the hub), and the distance from any
point P to the swept solid is exactly the 2D distance from (o(P), rho(P)) to that profile polygon in P's meridian
half-plane (negative inside: containment). The distance is 1-Lipschitz in 3D, so over a triangle with centroid c and
circumradius R it is >= f(c) - R. Every fixed triangle near the wheel (|x - hub| <= 13, z <= hub + 13, |y| within 8 of the
hub plane, same side) is split into four until f(c) - R >= 0.70 or R <= 0.01 (pieces <= 0.02 across); the row is
the minimum of these certified lower bounds, so nothing between samples can hide. Fixed = every mesh outside the four
wheel collections except the shadow floor and "not for print" (the hidden interior and engine bay print, so they count).

Rows:
  C1  each wheel: certified clearance >= 0.40
  C2  each front wheel: the rolled arch lip over 138-177 deg about the hub (0 = aft, 90 = up), present without an angular
      gap (the union of its triangles' spans) and certified >= 0.40 (D7)
Controls (each must FAIL; --tab adds a fixed box to the L front wheel's surroundings in the worker):
  --tab 10.00,100,0.40     a fixed tab at r 10.00                                   -> C1
  --tab 9.95,100.25,0.02   a 0.02 tab at a half-sample phase                         -> C1
  a variant build with the W4 floor at 9.9 (build.py W4_RH)                          -> C2
Certifies static clearance of the tyre's swept solid to fixed meshes; NOT motion of the rigs (G-J, check_motion), NOT
print clearances between colours. Exit 0 PASS, 1 FAIL.
"""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
WHEELS = [("L", "front"), ("L", "rear"), ("R", "front"), ("R", "rear")]
LIMIT, REFINE, LEAF = .40, .70, .01


def worker(job_path):
    import bmesh
    import bpy
    from mathutils import Vector
    job = json.loads(Path(job_path).read_text()); out = Path(job["out"])
    wcoll = {f"{L} {n.title()} Wheel" for L, n in WHEELS}
    inwheel = {o.name for c in wcoll if c in bpy.data.collections for o in bpy.data.collections[c].all_objects}

    def bbc(o):
        w = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return [(min(p[i] for p in w) + max(p[i] for p in w)) / 2 for i in range(3)], [min(p[i] for p in w) for i in range(3)], \
               [max(p[i] for p in w) for i in range(3)]
    dg = bpy.context.evaluated_depsgraph_get()
    wheels = {}
    for L, n in WHEELS:
        lip, ty = bpy.data.objects[f"{L} {n} rim lip"], bpy.data.objects[f"{L} {n} tyre"]
        c = bbc(lip)[0]; lo, hi = sorted((abs(bbc(ty)[1][1]), abs(bbc(ty)[2][1]))); hy = (lo + hi) / 2 - .015 * (hi - lo) / 5.77
        ev = ty.evaluated_get(dg); me = ev.to_mesh(); mw = ty.matrix_world
        prof = [((abs((mw @ v.co).y) - hy), (mw @ v.co).z - c[2]) for v in me.vertices
                if abs((mw @ v.co).x - c[0]) < 1e-4 and (mw @ v.co).z > c[2]]
        ev.to_mesh_clear()
        wheels[f"{L} {n}"] = {"hub": [c[0], c[2]], "hub_y": hy, "side": -1 if L == "L" else 1, "profile": prof}
    for k, t in enumerate(job.get("tabs", [])):   # fixed boxes about the L front hub: inner face at radius r, angle a, width w
        r, a, w = t; h = wheels["L front"]; u = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        v = Vector((-u.z, 0, u.x)); ctr = Vector((h["hub"][0], -h["hub_y"], h["hub"][1])) + u * (r + .20)
        vs = [ctr + u * i * .20 + v * j * w / 2 + Vector((0, q * 1.0, 0)) for i in (-1, 1) for j in (-1, 1) for q in (-1, 1)]
        me = bpy.data.meshes.new(f"ctl tab {k}"); me.from_pydata([tuple(p) for p in vs], [],
                                                                 [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        ob = bpy.data.objects.new(f"ctl tab {k}", me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    names, tris, owner = [], {k: [] for k in wheels}, {k: [] for k in wheels}
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.name in inwheel or "shadow floor" in o.name.lower() or \
                any("not for print" in c.name.lower() for c in o.users_collection):
            continue
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); bmesh.ops.triangulate(bm, faces=bm.faces)
        T = np.array([[v.co[:] for v in f.verts] for f in bm.faces], float).reshape(-1, 3, 3); bm.free(); ev.to_mesh_clear()
        if not len(T):
            continue
        for k, h in wheels.items():
            ay = T[:, :, 1] * h["side"]
            near = ((np.abs(T[:, :, 0] - h["hub"][0]) <= 13) & (T[:, :, 2] <= h["hub"][1] + 13) & (np.abs(ay - h["hub_y"]) <= 8)).any(axis=1)
            if near.any():
                if o.name not in names:
                    names.append(o.name)
                tris[k].append(T[near]); owner[k].append(np.full(near.sum(), names.index(o.name)))
    np.savez_compressed(out / "tris.npz", **{f"T {k}": np.vstack(v) if v else np.zeros((0, 3, 3)) for k, v in tris.items()},
                        **{f"O {k}": np.concatenate(v) if v else np.zeros(0, int) for k, v in owner.items()})
    (out / "meta.json").write_text(json.dumps({"wheels": wheels, "names": names, "blend": bpy.data.filepath, "tabs": job.get("tabs", [])}))


def seg_dist(P, A, B):
    """Signed distance from points P (N,2) to the closed polygon with edges A->B (M,2): negative inside."""
    d = B - A; t = np.clip(((P[:, None, :] - A[None]) * d[None]).sum(-1) / (d * d).sum(-1)[None], 0, 1)
    q = A[None] + t[..., None] * d[None]; dist = np.sqrt(((P[:, None, :] - q) ** 2).sum(-1)).min(axis=1)
    y, x = P[:, 1:2], P[:, 0:1]
    cross = ((A[None, :, 1] > y) != (B[None, :, 1] > y)) & (x < A[None, :, 0] + (y - A[None, :, 1]) * d[None, :, 0] / np.where(d[None, :, 1] == 0, 1e-30, d[None, :, 1]))
    inside = cross.sum(axis=1) % 2 == 1
    return np.where(inside, -dist, dist)


def certify(T, own, h):
    prof = np.array(h["profile"]); A, B = prof, np.roll(prof, -1, axis=0)
    hub = np.array(h["hub"])

    def f(P):
        o = P[:, 1] * h["side"] - h["hub_y"]; rho = np.hypot(P[:, 0] - hub[0], P[:, 2] - hub[1])
        out = np.empty(len(P))
        for i in range(0, len(P), 200000):
            out[i:i + 200000] = seg_dist(np.c_[o[i:i + 200000], rho[i:i + 200000]], A, B)
        return out
    leaves_b, leaves_o, leaves_c = [], [], []
    while len(T):
        c = T.mean(axis=1); R = np.sqrt(((T - c[:, None]) ** 2).sum(-1)).max(axis=1); d = f(c); b = d - R
        done = (b >= REFINE) | (R <= LEAF)
        leaves_b.append(b[done]); leaves_o.append(own[done]); leaves_c.append(c[done])
        T, own = T[~done], own[~done]
        if len(T):
            m01, m12, m20 = (T[:, 0] + T[:, 1]) / 2, (T[:, 1] + T[:, 2]) / 2, (T[:, 2] + T[:, 0]) / 2
            T = np.concatenate([np.stack([T[:, 0], m01, m20], 1), np.stack([m01, T[:, 1], m12], 1),
                                np.stack([m20, m12, T[:, 2]], 1), np.stack([m01, m12, m20], 1)])
            own = np.tile(own, 4)
    b, o, c = np.concatenate(leaves_b), np.concatenate(leaves_o), np.vstack(leaves_c)
    ang = np.degrees(np.arctan2(c[:, 2] - hub[1], c[:, 0] - hub[0]))
    return b, o, ang, f(c)


def run(blend, out, tabs=None):
    out.mkdir(parents=True, exist_ok=True); job = out / "job.json"
    job.write_text(json.dumps({"out": str(out), "tabs": tabs or []}))
    env = dict(os.environ); env.setdefault("TMPDIR", "/Volumes/BigMac_Ext/antares_tmp/tmp")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", str(blend), "--python-exit-code", "1", "-P", __file__, "--", "--worker", str(job)],
                       capture_output=True, text=True, env=env)
    (out / "worker.log").write_text(r.stdout + r.stderr)
    if r.returncode or not (out / "meta.json").exists():
        raise SystemExit(f"worker failed; see {out / 'worker.log'}")
    meta = json.loads((out / "meta.json").read_text()); Z = np.load(out / "tris.npz")
    rows, diag = [], []
    for k, h in meta["wheels"].items():
        b, o, ang, fc = certify(Z[f"T {k}"], Z[f"O {k}"], h)
        i = int(np.argmin(b)); worst = meta["names"][o[i]]
        rows.append((f"C1 {k}", bool(b[i] >= LIMIT), f"certified min {b[i]:.4f} at {ang[i]:.1f} deg on {worst} (>= 0.40); sampled min "
                     f"{fc.min():.4f}; {len(b)} leaves"))
        if "front" in k:
            isroll = np.array([n.endswith("front rolled arch lip") for n in meta["names"]])
            roll = isroll[o] & (ang >= 138) & (ang <= 177)
            T0 = Z[f"T {k}"][isroll[Z[f"O {k}"]]]   # coverage from the roll's own triangles' angular spans
            A0 = np.degrees(np.arctan2(T0[:, :, 2] - h["hub"][1], T0[:, :, 0] - h["hub"][0]))
            spans = sorted(zip(A0.min(axis=1), A0.max(axis=1))); reach, gaps = 138.0, []
            for lo, hi in spans:
                if lo > reach + 1e-6 and lo < 177:
                    gaps.append((round(reach, 3), round(lo, 3)))
                reach = max(reach, hi)
            if reach < 177:
                gaps.append((round(reach, 3), 177))
            mn = float(b[roll].min()) if roll.any() else float("nan")
            rows.append((f"C2 {k} roll 138-177", bool(roll.any() and mn >= LIMIT and not gaps),
                         f"roll certified min {mn:.4f} (>= 0.40), sampled {fc[roll].min() if roll.any() else float('nan'):.4f};"
                         f" angular gaps in the roll {gaps or 'none'}"))
        tops = sorted({meta['names'][j] for j in o[b < 1.0]})
        diag.append(f"{k}: profile {len(h['profile'])} points, tyre r {max(p[1] for p in h['profile']):.4f}; objects within 1.0: {tops}")
    return rows, diag, meta


def main():
    if "--worker" in sys.argv:
        worker(sys.argv[sys.argv.index("--worker") + 1]); return
    ap = argparse.ArgumentParser(); ap.add_argument("--blend", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--tab", action="append", default=[], help="control: r,angle,width of a fixed box about the L front hub")
    a = ap.parse_args(); out = Path(a.out)
    tabs = [[float(x) for x in t.split(",")] for t in a.tab]
    rows, diag, meta = run(a.blend, out, tabs)
    ok = all(r[1] for r in rows); h = hashlib.sha256(Path(a.blend).read_bytes()).hexdigest()
    lines = [f"# clearance_probe: {'PASS' if ok else 'FAIL'}", "", f"blend {a.blend} sha {h[:12]}" + (f"; tabs {tabs}" if tabs else ""), "",
             "| Row | Result | Measured |", "|---|---|---|"] + [f"| {i} | {'PASS' if p else 'FAIL'} | {t} |" for i, p, t in rows]
    lines += ["", "Diagnostics:"] + [f"- {d}" for d in diag]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    (out / "report.json").write_text(json.dumps({"blend": a.blend, "sha256": h, "tabs": tabs, "rows": [{"id": i, "pass": p, "value": t} for i, p, t in rows]}, indent=1))
    print("\n".join(lines)); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
