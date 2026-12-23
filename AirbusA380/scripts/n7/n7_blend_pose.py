"""N7 display poses for AirbusA380.blend: an N7 copy of scripts/n6/n6_blend_pose.py.
The published N6 blend is already posed by n6_blend_pose.py (scene "Stand (take-off)": a rig turns the body-frame aircraft,
legs, bogies, stand and cameras so the stand base is level, aircraft 15 deg nose-up; scene "Table (level set)": linked
duplicates in the body frame on the level set). This script re-poses that file for N7 and saves a new file (the published
blend is never written):
- "Stand (take-off)": rig -> D5 (d5.json, 5.00 deg nose-up), stand mesh -> P6 run5 (stand.npz, world frame, base on z 0) at
  world identity, the N6 k16 stand-set legs / nose wheels / take-off bogies removed and the N7 stand units (units/<u>/parts/
  <U>-stand-{white,alloy,charcoal}.npz, body frame) added as rig children at identity. N-doors (P6 nose aft-door pair) kept.
  Cameras ride with the rig (body-relative) as published, except "stand" and "stand-side", which are pinned to their published
  WORLD matrices (stand base fixed and level in frame). Adds the review-N7/cams.json cameras: owner-cam, z04-main, r04-full
  (rig children, matrix_body_frame), "owner-cam (world)", "z04-main (world)" and "stand-gear-side-ortho" (world matrices;
  the body-frame z04-main drops to world z -11.3 at D5 and looks into the underside of the stand base).
- "Table (level set)": unchanged (N6 fb4 table set; the N7 table set did not ship, A6 s4) plus "table-gear-side-ortho".
- P1 body: the published Fuselage-1..4 meshes, PROVISIONAL (the P1 tail changes later). --p1 DIR swaps them for
  DIR/Fuselage-<n>.npz (v, f) or DIR/Fuselage-<n>.stl, in both scenes (shared mesh data). Frame registration: each part
  must be mirror-symmetric about body y = 0; a part already symmetric is taken as body frame, else the plate ("bed")
  frame of the published stl/ files (body turned +45 deg about z, no translation) is undone by Rz(-45 deg); anything else
  fails. Control: the registered part turned back +45 deg must fail the body-frame test. --p1-label names the body on the
  boards and in READ FIRST (default "PROVISIONAL"). OUT.parent/p1-register.json records frame, sha256 and the deviation
  from the published mesh.
usage: Blender -b --factory-startup AirbusA380.blend --python-exit-code 1 -P n7_blend_pose.py -- OUT.blend
       --units R/units/u7 --stand R/stand/d5.json --cams review-N7/cams.json [--p1 published|DIR] [--p1-label TEXT]"""
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index("--")+1:]
out = Path(a[0])
opt = {a[i][2:]: a[i+1] for i in range(1, len(a)-1, 2)}
UD, DJ, CJ = Path(opt["units"]), json.load(open(opt["stand"])), json.load(open(opt["cams"]))
P1 = opt.get("p1", "published")
P1_LABEL = opt.get("p1-label", "PROVISIONAL")
D5, D15 = Matrix(DJ["D5"]), Matrix(DJ["D15"])
UJ = json.load(open(UD/"units.json"))
dev = lambda A, B: max(abs(A[i][j]-B[i][j]) for i in range(4) for j in range(4))

sc, ts = bpy.data.scenes["Stand (take-off)"], bpy.data.scenes["Table (level set)"]
for s in (sc, ts):
    s.view_layers[0].update()
rig = bpy.data.objects["Display rig (stand base level)"]
stand = bpy.data.objects["Stand"]
if dev(rig.matrix_world, D15) > 2e-3:
    raise RuntimeError("published rig is not D15")
if dev(stand.matrix_world, Matrix.Identity(4)) > 2e-3:
    raise RuntimeError("published Stand is not at world identity")
table_sig = {o.name: (tuple(round(x, 6) for r in o.matrix_world for x in r), o.data.name if o.data else None) for o in ts.objects}
cam_w0 = {o.name: o.matrix_world.copy() for o in sc.objects if o.type == "CAMERA"}
MAT = {"white": bpy.data.materials["AMS 1 warm white"], "charcoal": bpy.data.materials["AMS 2 charcoal"],
       "alloy": bpy.data.materials["AMS 3 alloy"]}


def mesh_of(name, v, f, mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(v, float).tolist(), [], np.asarray(f, int).tolist())
    me.validate()
    me.update()
    if mat is not None:
        me.materials.append(mat)
    return me


def read_stl(p):
    b = p.read_bytes()
    n = struct.unpack("<I", b[80:84])[0]
    if 84+50*n == len(b):
        tri = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)["v"]
    else:
        tri = np.array([list(map(float, l.split()[1:4])) for l in b.decode().splitlines() if l.strip().startswith("vertex")])
    v, inv = np.unique(np.asarray(tri, float).reshape(-1, 3).round(6), axis=0, return_inverse=True)
    return v, inv.reshape(-1, 3)


