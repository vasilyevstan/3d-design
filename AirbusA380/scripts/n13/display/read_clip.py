import bpy
for s in bpy.data.screens:
    for a in s.areas:
        if a.type == "VIEW_3D":
            for sp in a.spaces:
                if sp.type == "VIEW_3D":
                    print("CLIP screen %-14s clip_start %g clip_end %g persp %s" % (s.name, sp.clip_start, sp.clip_end, sp.region_3d.view_perspective))
