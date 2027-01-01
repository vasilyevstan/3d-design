"""C36 inspection sheets: geometry Python --brim, Blender -- OUT, Pillow OUT."""
import json
from pathlib import Path
import sys

root = Path(sys.argv[-1]).resolve()
dest = root/"views"
base = Path(__file__).resolve().parents[1]
dest.mkdir(exist_ok=True)


def brim():
    import zipfile
    from c36paths import audit, load, read, sha
    from c36stock import prism
    from c36tail import mesh
    import trimesh
    import numpy as np
    import shapely as sh
    a,E = audit(root)
    w = root/"PT/primary"
    job = root/"Boeing747.gcode.3mf"
    assert sha(job)==read(root/"pack_manifest.json")["pack_sha256"]
    with zipfile.ZipFile(job) as z, zipfile.ZipFile(w/"sliced.3mf") as p:
        assert z.read("Metadata/plate_8.gcode")==p.read("Metadata/plate_1.gcode")
    r,role,_,_,_,_ = load(a,w)
    i = role=="Brim"
    assert set(r["run_z"][i])=={.2}
    v = np.stack([np.c_[r["x"+j][i],r["y"+j][i]] for j in "01"],axis=1)
    fp = E.disks(v,r["width"][i]/2)
    rings = [mesh(prism(p,0.,.20)) for p in sh.get_parts(fp) if p.area>.0001]
    trimesh.util.concatenate(rings).export(dest/"brim.stl")
    print("PT brim",i.sum(),"roads",fp.area,"mm²")


