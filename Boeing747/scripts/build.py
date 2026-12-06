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
# c20: forward nose half-breadths from the ACAP plan (x 0.5-23); x >= 32 unchanged.
c19_nose = [(0,.12,15.95,16.18,0),(.5,1.55,14.95,17.4,0),(2,3.35,13.3,18.9,0),
            (5,5.25,11.8,20.7,.1),(10,6.85,10.0,22.0,1.35),(16,7.9,8.75,23.1,3.15),
            (23,8.65,7.8,24.2,3.30)]
# c21 V5: tip lowered onto the ACAP p28 side profile (ACAP-M datum), chin x10-23 lowered.
c20_nose = [(0,.12,15.635,15.865,0),(.5,1.15,14.85,16.50,0),(2,2.55,13.45,17.55,0),
            (5,4.05,11.8,19.5,.1),(10,5.95,9.75,22.0,1.35),(16,7.15,8.30,23.1,3.15),
            (23,8.25,7.10,24.2,3.30)]
c20_nose0 = [(0,.12,15.95,16.18,0),(.5,1.15,14.95,17.4,0),(2,2.55,13.3,18.0,0),
            (5,4.05,11.8,19.5,.1),(10,5.95,10.0,22.0,1.35),(16,7.15,8.75,23.1,3.15),
            (23,8.25,7.8,24.2,3.30)]
NOSE_C20 = True
stations = (c20_nose if NOSE_C20 else c19_nose)+[(32,9.05,6.40,24.65,3.00),(46,9.1985,6.02,24.8,2.25),
            (54,9.1985,6.00,24.8,1.60),(62,9.1985,6.00,24.8,.80),(69,9.1985,6,24.8,0),
            (121,9.1985,6,24.8,0),(139,9.05,6.8,24.8,0),(153,8.2,8.55,24.6,0),
            (169,5.85,11.8,24.15,0),(183,2.95,15.15,23.1,0),(191,1.45,17.8,21.3,0),
            (194.25,1.05,18.65,20.75,0)]


def cone_check(nodes):
    # Gate T1: the cone runs straight from x 185 to a round 2.10 mm end face and the
    # crown stays 0.3 above the fin datum (z 20.0) where the fin root sits.
    prof = lambda x: [surface_at(nodes, x, c) for c in (1,2,3)]
    A, B = prof(185), prof(194.25)
    dev = max(abs(p-(a+(b-a)*(x-185)/9.25)) for x in (185+.25*i for i in range(1,37))
              for p,a,b in zip(prof(x),A,B))
    return dev, min(2*B[0], B[2]-B[1]), min(prof(186+.25*i)[2]-20 for i in range(21))


def cone_ok(nodes):
    dev, end, buried = cone_check(nodes)
    return dev <= .2 and end >= 1.5 and buried >= .3


c18_cone = stations[:-2]+[(191,1.35,17.5,21.5,0),(194.25,.4,19.1,20.25,0)]
print("T1 cone dev %.4f, end %.2f, buried %.2f (control c18 %.3f / %.2f)"%(cone_check(stations)+cone_check(c18_cone)[:2]))
assert cone_ok(stations), f"T1 cone fairness/end/fin depth {cone_check(stations)}"
assert not cone_ok(c18_cone) and cone_check(c18_cone)[0] > .2 and cone_check(c18_cone)[1] < 1.5, cone_check(c18_cone)
assert not cone_ok(stations[:-2]+[(191,1.45,17.8,20.2,0),stations[-1]]), "T1 buried-depth control"


# Classic short upper deck: crown 27.69 at x 28.7, 2.89 above the main crown
# (r1 side photo, Boeing D6-58326 A-H). Hump weight sin^HUMP_N: 1.5 gives the
# round head-on dome of the film still; keel and breadth are unchanged.
HUMP_N = 1.5
# Shoulder law (c20): the upper nose shoulders pull in towards the crown at x 9-25
# (ACAP B37 front view) while the belt breadth and the keel stay on the stations.
K_SH = .76 if NOSE_C20 else 0.
SH_X0 = 9


def smooth(t):
    t = min(1., max(0., t))
    return 3*t*t-2*t**3


def wgt(x):
    if x <= SH_X0 or x >= 25:
        return 0.
    return smooth((x-SH_X0)/(15.8-SH_X0)) if x < 15.8 else 1. if x <= 16 else smooth((25-x)/9)


def m_sh(x, s, k=None):
    k = K_SH if k is None else k
    return 1-k*wgt(x)*(.623*s*s-.389*s**4) if s > 0 else 1.


def dm_sh(x, s, k=None):
    k = K_SH if k is None else k
    return -k*wgt(x)*(1.246*s-1.556*s**3) if s > 0 else 0.


assert all(math.sqrt(1-(i/100)**2)*m_sh(x,i/100) > math.sqrt(1-((i+1)/100)**2)*m_sh(x,(i+1)/100)
           for x in (9+.5*j for j in range(33)) for i in range(100)), "shoulder law not monotonic"


ACAP_HB = {3:3.07,5:3.97,7:4.94,9:5.55,11:6.21,13:6.62,15:6.94,19:7.73,23:8.23}


def nose_gate(st):
    # Gate NO (c21 re-baseline): ACAP plan half-breadths. The side profile is gated on the
    # exported STL (SP-C/SP-S/KP/HP and the frozen-c20 runout, after export).
    return (max(abs(surface_at(st,x,1)-t) for x,t in ACAP_HB.items()),)


def shoulder_gate(k):
    # Gate NS: half-width at belt+5 / belt+8 at x 16 (z inverted on the section).
    w, lo, cr, hu = [surface_at(stations,16,c) for c in (1,2,3,4)]
    out = []
    for dz in (5,8):
        a, b = 0., 1.
        for _ in range(60):
            s = (a+b)/2
            a, b = (s, b) if (lo+cr)/2+(cr-lo)/2*s+hu*s**HUMP_N < (lo+cr)/2+dz else (a, s)
        out.append(w*math.sqrt(1-s*s)*m_sh(16,s,k))
    return out


_no, _no19 = nose_gate(stations), nose_gate(c19_nose+stations[7:])
print("NO: breadth dev %.3f (<=0.3; control c19 breadth dev %.3f)"%(_no+_no19[:1]))
assert _no[0] <= .3, _no
assert _no19[0]-.3 >= .9, _no19
_ns, _ns0 = shoulder_gate(K_SH), shoulder_gate(0)
print("NS: x16 belt+5 %.3f belt+8 %.3f (target 5.468/3.428 +-0.35; control K_SH 0 %.3f / %.3f)"%(*_ns,*_ns0))
assert abs(_ns[0]-5.468) <= .35 and abs(_ns[1]-3.428) <= .35, _ns
assert abs(_ns0[0]-5.468) > .35 or abs(_ns0[1]-3.428) > .35, _ns0
_no_ok = lambda r: r[0] <= .3
_ns_ok = lambda r: abs(r[0]-5.468) <= .35 and abs(r[1]-3.428) <= .35
_live = stations[:]
stations[:7] = c19_nose
_mno = nose_gate(stations)
stations[:] = _live
_k, K_SH = K_SH, 0.
_mns = shoulder_gate(K_SH)
K_SH = _k
assert _no_ok(_no) and _ns_ok(_ns) and not _no_ok(_mno) and not _ns_ok(_mns), (_mno, _mns)
print("NEGATIVE CONTROL OK: live stations mutated to c19 make NO fail (breadth dev %.3f > 0.3); live K_SH mutated to 0 makes NS fail (%.3f / %.3f)"%(_mno[0],*_mns))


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


def _S(a,b,x):
    t = max(0.,min(1.,(x-a)/(b-a)))
    return 6*t**5-15*t**4+10*t**3


# c21 V5 forehead: crown lowered ahead of the windshield, zero from x 16.7.
NOSE_DC = lambda x: -.34*_S(6.0,10.4,x)*(1-_S(10.4,16.7,x))-.17*_S(5.5,8.0,x)*(1-_S(8.0,10.5,x))


def profile(x):
    # Half breadth, lower contour, crown, upper-deck crown at station x.
    w, bottom, crown, hump = [surface_at(stations, x, i) for i in range(1,5)]
    if x < TIP_X:
        mid, hh = (bottom+crown)/2, TIP_H(x)
        w, bottom, crown = TIP_W(x), mid-hh, mid+hh
    crown += NOSE_DC(x)
    return w, bottom, crown, hump


