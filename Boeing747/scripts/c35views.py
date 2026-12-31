"""C35 proof views. Run headless in Blender then with the geometry Python.
Both take OUT as their last argument. No slicer stock is drawn for CAD.
"""
import json
from pathlib import Path
import sys

root = Path(sys.argv[-1]).resolve()
dest = root/"views"
dest.mkdir(exist_ok=True)
source = Path(__file__).resolve().parents[1]


def render():
    import bpy
    from mathutils import Vector,Matrix
    assert bpy.app.background
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("Neutral")
    sc.world.color = (.075,.098,.125)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.background_type = "WORLD"
    sh.show_shadows = sh.show_object_outline = False
    sh.show_cavity = True
    sh.cavity_type = "WORLD"
    sh.show_specular_highlight = False
    sc.display.render_aa = "16"
    sc.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("Inspection",bpy.data.cameras.new("Inspection"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 4000
    cam.data.type = "ORTHO"
    records = {}

    def material(name, rgb, rough=.54, metal=0.):
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*rgb,1.)
        m.use_nodes = True
        node = m.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = m.diffuse_color
        node.inputs["Roughness"].default_value = rough
        node.inputs["Metallic"].default_value = metal
        return m

    current = json.loads((root/"geometry.json").read_text())
    mats = [material(code,[((int(code[i:i+2],16)/255+.055)/1.055)**2.4
                           for i in (0,2,4)]) for code in current["colors"]]
    subjects = []
    for tag, folder, g in [("C34",source,json.loads((source/"data/geometry.json").read_text())),
                           ("C35",root,current)]:
        for name,parts in g["parts"].items():
            if name=="Stand":
                continue
            for row in parts:
                bpy.ops.wm.stl_import(filepath=str(folder/"stl"/row["stl"]))
                ob = bpy.context.selected_objects[0]
                ob.data.materials.append(mats[row["slot"]-1])
                if name in g["c32_gear"] and row["feature"]!="Leg":
                    u = g["c32_gear"][name]
                    ob.location.z = min(0.,-u["datum"]["leg_shift"]-u["level"]["up"])
                subjects.append((tag,name,ob))

    def select(tag, groups=None):
        for model,name,ob in subjects:
            ob.hide_render = model!=tag or (groups and name not in groups) or False

    def view(target, direction, up, span, size):
        normal = Vector(direction).normalized()
        right = Vector(up).cross(normal).normalized()
        rot = Matrix((right,normal.cross(right),normal)).transposed().to_4x4()
        rot.translation = Vector(target)+normal*800
        cam.matrix_world = rot
        cam.data.ortho_scale = span
        sc.render.resolution_x,sc.render.resolution_y = size

    def shoot(label):
        sc.view_layers[0].update()
        records[label] = dict(matrix=[list(q) for q in cam.matrix_world],
                              width=cam.data.ortho_scale, type=cam.data.type,
                              resolution=[sc.render.resolution_x,sc.render.resolution_y])
        sc.render.filepath = str(dest/(label+".png"))
        bpy.ops.render.render(write_still=True)

    # Show the same assembled table pose, including the trucks, in both.
    view((185,0,20),(0,0,-1),(-1,0,0),204,(1540,1120))
    for tag in ("C34","C35"):
        select(tag)
        shoot(tag+"-below")
    assert records["C34-below"]==records["C35-below"]
    select("C35",{"Fuselage_Fore"})
    view(current["c35"]["hands"]["R"]["key_center"],(-.24,1.,.13),(0,0,1),41,(1560,610))
    shoot("tenon")
    select("C35",{"Wing_R"})
    # Root-normal view: X goes right, s increases upward.
    n = Vector((0.,1.,.4)).normalized()
    t = Vector((0.,-.4,1.)).normalized()
    o = Vector((0.,32.6484,0.))
    target = o+t*23.75+Vector((168.,0.,0.))
    view(target,-n,t,41,(1560,610))
    shoot("pocket")

    # Scale to metres only for the studio lighting. Map the actual root
    # plane to Z=0. No fake supports, brim or preview toolpaths.
    bed = Matrix(((1.,0.,0.),-t,n)).to_4x4()
    bed.translation = Vector((-89.25,151.,0.))-bed.to_3x3()@o
    scale = Matrix.Scale(.001,4)
    for _,_,ob in subjects:
        if not ob.hide_render:
            ob.matrix_world = scale@bed

    def cube(x,y,z,dx,dy,dz,mat,bevel=0.):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x*.001,y*.001,z*.001))
        m = bpy.context.object
        m.dimensions = (dx*.001,dy*.001,dz*.001)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        m.data.materials.append(mat)
        if bevel:
            mod = m.modifiers.new("Rounded edge","BEVEL")
            mod.width = bevel*.001
            mod.segments = 4
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.view_settings.view_transform = "AgX"
    sc.world.use_nodes = True
    sky = sc.world.node_tree.nodes.get("Background")
    sky.inputs[0].default_value = (.53,.65,.80,1.)
    sky.inputs[1].default_value = .49
    base = material("Magnetic base",(.025,.032,.044))
    surface = material("PEI",(.21,.134,.062),.68,.47)
    tick = material("Bed scale",(.44,.315,.172),.62)
    cube(128,128,-5.,258,258,8.,base,1.7)
    cube(128,128,-.5,256,256,1.,surface,.4)
    for i in range(8,250,10):
        length = 5 if (i-8)%50==0 else 2.5
        cube(i,252.,.004,.22,length,.008,tick)
        cube(4.,i,.004,length,.22,.008,tick)
    cube(128,128,-14.,3000,3000,9.9,material("Sweep",(.128,.154,.18)))
    def light(loc, power, size, color):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob = bpy.context.object
        ob.data.shape = "DISK"
        ob.data.size, ob.data.energy, ob.data.color = size,power,color
        ob.rotation_euler = (Vector((.128,.128,.07))-ob.location).to_track_quat("-Z","Y").to_euler()
    light((-.18,.38,.43),4.2,.31,(1.,.92,.82))
    light((.36,-.16,.27),5.4,.26,(.79,.90,1.))
    light((.28,.47,.24),1.5,.18,(.86,.94,1.))
    cam.data.type = "PERSP"
    cam.data.clip_start = .005
    cam.data.lens = 57
    cam.location = (-.114,.532,.210)
    cam.rotation_euler = (Vector((.128,.14,.068))-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.resolution_x,sc.render.resolution_y = 1640,1300
    sc.view_layers[0].update()
    shoot("PW-R-bed")
    # Keep the C34 P3 positions from the PE preparation, not an
    # exploded display or four instances of the same handed motor.
    poses=json.loads((root/"PE/primary/recipe.json").read_text())["placements"]
    select("C35",set(poses))
    count=0
    for tag,name,ob in subjects:
        if not ob.hide_render:
            r,p=poses[name]
            xf=Matrix(r).to_4x4()
            xf.translation=Vector(p)
            ob.matrix_world=scale@xf
            count+=1
    assert len(poses)==4 and count==32
    cam.location=(.022,-.027,.166)
    cam.rotation_euler=(Vector((.068,.191,.021))-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.resolution_x,sc.render.resolution_y=1640,970
    shoot("PE-bed")
    (dest/"c35-cameras.json").write_text(json.dumps(records,indent=1))


def sheets():
    from PIL import Image,ImageFont,ImageDraw
    font = Path("/System/Library/Fonts/Supplemental")
    dark,ink,orange = "#132331","#eef4f8","#ffad68"
    def read(name):
        return Image.open(dest/(name+".png")).convert("RGB")
    def label(x,y,text,size=24,color=ink,heavy=False):
        ft = ImageFont.truetype(str(font/("Arial Bold.ttf" if heavy else "Arial.ttf")),size)
        draw.text((x,y),text,fill=color,font=ft,anchor="lt")
    def save(name):
        canvas.save(dest/(name+".jpg"),quality=95,subsampling=0)
    canvas = Image.new("RGB",(1640,1412),dark)
    draw = ImageDraw.Draw(canvas)
    canvas.paste(read("PW-R-bed"),(0,112))
    label(36,20,"PW-R   /   Right wing standing on its root",38,heavy=True)
    label(37,73,"158.69 mm high   ·   256 mm bed   ·   CAD pose only, before slicing",24)
    save("01-PW-R")
    canvas = Image.new("RGB",(2010,876),dark)
    draw = ImageDraw.Draw(canvas)
    for x,name,caption in [(0,"C34","Inner and outer panels"),(1010,"C35","One wing, white fairing")]:
        canvas.paste(read(name+"-below").resize((1000,727),Image.Resampling.LANCZOS),(x,87))
        label(x+30,24,name+"   /   "+caption,35,heavy=True)
    label(30,836,"Assembled underside   ·   Same scale and camera   ·   CAD comparison, not a prediction of the printed finish",24)
    save("02-underside")
    canvas = Image.new("RGB",(1560,1490),dark)
    draw = ImageDraw.Draw(canvas)
    for y,tag,title in [(0,"tenon","Body tenon   /   18 × 3 mm"),(690,"pocket","Wing pocket   /   Looking into the root")]:
        label(32,y+23,title,33,heavy=True)
        canvas.paste(read(tag),(0,y+78))
    evidence = json.loads((root/"cad-gates.json").read_text())["wall"]
    wall = evidence["R"][0]
    def px(p):
        x,s = p
        return (round(780+(x-168)*1560/41),round(768+305-(s-23.75)*1560/41))
    a,b = px(wall["mouth"]),px(wall["skin"])
    draw.line((a,b),fill=orange,width=5)
    for x,y in (a,b):
        draw.ellipse((x-5,y-5,x+5,y+5),fill=orange)
    draw.line((b,(b[0]-90,b[1]+90),(70,b[1]+90)),fill=orange,width=3)
    label(32,1401,f"Pocket lip: {wall['wall']:.3f} mm   /   Required wall: 1.60 mm",31,orange,True)
    label(32,1450,f"Thinnest wall anywhere around the pocket: {evidence['R_wall']:.3f} mm.   CAD only; physical fit not tested.",24)
    save("03-root-joint")
    canvas=Image.new("RGB",(1640,1082),dark)
    draw=ImageDraw.Draw(canvas)
    canvas.paste(read("PE-bed"),(0,112))
    label(36,20,"PE   /   Four engines on their own plate",38,heavy=True)
    label(37,73,"Original C34 positions   ·   0.24 mm layers after 0.20 mm   ·   CAD pose, before slicing",24)
    save("04-PE")


if __name__=="__main__":
    if "--" in sys.argv:
        render()
    else:
        sheets()
