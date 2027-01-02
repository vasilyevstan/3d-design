"""C37: identical installed cameras, cropped at the owner's keel and the fore seam."""
import json
import math
import os
from pathlib import Path

BASE = Path(os.environ.get("C37_BASE", Path(__file__).resolve().parents[1]))
KEEL = (199.,0.,14.)
WIDTH = 54.
ROLL = math.radians(6.5)
SIZE = (1056,880)


def render(out):
    import bpy
    from mathutils import Matrix,Vector
    assert bpy.app.background and bpy.context.scene.name=="Stand"
    scenes = bpy.data.scenes
    table = scenes["Table"]
    sc = bpy.data.scenes.new("C37 inspection")
    bpy.context.window.scene = sc
    sc.world = bpy.data.worlds.new("Graphite")
    sc.world.color = (.028,.048,.069)
    sc.render.engine = "BLENDER_WORKBENCH"
    q = sc.display.shading
    q.background_type,q.color_type,q.light = "WORLD","MATERIAL","STUDIO"
    q.show_shadows = q.show_object_outline = q.show_specular_highlight = False
    q.show_cavity,q.cavity_type = True,"BOTH"
    sc.display.render_aa = "16"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format,sc.render.image_settings.color_mode = "PNG","RGB"
    cam = bpy.data.objects.new("Detail",bpy.data.cameras.new("Detail"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type,cam.data.clip_end = "ORTHO",2000
    old = json.loads((BASE/"data/geometry.json").read_text())
    new = json.loads((out/"geometry.json").read_text())
    objs = []
    for tag,geo,keys in (("C36",old,["Fuselage_Fore"]),("C37",new,["Fore_Upper","Fore_Lower"])):
        for key in keys:
            for r in geo["parts"][key]:
                stem = Path(r["stl"]).stem
                if tag=="C36":
                    bpy.ops.wm.stl_import(filepath=str(BASE/"stl"/r["stl"]))
                    obj = bpy.context.selected_objects[0]
                    obj.data.materials.append(bpy.data.materials[stem.rsplit("_",1)[1]])
                else:
                    obj = table.objects["Table "+stem].copy()
                    sc.collection.objects.link(obj)
                objs.append((obj,tag,key))
    cameras = {}
    def shoot(view,tag,focus,normal,right,width,size,gap=0.):
        n = Vector(normal).normalized()
        u = Vector(right).normalized()
        assert abs(n.dot(u))<1.e-6
        m = Matrix((u,n.cross(u),n)).transposed().to_4x4()
        m.translation = Vector(focus)+800*n
        cam.matrix_world,cam.data.ortho_scale = m,width
        sc.render.resolution_x,sc.render.resolution_y = size
        for ob,ver,k in objs:
            ob.hide_render = ver!=tag
            ob.location.z = -gap if k=="Fore_Lower" else 0.
        sc.view_layers[0].update()
        name = tag+"-"+view
        cameras[name] = dict(matrix=[list(v) for v in cam.matrix_world],width=width,
                             size=size,shadows=q.show_shadows)
        sc.render.filepath = str(out/"views"/(name+".png"))
        bpy.ops.render.render(write_still=True)
    for tag in ("C36","C37"):
        shoot("keel",tag,KEEL,(0,0,-1),(math.cos(ROLL),-math.sin(ROLL),0),WIDTH,SIZE)
        shoot("seam",tag,(166,-15,27),(0,-1,-.13),(1,0,0),112,(1210,440))
    shoot("split","C37",(135,0,31),(0,-1,-.19),(1,0,0),304,(2420,550),9.)
    for v in ("keel","seam"):
        assert cameras["C36-"+v]==cameras["C37-"+v]
    (out/"views/c37-cameras.json").write_text(json.dumps(cameras,indent=1))


def roads(out):
    """Orthographic projection of actual model moves; no simulated flow or gravity."""
    import numpy as np
    from PIL import Image,ImageDraw
    from c37roads import Roads
    from c37split import JOB,SRC,read,sha
    pack = out/SRC.name
    assert sha(SRC)==JOB and sha(pack)==read(out/"pack_manifest.json")["pack_sha256"]
    for tag,s in (("C36",Roads(out,"P1")),("C37",Roads(out,"P1L","fallback",pack,1))):
        size = np.array(SIZE)*3
        scale = size[0]/WIDTH
        pic = Image.new("RGB",tuple(size),"#142637")
        draw = ImageDraw.Draw(pic)
        c,t = math.cos(ROLL),math.sin(ROLL)
        v = (s.v-KEEL[:2])@np.array([[c,t],[-t,c]])*scale+size/2
        rad = s.rad*scale
        mid = s.inst(s.z-s.r["h"]*.5)
        ids = np.flatnonzero(s.model&(mid<25.)&(v.min(1)-rad[:,None]<size).all(1)&
                             (v.max(1)+rad[:,None]>=0).all(1))
        for i in ids[np.argsort(-mid[ids],kind="stable")]:
            old = tag=="C36" and 38383<=s.r["line"][i]<=38427
            colour = "#fa994a" if old else ("#8cd8c2" if s.role[i]=="Top surface" else "#eee8da")
            a,b = v[i]
            for w,col in ((1.,"#5d7077"),(.83,colour)):
                width = max(1,round(2*rad[i]*w))
                draw.line((tuple(a),tuple(b)),fill=col,width=width)
                for x,y in (a,b):
                    r = width*.5
                    draw.ellipse((x-r,y-r,x+r,y+r),fill=col)
        yield pic.resize(SIZE,Image.Resampling.LANCZOS)


def front_low(out,span,focus,size,highlight=False):
    """Orthographic low-front path preview. Sweep each paid bead as horizontal
    capsules, drawing lower planes last (nearest the camera). No CAD skin,
    bed, tower or simulated sag. All dimensions use the individual move.
    """
    import numpy as np
    from PIL import Image,ImageDraw
    from c37kit import PINS
    from c37roads import Roads
    from c37split import SRC,read,sha
    pack = out/SRC.name
    log = read(out/"c37-gates.json")["packed paths"]["measurements"]
    a = Roads(out,"P1U","fallback",pack,2)
    assert sha(pack)==log["sha256"] and log["upper"]==a.cost["sha256"]==PINS["P1U"]
    assert np.array_equal(a.levels[:4],[.20,.28,.36,.44])
    W,H = np.array(size)*2
    scale = W/span
    pitch,yaw = math.radians(13),math.radians(-12)
    c,s = math.cos(pitch),math.sin(pitch)
    # u right, d positive towards camera; z is bed height.
    matrix = np.array([[math.sin(yaw),-math.cos(yaw)],[-math.cos(yaw),-math.sin(yaw)]])
    xy = (a.v-focus[:2])@matrix
    projected = xy.copy()
    projected[:,:,1] = s*xy[:,:,1]+c*(a.z-focus[2])[:,None]
    bound = .5*np.array([W,H])/scale
    keep = (a.model & (projected.min(1)-a.rad[:,None] < bound).all(1) &
            (projected.max(1)+(a.rad+a.r["h"])[:,None] > -bound).all(1))
    # Crop only in camera space, keeping lines crossing the frame.
    ids = np.flatnonzero(keep)
    palette = np.array([[241,237,223],[53,139,113],[170,181,191],[42,61,75]])
    img = Image.new("RGB",(W,H),"#152c3c")
    draw = ImageDraw.Draw(img)
    planes = []
    for z in np.unique(a.z[ids]):
        course = ids[a.z[ids]==z]
        for height in np.unique(a.r["h"][course]):
            rows = course[a.r["h"][course]==height]
            for t in np.linspace(1.,-1.,max(5,math.ceil(height*scale)+1)):
                planes.append((z+(t-1)*height/2,z,t,rows))
    for plane,z,t,rows in sorted(planes,key=lambda item:-item[0]):
        h = a.r["h"][rows]
        shoulder = np.minimum(h/2,a.rad[rows])
        r = (a.rad[rows]+(math.sqrt(1-t*t)-1)*shoulder)*scale
        p = xy[rows]*[scale,-s*scale]+[W/2,H/2-c*(plane-focus[2])*scale]
        dirs = np.diff(xy[rows],axis=1)[:,0,::-1]*[1,-1]/a.length[rows,None]
        delta = dirs*[1,-s]*r[:,None]
        colour = palette[a.r["tool"][rows]].copy()
        if highlight and .20<z<=.44:
            colour[:] = [128,244,204]
        shade = .45+.56*math.sqrt(1-t*t)+.13*t
        for (a0,a1),d,rad,rgb in zip(p,delta,r,colour):
            ink = tuple((shade*rgb).clip(0,255).astype(int))
            draw.polygon([tuple(v) for v in (a0-d,a0+d,a1+d,a1-d)],fill=ink)
            for x,y in (a0,a1):
                draw.ellipse((x-rad,y-s*rad,x+rad,y+s*rad),fill=ink)
    return img.resize(size,Image.Resampling.LANCZOS)


def sheets(out):
    from PIL import Image,ImageDraw,ImageFont
    folder = out/"views"
    navy,white,grey,amber,mint = "#0c1e2c","#f6f3eb","#b3c8d5","#ffb267","#8ce1c4"
    fonts = Path("/System/Library/Fonts/Supplemental")
    def label(x,y,s,pt=25,colour=white,bold=False):
        f = ImageFont.truetype(str(fonts/("Arial Bold.ttf" if bold else "Arial.ttf")),pt)
        assert x+f.getlength(s)<canvas.width,s
        ImageDraw.Draw(canvas).text((x,y),s,fill=colour,font=f,anchor="lt")
    def image(name):
        return Image.open(folder/(name+".png")).convert("RGB")
    def put(name,box):
        canvas.paste(image(name),box)
    canvas = Image.new("RGB",(2208,1536),navy)
    label(36,26,"01   /   Fore belly     •     looking up at the keel",42,white,True)
    label(36,88,"Same angle and scale, nose to the left. Model paths seen from below; supports omitted. Line edges are schematic, not a print forecast.",26,grey)
    for col,(tag,pic) in enumerate(zip(("C36","C37"),roads(out))):
        x = 36+col*1080
        label(x,152,("C36   /   P1     •     belly down","C37   /   P1L     •     belly up")[col],32,(amber,mint)[col],True)
        canvas.paste(pic,(x,207))
        label(x,1109,("Orange   /   curved wall at bed Z1.04, 102.64 mm over air",
                       "Mint   /   top-surface moves on the upward-facing skin")[col],26,(amber,mint)[col])
        detail = image(tag+"-keel").resize((384,320),Image.Resampling.LANCZOS)
        canvas.paste(detail,(x,1181))
        label(x+412,1215,"Same crop in CAD",28,white,True)
        sentences = (("The sockets flank the keel.","The old curve crossed open air.","The CAD alone does not show that."),
                     ("The exterior contour stays the same.","Check for gaps and ridges in raking light.","Photograph the actual P1L before P1U."))
        for i,s in enumerate(sentences[col]):
            label(x+412,1276+43*i,s,24,grey)
    canvas.save(folder/"c37-belly.png")
    canvas = Image.new("RGB",(2500,1360),navy)
    label(34,28,"02   /   Fore joint     •     port side before fitting the wing",42,white,True)
    for col,tag in enumerate(("C36","C37")):
        x = 34+col*1222
        label(x,104,("C36   /   white fairing crest","C37   /   seam at the lower green edge")[col],30,(amber,mint)[col],True)
        put(tag+"-seam",(x,154))
    label(34,633,"C37   /   cut at Z27.16 mm     •     lower piece shown 9 mm away for clarity",32,mint,True)
    put("C37-split",(34,692))
    label(34,1279,"Dry-fit both pieces into P2 with the peg in place. Check both cheeks by fingernail at X ≈ 10, 40, 130, 185, 250 and 263 mm and along the nose curve.",27,grey)
    canvas.save(folder/"c37-seam.png")
    canvas = Image.new("RGB",(1712,1032),navy)
    label(36,30,"03   /   Upper nose     •     front-low G-code preview",40,white,True)
    label(36,94,"Plate 2   /   P1U   •   279604ed     |     Actual move widths and heights. The bed and tower are hidden. No sag is simulated.",24,grey)
    canvas.paste(front_low(out,35.,(8.,0.,5.4),(760,700)),(36,157))
    canvas.paste(front_low(out,9.,(8.5,0.,.58),(852,442),True),(824,157))
    label(824,640,"Radome lip   /   bed heights in mm",32,white,True)
    label(824,707,"0.20     First layer, flat on the bed",27,white)
    label(824,759,"0.28  /  0.36  /  0.44     Three 0.08 steps",27,mint,True)
    label(824,811,"0.68     Return to the original layer heights",27,white)
    label(36,904,"Left: slot colours. Right: the three fine layers are highlighted in mint. No support touches the lip.",26,grey)
    label(36,963,"Check the printed edge for a loose strand or a raised seam before fitting the white belly.",26,white,True)
    canvas.save(folder/"c37-nose.png")
