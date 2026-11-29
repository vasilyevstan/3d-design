"""Build the 200 mm N473EV display kit in a fresh background Blender process."""
import functools
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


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


def lerp(points,t):
    if t<=points[0][0]:
        return points[0][1]
    for (t0,r0),(t1,r1) in zip(points,points[1:]):
        if t0<=t<=t1:
            return r0+(r1-r0)*(t-t0)/(t1-t0) if t1>t0 else r1
    return points[-1][1]


UPPER=[(0,.34),(.018,.62),(.055,.81),(.13,.96),(.27,1),(.42,.91),(.60,.72),(.78,.48),(.94,.29),(1,.22)]
LOWER=[(0,.34),(.012,.22),(.045,.11),(.13,.025),(.28,0),(1,0)]


def fin_half(f,th):
    return (lerp(UPPER,f)-lerp(LOWER,f))/2*th


def foil(name, rows, vertical=False):
    # Rows: span station, leading/trailing x, lower datum, thickness. Flat lower
    # land through mid-chord gives a first layer when the dihedral is rotated out.
    # The fin is symmetric about its chord plane so both split halves keep the
    # same thickness to the rudder trailing edge.
    contour = [(0,.34),(.018,.62),(.055,.81),(.13,.96),(.27,1),(.42,.91),
               (.60,.72),(.78,.48),(.94,.29),(1,.22),(1,0),
               (.28,0),(.13,.025),(.045,.11),(.012,.22)]
    fs=[f for f,_ in UPPER]
    rings = []
    for s, le, te, base, th in rows:
        if vertical:
            side=[(le+(te-le)*f,fin_half(f,th)) for f in fs]
            rings.append([(x,base+h,s) for x,h in side]+[(x,base-h,s) for x,h in side[::-1][:-1]])
        else:
            rings.append([(le+(te-le)*f, s, base+v*th) for f,v in contour])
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


def shells(name, pieces):
    # Several disjoint closed tubes in one mesh; open tubes get end caps.
    verts,faces=[],[]
    for rings,closed in pieces:
        b,n,m=len(verts),len(rings[0]),len(rings)
        for k in range(m if closed else m-1):
            faces.extend((b+k*n+j,b+k*n+(j+1)%n,b+((k+1)%m)*n+(j+1)%n,b+((k+1)%m)*n+j) for j in range(n))
        if not closed:
            faces.append(tuple(b+j for j in range(n-1,-1,-1)))
            faces.append(tuple(b+(m-1)*n+j for j in range(n)))
        verts.extend(tuple(v) for r in rings for v in r)
    return mesh(name,verts,faces)


groove_log=[]


def groove_rings(pts,outs,depths,hw=.24,closed=False,log=None):
    # Engraved line: 0.48 mm wide, cut to the given depth along the local
    # outward direction and overshooting 0.6 mm into the air. log=(feature,
    # group) records sampled centreline points for the G-code groove gate.
    if log:
        groove_log.append(dict(feature=log[0],group=log[1],points=[
            [round(c,4) for c in (*pts[i],*outs[i],depths[i])] for i in range(0,len(pts),3)]))
    rings=[]
    m=len(pts)
    for i,p in enumerate(pts):
        a,b=(pts[i-1],pts[(i+1)%m]) if closed else (pts[max(0,i-1)],pts[min(m-1,i+1)])
        o=outs[i]
        t=b-a
        t=(t-o*t.dot(o)).normalized()
        sd=t.cross(o)*hw
        rings.append([p+sd-o*depths[i],p-sd-o*depths[i],p-sd+o*.6,p+sd+o*.6])
    return rings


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
def wing_at(y,k):
    y=abs(y)
    a,b=next((a,b) for a,b in zip(wing_data,wing_data[1:]) if a[0]<=y<=b[0])
    return a[k]+(y-a[0])/(b[0]-a[0])*(b[k]-a[k])


def wing_top(y,f,sign):
    le,te,base,th=[wing_at(y,k) for k in (1,2,3,4)]
    h=th*lerp(UPPER,f)
    return Vector((le+(te-le)*f,sign*y,base+h)),min(.3,.45*h,h-.4)


# Upper-surface breaks (y, f): flap/aileron hinge line, flap and aileron ends,
# spoiler front line and spoiler panel breaks. The lower face lies on the bed.
wing_breaks=[[(19,.73),(42,.73)],[(43,.73),(59,.73)],[(61,.73),(80.5,.73)],
             [(20,.60),(32,.60)],[(42,.60),(58,.60)]]
wing_breaks+=[[(y,.73),(y,.95)] for y in (34.5,40,60)]
wing_breaks+=[[(y,.60),(y,.73)] for y in (22,26,30,44,48,52,56)]
# Flap-track canoes (centre |y|, length, width, depth); 3 mm of each runs aft
# of the trailing edge. They print flat-top down and key into shallow pockets.
canoe_specs=[(19.3,12,2.1,1.7),(27,11.5,2.0,1.6),(43,10,1.9,1.45),(54.5,9,1.75,1.3)]
# The wing box passes under the cabin floor: the root meets the body side at
# z 15, below the window row, so the windows run on over the wing as on the
# aircraft. Outboard of y 13 (wing tongue, gear seat) the rows are unchanged.
root_data=[(0,44.5,110,10.7,4.3),(9,58,103,11.1,3.9),(13,*[wing_at(13,k) for k in (1,2,3,4)]),wing_data[2]]
members = {}
for sign, side in ((-1,"L"),(1,"R")):
    data = [(y*sign,x,e,z,t) for y,x,e,z,t in wing_data]
    union(body,foil("Root fairing",[(y*sign,x,e,z,t) for y,x,e,z,t in root_data]))
    wing = foil("Wing",data[2:])
    if not draft:
        for (y0,f0),(y1,f1) in wing_breaks:
            n=max(2,math.ceil(max(abs(y1-y0),abs(f1-f0)*25)/.5))
            pts,ds=zip(*[wing_top(y0+(y1-y0)*i/n,f0+(f1-f0)*i/n,sign) for i in range(n+1)])
            boolean(wing,shells("Control surface break",
                                [(groove_rings(list(pts),[Vector((0,0,1))]*len(pts),list(ds),
                                               log=("Control surface break","Wing_"+side)),False)]),'DIFFERENCE')
    dihedral=math.atan(.0708)
    e_span=Vector((0,sign*math.cos(dihedral),math.sin(dihedral)))
    e_n=Vector((0,-sign*math.sin(dihedral),math.cos(dihedral)))
    canoes,probes=[],[]
    for yc,L,W,D in canoe_specs:
        origin=Vector((0,sign*yc,wing_at(yc,3)))
        x_start=wing_at(yc,2)-(L-3)
        P=lambda x,s,n,o=origin:Vector((x,0,0))+o+e_span*s+e_n*n
        cst=[]
        for i in range(24):
            t=i/23
            s=math.sin(math.pi*t**1.6)
            # Full-bodied fairing: >=70% of peak width over the middle half.
            cst.append((x_start+L*t,W*max(.12,s**.3),D*max(.1,s**.65)))
        canoes.append([[P(x,-w/2,.24),P(x,w/2,.24)]+[P(x,w/2*math.cos(q),-d*math.sin(q))
                        for q in (math.pi*k/12 for k in range(13))] for x,w,d in cst])
        ends=[(cst[0][0]-.2,cst[0][1])]+[(x,w) for x,w,_ in cst]+[(cst[-1][0]+.2,cst[-1][1])]
        boolean(wing,loft("Canoe pocket",[[P(x,-w/2-.2,-.5),P(x,w/2+.2,-.5),P(x,w/2+.2,.24),P(x,-w/2-.2,.24)]
                                            for x,w in ends]),'DIFFERENCE')
        for t in (.3,.5,.7):
            x,w,_=cst[round(t*23)]
            probes.extend(list(P(x,u*(w/2+.16),.12)) for u in (-1,1))
        if yc==27:
            center=list(P(x_start+.65*L,0,.12))
    add(f"Wing_{side}_Canoes",shells("Flap track canoes",[(r,False) for r in canoes]),3,"Flap track canoe")
    joints.append(dict(part=f"Wing_{side}_Canoes",host="Wing_"+side,axis=[round(c,6) for c in -e_n],travel=1.5,
                       key=[1.6,1.6],opening=[2.0,2.0],depth=.24,engage=.24,floor_stop=True,
                       center=center,probes=probes,slice_axis="y"))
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