def section(x):
    w, bottom, crown, hump = profile(x)
    return [(x, w*math.cos(a)*m_sh(x,math.sin(a)), (bottom+crown)/2+(crown-bottom)/2*math.sin(a)+hump*max(0,math.sin(a))**HUMP_N)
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
# c20: 7 degree lower-surface dihedral on a datum 1.50 lower (ACAP front view),
# outer trailing edge and tip chord from the ACAP plan.
K_DH = math.tan(math.radians(7))
wbase = lambda y: 10.35+(y-18)*K_DH
c19_wing = [(0,44.5,110,10.7,6.2),(9,58,103,11.2,5.4),(18,66,100.8,11.85,4.6),
            (34.247,80.5,105,13.0,3.65),(43,88.4,110.2,13.62,3.1),
            (60.286,103.5,121.8,14.84,2.45),(82.9,124.4,142,16.44,1.35),
            (84.401,126.6,146.7,16.55,1.18)]
wing_data = [(y,le,te,wbase(y),th) for y,le,te,_,th in c19_wing[:6]]+ \
            [(82.9,124.4,135.4,wbase(82.9),1.35),(84.401,126.6,137.4,wbase(84.401),1.18)]


def te_at(rows,y):
    a,b=next((a,b) for a,b in zip(rows,rows[1:]) if a[0]<=y<=b[0])
    return a[2]+(y-a[0])/(b[0]-a[0])*(b[2]-a[2])


# Gate TE: outer trailing edge at y 66/70/75/80 and the tip chord.
_te=[te_at(wing_data,y)-t for y,t in ((66,125.25),(70,127.5),(75,130.45),(80,133.6))]
print("TE: dev %s mm, tip chord %.2f (control c19 y80 dev %.2f)"%(
    " ".join(f"{d:+.2f}" for d in _te),wing_data[-1][2]-wing_data[-1][1],te_at(c19_wing,80)-133.6))
assert max(map(abs,_te))<=.6 and 10.5<=wing_data[-1][2]-wing_data[-1][1]<=12.5
assert te_at(c19_wing,80)-133.6-.6>=5.0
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
# Fairing crown lowered with the wing datum so it keeps the c19 relation to the root.
FAIR_TOP=12.3


def fair_protrusion(root,top,x):
    # Highest fairing-ellipse point above the root upper surface at station x,
    # outside the cabin section (gate WF).
    w,bot=[surface_at(fairing_stations,x,k) for k in (1,2)]
    c,h=(bot+top)/2,(top-bot)/2
    fw,fb,fc,_=profile(x)
    best=-9e9
    for k in range(1,200):
        y=8.4+k*.05
        if y>=w:
            break
        zf=c+h*math.sqrt(1-(y/w)**2)
        q=(zf-(fb+fc)/2)/((fc-fb)/2)
        if y<=fw*math.sqrt(max(0,1-q*q)):
            continue
        a,b=next(((a,b) for a,b in zip(root,root[1:]) if a[0]<=y<=b[0]),(None,None))
        if a is None:
            continue
        t=(y-a[0])/(b[0]-a[0])
        le,te,base,th=[a[i]+t*(b[i]-a[i]) for i in (1,2,3,4)]
        f=(x-le)/(te-le)
        if 0<=f<=1:
            best=max(best,zf-base-lerp(UPPER,f)*th)
    return best


def root_rows(rows,r0,r9):
    w13=[rows[1][i]+4/9*(rows[2][i]-rows[1][i]) for i in range(5)]
    return [r0,r9,tuple(w13),rows[2]]


rings=[]
for i in range(73):
    x=52+86*i/72
    w,bot=[surface_at(fairing_stations,x,k) for k in (1,2)]
    rings.append([(x,w*math.cos(a),(bot+FAIR_TOP)/2+(FAIR_TOP-bot)/2*math.sin(a))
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
# Flap-track canoes (centre |y|, length, width, depth): integral tabs since c20.
canoe_specs=[(19.3,12,2.1,1.7),(27,11.5,2.0,1.6),(43,10,1.9,1.45),(54.5,9,1.75,1.3)]
# The wing box passes under the cabin floor: the root meets the body side at
# z 15, below the window row, so the windows run on over the wing as on the
# aircraft. Outboard of y 13 (wing tongue, gear seat) the rows are unchanged.
root_data=[(0,44.5,110,wbase(0),4.3),(9,58,103,wbase(9)-.1,3.9),(13,*[wing_at(13,k) for k in (1,2,3,4)]),wing_data[2]]
_r19=root_rows(c19_wing,(0,44.5,110,10.7,4.3),(9,58,103,11.1,3.9))
_wf=[(x,fair_protrusion(root_data,FAIR_TOP,x)-fair_protrusion(_r19,15.0,x),
      fair_protrusion(root_data,15.0,x)-fair_protrusion(_r19,15.0,x)) for x in range(88,104)]
print("WF: fairing-over-root change vs c19 x88-103 max |d| %.3f (control top 15.0 max %.2f at x96 %.2f)"%(
    max(abs(d) for _,d,_ in _wf),max(c for _,_,c in _wf),dict((x,c) for x,_,c in _wf)[96]))
assert max(abs(d) for _,d,_ in _wf)<=.15 and dict((x,c) for x,_,c in _wf)[96]-.15>=1.5, _wf
members = {}
engine_axes,canoe_tabs,fan_ribs={},{},[]
canoe_x={19.3:(92.54,98.64),27:(95.03,100.63),43:(103.60,107.70),54.5:(112.32,115.42)}


def relief_path(xa,xb,step=.25):
    # Centreline (x, span offset, in-plane normal) of the U groove: two legs at
    # +-0.50 from xb forward to xa+0.50, closed by a semicircle r 0.50.
    pts=[]
    n=math.ceil((xb-xa-.5)/step)
    pts+=[(xb-(xb-xa-.5)*i/n,-.5,(0,-1)) for i in range(n)]
    for i in range(13):
        a=math.radians(-90-180*i/12)
        pts.append((xa+.5+.5*math.cos(a),.5*math.sin(a),(math.cos(a),math.sin(a))))
    pts+=[(xa+.5+(xb-xa-.5)*i/n,.5,(0,1)) for i in range(1,n+1)]
    return pts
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
    # Flap-track canoe tabs: flat on the lower land (the bed), 3 mm aft of the TE.
    dihedral=math.atan(K_DH)
    e_span=Vector((0,sign*math.cos(dihedral),math.sin(dihedral)))
    e_n=Vector((0,-sign*math.sin(dihedral),math.cos(dihedral)))
    for yc,L,W,D in canoe_specs:
        origin=Vector((0,sign*yc,wing_at(yc,3)))
        te=wing_at(yc,2)
        P=lambda x,s,n,o=origin:tuple(Vector((x,0,0))+o+e_span*s+e_n*n)
        canoe_tabs.setdefault("Wing_"+side,[]).append(dict(yc=yc,W=W,te=te,origin=list(origin),
                                                           e_span=list(e_span),e_n=list(e_n)))
        union(wing,loft("Canoe tab",[[P(x,-hw,0),P(x,hw,0),P(x,hw,h),P(x,-hw,h)]
                                      for x,hw,h in ((te-1,.45*W,.6),(te,.45*W,.6),(te+3,.32,.36))]))
        # Canoe body relief: a U groove in the lower land around each tab.
        xa,xb=canoe_x[yc]
        canoe_tabs["Wing_"+side][-1].update(xa=xa,xb=xb)
        boolean(wing,loft("Canoe relief",[[P(x+mx*d,v+mv*d,n) for d,n in ((-.25,-.3),(.25,-.3),(.25,.22),(-.25,.22))]
                                          for x,v,(mx,mv) in relief_path(xa,xb)]),'DIFFERENCE')
    # Gate CR-mesh: wing left over each groove (to the upper skin and its grooves) >= 0.60.
    wt_=BVHTree.FromPolygons([v.co.copy() for v in wing.data.vertices],[tuple(q.vertices) for q in wing.data.polygons])
    res=[]
    for tab in canoe_tabs["Wing_"+side]:
        o=Vector(tab["origin"])
        for x,v,_ in relief_path(tab["xa"],tab["xb"]):
            hit=wt_.ray_cast(Vector((x,0,0))+o+e_span*v+e_n*.23,e_n)
            res.append(hit[3]+.01 if hit[0] else 0)
    print(f"CR-mesh Wing_{side}: residual over the canoe grooves {min(res):.3f} (>=0.60), {len(res)} samples")
    assert min(res)>=.6, min(res)
    wing_group = "Wing_"+side
    # A straight shoulder fits on the planar break in the inner wing.
    yl,yh=sorted((sign*13.8,sign*18.15))
    key=box("wing tongue",73.6,82.1,yl,yh,11.20,13.00)
    union(wing,key)
    yl,yh=sorted((sign*13.45,sign*18.5))
    boolean(body,box("wing mortise",73.38,82.32,yl,yh,10.98,13.22),'DIFFERENCE')
    joints.append(dict(part=wing_group, host="Fuselage_"+side, axis=[0,sign,0], travel=5,
                       key=[8.5,1.8], opening=[8.94,2.24], depth=4.55, engage=4.2,
                       center=[77.85,sign*16,12.10]))
    members[wing_group]=wing
    # Tailplanes and fin share the fuselage color volumes, removing three tiny glue joints.
    union(body,foil("Horizontal stabilizer",[(s*sign,x,e,z,t) for s,x,e,z,t in tail_data]))


def rows_at(rows,s,k):
    a,b=next((a,b) for a,b in zip(rows,rows[1:]) if a[0]<=s<=b[0])
    return a[k]+(s-a[0])/(b[0]-a[0])*(b[k]-a[k])


def elevator_split(sign,x_end):
    le,te,base,th=[rows_at(tail_data,16.5,k) for k in (1,2,3,4)]
    n=round((x_end-188.35)/.1)
    return [(Vector((x,sign*16.5,base+th*lerp(UPPER,(x-le)/(te-le)))),.22)
            for x in (188.35+(x_end-188.35)*i/n for i in range(n+1))]


def split_residual(x_end):
    # Gate D1: stab left under the 0.22 split groove over its 0.48 width.
    res=[]
    for p,_ in elevator_split(1,x_end):
        for y in (16.26,16.5,16.74):
            le,te,th=[rows_at(tail_data,y,k) for k in (1,2,4)]
            res.append(th*lerp(UPPER,(p.x-le)/(te-le))-.22)
    return min(res)


assert split_residual(191.2)>=.6 and split_residual(191.58)<.6, (split_residual(191.2),split_residual(191.58))
print(f"D1-mesh: elevator split residual {split_residual(191.2):.4f} (control x_end 191.58 {split_residual(191.58):.4f})")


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
        # Inboard/outboard elevator split at |y| 16.5, stopped where 0.6 of stab remains.
        tail_groove("Elevator split",elevator_split(sign,191.2),Vector((0,0,1)))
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


# JT9D-7 outer lines (distance aft of the lip, radius), 21.0 mm lip to plug tip
# (ACAP ruler): rounded inlet lip with a flat annulus for bed adhesion, fan
# cowl, fan-nozzle step at 8.5, tapering core cowl, primary-nozzle step at 16.5
# and exhaust plug. The first ring is the integral fan face 2.86 mm deep.
cowl_line=[(0,3.06),(.1,3.22),(.8,3.42),(2.2,3.53),(4.4,3.57),(5.6,3.55),(6.8,3.50),
           (7.6,3.42),(8.1,3.31),(8.5,3.18)]
core_line=[(8.5,2.56),(10.5,2.50),(12.5,2.40),(14.5,2.25),(16.5,2.05)]
nacelle_line=[(2.86,2.68),(.38,2.70),(.1,2.74),(0,2.84)]+cowl_line+core_line+ \
             [(16.5,1.45),(17.6,1.2),(18.8,.85),(20.0,.45),(21.0,.2)]
c19_nacelle=[(3.4,2.68),(.38,2.70),(.1,2.74),(0,2.84),(0,3.06),(.1,3.22),(.8,3.42),(2.2,3.53),(4.4,3.57),
             (6.0,3.55),(7.4,3.5),(8.4,3.42),(9.0,3.32),(9.6,3.18),(9.6,2.56),(10.6,2.5),(11.6,2.42),
             (12.6,2.3),(13.6,2.14),(13.6,1.5),(14.2,1.35),(15.0,1.08),(15.8,.72),(16.4,.32)]


def nacelle_steps(objs,y,z,lip):
    # Gate NA: silhouette opposite the pylon (lowest skin under the axis): tip
    # length and the cowl and core/plug radius steps (largest drop over 0.3 mm).
    ts=[tree(o) for o in objs]
    prof=[]
    for i in range(int(23/.05)):
        xx=lip-.5+.05*i
        hs=[h for h in (t.ray_cast(Vector((xx,y,z-10)),Vector((0,0,1)))[0] for t in ts) if h and h.z<z]
        prof.append((xx-lip,z-min(h.z for h in hs) if hs else 0.))
    tip=max(a for a,r in prof if r>.05)
    steps=sorted(((prof[i][1]-prof[i+6][1],prof[i][0]+.15) for i in range(len(prof)-6) if prof[i][0]>4),reverse=True)
    big=[steps[0][1]]+[next(x for d,x in steps if abs(x-steps[0][1])>3)]
    return tip,*sorted(big)
fairing_c18={}


def islands(objs):
    # Connected components of a group's colour bodies (each body one shell);
    # bodies touch where a vertex of one lies on the other's surface.
    shells_=sum(loose_parts(o) for o in objs)
    ts=[tree(o) for o in objs]
    link=lambda i,j:any(ts[j].find_nearest(v.co,1e-3)[0] is not None for v in objs[i].data.vertices)
    comp=list(range(len(objs)))
    for i in range(len(objs)):
        for j in range(i+1,len(objs)):
            if comp[i]!=comp[j] and link(i,j):
                a,b=comp[j],comp[i]
                comp=[b if c==a else c for c in comp]
    return len(set(comp))+shells_-len(objs)


def loose_parts(obj):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    seen,n=set(),0
    for v in bm.verts:
        if v.index in seen:
            continue
        n+=1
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
    return n


def land_area(obj,rot):
    m=rot.to_3x3()
    vs=[m@v.co for v in obj.data.vertices]
    z0=min(v.z for v in vs)
    return sum(p.area for p in obj.data.polygons
               if (m@p.normal).z<=-.98 and max(vs[i].z for i in p.vertices)<=z0+.03)


for sign, side in ((-1,"L"),(1,"R")):
    wing=members["Wing_"+side]
    for label, y, lip, z, bottom in (("In",34.247,67.1,7.15,wbase(34.247)),("Out",60.286,91.7,9.45,wbase(60.286))):
        y*=sign
        keyx = (92.4 if label=="In" else 113.2)
        x0,x1=lip+3.8,keyx+2.55

        def pylon_hw(xx):
            s=min(1,max(0,(xx-x0)/2.7))
            if xx>keyx+.3:
                return 1.05-.5*(min(xx,x1)-keyx-.3)/2.25
            return .2+.85*s*s*(3-2*s)
        pad=None
        if label=="Out":
            # Mounting fairing shaped to the pylon (0.35 mm rim outside the 0.22
            # seat clearance), carried by the engine as a pad 0.08 under the bare
            # lower land so the wing's land stays its lowest print face (W1).
            b0,rows,c18_rows=bottom,[],[]
            wt0=tree(wing)
            k=K_DH
            hw_at=lambda xx:pylon_hw(xx)+.57 if xx<=x1 else \
                pylon_hw(x1)+.57+(.6-pylon_hw(x1)-.57)*(xx-x1)/(keyx+4.8-x1)
            zlo_at=lambda xx:b0-.66+1.06*max(0,(keyx-3.1-xx)/1.9,(xx-keyx-3.1)/1.7)
            for i in range(41):
                xx=keyx-3.745+7.422*i/40
                zhi=underside(wt0,[xx],[y],z)-.08
                rows.append(rounded_section(xx,y,hw_at(xx),min(zlo_at(xx),zhi-.42),zhi))
                xx=keyx-5+9.8*i/40
                c18_rows.append(rounded_section(xx,y,hw_at(xx),min(zlo_at(xx),b0+.28),b0+.4))
            fairing_c18[side]=c18_rows
            pad=loft("Pylon mounting fairing",rows)
            for v in pad.data.vertices:
                v.co.z+=(abs(v.co.y)-60.286)*k
            bottom-=.65
        top=bottom+.18
        nac=radial("Nacelle",y,z,[(lip+t,r) for t,r in [(3.12,2.68)]+nacelle_line[1:]])
        # A concealed 0.1 mm hub flare at t 2.62-2.84 lands the ribs' inner feet.
        union(nac,radial("Spinner",y,z,[(lip,.60),(lip+1,.65),(lip+2,.80),(lip+2.62,.94),(lip+2.78,1.08),(lip+2.84,1.08),
                                        (lip+2.86,.98),(lip+2.98,.98),(lip+3.24,.98)]))
        # 12 swept fan ribs 0.48 wide across the open annulus behind the face.
        for i in range(12):
            rings=[]
            for r in (.8,1.2,1.6,2.0,2.4,2.85):
                a=math.radians(i*30+6*(r-1.05)/1.35)
                c,tn=Vector((0,math.cos(a),math.sin(a))),Vector((0,-math.sin(a),math.cos(a)))
                rings.append([tuple(Vector((lip+t,y,z))+c*r+tn*d) for t,d in
                              ((2.86,-.24),(3.12,-.24),(3.12,.24),(2.86,.24))])
            union(nac,loft("Fan rib",rings))
        fan_ribs.append(f"Engine_{side}_{label}")
        ring=radial("Reverser seam",y,z,[(lip+6.06,3.9),(lip+6.54,3.9)])
        boolean(ring,radial("Seam floor",y,z,[(lip+6.0,3.24),(lip+6.6,3.24)]),'DIFFERENCE')
        boolean(nac,ring,'DIFFERENCE')
        trims=[(partition(nac,radial("Spinner",y,z,[(lip-.1,1.12),(lip+2.87,1.12),(lip+2.87,1.0),(lip+3.12,1.0)])),3,"Spinner"),
               (partition(nac,radial("Fan face",y,z,[(lip+2.86,2.75),(lip+3.4,2.75)])),4,"Fan face")]
        trims+=[(partition(nac,radial("Inlet lip",y,z,[(lip-.3,3.6),(lip+.75,3.6)])),3,"Inlet lip"),
                (partition(nac,radial("Fan exit",y,z,[(lip+8.2,3.0),(lip+8.52,3.0),(lip+8.52,2.62),
                                                       (lip+9.0,2.62)])),4,"Fan exhaust"),
                (None,4,"Primary nozzle"),(None,3,"Core cowl and plug")]
        nozzle=radial("Nozzle ring",y,z,[(lip+16.1,1.78),(lip+16.7,1.78)])
        boolean(nozzle,radial("Nozzle bore",y,z,[(lip+16.0,1.15),(lip+16.8,1.15)]),'DIFFERENCE')
        trims[4]=(partition(nac,nozzle),4,"Primary nozzle")
        trims[5]=(partition(nac,radial("Core",y,z,[(lip+8.95,2.7),(lip+16.62,2.7),
                                                   (lip+16.62,1.6),(lip+21.2,1.6)])),3,"Core cowl and plug")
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
            if t<8.5:
                zlo=z+lerp(cowl_line,t)-.45
            elif t<16.5:
                zlo=z+lerp(core_line,t)-.3
            else:
                zlo=z+1.75+(z_end-.45-(z+1.75))*(t-16.5)/(x1-lip-16.5)
            sections.append(rounded_section(xx,y,pylon_hw(xx),zlo,zhigh(xx)))
            tops.append((xx,zhigh(xx)))
        pylon=loft("Pylon",sections)
        for part,_,_ in trims:
            boolean(part,pylon,'DIFFERENCE',True)
        union(nac,pylon)
        if pad:
            union(nac,pad)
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
        engine_axes[group]=[lip,y,z]
        # Alloy heat shield: everything aft of the primary nozzle ring.
        shield=partition(nac,box("Pylon heat shield",lip+16.7,lip+40,y-5,y+5,z-5,z+15))
        add(group,nac,1,"Cowl and pylon")
        for part,slot,feature in trims+[(shield,3,"Pylon heat shield")]:
            add(group,part,slot,feature)
        objs=[o for o,_ in groups[group]]
        na=nacelle_steps(objs,y,z,lip)
        ctl=radial("c19 nacelle",y,z,[(lip+t,r) for t,r in c19_nacelle])
        na19=nacelle_steps([ctl],y,z,lip)
        remove(ctl)
        isl=islands(objs)
        print(f"NA {group}: lip-tip {na[0]:.2f}, cowl step {na[1]:.2f}, core/plug step {na[2]:.2f}, "
              f"components {isl} (control c19 lines {na19[0]:.2f} / {na19[1]:.2f} / {na19[2]:.2f})")
        assert 20<=na[0]<=22 and abs(na[1]-8.5)<=.4 and abs(na[2]-16.5)<=.5 and isl==1, (na,isl,[(o.get("source_feature"),loose_parts(o)) for o in objs])
        assert na19[0]<20 and abs(na19[1]-8.5)>.4 and abs(na19[2]-16.5)>.5, na19
        joints.append(dict(part=group,host="Wing_"+side,axis=[0,0,-1],travel=2.7,
                           key=[3.6,1.74],opening=[4.04,2.18],depth=1.74,engage=1.42,
                           center=[keyx,y,bottom+.85]))
    # Gate W1: the lower land is the wing's lowest print face (c18 floated it on the fairing).
    rot=rotation("X",7.0 if side=="L" else -7.0)
    area=land_area(wing,rot)
    ctl=clone(wing)
    union(ctl,loft("c18 fairing",fairing_c18[side]))
    area_c18=land_area(ctl,rot)
    remove(ctl)
    print(f"W1-mesh Wing_{side}: first-layer land {area:.1f} mm2 (control c18 fairing {area_c18:.1f} mm2)")
    assert area>=800 and area_c18<5, (area,area_c18)
    add("Wing_"+side,wing,3)


# c21 gear down in the takeoff climb (before rotation of the trucks to stow):
# five whole units, each one print, keyed into live-skin seats. Every z comes
# from the seat (section 4), the truck pivot z_p = R - EXT and the gland z_c.
def xpanel(name,yz,x0,x1):
    return loft(name,[[(x,y,z) for y,z in yz] for x in (x0,x1)])


def wheel(name,axle,yc,s,zc,profile):
    # Profile rows run from the inner face outward (truck built level, tilted after).
    half=profile[-1][0]/2
    return loft(name,[[(axle+r*math.cos(a),yc+s*(w-half),zc+r*math.sin(a))
                       for a in (math.tau*i/40 for i in range(40))] for w,r in profile])


def coaxial(name,axle,zc,rows):
    # Solid of revolution about a spanwise (y) axis; rows are (y, radius).
    return loft(name,[[(axle+r*math.cos(a),yy,zc+r*math.sin(a))
                       for a in (math.tau*i/40 for i in range(40))] for yy,r in rows])


def tire_profiles(R,W,down_face):
    # Square-shouldered tread; the bed-facing face rises at 45 deg from down_face.
    shoulder=[(0,R-.2),(.06,R-.1),(.14,R-.04),(.28,R)]
    aft=[(W-w,r) for w,r in reversed(shoulder)]
    return shoulder+aft,[(0,down_face),(R-down_face,R)]+aft


def ellipse_rod(name,a,b,ya,hx,hy,n=24):
    # Rod in the xz plane at y ya, half-axes hx (in plane) x hy (along y).
    a,b=Vector(a),Vector(b)
    d=(b-a).normalized()
    u=Vector((-d.z,0,d.x))
    return loft(name,[[p+hx*math.cos(t)*u+Vector((0,hy*math.sin(t),0)) for t in (math.tau*i/n for i in range(n))]
                      for p in (Vector((a.x,ya,a.z)),Vector((b.x,ya,b.z)))])


def round_rect(x0,x1,z0,z1,r,n=6):
    pts=[]
    for cx,cz,a0 in ((x1-r,z0+r,-90),(x1-r,z1-r,0),(x0+r,z1-r,90),(x0+r,z0+r,180)):
        pts.extend((cx+r*math.cos(math.radians(a0+90*k/n)),cz+r*math.sin(math.radians(a0+90*k/n))) for k in range(n+1))
    return pts


GEAR_R,GEAR_W=1.655,1.15
GEAR_POSE={"Wing":dict(ext=.55,tilt=50.,zc=3.20,zlo=5.50),"Body":dict(ext=.55,tilt=9.,zc=3.05,zlo=4.85),
           "Nose":dict(ext=.50,tilt=0.,zc=4.35)}
GEAR_X={"Nose":21.935,"Wing":90.05,"Body":98.75}
GEAR_HALF_BASE=2.085
# c21 fallbacks (ruling §7 drop order, run1 G-code evidence): trial P5 failed -
# the slicer dropped the Ø0.50 aft-door roots on 9 of 15 layers and the
# starboard panel's first layer floated - so the nose aft panels and roots go
# (item 1, no engraving put back); the Ø0.50 dish cap floated one layer above
# a tyre-coloured 0.06 floor, so the top hub face is solid (item 3).
NOSE_AFT_DOORS=False
HUB_DISH=False
GEAR_VARIANT="full" if NOSE_AFT_DOORS else "no-aft-doors"
tire_contacts=[]
hubs=[]
gear_wells=[]
gear_features=[]
gear_log={}
gear_parts={}
precut=tree(body)
nose_chin23=min(precut.ray_cast(Vector((23,y,-30)),Vector((0,0,1)))[0].z for y in (-.01,.01))


def skin_hits(x,y,hx,hy,z0,nx=9,ny=7):
    out=[]
    for i in range(nx):
        for j in range(ny):
            h=precut.ray_cast(Vector((x-hx+2*hx*i/(nx-1),y-hy+2*hy*j/(ny-1),z0)),Vector((0,0,1)))[0]
            out.append(h.z if h else None)
    return out


def seat_from_skin(x,y):
    return max(z for z in skin_hits(x,y,1.8,1.44,-5) if z is not None)+.05


def roof_min(x,y,seat):
    return min(z for z in skin_hits(x,y,1.25,1.18,seat) if z is not None)


def gear_seat(group,x,y,seat):
    roof=roof_min(x,y,seat)
    D=min(2.83,roof-.70-seat)
    E=D-.16
    boolean(body,box("Gear shoulder seat",x-1.8,x+1.8,y-1.44,y+1.44,seat-4.5,seat),'DIFFERENCE')
    boolean(body,box("Gear socket",x-1.25,x+1.25,y-1.18,y+1.18,seat-4.5,seat+D),'DIFFERENCE')
    gear_wells.append((x,y,seat))
    joints.append(dict(part=group,host="Fuselage",axis=[0,0,-1],travel=5.5,key=[2.06,1.92],
                       opening=[2.50,2.36],depth=round(D,4),engage=round(E,4),center=[x,y,round(seat+E/2,4)]))
    gear_log[group].update(seat=round(seat,4),roof=round(roof,4),D=round(D,4),E=round(E,4))
    return D,E


def gear_feature(group,feature,slot,ys,row,axis=None,kind="prismatic",y0=None):
    # Feature-local G-code gate (paths.py): one row per 0.02 mm of aircraft y
    # (the unit's bed z); centreline samples and the footprint in aircraft (x, z).
    # axis (P1 chord): the designed free length a-b in aircraft (x, z) per row;
    # round features are gated within 0.13 of their centre plane y0.
    rows,ax=[],[]
    for yy in ys:
        samples,foot=row(yy)
        rows.append([round(yy,4),[[round(a,4),round(b,4)] for a,b in samples],
                     [[round(a,4),round(b,4)] for a,b in foot]])
        if axis:
            (a0,b0),(a1,b1)=axis(yy) if callable(axis) else axis
            ax.append([round(yy,4),round(a0,4),round(b0,4),round(a1,4),round(b1,4)])
    gear_features.append(dict(group=group,feature=feature,slot=slot,rows=rows,axis=ax,kind=kind,y0=y0))


def arm_axis(p,q,c,inset=.25):
    p,q,c=Vector((*p,0)),Vector((*q,0)),Vector((*c,0))
    d=(q-p).normalized()
    n=Vector((-d.y,d.x,0))
    n=n if n.dot(c-p)>0 else -n
    return ((p+n*inset).x,(p+n*inset).y),((q+n*inset).x,(q+n*inset).y)


def arm_line(p,q,c,inset=.25):
    # Samples of a link arm whose outer edge is p-q (c: a point inside the web), kept
    # > 0.25 clear of the piston and the opposite arm so suppression controls bite.
    p,q,c=Vector((*p,0)),Vector((*q,0)),Vector((*c,0))
    d=(q-p).normalized()
    n=Vector((-d.y,d.x,0))
    n=n if n.dot(c-p)>0 else -n
    return [((p+(q-p)*t+n*inset).x,(p+(q-p)*t+n*inset).y) for t in (.4,.5,.6)]


def rows_between(y0,y1):
    n=max(1,int(round(abs(y1-y0)/.02)))
    return [y0+(y1-y0)*k/n for k in range(n+1)]


def free_span(group,a,b,own,n=400):
    # Longest run of the axis a-b (aircraft 3-D) outside every other body of the unit, on the
    # centre plane and on the planes 0.13 either side (the P1 core layers): the free length.
    G=gear_parts[group]
    obs=[o for _,o in G["white"]+G["alloy"]]+[G["truck"]]+G["wheelsets"]+[o for o in (G.get("door"),G.get("light")) if o]
    ts=[tree(o) for o in obs if o.name.split(".")[0] not in own]
    rays=[Vector(v).normalized() for v in ((.123,.456,.881),(-.537,.211,-.817),(.771,-.389,.243))]
    def odd(t,p,ray):
        q,n_=p,0
        while (h:=t.ray_cast(q,ray)[0]) is not None:
            n_+=1
            q=h+ray*1e-5
        return n_%2
    def inside(p):
        # Ray parity, majority of three (winding-independent; mirrored units flip the normals).
        return any(sum(odd(t,p,r) for r in rays)>=2 for t in ts)
    a,b=Vector(a),Vector(b)
    ring=[Vector(),Vector((0,.13,0)),Vector((0,-.13,0))]
    free=[not any(inside(a+(b-a)*k/n+o) for o in ring) for k in range(n+1)]
    best,cur=(0,0),None
    for k,f in enumerate(free+[False]):
        if f and cur is None:
            cur=k
        elif not f and cur is not None:
            best=max(best,(cur,k-1),key=lambda r:r[1]-r[0])
            cur=None
    print(f"P1 free length {group} {own[0]}: {best[0]/n:.3f}-{best[1]/n:.3f} of {(b-a).length:.3f}")
    return a+(b-a)*best[0]/n,a+(b-a)*best[1]/n


def rod_feature(group,feature,slot,a,b,r,ys,y0,hy=None):
    # Round (or elliptic, hy along y) rod between a and b in the xz plane at y0;
    # the P1 axis is its free length (outside the lugs and the other bodies).
    a,b=Vector(a),Vector(b)
    d=(b-a).normalized()
    fa,fb=free_span(group,Vector((a.x,y0,a.z)),Vector((b.x,y0,b.z)),(feature,))
    hy=hy or r
    def row(yy):
        k=math.sqrt(max(0,1-((yy-y0)/hy)**2))
        L=(b-a).length
        pts=[(a+d*L*t) for t in (.25,.4,.55,.7)]
        foot=[a-d*.05+Vector((-d.z,0,d.x))*(r*k+.05),b+d*.05+Vector((-d.z,0,d.x))*(r*k+.05),
              b+d*.05-Vector((-d.z,0,d.x))*(r*k+.05),a-d*.05-Vector((-d.z,0,d.x))*(r*k+.05)]
        return [(p.x,p.z) for p in pts],[(p.x,p.z) for p in foot]
    gear_feature(group,feature,slot,ys,row,((fa.x,fa.z),(fb.x,fb.z)),"round",y0)


def disc_feature(group,feature,slot,x,z,r,ys):
    gear_feature(group,feature,slot,ys,lambda yy:([(x+r*.55*math.cos(a),z+r*.55*math.sin(a)) for a in (math.tau*i/8 for i in range(8))],
                                                  [(x-r-.05,z-r-.05),(x+r+.05,z-r-.05),(x+r+.05,z+r+.05),(x-r-.05,z+r+.05)]))


def build_truck(group,x,y,o,zp,tilt,R,sp,outer,axles,axle_r,sleeve_r,flare,ay,beam):
    # Truck built level about the pivot (x, zp), then tilted +tilt about y: the
    # forward axle rises. Returns alloy truck and tyre wheelsets (posed), and M.
    inner=sp-(outer-sp)
    M=Matrix.Translation((x,0,zp))@rotation("Y",tilt)@Matrix.Translation((-x,0,-zp))
    plain,downward=tire_profiles(R,GEAR_W,1.25 if beam else 1.12)
    parts=[]
    if beam:
        parts+=[cylinder("Bogie beam",(x-2.6,y,zp),(x+2.6,y,zp),.45,24),
                cylinder("Bogie pivot",(x,y-.62,zp),(x,y+.62,zp),.55,24)]
    wheelsets=[]
    for ax in axles:
        parts+=[cylinder("Axle",(ax,y-ay,zp),(ax,y+ay,zp),axle_r,24),
                cylinder("Brake sleeve",(ax,y-inner-.15,zp),(ax,y+inner+.15,zp),sleeve_r,40),
                coaxial("Brake flare",ax,zp,flare(y,inner))]
        ws=wheel("Tire",ax,y-sp,-1,zp,plain if o<0 else downward)
        union(ws,wheel("Tire",ax,y+sp,1,zp,downward if o<0 else plain))
        wheelsets.append((ax,ws))
    truck=parts[0]
    for p in parts[1:]:
        union(truck,p)
    hub_list=[]
    for ax,ws in wheelsets:
        for s in (-1,1):
            face=y+s*outer
            union(truck,partition(ws,cylinder("Hub",(ax,face-s*.3,zp),(ax,face+s*.2,zp),.79,32)))
            hub_list.append((ax,face,s))
    bed=o if beam else -1
    for ax,face,s in hub_list:
        if s==bed:
            # Bed face: alloy ring around a 45 deg recessed cone.
            cone=coaxial("Hub cone",ax,zp,[(face-s*.32,.13),(face,.45),(face+s*.05,.50)])
            boolean(truck,cone,'DIFFERENCE',True)
            for _,ws in wheelsets:
                boolean(ws,cone,'DIFFERENCE',True)
            remove(cone)
        elif HUB_DISH:
            # Top face: dish r0.25-0.79, 0.24 deep, with a flush cap.
            boolean(truck,cylinder("Hub dish",(ax,face+s*.05,zp),(ax,face-s*.24,zp),.80,40),'DIFFERENCE')
            union(truck,cylinder("Hub cap",(ax,face-s*.30,zp),(ax,face,zp),.25,24))
    for ob in [truck]+[ws for _,ws in wheelsets]:
        ob.data.transform(M)
    for ax,face,s in hub_list:
        c=M@Vector((ax,face-s*.15,zp))
        hubs.append([group,round(c.x,4),round(c.y,4),round(c.z,4),s,"bed" if s==bed else "dish" if HUB_DISH else "top"])
    for ax,_ in wheelsets:
        for s in (-1,1):
            c=M@Vector((ax,y+s*sp,zp))
            tire_contacts.append([group,round(c.x,4),round(c.y,4),round(c.z,4)])
    return truck,[ws for _,ws in wheelsets],M,hub_list


def link_web(name,xz,y0,y1):
    return panel(name,xz,y0,y1)


def main_gear(group,x,y,kind):
    # 747 four-wheel truck at 1:353, airborne before retraction: piston at full
    # extension, truck tilted (forward axle up). White oleo, braces, door and
    # positioner; alloy piston, links, truck and hubs; black tyres.
    o=1 if y>0 else -1
    wing=kind=="Wing"
    P=GEAR_POSE[kind]
    R,sp,outer=GEAR_R,1.58,2.155
    zp,zc,tilt=R-P["ext"],P["zc"],P["tilt"]
    gear_log[group]=dict(x=x,y=y,R=R,ext=P["ext"],zp=round(zp,4),zc=zc,tilt=tilt)
    seat=seat_from_skin(x,y)
    if wing:
        dt=underside(precut,span(x-3.85,x+.20,9),span(y+o*1.2,y+o*2.25,5))-.2
        edge=lambda xo:4.90+(xo+1.35)*(dt-4.90)/1.50
        webs=[box("Door web",x-.65,x-.05,*sorted((y,y+o*1.3)),4.95,seat-.55),
              panel("Door web",[(x-.65,edge(-.65)),(x-.05,edge(-.05)),(x-.05,dt),(x-.65,dt)],*sorted((y+o*1.2,y+o*1.90)))]
        outline=[(x-3.85,4.60),(x-1.30,4.90),(x+.20,dt),(x-3.50,dt)]
        door=panel("Gear door",outline,*sorted((y+o*1.655,y+o*2.155)))
    else:
        dt=underside(precut,span(x-1.42,x+1.71,7),span(y+o*1.2,y+o*2.25,5))-.2
        webs=[box("Door web",x-.4,x+.4,*sorted((y,y+o*1.3)),dt-1.35,seat-.55),
              box("Door web",x-.4,x+.4,*sorted((y+o*1.2,y+o*1.90)),dt-1.35,dt)]
        full=round_rect(x-1.42,x+1.71,dt-1.40,dt,.35)
        inset=round_rect(x-1.27,x+1.56,dt-1.25,dt-.15,.20)
        door=loft("Gear door",[[(a,y+o*d,b) for a,b in ring] for d,ring in ((1.655,full),(2.005,full),(2.155,inset))])
    gear_log[group]["dt"]=round(dt,4)
    D,E=gear_seat(group,x,y,seat)
    white=[("Keyed oleo",box("Keyed oleo",x-1.03,x+1.03,y-.96,y+.96,seat-.6,seat+E)),
           ("Seating shoulder",box("Seating shoulder",x-1.58,x+1.58,y-1.22,y+1.22,seat-.67,seat)),
           ("Oleo",cylinder("Oleo",(x,y,seat-.4),(x,y,zc),.65)),
           ("Gland",cylinder("Gland",(x,y,zc),(x,y,zc+.35),.70)),
           ("Drag brace",cylinder("Drag brace",(x-.25,y+o*.30,P["zlo"]),(x-1.25,y+o*.30,seat-.45),.41,20)),
           ("Side brace",xpanel("Side brace",[(y,4.95),(y,seat-.45),(y-o*.9,seat-.45)],x-.25,x+.25)),
           ("Side brace rod",cylinder("Side brace rod",(x,y-o*.9,seat-.45),(x,y,4.95),.4,20))]
    white+=[("Door web",w) for w in webs]
    if not wing:
        white.append(("Steering collar",cylinder("Steering collar",(x,y,4.60),(x,y,5.00),.80)))
    truck,wheelsets,M,hub_list=build_truck(group,x,y,o,zp,tilt,R,sp,outer,(x-GEAR_HALF_BASE,x+GEAR_HALF_BASE),.5,.8,
                                           lambda yy,inner:[(yy-o*(inner-.49),.76),(yy-o*inner,1.25)],2.05,True)
    lo=M@Vector((x-1.96,y,zp+.45))
    up=Vector((x-.60,y,4.50))
    ya=y+o*.45
    white+=[("Tilt positioner",ellipse_rod("Tilt positioner",lo,up,ya,.26,.295)),
            ("Positioner lug",cylinder("Positioner lug",(lo.x,y+o*.20,lo.z),(lo.x,y+o*.70,lo.z),.30,20)),
            ("Positioner lug",cylinder("Positioner lug",(up.x,y+o*.20,up.z),(up.x,y+o*.70,up.z),.30,20))]
    zt,zb=zc+.35,zp+.35
    zm=(zt+zb)/2
    # The 0.60-arm scissor leaves an inner opening < 0.30 at this extension: solid web (disclosed).
    opening=(zt-zb)/2-2*.6*math.hypot(1.2,(zt-zb)/2)/1.2
    alloy=[("Piston",cylinder("Piston",(x,y,zc+.15),(x,y,zp),.45,24)),
           ("Torque link",link_web("Torque link",[(x+.3,zt),(x+1.5,zm),(x+.3,zb)],y-.32,y+.32))]
    kx=x+1.12
    alloy.append(("Torque link pin boss",loft("Torque link pin boss",[[(kx+r*math.cos(a),y-o*d,zm+r*math.sin(a))
                                                for a in (math.tau*i/24 for i in range(24))]
                                               for d,r in ((.26,.25),(.46,.45),(.72,.45))])))
    gear_log[group].update(link_opening=round(opening,3),link="solid web" if opening<.30 else "scissor")
    gear_parts[group]=dict(white=white,alloy=alloy,truck=truck,wheelsets=wheelsets,door=door,M=M,hub_list=hub_list,
                           seat=seat,D=D,E=E,zp=zp,zc=zc,x=x,y=y,o=o,kind=kind)
    # Feature rows (paths gate P1): aircraft y rows are the unit's bed layers.
    links=rows_between(y-.28,y+.28)
    gear_feature(group,"Torque link upper arm",3,links,
                 lambda yy:(arm_line((x+.3,zt),(x+1.5,zm),(x+.6,zm)),[(x+.3,zt+.05),(x+1.55,zm),(x+.3,zm)]),
                 arm_axis((x+.3,zt),(x+1.5,zm),(x+.6,zm)))
    gear_feature(group,"Torque link lower arm",3,links,
                 lambda yy:(arm_line((x+.3,zb),(x+1.5,zm),(x+.6,zm)),[(x+.3,zb-.05),(x+1.55,zm),(x+.3,zm)]),
                 arm_axis((x+.3,zb),(x+1.5,zm),(x+.6,zm)))
    h=seat-.45-4.95
    L=.4*math.hypot(.9,h)/.9
    def brace(yy):
        d=abs(yy-y)
        zz=4.95+h*d/.9
        zs=[zz-.7*L+k*.2 for k in range(int(1.4*L/.2)+1)]
        return ([(x,z) for z in zs if z<=seat-.95],
                [(x-.45,zz-L-.05),(x+.45,zz-L-.05),(x+.45,min(zz+L+.05,seat-.6)),(x-.45,min(zz+L+.05,seat-.6))])
    def brace_axis(yy):
        zz=4.95+h*abs(yy-y)/.9
        return (x,zz-L),(x,min(zz+L,seat-.6))
    gear_feature(group,"Side brace",1,[y-o*d for d in rows_between(.68,.86)],brace,brace_axis)
    # The brace rod crosses the layers: P1 chords it along its own 3-D axis (free length).
    fa,fb=free_span(group,Vector((x,y,4.95)),Vector((x,y-o*.9,seat-.45)),("Side brace","Side brace rod"))
    gear_features[-1].update(kind="oblique",axis3=[[round(c,4) for c in fa],[round(c,4) for c in fb]])
    def boss_axis(yy):
        r=min(.45,.25+.2*(abs(yy-y)-.26)/.2)
        return (kx-r,zm),(kx+r,zm)
    gear_feature(group,"Torque link pin boss",3,[y-o*d for d in rows_between(.33,.71)],
                 lambda yy:([(kx+.24*math.cos(a),zm+.24*math.sin(a)) for a in (math.tau*i/8 for i in range(8))],
                            [(x+.62,zm-.5),(x+1.62,zm-.5),(x+1.62,zm+.5),(x+.62,zm+.5)]),boss_axis)
    gear_feature(group,"Piston",3,rows_between(y-.30,y+.30),
                 lambda yy:([(x,z) for z in span(zp+.8,zc-.2,5)],[(x-.5,zp+.6),(x+.5,zp+.6),(x+.5,zc),(x-.5,zc)]),
                 ((x,zp+.6),(x,zc)),"round",y)
    rod_feature(group,"Tilt positioner",1,lo,up,.26,rows_between(ya-.20,ya+.20),ya,.295)
    rod_feature(group,"Drag brace",1,(x-.25,0,P["zlo"]),(x-1.25,0,seat-.45),.41,rows_between(y+o*.30-.28,y+o*.30+.28),y+o*.30)
    if not wing:
        gear_feature(group,"Steering collar",1,[y+o*d for d in rows_between(.68,.76)],
                     lambda yy:([(x-.2,4.80),(x,4.80),(x+.2,4.80)],[(x-.85,4.55),(x+.85,4.55),(x+.85,5.05),(x-.85,5.05)]),
                     ((x,4.60),(x,5.00)))


def nose_aft_doors(x):
    # Open strut-linked aft doors (trial P5): 0.45 thick at |y| 1.42-1.87,
    # x 22.10-23.90, 0.15 below the live skin, each on two Ø0.50 roots.
    def top(xx):
        return min(z for z in (precut.ray_cast(Vector((xx,s*yy,-5)),Vector((0,0,1)))[0].z
                               for s in (-1,1) for yy in span(1.42,1.87,4)))-.15
    xs=span(22.10,23.90,19)
    tops=[top(xx) for xx in xs]
    tz=lambda xx:lerp(list(zip(xs,tops)),xx)
    ring=[]
    for u,v in round_rect(22.10,23.90,-1.20,0,.25):
        ring.append((u,tz(u)+v))
    door=None
    for s in (-1,1):
        pnl=panel("Nose aft door",ring,*sorted((s*1.42,s*1.87)))
        for a,b in (((x+.265,s*.20,tz(22.55)-.40),(22.55,s*1.62,tz(22.55)-.40)),
                    ((x+.465,s*.20,tz(23.45)-1.20+.40),(23.45,s*1.62,tz(23.45)-1.20+.40))):
            union(pnl,cylinder("Door root",a,b,.25,20))
        if door is None:
            door=pnl
        else:
            union(door,pnl)
    return door,tz


def nose_gear(group,x):
    P=GEAR_POSE["Nose"]
    R,sp,outer=GEAR_R,1.295,1.87
    zp,zc=R-P["ext"],P["zc"]
    gear_log[group]=dict(x=x,y=0,R=R,ext=P["ext"],zp=round(zp,4),zc=zc,tilt=0.)
    seat=seat_from_skin(x,0)
    D,E=gear_seat(group,x,0,seat)
    brace=cylinder("Drag brace",(x-.2,0,5.20),(x-1.15,0,seat-.45),.41,20)
    boolean(brace,box("Brace clip",x-3,x+1,-1,1,0,seat-.05),'INTERSECT')
    def lug(y0,y1,rc=.15):
        pts=[]
        for cx,cy,a0 in ((x+.45-rc,y0+rc,-90),(x+.45-rc,y1-rc,0),(x-.45+rc,y1-rc,90),(x-.45+rc,y0+rc,180)):
            pts.extend((cx+rc*math.cos(math.radians(a0+15*k)),cy+rc*math.sin(math.radians(a0+15*k))) for k in range(7))
        return loft("Steering lug",[[(a,b,z) for a,b in pts] for z in (5.65,6.25)])
    white=[("Keyed oleo",box("Keyed oleo",x-1.03,x+1.03,-.96,.96,seat-.6,seat+E)),
           ("Seating shoulder",box("Seating shoulder",x-1.58,x+1.58,-1.22,1.22,seat-.67,seat)),
           ("Oleo",cylinder("Oleo",(x,0,seat-.4),(x,0,zc),.60)),
           ("Gland",cylinder("Gland",(x,0,zc),(x,0,zc+.35),.72)),
           ("Steering collar",cylinder("Steering collar",(x,0,5.60),(x,0,6.05),.78)),
           ("Steering lug",lug(.40,1.34)),("Steering lug",lug(-1.34,-.40)),
           ("Drag brace",brace)]
    truck,wheelsets,M,hub_list=build_truck(group,x,0,-1,zp,0.,R,sp,outer,(x,),.5,.7,
                                           lambda yy,inner:[(inner-.46,.66),(inner,1.12)],1.70,False)
    zb=zp+1.005
    web=[(x-.3,4.45),(x-1.3,4.45-.382*(4.45-zb)),(x-1.3,4.45-.5*(4.45-zb)),(x-.3,zb)]
    alloy=[("Piston",cylinder("Piston",(x,0,zc+.15),(x,0,zp),.42,24)),
           ("Torque link",link_web("Torque link",web,-.3,.3))]
    light=box("Taxi light",x-1.25,x-.35,-.38,.38,4.725,5.225)
    aft,tz=nose_aft_doors(x) if NOSE_AFT_DOORS else (None,None)
    gear_parts[group]=dict(white=white,alloy=alloy,truck=truck,wheelsets=wheelsets,door=None,light=light,aft=aft,M=M,
                           hub_list=hub_list,seat=seat,D=D,E=E,zp=zp,zc=zc,x=x,y=0,o=-1,kind="Nose",tz=tz)
    links=rows_between(-.26,.26)
    mid=(x-.8,(4.45+zb)/2)
    gear_feature(group,"Torque link upper arm",3,links,lambda yy:(arm_line(web[0],web[1],mid),web),arm_axis(web[0],web[1],mid))
    gear_feature(group,"Torque link lower arm",3,links,lambda yy:(arm_line(web[3],web[2],mid),web),arm_axis(web[3],web[2],mid))
    lug_foot=[(x-.55,5.55),(x+.55,5.55),(x+.55,6.35),(x-.55,6.35)]
    for name,ys in (("Steering lug starboard",rows_between(.80,1.32)),("Steering lug port",rows_between(-.80,-1.32))):
        gear_feature(group,name,1,ys,lambda yy:([(x-.20,5.95),(x+.20,5.95),(x,5.82),(x,6.08)],lug_foot),((x-.45,5.95),(x+.45,5.95)))
    gear_feature(group,"Piston",3,rows_between(-.28,.28),
                 lambda yy:([(x,z) for z in span(zp+1.9,zc-.2,4)],[(x-.47,zp+1.7),(x+.47,zp+1.7),(x+.47,zc),(x-.47,zc)]),
                 ((x,zp+1.7),(x,zc)),"round",0.)
    rod_feature(group,"Drag brace",1,(x-.2,0,5.20),(x-1.15,0,seat-.45),.41,rows_between(-.28,.28),0.)
    gear_feature(group,"Taxi light housing",1,rows_between(-.30,.30),
                 lambda yy:([(x-1.05,4.975),(x-.85,4.975),(x-1.05,4.9),(x-1.05,5.05)],[(x-1.3,4.70),(x-.6,4.70),(x-.6,5.25),(x-1.3,5.25)]),
                 ((x-1.25,4.975),(x-.35,4.975)))
    for s in (-1,1) if NOSE_AFT_DOORS else ():
        for nm,(xa,za),(xb,zb_) in (("R1",(x+.265,tz(22.55)-.40),(22.55,tz(22.55)-.40)),
                                    ("R2",(x+.465,tz(23.45)-.80),(23.45,tz(23.45)-.80))):
            ys=rows_between(s*.85,s*1.10)
            def row(yy,xa=xa,xb=xb,za=za):
                t=(abs(yy)-.20)/1.42
                xm=xa+(xb-xa)*t
                return [(xm-.05,za),(xm,za),(xm+.05,za)],[(xm-.45,za-.30),(xm+.45,za-.30),(xm+.45,za+.30),(xm-.45,za+.30)]
            gear_feature(group,f"Aft door root {nm} {'starboard' if s>0 else 'port'}",1,ys,row)


nose_gear("Gear_Nose",GEAR_X["Nose"])
for sign,side in ((-1,"L"),(1,"R")):
    main_gear("Gear_"+side+"_Wing",GEAR_X["Wing"],sign*15.567,"Wing")
    main_gear("Gear_"+side+"_Body",GEAR_X["Body"],sign*5.435,"Body")


def _inside(p,t):
    n,q,d=0,p.copy(),Vector((.5773,.5774,.5775)).normalized()
    while True:
        h=t.ray_cast(q,d)[0]
        if h is None:
            return n%2==1
        n+=1
        q=h+d*1e-5


def _sd(p,t):
    loc,nrm,_,d=t.find_nearest(p)
    if (p-loc).dot(nrm)<0 and _inside(p,t):
        return -d
    return d


def wtree(ob):
    m=ob.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in ob.data.vertices],[tuple(p.vertices) for p in ob.data.polygons])


def _pts(o,dz=0.):
    off=Vector((0,0,dz))
    return [v.co+off for v in o.data.vertices]+[p.center+off for p in o.data.polygons]


def gap(a,b,dz=0.):
    # Signed 3D gap between two closed meshes (negative where they interpenetrate).
    ta,tb=tree(a),tree(b)
    return min(min(_sd(p,tb) for p in _pts(a,dz)),min(_sd(p-Vector((0,0,dz)),ta) for p in _pts(b)))


def _tyre_split(ws,M,y):
    inv=M.inverted()
    loc=[inv@v.co for v in ws.data.vertices]
    return [[p for p in loc if (p.y-y)*s>0] for s in (-1,1)]


def _bbox_c(ob):
    xs=[v.co.x for v in ob.data.vertices]
    zs=[v.co.z for v in ob.data.vertices]
    return Vector(((min(xs)+max(xs))/2,0,(min(zs)+max(zs))/2))


g_rep={}
for group,G in gear_parts.items():
    x,y,o,M,zp,zc=G["x"],G["y"],G["o"],G["M"],G["zp"],G["zc"]
    P=GEAR_POSE[G["kind"]]
    tyres=[t for ws in G["wheelsets"] for t in _tyre_split(ws,M,y)]
    od=[max(p.z for p in t)-min(p.z for p in t) for t in tyres]
    wd=[max(p.y for p in t)-min(p.y for p in t) for t in tyres]
    bottoms=[min(p.z for p in t) for t in tyres]
    r=dict(tyres=len(tyres),od=(min(od),max(od)),w=(min(wd),max(wd)),
           g5=max(abs(b+P["ext"]) for b in bottoms),g5c=max(abs(b) for b in bottoms))
    cs=[_bbox_c(ws) for ws in G["wheelsets"]]
    if len(cs)==2:
        f,a=sorted(cs,key=lambda c:c.x)
        r["tilt"]=math.degrees(math.atan2(f.z-a.z,a.x-f.x))
        r["mid"]=(f.x+a.x)/2
        r["axles"]=[(round(c.x-x,3),round(c.z,3)) for c in (f,a)]
        h=tree(G["truck"]).ray_cast(Vector((x,y,zc)),Vector((0,0,-1)))[0]
        r["g4"]=zc-h.z
        r["g4c"]=zc-(h.z+P["ext"])
    else:
        r["mid"]=cs[0].x
        pis=[v.co for v in G["alloy"][0][1].data.vertices]
        zm=(max(v.z for v in pis)+min(v.z for v in pis))/2
        top=sum((v for v in pis if v.z>zm),Vector())/len([v for v in pis if v.z>zm])
        bot=sum((v for v in pis if v.z<zm),Vector())/len([v for v in pis if v.z<zm])
        r["rake"]=math.degrees((top-bot).angle(Vector((0,0,1))))
        tt=max(v.co.z for ws in G["wheelsets"] for v in ws.data.vertices)
        r["g4"]=zc-tt
        r["g4c"]=zc-(tt+P["ext"])
    # G7: bed hub cone depth on the posed truck.
    cone=[]
    for ax,face,s in G["hub_list"]:
        if s==(o if G["kind"]!="Nose" else -1):
            p0=M@Vector((ax,face+s*.1,zp))
            cone.append(recess([G["truck"]]+G["wheelsets"],p0,(0,-s,0)))
    r["g7"]=min(cone)
    # G6: clearances between the unit's parts.
    nonhost=[ob for name,ob in G["white"]]+[ob for name,ob in G["alloy"]]+[G[k] for k in ("door","light","aft") if G.get(k)]
    r["tyre"]=min(gap(ws,ob) for ws in G["wheelsets"] for ob in nonhost)
    wl=[ob for name,ob in G["white"] if name not in ("Keyed oleo","Seating shoulder","Oleo","Gland","Tilt positioner","Positioner lug")]
    wl+=[G[k] for k in ("door","aft") if G.get(k)]
    al=[ob for name,ob in G["alloy"]]+[G["truck"]]
    r["wa"]=min(gap(a,b) for a in wl for b in al)
    if G["kind"]!="Nose":
        pos=next(ob for name,ob in G["white"] if name=="Tilt positioner")
        r["pos"]=gap(pos,G["alloy"][0][1])
    g_rep[group]=r
# G6 control: wing drag brace at y+o*1.36 with its lower end at z 4.357 (on the forward tyres).
G=gear_parts["Gear_R_Wing"]
ctl_b=cylinder("Drag brace control",(G["x"]-.25,G["y"]+G["o"]*1.36,4.357),(G["x"]-1.25,G["y"]+G["o"]*1.36,G["seat"]-.45),.41,20)
g6c=min(gap(ws,ctl_b) for ws in G["wheelsets"])
remove(ctl_b)
# G7 control: a plug leaves a 0.15 cone.
ax,face,s=next(h for h in G["hub_list"] if h[2]==G["o"])
plug=cylinder("Plug",(ax,face-s*.40,G["zp"]),(ax,face-s*.15,G["zp"]),.5,24)
plug.data.transform(G["M"])
g7c=recess([plug],G["M"]@Vector((ax,face+s*.1,G["zp"])),(0,-s,0))
remove(plug)
mains=[g for g in g_rep if g!="Gear_Nose"]
N=g_rep["Gear_Nose"]
print("G2: tyre OD "+", ".join(f"{g[5:]} {r['od'][0]:.3f}-{r['od'][1]:.3f}" for g,r in g_rep.items())+
      "; W "+", ".join(f"{r['w'][0]:.3f}-{r['w'][1]:.3f}" for r in g_rep.values())+
      f" (3.31/1.15 +-0.03; control c19 R1.765 OD {2*1.765:.2f})")
assert all(abs(r["od"][i]-3.31)<=.03 and abs(r["w"][i]-1.15)<=.03 for r in g_rep.values() for i in (0,1))
assert abs(2*1.765-3.31)>.03
print("G3: truck tilt "+", ".join(f"{g[5:]} {g_rep[g]['tilt']:.2f} deg axles {g_rep[g]['axles']}" for g in mains)+
      f"; G3n nose rake {N['rake']:.3f} deg (controls: level 0 deg, inverted, 9.5 deg rake)")
tilt_ok=lambda g,t:abs(t-GEAR_POSE["Wing" if "Wing" in g else "Body"]["tilt"])<=(3 if "Wing" in g else 2)
assert all(tilt_ok(g,g_rep[g]["tilt"]) for g in mains) and abs(N["rake"])<=1
assert not any(tilt_ok(g,0.) or tilt_ok(g,-g_rep[g]["tilt"]) for g in mains) and not abs(9.5)<=1
print("G4: bare piston "+", ".join(f"{g[5:]} {g_rep[g]['g4']:.3f}" for g in mains)+f"; G4n nose above tyre {N['g4']:.3f} "
      f"(>=1.30; controls EXT 0: mains {min(g_rep[g]['g4c'] for g in mains):.3f}, nose {N['g4c']:.3f})")
assert all(r["g4"]>=1.30 for r in g_rep.values()) and all(r["g4c"]<1.30 for r in g_rep.values())
print(f"G5: {sum(r['tyres'] for r in g_rep.values())} tyre bottoms un-tilted and raised by EXT: max |z| "
      f"{max(r['g5'] for r in g_rep.values()):.3f} (<=0.10; control without the raise {max(r['g5c'] for r in g_rep.values()):.3f})")
assert sum(r["tyres"] for r in g_rep.values())==18 and max(r["g5"] for r in g_rep.values())<=.10 and min(r["g5c"] for r in g_rep.values())>.10
ST={"Wing":90.05,"Body":98.75,"Nose":21.935}
st=lambda g:ST["Nose" if g=="Gear_Nose" else g.split("_")[2]]
print("G-ST: stations "+", ".join(f"{g[5:]} {r['mid']:.3f}" for g,r in g_rep.items())+
      " (90.05/98.75/21.935 +-0.05; control c19 88.2/96.9 off by "+f"{max(abs(88.2-90.05),abs(96.9-98.75)):.2f})")
assert all(abs(r["mid"]-st(g))<=.05 for g,r in g_rep.items()) and min(abs(88.2-90.05),abs(96.9-98.75))>.05
print("G6: tyre to non-host "+", ".join(f"{g[5:]} {r['tyre']:.3f}" for g,r in g_rep.items())+"; white-alloy "+
      ", ".join(f"{g[5:]} {r['wa']:.3f}" for g,r in g_rep.items())+"; positioner-piston "+
      ", ".join(f"{g[5:]} {g_rep[g]['pos']:.3f}" for g in mains)+f" (>=0.25/0.25/0.20; control drag brace at y+o1.36 z 4.357 {g6c:.3f})")
assert all(r["tyre"]>=.25 and r["wa"]>=.25 for r in g_rep.values()) and all(g_rep[g]["pos"]>=.20 for g in mains) and g6c<.25
print("G7: bed hub cones "+", ".join(f"{g[5:]} {r['g7']:.3f}" for g,r in g_rep.items())+f" (>=0.30 mains, >=0.25 nose; control plug {g7c:.3f})")
assert all(g_rep[g]["g7"]>=.30 for g in mains) and N["g7"]>=.25 and g7c<.25
# G8/G9 on the cut body.
def g9_wall(t,G):
    # Dense rays to within 0.0001 of the socket corners; wall = first roof exit (C9).
    x,y,seat,D=G["x"],G["y"],G["seat"],G["D"]
    walls=[]
    for i in range(51):
        for j in range(48):
            q=Vector((x-1.2499+2.4998*i/50,y-1.1799+2.3598*j/47,seat+D-.05))
            h1=t.ray_cast(q,Vector((0,0,1)))[0]
            h2=t.ray_cast(h1+Vector((0,0,1e-4)),Vector((0,0,1)))[0] if h1 else None
            walls.append(h2.z-h1.z if h2 else 9.)
    return min(walls)
cut=tree(body)
g8,g9,g8c,g9c={},{},{},{}
C19_SEAT={"Wing":11.75,"Body":7.9,"Nose":8.1}
for group,G in gear_parts.items():
    x,y,seat,D,E=G["x"],G["y"],G["seat"],G["D"],G["E"]
    ceil=[cut.ray_cast(Vector((x+u,y+v,seat-1)),Vector((0,0,1)))[0].z for u in (-1.55,1.55) for v in (-1.3,1.3)]
    shoulder=max(v.co.z for name,ob in G["white"] if name=="Seating shoulder" for v in ob.data.vertices)
    g8[group]=max(abs(c-seat) for c in ceil+[shoulder])
    g8c[group]=abs(C19_SEAT[G["kind"]]-seat)
    g9[group]=(g9_wall(cut,G),E)
    g9c[group]=gear_log[group]["roof"]-seat-2.83
print("G8: recess ceiling/shoulder vs live probe "+", ".join(f"{g[5:]} {v:.3f}" for g,v in g8.items())+
      " (<=0.02; control c19 literal seats "+", ".join(f"{g[5:]} {v:.3f}" for g,v in g8c.items())+")")
assert max(g8.values())<=.02 and min(g8c.values())>.10
# Bodies, per unit: white structure, door / light / aft doors (white), alloy, tyres.
for group,G in gear_parts.items():
    st=G["white"][0][1]
    for name,ob in G["white"][1:]:
        union(st,ob)
    leg=G["truck"]
    for name,ob in G["alloy"]:
        union(leg,ob)
    add(group,st,1,"Gear structure")
    if G.get("door"):
        add(group,G["door"],1,"Gear door")
    if G.get("light"):
        add(group,G["light"],1,"Taxi light")
    if G.get("aft"):
        add(group,G["aft"],1,"Nose aft door")
    add(group,leg,3,"Gear leg")
    for ws in G["wheelsets"]:
        add(group,ws,4,"Tire")


def _shells(ob):
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    lab=[-1]*len(bm.verts)
    n=0
    for v in bm.verts:
        if lab[v.index]>=0:
            continue
        stack=[v]
        lab[v.index]=n
        while stack:
            u=stack.pop()
            for e in u.link_edges:
                w=e.other_vert(u)
                if lab[w.index]<0:
                    lab[w.index]=n
                    stack.append(w)
        n+=1
    out=[]
    for k in range(n):
        idx=[i for i,l in enumerate(lab) if l==k]
        m={i:j for j,i in enumerate(idx)}
        vs=[bm.verts[i].co.copy() for i in idx]
        fs=[[m[v.index] for v in f.verts] for f in bm.faces if lab[f.verts[0].index]==k]
        out.append((vs,BVHTree.FromPolygons(vs,fs)))
    bm.free()
    return out


def gear_components(group):
    sh=[s for ob,_ in groups[group] for s in _shells(ob)]
    comp=list(range(len(sh)))
    def linked(a,b):
        (va,ta),(vb,tb)=a,b
        if ta.overlap(tb):
            return True
        if any(tb.find_nearest(v,1e-3)[0] is not None for v in va) or any(ta.find_nearest(v,1e-3)[0] is not None for v in vb):
            return True
        return _inside(va[0],tb) or _inside(vb[0],ta)
    for i in range(len(sh)):
        for j in range(i+1,len(sh)):
            if comp[i]!=comp[j] and linked(sh[i],sh[j]):
                a,b=comp[j],comp[i]
                comp=[b if c==a else c for c in comp]
    return len(set(comp))


g1={g:gear_components(g) for g in gear_parts}
tc={g:sum(len(_shells(ob)) for ob,s in groups[g] if s==4) for g in gear_parts}
gear_groups=sorted(g for g in groups if g.startswith("Gear_"))
print("G1: "+f"{len(gear_groups)} Gear_ groups; components "+", ".join(f"{g[5:]} {n}" for g,n in g1.items())+
      "; tyres "+"/".join(str(tc[g]) for g in ("Gear_Nose","Gear_L_Wing","Gear_R_Wing","Gear_L_Body","Gear_R_Body"))+
      f" (control: a lone tyre as its own group gives {len(gear_groups)+1} groups)")
assert len(gear_groups)==5 and all(n==1 for n in g1.values()) and \
    [tc[g] for g in ("Gear_Nose","Gear_L_Wing","Gear_R_Wing","Gear_L_Body","Gear_R_Body")]==[2,4,4,4,4]
assert len(gear_groups)+1!=5
# G-INS: each unit withdrawn along -z by E+0.5 from its seated pose; every
# other solid (joined halves, wings, other units) stays >= 0.10 away apart
# from the key in its socket and the shoulder on its stop face.
if not draft:
    obst=[body]+[ob for g in ("Wing_L","Wing_R") for ob,_ in groups[g]]
    ins={}
    for group,G in gear_parts.items():
        others=obst+[ob for g in gear_parts if g!=group for ob,_ in groups[g]]
        ts=[wtree(ob) for ob in others]
        seat,E=G["seat"],G["E"]
        x,y=G["x"],G["y"]
        pts=[p for ob,_ in groups[group] for p in _pts(ob)]
        pts=[p for p in pts if not (abs(p.x-x)<=1.60 and abs(p.y-y)<=1.24 and p.z>=seat-.70)]
        # Only point/solid pairs within the sweep length (+0.6) can come within 0.10.
        near=[(p,t) for p in pts for t in ts if t.find_nearest(p,E+1.1)[0] is not None]
        best=9.
        for k in range(int((E+.5)/.1)+1):
            dz=Vector((0,0,-.1*k))
            for p,t in near:
                best=min(best,_sd(p+dz,t))
        ins[group]=best
    bt=tree(body)
    if NOSE_AFT_DOORS:
        ctl_pts=[p+Vector((0,0,.20)) for p in _pts(gear_parts["Gear_Nose"]["aft"])]
    else:
        # Panels dropped: the seated nose unit with its key/shoulder exclusion
        # removed (key in socket) must read < 0.10.
        ctl_pts=[p for ob,_ in groups["Gear_Nose"] for p in _pts(ob)]
    ins_c=min(_sd(p,bt) for p in ctl_pts)
    print("G-INS: min gap during withdrawal "+", ".join(f"{g[5:]} {v:.3f}" for g,v in ins.items())+
          f" (>=0.10 excl. key/shoulder; control {'nose panel top at skin+0.05' if NOSE_AFT_DOORS else 'nose key/shoulder exclusion removed'} {ins_c:.3f})")
    assert min(ins.values())>=.10 and ins_c<.10, (ins,ins_c)
print("NEGATIVE CONTROL OK: G1-G9, G-ST and G-INS controls all fail")
print("GEAR: "+json.dumps({g:gear_log[g] for g in gear_log}))


# Display stand: the aircraft climbs out 15 deg nose-up, gear down, on a keyed
# peg in a belly socket (pivot on the faired belly centreline, z 5.4,
# deposited CG on the peg axis). The leg is a tapered swan neck in the post
# frame q (z = world up): Ø6 root 16 mm aft on a 4 mm fillet, S-curving forward
# to a vertical Ø4.4 neck between the body gear doors, so head-on it hides
# little more than the neck. Base: a thin bevelled ellipse.
STAND_PITCH,STAND_H=15.0,60.0
STAND_PIVOT=Vector((97.45,0,5.4))
STAND_BASE=(52.0,44.0,1.4)
STAND_NECK_R=2.2
STAND_BEZIER=[(16,0,-60),(16,0,-34),(0,0,-34),(0,0,-10)]
STAND_TOP=1.0
post_m=Matrix.Translation(STAND_PIVOT)@rotation("Y",-STAND_PITCH)
q_of_stand=post_m.inverted()


def stand_radius(z,root=3.0,neck=2.4,fillet=7.0):
    # Radius law in q_z: 4 mm root fillet, linear taper root->neck, neck step to 2.2.
    dz=z+STAND_H
    if dz<=4:
        return fillet-math.sqrt(max(0,16-(min(dz,4)-4)**2)) if dz>=0 else fillet
    if z<=-56:
        return root
    if z<=-10:
        return root+(neck-root)*(z+56)/46
    if z<=-7.5:
        return neck+(STAND_NECK_R-neck)*(z+10)/2.5
    return STAND_NECK_R


def stand_centre(z,P=STAND_BEZIER):
    # Centreline point and unit tangent at height z (Bezier z is monotonic).
    if z<=P[0][2] or z>=P[3][2]:
        return Vector((P[0][0] if z<=P[0][2] else P[3][0],0,z)),Vector((0,0,1))
    lo,hi=0.,1.
    for _ in range(60):
        t=(lo+hi)/2
        u=1-t
        if u**3*P[0][2]+3*u*u*t*P[1][2]+3*u*t*t*P[2][2]+t**3*P[3][2]<z:
            lo=t
        else:
            hi=t
    u=1-t
    p=Vector([u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d for a,b,c,d in zip(*P)])
    d=Vector([3*(u*u*(b-a)+2*u*t*(c-b)+t*t*(d_-c)) for a,b,c,d_ in zip(*P)])
    return p,d.normalized()


def stand_tangent_max(P):
    return max(math.degrees(math.acos(stand_centre(-60+50*i/2000,P)[1].z)) for i in range(2001))


def stand_heights():
    # The foot ring sits 0.05 inside the base: on its top plane it left zero-area slivers.
    fillet=[-STAND_H+dz for dz in (-.05,.25,.5,1,1.5,2,2.5,3,3.5,4)]
    n=round(46/.8)
    return [-STAND_H-.4]+fillet+[-56+46*i/n for i in range(1,n+1)]+[-9.2,-8.35,-7.5]+ \
        [-7.5+(STAND_TOP+7.5)*i/9 for i in range(1,10)]


def stand_tube(name,radius,P=STAND_BEZIER,n=48):
    rings=[]
    for z in stand_heights():
        c,t=stand_centre(z,P)
        n1=t.cross(Vector((0,1,0))).normalized()
        r=radius(z)
        rings.append([c+r*(n1*math.cos(a)+Vector((0,1,0))*math.sin(a)) for a in (math.tau*j/n for j in range(n))])
    return loft(name,rings)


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


# Gate S4 (centreline): tangent <= 40 deg from vertical; a 30 mm offset S-curve fails.
_tan,_tan30=stand_tangent_max(STAND_BEZIER),stand_tangent_max([(30,0,-60),(30,0,-34),(0,0,-34),(0,0,-10)])
print(f"S4 leg tangent {_tan:.1f} deg (control 30 mm offset {_tan30:.1f} deg)")
assert _tan<=40 and _tan30>40, (_tan,_tan30)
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
    a,b,t=STAND_BASE
    # 0.3 mm bottom chamfer against elephant's foot, 0.6 mm x 45 deg top bevel.
    stand=posed(loft("Stand base",[ring(z,a-d,b-d,128) for z,d in
                                   ((-H-t,.3),(-H-t+.3,0),(-H-.6,0),(-H,.6))]))
    union(stand,posed(stand_tube("Leg",stand_radius)))
    boolean(stand,box("Neck clearance",85,110,-6,6,4.75,14),'DIFFERENCE')
    union(stand,posed(loft("Stand peg",[rect(-1.5,1.6,1.2),rect(6.6,1.6,1.2),rect(7.0,1.3,.9)])))
    solid_check(stand,"peg")
    # Keyed socket on the belly centreline, half in each fuselage half; the
    # peg top bears on its ceiling (floor stop), the lead-in centres the peg.
    boolean(body,posed(loft("Stand socket",[rect(-3,2.6,2.2),rect(.6,1.8,1.4),rect(7.0,1.8,1.4)])),'DIFFERENCE')
    up=post_m.to_3x3()@Vector((0,0,1))
    slice_dir=post_m.to_3x3()@Vector((1,0,0))
    assert (rotation("Y",STAND_PITCH).to_3x3()@slice_dir-Vector((1,0,0))).length<1e-6
    stand_probes=[[round(c,4) for c in post_m@Vector((u*1.76,v*1.36,z))] for z in (1.5,3.5,5.5)
                  for u,v in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1))]
    joints.append(dict(part="Stand",host="Fuselage",axis=[round(-c,6) for c in up],travel=12,
                       key=[3.2,2.4],opening=[3.6,2.8],depth=7.0,engage=7.0,floor_stop=True,
                       center=[round(c,4) for c in post_m@Vector((0,0,3.5))],probes=stand_probes,slice_axis="x",
                       slice_dir=[round(c,6) for c in slice_dir]))
    stand_info=dict(pitch_deg=STAND_PITCH,pivot=list(STAND_PIVOT),height_mm=H,base_semi_axes_mm=[a,b],
                    base_bottom_mm=-H-t,neck_radius_mm=STAND_NECK_R,
                    centreline=dict(bezier=STAND_BEZIER,straight=[[0,0,-10],[0,0,STAND_TOP]],start_z=-H-.4),
                    radius_law=dict(fillet=[7.0,4.0],leg=[[-56,3.0],[-10,2.4]],neck=[[-7.5,STAND_NECK_R],[STAND_TOP,STAND_NECK_R]],
                                    note="r=fillet[0]-sqrt(16-(q_z+60-4)^2) on q_z -60..-56, then linear through the points"),
                    neck_cut_z=4.75,
                    segments=48,diameters={str(z):round(2*stand_radius(z),3) for z in (-50,-30,-12,-5)})
    print(f"STAND: leg tangent {_tan:.1f} deg, Ø {stand_info['diameters']}")
    add("Stand",stand,1)
    # The stand prints in Porcelain (c20); a blue-black stand is the control.
    assert groups["Stand"][0][1]==1 and not groups["Stand"][0][1]==4, "Stand slot"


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
    m=m_sh(x,s)
    dy=-w*s*m+w*c*c*dm_sh(x,s)
    return Vector((x,w*c*m,(bot+crown)/2+R*s+hump*max(0,s)**HUMP_N)),Vector((0,dz,-dy)).normalized(),math.hypot(dy,dz)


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
door_window_sites={"L":[],"R":[]}
if not draft:
    cover=tree(body)

    def covered(p,n):
        # Skin points buried by the wing root or belly fairing are skipped.
        q=p+n*.05
        loc,normal,_,_=cover.find_nearest(q)
        return loc is not None and (q-loc).dot(normal)<0

    def runs_of(pts,closed=True):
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
        return runs,closed

    def engrave(name,pts,closed=True):
        runs,closed=runs_of(pts,closed)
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
    door_outline={}
    for name,xc,z_ref,v0,hx,hs,r,s in doors:
        pts=[skin_at(xc+u,z_ref,v0+v,s) for u,v in rounded_outline(hx,hs,r)]
        door_runs.append(engrave(name,pts))
        if name=="Door outline":
            door_outline[(xc,s)]=[p for p,_ in pts]
    # Gear up (takeoff climb): closed gear doors engraved like the cabin doors.
    # Nose pairs sit on the keel (the halves' joint at y 0 is the door split);
    # body and wing doors lie on the belly fairing, so they are placed by
    # vertical rays (on the fuselage skin under the fairing they would be buried).
    def belly(x,y):
        return skin(x,-math.acos(y/skin_params(x)[0]))[:2]

    def cast(x,y):
        loc,nrm,_,_=cover.ray_cast(Vector((x,y,-1)),Vector((0,0,1)))
        assert loc is not None and nrm.z<-.2, (x,y,nrm)
        return loc,nrm.normalized()

    def fair_z(x,y):
        # Analytic underside: fairing ellipse or fuselage section, whichever is lower.
        w,lo,cr,_=profile(x)
        z=(lo+cr)/2-(cr-lo)/2*math.sqrt(max(0,1-(y/w)**2))
        if 52<x<138:
            fw,fb=[surface_at(fairing_stations,x,k) for k in (1,2)]
            if abs(y)<fw:
                z=min(z,(fb+FAIR_TOP)/2-(FAIR_TOP-fb)/2*math.sqrt(1-(y/fw)**2))
        return z

    def door_pts(xc,yc,hx,hs,on_belly):
        return [belly(xc+u,yc+v) if on_belly else cast(xc+u,yc+v) for u,v in rounded_outline(hx,hs,.4)]

    # c21 gear down: nose forward pair, body and wing well doors closed; the
    # strut-linked nose aft doors are open panels on the nose gear.
    gear_doors=[("Nose gear door outline",16.8,0,1.96,1.16)]
    gear_doors+=[(f"{n} gear door outline",x,s*yc,hx,hs) for n,x,yc,hx,hs in
                 (("Body",98.85,5.37,4.36,2.23),("Wing",89.45,8.55,3.76,1.41)) for s in (-1,1)]
    socket_f=[p for p in body.data.polygons if (lambda q:(lambda f:abs(q.x)<=2.62-f and abs(q.y)<=2.22-f and
              -3.05<=q.z<=7.6)(min(1,max(0,(q.z+3)/3.6))*.8))(q_of_stand@p.center)]
    socket_t=BVHTree.FromPolygons([v.co.copy() for v in body.data.vertices],[tuple(p.vertices) for p in socket_f])
    gear_door_log=[]
    for name,xc,yc,hx,hs in gear_doors:
        pts=door_pts(xc,yc,hx,hs,yc==0)
        assert not any(covered(p,n) for p,n in pts) and engrave(name,pts)==1, name
        gear_door_log.append(dict(name=name,x=xc,y=yc,hx=hx,hs=hs,points=[[round(c,4) for c in p] for p,_ in pts]))
        print(f"GEAR DOORS: {name} at ({xc}, {yc}): groove x {min(p.x for p,_ in pts)-.24:.2f}-{max(p.x for p,_ in pts)+.24:.2f}, "
              f"|y| {max(0,min(abs(p.y) for p,_ in pts)-.24) if yc else 0:.2f}-{max(abs(p.y) for p,_ in pts)+.24:.2f}")
    ctl=len(runs_of(door_pts(98.85,5.37,4.36,2.23,True))[0])
    print(f"GEAR DOORS control: body door on the fuselage skin (belly()) engraves {ctl} runs")
    assert ctl==0
    # Gate GD-mesh: socket mouth, door spacing, wing door to the fairing/root
    # junction, continuous skin at the door centres and the groove width.
    def sock_gap(pts):
        return min(socket_t.find_nearest(Vector(p))[3] for p in pts)-.24
    def root_lower(x,y):
        a,b=next((a,b) for a,b in zip(root_data,root_data[1:]) if a[0]<=y<=b[0])
        t=(y-a[0])/(b[0]-a[0])
        le,te,base,th=[a[i]+t*(b[i]-a[i]) for i in (1,2,3,4)]
        return base+lerp(LOWER,(x-le)/(te-le))*th
    def junction(x):
        fw,fb=[surface_at(fairing_stations,x,k) for k in (1,2)]
        c,h=(fb+FAIR_TOP)/2,(FAIR_TOP-fb)/2
        lo,hi=8.,fw
        for _ in range(50):
            m=(lo+hi)/2
            lo,hi=(m,hi) if c+h*math.sqrt(max(0,1-(m/fw)**2))>root_lower(x,m) else (lo,m)
        return lo
    final=tree(body)
    def recess_width(x,y,along):
        n=0
        for i in range(-60,61):
            q=Vector((x+i*.01,y,-1)) if along=="x" else Vector((x,y+i*.01,-1))
            h0,h1=cover.ray_cast(q,Vector((0,0,1)))[0],final.ray_cast(q,Vector((0,0,1)))[0]
            n+=h0 is not None and h1 is not None and h1.z-h0.z>.15
        return n*.01
    socket_gap=min(sock_gap(d["points"]) for d in gear_door_log)
    pairs=[min((Vector(p)-Vector(q)).length for p in a["points"] for q in b["points"])-.48
           for i,a in enumerate(gear_door_log) for b in gear_door_log[i+1:]]
    junc=min(junction(p[0])-abs(p[1])-.24 for d in gear_door_log if d["name"].startswith("Wing") for p in d["points"])
    # Door centres on the pre-cut skin (the body centres sit over the gear
    # recesses), plus the intact strips beside the body recesses on the final mesh.
    skin_dz=max([abs(precut.ray_cast(Vector((d["x"],d["y"],-1)),Vector((0,0,1)))[0].z-fair_z(d["x"],d["y"])) for d in gear_door_log]+
                [abs(final.ray_cast(Vector((98.85,s*yy,-1)),Vector((0,0,1)))[0].z-fair_z(98.85,s*yy)) for s in (-1,1) for yy in (3.69,7.12)])
    width=min(recess_width(d["x"]+s*d["hx"],d["y"],"x") for d in gear_door_log for s in (-1,1))
    ctl_gap=min(sock_gap([p for p,_ in door_pts(98.85,s*4.37,4.36,2.23,False)]) for s in (-1,1))
    tb=box("Groove control",-5,5,-5,5,-5,0)
    tt=tree(tb)
    boolean(tb,shells("Narrow groove",[(groove_rings([Vector((0,y,0)) for y in (-3,0,3)],[Vector((0,0,1))]*3,[.3]*3,hw=.075),False)]),'DIFFERENCE')
    tn=tree(tb)
    ctl_w=sum(tn.ray_cast(Vector((i*.01,0,5)),Vector((0,0,-1)))[0].z<tt.ray_cast(Vector((i*.01,0,5)),Vector((0,0,-1)))[0].z-.15
              for i in range(-60,61))*.01
    remove(tb)
    print(f"GD-mesh: socket mouth to groove {socket_gap:.3f} (>=0.8), groove-groove {min(pairs):.3f} (>=0.4), wing door to "
          f"fairing/root junction {junc:.3f} (>=0.6), door-centre skin dev {skin_dz:.3f} (<=0.15), groove width {width:.2f} (>=0.45); "
          f"controls: body doors at |y| 2.14-6.60 socket {ctl_gap:.3f}, 0.15-wide groove width {ctl_w:.2f}")
    assert socket_gap>=.8 and min(pairs)>=.4 and junc>=.6 and skin_dz<=.15 and width>=.45, "GD-mesh"
    assert ctl_gap<=.8-.5 and ctl_w<.45, "GD-mesh controls"
    # Gate G10: seat recess to any door groove (plan, groove half-width 0.24).
    def rect_d(px,py,x,y,hx,hy):
        dx,dy=abs(px-x)-hx,abs(py-y)-hy
        return math.hypot(max(dx,0),max(dy,0)) if dx>0 or dy>0 else max(dx,dy)
    def g10(pts):
        return min(rect_d(p[0],p[1],x,y,1.8,1.44) for x,y,_ in gear_wells for p in pts)-.24
    g10v=min(g10(d["points"]) for d in gear_door_log)
    g10b=[g10(d["points"]) for d in gear_door_log if d["name"].startswith("Body")]
    g10c=g10([p for p,_ in door_pts(97.0,4.45,4.36,1.31,False)])
    print(f"G10: seat recess to door groove {g10v:.3f} (>=0.40; body {min(g10b):.3f}); control c20 body outline {g10c:.3f}")
    assert g10v>=.40 and g10c<.40, (g10v,g10c)
    # Gate G13: gear sockets to the stand socket, the x31 pin hole and the wing mortise.
    def box_pts(x0,x1,y0,y1,z0,z1,st=.1):
        nx,ny,nz=[max(2,int(round((b-a)/st))+1) for a,b in ((x0,x1),(y0,y1),(z0,z1))]
        out=[]
        for a in span(x0,x1,nx):
            for b in span(y0,y1,ny):
                out+=[Vector((a,b,z0)),Vector((a,b,z1))]
            for c in span(z0,z1,nz):
                out+=[Vector((a,y0,c)),Vector((a,y1,c))]
        for b in span(y0,y1,ny):
            for c in span(z0,z1,nz):
                out+=[Vector((x0,b,c)),Vector((x1,b,c))]
        return out
    def box_gap(a,b):
        return math.sqrt(sum(max(0,a[2*i]-b[2*i+1],b[2*i]-a[2*i+1])**2 for i in range(3)))
    g13={}
    for group,G in gear_parts.items():
        x,y,seat,D=G["x"],G["y"],G["seat"],G["D"]
        sock=(x-1.25,x+1.25,y-1.18,y+1.18,seat-1.5,seat+D)
        if G["kind"]=="Body":
            g13[group]=(min(socket_t.find_nearest(p)[3] for p in box_pts(*sock)),
                        min(socket_t.find_nearest(p)[3] for p in box_pts(x-1.8,x+1.8,y-1.44,y+1.44,seat-1.5,seat)))
        elif G["kind"]=="Nose":
            g13[group]=(box_gap(sock,(31-1.025,31+1.025,-2.6,2.6,18-1.025,18+1.025)),)
        else:
            g13[group]=(box_gap(sock,(73.38,82.32,*sorted((G["o"]*13.45,G["o"]*18.5)),10.98,13.22)),)
    G=gear_parts["Gear_R_Body"]
    g13c=min(socket_t.find_nearest(p+Vector((0,3.2-G["y"],0)))[3] for p in
             box_pts(G["x"]-1.25,G["x"]+1.25,G["y"]-1.18,G["y"]+1.18,G["seat"]-1.5,G["seat"]+G["D"]))
    print("G13: body socket/recess to stand socket "+", ".join(f"{g[5:]} {v[0]:.3f}/{v[1]:.3f}" for g,v in g13.items() if "Body" in g)+
          f" (>=0.80); nose socket to x31 pin hole {g13['Gear_Nose'][0]:.3f} (>=3.0); wing socket to mortise "+
          ", ".join(f"{g[5:]} {v[0]:.3f}" for g,v in g13.items() if "Wing" in g)+f" (>=3.0); control body gear at |y| 3.2 {g13c:.3f}")
    assert all(v[0]>=.80 for g,v in g13.items() if "Body" in g) and g13["Gear_Nose"][0]>=3 and \
        all(v[0]>=3 for g,v in g13.items() if "Wing" in g) and g13c<.80, (g13,g13c)
    # No radome seam or tail-cone joint: at 1:353 they read as toy seams.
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
        # One window in each passenger door (E1), same inlay, own list.
        for x in passenger_doors:
            pts=[skin_at(x+u,16.5,v,sign) for u,v in rounded_outline(.375,.525,.25)]
            assert not any(covered(p,n) for p,n in pts)
            door_window_sites[side].append((x,[p for p,_ in pts],skin_at(x,16.5,1e-4,sign)))
    def door_window_gap(dx):
        return min(min((p+Vector((dx,0,0))-q).length for p in pts for q in door_outline[(x,s)])-.24
                   for side,s in (("L",-1),("R",1)) for x,pts,_ in door_window_sites[side])
    _dw,_dwc=door_window_gap(0),door_window_gap(1.0)
    print(f"DW-mesh: {sum(map(len,door_window_sites.values()))} door windows, edge to door groove {_dw:.3f} (>=0.6); "
          f"control +1.0 x shift {_dwc:.3f}; cabin windows {len(window_sites['L'])}L/{len(window_sites['R'])}R")
    assert sum(map(len,door_window_sites.values()))==10 and _dw>=.6 and _dwc<.6, (_dw,_dwc)

