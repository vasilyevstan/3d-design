"""Fit a no-roll pinhole camera to landmark correspondences (model final-mm point <-> photo pixel).

usage: python3 fit_cam.py <landmarks.json> <out_views.json> [res_scale=2.0]
Writes one view per photo: {"name", "ref", "loc": [x,y,z], "yaw", "pitch", "lens", "res"} for render_wb_batch.py
(lens is for a 36 mm sensor width; the camera looks along (cos p cos y, cos p sin y, sin p), z up).
Bounds: lens 24-200 mm, camera 90-700 mm from the landmark centroid, pitch within +-35 degrees.
"""
import json
import sys
from math import atan2, cos, degrees, radians, sin
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

lm = json.loads(Path(sys.argv[1]).read_text())
scale = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0


def project(params, P, w, h):
    cx, cy, cz, yaw, pitch, f = params
    d = np.array([cos(pitch) * cos(yaw), cos(pitch) * sin(yaw), sin(pitch)])
    r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r)
    u = np.cross(r, d)
    p = P - np.array([cx, cy, cz])
    z = p @ d
    z = np.maximum(z, 1e-3)
    return np.stack([w / 2 + f * (p @ r) / z, h / 2 - f * (p @ u) / z], axis=1)


views = []
for ref, spec in lm.items():
    w, h = spec["size"]
    P = np.array([p[0] for p in spec["pts"]], float)
    Q = np.array([p[1] for p in spec["pts"]], float)
    centre = P.mean(axis=0)
    lo = np.array([-900, -900, 0, -10, radians(-35), 24 / 36 * w])
    hi = np.array([900, 900, 200, 10, radians(35), 200 / 36 * w])
    best = None
    for az in range(0, 360, 15):
        for el in (4, 12, 22):
            for dist in (130, 220, 380, 600):
                for lens in (30, 60, 120):
                    c0 = centre + dist * np.array([cos(radians(el)) * cos(radians(az)), cos(radians(el)) * sin(radians(az)), sin(radians(el))])
                    look = centre - c0
                    yaw0, pit0 = atan2(look[1], look[0]), atan2(look[2], np.hypot(look[0], look[1]))

                    def res(x):
                        pr = project(x, P, w, h)
                        dd = np.linalg.norm(centre - x[:3])
                        pen = 50 * (max(0, 90 - dd) + max(0, dd - 700))
                        return np.concatenate([(pr - Q).ravel(), [pen]])
                    x0 = np.array([*c0, yaw0, pit0, lens / 36 * w])
                    x0[3] = (x0[3] + np.pi) % (2 * np.pi) - np.pi
                    lo2, hi2 = lo.copy(), hi.copy()
                    lo2[3], hi2[3] = -np.pi - 0.01, np.pi + 0.01
                    x0 = np.clip(x0, lo2 + 1e-6, hi2 - 1e-6)
                    try:
                        s = least_squares(res, x0, bounds=(lo2, hi2), max_nfev=120)
                    except Exception:
                        continue
                    if best is None or s.cost < best.cost:
                        best = s
    x = best.x
    pr = project(x, P, w, h)
    err = np.hypot(*(pr - Q).T)
    lens = x[5] * 36.0 / w
    print(f"{ref}: rms {np.sqrt((err**2).mean()):.1f}px  loc=({x[0]:.1f},{x[1]:.1f},{x[2]:.1f}) "
          f"yaw={degrees(x[3]):.1f} pitch={degrees(x[4]):.1f} lens={lens:.1f}mm  dist_to_centre={np.linalg.norm(centre - x[:3]):.0f}")
    print("   per-point px error:", ", ".join(f"{e:.0f}" for e in err))
    views.append({"name": "m_" + Path(ref).stem.split("_")[0], "ref": ref, "loc": [round(float(v), 3) for v in x[:3]],
                  "yaw": round(degrees(x[3]), 3), "pitch": round(degrees(x[4]), 3), "lens": round(float(lens), 3),
                  "res": [round(w * scale), round(h * scale)]})
Path(sys.argv[2]).write_text(json.dumps(views, indent=1))
print("wrote", sys.argv[2])
