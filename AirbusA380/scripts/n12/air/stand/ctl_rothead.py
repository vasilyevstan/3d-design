"""N12 R5 S-PRINT-CAD control (chal C01): rigidly pitch the s3c head (stand-world.stl, world frame, M at (0,0,58.08)) from 15.0 to
TARGET deg about M; head = everything above world Z ZH (the saddle/pad/peg). Sum downward-face area above world Z55 steeper than
45 deg from vertical (S-PRINT-CAD cad_down reader). Must FAIL (> 0; chal 69.25 mm2 at 10.25). The candidate s4 stand-world.stl is
read with the same reader (gate == 0). usage: ctl_rothead.py S3C_WORLD S4_WORLD [TARGET 10.25] [ZH 52.0]"""
import sys, math, numpy as np, trimesh
a, c = sys.argv[1], sys.argv[2]
tgt = float(sys.argv[3]) if len(sys.argv) > 3 else 10.25; zh = float(sys.argv[4]) if len(sys.argv) > 4 else 52.0
M = np.array([0.0, 0.0, 58.08])
def down(m, z0=55.0, ang=45.0):
    fz = m.triangles_center[:, 2]; nz = m.face_normals[:, 2]
    T = m.triangles; L = np.linalg.norm(T[:, [1, 2, 0]] - T, axis=2).max(1); alt = 2 * m.area_faces / np.maximum(L, 1e-12)
    k = (nz < -1e-6) & (fz > z0) & (alt >= 0.001)
    an = np.degrees(np.arcsin(np.clip(-nz[k], 0, 1))); bad = an > ang
    i = int(np.argmax(an)) if k.any() else 0
    return float(m.area_faces[k][bad].sum()), (float(an.max()) if k.any() else 0.0), (m.triangles_center[k][i].round(3).tolist() if k.any() else None)
def rot(m, d):
    # pitch convention: world z_w = z cos - x sin for the body; a stand pitched by +d tilts its head nose-up: rotate about Y through M
    t = math.radians(d); R = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
    v = np.asarray(m.vertices).copy(); k = v[:, 2] > zh
    v[k] = (v[k] - M) @ R.T + M
    return trimesh.Trimesh(v, m.faces, process=False)
ms = trimesh.load(a, force="mesh"); mc = trimesh.load(c, force="mesh")
b0 = down(ms); print("INFO s3c head as built (15.0): %.4f mm2 > 45 above Z55, max %.3f at %s" % b0)
res = {}
for s in (+1, -1):
    r = down(rot(ms, s * (15.0 - tgt)), ang=45.0); r46 = down(rot(ms, s * (15.0 - tgt)), ang=46.0)
    res[s] = (r, r46); print("INFO rotate %+.2f deg: %.4f mm2 > 45 (%.4f > 46), max %.3f at %s" % (s * (15.0 - tgt), r[0], r46[0], r[1], r[2]))
s = max(res, key=lambda k: res[k][0][0]); r = res[s][0]
print("CONTROL S-PRINT-CAD-rothead: s3c head (Z > %.1f) rigidly pitched 15.00 -> %.2f about M (%+.2f deg): %.4f mm2 downward > 45 above world Z55 "
      "(> 46: %.4f; chal 69.25 / 59.08), max %.3f deg at %s -> %s" % (zh, tgt, s * (15.0 - tgt), r[0], res[s][1][0], r[1], r[2],
      "FAIL (as required) NEGATIVE CONTROL OK" if r[0] > 0 else "PASS -> CONTROL BROKEN"))
g = down(mc); print("GATE S-PRINT-CAD-head s4 (re-lofted in print frame): %.4f mm2 downward > 45 above world Z55, max %.3f deg at %s (== 0) -> %s" % (g[0], g[1], g[2], "PASS" if g[0] == 0 else "FAIL"))