# ---- P1 body (swappable; PROVISIONAL until the P1 tail ships)
SYM_TOL = 0.05  # mm: |y_min + y_max| of a part in the body frame (mirror plane y = 0)
c45 = math.cos(math.radians(45.0))
RZ_M45 = np.array([[c45, c45, 0.0], [-c45, c45, 0.0], [0.0, 0.0, 1.0]])  # Rz(-45 deg): plate ("bed") frame -> body frame
ymid = lambda v: abs(float(v[:, 1].min()+v[:, 1].max()))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
PUB_STL = Path(bpy.data.filepath).parent/"stl"
p1_src, p1_reg = {}, {}
for n in range(1, 5):
    so, to = bpy.data.objects["Fuselage-%d" % n], bpy.data.objects["Fuselage-%d.001" % n]
    if so.data is not to.data:
        raise RuntimeError("Fuselage-%d stand/table copies do not share mesh data" % n)
    if P1 != "published":
        if len(so.data.materials) != 1:
            raise RuntimeError("Fuselage-%d has %d materials; the swap keeps one" % (n, len(so.data.materials)))
        d = Path(P1)
        f_npz, f_stl = d/("Fuselage-%d.npz" % n), d/("Fuselage-%d.stl" % n)
        src = f_npz if f_npz.exists() else f_stl
        if f_npz.exists():
            z = np.load(f_npz)
            v, f = np.asarray(z["v"], float), z["f"]
        else:
            v, f = read_stl(f_stl)
        if ymid(v) <= SYM_TOL:
            frame = "body"
        elif ymid(v @ RZ_M45.T) <= SYM_TOL:
            frame, v = "bed (plate frame, Rz -45 deg applied)", v @ RZ_M45.T
        else:
            raise RuntimeError("P1 %s: not mirror-symmetric about y = 0 as body frame (y-mid %.3f) or bed frame (%.3f)" % (
                src, ymid(v), ymid(v @ RZ_M45.T)))
        ctrl = ymid(v @ RZ_M45)  # registered part turned back +45 deg: must fail the body-frame test
        if ctrl <= SYM_TOL:
            raise RuntimeError("P1 %s: frame control passed (BAD), y-mid %.4f" % (src, ctrl))
        pv = np.empty((len(so.data.vertices), 3))
        so.data.vertices.foreach_get("co", pv.ravel())
        bb_dev = float(np.abs(np.r_[v.min(0)-pv.min(0), v.max(0)-pv.max(0)]).max())
        c_dev = float(np.abs(v.mean(0)-pv.mean(0)).max())
        same = len(v) == len(pv) and len(f) == len(so.data.polygons) and bb_dev < 1e-3 and c_dev < 1e-3
        pub = PUB_STL/("Fuselage-%d.stl" % n)
        s_src, s_pub = sha(src), (sha(pub) if pub.exists() else None)
        p1_reg[so.name] = dict(source=str(src), sha256=s_src, published_stl=str(pub), published_stl_sha256=s_pub,
                               byte_identical_to_published_stl=s_src == s_pub, frame=frame, y_mid_mm=round(ymid(v), 5),
                               control_turned_back_45_y_mid_mm=round(ctrl, 3), control="NEGATIVE CONTROL OK",
                               vertices=len(v), faces=len(f), published_vertices=len(pv), published_faces=len(so.data.polygons),
                               bbox_dev_vs_published_mm=round(bb_dev, 5), centroid_dev_vs_published_mm=round(c_dev, 5),
                               identical_to_published_mesh=same)
        print("P1 %s: %s, frame %s, y-mid %.5f; control turned back +45 deg y-mid %.2f -> NEGATIVE CONTROL OK; vs published mesh "
              "bbox dev %.5f centroid dev %.5f mm, %d/%d verts -> %s; sha256 %s published stl" % (
                  so.name, src.name, frame, ymid(v), ctrl, bb_dev, c_dev, len(v), len(pv), "IDENTICAL" if same else "DIFFERS",
                  "==" if s_src == s_pub else "!="))
        me = mesh_of("P1 Fuselage-%d (%s)" % (n, d.name), v, f, so.data.materials[0])
        so.data = me
        to.data = me
        p1_src[so.name] = str(src)
    else:
        p1_src[so.name] = "published N6 mesh '%s'" % so.data.name
    for o in (so, to):
        o["P1"] = "%s: %s%s" % (P1_LABEL, p1_src[so.name], " (P1 tail changes later)" if P1_LABEL == "PROVISIONAL" else "")