def rows_at(rows,s,k):
    a,b=next((a,b) for a,b in zip(rows,rows[1:]) if a[0]<=s<=b[0])
    return a[k]+(s-a[0])/(b[0]-a[0])*(b[k]-a[k])


if not draft:
    # Elevator hinge lines (upper and flat lower face), rudder hinge line on both
    # fin faces and the upper/lower rudder split. Lines stop where the remaining
    # skin would drop under 0.4 mm (fin halves) or 0.6 mm (tailplane).
    def tail_groove(name,samples,o):
        pts=[p for p,d in samples if d>=.1]
        ds=[d for p,d in samples if d>=.1]
        if len(pts)>2:
            boolean(body,shells(name,[(groove_rings(pts,[o]*len(pts),ds,log=(name,"Fuselage")),False)]),'DIFFERENCE')
    for sign in (-1,1):
        for up in (1,-1):
            samples=[]
            for i in range(49):
                y=5.5+23.5*i/48
                le,te,base,th=[rows_at(tail_data,y,k) for k in (1,2,3,4)]
                h=th*lerp(UPPER,.7)
                samples.append((Vector((le+.7*(te-le),sign*y,base+(h if up>0 else 0))),min(.3,(h-.6)/2)))
            tail_groove("Elevator hinge",samples,Vector((0,0,up)))
        for path in ([(24.5+28.5*i/56,.7) for i in range(57)],[(38.5,.7+.25*i/12) for i in range(13)]):
            samples=[]
            for z,f in path:
                le,te,th=[rows_at(fin_rows,z,k) for k in (1,2,4)]
                h=fin_half(f,th)
                samples.append((Vector((le+f*(te-le),sign*h,z)),min(.3,h-.4)))
            tail_groove("Rudder line",samples,Vector((0,sign,0)))


def tree(obj):
    me=obj.data
    return BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[tuple(p.vertices) for p in me.polygons])


def span(a,b,n):
    return [a+(b-a)*i/(n-1) for i in range(n)]


def underside(t,xs_,ys_,z0=-5.):
    hits=[t.ray_cast(Vector((a,b,z0)),Vector((0,0,1)))[0] for a in xs_ for b in ys_]
    return min((h.z for h in hits if h),default=None)


def radial(name, y, z, profile):
    return loft(name,[[(x,y+r*math.cos(a),z+r*math.sin(a)) for a in
                       (math.tau*i/48 for i in range(48))] for x,r in profile])


def rounded_section(x,y,hw,zlo,zhi):
    rc=min(.35,.9*hw,.45*(zhi-zlo))
    pts=[]
    for cy,cz,a0 in ((hw-rc,zhi-rc,0),(rc-hw,zhi-rc,90),(rc-hw,zlo+rc,180),(hw-rc,zlo+rc,270)):
        for k in range(5):
            a=math.radians(a0+22.5*k)
            pts.append((x,y+cy+rc*math.cos(a),cz+rc*math.sin(a)))
    return pts


# JT9D-7 outer lines (distance aft of the lip, radius): rounded inlet lip with a
# flat annulus for bed adhesion, fan cowl, fan-nozzle step, tapering core cowl,
# primary-nozzle step and exhaust plug. The first ring caps the fan-seat floor,
# 3.4 mm deep so the fan face sits in the shadow of the intake.
cowl_line=[(0,3.06),(.1,3.22),(.8,3.42),(2.2,3.53),(4.4,3.57),(6.0,3.55),(7.4,3.5),
           (8.4,3.42),(9.0,3.32),(9.6,3.18)]
core_line=[(9.6,2.56),(10.6,2.5),(11.6,2.42),(12.6,2.3),(13.6,2.14)]
nacelle_line=[(3.4,2.68),(.38,2.70),(.1,2.74),(0,2.84)]+cowl_line+core_line+ \
             [(13.6,1.5),(14.2,1.35),(15.0,1.08),(15.8,.72),(16.4,.32)]
