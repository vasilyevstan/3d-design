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
nose_lugs = "--no-nose-lugs" not in args[1:]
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
            (23,8.65,7.8,24.2,3.30),(32,9.05,7.15,24.65,3.00),(46,9.1985,6.55,24.8,2.25),
            (54,9.1985,6.25,24.8,1.60),(62,9.1985,6.05,24.8,.80),(69,9.1985,6,24.8,0),
            (121,9.1985,6,24.8,0),(139,9.05,6.8,24.8,0),(153,8.2,8.55,24.6,0),
            (169,5.85,11.8,24.15,0),(183,2.95,15.15,23.1,0),(191,1.35,17.5,21.5,0),
            (194.25,.4,19.1,20.25,0)]


# Classic short upper deck: crown 27.69 at x 28.7, 2.89 above the main crown
# (r1 side photo, Boeing D6-58326 A-H). Hump weight sin^HUMP_N: 1.5 gives the
# round head-on dome of the film still; keel and breadth are unchanged.
HUMP_N = 1.5


TIP_X = 2.0


def _tip_curve(f05, f2, m2):
    # P = f^2 as a cubic on [0, TIP_X] with P(0)=0: the radome closes as a smooth
    # dome (f ~ sqrt(2Rx), surface normal straight ahead at the tip) instead of a
    # flat 0.24 mm cap. P keeps the x 0.5 breadth and is C1 at the x 2 station.
    h, t = TIP_X, .5/TIP_X
    h01, h10, h11 = -2*t**3+3*t*t, t**3-2*t*t+t, t**3-t*t
    P1, M1 = f2*f2, 2*f2*m2
    M0 = (f05*f05-h01*P1-h11*h*M1)/(h10*h)
    return lambda x: max(0., (lambda t: (t**3-2*t*t+t)*h*M0+(-2*t**3+3*t*t)*P1+(t**3-t*t)*h*M1)(x/h))**.5


def _tip_curves():
    d = lambda i: (surface_at(stations, TIP_X+1e-4, i)-surface_at(stations, TIP_X-1e-4, i))/2e-4
    half = lambda x: (surface_at(stations, x, 3)-surface_at(stations, x, 2))/2
    return (_tip_curve(surface_at(stations, .5, 1), surface_at(stations, TIP_X, 1), d(1)),
            _tip_curve(half(.5), half(TIP_X), (d(3)-d(2))/2))


TIP_W, TIP_H = _tip_curves()


def profile(x):
    # Half breadth, lower contour, crown, upper-deck crown at station x.
    w, bottom, crown, hump = [surface_at(stations, x, i) for i in range(1,5)]
    if x < TIP_X:
        mid, hh = (bottom+crown)/2, TIP_H(x)
        w, bottom, crown = TIP_W(x), mid-hh, mid+hh
    return w, bottom, crown, hump


