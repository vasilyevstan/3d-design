"""N15 display blend (conductor publish request after the A19 validation: the owner must see the N15 gear).
Headless:  Blender -b --factory-startup --python-exit-code 1 <repo AirbusA380.blend> -P build_n15_blend.py -- OUT.blend REPORT.json
Starts from the repo blend (N12 gear, N13 clip 1/2000, Stand + Table scenes) and, in both scenes:
  - gear: the 30 N12 gear objects (collection '<Scene> gear N12 ...') -> the 19 A19 body STLs of gear/run7/run_v01/stl/body
    (the build G1 = lay_v01 was sliced from): per main unit <H>-leg-white, <H>-leg-alloy, <H>-truck-alloy, <H>-truck-charcoal,
    and N-white, N-alloy, N-charcoal. Legs and nose unit at the airframe matrix M (fore-white). Trucks:
      Stand: M @ H_h, H_h = T(pin) R_y(-hang) T(-pin) T(sh): the mk_gear15 CAD hang (truck shifted by d_hang_cad - d_table_cad,
             rotated front-low about the shifted pin by the solved hang_cad stop of gear/run7/run_v01/gates_cad.json);
      Table: M (the STL table pose, all 22 tyres on body Z -drop).
  - P1F: fore-white / fore-charcoal / fore-alloy data -> the 1Rb P1F parts (blend/p1f-1Rb, from p1f/a17-src/fore.3mf fe9ed089,
    the project of kit plate P1F b186e416); the two F8 spar-mouth pads are added (white). The belly cradle is not shown
    (removable support, taken off after printing).
  - Table scene only: every aircraft object and the table camera rise +drop (1.80) along world Z so the 22 tyres stand on the
    world plane Z 0 (the camera stays locked to the airframe); a display-only table plate (not printed) is added at Z 0.
  - Stand scene: airframe, stand s4a (kit-n12 bytes) and cameras unchanged (the published seat pose, pitch 9.859); an A6 owner
    camera (n14/critic/owner_n14_cam.json) is added.
  - Look (both scenes): Workbench, aa 16, world .93, STUDIO paint.sl, MATERIAL, cavity BOTH, shadows OFF, AgX. Clip 1 / 2000.
  - Saved with every window on scene Stand, zstd-compressed like the repo file (GitHub 100 MB per-file limit).
Meshes are built from the STL bytes with numpy (blendlib.read_stl), not the STL importer, so each mesh holds exactly the file's
non-degenerate facets. The gates run on the reopened file (gate_n15_blend.py)."""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blendlib as BL  # noqa: E402

A = sys.argv[sys.argv.index("--") + 1:]
OUT, REP = A[0], A[1]
R = {"lines": [], "inputs": {}, "scenes": {}, "hang": {}}
def emit(s): print(s, flush=True); R["lines"].append(s)

KITTAG = "kit-n15 %s %s (G1 = %s from %s; P1F = 1Rb)" % (os.path.basename(BL.KIT), BL.KIT_SHA[:8], BL.G1TAG, BL.RUNTAG)
P1FJ = json.load(open(BL.P1F + "/p1f-1Rb.json"))
MAT = {c: bpy.data.materials[n] for c, n in BL.MATN.items()}
# ---------------------------------------------------------------- meshes, built once and shared by both scenes
ME = {}
def mesh_from_stl(path, name, colour):
    T, nd = BL.nondegenerate(BL.read_stl(path)); V, F = BL.mesh_arrays(T)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", (np.arange(len(F)) * 3).astype(np.int32))
    me.update(calc_edges=True)
    me.materials.append(MAT[colour])
    R["inputs"][path] = dict(sha256=BL.sha(path), facets=int(len(T)), degenerate_dropped=nd, verts=int(len(V)))
    emit("INFO mesh %-34s <- %s (%d facets, %d degenerate dropped, %d verts)" % (name, os.path.relpath(path, BL.ROOT), len(T), nd, len(V)))
    return me
for h, p, c in BL.GEAR_PARTS:
    ME[BL.gear_name(h, p, c)] = mesh_from_stl(BL.gear_stl(h, p, c), "%s__n15_%s__%s" % ((h + "-" + p) if p else "N", BL.RUNTAG, c), c)
for n, c in BL.P1F_PARTS:
    ME[n] = mesh_from_stl(os.path.join(BL.P1F, n + ".stl"), "%s__n15_p1f_1Rb" % n, c)
    assert R["inputs"][os.path.join(BL.P1F, n + ".stl")]["sha256"] == P1FJ["parts"][n]["sha256"]

