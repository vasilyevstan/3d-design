"""c13 gate N1-ROWS: photo-side nose rows v1290..1420 step 5 on the built evaluated meshes (triangle-scanline minimum u over
every rendered mesh with x min <= -40), e = (u - photo)/20.3 mm; any missing row FAILs; PASS needs max|e| <= .50 and p95 <= .40.
  blender -b <blend> --python c13rows.py -- <out.json>"""
import bpy, sys, json, numpy as np
from pathlib import Path
T0 = Path(__file__).resolve().parent; sys.path.insert(0, str(T0)); import compare as C
cam = json.load(open(T0.parent / "ref/cameras/photo-side.json"))
PH = {int(k): v for k, v in json.load(open(T0.parent.parent / "data/c13_photo_nose_rows.json")).items()}
rows = list(range(1290, 1421, 5)); assert len(rows) == 27
dg = bpy.context.evaluated_depsgraph_get(); best = {v: (np.inf, "", None) for v in rows}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles()
    if len(m.vertices) == 0: e.to_mesh_clear(); continue
    V = np.array([o.matrix_world @ v.co for v in m.vertices])
    if V[:, 0].min() > -40: e.to_mesh_clear(); continue
    T = np.array([t.vertices[:] for t in m.loop_triangles]); e.to_mesh_clear()
    uv, _ = C.project(cam, V)
    for v in rows:
        W = uv[T][:, :, 1]; sel = (W.min(1) <= v) & (W.max(1) >= v)
        if not sel.any(): continue
        Ts = T[sel]
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ia, ib = Ts[:, a], Ts[:, b]; wa, wb = uv[ia, 1], uv[ib, 1]
            ok = (np.minimum(wa, wb) <= v) & (np.maximum(wa, wb) >= v) & (wa != wb)
            if not ok.any(): continue
            t = (v - wa[ok]) / (wb[ok] - wa[ok]); u = uv[ia[ok], 0] + t * (uv[ib[ok], 0] - uv[ia[ok], 0]); k = np.argmin(u)
            if u[k] < best[v][0]:
                P = V[ia[ok][k]] + t[k] * (V[ib[ok][k]] - V[ia[ok][k]])
                best[v] = (float(u[k]), o.name, [round(float(c), 3) for c in P])
E = np.array([(best[v][0] - PH[v]) / 20.3 if np.isfinite(best[v][0]) else np.nan for v in rows])
miss = [v for v, x in zip(rows, E) if not np.isfinite(x)]
mx = float(np.nanmax(abs(E))) if len(miss) < 27 else np.nan; p95 = float(np.percentile(abs(E), 95)) if not miss else np.nan
ok = not miss and mx <= .50 and p95 <= .40
for v, x in zip(rows, E): print("N1ROW %d u %.2f photo %d e %+.3f %s %s" % (v, best[v][0], PH[v], x, best[v][1], best[v][2]))
print("N1-ROWS max %.3f p95 %.3f missing %s worst v%d" % (mx, p95, miss, rows[int(np.nanargmax(abs(E)))]))
print("N1RESULT", "PASS" if ok else "FAIL")
json.dump({"rows": {v: [best[v][0], best[v][1], best[v][2], None if not np.isfinite(x) else float(x)] for v, x in zip(rows, E)},
           "max": mx, "p95": p95, "missing": miss, "pass": ok}, open(sys.argv[-1], "w"), indent=0)
