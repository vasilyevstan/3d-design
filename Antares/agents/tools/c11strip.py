"""c11 strip-curvature gate (part of R1's gate; dispute-c11 ruling item 2). Blender:
  blender -b <blend> -P c11strip.py -- <tangent x finished> [label] [object]
The plan outer track of the evaluated rubbing strip (the max radius from (40, 0) over 41 heights through the part, every
0.005 deg), resampled at 0.05 mm of arc from |y| 0 to the side tangent point (x >= tangent x), both sides. Curvature is the
turning angle per arc length, averaged over 3 samples. PASS needs, on each side: kappa >= 0 everywhere (convex); kappa
non-decreasing from |y| 16.5 to the tangent point with no dip below its running maximum larger than 0.02 /mm; minimum
radius >= 2.0 mm; no run of kappa < 0.02 longer than 0.5 mm aft of |y| 22. kappa at a sample is the turning between the chords
to the samples CL (arg 4, default 1.0 mm) either side over CL: the evaluated band is faceted at its column spacing (c9's corner
about 0.44 mm), which a 0.05 mm turning reads as spikes and zeros. "kappa >= 0" is read as >= -1e-4 /mm: float32 vertex noise on
c9's straight run gives -1e-5 (Build A and B fail at -0.03, 300x past it)."""
import bpy, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1:]; XT = float(a[0]); LAB = a[1] if len(a) > 1 else "?"
NAME = a[2] if len(a) > 2 else "Rear bumper rubbing strip"
CL = float(a[3]) if len(a) > 3 else 1.0
dg = bpy.context.evaluated_depsgraph_get(); o = bpy.data.objects[NAME]; e = o.evaluated_get(dg); me = e.to_mesh()
W = [e.matrix_world @ v.co for v in me.vertices]; me.calc_loop_triangles()
bvh = BVHTree.FromPolygons(W, [t.vertices[:] for t in me.loop_triangles], epsilon=0.0)
Z = np.array([p.z for p in W]); zs = np.linspace(Z.min() + .01, Z.max() - .01, 41)
rows = []
for th in np.arange(-75, 75.0001, .005):
    r = np.radians(th); d = Vector((-np.cos(r), -np.sin(r), 0)); best = None
    for z in zs:
        h = bvh.ray_cast(Vector((40, 0, z)) - d * 60, d)
        if h[0] is not None:
            rr = (h[0].x - 40) ** 2 + h[0].y ** 2
            if best is None or rr > best[0]: best = (rr, h[0].x, h[0].y)
    if best: rows.append(best[1:])
e.to_mesh_clear()
P = np.array(rows); ok = True
for sg in (1, -1):
    Q = P[P[:, 1] * sg >= -1e-9] * [1, sg]; Q = Q[np.argsort(np.arctan2(Q[:, 1], Q[:, 0] - 40))]
    Q = Q[Q[:, 0] >= XT]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; s = np.arange(0, d[-1], .05)
    R = np.c_[np.interp(s, d, Q[:, 0]), np.interp(s, d, Q[:, 1])]
    # kappa at each 0.05 sample: turning between the chords to the samples CL of arc either side, over CL (CL = 0.05 is the
    # raw sample turning; the evaluated mesh is faceted at the band's column spacing, so CL spans its columns)
    h = max(1, int(round(CL / .05))); A = R[:-2 * h]; B = R[h:-h]; C = R[2 * h:]
    t1 = np.arctan2(B[:, 1] - A[:, 1], B[:, 0] - A[:, 0]); t2 = np.arctan2(C[:, 1] - B[:, 1], C[:, 0] - B[:, 0])
    k = np.angle(np.exp(1j * (t2 - t1))) / (h * .05)   # positive = turning forward (convex, seen from outside)
    k = np.convolve(k, np.ones(3) / 3, mode="valid"); y = B[1:-1, 1]; x = B[1:-1, 0]
    conv = float(k.min()); kmax = float(k.max()); rmin = 1 / kmax if kmax > 0 else np.inf
    m = y >= 16.5; run = np.maximum.accumulate(k[m]); dip = float((run - k[m]).max()) if m.any() else 0.
    jd = int(np.argmax(run - k[m])) if m.any() else 0
    flat, cur, fy = 0, 0, None          # as written: any run of kappa < 0.02 aft of |y| 22
    for yy, kk in zip(y, k):
        if yy >= 22 and kk < .02:
            cur += 1
            if cur > flat: flat, fy = cur, yy
        else: cur = 0
    flat = flat * .05   # sample counts -> mm (integer counts: 10 samples = 0.50 mm is not "longer than 0.5")
    good = conv >= -1e-4 and dip <= .02 and rmin >= 2.0 and flat <= .5 + 1e-9
    ok &= good
    print(f"STRIP {LAB} side {'+' if sg > 0 else '-'}: samples {len(k)} |y| {y.min():.2f}..{y.max():.2f}; min kappa {conv:+.6f}; "
          f"max kappa {kmax:.4f} (min R {rmin:.2f}); largest dip below running max aft of 16.5 {dip:.4f} at |y| {y[m][jd]:.2f}; "
          f"longest kappa<0.02 run aft of 22 {flat:.2f} mm (ends |y| {fy if fy is None else round(fy, 2)}) "
          f"-> {'PASS' if good else 'FAIL'}")
    prof = [(round(float(yy), 2), round(float(kk), 3)) for yy, kk in zip(y[::20], k[::20]) if yy >= 14]
    print(f"STRIPK {LAB} side {'+' if sg > 0 else '-'}: (|y|, kappa) every 1 mm aft of 14: {prof}")
print(f"STRIPRESULT {LAB} {'PASS' if ok else 'FAIL'}")