def section(x):
    w, bottom, crown, hump = profile(x)
    return [(x, w*math.cos(a), (bottom+crown)/2+(crown-bottom)/2*math.sin(a)+hump*max(0,math.sin(a))**HUMP_N)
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


# Rings: quadratic spacing on the dome (equal steps along sqrt x), 0.5 mm to the
# windshield, then at most 1.5 mm; the tip is a single pole vertex.
xs = [TIP_X*(k/14)**2 for k in range(15)]
for a,b in zip(stations,stations[1:]):
    if b[0]<=TIP_X:
        continue
    a0=max(a[0],TIP_X)
    n=max(1,math.ceil((b[0]-a0)/(.5 if b[0]<=10 else 1.5)))
    xs.extend(a0+(b[0]-a0)*i/n for i in range(1,n+1))
_rings=[section(x) for x in xs[1:]]
_n=len(_rings[0])
body = mesh("Shell", [section(0)[0]]+[v for r in _rings for v in r],
            [(0,1+(j+1)%_n,1+j) for j in range(_n)]+
            [(1+k*_n+j,1+k*_n+(j+1)%_n,1+(k+1)*_n+(j+1)%_n,1+(k+1)*_n+j)
             for k in range(len(_rings)-1) for j in range(_n)]+
            [tuple(1+(len(_rings)-1)*_n+j for j in range(_n))])


def tip_metrics():
    # Worst gap between each nose quad's centre and the analytic skin (nearest of
    # a fine local sample), x 0-6; and the largest normal turn between
    # neighbouring rings along the keel-to-crown meridians (a crease or pole).
    worst=0.
    for xa,xb in zip(xs,xs[1:]):
        if xa>=6:
            break
        sx=[xa+(xb-xa)*i/10 for i in range(11)]
        prof=[profile(x) for x in sx]
        A,B=section(xa),section(xb)
        for j in range(0,37):
            m=sum((Vector(p) for p in (A[j],A[(j+1)%72],B[j],B[(j+1)%72])),Vector())/4
            best=1e9
            for x,(w,lo,cr,hu) in zip(sx,prof):
                for k in range(11):
                    a=math.tau*(j+k/10)/72
                    p=(x,w*math.cos(a),(lo+cr)/2+(cr-lo)/2*math.sin(a)+hu*max(0,math.sin(a))**HUMP_N)
                    best=min(best,(m-Vector(p)).length)
            worst=max(worst,best)
    turn=0.
    for j in range(0,72,6):
        pts=[Vector(section(0)[0])]+[Vector(section(x)[j]) for x in xs[1:] if x<=6]
        segs=[(b-a).normalized() for a,b in zip(pts,pts[1:])]
        turn=max(turn,max(math.degrees(a.angle(b)) for a,b in zip(segs,segs[1:])))
    return worst,turn


_dev,_turn=tip_metrics()
print(f"TIP: dome R plan {TIP_W(.01)**2/.02:.2f} profile {TIP_H(.01)**2/.02:.2f}; rings to x6 "
      f"{sum(x<=6 for x in xs)}; max chord deviation x0-6 {_dev:.4f}; max meridian turn {_turn:.1f} deg")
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


def recess(objs,p,d):
    # Depth of a recess below a face: first hit of a ray started 0.1 outside it.
    p,d=Vector(p),Vector(d)
    hits=[h for h in (tree(o).ray_cast(p,d)[0] for o in objs) if h]
    return min((h-p).length for h in hits)-.1 if hits else 0.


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
    # side and drag braces, bogie beam and pivot. The bay between the tyres is
    # open (N473EV img4, Korean img2): the body gear has a small high strut
    # door, the wing gear a large forward door with a raked aft edge that shows
    # the strut, piston and torque link aft of it; each door sits on the
    # outboard face, carried by two webs.
    o=1 if y>0 else -1
    wing=seat>10
    R,sp,outer=1.765,1.585,2.195
    inner=sp-(outer-sp)
    plain,downward=tire_profiles(R,1.22,1.25)
    if wing:
        dt=underside(tree(body),span(x-3.85,x+.20,9),span(y+o*1.2,y+o*2.25,5))-.2
        # The outer web's aft corners sit 0.05 forward of the raked door edge.
        edge=lambda xo:4.30+(xo+1.35)*(dt-4.30)/1.50
        webs=(box("Door web",x-.65,x-.05,*sorted((y,y+o*1.3)),4.35,seat-.55),
              panel("Door web",[(x-.65,edge(-.65)),(x-.05,edge(-.05)),(x-.05,dt),(x-.65,dt)],
                    *sorted((y+o*1.2,y+o*1.90))))
        outline=[(x-3.85,4.00),(x-1.30,4.30),(x+.20,dt),(x-3.50,dt)]
    else:
        dt=underside(tree(body),span(x-1.42,x+1.71,7),span(y+o*1.2,y+o*2.25,5))-.2
        webs=(box("Door web",x-.4,x+.4,*sorted((y,y+o*1.3)),dt-1.35,seat-.55),
              box("Door web",x-.4,x+.4,*sorted((y+o*1.2,y+o*1.90)),dt-1.35,dt))
        outline=[(x-1.42,dt-1.40),(x+1.71,dt-1.40),(x+1.71,dt),(x-1.42,dt)]
    frame=box("Keyed oleo",x-1.03,x+1.03,y-.96,y+.96,seat-.6,seat+2.5)
    for part in (box("Seating shoulder",x-1.58,x+1.58,y-1.22,y+1.22,seat-.52,seat+.15),
                 cylinder("Oleo",(x,y,seat-.4),(x,y,4.7),.65),
                 cylinder("Oleo collar",(x,y,4.95),(x,y,4.55),.8),
                 cylinder("Piston",(x,y,4.8),(x,y,R+.3),.45,24),
                 cylinder("Bogie beam",(x-2.6,y,R),(x+2.6,y,R),.45,24),
                 cylinder("Bogie pivot",(x,y-.62,R),(x,y+.62,R),.55,24),
                 panel("Torque link",main_link(x),y-.32,y+.32),
                 cylinder("Drag brace",(x-.25,y+o*1.36,4.85),(x-1.25,y+o*1.36,dt-.45),.41,20),
                 xpanel("Side brace",[(y,4.95),(y,seat-.45),(y-o*.9,seat-.45)],x-.25,x+.25),
                 cylinder("Side brace rod",(x,y-o*.9,seat-.45),(x,y,4.95),.4,20))+webs:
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
            else:
                # Bed face: an alloy ring around a 45-degree recessed cone.
                cone=coaxial("Hub cone",ax,R,[(face-s*.32,.13),(face,.45),(face+s*.05,.50)])
                boolean(frame,cone,'DIFFERENCE',True)
                boolean(ws,cone,'DIFFERENCE')
        wheelsets.append(ws)
    # Torque-link knee pin boss on the scissor apex, standing inboard of the
    # web; its 45-degree base lets it grow bed-up when the gear prints on its
    # outboard face.
    kx=x+1.12
    boss=loft("Torque link pin boss",[[(kx+r*math.cos(a),y-o*d,3.65+r*math.sin(a))
                                        for a in (math.tau*i/24 for i in range(24))]
                                       for d,r in ((.26,.25),(.46,.45),(.72,.45))])
    bt=tree(boss)
    gap=min(min((bt.find_nearest(v.co)[1] for v in ws.data.vertices),default=9) for ws in wheelsets)
    gap=min(gap,min(min(t.find_nearest(v.co)[1] for v in boss.data.vertices) for t in map(tree,wheelsets)))
    if gap<.25:
        raise ValueError(f"{group} pin boss is {gap:.3f} from a tyre (< 0.25)")
    union(frame,boss)
    door=panel("Gear door",outline,*sorted((y+o*1.695,y+o*outer)))
    gear_seat(group,x,y,seat)
    for ax,ws in zip((x-2.08,x+2.08),wheelsets):
        if recess((frame,ws),(ax,y+o*(outer+.1),R),(0,-o,0))<.30:
            raise ValueError(f"{group} hub cone at x {ax:.2f} is shallower than 0.30")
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
    gear_feature(group,"Torque link pin boss",[y-o*d for d in rows_between(.33,.71)],
                 lambda yy:([(kx+.24*math.cos(a),3.65+.24*math.sin(a)) for a in (math.tau*i/8 for i in range(8))],
                            [(x+.62,3.15),(x+1.62,3.15),(x+1.62,4.15),(x+.62,4.15)]))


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
    # Bed (port) face: an alloy ring around a 45-degree recessed cone.
    cone=coaxial("Hub cone",x,R,[(-(outer-.25),.10),(-outer,.35),(-(outer+.05),.40)])
    boolean(frame,cone,'DIFFERENCE',True)
    boolean(ws,cone,'DIFFERENCE')
    light=box("Taxi light",x-1.25,x-.35,-.38,.38,4.55,5.0)
    if nose_lugs:
        # Steering-collar lugs: rounded vertical edges, roots in the collar and
        # oleo, 0.45 above the taxi light; the port lug is plate-supported.
        def lug(y0,y1,rc=.15):
            pts=[]
            for cx,cy,a0 in ((x+.45-rc,y0+rc,-90),(x+.45-rc,y1-rc,0),(x-.45+rc,y1-rc,90),(x-.45+rc,y0+rc,180)):
                pts.extend((cx+rc*math.cos(math.radians(a0+15*k)),cy+rc*math.sin(math.radians(a0+15*k))) for k in range(7))
            return loft("Steering lug",[[(a,b,z) for a,b in pts] for z in (5.45,6.05)])
        for y0,y1 in ((.40,1.34),(-1.34,-.40)):
            union(frame,lug(y0,y1))
    gear_seat(group,x,0,seat)
    if recess((frame,ws),(x,-(outer+.1),R),(0,1,0))<.22:
        raise ValueError(f"{group} hub cone is shallower than 0.22")
    finish_gear(group,frame,[ws],light=light)
    # Both arm centrelines 0.275 inside the web's edges, clear of the piston.
    link=nose_link(x)
    links=rows_between(-.26,.26)
    gear_feature(group,"Torque link upper arm",links,
                 lambda yy:([(x-.15-t,4.1194-.65*t) for t in (.6,.65,.7,.75,.8)],link))
    gear_feature(group,"Torque link lower arm",links,
                 lambda yy:([(x-.1219-t,2.8596+.85*t) for t in (.62,.67,.72,.77,.82)],link))
    if nose_lugs:
        lug_foot=[(21.385,5.35),(22.485,5.35),(22.485,6.15),(21.385,6.15)]
        for name,ys in (("Steering lug starboard",rows_between(.80,1.32)),("Steering lug port",rows_between(-.80,-1.32))):
            gear_feature(group,name,ys,lambda yy:([(x-.20,5.75),(x+.20,5.75),(x,5.62),(x,5.88)],lug_foot))


nose_gear("Gear_Nose",21.935,8.1)
for sign, side in ((-1,"L"),(1,"R")):
    main_gear("Gear_"+side+"_Wing",88.2,sign*15.567,11.75)
    main_gear("Gear_"+side+"_Body",96.9,sign*5.435,7.9)

# Display stand: the aircraft climbs out 15 deg nose-up with the gear down,
# carried by a cradle that nothing enters. A Ø6 post on a thin ellipse (after
# Margaret's) ends in a 45-degree cone at node N; two straight Ø3.6 arms run
# from N to a forward strap under the belly and wing-body fairing and an aft
# strap under the fairing closure. Each strap is a heightfield whose bearing
# lands follow the skin exactly; every other vertex is relieved by a ball
# erosion of its class radius. The aircraft is lifted straight up off it.
STAND_PITCH,STAND_H=15.0,60.0
STAND_PIVOT=Vector((97.09,0,5.4))
STAND_BASE=(62.0,46.0,1.4)
STAND_ARM_R=1.8
STAND_TOP=-33.56
STAND_LIFT=12
STAND_RELIEF=dict(land=0.,feather=.125,margin=.25,seam=.35,wall=.45)
STAND_LANDING=dict(F=Vector((78.5,0,-5.0)),A=Vector((117.0,0,1.55)))
STAND_APEX=dict(F=-7.60,A=-1.60)
STAND_RAMP=(116.0,.5)
STAND_STRAPS=dict(F=((76.7,80.3),16.75),A=((114.0,120.0),7.75))
post_m=Matrix.Translation(STAND_PIVOT)@rotation("Y",-STAND_PITCH)
q_of_stand=post_m.inverted()


def solid_check(obj,label):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.index_update()
    open_edges=sum(len(e.link_faces)!=2 for e in bm.edges)
    tiny=[f.calc_center_median().copy() for f in bm.faces if f.calc_area()<1e-8]
    seen,comps=set(),0
    for v in bm.verts:
        if v.index in seen:
            continue
        comps+=1
        stack=[v]
        seen.add(v.index)
        while stack:
            u=stack.pop()
            for e in u.link_edges:
                w=e.other_vert(u)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
    bm.free()
    if open_edges or tiny or comps!=1:
        raise ValueError(f"Stand after {label}: {open_edges} non-manifold edges, {len(tiny)} tiny faces "
                         f"{[tuple(round(c,3) for c in q_of_stand@p) for p in tiny[:4]]} (post frame), {comps} components")


def build_stand():
    import numpy as np

    def posed(obj):
        obj.data.transform(post_m)
        obj.data.update()
        return obj

    def ring(z,rx,ry,n=64):
        return [(rx*math.cos(a),ry*math.sin(a),z) for a in (math.tau*j/n for j in range(n))]

    def erode(m,k):
        P=np.pad(m,k,constant_values=False)
        res=np.ones_like(m)
        for di in range(-k,k+1):
            for dj in range(-k,k+1):
                res&=P[k+di:k+di+m.shape[0],k+dj:k+dj+m.shape[1]]
        return res

    H=STAND_H
    a,b,t=STAND_BASE
    q_of=post_m.inverted()
    # The belly is final here (no socket), so one skin tree serves every strap vertex.
    skin_tree=tree(body)
    # 0.3 mm bottom chamfer against elephant's foot, 0.6 mm x 45 deg top bevel.
    stand=posed(loft("Stand base",[ring(z,a-d,b-d,128) for z,d in
                                   ((-H-t,.3),(-H-t+.3,0),(-H-.6,0),(-H,.6))]))
    # 4 mm root fillet, Ø6 post, and a 45-degree cone closed by one summit
    # vertex (a triangle fan, no pole of thin facets). The fillet's foot ring
    # sits 0.05 inside the base: on its top plane it left zero-area slivers.
    fillet=[(-H+dz,3+4-math.sqrt(16-(dz-4)**2)) for dz in (.25,.5,1,1.5,2,2.5,3,3.5,4)]
    rings=[ring(z,r,r,48) for z,r in [(-H-.4,7.0),(-H-.05,7.0)]+fillet+[(STAND_TOP,3.0)]]
    n=48
    verts=[v for rg in rings for v in rg]+[(0,0,STAND_TOP+3.0)]
    faces=[tuple(range(n-1,-1,-1))]
    for k in range(len(rings)-1):
        faces.extend((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j) for j in range(n))
    top0=(len(rings)-1)*n
    faces.extend((top0+j,top0+(j+1)%n,len(verts)-1) for j in range(n))
    union(stand,posed(mesh("Post",verts,faces)))
    solid_check(stand,"post")
    node=post_m@Vector((0,0,STAND_TOP))
    straps={}
    lands_out,setback,witness=[],[],[]
    for s in "FA":
        (x0,x1),yhi=STAND_STRAPS[s]
        xs=np.linspace(x0,x1,16) if s=="F" else np.arange(x0,x1+1e-9,.25)
        ys=np.arange(-yhi,yhi+1e-9,.25)
        X,Y=np.meshgrid(xs,ys,indexing="ij")
        sk=np.zeros(X.shape)
        M=np.zeros(X.shape+(3,))
        for i,j in np.ndindex(X.shape):
            hit,nrm,_,_=skin_tree.ray_cast(Vector((X[i,j],Y[i,j],-20)),Vector((0,0,1)))
            if hit is None:
                raise ValueError(f"Strap {s} lattice vertex ({X[i,j]:.2f}, {Y[i,j]:.2f}) misses the skin")
            nrm=nrm.normalized()
            if nrm.z>1e-6:
                raise ValueError(f"Strap {s}: first skin hit faces up at ({X[i,j]:.2f}, {Y[i,j]:.2f})")
            sk[i,j]=hit.z
            M[i,j]=(-nrm.x,-nrm.y,-nrm.z)
        hx=xs[1]-xs[0]
        P1=np.pad(sk,1,mode="edge")
        gy=np.maximum(np.abs(P1[1:-1,2:]-sk),np.abs(sk-P1[1:-1,:-2]))/.25
        gx=np.maximum(np.abs(P1[2:,1:-1]-sk),np.abs(sk-P1[:-2,1:-1]))/hx
        mz=np.minimum(M[...,2],1/np.sqrt(1+gx**2+gy**2))
        ok=(mz>=.30)&(np.abs(Y)>=1.0)
        land=erode(ok,2)
        setb=erode(ok,4)
        near=np.zeros_like(land)
        P=np.pad(land,1,constant_values=False)
        for di in (-1,0,1):
            for dj in (-1,0,1):
                near|=P[1+di:1+di+land.shape[0],1+dj:1+dj+land.shape[1]]
        cls=np.full(X.shape,"margin",object)
        cls[np.abs(Y)<1.0]="seam"
        cls[mz<.30]="wall"
        cls[near&~land]="feather"
        cls[land]="land"
        r=np.vectorize(STAND_RELIEF.get)(cls).astype(float)
        # Ball erosion: every lattice vertex q carves a ball of radius r(q)
        # below its skin point; the top is the lowest ball surface over it.
        top=sk-r
        for di in range(-2,3):
            for dj in range(-2,3):
                if di==dj==0:
                    continue
                dd=math.hypot(di*hx,dj*.25)
                sh=np.full(sk.shape,np.inf)
                rs=np.zeros(sk.shape)
                a0,a1=max(0,di),sk.shape[0]+min(0,di)
                b0,b1=max(0,dj),sk.shape[1]+min(0,dj)
                sh[a0-di:a1-di,b0-dj:b1-dj]=sk[a0:a1,b0:b1]
                rs[a0-di:a1-di,b0-dj:b1-dj]=r[a0:a1,b0:b1]
                top=np.minimum(top,np.where(rs>dd,sh-np.sqrt(np.maximum(rs**2-dd**2,0)),np.inf))
        # Step shadow: beside the 2 mm step where the lower fuselage meets the
        # wing-body fairing, a relieved vertex within 2 lattice steps (in y) of a
        # wall vertex is cut to that wall's skin foot, so a sideways lift cannot
        # catch the step face.
        relieved=np.isin(cls,("margin","wall","seam"))
        for dj in (-2,-1,1,2):
            sh=np.full(sk.shape,np.inf)
            b0,b1=max(0,dj),sk.shape[1]+min(0,dj)
            sh[:,b0-dj:b1-dj]=np.where(cls[:,b0:b1]=="wall",sk[:,b0:b1],np.inf)
            top=np.where(relieved,np.minimum(top,sh),top)
        top[land]=sk[land]
        bot=STAND_APEX[s]+1.05*np.abs(Y)
        if s=="A":
            bot=bot+STAND_RAMP[1]*np.maximum(0,X-STAND_RAMP[0])
        th=top-bot
        if th.min()<1.2:
            k=np.unravel_index(np.argmin(th),th.shape)
            raise ValueError(f"Strap {s} is {th.min():.3f} thick at ({X[k]:.2f}, {Y[k]:.2f}) (< 1.2)")
        if not np.array_equal((np.abs(top-sk)<1e-6)&(cls=="land"),land):
            raise ValueError(f"Strap {s}: bearing set differs from the land mask")
        # Heightfield solid: shared-index top and bottom grids, one diagonal,
        # four boundary walls.
        nx,ny=X.shape
        idx=lambda k,i,j:k*nx*ny+i*ny+j
        verts=[(float(X[i,j]),float(Y[i,j]),float(z[i,j])) for z in (top,bot) for i in range(nx) for j in range(ny)]
        faces=[]
        for k in (0,1):
            for i in range(nx-1):
                for j in range(ny-1):
                    p,q,u,v=idx(k,i,j),idx(k,i+1,j),idx(k,i+1,j+1),idx(k,i,j+1)
                    faces+=[(p,q,u),(p,u,v)]
        loop=[(i,0) for i in range(nx)]+[(nx-1,j) for j in range(1,ny)]+ \
             [(i,ny-1) for i in range(nx-2,-1,-1)]+[(0,j) for j in range(ny-2,0,-1)]
        for p,q in zip(loop,loop[1:]+loop[:1]):
            faces.append((idx(0,*p),idx(0,*q),idx(1,*q),idx(1,*p)))
        straps[s]=mesh(f"Strap {s}",verts,faces)
        base=len(lands_out)
        for i,j in zip(*np.nonzero(land)):
            if setb[i,j]:
                setback.append(len(lands_out))
            lands_out.append([round(float(c),4) for c in (X[i,j],Y[i,j],sk[i,j],*M[i,j])])
        for i,j in zip(*np.nonzero(~land)):
            witness.append([round(float(X[i,j]),4),round(float(Y[i,j]),4),round(float(top[i,j]),4),cls[i,j],float(r[i,j])])
        print(f"STRAP {s}: lands {int(land.sum())}, setback {int(setb.sum())}, min thickness {th.min():.3f},",
              {c:int((cls==c).sum()) for c in STAND_RELIEF})
        if len(lands_out)-base!=int(land.sum()):
            raise ValueError(f"Strap {s}: exported lands differ from the mask")
    arms={}
    for s in "FA":
        L=STAND_LANDING[s]
        arm=cylinder(f"Stand arm {s}",node,L,STAND_ARM_R,32)
        st=tree(straps[s])
        (x0,x1),yhi=STAND_STRAPS[s]
        for v in arm.data.vertices[32:]:
            p=v.co
            hit=st.ray_cast(p,Vector((0,0,1)))[0]
            cover=st.find_nearest(p)[1]
            if hit is None or not (x0<p.x<x1 and abs(p.y)<yhi) or cover<.20:
                raise ValueError(f"Arm {s} end cap at {tuple(round(c,2) for c in p)} has cover {cover:.3f} (< 0.20)")
        for v in arm.data.vertices[:32]:
            q=q_of@v.co
            rq=math.hypot(q.x,q.y)
            lim=3.0 if q.z<=STAND_TOP else 3.0-(q.z-STAND_TOP)
            if rq>lim*math.cos(math.pi/48)-.005 or q.z<-H:
                raise ValueError(f"Arm {s} start cap leaves the post and cone (r {rq:.3f}, q_z {q.z:.3f})")
        arms[s]=arm
    for s in "FA":
        union(stand,arms[s])
        solid_check(stand,f"arm {s}")
    for s in "FA":
        low=min((v.co for v in straps[s].data.vertices),key=lambda p:(q_of@p).z).copy()
        L=STAND_LANDING[s]
        d=(L-node).normalized()
        off=(low-node)-d*(low-node).dot(d)
        if off.length>1.5:
            raise ValueError(f"Strap {s} print minimum {tuple(round(c,2) for c in low)} is {off.length:.2f} from its arm axis")
        union(stand,straps[s])
        solid_check(stand,f"strap {s}")
    zmax=max(v.co.z for v in stand.data.vertices)
    span_q=abs((q_of@STAND_LANDING["F"]).x)
    print(f"STAND: node {tuple(round(c,2) for c in node)}, arm span {span_q:.2f}, max z {zmax:.3f}")
    info=dict(pitch_deg=STAND_PITCH,pivot=list(STAND_PIVOT),height_mm=H,base_semi_axes_mm=[a,b],
              base_bottom_mm=-H-t,arm_radius_mm=STAND_ARM_R,arm_span_mm=round(span_q,2),
              node=[round(c,4) for c in node],
              landing={s:[round(c,4) for c in L] for s,L in STAND_LANDING.items()},
              apex=STAND_APEX,a_ramp=dict(x0=STAND_RAMP[0],slope=STAND_RAMP[1]),
              straps={s:dict(x=list(xr),y=yh) for s,(xr,yh) in STAND_STRAPS.items()},
              relief={k:v for k,v in STAND_RELIEF.items() if k!="land"},
              lands=lands_out,setback=setback,witness=witness,handling_lift_mm=STAND_LIFT)
    add("Stand",stand,4)
    return info


stand_info=None if draft else build_stand()


@functools.lru_cache(maxsize=None)
def skin_params(x):
    return profile(x)


def skin(x,phi):
    # Point on the fuselage loft at section angle phi (0 = starboard, pi/2 = crown),
    # outward frame normal and arc-length rate d|P|/dphi.
    w,bot,crown,hump=skin_params(round(x,5))
    R=(crown-bot)/2
    s,c=math.sin(phi),math.cos(phi)
    dz=R*c+HUMP_N*hump*max(0,s)**(HUMP_N-1)*c
    return Vector((x,w*c,(bot+crown)/2+R*s+hump*max(0,s)**HUMP_N)),Vector((0,dz,w*s)).normalized(),math.hypot(w*s,dz)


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
    hu=arc_between(22.4,22.00,25.14)/2
    hc=arc_between(137.5,14.95,22.3)/2
    doors=[("Door outline",*d) for d in doors]
    doors+=[("Upper deck door outline",22.4,22.00,hu,.82,hu,.3,1),
            ("Cargo door outline",137.5,14.95,hc,5.55,hc,.6,-1)]
    door_runs=[]
    for name,xc,z_ref,v0,hx,hs,r,s in doors:
        door_runs.append(engrave(name,[skin_at(xc+u,z_ref,v0+v,s) for u,v in rounded_outline(hx,hs,r)]))
    # Nose-gear door pair on the belly ahead of the well: outer groove edge x
    # 14.6-19.0 (0.6 clear of the dark well), half-width 1.4, r 0.4; the halves'
    # joint at y 0 is the door split.
    def belly(x,y):
        return skin(x,-math.acos(y/skin_params(x)[0]))[:2]
    nose_well_x=min(x for x,y,_ in gear_wells if y==0)-2.3
    nose_doors=[belly(16.8+u,v) for u,v in rounded_outline(1.96,1.16,.4)]
    door_runs.append(engrave("Nose gear door outline",nose_doors))
    print(f"NOSE DOORS: groove x {min(p.x for p,_ in nose_doors)-.24:.2f}-{max(p.x for p,_ in nose_doors)+.24:.2f} "
          f"|y| <= {max(abs(p.y) for p,_ in nose_doors)+.24:.2f}; gap to well {nose_well_x-(max(p.x for p,_ in nose_doors)+.24):.2f}")
    # Tail-cone joint (open across the fin root). The radome seam is not engraved:
    # it is invisible on the aircraft at 1:353 and read as a separate nose cap.
    engrave("Tail cone joint",[skin(189.5,math.radians(130+280*i/140))[:2] for i in range(141)],False)
    # Main-deck windows at the 20 in frame pitch on a constant cabin datum in
    # the dark band, with gaps at doors, the port cargo door and the wing root.
    for sign,side in ((-1,"L"),(1,"R")):
        sites=[]
        for k in range(99):
            x=18+1.44*k
            if x>160 or any(abs(x-d)<2.46 for d in passenger_doors) or (sign<0 and 131.3<x<143.7):
                continue
            zc=16.5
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
    w,bottom,crown,hump=profile(x)
    return w*math.cos(phi),(bottom+crown)/2+(crown-bottom)/2*math.sin(phi)+hump*max(0,math.sin(phi))**HUMP_N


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


# Flight deck glazing and anti-glare are laid out in plan (x, |y|) on the analytic
# skin and registered on the film head-on still f1 (camera about 20 deg above the
# nose), the 3/4 still ck4 and the side photo r1: level No. 1 head and sill lines
# with a near-upright outer post, the sill running on into No. 2, and a
# flat-bottomed anti-glare beneath a porcelain frame.
def skin_z(x,y):
    w,bottom,crown,hump=profile(x)
    s=math.sqrt(max(0.,1-min(1.,abs(y)/max(w,1e-9))**2))
    return (bottom+crown)/2+(crown-bottom)/2*s+hump*s**HUMP_N


def skin_p(x,y):
    return Vector((x,y,skin_z(x,y)))


def skin_n(x,y):
    # Section-plane normal: an offset keeps every edge at its own station.
    dz=(skin_z(x,y+.01)-skin_z(x,y-.01))/.02
    return Vector((0,-dz,1)).normalized()


def bisect(f,lo,hi):
    up=f(lo)>0
    for _ in range(50):
        m=(lo+hi)/2
        lo,hi=(m,hi) if (f(m)>0)==up else (lo,m)
    return (lo+hi)/2


def arc3(c):
    s=[0.]
    for a,b in zip(c,c[1:]):
        s.append(s[-1]+(skin_p(*b)-skin_p(*a)).length)
    return s


def resample(c,n):
    s,out=arc3(c),[]
    for k in range(n+1):
        t=s[-1]*k/n
        i=min(len(c)-2,max(i for i in range(len(c)-1) if s[i]<=t+1e-12))
        u=(t-s[i])/(s[i+1]-s[i]) if s[i+1]>s[i] else 0
        out.append((c[i][0]+(c[i+1][0]-c[i][0])*u,c[i][1]+(c[i+1][1]-c[i][1])*u))
    return out


def trim(c,d):
    s=arc3(c)
    i=next(i for i in range(len(s)) if s[i]>=d)
    u=(d-s[i-1])/(s[i]-s[i-1])
    a,b=c[i-1],c[i]
    return [(a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u)]+c[i:]



def skin_slab(name,rows,sign=1,out=.12,depth=.8,plan=False):
    # plan: extrude straight down so every edge keeps its plan (x, y) through the
    # depth; section normals diverge across a leaning post and pinch it inside.
    outer,inner=[],[]
    for row in rows:
        for x,y in row:
            p,n=skin_p(x,sign*y),Vector((0,0,1)) if plan else skin_n(x,sign*y)
            outer.append(p+n*out)
            inner.append(p-n*depth)
    return grid_slab(name,outer,inner,len(rows[0])-1,len(rows)-1)


def between(a,b,nv):
    return [[(p[0]+(q[0]-p[0])*j/nv,p[1]+(q[1]-p[1])*j/nv) for p,q in zip(a,b)] for j in range(nv+1)]


def flight_deck():
    y_at=lambda x,z:bisect(lambda y:skin_z(x,y)-z,0,surface_at(stations,x,1)*.999)
    x_at=lambda y,z:bisect(lambda x:skin_z(x,y)-z,9,16)
    post,mullion,lead,strip,tail=.32,.60,.62,.52,.85
    # No. 1 (N473EV img4, Korean img2, Lufthansa img1): straight sill and head
    # in the head-on view, from the 0.64 mm centre post (sill x 11.2, head x
    # 13.0) to the level side lines, sill corner B at |y| 2.75 and head corner
    # D at |y| 1.90. The pane narrows upwards, so its outer post leans inboard
    # and No. 2 keeps a forward edge and a top edge in side view.
    zs1,zh1=skin_z(11.2,post),skin_z(13.0,post)
    sill1,head1=[],[]
    for k in range(31):
        t=k/30
        ys,yh=post+(2.75-post)*t,post+(1.90-post)*t
        sill1.append((x_at(ys,zs1+(WINDSHIELD_SILL(0)-zs1)*t),ys))
        head1.append((x_at(yh,zh1+(WINDSHIELD_HEAD(0)-zh1)*t),yh))
    B,D=sill1[-1],head1[-1]
    # No. 2 runs on the level side sill and head lines to its aft post at x
    # NO2_AFT_X; No. 3 (side panel) keeps those lines too.
    sill2=[B]+[(x,y_at(x,WINDSHIELD_SILL(x))) for x in (B[0]+(NO2_AFT_X-B[0])*k/23 for k in range(1,24))]
    head2=[D]+[(x,y_at(x,WINDSHIELD_HEAD(x))) for x in (D[0]+(NO2_AFT_X-D[0])*k/23 for k in range(1,24))]
    # The leaning post runs nearly along x: No. 2's forward edge lies on the line
    # `mullion` outboard of No. 1's outer edge B-D in plan (vertical walls keep
    # that width through the depth), where the sill and head lines cross it.
    def seg_dist(p,a,b):
        ab=(b[0]-a[0],b[1]-a[1])
        t=max(0,min(1,((p[0]-a[0])*ab[0]+(p[1]-a[1])*ab[1])/(ab[0]**2+ab[1]**2)))
        return math.hypot(p[0]-a[0]-t*ab[0],p[1]-a[1]-t*ab[1])
    u=Vector((D[0]-B[0],D[1]-B[1])).normalized()
    off=lambda p:(p[1]-B[1])*u.x-(p[0]-B[0])*u.y
    def clear(c):
        i=next(i for i in range(1,len(c)) if off(c[i])>=mullion)
        a,b=c[i-1],c[i]
        t=(mullion-off(a))/(off(b)-off(a))
        return [(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)]+c[i:]
    sill_line=sill1+sill2[1:]
    sill2,head2=clear(sill2),clear(head2)
    post_w=min(seg_dist(B,sill2[0],head2[0]),seg_dist(D,sill2[0],head2[0]),
               seg_dist(sill2[0],B,D),seg_dist(head2[0],B,D))
    panes=[between(sill1,head1,6),between(resample(sill2,16),resample(head2,16),6)]
    # Side ortho: No. 2 is four-sided (a forward edge and a top edge) and the
    # No. 1/No. 2 post stands up.
    zs=lambda p:skin_z(*p)
    fwd_h,top_x=zs(head2[0])-zs(sill2[0]),head2[-1][0]-head2[0][0]
    fwd_deg=math.degrees(math.atan2(fwd_h,head2[0][0]-sill2[0][0]))
    top_deg=math.degrees(math.atan2(zs(head2[-1])-zs(head2[0]),top_x))
    post_deg=math.degrees(math.atan2(zs(D)-zs(B),D[0]-B[0]))
    print("NO.2: forward edge %.2f tall at %.0f deg, top edge %.2f long at %.0f deg; No.1/No.2 post %.0f deg; "
          "No.1 outer sill (%.2f, %.2f) head (%.2f, %.2f)"%(fwd_h,fwd_deg,top_x,top_deg,post_deg,*B,*D))
    if fwd_h<.6 or top_x<.5 or post_deg<35 or fwd_deg-top_deg<20:
        raise ValueError("No. 2 does not read as a four-sided pane in side view")
    h2=skin_z(*head2[-1])-skin_z(*sill2[-1])
    if abs(fwd_h-1.15)>.03 or abs(h2-1.15)>.03:
        raise ValueError("No.2 pane height %.3f/%.3f is not the ruled 1.15"%(fwd_h,h2))
    # Sill strip and anti-glare wedge (N473EV img4, Korean img2, Lufthansa
    # img1): grey glass in thin white frames, a white sill line, then a black
    # wedge under the panes. The glass (alloy) is partitioned first; `strip`
    # of porcelain skin is left below the whole sill line (centreline, No. 1,
    # the post feet, No. 2, No. 3 to x 16.2), and the visor's upper edge runs
    # `strip` along the skin below it. Under No. 1 the visor's lower edge is
    # c15's registered lip (tip x 8.3, flat bottom), `lead` in plan below the
    # sill; past No. 1's outer corner its width from the sill tapers linearly
    # to strip+`tail` at the No. 2/No. 3 post foot and holds it to a square end
    # at x 16.2. The lines are built to x 16.65 and trimmed at x 16.2.
    no3_sill=[(x,y_at(x,WINDSHIELD_SILL(x))) for x in (NO2_AFT_X+(16.65-NO2_AFT_X)*k/20 for k in range(1,21))]
    line=resample([(11.2,0.)]+sill_line+no3_sill,380)
    ds=arc3(line)[-1]/380
    s1=arc3([(11.2,0.)]+sill1)[-1]
    s_post=arc3([(11.2,0.)]+sill_line)[-1]
    x,depth_c,prev=11.2,0.,skin_p(11.2,0)
    while x>8.3:
        x-=.004
        p=skin_p(x,0)
        depth_c+=(p-prev).length
        prev=p
    a0c=sum((skin_p(11.2-lead*(k+1)/50,0)-skin_p(11.2-lead*k/50,0)).length for k in range(50))
    w0=depth_c-a0c
    width=lambda s:.70+(w0-.70)*math.exp(-(abs(s)/2.4)**7)
    def march(i,w,skip,zstop=None):
        # The point `w` along the skin past `skip` (in plan) below line[i],
        # square to the line; also returns the skin length of that skip;
        # or, with `zstop`, the first point at or below that z. The last 0.005
        # step is interpolated to the exact skin length (or z), so the lip
        # does not jitter by a step (R4).
        a,b=line[max(0,i-1)],line[min(len(line)-1,i+1)]
        t=Vector((b[0]-a[0],b[1]-a[1])).normalized()
        x,y=line[i]
        prev,acc,n,a0=skin_p(x,y),0.,0,(0. if skip==0 else None)
        while True:
            px,py,pacc,pz=x,y,acc,prev.z
            x,y=x-t.y*.005,y+t.x*.005
            n+=1
            p=skin_p(x,y)
            acc+=(p-prev).length
            prev=p
            if a0 is None and n*.005>=skip-1e-9:
                a0=acc
            if a0 is not None and (acc>=a0+w if zstop is None else p.z<=zstop):
                f=(a0+w-pacc)/(acc-pacc) if zstop is None else ((pz-zstop)/(pz-p.z) if pz>p.z else 1.)
                f=min(1.,max(0.,f))
                return (px+(x-px)*f,py+(y-py)*f),a0
    upper,lower,W=[],[],[]
    for i,(x,y) in enumerate(line):
        s=i*ds
        upper.append(march(i,strip,0.)[0])
        if s<=s1:
            l,a0=march(i,width(s),lead)
            w=W1=a0+width(s)
        else:
            w=strip+tail+(W1-strip-tail)*max(0.,(s_post-s)/(s_post-s1))
            l,_=march(i,w,0.)
        lower.append(l)
        W.append(w)
    # c15 N5, f1n, img4: the lower edge rises outward from its lowest point.
    # The tail follows the level sill, so the band is widened (never narrowed)
    # down to the edge's lower convex hull.
    zl=[skin_z(*p) for p in lower]
    i0=zl.index(min(zl))
    for i in range(len(line)-2,i0,-1):
        z=min(zl[i],zl[i0]+(i-i0)*min((zl[j]-zl[i0])/(j-i0) for j in range(i+1,len(zl))))
        if zl[i]>z:
            lower[i]=march(i,0.,0.,z)[0]
    # Trim both edges exactly at x 16.2 (the lower edge's final chord spans
    # the rows it drops past the upper edge's crossing).
    k=max(i for i in range(len(line)) if upper[i][0]<=16.2 and lower[i][0]<=16.2)
    def cut(c):
        j=next(i for i in range(k+1,len(c)) if c[i][0]>16.2)
        a,b=c[j-1],c[j]
        f=(16.2-a[0])/(b[0]-a[0])
        return c[:k+1]+[(16.2,a[1]+(b[1]-a[1])*f)]
    upper,lower,W=cut(upper),cut(lower),W[:k+2]
    # Shape gate. R1 (c15's anti-knob test, now on the last 1.5 mm): the lower
    # edge rises to its end head-on and from above the bow. R2-R4: the band is
    # no taller aft of No. 1's outer corner than there, has no trough aft of it
    # below the lip, and never runs forward in side view. R5: the tail keeps
    # its skin width (march and 3D chord). R6 restores c15's whole-edge rise:
    # no point aft of the lowest one droops more than 0.01 below the running
    # maximum (as-built c16 drooped 0.328).
    i1=int(s1/ds)
    band=[skin_z(*a)-skin_z(*b) for a,b in zip(upper,lower)]
    zl=[skin_z(*p) for p in lower]
    droop=max(max(zl[i0:i+1])-zl[i] for i in range(i0,len(zl)))
    rise=[]
    for eye in ((-1,0,0),(-1,.6,.55)):
        d=-Vector(eye).normalized()
        up=(Vector((0,0,1))-d*d.z).normalized()
        h=[skin_p(*p).dot(up) for p in resample(lower,90)]
        steps=[b-a for a,b in zip(h,h[1:])]
        n=int(90*min(1,1.5/arc3(lower)[-1]))
        rise.append((h.index(min(h))<=90-n and min(steps[-n:])>0,round(min(steps[-n:]),4)))
    chord=min((skin_p(*a)-skin_p(*b)).length for a,b in zip(upper,lower) if a[0]>=NO2_AFT_X)
    r4=min(b[0]-a[0] for a,b in zip(lower,lower[1:]))
    shape=dict(R1=rise,R2=max(band[i1:])<=band[i1]+.01,R3=min(zl[i1:])>=min(zl[:i1+1]),
               R4=r4>=-.002,R5=min(W)-strip>=tail-.005 and chord>=tail-.01,R6=droop<=.01)
    ends=(upper[-1][0],lower[-1][0])
    if not all(ok for ok,_ in rise) or not all(v for k,v in shape.items() if k!="R1") or \
            max(abs(e-16.2) for e in ends)>.01:
        raise ValueError(f"Anti-glare visor fails its shape gate: {shape}, R4 {r4:.5f}, end x {ends}")
    # The lip stays where c16 registered it on the photos.
    j=next(i for i in range(1,len(lower)) if lower[i][0]>=10.3)
    a,b=lower[j-1],lower[j]
    lip=skin_p(10.3,a[1]+(b[1]-a[1])*(10.3-a[0])/(b[0]-a[0])).z
    if abs(lower[0][0]-8.30)>.02 or abs(lip-22.304)>.05:
        raise ValueError("Visor lip moved from c16: tip %.3f lip z %.3f"%(lower[0][0],lip))
    # The porcelain strip: every point of the visor's upper edge lies 0.50-0.60
    # (3D) from the sill line on the skin.
    from mathutils.kdtree import KDTree
    sill=line[:k+1]+[(16.2,y_at(16.2,WINDSHIELD_SILL(16.2)))]
    ref=[]
    for a,b in zip(sill,sill[1:]):
        n=max(1,math.ceil(math.dist(a,b)/.01))
        ref+=[skin_p(a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n) for j in range(n)]
    ref.append(skin_p(*sill[-1]))
    kd=KDTree(len(ref))
    for j,p in enumerate(ref):
        kd.insert(p,j)
    kd.balance()
    sw=[kd.find(skin_p(*p))[2] for p in upper]
    if not .50<=min(sw)<=max(sw)<=.60:
        raise ValueError(f"Sill strip width {min(sw):.3f}-{max(sw):.3f} is outside 0.50-0.60")
    # Starboard geometry for the paths.py cockpit gates (taken before mirroring).
    info=dict(line=line,upper=upper,lower=lower,panes=panes,y_at=y_at,
              posts=[[(11.2,0.),(13.0,0.),(13.0,post),(11.2,post)],[B,sill2[0],head2[0],D],
                     [(x,y_at(x,fz(x))) for x,fz in ((NO2_AFT_X,WINDSHIELD_SILL),(NO3_X,WINDSHIELD_SILL),
                                                    (NO3_X,WINDSHIELD_HEAD),(NO2_AFT_X,WINDSHIELD_HEAD))]])
    upper=[(x,-y) for x,y in upper[:0:-1]]+upper
    lower=[(x,-y) for x,y in lower[:0:-1]]+lower
    glare=skin_slab("Anti-glare panel",between(upper,lower,8),out=.2,depth=1.,plan=True)
    print("COCKPIT: No.1/No.2 post %.3f in plan; No.1 head-on head %.3f->%.3f sill %.3f->%.3f; No.2 height %.3f/%.3f; "
          "strip %.3f-%.3f; visor tip x %.3f, lip z %.3f, ends x %.3f/%.3f, width %.3f->%.3f (tail min %.3f, "
          "chord %.3f); R1 %.4f/%.4f R2 %s R3 %s R4 %.5f R5 %s R6 droop %.4f"%(
        post_w,zh1,skin_z(*D),zs1,skin_z(*B),fwd_h,h2,min(sw),max(sw),info["lower"][0][0],lip,*ends,
        W1,W[-1],min(W)-strip,chord,rise[0][1],rise[1][1],shape["R2"],shape["R3"],r4,shape["R5"],droop))
    return panes,glare,info


WINDSHIELD_SILL=lambda x:23.80
WINDSHIELD_HEAD=lambda x:24.95
# No. 2's aft post edge and No. 3 (side panel, an (x, z) quad on the side surface).
NO2_AFT_X,NO3_X=14.7,15.25
NO3=[(NO3_X,WINDSHIELD_SILL(NO3_X)),(NO3_X,WINDSHIELD_HEAD(NO3_X)),
     (16.0,WINDSHIELD_HEAD(16.0)),(16.2,WINDSHIELD_SILL(16.2))]
# Upper-deck light centres: 0.59 of the way from the band top (17.75) to the crown at x 35.5.
LIGHT_Z=23.545
cockpit_panes,anti_glare_form,cockpit_info=flight_deck()


def cockpit_export(info,sign):
    # Outer-skin samples (aircraft frame, one half) for the paths.py cockpit
    # gates: the sill strip's midline (G1'), post rows every 0.02 mm of |y|
    # (G2, one bed z per row, as gear_feature) and dark-region footprints and
    # samples (G3).
    P=lambda x,y:[round(c,4) for c in skin_p(x,sign*y)]
    y_at=info["y_at"]
    def dense(c,step=.05):
        out=[]
        for a,b in zip(c,c[1:]):
            n=max(1,math.ceil(math.dist(a,b)/step))
            out+=[(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(n)]
        return out+[c[-1]]
    def edge_dist(p,poly):
        def seg(a,b):
            ab=(b[0]-a[0],b[1]-a[1])
            t=max(0,min(1,((p[0]-a[0])*ab[0]+(p[1]-a[1])*ab[1])/(ab[0]**2+ab[1]**2)))
            return math.hypot(p[0]-a[0]-t*ab[0],p[1]-a[1]-t*ab[1])
        return min(seg(a,b) for a,b in zip(poly,poly[1:]+poly[:1]))
    def rows(poly):
        out=[]
        ys=[p[1] for p in poly]
        for k in range(math.floor(min(ys)/.02)+1,math.ceil(max(ys)/.02)):
            c=k*.02
            xs=sorted(x0+(c-y0)*(x1-x0)/(y1-y0) for (x0,y0),(x1,y1) in zip(poly,poly[1:]+poly[:1])
                      if (y0>c)!=(y1>c))
            for a,b in zip(xs[::2],xs[1::2]):
                if b-a>.2:
                    n=max(1,int((b-a-.2)/.05))
                    row=[P(*q) for q in ((a+.1+(b-a-.2)*j/n,c) for j in range(n+1))]
                    if len(row)>=2:
                        out.append(row)
        return out
    U=info["upper"]
    k=len(U)-2
    sill=[tuple(q) for q in info["line"][:k+1]]+[(16.2,y_at(16.2,WINDSHIELD_SILL(16.2)))]
    strip=[P(*q) for q in dense([((a[0]+b[0])/2,(a[1]+b[1])/2) for a,b in zip(sill,U)],.05)]
    regions=[]
    for rows_ in info["panes"]:
        foot=rows_[0]+rows_[-1][::-1]
        grid=[q for row in between(resample(rows_[0],40),resample(rows_[-1],40),12) for q in row]
        regions.append(dict(axes="xy",foot=foot,samples=[P(*q) for q in grid if edge_dist(q,foot)>=.35]))
    quad=lambda u,v:tuple(NO3[0][k]*(1-u)*(1-v)+NO3[3][k]*u*(1-v)+NO3[2][k]*u*v+NO3[1][k]*(1-u)*v for k in (0,1))
    regions.append(dict(axes="xz",foot=NO3,samples=[P(x,y_at(x,z)) for x,z in
                        (quad(u,v) for u in (.45,.5,.55) for v in (.35,.45,.5,.55,.65))
                        if edge_dist((x,z),NO3)>=.35]))
    tail=[(a,b) for a,b in zip(info["upper"],info["lower"]) if a[0]>=NO2_AFT_X]
    regions.append(dict(axes="xy",foot=[a for a,_ in tail]+[b for _,b in tail[::-1]],
                        samples=[P((a[0]+b[0])/2,(a[1]+b[1])/2) for a,b in tail]))
    for r in regions:
        r["foot"]=[[round(c,4) for c in p] for p in r["foot"]]
    return dict(strip=strip,posts=[dict(foot=[[round(c,4) for c in p] for p in poly],rows=rows(poly))
                                   for poly in info["posts"]],regions=regions)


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
        # Three alloy panes per side separated by porcelain posts (see flight_deck()).
        # Each pane's inlay thickness is measured along the skin normal, skin to
        # back face (vertical or sideways extrusion is thinner on steep skin).
        # Rays that leave through a side wall sit on the inherent edge wedge.
        depths=[]
        def normal_depth(part,surf,pts,any_face=False):
            m=part.matrix_world
            tree=BVHTree.FromPolygons([m@v.co for v in part.data.vertices],[q.vertices for q in part.data.polygons])
            back=[]
            for a,b in pts:
                p=surf(a,b)
                n=(surf(a+.01,b)-surf(a-.01,b)).cross(surf(a,b+.01)-surf(a,b-.01)).normalized()
                n=n if n.dot(p-Vector((p.x,0,16)))>0 else -n
                hit=tree.ray_cast(p+n*.3,-n)[0]
                exit_,exit_n=tree.ray_cast(hit-n*1e-4,-n)[:2] if hit else (None,None)
                if exit_ and (any_face or exit_n.dot(-n)>.8):
                    back.append((hit-exit_).length)
            if len(back)<len(pts)/2:
                raise ValueError(f"Flight deck glazing: only {len(back)}/{len(pts)} rays reach the back face")
            depths.append(round(min(back),3))
        for rows in cockpit_panes:
            part=add(group,partition(obj,skin_slab("Flight deck glazing",rows,sign,plan=True)),3,"Flight deck glazing")
            normal_depth(part,lambda x,y:skin_p(x,sign*y),[q for row in rows[1:-1] for q in row[1:-1]])
        no3=NO3
        part=add(group,partition(obj,surface_window("Flight deck glazing",no3,sign)),3,"Flight deck glazing")
        quad_pt=lambda u,v:tuple(no3[0][k]*(1-u)*(1-v)+no3[3][k]*u*(1-v)+no3[2][k]*u*v+no3[1][k]*(1-u)*v for k in (0,1))
        normal_depth(part,lambda x,z:side_surface(x,z,sign),
                     [quad_pt(u,v) for u in (.15,.3,.5,.7,.85) for v in (.15,.3,.5,.7,.85)])
        z0,z1=LIGHT_Z-.525,LIGHT_Z+.525
        for x in (31.2,35.5,39.8):
            aperture=[(x-.3,z0),(x+.3,z0),(x+.43,z0+.13),(x+.43,z1-.13),
                      (x+.3,z1),(x-.3,z1),(x-.43,z1-.13),(x-.43,z0+.13)]
            add(group,partition(obj,panel("Upper deck light",aperture,y0,y1)),4,"Upper deck light")
        crown=lambda x:surface_at(stations,x,3)+surface_at(stations,x,4)
        if crown(35.5)-z1<3.0 or crown(22.4)-25.14<2.0:
            raise ValueError(f"Upper deck lights/door too close to the crown: {crown(35.5)-z1:.2f}, "
                             f"{crown(22.4)-25.14:.2f}")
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
        part=add(group,partition(obj,clone(anti_glare_form)),4,"Anti-glare panel")
        # The visor tail is narrower than it is deep: its normal rays leave
        # through the lower side wall, which then bounds the inlay.
        normal_depth(part,lambda x,y:skin_p(x,sign*y),
                     [((a[0]+b[0])/2,(a[1]+b[1])/2) for a,b in zip(cockpit_info["upper"],cockpit_info["lower"])
                      if NO2_AFT_X+.05<=a[0]<=16.2-.25],any_face=True)
        print("GLAZING DEPTH %s: %s mm along the skin normal (No. 1-3, visor tail)"%(side,depths))
        if min(depths)<.3:
            raise ValueError(f"Flight deck glazing or visor inlay too shallow: {depths}")
        # Main-deck window row: one light alloy inlay per window, 0.8 mm deep.
        cutter=shells("Cabin windows",[([[p-n*.8 for p in pts],[p+n*.12 for p in pts]],False)
                                       for _,pts,(_,n) in window_sites[side]])
        add(group,partition(obj,cutter),3,"Cabin windows")
        # Soot-dark APU exhaust at the tail-cone tip.
        add(group,partition(obj,box("APU exhaust",193.6,197,-3,3,15,22)),4,"APU exhaust")
    # Bands run level from the radome tip (the tip sits in the dark band, as in
    # the side photos and the film head-on still) past the last window, then
    # sweep up onto the tail cone (photo r1); the belly stays white. Each edge
    # is (level, x where it leaves the level, z at x=189). Rows sit between rings.
    def keel_clear(x,arc=1.0):
        # z on the section 1 mm of arc up from the keel line.
        phi,prev,s=-math.pi/2,nose_point(x,-math.pi/2),0.
        while s<arc:
            phi+=.002
            p=nose_point(x,phi)
            s+=math.hypot(p[0]-prev[0],p[1]-prev[1])
            prev=p
        return prev[1]

    def edge(e,x):
        level,x0,tail=e
        t=max(0,min(1,(x-x0)/(189-x0)))
        return level+(tail-level)*t*t*(3-2*t)

    def band(name,lower,upper,keel=False):
        rows=[(-1,lower[0],upper[0])]
        for x in [(a+b)/2 for a,b in zip(xs,xs[1:]) if a<188]:
            z0=edge(lower,x)
            rows.append((x,max(z0,keel_clear(x)) if keel and x>100 else z0,edge(upper,x)))
        rows+=[(x,lower[2],upper[2]) for x in (189,205)]
        return loft(name,[[(x,-90,z0),(x,90,z0),(x,90,z1),(x,-90,z1)] for x,z0,z1 in rows])
    # Each later cutter reaches into the band already removed below it; a shared
    # boundary would leave a zero-thickness sheet in the porcelain. Exposed
    # levels (photo r1, film f1/f2): green 12.30-14.60, white 14.60-15.30,
    # dark 15.30-17.75.
    for name,slot,lower,upper,keel in (
            ("Lower green band",2,(12.30,170,18.3),(14.78,166,18.95),True),
            ("White cheatline",1,(14.60,166,18.75),(15.45,166,19.2),False),
            ("Dark upper band",4,(15.30,166,19.0),(17.75,166,19.9),False)):
        add(group,partition(obj,band(name,lower,upper,keel)),slot,name)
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
        # Base flat on the bed; the post prints vertically, the arms at 54 degrees.
        rot=rotation("Y",STAND_PITCH)
    else:
        rot=I
    layout[group]=[list(row) for row in rot]
(out/"geometry.json").write_text(json.dumps(dict(colors=colors,parts=stats,joints=joints,rotations=layout,
                                                tire_contacts=tire_contacts,stand=stand_info,grooves=groove_log,
                                                gear_features=gear_features,
                                                gear_variant="full" if nose_lugs else "no-lugs",
                                                hubs=hubs,
                                                cockpit={g:cockpit_export(cockpit_info,s) for g,s in (("Fuselage_L",-1),("Fuselage_R",1))},
                                                windows={s:[[round(c,4) for c in (*c_,*n_)] for _,_,(c_,n_) in w]
                                                         for s,w in window_sites.items()}),
                                           indent=2)+"\n")
scene.world=bpy.data.worlds.new("Studio")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Boeing747.blend"))
print("AIRFRAME:",len(groups),"assemblies;",len(joints),"joints")
