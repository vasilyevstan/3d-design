"""Render the saved Blender model without modifying the saved scene or exported STLs."""
from pathlib import Path

import bpy
from mathutils import Vector


def render(scene, root):
    out = Path(root) / "views"
    out.mkdir(exist_ok=True)
    target = (0, 0, 19)
    for name, pos, aim, frame, scale in [
        ("Rear-three-quarter", (129, -177, 89), target, 1, 180),
        ("Front-three-quarter", (-138, -190, 79), target, 1, 178),
        ("Profile", (0, -220, 19), target, 1, 171),
        ("Front", (-230, 0, 19), target, 1, 103),
        ("Rear", (230, 0, 19), target, 1, 103),
        ("Plan", (0, -.01, 230), target, 1, 169),
        ("Open", (-118, -180, 116), target, 65, 198),
        ("Engine", (-53, -101, 90), (-47, 0, 15), 65, 75),
        ("Cabin", (-33, -107, 62), (-6, -2, 20), 65, 82),
    ]:
        scene.frame_set(frame)
        cam = scene.camera
        cam.location = pos
        cam.rotation_euler = (Vector(aim) - cam.location).to_track_quat("-Z", "Y").to_euler()
        # Three-quarter and open views use a ~47 mm-equivalent perspective lens at photo-like distance (about 1.5x
        # the car's length), so they compare directly with photographs; the elevations stay orthographic.
        persp = name in ("Rear-three-quarter", "Front-three-quarter", "Open")
        cam.data.type = "PERSP" if persp else "ORTHO"
        cam.data.sensor_width = 36
        cam.data.lens = 36 * (Vector(aim) - cam.location).length / scale
        cam.data.ortho_scale = scale
        scene.render.filepath = str(out / (name + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render(bpy.context.scene, Path(bpy.data.filepath).parent)