for sign, side in ((-1,"L"),(1,"R")):
    wing=members["Wing_"+side]
    for label, y, lip, z, bottom in (("In",34.247,67.1,7.65,13.0),("Out",60.286,91.7,9.45,14.84)):
        y*=sign
        keyx = (92.4 if label=="In" else 113.2)
        x0,x1=lip+3.8,keyx+2.55

        def pylon_hw(xx):
            s=min(1,max(0,(xx-x0)/2.7))
            if xx>keyx+.3:
                return 1.05-.5*(min(xx,x1)-keyx-.3)/2.25
            return .2+.85*s*s*(3-2*s)
        if label=="Out":
            # Mounting fairing shaped to the pylon: a 0.35 mm rim outside the
            # 0.22 mm seat clearance, tapering aft of the pylon trailing edge.
            b0,rows=bottom,[]
            for i in range(41):
                xx=keyx-5+9.8*i/40
                zlo=b0-.66+1.06*max(0,(keyx-3.1-xx)/1.9,(xx-keyx-3.1)/1.7)
                hw=pylon_hw(xx)+.57 if xx<=x1 else \
                    pylon_hw(x1)+.57+(.6-pylon_hw(x1)-.57)*(xx-x1)/(keyx+4.8-x1)
                rows.append(rounded_section(xx,y,hw,min(zlo,b0+.28),b0+.4))
            union(wing,loft("Pylon mounting fairing",rows))
            bottom-=.65
        top=bottom+.18
        nac=radial("Nacelle",y,z,[(lip+t,r) for t,r in nacelle_line])
        ring=radial("Reverser seam",y,z,[(lip+6.06,3.9),(lip+6.54,3.9)])
        boolean(ring,radial("Seam floor",y,z,[(lip+6.0,3.24),(lip+6.6,3.24)]),'DIFFERENCE')
        boolean(nac,ring,'DIFFERENCE')
        trims=[(partition(nac,radial("Inlet lip",y,z,[(lip-.3,3.6),(lip+.75,3.6)])),3,"Inlet lip"),
               (partition(nac,radial("Fan exit",y,z,[(lip+9.3,3.0),(lip+9.62,3.0),(lip+9.62,2.62),
                                                      (lip+10.1,2.62)])),4,"Fan exhaust"),
               (None,4,"Primary nozzle"),(None,3,"Core cowl and plug")]
        nozzle=radial("Nozzle ring",y,z,[(lip+13.2,1.85),(lip+13.8,1.85)])
        boolean(nozzle,radial("Nozzle bore",y,z,[(lip+13.1,1.2),(lip+13.9,1.2)]),'DIFFERENCE')
        trims[2]=(partition(nac,nozzle),4,"Primary nozzle")
        trims[3]=(partition(nac,radial("Core",y,z,[(lip+10.05,2.7),(lip+13.72,2.7),
                                                   (lip+13.72,1.6),(lip+16.6,1.6)])),3,"Core cowl and plug")
        # Rounded pylon: rises from the cowl to the leading edge, follows the
        # lower skin 0.08 mm clear, and ends in the keyed wing seat.
        wt=tree(wing)
        samples=[y+d for d in (-1.05,-.5,0,.5,1.05)]
        surf=lambda xx:underside(wt,[xx],samples,z) or 99
        le=wing_at(y,1)
        z_le=surf(le+.3)-.08
        line=lambda xx:z+3.75+(z_le-z-3.75)*(xx-x0)/(le+.3-x0)
        def zhigh(xx):
            return max(top,surf(xx)-.08) if xx>=keyx-5.4 else min(line(xx),surf(xx)-.08)
        z_end=zhigh(x1)
        sections,tops=[],[]
        n=max(8,round((x1-x0)/.5))
        for i in range(n+1):
            xx=x0+(x1-x0)*i/n
            t=xx-lip
            if t<9.6:
                zlo=z+lerp(cowl_line,t)-.45
            elif t<13.6:
                zlo=z+lerp(core_line,t)-.3
            else:
                zlo=z+2.14-.3+(z_end-.45-(z+1.84))*(t-13.6)/(x1-lip-13.6)
            sections.append(rounded_section(xx,y,pylon_hw(xx),zlo,zhigh(xx)))
            tops.append((xx,zhigh(xx)))
        pylon=loft("Pylon",sections)
        for part,_,_ in trims:
            boolean(part,pylon,'DIFFERENCE',True)
        union(nac,pylon)
        # Mate on the flat lower wing land; the head projects into the wing.
        # A 45-degree front face keeps the head printable without supports.
        union(nac,panel("pylon key",[(keyx-1.8,bottom-.3),(keyx+1.8,bottom-.3),(keyx+1.8,bottom+1.42),
                                     (keyx-.56,bottom+1.42),(keyx-1.8,bottom+.18)],y-.87,y+.87))
        # Seat = the pylon's vertical insertion envelope, 0.22 mm clear each
        # side and 0.10 mm over the roof; the wing skin stays everywhere else.
        def pylon_top(xq):
            for (xa,za),(xb,zb) in zip(tops,tops[1:]):
                if xa<=xq<=xb:
                    return za+(zb-za)*(xq-xa)/(xb-xa)
            return -99
        seat=[]
        xs0=keyx-6.2
        for i in range(round((x1+.22-xs0)/.2)+1):
            xx=xs0+.2*i
            near=[xx+d for d in (-.22,-.11,0,.11,.22)]
            env=max(pylon_top(q) for q in near)
            hw=max(pylon_hw(min(max(q,x0),x1)) for q in near)+.22
            roof=env+.1 if env>surf(xx)-.05 else env
            seat.append(rounded_section(xx,y,hw,bottom-.85,max(roof,bottom-.5)))
        boolean(wing,loft("pylon seat",seat),'DIFFERENCE')
        boolean(wing,box("pylon mortise",keyx-2.02,keyx+2.02,y-1.09,y+1.09,bottom-.4,bottom+1.74),'DIFFERENCE')
        group=f"Engine_{side}_{label}"
        add(group,nac,1,"Cowl and pylon")
        for part,slot,feature in trims:
            add(group,part,slot,feature)
        joints.append(dict(part=group,host="Wing_"+side,axis=[0,0,-1],travel=2.7,
                           key=[3.6,1.74],opening=[4.04,2.18],depth=1.74,engage=1.42,
                           center=[keyx,y,bottom+.85]))
        # Separate fan insert printed blades-up: backed disc, twelve swept relief
        # vanes (six from the spinner, six outer half-span) 0.45 wide, 0.24 high
        # at the root rising to 0.48 at the tip, and an alloy spinner; pushes into
        # the intake against the seat floor.
        fan=radial("Fan disc",y,z,[(lip+2.9,2.48),(lip+3.25,2.48),(lip+3.4,2.33)])
        for i in range(12):
            a0=i*math.tau/12
            radii=[.8,1.05,1.4,1.75,2.1,2.4] if i%2==0 else [1.8,2.1,2.4]
            rows=[]
            for r in radii:
                a=a0+math.radians(6)*(r-1.05)/1.35
                h=.24+.24*max(0,r-1.05)/1.35
                da=.225/r
                rows.append([(xx,y+r*math.cos(a+s*da+tw),z+r*math.sin(a+s*da+tw))
                             for xx,tw in ((lip+3.0,0),(lip+2.9-h,.12/r)) for s in ((-1,1) if xx==lip+3.0 else (1,-1))])
            union(fan,loft("Fan blade",rows))
        spinner=radial("Spinner",y,z,[(lip+1.8,.1),(lip+1.92,.38),(lip+2.2,.66),(lip+2.6,.88),(lip+3.0,.98)])
        boolean(spinner,fan,'DIFFERENCE',True)
        add(group+"_Fan",fan,4,"Fan")
        add(group+"_Fan",spinner,3,"Spinner")
        joints.append(dict(part=group+"_Fan",host=group,axis=[-1,0,0],travel=4.0,key=[4.96,4.96],
                           opening=[5.36,5.36],depth=3.4,engage=.5,center=[lip+3.15,y,z],
                           round=True,floor_stop=True))
    add("Wing_"+side,wing,3)


def xpanel(name,yz,x0,x1):
    return loft(name,[[(x,y,z) for y,z in yz] for x in (x0,x1)])


def wheel(name,axle,yc,s,radius,profile):
    # Profile rows run from the inner face outward; the 270-degree vertex of
    # every tread ring is the tire contact on z=0.
    half=profile[-1][0]/2
    return loft(name,[[(axle+r*math.cos(a),yc+s*(w-half),radius+r*math.sin(a))
                       for a in (math.tau*i/40 for i in range(40))] for w,r in profile])