H = {}
for h in BL.HANDS:
    hp = BL.hang_params(h); R["hang"][h] = hp
    pin = Vector(hp["pin"])
    H[h] = Matrix.Translation(pin) @ Matrix.Rotation(math.radians(-hp["ang"]), 4, "Y") @ Matrix.Translation(-pin) @ \
        Matrix.Translation((hp["sh"][0], 0.0, hp["sh"][1]))
    emit("INFO %s hang_cad %.8f deg about pin (%.5f, 0, %.5f) after shift (%.5f, %.5f) [%s gates_cad.json / build.json]"
         % (h, hp["ang"], hp["pin"][0], hp["pin"][2], hp["sh"][0], hp["sh"][1], os.path.relpath(BL.RUN, BL.B)))
DROP = R["hang"]["WR"]["drop"]


def props(o, part, group, colour, path, **kw):
    for k in list(o.keys()): del o[k]
    o["part"] = part; o["kit_group"] = group; o["ams_colour"] = colour
    o["stl"] = os.path.relpath(path, BL.ROOT) if path else ""; o["kit"] = KITTAG if path else "display only (not printed)"
    o["source_path"] = path or ""; o["source_sha256"] = BL.sha(path) if path else ""
    for k, v in kw.items(): o[k] = v


def get(sc, name):
    r = [o for o in sc.objects if o.name == "%s [%s]" % (name, sc.name)]
    assert len(r) == 1, (name, sc.name, len(r)); return r[0]


world = bpy.data.worlds.new("N15 display world"); world.color = (.93, .93, .93)
# run2: evaluate every scene first. The repo Table scene is never the window scene, so its stored matrix_world can be stale
# (the repo table camera stores identity while its location is (181.76, -1000, 60.43)); run1 raised that stale identity.
for _s in bpy.data.scenes:
    for _vl in _s.view_layers: _vl.update()
