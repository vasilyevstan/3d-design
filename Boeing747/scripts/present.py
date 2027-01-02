"""Make pictures of the assembled export geometry; exploded poses are not saved."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view


if not bpy.app.background:
    raise RuntimeError("Render the saved aircraft in a separate background Blender.")
out=Path(sys.argv[sys.argv.index("--")+1])
views=out/"views"
views.mkdir(exist_ok=True)
if "--c37" in sys.argv:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from c37views import render
    render(out.resolve())
    raise SystemExit(0)
s=bpy.context.scene
s.render.engine="BLENDER_WORKBENCH"
s.render.image_settings.file_format="PNG"
s.display.shading.light="STUDIO"
s.display.shading.color_type="MATERIAL"
s.display.shading.show_shadows=False
s.display.shading.show_cavity=True
s.display.shading.cavity_type="WORLD"
s.display.shading.cavity_ridge_factor=.7
s.display.shading.cavity_valley_factor=.8
s.display.shading.show_specular_highlight=True
s.display.shading.background_type="WORLD"
s.world.color=(.068,.082,.097)
s.view_settings.view_transform="Standard"
s.render.resolution_percentage=100
def physical_color(m):
    m.use_nodes=True
    shader=m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=m.diffuse_color
    shader.inputs["Roughness"].default_value=.55


for material in bpy.data.materials:
    if material.name in ("Porcelain","Evergreen","Alloy","Blue black"):
        physical_color(material)
# C27 D-3 route 4: the kit ships the all-white published proof plate as its gear plate; render the gear as printed.
_lay=out/"slice"/"layout.json"
# C28: the gear plate (P4) prints black tyres with white hubs; the gear keeps its build materials. --c27-white for C27.
if "--c27-white" in sys.argv and _lay.exists() and not any(k.startswith("Gear_") for k in json.loads(_lay.read_text())):
    _white=bpy.data.materials["Porcelain"]
    for col in s.collection.children:
        if col.name.startswith("Gear_"):
            for o in col.all_objects:
                if o.type=="MESH":
                    o.data.materials.clear()
                    o.data.materials.append(_white)
    print("PRESENT: route 4, gear rendered all white (published proof plate)")
cam=bpy.data.objects.get("Camera - assembled")
if cam is None:
    cam=bpy.data.objects.new("Camera - assembled",bpy.data.cameras.new("Product orthographic"))
    s.collection.objects.link(cam)
for ob in list(s.objects):
    if ob.type=="CAMERA" and ob.name.startswith("Camera - assembled."):
        bpy.data.objects.remove(ob,do_unlink=True)
camera_data=cam.data
s.camera=cam
camera_data.type="ORTHO"
camera_data.clip_end=1600
stand=bpy.data.collections.get("Stand")
geo=json.loads((out/"geometry.json").read_text())
if stand and "--before" not in sys.argv:
    # Render copy only (the STL is untouched): smooth white leg, sharp above 60 deg.
    for ob in stand.objects:
        ob.data.shade_smooth()
        ob.data.set_sharp_from_angle(angle=math.radians(60))
        mod=ob.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
        mod.keep_sharp=True
info=geo.get("stand")
# One parent carries every part between the level reference pose and the
# 15 degree climb on the one-legged stand (base on the ground at z=0).
display=bpy.data.objects.get("Takeoff display") or bpy.data.objects.new("Takeoff display",None)
if display.name not in s.collection.objects:
    s.collection.objects.link(display)
display.matrix_world=Matrix.Identity(4)
for ob in s.objects:
    if ob.type=="MESH" and ob.parent is None:
        ob.parent=display
        ob.matrix_parent_inverse=Matrix.Identity(4)
level=Matrix.Identity(4)
if info:
    pivot=Vector(info["pivot"])
    takeoff=(Matrix.Translation((pivot.x,0,-info["base_bottom_mm"]))@
             Matrix.Rotation(math.radians(info["pitch_deg"]),4,"Y")@Matrix.Translation(-pivot))
else:
    takeoff=level


def pose(m):
    display.matrix_world=m
    bpy.context.view_layer.update()


def bounds(cols=None):
    pts=[ob.matrix_world@Vector(c) for col in s.collection.children if not col.hide_render and
         (cols is None or col in cols) for ob in col.objects for c in ob.bound_box]
    lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
    hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
    return (lo+hi)/2,hi-lo


def fit_clip(c):
    # FINAL-K K7 / B12 D44: per-camera near = max(0.1, d_min - 5), far = d_max + 5 from the view-space bounds of the rendered
    # geometry (bounding-box corners of every render-visible mesh), so no intended object is clipped.
    bpy.context.view_layer.update()
    Mi=c.matrix_world.inverted()
    ds=[-(Mi@(ob.matrix_world@Vector(v))).z for ob in bpy.context.scene.objects
        if ob.type=="MESH" and not ob.hide_render and ob.visible_get() for v in ob.bound_box]
    c.data.clip_start=max(.1,min(ds)-5)
    c.data.clip_end=max(ds)+5


def shot(name,target,eye,width,aspect=(1200,820),up=None,lens=None):
    # lens: perspective camera at distance `width` (mm lens), else orthographic.
    s.render.resolution_x,s.render.resolution_y=aspect
    camera_data.type="PERSP" if lens else "ORTHO"
    if lens:
        camera_data.lens=lens
    cam.location=Vector(target)+Vector(eye).normalized()*(width if lens else 470)
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    if up is not None:
        cam.rotation_euler.rotate_axis("Z",math.radians(up))
    camera_data.ortho_scale=width
    s.render.filepath=str(views/(name+".png"))
    fit_clip(cam)
    bpy.ops.render.render(write_still=True)


pose(takeoff)
centre,size=bounds()
# c20 vs c21 comparison: one camera for both builds (c20 rendered with --before
# from its own saved blend, after this run has written the cameras). The owner
# pair is perspective (90 mm lens at 55 mm; context 50 mm lens).
# C27 D-4.5(4): C21 (default) vs C27 matched cameras: side, plan, tail cone, gear (level, no stand).
compare={"side":[False,(100,0,27),(0,-1,0),214,(1350,505),None],
         "gear-side":[False,(92,0,5.5),(0,-1,0),26,(1200,700),None]}
# C28: C27 vs C28 at the owner's angle (on the 15 deg stand, gear visible: front-left, slightly below), the 3/4 underside on
# the stand, and the mandatory front gear close-up (level, from ahead and a little below). Posed targets are world points.
_tk=lambda v:list(takeoff@Vector(v))
compare.update({"owner":[True,_tk((92,0,8)),(-.62,-1.0,-.30),165,(1400,900),50],
                "underside":[True,_tk((95,0,8)),(-.55,-.80,-.95),190,(1400,900),50],
                "front-gear":[False,(60,0,4.0),(-1,0,-.10),120,(1400,620),50],
                "nose-gear":[False,(22.0,0,4.0),(-.80,-.45,-.25),26,(1000,900),50]})
if "--before" in sys.argv:
    compare=json.loads((out/"before-after.json").read_text())
(out/"before-after.json").write_text(json.dumps(compare))
for name,(posed,t,e,w,a,lens) in compare.items():
    pose(takeoff if posed else level)
    if stand:
        stand.hide_render=not posed
    shot(("before-" if "--before" in sys.argv else "after-")+name,t,e,w,a,lens=lens)
if stand:
    stand.hide_render=False
if "--before" in sys.argv:
    sys.exit(0)
pose(takeoff)
hero=(centre,(-1.28,-1.7,.5),max(size.x,size.z*1.45)*1.12)
shot("assembled",*hero)
s.render.filepath="//views/assembled.png"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.region_3d.view_distance=hero[2]*1.15
            space.region_3d.view_location=centre
            space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
            space.shading.color_type="MATERIAL"
            space.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Boeing747.blend"))
pose(level)
if stand:
    stand.hide_render=True
shot("profile",(100,0,27),(0,-1,0),214,(1350,505))
shot("plan",(100,0,12),(0,0,1),214,(1200,1020))
shot("front",(80,0,25),(-1,0,0),183,(1300,520))
# Nose plan x 0-35 with the ACAP half-breadth points (drawn by figures.py).
shot("nose-plan",(17.5,0,20),(0,0,1),40,(1200,820))
pts=[[x,sg*b,*[round(v,4) for v in world_to_camera_view(s,cam,Vector((x,sg*b,30)))[:2]]]
     for x,b in geo.get("acap_half_breadth",[]) for sg in (-1,1)]
(out/"nose-plan-points.json").write_text(json.dumps(pts))
# Underside: engraved gear doors and the canoe tabs.
shot("belly-doors",(100,0,5),(0,0,-1),214,(1300,1100))
if "--draft" not in sys.argv:
    shot("flight-deck",(23,0,19),(-.78,-1.2,.43),65)
    shot("flight-deck-starboard",(28,0,24),(-.65,1,.2),45)
    shot("powerplants",(92,-43,12),(-1.0,-.8,-.25),79)
    shot("running-gear",(86.85,-2,7),(-.44,-.8,-.39),73)
    # Gear mechanism close-ups (figures.py joins the panels): the starboard
    # body and wing legs from inboard (solid torque-link web, knee pin boss),
    # then the nose leg from front-below (steering collar and lugs).
    hidden=[col for col in s.collection.children if col.name.startswith("Gear_L_")]
    for col in hidden:
        col.hide_render=True
    shot("gear-mechanism-body",(99.85,4.9,4.3),(.25,-.95,.05),10,(700,820))
    shot("gear-mechanism-wing",(91.15,15.1,4.6),(-.15,-.97,-.05),11,(700,820))
    for col in hidden:
        col.hide_render=False
    shot("gear-mechanism-nose",(21.9,0,5.2),(-.85,0,-.53),8,(820,820))
    # Tail cone: APU exhaust bore and the converging band ends (level, no stand).
    shot("tail-side",(188,0,19),(0,-1,0),32)
    shot("tail-rear34",(188,0,19),(1,-.8,.25),32)
    shot("tail-rear",(194,0,21.9),(1,0,0),16,(820,820))
    shot("tail-below34",(188,0,18),(.6,-.6,-.55),32)
    if stand:
        stand.hide_render=False
        pose(takeoff)
        # Head-on and the two S9 occlusion cameras (camera = -ray direction).
        c,z=bounds()
        for name,eye in (("stand-front-head",(-1,0,0)),("stand-front-port",(-1,-.25,-.18)),
                         ("stand-front-stbd",(-1,.25,-.18))):
            shot(name,c,eye,max(z.y,z.z)*1.1,(1300,900))
        shot("stand-side",c,(0,-1,0),max(z.x,z.z)*1.05,(1400,900))
        # The aircraft lifted 10 mm up the peg axis, showing the key and socket.
        lift=Vector((-math.sin(math.radians(info["pitch_deg"])),0,math.cos(math.radians(info["pitch_deg"]))))*10
        for col in s.collection.children:
            if col!=stand:
                for obj in col.objects:
                    obj.location+=lift
        shot("stand-peg",takeoff@(Vector(info["pivot"])+lift/2),(-.5,-1.2,-.1),30,(960,820))
        for col in s.collection.children:
            if col!=stand:
                for obj in col.objects:
                    obj.location-=lift
        shot("takeoff-stand",takeoff@Vector((97.6,0,3)),(-.5,-1.2,-.22),56)
        c,z=bounds()
        shot("takeoff-stand-full",c,(-.5,-1.2,-.22),222)
        for col in s.collection.children:
            col.hide_render=(col!=stand)
        c,z=bounds([stand])
        shot("stand",c,(-.75,-1.4,.55),max(z.x,z.z)*1.25)
        for col in s.collection.children:
            col.hide_render=False
    # Photographic studio: used for the cover and close-ups, never saved in the kit.
    pose(takeoff)
    bpy.ops.mesh.primitive_plane_add(size=20000,location=(98,0,-.04))
    floor=bpy.context.object
    floor.data.materials.append(bpy.data.materials.new("Photographic ground"))
    floor.data.materials[0].diffuse_color=(.10,.13,.16,1)
    physical_color(floor.data.materials[0])
    lights=[]
    for location,power,size in (((-75,-130,300),730000,175),((140,180,260),900000,145),
                                ((-120,40,140),240000,110),((60,-60,-90),160000,160)):
        lamp=bpy.data.lights.new("Softbox","AREA")
        lamp.energy=power*.62
        lamp.shape="DISK"
        lamp.size=size
        ob=bpy.data.objects.new("Softbox",lamp)
        s.collection.objects.link(ob)
        ob.location=location
        ob.rotation_euler=(Vector((91,0,70))-ob.location).to_track_quat("-Z","Y").to_euler()
        lights.append(ob)
    photo_cam=bpy.data.objects.new("Camera - photo",bpy.data.cameras.new("Photo lens"))
    s.collection.objects.link(photo_cam)
    photo_cam.data.lens=85
    photo_cam.data.clip_start=1
    photo_cam.data.clip_end=5000
    for m in bpy.data.materials:
        if m.name=="Alloy":
            m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.55
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=.38
        elif m.name in ("Porcelain","Evergreen","Blue black"):
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=.42
    s.render.engine="CYCLES"
    s.cycles.samples=48
    s.cycles.use_denoising=True
    s.world.color=(.32,.32,.32)
    s.view_settings.view_transform="AgX"

    def photo(name,target,eye,width,aspect=(1400,900),lens=85,ground=True):
        # Perspective lens, aircraft-frame target carried into the takeoff pose.
        s.camera=photo_cam
        photo_cam.data.lens=lens
        dist=width/2/math.tan(math.atan(18/lens))
        t=takeoff@Vector(target)
        photo_cam.location=t+Vector(eye).normalized()*dist
        photo_cam.rotation_euler=(t-photo_cam.location).to_track_quat("-Z","Y").to_euler()
        floor.hide_render=not ground
        s.render.resolution_x,s.render.resolution_y=aspect
        s.render.filepath=str(views/(name+".png"))
        fit_clip(photo_cam)
        bpy.ops.render.render(write_still=True)
        s.camera=cam

    c,z=bounds()
    photo("cover",takeoff.inverted()@c,(-1.18,-1.85,.42),max(z.x,z.z*1.6)*1.12,(1420,860))
    photo("photo-gear",(93.85,-6,4),(-1.0,-1.25,-.32),44,ground=False)
    photo("photo-engine",(84,-34.2,10.5),(-1.0,-.55,-.12),34,ground=False)
    photo("photo-wing-underside",(105,-42,12),(-.35,-.55,-1.0),118,lens=60,ground=False)
    photo("photo-cabin",(62,-12,20),(-.22,-1.0,.08),68)
    photo("photo-tail",(180,-8,36),(.45,-1.0,.22),60)
    bpy.data.objects.remove(photo_cam,do_unlink=True)
    for ob in lights+[floor]:
        bpy.data.objects.remove(ob,do_unlink=True)
    s.render.engine="BLENDER_WORKBENCH"
    s.world.color=(.068,.082,.097)
    s.view_settings.view_transform="Standard"
    pose(level)
    offsets={}
    for col in s.collection.children:
        n=col.name
        if n=="Stand":
            # Lowered clear below the belly, straight down off the peg.
            d=(0,0,-30)
        elif n.startswith(("Wing_","Engine_")):
            sg=-1 if "_L" in n else 1
            d=(0,sg*25,-18 if n.startswith("Engine_") else 0)
        elif n.startswith("Fuselage_"):
            d=(0,-6 if n.endswith("_L") else 6,5)
        else:
            d=(0,0,0)
        for obj in col.objects:
            obj.location+=Vector(d)
        offsets[n]=Vector(d)
    if stand:
        # The stand has its own pictures; it would hide the engines here.
        stand.hide_render=True
    shot("assembly",(95,0,8),(-1.05,-1.5,.87),260,(1360,960))
    labels=[]
    one="Fuselage" in offsets
    for text,group,point in (("1  One-piece fuselage, fin and tailplane" if one else "1  Fuselage halves on three filament pins",
                              "Fuselage" if one else "Fuselage_L",(47,-5,18)),
                             ("2  Wing panel with flap-track canoe tabs","Wing_L",(90,-39,15)),
                             ("3  Engine and pylon, integral fan face","Engine_L_Out",(98,-60,10)),
                             ("4  Five keyed gear units, CA-glued","Gear_L_Body",(98.75,-5.4,3))):
        pos=world_to_camera_view(s,cam,Vector(point)+offsets[group])
        labels.append([text,round(pos.x*1360),round((1-pos.y)*960)])
    (out/"assembly-labels.json").write_text(json.dumps(labels))
