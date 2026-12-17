"""c21 item 4 self-check against c20: on the A-pillar band set every vertex keeps x and z (+-0.005 finished, same vertex count),
and the min distance between each pillar skin and its frame / frame trim / A-foot sweep / windscreen side web / seal is no
more than c20's + 0.02 (no new gap). Also reports the y move range per object.
  blender -b <new blend> --factory-startup --python c21g4check.py -- <c20 blend> <out.json>"""
import bpy, sys, json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]
REF, OUT = a[0], Path(a[1]).resolve()
BAND = [f"{s} {n}" for s in "LR" for n in ("A-pillar", "front frame", "front frame trim", "A-foot trim sweep")]
PAIRS = [(f"{s} A-pillar", f"{s} {n}") for s in "LR" for n in ("front frame", "front frame trim", "A-foot trim sweep")] + \
        [("L A-pillar", "Windscreen side web left"), ("R A-pillar", "Windscreen side web right"),
         ("L A-pillar", "Windscreen seal left edge"), ("R A-pillar", "Windscreen seal right edge")]


def grab():
    dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for n in set(BAND) | {b for _, b in PAIRS}:
        o = bpy.data.objects[n]; e = o.evaluated_get(dg); me = e.to_mesh(); me.transform(o.matrix_world); me.calc_loop_triangles()
        out[n] = (np.array([v.co[:] for v in me.vertices]), [t.vertices[:] for t in me.loop_triangles],
                  np.array([v.co[:] for v in o.data.vertices]) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3])
        e.to_mesh_clear()
    return out


def mind(A, B):
    tb = BVHTree.FromPolygons([tuple(p) for p in B[0]], B[1]); ta = BVHTree.FromPolygons([tuple(p) for p in A[0]], A[1])
    if ta.overlap(tb): return 0.0
    d1 = min(tb.find_nearest(tuple(p))[3] for p in A[0]); d2 = min(ta.find_nearest(tuple(p))[3] for p in B[0]); return min(d1, d2)


new = grab()
bpy.ops.wm.open_mainfile(filepath=REF)
old = grab()
res = {"objects": {}, "pairs": {}}; ok = True
for n in BAND:
    pn, po = new[n][2], old[n][2]
    if pn.shape != po.shape: res["objects"][n] = {"vertex_count": [len(pn), len(po)]}; ok = False; print("CHK4", n, "vertex count", len(pn), len(po)); continue
    d = pn - po; dxz = float(np.abs(d[:, [0, 2]]).max()); dy = (float(d[:, 1].min()), float(d[:, 1].max()))
    res["objects"][n] = {"max_dxz": round(dxz, 6), "dy": [round(dy[0], 4), round(dy[1], 4)]}; ok &= dxz <= .005
    print(f"CHK4 {n}: max |dx|,|dz| {dxz:.6f}  dy {dy[0]:+.4f}..{dy[1]:+.4f}")
for p, q in PAIRS:
    dn, do = mind(new[p], new[q]), mind(old[p], old[q]); good = dn <= do + .02; ok &= good
    res["pairs"][f"{p} | {q}"] = {"c21": round(dn, 4), "c20": round(do, 4), "ok": bool(good)}
    print(f"CHK4 gap {p} | {q}: c21 {dn:.4f} c20 {do:.4f} -> {'ok' if good else 'NEW GAP'}")
res["verdict"] = "PASS" if ok else "FAIL"; print("CHK4", res["verdict"])
OUT.write_text(json.dumps(res, indent=1))