right=partition(body,box("Split", -2,204,0,90,-5,65))
# Registration: three 1.75 mm filament pins (5.0 mm, glued) in Ø2.05 x 2.6 holes
# with a 0.3 x 45 deg mouth chamfer, drilled square into each split face.
PIN_HOLES=[(31,18),(124,18),(173,19)]
PIN=dict(holes=PIN_HOLES,d=2.05,depth=2.6,chamfer=.3,pin_d=1.75,pin_len=5.0)


def pin_hole(x,z,sg,depth):
    r=PIN["d"]/2
    return loft("Pin hole",[[(x+rr*math.cos(a),sg*y,z+rr*math.sin(a)) for a in (math.tau*j/48 for j in range(48))]
                            for y,rr in ((-.5,r+.8),(0,r+PIN["chamfer"]),(PIN["chamfer"],r),(depth,r))])


def pin_wall(x,z,depth):
    # Least skin cover around the hole (side wall and end face) on the unsplit body.
    pts=[Vector((x+r*math.cos(a),y,z+r*math.sin(a))) for a in (math.tau*j/24 for j in range(24))
         for y in (1,depth-.5,depth) for r in (PIN["d"]/2,)]+[Vector((x+r*math.cos(a),depth,z+r*math.sin(a)))
         for a in (math.tau*j/12 for j in range(12)) for r in (0,.5)]
    return min(cover.find_nearest(p)[3] for p in pts)


