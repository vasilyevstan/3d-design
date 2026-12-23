"""probe published blend: Blender -b BLEND -P n7_views_probe.py"""
import bpy, json
for sc in bpy.data.scenes:
    print("SCENE", repr(sc.name), "cam", sc.camera.name if sc.camera else None, "engine", sc.render.engine,
          "res", sc.render.resolution_x, sc.render.resolution_y, "light", sc.display.shading.light,
          "ctype", sc.display.shading.color_type, "shadows", sc.display.shading.show_shadows)
    def walk(col, depth=0):
        print("  " * depth + "COL", col.name, "hide_render", getattr(col, "hide_render", None))
        for ob in col.objects:
            mats = [m.name for m in getattr(ob.data, "materials", [])] if ob.data is not None and hasattr(ob.data, "materials") else []
            print("  " * depth + "   OB %-28s %-7s parent=%s hide_r=%s hide_v=%s loc=%s rot=%s scl=%s mats=%s" % (
                ob.name, ob.type, ob.parent.name if ob.parent else None, ob.hide_render, ob.hide_viewport,
                tuple(round(x, 3) for x in ob.location), tuple(round(x, 4) for x in ob.rotation_euler),
                tuple(round(x, 4) for x in ob.scale), mats))
        for c in col.children:
            walk(c, depth + 1)
    walk(sc.collection)
for cam in [o for o in bpy.data.objects if o.type == "CAMERA"]:
    d = cam.data
    print("CAM %-22s type=%s ortho=%.3f lens=%.2f loc=%s rot=%s users_scene=%s" % (cam.name, d.type, d.ortho_scale, d.lens,
          tuple(round(x, 3) for x in cam.location), tuple(round(x, 4) for x in cam.rotation_euler), [s.name for s in cam.users_scene]))
for m in bpy.data.materials:
    print("MAT %-24s diffuse=%s" % (m.name, tuple(round(x, 3) for x in m.diffuse_color)))
