import bpy, sys
OUT = sys.argv[sys.argv.index("--") + 1]
for scr in bpy.data.screens:
    for a in scr.areas:
        for sp in a.spaces:
            if sp.type == "VIEW_3D":
                sp.clip_start = 0.01; print("CONTROL one view left at 0.01:", scr.name)
                bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); raise SystemExit(0)