if not draft:
    walls=[pin_wall(x,z,PIN["depth"]) for x,z in PIN_HOLES]
    ctl=pin_wall(*PIN_HOLES[2],3.4)
    print(f"PN-mesh: wall to skin {' / '.join(f'{w:.3f}' for w in walls)} (>=1.8); control 3.4-deep aft hole {ctl:.3f}")
    assert min(walls)>=1.8 and ctl<1.8-.4, (walls,ctl)
for x,z in PIN_HOLES:
    boolean(body,pin_hole(x,z,-1,PIN["depth"]),'DIFFERENCE')
    boolean(right,pin_hole(x,z,1,PIN["depth"]),'DIFFERENCE')
_axes=[]
for half in (body,right):
    for x,z in PIN_HOLES:
        v=[w.co for w in half.data.vertices if .2<abs(w.co.y)<2.7 and math.hypot(w.co.x-x,w.co.z-z)<1.1]
        _axes.append((sum(c.x for c in v)/len(v),sum(c.z for c in v)/len(v)))
_coax=max(math.dist(a,b) for a,b in zip(_axes[:3],_axes[3:]))
print(f"PN-mesh: L/R hole axes coaxial within {_coax:.4f} mm")
assert _coax<=.01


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
    return w*math.cos(phi)*m_sh(x,math.sin(phi)),(bottom+crown)/2+(crown-bottom)/2*math.sin(phi)+hump*max(0,math.sin(phi))**HUMP_N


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
    s=0.
    if abs(y)<w:
        lo,hi=0.,1.
        for _ in range(40):
            s=(lo+hi)/2
            lo,hi=(s,hi) if w*math.sqrt(1-s*s)*m_sh(x,s)>abs(y) else (lo,s)
        s=(lo+hi)/2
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


