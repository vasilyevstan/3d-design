"""Blender: render the N7 stand-set model through the critic's P1 DLT camera (body frame, in flight).
usage: Blender -b --factory-startup --python-exit-code 1 -P n7_a3_render.py -- UNITS_DIR AIR_DIR OUT_DIR
Writes model-P1-{full,gear}-{ams,grey}.png (full frame 1200x810 and gear crop x0..x1,y0..y1 at xK) + render-check.json."""
import sys, json, math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

units, air, out = [Path(p) for p in sys.argv[sys.argv.index("--") + 1:]]
out.mkdir(parents=True, exist_ok=True)
pc = json.loads((Path(__file__).resolve().parent.parent / "data/gear_reference.json").read_text())["photo_c"]
S = 4.0 / (200 / 72.73)
X = np.array([r[1] for r in pc["fit"]], float) * S
U = np.array([r[2] for r in pc["fit"]], float)
A = []
for (x, y, z), (u, v) in zip(X, U):
    A.append([x, y, z, 1, 0, 0, 0, 0, -u * x, -u * y, -u * z, -u])
    A.append([0, 0, 0, 0, x, y, z, 1, -v * x, -v * y, -v * z, -v])
P = np.linalg.svd(np.array(A))[2][-1].reshape(3, 4); P = P / P[2, 3]


def proj(P, X):
    h = np.c_[X, np.ones(len(X))] @ P.T
    assert np.all(h[:, 2] > 0)
    return h[:, :2] / h[:, 2:]


rms = float(np.sqrt(np.mean(np.sum((proj(P, X) - U) ** 2, 1))))
assert abs(rms - 1.331) < 0.01, rms
C = -np.linalg.inv(P[:, :3]) @ P[:, 3]


def rq(M):
    Q, Rr = np.linalg.qr(np.flipud(M).T)
    K = np.flipud(np.fliplr(Rr.T)); R = np.flipud(Q.T)
    D = np.diag(np.sign(np.diag(K)))
    return K @ D, D @ R


M = P[:, :3].copy()
K, R = rq(M)
if np.linalg.det(R) < 0:
    K, R = rq(-M)
K = K / K[2, 2]
fx, fy, sk, cx, cy = K[0, 0], K[1, 1], K[0, 1], K[0, 2], K[1, 2]
depth = (X - C) @ R[2]
assert np.all(depth > 0), depth
f = 0.5 * (fx + fy)
Ks = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1.0]])
Psq = Ks @ np.c_[R, -R @ C]
gear = np.array([[131.37, -28.67, 0.04], [137.80, -28.67, 2.26], [141.76, -14.69, -1.05], [154.96, -14.69, 2.25],
                 [134.58, -24.91, 5.37], [148.36, -10.53, 6.0]])
err_lm = np.linalg.norm(proj(Psq, X) - proj(P, X), axis=1)
err_gear = np.linalg.norm(proj(Psq, gear) - proj(P, gear), axis=1)
print("DLT K: fx %.2f fy %.2f (fy/fx %.4f) skew %.3f cx %.1f cy %.1f; C %s" % (fx, fy, fy / fx, sk, cx, cy, np.round(C, 2)))
print("square-pixel zero-skew camera vs DLT: landmarks max %.2f px, gear max %.2f px" % (err_lm.max(), err_gear.max()))