if p1_reg:
    out.parent.mkdir(parents=True, exist_ok=True)
    json.dump(dict(p1=P1, label=P1_LABEL, sym_tol_mm=SYM_TOL, parts=p1_reg), open(out.parent/"p1-register.json", "w"), indent=1)

# ---- stand scene: N6 k16 stand set out, rig to D5, P6 run5 stand
OLD = ["N-leg", "N-wheels"] + ["%s-leg" % u for u in ("WR", "WL", "BR", "BL")] + ["%s-bogie-T" % u for u in ("WR", "WL", "BR", "BL")]
for n in OLD:
    o = bpy.data.objects[n]
    if any(c.name.endswith("(table)") or c.name.startswith("Bogies | table") for c in o.users_collection):
        raise RuntimeError("%s is in the table scene" % n)
    bpy.data.objects.remove(o, do_unlink=True)
old_bc = bpy.data.collections.get("Bogies | stand set (take-off tilt, glued once)")
if old_bc is not None:
    if len(old_bc.objects):
        raise RuntimeError("stand bogie collection not empty")
    bpy.data.collections.remove(old_bc)
rig.matrix_world = D5
sc.view_layers[0].update()
sd = np.load(DJ["stand_npz"])
old_me = stand.data
stand.data = mesh_of("Stand P6 N7 D5 run5", sd["v"], sd["f"], old_me.materials[0])
if old_me.users == 0:
    bpy.data.meshes.remove(old_me)
stand.matrix_world = Matrix.Identity(4)
for cname in ("stand", "stand-side"):
    c = bpy.data.objects[cname]
    c.matrix_world = cam_w0[cname]
    c["n7_note"] = "pinned to the published N6 world matrix: stand base fixed and level in frame; other cameras ride with the rig"
gc = bpy.data.collections.new("Gear | N7 stand set (%s, D5, glued)" % UD.name)
sc.collection.children.link(gc)
n_units = 0
for u in ("N", "WR", "WL", "BR", "BL"):
    for col in ("white", "alloy", "charcoal"):
        z = np.load(UD/"parts"/("%s-stand-%s.npz" % (u, col)))
        ob = bpy.data.objects.new("N7 %s-stand %s" % (u, col), mesh_of("N7 %s-stand %s" % (u, col), z["v"], z["f"], MAT[col]))
        gc.objects.link(ob)
        ob.parent = rig
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = Matrix.Identity(4)
        ob["n7_unit"] = "%s-stand (%s), body frame; trim %s" % (u, UD.name, UJ["%s-stand" % u].get("trim"))
        n_units += 1

# ---- review cameras (cams.json): body-frame (rig children) and world
ccol = bpy.data.collections["Cameras"]
for name in ("owner-cam", "z04-main", "r04-full"):
    cj = CJ["cameras"][name]
    if dev(D15 @ Matrix(cj["matrix_body_frame"]), Matrix(cj["matrix_world"])) > 2e-3:
        raise RuntimeError("cams.json %s: matrix_world != D15 @ matrix_body_frame" % name)
for name, world in (("owner-cam", False), ("z04-main", False), ("r04-full", False), ("owner-cam", True), ("z04-main", True), ("stand-gear-side-ortho", True)):
    cj = CJ["cameras"][name]
    cd = bpy.data.cameras.new(name)
    cd.type = cj["type"]
    cd.sensor_width = cj.get("sensor_width_mm", 36.0)
    cd.sensor_fit = cj.get("sensor_fit", "HORIZONTAL")
    if cd.type == "ORTHO":
        cd.ortho_scale = cj["ortho_scale"]
    else:
        cd.lens = cj["lens_mm"]
    cd.clip_start, cd.clip_end = 0.5, 3000
    ob = bpy.data.objects.new(name + (" (world)" if world and name in ("owner-cam", "z04-main") else ""), cd)
    ccol.objects.link(ob)
    if world:
        ob.matrix_world = Matrix(cj["matrix_world"])
    else:
        ob.parent = rig
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = Matrix(cj["matrix_body_frame"])
    ob["resolution"] = cj["resolution"]
    ob["n7_note"] = "review-N7/cams.json '%s' %s" % (name, "matrix_world (world-fixed)" if world else "matrix_body_frame (rides with the rig)")
cj = CJ["cameras"]["table-gear-side-ortho"]
cd = bpy.data.cameras.new("table-gear-side-ortho")
cd.type, cd.ortho_scale, cd.sensor_width, cd.clip_start, cd.clip_end = "ORTHO", cj["ortho_scale"], 36.0, 0.5, 3000
ob = bpy.data.objects.new("table-gear-side-ortho", cd)
bpy.data.collections["Cameras (table)"].objects.link(ob)
ob.matrix_world = Matrix(cj["matrix_world"])
ob["resolution"] = cj["resolution"]
for s in (sc, ts):
    s.view_layers[0].update()

