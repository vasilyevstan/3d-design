"""N11 rear-ams-shadow render (lead ruling F5: one rear-ams render with cavity/shadow on, N10 against N11, measured mean luminance).
Blender -b --factory-startup <blend> -P render_shadow.py -- <render-cams.json> <out.png> <depth.json> [<noshadow.png>]
    [--light lx,ly,lz] [--intensity i]
Renders the 'rear' camera of render-cams.json exactly as render_views.py does (Table scene, ortho, in-memory grey table plate, AMS look:
Workbench, MATERIAL colour, paint.sl, exposure 0, cavity BOTH, AgX, aa 16, world .93) with Workbench shadows ON. Workbench turns
scene.display.light_direction (lx, ly, lz) into the world travel direction (-lx, lz, -ly), i.e. the light comes from (lx, -lz, ly)
(checked: (1, 0, 0) lights the +X-facing tail-cone face). Default LIGHT (0.8032, 0.5624, 0.1961) comes from behind the camera,
36.6 deg off the tail axis (35 deg up, a little to port): more than atan(2.10 / 4.00) = 27.7 deg, so the lip shades the whole T7 bore
floor. Shadow intensity 0.75 (Blender default 0.5: bore only 0.79 x the lip ring, sweep in n11/gear/pubwork-run10/shadow); shift and
focus at their defaults. Optional <noshadow.png>: the same camera with shadows off, which shadow_lum.py requires to equal the
published rear-ams.png pixel for pixel. The blend is never saved.
T7 bore on the mesh, not assumed: rays along the camera axis through every pixel centre of a window around the tail-cone axis
(world (352, 0, 41.15)) give the first-hit X and part per pixel (written to <depth.json> for shadow_lum.py)."""
import bpy, json, sys
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

A_ = sys.argv[sys.argv.index("--") + 1:]
light, inten = "0.8032,0.5624,0.1961", 0.75
if "--light" in A_:
    i = A_.index("--light"); light = A_[i + 1]; del A_[i:i + 2]
if "--intensity" in A_:
    i = A_.index("--intensity"); inten = float(A_[i + 1]); del A_[i:i + 2]
LIGHT = tuple(float(x) for x in light.split(","))
CAMJ, OUTP, DEPTH = Path(A_[0]), Path(A_[1]), Path(A_[2])
NOSH = Path(A_[3]) if len(A_) > 3 else None
cj = json.loads(CAMJ.read_text())
c = cj["cameras"]["rear"]
T = bpy.data.scenes["Table"]

pd = cj["table_plate"]
cx, hx, hy, pz = pd["centre_x"], pd["size_mm"][0] / 2, pd["size_mm"][1] / 2, pd["z"]
pm = bpy.data.meshes.new("views table plate")
pm.from_pydata([(cx - hx, -hy, pz), (cx + hx, -hy, pz), (cx + hx, hy, pz), (cx - hx, hy, pz)], [], [(0, 1, 2, 3)])
pmat = bpy.data.materials.new("views table plate"); pmat.diffuse_color = tuple(pd["colour"]) + (1.,); pm.materials.append(pmat)
plate = bpy.data.objects.new("views table plate", pm); T.collection.objects.link(plate)
plate.hide_render = not c["table_plate"]

lk = cj["look"]
T.render.engine = lk["engine"]; T.display.render_aa = lk["render_aa"]
w = bpy.data.worlds.new("views world"); w.color = tuple(lk["world"]); T.world = w
sh = T.display.shading; sh.light = lk["light"]; sh.show_cavity = True; sh.cavity_type = lk["cavity"]
T.view_settings.view_transform = lk["view_transform"]; T.view_settings.look = "None"; T.render.resolution_percentage = 100
T.render.film_transparent = False
sh.color_type = lk["ams"]["color_type"]; sh.studio_light = lk["ams"]["studio_light"]; T.view_settings.exposure = lk["ams"]["exposure"]

cd = bpy.data.cameras.new("views-rear"); co = bpy.data.objects.new("views-rear", cd); T.collection.objects.link(co)
cd.clip_start, cd.clip_end = .5, 8000; cd.sensor_fit = "AUTO"
co.location = Vector(c["location"])
co.rotation_euler = (Vector(c["target"]) - Vector(c["location"])).to_track_quat("-Z", "Y").to_euler()
co.matrix_world = Matrix.Translation(co.location) @ co.rotation_euler.to_matrix().to_4x4()  # new object: no depsgraph update in -b
assert c["type"] == "ORTHO"
cd.type = "ORTHO"; cd.ortho_scale = c["ortho_scale"]; cd.shift_x, cd.shift_y = c["shift"]
T.camera = co; RX, RY = c["res"]; T.render.resolution_x, T.render.resolution_y = RX, RY
T.display.light_direction = LIGHT
sh.shadow_intensity = inten


def render(path, shadows):
    sh.show_shadows = shadows
    T.render.filepath = str(path)
    bpy.ops.render.render(write_still=True, scene=T.name)
    print("RENDER rear-ams shadows=%s %s" % (shadows, path), flush=True)