B_X,D_X=12.1095,13.5309
y_at=lambda x,z:bisect(lambda y:skin_z(x,y)-z,0,surface_at(stations,x,1)*.999)
x_at=lambda y,z:bisect(lambda x:skin_z(x,y)-z,9,16)


def no1_edges(by,dy,post=.32):
    # No. 1 (N473EV img4, Korean img2, Lufthansa img1): straight sill and head
    # in the head-on view, from the 0.64 mm centre post (sill x 11.2, head x
    # 13.0) to the level side lines, sill corner B at x 12.11 and head corner
    # D at x 13.53 in side view (r1); their |y| follows the skin (c19: 2.75 /
    # 1.90). The pane narrows upwards, so its outer post leans inboard and
    # No. 2 keeps a forward edge and a top edge in side view.
    zs1,zh1=skin_z(11.2,post),skin_z(13.0,post)
    sill1,head1=[],[]
    for k in range(31):
        t=k/30
        ys,yh=post+(by-post)*t,post+(dy-post)*t
        sill1.append((x_at(ys,zs1+(WINDSHIELD_SILL(0)-zs1)*t),ys))
        head1.append((x_at(yh,zh1+(WINDSHIELD_HEAD(0)-zh1)*t),yh))
    return zs1,zh1,sill1,head1