def render():
    import bpy
    from mathutils import Vector,Matrix
    assert bpy.app.background
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("Graphite")
    sc.world.color = (.024,.043,.064)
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
    sh.cavity_type = "BOTH"
    sh.show_specular_highlight = False
    sc.display.render_aa = "16"
    sc.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("C36",bpy.data.cameras.new("C36"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 4000
    cam.data.type = "ORTHO"
    records = {}

    def material(label,rgb,rough=.56,metal=0.):
        m = bpy.data.materials.new(label)
        m.diffuse_color = (*rgb,1.)
        m.use_nodes = True
        node = m.node_tree.nodes["Principled BSDF"]
        node.inputs["Base Color"].default_value = m.diffuse_color
        node.inputs["Roughness"].default_value = rough
        node.inputs["Metallic"].default_value = metal
        return m

    def camera(target,normal,up,width,size):
        n = Vector(normal).normalized()
        u = Vector(up).cross(n).normalized()
        rot = Matrix((u,n.cross(u),n)).transposed().to_4x4()
        rot.translation = Vector(target)+n*800
        cam.matrix_world = rot
        cam.data.ortho_scale = width
        sc.render.resolution_x,sc.render.resolution_y = size

    def shoot(label):
        sc.view_layers[0].update()
        records[label] = dict(matrix=[list(r) for r in cam.matrix_world],
                              width=cam.data.ortho_scale, lens=cam.data.lens,type=cam.data.type,
                              resolution=[sc.render.resolution_x,sc.render.resolution_y])
        sc.render.filepath = str(dest/(label+".png"))
        bpy.ops.render.render(write_still=True)

    g = json.loads((root/"geometry.json").read_text())
    mats = [material(s,[((int(s[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]) for s in g["colors"]]
    meshes = []
    def add(path,mat):
        bpy.ops.wm.stl_import(filepath=str(path))
        ob = bpy.context.selected_objects[0]
        ob.data.materials.append(mat)
        return ob
    for tag,folder in (("C35",root/"c35"),("C36",root)):
        for key in (["Fuselage_Aft"] if tag=="C35" else ["Fuselage_Aft","Tail_R","Tail_L"]):
            for row in g["parts"][key]:
                ob = add(folder/"stl"/row["stl"],mats[row["slot"]-1])
                meshes.append((tag,key,ob))
    def show(tag,groups):
        for version,key,ob in meshes:
            ob.hide_render = version!=tag or key not in groups
    camera((352.75,0,45),(0,0,-1),(0,-1,0),194,(1400,1100))
    for tag in ("C35","C36"):
        show(tag,{"Fuselage_Aft"})
        shoot(tag+"-P2")
    assert records["C35-P2"]==records["C36-P2"]
    right = g["c36"]["hands"]["R"]
    x,y,n = map(Vector,right["basis"])
    centre = Vector(right["origin"])+y*.52+x*1.4
    for key,name,axis in [("Fuselage_Aft","rib",n+y*.46-x*.12),
                          ("Tail_R","groove",-n+y*.34+x*.12)]:
        show("C36",{key})
        camera(centre,axis,y,37,(1680,448))
        shoot(name)
    show("C36",{"Fuselage_Aft","Tail_R"})
    camera(centre,(.22,1.,-.63),(0,0,1),58,(1680,500))
    shoot("seated")

    show("C36",{"Tail_R","Tail_L"})
    pose = json.loads((root/"PT/primary/recipe.json").read_text())["layout"]
    scale = Matrix.Scale(.001,4)
    for tag,key,ob in meshes:
        if not ob.hide_render:
            info = pose[key[-1]]
            xf = Matrix(info["rot"]).to_4x4()
            xf.translation = Vector(info["offset"])
            ob.matrix_world = scale@xf
    add(dest/"brim.stl",mats[2]).matrix_world = scale
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 28
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.view_settings.view_transform = "AgX"
    sc.world.use_nodes = True
    sky = sc.world.node_tree.nodes["Background"]
    sky.inputs[0].default_value = (.57,.68,.85,1.)
    sky.inputs[1].default_value = .55

    def slab(pos,dims,mat,edge=0.):
        bpy.ops.mesh.primitive_cube_add(size=1,location=Vector(pos)*.001)
        obj = bpy.context.object
        obj.dimensions = Vector(dims)*.001
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        obj.data.materials.append(mat)
        if edge:
            mod = obj.modifiers.new("Bed edge","BEVEL")
            mod.width,mod.segments = edge*.001,4
    slab((128,128,-5),(258,258,8),material("Base",(.022,.031,.043)),1.4)
    slab((128,128,-.5),(256,256,1),material("PEI",(.235,.153,.074),.69,.43),.32)
    slab((128,128,-14),(3000,3000,9.9),material("Desk",(.071,.102,.137)))
    tick = material("Scale",(.55,.36,.17))
    for i in range(8,250,10):
        length = 4.5 if (i-8)%50==0 else 2.
        slab((i,3,.004),(.25,length,.008),tick)
    focus = Vector((.080,.022,.031))
    for pos,power,size,col in [((.02,-.18,.28),2.9,.24,(1.,.92,.78)),
                               ((.36,-.04,.2),2.7,.22,(.76,.86,1.)),
                               ((.08,.32,.21),3.3,.19,(.8,.91,1.))]:
        bpy.ops.object.light_add(type="AREA",location=pos)
        ob = bpy.context.object
        ob.data.shape = "DISK"
        ob.data.size,ob.data.energy,ob.data.color = size,power,col
        ob.rotation_euler = (focus-ob.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type = "PERSP"
    cam.data.clip_start = .002
    cam.data.lens = 58
    cam.location = (.178,-.258,.142)
    cam.rotation_euler = (focus-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.resolution_x,sc.render.resolution_y = 1600,950
    shoot("bed")
    (dest/"c36-cameras.json").write_text(json.dumps(records,indent=1))


def sheets():
    from PIL import Image,ImageDraw,ImageFont
    font = Path("/System/Library/Fonts/Supplemental")
    dark,ink,accent = "#10202f","#f3f6f8","#ffba78"
    def photo(name):
        return Image.open(dest/(name+".png")).convert("RGB")
    def text(x,y,label,size=24,bold=False,color=ink):
        face = ImageFont.truetype(str(font/("Arial Bold.ttf" if bold else "Arial.ttf")),size)
        assert face.getlength(label)+x<canvas.width
        ImageDraw.Draw(canvas).text((x,y),label,fill=color,font=face,anchor="lt")
    def save(name):
        canvas.save(dest/("c36-"+name+".png"),optimize=True)
    canvas = Image.new("RGB",(1600,1110),dark)
    canvas.paste(photo("bed"),(0,96))
    text(32,28,"PT   /   Both tailplanes stand on their roots",38,True)
    text(32,1067,"CAD with the sliced 8 mm brims   ·   Alloy, slot 3   ·   No supports   ·   Check both roots for lift",25)
    save("pt")
    canvas = Image.new("RGB",(1800,880),dark)
    for x,version,title in [(0,"C35","Tailplanes on P2"),(904,"C36","Tailplanes moved to PT")]:
        canvas.paste(photo(version+"-P2").resize((896,704),Image.Resampling.LANCZOS),(x,83))
        text(x+28,24,version+"   /   "+title,34,True)
    text(28,820,"P2 from below   ·   Same camera and scale   ·   CAD without temporary stock or supports, not a finish prediction",25)
    save("underside")
    canvas = Image.new("RGB",(1680,1712),dark)
    for y,label,title in [(0,"rib","P2   /   Integral rib on the right collar     ·     20 × 1.40 × 0.70 mm"),
                          (524,"groove","PT   /   Right root facing you     ·     Closed groove, 1.824 mm wide"),
                          (1048,"seated","Dry fit   /   Slide the groove onto the rib and check the joint before gluing")]:
        text(32,y+21,title,31,True)
        canvas.paste(photo(label),(0,y+76))
    text(32,1653,"CAD detail   ·   The bevels leave a 0.30 mm V-line. Glue the mating faces; there is no loose key.",26,False,accent)
    save("tail-joint")


if __name__=="__main__":
    if "--brim" in sys.argv:
        brim()
    elif "--" in sys.argv:
        render()
    else:
        sheets()
