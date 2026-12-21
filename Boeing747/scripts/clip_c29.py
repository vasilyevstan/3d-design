"""G-CLIP (B12, D44): run present.py with every render replaced by a clip audit of the active camera. For each shot, every
rendered mesh's vertices that project inside the frame must lie within [clip_start, clip_end] in camera depth: kept fraction
>= 99.5 % per object (vertex proxy of the silhouette ratio; deviation D-GM5). Control: near 500 on the nose close-up.
usage: Blender -b OUT/Boeing747.blend -P clip_c29.py -- OUT_SCRATCH"""
import bpy, sys, json, math
import numpy as np
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
rec = []
_cache = {}


def verts_world(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape(-1, 3)
    M = np.array(ob.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]


def audit(name=None, near=None):
    s = bpy.context.scene
    cam = s.camera
    cd = cam.data
    dg = bpy.context.evaluated_depsgraph_get()
    Mi = np.array(cam.matrix_world.inverted())
    cs, ce = (near if near is not None else cd.clip_start), cd.clip_end
    rx, ry = s.render.resolution_x, s.render.resolution_y
    worst = (1.0, None); dmin, dmax = 1e9, -1e9; nobj = 0
    for ob in s.objects:
        if ob.type != "MESH" or ob.hide_render or not ob.visible_get():
            continue
        W = verts_world(ob, dg)
        if not len(W):
            continue
        C = W @ Mi[:3, :3].T + Mi[:3, 3]
        depth = -C[:, 2]
        if cd.type == "ORTHO":
            sc = cd.ortho_scale / 2
            ax, ay = (sc, sc * ry / rx) if rx >= ry else (sc * rx / ry, sc)
            inframe = (np.abs(C[:, 0]) <= ax) & (np.abs(C[:, 1]) <= ay)
        else:
            f = cd.lens / (cd.sensor_width if rx >= ry else cd.sensor_width)
            tx = (cd.sensor_width / 2) / cd.lens
            ty = tx * ry / rx
            with np.errstate(divide="ignore", invalid="ignore"):
                inframe = (depth > 0) & (np.abs(C[:, 0] / depth) <= tx) & (np.abs(C[:, 1] / depth) <= ty)
        if not inframe.any():
            continue
        nobj += 1
        d = depth[inframe]
        dmin, dmax = min(dmin, d.min()), max(dmax, d.max())
        kept = float(((d >= cs) & (d <= ce)).mean())
        if kept < worst[0]:
            worst = (kept, ob.name)
    return dict(name=name or Path(s.render.filepath).stem, type=cd.type, clip=[cs, ce], d=[float(dmin), float(dmax)],
                objects=nobj, worst=worst[0], worst_obj=worst[1], width=float(cd.ortho_scale if cd.type == "ORTHO" else cd.lens))


def _render_stub(**k):
    rec.append(audit())
    return {"FINISHED"}


src = (HERE / "present.py").read_text()
src = src.replace("bpy.ops.render.render(write_still=True)", "_render_stub(write_still=True)")
src = src.replace("bpy.ops.wm.save_as_mainfile(", "(lambda **k: None)(")
g = dict(__name__="__main__", __file__=str(HERE / "present.py"), _render_stub=_render_stub)
exec(compile(src, "present.py(clip-audit)", "exec"), g)

fails = [r for r in rec if r["worst"] < .995]
for r in rec:
    print(f"  CLIP {r['name']}: {r['type']} clip {r['clip'][0]:.1f}-{r['clip'][1]:.0f}, depth {r['d'][0]:.1f}-{r['d'][1]:.1f}, "
          f"{r['objects']} objects, worst kept {100 * r['worst']:.2f} % ({r['worst_obj']})")
print(f"G-CLIP {'PASS' if not fails and rec else 'FAIL'}: {len(rec)} shots, every in-frame object >= 99.5 % within [near, far]; "
      f"min kept {100 * min(r['worst'] for r in rec):.2f} %; per-camera near/far from view-space bounds (present.py fit_clip, D44)" + (f"; failing {[r['name'] for r in fails]}" if fails else ""))
# control: near 500 on the nose close-up (smallest ortho width shot whose name mentions nose, else the smallest)
nose = [r for r in rec if "nose" in r["name"].lower()] or rec
tgt = min(nose, key=lambda r: r["width"])
print("  control target:", tgt["name"], tgt["width"])
sys.stdout.flush()
# re-pose the camera for that shot is not stored; re-run the audit on the stored state via a fresh replay
_replay = []
def _render_stub2(**k):
    s = bpy.context.scene
    if Path(s.render.filepath).stem == tgt["name"]:
        _replay.append(audit(near=500.0))
    return {"FINISHED"}
g2 = dict(__name__="__main__", __file__=str(HERE / "present.py"), _render_stub=_render_stub2)
bpy.ops.wm.open_mainfile(filepath=bpy.data.filepath)
exec(compile(src, "present.py(clip-control)", "exec"), g2)
c = _replay[0] if _replay else dict(worst=1.0)
print(f"{'NEGATIVE CONTROL OK' if c['worst'] < .995 else 'NEGATIVE CONTROL FAILED'}: G-CLIP near 500 on {tgt['name']} -> worst kept "
      f"{100 * c['worst']:.2f} % ({c.get('worst_obj')})")