def coaxial(name,axle,zc,rows):
    # Solid of revolution about a spanwise (y) axis; rows are (y, radius).
    return loft(name,[[(axle+r*math.cos(a),yy,zc+r*math.sin(a))
                       for a in (math.tau*i/40 for i in range(40))] for yy,r in rows])


def tire_profiles(R,W,down_face):
    # Square-shouldered tread: face radius R-0.20, full radius 0.28 in from each
    # face. The face that points at the bed when the gear prints on its side
    # rises at 45 degrees from down_face instead, so no tire start hangs in air.
    shoulder=[(0,R-.2),(.06,R-.1),(.14,R-.04),(.28,R)]
    aft=[(W-w,r) for w,r in reversed(shoulder)]
    return shoulder+aft,[(0,down_face),(R-down_face,R)]+aft


tire_contacts=[]
hubs=[]
gear_wells=[]
gear_features=[]


def main_link(x):
    # Torque-link scissor: arms 0.6 mm wide perpendicular to each arm.
    return [(x+.3,5.0),(x+1.5,3.65),(x+.3,2.3),(x+.3,3.2),(x+.7,3.65),(x+.3,4.1)]


def nose_link(x):
    # At 1:353 a 0.55 mm arm closes the nose scissor, so it is a solid web.
    return [(x-.3,4.35),(x-1.3,3.7),(x-1.3,3.5),(x-.3,2.65)]


def gear_feature(group,feature,ys,row):
    # Feature-local G-code gate (paths.py): one row per 0.02 mm of aircraft y
    # (the gear's bed z), each with centreline samples and the feature
    # footprint in aircraft (x, z). Samples sit where only this feature's own
    # extrusion lies within the 0.25 mm coverage radius.
    rows=[]
    for yy in ys:
        samples,foot=row(yy)
        rows.append([round(yy,4),[[round(a,4),round(b,4)] for a,b in samples],
                     [[round(a,4),round(b,4)] for a,b in foot]])
    gear_features.append(dict(group=group,feature=feature,rows=rows))


def rows_between(y0,y1):
    n=int(round(abs(y1-y0)/.02))
    return [y0+(y1-y0)*k/n for k in range(n+1)]


def gear_seat(group,x,y,seat):
    boolean(body,box("Gear shoulder seat",x-1.8,x+1.8,y-1.44,y+1.44,seat-4.5,seat+.15),'DIFFERENCE')
    boolean(body,box("Gear socket",x-1.25,x+1.25,y-1.18,y+1.18,seat-4.5,seat+2.83),'DIFFERENCE')
    gear_wells.append((x,y,seat))
    joints.append(dict(part=group,host="Fuselage",axis=[0,0,-1],travel=5.5,key=[2.06,1.92],
                       opening=[2.50,2.36],depth=2.83,engage=2.5,center=[x,y,seat+1.1]))


def finish_gear(group,frame,wheelsets,door=None,light=None):
    # Wheelsets overlap the alloy frame (axles, beam, pivot) instead of sharing
    # Boolean faces with it: coincident cross-material faces left zero-width
    # slivers that stopped the slicer. The frame part is listed first and wins.
    for extra in (door,light):
        if extra:
            boolean(extra,frame,'DIFFERENCE',True)
    add(group,frame,3,"Gear leg")
    for ws in wheelsets:
        add(group,ws,4,"Tire")
    if door:
        add(group,door,1,"Gear door")
    if light:
        add(group,light,1,"Taxi light")


def main_gear(group,x,y,seat):
    # 747 four-wheel bogie at 1:353: round oleo and stepped piston, torque link,
    # side and drag braces, bogie beam and pivot, strut door on the outboard face.
    o=1 if y>0 else -1
    R,sp,outer=1.765,1.585,2.195
    inner=sp-(outer-sp)
    plain,downward=tire_profiles(R,1.22,1.25)
    dt=underside(tree(body),span(x-1.75,x+1.55,7),span(y+o*1.2,y+o*2.25,5))-.2
    y_in,y_out=sorted((y,y+o*1.3)),sorted((y+o*1.2,y+o*1.8))
    frame=box("Keyed oleo",x-1.03,x+1.03,y-.96,y+.96,seat-.6,seat+2.5)
    for part in (box("Seating shoulder",x-1.58,x+1.58,y-1.22,y+1.22,seat-.52,seat+.15),
                 cylinder("Oleo",(x,y,seat-.4),(x,y,4.7),.65),
                 cylinder("Oleo collar",(x,y,4.95),(x,y,4.55),.8),
                 cylinder("Piston",(x,y,4.8),(x,y,R+.3),.45,24),
                 cylinder("Bogie beam",(x-2.6,y,R),(x+2.6,y,R),.45,24),
                 cylinder("Bogie pivot",(x,y-.62,R),(x,y+.62,R),.55,24),
                 panel("Torque link",main_link(x),y-.32,y+.32),
                 box("Door web",x-.4,x+.4,*y_in,3.85,seat-.55),
                 box("Door web",x-.4,x+.4,*y_out,3.85,dt),
                 box("Door keel",x-.22,x+.22,*sorted((y,y+o*outer)),R+.2,4.0),
                 cylinder("Drag brace",(x-.25,y+o*1.36,4.85),(x-1.25,y+o*1.36,dt-.45),.41,20),
                 xpanel("Side brace",[(y,4.95),(y,seat-.45),(y-o*.9,seat-.45)],x-.25,x+.25),
                 cylinder("Side brace rod",(x,y-o*.9,seat-.45),(x,y,4.95),.4,20)):
        union(frame,part)
    wheelsets=[]
    for ax in (x-2.08,x+2.08):
        # Alloy axle into both hubs and a brake sleeve between the tires; the
        # sleeve flares at 45 degrees under the bed-facing tire face. The flare
        # starts just inside the sleeve so its rim never lies on the sleeve faces.
        union(frame,cylinder("Axle",(ax,y-2.05,R),(ax,y+2.05,R),.5,24))
        union(frame,cylinder("Brake sleeve",(ax,y-inner-.15,R),(ax,y+inner+.15,R),.8,40))
        union(frame,coaxial("Brake flare",ax,R,[(y-o*(inner-.49),.76),(y-o*inner,1.25)]))
        ws=wheel("Tire",ax,y-sp,-1,R,plain if o<0 else downward)
        union(ws,wheel("Tire",ax,y+sp,1,R,downward if o<0 else plain))
        for s in (-1,1):
            face=y+s*outer
            union(frame,partition(ws,cylinder("Hub",(ax,face-s*.3,R),(ax,face+s*.2,R),.95,32)))
            tire_contacts.append([group,ax,y+s*sp])
            hubs.append([group,ax,face-s*.15,R])
            if s==-o:
                union(frame,cylinder("Hubcap",(ax,face-s*.05,R),(ax,face+s*.12,R),.42,24))
        wheelsets.append(ws)
    door=panel("Gear door",[(x-1.7,4.05),(x-1.4,3.75),(x+1.2,3.75),(x+1.5,4.05),(x+1.5,dt),(x-1.7,dt)],
               *sorted((y+o*1.695,y+o*outer)))
    gear_seat(group,x,y,seat)
    finish_gear(group,frame,wheelsets,door)
    # Upper-arm centreline 0.3 inside the outer edge, clear of the piston and
    # at least 0.26 above the lower arm's footprint; the lower arm mirrors it.
    upper=[(x+.0765+1.2*t,4.8013-1.35*t) for t in (.56,.58,.6,.62,.64,.66)]
    links=rows_between(y-.28,y+.28)
    gear_feature(group,"Torque link upper arm",links,
                 lambda yy:(upper,[(x+.3,5.0),(x+1.5,3.65),(x+.7,3.65),(x+.3,4.1)]))
    gear_feature(group,"Torque link lower arm",links,
                 lambda yy:([(a,7.3-b) for a,b in upper],[(x+.3,2.3),(x+1.5,3.65),(x+.7,3.65),(x+.3,3.2)]))
    # Side brace: its web is buried in the oleo and rod, so the printed brace
    # is the 0.8 mm rod where it leaves the oleo; the rod's slice is an ellipse
    # along z of half-length L about the rod axis.
    h=seat-.45-4.95
    L=.4*math.hypot(.9,h)/.9
    def brace(yy):
        d=abs(yy-y)
        zc=4.95+h*d/.9
        zs=[zc-.7*L+k*.2 for k in range(int(1.4*L/.2)+1)]
        return ([(x,z) for z in zs if z<=seat-.95],
                [(x-.45,zc-L-.05),(x+.45,zc-L-.05),(x+.45,min(zc+L+.05,seat-.6)),(x-.45,min(zc+L+.05,seat-.6))])
    gear_feature(group,"Side brace",[y-o*d for d in rows_between(.68,.86)],brace)
    gear_feature(group,"Door keel",[y+o*d for d in rows_between(.7,2.12)],
                 lambda yy:([(x,2.3+.15*k) for k in range(9)],
                            [(x-.3,R+.15),(x+.3,R+.15),(x+.3,3.8),(x-.3,3.8)]))