# ---- gates
errs = []
if dev(rig.matrix_world, D5) > 1e-5:
    errs.append("rig != D5")
sw = np.array(stand.matrix_world)
vs = np.asarray(sd["v"], float) @ sw[:3, :3].T + sw[:3, 3]
base = vs[vs[:, 2] < 0.05]
if abs(vs[:, 2].min()) > 1e-4 or len(base) < 3 or np.ptp(base[:, 2]) > 1e-4:
    errs.append("stand base not level on z 0 (min %.5f, base ptp %.5f)" % (vs[:, 2].min(), np.ptp(base[:, 2]) if len(base) else -1))
for cname in ("stand", "stand-side"):
    if dev(bpy.data.objects[cname].matrix_world, cam_w0[cname]) > 1e-4:
        errs.append("%s not pinned" % cname)
for name in ("owner-cam", "z04-main", "r04-full"):
    if dev(bpy.data.objects[name].matrix_world, D5 @ Matrix(CJ["cameras"][name]["matrix_body_frame"])) > 1e-4:
        errs.append("%s not D5 @ body" % name)
left = [n for n in OLD if n in bpy.data.objects]
if left:
    errs.append("old gear still present: %s" % left)
if n_units != 15:
    errs.append("units %d != 15" % n_units)
table_now = {o.name: (tuple(round(x, 6) for r in o.matrix_world for x in r), o.data.name if o.data else None) for o in ts.objects}
changed = [k for k in table_sig if table_now.get(k) != table_sig[k] and not (P1 != "published" and k.startswith("Fuselage-"))]
if changed or set(table_now) - set(table_sig) != {"table-gear-side-ortho"}:
    errs.append("table scene changed: %s %s" % (changed, set(table_now) - set(table_sig)))
fus = bpy.data.objects["Fuselage-1"]
vw = [fus.matrix_world @ v.co for v in fus.data.vertices]
nose, tail = min(vw, key=lambda p: p.x), max(vw, key=lambda p: p.x)
pitch_body = math.degrees(math.atan2(-rig.matrix_world[2][0], rig.matrix_world[0][0]))
print("POSE rig pitch %.4f deg nose-up; nose tip z %.2f tail-cone tip z %.2f; stand base z %.5f..%.5f (%d base verts)" % (
    pitch_body, nose.z, tail.z, base[:, 2].min(), base[:, 2].max(), len(base)))
if abs(pitch_body-5.0) > 1e-3:
    errs.append("pitch %.4f != 5.0" % pitch_body)
if errs:
    raise RuntimeError("POSE GATE FAIL: %s" % errs)
print("POSE GATE PASS: rig D5 (5.000 deg), stand run5 base level on z 0, stand/stand-side pinned, 15 unit meshes, "
      "owner-cam/z04-main/r04-full = D5 @ body, table scene unchanged")

for x in (sc, ts):
    x.display.render_aa = "16"
    sh = x.display.shading
    sh.light, sh.studio_light, sh.color_type = "STUDIO", "paint.sl", "MATERIAL"
    sh.show_cavity, sh.cavity_type, sh.show_shadows = True, "BOTH", False
    x.view_settings.exposure = 0.0
sc.camera = bpy.data.objects["stand"]
note = bpy.data.texts.get("READ FIRST") or bpy.data.texts.new("READ FIRST")
note.clear()
tw, tb = UJ["WL-stand"]["trim"], UJ["BL-stand"]["trim"]
p1_note = ("PROVISIONAL (%s); the P1 tail changes later" % ("published N6 body" if P1 == "published" else P1) if P1_LABEL == "PROVISIONAL"
           else "%s (%s)" % (P1_LABEL, "published N6 body" if P1 == "published" else P1))
note.write("MERIDIAN 380 (A380-861 shape), 1:250, N7 (stand set %s). Inspection file; print from AirbusA380.gcode.3mf.\n"
           "Scene 'Stand (take-off)': the P6 stand (run5) base is level on the ground and the aircraft sits 5.0 deg nose-up\n"
           "(D5) with the N7 stand gear units glued (WLG %.1f, BLG %.1f deg front axle low in the body frame = %+.1f / %+.1f\n"
           "in the world). Scene 'Table (level set)': the aircraft rests on all 22 tyres with the N6 fb4 table set (the N7\n"
           "table set did not ship). P1 body: %s.\n" % (UD.name, tw, tb, tw-5.0, tb-5.0, p1_note))
for w in bpy.data.window_managers[0].windows:
    w.scene = sc
bpy.context.preferences.filepaths.save_version = 0
out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
print("SAVED", out, "P1", P1, "|", P1_LABEL, "| units", UD.name)
