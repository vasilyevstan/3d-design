"""Render the saved Blender model without modifying the saved scene or exported STLs."""
from pathlib import Path
from math import cos, radians, sin

import bpy
from mathutils import Vector


def design_to_world(scene):
    # The cameras below are registered to the photographs in design units; build.py's bake_scale scaled and shifted the model.
    s,x0=scene.get("antares_scale",1.0),scene.get("antares_shift_x",0.0)
    return s,(lambda p: Vector((s*p[0]+x0,s*p[1],s*p[2])))


def side_references(scene, out):
    cam=scene.camera
    _,world=design_to_world(scene)
    for name,w,h,pos,az,el,f in (
        ("Side-right",755,434,(75.4046,494.7829,16.1742),81.6285,-1,2414.4937),
        ("Side-front-left",746,382,(-169.0731,-122.6005,47.9208),-141.529,9.0075,1132.3477),
    ):
        az,el=radians(az),radians(el)
        cam.location=world(pos)
        cam.rotation_euler=Vector((-cos(el)*cos(az),-cos(el)*sin(az),-sin(el))).to_track_quat("-Z","Y").to_euler()
        # Leave room beyond the photographed end planes without changing pixel scale at the hubs.
        cam.data.type="PERSP"; cam.data.lens=36*f/(w+48)
        scene.render.resolution_x,scene.render.resolution_y=2*(w+48),2*(h+28)
        scene.render.filepath=str(out/(name+".png"))
        bpy.ops.render.render(write_still=True)


def render(scene, root):
    out = Path(root) / "views"
    out.mkdir(exist_ok=True)
    # build.py saves the owner's front-right camera; keep each photo's aspect ratio.
    scene.frame_set(1)
    scene.render.filepath=str(out/"Selected-front.png")
    bpy.ops.render.render(write_still=True)
    cam=scene.camera
    s,world=design_to_world(scene)
    cam.location=world((177.212,85.124,27.52))
    cam.rotation_euler=Vector((-.863,-.505,-.000347)).to_track_quat("-Z","Y").to_euler()
    cam.data.lens=52.93
    scene.render.resolution_x,scene.render.resolution_y=900,570
    scene.render.filepath=str(out/"Photo-angle.png")
    bpy.ops.render.render(write_still=True)
    side_references(scene,out)
    scene.render.resolution_x,scene.render.resolution_y=1200,780
    target = (0, 0, 19)
    for name, pos, aim, frame, scale in [
        ("Owner-angle", (160,82,31), (25,-3,20), 1, None),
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
        cam.location = world(pos)
        look = world(aim)
        cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
        # Three-quarter and open views use a ~47 mm-equivalent perspective lens at photo-like distance (about 1.5x
        # the car's length), so they compare directly with photographs; the elevations stay orthographic.
        persp = name in ("Owner-angle", "Rear-three-quarter", "Front-three-quarter", "Open")
        cam.data.type = "PERSP" if persp else "ORTHO"
        cam.data.sensor_width = 36
        cam.data.lens = 42 if scale is None else 36 * (look - cam.location).length / (scale * s)
        if scale is not None:
            cam.data.ortho_scale = scale * s
        scene.render.filepath = str(out / (name + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render(bpy.context.scene, Path(bpy.data.filepath).parent)