def nose_gear(group,x,seat):
    R,sp,outer=1.645,1.295,1.87
    inner=sp-(outer-sp)
    plain,downward=tire_profiles(R,1.15,1.12)
    frame=box("Keyed oleo",x-1.03,x+1.03,-.96,.96,seat-.6,seat+2.5)
    for part in (box("Seating shoulder",x-1.58,x+1.58,-1.22,1.22,seat-.52,seat+.15),
                 cylinder("Oleo",(x,0,seat-.4),(x,0,4.3),.6),
                 cylinder("Steering collar",(x,0,5.85),(x,0,5.4),.78),
                 cylinder("Lower collar",(x,0,4.5),(x,0,4.15),.72),
                 cylinder("Piston",(x,0,4.4),(x,0,R),.42,24),
                 cylinder("Axle",(x,-1.70,R),(x,1.70,R),.42,24),
                 cylinder("Brake sleeve",(x,-inner-.15,R),(x,inner+.15,R),.7,40),
                 coaxial("Brake flare",x,R,[(inner-.46,.66),(inner,1.12)]),
                 panel("Torque link",nose_link(x),-.3,.3),
                 cylinder("Drag brace",(x-.2,0,5.0),(x-1.15,0,seat-.45),.41,20)):
        union(frame,part)
    # Prints on its port face: the starboard tire's inner face points at the bed.
    ws=wheel("Tire",x,-sp,-1,R,plain)
    union(ws,wheel("Tire",x,sp,1,R,downward))
    for s in (-1,1):
        union(frame,partition(ws,cylinder("Hub",(x,s*(outer-.3),R),(x,s*(outer+.2),R),.85,32)))
        tire_contacts.append([group,x,s*sp])
        hubs.append([group,x,s*(outer-.15),R])
    union(frame,cylinder("Hubcap",(x,outer-.05,R),(x,outer+.12,R),.38,24))
    light=box("Taxi light",x-1.25,x-.35,-.38,.38,4.55,5.0)
    gear_seat(group,x,0,seat)
    finish_gear(group,frame,[ws],light=light)
    # Both arm centrelines 0.275 inside the web's edges, clear of the piston.
    link=nose_link(x)
    links=rows_between(-.26,.26)
    gear_feature(group,"Torque link upper arm",links,
                 lambda yy:([(x-.15-t,4.1194-.65*t) for t in (.6,.65,.7,.75,.8)],link))
    gear_feature(group,"Torque link lower arm",links,
                 lambda yy:([(x-.1219-t,2.8596+.85*t) for t in (.62,.67,.72,.77,.82)],link))


nose_gear("Gear_Nose",21.935,8.1)
for sign, side in ((-1,"L"),(1,"R")):
    main_gear("Gear_"+side+"_Wing",88.2,sign*15.567,11.75)
    main_gear("Gear_"+side+"_Body",96.9,sign*5.435,7.9)

# One-legged display stand: the aircraft climbs out 15 deg nose-up with the
# gear still down. The stand is built in the post frame (z = world up, origin
# on the faired belly centreline, z 5.4) and posed into the aircraft frame. The pivot puts
# the deposited aircraft CG (x 94.7, z 16.0) on the post axis.
STAND_PITCH,STAND_H=15.0,75.0
STAND_PIVOT=Vector((97.6,0,5.4))
post_m=Matrix.Translation(STAND_PIVOT)@rotation("Y",-STAND_PITCH)
stand_info=None
if not draft:
    def posed(obj):
        obj.data.transform(post_m)
        obj.data.update()
        return obj

    def ring(z,rx,ry,n=64):
        return [(rx*math.cos(a),ry*math.sin(a),z) for a in (math.tau*j/n for j in range(n))]

    def rect(z,hx,hy):
        return [(-hx,-hy,z),(hx,-hy,z),(hx,hy,z),(-hx,hy,z)]

    H=STAND_H
    stand=posed(loft("Stand base",[ring(-H-4.5,49.2,43.2),ring(-H-4.2,50,44),ring(-H-1.6,50,44),
                                   ring(-H-.6,49.3,43.3),ring(-H,48.2,42.2)]))
    # Tapered post; the neck stays at r 2.25 from below the tires up to the belly
    # so it passes between the body-gear bogies (inner hubs at |y| 3.04).
    union(stand,posed(loft("Post",[ring(z,r,r,48) for z,r in
                                   ((-H-.4,9.5),(-H+.6,7.4),(-H+2,5.9),(-H+4,5.0),
                                    (-9,2.6),(-7.5,2.25),(1,2.25))])))
    boolean(stand,box("Neck clearance",85,110,-6,6,4.75,14),'DIFFERENCE')
    union(stand,posed(loft("Stand peg",[rect(-1.5,1.6,1.2),rect(6.6,1.6,1.2),rect(7.0,1.3,.9)])))
    # Keyed socket on the belly centreline, half in each fuselage half; the
    # peg top bears on its ceiling (floor stop), the lead-in centres the peg.
    boolean(body,posed(loft("Stand socket",[rect(-3,2.6,2.2),rect(.6,1.8,1.4),rect(7.0,1.8,1.4)])),'DIFFERENCE')
    up=post_m.to_3x3()@Vector((0,0,1))
    stand_probes=[[round(c,4) for c in post_m@Vector((u*1.76,v*1.36,z))] for z in (1.5,3.5,5.5)
                  for u,v in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1))]
    joints.append(dict(part="Stand",host="Fuselage",axis=[round(-c,6) for c in up],travel=12,
                       key=[3.2,2.4],opening=[3.6,2.8],depth=7.0,engage=7.0,floor_stop=True,
                       center=[round(c,4) for c in post_m@Vector((0,0,3.5))],probes=stand_probes,slice_axis="x",
                       slice_dir=[round(c,6) for c in post_m.to_3x3()@Vector((1,0,0))]))
    stand_info=dict(pitch_deg=STAND_PITCH,pivot=list(STAND_PIVOT),height_mm=H,base_semi_axes_mm=[50,44],
                    base_bottom_mm=-H-4.5,neck_radius_mm=2.25)
    add("Stand",stand,4)

