"""Owner camera (approximate): the owner's N11 viewport screenshot (owner-N12.png) re-solved as a world camera on the N11 blend's Stand scene
(stand-env python). Unknowns: 6-DOF pose + focal length (principal point at the image centre: a viewport crop off-centre is absorbed by the
pose to first order); data: owner-picks.json (7 points picked by eye) against the N11 landmark world points (render_pnp.py landmarks).
Least squares in pixels, multi-start. The same world camera renders N11 and N12 (the same viewport in both blends).
usage: PY owner_cam_n12.py N11_LM.json OWNER_PICKS.json OUT.json"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

LM = json.loads(Path(sys.argv[1]).read_text())
PK = json.loads(Path(sys.argv[2]).read_text())
W, H = PK["size"]
names = [n for n in PK["points"] if n in LM["landmarks_world"]]
P3 = np.array([LM["landmarks_world"][n] for n in names]); P2 = np.array([PK["points"][n] for n in names])
cx, cy = W / 2, H / 2


def project(x, P):
    Rm = Rotation.from_rotvec(x[:3]).as_matrix(); C = x[3:6]; f = np.exp(x[6])
    q = (P - C) @ Rm.T
    return np.c_[cx + f * q[:, 0] / -q[:, 2], cy - f * q[:, 1] / -q[:, 2]], -q[:, 2]


def look(C, tgt):
    fwd = (tgt - C) / np.linalg.norm(tgt - C)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return Rotation.from_matrix(np.vstack([right, up, -fwd])).as_rotvec()


ctr = P3.mean(0)
best = None
for az in np.radians(np.arange(-70, 71, 14)):
    for el in np.radians([-30, -15, -5, 5]):
        for D in (150, 300, 600):
            C0 = ctr + D * np.array([np.sin(az), -np.cos(az) * np.cos(el), np.sin(el)])
            for f0 in (600, 1200, 2400):
                x0 = np.r_[look(C0, ctr), C0, np.log(f0)]
                try:
                    r = least_squares(lambda x: (project(x, P3)[0] - P2).ravel(), x0, method="lm", max_nfev=3000)
                except Exception:
                    continue
                uv, dep = project(r.x, P3)
                if (dep <= 0).any():
                    continue
                rms = float(np.sqrt(np.mean(np.sum((uv - P2) ** 2, 1))))
                if best is None or rms < best[0]:
                    best = (rms, r.x)
rms, x = best
uv, dep = project(x, P3)
res = {n: float(np.hypot(*(uv[i] - P2[i]))) for i, n in enumerate(names)}
f = float(np.exp(x[6])); Rm = Rotation.from_rotvec(x[:3]).as_matrix()
M = np.eye(4); M[:3, :3] = Rm.T; M[:3, 3] = x[3:6]
k = 2
out = dict(note=__doc__.split("\n")[0], image_size=[W, H], render_res=[W * k, H * k], f_px=f, lens_mm=f * 36.0 / W, sensor_fit="HORIZONTAL", shift=[0.0, 0.0],
           cam_world_matrix=M.tolist(), cam_location=x[3:6].tolist(), fit=dict(points=names, rms_px=rms, residual_px=res, fit_uv={n: uv[i].tolist() for i, n in enumerate(names)}),
           n11_blend=LM["blend"], approximate=True)
Path(sys.argv[3]).write_text(json.dumps(out, indent=1))
print("OWNER-CAM approximate fit on the N11 blend: %d picks, rms %.1f px, max %.1f px (%s); f %.0f px (lens %.1f mm on 36 mm), camera at (%.1f %.1f %.1f), depth %.0f-%.0f mm -> %s" % (
    len(names), rms, max(res.values()), max(res, key=res.get), f, f * 36 / W, *x[3:6], dep.min(), dep.max(), sys.argv[3]))
