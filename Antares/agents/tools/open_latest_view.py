"""Frame the owner-style 3/4 view once the window is up.

Use: Blender <file.blend> --python open_latest_view.py
"""
import bpy
from mathutils import Vector

EYE = Vector((-1.0, -0.85, 0.5)).normalized()


def frame():
    found = False
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                r3d = space.region_3d
                r3d.view_perspective = 'PERSP'
                r3d.view_location = (0.0, 0.0, 19.0)
                r3d.view_distance = 173.271
                r3d.view_rotation = EYE.to_track_quat('Z', 'Y')
                space.shading.type = 'SOLID'
                space.shading.light = 'STUDIO'
                space.shading.color_type = 'MATERIAL'
                found = True
    return None if found else 0.5


bpy.app.timers.register(frame, first_interval=1.0)