for scn in ("Stand", "Table"):
    sc = bpy.data.scenes[scn]; rep = R["scenes"][scn] = {"removed": [], "added": [], "data_swapped": [], "raised": []}
    fw = get(sc, "fore-white"); M = fw.matrix_world.copy()
    gcol = [c for c in sc.collection.children_recursive if c.name.startswith(scn + " gear N12")]
    acol = [c for c in sc.collection.children_recursive if c.name.startswith(scn + " airframe N12")]
    assert len(gcol) == 1 and len(acol) == 1, (scn, [c.name for c in sc.collection.children_recursive])
    gcol, acol = gcol[0], acol[0]
    old = list(gcol.objects); assert len(old) == 30, len(old)
    for o in old:
        rep["removed"].append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    for h, p, c in BL.GEAR_PARTS:
        nm = BL.gear_name(h, p, c)
        o = bpy.data.objects.new("%s [%s]" % (nm, scn), ME[nm]); gcol.objects.link(o)
        if p == "truck" and scn == "Stand":
            o.matrix_world = M @ H[h]; hp = R["hang"][h]
            props(o, nm, "gear", c, BL.gear_stl(h, p, c), pose="hang_cad %.8f deg (W/B hang stop, CAD)" % hp["ang"], hang_deg=hp["ang"],
                  pin_body=list(hp["pin"]), shift_body=list(hp["sh"]))
        else:
            o.matrix_world = M
            props(o, nm, "gear", c, BL.gear_stl(h, p, c), pose="table (STL pose)" if p == "truck" else "fixed (airframe)")
        rep["added"].append(o.name)
    for n, c in BL.P1F_PARTS:
        src = os.path.join(BL.P1F, n + ".stl")
        kw = dict(p1f_project=P1FJ["src"], p1f_project_sha256=P1FJ["src_sha256"], p1f_plate_gcode_sha256=P1FJ["slice_plate_gcode_sha256"])
        if n.startswith("fore-"):
            o = get(sc, n); rep["data_swapped"].append("%s: %s -> %s" % (o.name, o.data.name, ME[n].name)); o.data = ME[n]
        else:
            o = bpy.data.objects.new("%s [%s]" % (n, scn), ME[n]); acol.objects.link(o); o.matrix_world = M; rep["added"].append(o.name)
        props(o, n, "airframe", c, src, **kw)
    gcol.name = scn + " gear N15 %s %s (G1 %s; trucks %s)" % (BL.AMD, BL.RUNTAG, BL.G1TAG, "on the CAD hang stops" if scn == "Stand" else "table pose")
    acol.name = scn + " airframe N15 (kit-n12 airframe; P1F = 1Rb fore body, fore.3mf fe9ed089; no cradle)"
    if scn == "Stand":
        cd = bpy.data.cameras.new("View 5 A6 owner camera (owner_n14_cam)"); J = json.load(open(BL.CAMJ))
        co = bpy.data.objects.new("View 5 A6 owner camera (owner_n14_cam)", cd)
        [c for c in sc.collection.children_recursive if c.name == "Stand cameras"][0].objects.link(co)
        co.matrix_world = Matrix(J["cam_world_matrix"]); cd.lens = J["lens_mm"]; cd.sensor_width = J["sensor_width"]; cd.sensor_fit = "AUTO"
        cd.shift_x, cd.shift_y = J["shift_x"], J["shift_y"]; cd.clip_start, cd.clip_end = 1.0, 2000.0
        co["view"] = "A6"; co["res"] = [int(J["W"]), int(J["H"])]; co["render_file"] = "A6-stand-n15.png"
        co["source_path"] = BL.CAMJ; co["source_sha256"] = BL.sha(BL.CAMJ); rep["added"].append(co.name)
    else:
        T = Matrix.Translation((0.0, 0.0, DROP))
        for o in sc.objects:
            if o.type in ("MESH", "CAMERA"):
                o.matrix_world = T @ o.matrix_world; rep["raised"].append(o.name)
        emit("INFO Table: %d aircraft objects and the camera raised +%.2f along world Z (22 tyres on Z 0; camera airframe-locked)"
             % (len(rep["raised"]), DROP))
        pm = bpy.data.meshes.new("display table plate"); K = 363.65 / 200.0
        cx, hx, hy = K * 100, K * 160, K * 130
        pm.from_pydata([(cx - hx, -hy, 0), (cx + hx, -hy, 0), (cx + hx, hy, 0), (cx - hx, hy, 0)], [], [(0, 1, 2, 3)])
        pmat = bpy.data.materials.new("display table plate grey"); pmat.diffuse_color = (.62, .62, .6, 1.); pm.materials.append(pmat)
        po = bpy.data.objects.new("display table plate [Table]", pm); sc.collection.objects.link(po)
        props(po, "display table plate", "display", "grey", None); rep["added"].append(po.name)
    # look
    sc.render.engine = "BLENDER_WORKBENCH"; sc.display.render_aa = "16"; sc.world = world
    sh = sc.display.shading; sh.light = "STUDIO"; sh.studio_light = "paint.sl"; sh.color_type = "MATERIAL"
    sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0.0
    sc.render.resolution_percentage = 100; sc.render.film_transparent = False
    for vl in sc.view_layers: vl.update()
    emit("INFO %s: removed %d N12 gear objects, added %d, fore data swapped %d; airframe pitch %.6f deg" %
         (scn, len(rep["removed"]), len(rep["added"]), len(rep["data_swapped"]), BL.pitch_deg(get(sc, "fore-white").matrix_world)))
for c in bpy.data.cameras: c.clip_start, c.clip_end = 1.0, 2000.0
for scr in bpy.data.screens:                      # 3D views: clip 1 / 2000 (N13), re-asserted
    for a in scr.areas:
        for s in a.spaces:
            if s.type == "VIEW_3D": s.clip_start, s.clip_end = 1.0, 2000.0
n0 = len(bpy.data.meshes)
for m in [m for m in bpy.data.meshes if m.users == 0]: bpy.data.meshes.remove(m)
emit("INFO orphan meshes removed: %d; meshes in use %d" % (n0 - len(bpy.data.meshes), len(bpy.data.meshes)))
for wm in bpy.data.window_managers:
    for w in wm.windows: w.scene = bpy.data.scenes["Stand"]
for _s in bpy.data.scenes:                          # store evaluated (current) world matrices in both scenes
    for _vl in _s.view_layers: _vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)   # zstd, as the repo file (GitHub 100 MB file limit)
R["out"] = OUT; R["out_sha256"] = BL.sha(OUT)
json.dump(R, open(REP, "w"), indent=1, default=str)
emit("SAVED %s sha256 %s" % (OUT, R["out_sha256"]))
