"""N9 publish: re-render the N6-published table-scene views (tail, rear, side, plan, q34-low, belly-down) from the blend's
'Table (level set)' scene with the n6_scene16.py camera definitions (K x kit-11 positions) and look. In memory only.
usage: Blender -b --factory-startup BLEND -P n9_views_table.py -- OUT_DIR"""
import sys, bpy
from pathlib import Path
from mathutils import Vector
OUT = Path(sys.argv[sys.argv.index("--")+1]); OUT.mkdir(parents=True, exist_ok=True)
K = 1.45460; k = lambda p: tuple(K*x for x in p)
s = bpy.data.scenes["Table (level set)"]; bpy.context.window_manager.windows[0].scene = s if bpy.context.window_manager.windows else None
def cam(name, loc, tgt, scale=None, lens=85, res=(1600, 1000)):
    c = bpy.data.objects.new("n9-"+name, bpy.data.cameras.new("n9-"+name)); s.collection.objects.link(c)
    c.data.clip_start, c.data.clip_end = .5, 8000; c.location = loc
    c.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if scale: c.data.type, c.data.ortho_scale = "ORTHO", scale*K
    else: c.data.lens = lens
    return c, res
shots = {"side": (cam("side", k((100, -400, 22)), k((100, 0, 22)), 215), "table"),
         "plan": (cam("plan", k((100, 0, 400)), k((100, 0, 17)), 235, res=(1600, 1600)), "table"),
         "rear": (cam("rear", k((600, 0, 24)), k((100, 0, 24)), 232), "table"),
         "belly-down": (cam("belly", k((100, 0, -400)), k((100, 0, 17)), 235, res=(1600, 1600)), "nostand"),
         "q34-low": (cam("q34-low", k((-120, -150, 14)), k((100, 0, 12)), lens=45), "table"),
         "tail": (cam("tail", k((245, -95, 62)), k((185, 0, 40)), lens=60), "table"),
         "front": (cam("front", k((-400, 0, 20)), k((100, 0, 20)), 232), "table"),
         "cockpit": (cam("cockpit", k((-28, -34, 24)), k((14, 0, 19)), lens=85), "table"),
         "engine": (cam("engine", k((-20, -85, 8)), k((72, -42, 11)), lens=48), "table"),
         "wingroot": (cam("wingroot", k((55, -75, 32)), k((92, -14, 14)), lens=60), "table"),
         "wingtip": (cam("wingtip", k((150, -190, 30)), k((120, -88, 22)), lens=60), "table"),
         "wing-le": (cam("wing-le", k((40, -95, 26)), k((110, -60, 20)), lens=50), "table"),
         "wing-te": (cam("wing-te", k((190, -95, 30)), k((115, -55, 20)), lens=50), "table"),
         "cockpit-front": (cam("cockpit-front", k((-300, 0, 18)), k((0, 0, 18)), 36), "table"),
         "cockpit-side": (cam("cockpit-side", k((12, -300, 19)), k((12, 0, 19)), 30), "table")}
only = sys.argv[sys.argv.index("--")+2:] 
s.render.engine = "BLENDER_WORKBENCH"; s.display.render_aa = "16"
w = bpy.data.worlds.new("n9w"); w.color = (.93, .93, .93); s.world = w
sh = s.display.shading; sh.light = "STUDIO"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False
s.view_settings.view_transform = "AgX"; s.render.resolution_percentage = 100
table = [c for c in s.collection.children_recursive if c.name.startswith("Table |")]
for name, ((c, res), state) in shots.items():
    if only and name not in only: continue
    for t in table: t.hide_render = state == "nostand"
    s.camera = c; s.render.resolution_x, s.render.resolution_y = res
    for mode in ("ams", "grey"):
        sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"; sh.single_color = (.5, .5, .5)
        sh.studio_light = "paint.sl" if mode == "ams" else "rim.sl"; s.view_settings.exposure = 0. if mode == "ams" else .65
        s.render.filepath = str(OUT/f"{name}-{mode}.png"); bpy.ops.render.render(write_still=True, scene=s.name); print("RENDER", name, mode, flush=True)