W, H = 1200, 810
CROP = (500, 450, 740, 595, 6)          # square-pixel render windows carry a margin; n7_a3_pair.py warps to the DLT frame
T = K @ np.linalg.inv(Ks)                # exact affine: square-pixel image -> DLT image (same R, C)
hs = np.c_[proj(Psq, np.vstack([X, gear])), np.ones(len(X) + len(gear))] @ T.T
err_T = float(np.abs(hs[:, :2] / hs[:, 2:] - proj(P, np.vstack([X, gear]))).max())
assert err_T < 1e-6, err_T
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"; sh.show_shadows = False; sh.show_cavity = False; sh.show_object_outline = True
sh.object_outline_color = (0.1, 0.1, 0.1)
sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = 0.9
w = bpy.data.worlds.new("sky"); w.color = (0.196, 0.235, 0.293); sc.world = w  # photo sky sRGB ~(163,177,195) after exposure 0.9
cd = bpy.data.cameras.new("P1"); cam = bpy.data.objects.new("P1", cd); sc.collection.objects.link(cam); sc.camera = cam
cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0; cd.clip_start = 1.0; cd.clip_end = 5000.0
Rbl = np.diag([1, -1, -1]) @ R
Mw = np.eye(4); Mw[:3, :3] = Rbl.T; Mw[:3, 3] = C
cam.matrix_world = Matrix(Mw.tolist())


def set_view(x0, y0, x1, y1, k):
    Wc, Hc = (x1 - x0) * k, (y1 - y0) * k
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = Wc, Hc, 100
    cd.lens = f * k * 36.0 / Wc
    cd.shift_x = -((cx - x0) * k - Wc / 2) / Wc
    cd.shift_y = ((cy - y0) * k - Hc / 2) / max(Wc, Hc)
    bpy.context.view_layer.update()
    # check Blender's camera against the square-pixel DLT camera
    e = []
    for p in np.vstack([X, gear]):
        q = world_to_camera_view(sc, cam, Vector(p))
        ub, vb = x0 + q.x * Wc / k, y0 + (1 - q.y) * Hc / k
        e.append(np.hypot(*(np.array([ub, vb]) - proj(Psq, p[None])[0])))
    return float(max(e))


def srgb2lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def mat(name, hexcol):
    m = bpy.data.materials.new(name); m.diffuse_color = (*srgb2lin(hexcol), 1.0); return m


def add(path, m):
    d = np.load(path); v = d["v"].astype(np.float32); fc = d["f"].astype(np.int32)
    me = bpy.data.meshes.new(path.stem)
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    me.loops.add(fc.size); me.loops.foreach_set("vertex_index", fc.ravel())
    me.polygons.add(len(fc)); me.polygons.foreach_set("loop_start", np.arange(0, fc.size, 3, dtype=np.int32))
    me.update(); me.validate()
    ob = bpy.data.objects.new(path.stem, me); sc.collection.objects.link(ob); me.materials.append(m)
    return ob


white, char, alloy = mat("white", "#F3F1E9"), mat("charcoal", "#383C42"), mat("alloy", "#A9ADB2")
for p in sorted(air.glob("*.npz")):
    add(p, white)
for u in ("N", "WL", "WR", "BL", "BR"):
    for col, m in (("white", white), ("alloy", alloy), ("charcoal", char)):
        add(units / "parts" / ("%s-stand-%s.npz" % (u, col)), m)
chk = {"fx": fx, "fy": fy, "skew": sk, "cx": cx, "cy": cy, "C": C.tolist(), "f_used": f,
       "sq_vs_dlt_landmarks_max_px": float(err_lm.max()), "sq_vs_dlt_gear_max_px": float(err_gear.max())}
chk.update(T=T.tolist(), affine_err_px=err_T, windows={"full": (-40, -40, W + 40, H + 40, 2), "gear": CROP})
for view, win in chk["windows"].items():
    chk["blender_vs_sq_max_px_" + view] = set_view(*win)
    for mode in ("ams", "grey"):
        sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"
        sh.single_color = srgb2lin("#B9BBBE")
        sc.render.filepath = str(out / ("sq-P1-%s-%s.png" % (view, mode)))
        bpy.ops.render.render(write_still=True)
        print("rendered", sc.render.filepath)
print("render check", json.dumps(chk))
assert chk["blender_vs_sq_max_px_full"] < 0.5 and chk["blender_vs_sq_max_px_gear"] < 0.5, chk
(out / "render-check.json").write_text(json.dumps(chk, indent=1))
