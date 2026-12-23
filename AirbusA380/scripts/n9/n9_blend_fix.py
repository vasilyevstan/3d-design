import bpy
for me in bpy.data.meshes:
    if me.name.startswith("P1 Fuselage-") and "(N6-P1-TF5)" in me.name: me.name = me.name.replace("(N6-P1-TF5)", "(N9-V1b)"); print("renamed", me.name)
bpy.ops.wm.save_mainfile(compress=True); print("SAVED compressed")
