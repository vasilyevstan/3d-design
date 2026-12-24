import bpy, sys
o = bpy.data.objects["stand"]; o.data.materials.clear(); o.data.materials.append(bpy.data.materials["AMS2-charcoal"])
bpy.data.objects["WR-leg-upper-white"].hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--")+1])