OUTP.parent.mkdir(parents=True, exist_ok=True)
render(OUTP, True)
if NOSH:
    NOSH.parent.mkdir(parents=True, exist_ok=True)
    render(NOSH, False)

# pixel-centre rays (ortho): camera frame from location + rotation (as rendered)
Rm = co.rotation_euler.to_matrix()
right, up, fwd = Vector(Rm.col[0]), Vector(Rm.col[1]), -Vector(Rm.col[2])
s = c["ortho_scale"] / max(RX, RY)
loc = Vector(c["location"]) + right * (c["shift"][0] * c["ortho_scale"]) + up * (c["shift"][1] * c["ortho_scale"])
AX = Vector((352.0, 0.0, 41.15))
u, v, _ = world_to_camera_view(T, co, AX)
pcx, pcy = u * RX, (1 - v) * RY
HW = 25
i0, j0 = int(round(pcx)) - HW, int(round(pcy)) - HW
ii, jj = np.meshgrid(np.arange(i0, i0 + 2 * HW + 1), np.arange(j0, j0 + 2 * HW + 1))
du = (ii + 0.5 - RX / 2) * s
dv = -(jj + 0.5 - RY / 2) * s
L = np.array(loc); Rv, Uv, Fv = np.array(right), np.array(up), np.array(fwd)
O = L[None, None, :] + du[..., None] * Rv + dv[..., None] * Uv
O = O.reshape(-1, 3)
# check the pixel mapping against world_to_camera_view on the window centre pixel
k = (HW * (2 * HW + 1)) + HW
u2, v2, _ = world_to_camera_view(T, co, Vector(O[k]) + Vector(Fv) * 100)
mapping_err_px = float(np.hypot(u2 * RX - (i0 + HW + 0.5), (1 - v2) * RY - (j0 + HW + 0.5)))

wr = (HW + 2) * s
tris, owner = [], []
names = []
for o in T.objects:
    if o.type != "MESH" or o.name == plate.name:
        continue
    assert o.parent is None
    M = np.array(o.matrix_basis)
    me = o.data
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    V = V @ M[:3, :3].T + M[:3, 3]
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3)
    P = V[t]  # (n, 3, 3)
    pu = (P - L) @ Rv; pv = (P - L) @ Uv
    cu, cv = float(du.mean()), float(dv.mean())
    keep = (pu.max(1) > cu - wr) & (pu.min(1) < cu + wr) & (pv.max(1) > cv - wr) & (pv.min(1) < cv + wr) & (P[:, :, 0].max(1) > 300)
    if keep.any():
        tris.append(P[keep]); owner += [len(names)] * int(keep.sum()); names.append(o.name)
P = np.concatenate(tris); owner = np.array(owner)
e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
pv_ = np.cross(Fv[None, :], e2); det = (e1 * pv_).sum(1)
ok = np.abs(det) > 1e-12
P, e1, e2, pv_, det, owner = P[ok], e1[ok], e2[ok], pv_[ok], det[ok], owner[ok]
hitx = np.full(len(O), np.nan); hito = np.full(len(O), -1)
for a in range(0, len(O), 16):
    o_ = O[a:a + 16]
    tv = o_[:, None, :] - P[None, :, 0]
    uu = (tv * pv_[None]).sum(2) / det[None]
    q = np.cross(tv, e1[None])
    vv = (q * Fv[None, None, :]).sum(2) / det[None]
    tt = (q * e2[None]).sum(2) / det[None]
    hit = (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (tt > 0)
    tt = np.where(hit, tt, np.inf)
    b = tt.argmin(1); tb = tt[np.arange(len(o_)), b]
    good = np.isfinite(tb)
    hitx[a:a + 16][good] = (o_[good] + tb[good, None] * Fv[None])[:, 0]
    hito[a:a + 16][good] = owner[b[good]]
N = 2 * HW + 1
out = dict(blend=bpy.data.filepath, render=str(OUTP), noshadow=str(NOSH) if NOSH else None, camera="rear", camera_def=c,
           look="render-cams.json look 'ams' + Workbench shadows ON (cavity BOTH as the view set)", light_direction=list(LIGHT),
           light_from_world=[LIGHT[0], -LIGHT[2], LIGHT[1]], shadow_intensity=sh.shadow_intensity, shadow_shift=T.display.shadow_shift,
           shadow_focus=T.display.shadow_focus, axis_point=list(AX), axis_px=[pcx, pcy], mm_per_px=s, mapping_err_px=mapping_err_px,
           window=dict(i0=i0, j0=j0, n=N), tris_tested=int(len(P)), parts=names,
           hit_x=[[None if np.isnan(x) else round(float(x), 4) for x in row] for row in hitx.reshape(N, N)],
           hit_part=hito.reshape(N, N).tolist())
DEPTH.parent.mkdir(parents=True, exist_ok=True)
DEPTH.write_text(json.dumps(out))
print("DEPTH window %dx%d at px (%.2f, %.2f), %.4f mm/px, %d tris from %s, mapping err %.3f px -> %s"
      % (N, N, pcx, pcy, s, len(P), names, mapping_err_px, DEPTH), flush=True)