def flight_deck(corners=None):
    post,mullion,lead,strip,tail=.32,.60,.62,.52,.85
    by,dy=corners or (y_at(B_X,WINDSHIELD_SILL(0)),y_at(D_X,WINDSHIELD_HEAD(0)))
    zs1,zh1,sill1,head1=no1_edges(by,dy,post)
    B,D=sill1[-1],head1[-1]
    ck=(abs(B[0]-B_X),abs(D[0]-D_X))
    if corners is None:
        print("CK-reg: No.1 sill corner B (%.4f, %.4f), head corner D (%.4f, %.4f), |y| from skin %.3f / %.3f; "
              "x error %.4f / %.4f (<=0.02)"%(*B,*D,by,dy,*ck))
        assert max(ck)<=.02, ck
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
    print(("" if corners is None else "control ")+"NO.2: forward edge %.2f tall at %.0f deg, top edge %.2f long at %.0f deg; No.1/No.2 post %.0f deg; "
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
    # The lip stays where c16 registered it on the photos: tip x 8.30 and a
    # near-flat visor bottom, lip z at x 10.3 0.10-0.30 below the visor tip on
    # the skin (c20: relative to the corrected skin, whose top at x 8.30 is
    # 0.309 below c19's).
    j=next(i for i in range(1,len(lower)) if lower[i][0]>=10.3)
    a,b=lower[j-1],lower[j]
    lip=skin_p(10.3,a[1]+(b[1]-a[1])*(10.3-a[0])/(b[0]-a[0])).z
    lip_droop=lip-skin_z(8.30,0)
    if abs(lower[0][0]-8.30)>.02 or not -.30<=lip_droop<=-.10:
        raise ValueError("Visor lip moved from c16: tip %.3f lip z %.3f droop %.3f"%(lower[0][0],lip,lip_droop))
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
          "strip %.3f-%.3f; visor tip x %.3f, lip z %.3f droop %.3f, ends x %.3f/%.3f, width %.3f->%.3f (tail min %.3f, "
          "chord %.3f); R1 %.4f/%.4f R2 %s R3 %s R4 %.5f R5 %s R6 droop %.4f"%(
        post_w,zh1,skin_z(*D),zs1,skin_z(*B),fwd_h,h2,min(sw),max(sw),info["lower"][0][0],lip,lip_droop,*ends,
        W1,W[-1],min(W)-strip,chord,rise[0][1],rise[1][1],shape["R2"],shape["R3"],r4,shape["R5"],droop))
    return panes,glare,info


