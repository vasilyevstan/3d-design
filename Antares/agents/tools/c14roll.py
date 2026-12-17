"""c14 gate C14-1-ROLL on the built evaluated `Front lower bumper` (design units): at the plan stations y 0, -12, -20 the
column's own vertices are followed row by row (nearest neighbour from the top row, front face), the profile is laid in the
column's plane (PCA of its plan points), and over z 9.6-11.3 design: the minimum convex radius (3-point circle through the
vertices nearest arc -0.075 / 0 / +0.075) and the maximum slope from vertical (per row segment).
  blender -b <blend> --factory-startup --python c14roll.py -- <out.json> [rmin=0.36]"""
import bpy, sys, json, numpy as np
args = sys.argv[sys.argv.index("--") + 1:]; out = args[0]; RMIN = float(args[1]) if len(args) > 1 else .36; SMAX = 76.0
S, XS = 1.0200238725679893, -1.5017904043197632
o = bpy.data.objects["Front lower bumper"]; dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh()
W = np.array([o.matrix_world @ v.co for v in m.vertices]); e.to_mesh_clear()
D = W.copy(); D[:, 0] = (W[:, 0] - XS) / S; D[:, 1] /= S; D[:, 2] /= S
# the band's rows: z clusters (0.3e-3) carried by at least 100 vertices (the columns); bevel and end-cap vertices are not rows
zs = np.sort(D[:, 2]); br = np.where(np.diff(zs) > 3e-4)[0]; cl = np.split(zs, br + 1)
rows = [float(c.mean()) for c in cl if len(c) >= 100 and 9.55 <= c.mean() <= 11.36]
zr = np.full(len(D), np.nan)
for r in rows: zr[np.abs(D[:, 2] - r) < 3e-4] = r
res = {}; ok = True
for ys in (0.0, -12.0, -20.0):
    top = rows[-1]; c = np.where(zr == top)[0]
    # front face at the station: the vertices of the top row within 0.3 of the station's y, the front-most of them
    near = c[np.abs(D[c, 1] - ys) < .3]; front = near[D[near, 0] < D[near, 0].min() + .5]
    cur = front[np.argmin(np.abs(D[front, 1] - ys))]; col = [cur]; skipped = []
    for z in reversed(rows[:-1]):
        c = np.where(zr == z)[0]; d = np.hypot(D[c, 0] - D[cur, 0], D[c, 1] - D[cur, 1])
        if d.min() > .6: skipped.append(z); continue   # the row has no vertex on this column's face (a bevel loop replaced it)
        cur = c[np.argmin(d)]; col.append(cur)
    P = D[col][::-1]   # bottom to top
    xy = P[:, :2] - P[:, :2].mean(0); u, s_, vt = np.linalg.svd(xy, full_matrices=False); ax = vt[0]
    if ax[0] < 0: ax = -ax   # +ax points into the car (+x)
    t = xy @ ax; z = P[:, 2]
    side = float(np.abs(xy @ np.array([-ax[1], ax[0]])).max())
    arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(t), np.diff(z)))])
    radii = []
    for i in range(len(P)):
        if not (9.6 - 1e-6 <= z[i] <= 11.3 + 1e-6): continue
        a = int(np.argmin(np.abs(arc - (arc[i] - .075)))); b = int(np.argmin(np.abs(arc - (arc[i] + .075))))
        if a == i or b == i: continue
        p1, p2, p3 = np.array([t[a], z[a]]), np.array([t[i], z[i]]), np.array([t[b], z[b]])
        cr = (p2[0] - p1[0]) * (p3[1] - p1[1]) - (p2[1] - p1[1]) * (p3[0] - p1[0])
        if abs(cr) < 1e-12: continue
        R = np.linalg.norm(p2 - p1) * np.linalg.norm(p3 - p2) * np.linalg.norm(p3 - p1) / (2 * abs(cr))
        # convex (bulging outward, -t) when the middle point lies outboard (smaller t) of the chord
        mid_t = p1[0] + (p3[0] - p1[0]) * (p2[1] - p1[1]) / (p3[1] - p1[1]) if p3[1] != p1[1] else p1[0]
        radii.append((float(R), float(z[i]), "convex" if p2[0] < mid_t else "concave"))
    sl = [(float(np.degrees(np.arctan2(abs(t[i + 1] - t[i]), z[i + 1] - z[i]))), float(z[i]), float(z[i + 1])) for i in range(len(P) - 1)
          if z[i] >= 9.6 - 1e-6 and z[i + 1] <= 11.3 + 1e-6]
    cv = [r for r in radii if r[2] == "convex"]; cc = [r for r in radii if r[2] == "concave"]
    rmin = min(cv) if cv else (np.inf, None, None); cmin = min(cc) if cc else (np.inf, None, None); smax = max(sl)
    good = rmin[0] >= RMIN and smax[0] <= SMAX; ok &= good
    res[ys] = {"rows": len(P), "skipped_rows": skipped, "plane_dev": side, "min_convex_radius": rmin, "min_concave_radius": cmin, "max_slope": smax, "pass": good,
               "profile": [(float(a), float(b)) for a, b in zip(t, z)]}
    print("C14-1-ROLL y %+.0f: %d rows (%d skipped; plan dev %.3f), min convex R %.3f at z %.3f (>= %.2f), min concave R %.3f at z %s, max slope %.2f deg at z %.2f-%.2f (<= %.0f) %s"
          % (ys, len(P), len(skipped), side, rmin[0], rmin[1] or 0, RMIN, cmin[0], cmin[1], smax[0], smax[1], smax[2], SMAX, "PASS" if good else "FAIL"))
print("C14-1-ROLL", "PASS" if ok else "FAIL")
json.dump({"sections": res, "pass": ok, "rmin_gate": RMIN}, open(out, "w"), indent=0)
