"""Build the 200 mm N473EV display kit in a fresh background Blender process."""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


if not bpy.app.background:
    raise RuntimeError("Run in a separate background Blender, never the open Margaret scene.")
args = sys.argv[sys.argv.index("--") + 1:]
out = Path(args[0]).resolve()
draft = "--draft" in args[1:]
out.mkdir(parents=True, exist_ok=True)
(out / "stl").mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.001
scene.unit_settings.length_unit = "MILLIMETERS"
colors = ["F3F1E9", "267156", "A6ACB0", "243542"]
materials = []
for name, color in zip(("Porcelain", "Evergreen", "Alloy", "Blue black"), colors):
    m = bpy.data.materials.new(name)
    m.diffuse_color = tuple(((int(color[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4
                            for i in (0, 2, 4)) + (1,)
    m.roughness = .52
    materials.append(m)
groups = {}
joints = []
I = Matrix.Identity(4)


def rotation(axis, angle):
    return Matrix.Rotation(math.radians(angle), 4, axis)


def mesh(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    scene.collection.objects.link(obj)
    return obj


def loft(name, rings):
    n = len(rings[0])
    faces = [list(range(n - 1, -1, -1))]
    for k in range(len(rings) - 1):
        faces.extend([(k*n+j, k*n+(j+1) % n, (k+1)*n+(j+1) % n, (k+1)*n+j)
                      for j in range(n)])
    faces.append(list(range((len(rings)-1)*n, len(rings)*n)))
    return mesh(name, [v for ring in rings for v in ring], faces)


def box(name, x0, x1, y0, y1, z0, z1):
    return loft(name, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])


def clone(obj):
    copy = obj.copy()
    copy.data = obj.data.copy()
    scene.collection.objects.link(copy)
    return copy


def remove(obj):
    bpy.data.objects.remove(obj, do_unlink=True)


def boolean(obj, cutter, op, keep=False):
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(op, 'BOOLEAN')
    mod.operation = op
    mod.solver = 'MANIFOLD'
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if not keep:
        remove(cutter)
    return obj


def union(obj, other):
    return boolean(obj, other, 'UNION')


def panel(name, xz, y0, y1):
    return loft(name, [[(x, y, z) for x, z in xz] for y in (y0, y1)])


def cylinder(name, start, end, r, sections=32):
    a, b = Vector(start), Vector(end)
    axis = (b-a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    return loft(name, [[p + r*(u*math.cos(j*math.tau/sections)+v*math.sin(j*math.tau/sections))
                       for j in range(sections)] for p in (a, b)])


def surface_at(nodes, x, column):
    # Shape-preserving Hermite interpolation; flatten extrema instead of overshooting.
    xs = [p[0] for p in nodes]
    ys = [p[column] for p in nodes]
    ds = [(b-a)/(xb-xa) for a,b,xa,xb in zip(ys,ys[1:],xs,xs[1:])]
    slopes = [ds[0]] + [2*a*b/(a+b) if a*b > 0 else 0 for a,b in zip(ds,ds[1:])] + [ds[-1]]
    i = next((i for i in range(len(xs)-1) if x <= xs[i+1]),len(xs)-2)
    h = xs[i+1]-xs[i]
    t = (x-xs[i])/h
    return (2*t**3-3*t*t+1)*ys[i] + (t**3-2*t*t+t)*h*slopes[i] + \
           (-2*t**3+3*t*t)*ys[i+1] + (t**3-t*t)*h*slopes[i+1]


# x is aft from the radome, y is starboard, z is up from the tire contact plane.
# x, half breadth, lower contour, main crown, extra narrow upper-deck crown.
stations = [(0,.12,15.95,16.18,0),(.5,1.55,14.95,17.4,0),(2,3.35,13.3,18.9,0),
            (5,5.25,11.8,20.7,.1),(10,6.85,10.0,22.0,1.35),(16,7.9,8.75,23.1,3.15),
            (23,8.65,7.8,24.2,4.35),(32,9.05,7.15,24.65,4.65),(46,9.1985,6.55,24.8,4.1),
            (54,9.1985,6.25,24.8,2.4),(62,9.1985,6.05,24.8,.52),(69,9.1985,6,24.8,0),
            (121,9.1985,6,24.8,0),(139,9.05,6.8,24.8,0),(153,8.2,8.55,24.6,0),
            (169,5.85,11.8,24.15,0),(183,2.95,15.15,23.1,0),(191,1.35,17.5,21.5,0),
            (194.25,.4,19.1,20.25,0)]


def section(x):
    w, bottom, crown, hump = [surface_at(stations, x, i) for i in range(1,5)]
    return [(x, w*math.cos(a), (bottom+crown)/2+(crown-bottom)/2*math.sin(a)+hump*max(0,math.sin(a))**4)
            for a in (math.tau*j/72 for j in range(72))]


def foil(name, rows, vertical=False):
    # Rows: span station, leading/trailing x, lower datum, thickness. Flat lower
    # land through mid-chord gives a first layer when the dihedral is rotated out.
    contour = [(0,.34),(.018,.62),(.055,.81),(.13,.96),(.27,1),(.42,.91),
               (.60,.72),(.78,.48),(.94,.29),(1,.22),(1,0),
               (.28,0),(.13,.025),(.045,.11),(.012,.22)]
    rings = []
    for s, le, te, base, th in rows:
        rings.append([(le+(te-le)*f, base+(v-.5)*th, s) if vertical else
                      (le+(te-le)*f, s, base+v*th) for f,v in contour])
    return loft(name,rings)


def add(group, obj, slot, feature=None):
    obj["source_feature"]=feature or obj.name
    obj.name = f"{group}_{len(groups.setdefault(group, []))+1}_{materials[slot-1].name}"
    obj.data.materials.clear()
    obj.data.materials.append(materials[slot-1])
    for p in obj.data.polygons:
        p.material_index = 0
    groups[group].append((obj,slot))
    return obj


def partition(obj, cutter):
    part = boolean(clone(obj), cutter, 'INTERSECT', True)
    boolean(obj,cutter,'DIFFERENCE')
    return part


xs = [stations[0][0]]
for a,b in zip(stations,stations[1:]):
    n=max(1,math.ceil((b[0]-a[0])/1.5))
    xs.extend(a[0]+(b[0]-a[0])*i/n for i in range(1,n+1))
body = loft("Shell", [section(x) for x in xs])
wing_data = [(0,44.5,110,10.7,6.2),(9,58,103,11.2,5.4),(18,66,100.8,11.85,4.6),
             (34.247,80.5,105,13.0,3.65),(43,88.4,110.2,13.62,3.1),
             (60.286,103.5,121.8,14.84,2.45),(82.9,124.4,142,16.44,1.35),
             (84.401,126.6,146.7,16.55,1.18)]
tail_data = [(0,156,185,20.5,3.9),(5.5,166,187.7,21.1,3.2),
             (29.9,190.5,199.9,23.8,1.25),(31.3745,192.1,200,23.96,1.08)]
fin_rows = [(20,142,191,0,4.4),(24.5,148.5,189.8,0,4.1),(26.5,154.1,189.0,0,3.85),
            (32,162.0,191.2,0,3.4),
            (50.8,186.6,198,0,1.4),(54.3,190.4,199.4,0,1.12)]
union(body,foil("Integral fin",fin_rows,True))
paint_form=loft("Fuselage paint envelope",
                [[(x,-w,-10),(x,w,-10),(x,w,70),(x,-w,70)]
                 for x,w in [(-2,1.0)]+[(s[0],max(s[1]+.32,2.35 if s[0]>160 else 0)) for s in stations]+[(202,2.35)]])
fairing_stations=[(52,.4,10.6),(59,5.8,8.4),(70,10.15,5.9),(82,11.1,5.3),
                  (98,11.35,5.4),(108,10.55,5.8),(119,8.2,7.1),(131,3.6,9.3),(138,.4,10.6)]
rings=[]
for i in range(73):
    x=52+86*i/72
    w,bot=[surface_at(fairing_stations,x,k) for k in (1,2)]
    rings.append([(x,w*math.cos(a),(bot+15.0)/2+(15.0-bot)/2*math.sin(a))
                  for a in (math.tau*j/48 for j in range(48))])
union(body,loft("Wing body fairing",rings))
members = {}
for sign, side in ((-1,"L"),(1,"R")):
    data = [(y*sign,x,e,z,t) for y,x,e,z,t in wing_data]
    union(body,foil("Root fairing",data[:3]))
    wing = foil("Wing",data[2:])
    if not draft:
        for ya,yb in ((19,42),(43,59),(61,80.5)):
            groove=[]
            for y in [ya]+[a[0] for a in wing_data if ya<a[0]<yb]+[yb]:
                a,b=next((a,b) for a,b in zip(wing_data,wing_data[1:]) if a[0]<=y<=b[0])
                f=(y-a[0])/(b[0]-a[0])
                le,te,z,h=[a[k]+f*(b[k]-a[k]) for k in range(1,5)]
                x=le+.73*(te-le)
                top=z+h*(.72-.24*(.73-.60)/.18)
                groove.append([(x-.24,sign*y,top-.24),(x+.24,sign*y,top-.24),
                               (x+.24,sign*y,top+.6),(x-.24,sign*y,top+.6)])
            boolean(wing,loft("Control surface break",groove),'DIFFERENCE')
    wing_group = "Wing_"+side
    # A straight shoulder fits on the planar break in the inner wing.
    yl,yh=sorted((sign*13.8,sign*18.15))
    key=box("wing tongue",73.6,85.6,yl,yh,12.85,14.65)
    union(wing,key)
    yl,yh=sorted((sign*13.45,sign*18.5))
    boolean(body,box("wing mortise",73.38,85.82,yl,yh,12.63,14.87),'DIFFERENCE')
    joints.append(dict(part=wing_group, host="Fuselage_"+side, axis=[0,sign,0], travel=5,
                       key=[12,1.8], opening=[12.44,2.24], depth=4.55, engage=4.2,
                       center=[79.6,sign*16,13.75]))
    members[wing_group]=wing
    # Tailplanes and fin share the fuselage color volumes, removing three tiny glue joints.
    union(body,foil("Horizontal stabilizer",[(s*sign,x,e,z,t) for s,x,e,z,t in tail_data]))


def radial(name, y, z, profile):
    return loft(name,[[(x,y+r*math.cos(a),z+r*math.sin(a)) for a in
                       (math.tau*i/48 for i in range(48))] for x,r in profile])


for sign, side in ((-1,"L"),(1,"R")):
    wing=members["Wing_"+side]
    for label, y, lip, z, bottom in (("In",34.247,67.1,7.65,13.0),("Out",60.286,91.7,9.45,14.84)):
        y*=sign
        # Section doubles back at the intake, forming a recessed fan face and a rounded lip.
        prof=[(lip+1.65,2.68),(lip+.30,2.7),(lip,2.93),(lip+.12,3.18),(lip+.8,3.38),
              (lip+4.4,3.57),(lip+7.7,3.48),(lip+9.3,3.18),(lip+9.4,2.65),
              (lip+13,2.49),(lip+14.65,2.25),(lip+14.7,1.62),(lip+16.25,.78)]
        nac=radial("Nacelle",y,z,prof)
        keyx = (92.4 if label=="In" else 113.2)
        if label=="Out":
            union(wing,panel("Pylon mounting fairing",[(keyx-5,bottom+.4),(keyx-3.1,bottom-.66),
                        (keyx+3.1,bottom-.66),(keyx+4.8,bottom+.4)],y-1.70,y+1.70))
            bottom-=.65
        top=bottom+.18
        union(nac,panel("Swept pylon",[(lip+4.5,z+2.7),(lip+9,z+3.45),(keyx-2.55,top),
                                       (keyx+2.55,top),(lip+11.8,z+1.8)],y-1.05,y+1.05))
        # Mate on the flat lower wing land; the head projects into the wing.
        union(nac,box("pylon key",keyx-1.8,keyx+1.8,y-.87,y+.87,bottom-.3,bottom+1.42))
        boolean(wing,box("pylon seat",keyx-5.7,keyx+2.82,y-1.3,y+1.3,bottom-.85,top),'DIFFERENCE')
        boolean(wing,box("pylon mortise",keyx-2.02,keyx+2.02,y-1.09,y+1.09,bottom-.4,bottom+1.74),'DIFFERENCE')
        group=f"Engine_{side}_{label}"
        if not draft:
            fan=partition(nac,cylinder("Fan face",(lip+1.43,y,z),(lip+2.25,y,z),2.64,48))
            spinner=radial("Spinner",y,z,[(lip+.62,.22),(lip+.79,.48),(lip+1.66,.86)])
            union(fan,spinner)
            for i in range(8):
                a=i*math.tau/8
                vane=[(.72,a),(.83,a+.45),(2.42,a+.75),(2.44,a+.51)]
                blade=loft("Fan vane",[[(xx,y+r*math.cos(t),z+r*math.sin(t)) for r,t in vane]
                                       for xx in (lip+1.25,lip+1.78)])
                union(fan,blade)
            add(group,fan,4)
        add(group,nac,3)
        joints.append(dict(part=group,host="Wing_"+side,axis=[0,0,-1],travel=2.7,
                           key=[3.6,1.74],opening=[4.04,2.18],depth=1.74,engage=1.42,
                           center=[keyx,y,bottom+.85]))
    add("Wing_"+side,wing,3)


def gear(group,x,y,seat,nose):
    radius=1.44 if nose else 1.80
    spacing=1.12 if nose else 1.36
    halfwidth=.53 if nose else .66
    axles=[x] if nose else [x-2.04,x+2.04]
    top=seat+2.5
    frame=box("Keyed oleo",x-1.03,x+1.03,y-.96,y+.96,radius-.20,top)
    union(frame,box("Seating shoulder",x-1.58,x+1.58,y-1.22,y+1.22,seat-.52,seat+.15))
    if not nose:
        union(frame,box("Bogie beam",x-2.42,x+2.42,y-.72,y+.72,radius-.48,radius+.58))
        union(frame,cylinder("Drag stay",(x,y,seat-.25),(x+1.75,y,radius+.3),.58))
    for axle in axles:
        union(frame,cylinder("Axle",(axle,y-spacing-halfwidth,radius),(axle,y+spacing+halfwidth,radius),.70))
    tires=[]
    for axle in axles:
        for s in (-1,1):
            yc=y+s*spacing
            tire=loft("Tire",[[(axle+r*math.cos(a),yc+offset,radius+r*math.sin(a))
                               for a in (math.tau*i/36 for i in range(36))]
                              for offset,r in ((-halfwidth,radius*.87),(-halfwidth+.2,radius),
                                               (halfwidth-.2,radius),(halfwidth,radius*.87))])
            boolean(tire,frame,'DIFFERENCE',True)
            tires.append(tire)
    add(group,frame,3)
    for tire in tires:
        add(group,tire,4)
    host = members.get("Wing_"+("L" if y<0 else "R")) if abs(y)>18 else body
    boolean(host,box("Gear shoulder seat",x-1.8,x+1.8,y-1.44,y+1.44,seat-4.5,seat+.15),'DIFFERENCE')
    boolean(host,box("Gear socket",x-1.25,x+1.25,y-1.18,y+1.18,seat-4.5,top+.33),'DIFFERENCE')
    joints.append(dict(part=group,host="Fuselage",axis=[0,0,-1],travel=5.5,key=[2.06,1.92],
                       opening=[2.50,2.36],depth=2.83,engage=2.5,center=[x,y,seat+1.1]))


gear("Gear_Nose",21.935,0,8.1,True)
for sign, side in ((-1,"L"),(1,"R")):
    gear("Gear_"+side+"_Wing",88.2,sign*15.567,11.75,False)
    gear("Gear_"+side+"_Body",96.9,sign*5.435,7.9,False)

if not draft:
    def oval(name,levels):
        return loft(name,[[(x+rx*math.cos(a),ry*math.sin(a),z) for a in
                           (math.tau*j/64 for j in range(64))] for z,x,rx,ry in levels])

    stand=oval("Stand base",[(-12,96,39.4,20.0),(-11.6,96,40,20.6),(-9.45,96,40,20.6),(-8.8,96,39.0,19.7)])
    for x,lean in ((73,4.5),(116,-4.5)):
        union(stand,oval("Cradle riser",[(-9.1,x+lean,6.8,6.7),(-8,x+lean,5.75,5.35),
                                         (-5,x+lean*.79,4.1,3.5),(2.5,x+lean*.2,2.7,3.25),
                                         (5.5,x,2.9,4.15),(7.7,x,3.08,4.82),(8.1,x,2.97,4.63)]))
        # Elliptical open-bottom seats locate in pitch, roll, yaw and translation;
        # the two broad tops carry weight, not the gear or a friction fit.
        pocket=oval("Cradle seat",[(3.0,x,3.38,5.12),(7.74,x,3.38,5.12),(8.1,x,3.27,4.93)])
        boolean(body,pocket,'DIFFERENCE')
    add("Stand",stand,4)

# Keys on the sagittal split register the two fuselage halves. Extra length is
# hidden in the solid interior; no hardware needs to be bought.
right=partition(body,box("Split", -2,204,0,90,-5,65))
for label,x,z in (("Front",31,18),("Middle",124,18),("Aft",173,19)):
    add("Dowel_"+label,box("Registration key",x-1.9,x+1.9,-2.2,2.2,z-1,z+1),3)
    for half in (body,right):
        boolean(half,box("Registration socket",x-2.16,x+2.16,-2.55,2.55,z-1.26,z+1.26),'DIFFERENCE')


def side_surface(x,z,sign):
    i=max(0,min(len(xs)-2,next((i for i in range(len(xs)-1) if xs[i]<=x<=xs[i+1]),len(xs)-2)))
    t=(x-xs[i])/(xs[i+1]-xs[i])
    a,b=section(xs[i]),section(xs[i+1])
    first,last=(0,18) if sign>0 else (18,36)
    for j in range(first,last):
        z0=a[j][2]*(1-t)+b[j][2]*t
        z1=a[j+1][2]*(1-t)+b[j+1][2]*t
        if min(z0,z1)-1e-6<=z<=max(z0,z1)+1e-6:
            u=(z-z0)/(z1-z0)
            p0=Vector(a[j])*(1-t)+Vector(b[j])*t
            p1=Vector(a[j+1])*(1-t)+Vector(b[j+1])*t
            p=p0*(1-u)+p1*u
            p.z=z
            return p
    raise ValueError(f"No fuselage surface at {(x,z,sign)}")


def upper_surface_point(x,y):
    i=max(0,min(len(xs)-2,next((i for i in range(len(xs)-1) if xs[i]<=x<=xs[i+1]),len(xs)-2)))
    t=(x-xs[i])/(xs[i+1]-xs[i])
    a,b=section(xs[i]),section(xs[i+1])
    sign=1 if y>=0 else -1
    first,last=(0,18) if sign>0 else (18,36)
    for j in range(first,last):
        y0=a[j][1]*(1-t)+b[j][1]*t
        y1=a[j+1][1]*(1-t)+b[j+1][1]*t
        if min(y0,y1)-1e-6<=y<=max(y0,y1)+1e-6:
            u=(y-y0)/(y1-y0)
            p0=Vector(a[j])*(1-t)+Vector(b[j])*t
            p1=Vector(a[j+1])*(1-t)+Vector(b[j+1])*t
            p=p0*(1-u)+p1*u
            p.y=y
            return p
    raise ValueError(f"No upper surface at {(x,y,sign)}")


def surface_window(name,quad,sign,depth=.8):
    steps=8
    outer,inner=[],[]
    for j in range(steps+1):
        v=j/steps
        for i in range(steps+1):
            u=i/steps
            x=quad[0][0]*(1-u)*(1-v)+quad[1][0]*u*(1-v)+quad[2][0]*u*v+quad[3][0]*(1-u)*v
            z=quad[0][1]*(1-u)*(1-v)+quad[1][1]*u*(1-v)+quad[2][1]*u*v+quad[3][1]*(1-u)*v
            p=side_surface(x,z,sign)
            tx=side_surface(x+.02,z,sign)-side_surface(x-.02,z,sign)
            tz=side_surface(x,z+.02,sign)-side_surface(x,z-.02,sign)
            normal=tz.cross(tx).normalized()
            if normal.y*sign<0:
                normal.negate()
            outer.append(p+normal*.12)
            inner.append(p-normal*depth)
    stride=steps+1
    faces=[]
    for j in range(steps):
        for i in range(steps):
            a=j*stride+i
            faces.append((a,a+1,a+stride+1,a+stride))
            faces.append((len(outer)+a,len(outer)+a+stride,
                          len(outer)+a+stride+1,len(outer)+a+1))
    perimeter=list(range(steps+1))
    perimeter.extend(j*stride+steps for j in range(1,steps+1))
    perimeter.extend(steps*stride+i for i in range(steps-1,-1,-1))
    perimeter.extend(j*stride for j in range(steps-1,0,-1))
    for k,a in enumerate(perimeter):
        b=perimeter[(k+1)%len(perimeter)]
        faces.append((a,b,len(outer)+b,len(outer)+a))
    return mesh(name,outer+inner,faces)


def upper_surface_patch(name,depth=.65):
    steps_x,steps_y=16,32
    outer,inner=[],[]
    for j in range(steps_y+1):
        v=j/steps_y
        y=-2.5+5*v
        s=abs(y)/2.5
        t=max(0,min(1,(s-.4)/.6))
        q=t*t*(3-2*t)
        front,aft=8.4+.3*q,9.6
        for i in range(steps_x+1):
            u=i/steps_x
            x=front+(aft-front)*u
            p=upper_surface_point(x,y)
            tx=upper_surface_point(x+.02,y)-upper_surface_point(x-.02,y)
            ty=upper_surface_point(x,y+.02)-upper_surface_point(x,y-.02)
            normal=tx.cross(ty).normalized()
            if normal.z<0:
                normal.negate()
            outer.append(p+normal*.45)
            inner.append(p-normal*depth)
    stride=steps_x+1
    faces=[]
    for j in range(steps_y):
        for i in range(steps_x):
            a=j*stride+i
            faces.append((a,a+1,a+stride+1,a+stride))
            faces.append((len(outer)+a,len(outer)+a+stride,
                          len(outer)+a+stride+1,len(outer)+a+1))
    perimeter=list(range(steps_x+1))
    perimeter.extend(j*stride+steps_x for j in range(1,steps_y+1))
    perimeter.extend(steps_y*stride+i for i in range(steps_x-1,-1,-1))
    perimeter.extend(j*stride for j in range(steps_y-1,0,-1))
    for k,a in enumerate(perimeter):
        b=perimeter[(k+1)%len(perimeter)]
        faces.append((a,b,len(outer)+b,len(outer)+a))
    return mesh(name,outer+inner,faces)


anti_glare_form=upper_surface_patch("Anti-glare panel")


def export_mesh(obj,path,transform=I):
    import struct
    # A triangulation diagonal on a cut face can coincide with an existing
    # edge of the adjacent face. Keep only a closed triangulation.
    for tol,method in ((0,'BEAUTY'),(0,'EAR_CLIP'),(.008,'BEAUTY'),(.008,'EAR_CLIP')):
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(transform @ obj.matrix_world)
        if tol:
            bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=tol)
        bmesh.ops.triangulate(bm,faces=list(bm.faces),ngon_method=method)
        bad=sum(not e.is_manifold for e in bm.edges)
        if not bad or (tol and method=='EAR_CLIP'):
            break
        bm.free()
    volume=bm.calc_volume(signed=True)
    if bad or volume<=.001:
        edges=[([tuple(round(c,4) for c in v.co) for v in e.verts],len(e.link_faces))
               for e in bm.edges if not e.is_manifold][:4]
        raise ValueError(f"{obj.name}: {bad} non-manifold edges {edges}, {volume=} mm3")
    bm.normal_update()
    with path.open('wb') as f:
        f.write(bytes(80)+struct.pack('<I',len(bm.faces)))
        for face in bm.faces:
            f.write(struct.pack('<12fH',*face.normal,*(c for v in face.verts for c in v.co),0))
    bm.free()
    return volume


for side,obj in (("L",body),("R",right)):
    group="Fuselage_"+side
    core=partition(obj,clone(paint_form))
    add(group,obj,3)
    obj=core
    if not draft:
        sign=-1 if side=="L" else 1
        y0,y1=sorted((.38*sign,12*sign))
        panes=[[(10.55,22.0),(11.1,23.45),(12.9,24.3),(13.35,22.55)],
               [(14.35,22.8),(14.55,24.55),(15.55,24.92),(15.62,23.25)],
               [(16.55,23.25),(16.72,24.88),(17.95,24.82),(17.72,23.55)]]
        for pane in panes:
            add(group,partition(obj,surface_window("Flight deck glazing",pane,sign)),4,"Flight deck glazing")
        for x in (34.7,38.4,42.1):
            aperture=[(x-.39,25.15),(x+.39,25.15),(x+.51,25.38),(x+.51,26.72),
                      (x+.36,26.93),(x-.36,26.93),(x-.51,26.72),(x-.51,25.38)]
            add(group,partition(obj,panel("Upper deck light",aperture,y0,y1)),4,"Upper deck light")
        add(group,partition(obj,clone(anti_glare_form)),4,"Anti-glare panel")
        # The port conversion door is an inlaid perimeter, not a hollow doorway.
        if side=="L":
            outer=panel("Cargo door perimeter",[(132,14.7),(142.8,14.7),(143.3,15.3),
                        (143.3,21.8),(142.5,22.55),(132.3,22.55),(131.7,21.9),(131.7,15.15)],-12,-4)
            boolean(outer,box("Door interior",132.23,142.79,-13,-3,15.27,21.98),'DIFFERENCE')
            add(group,partition(obj,outer),3)
        else:
            outer=panel("Upper deck door perimeter",
                        [(27.0,25.0),(30.4,25.0),(30.55,27.75),(29.9,28.15),(27.15,28.15)],.38,12)
            inner=panel("Upper deck door inset",
                        [(27.36,25.36),(30.04,25.36),(30.17,27.58),(29.76,27.79),(27.5,27.79)],.38,12)
            boolean(outer,inner,'DIFFERENCE')
            add(group,partition(obj,outer),3,"Upper deck door perimeter")
    for slab,slot,feature in ((box("Silver belly",-2,205,-90,90,-3,13.0),3,"Silver belly"),
                              (box("Lower green band",-2,205,-90,90,13.0,14.12),2,"Lower green band"),
                              (box("White cheatline",-2,205,-90,90,14.12,14.67),1,"White cheatline"),
                              (box("Upper green band",-2,205,-90,90,14.67,15.78),2,"Upper green band")):
        add(group,partition(obj,slab),slot,feature)
    add(group,obj,1)
remove(anti_glare_form)
remove(paint_form)

layout={}
stats={}
for group,parts in groups.items():
    collection=bpy.data.collections.new(group)
    scene.collection.children.link(collection)
    stats[group]=[]
    for obj,slot in parts:
        scene.collection.objects.unlink(obj)
        collection.objects.link(obj)
        path=out/"stl"/(obj.name+".stl")
        volume=export_mesh(obj,path)
        stats[group].append(dict(stl=path.name,slot=slot,feature=obj.get("source_feature",obj.name),
                                 volume_mm3=round(volume,4)))
        for p in obj.data.polygons:
            p.use_smooth=True
        obj.data.set_sharp_from_angle(angle=math.radians(24))
    if group.startswith("Fuselage"):
        rot=rotation("X",90 if group.endswith("R") else -90)
    elif group.startswith("Wing"):
        rot=rotation("X",4.04 if group.endswith("L") else -4.04)
    elif group.startswith("Gear"):
        rot=rotation("X",90)
    elif group.startswith("Engine"):
        rot=rotation("Y",-90)
    else:
        rot=I
    layout[group]=[list(row) for row in rot]
(out/"geometry.json").write_text(json.dumps(dict(colors=colors,parts=stats,joints=joints,rotations=layout),indent=2)+"\n")
scene.world=bpy.data.worlds.new("Studio")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Boeing747.blend"))
print("AIRFRAME:",len(groups),"assemblies;",len(joints),"joints")