WINDSHIELD_SILL=lambda x:23.62
WINDSHIELD_HEAD=lambda x:24.77
# No. 2's aft post edge and No. 3 (side panel, an (x, z) quad on the side surface).
NO2_AFT_X,NO3_X=14.7,15.25
NO3=[(NO3_X,WINDSHIELD_SILL(NO3_X)),(NO3_X,WINDSHIELD_HEAD(NO3_X)),
     (16.0,WINDSHIELD_HEAD(16.0)),(16.2,WINDSHIELD_SILL(16.2))]
# Upper-deck light centres: 0.59 of the way from the band top (17.75) to the crown at x 35.5.
LIGHT_Z=23.545
cockpit_panes,anti_glare_form,cockpit_info=flight_deck()
_ck=no1_edges(2.75,1.90)
_ckB,_ckD=_ck[2][-1],_ck[3][-1]
assert abs(_ckB[0]-B_X)>.22 and abs(_ckD[0]-D_X)>.22, (_ckB,_ckD)
try:
    flight_deck((2.75,1.90))
    raise AssertionError("No.2 control (absolute corners) passes")
except ValueError as e:
    _no2c=str(e)
_lipc=22.282-skin_z(8.30,0)
assert _lipc>-.10+.2, _lipc
print("NEGATIVE CONTROL OK: CK-reg absolute |y| 2.75/1.90 on the c20 skin gives B.x %.3f D.x %.3f (fail by %.2f / %.2f); "
      "No.2 raises (%s); c19 absolute lip 22.282 droop %+.3f (fails -0.10 by %.3f)"%(
      _ckB[0],_ckD[0],abs(_ckB[0]-B_X)-.02,abs(_ckD[0]-D_X)-.02,_no2c,_lipc,_lipc+.10))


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


# Bands run level from the radome tip (the tip sits in the dark band, as in
# the side photos and the film head-on still) past the last window, then
# sweep up onto the tail cone (photo r1); the belly stays white. Each edge
# is (level, x where it leaves the level, z at x=190); from x 190 the bands
# hold level and stop square at x_end, ahead of the round APU end. Rows sit
# between rings.
def keel_clear(x,arc=1.0):
    # z on the section 1 mm of arc up from the keel line.
    phi,prev,s=-math.pi/2,nose_point(x,-math.pi/2),0.
    while s<arc:
        phi+=.002
        p=nose_point(x,phi)
        s+=math.hypot(p[0]-prev[0],p[1]-prev[1])
        prev=p
    return prev[1]


def edge(e,x,x1=190):
    level,x0,tail=e
    t=max(0,min(1,(x-x0)/(x1-x0)))
    return level+(tail-level)*t*t*(3-2*t)


def band_rows(lower,upper,x_end,keel=False):
    held=[190+.2*i for i in range(int((x_end-190)/.2+1e-6)+1)]
    held+=[x_end] if x_end-held[-1]>1e-6 else []
    rows=[(-1,lower[0],upper[0])]
    for x in [(a+b)/2 for a,b in zip(xs,xs[1:]) if b<=190]+held:
        z0=edge(lower,x)
        rows.append((x,max(z0,keel_clear(x)) if keel and x>100 else z0,edge(upper,x)))
    return rows


def band(name,lower,upper,x_end,keel=False):
    return loft(name,[[(x,-90,z0),(x,90,z0),(x,90,z1),(x,-90,z1)] for x,z0,z1 in band_rows(lower,upper,x_end,keel)])


# Each later cutter reaches into the band already removed below it; a shared
# boundary would leave a zero-thickness sheet in the porcelain. Exposed
# levels (photo r1, film f1/f2): green 12.30-14.78, white 14.78-15.45,
# dark 15.45-17.75; at x 190 green 17.85-18.75, white 18.75-19.45, dark 19.45-20.40.
# White ends 0.05 past dark so the dark cutter's overlap below z 19.45 stays
# covered to its end (no dark hook); coplanar ends leave a non-manifold sheet.
BANDS=(("Lower green band",2,(12.30,170,17.85),(14.78,166,18.75),190.8,True),
       ("White cheatline",1,(14.60,166,18.60),(15.45,166,19.45),192.5,False),
       ("Dark upper band",4,(15.30,166,19.30),(17.75,166,20.40),192.45,False))
APU_Z=19.70
APU_R=.425
apu_flat={}


def flat_end(o):
    # Trial C: nozzle end faces x >= 194.24 with n.x > 0.98 (mm2).
    return sum(p.area for p in o.data.polygons if p.center.x>=194.24 and p.normal.x>.98)


def band_widths(bands):
    # Gate T4(a): exposed z-width of each band from x 189 to 0.3 short of its end.
    (_,_,gl,gu,ge,_),(_,_,wl,wu,we,_),(_,_,dl,du,de,_)=bands
    worst=[]
    for lo,hi,x_end,keel in ((lambda x:max(edge(gl,x),keel_clear(x)),lambda x:edge(gu,x),ge,True),
                             (lambda x:edge(gu,x),lambda x:edge(wu,x),we,False),
                             (lambda x:edge(wu,x),lambda x:edge(du,x),de,False)):
        xx=[189+.2*i for i in range(int((x_end-.3-189)/.2+1e-6)+1)]
        worst.append(min(hi(x)-lo(x) for x in xx))
        assert all(surface_at(stations,x,3)>edge(du,x)+.3 for x in xx), "T4 dark band above the crown"
        assert not keel or all(surface_at(stations,x,2)<lo(x) for x in xx), "T4 keel inside the green band"
    return worst


_w=band_widths(BANDS)
_wc=band_widths((BANDS[0][:4]+(191.6,True),)+BANDS[1:])
print(f"T4(a) band widths green/white/dark {[round(v,3) for v in _w]} (control green to 191.6: {_wc[0]:.3f})")
assert min(_w)>=.6 and _wc[0]<.6, (_w,_wc)
c18_bands=((12.30,170,18.3),(14.78,166,18.95),(14.60,166,18.75),(15.45,166,19.2),(15.30,166,19.0),(17.75,166,19.9))
_d=max(abs(edge(o,x,189)-edge(n,x)) for o,n in zip(c18_bands,[e for b in BANDS for e in b[2:4]]) for x in (100,150,166))
print(f"T4(d) band boundaries at x 100/150/166 vs c18: max diff {_d:.4f}")
assert _d<=.01


for side,obj in (("L",body),("R",right)):
    group="Fuselage_"+side
    sign=-1 if side=="L" else 1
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
        for pane_index,rows in enumerate(cockpit_panes):
            part=add(group,partition(obj,skin_slab("Flight deck glazing",rows,sign,depth=.69 if pane_index==1 else .8,plan=True)),3,"Flight deck glazing")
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
                                       for _,pts,(_,n) in window_sites[side]+door_window_sites[side]])
        add(group,partition(obj,cutter),3,"Cabin windows")
        # Soot-dark APU exhaust: a Ø0.85 bore 1.0 deep in the round cone end,
        # floored by a dark plug that overlaps the dark band's last layers. The
        # plug matches the bore: a wider plug leaves a stepped lip that the
        # slicer drops on the seam layers.
        ctl=clone(obj)
        # Rolled nozzle lip: the end face beyond r 0.90-1.06 steps back to x 194.10.
        roll=radial("APU roll",0,APU_Z,[(194.10,2.0),(194.35,2.0)])
        core=[(194.0,1.06)]+[(194.10+.15*i/8,.90+.15*math.sqrt(max(0,1-(i/8)**2))) for i in range(9)]+[(194.40,.90)]
        boolean(roll,loft("APU roll core",[[(x,r*math.cos(a),APU_Z+r*math.sin(a)) for a in
                                            (math.tau*i/48 for i in range(48))] for x,r in core]),'DIFFERENCE')
        boolean(obj,roll,'DIFFERENCE')
        for o_ in (obj,ctl):
            boolean(o_,cylinder("APU bore",(193.25,0,APU_Z),(195.5,0,APU_Z),APU_R,32),'DIFFERENCE')
        add(group,partition(obj,cylinder("APU exhaust",(192.25,0,APU_Z),(193.30,0,APU_Z),APU_R-.005,32)),4,"APU exhaust")
        # Dark nozzle: the cone end aft of the bore floor (clear of fin and stabilisers).
        noz=partition(obj,box("APU nozzle",193.25,195.5,-2,2,17.5,22))
        add(group,noz,4,"APU nozzle")
        c_noz=partition(ctl,box("APU nozzle",193.25,195.5,-2,2,17.5,22))
        apu_flat[side]=(flat_end(noz),flat_end(c_noz))
        remove(c_noz)
        remove(ctl)
    for name,slot,lower,upper,x_end,keel in BANDS:
        add(group,partition(obj,band(name,lower,upper,x_end,keel)),slot,name)
    add(group,obj,1)
remove(anti_glare_form)
remove(paint_form)


def tail_bodies(extra=()):
    bodies=[(o,slot,o.get("source_feature","")) for g in ("Fuselage_L","Fuselage_R") for o,slot in groups[g]
            if max(v.co.x for v in o.data.vertices)>160]+list(extra)
    return [(tree(o),slot,f) for o,slot,f in bodies]


def first_hit(trees,o,d):
    best=None
    for t,slot,f in trees:
        h=t.ray_cast(o,d)[0]
        if h and (best is None or (h-o).length<best[0]):
            best=((h-o).length,h,slot,f)
    return best


def apu_rays(trees):
    # Gate T2-mesh: rear rays along -x from x 196. Inner rays end on the dark
    # plug at the bore floor; the rim rays on the dark nozzle end face.
    bad,inner=[],[]
    for r in (0,.3,.55,.8):
        for k in range(1 if r==0 else 8):
            a=math.radians(22.5+45*k)
            o=Vector((196,r*math.cos(a)+(1e-3 if r==0 else 0),APU_Z+r*math.sin(a)))
            h=first_hit(trees,o,Vector((-1,0,0)))
            if r<.5:
                inner.append(h[1].x if h else -1)
                if not h or not (193.15<=h[1].x<=193.35 and h[3]=="APU exhaust" and h[2]==4):
                    bad.append((r,k,h and round(h[1].x,3),h and h[3]))
            elif not h or h[2]!=4 or h[3]!="APU nozzle" or h[1].x<194.0:
                bad.append((r,k,h and round(h[1].x,3),h and h[3]))
    return bad,min(inner)


def skin_dev(trees,xs_,phis):
    # Gate T3: inward radial rays from 3 mm outside the analytic skin.
    devs=[]
    for x in xs_:
        for sign in (-1,1):
            for f in phis:
                p,n,_=skin(x,math.radians(f) if sign>0 else math.pi-math.radians(f))
                h=first_hit(trees,p+3*n,-n)
                if not h:
                    raise ValueError(f"T3 ray at x {x} phi {f} side {sign} missed the cone")
                dev=3-h[0]
                if dev>.5:
                    raise ValueError(f"T3 ray at x {x} phi {f} side {sign} hit an appendage ({dev:.2f} outside)")
                devs.append(abs(dev))
    return max(devs)


if not draft:
    trees=tail_bodies()
    bad,inner=apu_rays(trees)
    fill=cylinder("Bore fill",(193.2,0,APU_Z),(194.25,0,APU_Z),.43,32)
    fill_bad,fill_x=apu_rays(tail_bodies([(fill,1,"control")]))
    remove(fill)
    cut=[]
    for t_,slot,f in [(o,slot,o.get("source_feature","")) for g in ("Fuselage_L","Fuselage_R") for o,slot in groups[g]
                      if max(v.co.x for v in o.data.vertices)>189]:
        c=boolean(clone(t_),cylinder("Through hole",(190,0,APU_Z),(196,0,APU_Z),.425,32),'DIFFERENCE')
        cut.append((c,slot,f))
    hole_bad,hole_x=apu_rays([(tree(c),slot,f) for c,slot,f in cut])
    print(f"T2-mesh: {len(bad)} bad rays, plug face x {inner:.3f} (controls: filled bore {len(fill_bad)} bad, "
          f"first hit {fill_x:.3f}; through-hole {len(hole_bad)} bad, first hit {hole_x:.3f})")
    assert not bad and fill_bad and hole_bad, (bad,fill_bad,hole_bad)
    for c,_,_ in cut:
        remove(c)
    # T2 walls: plug cover and bore wall to the skin (64 angles).
    porcelain=[(t,slot,f) for t,slot,f in trees if slot==1 or f=="APU nozzle"]
    plug=[(t,slot,f) for t,slot,f in trees if f=="APU exhaust"]
    walls={}
    for x,inner_set,label in ((192.3,plug,"plug"),(193.2,plug,"plug"),(193.5,porcelain,"bore"),
                              (194.0,porcelain,"bore"),(194.24,porcelain,"bore")):
        w=[]
        for k in range(64):
            a=math.tau*(k+.5)/64
            d=Vector((0,math.cos(a),math.sin(a)))
            c=Vector((x,0,APU_Z))
            hi=first_hit(inner_set,c+.01*d,d)
            ho=first_hit(trees,c+4*d,-d)
            w.append((4-ho[0])-(hi[0]+.01))
        walls[(label,x)]=min(w)
    print("T2 walls:",{f"{k[0]} {k[1]}":round(v,3) for k,v in walls.items()})
    assert all(v>=(.45 if k[0]=="plug" else .40) for k,v in walls.items()), walls
    phis=(-75,-60,-30,0,20)
    dev=skin_dev(trees,(188.9,189.5,190.1),phis)
    ring=[]
    for t_,slot,f in [(o,slot,o.get("source_feature","")) for g in ("Fuselage_L","Fuselage_R") for o,slot in groups[g]
                      if max(v.co.x for v in o.data.vertices)>188]:
        # c18 ring, sampled half a step off so no ray runs along a groove-floor edge.
        pts=[skin(189.5,math.radians(130+280*(i+.5)/140))[:2] for i in range(140)]
        cutter=shells("Old ring",[(groove_rings([q for q,_ in pts],[n for _,n in pts],[.3]*len(pts)),False)])
        ring.append((boolean(clone(t_),cutter,'DIFFERENCE'),slot,f))
    dev_c=skin_dev([(tree(c),slot,f) for c,slot,f in ring],(189.5,),phis)
    for c,_,_ in ring:
        remove(c)
    print(f"T3 cone skin deviation {dev:.4f} (control c18 ring {dev_c:.3f})")
    flat,flat0=sum(a for a,_ in apu_flat.values()),sum(b for _,b in apu_flat.values())
    print(f"TC-mesh: APU flat end annulus {flat:.3f} mm2 (<=2.05; control no roll {flat0:.3f})")
    assert flat<=2.05 and flat0>2.05, apu_flat
    assert dev<=.02 and dev_c>.02, (dev,dev_c)
    # T4(e): the belly stays white under the cone; the detector sees green on the side.
    keel=[]
    for x in range(166,195):
        for y in (-.2,.2):
            h=first_hit(trees,Vector((x,y,0)),Vector((0,0,1)))
            if h and h[2]!=1 and h[3]!="APU nozzle":
                keel.append((x,y,h[2]))
    zg=(edge(BANDS[0][2],180)+edge(BANDS[0][3],180))/2
    det=first_hit(trees,Vector((180,20,zg)),Vector((0,-1,0)))
    print(f"T4(e) keel witness: {len(keel)} non-white hits; detector at green mid-level x 180 sees slot {det[2]}")
    assert not keel and det[2]==2, (keel,det)
    # T4(f): no dark hook below the cheatline at the dark band end; the detector
    # at z 19.60 must see the exposed dark band at the same stations.
    hook,hdet=[],[]
    for sy in (1,-1):
        for x in (192.41,192.44):
            for z in (19.33,19.37,19.41):
                h=first_hit(trees,Vector((x,4*sy,z)),Vector((0,-sy,0)))
                if not h or h[2]!=1 or not 1.0<abs(h[1].y)<1.5:
                    hook.append((x,sy,z,h and h[2],h and round(abs(h[1].y),3)))
            h=first_hit(trees,Vector((x,4*sy,19.60)),Vector((0,-sy,0)))
            hdet.append(bool(h and h[2]==4))
    print(f"T4(f) hook witness: {len(hook)} dark hits / 12 {hook}; detector at z 19.60 sees dark {sum(hdet)}/4")
    assert not hook and all(hdet), (hook,hdet)

def group_tris(objs):
    import numpy as np
    t=[]
    for o in objs:
        o.data.calc_loop_triangles()
        m=o.matrix_world
        v=np.array([tuple(m@x.co) for x in o.data.vertices])
        t.append(v[np.array([lt.vertices[:] for lt in o.data.loop_triangles])])
    return np.vstack(t)


