"""PUBLISH AirbusA380.blend negative controls (Blender -b AirbusA380.blend -P controls_display.py -- OUTDIR).
Each control reopens the verified blend, plants one defect and saves a scratch copy OUTDIR/<control>.blend (the deliverable is never
saved); verify_display.py must then report a problem (FAIL) for every copy:
  ghost         a helper cube mesh object linked into the Stand scene      -> outside = ['ghost cube']
  orphan        a fake-user mesh with no object                            -> orphans non-empty
  hidden        a kit object (WR hang bogie A charcoal) hidden in render     -> hidden object
  bogie-moved   the WR hang bogie A charcoal moved 0.3 mm down             -> matrix diff vs the pose (and theta_w)
  helper-floor  a 'Display floor' plane (the old render floor) added       -> outside = ['Display floor']
  wrong-scene   the window opens in the Table scene                        -> active scene problem
  sixth-material  an extra 'AMS5 extra' material on the WR hang bogie A charcoal mesh -> material set (N11)
  wrong-sha     WR hang bogie A charcoal source_sha256 = the WL one's sha   -> source sha/path (N11)"""
import bpy, os, sys

A = sys.argv[sys.argv.index("--") + 1:]
OUTD = A[0]
os.makedirs(OUTD, exist_ok=True)
SRC = bpy.data.filepath


def ghost():
    me = bpy.data.meshes.new("ghost cube")
    me.from_pydata([(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0), (0, 0, 10), (10, 0, 10), (10, 10, 10), (0, 10, 10)], [],
                   [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    ob = bpy.data.objects.new("ghost cube", me)
    bpy.data.scenes["Stand"].collection.objects.link(ob)


def orphan():
    me = bpy.data.meshes.new("orphan mesh")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    me.use_fake_user = True


def hidden():
    bpy.data.objects["WR-bogie-A-charcoal [Stand]"].hide_render = True


def bogie_moved():
    bpy.data.objects["WR-bogie-A-charcoal [Stand]"].location.z -= 0.3


def helper_floor():
    me = bpy.data.meshes.new("Display floor")
    me.from_pydata([(-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("Display floor", me)
    bpy.data.scenes["Stand"].collection.objects.link(ob)


def wrong_scene():
    for w in bpy.context.window_manager.windows:
        w.scene = bpy.data.scenes["Table"]


def sixth_material():
    m = bpy.data.materials.new("AMS5 extra #00A651")
    bpy.data.objects["WR-bogie-A-charcoal [Stand]"].data.materials.append(m)


def wrong_sha():
    bpy.data.objects["WR-bogie-A-charcoal [Stand]"]["source_sha256"] = bpy.data.objects["WL-bogie-A-charcoal [Stand]"]["source_sha256"]


for name, fn in (("ghost", ghost), ("orphan", orphan), ("hidden", hidden), ("bogie-moved", bogie_moved), ("helper-floor", helper_floor), ("wrong-scene", wrong_scene),
                 ("sixth-material", sixth_material), ("wrong-sha", wrong_sha)):
    bpy.ops.wm.open_mainfile(filepath=SRC)
    fn()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, name + ".blend"), copy=True, compress=True)
    print("CONTROL saved", name, flush=True)