@functools.lru_cache(maxsize=None)
def skin_params(x):
    return tuple(surface_at(stations,x,i) for i in range(1,5))


def skin(x,phi):
    # Point on the fuselage loft at section angle phi (0 = starboard, pi/2 = crown),
    # outward frame normal and arc-length rate d|P|/dphi.
    w,bot,crown,hump=skin_params(round(x,5))
    R=(crown-bot)/2
    s,c=math.sin(phi),math.cos(phi)
    dz=R*c+4*hump*max(0,s)**3*c
    return Vector((x,w*c,(bot+crown)/2+R*s+hump*max(0,s)**4)),Vector((0,dz,w*s)).normalized(),math.hypot(w*s,dz)


def skin_phi(x,z):
    lo,hi=-math.pi/2,math.pi/2
    for _ in range(40):
        m=(lo+hi)/2
        lo,hi=(m,hi) if skin(x,m)[0].z<z else (lo,m)
    return (lo+hi)/2


def skin_at(x,z_ref,arc,sign):
    # Walk an arc length up (+) or down (-) the frame from height z_ref.
    phi=skin_phi(x,z_ref)
    step=.004 if arc>0 else -.004
    done=0
    while True:
        d=skin(x,phi)[2]*abs(step)
        if done+d>=abs(arc):
            phi+=step*(abs(arc)-done)/d
            break
        done+=d
        phi+=step
    return skin(x,phi if sign>0 else math.pi-phi)[:2]


def rounded_outline(hx,hs,r,step=.25):
    corners=[(hx-r,hs-r,0),(r-hx,hs-r,90),(r-hx,r-hs,180),(hx-r,r-hs,270)]
    pts=[]
    for i,(cx,cy,a0) in enumerate(corners):
        pts.extend((cx+r*math.cos(math.radians(a0+15*k)),cy+r*math.sin(math.radians(a0+15*k))) for k in range(7))
        nx,ny,na=corners[(i+1)%4]
        p0=pts[-1]
        p1=(nx+r*math.cos(math.radians(na)),ny+r*math.sin(math.radians(na)))
        n=max(1,math.ceil(math.dist(p0,p1)/step))
        pts.extend((p0[0]+(p1[0]-p0[0])*j/n,p0[1]+(p1[1]-p0[1])*j/n) for j in range(1,n))
    return pts


passenger_doors=(26.9,53.2,86.6,115.3,156.1)
window_sites={}
if not draft:
    cover=tree(body)

    def covered(p,n):
        # Skin points buried by the wing root or belly fairing are skipped.
        q=p+n*.05
        loc,normal,_,_=cover.find_nearest(q)
        return loc is not None and (q-loc).dot(normal)<0

    def engrave(name,pts,closed=True):
        # pts: (point, normal) along an outline; buried runs are dropped.
        flags=[covered(p,n) for p,n in pts]
        if closed and not any(flags):
            runs=[pts]
        else:
            if closed:
                k=flags.index(True)
                pts,flags=pts[k:]+pts[:k],flags[k:]+flags[:k]
            runs,cur=[],[]
            for item,flag in zip(pts+[None],flags+[True]):
                if flag:
                    if len(cur)>2:
                        runs.append(cur)
                    cur=[]
                else:
                    cur.append(item)
            closed=False
        for run in runs:
            p,n=zip(*run)
            boolean(body,shells(name,[(groove_rings(list(p),list(n),[.3]*len(p),closed=closed,
                                                     log=(name,"Fuselage")),closed)]),'DIFFERENCE')
        return len(runs)

    # Door outlines (Boeing D6-58326 stations, 1.19 x 1.93 m passenger doors with
    # sills on the cabin floor; RH lower cargo and bulk doors) engraved 0.3 mm.
    doors=[(x,13,2.73,1.445,2.49,.36,s) for x in passenger_doors for s in (-1,1)]
    doors+=[(37.8,12.4,-2.45,3.495,2.21,.4,1),(127.6,12.4,-2.45,3.495,2.21,.4,1),
            (137.8,12.4,-1.7,1.36,1.46,.35,1)]
    def arc_between(x,z0,z1,n=200):
        p0,p1=skin_phi(x,z0),skin_phi(x,z1)
        return sum(skin(x,p0+(p1-p0)*(i+.5)/n)[2] for i in range(n))*(p1-p0)/n
    # RH upper-deck door and the port main-deck cargo door of the conversion,
    # engraved like the passenger doors (their 0.36-0.57 mm inlaid frames were
    # below the 0.7 mm inlay minimum). Centrelines of the former frames.
    hu=arc_between(22.4,23.88,27.02)/2
    hc=arc_between(137.5,14.95,22.3)/2
    doors=[("Door outline",*d) for d in doors]
    doors+=[("Upper deck door outline",22.4,23.88,hu,.82,hu,.3,1),
            ("Cargo door outline",137.5,14.95,hc,5.55,hc,.6,-1)]
    door_runs=[]
    for name,xc,z_ref,v0,hx,hs,r,s in doors:
        door_runs.append(engrave(name,[skin_at(xc+u,z_ref,v0+v,s) for u,v in rounded_outline(hx,hs,r)]))
    # Radome seam and tail-cone joint (open across the fin root).
    engrave("Radome seam",[skin(4.2,math.tau*i/180)[:2] for i in range(180)])
    engrave("Tail cone joint",[skin(189.5,math.radians(130+280*i/140))[:2] for i in range(141)],False)
    # Main-deck windows at the 20 in frame pitch on a constant cabin datum in
    # the dark band, with gaps at doors, the port cargo door and the wing root.
    for sign,side in ((-1,"L"),(1,"R")):
        sites=[]
        for k in range(99):
            x=18+1.44*k
            if x>160 or any(abs(x-d)<2.46 for d in passenger_doors) or (sign<0 and 131.3<x<143.7):
                continue
            bot,crown=skin_params(round(x,5))[1:3]
            zc=max(16.25,bot+.5435*(crown-bot)-.1)
            pts=[skin_at(x+u,zc,v,sign) for u,v in rounded_outline(.375,.525,.25)]
            if not any(covered(p,n) for p,n in pts):
                sites.append((x,[p for p,_ in pts],skin_at(x,zc,1e-4,sign)))
        window_sites[side]=sites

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
            # Extrude along the side axis: a surface-normal offset tilts forward on the
            # nose and eats the porcelain mullions between neighbouring panes.
            normal=Vector((0,sign,0))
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