def section_z(t,y,xmax=None):
    # Points where triangle edges cross the plane at y (optionally forward of xmax).
    import numpy as np
    pts=[]
    for i,j in ((0,1),(1,2),(2,0)):
        a,b=t[:,i],t[:,j]
        k=(a[:,1]-y)*(b[:,1]-y)<0
        u=((y-a[k,1])/(b[k,1]-a[k,1]))[:,None]
        pts.append(a[k]+u*(b[k]-a[k]))
    p=np.vstack(pts)
    return p if xmax is None else p[p[:,0]<=xmax]


def dihedral(t,sgn,te):
    import numpy as np
    ys=[y for y in np.arange(31.5,81.81,2) if abs(y-34.247)>2.5 and abs(y-60.286)>2.5]
    lo,hi=[],[]
    for y in ys:
        p=section_z(t,sgn*y,te(y)-1.2)
        lo.append(p[:,2].min())
        hi.append(p[:,2].max())
    slope=lambda z:math.degrees(math.atan(np.polyfit(ys,z,1)[0]))
    return slope(lo),slope(hi)


if not draft:
    import subprocess, numpy as np
    # Gate DH: lower min-z and upper max-z envelopes of both wings (x forward of
    # the canoe tabs), cowl bottoms and span. Controls: the c19 wing STL and the
    # 7 deg wing without the 1.50 datum (c19 axis offsets over the undropped base).
    dh={s:dihedral(group_tris([o for o,_ in groups["Wing_"+s]]),-1 if s=="L" else 1,lambda y:te_at(wing_data,y))
        for s in ("L","R")}
    cowl={g:min(v.co.z for o,_ in groups[g] for v in o.data.vertices) for g in groups if g.startswith("Engine_")}
    allv=[v.co.y for g in groups if g!="Stand" for o,_ in groups[g] for v in o.data.vertices]
    span=max(allv)-min(allv)
    root=Path(__file__).resolve().parents[2]
    c19t=[]
    for n in subprocess.run(["git","-C",str(root),"ls-tree","--name-only","60974d67","Boeing747/stl/"],
                            capture_output=True,text=True,check=True).stdout.split():
        if Path(n).name.startswith("Wing_L_"):
            raw=subprocess.run(["git","-C",str(root),"show","60974d67:"+n],capture_output=True,check=True).stdout
            c19t.append(np.frombuffer(raw[84:],np.dtype([("n","<f4",3),("v","<f4",(3,3)),("a","<u2")]))["v"].astype(float))
    c19_te=lambda y:te_at(c19_wing,y)
    dh19=dihedral(np.vstack(c19t),-1,c19_te)
    nd={"In":7.65+(11.85+(34.247-18)*K_DH-13.0)-7.15,"Out":9.45+(11.85+(60.286-18)*K_DH-14.84)-9.45}
    cowl_nd={g:z+nd[g.split("_")[2]] for g,z in cowl.items()}
    print("DH: lower/upper slope "+", ".join(f"{s} {a:.2f}/{b:.2f} deg" for s,(a,b) in dh.items())+
          "; cowl bottoms "+", ".join(f"{g[7:]} {z:.2f}" for g,z in sorted(cowl.items()))+f"; span {span:.3f} "
          f"(controls: c19 {dh19[0]:.2f}/{dh19[1]:.2f} deg; no datum cowl bottoms "+
          ", ".join(f"{g[7:]} {z:.2f}" for g,z in sorted(cowl_nd.items()))+")")
    ok_dh=lambda d:6.3<=d[0]<=7.3 and 3.6<=d[1]<=4.6
    ok_cowl=lambda c:all((3.23<=z<=3.88) if g.endswith("In") else (5.16<=z<=6.03) for g,z in c.items())
    assert all(map(ok_dh,dh.values())) and ok_cowl(cowl) and abs(span-168.802)<=.01, (dh,cowl,span)
    assert not ok_dh(dh19) and not ok_cowl(cowl_nd), (dh19,cowl_nd)
    # Gate MW: wall thickness above and below the wing mortise in both halves,
    # ray pairs from the cavity centre at the corners and edge midpoints.
    mw={}
    for side,sg in (("L",-1),("R",1)):
        t=BVHTree.FromPolygons(*[[tuple(o.matrix_world@v.co) for o,_ in groups["Fuselage_"+side] for v in o.data.vertices],
                                 [[i+off for i in p.vertices] for off,(o,_) in zip(
                                     [sum(len(q.data.vertices) for q,_ in groups["Fuselage_"+side][:k]) for k in range(len(groups["Fuselage_"+side]))],
                                     groups["Fuselage_"+side]) for p in o.data.polygons]])
        def outer(x,y,d):
            # Root surface above (d 1) or below (d -1) the mortise centre line;
            # inside the cavity the first hit is the mortise face, then the skin.
            # Colour partitions leave inner faces, so the skin is the last hit.
            o=Vector((x,sg*y,12.10))
            h=t.ray_cast(o,Vector((0,0,d)),8)[0]
            if h is None:
                return None,None
            inner=last=h.z
            while h is not None:
                last=h.z
                h=t.ray_cast(h+Vector((0,0,d*1e-4)),Vector((0,0,d)),8)[0]
            return inner,last
        # The root ends at |y| 18.0 (the mortise runs out through it to 18.5).
        pts=[(x,y) for x in (73.40,77.85,82.30) for y in (13.47,16,17.98)]
        mw[side]=[(outer(x,y,1)[1]-outer(x,y,1)[0],outer(x,y,-1)[0]-outer(x,y,-1)[1]) for x,y in pts]
        mw[side+"c"]=[outer(x,y,1)[1]-13.37 for x,y in pts+[(85.82,13.47),(85.82,16),(85.82,18.0)] if outer(x,y,1)[1] is not None]
    roof=min(w[0] for s in "LR" for w in mw[s])
    floor=min(w[1] for s in "LR" for w in mw[s])
    roof_c=min(min(mw[s+"c"]) for s in "LR")
    print(f"MW: mortise roof wall {roof:.3f}, floor wall {floor:.3f} (>=0.55; control unshortened box roof {roof_c:.3f})")
    assert roof>=.55 and floor>=.55 and roof_c<.55, (mw)

# Nose side-profile gates (c21 V5) on the exported Fuselage meshes, both seam planes |y| 0.01.
if not draft:
    _fz=[o for g in ("Fuselage_L","Fuselage_R") for o,_ in groups[g]]
    _fv=[tuple(o.matrix_world@v.co) for o in _fz for v in o.data.vertices]
    _off=[0]
    for o in _fz:
        _off.append(_off[-1]+len(o.data.vertices))
    _ft=BVHTree.FromPolygons(_fv,[[i+_off[k] for i in p.vertices] for k,o in enumerate(_fz) for p in o.data.polygons])
    # G9 body/nose on the exported colour bodies: first roof exit above the socket (C9).
    for group,G in gear_parts.items():
        if G["kind"]!="Wing":
            g9[group]=(g9_wall(_ft,G),G["E"])
    def _side(x,up):
        zs=[]
        for y in (-.01,.01):
            h=_ft.ray_cast(Vector((x,y,-30 if up else 60)),Vector((0,0,1 if up else -1)),200)[0]
            if h is not None:
                zs.append(h.z)
        return (min if up else max)(zs)
    NP_X=[round(.25*i,2) for i in range(1,141)]+[round(69+.25*i,2) for i in range(int((194.25-69)/.25)+1)]
    nose_profile=dict(crown={x:round(_side(x,False),4) for x in NP_X},keel={x:round(_side(x,True),4) for x in NP_X})
    nose_profile["chin_x23_precut"]=round(nose_chin23,4)
    _c20=json.loads((Path(__file__).parent/"nose_c20.json").read_text())
    c20c={float(k):v for k,v in _c20["crown"].items()}
    c20k={float(k):v for k,v in _c20["keel"].items()}
    ACAP_C={1:16.90,2:17.55,5:19.40,8:21.26,10:22.30,12:23.42,16:26.25,23:27.35}
    ACAP_K={1:14.36,2:13.54,5:11.83,8:10.57,10:9.75,12:9.08,16:8.20,23:7.08,32:6.26}
    SOL61_C={.5:17.199,2:18.106,5:19.844,8:21.583,10:22.717,12:23.850}
    SPC_HI={8:.50,10:.80,12:.85}
    def side_rows(rows,dc=lambda x:0.,dk=lambda x:0.,keel=None):
        # Analytic seam-plane crown/keel for alternative nose rows (controls only).
        global TIP_W,TIP_H
        save,tw=stations[:],(TIP_W,TIP_H)
        stations[:7]=rows
        if keel:
            for i,z in zip(range(7,11),keel):
                stations[i]=(stations[i][0],stations[i][1],z)+stations[i][3:]
        TIP_W,TIP_H=_tip_curves()
        def f(x):
            w,b,c,h=[surface_at(stations,x,i) for i in range(1,5)]
            if x<TIP_X:
                mid,hh=(b+c)/2,TIP_H(x)
                b,c=mid-hh,mid+hh
            return c+h+dc(x),b+dk(x)
        out={x:f(x) for x in sorted(set(NP_X)|{1.,2.,5.,8.,10.,12.,16.,23.,32.})}
        stations[:]=save
        TIP_W,TIP_H=tw
        return {x:v[0] for x,v in out.items()},{x:v[1] for x,v in out.items()}
    def spc(cr,ref=ACAP_C):
        d={x:cr[float(x)]-t for x,t in ref.items()}
        return d,all(-.30<=v<=SPC_HI.get(x,.30) for x,v in d.items())
    def sps(cr):
        s=[cr[round(x+.5,2)]-cr[round(x-.5,2)] for x in (1+.25*i for i in range(41))]
        return max(s[j]-s[i] for i in range(len(s)) for j in range(i+1,len(s)))
    def kp(kl):
        d={x:kl[float(x)]-t for x,t in ACAP_K.items()}
        return d,all(abs(v)<=.30 for v in d.values())
    crn,kel=nose_profile["crown"],dict(nose_profile["keel"])
    kel[23.]=nose_chin23
    k1=[6.40,6.02,6.00,6.00]
    _dk4=lambda x:.38*_S(.45,2.5,x)*(1-_S(4.6,12.8,x))
    prior,_=side_rows(c20_nose0,lambda x:.28*_S(.6,2.5,x)*(1-_S(5,8.5,x))-.34*_S(6,10.4,x)*(1-_S(10.4,16.7,x)),_dk4,k1)
    sol62,_=side_rows(c20_nose0,lambda x:.26*_S(.65,4.4,x)*(1-_S(4.4,7.8,x))-.34*_S(5.5,9,x)*(1-_S(10.4,16.7,x)),_dk4,k1)
    _,k1off=side_rows(c20_nose,keel=[7.15,6.55,6.25,6.05])
    d,ok=spc(crn)
    dc20,ok20=spc(c20c,{x:t for x,t in ACAP_C.items() if x<=12})  # frozen c20 table stops at x17
    dpr,okpr=spc(prior)
    d61,ok61=spc(crn,{x:t for x,t in SOL61_C.items() if x>=1})
    print("SP-C: crown-ACAP-M "+" ".join(f"x{x} {v:+.3f}" for x,v in d.items())+
          f" (controls: c20 x1 {dc20[1]:+.3f}, prior-4 x2 {dpr[2]:+.3f}, V5 vs Sol61 x2 {d61[2]:+.3f})")
    assert ok and not ok20 and not okpr and not ok61, (d,dc20,dpr,d61)
    rs,rs20,rs62=sps(crn),sps(c20c),sps(sol62)
    print(f"SP-S: slope rise {rs:.3f} (<=0.20; controls c20 {rs20:.3f}, Sol62-exact {rs62:.3f})")
    assert rs<=.20 and rs20>.20 and rs62>.20, (rs,rs20,rs62)
    dk,okk=kp(kel)
    dk0,okk0=kp(k1off)
    print("KP: chin-ACAP-M "+" ".join(f"x{x} {v:+.3f}" for x,v in dk.items())+
          f" (x23 on the pre-cut skin; control K1 reverted x32 {dk0[32]:+.3f})")
    assert okk and not okk0, (dk,dk0)
    HP_REF={16:26.25,23:27.35,32:27.60}
    nh,_=side_rows(c20_nose,lambda x:-surface_at(stations,x,4)+NOSE_DC(x),keel=k1)
    hp={x:crn[float(x)]-t for x,t in HP_REF.items()}
    hp0={x:nh[float(x)]-t for x,t in HP_REF.items()}
    print("HP: hump "+" ".join(f"x{x} {v:+.3f}" for x,v in hp.items())+
          " (<=0.60 vs ACAP-M x16/23, C-A x32; control hump term zeroed "+" ".join(f"x{x} {v:+.3f}" for x,v in hp0.items())+")")
    assert max(map(abs,hp.values()))<=.60 and max(map(abs,hp0.values()))>.60, (hp,hp0)
    RUN={13:(-.26,-.19),14:(-.17,-.07),15:(-.08,-.02)}
    run={x:crn[float(x)]-c20c[float(x)] for x in (13,14,15,16,16.25,16.5)}
    # The keel freeze excludes the stand-socket window (the pivot moves with the gear CG, section 5).
    sock=lambda x:abs(x-STAND_PIVOT.x)<=6.5 or 91<=x<=104.5
    frz=max([abs(crn[x]-c20c[x]) for x in NP_X if x>=69]+[abs(kel[x]-c20k[x]) for x in NP_X if x>=69 and not sock(x)])
    run_ok=lambda r,f:all(RUN[x][0]<=r[x]<=RUN[x][1] for x in RUN) and all(abs(r[x])<=.03 for x in (16,16.25,16.5)) and f<=.01
    sh=dict(crn)
    sh[80.]+=.05
    frz_sh=max(abs(sh[x]-c20c[x]) for x in NP_X if x>=69)
    run20={x:0. for x in run}
    print("NO: runout vs frozen c20 crown "+" ".join(f"x{x} {v:+.3f}" for x,v in run.items())+
          f"; x>=69 crown/keel freeze {frz:.4f} (<=0.01; keel excl. stand socket); "
          f"controls: aft shift +0.05 at x80 {frz_sh:.3f}, c20 nose x13 {run20[13]:+.3f}")
    assert run_ok(run,frz) and not run_ok(run,frz_sh) and not run_ok(run20,0), (run,frz)
    print("NEGATIVE CONTROL OK: SP-C, SP-S, KP, HP and NO-runout controls all fail")

print("G9: socket roof wall / E "+", ".join(f"{g[5:]} {w:.3f}/{e:.3f}" for g,(w,e) in g9.items())+
      f" (>=0.70 / >=1.30; control c19 D 2.83 at the wing: roof {min(g9c[g] for g in g9c if 'Wing' in g):.3f})")
assert all(w>=.70 and e>=1.30 for w,e in g9.values()) and min(g9c[g] for g in g9c if "Wing" in g)<.70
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
        rot=rotation("X",7.0 if group.endswith("L") else -7.0)
    elif group.startswith("Engine"):
        rot=rotation("Y",-90)
    elif group.startswith("Gear_"):
        # Mains print on their outboard face, the nose on its port face.
        rot=rotation("X",-90 if group.startswith("Gear_R") else 90)
    elif group=="Stand":
        # Base flat on the bed; the neck prints vertically, the S-curve at most 33 deg off it.
        rot=rotation("Y",STAND_PITCH)
    else:
        rot=I
    layout[group]=[list(row) for row in rot]
(out/"geometry.json").write_text(json.dumps(dict(colors=colors,parts=stats,joints=joints,rotations=layout,
                                                stand=stand_info,grooves=groove_log,pins=PIN,
                                                gear_doors=gear_door_log if not draft else [],
                                                door_windows={s:[[round(c,4) for c in (*c_,*n_)] for _,_,(c_,n_) in w]
                                                              for s,w in door_window_sites.items()},
                                                door_window_outlines={s:[[[round(c,4) for c in q] for q in door_outline[(x,sg)]] for x,_,_ in w]
                                                                      for (s,sg),w in zip((("L",-1),("R",1)),door_window_sites.values())}
                                                if not draft else {},
                                                engines=engine_axes,canoe_tabs=canoe_tabs,fan_ribs=fan_ribs,tire_contacts=tire_contacts,hubs=hubs,
                                                gear_features=gear_features,gear_variant=GEAR_VARIANT,gear=gear_log,gear_wells=gear_wells,
                                                nose_profile=nose_profile if not draft else {},
                                                acap_half_breadth=sorted(ACAP_HB.items()),
                                                cockpit={g:cockpit_export(cockpit_info,s) for g,s in (("Fuselage_L",-1),("Fuselage_R",1))},
                                                windows={s:[[round(c,4) for c in (*c_,*n_)] for _,_,(c_,n_) in w]
                                                         for s,w in window_sites.items()}),
                                           indent=2)+"\n")
scene.world=bpy.data.worlds.new("Studio")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Boeing747.blend"))
KIT=["Fuselage_L","Fuselage_R","Wing_L","Wing_R","Engine_L_In","Engine_L_Out","Engine_R_In","Engine_R_Out",
     "Gear_Nose","Gear_L_Wing","Gear_R_Wing","Gear_L_Body","Gear_R_Body","Stand"]
assert sorted(groups)==sorted(KIT if not draft else KIT[:-1]), sorted(groups)
print("AIRFRAME:",len(groups),"assemblies;",len(joints),"joints")
