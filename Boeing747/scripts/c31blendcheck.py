"""C31b Part D saved-file check of the display blend (the REVIEW 2026-12-23 "Digital checks on the saved file", made a gate).

usage: Blender -b SHIPPED.blend --python-exit-code 1 -P c31blendcheck.py -- SEALED_Z9.blend OUT_JSON [--wing-ground W] [--body-ground B]
       [--tol T] [--ctl]
  SHIPPED.blend = c31stand_blend.py output; SEALED_Z9.blend = its input (c31z9views.py --save-blend, table frame).
GATE BLEND-SAVED PASS needs, on the saved file:
  B1 scenes Stand (active on open) and Table;
  B2 mesh-data digest (vertex coordinates, loop topology, material names of every mesh) equal to the sealed z9 blend's;
  B3 Stand: every main truck's tyre-line angle to the ground (line through the front and rear tyre-pair centres, front up +, four
     tyres) equals the target within T (default 0.10 deg): wing W (default 67.57), body B (default 25.01 = 15.00 stand + 10.01 stop);
  B4 Stand: no triangle overlap of any truck with its leg or with any other part at its stop;
  B5 both cameras frame every sampled vertex of their scene (every 40th vertex); every scene is evaluated first (D-C31b-B5S:
     matrix_world is runtime-only, so an inactive scene read without evaluation sits at identity);
  B5s Table camera: evaluated pose equals its saved transform (1e-4), and it frames the Table model in front of the camera inside
     its clip range (D-C31b-B5S);
  B6 Table: every object at identity, no stand, mesh data shared with Stand; left wing and body trucks 0.000 +- 0.01 deg;
  B7 every 3D viewport looks through the camera;
  B8 (D-C31b-KEY1W C05) --geometry GEO: GEO gear/<truck>/installed_stop of all four main trucks equals the evaluated Stand
     scene within 0.05 deg (to_ground_deg_on_stand = the B3 tyre-line angle; to_airframe_deg = that minus the airframe pitch
     read from Fuselage_Fore's evaluated matrix_world), and gear/<truck>/tilt is labelled legacy (tilt_role); the shipped gate
     must be given --geometry.
--export-geometry SRC DST: write DST = SRC + gear/<truck>/installed_stop (from this evaluated blend) + tilt_role (legacy).
--ctl-expect P (with --ctl): the control counts only if a failure clause starts with P (e.g. B8).
--ctl-table-cam zero|yaw180|shift=D (with --ctl): a wrong saved basis of the Table camera (location zeroed, yawed 180 deg about
     world z, moved D mm along its own x) set in memory before evaluation must FAIL (D-C31b-B5S controls).
--ctl: the same judgement must FAIL (the caller passes a control file: main's C31 blend with body 22.01, or the table-frame z9 blend).
Exit 0 on PASS (or, with --ctl, on the required FAIL: NEGATIVE CONTROL OK).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1:]
SEALED, OUTJ = Path(a[0]), Path(a[1])
opt = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
TCAM = a[a.index("--ctl-table-cam") + 1] if "--ctl-table-cam" in a else ""
WING, BODY, TOL, CTL = opt("--wing-ground", 67.57), opt("--body-ground", 25.01), opt("--tol", 0.10), "--ctl" in a
GEO = Path(a[a.index("--geometry") + 1]) if "--geometry" in a else None
EXPG = (Path(a[a.index("--export-geometry") + 1]), Path(a[a.index("--export-geometry") + 2])) if "--export-geometry" in a else None
CTL_EXPECT = a[a.index("--ctl-expect") + 1] if "--ctl-expect" in a else ""
INST_TOL = 0.05
TILT_ROLE = "legacy build pose (build.py GEAR_POSE); the installed stop is installed_stop"


def digest(meshes):
    h = hashlib.sha256()
    for me in sorted(meshes, key=lambda m: m.name):
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
        lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
        h.update(me.name.encode()); h.update(co.tobytes()); h.update(lv.tobytes())
        h.update(",".join(m.name for m in me.materials if m).encode())
    return h.hexdigest(), len(meshes)


def wverts(o):
    me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    A = np.array(o.matrix_world); return V @ A[:3, :3].T + A[:3, 3]


def tris(o):
    me = o.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get("vertices", T); return T.reshape(-1, 3)


def tree(o):
    return BVHTree.FromPolygons(wverts(o).tolist(), tris(o).tolist())


def islands(T, n):
    p = np.arange(n)

    def f(i):
        while p[i] != i:
            p[i] = p[p[i]]; i = p[i]
        return i
    for x0, y0, z0 in T:
        for x, y in ((x0, y0), (y0, z0)):
            rx, ry = f(x), f(y)
            if rx != ry:
                p[rx] = ry
    return np.array([f(i) for i in range(n)])


def truck_angle(o):
    me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    lab = islands(tris(o), len(V)); cs = []
    for k in np.unique(lab):
        P = V[lab == k]
        if np.ptp(P[:, 0]) > 7.0:
            cs.append((P.min(0) + P.max(0)) / 2)
    cs = np.array(cs); xm = np.median(cs[:, 0]); f_, r_ = cs[cs[:, 0] < xm].mean(0), cs[cs[:, 0] >= xm].mean(0)
    A = np.array(o.matrix_world); f_, r_ = A[:3, :3] @ f_ + A[:3, 3], A[:3, :3] @ r_ + A[:3, 3]
    return math.degrees(math.atan2(f_[2] - r_[2], r_[0] - f_[0])), len(cs)


DG = {}


def evaluate(sc):
    """D-C31b-B5S: matrix_world is runtime-only (not saved); after load only the active scene is evaluated, and in -b mode
    sc.view_layers[0].depsgraph is None, so evaluate each scene explicitly (this also syncs the original objects' matrix_world)."""
    if sc.name not in DG:
        with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
            DG[sc.name] = bpy.context.evaluated_depsgraph_get()
    return DG[sc.name]


def frames(sc, objs, depth=False):
    cam = sc.camera
    if cam is None:
        return False, None
    ce = cam.evaluated_get(evaluate(sc))
    P = np.vstack([wverts(o)[::40] for o in objs])
    q = np.array([world_to_camera_view(sc, ce, Vector(p.tolist())) for p in P])
    ok = bool((q[:, :2] >= 0).all() and (q[:, :2] <= 1).all())
    if depth:                          # B5s: in front of the camera and inside its clip range (a camera facing away fails)
        ok = ok and bool((q[:, 2] > cam.data.clip_start).all() and (q[:, 2] < cam.data.clip_end).all())
    return ok, [round(float(v), 3) for v in (q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max())] + \
        ([round(float(q[:, 2].min()), 3), round(float(q[:, 2].max()), 3)] if depth else [])


fails, info = [], {}
names = [s.name for s in bpy.data.scenes]
if TCAM:                                # control only (D-C31b-B5S): a wrong saved basis of the Table camera, set in memory
    assert CTL, "--ctl-table-cam is a control mutation: use it with --ctl"
    _tc = bpy.data.scenes["Table"].camera
    if TCAM == "zero":
        _tc.location = (0.0, 0.0, 0.0)
    elif TCAM == "yaw180":
        _tc.rotation_euler = (Matrix.Rotation(math.pi, 3, "Z") @ _tc.rotation_euler.to_matrix()).to_euler()
    elif TCAM.startswith("shift="):
        _tc.location = _tc.location + _tc.rotation_euler.to_matrix() @ Vector((float(TCAM[6:]), 0.0, 0.0))
    else:
        raise SystemExit(f"unknown --ctl-table-cam {TCAM}")
    info["ctl_table_cam"] = TCAM
for sc0 in bpy.data.scenes:            # D-C31b-B5S: every scene evaluated before any camera or object pose is read
    evaluate(sc0)
info["scenes"], info["active"] = names, bpy.context.scene.name
if not ("Stand" in names and "Table" in names and bpy.context.scene.name == "Stand"):
    fails.append(f"B1 scenes {names}, active {bpy.context.scene.name}")
dg, nm = digest(bpy.data.meshes)
info["digest"], info["n_meshes"] = dg, nm
# the sealed z9 blend's digest (its meshes only; it is opened as a library-free data read)
if SEALED.resolve() == Path(bpy.data.filepath).resolve():
    # the control "table-frame z9 blend judged as shipped": Blender cannot library-load the open file; its digest is its own
    sealed_meshes, sd, sn = [], dg, nm
else:
    with bpy.data.libraries.load(str(SEALED), link=False) as (src, dst):
        dst.meshes = list(src.meshes)
    sealed_meshes = [m for m in dst.meshes if m is not None]
    sd, sn = digest(sealed_meshes)
info["sealed_digest"], info["sealed_n"] = sd, sn
# the loaded copies get ".001" names; digest by the original names
h = hashlib.sha256()
for me in sorted(sealed_meshes, key=lambda m: m.name.rsplit(".", 1)[0] if m.name[-4:-3] == "." and m.name[-3:].isdigit() else m.name):
    base = me.name.rsplit(".", 1)[0] if me.name[-4:-3] == "." and me.name[-3:].isdigit() else me.name
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
    h.update(base.encode()); h.update(co.tobytes()); h.update(lv.tobytes())
    h.update(",".join((m.name.rsplit(".", 1)[0] if m.name[-4:-3] == "." and m.name[-3:].isdigit() else m.name) for m in me.materials if m).encode())
info["sealed_digest"] = sd = h.hexdigest() if sealed_meshes else sd
for m in sealed_meshes:
    bpy.data.meshes.remove(m)
if dg != sd or nm != sn:
    fails.append(f"B2 mesh digest {dg[:12]} ({nm}) != sealed {sd[:12]} ({sn})")
S = bpy.data.scenes.get("Stand"); T = bpy.data.scenes.get("Table")
if S is not None:
    so = {o.name: o for o in S.objects if o.type == "MESH"}
    _fz = [so[n] for n in sorted(so) if n.startswith("Fuselage_Fore_")]
    _A = np.array(_fz[0].matrix_world) if _fz else np.eye(4)
    _nv = _A[:3, :3] @ np.array([-1.0, 0.0, 0.0])               # the nose direction (aircraft -x) in the world
    PITCH = math.degrees(math.atan2(_nv[2], -_nv[0]))
    info["airframe_pitch"] = round(PITCH, 4)
    print(f"BLEND Stand airframe pitch (Fuselage_Fore evaluated) {PITCH:.4f} deg")
    for u in ("Gear_L_Wing", "Gear_R_Wing", "Gear_L_Body", "Gear_R_Body"):
        mem = [n for n in so if n.startswith(u + "_")]; leg = u + "_1_Porcelain"; trk = [n for n in mem if n != leg]
        ang, nt = truck_angle(so[u + "_3_Blue black"])
        tgt = WING if "Wing" in u else BODY
        oth = [n for n in so if n not in mem]
        hl = any(tree(so[t]).overlap(tree(so[leg])) for t in trk)
        ho = [n for n in oth if any(tree(so[t]).overlap(tree(so[n])) for t in trk)]
        info[u] = dict(angle_ground=round(ang, 3), angle_airframe=round(ang - PITCH, 3), tyres=nt, target=tgt, overlap_leg=hl, overlap_other=ho)
        print(f"BLEND Stand {u}: tyre-line angle to the ground {ang:.3f} deg ({nt} tyres; target {tgt:.2f} +- {TOL}); "
              f"overlap with its leg {hl}; with other parts {ho or 'none'}")
        if abs(ang - tgt) > TOL or nt != 4:
            fails.append(f"B3 {u} {ang:.3f} vs {tgt:.2f} ({nt} tyres)")
        if hl or ho:
            fails.append(f"B4 {u} overlap leg {hl} other {ho}")
    ok, fr = frames(S, so.values())
    info["stand_cam"] = fr
    print(f"BLEND Stand camera frames every sampled vertex: {ok} {fr}")
    if not ok:
        fails.append(f"B5 Stand camera {fr}")
else:
    fails.append("B3/B4/B5 no Stand scene")
if T is not None and S is not None:
    to = {o.name: o for o in T.objects if o.type == "MESH"}
    ident = all(o.matrix_world == Matrix.Identity(4) for o in to.values())
    nost = not any("Stand" in n for n in to)
    shared = all(("Table " + n) in to and to["Table " + n].data is so[n].data for n in so if not n.startswith("Stand"))
    ok, fr = frames(T, to.values())
    info["table"] = dict(identity=ident, no_stand=nost, shared=shared, cam=fr)
    # B5s (D-C31b-B5S): the Table camera's evaluated pose equals its saved transform, and it frames the Table model in front of
    # the camera inside its clip range - the view the owner gets on switching to the Table scene
    tc = T.camera
    if tc is None:
        fails.append("B5s Table has no camera")
    else:
        tce = tc.evaluated_get(evaluate(T))
        dpose = max(abs(x - y) for rx, ry in zip(tce.matrix_world, tc.matrix_basis) for x, y in zip(rx, ry))
        okf, frs = frames(T, to.values(), depth=True)
        info["table_cam_B5s"] = dict(evaluated_loc=[round(v, 3) for v in tce.matrix_world.translation],
                                     saved_loc=[round(v, 3) for v in tc.matrix_basis.translation], max_pose_diff=round(dpose, 6),
                                     frames=okf, frame=frs)
        print(f"BLEND Table camera {tc.name}: evaluated pose vs saved transform max |d| {dpose:.6f}; evaluated location "
              f"{info['table_cam_B5s']['evaluated_loc']}; frames the Table model in front within clip {okf} {frs}")
        if dpose > 1e-4 or not okf:
            fails.append(f"B5s Table camera pose |d| {dpose:.4f} frames {okf} {frs}")
    print(f"BLEND Table: {len(to)} meshes; identity {ident}; no stand {nost}; shares mesh data {shared}; camera frames {ok} {fr}")
    if not (ident and nost and shared):
        fails.append(f"B6 Table identity {ident} no-stand {nost} shared {shared}")
    if not ok:
        fails.append(f"B5 Table camera {fr}")
    for u in ("Gear_L_Wing", "Gear_L_Body"):
        ang = truck_angle(to["Table " + u + "_3_Blue black"])[0]
        info["table_" + u] = round(ang, 3)
        print(f"BLEND Table {u}: tyre-line angle to the ground {ang:.3f} deg")
        if abs(ang) > 0.01:
            fails.append(f"B6 Table {u} {ang:.3f}")
else:
    fails.append("B6 no Table scene")
# B8 (D-C31b-KEY1W C05): the exported installed stop == the evaluated blend; the build-pose tilt labelled legacy
UNITS = ("Gear_L_Wing", "Gear_R_Wing", "Gear_L_Body", "Gear_R_Body")
if EXPG:
    g_ = json.loads(EXPG[0].read_text())
    for u in UNITS:
        g_["gear"][u]["tilt_role"] = TILT_ROLE
        g_["gear"][u]["installed_stop"] = dict(to_airframe_deg=info[u]["angle_airframe"], to_ground_deg_on_stand=info[u]["angle_ground"],
                                               stand_pitch_deg=info["airframe_pitch"],
                                               source="evaluated Boeing747.blend Stand scene, tyre-line angle (c31blendcheck B3/B8)")
    EXPG[1].write_text(json.dumps(g_, indent=1))
    print(f"BLEND exported installed_stop -> {EXPG[1]}: " + "; ".join(f"{u} {info[u]['angle_airframe']:.2f}/{info[u]['angle_ground']:.2f}" for u in UNITS))
if GEO is not None:
    g_ = json.loads(GEO.read_text())
    rows = []
    for u in UNITS:
        gu = g_.get("gear", {}).get(u, {}); ins = gu.get("installed_stop") or {}
        ta, tg = ins.get("to_airframe_deg"), ins.get("to_ground_deg_on_stand")
        ok8 = (ta is not None and tg is not None and u in info and abs(ta - info[u]["angle_airframe"]) <= INST_TOL
               and abs(tg - info[u]["angle_ground"]) <= INST_TOL and "legacy" in str(gu.get("tilt_role", "")))
        rows.append(f"{u} geometry {ta}/{tg} blend {info.get(u, {}).get('angle_airframe')}/{info.get(u, {}).get('angle_ground')} "
                    f"tilt {gu.get('tilt')} role {'legacy' if 'legacy' in str(gu.get('tilt_role', '')) else 'UNLABELLED'} {'ok' if ok8 else 'BAD'}")
        if not ok8:
            fails.append(f"B8 {rows[-1]}")
    info["B8"] = rows
    print(f"BLEND B8 installed_stop ({GEO.name}) vs evaluated Stand (to airframe / to ground, +- {INST_TOL}): " + "; ".join(rows))
elif not CTL:
    fails.append("B8 --geometry not given (the shipped gate needs it)")
vp = sorted({sp.region_3d.view_perspective for sc in bpy.data.screens for ar in sc.areas for sp in ar.spaces if sp.type == "VIEW_3D"})
info["viewports"] = vp
if vp != ["CAMERA"]:
    fails.append(f"B7 viewports {vp}")
res = dict(file=bpy.data.filepath, sealed=str(SEALED), wing=WING, body=BODY, tol=TOL, info=info, fails=fails, ok=not fails)
OUTJ.parent.mkdir(parents=True, exist_ok=True)
OUTJ.write_text(json.dumps(res, indent=1, default=str))
if CTL:
    hit = [f for f in fails if f.startswith(CTL_EXPECT)] if CTL_EXPECT else fails
    print(f"CONTROL BLEND-SAVED {Path(bpy.data.filepath).name}{' expect ' + CTL_EXPECT if CTL_EXPECT else ''} "
          f"({'; '.join(hit or fails)[:240] or 'no failure'}): "
          f"{'NEGATIVE CONTROL OK (gate FAILS)' if hit else 'NEGATIVE CONTROL BAD (DID NOT FAIL)'}")
    sys.exit(0 if hit else 1)
print(f"GATE BLEND-SAVED (digest {dg[:12]} = sealed z9 {sd[:12]}, {nm} meshes; wing {WING:.2f} / body {BODY:.2f} to the ground +- {TOL}; "
      f"no overlap; cameras frame; Table level; viewport camera; B8 installed_stop = blend +- {INST_TOL}): {'PASS' if not fails else 'FAIL ' + '; '.join(fails)}")
sys.exit(0 if not fails else 1)