def nose_point(x,phi):
    w,bottom,crown,hump=[surface_at(stations,x,i) for i in range(1,5)]
    return w*math.cos(phi),(bottom+crown)/2+(crown-bottom)/2*math.sin(phi)+hump*max(0,math.sin(phi))**4


def line_crossing(phi,line,lo=3.,hi=16.):
    # x where the surface meridian at angle phi meets a straight z(x) glazing line.
    for _ in range(50):
        m=(lo+hi)/2
        lo,hi=(m,hi) if nose_point(m,phi)[1]<line(m) else (lo,m)
    return (lo+hi)/2


def line_phi(line,test):
    lo,hi=math.radians(30),math.radians(89.9)
    for _ in range(50):
        m=(lo+hi)/2
        lo,hi=(m,hi) if test(m,line_crossing(m,line)) else (lo,m)
    return (lo+hi)/2


def grid_slab(name,outer,inner,nu,nv):
    stride=nu+1
    faces=[]
    for j in range(nv):
        for i in range(nu):
            a=j*stride+i
            faces.append((a,a+1,a+stride+1,a+stride))
            faces.append((len(outer)+a,len(outer)+a+stride,
                          len(outer)+a+stride+1,len(outer)+a+1))
    perimeter=list(range(nu+1))
    perimeter.extend(j*stride+nu for j in range(1,nv+1))
    perimeter.extend(nv*stride+i for i in range(nu-1,-1,-1))
    perimeter.extend(j*stride for j in range(nv-1,0,-1))
    for k,a in enumerate(perimeter):
        b=perimeter[(k+1)%len(perimeter)]
        faces.append((a,b,len(outer)+b,len(outer)+a))
    return mesh(name,outer+inner,faces)


def windshield(name,sign,sill,head,x_aft,post=.32,depth=.8):
    # The No. 1 windshield wraps from the centre post over the nose shoulder to
    # its aft post, bounded by straight sill and head lines as on the aircraft.
    ends=[]
    for line in (sill,head):
        inner=line_phi(line,lambda phi,x:nose_point(x,phi)[0]>post)
        aft=line_phi(line,lambda phi,x:x>x_aft)
        ends.append((inner,aft,line))
    nu,nv=20,6
    outer,inner_pts=[],[]
    for j in range(nv+1):
        v=j/nv
        for i in range(nu+1):
            u=i/nu
            (s0,s1,sl),(h0,h1,hl)=ends
            ps,ph=s0+(s1-s0)*u,h0+(h1-h0)*u
            xs_,xh_=line_crossing(ps,sl),line_crossing(ph,hl)
            if i==nu:
                xs_=xh_=x_aft
            if i==0:
                ys_,yh_=post,post
            else:
                ys_,yh_=nose_point(xs_,ps)[0],nose_point(xh_,ph)[0]
            x=xs_+(xh_-xs_)*v
            y=(ys_+(yh_-ys_)*v)*sign
            p=upper_surface_point(x,y)
            ty=upper_surface_point(x,y+.02)-upper_surface_point(x,y-.02)
            normal=Vector((0,-ty.z,ty.y)).normalized()
            if normal.z<0:
                normal.negate()
            outer.append(p+normal*.12)
            inner_pts.append(p-normal*depth)
    return grid_slab(name,outer,inner_pts,nu,nv)


def upper_surface_patch(name,depth=.65):
    # Dark anti-glare panel directly beneath the windshields, 0.65 mm ahead of the
    # sill so a porcelain frame separates them, deepest on the centreline.
    sill=lambda x:22.45+.17*(x-10.4)
    edge=[]
    for k in range(41):
        phi=math.radians(70+20*k/40)
        x=line_crossing(phi,sill)
        edge.append((nose_point(x,phi)[0],x))
    edge.sort()
    def sill_x(y):
        y=abs(y)
        for (y0,x0),(y1,x1) in zip(edge,edge[1:]):
            if y0<=y<=y1:
                return x0+(x1-x0)*(y-y0)/(y1-y0)
        return edge[0][1] if y<edge[0][0] else edge[-1][1]
    half=2.2
    steps_x,steps_y=12,32
    outer,inner=[],[]
    for j in range(steps_y+1):
        y=-half+2*half*j/steps_y
        s=abs(y)/half
        q=s*s*(3-2*s)
        aft=sill_x(y)-.65
        front=aft-(3.0-2.2*q)
        for i in range(steps_x+1):
            x=front+(aft-front)*i/steps_x
            p=upper_surface_point(x,y)
            tx=upper_surface_point(x+.02,y)-upper_surface_point(x-.02,y)
            ty=upper_surface_point(x,y+.02)-upper_surface_point(x,y-.02)
            normal=tx.cross(ty)
            normal.x=0
            normal.normalize()
            if normal.z<0:
                normal.negate()
            outer.append(p+normal*.45)
            inner.append(p-normal*depth)
    return grid_slab(name,outer,inner,steps_x,steps_y)


anti_glare_form=upper_surface_patch("Anti-glare panel")


def export_mesh(obj,path,transform=I):
    import struct
    # A triangulation diagonal on a cut face can coincide with an existing
    # edge of the adjacent face. Keep only a closed triangulation.
    for tol,method in ((0,'BEAUTY'),(0,'EAR_CLIP'),(.008,'BEAUTY'),(.008,'EAR_CLIP')):
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(transform @ obj.matrix_world)
        # Coincident partition boundaries can leave zero-thickness flaps: twin
        # faces with identical vertices and opposite winding. Remove both.
        seen={}
        for f in bm.faces:
            seen.setdefault(frozenset(v.index for v in f.verts),[]).append(f)
        twins=[f for fs in seen.values() if len(fs)>1 for f in fs]
        if twins:
            bmesh.ops.delete(bm,geom=twins,context='FACES')
            bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
        if tol:
            bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=tol)
        bmesh.ops.triangulate(bm,faces=list(bm.faces),ngon_method=method)
        # Two closed shells that touch along one edge (four faces on it) are valid
        # solids; separate them there instead of rejecting the part.
        pinch=[e for e in bm.edges if len(e.link_faces)==4]
        if pinch:
            bmesh.ops.split_edges(bm,edges=pinch)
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
    sign=-1 if side=="L" else 1
    # Dark liners make the open gear wells read as wells around each socket.
    for x,y,seat in gear_wells:
        if y==0 or (y<0)==(side=="L"):
            add(group,partition(obj,box("Gear well",x-2.3,x+2.3,y-1.9,y+1.9,seat-3,seat+.45)),4,"Gear well")
    if not draft:
        # Wing-root landing lights in the leading edge.
        for yy in (12,14):
            le=rows_at(root_data,yy,1)
            zl=rows_at(root_data,yy,3)+.34*rows_at(root_data,yy,4)
            add(group,partition(obj,cylinder("Landing light",(le-.3,sign*yy,zl),(le+1.0,sign*yy,zl),.45,24)),
                1,"Landing light")
    core=partition(obj,clone(paint_form))
    add(group,obj,3)
    obj=core
    if not draft:
        y0,y1=sorted((.38*sign,12*sign))
        # Registered on the N473EV photographs: one straight sill and one straight
        # head line, three panes per side separated by porcelain posts; the first
        # wraps across the nose to the centre post as in the film's head-on view.
        sill=lambda x:22.45+.17*(x-10.4)
        head=lambda x:23.3+.378*(x-11.3)
        add(group,partition(obj,windshield("Flight deck glazing",sign,sill,
                                           lambda x:23.83+.25*(x-12.7),12.7)),4,"Flight deck glazing")
        panes=[[(13.25,sill(13.25)),(13.25,head(13.25)),(14.5,head(14.5)),(14.5,sill(14.5))],
               [(15.05,sill(15.05)),(15.05,head(15.05)),(15.65,head(15.65)),(15.9,sill(15.9))]]
        for pane in panes:
            add(group,partition(obj,surface_window("Flight deck glazing",pane,sign)),4,"Flight deck glazing")
        for x in (31.2,35.5,39.8):
            aperture=[(x-.3,24.8),(x+.3,24.8),(x+.43,24.93),(x+.43,25.72),
                      (x+.3,25.85),(x-.3,25.85),(x-.43,25.72),(x-.43,24.93)]
            add(group,partition(obj,panel("Upper deck light",aperture,y0,y1)),4,"Upper deck light")
        # Text-free curved return (film still f5): a 0.7 mm bowl that dips beneath
        # the stripes and curls back up; cut first so it stays continuous.
        arc=[]
        for r,rng in ((4.9,range(0,25)),(4.2,range(24,-1,-1))):
            for k in rng:
                a=math.radians(195+150*k/24)
                arc.append((175.45+r*math.cos(a),32.9+r*math.sin(a)))
        ring=panel("Fin ring",arc,*sorted((.37*sign,8.1*sign)))
        boolean(ring,box("Fin ring clip",160,190,-10,10,0,27.5),'DIFFERENCE')
        add(group,partition(obj,ring),4,"Fin ring")
        # Text-free approximation of the four diagonal fin stripes, parallel to the leading edge.
        d=Vector((28.4,22.3)).normalized()
        n=Vector((d.y,-d.x))
        for o0,o1,slot in ((6.0,7.1,4),(7.6,8.5,2),(9.0,10.1,4),(10.6,11.5,2)):
            quad=[]
            for o,zz in ((o0,27.5),(o0,56),(o1,56),(o1,27.5)):
                p=Vector((162,32))+n*o
                p=p+d*((zz-p.y)/d.y)
                quad.append((p.x,zz))
            ys=sorted((.3*sign,8*sign))
            add(group,partition(obj,panel("Fin stripe",quad,*ys)),slot,"Fin stripe")
        add(group,partition(obj,clone(anti_glare_form)),4,"Anti-glare panel")
        # Main-deck window row: one light alloy inlay per window, 0.8 mm deep.
        cutter=shells("Cabin windows",[([[p-n*.8 for p in pts],[p+n*.12 for p in pts]],False)
                                       for _,pts,(_,n) in window_sites[side]])
        add(group,partition(obj,cutter),3,"Cabin windows")
        # Soot-dark APU exhaust at the tail-cone tip.
        add(group,partition(obj,box("APU exhaust",193.6,197,-3,3,15,22)),4,"APU exhaust")
    # Bands keep fixed fractions of the local section depth, so they converge on
    # the radome and tail cone as on the aircraft; the belly stays white.
    # Explicit levels carry every band across the radome (film head-on view) and
    # blend into the fractions by x=6; rows sit between fuselage rings.
    def band(name,f0,f1,tail,nose):
        rows=[(-1,*nose)]
        for x in [(a+b)/2 for a,b in zip(xs,xs[1:]) if a<188]:
            bot,crown=surface_at(stations,x,2),surface_at(stations,x,3)
            t=max(0,min(1,(x-1)/5))
            rows.append((x,*(n+(bot+f*(crown-bot)-n)*t for n,f in zip(nose,(f0,f1)))))
        rows+=[(189,*tail),(205,*tail)]
        return loft(name,[[(x,-90,z0),(x,90,z0),(x,90,z1),(x,-90,z1)] for x,z0,z1 in rows])
    # Each later cutter reaches into the band already removed below it; a shared
    # boundary would leave a zero-thickness sheet in the porcelain.
    for slab,slot,feature in ((band("Lower green band",.34,.457,(18.3,18.95),(14.5,15.65)),2,"Lower green band"),
                              (band("White cheatline",.43,.492,(18.75,19.2),(15.45,16.4)),1,"White cheatline"),
                              (band("Dark upper band",.465,.622,(19.0,19.9),(16.2,18.1)),4,"Dark upper band")):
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
    elif group.endswith("_Canoes"):
        # Canoe tops on the bed: the lower wing land rotated level, then flipped.
        rot=rotation("X",184.04 if "_L_" in group else 175.96)
    elif group.startswith("Wing"):
        rot=rotation("X",4.04 if group.endswith("L") else -4.04)
    elif group.startswith("Gear"):
        # The outboard tire faces and strut door lie on the bed.
        rot=rotation("X",-90 if group.startswith("Gear_R") else 90)
    elif group.endswith("_Fan"):
        rot=rotation("Y",90)
    elif group.startswith("Engine"):
        rot=rotation("Y",-90)
    elif group=="Stand":
        # Base flat on the bed; the post and peg print vertically.
        rot=rotation("Y",STAND_PITCH)
    else:
        rot=I
    layout[group]=[list(row) for row in rot]
(out/"geometry.json").write_text(json.dumps(dict(colors=colors,parts=stats,joints=joints,rotations=layout,
                                                tire_contacts=tire_contacts,stand=stand_info,grooves=groove_log,
                                                gear_features=gear_features,
                                                hubs=hubs,windows={s:[[round(c,4) for c in (*c_,*n_)] for _,_,(c_,n_) in w]
                                                         for s,w in window_sites.items()}),
                                           indent=2)+"\n")
scene.world=bpy.data.worlds.new("Studio")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Boeing747.blend"))
print("AIRFRAME:",len(groups),"assemblies;",len(joints),"joints")
