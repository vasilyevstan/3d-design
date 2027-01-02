"""Build the 200 mm N473EV display kit in a fresh background Blender process."""
import functools
import json
import math
import os
import re
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


if not bpy.app.background:
    raise RuntimeError("Run in a separate background Blender, never the open Margaret scene.")
args = sys.argv[sys.argv.index("--") + 1:]
out = Path(args[0]).resolve()
if "--c37" in args:
    import subprocess
    subprocess.run([os.environ["C37_PYTHON"], "-B", str(Path(__file__).with_name("c37split.py")),
                    str(out)], check=True)
    bpy.ops.wm.quit_blender()
    sys.exit(0)
if "--c36" in args:
    # Use the published C35 facets. L7 permits one cut, not a fresh loft.
    import subprocess
    subprocess.run([os.environ["C36_PYTHON"], "-B", str(Path(__file__).with_name("c36tail.py")),
                    str(out)], check=True)
    bpy.ops.wm.quit_blender()
    sys.exit(0)
if "--c35" in args:
    # C35 is a post-loft operation on the exact C33 F1d release facets.
    # Never regenerate the native FB1 joint or resample an outboard panel.
    import subprocess
    subprocess.run([os.environ["C35_PYTHON"], "-B", str(Path(__file__).with_name("c35wing.py")),
                    str(out)], check=True)
    bpy.ops.wm.quit_blender()
    sys.exit(0)
draft = "--draft" in args[1:]
DEBUG_WELD = "--debug-weld" in args[1:]
out.mkdir(parents=True, exist_ok=True)
(out / "stl").mkdir(exist_ok=True)
C33=os.environ.get("C33_ROOT","")
if C33:
    assert C33=="F1d"
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import c33root as R33
    c33_checks=[]
    def checked33(name,ok,negative,detail):
        msg=f"GATE {name} {'PASS' if ok else 'FAIL'} / {'CONTROL BROKEN' if negative else 'NEGATIVE CONTROL OK'}: {detail}"
        c33_checks.append(msg)
        print(msg,flush=True)
        (out/"root-gates.txt").write_text("\n".join(c33_checks)+"\n")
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


def boolean(obj, cutter, op, keep=False, solver='MANIFOLD'):
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(op, 'BOOLEAN')
    mod.operation = op
    mod.solver = solver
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
            (121,9.1985,6,24.8,0)]
# C26 aft stations (origin/main 835e148): keel up to 3.7 low against ACAP p028 (C27 R5, control).
c26_aft = [(139,9.05,6.8,24.8,0),(153,8.2,8.55,24.6,0),(169,5.85,11.8,24.15,0),(183,2.95,15.15,23.1,0),
           (191,1.45,17.8,21.3,0),(194.25,1.05,18.65,20.75,0)]
# C27 R5a + A2.9: aft keel and tail cone raised onto ACAP p028; half-breadths unchanged.
c27_aft = [(128,9.17,6.45,24.8,0),(139,9.05,8.20,24.8,0),(153,8.2,11.30,24.6,0),(169,5.85,14.95,24.3,0),
           (183,2.95,18.30,24.0,0),(191,1.55,20.15,23.35,0),(194.25,1.05,20.80,23.0,0)]
c26_stations = stations+c26_aft
stations = stations+c27_aft
# C27 R5c: fin root row z (c26 20.0).
FIN_ROOT_Z = 21.5


def cone_check(nodes, fin_root=None):
    # Gate T1 (C27 R5b): the cone runs straight from x 185 to a round end face >= 2.0 deep
    # centred at z 21.8 +-0.4, and the crown stays 0.3 above the fin root where it sits.
    fin_root = FIN_ROOT_Z if fin_root is None else fin_root
    prof = lambda x: [surface_at(nodes, x, c) for c in (1,2,3)]
    A, B = prof(185), prof(194.25)
    dev = max(abs(p-(a+(b-a)*(x-185)/9.25)) for x in (185+.25*i for i in range(1,37))
              for p,a,b in zip(prof(x),A,B))
    return dev, min(2*B[0], B[2]-B[1]), min(prof(186+.25*i)[2]-fin_root for i in range(21)), (B[1]+B[2])/2


def cone_ok(nodes, fin_root=None):
    dev, end, buried, centre = cone_check(nodes, fin_root)
    return dev <= .2 and end >= 2.0 and buried >= .3 and abs(centre-21.8) <= .4


c18_cone = stations[:-2]+[(191,1.35,17.5,21.5,0),(194.25,.4,19.1,20.25,0)]
print("T1 cone dev %.4f, end %.2f, buried %.2f, end centre %.2f (control c18 %.3f / %.2f; control c26 end centre %.2f)"%(
    cone_check(stations)+cone_check(c18_cone)[:2]+cone_check(c26_stations,20.0)[3:]))
assert cone_ok(stations), f"T1 cone fairness/end/fin depth {cone_check(stations)}"
assert not cone_ok(c18_cone) and cone_check(c18_cone)[0] > .2 and cone_check(c18_cone)[1] < 2.0, cone_check(c18_cone)
assert not cone_ok(stations[:-2]+[(191,1.55,20.15,FIN_ROOT_Z+.2,0),stations[-1]]), "T1 buried-depth control"
assert not cone_ok(c26_stations,20.0) and abs(cone_check(c26_stations,20.0)[3]-21.8) > .4, "T1 c26 end-centre control"
# Gate R5-keel (C27 R5): keel z at y 0 against ACAP p028, +-0.6 per point and mean |dev| <= 0.35;
# crown aft 183/191/194.25 -> 24.0/23.35/23.0 +-0.4 (A2.9). Control: the c26 stations.
R5_KEEL={125:6.3,130:6.8,135:7.55,140:8.5,145:9.4,150:10.6,160:12.9,170:15.2,180:17.6,185:18.75,190:19.95}
R5_CROWN={183:24.0,191:23.35,194.25:23.0}


def keel_gate(nodes):
    d=[surface_at(nodes,x,2)-t for x,t in R5_KEEL.items()]
    c=[surface_at(nodes,x,3)-t for x,t in R5_CROWN.items()]
    return max(map(abs,d)), sum(map(abs,d))/len(d), max(map(abs,c))


_kg,_kg0=keel_gate(stations),keel_gate(c26_stations)
print("R5-keel: max |dev| %.3f (<=0.6), mean %.3f (<=0.35), crown aft max |dev| %.3f (<=0.4) "
      "(control c26: max %.3f, mean %.3f, crown %.3f)"%(_kg+_kg0))
assert _kg[0]<=.6 and _kg[1]<=.35 and _kg[2]<=.4, _kg
assert _kg0[0]-.6>=1.0 and _kg0[1]>.35, _kg0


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


# C31 Z2 / FINAL F5 (R9 belly split): lower lobe only. For sin a < 0 the section half-height below zc grows by
# BELLY_D(x) = -Delta(x)/scale (C29 units); zc = (bottom + crown)/2, the crown, the half breadth and its waterline are
# unchanged. Delta = C31_BELLY physical (default -1.70 at C31_K != 1, 0 = C30 bytes) over x160 150.0 -> 270.0 with cosine
# blends 80.0 -> 150.0 and 270.0 -> 307.5 (C31 FINAL-B B2: forward blend moved aft from 49.5 -> 87.0; KP x32 stays +-0.30;
# C31_BELLY_X overrides the four x160 stations: premature-fade / G-KF / B4 fallback controls).
# C31_BELLY_MODE=profile applies the same Delta to profile() bottom instead (control: the max-breadth waterline moves).
_C31_KB=float(os.environ.get("C31_K","1.0"))
_C31_SB=1.766575*_C31_KB
C31_BELLY=float(os.environ.get("C31_BELLY","-1.70" if abs(_C31_KB-1.0)>1e-9 else "0"))
C31_BELLY_X=[float(v) for v in os.environ.get("C31_BELLY_X","80.0,150.0,270.0,307.5").split(",")]
C31_BELLY_MODE=os.environ.get("C31_BELLY_MODE","section")


def belly_w(x,st=None):
    # Blend weight 0..1 at C29 station x (x160 = x * scale); st = other x160 stations (controls only).
    a,b,c,d=st or C31_BELLY_X
    u=x*_C31_SB
    if u<=a or u>=d:
        return 0.
    if u<b:
        return (1-math.cos(math.pi*(u-a)/(b-a)))/2
    if u<=c:
        return 1.
    return (1+math.cos(math.pi*(u-c)/(d-c)))/2


def belly_d(x):
    # Extra lower-lobe depth (C29 units, >= 0 for a deeper belly) of the ruled section() mode.
    return 0. if C31_BELLY_MODE!="section" else -C31_BELLY/_C31_SB*belly_w(x)


if C31_BELLY_MODE=="profile":
    _profile_c30=profile
    def profile(x):
        w, bottom, crown, hump = _profile_c30(x)
        return w, bottom+C31_BELLY/_C31_SB*belly_w(x), crown, hump


def section(x, d=None):
    # d: lower-lobe extra depth override (C31 c31_belly export of the no-belly reference loft only; None = the ruled belly_d)
    w, bottom, crown, hump = profile(x)
    d = belly_d(x) if d is None else d
    return [(x, w*math.cos(a)*m_sh(x,math.sin(a)),
             (bottom+crown)/2+((crown-bottom)/2+(d if math.sin(a)<0 else 0.))*math.sin(a)+hump*max(0,math.sin(a))**HUMP_N)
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


# C29 B3: fin print section for every fin row z >= FIN_ZONE_Z (upright one-piece print, layer sections across the fin).
# FINAL-B B3: true C28 shape forward of 0.27c, held at tmax to 0.35c, linear taper 0.35c -> blunt TE 0.45 (F0),
# toe radius 0.50 (circle) -> t(LE+0.10) 0.600 >= 0.45, t(LE+0.30) 0.917 >= 0.90.
FIN_ZONE_Z=27.72
MORT_CAP=float(os.environ.get("C29_MORT_CAP","13.30"))   # C29 B10 wing mortise roof cap
FIN_TE_T=float(os.environ.get("C29_FIN_TE",".45"))
FIN_NOSE=(.50,.50)   # FINAL-B B3 (A2): toe radius 0.50 -> t 0.600 at LE+0.10, 0.917 at LE+0.30
FIN_TIP_T=float(os.environ.get("C29_FIN_TIP","1.50"))   # F0 1.50 / F1 1.70
FIN_FS=[0,.0025,.005,.0075,.01,.0125,.015,.02,.025,.03,.04,.05,.06,.08,.10,.13,.17,.21,.27,.35,.42,.50,.60,.70,.78,.86,.94,1]


def fin_half_c29(f,th,chord):
    x=f*chord
    a,b=FIN_NOSE
    nose=b*math.sqrt(max(0.,1-(1-x/a)**2)) if x<a else b
    if f<=.35:
        h=max(fin_half(f,th) if f<.27 else th/2,nose)   # true C28 shape forward of 0.27c, plateau to tmax at 0.35c
    else:
        h=max(th/2+(FIN_TE_T/2-th/2)*(f-.35)/.65,min(nose,FIN_TE_T/2))
    return min(h,th/2)


def fin_h(z,f,rows=None):
    rows=rows or fin_rows
    le,te,th=[rows_at(rows,z,k) for k in (1,2,4)]
    return fin_half_c29(f,th,te-le) if z>=FIN_ZONE_Z-1e-6 else fin_half(f,th)


def foil(name, rows, vertical=False, dz=None):
    # Rows: span station, leading/trailing x, lower datum, thickness. Flat lower
    # land through mid-chord gives a first layer when the dihedral is rotated out.
    # The fin is symmetric about its chord plane so both split halves keep the
    # same thickness to the rudder trailing edge.
    contour = [(0,.34),(.018,.62),(.055,.81),(.13,.96),(.27,1),(.42,.91),
               (.60,.72),(.78,.48),(.94,.29),(1,.22),(1,0),
               (.28,0),(.13,.025),(.045,.11),(.012,.22)]
    fs=FIN_FS if vertical else [f for f,_ in UPPER]
    rings = []
    for row in rows:
        s, le, te, base, th = row[:5]
        if dz:
            assert len(row)==6 and not vertical
            ring=[]
            for f,face in root_skin.contour:
                x=le+(te-le)*f
                z=wing_up_v(th,row[5],f) if face=="upper" else lerp(LOWER,f)*row[5]
                ring.append((x,s,base+z+dz(x,s,f,face)))
            assert len(ring)==len(root_skin.contour) and (not rings or len(rings[0])==len(ring))
            rings.append(ring)
            continue
        if len(row)==6:   # B7 wing: upper on th (LE fade), lower + LE vertex on th_lo
            th_lo=row[5]
            rings.append([(le+(te-le)*f, s, base+(wing_up_v(th,th_lo,f) if k<10 else v*th_lo)) for k,(f,v) in enumerate(contour)])
            continue
        if vertical:
            side=[(le+(te-le)*f,fin_half_c29(f,th,te-le) if s>=FIN_ZONE_Z-1e-6 else fin_half(f,th)) for f in fs]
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


def fg1_class_depth(nz):
    # FINAL-G FG1 a: CAD depth (C30 mm) by the outward-normal class, linear blend over |nz| 0.65-0.75
    a=min(1.0,max(0.0,(abs(nz)-.65)/.10))
    return FG1_SIDE+(FG1_TOP-FG1_SIDE)*a


def fg1_thickness(bvh,p,o):
    # CAD skin thickness along -o at p (C29 units): first hit from 0.3 outside = the skin, second = the far face.
    org=p+o*.3
    h1=bvh.ray_cast(org,-o)
    if h1[0] is None:
        return None
    h2=bvh.ray_cast(h1[0]-o*1e-4,-o)
    return None if h2[0] is None else (h2[0]-h1[0]).length


def groove_rings(pts,outs,depths,hw=.24,closed=False,log=None,target=None,share=1.0):
    # Engraved line: 0.48 mm wide, cut to the given depth along the local
    # outward direction and overshooting 0.6 mm into the air. log=(feature,
    # group) records sampled centreline points for the G-code groove gate.
    round_nose=False
    ext=None
    if C30_Z6 and log:
        hw=Z6_HW
        if FG1:
            # FINAL-G FG1: D_i = min(D_class(nz_i), t_i - 0.60) (C30 mm, /S into the C29 frame); the C29 "d+0.06" proxy is deleted.
            bvh=BVHTree.FromPolygons([target.matrix_world@v.co for v in target.data.vertices],[tuple(q.vertices) for q in target.data.polygons]) if target is not None else None
            nd=[]
            m_=len(pts)
            for i,p in enumerate(pts):
                dc=fg1_class_depth(outs[i].z)/C30_S
                # run7 fix (deviation #49): t_i = MIN of the ray-cast thickness at the centreline and at +-0.9 hw across the cutter, so
                # the residual under the whole round-nose floor (not only its centre) is >= 0.60 (run6 G9b: opposed hinge 0.550-0.598)
                a_,b_=(pts[i-1],pts[(i+1)%m_]) if closed else (pts[max(0,i-1)],pts[min(m_-1,i+1)])
                tg_=b_-a_; tg_=(tg_-outs[i]*tg_.dot(outs[i]))
                sdn_=tg_.cross(outs[i]).normalized() if tg_.length>1e-9 else Vector((0,0,0))
                ts_=[fg1_thickness(bvh,p+sdn_*(k*.9*hw),outs[i]) for k in (0,-1,1)] if bvh is not None else [None]
                ts_=[x for x in ts_ if x is not None]
                t=min(ts_) if ts_ else None
                # share=2: an opposed groove is cut later at the same station (elevator hinge upper/lower); the first one takes half of
                # t - 0.60 so both reach the max-min fixed point of D = min(D_class, t_final - 0.60) (deviation #47)
                lim=None if t is None else (t-FG1_RES/C30_S)/share
                d=dc if lim is None else min(dc,lim)
                tag="SKIN-LIMITED" if (lim is not None and lim<dc) else None
                nd.append(max(d,0.0))
                fg1_log.append(dict(feature=log[0],group=log[1],i=i,p=[round(c,4) for c in p],nz=round(outs[i].z,4),
                                    d_class=round(dc*C30_S,4),t=None if t is None else round(t*C30_S,4),
                                    d=round(max(d,0.0)*C30_S,4),tag=tag,share=share))
            depths=nd
            round_nose=True
            # run7 (deviation #50): open-end overcut. The cutter runs FG1_OVERCUT (C30 mm) past each open end along the end tangent so
            # the designed end sample is not read on the end wall (run6: 0.03-0.17 rounded at s = 0 / L; T-junction starts 0.4 mm short
            # of the crossing groove left a filled sliver). The logged centreline (gate datum) is unchanged; the overcut points obey the
            # same class depth and residual rule and are logged in fg1_log with overcut=True for the FG1-b residual audit.
            if (not closed) and FG1_OVERCUT>0 and len(pts)>1:
                e_=FG1_OVERCUT/C30_S; m_=len(pts); xp=[None,None]
                for j,(i0,i1) in enumerate(((0,1),(m_-1,m_-2))):
                    tv=pts[i0]-pts[i1]; tv=tv-outs[i0]*tv.dot(outs[i0])
                    if tv.length<1e-9:
                        continue
                    q=pts[i0]+tv.normalized()*e_
                    dc=fg1_class_depth(outs[i0].z)/C30_S
                    tq=None
                    if bvh is not None:
                        ts_=[fg1_thickness(bvh,q+tv.normalized().cross(outs[i0]).normalized()*(k*.9*hw),outs[i0]) for k in (0,-1,1)]
                        ts_=[x for x in ts_ if x is not None]; tq=min(ts_) if ts_ else None
                    lim=None if tq is None else (tq-FG1_RES/C30_S)/share
                    dq=max(dc if lim is None else min(dc,lim),0.0)
                    xp[j]=(q,outs[i0],dq)
                    fg1_log.append(dict(feature=log[0],group=log[1],i=(-1 if j==0 else m_),p=[round(c,4) for c in q],nz=round(outs[i0].z,4),
                                        d_class=round(dc*C30_S,4),t=None if tq is None else round(tq*C30_S,4),d=round(dq*C30_S,4),
                                        tag=("SKIN-LIMITED" if (lim is not None and lim<dc) else None),share=share,overcut=True))
                ext=xp
        else:
            # Z6: CAD 0.425 W x 0.325 D physical; a skin-limited sample keeps its C29 residual (depth d+0.06 C29 = residual >= 0.60 phys)
            depths=[min(Z6_D,d+.06) for d in depths]
    if log:
        # C30 FF1c: every cutter ring is logged (was every 3rd) so the gate datum is the swept centreline itself
        stride=1 if (C30_Z6 and FG1) else 3
        groove_log.append(dict(feature=log[0],group=log[1],closed=bool(closed),points=[
            [round(c,4) for c in (*pts[i],*outs[i],depths[i])] for i in range(0,len(pts),stride)]))
    if ext is not None:
        pts=([ext[0][0]] if ext[0] else [])+list(pts)+([ext[1][0]] if ext[1] else [])
        outs=([ext[0][1]] if ext[0] else [])+list(outs)+([ext[1][1]] if ext[1] else [])
        depths=([ext[0][2]] if ext[0] else [])+list(depths)+([ext[1][2]] if ext[1] else [])
    rings=[]
    m=len(pts)
    for i,p in enumerate(pts):
        a,b=(pts[i-1],pts[(i+1)%m]) if closed else (pts[max(0,i-1)],pts[min(m-1,i+1)])
        o=outs[i]
        t=b-a
        t=(t-o*t.dot(o)).normalized()
        sd=t.cross(o)*hw
        d=depths[i]
        if round_nose:
            # FINAL-G FG1 a / FF1c: one swept round-nose cutter (bottom = half-ellipse, horizontal semi-axis hw, vertical min(hw, d))
            rv=min(hw,d) if d>1e-6 else 1e-4
            sdn=t.cross(o)
            ring=[p+sdn*hw*math.cos(math.pi*k/8)-o*(d-rv+rv*math.sin(math.pi*k/8)) for k in range(9)]
            rings.append(ring+[p-sd+o*.6,p+sd+o*.6])
        else:
            rings.append([p+sd-o*d,p-sd-o*d,p-sd+o*.6,p+sd+o*.6])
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
c26_wing_data = [(y,le,te,wbase(y),th) for y,le,te,_,th in c19_wing[:6]]+ \
            [(82.9,124.4,135.4,wbase(82.9),1.35),(84.401,126.6,137.4,wbase(84.401),1.18)]
# C27 R6 + A2.13: mid-wing trailing-edge nodes onto the ACAP plan (y 34.247/43/60.286).
C27_TE={34.247:107.8,43:113.2,60.286:122.4}
# C30 Part Z6 (FINAL-D): physical-size detail in the C29 frame (C30 = C29 x C30_S about the origin).
C30_Z6=os.environ.get("C30_Z6","0")=="1"
C31_K=float(os.environ.get("C31_K","1.0"))   # C31 Z1: model factor vs 1:200 (1.25 = 1:160); physical details stay absolute
C30_S=1.766575*C31_K
Z6_HW,Z6_D=.2125/C30_S,.35/C30_S           # grooves 0.425 W x 0.35 D at 1:200 (C30 G9 trial 2: D 0.325 -> 0.35, Z6 range 0.30-0.35)
Z6_OD=1.0671 if C30_Z6 else 1.0            # nacelle cowl radius factor: OD 12.613 -> 13.46 (X8e)
z6_log=dict(enabled=C30_Z6)
CARGO_R_MM=float(os.environ.get("C30_CARGO_R","0.60"))   # C30 FINAL-F FF1c: cargo door groove-centreline corner radius 0.60 mm (was 0.6 C29 = 1.06)
# C30 FINAL-G FG1: groove CAD depth by class on the outward normal (|nz| < 0.65 -> 0.42, > 0.75 -> 0.55, linear blend), residual
# >= 0.60 wins (ray-cast skin thickness on the target), round-nose swept cutter, mouth Z6_HW. Env overrides are for the controls only.
FG1=os.environ.get("C30_FG1","1")=="1"
FG1_SIDE=float(os.environ.get("C30_FG1_SIDE","0.46"))   # FINAL-G FG1 fallback 2 (run9 shipped); ruled trial 0.42
FG1_TOP=float(os.environ.get("C30_FG1_TOP","0.62"))     # FINAL-G FG1 fallback 1 (run9 shipped); ruled trial 0.55
FG1_RES=0.60
FG1_OVERCUT=float(os.environ.get("C30_FG1_OVERCUT","0.30"))   # run7 deviation #50: open-end overcut (C30 mm); 0 = run6 behaviour
FG1_SHARE=os.environ.get("C30_FG1_SHARE","1")=="1"   # deviation #47: opposed elevator hinge grooves share t - 0.60 equally
fg1_log=[]
PAD_WIDEN=float(os.environ.get("C29_PAD_WIDEN","0.00"))   # C30 FINAL-F FF2 b: 0.50 -> 0.00 (FINAL-I I3 history)
PAD_RIM=float(os.environ.get("C30_PAD_RIM","0.00"))        # C30 FINAL-F FF2 b: the +0.57 rim removed (control 0.57)
PAD_CONFORM=os.environ.get("C29_PAD_CONFORM","0")=="1"     # FINAL-I I5 (2) conformal pad top over |dy| > 1.09 (run32: whole-top min -0.030 vs -0.017 without -> off)
pad_conform_log=[]
c28_wing_data = [(y,le,C27_TE.get(y,te),z,th) for y,le,te,z,th in c26_wing_data]
# FINAL-B B7: new UPPER contour only. th at y 34.247 2.85, 43 2.35, 60.286 1.75, 82.9 1.05, tip 0.96; y <= 18.5 frozen (row 18.5
# inserted with its C28 values). The LOWER contour and the shared LE closure vertex keep the C28 thickness (WING_TH_LO); the
# upper contour is th*UPPER(f) plus 0.34*(th_lo - th) faded linearly to 0 at f 0.13 (closes on the frozen LE vertex).
B7_TH={34.247:2.85,43:2.35,60.286:1.75,82.9:1.05,84.401:.96}
def _rows_interp(rows,y):
    a,b=next((a,b) for a,b in zip(rows,rows[1:]) if a[0]<=y<=b[0])
    return tuple(a[k]+(y-a[0])/(b[0]-a[0])*(b[k]-a[k]) for k in range(5))
c28_wing_data=c28_wing_data[:3]+[_rows_interp(c28_wing_data,18.5)]+c28_wing_data[3:]
wing_data=[(y,le,te,z,B7_TH.get(y,th)) for y,le,te,z,th in c28_wing_data]
WING_LE_FADE=.13
def wing_th_lo(y):
    return _rows_interp(c28_wing_data,min(abs(y),c28_wing_data[-1][0]))[4]
def wing_up_v(th,th_lo,f):
    # Upper surface height over base (mm) at chord fraction f.
    return th*lerp(UPPER,f)+.34*(th_lo-th)*max(0.,1-f/WING_LE_FADE)


def te_at(rows,y):
    a,b=next((a,b) for a,b in zip(rows,rows[1:]) if a[0]<=y<=b[0])
    return a[2]+(y-a[0])/(b[0]-a[0])*(b[2]-a[2])


# Gate TE: outer trailing edge at y 66/70/75/80 and the tip chord.
_te=[te_at(wing_data,y)-t for y,t in ((66,125.25),(70,127.5),(75,130.45),(80,133.6))]
print("TE: dev %s mm, tip chord %.2f (control c19 y80 dev %.2f)"%(
    " ".join(f"{d:+.2f}" for d in _te),wing_data[-1][2]-wing_data[-1][1],te_at(c19_wing,80)-133.6))
assert max(map(abs,_te))<=.6 and 10.5<=wing_data[-1][2]-wing_data[-1][1]<=12.5
assert te_at(c19_wing,80)-133.6-.6>=5.0
# Gate R6-TE (C27 R6 + A2.13): mid-span TE at Y 35/45/52/60.3 (and 66-80 above), +-0.6. Control: c26 wing.
R6_TE={35:108.3,45:114.6,52:118.3,60.3:122.8,66:125.25,70:127.5,75:130.45,80:133.6}
_r6=[te_at(wing_data,y)-t for y,t in R6_TE.items()]
_r6c=[te_at(c26_wing_data,y)-t for y,t in R6_TE.items()]
print("R6-TE: model "+" ".join(f"Y{y} {te_at(wing_data,y):.2f}" for y in R6_TE)+"; max |dev| %.3f (<=0.6) "
      "(control c26 max |dev| %.3f, Y45 %+.2f)"%(max(map(abs,_r6)),max(map(abs,_r6c)),_r6c[1]))
assert max(map(abs,_r6))<=.6 and max(map(abs,_r6c))-.6>=2.0, (_r6,_r6c)
# C27 A2.10 (R5d + R7): tailplane root chord onto the ACAP plan, base and thickness under the
# dorsal crown. c26 rows kept as the control.
c26_tail_data = [(0,156,185,20.5,3.9),(5.5,166,187.7,21.1,3.2),
             (29.9,190.5,199.9,23.8,1.25),(31.3745,192.1,200,23.96,1.08)]
c28_tail_data = [(0,160.0,192.0,21.20,2.80),(5.5,169.4,193.2,21.85,2.35),(16.0,178.9,196.2,23.20,2.00),
             (25.0,187.1,198.9,24.35,1.55),(29.9,190.5,199.9,24.98,1.25),(31.3745,192.1,200.0,25.16,1.08)]
# FINAL-B B5: whole tailplane translated TAIL_DX in x (fallback -2.00 via C29_TAIL_DX); upper surface at f 0.27 (base + th) on a
# 7.0 deg line through the fixed tip (upper 26.240 at |y| 31.3745); every row re-lofted in z, thickness and chords kept.
TAIL_DX=float(os.environ.get("C29_TAIL_DX","-0.80"))   # C30 FINAL-F FF3 a: -2.30 -> -0.80 (+2.650 mm)
TAIL_DIH=7.0
TAIL_TIP_DZ=float(os.environ.get("C30_TAIL_TIP_DZ","-0.283"))   # C30 FINAL-F FF3 b: tip -0.50 mm (-0.283 C29), dihedral kept
_tip_up=c28_tail_data[-1][3]+c28_tail_data[-1][4]+TAIL_TIP_DZ
tail_data=[(y_,le+TAIL_DX,te+TAIL_DX,round(_tip_up-math.tan(math.radians(TAIL_DIH))*(c28_tail_data[-1][0]-y_)-th,4),th)
           for y_,le,te,_,th in c28_tail_data]
# Deviation (C27 A2.10 keel gate kept): the y 0 row is buried in the tail cone (half-breadth 2.6 at x185); it is held at
# keel(185) + 2.02 instead of the 7.0 deg line (which would give +0.81). Every exposed row (|y| >= 5.5) is on the ruled line.
_b0=surface_at(stations,185,2)+2.02-tail_data[0][4]*0
tail_data[0]=(tail_data[0][0],tail_data[0][1],tail_data[0][2],round(max(tail_data[0][3],_b0),4),tail_data[0][4])
print("C29 B5 tail rows (y, LE, TE, base, th): "+"; ".join(str(r) for r in tail_data))
c28_fin_rows = [(FIN_ROOT_Z,144.2,190.6,0,4.3),(24.5,148.5,189.8,0,4.1),(26.5,154.1,189.0,0,3.85),
            (32,162.0,191.2,0,3.4),
            (50.8,186.6,198,0,1.4),(54.3,190.4,199.4,0,1.12)]
# C29 B2 (X1, D09, S01 LE): tip LE/TE 188.0/200.0, z 50.8 183.8/198.8, z 32 LE 159.8, z 26.5 LE 152.2 (TE unchanged at z <= 32);
# thickness scaled with chord (current t/c kept), tip tmax 1.50 (B3). Root rows z 21.5/24.5 (lands, key) unchanged.
# z 27.72 row: the first fin-zone row (B3 section from here up), LE/TE/th interpolated on the C29 rows 26.5-32.
def _ra(rows,s_,k):
    a,b=next((a,b) for a,b in zip(rows,rows[1:]) if a[0]<=s_<=b[0])
    return a[k]+(s_-a[0])/(b[0]-a[0])*(b[k]-a[k])


_t_c=lambda z,le,te:_ra(c28_fin_rows,z,4)/(_ra(c28_fin_rows,z,2)-_ra(c28_fin_rows,z,1))*(te-le)
# FINAL-B B2 (A1): TE on the p28 ink line pinned to the tip TE 200.00: TE(z) = 189.80 + 0.4574 (z - 32) for z 26.5-54.30.
# C30 FINAL-F FF4: TE(z) = 190.70 + 0.41704 (z - 32) pinned at the tip TE 200.00 (z 54.3); LE z 26.5 152.2 -> 153.70, z 32 159.8 -> 161.00.
C30_FF4=os.environ.get("C30_FF4","1")=="1"
FIN_TE=(lambda z:190.70+.41704*(z-32)) if C30_FF4 else (lambda z:189.80+.4574*(z-32))
_fr=[(26.5,153.70 if C30_FF4 else 152.2,round(FIN_TE(26.5),4)),(32,161.00 if C30_FF4 else 159.8,round(FIN_TE(32),4)),
     (50.8,183.8,round(FIN_TE(50.8),4))]
fin_rows=[c28_fin_rows[0],c28_fin_rows[1]]+[(z,le,te,0,round(_t_c(z,le,te),4)) for z,le,te in _fr]+[(54.3,188.0,200.0,0,FIN_TIP_T)]
_z0=27.72
fin_rows.insert(3,(_z0,*(round(_ra(fin_rows,_z0,k),4) for k in (1,2)),0,round(_ra(fin_rows,_z0,4),4)))
print("C29 B2 fin rows (z, LE, TE, base, tmax): "+"; ".join(str(r) for r in fin_rows))
# HELD for FINAL-H (conductor): B2/B3 fin geometry only with C29_FIN=c29; default rebuilds the C28 fin rows and section.
C29_FIN=os.environ.get("C29_FIN","c29")
if C29_FIN!="c29":
    fin_rows_c29=fin_rows
    fin_rows=list(c28_fin_rows)
    FIN_ZONE_Z=1e9
    print("C29 FIN HELD: C28 fin rows and section (B2/B3 await FINAL-H)")
# C31 FINAL-J4 J4-1 (supersedes FINAL-J3 J3-2's 0.40): whole fin aft C31_FIN_DX (1:200 mm; 0.64 = +0.80 installed at K 1.25)
# on LE and TE of EVERY fin row (root rows 21.5 / 24.5 and the z0 row included), after the row selection and before the
# "Integral fin" union (which re-forms the root). Paired with c30kit C31_FIN_RAMP -0.80 (upper fin back to the C30 tip, the fin
# tip TE pinned to ACAP 231'10" = 441.644). build.py works in the C29 frame, so the row shift is C31_FIN_DX / 1.766575.
# c28_fin_rows is NOT moved: it is the livery source frame (_u28 / _x29), so the ring and stripes follow the fin in u, and it is
# the R5c control. Control: C31_FIN_DX=0 = the built fin (run70case). K = 1 default 0 = C30 bytes.
C31_FIN_DX=float(os.environ.get("C31_FIN_DX","0.64" if abs(_C31_KB-1.0)>1e-9 else "0"))
_FIN_DX29=C31_FIN_DX/1.766575
if _FIN_DX29:
    fin_rows=[(z_,le+_FIN_DX29,te+_FIN_DX29,b_,t_) for z_,le,te,b_,t_ in fin_rows]
print(f"C31 J3-2 fin dx {C31_FIN_DX:+.3f} (1:200) = {_FIN_DX29:+.5f} C29 = {C31_FIN_DX*_C31_KB:+.3f} installed; "
      f"fin rows: "+"; ".join(str(r) for r in fin_rows))


# FINAL-B B3 livery: C28 ring + four stripes re-defined in normalised fin coordinates u = (x - LE(z)) / chord(z) on the
# C28 rows and mapped to the C29 rows; laid out per 0.24 fin-zone layer (aircraft z grid FIN_GRID0 + 0.24 k); every colour
# segment and white separator >= 0.70 along the chord per layer (a shorter one merges into its longer neighbour, declared
# in fin_livery.json); each colour region is a through-thickness stepped panel (one per connected run of layers).
FIN_LO_Z=5.3001                                   # Fuselage keel (object z 0); asserted at export
FIN_GRID0=FIN_LO_Z+math.ceil(round((FIN_ZONE_Z-FIN_LO_Z)/.12,6))*.12
FIN_SEG_MIN=.70
FIN_STEP=.24
if C30_Z6:
    # Z6: FIN_SEG_MIN 0.70 physical; livery steps on the P2 0.28 fin layers AFTER the FD1 trim (c30kit fin_trim):
    # C30 layer boundaries z = Z0 + 0.28 j (installed), trimmed z' = zr + k (z - zr) -> C29 z = (zr + (z' - zr)/k)/S
    _g=[float(v) for v in os.environ["C30_FIN_GRID"].split(",")]     # "Z0,step,zr,k" (installed C30 mm)
    _z0,_st,_zr,_k=_g
    _c29=lambda zp:(_zr+(zp-_zr)/_k)/C30_S
    _j=math.ceil((FIN_ZONE_Z*C30_S*_k+_zr*(1-_k)-_z0)/_st-1e-9)
    FIN_GRID0=_c29(_z0+_st*_j)
    FIN_STEP=_st/(_k*C30_S)
    FIN_SEG_MIN=.70/C30_S
    z6_log.update(fin_grid0=FIN_GRID0,fin_step=FIN_STEP,fin_seg_min=FIN_SEG_MIN,fin_grid_env=_g)


def _u28(x,z):
    z=min(max(z,c28_fin_rows[0][0]),c28_fin_rows[-1][0])
    le,te=rows_at(c28_fin_rows,z,1),rows_at(c28_fin_rows,z,2)
    return (x-le)/(te-le)


def _x29(u,z):
    z=min(max(z,fin_rows[0][0]),fin_rows[-1][0])
    le,te=rows_at(fin_rows,z,1),rows_at(fin_rows,z,2)
    return le+u*(te-le)


def fin_livery_plan():
    arc=[]
    for r,rng in ((4.9,range(0,25)),(4.2,range(24,-1,-1))):
        for k in rng:
            a=math.radians(195+150*k/24)
            arc.append((175.45+r*math.cos(a),32.9+r*math.sin(a)))
    d=Vector((28.4,22.3)).normalized(); n=Vector((d.y,-d.x))
    def edge28(o,z):
        p=Vector((162,32))+n*o
        return p.x+d.x*(z-p.y)/d.y
    stripes=[(6.0,7.1,4),(7.6,8.5,2),(9.0,10.1,4),(10.6,11.5,2)]
    layers=[]; zb=FIN_GRID0
    while zb<fin_rows[-1][0]-1e-6:
        zt=min(zb+FIN_STEP,fin_rows[-1][0]); zm=(zb+zt)/2
        le,te=_x29(0,zm),_x29(1,zm)
        raw=[]
        # ring: mapped polygon crossed by z = zm (even-odd), z >= 27.5 (C28 clip)
        pts=[(_x29(_u28(x,z),z),z) for x,z in arc]
        xs=sorted(p[0]+(zm-p[1])*(q[0]-p[0])/(q[1]-p[1]) for p,q in zip(pts,pts[1:]+pts[:1]) if (p[1]-zm)*(q[1]-zm)<0)
        raw+=[(xs[i],xs[i+1],4,"ring") for i in range(0,len(xs)-1,2)]
        for i,(o0,o1,slot) in enumerate(stripes):
            raw.append((_x29(_u28(edge28(o0,zm),zm),zm),_x29(_u28(edge28(o1,zm),zm),zm),slot,f"stripe{i+1}"))
        segs=[[le,te,1,"white"]]
        for x0,x1,slot,nm in raw:          # first painted wins (C28 partition order: ring, stripes)
            x0,x1=max(x0,le),min(x1,te)
            if x1-x0<=1e-6: continue
            out=[]
            for a0,a1,c,m in segs:
                if c!=1 or a1<=x0 or a0>=x1: out.append([a0,a1,c,m]); continue
                if a0<x0: out.append([a0,x0,1,"white"])
                out.append([max(a0,x0),min(a1,x1),slot,nm])
                if a1>x1: out.append([x1,a1,1,"white"])
            segs=out
        merged=[]
        while True:
            # coalesce equal colours
            co=[]
            for g in segs:
                if co and co[-1][2]==g[2]: co[-1][1]=g[1]; co[-1][3]=co[-1][3] if co[-1][3]==g[3] else co[-1][3]+"+"+g[3]
                else: co.append(list(g))
            segs=co
            # FINAL-H H3: every segment incl. the white LE/TE ends ("a shorter end is layer-snapped"): a TE white strip
            # < 0.70 merges into its only neighbour, so the stripe runs out through the TE in that layer.
            cand=[(g[1]-g[0],i) for i,g in enumerate(segs) if g[1]-g[0]<FIN_SEG_MIN-1e-9 and len(segs)>1]
            if not cand: break
            L,i=min(cand)
            nb=[j for j in (i-1,i+1) if 0<=j<len(segs)]
            j=max(nb,key=lambda j:segs[j][1]-segs[j][0])
            merged.append(dict(name=segs[i][3],slot=segs[i][2],x=[round(segs[i][0],4),round(segs[i][1],4)],len=round(L,4),
                               into=segs[j][3],into_slot=segs[j][2],area_mm2=round(L*(zt-zb),4)))
            segs[i][2],segs[i][3]=segs[j][2],segs[j][3]
        layers.append(dict(zb=round(zb,4),zt=round(zt,4),le=round(le,4),te=round(te,4),
                           segs=[[round(a,4),round(b,4),c,m] for a,b,c,m in segs],merged=merged))
        zb+=FIN_STEP
    # FINAL-H H1 (G-FIN-TILE): the colour volumes are a PARTITION of the one fin solid. Per colour, the layer intervals
    # (rectangles [a,b] x [zb,zt]; neighbours share the exact same x and z values) are unioned into rectilinear regions;
    # each connected region's boundary loop becomes one through-thickness prism, and all prisms of one colour form ONE
    # cutter (one volume per colour). White is the remainder of the fin solid, so the colours tile it by construction.
    polys=[]
    zlo=lambda k:27.5 if k==0 else layers[k]["zb"]
    for slot in sorted({g[2] for Ly in layers for g in Ly["segs"]}-{1}):
        rows=[[(g[0],g[1]) for g in Ly["segs"] if g[2]==slot] for Ly in layers]
        # connected components (x overlap > 1e-6 between consecutive rows); edge/point contact is not allowed
        comp={}; cid=0
        for k,R in enumerate(rows):
            for i,(a_,b_) in enumerate(R):
                if (k,i) in comp: continue
                st=[(k,i)]; comp[(k,i)]=cid
                while st:
                    kk,ii=st.pop(); A0,A1=rows[kk][ii]
                    for k2 in (kk-1,kk+1):
                        if not 0<=k2<len(rows): continue
                        for j,(c0,c1) in enumerate(rows[k2]):
                            ov=min(A1,c1)-max(A0,c0)
                            if abs(ov)<=1e-6:
                                raise ValueError(f"fin livery slot {slot}: corner contact at z {layers[max(kk,k2)]['zb']} x {c0}/{c1}")
                            if ov>0 and (k2,j) not in comp:
                                comp[(k2,j)]=cid; st.append((k2,j))
                cid+=1
        for c in range(cid):
            E={}
            def edge(p,q):
                if p in E: raise ValueError(f"fin livery slot {slot}: non-manifold boundary vertex {p}")
                E[p]=q
            cells={(k,i) for (k,i),v in comp.items() if v==c}
            ks=sorted({k for k,_ in cells})
            for k in ks:
                for i in sorted(i for kk,i in cells if kk==k):
                    a_,b_=rows[k][i]; z0,z1=zlo(k),layers[k]["zt"]
                    edge((b_,z0),(b_,z1)); edge((a_,z1),(a_,z0))
            # horizontal edges at every row boundary (and the bottom/top of the component)
            for k in range(ks[0]-1,ks[-1]+1):
                below=sorted(rows[k][i] for kk,i in cells if kk==k) if k>=0 else []
                above=sorted(rows[k+1][i] for kk,i in cells if kk==k+1) if k+1<len(rows) else []
                z=layers[k]["zt"] if k>=0 else zlo(0)
                if k+1<len(rows) and k>=0: assert abs(z-zlo(k+1))<1e-9 or k+1==0
                xs_=sorted({v for iv in below+above for v in iv})
                for x0_,x1_ in zip(xs_,xs_[1:]):
                    m=(x0_+x1_)/2
                    inb=any(p<m<q for p,q in below); ina=any(p<m<q for p,q in above)
                    if ina and not inb: edge((x0_,z),(x1_,z))      # bottom of the region above: left -> right
                    if inb and not ina: edge((x1_,z),(x0_,z))      # top of the region below: right -> left
            # split horizontal edges at the vertical-edge vertices so every vertex has one in / one out edge
            loops=[]
            while E:
                p0=next(iter(E)); loop=[p0]; p=E.pop(p0)
                while p!=p0:
                    loop.append(p)
                    if p not in E:
                        # p lies inside a horizontal edge chain: find the horizontal edge starting at p
                        raise ValueError(f"fin livery slot {slot}: open boundary at {p}")
                    p=E.pop(p)
                loops.append(loop)
            area=lambda L:sum(L[i][0]*L[(i+1)%len(L)][1]-L[(i+1)%len(L)][0]*L[i][1] for i in range(len(L)))/2
            outer_=[L for L in loops if area(L)>0]; holes_=[L for L in loops if area(L)<=0]
            if len(outer_)!=1 or holes_:
                raise ValueError(f"fin livery slot {slot} region {c}: {len(outer_)} outer loops, {len(holes_)} holes")
            L=outer_[0]
            # drop collinear vertices
            P_=[L[i] for i in range(len(L)) if not (abs(L[i-1][0]-L[i][0])<1e-12 and abs(L[i][0]-L[(i+1)%len(L)][0])<1e-12
                                                    or abs(L[i-1][1]-L[i][1])<1e-12 and abs(L[i][1]-L[(i+1)%len(L)][1])<1e-12)]
            names=sorted({layers[k]["segs"][[j for j,g in enumerate(layers[k]["segs"]) if g[2]==slot][i]][3] for k,i in cells})
            polys.append((slot,P_,["+".join(names)[:60],len(cells)]))
    return layers,polys



# Gate R5c: fin root >= keel + 1.0 over its chord. Control: the c26 root z 20.0.
_fin=lambda zr:min(zr-surface_at(stations,fin_rows[0][1]+(fin_rows[0][2]-fin_rows[0][1])*i/100,2) for i in range(101))
print(f"R5c fin root: margin over keel {_fin(FIN_ROOT_Z):+.3f} (>=1.0; control c26 root 20.0 {_fin(20.0):+.3f})")
assert _fin(FIN_ROOT_Z)>=1.0 and _fin(20.0)<1.0, (_fin(FIN_ROOT_Z),_fin(20.0))

union(body,foil("Integral fin",fin_rows,True))
_slab_rows=lambda nodes:[(-2,1.0)]+[(s[0],max(s[1]+.32,2.35 if s[0]>160 else 0)) for s in nodes]+[(202,2.35)]
_slab=lambda name,rows:loft(name,[[(x,-w,-10),(x,w,-10),(x,w,70),(x,-w,70)] for x,w in rows])
# C27 D-4.1 (V01): aft of x 155 the constant 2.35 slab enclosed the raised bands (R5e) and the longer stabiliser root (R7),
# painting livery onto the alloy stabiliser roots and two white tabs beside the APU. Aft of 155 the envelope now follows the
# fuselage section + 0.04 (horizontal) for z <= 24.3 (same rings as the shell), and steps out to |y| 2.05 only above z 24.3 (integral
# fin; the fin box starts at z 24.24, clear of ring vertices, to keep the boolean manifold). Forward of 155 unchanged. Gate G-L1 (g_l1.py, on the livery STLs; control: the run21 constant-slab build).
PAINT_X0,PAINT_ZF,PAINT_YF,PAINT_OFF,PAINT_ZB=155.0,24.3,2.10,.04,24.24
def _paint_ring(x):
    xp=min(x,stations[-1][0])
    w,bottom,crown,_=profile(xp)
    zc=(bottom+crown)/2
    # Horizontal offset only (|y| + 0.04 at the same z), so the envelope never overhangs the stabiliser roots or the fin
    # root above the crown; the crown/keel vertices (y 0) are lifted/lowered 0.002 to keep the skin strictly inside.
    return [(x,y+math.copysign(PAINT_OFF,y) if abs(y)>1e-9 else 0.,
             min(PAINT_ZF,z+(.002 if z>zc else -PAINT_OFF) if abs(y)<=1e-9 else z)) for _,y,z in section(xp)]
paint_form=_slab("Fuselage paint envelope",
                 [r for r in _slab_rows(stations) if r[0]<PAINT_X0]+[(PAINT_X0+.5,surface_at(stations,PAINT_X0,1)+.32)])
union(paint_form,loft("Paint aft skin",[_paint_ring(x) for x in [PAINT_X0]+[x for x in xs if x>PAINT_X0]+[stations[-1][0]+.5,202]]))
union(paint_form,box("Paint fin",PAINT_X0,202,-PAINT_YF,PAINT_YF,PAINT_ZB,70))
# G-L1 reference: the shell rings aft of 150 (the shell is linear between rings), for w_fuse(x, z) in g_l1.py.
(out/"paint_rings.json").write_text(json.dumps([[round(c,5) for p in section(x) for c in p] for x in xs if x>=150]))
fairing_stations=[(52,.4,10.6),(59,5.8,8.4),(70,10.15,5.9),(82,11.1,5.3),
                  (98,11.35,5.4),(108,10.55,5.8),(119,8.2,7.1),(131,3.6,9.3),(138,.4,10.6)]
# C31 Z2 / FINAL F5: wing-body fairing zlo -1.15 physical (C31_FAIR; default -1.15 at C31_K != 1, 0 = C30 bytes). The ruling
# cites "the rounded_section() call l.1421"; at 1adec4f that call is the outboard pylon mounting pad, not the belly fairing.
# The ruled number (fairing bottom 14.18 - 1.15 - 1.00 = 12.03) is this loft's bottom (run9 11.343 x 1.25 = 14.18 at x200 150),
# so the zlo moves here (deviation logged). The fairing top (FAIR_TOP) and half breadths are unchanged; pylons/seats untouched.
C31_FAIR=float(os.environ.get("C31_FAIR","-1.15" if abs(C31_K-1.0)>1e-9 else "0"))
fairing_stations=[(x,w,b+C31_FAIR/C30_S) for x,w,b in fairing_stations]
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
        q=(zf-(fb+fc)/2)/((fc-fb)/2+(belly_d(x) if zf<(fb+fc)/2 else 0.))   # C31 Z2 lower lobe
        if y<=fw*math.sqrt(max(0,1-q*q)):
            continue
        a,b=next(((a,b) for a,b in zip(root,root[1:]) if a[0]<=y<=b[0]),(None,None))
        if a is None:
            continue
        t=(y-a[0])/(b[0]-a[0])
        le,te,base,th=[a[i]+t*(b[i]-a[i]) for i in (1,2,3,4)]
        f=(x-le)/(te-le)
        if 0<=f<=1:
            upper=root_skin.root_skin(x,y,f) if C33 and root is root_data else base+lerp(UPPER,f)*th
            best=max(best,zf-upper)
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
if not C33:
    union(body,loft("Wing body fairing",rings))
def wing_at(y,k):
    y=abs(y)
    if C33 and "root_skin" in globals() and y<=R33.SEAM:
        return root_skin.row(y)[k]
    a,b=next((a,b) for a,b in zip(wing_data,wing_data[1:]) if a[0]<=y<=b[0])
    return a[k]+(y-a[0])/(b[0]-a[0])*(b[k]-a[k])


def wing_top(y,f,sign):
    le,te,base,th=[wing_at(y,k) for k in (1,2,3,4)]
    h=wing_up_v(th,wing_th_lo(y),f)
    x=le+(te-le)*f
    z=root_skin.root_skin(x,y,f) if C33 and y<=R33.SEAM else base+h
    return Vector((x,sign*y,z)),min(.3,.45*h,h-.4)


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
if C33:
    assert C30_Z6 and C30_S==R33.S and FAIR_TOP==12.3
    source_root=root_data
    source_panel=[(*r,wing_th_lo(r[0])) for r in wing_data]
    root_skin=R33.Skin(source_root,source_panel,UPPER,LOWER,wing_up_v,lerp,C33)
    root_data=root_skin.rows
    # AM4: the original 73 rings meet the F1d wing without a clamp.
    (out/"fairing.json").write_text(json.dumps(rings))
    union(body,loft("Wing body fairing",rings))
    (out/"skin.json").write_text(json.dumps(dict(variant=C33,root=source_root,wing=source_panel,
                                                upper=UPPER,lower=LOWER,ends=root_skin.ends,rows=root_data)))
    for sign,side in ((-1,"L"),(1,"R")):
        loft33=foil("Root and inner wing",[(sign*y,*r) for y,*r in root_data],dz=root_skin.loft_dz)
        tree33=BVHTree.FromPolygons([v.co for v in loft33.data.vertices],[tuple(p.vertices) for p in loft33.data.polygons])
        def cast33(x,y,face):
            d=1 if face=="lower" else -1
            hit=tree33.ray_cast(Vector((x,y,-10 if d>0 else 50)),Vector((0,0,d)))[0]
            assert hit is not None,(x,y,face)
            return hit.z
        actual,ctl=root_skin.audit(cast33,sign)
        checked33("G-AN "+side,actual[0]<=.02,ctl[0]<=.02,f"2000 XY both skins worst {actual}, old {ctl}")
        union(body,loft33)
    def fb1_box(name,bounds,s):
        x0,x1,y0,y1,z0,z1=bounds
        return loft(name,[[R33.point(x,y,z,s) for x,z in ((x0,z0),(x1,z0),(x1,z1),(x0,z1))]
                          for y in (y0,y1)])
_r19=root_rows(c19_wing,(0,44.5,110,10.7,4.3),(9,58,103,11.1,3.9))
_wfroot=source_root if C33 else root_data
_wf=[(x,fair_protrusion(_wfroot,FAIR_TOP,x)-fair_protrusion(_r19,15.0,x),
      fair_protrusion(_wfroot,15.0,x)-fair_protrusion(_r19,15.0,x)) for x in range(88,104)]
if C33:
    wf33=[(x,(fair_protrusion(root_data,FAIR_TOP,x)-fair_protrusion(source_root,FAIR_TOP,x))*C30_S)
          for x in range(88,104)]
    checked33("WF",max(v for x,v in wf33)<=.05,max(v+3.24 for x,v in wf33)<=.05,wf33)
print("WF: fairing-over-root change vs c19 x88-103 max |d| %.3f (control top 15.0 max %.2f at x96 %.2f)"%(
    max(abs(d) for _,d,_ in _wf),max(c for _,_,c in _wf),dict((x,c) for x,_,c in _wf)[96]))
assert max(abs(d) for _,d,_ in _wf)<=.15 and dict((x,c) for x,_,c in _wf)[96]-.15>=1.5, _wf
members = {}
engine_axes,canoe_tabs,fan_ribs,pylon_keys={},{},[],{}
KEY_TOP,MORT_TOP,ENG_WEB_AHEAD=.65,.85,.50
c26_canoe_x={19.3:(92.54,98.64),27:(95.03,100.63),43:(103.60,107.70),54.5:(112.32,115.42)}
# C27 R6: canoe reliefs re-anchored to the new TE at the same offsets from it.
canoe_x={y:tuple(round(v+te_at(wing_data,y)-te_at(c26_wing_data,y),3) for v in ab) for y,ab in c26_canoe_x.items()}
print("R6 canoe reliefs re-anchored to te_at: "+", ".join(f"y{y} {a:.2f}-{b:.2f}" for y,(a,b) in canoe_x.items()))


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
# FINAL-B B8: stroke plan written BEFORE construction (wing_detail.json). a) existing strokes (C28 registration), 0.48 W, depth
# min(0.30, stock - 0.60 - lower relief) and >= 0.20 everywhere, else omitted WHOLE; b) fixed-LE upper line f 0.15, y 19-82,
# 0.48 W x min(0.36, stock - 0.60) >= 0.30, gapped only over a pylon-mortise footprint with stock < 0.96; c) Krueger omitted (A9);
# d) canoe tabs: tip 0.60 thick x 0.80 wide, plan R 0.40; U-reliefs 0.50 W x 0.30 D where residual >= 0.60.
import hashlib as _hl
CANOE_TIP_H=float(os.environ.get("C29_CANOE_H",".60"))
RELIEF_D=.30
B8_KEYS=[(85.20,34.247),(109.00,60.286)]
def wing_stock(x,y,live=False):
    le,te,base,th=[wing_at(y,k) for k in (1,2,3,4)]
    f=(x-le)/(te-le)
    if not 0<=f<=1: return 0.
    if C33 and live and y<=R33.SEAM:
        return root_skin.root_skin(x,y,f)-root_skin.root_skin(x,y,f,"lower")
    return wing_up_v(th,wing_th_lo(y),f)-lerp(LOWER,f)*wing_th_lo(y)
def _under_stroke(x,y):
    for (y0,f0),(y1,f1) in wing_breaks:
        for i in range(21):
            yy,ff=y0+(y1-y0)*i/20,f0+(f1-f0)*i/20
            if abs(yy-y)<=.24+.25+.3 and abs(wing_at(yy,1)+(wing_at(yy,2)-wing_at(yy,1))*ff-x)<=.24+.25+.3:
                return True
    return False
def relief_plan():
    # U-relief kept iff stock - 0.30 - (0.20 where a planned upper stroke may cross) >= 0.60 over its whole path (+-0.25).
    keep={}
    for yc,L,W,D in canoe_specs:
        xa,xb=canoe_x[yc]
        res=min(wing_stock(x+mx*d,yc+v+mv*d)-RELIEF_D-(.20 if _under_stroke(x+mx*d,yc+v+mv*d) else 0)
                for x,v,(mx,mv) in relief_path(xa,xb) for d in (-.25,0,.25))
        keep[yc]=(res>=.60,round(res,4))
    return keep
RELIEF_KEEP=relief_plan()
print("C29 B8d canoe U-reliefs (residual incl. a 0.20 upper stroke where crossed; kept iff >= 0.60): "+
      ", ".join(f"y{yc} {'kept' if k else 'OMITTED'} {r:.3f}" for yc,(k,r) in RELIEF_KEEP.items()))
def relief_under(x,y):
    for yc,L,W,D in canoe_specs:
        if not RELIEF_KEEP[yc][0]: continue
        xa,xb=canoe_x[yc]
        if abs(y-yc)<=.5+.25+.24 and xa-.25-.24<=x<=xb+.25+.24:
            return RELIEF_D
    return 0.
def mortise_roof_stock(x,y):
    for kx,ky in B8_KEYS:
        if abs(x-kx)<=2.02+.24 and abs(y-ky)<=1.09+.24:
            le,te,base,th=[wing_at(y,k) for k in (1,2,3,4)]
            f=(x-le)/(te-le)
            return base+wing_up_v(th,wing_th_lo(y),f)-(wbase(y)+MORT_TOP)
    return None
LE_DEPTH,LE_Y_END,LE_END_D=.48,82.0,.42   # FINAL-K K3/K3b (run33 0.36, y 82; end where depth < 0.42)
def stroke_plan():
    strokes=[]
    for (y0,f0),(y1,f1) in wing_breaks:
        n=max(2,math.ceil(max(abs(y1-y0),abs(f1-f0)*25)/.5))
        pts=[]
        for i in range(n+1):
            y,f=y0+(y1-y0)*i/n,f0+(f1-f0)*i/n
            le,te=wing_at(y,1),wing_at(y,2); x=le+(te-le)*f
            st=min(wing_stock(x+dx,y+dy) for dx,dy in ((0,0),(.24,0),(-.24,0),(0,.24),(0,-.24)))
            lo=max(relief_under(x+dx,y+dy) for dx,dy in ((0,0),(.24,0),(-.24,0),(0,.24),(0,-.24)))
            pts.append(dict(y=round(y,4),f=round(f,4),stock=round(st,4),relief=lo,depth=round(min(.30,st-.60-lo),4)))
        dmin=min(q["depth"] for q in pts)
        strokes.append(dict(name=f"break y{y0}-{y1} f{f0}-{f1}",cls="a",ends=[[y0,f0],[y1,f1]],min_stock=min(q["stock"] for q in pts),
                            min_depth=dmin,keep=dmin>=.20,reason=None if dmin>=.20 else f"recess {dmin:.3f} < 0.20 (stock {min(q['stock'] for q in pts):.3f})",
                            pts=pts))
    # b) fixed-LE line
    pts=[]; segs=[]; cur=[]
    for i in range(int((LE_Y_END-19.0)/.25)+1):
        y=19.0+.25*i; le,te=wing_at(y,1),wing_at(y,2); x=le+.15*(te-le)
        st=min(wing_stock(x+dx,y+dy) for dx,dy in ((0,0),(.24,0),(-.24,0),(0,.24),(0,-.24)))
        ms=[mortise_roof_stock(x+dx,y+dy) for dx,dy in ((0,0),(.24,0),(-.24,0),(0,.24),(0,-.24))]
        ms=[m for m in ms if m is not None]
        gap=bool(ms) and min(ms)<.96
        st_eff=min([st]+ms)
        q=dict(y=round(y,4),f=.15,stock=round(st,4),mortise_stock=round(min(ms),4) if ms else None,gap=gap,
               depth=round(min(LE_DEPTH,st_eff-.60),4))
        pts.append(q)
        if gap:
            if cur: segs.append(cur); cur=[]
        else: cur.append(q)
    if cur: segs.append(cur)
    # FINAL-K K3b: the outboard stroke ends where min(0.48, stock - 0.60) < 0.42 (no fixed y end)
    while segs and segs[-1] and segs[-1][-1]["depth"]<LE_END_D: segs[-1].pop()
    k_=next((i for i,q in enumerate(segs[-1]) if q["depth"]<LE_END_D),None) if segs else None
    if k_ is not None: segs[-1]=segs[-1][:k_]
    segs=[sg for sg in segs if len(sg)>1]
    gaps=[]
    for a,b in zip(segs,segs[1:]): gaps.append([a[-1]["y"],b[0]["y"],round(b[0]["y"]-a[-1]["y"],3)])
    dmin=min(q["depth"] for sg in segs for q in sg)
    strokes.append(dict(name="fixed-LE line f0.15 y19-82",cls="b",min_depth=dmin,keep=dmin>=.30 and all(g[2]<=4.5 for g in gaps),
                        gaps=gaps,n_segments=len(segs),reason=None if dmin>=.30 else f"depth {dmin:.3f} < 0.30",pts=pts,
                        segments=[[sg[0]["y"],sg[-1]["y"]] for sg in segs]))
    return strokes
WING_STROKES=stroke_plan()
if C33:
    # The original design table records the minimum stock used for
    # choosing strokes. Requalify unchanged depths on the live section.
    residuals=[]
    for st in WING_STROKES:
        if not st["keep"]: continue
        for q in st["pts"]:
            y,f=q["y"],q["f"]
            if y>R33.SEAM: continue
            x=wing_at(y,1)+(wing_at(y,2)-wing_at(y,1))*f
            q["z"]=root_skin.root_skin(x,y,f)
            residuals.extend(wing_stock(x+dx,y+dy,True)-q["depth"]-relief_under(x+dx,y+dy)
                             for dx,dy in ((0,0),(.24,0),(-.24,0),(0,.24),(0,-.24)))
    # Fault: deepen the same cutters by one base mm, not a synthetic
    # zero substituted for the measured wall.
    bad_stock=min(r-1. for r in residuals)
    checked33("B8 stroke stock",min(residuals)>=.60,bad_stock>=.60,
              f"min {min(residuals):.6f}; +1 depth {bad_stock:.6f}")
_kept=[dict(name=s_["name"],cls=s_["cls"],min_depth=s_["min_depth"]) for s_ in WING_STROKES if s_["keep"]]
WING_STROKE_HASH=_hl.sha256(json.dumps(_kept,sort_keys=True).encode()).hexdigest()
json.dump(dict(rule="FINAL-B B8 a/b/c/d",hash=WING_STROKE_HASH,kept=_kept,
               omitted=[dict(name=s_["name"],min_stock=s_.get("min_stock"),min_depth=s_["min_depth"],reason=s_["reason"]) for s_ in WING_STROKES if not s_["keep"]],
               krueger="omitted (A9)",reliefs={str(k):v for k,v in RELIEF_KEEP.items()},canoe=dict(tip_h=CANOE_TIP_H,tip_w=.80,plan_R=.40,relief=[.50,RELIEF_D]),strokes=WING_STROKES),
          open(out/"wing_detail.json","w"),indent=1)
print(f"C29 B8 wing_detail.json (written before construction): kept {len(_kept)}: "+"; ".join(f"{k['name']} d{k['min_depth']:.3f}" for k in _kept)+
      " | omitted: "+"; ".join(f"{s_['name']} ({s_['reason']})" for s_ in WING_STROKES if not s_["keep"])+f" | hash {WING_STROKE_HASH[:16]}")
for sign, side in ((-1,"L"),(1,"R")):
    data = [(y*sign,x,e,z,t,wing_th_lo(y)) for y,x,e,z,t in wing_data]
    if C33:
        # Donor for the tongue only. The installer trims the already
        # detailed 5a2a2c6 wing, preserving all its grooves and diagonals.
        assert data[2:]==[(sign*y,*r) for y,*r in source_panel[2:]]
        wing=foil("Wing",data[2:])
        y66=66.0/R33.S
        boolean(wing,box("Pinned y66 row",0,200,*sorted((sign*y66,sign*100)),0,60),'INTERSECT')
        seam33=[v.co[:] for v in wing.data.vertices if abs(abs(v.co.y)-y66)<1e-5]
        assert len(seam33)>=15 and min(abs(v.co.y) for v in wing.data.vertices)>=y66-1e-5
        print("C33 exact seam",side,y66,y66*C30_S,len(seam33),flush=True)
    else:
        union(body,foil("Root fairing",[(y*sign,x,e,z,t) for y,x,e,z,t in root_data]))
        wing = foil("Wing",data[2:])
    if not draft:
        for st_ in WING_STROKES:
            if not st_["keep"]:
                continue
            runs=[st_["pts"]] if st_["cls"]=="a" else [[q for q in st_["pts"] if seg[0]<=q["y"]<=seg[1]] for seg in st_["segments"]]
            for run in runs:
                pts=[wing_top(q["y"],q["f"],sign)[0] for q in run]
                ds=[q["depth"] for q in run]
                nm="Control surface break" if st_["cls"]=="a" else "Fixed LE line"
                hosts=[wing]
                if C33 and min(abs(p.y) for p in pts)<R33.SEAM:
                    hosts=[body]
                # Keep crossing paths intact, but cut only the inboard side.
                cutter=shells(nm,[(groove_rings(pts,[Vector((0,0,1))]*len(pts),ds,log=(nm,"Wing_"+side),target=hosts[0]),False)])
                for hst in hosts:
                    boolean(hst,cutter,'DIFFERENCE',keep=hst is not hosts[-1])
                if st_["cls"]=="b":
                    # FINAL-K K3: round R0.24 stroke-end caps (not flat end walls)
                    for p_,d_ in ((pts[0],ds[0]),(pts[-1],ds[-1])):
                        if C33 and body in hosts and abs(p_.y)>=R33.SEAM: continue
                        hst=body if C33 and abs(p_.y)<R33.SEAM else wing
                        boolean(hst,cylinder("Fixed LE cap",(p_.x,p_.y,p_.z-(min(Z6_D,d_+.06) if C30_Z6 else d_)),(p_.x,p_.y,p_.z+.6),Z6_HW if C30_Z6 else .24,32),'DIFFERENCE')
    # Flap-track canoe tabs: flat on the lower land (the bed), 3 mm aft of the TE.
    dihedral=math.atan(K_DH)
    e_span=Vector((0,sign*math.cos(dihedral),math.sin(dihedral)))
    e_n=Vector((0,-sign*math.sin(dihedral),math.cos(dihedral)))
    for yc,L,W,D in canoe_specs:
        origin=Vector((0,sign*yc,wing_at(yc,3)))
        te=wing_at(yc,2)
        hst=wing
        if C33:
            inner=yc<R33.SEAM
            if inner:
                hst=body
                origin.z=root_skin.root_skin(te,yc,1.,"lower")
            dihedral=math.atan(K_DH)
            e_span=Vector((0,sign*math.cos(dihedral),math.sin(dihedral)))
            e_n=Vector((0,-sign*math.sin(dihedral),math.cos(dihedral)))
            if inner:
                skirt={19.3:.33,27.:.14}[yc]
                g,p=R33.tab_contact(root_skin,te,yc,W,origin.z,dihedral,skirt)
                g0,_=R33.tab_contact(root_skin,te,yc,W,origin.z,dihedral)
                checked33(f"Tab {side} {yc}",g<=.02,g0<=.02,
                          f"max gap {g:.6f}, embed {p:.6f}, 7° no-skirt gap {g0:.6f}")
        P=lambda x,s,n,o=origin:tuple(Vector((x,0,0))+o+e_span*s+e_n*n)
        canoe_tabs.setdefault("Wing_"+side,[]).append(dict(yc=yc,W=W,te=te,origin=list(origin),
                                                           e_span=list(e_span),e_n=list(e_n)))
        # B8d: constant 0.60 (CANOE_TIP_H) thick, tapering to 0.80 wide at TE+2.6, plan-rounded R 0.40 to TE+3.0.
        prof=[(te-1,.45*W,.6),(te,.45*W,.6),(te+2.6,.40,CANOE_TIP_H)]+ \
             [(te+2.6+.4*math.sin(math.radians(a)),max(.03,.4*math.cos(math.radians(a))),CANOE_TIP_H) for a in (15,30,45,60,75,88)]
        if C33 and inner:
            # Continue only the buried heel into the wing. Stop short of
            # the swept aft boundary at both ends of the spanwise section.
            def heel(v):
                x1=min(te,root_skin.row(abs(P(0,v,.6)[1]))[2])-.01
                return [tuple(Vector(P(x,v,.6))+Vector((0,0,d/C30_S)))
                        for x,d in ((te-.99,-.02),(x1,-.02),(x1,skirt),(te-.99,skirt))]
            foot=loft("Buried canoe skirt",[heel(v) for v in (-.45*W+.002,0.,.45*W-.002)])
            outside=boolean(clone(foot),hst,'DIFFERENCE',keep=True)
            exposed=sum(p.area for p in outside.data.polygons)*C30_S**2
            remove(outside)
            outside=clone(foot)
            for v in outside.data.vertices: v.co.z+=2./C30_S
            boolean(outside,hst,'DIFFERENCE',keep=True)
            neg=sum(p.area for p in outside.data.polygons)*C30_S**2
            remove(outside)
            checked33(f"Skirt {side} {yc}",exposed==0.,neg==0.,
                      f"extension {skirt} mm, exterior {exposed:.8f} mm², +2 {neg:.6f}")
            canoe_tabs["Wing_"+side][-1].update(skirt_mm=skirt,exterior_mm2=exposed)
            union(hst,foot)
        union(hst,loft("Canoe tab",[[P(x,-hw,0),P(x,hw,0),P(x,hw,h),P(x,-hw,h)] for x,hw,h in prof]))
        if C33 and inner:
            half=.45*W*math.cos(dihedral)+.6*math.sin(dihedral)+.5/C30_S
            def trim_row(u):
                y=u/C30_S
                end=root_skin.row(y)[2]
                z=root_skin.root_skin(end,y,1.,"lower")+root_skin.phi(sign*y,1.,"lower")
                x0=te-1.  # actual heel start, in generator units (not swept TE minus 1 mm)
                x1=te+3.+.5/C30_S
                return [(x,sign*y,h) for x,h in ((x0,z-2),(x1,z-2),(x1,z),(x0,z))]
            lo33,hi33=(yc-half)*C30_S,(yc+half)*C30_S
            stations33=[lo33+.25*j for j in range(math.ceil((hi33-lo33)/.25))]+[hi33]
            boolean(hst,loft("C33 flush heel",[trim_row(u) for u in stations33]),'DIFFERENCE')
            canoe_tabs["Wing_"+side][-1]["trim_y_mm"]=stations33
        # Canoe body relief: a U groove in the lower land around each tab.
        xa,xb=canoe_x[yc]
        canoe_tabs["Wing_"+side][-1].update(xa=xa,xb=xb,relief=RELIEF_KEEP[yc][0])
        if RELIEF_KEEP[yc][0]: boolean(hst,loft("Canoe relief",[[P(x+mx*d,v+mv*d,n) for d,n in ((-.25,-.3),(.25,-.3),(.25,RELIEF_D),(-.25,RELIEF_D))]
                                          for x,v,(mx,mv) in relief_path(xa,xb)]),'DIFFERENCE')
    # Gate CR-mesh: wing left over each groove (to the upper skin and its grooves) >= 0.60.
    wt_=BVHTree.FromPolygons([v.co.copy() for v in wing.data.vertices],[tuple(q.vertices) for q in wing.data.polygons])
    res=[]
    for tab in canoe_tabs["Wing_"+side]:
        if not tab["relief"]: continue
        o=Vector(tab["origin"])
        if C33:
            e_n,e_span=Vector(tab["e_n"]),Vector(tab["e_span"])
            hst=body if tab["yc"]<R33.SEAM else wing
            wt_=BVHTree.FromPolygons([v.co.copy() for v in hst.data.vertices],[tuple(q.vertices) for q in hst.data.polygons])
        for x,v,_ in relief_path(tab["xa"],tab["xb"]):
            hit=wt_.ray_cast(Vector((x,0,0))+o+e_span*v+e_n*(RELIEF_D+.01),e_n)
            res.append(hit[3]+.01 if hit[0] else 0)
    print(f"CR-mesh Wing_{side}: residual over the canoe grooves {min(res):.3f} (>=0.60), {len(res)} samples")
    if C33:
        checked33("CR-mesh "+side,min(res)>=.60,min(res)-1.>=.60,
                  f"{len(res)} rays min {min(res):.6f}, +1 base depth {min(res)-1.:.6f}")
    assert min(res)>=.6, min(res)
    wing_group = "Wing_"+side
    # A straight shoulder fits on the planar break in the inner wing.
    if C33:
        union(wing,fb1_box("FB1 tongue",R33.KEY,sign))
        for cut33 in (R33.SLOT,R33.MOUTH):
            boolean(body,fb1_box("FB1 mortise",cut33,sign),'DIFFERENCE')
        joints.append(dict(part=wing_group,host="Fuselage",**R33.joint(sign)))
    else:
        yl,yh=sorted((sign*13.8,sign*18.15))
        union(wing,box("wing tongue",73.6,82.1,yl,yh,11.20,13.00))
        yl,yh=sorted((sign*13.45,sign*18.5))
        boolean(body,box("wing mortise",73.38,82.32,yl,yh,10.98,MORT_CAP),'DIFFERENCE')
        joints.append(dict(part=wing_group, host="Fuselage", axis=[0,sign,0], travel=5,
                           key=[8.5,1.8], opening=[8.94,round(MORT_CAP-10.98,4)], depth=4.55, engage=4.2,
                           center=[77.85,sign*16,12.10]))
    members[wing_group]=wing
    # Tailplanes and fin share the fuselage color volumes, removing three tiny glue joints.
    union(body,foil("Horizontal stabilizer",[(s*sign,x,e,z,t) for s,x,e,z,t in tail_data]))


def rows_at(rows,s,k):
    a,b=next((a,b) for a,b in zip(rows,rows[1:]) if a[0]<=s<=b[0])
    return a[k]+(s-a[0])/(b[0]-a[0])*(b[k]-a[k])


if C29_FIN=="c29":
    FIN_LIVERY,FIN_LIVERY_POLYS=fin_livery_plan()
    _fl_short=[(Ly["zb"],g) for Ly in FIN_LIVERY for i,g in enumerate(Ly["segs"]) if g[1]-g[0]<FIN_SEG_MIN-1e-9 and
               len(Ly["segs"])>1]
    assert not _fl_short, _fl_short[:5]
    print(f"C29 B3 fin livery: grid0 {FIN_GRID0:.4f}, {len(FIN_LIVERY)} layers, {len(FIN_LIVERY_POLYS)} region prisms in {len({q[0] for q in FIN_LIVERY_POLYS})} colour cutters, "
          f"{sum(len(Ly['merged']) for Ly in FIN_LIVERY)} layer-snapped merges "
          f"(area {sum(m['area_mm2'] for Ly in FIN_LIVERY for m in Ly['merged']):.3f} mm2); min segment/separator "
          f"{min(g[1]-g[0] for Ly in FIN_LIVERY for i,g in enumerate(Ly['segs']) if len(Ly['segs'])>1):.3f} (>= 0.70, LE/TE ends included)")
else:
    FIN_LIVERY,FIN_LIVERY_POLYS=[],[]
    print("C29 B3 fin livery plan HELD (FINAL-H)")
json.dump(dict(rule="FINAL-B B3 + FINAL-H H3: every segment incl. LE/TE ends >= 0.70 per 0.24 layer; shorter merged into the longer neighbour; colour volumes = partition of the fin solid, one cutter per colour (H1)",
               grid0=FIN_GRID0,layers=FIN_LIVERY,panels=[dict(slot=s_,src=m_,n_vertices=len(p_)) for s_,p_,m_ in FIN_LIVERY_POLYS]),
          open(out/"fin_livery.json","w"),indent=1)


def stab_root_band(x,rows=None):
    # Stab root section (y 0) lower/upper z at x, same contours as stab_gates; None outside the chord.
    rows=rows or tail_data
    UP=[(0,.34),(.018,.62),(.055,.81),(.13,.96),(.27,1),(.42,.91),(.60,.72),(.78,.48),(.94,.29),(1,.22)]
    LO=[(0,.34),(.012,.22),(.045,.11),(.13,.025),(.28,0),(1,0)]
    f_=lambda T,f:next(a[1]+(f-a[0])/(b[0]-a[0])*(b[1]-a[1]) for a,b in zip(T,T[1:]) if a[0]<=f<=b[0])
    le,te,base,th=[rows_at(rows,0,k) for k in (1,2,3,4)]
    if not le<=x<=te:
        return None
    f=(x-le)/(te-le)
    return base+th*f_(LO,f),base+th*f_(UP,f)


def stab_gates(rows):
    # A2.10 dorsal clearance: stab top <= crown(x) for x in [LE,TE] and |y| <= local half-breadth;
    # stab lower >= keel + 2.0 at x 185 (y 0); tip lower z inside ACAP L 23.29-26.46.
    UP=[(f,v) for f,v in ((0,.34),(.018,.62),(.055,.81),(.13,.96),(.27,1),(.42,.91),(.60,.72),(.78,.48),(.94,.29),(1,.22))]
    up=lambda f:next(a[1]+(f-a[0])/(b[0]-a[0])*(b[1]-a[1]) for a,b in zip(UP,UP[1:]) if a[0]<=f<=b[0])
    LO=[(0,.34),(.012,.22),(.045,.11),(.13,.025),(.28,0),(1,0)]
    lo=lambda f:next(a[1]+(f-a[0])/(b[0]-a[0])*(b[1]-a[1]) for a,b in zip(LO,LO[1:]) if a[0]<=f<=b[0])
    dorsal=-1e9
    for i in range(0,61):
        y=i*.05
        le,te,base,th=[rows_at(rows,y,k) for k in (1,2,3,4)]
        for j in range(201):
            x=le+(te-le)*j/200
            if y<=surface_at(stations,x,1):
                dorsal=max(dorsal,base+th*up(j/200)-surface_at(stations,x,3))
    le,te,base,th=[rows_at(rows,0,k) for k in (1,2,3,4)]
    keel185=base+th*lo((185-le)/(te-le))-surface_at(stations,185,2) if le<=185<=te else base-surface_at(stations,185,2)
    return dorsal,keel185,rows[-1][3]


_sg,_sgc=stab_gates(tail_data),stab_gates([(0,160,192,21.7,3.9)]+tail_data[1:])
_sg26=stab_gates(c26_tail_data)
print(f"A2.10 stab: dorsal {_sg[0]:+.3f} (<=0), stab over keel at x185 {_sg[1]:+.3f} (>=2.0), tip lower {_sg[2]:.2f} "
      f"(23.29-26.46) (controls: R5d root row dorsal {_sgc[0]:+.3f}; c26 rows over keel {_sg26[1]:+.3f})")
assert _sg[0]<=0 and _sg[1]>=2.0 and 23.29<=_sg[2]<=26.46, _sg
assert _sgc[0]>0 and _sg26[1]<2.0, (_sgc,_sg26)


def elevator_split(sign,x_end):
    # C27 A2.11: the split starts on the hinge line, le + 0.70 (te - le) at y 16.5 (191.25).
    le,te,base,th=[rows_at(tail_data,16.5,k) for k in (1,2,3,4)]
    x0=le+.7*(te-le)
    n=max(1,round((x_end-x0)/.1))
    return [(Vector((x,sign*16.5,base+th*lerp(UPPER,(x-le)/(te-le)))),.22)
            for x in (x0+(x_end-x0)*i/n for i in range(n+1))]


def split_residual(x_end):
    # Gate D1: stab left under the 0.22 split groove over its 0.48 width.
    res=[]
    for p,_ in elevator_split(1,x_end):
        for y in (16.26,16.5,16.74):
            le,te,th=[rows_at(tail_data,y,k) for k in (1,2,4)]
            res.append(th*lerp(UPPER,(p.x-le)/(te-le))-.22)
    return min(res)


ELEV_X_END=193.20+TAIL_DX   # B5: re-registered to the shifted chord (S M3)
assert split_residual(ELEV_X_END)>=.6 and split_residual(193.60+TAIL_DX)<.6, (split_residual(ELEV_X_END),split_residual(193.60+TAIL_DX))
print(f"D1-mesh: elevator split x {elevator_split(1,ELEV_X_END)[0][0].x:.2f}-{ELEV_X_END:.2f}, residual "
      f"{split_residual(ELEV_X_END):.4f} (control x_end {193.60+TAIL_DX:.2f} {split_residual(193.60+TAIL_DX):.4f})")


if not draft:
    # Elevator hinge lines (upper and flat lower face), rudder hinge line on both
    # fin faces and the upper/lower rudder split. Lines stop where the remaining
    # skin would drop under 0.4 mm (fin halves) or 0.6 mm (tailplane).
    def tail_groove(name,samples,o,share=1.0):
        pts=[p for p,d in samples if d>=.1]
        ds=[d for p,d in samples if d>=.1]
        if len(pts)>2:
            boolean(body,shells(name,[(groove_rings(pts,[o]*len(pts),ds,log=(name,"Fuselage"),target=body,share=share),False)]),'DIFFERENCE')
    for sign in (-1,1):
        for up in (1,-1):
            samples=[]
            for i in range(49):
                y=5.5+23.5*i/48
                le,te,base,th=[rows_at(tail_data,y,k) for k in (1,2,3,4)]
                h=th*lerp(UPPER,.7)
                samples.append((Vector((le+.7*(te-le),sign*y,base+(h if up>0 else 0))),min(.3,(h-.6)/2)))
            tail_groove("Elevator hinge",samples,Vector((0,0,up)),share=(2.0 if (up>0 and C30_Z6 and FG1 and FG1_SHARE) else 1.0))
        # Inboard/outboard elevator split at |y| 16.5, stopped where 0.6 of stab remains.
        tail_groove("Elevator split",elevator_split(sign,ELEV_X_END),Vector((0,0,1)))
        # C30 G9b: below z 27.554 the fin LE rows kink (x 177.41 -> 176.91 -> 177.53), which folded the 0.7c hinge groove into a
        # 0.48-0.52 wide, 0.20-0.30 deep stretch; under C30_Z6 the hinge line runs straight down (x(z) of the 0.7c line between
        # z 27.554 and 30.607 extrapolated), as on the aircraft.
        _xz=lambda z:(lambda r:r[0]+.7*(r[1]-r[0]))([rows_at(fin_rows,z,k) for k in (1,2)])
        _za,_zb=24.5+28.5*6/56,24.5+28.5*12/56
        for path in ([(24.5+28.5*i/56,.7) for i in range(57)],[(38.5,.7+.25*i/12) for i in range(13)]):
            samples=[]
            for z,f in path:
                le,te,th=[rows_at(fin_rows,z,k) for k in (1,2,4)]
                if C30_Z6 and f==.7 and z<_za:
                    f=(_xz(_za)+(_xz(_zb)-_xz(_za))*(z-_za)/(_zb-_za)-le)/(te-le)
                h=fin_h(z,f)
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
cowl_line=[(t,r*Z6_OD) for t,r in cowl_line]   # Z6 / X8e nacelle max OD 13.46 (radius x1.0671; inner lip, fan face, core unchanged)
core_line=[(8.5,2.56),(10.5,2.50),(12.5,2.40),(14.5,2.25),(16.5,2.05)]
c28_nacelle_line=[(2.86,2.68),(.38,2.70),(.1,2.74),(0,2.84)]+cowl_line+core_line+ \
             [(16.5,1.45),(17.6,1.2),(18.8,.85),(20.0,.45),(21.0,.2)]
# FINAL-B B6 (A5): station map t < 8.5 -> t*8/8.5, t >= 8.5 -> 8 + (t - 8.5)*10.8/12.5 (fan step 8.0, primary step 14.912, end
# 18.800). Radii unchanged. The inlet internals (lip inner line t <= 0.38, fan face 2.86, 12 ribs 2.86-3.12, spinner) are kept
# (A5: "12 ribs and lip kept"); every outer line and colour trim station from t 0 is mapped.
ENG_MAP=lambda t:t*8/8.5 if t<8.5 else 8+(t-8.5)*10.8/12.5
ENG_FAN,ENG_PRI,ENG_END=ENG_MAP(8.5),ENG_MAP(16.5),ENG_MAP(21.0)
nacelle_line=c28_nacelle_line[:4]+[(ENG_MAP(t),r) for t,r in c28_nacelle_line[4:]]
cowl_line_m=[(ENG_MAP(t),r) for t,r in cowl_line]
core_line_m=[(ENG_MAP(t),r) for t,r in core_line]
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
        keyx = (85.20 if label=="In" else 109.00)   # FINAL-B B6/B7 (A6): coupled key relocation (C28 92.4 / 113.2)
        x0,x1=lip+ENG_MAP(3.8),keyx+2.55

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
            # FINAL-I I3: pad widened PAD_WIDEN/side from dx -2.00 (0.50 ramp from dx -2.50) to x1, the LE curve-up
            # forward of dx -2.50 untouched; aft of x1 the same taper to the 0.60 end.
            hw_old=lambda xx:pylon_hw(xx)+.57 if xx<=x1 else \
                pylon_hw(x1)+.57+(.6-pylon_hw(x1)-.57)*(xx-x1)/(keyx+4.8-x1)   # C29 run30 width (c18_rows unchanged, I3)
            hw_at=lambda xx:pylon_hw(xx)+PAD_RIM+PAD_WIDEN*min(1,max(0,(xx-(keyx-2.50))/.50)) if xx<=x1 else \
                pylon_hw(x1)+PAD_RIM+PAD_WIDEN+(.6-pylon_hw(x1)-PAD_RIM-PAD_WIDEN)*(xx-x1)/(keyx+4.8-x1)
            print(f"FINAL-I pad {side}: PAD_WIDEN {PAD_WIDEN:.2f}; half-width dx-3.0 {hw_at(keyx-3.0):.3f} dx-2.0 {hw_at(keyx-2.0):.3f} "
                  f"dx0 {hw_at(keyx):.3f} x1 {hw_at(x1):.3f} end {hw_at(keyx+4.8):.3f}")
            zlo_at=lambda xx:b0-.66+1.06*max(0,(keyx-3.1-xx)/1.9,(xx-keyx-3.1)/1.7)
            for i in range(41):
                xx=keyx-3.745+7.422*i/40
                zhi=underside(wt0,[xx],[y],z)-.08
                sec=rounded_section(xx,y,hw_at(xx),min(zlo_at(xx),zhi-.42),zhi)
                if PAD_CONFORM:
                    # FINAL-I I5 (2): over |dy| > 1.09 the pad top follows the local wing underside - 0.08 (after the
                    # 7 deg tilt applied below); each upper arc moves with its top vertex so the rounding is kept.
                    rc_=min(.35,.9*hw_at(xx),.45*(zhi-min(zlo_at(xx),zhi-.42)))
                    for sgn in (1,-1):
                        yv=y+sgn*(hw_at(xx)-rc_)
                        if abs(yv-y)<=1.09:
                            continue
                        u=underside(wt0,[xx],[yv],z)
                        if u is None:
                            continue
                        dz_=(u-.08-(abs(yv)-60.286)*k)-zhi
                        sec=[(px,py,pz+dz_) if pz>zhi-rc_-1e-9 and (py-y)*sgn>0 else (px,py,pz) for px,py,pz in sec]
                        pad_conform_log.append((round(xx,3),round(yv-y,3),round(dz_,4)))
                rows.append(sec)
                xx=keyx-5+9.8*i/40
                c18_rows.append(rounded_section(xx,y,hw_old(xx),min(zlo_at(xx),b0+.28),b0+.4))
            fairing_c18[side]=c18_rows
            if PAD_CONFORM:
                _d=[d for _,_,d in pad_conform_log[-82:]]
                print(f"FINAL-I I5(2) conformal pad top {side}: {len(_d)} top vertices |dy|>1.09 moved dz {min(_d):+.3f}..{max(_d):+.3f}")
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
        if C30_Z6:
            _rs=lerp(cowl_line_m,ENG_MAP(6.30))
            ring=radial("Reverser seam",y,z,[(lip+ENG_MAP(6.30)-Z6_HW,_rs+.4),(lip+ENG_MAP(6.30)+Z6_HW,_rs+.4)])
            boolean(ring,radial("Seam floor",y,z,[(lip+ENG_MAP(6.30)-.30,_rs-Z6_D),(lip+ENG_MAP(6.30)+.30,_rs-Z6_D)]),'DIFFERENCE')
        else:
            ring=radial("Reverser seam",y,z,[(lip+ENG_MAP(6.30)-.24,3.9),(lip+ENG_MAP(6.30)+.24,3.9)])
            boolean(ring,radial("Seam floor",y,z,[(lip+ENG_MAP(6.30)-.30,3.24),(lip+ENG_MAP(6.30)+.30,3.24)]),'DIFFERENCE')
        boolean(nac,ring,'DIFFERENCE')
        trims=[(partition(nac,radial("Spinner",y,z,[(lip-.1,1.12),(lip+2.87,1.12),(lip+2.87,1.0),(lip+3.12,1.0)])),3,"Spinner"),
               (partition(nac,radial("Fan face",y,z,[(lip+2.86,2.75),(lip+3.4,2.75)])),4,"Fan face")]
        trims+=[(partition(nac,radial("Inlet lip",y,z,[(lip-.3,3.6*Z6_OD),(lip+.75,3.6*Z6_OD)])),3,"Inlet lip"),
                (partition(nac,radial("Fan exit",y,z,[(lip+ENG_FAN-.30,3.0),(lip+ENG_FAN+.02,3.0),(lip+ENG_FAN+.02,2.62),
                                                       (lip+ENG_FAN+.50,2.62)])),4,"Fan exhaust"),
                (None,4,"Primary nozzle"),(None,3,"Core cowl and plug")]
        nozzle=radial("Nozzle ring",y,z,[(lip+ENG_PRI-.40,1.78),(lip+ENG_PRI+.20,1.78)])
        boolean(nozzle,radial("Nozzle bore",y,z,[(lip+ENG_PRI-.50,1.15),(lip+ENG_PRI+.30,1.15)]),'DIFFERENCE')
        trims[4]=(partition(nac,nozzle),4,"Primary nozzle")
        trims[5]=(partition(nac,radial("Core",y,z,[(lip+ENG_FAN+.45,2.7),(lip+ENG_PRI+.12,2.7),
                                                   (lip+ENG_PRI+.12,1.6),(lip+ENG_END+.2,1.6)])),3,"Core cowl and plug")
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
            # B6/A5: the cowl-touching web leaves the core ENG_WEB_AHEAD ahead of the primary nozzle step, then ramps to the
            # wing land (C28: touching to the step at 16.5, then z+1.75 over the plug).
            tw=ENG_PRI-ENG_WEB_AHEAD
            if t<ENG_FAN:
                zlo=z+lerp(cowl_line_m,t)-.45
            elif t<tw:
                zlo=z+lerp(core_line_m,t)-.3
            else:
                z0w=lerp(core_line_m,tw)-.3
                zlo=z+z0w+(z_end-.45-(z+z0w))*(t-tw)/(x1-lip-tw)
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
        wb=wbase(abs(y)); ktop,mtop=wb+KEY_TOP,wb+MORT_TOP
        union(nac,panel("pylon key",[(keyx-1.8,bottom-.3),(keyx+1.8,bottom-.3),(keyx+1.8,ktop),
                                     (keyx-1.8+(ktop-bottom-.18),ktop),(keyx-1.8,bottom+.18)],y-.87,y+.87))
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
        boolean(wing,box("pylon mortise",keyx-2.02,keyx+2.02,y-1.09,y+1.09,bottom-.4,mtop),'DIFFERENCE')
        pylon_keys[f"Engine_{side}_{label}"]=dict(keyx=keyx,y=y,bottom=bottom,key_top=ktop,mort_top=mtop,wbase=wb,lip=lip,z=z,
                                                  web_end_t=ENG_PRI-ENG_WEB_AHEAD)
        group=f"Engine_{side}_{label}"
        engine_axes[group]=[lip,y,z]
        # Alloy heat shield: everything aft of the primary nozzle ring.
        shield=partition(nac,box("Pylon heat shield",lip+ENG_PRI+.20,lip+40,y-5,y+5,z-5,z+15))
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
        # G-ENG (B6) on the built nacelle; the STL gate in geng_c29.py repeats it with all controls.
        assert abs(na[0]-18.8)<=.4 and abs(na[1]-8.0)<=.2 and abs(na[2]-ENG_PRI)<=.2 and isl==1, (na,isl,[(o.get("source_feature"),loose_parts(o)) for o in objs])
        assert abs(na19[0]-18.8)>.4, na19
        joints.append(dict(part=group,host="Wing_"+side,axis=[0,0,-1],travel=2.7,
                           key=[3.6,1.74],opening=[4.04,2.18],depth=round(mtop-bottom,4),engage=round(ktop-bottom,4),
                           center=[keyx,y,round(bottom+(mtop-bottom)/2,4)]))   # C29 B7: mid-depth of the shallower mortise
    # Gate W1: the lower land is the wing's lowest print face (c18 floated it on the fairing).
    rot=rotation("X",7.0 if side=="L" else -7.0)
    area=land_area(wing,rot)
    ctl=clone(wing)
    union(ctl,loft("c18 fairing",fairing_c18[side]))
    area_c18=land_area(ctl,rot)
    remove(ctl)
    print(f"W1-mesh Wing_{side}: first-layer land {area:.1f} mm2 (control c18 fairing {area_c18:.1f} mm2)")
    if C33:
        # AM1 W1' compares *installed* lands after the engine recuts.
        # Retain this physical float control for that same comparison.
        (out/f"land-{side}.json").write_text(json.dumps(dict(native=area,c18=area_c18)))
    else:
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
# C27 G1+ (ruling R1 + A2): static ground stance - EXT 0, trucks level, every axle centre at
# z 1.575 and every tyre clipped at z 0 (a 0.08 flat, chord ~1.018). Five one-piece units,
# printed side-down on the outboard face (nose: starboard face) with no supports.
# C28-1 (A1 FINAL): in-flight pose on the stand. Round tyres (no flat); zp = R - ext per unit; the truck frame is
# tilted about the pivot (x, zp) by +tilt about y (forward axle up), M = T(x,0,zp) Ry(tilt) T(-x,0,-zp) as C21 build21.
GEAR_FLAT=0.
PISTON_FLAT=float(os.environ.get("C28_PISTON_FLAT",".62"))   # D-1 (5) fallback: Ø1.76 with flat 0.62
PISTON_R=float(os.environ.get("C28_PISTON_R",".88"))
GLAND_CH=os.environ.get("C28_GLAND_CH","1")=="1"
SPINE_CH=float(os.environ.get("C28_SPINE_CH",".30"))
JWEB_Z0=float(os.environ.get("C28_JWEB_Z0","6.30"))
MAIN_EXT=float(os.environ.get("C28_MAIN_EXT","1.10"))
GEAR_POSE={"Wing":dict(ext=MAIN_EXT,tilt=53.,zc=3.20,zlo=5.50),"Body":dict(ext=MAIN_EXT,tilt=7.,zc=3.05,zlo=4.85),
           "Nose":dict(ext=.60,tilt=0.,zc=4.35)}
for _P in GEAR_POSE.values():
    _P["zp"]=round(1.655-_P["ext"],4)
GEAR_ZP=GEAR_POSE["Nose"]["zp"]
GEAR_X={"Nose":21.935,"Wing":90.05,"Body":98.75}
GEAR_HALF_BASE=2.085


def tail_strike(nodes):
    # Gate R5f: nose-up rotation about the rear body-axle ground contact (x 100.835, z 0) until
    # the keel (y 0) touches the ground.
    x0=GEAR_X["Body"]+GEAR_HALF_BASE
    return min(math.degrees(math.atan2(surface_at(nodes,x,2),x-x0)) for x in (x0+2+.05*i for i in range(int((194.25-x0-2)/.05)+1)))


_ts,_ts0=tail_strike(stations),tail_strike(c26_stations)
print(f"R5f tail-strike angle {_ts:.2f} deg (11.0-12.5; control c26 {_ts0:.2f})")
assert 11.0<=_ts<=12.5 and not 11.0<=_ts0<=12.5, (_ts,_ts0)
# C28-5 / A1 H: white core = hub r 0.70 straight through every tyre; plate-side faces flush (no bed recess, no bridge),
# main top faces keep the r 0.70 recess 0.24 deep; nose: both faces flush.
HUB_R=float(os.environ.get("C28_HUB_R",".70"))
HUB_REC={"bed":0.,"top":.24}
STRUT_WEB_Z=3.45
# C27 D-3 (2b): the kit gear is the published proof gear geometry (835e148, run4: no collar, no fillet) with the D-1(b)
# colour split only: white union + black tyre annulus r >= 0.80, r >= 0.55 on the hub-face layers; or all white (b-F2).
# The D-1(b) fillet collar and every D-2 variant are withdrawn.
GEAR_COLOURS=os.environ.get("C27_GEAR_COLOURS","2c")
TYRE_CORE_R=HUB_R
TYRE_FACE_ZONE={"bed":0.,"top":0.}   # retired (C28-5)
NOSE_AFT_DOORS=True
GEAR_VARIANT="c27-g1plus" if NOSE_AFT_DOORS else "c27-g1plus-no-aft-doors"
tire_contacts=[]
hubs=[]
gear_wells=[]
gear_features=[]
gear_log={}
gear_parts={}
precut=tree(body)
precut_body=clone(body)
precut_body.name="Precut body (G-GA1)"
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


def seat_cutters(x,y,seat,D):
    return (box("Gear shoulder seat",x-1.8,x+1.8,y-1.44,y+1.44,seat-4.5,seat),
            box("Gear socket",x-1.25,x+1.25,y-1.18,y+1.18,seat-4.5,seat+D))


def gear_seat(group,x,y,seat):
    roof=roof_min(x,y,seat)
    D=min(2.83,roof-.70-seat)
    E=D-.16
    if C33 and group.endswith("_Wing"):
        assert roof-.70-seat>=R33.D,("BLOCKER: socket roof",group,roof,seat,D,R33.D)
        D,E=R33.D,R33.E
        checked33(group+" socket",abs(seat-R33.SEAT)*C30_S<=.001 and abs(D-E-.16)<1e-9,
                  abs(seat-10.2781)*C30_S<=.001,f"seat {seat*C30_S-R33.TABLE:.8f}, D/E {D}/{E}, roof allowance {roof-.70-seat:.6f}")
    for c in seat_cutters(x,y,seat,D):
        boolean(body,c,'DIFFERENCE')
    gear_wells.append((x,y,seat))
    joints.append(dict(part=group,host="Fuselage",axis=[0,0,-1],travel=5.5,key=[2.06,1.92],
                       opening=[2.50,2.36],depth=round(D,4),engage=round(E,4),center=[x,y,round(seat+E/2,4)]))
    gear_log[group].update(seat=round(seat,4),roof=round(roof,4),D=round(D,4),E=round(E,4))
    if C33 and group.endswith("_Wing"):
        gear_log[group]["seat"]=seat
    return D,E


def gear_feature(group,feature,slot,ys,row,axis=None,kind="prismatic",y0=None,**extra):
    # Feature-local G-code gate rows (gear27.py): one row per 0.02 mm of aircraft y (the
    # unit's bed z); centreline samples and the footprint in aircraft (x, z).
    rows,ax=[],[]
    for yy in ys:
        samples,foot=row(yy)
        rows.append([round(yy,4),[[round(a,4),round(b,4)] for a,b in samples],
                     [[round(a,4),round(b,4)] for a,b in foot]])
        if axis:
            (a0,b0),(a1,b1)=axis(yy) if callable(axis) else axis
            ax.append([round(yy,4),round(a0,4),round(b0,4),round(a1,4),round(b1,4)])
    gear_features.append(dict(group=group,feature=feature,slot=slot,rows=rows,axis=ax,kind=kind,y0=y0,**extra))


def rows_between(y0,y1):
    n=max(1,int(round(abs(y1-y0)/.02)))
    return [y0+(y1-y0)*k/n for k in range(n+1)]







def xy_block(name,x0,x1,y0,y1,z0,z1,r):
    ring=round_rect(x0,x1,y0,y1,r)
    return loft(name,[[(a,b,z) for a,b in ring] for z in (z0,z1)])


def seed(name,ax,y,o,zp):
    # A2.1 concealed axle-backed beam seed: x half-length 0.80 at |y-yc| 1.27 (inside the bed
    # tyre) widening at 45 deg to 1.36 at 0.69 (inside the beam), across the 1.30 beam band.
    ring=lambda d,h:[(ax-h,y+o*d,zp-.65),(ax+h,y+o*d,zp-.65),(ax+h,y+o*d,zp+.65),(ax-h,y+o*d,zp+.65)]
    return loft(name,[ring(1.27,.80),ring(.69,1.36)])


def build_truck(group,x,y,o,R,sp,outer,axles,sleeve_r,flare,ay,beam,zp,tilt,bed_profile=None,frame_parts=(),top_recess=True):
    # C28-1: truck built level about the pivot (x, zp) in the truck frame, then every truck-frame body (beam, pivot, seeds,
    # axles, sleeves, flares, hub cores, tyres, frame_parts such as the beam gusset) is posed by
    # M = T(x,0,zp) Ry(tilt) T(-x,0,-zp): the forward (-x) axle rises. No ground clip, round tyres (C28-1b).
    inner=sp-(outer-sp)
    M=Matrix.Translation((x,0,zp))@rotation("Y",tilt)@Matrix.Translation((-x,0,-zp))
    plain,downward=tire_profiles(R,GEAR_W,1.25 if beam else 1.12)
    parts=list(frame_parts)
    if beam:
        parts+=[box("Bogie beam",x-2.6,x+2.6,y-.65,y+.65,zp-.65,zp+.65),
                cylinder("Bogie pivot",(x,y-o*.90,zp),(x,y+o*.50,zp),.75,32)]
        parts+=[seed("Beam seed",ax,y,o,zp) for ax in axles]
    wheelsets=[]
    for ax in axles:
        # C28-5: brake sleeve ends on the tyre inner faces (the r 0.70 core continues through the tyre).
        parts+=[cylinder("Axle",(ax,y-ay,zp),(ax,y+ay,zp),.70,24),
                cylinder("Brake sleeve",(ax,y-inner,zp),(ax,y+inner,zp),sleeve_r,40),
                coaxial("Brake flare",ax,zp,flare(y,inner))]
        ws=wheel("Tire",ax,y+o*sp,o,zp,bed_profile or plain)
        union(ws,wheel("Tire",ax,y-o*sp,-o,zp,downward))
        wheelsets.append((ax,ws))
    truck=parts[0]
    for p in parts[1:]:
        union(truck,p)
    hub_list=[]
    for ax,ws in wheelsets:
        for s in (-1,1):
            face=y+s*outer
            kind="bed" if s==o else "top"
            rec=HUB_REC[kind] if (kind=="bed" or top_recess) else 0.
            # white core r HUB_R straight through the tyre (inner face to the outer face, or to the top recess floor)
            union(truck,partition(ws,cylinder("Hub core",(ax,y+s*(inner-.05),zp),(ax,face+s*.2,zp),HUB_R,48)))
            hub_list.append((ax,face,s,kind,rec))
    for ax,face,s,kind,rec in hub_list:
        if rec>0:
            cut=cylinder("Hub recess",(ax,face-s*rec,zp),(ax,face+s*.3,zp),HUB_R,48)
            boolean(truck,cut,'DIFFERENCE',True)
            for _,ws in wheelsets:
                boolean(ws,cut,'DIFFERENCE',True)
            remove(cut)
    for ob in [truck]+[ws for _,ws in wheelsets]:
        ob.data.transform(M)
        ob.data.update()
    posed=[]
    for ax,face,s,kind,rec in hub_list:
        c=M@Vector((ax,0,zp))
        hubs.append([group,round(c.x,4),round(face-s*rec,4),round(c.z,4),s,kind,HUB_R,rec])
        posed.append((round(c.x,4),face,s,kind,rec,round(c.z,4)))
    return truck,[ws for _,ws in wheelsets],M,posed


def main_gear(group,x,y,kind):
    # 747 four-wheel truck at 1:353 on the ground: oleo compressed, truck level.
    o=1 if y>0 else -1
    wing=kind=="Wing"
    P=GEAR_POSE[kind]
    R,sp,outer=GEAR_R,1.58,2.155
    zp,zc,tilt=P["zp"],P["zc"],P["tilt"]
    gear_log[group]=dict(x=x,y=y,R=R,ext=P["ext"],zp=zp,flat=GEAR_FLAT,zc=zc,tilt=tilt)
    seat=seat_from_skin(x,y)
    if wing:
        dt=underside(precut,span(x-3.85,x+.20,9),span(y+o*1.2,y+o*2.25,5))-.2
        edge=lambda xo:4.90+(xo+1.35)*(dt-4.90)/1.50
        webs=[box("Door web",x-.65,x-.05,*sorted((y,y+o*1.3)),4.95,seat-.55),
              panel("Door web",[(x-.65,edge(-.65)),(x-.05,edge(-.05)),(x-.05,dt),(x-.65,dt)],*sorted((y+o*1.2,y+o*1.90)))]
        outline=[(x-3.85,4.60),(x-1.30,4.90),(x+.20,dt),(x-3.50,dt)]
        door=panel("Gear door",outline,*sorted((y+o*1.255,y+o*2.155)))
        zdb=4.60
    else:
        dt=underside(precut,span(x-1.42,x+1.71,7),span(y+o*1.2,y+o*2.25,5))-.2
        webs=[box("Door web",x-.4,x+.4,*sorted((y,y+o*1.3)),dt-1.35,seat-.55),
              box("Door web",x-.4,x+.4,*sorted((y+o*1.2,y+o*1.90)),dt-1.35,dt)]
        full=round_rect(x-1.42,x+1.71,dt-1.40,dt,.35)
        inset=round_rect(x-1.27,x+1.56,dt-1.25,dt-.15,.20)
        door=loft("Gear door",[[(a,y+o*d,b) for a,b in ring] for d,ring in ((1.255,full),(1.905,full),(2.155,inset))])
        zdb=dt-1.40
    gear_log[group]["dt"]=round(dt,4)
    gear_log[group]["zdb"]=round(zdb,4)
    D,E=gear_seat(group,x,y,seat)
    key,shoulder,seatweb,Ek=key_support(group,x,y,o,seat,E,outer,zdb)
    white=[("Keyed oleo",key),
           ("Seating shoulder",shoulder),
           ("Oleo",cylinder("Oleo",(x,y,seat-.4),(x,y,zc),.90,40)),
           ("Gland",loft("Gland",[[(x+r*math.cos(a),y+r*math.sin(a),z) for a in (math.tau*i/40 for i in range(40))]
                                  for z,r in ((zc,.85),(zc+.15,1.00),(zc+.25,1.00),(zc+.35,.90))]) if GLAND_CH else
                     cylinder("Gland",(x,y,zc),(x,y,zc+.35),1.00,40)),
           ("Drag brace",cylinder("Drag brace",(x-.25,y+o*.30,P["zlo"]),(x-1.25,y+o*.30,seat-.45),.60,24)),
           ("Side brace",xpanel("Side brace",[(y,4.95),(y,seat-.45),(y-o*.9,seat-.45)],x-.40,x+.40)),
           # C28 A1 W1: the strut web reaches the bed plane only above the door bottom zdb.
           ("Strut web",box("Strut web",x-.30,x+.30,*sorted((y,y+o*2.155)),max(STRUT_WEB_Z,zdb),seat-.55))]
    white+=[("Door web",w) for w in webs]+seatweb
    gear_log[group]["Ek"]=round(Ek,4)
    if not wing:
        white.append(("Steering collar",cylinder("Steering collar",(x,y,4.60),(x,y,5.00),.80)))
    fl0=.70 if PROOF_V2 else .49      # D-5 (c): 35 deg top-side brake flare (r .76 at offset .305 -> 1.25 at 1.005)
    d=lambda dd:y+o*dd
    GW=BEAM_GW
    # C28-3: beam gusset in the truck frame (posed with M), stopped on the tyre inner face (offset 1.005).
    gp=[(x-GW,d(.60)),(x+GW,d(.60)),(x+GW-(1.005-.60),d(1.005)),(x-GW+(1.005-.60),d(1.005))]
    gus=loft("Beam gusset",[[(a,b,z) for a,b in gp] for z in (zp-.65,zp+.65)])
    truck,wheelsets,M,hub_list=build_truck(group,x,y,o,R,sp,outer,(x-GEAR_HALF_BASE,x+GEAR_HALF_BASE),.8,
                                           lambda yy,inner:[(yy-o*(inner-fl0),.76),(yy-o*inner,1.25)],1.60,True,zp,tilt,
                                           frame_parts=[gus])
    axw=[M@Vector((ax,0,zp)) for ax in (x-GEAR_HALF_BASE,x+GEAR_HALF_BASE)]
    gear_log[group]["axles"]=[[round(v.x,4),round(v.z,4)] for v in axw]
    zt,zb=zc+.35,zp+.35
    zm=(zt+zb)/2
    piston=cylinder("Piston",(x,y,zc+.15),(x,y,zp),PISTON_R,40)
    # C28 D-1 (5): the G-R2n per-unit floor (C27 run29 L_Body piston 2.158 - 0.05 = 2.05) failed at 0.50 (deposited 1.846):
    # the bed flat moves 0.50 -> 0.60 on all four mains (edge half-width 0.602, 45.1 deg; silhouettes unchanged).
    boolean(piston,box("Piston flat",x-1,x+1,*sorted((y+o*PISTON_FLAT,y+o*1.5)),zp-1,zc+1),'DIFFERENCE')
    # C28 A1 W3(2): 45 deg self-supporting bed-side underside on the torque link, anchored on the piston flat (x+0.85, .50).
    link=panel("Torque link",[(x+.3,zt),(x+1.5,zm),(x+.3,zb)],y-.40,y+.40)
    lc=[(x+.85,d(.50)),(x+3,d(.50)),(x+3,d(-.50)),(x+1.85,d(-.50))]
    boolean(link,loft("Link chamfer",[[(a,b,z) for a,b in lc] for z in (zp-1,zc+2)]),'DIFFERENCE')
    alloy=[("Piston",piston),("Torque link",link)]
    white+=c28_column_webs(x,y,o,zp,zc,seat,tilt,zdb,axw,wing,P["zlo"])
    if not wing and BEAM_FILLET>0:
        # C28 D-3 B-1: hidden 0.35 x 45 deg fillet where the column web (x +-0.30) meets the beam top (posed truck frame),
        # both sides (x +-0.30..+-0.65), offsets 0..1.005 like the web; named "Column web" so the rim keep-out applies.
        p0=M@Vector((x,0,zp+.65)); p1=M@Vector((x+1,0,zp+.65)); sl=(p1.z-p0.z)/(p1.x-p0.x)
        zt=lambda xa:p0.z+sl*(xa-p0.x)
        f_=BEAM_FILLET
        for sx in (-1,1):
            a_,b_=x+sx*.30,x+sx*(.30+f_)
            pts=[(a_-sx*.02,zt(a_)-.05),(b_,zt(b_)-.05),(b_,zt(b_)),(a_,zt(a_)+f_),(a_-sx*.02,zt(a_)+f_)]
            if sx<0:
                pts=pts[::-1]
            white.append(("Column web",panel("Beam fillet",pts,*sorted((d(0),d(1.005))))))
        fillet_log.append([group,round(x,3),f_,round(zt(x-.30),3),round(zt(x+.30),3)])
    if wing and JWEB:
        # C28 D-1 3(3): hidden junction web snapped to k x 0.46 + 0.04 across the oleo/drag-brace triangle (x 89.7-90.05,
        # z 7.0-8.1): the layer region spans exactly JWEB from the oleo's aft tangent x + 0.90; it lies inside the door's side
        # silhouette (fwd of the oleo) and inside the oleo's front projection (offsets -0.85..+0.50).
        white.append(("Junction web",box("Junction web",x+.90-JWEB,x+.90,*sorted((y-o*.85,y+o*.50)),JWEB_Z0,8.1)))
    if VCUT:
        for nm,ob in white:
            r_={"Oleo":.90,"Gland":1.00,"Steering collar":.80}.get(nm)
            if r_:
                vcut(group,nm,ob,x,y,o,VCUT_HALF+math.sqrt(r_**2-VCUT_HALF**2),min(zc,4.6)-.6,seat+.6)
    if wing:
        # C28 A1 P1: straddle pad about the forward axle, r 1.50, x = strut +-1.00, z >= 1.52 (axle bottom), y yc+-1.005.
        fa=axw[0]
        pad=cylinder("Pad",(fa.x,y-PAD_HALF,fa.z),(fa.x,y+PAD_HALF,fa.z),PAD_R,96)
        boolean(pad,box("Pad clip",x-1.00,x+1.00,y-3,y+3,PAD_ZMIN,fa.z+3),'INTERSECT')
        gear_log[group]["pad"]=dict(r=PAD_R,half=PAD_HALF,zmin=PAD_ZMIN,axle=[round(fa.x,4),round(fa.z,4)])
        # The top-side tyre's inner face is flat only to r 1.25 and then rises at 45 deg (C27 print cone). The pad's top-side
        # end follows that cone (pad extended to offset 1.255 and the posed top-side tyres subtracted), so the pad bonds to
        # the whole r <= 1.50 window instead of leaving a 45 deg V gap 0-0.25 (G-AB3). Side and front silhouettes unchanged.
        # (analytic: the fill overlaps the tyre cone by 0.01 so the colour split has no coplanar faces)
        ext_=cylinder("Pad cone fill",(fa.x,d(-1.265),fa.z),(fa.x,d(-PAD_HALF+.01),fa.z),PAD_R,96)
        rows=sorted([(d(-.90),1.135),(d(-1.30),1.535)])
        boolean(ext_,coaxial("Cone core",fa.x,fa.z,rows),'DIFFERENCE')
        boolean(ext_,box("Pad clip",x-1.00,x+1.00,y-3,y+3,PAD_ZMIN,fa.z+3),'INTERSECT')
        union(pad,ext_)
        if PAD_FLARE>PAD_R:
            # C28 D-2 3 / D-1 4(d): the pad's top-side rim flares 45 deg to r PAD_FLARE at the top tyre's inner face
            # (offset -1.005); pad core stays r 1.50, tread r >= 1.60 stays black.
            fl_=coaxial("Pad flare",fa.x,fa.z,sorted([(d(-(1.005-(PAD_FLARE-PAD_R))),PAD_R),(d(-1.005),PAD_FLARE)]))
            boolean(fl_,box("Pad clip",x-1.00,x+1.00,y-3,y+3,PAD_ZMIN,fa.z+3),'INTERSECT')
            union(pad,fl_)
        white.append(("Pad",pad))
        # A1 P3: top-side piston below z 1.52 trimmed to |y-yc| <= 0.70 (gap 0.305).
        boolean(alloy[0][1],box("Piston trim",x-2,x+2,*sorted((d(-.70),d(-3))),zp-2,PAD_ZMIN),'DIFFERENCE')
    else:
        pad=None
    # A1 P3 rim band: every column member (not the truck frame, not the pad) inside r R+0.305 of any axle is trimmed to
    # |y-yc| <= 0.705 (gap >= 0.30 to the tyre inner faces and treads), except inside the pad footprint and, for the column
    # web only, its landing on the bed tyre's flat inner face (r <= R-0.20, offset 0.705..1.005).
    for nm,ob in white+alloy:
        if nm not in RIM_TRIM:
            continue
        for c in axw:
            for sgn in (-1,1):
                if sgn==1 and RIM_CH:
                    # C28 D-1 4(a): the bed-side keep-out ceiling (offset 0.705, r 1.50/1.455-1.96, printed over air) gets a
                    # 45 deg bed-side chamfer tangent to the 0.305 gap circle about the tyre's inner-face/tread corner:
                    # void = off > max(0.705, r - RIM_T); side silhouette unchanged (column members present at off < 0.705).
                    k=coaxn("Rim keep-out",c.x,c.z,sorted([(d(.705),.705+RIM_T),(d(R+RIM_GAP-RIM_T),R+RIM_GAP),(d(3),R+RIM_GAP)]))
                else:
                    k=cylinder("Rim keep-out",(c.x,d(sgn*.705),c.z),(c.x,d(sgn*3),c.z),R+RIM_GAP,96)
                if pad is not None:
                    boolean(k,pad,'DIFFERENCE',True)
                if sgn==1 and RIM_CH and SPINE_CH and nm in ("Oleo","Gland","Column web","Strut web","Steering collar"):
                    # C28 D-1 4(a) strut lower tip: the 45 deg bed-side cone continues below the 0.705 ceiling to offset
                    # SPINE_CH above the gland bottom (z >= zc - 0.05), so the spine has no step where the ceiling ends.
                    k2=coaxn("Spine cone",c.x,c.z,sorted([(d(SPINE_CH),SPINE_CH+RIM_T),(d(.7051),.7051+RIM_T)]))
                    boolean(k2,box("Spine clip",x-3,x+3,y-3,y+3,zc-.05,zc+4),'INTERSECT')
                    if pad is not None:
                        boolean(k2,pad,'DIFFERENCE',True)
                    boolean(k,k2,'UNION')
                if nm=="Column web" and sgn==1:
                    # D-3 W-3: the widened web's landing on the bed tyre's inner face extended to r <= CWEB_LAND (1.55)
                    lr_=CWEB_LAND if (CWEB_LAND and ob.name.startswith("Column web wide")) else R-.20
                    boolean(k,cylinder("Landing",(c.x,d(.70),c.z),(c.x,d(1.005),c.z),lr_,96),'DIFFERENCE')
                boolean(ob,k,'DIFFERENCE')
        rim_log.setdefault(group,[]).append(nm)
    gear_parts[group]=dict(white=white,alloy=alloy,truck=truck,wheelsets=wheelsets,door=door,M=M,hub_list=hub_list,
                           seat=seat,D=D,E=E,zp=zp,zc=zc,x=x,y=y,o=o,kind=kind,dt=dt,zdb=zdb,axw=axw,tilt=tilt)
    # G-R3 feature rows: aircraft y rows are the unit's bed layers.
    gear_feature(group,"Strut",1,rows_between(y-o*.85,y+o*.50),
                 lambda yy:([(x,z) for z in span(zc+.10,seat-.70,5)],[(x-1.0,zc),(x+1.0,zc),(x+1.0,seat-.6),(x-1.0,seat-.6)]),
                 ((x,zc),(x,seat-.6)),"round",y,member="vertical",r=.90,c=[x,y])
    gear_feature(group,"Piston",1,rows_between(y-o*.80,y+o*PISTON_FLAT),
                 lambda yy:([(x,z) for z in span(zp+.85,zc-.05,4)],[(x-.9,zp+.75),(x+.9,zp+.75),(x+.9,zc),(x-.9,zc)]),
                 ((x,zp+.75),(x,zc)),"round",y,member="vertical",r=PISTON_R,c=[x,y])
    P2=lambda u,v:(lambda q:(round(q.x,4),round(q.z,4)))(M@Vector((u,0,v)))
    gear_feature(group,"Beam",1,rows_between(y-.60,y+.60),
                 lambda yy:([P2(xx,zp) for xx in span(x-1.9,x+1.9,7)],[P2(x-2.6,zp-.65),P2(x+2.6,zp-.65),P2(x+2.6,zp+.65),P2(x-2.6,zp+.65)]),
                 (P2(x-2.6,zp),P2(x+2.6,zp)),"prismatic",y,member="horizontal",r=.65,c=[x,y],tilt=tilt)
    for k,ax in enumerate((x-GEAR_HALF_BASE,x+GEAR_HALF_BASE)):
        c=axw[k]
        for s,side in ((o,"bed"),(-o,"top")):
            gear_feature(group,f"Axle root {'fwd' if k==0 else 'aft'} {side}",1,[y+s*d for d in rows_between(.66,1.00)],
                         lambda yy,c=c:([(c.x,c.z)],[(c.x-.75,c.z-.75),(c.x+.75,c.z-.75),(c.x+.75,c.z+.75),(c.x-.75,c.z+.75)]),
                         None,"transverse",y,member="transverse",r=.70,c=[round(c.x,4),round(c.z,4)])


# C27 D-5 (c): proof v2 G-R4 webs (every deposited road on a prior course; bed side +o, print height = 2.155 - offset).
# All are white, inside the gear envelope seen from outside the unit (between the tyres, behind the struts and doors):
#  truck web x+-0.30 from the beam to the strut web with a V notch (apex offset 0.70) at the beam-top step; beam gusset
#  (1.30 half-width at offset 0.60, 45 deg); piston gusset (45 deg, same notch); torque web (bed-side triangle + fill to
#  the beam inside the aft tyre, 45 deg cone); brace web (+-0.25 about the drag brace, offsets 0.30-1.30); top-side hub
#  plug r 0.60 from offset 1.00 to 0.02 under the top hub recess floor; wing: door/strut slot top fill (<= 0.25 wide).
PROOF_V2=os.environ.get("C27_PROOF_V2","1")=="1"
NOTCH_APEX=.70
BEAM_GW=1.30


PAD_R=float(os.environ.get("C28_PAD_R","1.50"))
PAD_HALF=float(os.environ.get("C28_PAD_HALF","1.005"))
PAD_ZMIN=float(os.environ.get("C28_PAD_ZMIN","1.52"))
RIM_TRIM=("Oleo","Gland","Strut web","Side brace","Drag brace","Piston","Torque link","Column web","Brace web","Door web","Seat web")
RIM_GAP=.305
RIM_CH=os.environ.get("C28_RIM_CH","1")=="1"
RIM_T=GEAR_R-1.005+RIM_GAP*math.sqrt(2)    # 45 deg line r - off = RIM_T is 0.305 from the (R, 1.005) corner
VCUT=os.environ.get("C28_VCUT","1")=="1"
VCUT_HALF=.30
JWEB=float(os.environ.get("C28_JWEB","2.34"))
vcut_log={}


def coaxn(name,axle,zc,rows,n=96):
    return loft(name,[[(axle+r*math.cos(a),yy,zc+r*math.sin(a))
                       for a in (math.tau*i/n for i in range(n))] for yy,r in rows])


def vcut(group,nm,ob,x0,y0,o,c,z0,z1,half=VCUT_HALF,w=1.2):
    # C28 D-1 4(a): 45 deg bed-side V on a member printed on its side (bed side +o): keep offset <= c - max(0, |dx| - half).
    # The ridge (|dx| <= half) keeps the member's full bed-side reach, so the side (x-z) and front (y-z) silhouettes are
    # unchanged; only the bed-side corners beyond the column web (x +-0.30) become 45 deg self-supporting faces.
    # cut where |dx| >= half and offset > c - |dx| (c = half + member offset at the web edge |dx| = half); ridge untouched
    cut=None
    for sx in (-1,1):
        P=[(sx*w,c-w),(sx*half,c-half),(sx*half,c+3),(sx*w,c+3)]
        piece=loft("V cut",[[(x0+a,y0+o*b,z) for a,b in P] for z in (z0,z1)])
        if cut is None:
            cut=piece
        else:
            boolean(cut,piece,'UNION')
    def vol(o_):
        bm=bmesh.new(); bm.from_mesh(o_.data); v=bm.calc_volume(signed=False); bm.free(); return v
    v0=vol(ob)
    boolean(ob,cut,'DIFFERENCE')
    vcut_log.setdefault(group,{})[nm]=dict(c=round(c,4),half=half,z=[round(z0,3),round(z1,3)],removed=round(v0-vol(ob),4))
rim_log={}
cweb_log=[]
fillet_log=[]
COLUMN_WEB=os.environ.get("C28_COLUMN_WEB","1")=="1"


def c28_column_webs(x,y,o,zp,zc,seat,tilt,zdb,axw,wing,zlo):
    # C28-3 + A1 W: column web x +-0.30 from the pivot to seat-0.55 on the bed side (offset 0..1.005), replacing the C27 truck
    # web and piston gusset; brace web (C27, above the door bottom); wing slot fill (C27). Support strips (W3(3)) x +-0.30 from
    # the column face (1.005) to the bed plane (2.155), only in the registered z windows below the door bottom, >= 0.30 in
    # plane from every bed tyre (keep-out r 1.955).
    d=lambda dd:y+o*dd
    out=[]
    if COLUMN_WEB:
        out.append(("Column web",box("Column web",x-.30,x+.30,*sorted((d(0),d(1.005))),zp,seat-.55)))
        hw_=CWEB_HALF if wing else CWEB_HALF_BODY
        if hw_>.30 and (wing or CWEB_BODY):
            # C28 D-3 W-1/W-2 (D-3a S2(2) on bodies): column web widened to x +-CWEB_HALF over z (zp+0.70)..(zc+0.70), same
            # offsets 0..1.005; rim keep-out / spine cone applied as to the ruled column web (named "Column web").
            out.append(("Column web",box("Column web wide",x-hw_,x+hw_,*sorted((d(0),d(1.005))),zp+.70,zc+.70)))
            cweb_log.append([round(x,3),round(y,3),hw_,round(zp+.70,3),round(zc+.70,3)])
    for z0,z1 in STRIPS["Wing" if wing else "Body"]:
        st=box("Support strip",x-.30,x+.30,*sorted((d(1.005),d(2.155))),z0,min(z1,zdb+.01))
        for c in axw:
            boolean(st,cylinder("Strip keep-out",(c.x,d(.9),c.z),(c.x,d(2.3),c.z),GEAR_R+RIM_GAP,96),'DIFFERENCE')
        out.append(("Support strip",st))
        strip_log.append([round(x,3),round(y,3),z0,min(z1,zdb)])
    Av=Vector((x-.25,zlo)); Bp=Vector((x-1.25,seat-.45)); n=Vector((-(Bp-Av).y,(Bp-Av).x)).normalized()
    bw=panel("Brace web",[tuple(p) for p in (Av+.25*n,Bp+.25*n,Bp-.25*n,Av-.25*n)],*sorted((d(.30),d(1.30))))
    boolean(bw,box("Brace web clip",x-3,x+1,*sorted((d(0),d(3))),zlo-1,seat-.55),'INTERSECT')
    out.append(("Brace web",bw))
    if wing:
        out.append(("Slot fill",panel("Slot fill",[(x-1.13,5.55),(x-.80,5.55),(x-.80,6.55),(x-.87,6.55)],
                                      *sorted((d(1.40),d(2.155))))))
    return out


# W3(3) strip windows (aircraft z) per family; G-AB4f counts their front-view exposure.
STRIPS=json.loads(os.environ.get("C28_STRIPS",'{"Wing":[[2.55,4.61]],"Body":[[1.0,3.65]]}'))   # D-3a S2(4): S2(1) [1.0,2.46] and S2(2)/(3) failed G-R4 (run22/23); bar restored, disclosed
strip_log=[]
# C28 D-3 N-1 / D-3a S1(1): all nose strut strips, the torque strip and the join box deleted; the nose bed-side faces print on
# the one nose support (proof.py). The run21 strips/fins never return.
NOSE_STRIPS=json.loads(os.environ.get("C28_NOSE_STRIPS","[]"))
NOSE_TQ_STRIP=os.environ.get("C28_NOSE_TQ_STRIP","0")=="1"
NOSE_KEEL=os.environ.get("C28_NOSE_KEEL","1")=="1"   # D-3a S1(4): hidden 45 deg bed-side keels (piston block, strut/web junction)
NOSE_PILLAR=os.environ.get("C28_NOSE_PILLAR","1")=="1"   # D-3a S1(5): bed-side pillar under the piston block (z 2.70-3.05)
NOSE_YMAX=float(os.environ.get("C28_NOSE_YMAX",".95"))   # D-3a S1 G-NY: printed nose geometry inside the port envelope
CWEB_HALF=float(os.environ.get("C28_CWEB_HALF",".55"))   # D-3 W-1 (W-2: 0.70)
CWEB_BODY=os.environ.get("C28_CWEB_BODY","0")=="1"       # D-3a S2(2)
CWEB_HALF_BODY=float(os.environ.get("C28_CWEB_HALF_BODY",".55"))
CWEB_LAND=float(os.environ.get("C28_CWEB_LAND","1.55"))   # D-3 W-3 (run25 best: W-1 0.55 + W-3; W-2 0.70 worse, run26)
BEAM_FILLET=float(os.environ.get("C28_BEAM_FILLET",".35"))  # D-3 B-1
NOSE_BLOCK_BED=os.environ.get("C28_NOSE_BLOCK_BED","1")=="1"
PAD_FLARE=float(os.environ.get("C28_PAD_FLARE","1.595"))
AB4F_CAP=float(os.environ.get("C28_AB4F_CAP","2.0"))   # D-3a S2(4) / D-1 last step, bodies only (asserted per unit in the D-3 block)


NOSE_ZW=7.077      # nose web top = host_lo 7.177 - 0.10 (D-5.3 F1: 7.111 measured 0.0897 from the host in G-K2 run28)
NOSE_CH=.45        # F1 shoulder bed-side chamfer (M1 change, disclosed)
NOSE_HUB_R_BED=.40 # Ø0.80 bed-face hub recess (pre-ruled hub reduction; Ø1.10 chains a 1.20 bridge)


def nose_v2_webs(x,zp,seat,tz,zdb=None):
    # C28 A1 W1: no web reaches the bed plane (y 1.87) below the aft-door bottom zdb; torque and brace webs stay within
    # |y| <= 1.005; the column between the tyre top and zdb is carried by W3(3) x +-0.30 pillars (NOSE_STRIPS windows).
    R=1.87
    out=[]
    zw0=max(STRUT_WEB_Z,zdb or 0.)
    hx=[(x-.30,.70),(x+.30,.70),(x+1.58,1.22),(x+.93,R),(x-.93,R),(x-1.58,1.22)]
    out.append(("Nose web",loft("Nose web",[[(a,b,z) for a,b in hx] for z in (zw0,NOSE_ZW)])))
    for z0,z1 in NOSE_STRIPS:
        out.append(("Support strip",box("Support strip",x-.30,x+.30,.60,R,z0,z1)))
        strip_log.append([round(x,3),0.,z0,z1])
    if NOSE_TQ_STRIP:
        # C28 D-2 3 / D-1 4(c): x 0.60 strip under the torque web's bed face (y 1.005, printed over air at Z 1.0), centred
        # aft of the strut (x-1.0..x-0.4), z 3.30-4.10; exposed in the front view only where no other strip is (G-AB4f).
        out.append(("Support strip",box("Support strip",x-1.0,x-.40,.95,R,3.30,4.10)))
        strip_log.append([round(x-.70,3),0.,3.30,4.10])
        # C28 run21: the x-.40..x-.30 gap (0.135 after elephant-foot) left the first strip's first layer unprinted (Z 0.32
        # island, bond 0); join the torque strip and the first strip into one bed island over z 3.30-3.80.
        out.append(("Support strip",box("Support strip",x-.45,x-.25,.95,R,3.30,3.80)))
    zb=zp+1.005
    tw=panel("Torque web",[(x-.3,4.45),(x-1.3,4.45-.382*(4.45-zb)),(x-1.3,4.45-.5*(4.45-zb)),(x-.3,zb)],.35,1.005)
    clip=cylinder("Torque clip",(x,0,zp),(x,2.2,zp),1.60,64)
    union(clip,box("Torque clip",x-3,x+3,0,2.2,3.15,9))
    boolean(tw,clip,'INTERSECT')
    if NOSE_YMAX<1.005:
        boolean(tw,box("Nose y clip",x-3,x+3,NOSE_YMAX,3,0,9),'DIFFERENCE')
    out.append(("Torque web",tw))
    Av=Vector((x-.2,5.20)); Bp=Vector((x-1.15,seat-.45)); n=Vector((-(Bp-Av).y,(Bp-Av).x)).normalized()
    bw=panel("Brace web",[tuple(p) for p in (Av+.25*n,Bp+.25*n,Bp-.25*n,Av-.25*n)],0,1.005)
    boolean(bw,box("Brace web clip",x-3,x+1,-1,3,0,NOSE_ZW),'INTERSECT')
    if NOSE_YMAX<1.005:
        boolean(bw,box("Nose y clip",x-3,x+3,NOSE_YMAX,3,0,zw0),'DIFFERENCE')
    out.append(("Brace web",bw))
    if tz is not None:
        gx=span(21.55,23.70,14)
        gus=[(u,tz(u)-1.05) for u in gx]+[(u,tz(u)-.15) for u in reversed(gx)]
        out.append(("Door gusset",panel("Door gusset",gus,-1.05,1.05)))
    out.append(("Brake flare",coaxial("Brake flare",x,zp,[(-.30,.91),(-1.0,1.40)])))
    return out


# C27 D-5.1: proof v2 supported key and shoulder. Units print side-down (bed side +o); print height = reach - o*(y-yc).
# (a) "Seat web" on the bed side under the shoulder bed face: trapezoid in x vs offset (3.16 wide at the shoulder face
#     |dy| 1.22, 1.60 at the bed plane), z STRUT_WEB_Z..zw; zw = min(seat-0.20, host lower skin over the footprint - 0.10,
#     gauge underside over the footprint - 0.10). Residual shoulder strip r = seat - zw (<= 0.30 accepted; above that a 45
#     deg chamfer on the shoulder bed-side edge takes r - 0.30, at most 0.15 into M1 (F1: 0.45)).
# (b) key bed-side wall tapered 45 deg from zk = zw (offset 0.96 - (z - zk)); E' = min(E, zk - seat + 1.50); top-side and
#     x-walls (M2) unchanged; v2 key is a subset of the v1 key. C27_KEY_SUPPORT=v1 rebuilds the published v1 key/shoulder.
KEY_SUPPORT=os.environ.get("C27_KEY_SUPPORT","v2")
key_support_log={}


def key_support(group,x,y,o,seat,E,reach,web_lo=None):
    if KEY_SUPPORT=="v1":
        key_support_log[group]=dict(v="v1",E=round(E,4))
        return (box("Keyed oleo",x-1.03,x+1.03,y-.96,y+.96,seat-.6,seat+E),
                box("Seating shoulder",x-1.58,x+1.58,y-1.22,y+1.22,seat-.67,seat),[],E)
    d=lambda dd:y+o*dd
    # host lower skin beyond the shoulder seat cutter (|dy| > 1.44); inside it the host underside is the seat plane
    sk=[z for z in skin_hits(x,d((1.44+reach)/2),1.58,(reach-1.44)/2,-5,9,7) if z is not None]
    host_lo=min([seat]+sk)
    gauge_lo=seat                               # gauge boss underside on the seat plane (y land |dy| 1.18-1.30)
    zw=min(seat-.20,host_lo-.10,gauge_lo-.10)
    r=seat-zw
    ch=max(0.,r-.30)
    assert ch<=.45+1e-9, (group,r)
    zk=zw
    Ep=min(E,zk-seat+1.50)
    top=.96-(seat+Ep-zk)
    key=xpanel("Keyed oleo",[(d(-.96),seat-.6),(d(.96),seat-.6),(d(.96),zk),(d(top),seat+Ep),(d(-.96),seat+Ep)],
               x-1.03,x+1.03)
    sh=[(d(-1.22),seat-.67),(d(1.22),seat-.67)]+([(d(1.22),seat-ch),(d(1.22-ch),seat)] if ch>0 else [(d(1.22),seat)])+\
       [(d(-1.22),seat)]
    shoulder=xpanel("Seating shoulder",sh,x-1.58,x+1.58)
    ring=[(x-1.57,d(1.10)),(x-1.58,d(1.22)),(x-.80,d(reach)),(x+.80,d(reach)),(x+1.58,d(1.22)),(x+1.57,d(1.10))]
    # C28 A1 W1: the seat web (bed-anchored print support) starts at the door bottom, never below it.
    web=loft("Seat web",[[(a,b,z) for a,b in ring] for z in (max(STRUT_WEB_Z,web_lo or 0.),zw)])
    key_support_log[group]=dict(v="v2",seat=round(seat,4),host_lo=round(host_lo,4),zw=round(zw,4),r=round(r,4),
                                chamfer=round(ch,4),zk=round(zk,4),E=round(E,4),Ep=round(Ep,4),tip_offset=round(top,4),
                                reach=round(reach,4))
    return key,shoulder,[("Seat web",web)],Ep


def nose_aft_doors(x):
    # A2.2: open aft doors as 0.90 slabs at |y| 0.97-1.87, x 22.10-23.90, 0.15 below the live
    # skin, each on one concealed gusset x 21.55-23.20, |y| 0.30-1.05, z tz-1.05..tz-0.15.
    def top(xx):
        return min(z for z in (precut.ray_cast(Vector((xx,s*yy,-5)),Vector((0,0,1)))[0].z
                               for s in (-1,1) for yy in span(.97,1.87,5)))-.15
    xs=span(21.55,23.90,25)
    tops=[top(xx) for xx in xs]
    tz=lambda xx:lerp(list(zip(xs,tops)),xx)
    ring=[(u,tz(u)+v) for u,v in round_rect(22.10,23.90,-1.20,0,.25)]
    gx=span(21.55,23.20,12)
    gus=[(u,tz(u)-1.05) for u in gx]+[(u,tz(u)-.15) for u in reversed(gx)]
    door=None
    for s in (-1,1):
        pnl=panel("Nose aft door",ring,*sorted((s*.97,s*1.87)))
        union(pnl,panel("Door gusset",gus,*sorted((s*.30,s*1.05))))
        if door is None:
            door=pnl
        else:
            union(door,pnl)
    return door,tz


def nose_gear(group,x):
    P=GEAR_POSE["Nose"]
    R,sp,outer=GEAR_R,1.295,1.87
    zp,zc=P["zp"],P["zc"]
    gear_log[group]=dict(x=x,y=0,R=R,ext=P["ext"],zp=zp,flat=GEAR_FLAT,zc=zc,tilt=0.)
    seat=seat_from_skin(x,0)
    D,E=gear_seat(group,x,0,seat)
    brace=cylinder("Drag brace",(x-.2,0,5.20),(x-1.15,0,seat-.45),.60,24)
    boolean(brace,box("Brace clip",x-3,x+1,-1,1,0,seat-.05),'INTERSECT')
    # SR-2 (C27 run4): the gland's bed-side (+y) sliver beyond y 0.85 printed as a floating 0.22 mm2 island one
    # course below the oleo (G-R4, run3 kit and proof). Bed-facing flat at y +0.85 (visible move 0.10).
    gland=cylinder("Gland",(x,0,zc),(x,0,zc+.35),.95,40)
    boolean(gland,box("Gland flat",x-2,x+2,.85,2,zc-1,zc+1),'DIFFERENCE')
    white=[("Keyed oleo",None),
           ("Seating shoulder",None),
           ("Oleo",cylinder("Oleo",(x,0,seat-.4),(x,0,zc),.825,40)),
           ("Gland",gland),
           ("Steering collar",cylinder("Steering collar",(x,0,5.60),(x,0,6.05),.78)),
           ("Drag brace",brace)]
    # Starboard (bed) tyre: bed-face radius 1.58 ramping to 1.655 within 0.075 (A2.4).
    shoulder=[(0,R-.2),(.06,R-.1),(.14,R-.04),(.28,R)]
    bedp=shoulder+[(GEAR_W-.075,R),(GEAR_W,1.58)]
    truck,wheelsets,M,hub_list=build_truck(group,x,0,1,R,sp,outer,(x,),.7,
                                           lambda yy,inner:[(yy-(inner-.46),.66),(yy-inner,1.12)],1.30,False,zp,0.,bedp,
                                           top_recess=False)
    gear_log[group]["axles"]=[[round(x,4),round(zp,4)]]
    # D-5.1: the nose bed plane is the bed-side tyre face (max y of the wheelsets).
    reach=max((ws.matrix_world@v.co).y for ws in wheelsets for v in ws.data.vertices)
    aft,tz=nose_aft_doors(x) if NOSE_AFT_DOORS else (None,None)
    zdb=min(v.co.z for v in aft.data.vertices) if aft else None    # nose "door bottom" = aft-door bottom (A1 W1)
    gear_log[group]["zdb"]=round(zdb,4) if zdb else None
    key,shoulder,seatweb,Ek=key_support(group,x,0.,1,seat,E,reach,zdb)
    if PROOF_V2:
        # D-5 F2 (nose): the 45 deg key taper leaves E' 0.878 < 1.00, so the v1 key stays (painted slicer support under its
        # bed face); F1 shoulder chamfer 0.45 on the bed-side edge; webs/flare/Ø0.80 bed hub per nose_v2_webs().
        remove(key)
        key,Ek=box("Keyed oleo",x-1.03,x+1.03,-.96,.96,seat-.6,seat+E),E
        boolean(shoulder,xpanel("Shoulder chamfer",[(1.22-NOSE_CH,seat+.001),(1.30,seat+.001),(1.30,seat-NOSE_CH-.08),
                                                     (1.221,seat-NOSE_CH-.001)],x-2,x+2),'DIFFERENCE')
        key_support_log[group].update(v="v2-F2",key="v1",Ep=round(E,4),shoulder_chamfer=NOSE_CH,web_top=NOSE_ZW)
    white[0],white[1]=("Keyed oleo",key),("Seating shoulder",shoulder)
    white+=seatweb
    gear_log[group]["Ek"]=round(Ek,4)
    zb=zp+1.005
    web=[(x-.3,4.45),(x-1.3,4.45-.382*(4.45-zb)),(x-1.3,4.45-.5*(4.45-zb)),(x-.3,zb)]
    piston=cylinder("Piston",(x,0,3.40),(x,0,zc+.15),.825,40)
    pblock=xy_block("Piston block",x-.825,x+.825,-.72,.72,zp,3.45,.25)
    # C28 G-AB3: square corners where the block faces the tyre discs (the .25 corner round left a 45 deg V 0-0.25 against
    # the flat inner faces); hidden between the tyres, side and front silhouettes unchanged.
    union(pblock,box("Piston block corners",x-.825,x+.825,-.72,.72,zp,zp+GEAR_R+.05))
    union(pblock,xy_block("Tyre bond",x-.825,x+.825,-.90,.90,zp,zp+1.075,.25))   # C27 2.65 at zp 1.575 (zp-relative)
    if NOSE_BLOCK_BED:
        # C28 D-2 3: the block's bed face (y 0.72) above the tyre bond printed over air (G-R4 Z 1.32, z 2.6-3.2); the bed side
        # of the block is carried at y 0.90 (the tyre-bond plane) up to the block top 3.45 (hidden behind the tyres below
        # z 2.71; front-view exposure y 0.72-0.90 above, counted in G-AB4f).
        union(pblock,box("Piston block bed",x-.825,x+.825,.70,.90,zp+1.0,3.45))
    if NOSE_KEEL:
        # D-3a S1(4): 45 deg bed-side taper under the piston block's lower end (z 2.70-3.10), clipped at y 0.95: each print
        # layer (Z = 1.87 - y) reaches 0.16 lower in z than the one under it. Hugs the tyre (contact, G-AB3).
        kb=xpanel("Keel",[(.95,3.10),(.95,2.95),(.70,2.70),(.70,3.10)],x-.825,x+.825)
        boolean(kb,cylinder("Keel tyre clip",(x,-3,zp),(x,3,zp),GEAR_R,64),'DIFFERENCE')
        union(pblock,kb)
    alloy=[("Piston",piston),("Piston block",pblock),("Torque link",panel("Torque link",web,-.40,.40))]
    if PROOF_V2:
        white+=nose_v2_webs(x,zp,seat,tz,zdb)
        if NOSE_KEEL:
            # strut/web junction keel z 5.20-5.65 under the web start, x +-0.30 (the web's own width), clipped at y 0.95
            white.append(("Keel",xpanel("Keel",[(.95,5.80),(.95,5.65),(.50,5.20),(.50,5.80)],x-.30,x+.30)))
        if NOSE_PILLAR:
            # D-3a S1(5): x +-0.30, y 0.95-1.87, z 2.70-3.05 under the piston block; its inner end is carried 0.07 into the
            # block-bed panel (y 0.88) so the unit stays one body (the y 0.95 face would only touch the keel). The junction
            # pillar (z 5.25-5.60) is not added: no nose S/M run at the junction, and at y >= 0.95 it would float (separate body).
            pl=box("Pillar",x-.30,x+.30,.88,1.87,2.70,3.05)
            # clipped to the bed tyre (C28_PILLAR_CLR 0.001: contact for G-AB3 (< 0.002), no white inside the tread for H4-U)
            boolean(pl,cylinder("Pillar tyre clip",(x,-3,zp),(x,3,zp),GEAR_R+float(os.environ.get("C28_PILLAR_CLR",".001")),256),'DIFFERENCE')
            white.append(("Pillar",pl))
    gear_parts[group]=dict(white=white,alloy=alloy,truck=truck,wheelsets=wheelsets,door=None,aft=aft,M=M,
                           hub_list=hub_list,seat=seat,D=D,E=E,zp=zp,zc=zc,x=x,y=0,o=1,kind="Nose",tz=tz,tilt=0.,
                           axw=[Vector((x,0,zp))],zdb=zdb)
    gear_feature(group,"Strut",1,rows_between(-.80,.80),
                 lambda yy:([(x,z) for z in span(zc+.10,seat-.70,5)],[(x-.9,zc),(x+.9,zc),(x+.9,seat-.6),(x-.9,seat-.6)]),
                 ((x,zc),(x,seat-.6)),"round",0.,member="vertical",r=.825,c=[x,0])
    gear_feature(group,"Piston block",1,rows_between(-.70,.70),
                 lambda yy:([(x,z) for z in span(zp+.80,3.40,4)],[(x-.9,zp+.7),(x+.9,zp+.7),(x+.9,3.45),(x-.9,3.45)]),
                 ((x,zp+.7),(x,3.45)),"prismatic",0.,member="vertical",r=.825,c=[x,0])
    for s,side in ((1,"bed"),(-1,"top")):
        gear_feature(group,f"Axle root {side}",1,[s*d for d in rows_between(.74,.88)],
                     lambda yy:([(x,zp)],[(x-.85,zp-.75),(x+.85,zp-.75),(x+.85,zp+.75),(x-.85,zp+.75)]),
                     None,"transverse",0.,member="transverse",r=.70,c=[x,zp])
    if NOSE_AFT_DOORS:
        for s,side in ((1,"starboard"),(-1,"port")):
            gear_feature(group,f"Door gusset {side}",1,[s*d for d in rows_between(.32,1.03)],
                         lambda yy:([(xx,tz(xx)-.60) for xx in span(21.9,23.0,4)],[(21.5,tz(21.55)-1.10),(23.25,tz(23.2)-1.10),(23.25,tz(23.2)-.10),(21.5,tz(21.55)-.10)]),
                         None,"prismatic",0.,member="window",windows=[[21.55,22.76],[22.10,23.20]])


# ---- C29 B9 gear (FINAL B9): one continuous post, beam, axles, tyres, hubs, keyed shoulder; everything else deleted
# (c28 column webs, nose aft doors, key-support seat webs, braces, links, gear doors, piston seam/gland step, brake cones and
# collars). Main: post round Ø1.85 above the tyre zone, stadium 1.50 (Y) x 2.10 (X) from the beam up to z_t + 0.20 (z_t =
# highest tyre point within the post X footprint +-0.30), 0.75 blend. Nose: stadium 1.10 x 1.95 from the axle to z_axle + 1.85,
# blend to Ø1.75 by z_axle + 2.60. Beam 1.50 (Z) x 1.40 (Y) with round ends on the axles; axles Ø1.50; tyres Ø3.31 x 1.15;
# dual 3.163 / 2.588; tandem 4.17; R0.45 fillets in X-Z only (lateral half-width 0.75 main / 0.55 nose).
GEAR_C29=os.environ.get("C29_GEAR","c29")=="c29"
C29_STAD={"main":(float(os.environ.get("C29_STAD_X","2.10")),1.50),"nose":(float(os.environ.get("C29_NSTAD_X","1.95")),1.10)}
C29_ROUND={"main":1.85,"nose":1.75}
C29_FIL=.45
K1_ACUTE_OMIT=os.environ.get("C29_K1","1")=="1"
C29_DUAL={"main":3.163,"nose":2.588}
C29_AXLE_R=.75
gear29_log={}
beam29={}


def _rr_ring(cx,cy,z,hx,hy,rr,n=64):
    # rounded rectangle (corner radius rr) sampled by polar rays from the centre: same n for every ring (loft-safe)
    ax,ay=hx-rr,hy-rr
    def sd(px,py):
        qx,qy=abs(px)-ax,abs(py)-ay
        return math.hypot(max(qx,0),max(qy,0))+min(max(qx,qy),0)-rr
    pts=[]
    for i in range(n):
        f=math.tau*i/n
        c,s_=math.cos(f),math.sin(f)
        lo,hi=0.,hx+hy
        for _ in range(40):
            m=(lo+hi)/2
            if sd(m*c,m*s_)<0: lo=m
            else: hi=m
        pts.append((cx+lo*c,cy+lo*s_,z))
    return pts


def post29(name,x,y,z0,zs,zb,ztop,stad,rnd):
    # stadium (hx, hy, rr=hy) from z0 to zs, smoothstep blend to the circle r by zb, circle to ztop
    (sx,sy),r=(stad[0]/2,stad[1]/2),rnd/2
    rings=[_rr_ring(x,y,z0,sx,sy,sy),_rr_ring(x,y,zs,sx,sy,sy)]
    for k in range(1,9):
        t=k/8; w=t*t*(3-2*t)
        hx,hy=sx+(r-sx)*w,sy+(r-sy)*w
        rings.append(_rr_ring(x,y,zs+(zb-zs)*t,hx,hy,min(hx,hy)))
    rings.append(_rr_ring(x,y,ztop,r,r,r))
    return loft(name,rings)


def fillet29(name,C,u,v,R,y0,y1,n=12):
    # concave X-Z fillet at corner C between rays u and v (unit 2D), extruded y0..y1
    C,u,v=Vector(C),Vector(u).normalized(),Vector(v).normalized()
    th=math.acos(max(-1,min(1,u.dot(v))))
    t=R/math.tan(th/2)
    b=(u+v).normalized()
    O=C+b*(R/math.sin(th/2))
    P1,P2=C+u*t,C+v*t
    a1,a2=math.atan2(*(P1-O).yx),math.atan2(*(P2-O).yx)
    da=(a2-a1+math.pi)%math.tau-math.pi
    arc=[(O.x+R*math.cos(a1+da*k/n),O.y+R*math.sin(a1+da*k/n)) for k in range(n+1)]
    pts=[(C.x,C.y)]+arc
    # keep counter-clockwise order for panel()
    ar=sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts)))
    if ar<0: pts=pts[::-1]
    return panel(name,pts,y0,y1),dict(C=[round(C.x,4),round(C.y,4)],theta=round(math.degrees(th),2),tangent=round(t,4))


def truck29(group,x,y,o,sp,axles,zp,tilt,bed_profile,down_face,beam,top_recess):
    R=GEAR_R
    inner=sp-GEAR_W/2
    outer=sp+GEAR_W/2
    M=Matrix.Translation((x,0,zp))@rotation("Y",tilt)@Matrix.Translation((-x,0,-zp))
    plain,downward=tire_profiles(R,GEAR_W,down_face)
    parts=[]
    if beam:
        a0,a1=axles[0],axles[-1]
        ring=[(a1+C29_AXLE_R*math.cos(f),zp+C29_AXLE_R*math.sin(f)) for f in (-math.pi/2+math.pi*k/24 for k in range(25))]+\
             [(a0+C29_AXLE_R*math.cos(f),zp+C29_AXLE_R*math.sin(f)) for f in (math.pi/2+math.pi*k/24 for k in range(25))]
        parts.append(panel("Bogie beam",ring,y-.70,y+.70))
        br=clone(parts[-1]); br.data.transform(M); br.data.update(); beam29[group]=br
    wheelsets=[]
    for ax in axles:
        parts.append(cylinder("Axle",(ax,y-inner-.01,zp),(ax,y+inner+.01,zp),C29_AXLE_R,48))
        ws=wheel("Tire",ax,y+o*sp,o,zp,bed_profile or plain)
        union(ws,wheel("Tire",ax,y-o*sp,-o,zp,downward))
        wheelsets.append((ax,ws))
    truck=parts[0]
    for p_ in parts[1:]:
        union(truck,p_)
    hub_list=[]
    for ax,ws in wheelsets:
        for s_ in (-1,1):
            face=y+s_*outer
            kind="bed" if s_==o else "top"
            rec=HUB_REC[kind] if (kind=="bed" or top_recess) else 0.
            union(truck,partition(ws,cylinder("Hub core",(ax,y+s_*(inner-.05),zp),(ax,face+s_*.2,zp),HUB_R,48)))
            hub_list.append((ax,face,s_,kind,rec))
    for ax,face,s_,kind,rec in hub_list:
        if rec>0:
            cut=cylinder("Hub recess",(ax,face-s_*rec,zp),(ax,face+s_*.3,zp),HUB_R,48)
            boolean(truck,cut,'DIFFERENCE',True)
            for _,ws in wheelsets:
                boolean(ws,cut,'DIFFERENCE',True)
            remove(cut)
    for ob in [truck]+[ws for _,ws in wheelsets]:
        ob.data.transform(M); ob.data.update()
    posed=[]
    for ax,face,s_,kind,rec in hub_list:
        c=M@Vector((ax,0,zp))
        hubs.append([group,round(c.x,4),round(face-s_*rec,4),round(c.z,4),s_,kind,HUB_R,rec])
        posed.append((round(c.x,4),face,s_,kind,rec,round(c.z,4)))
    return truck,[ws for _,ws in wheelsets],M,posed


def _z_t(axw,x,hx):
    # highest tyre point (circle r GEAR_R about each posed axle) within x +- hx
    best=-9.
    for c in axw:
        dx=max(0.,abs(c.x-x)-hx)
        if dx<GEAR_R:
            best=max(best,c.z+math.sqrt(GEAR_R**2-dx**2))
    return best


def gear29(group,x,y,kind):
    nose=kind=="Nose"
    fam="nose" if nose else "main"
    o=1 if y>=0 else -1
    P=GEAR_POSE[kind]
    zp,zc,tilt=P["zp"],P["zc"],P["tilt"]
    sp=C29_DUAL[fam]/2
    gear_log[group]=dict(x=x,y=y,R=GEAR_R,ext=P["ext"],zp=zp,flat=GEAR_FLAT,zc=zc,tilt=tilt)
    seat=R33.SEAT if C33 and kind=="Wing" else seat_from_skin(x,y)
    D,E=gear_seat(group,x,y,seat)
    outer=sp+GEAR_W/2
    if nose:
        shoulder_p=[(0,GEAR_R-.2),(.06,GEAR_R-.1),(.14,GEAR_R-.04),(.28,GEAR_R)]
        bedp=shoulder_p+[(GEAR_W-.075,GEAR_R),(GEAR_W,1.58)]
        axles=(x,)
        truck,wheelsets,M,hub_list=truck29(group,x,y,o,sp,axles,zp,0.,bedp,1.12,False,False)
        key,shoulder,_web,Ek=key_support(group,x,y,o,seat,E,outer,None)
        remove(key)
        for w_ in _web: remove(w_[1])
        key,Ek=box("Keyed oleo",x-1.03,x+1.03,-.96,.96,seat-.6,seat+E),E
        boolean(shoulder,xpanel("Shoulder chamfer",[(1.22-NOSE_CH,seat+.001),(1.30,seat+.001),(1.30,seat-NOSE_CH-.08),
                                                     (1.221,seat-NOSE_CH-.001)],x-2,x+2),'DIFFERENCE')
        key_support_log[group].update(v="c29-nose",key="v1",Ep=round(E,4),shoulder_chamfer=NOSE_CH)
        axw=[Vector((x,0,zp))]
        z0,zs,zb=zp,zp+1.85,zp+2.60
        zt=None
    else:
        axles=(x-GEAR_HALF_BASE,x+GEAR_HALF_BASE)
        truck,wheelsets,M,hub_list=truck29(group,x,y,o,sp,axles,zp,tilt,None,1.25,True,True)
        key,shoulder,_web,Ek=key_support(group,x,y,o,seat,E,outer,None)
        for w_ in _web: remove(w_[1])
        axw=[M@Vector((ax,0,zp)) for ax in axles]
        zt=_z_t(axw,x,C29_STAD[fam][0]/2+.30)
        z0,zs,zb=zp-3.,zt+.20,zt+.95
    ztop=seat-.40
    post=post29("Post",x,y,z0,zs,zb,ztop,C29_STAD[fam],C29_ROUND[fam])
    hw=.75 if not nose else .55
    fil=[];flog=[]
    if not nose:
        # post ends on the beam centre plane (posed truck frame)
        cut=box("Post foot",x-6,x+6,y-3,y+3,zp-10,zp); cut.data.transform(M); cut.data.update()
        boolean(post,cut,'DIFFERENCE')
        A_,B_=M@Vector((x-3,0,zp+C29_AXLE_R)),M@Vector((x+3,0,zp+C29_AXLE_R))
        dv=Vector((B_.x-A_.x,B_.z-A_.z)).normalized()
        for sx in (-1,1):
            xs=x+sx*C29_STAD[fam][0]/2
            zc_=A_.z+(xs-A_.x)*(B_.z-A_.z)/(B_.x-A_.x)
            f_,lg=fillet29("Post fillet",(xs,zc_),(0,1),dv*sx,C29_FIL,y-hw,y+hw)
            # FINAL-K K1: no post/beam fill in the acute forward corner of the 53 deg wing-gear beam (37 deg corner made the
            # 2.85 mm horn above the beam); obtuse sides and the body gear 83/97 deg fillets unchanged (K1 list).
            if K1_ACUTE_OMIT and lg["theta"]<90 and kind=="Wing":
                remove(f_); flog.append(dict(where="beam",side=sx,omitted="acute",**lg)); continue
            fil.append(f_); flog.append(dict(where="beam",side=sx,**lg))
    rr=C29_ROUND[fam]/2
    for sx in (-1,1):
        f_,lg=fillet29("Post fillet",(x+sx*rr,seat-.67),(0,-1),(sx,0),C29_FIL,y-hw,y+hw)
        fil.append(f_); flog.append(dict(where="shoulder",side=sx,**lg))
    white=[("Keyed oleo",key),("Seating shoulder",shoulder),("Post",post)]+[("Post fillet",f_) for f_ in fil]
    gear29_log[group]=dict(fam=fam,seat=round(seat,4),z_t=None if zt is None else round(zt,4),stad_top=round(zs,4),
                           round_from=round(zb,4),post_top=round(ztop,4),fillets=flog,dual=C29_DUAL[fam],
                           stadium=C29_STAD[fam],round=C29_ROUND[fam],
                           support_h_round=round(outer-rr,4),support_h_stadium=round(outer-C29_STAD[fam][1]/2,4))
    gear_log[group]["axles"]=[[round(v.x,4),round(v.z,4)] for v in axw]
    gear_log[group]["Ek"]=round(Ek,4)
    gear_parts[group]=dict(white=white,alloy=[],truck=truck,wheelsets=wheelsets,door=None,aft=None,M=M,hub_list=hub_list,
                           seat=seat,D=D,E=E,zp=zp,zc=zc,x=x,y=y,o=o,kind=kind,dt=None,zdb=None,axw=axw,tilt=tilt,
                           fillets=fil,post=post)
    gear_feature(group,"Post",1,rows_between(y-o*C29_STAD[fam][1]/2,y+o*C29_STAD[fam][1]/2),
                 lambda yy:([(x,z) for z in span(zs-.6,ztop-.3,5)],[(x-1.1,zs-.7),(x+1.1,zs-.7),(x+1.1,ztop-.2),(x-1.1,ztop-.2)]),
                 ((x,zs-.7),(x,ztop-.2)),"round",y,member="vertical",r=rr,c=[x,y])
    if not nose:
        P2=lambda u,v:(lambda q:(round(q.x,4),round(q.z,4)))(M@Vector((u,0,v)))
        gear_feature(group,"Beam",1,rows_between(y-.60,y+.60),
                     lambda yy:([P2(xx,zp) for xx in span(x-1.9,x+1.9,7)],[P2(x-2.8,zp-.75),P2(x+2.8,zp-.75),P2(x+2.8,zp+.75),P2(x-2.8,zp+.75)]),
                     (P2(x-2.8,zp),P2(x+2.8,zp)),"prismatic",y,member="horizontal",r=.75,c=[x,y],tilt=tilt)
    inner=sp-GEAR_W/2
    for k,c in enumerate(axw):
        for s_,side in ((o,"bed"),(-o,"top")):
            gear_feature(group,f"Axle {k} {side}",1,[y+s_*d for d in rows_between(max(0.,inner-.40),inner-.02)],
                         lambda yy,c=c:([(c.x,c.z)],[(c.x-.8,c.z-.8),(c.x+.8,c.z-.8),(c.x+.8,c.z+.8),(c.x-.8,c.z+.8)]),
                         None,"transverse",y,member="transverse",r=C29_AXLE_R,c=[round(c.x,4),round(c.z,4)])


if GEAR_C29:
    NOSE_AFT_DOORS=False
    gear29("Gear_Nose",GEAR_X["Nose"],0,"Nose")      # int 0 as the C21 joint record (G-R8 byte identity)
    for sign,side in ((-1,"L"),(1,"R")):
        gear29("Gear_"+side+"_Wing",GEAR_X["Wing"],sign*15.567,"Wing")
        gear29("Gear_"+side+"_Body",GEAR_X["Body"],sign*5.435,"Body")
    print("C29 B9 gear: "+json.dumps({g:{k:v for k,v in r.items() if k!="fillets"} for g,r in gear29_log.items()}))
    # ---- G-GEAR-CLEAR (STL part, CAD before the colour split): min 3D clearance white post + beam + fillets (axle and hub
    # cores excluded) to the black tyres >= 0.22 main / 0.15 nose. Surface samples every <= 0.03 both ways; a sample inside
    # the other solid counts 0. Control (must fail): round Ø1.85 / Ø1.75 post with isotropic R0.45 fillets (|y| <= r + 0.45).
    import numpy as _np29
    def _samples29(ob,step=.03):
        me=ob.data; me.calc_loop_triangles()
        V=_np29.array([ob.matrix_world@v.co for v in me.vertices])
        out=[]
        for t_ in me.loop_triangles:
            a,b,c=(V[i] for i in t_.vertices)
            n=max(1,int(math.ceil(max(_np29.linalg.norm(b-a),_np29.linalg.norm(c-a),_np29.linalg.norm(c-b))/step)))
            for i in range(n+1):
                for j in range(n+1-i):
                    out.append(a+(b-a)*i/n+(c-a)*j/n)
        return out
    def _clear29(A_obs,B_obs,box_=None):
        best=9.
        for A_ in A_obs:
            pts=_samples29(A_)
            if box_ is not None:
                lo,hi=box_
                pts=[p_ for p_ in pts if all(lo[k]-.6<=p_[k]<=hi[k]+.6 for k in range(3))]
            for B_ in B_obs:
                tB=tree(B_)
                for p_ in pts:
                    h=tB.find_nearest(Vector(p_))
                    if h[0] is None: continue
                    d_=(Vector(p_)-h[0]).length
                    if d_<best:
                        best=0. if _inside29(tB,Vector(p_)) else d_
        return best
    def _inside29(tB,p_):
        # ray parity along a skew direction (the nearest-face normal sign is wrong near edges and vertices)
        dr=Vector((.5773,.6123,.5402)).normalized(); n_=0; q=p_.copy()
        for _ in range(200):
            h=tB.ray_cast(q,dr)
            if h[0] is None: break
            n_+=1; q=h[0]+dr*1e-5
        return n_%2==1
    def _bb(obs):
        V=_np29.array([ob.matrix_world@v.co for ob in obs for v in ob.data.vertices])
        return V.min(0),V.max(0)
    clr={};clr_c={}
    for g,G in gear_parts.items():
        W_=[G["post"]]+G["fillets"]+([beam29[g]] if g in beam29 else [])
        bb=_bb(G["wheelsets"])
        clr[g]=min(_clear29(W_,G["wheelsets"],bb),_clear29(G["wheelsets"],W_,_bb(W_)))
    for g in ("Gear_R_Wing","Gear_R_Body","Gear_Nose"):
        G=gear_parts[g]; r_=C29_ROUND[gear29_log[g]["fam"]]/2
        lg=gear29_log[g]
        z0_=G["zp"]-3 if g!="Gear_Nose" else G["zp"]
        rp=cylinder("Round post control",(G["x"],G["y"],z0_),(G["x"],G["y"],lg["post_top"]),r_,64)
        if g!="Gear_Nose":
            cut=box("Post foot",G["x"]-6,G["x"]+6,G["y"]-3,G["y"]+3,G["zp"]-10,G["zp"]); cut.data.transform(G["M"]); cut.data.update()
            boolean(rp,cut,'DIFFERENCE')
        iso=[]
        for f_ in lg["fillets"]:
            C_=f_["C"]; th=math.radians(f_["theta"]); t_=f_["tangent"]
            iso.append(box("Iso fillet control",min(C_[0],C_[0]+f_["side"]*t_),max(C_[0],C_[0]+f_["side"]*t_),
                           G["y"]-r_-C29_FIL,G["y"]+r_+C29_FIL,C_[1]-(t_ if f_["where"]=="shoulder" else 0),C_[1]+(0 if f_["where"]=="shoulder" else t_)))
        clr_c[g]=_clear29([rp]+iso,G["wheelsets"],_bb(G["wheelsets"]))
        for o_ in [rp]+iso: remove(o_)
    lim=lambda g:.15 if g=="Gear_Nose" else .22
    print("G-GEAR-CLEAR (STL/CAD) white post+beam+fillets to tyres: "+", ".join(f"{g[5:]} {v:.3f}" for g,v in clr.items())+
          " (>= 0.22 main / 0.15 nose); control round post + isotropic fillets: "+", ".join(f"{g[5:]} {v:.3f}" for g,v in clr_c.items())+
          " -> "+("fails" if all(v<lim(g) for g,v in clr_c.items()) else "PASS (control broken)"))
    assert all(v>=lim(g) for g,v in clr.items()) and all(v<lim(g) for g,v in clr_c.items()), (clr,clr_c)
    print("NEGATIVE CONTROL OK: G-GEAR-CLEAR round-post controls fail")
    gear_log["_c29"]=dict(clear={g:round(v,4) for g,v in clr.items()},clear_control={g:round(v,4) for g,v in clr_c.items()},units=gear29_log)
    for o_ in beam29.values(): remove(o_)
else:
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


_RAYS3=[Vector(v).normalized() for v in ((.123,.456,.881),(-.537,.211,-.817),(.771,-.389,.243))]


def inside3(p,t):
    # Ray parity, majority of three rays (robust to edge grazes).
    def odd(ray):
        q,n=p.copy(),0
        while (h:=t.ray_cast(q,ray)[0]) is not None:
            n+=1
            q=h+ray*1e-5
        return n%2
    return sum(odd(r) for r in _RAYS3)>=2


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


def _tyre_split(ws,y):
    loc=[v.co.copy() for v in ws.data.vertices]
    return [[p for p in loc if (p.y-y)*s>0] for s in (-1,1)]


def mesh_volume(ob):
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    v=bm.calc_volume(signed=False)
    bm.free()
    return v


# ---- C28 stance, clearance and exposure gates (C28-1d, A1 P/W/V), on the posed CAD bodies before the colour union ----
import numpy as _np
ab_rep={}
def _tyres(G):
    out=[]
    for ws in G["wheelsets"]:
        V=_np.array([v.co[:] for v in ws.data.vertices])
        for s_ in (-1,1):
            m=(V[:,1]-G["y"])*s_>0
            out.append((s_,V[m]))
    return out
def _circle(P):
    # least squares circle in (x,z) on the tread vertices (r > 1.5 from the provisional centre)
    c=P[:,[0,2]].mean(0)
    for _ in range(3):
        r=_np.hypot(*(P[:,[0,2]]-c).T)
        Q=P[r>r.max()-.12][:,[0,2]]
        A=_np.c_[2*Q,_np.ones(len(Q))]
        sol=_np.linalg.lstsq(A,(Q**2).sum(1),rcond=None)[0]
        c=sol[:2]
    return c,math.sqrt(sol[2]+c@c)
for group,G in gear_parts.items():
    ty=_tyres(G)
    fits=[]
    for s_,P in ty:
        c,r=_circle(P)
        fits.append(dict(s=s_,c=c,r=r,y=float(P[:,1].mean()),w=float(P[:,1].max()-P[:,1].min())))
    axs=sorted({round(f["c"][0],1) for f in fits})
    pairs=[[f for f in fits if round(f["c"][0],1)==a] for a in axs]
    pair_err=max(max(abs(p[0]["c"][0]-p[1]["c"][0]),abs(p[0]["c"][1]-p[1]["c"][1])) for p in pairs)
    cen=[_np.mean([f["c"] for f in p],0) for p in pairs]
    tilt=math.degrees(math.atan2(cen[0][1]-cen[1][1],cen[1][0]-cen[0][0])) if len(cen)==2 else 0.
    zpr=float(_np.mean([c_[1] for c_ in cen]))
    gl=[ob for nm,ob in G["white"] if nm=="Gland"]
    zc_r=min(v.co.z for v in gl[0].data.vertices) if gl else G["zc"]   # C29: no gland step; pose zc
    # AB5: mid-tread radius, 72 rays in the mid-width plane of every tyre
    rr=[]
    for f,(s_,P) in zip(fits,ty):
        best=[]
        own=min(G["wheelsets"],key=lambda w:Vector((f["c"][0]-sum(v.co.x for v in w.data.vertices)/len(w.data.vertices),0,f["c"][1]-sum(v.co.z for v in w.data.vertices)/len(w.data.vertices))).length)
        for w in (own,):
            tw=tree(w)
            for k in range(72):
                a=math.tau*k/72
                dvec=Vector((math.cos(a),0,math.sin(a)))
                o_=Vector((f["c"][0],f["y"],f["c"][1]))+dvec*3
                h=tw.ray_cast(o_,-dvec,3)
                if h[0] is not None and abs(h[0].y-f["y"])<.05:
                    best.append(3-h[3])
        rr.append((min(best),max(best)))
    ab_rep[group]=dict(tilt=tilt,pair_err=pair_err,zp=zpr,zc=zc_r,ext=zc_r-zpr,r=(min(a for a,_ in rr),max(b for _,b in rr)),
                       w=(min(f["w"] for f in fits),max(f["w"] for f in fits)),n=len(fits),cen=[c_.tolist() for c_ in cen])
mains_=[g for g in gear_parts if g!="Gear_Nose"]
TGT={"Wing":53.,"Body":7.,"Nose":0.}
EXT_T={"Wing":GEAR_POSE["Wing"]["zc"]-GEAR_POSE["Wing"]["zp"],"Body":GEAR_POSE["Body"]["zc"]-GEAR_POSE["Body"]["zp"],"Nose":3.295}
fam=lambda g:gear_parts[g]["kind"]
ok_ab1=lambda tl:all(abs(tl[g]-TGT[fam(g)])<=1.0 for g in tl)
tl={g:r["tilt"] for g,r in ab_rep.items()}
def _tilt_shift(g,k,dz):
    c=[list(v) for v in ab_rep[g]["cen"]]; c[k][1]+=dz
    return math.degrees(math.atan2(c[0][1]-c[1][1],c[1][0]-c[0][0]))
c1=dict(c27={g:0. for g in tl},reversed={g:-v for g,v in tl.items()},c21={g:{"Wing":50.,"Body":9.,"Nose":0.}[fam(g)] for g in tl},
        wing_axle={**tl,"Gear_R_Wing":_tilt_shift("Gear_R_Wing",0,.40)},body_axle={**tl,"Gear_R_Body":_tilt_shift("Gear_R_Body",0,.40)})
print("G-AB1 tilt from fitted tyre circles: "+", ".join(f"{g[5:]} {v:.3f}" for g,v in tl.items())+" (53/7/0 +-1.0); paired axle centres max "
      f"{max(r['pair_err'] for r in ab_rep.values()):.4f} (<=0.05); controls "+", ".join(f"{k} {'pass' if ok_ab1(v) else 'fails'}" for k,v in c1.items())+
      f" (wing +0.40 {c1['wing_axle']['Gear_R_Wing']:.1f} deg, body +0.40 {c1['body_axle']['Gear_R_Body']:.1f} deg)")
assert ok_ab1(tl) and max(r["pair_err"] for r in ab_rep.values())<=.05 and not any(ok_ab1(v) for v in c1.values())
ext={g:r["ext"] for g,r in ab_rep.items()}
ok_ab2=lambda e:all(abs(e[g]-EXT_T[fam(g)])<=.05 for g in e)
c2=dict(c27={g:{"Wing":1.625,"Body":1.475,"Nose":2.775}[fam(g)] for g in ext},c21={g:{"Wing":2.095,"Body":1.945,"Nose":3.195}[fam(g)] for g in ext})
print("G-AB2 extension zc-zp (gland CAD - fitted axle/pivot): "+", ".join(f"{g[5:]} {v:.3f}" for g,v in ext.items())+
      f" (wing {EXT_T['Wing']:.3f} / body {EXT_T['Body']:.3f} / nose 3.295 +-0.05); controls C27 {'pass' if ok_ab2(c2['c27']) else 'fails'}, C21 {'pass' if ok_ab2(c2['c21']) else 'fails'}")
assert ok_ab2(ext) and not ok_ab2(c2["c27"]) and not ok_ab2(c2["c21"])
ok_ab5=lambda r,w:1.645<=r[0] and r[1]<=1.665 and abs(w[0]-1.15)<=.03 and abs(w[1]-1.15)<=.03
print("G-AB5 round tyres, mid-tread r min..max / W: "+", ".join(f"{g[5:]} {r['r'][0]:.4f}..{r['r'][1]:.4f} / {r['w'][0]:.3f}-{r['w'][1]:.3f}" for g,r in ab_rep.items())+
      f" (r 1.645-1.665, W 1.15+-0.03, 18 tyres: {sum(r['n'] for r in ab_rep.values())}); control C27 flat 0.08 -> r min 1.575 {'pass' if ok_ab5((1.575,1.655),(1.15,1.15)) else 'fails'}")
assert sum(r["n"] for r in ab_rep.values())==18 and all(ok_ab5(r["r"],r["w"]) for r in ab_rep.values()) and not ok_ab5((1.575,1.655),(1.15,1.15))

if GEAR_C29:
    print('G-AB3/AB4/AB4f/AB4b/NY/BY/W-1 RETIRED (C29 B9 deletes the members they judge; replaced by G-GEAR-CLEAR)')
    ab4=ab4f=ab4b=ab4x={}
else:
    # G-AB3: every tyre surface sample (0.025) cast along its outward normal against every non-own member of its unit.
    OWN_TRUCK="truck"
    def _members(G,skip=()):
        L=[(nm,ob) for nm,ob in G["white"]+G["alloy"] if ob is not None and nm not in skip]
        if G.get("door"): L.append(("Gear door",G["door"]))
        if G.get("aft"): L.append(("Nose aft door",G["aft"]))
        return L
    def _combo(L,M_=None):
        V,F,lab=[],[],[]
        for nm,ob in L:
            b=len(V); mw=ob.matrix_world
            V+=[mw@v.co for v in ob.data.vertices]
            for q in ob.data.polygons:
                F.append(tuple(b+i for i in q.vertices)); lab.append(nm)
        return BVHTree.FromPolygons(V,F),lab
    def _samples(ob,step=.025):
        bm=bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.triangulate(bm,faces=bm.faces[:])
        out=[]
        for f in bm.faces:
            a,b,c=[v.co.copy() for v in f.verts]; n=f.normal.copy()
            k=max(1,int(math.ceil(max((b-a).length,(c-b).length,(a-c).length)/step)))
            for i in range(k+1):
                for j in range(k+1-i):
                    u,v=i/k,j/k
                    out.append((a+(b-a)*u+(c-a)*v,n))
        bm.free()
        return out
    EXEMPT={"Piston":.24,"Torque link":.24}
    CANT=.155   # registered contact-window edge (A1 P3): within the ruled 0.155 cantilever of a bonded contact of the same member
    def ab3(group,skip=(),rot=0.):
        G=gear_parts[group]
        mem=_members(G,skip)
        t,lab=_combo(mem)
        mt=[(nm,tree(ob)) for nm,ob in mem]
        gaps,contacts,edges={},{},{}
        Rm=Matrix.Translation((G["x"],0,G["zp"]))@rotation("Y",rot)@Matrix.Translation((-G["x"],0,-G["zp"]))
        R3=Rm.to_3x3()
        for ws in G["wheelsets"]:
            cpts={};cand=[]
            Mi3=G["M"].inverted().to_3x3()
            for p,n in _samples(ws):
                shoulder=.05<abs((Mi3@n).normalized().y)<.99   # the tyre's own rounded shoulder / 45 deg print cone
                p,n=Rm@p,(R3@n).normalized()
                h=t.ray_cast(p+n*1e-4,n,.30)
                if h[0] is None:
                    continue
                nm=lab[h[2]]; d_=h[3]
                if h[1].dot(n)<=0 and d_>=2e-3:
                    inn=[m for m,tm in mt if inside3(p+n*.004,tm) or inside3(p+n*.012,tm)]
                    if inn:
                        nm,d_=inn[0],0.
                if h[1].dot(n)>0 or d_<2e-3:
                    contacts[nm]=contacts.get(nm,0)+1
                    cpts.setdefault(nm,[]).append(p)
                    continue
                if d_<EXEMPT.get(nm,.30):
                    cand.append((nm,d_,p,n,shoulder))
            # window registry: contact samples of this tyre with any bonded member (the column is one white body after the union)
            L=[q for v in cpts.values() for q in v]
            kd=None
            if L:
                kd=KDTree(len(L))
                for i,q in enumerate(L):
                    kd.insert(q,i)
                kd.balance()
            for nm,d_,p,n,shoulder in cand:
                if kd is not None:
                    sdist=kd.find(p)[2]
                    if sdist<=CANT or shoulder:
                        edges[nm]=edges.get(nm,0)+1
                        continue
                gaps[nm]=min(gaps.get(nm,9.),d_)
                ab3_dbg.append([group,nm,round(d_,4)]+[round(v,4) for v in p]+[round(v,3) for v in n])
        return gaps,contacts,edges
    ab3_dbg=[]
    ab3r={g:ab3(g) for g in gear_parts}
    json.dump(ab3_dbg,open(Path(sys.argv[-1])/"ab3_debug.json","w"))
    if os.environ.get("C28_DEBUG_BLEND"):
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(sys.argv[-1])/"debug_gear.blend"))
    ab3_np=ab3("Gear_R_Wing",skip=("Pad",))
    ab3_c21=ab3("Gear_R_Wing",skip=("Pad",),rot=-3.)
    print("G-AB3 tyre-to-member gaps in (0, 0.30) (exempt piston/link >= 0.24): "+"; ".join(f"{g[5:]} {({k:round(v,3) for k,v in r[0].items()}) or 'none'} contacts {sorted(r[1])} window-edge samples {sum(r[2].values())}" for g,r in ab3r.items())+
          f"; controls: 53 deg without pad {({k:round(v,3) for k,v in ab3_np[0].items()})} -> {'fails' if ab3_np[0] else 'pass'}; C21 50 deg (no pad) {({k:round(v,3) for k,v in ab3_c21[0].items()})} -> {'fails' if ab3_c21[0] else 'pass'}")
    assert not any(r[0] for r in ab3r.values()) and ab3_np[0] and ab3_c21[0]

    # G-AB4 / AB4b / AB4f: raster exposure (0.02 px) of webs outside member silhouettes.
    # Print webs judged by G-AB4/AB4f (C28-3 / A1 W). The ruled column web (W1/W4: x +-0.30, |y| <= 1.005, the piston backing)
    # counts as column; the D-5 seat web (key support, unchanged accepted geometry, now from the door bottom up) counts as the
    # key/shoulder member. Both are reported separately (AB4x) for the lead.
    WEBS=("Support strip","Keel","Pillar","Brace web","Slot fill","Nose web","Torque web","Door gusset","Brake flare","Strut web","Door web")
    WEBS_X=("Column web","Seat web")
    _expo=None
    def _raster(G,axis,webs,members,zmax,extra_w=(),extra_m=(),px=.02):
        tw,_=_combo(webs+list(extra_w)) if webs or extra_w else (None,None)
        tm,_=_combo(members+list(extra_m))
        allp=[v for _,ob in webs+members for v in ob.data.vertices]
        if axis=="y":
            u0,u1=G["x"]-4.5,G["x"]+4.5; d=Vector((0,1,0)); mk=lambda u,z:Vector((u,G["y"]-9,z))
        else:
            u0,u1=G["y"]-3,G["y"]+3; d=Vector((1,0,0)); mk=lambda u,z:Vector((G["x"]-12,u,z))
        n=0
        z=-3.
        while z<=zmax:
            u=u0
            while u<=u1:
                p=mk(u,z)
                if tw and tw.ray_cast(p,d,30)[0] is not None and tm.ray_cast(p,d,30)[0] is None:
                    n+=1
                    if _expo is not None: _expo.append((round(u,2),round(z,2)))
                u+=px
            z+=px
        return n*px*px
    def _split(G):
        W=[(nm,ob) for nm,ob in G["white"]+G["alloy"] if nm in WEBS]
        M_=[(nm,ob) for nm,ob in _members(G) if nm not in WEBS and nm not in ("Seating shoulder","Keyed oleo")]+[("truck",G["truck"])]+[("tyre",w) for w in G["wheelsets"]]
        return W,M_
    ab4={};ab4f={};ab4b={}
    for g,G in gear_parts.items():
        W,M_=_split(G)
        ab4[g]=_raster(G,"y",W,M_,G["seat"]-.01)
        zdb=G["zdb"] if G["zdb"] is not None else min(v.co.z for v in G["aft"].data.vertices) if G.get("aft") else G["seat"]
        G["zdb_gate"]=zdb
        ab4f[g]=_raster(G,"x",W,M_,zdb)
        if any(nm=="Pad" for nm,_ in G["white"]):
            pad=[ob for nm,ob in G["white"] if nm=="Pad"][0]
            ab4b[g]=_raster(G,"y",[("Pad",pad)],[(nm,ob) for nm,ob in M_ if nm!="Pad"],G["seat"])
    if os.environ.get("C28_AB4_BREAKDOWN"):
        for g in ("Gear_Nose","Gear_R_Wing","Gear_R_Body"):
            G=gear_parts[g]; W,M_=_split(G)
            for nm,ob in W:
                for ax_,zm_ in (("y",G["seat"]-.01),("x",G["zdb_gate"])):
                    _expo=[]; _raster(G,ax_,[(nm,ob)],M_,zm_)
                    if _expo:
                        import numpy as _n2; A_=_n2.array(_expo)
                        print("AB4 expo",g,nm,ax_,len(A_),"u",A_[:,0].min(),A_[:,0].max(),"z",A_[:,1].min(),A_[:,1].max())
                    _expo=None
            print("AB4 zdb",g,G["zdb_gate"],"seat",G["seat"],"zp",G["zp"])
            print("AB4 breakdown",g,[(nm,round(_raster(G,"y",[(nm,ob)],M_,G["seat"]-.01),3),round(_raster(G,"x",[(nm,ob)],M_,G["zdb_gate"]),3)) for nm,ob in W])
    ab4x={}
    for g,G in gear_parts.items():
        W,M_=_split(G)
        X=[(nm,ob) for nm,ob in M_ if nm in WEBS_X]
        Mx=[(nm,ob) for nm,ob in M_ if nm not in WEBS_X]
        ab4x[g]=(round(_raster(G,"y",W+X,Mx,G["seat"]-.01),3),round(_raster(G,"x",W+X,Mx,G["zdb_gate"]),3))
    c4={}
    for g_ in ("Gear_R_Wing","Gear_R_Body"):
        G=gear_parts[g_]; W,M_=_split(G)
        ped=box("C27 pedestal control",G["x"]-1.30,G["x"]+1.30,G["y"],G["y"]+2.155,G["zp"]+.65,G["zc"])
        c4[g_]=_raster(G,"y",W,M_,G["seat"]-.01,extra_w=[("ped",ped)]); remove(ped)
    G=gear_parts["Gear_R_Wing"]; W,M_=_split(G)
    GB=gear_parts["Gear_R_Body"]; WB,MB=_split(GB)
    cw=box("C28-3a column web control",GB["x"]-.30,GB["x"]+.30,GB["y"],GB["y"]+2.155,GB["zp"],GB["zdb_gate"])
    c4f=_raster(GB,"x",WB,MB,GB["zdb_gate"],extra_w=[("cw",cw)]); remove(cw)
    fa=Vector(G["axw"][0])
    big=cylinder("Pad r1.80 control",(fa.x,G["y"]-1.005,fa.z),(fa.x,G["y"]+1.005,fa.z),1.80,96)
    boolean(big,box("clip",G["x"]-1,G["x"]+1,G["y"]-3,G["y"]+3,PAD_ZMIN,fa.z+3),'INTERSECT')
    c4b=_raster(G,"y",[("Pad",big)],[(nm,ob) for nm,ob in M_ if nm!="Pad"],G["seat"]); remove(big)
    print("G-AB4 side-view web exposure outside members: "+", ".join(f"{g[5:]} {v:.3f}" for g,v in ab4.items())+f" mm2 (<=0.50); control C27 pedestal (x +-1.30, beam top to gland): body {c4['Gear_R_Body']:.3f} -> {'fails' if c4['Gear_R_Body']>.50 else 'pass'} (wing {c4['Gear_R_Wing']:.3f}, mostly behind the 53 deg forward tyre)")
    print("G-AB4f front-view web exposure below the door bottom: "+", ".join(f"{g[5:]} {v:.3f}" for g,v in ab4f.items())+f" mm2 (<=1.0); control C28-3a y 2.155 column web {c4f:.3f} -> {'fails' if c4f>1.0 else 'pass'}")
    print("G-AB4x disclosure, exposure if the ruled column web and the D-5 seat web were counted as webs (side, front): "+", ".join(f"{g[5:]} {v[0]:.3f}/{v[1]:.3f}" for g,v in ab4x.items())+" mm2")
    print("G-AB4b pad side-silhouette addition: "+", ".join(f"{g[5:]} {v:.4f}" for g,v in ab4b.items())+f" mm2 (<=0.01); control pad r 1.80 {c4b:.3f} -> {'fails' if c4b>.01 else 'pass'}")
    # C28 D-1 4 last step: AB4F_CAP 2.0 only after (a)-(e); the excess over 1.0 is disclosed (README, front close-up).
    print(f"G-AB4f cap {AB4F_CAP} (D-1 4: 1.0; last step 2.0, disclosed); over 1.0: "+", ".join(f"{g[5:]} {v:.3f}" for g,v in ab4f.items() if v>1.0))
    assert max(ab4.values())<=.50 and c4["Gear_R_Body"]>.50 and max(ab4f.values())<=AB4F_CAP and c4f>AB4F_CAP and max(ab4b.values())<=.01 and c4b>.01

    # ---- C28 D-3 / D-3a shape gates: G-NY + nose strut asymmetry, G-BY, per-unit AB4f <= 1.00, W-1 hidden web ----
    def _front_profile(obs,z0,z1,xc,yspan=2.4,pz=.02,py=.01,yc=0.):
        # Front view (rays along +x): per z row, max and min y hit of the combined objects.
        if not obs:
            return {}
        t,_=_combo(obs)
        out={}
        z=z0
        while z<=z1+1e-9:
            hi=lo=None
            yy=yc+yspan
            while yy>=yc-yspan:
                if t.ray_cast(Vector((xc-12,yy,z)),Vector((1,0,0)),30)[0] is not None:
                    hi=yy; break
                yy-=py
            if hi is not None:
                yy=yc-yspan
                while yy<=yc+yspan:
                    if t.ray_cast(Vector((xc-12,yy,z)),Vector((1,0,0)),30)[0] is not None:
                        lo=yy; break
                    yy+=py
                out[round(z,3)]=(round(hi,3),round(lo,3))
            z+=pz
        return out
    _NY_EXCL=("Pillar","Nose web","Door gusset","Keyed oleo","Seating shoulder","Seat web")
    GN=gear_parts["Gear_Nose"]
    _zw0=max(STRUT_WEB_Z,GN["zdb"] or 0.)
    _nmem=[(nm,ob) for nm,ob in GN["white"]+GN["alloy"] if nm not in _NY_EXCL and ob is not None]
    def _ny(extra=()):
        pr=_front_profile(_nmem+list(extra),0.,_zw0-.01,GN["x"])
        ymax=max(v[0] for v in pr.values()); ymin=min(v[1] for v in pr.values())
        asym=max(abs(v[0]+v[1]) for z_,v in pr.items() if z_>=3.45)
        return round(ymax,3),round(ymin,3),round(asym,3)
    ny=_ny()
    _old=[box("run21 strip",GN["x"]-.30,GN["x"]+.30,.60,1.87,z0_,z1_) for z0_,z1_ in ([3.01,3.80],[4.10,4.40],[4.75,5.00])]
    _old+=[box("run21 strip",GN["x"]-1.0,GN["x"]-.40,.95,1.87,3.30,4.10),box("run21 strip",GN["x"]-.45,GN["x"]-.25,.95,1.87,3.30,3.80)]
    ny_c=_ny([("Support strip",o_) for o_ in _old])
    Wn,Mn=_split(GN)
    ab4f_nc=_raster(GN,"x",Wn,Mn,GN["zdb_gate"],extra_w=[("Support strip",o_) for o_ in _old])
    for o_ in _old: remove(o_)
    print(f"G-NY nose white max y {ny[0]:+.3f} (<=+0.950; port {ny[1]:+.3f}); strut L/R front asymmetry {ny[2]:.3f} (<=0.15, z 3.45..{_zw0:.2f}); "
          f"control run21 strips/fins: max y {ny_c[0]:+.3f}, asym {ny_c[2]:.3f}, AB4f {ab4f_nc:.3f} -> "
          f"{'fails' if ny_c[0]>.95+1e-6 and ny_c[2]>.15 and ab4f_nc>1.0 else 'PASS (control broken)'}")
    assert ny[0]<=.95+1e-6 and ny[2]<=.15 and ny_c[0]>.95+1e-6 and ny_c[2]>.15 and ab4f_nc>1.0
    gby={};gby_c={}
    for g_ in ("Gear_L_Body","Gear_R_Body"):
        G=gear_parts[g_]
        obs=[(nm,ob) for nm,ob in G["white"]+G["alloy"] if ob is not None and nm not in ("Keyed oleo","Seating shoulder","Seat web")]
        def _by(extra=()):
            pr=_front_profile(obs+list(extra),2.46+.01,G["zdb_gate"]-.01,G["x"],yspan=3.0,yc=G["y"])
            yc=G["y"]
            return round(max(max(G["o"]*(v[0]-yc),G["o"]*(v[1]-yc)) for v in pr.values()),3)
        gby[g_]=_by()
        ob_=box("run21 body strip",G["x"]-.30,G["x"]+.30,*sorted((G["y"]+G["o"]*1.005,G["y"]+G["o"]*2.155)),2.46,3.65)
        gby_c[g_]=_by([("Support strip",ob_)])
        W_,M_=_split(G)
        gby_c[g_+" AB4f"]=round(_raster(G,"x",W_,M_,G["zdb_gate"],extra_w=[("Support strip",ob_)]),3)
        remove(ob_)
    print("G-BY body bed reach above the tyre top (z 2.46..door bottom): "+", ".join(f"{g[5:]} {v:.3f}" for g,v in gby.items())+
          " (<=1.25); control run21 bar [2.46,3.65]: "+", ".join(f"{g[5:]} {v}" for g,v in gby_c.items())+" -> "+
          ("fails" if all(gby_c[g]>1.25 for g in gby) and all(gby_c[g+" AB4f"]>1.0 for g in gby) else "PASS (control broken)"))
    BODY_BAR_FULL=max(z1 for _,z1 in STRIPS["Body"])>2.46+1e-6
    if BODY_BAR_FULL:
        print(f"G-BY DISCLOSED (D-3a S2(4)): body bar restored to {STRIPS['Body']}; reach {max(gby.values()):.3f} > 1.25 accepted, "
              f"body AB4f <= 2.0 (D-1 cap)")
    assert (max(gby.values())<=1.25 or BODY_BAR_FULL) and all(gby_c[g]>1.25 for g in gby) and all(gby_c[g+" AB4f"]>1.0 for g in gby)
    print("G-AB4f per unit (D-3/D-3a target <=1.00): "+", ".join(f"{g[5:]} {v:.3f}" for g,v in ab4f.items())+
          f"; run21 wing 0.853 -> delta {max(abs(ab4f[g]-.853) for g in ab4f if 'Wing' in g):.3f} (<=0.02)")
    assert all(v<=(2.0 if (BODY_BAR_FULL and "Body" in g) else 1.0)+1e-9 for g,v in ab4f.items()) and max(abs(ab4f[g]-.853) for g in ab4f if 'Wing' in g)<=.02
    abw={};abw_c={}
    for g_ in ("Gear_L_Wing","Gear_R_Wing")+(("Gear_L_Body","Gear_R_Body") if CWEB_BODY else ()):
        G=gear_parts[g_]; W_,M_=_split(G)
        wide=[(nm,ob) for nm,ob in M_ if ob.name.startswith("Column web wide")]
        rest=[(nm,ob) for nm,ob in M_ if not ob.name.startswith("Column web wide")]
        abw[g_]=round(_raster(G,"y",wide,rest,G["seat"]-.01),3)
        # control: the same web widened until it shows (0.80 first as planned; widened in steps if the tyres still hide it)
        for hw_ in (.80,1.20,1.60,2.00):
            c80=box("W-1 control",G["x"]-hw_,G["x"]+hw_,*sorted((G["y"],G["y"]+G["o"]*1.005)),G["zp"]+.70,G["zc"]+.70)
            v_=round(_raster(G,"y",[("Column web",c80)],rest,G["seat"]-.01),3); remove(c80)
            abw_c[g_]=(hw_,v_)
            if v_>.50: break
    print(f"G-AB4 W-1 widened column web (x +-{CWEB_HALF} wings, +-{CWEB_HALF_BODY if CWEB_BODY else '-'} bodies, z zp+0.70..zc+0.70) side-view exposure: "+", ".join(f"{g[5:]} {v}" for g,v in abw.items())+
          " mm2 (<=0.50, hidden); control widened web (half-width, mm2): "+", ".join(f"{g[5:]} {v}" for g,v in abw_c.items())+" -> "+
          ("fails" if all(v[1]>.50 for v in abw_c.values()) else "PASS (control broken)"))
    assert max(abw.values())<=.50 and all(v[1]>.50 for v in abw_c.values())
    geo_d3=dict(ny=ny,ny_control=ny_c,ab4f_nose_control=round(ab4f_nc,3),gby=gby,gby_control=gby_c,ab4w=abw,ab4w_control=abw_c,
                cweb=cweb_log,fillet=fillet_log)

# G-S3 in truck coordinates: tandem tread gap (mains) between the paired tyres' tread slabs, lateral pair gap.
s3={}
for g,G in gear_parts.items():
    Mi=G["M"].inverted()
    if G["kind"]!="Nose":
        allob=([ob for nm,ob in G["white"]] if GEAR_C29 else [ob for nm,ob in _members(G) if nm!="Support strip"])+[G["truck"]]+G["wheelsets"]   # W3(3) strips: AB3/AB4f
        ts=[tree(ob) for ob in allob]
        padt=[tree(ob) for nm,ob in G["white"] if nm=="Pad"]
        ex=G["M"].to_3x3()@Vector((1,0,0))
        gaps=[]
        for sgn in (-1,1):
            for yy in span(G["y"]+sgn*1.10,G["y"]+sgn*2.10,6):
                for zl in [G["zp"]-1.55+.05*k for k in range(63)]:
                    if abs(zl-G["zp"])<=.65:
                        continue
                    p=G["M"]@Vector((G["x"],yy,zl))
                    if padt and inside3(p,padt[0]):
                        continue
                    if any(inside3(p,t) for t in ts):
                        gaps.append(0.); continue
                    f=min([h[3] for h in (t.ray_cast(p,ex) for t in ts) if h[0]]+[9])
                    b=min([h[3] for h in (t.ray_cast(p,-ex) for t in ts) if h[0]]+[9])
                    gaps.append(f+b)
        tand=min(gaps)
    else:
        tand=None
    V=[_np.array([v.co[:] for v in w.data.vertices]) for w in G["wheelsets"]]
    lat=min(float(Vw[Vw[:,1]>G["y"]][:,1].min()-Vw[Vw[:,1]<G["y"]][:,1].max()) for Vw in V)
    s3[g]=(tand,lat)
G=gear_parts["Gear_R_Wing"]
blk=box("Tread fill control",G["x"]-.30,G["x"]+.30,G["y"]+1.10,G["y"]+2.10,G["zp"]-1.5,G["zp"]-.70)
blk.data.transform(G["M"]); bt=tree(blk)
c3=min(0. if inside3(G["M"]@Vector((G["x"],G["y"]+1.6,zl)),bt) else 9. for zl in (G["zp"]-1.2,G["zp"]-.9))
remove(blk)
print("G-S3 truck frame: tandem "+", ".join(f"{g[5:]} {v[0]:.3f}" for g,v in s3.items() if v[0] is not None)+" (>=0.60 outside the pad footprint; W3(3) x +-0.30 strips registered, judged by G-AB3 >= 0.30 and G-AB4f); lateral "+
      ", ".join(f"{g[5:]} {v[1]:.3f}" for g,v in s3.items())+f" (main >=1.40, nose >=1.25); control filled tread gap outside the pad -> {c3:.2f} fails")
assert all(v[0]>=.60 for v in s3.values() if v[0] is not None) and all(v[1]>=(1.25 if g=="Gear_Nose" else 1.40) for g,v in s3.items()) and c3<.60
ST={"Wing":90.05,"Body":98.75,"Nose":21.935}
mid={g:float(_np.mean([c_[0] for c_ in r["cen"]])) for g,r in ab_rep.items()}
print("G-ST: stations "+", ".join(f"{g[5:]} {v:.3f}" for g,v in mid.items())+" (90.05/98.75/21.935 +-0.05; control c19 88.2/96.9 off by 1.85)")
assert all(abs(v-ST[fam(g)])<=.05 for g,v in mid.items())
hd_all=[h for h in hubs]
print("C28 hubs (CAD): "+f"{len(hd_all)} faces, r {sorted({h[6] for h in hd_all})}, bed recess {sorted({h[7] for h in hd_all if h[5]=='bed'})} (flush), "
      f"top recess {sorted({h[7] for h in hd_all if h[5]=='top'})}; G-S4 deposited in gear27_gcode (A1 H3)")
gear_log["_c28"]=dict(ab=ab_rep and {g:dict(tilt=round(r["tilt"],3),ext=round(r["ext"],4),r=[round(v,4) for v in r["r"]]) for g,r in ab_rep.items()},
                      ab4={g:round(v,4) for g,v in ab4.items()},ab4x=ab4x,ab4f={g:round(v,4) for g,v in ab4f.items()},ab4b={g:round(v,4) for g,v in ab4b.items()},
                      strips=strip_log)
print("NEGATIVE CONTROL OK: G-AB1 (5), G-AB2 (2), G-AB5, "+("" if GEAR_C29 else "G-AB3 (2), G-AB4, G-AB4f, G-AB4b, ")+"G-S3 controls fail")
# G-R8 (CAD): the five joints and seats are byte-identical to origin/main (C21 9cb0e8f).
REF=json.loads((Path(__file__).parent/"c21_gear_joints.json").read_text())
gj=[j for j in joints if j["part"].startswith("Gear_")]
same=json.dumps(gj,sort_keys=True)==json.dumps(REF["joints"],sort_keys=True)
seats_same=all(abs(gear_log[g]["seat"]-REF["seats"][g])<=1e-4 for g in REF["seats"])
key_c=[dict(j,key=[2.20,j["key"][1]]) for j in gj]
print(f"G-R8: gear joints byte-identical to origin/main {same}; seats {seats_same} "
      f"(control: 2.20 key differs {json.dumps(key_c,sort_keys=True)!=json.dumps(REF['joints'],sort_keys=True)})")
if not same:
    print("G-R8 DIFF: live "+json.dumps(gj,sort_keys=True)[:1500]+" | ref "+json.dumps(REF["joints"],sort_keys=True)[:1500])
if C31_BELLY or C31_FAIR:
    # C31 Z2 (FINAL F5 "re-derive the body seats and sockets"): the belly split moves the body seats with the fairing. G-R8 then
    # holds the nose and wing joints byte-identical to C21, the body joints identical in every field except centre z, and each
    # body seat change equal to the analytic fairing-underside change over the seat_from_skin footprint (+-0.02 C29).
    # Control: the frozen C21 body seat (no re-derivation) against the analytic C31 change must FAIL.
    def _fair_under(x,y,dz):
        fw,fb=[surface_at(fairing_stations,x,k) for k in (1,2)]
        fb-=dz
        return None if abs(y)>=fw else (fb+FAIR_TOP)/2-(FAIR_TOP-fb)/2*math.sqrt(1-(y/fw)**2)
    def _seat_an(x,y,dz):
        return max(z for z in (_fair_under(x-1.8+3.6*i/8,y-1.44+2.88*j/6,dz) for i in range(9) for j in range(7)) if z is not None)
    refj={j["part"]:j for j in REF["joints"]}
    if C33:
        for g,j in refj.items():
            if g.endswith("_Wing"):
                j["center"][2]=round(R33.SEAT+R33.E/2,4)
    nw_same=all(json.dumps(j,sort_keys=True)==json.dumps(refj[j["part"]],sort_keys=True) for j in gj if "Body" not in j["part"])
    body_rest=all(json.dumps(dict(j,center=j["center"][:2]),sort_keys=True)==json.dumps(dict(refj[j["part"]],center=refj[j["part"]]["center"][:2]),sort_keys=True)
                  for j in gj if "Body" in j["part"])
    r8b={}
    for g in REF["seats"]:
        if "Body" not in g:
            continue
        x_,y_=refj[g]["center"][:2]
        an=_seat_an(x_,y_,0.)-_seat_an(x_,y_,C31_FAIR/C30_S)
        r8b[g]=(gear_log[g]["seat"]-REF["seats"][g],an)
    ok_b=all(abs(m-a)<=.02 for m,a in r8b.values())
    ctl_b=all(abs(0.-a)<=.02 for _,a in r8b.values())
    print(("G-R8 C33: nose and translated wing joints match " if C33 else "G-R8 C31: nose+wing joints byte-identical ")+str(nw_same)+"; body joints identical except centre z "+str(body_rest)+"; body seat change "
          +", ".join(f"{g[5:]} {m:+.4f} vs analytic fairing {a:+.4f} (C29; {m*C30_S:+.3f} mm)" for g,(m,a) in r8b.items())+f" -> {'PASS' if nw_same and body_rest and ok_b else 'FAIL'}")
    print(f"G-R8 C31 control: frozen C21 body seat (change 0) vs analytic {'passes (BAD)' if ctl_b else 'FAILS'}"+("" if ctl_b else " NEGATIVE CONTROL OK"))
    assert nw_same and body_rest and ok_b and not ctl_b and json.dumps(key_c,sort_keys=True)!=json.dumps(REF["joints"],sort_keys=True)
else:
    assert same and seats_same and json.dumps(key_c,sort_keys=True)!=json.dumps(REF["joints"],sort_keys=True)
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
def _drop_slivers(ob,group):
    # Exact-boolean residue where the tyre face is coplanar with the white wheel face: vertices
    # < 1e-4 apart that export as zero-area triangles (non-manifold slivers). Merged and the
    # degenerate faces dissolved (logged: merged verts, face count change).
    bm=bmesh.new(); bm.from_mesh(ob.data)
    nv,nf=len(bm.verts),len(bm.faces)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm,dist=1e-4,edges=bm.edges[:])
    if len(bm.verts)!=nv or len(bm.faces)!=nf:
        sliver_log.append((group,nv-len(bm.verts),nf-len(bm.faces)))
    bm.to_mesh(ob.data); ob.data.update()
    bm.free()


sliver_log=[]
tyre_core_log={}
for group,G in gear_parts.items():
    st=G["white"][0][1]
    for name,ob in G["white"][1:]:
        union(st,ob)
    leg=G["truck"]
    for name,ob in G["alloy"]:
        union(leg,ob)
    # C27 D-1(b): no alloy on the gear; the white union takes the tyre core (r < 0.80 inside the
    # face zone, the hub r 0.55 within it) so the only colour boundary is the tyre annulus.
    tyre_core_log[group]=[[ax,round(face,4),kind,HUB_R,rec,cz] for ax,face,s_,kind,rec,cz in G["hub_list"]]
    # D-1(b): ONE white volume (structure, doors, light, truck, hubs, former alloy); no same-colour volume seams.
    union(st,leg)
    if G.get("aft"):
        G["aft_pts"]=[v.copy() for v in _pts(G["aft"])]
    for k in ("door","light","aft"):
        if G.get(k):
            union(st,G[k])
            G[k]=None
    if GEAR_COLOURS=="2c":
        def _nm(o):
            # open/non-manifold edges + 1000 x (connected face islands - 1): a merge that pinches the tyre into extra
            # shells (run25 Gear_R_Body: 3 shells, export 8 non-manifold edges) counts as worse than the raw result.
            bm_=bmesh.new();bm_.from_mesh(o.data);bm_.faces.ensure_lookup_table()
            n_=sum(not e.is_manifold for e in bm_.edges)
            seen=set();k=0
            for f in bm_.faces:
                if f.index in seen: continue
                k+=1;st_=[f]
                while st_:
                    g_=st_.pop()
                    if g_.index in seen: continue
                    seen.add(g_.index);st_.extend(h for e in g_.edges for h in e.link_faces if h.index not in seen)
            bm_.free();return n_+1000*(k-1)
        for i_,ws in enumerate(G["wheelsets"]):
            ws0=clone(ws)
            boolean(ws,st,'DIFFERENCE',True)
            # C29: the 1e-4 sliver merge can itself open the tyre where its face meets the new post (run22-24 Gear_R_Body,
            # x 100.15 z 0.5: 8 open edges). Keep the merge only when it leaves no more open edges than the raw result;
            # otherwise try EXACT; log every case.
            raw=clone(ws);n_raw=_nm(raw)
            _drop_slivers(ws,group);n_drop=_nm(ws)
            if n_drop>n_raw:
                ws.data=raw.data;n_drop=n_raw
            if n_drop%1000:
                # Raw difference minus its zero-volume sliver islands (|V| < 1e-3 mm3), without the vertex merge.
                cl_=clone(raw);bm_=bmesh.new();bm_.from_mesh(cl_.data);bm_.faces.ensure_lookup_table()
                seen=set();isl=[]
                for f in bm_.faces:
                    if f.index in seen: continue
                    st_=[f];cur=[]
                    while st_:
                        g_=st_.pop()
                        if g_.index in seen: continue
                        seen.add(g_.index);cur.append(g_);st_.extend(h for e in g_.edges for h in e.link_faces if h.index not in seen)
                    isl.append(cur)
                vol_=lambda fs:sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i+1].co)) for f in fs for i in range(1,len(f.verts)-1))/6
                tiny=[f for fs in isl if abs(vol_(fs))<1e-3 for f in fs]
                bmesh.ops.delete(bm_,geom=tiny,context='FACES')
                bmesh.ops.delete(bm_,geom=[v for v in bm_.verts if not v.link_faces],context='VERTS')
                bm_.to_mesh(cl_.data);bm_.free();cl_.data.update()
                n_cl=_nm(cl_)
                print(f"C29 tyre difference {group} wheelset {i_}: raw minus {len(tiny)} sliver-island faces -> {n_cl}")
                if n_cl<n_drop:
                    ws.data=cl_.data;n_drop=n_cl
                remove(cl_)
            if n_drop%1000:
                boolean(ws0,st,'DIFFERENCE',True,solver='EXACT')
                n_ex=_nm(ws0)
                if n_ex<n_drop:
                    ws.data=ws0.data
            else:
                n_ex=None
            if n_raw!=n_drop or n_drop%1000 or n_ex or os.environ.get("C29_STOP_G1"):
                print(f"C29 tyre difference {group} wheelset {i_}: raw {n_raw} open edges, after sliver merge {_nm(ws)}, EXACT {n_ex}")
            remove(ws0);remove(raw)
    add(group,st,1,"Gear structure")
    for ws in G["wheelsets"]:
        add(group,ws,4 if GEAR_COLOURS=="2c" else 1,"Tire")
print("D-1(b) boolean slivers merged (verts <1e-4 apart; group, verts, faces): "+str(sliver_log))
print(f"D-1(b) gear colours: {GEAR_COLOURS} (white union + {'black tyre annulus r>=%.2f, white hub core through the tyre (C28-5)' % TYRE_CORE_R if GEAR_COLOURS=='2c' else 'white tyres (b-F2)'}); no collar (D-3 2b)")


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
if os.environ.get("C29_STOP_G1"):
    sys.stdout.flush(); raise SystemExit("C29_STOP_G1")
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
        ctl_pts=[p+Vector((0,0,.20)) for p in gear_parts["Gear_Nose"]["aft_pts"]]
    else:
        # Panels dropped: the seated nose unit with its key/shoulder exclusion
        # removed (key in socket) must read < 0.10.
        ctl_pts=[p for ob,_ in groups["Gear_Nose"] for p in _pts(ob)]
    ins_c=min(_sd(p,bt) for p in ctl_pts)
    print("G-INS: min gap during withdrawal "+", ".join(f"{g[5:]} {v:.3f}" for g,v in ins.items())+
          f" (>=0.10 excl. key/shoulder; control {'nose panel top at skin+0.05' if NOSE_AFT_DOORS else 'nose key/shoulder exclusion removed'} {ins_c:.3f})")
    assert min(ins.values())>=.10 and ins_c<.10, (ins,ins_c)
# ---- A1 socket gauge: the five real keyed seats at their true positions on one white frame ----
GAUGE_WALL,GAUGE_BAR,GAUGE_DEPTH=1.2,4.0,2.5


def gear_gauge():
    # Reads joints / gear_wells (no re-typed numbers). Bosses: shoulder + 1.2 walls (6.0 x 5.28),
    # lower face on the seat plane; sockets cut with the gear_seat boxes; top plane z_top.
    seats=[]
    for (x,y,seat),j in zip(gear_wells,[j for j in joints if j["part"].startswith("Gear_")]):
        assert abs(j["center"][0]-x)<1e-6 and abs(j["center"][1]-y)<1e-6
        seats.append((j["part"],x,y,seat,j["depth"]))
    z_top=max(s+D for _,_,_,s,D in seats)+GAUGE_WALL
    hx,hy=1.8+GAUGE_WALL,1.44+GAUGE_WALL
    g=None
    for name,x,y,seat,D in seats:
        b=box("Gauge boss",x-hx,x+hx,y-hy,y+hy,seat,z_top)
        g=b if g is None else union(g,b)
    def bar(p,q):
        p,q=Vector((*p,0)),Vector((*q,0))
        d=(q-p).normalized()
        n=Vector((-d.y,d.x,0))*GAUGE_BAR/2
        ring=[p-n,q-n,q+n,p+n]
        return loft("Gauge bar",[[(v.x,v.y,z) for v in ring] for z in (z_top-GAUGE_DEPTH,z_top)])
    pos={n:(x,y) for n,x,y,_,_ in seats}
    union(g,bar(pos["Gear_Nose"],(pos["Gear_R_Body"][0],0.)))
    chain=[pos[k] for k in ("Gear_L_Wing","Gear_L_Body","Gear_R_Body","Gear_R_Wing")]
    for p,q in zip(chain,chain[1:]):
        union(g,bar(p,q))
    for name,x,y,seat,D in seats:
        boolean(g,box("Gauge socket",x-1.25,x+1.25,y-1.18,y+1.18,seat-1.,seat+D),'DIFFERENCE')
        # G-GA3: 0.10 underside relief beyond |dy| 1.30 (the G-GA1 clip edge) so the wing door tops
        # (0.28 below the seat plane, |dy| 1.255-2.155) clear the boss by >= 0.30; the shoulder bears on
        # the x land (|dx| 1.25-1.80) and the y land |dy| 1.18-1.30.
        for sy in (-1,1):
            lo,hi=sorted((y+sy*1.30,y+sy*(hy+.1)))
            boolean(g,box("Gauge relief",x-hx-.1,x+hx+.1,lo,hi,seat-1.,seat+.10),'DIFFERENCE')
        # C27 Phase 2: the same 0.10 relief beyond |dx| 1.80 (outside the x land): the wing door tops at
        # |dy| 1.255-1.30 run to dx -3.5 under the boss at 0.28 (G-GA3 run4 sampled past them; run7 found 0.279).
        for sx in (-1,1):
            lo,hi=sorted((x+sx*1.80,x+sx*(hx+.1)))
            boolean(g,box("Gauge relief x",lo,hi,y-hy-.1,y+hy+.1,seat-1.,seat+.10),'DIFFERENCE')
    g.name="Gear_Gauge"
    return g,seats,z_top


gauge,gauge_seats,gauge_top=gear_gauge()


def cavity(solid,clip_args):
    # Void of a solid inside a clip box (the socket region).
    c=box("Cavity clip",*clip_args)
    k=clone(solid)
    boolean(k,c,'INTERSECT',True)
    boolean(c,k,'DIFFERENCE')
    return c


def ga1(gauge_ob,shrink=0.):
    out=[]
    for name,x,y,seat,D in gauge_seats:
        clip=(x-1.6,x+1.6,y-1.3,y+1.3,seat,seat+D+.3)
        host=box("Host clip",*clip)
        k=clone(precut_body)
        boolean(k,host,'INTERSECT',True)
        k2=clone(body)
        boolean(k2,host,'INTERSECT',True)
        boolean(k,k2,'DIFFERENCE')          # host cavity = (precut - body) inside the clip
        remove(host)
        gg=gauge_ob
        if shrink:
            gg=clone(gauge_ob)
            union(gg,box("Shrunk socket wall",x-1.25,x+1.25,y-1.18,y+1.18,seat-.5,seat+D+.5))
            boolean(gg,box("Shrunk socket",x-1.25+shrink,x+1.25-shrink,y-1.18+shrink,y+1.18-shrink,seat-1.,seat+D),'DIFFERENCE')
        gc=cavity(gg,clip)
        if shrink:
            remove(gg)
        va,vb=mesh_volume(k),mesh_volume(gc)
        inter=clone(k)
        boolean(inter,gc,'INTERSECT',True)
        vi=mesh_volume(inter)
        remove(inter)
        ta,tb=tree(k),tree(gc)
        dv=max(max(tb.find_nearest(v.co)[3] for v in k.data.vertices),max(ta.find_nearest(v.co)[3] for v in gc.data.vertices))
        xs=[v.co.x for v in gc.data.vertices]
        ys=[v.co.y for v in gc.data.vertices]
        zs=[v.co.z for v in gc.data.vertices]
        dims=(max(xs)-min(xs),max(ys)-min(ys),max(zs)-min(zs))
        cen=((max(xs)+min(xs))/2,(max(ys)+min(ys))/2)
        out.append(dict(zmin=min(zs),seat=name,xor=va+vb-2*vi,dv=dv,dims=dims,cen=cen,D=D,x=x,y=y,seat_z=seat))
        remove(k)
        remove(gc)
    return out


ga=ga1(gauge)
gac=ga1(gauge,.10)
gj={j["part"]:j for j in joints if j["part"].startswith("Gear_")}


def gauge_joint(r):
    # Joint dict re-derived from the gauge cavity (opening, depth, engage = depth - 0.16, centre).
    j=gj[r["seat"]]
    d=r["dims"][2]
    return dict(j,opening=[round(r["dims"][0],4),round(r["dims"][1],4)],depth=round(d,4),engage=round(d-.16,4),
                center=[round(r["cen"][0],4),round(r["cen"][1],4),round(r["zmin"]+(d-.16)/2,4)])


def canon(d):
    # Numeric canonical form (0 and 0.0 are the same coordinate).
    f=lambda v:[f(u) for u in v] if isinstance(v,list) else float(v) if isinstance(v,(int,float)) else v
    return json.dumps({k:f(v) for k,v in d.items()},sort_keys=True)


jid=all(canon(gauge_joint(r))==canon(gj[r["seat"]]) for r in ga)
jidc=all(canon(gauge_joint(r))==canon(gj[r["seat"]]) for r in gac)
print("G-GA1: gauge vs host cavity XOR "+", ".join(f"{r['seat'][5:]} {r['xor']:.2e}" for r in ga)+
      f" mm3 (<=1e-3); max vertex dev {max(r['dv'] for r in ga):.2e} (<=0.001); joint dicts identical {jid} "
      f"(control socket shrunk 0.10/side: XOR min {min(r['xor'] for r in gac):.3f}, vertex dev min {min(r['dv'] for r in gac):.3f}, joints identical {jidc})")
assert all(r["xor"]<=1e-3 and r["dv"]<=1e-3 for r in ga) and jid
assert all(r["xor"]>1e-3 and r["dv"]>1e-3 for r in gac) and not jidc
ga2=[r["dims"][0]>r["dims"][1] for r in ga]
ga2c=[r["dims"][1]>r["dims"][0] for r in ga]       # long side along x after rotating the cavity 90 deg about z
print("G-GA2: socket long side along x "+", ".join(f"{r['seat'][5:]} {r['dims'][0]:.3f}x{r['dims'][1]:.3f}" for r in ga)+
      f" (control rotated 90 deg: long side along x {ga2c})")
assert all(ga2) and not any(ga2c)
from collections import Counter
nsh=loose_parts(gauge)
print(f"G-GA4 (mesh): gauge shells {nsh}; z_top {gauge_top:.4f}; frame underside {gauge_top-GAUGE_DEPTH:.4f}")
assert nsh==1
gauge_info=dict(z_top=round(gauge_top,4),bar=GAUGE_BAR,depth=GAUGE_DEPTH,wall=GAUGE_WALL,
                seats=[dict(part=n,x=x,y=y,seat=round(s,4),D=round(D,4)) for n,x,y,s,D in gauge_seats],
                rotation=[list(r) for r in rotation("X",180)])
remove(precut_body)
print("NEGATIVE CONTROL OK: G-S3, G-ST, G-R8, G8, G1, G-INS, G-GA1 and G-GA2 controls all fail (G-S1/G-S5 retired by C28-1d; G-S4 -> deposited H3)")
print("GEAR: "+json.dumps({g:gear_log[g] for g in gear_log}))
print("D-5 KEY SUPPORT: "+json.dumps(key_support_log))


# Display stand: the aircraft climbs out 15 deg nose-up, gear down, on a keyed
# peg in a belly socket (pivot on the faired belly centreline, z 5.4,
# deposited CG on the peg axis). The leg is a tapered swan neck in the post
# frame q (z = world up): Ø6 root 16 mm aft on a 4 mm fillet, S-curving forward
# to a vertical Ø4.4 neck between the body gear doors, so head-on it hides
# little more than the neck. Base: a thin bevelled ellipse.
STAND_PITCH,STAND_H=15.0,60.0
STAND_PIVOT=Vector((float(os.environ.get("C29_PIVOT_X","100.861")),0,5.4))   # FINAL-K K5 (run33 97.45)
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
    s,c=math.sin(phi),math.cos(phi)
    R=(crown-bot)/2+(belly_d(round(x,5)) if s<0 else 0.)    # C31 Z2: the lower lobe of section()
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
C31_WINDOWS=abs(C31_K-1.25)<1e-9 and os.environ.get("C31_BLANK_CONTROL")!="1"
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

    def skin_normal(p,n):
        # FINAL-K K2: local skin normal (mean of the nearest-face normals over a 0.3 mm cross), not the frame-plane normal
        t1=Vector((1,0,0)); t2=n.cross(t1).normalized()
        acc=Vector((0,0,0))
        for q in (p,p+t1*.3,p-t1*.3,p+t2*.3,p-t2*.3):
            loc,nm_,_,_=cover.find_nearest(q)
            if loc is not None: acc+=nm_ if nm_.dot(n)>0 else -nm_
        return acc.normalized() if acc.length>1e-9 else n

    def engrave(name,pts,closed=True,hw=.24,depth=.3,normal=False):
        if normal:
            pts=[(p,skin_normal(p,n)) for p,n in pts]
        runs,closed=runs_of(pts,closed)
        for run in runs:
            p,n=zip(*run)
            boolean(body,shells(name,[(groove_rings(list(p),list(n),[depth]*len(p),hw=hw,closed=closed,
                                                     log=(name,"Fuselage"),target=body),closed)]),'DIFFERENCE')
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
    # C27 R5: door 5 (x 156.1) sits on the re-lofted aft body (keel +2.7 there). Keep its sill and head at the
    # z of the constant-section doors (cabin floor and head line); arc offsets are re-measured on its own frame.
    _zs=skin_at(115.3,13,.24,1)[0].z
    _zt=skin_at(115.3,13,2.73+2.49,1)[0].z
    _h5=arc_between(156.1,_zs,_zt)/2
    _v5=arc_between(156.1,13,_zs)+_h5 if _zs>13 else _h5-arc_between(156.1,_zs,13)
    doors=[(x,13,_v5,1.445,_h5,.36,s) if x==156.1 else (x,z,v,hx,hs,r,s) for x,z,v,hx,hs,r,s in doors]
    print(f"R5 door 5: sill z {_zs:.3f} head z {_zt:.3f} (door 4 frame); x 156.1 arc half-height {_h5:.3f} (was 2.49), "
          f"centre arc {_v5:.3f} (was 2.73)")
    hu=arc_between(22.4,22.00,25.14)/2
    hc=arc_between(137.5,14.95,22.3)/2
    doors=[("Door outline",*d) for d in doors]
    doors+=[("Upper deck door outline",22.4,22.00,hu,.82,hu,.3,1),
            ("Cargo door outline",137.5,14.95,hc,5.55,hc,(CARGO_R_MM/C30_S if C30_Z6 else .6),-1)]
    # C29 B4 (X13): passenger doors 3.15 W x 5.45 H (ACAP p49 1.07-1.19 x 1.93 m), sill z 13.95 (ACAP p30 R-U), engraved
    # 0.45 W x 0.25 D. Arc offsets on each door's own frame (z_ref 13): centre = arc(13 -> 13.95) + H/2.
    C29_DOOR=dict(w=3.15,h=5.45,sill=13.95,hw=.25,depth=float(os.environ.get("C29_DOOR_D",".48")))   # FINAL-K K2: 0.50 W x 0.48 D, skin-normal
    doors=[(nm,xc,z_ref,arc_between(xc,13,C29_DOOR["sill"])+C29_DOOR["h"]/2,C29_DOOR["w"]/2,C29_DOOR["h"]/2,r,s)
           if nm=="Door outline" and xc in passenger_doors else (nm,xc,z_ref,v0,hx,hs,r,s) for nm,xc,z_ref,v0,hx,hs,r,s in doors]
    door_runs=[]
    door_outline={}
    door_log=[]
    for name,xc,z_ref,v0,hx,hs,r,s in doors:
        pts=[skin_at(xc+u,z_ref,v0+v,s) for u,v in rounded_outline(hx,hs,r)]
        if name=="Door outline" and xc in passenger_doors:
            door_runs.append(engrave(name,pts,hw=C29_DOOR["hw"],depth=C29_DOOR["depth"],normal=True))
            zz=[p.z for p,_ in pts]; xx=[p.x for p,_ in pts]
            door_log.append(dict(x=xc,side=s,sill=round(min(zz),3),head=round(max(zz),3),w=round(max(xx)-min(xx),3)))
        else:
            # FINAL-K K2: every door outline (freight, cargo, upper deck) cut with C29_DOOR, skin-normal
            door_runs.append(engrave(name,pts,hw=C29_DOOR["hw"],depth=C29_DOOR["depth"],normal=True))
        if name=="Door outline":
            door_outline[(xc,s)]=[p for p,_ in pts]
    print("C29 B4 doors (outline centreline): "+"; ".join(f"x{d['x']}{'LR'[d['side']>0]} sill {d['sill']} head {d['head']} "
          f"H {d['head']-d['sill']:.2f} W {d['w']}" for d in door_log))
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
        z=(lo+cr)/2-((cr-lo)/2+belly_d(x))*math.sqrt(max(0,1-(y/w)**2))    # C31 Z2 lower lobe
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
        if C33:
            return root_skin.root_skin(x,y,None,"lower")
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
    # C31 (K != 1): the recess-depth threshold and the narrow control groove keep their C30 PHYSICAL sizes (0.265 deep,
    # 0.265 wide); in C29 units they would grow x K against the absolute 0.35-deep Z6 groove (0.15 C29 = 95 % of its depth).
    GD_DEPTH=.15 if C31_K==1.0 else .15/C31_K
    def recess_width(x,y,along):
        n=0
        for i in range(-60,61):
            q=Vector((x+i*.01,y,-1)) if along=="x" else Vector((x,y+i*.01,-1))
            h0,h1=cover.ray_cast(q,Vector((0,0,1)))[0],final.ray_cast(q,Vector((0,0,1)))[0]
            n+=h0 is not None and h1 is not None and h1.z-h0.z>GD_DEPTH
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
    boolean(tb,shells("Narrow groove",[(groove_rings([Vector((0,y,0)) for y in (-3,0,3)],[Vector((0,0,1))]*3,[.3]*3,hw=(.075 if C31_K==1.0 else .075/C31_K)),False)]),'DIFFERENCE')
    tn=tree(tb)
    ctl_w=sum(tn.ray_cast(Vector((i*.01,0,5)),Vector((0,0,-1)))[0].z<tt.ray_cast(Vector((i*.01,0,5)),Vector((0,0,-1)))[0].z-.15
              for i in range(-60,61))*.01 if C31_K==1.0 else \
        sum(tn.ray_cast(Vector((i*.01,0,5)),Vector((0,0,-1)))[0].z<tt.ray_cast(Vector((i*.01,0,5)),Vector((0,0,-1)))[0].z-GD_DEPTH for i in range(-60,61))*.01
    remove(tb)
    W_MIN=.40/C30_S if C30_Z6 else .45   # Z6: groove width 0.40-0.45 physical supersedes the C29 0.45 (C29-unit) floor
    print(f"GD-mesh: socket mouth to groove {socket_gap:.3f} (>=0.8), groove-groove {min(pairs):.3f} (>=0.4), wing door to "
          f"fairing/root junction {junc:.3f} (>=0.6), door-centre skin dev {skin_dz:.3f} (<=0.15), groove width {width:.3f} (>={W_MIN:.3f}); "
          f"controls: body doors at |y| 2.14-6.60 socket {ctl_gap:.3f}, 0.15-wide groove width {ctl_w:.2f}")
    _gd_ok=socket_gap>=.8 and min(pairs)>=.4 and junc>=.6 and skin_dz<=.15 and width>=W_MIN-1e-9
    if os.environ.get("C30_FG1_CTL")=="1" and not _gd_ok:
        print("FG1 CONTROL BUILD (C-G1b/c only, never shipped): GD-mesh FAILS and is reported, not asserted, so the control reaches G9a")
    else:
        assert _gd_ok, "GD-mesh"
    assert ctl_gap<=.8-.5 and ctl_w<W_MIN-.05, "GD-mesh controls"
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
            mort=(73.38,82.32,*sorted((G["o"]*13.45,G["o"]*18.5)),10.98,13.22)
            if C33:
                mort=tuple(t/C30_S for t in (177.22,196.99,*sorted((G["o"]*55.59,G["o"]*66)),25.21,31.97))
            g13[group]=(box_gap(sock,mort),)
    G=gear_parts["Gear_R_Body"]
    g13c=min(socket_t.find_nearest(p+Vector((0,3.2-G["y"],0)))[3] for p in
             box_pts(G["x"]-1.25,G["x"]+1.25,G["y"]-1.18,G["y"]+1.18,G["seat"]-1.5,G["seat"]+G["D"]))
    print("G13: body socket/recess to stand socket "+", ".join(f"{g[5:]} {v[0]:.3f}/{v[1]:.3f}" for g,v in g13.items() if "Body" in g)+
          f" (>=0.80); nose socket to x31 pin hole {g13['Gear_Nose'][0]:.3f} (>=3.0); wing socket to mortise "+
          ", ".join(f"{g[5:]} {v[0]:.3f}" for g,v in g13.items() if "Wing" in g)+f" (>=3.0); control body gear at |y| 3.2 {g13c:.3f}")
    assert all(v[0]>=.80 for g,v in g13.items() if "Body" in g) and g13["Gear_Nose"][0]>=3 and \
        all(v[0]>=3 for g,v in g13.items() if "Wing" in g) and g13c<.80, (g13,g13c)
    # No radome seam or tail-cone joint: at 1:353 they read as toy seams.
    window_sites={"L":[],"R":[]}

right=partition(body,box("Split", -2,204,0,90,-5,65))
# C29 B1: one-piece Fuselage - no registration pins (the halves are welded across y = 0 before export).
PIN_HOLES=[]
PIN=dict(holes=[],note="C29: no pins, one-piece Fuselage")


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
    for tol,method in ((0,'BEAUTY'),(0,'EAR_CLIP'),(.008,'BEAUTY'),(.008,'EAR_CLIP'),('clean','BEAUTY')):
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
        if tol=='clean':
            # C29 last tier: merge at 1e-6, drop dangling sliver flaps (>= 2 open edges, area <= 1e-3 mm2) and close
            # the remaining <= 4-edge pinholes; logged with the volume it changes.
            bmesh.ops.triangulate(bm,faces=list(bm.faces),ngon_method=method)
            bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-6)
            v0=bm.calc_volume(signed=True);nd=0
            for _ in range(6):
                fl=[f for f in bm.faces if sum(len(e.link_faces)==1 for e in f.edges)>=2 and f.calc_area()<=1e-3]
                if not fl: break
                nd+=len(fl);bmesh.ops.delete(bm,geom=fl,context='FACES')
            bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
            # pinholes: boundary loops of <= 16 edges and <= 0.5 mm perimeter only (logged); anything larger stays open and fails
            bnd=[e for e in bm.edges if len(e.link_faces)==1];loops=[];seen_=set()
            for e0 in bnd:
                if e0 in seen_: continue
                lp=[];st_=[e0]
                while st_:
                    e_=st_.pop()
                    if e_ in seen_: continue
                    seen_.add(e_);lp.append(e_)
                    st_.extend(x for v in e_.verts for x in v.link_edges if len(x.link_faces)==1 and x not in seen_)
                loops.append(lp)
            small=[e for lp in loops if len(lp)<=16 and sum(e.calc_length() for e in lp)<=.5 for e in lp]
            hf=bmesh.ops.holes_fill(bm,edges=small,sides=16)
            bmesh.ops.triangulate(bm,faces=list(bm.faces),ngon_method=method)
            print(f"EXPORT clean tier {obj.name}: {nd} sliver flaps dropped, {len(hf['faces'])} pinholes filled, "
                  f"dV {bm.calc_volume(signed=True)-v0:+.5f} mm3")
        elif tol:
            bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=tol)
        if tol!='clean':
            bmesh.ops.triangulate(bm,faces=list(bm.faces),ngon_method=method)
        # Two closed shells that touch along one edge (four faces on it) are valid
        # solids; separate them there instead of rejecting the part.
        pinch=[e for e in bm.edges if len(e.link_faces)==4]
        if pinch:
            bmesh.ops.split_edges(bm,edges=pinch)
        bad=sum(not e.is_manifold for e in bm.edges)
        if not bad or tol=='clean':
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


# C27 R5e: the green lower edge holds >= keel + 0.5 to its end (x 190-190.8, where the keel
# still climbs past the held level).
GREEN_KEEL=.5


def green_keel(lower,x_end,floor=True):
    # Gate R5e: effective green lower edge minus keel, x 100 to the green end.
    xx=[100+.1*i for i in range(int((x_end-100)/.1+1e-6)+1)]+[x_end]
    return min((max(edge(lower,x),keel_clear(x),surface_at(stations,x,2)+GREEN_KEEL) if floor else edge(lower,x))
               -surface_at(stations,x,2) for x in xx)


def band_rows(lower,upper,x_end,keel=False):
    held=[190+.2*i for i in range(int((x_end-190)/.2+1e-6)+1)]
    held+=[x_end] if x_end-held[-1]>1e-6 else []
    rows=[(-1,lower[0],upper[0])]
    for x in [(a+b)/2 for a,b in zip(xs,xs[1:]) if b<=190]+held:
        z0=edge(lower,x)
        rows.append((x,max(z0,keel_clear(x),surface_at(stations,x,2)+GREEN_KEEL) if keel and x>100 else z0,edge(upper,x)))
    return rows


def band(name,lower,upper,x_end,keel=False):
    return loft(name,[[(x,-90,z0),(x,90,z0),(x,90,z1),(x,-90,z1)] for x,z0,z1 in band_rows(lower,upper,x_end,keel)])


# Each later cutter reaches into the band already removed below it; a shared
# boundary would leave a zero-thickness sheet in the porcelain. Exposed
# levels (photo r1, film f1/f2): green 12.30-14.78, white 14.78-15.45,
# dark 15.45-17.75; at x 190 green 17.85-18.75, white 18.75-19.45, dark 19.45-20.40.
# White ends 0.05 past dark so the dark cutter's overlap below z 19.45 stays
# covered to its end (no dark hook); coplanar ends leave a non-manifold sheet.
c26_BANDS=(("Lower green band",2,(12.30,170,17.85),(14.78,166,18.75),190.8,True),
       ("White cheatline",1,(14.60,166,18.60),(15.45,166,19.45),192.5,False),
       ("Dark upper band",4,(15.30,166,19.30),(17.75,166,20.40),192.45,False))
# C27 R5e + A2.12: bands re-registered on the raised tail cone, sweep from x 150.
BANDS=(("Lower green band",2,(12.30,150,20.55),(14.78,150,21.30),190.8,True),
       ("White cheatline",1,(14.60,150,21.15),(15.45,150,22.00),192.5,False),
       ("Dark upper band",4,(15.30,150,21.85),(17.75,150,22.85),192.45,False))

# C31c supersedes C29 B4 X3 only. Retain C28 frames, walking the actual C31
# sections. At the upsweep keep a printable dark rim above the white stripe.
if C31_WINDOWS and not draft:
    from bisect import bisect_right
    stripe=band_rows(*BANDS[1][2:])
    stripe_x=[r[0] for r in stripe]

    def stripe_gap(p):
        i=bisect_right(stripe_x,p.x)
        a,_,lo=stripe[i-1]
        b,_,hi=stripe[i]
        slope=(hi-lo)/(b-a)
        return (p.z-lo-(p.x-a)*slope)/math.hypot(1,slope)*C30_S

    def pane(x,s):
        def outline(dz):
            return [skin_at(x+u,16.5+dz,v,s) for u,v in rounded_outline(.375,.525,.25)]
        pts=outline(0)
        dz=0
        gap=min(stripe_gap(p) for p,n in pts)
        if gap<.45:
            low,high=0,700
            while high-low>1:
                mid=(low+high)//2
                if min(stripe_gap(p) for p,n in outline(mid/1000))<.45:
                    low=mid
                else:
                    high=mid
            dz=high/1000
            pts=outline(dz)
            print(f"C31c x{x:.2f} side {s}: low rim {gap:.4f} -> {min(stripe_gap(p) for p,n in pts):.4f} mm, dz {dz:.3f} base")
        assert min(stripe_gap(p) for p,n in pts)>=.45 and not any(covered(p,n) for p,n in pts), (x,s)
        return x,[p for p,n in pts],skin_at(x,16.5+dz,1e-4,s)

    for side,s in (("L",-1),("R",1)):
        window_sites[side]=[pane(x,s) for x in (18+1.44*k for k in range(99))
                            if x<=160 and all(abs(x-d)>=2.46 for d in passenger_doors)
                            and not (s<0 and 131.3<x<143.7)]
        door_window_sites[side]=[pane(x,s) for x in passenger_doors]
    def door_window_gap(dx):
        return min((p+Vector((dx,0,0))-q).length for side,s in (("L",-1),("R",1))
                   for x,pts,_ in door_window_sites[side] for p in pts for q in door_outline[x,s])-C29_DOOR["hw"]
    dw,dwc=door_window_gap(0),door_window_gap(1.)
    assert [len(d[s]) for d in (window_sites,door_window_sites) for s in "LR"]==[72,81,5,5] and dw>=.6 and dwc<.6
    print(f"GATE DW-mesh PASS 72L/81R + 5L/5R, groove gap {dw:.3f} base; NEGATIVE CONTROL OK +1x {dwc:.3f} <0.6")
APU_Z=21.90
_apu=(surface_at(stations,194.1,2)+surface_at(stations,194.1,3))/2
print(f"R5e APU_Z {APU_Z:.2f} vs cone centre at x 194.1 {_apu:.3f}")
assert abs(APU_Z-_apu)<=.15, _apu
APU_R=.425
apu_flat={}


def flat_end(o):
    # Trial C: nozzle end faces x >= 194.24 with n.x > 0.98 (mm2).
    return sum(p.area for p in o.data.polygons if p.center.x>=194.24 and p.normal.x>.98)


def band_widths(bands):
    # Gate T4(a): exposed z-width of each band from x 189 to 0.3 short of its end.
    (_,_,gl,gu,ge,_),(_,_,wl,wu,we,_),(_,_,dl,du,de,_)=bands
    worst=[]
    # C27: the green lower edge as band_rows cuts it (keel + GREEN_KEEL included).
    for lo,hi,x_end,keel in ((lambda x:max(edge(gl,x),keel_clear(x),surface_at(stations,x,2)+GREEN_KEEL),lambda x:edge(gu,x),ge,True),
                             (lambda x:edge(gu,x),lambda x:edge(wu,x),we,False),
                             (lambda x:edge(wu,x),lambda x:edge(du,x),de,False)):
        xx=[189+.2*i for i in range(int((x_end-.3-189)/.2+1e-6)+1)]
        worst.append(min(hi(x)-lo(x) for x in xx))
        assert all(surface_at(stations,x,3)>edge(du,x)+.3 for x in xx), "T4 dark band above the crown"
        assert not keel or all(surface_at(stations,x,2)<lo(x) for x in xx), "T4 keel inside the green band"
    return worst


_w=band_widths(BANDS)
_wc=band_widths((BANDS[0][:4]+(192.45,True),)+BANDS[1:])  # C27: control green run on to the dark-band end
print(f"T4(a) band widths green/white/dark {[round(v,3) for v in _w]} (control green to 192.45: {_wc[0]:.3f})")
assert min(_w)>=.6 and _wc[0]<.6, (_w,_wc)
c18_bands=((12.30,170,18.3),(14.78,166,18.95),(14.60,166,18.75),(15.45,166,19.2),(15.30,166,19.0),(17.75,166,19.9))
# A2.12: T4(d) band identity at x 100/150 (the sweep now starts at 150; levels unchanged forward).
_d=max(abs(edge(o,x,189)-edge(n,x)) for o,n in zip(c18_bands,[e for b in BANDS for e in b[2:4]]) for x in (100,150))
print(f"T4(d) band boundaries at x 100/150 vs c18: max diff {_d:.4f}")
assert _d<=.01
_gk,_gk_raw,_gk26=green_keel(BANDS[0][2],BANDS[0][4]),green_keel(BANDS[0][2],190.0,False),green_keel(c26_BANDS[0][2],c26_BANDS[0][4],False)
_gx=next(x for x in (100+.1*i for i in range(908)) if edge(c26_BANDS[0][2],x)-surface_at(stations,x,2)<.5)
print(f"R5e green - keel: {_gk:+.3f} to x {BANDS[0][4]} (>=0.5; ruled edge alone to x 190 {_gk_raw:+.3f}) "
      f"(control un-swept c26 bands on the new keel {_gk26:+.3f}, fails from x {_gx:.1f})")
assert _gk>=.5 and _gk26<.5, (_gk,_gk26)
_cd=min(surface_at(stations,x,3)-edge(BANDS[2][3],x) for x in (100+.1*i for i in range(925)))
print(f"R5e crown - dark upper edge min {_cd:+.3f}")


for side,obj in (("L",body),("R",right)):
    group="Fuselage_"+side
    sign=-1 if side=="L" else 1
    if not draft:
        # Wing-root landing lights in the leading edge.
        for yy in (12,14):
            le=rows_at(root_data,yy,1)
            zl=rows_at(root_data,yy,3)+.34*rows_at(root_data,yy,4)
            if C33:
                zl=root_skin.root_skin(le,yy,0.)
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
        # FINAL-B B3: fin ring + stripes as through-thickness stepped panels per FIN_LIVERY (fin_livery.json); each
        # half's panel runs from 0.05 past the split plane to the skin, so the welded colour region spans both skins.
        # HELD for FINAL-H: the per-layer B3 livery is built only with C29_FIN_LIVERY=b3; default = B1 (C28 polygons,
        # through-thickness from 0.05 past the split plane).
        if os.environ.get("C29_FIN_LIVERY","b3")=="b3":
            # FINAL-H H1: one cutter per colour (disjoint region prisms unioned), partitioned from the fin solid.
            ys=sorted((-.05*sign,8*sign))
            for slot_ in sorted({q[0] for q in FIN_LIVERY_POLYS}):
                cut_=None
                for s2,poly_,src_ in FIN_LIVERY_POLYS:
                    if s2!=slot_: continue
                    pr=panel("Fin livery",poly_,*ys)
                    if cut_ is None: cut_=pr
                    else: union(cut_,pr)
                add(group,partition(obj,cut_),slot_,"Fin stripe")
        else:
            ring=panel("Fin ring",arc,*sorted((-.05*sign,8.1*sign)))
            boolean(ring,box("Fin ring clip",160,190,-10,10,0,27.5),'DIFFERENCE')
            add(group,partition(obj,ring),4,"Fin ring")
            d=Vector((28.4,22.3)).normalized(); n=Vector((d.y,-d.x))
            for o0,o1,slot in ((6.0,7.1,4),(7.6,8.5,2),(9.0,10.1,4),(10.6,11.5,2)):
                quad=[]
                for o,zz in ((o0,27.5),(o0,56),(o1,56),(o1,27.5)):
                    p=Vector((162,32))+n*o
                    p=p+d*((zz-p.y)/d.y)
                    quad.append((p.x,zz))
                add(group,partition(obj,panel("Fin stripe",quad,*sorted((-.05*sign,8*sign)))),slot,"Fin stripe")
        part=add(group,partition(obj,clone(anti_glare_form)),4,"Anti-glare panel")
        # The visor tail is narrower than it is deep: its normal rays leave
        # through the lower side wall, which then bounds the inlay.
        normal_depth(part,lambda x,y:skin_p(x,sign*y),
                     [((a[0]+b[0])/2,(a[1]+b[1])/2) for a,b in zip(cockpit_info["upper"],cockpit_info["lower"])
                      if NO2_AFT_X+.05<=a[0]<=16.2-.25],any_face=True)
        print("GLAZING DEPTH %s: %s mm along the skin normal (No. 1-3, visor tail)"%(side,depths))
        if min(depths)<.3:
            raise ValueError(f"Flight deck glazing or visor inlay too shallow: {depths}")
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
        noz=partition(obj,box("APU nozzle",193.25,195.5,-2,2,APU_Z-2.2,APU_Z+2.3))
        add(group,noz,4,"APU nozzle")
        c_noz=partition(ctl,box("APU nozzle",193.25,195.5,-2,2,APU_Z-2.2,APU_Z+2.3))
        apu_flat[side]=(flat_end(noz),flat_end(c_noz))
        remove(c_noz)
        remove(ctl)
    # C27 PN fix: a band edge 0.2 under the raised aft pin hole (z 20) left a sub-bead colour sliver whose wall stood
    # 0.11 into the hole (PN-gcode 0.913 < 0.95). A hidden collar r 2.025 (hole + 1.0, room for two full walls), 3.2 deep
    # from the split face, is held out of the band cutters and returned to the base body (aft hole only; 31/124 pass as
    # they are). The joint (holes, pins) is unchanged; the collar stays >= 0.79 inside the skin (PN-collar line).
    collars=[]
    if False:
        _cw=min(cover.find_nearest(Vector((px+r*math.cos(a),sign*y,pz+r*math.sin(a))))[3] for px,pz in PIN_HOLES[2:]
                for a in (math.tau*j/24 for j in range(24)) for y in (1,2,3.2) for r in (PIN["d"]/2+1.0,))
        print(f"PN-collar {side}: collar to skin {_cw:.3f} (>=0.6, colour unchanged at the skin)")
        assert _cw>=.6, _cw
        # Control: a collar grown 0.6 (r hole + 1.6) would reach the coloured skin layer and must fail.
        _cc=min(cover.find_nearest(Vector((px+r*math.cos(a),sign*y,pz+r*math.sin(a))))[3] for px,pz in PIN_HOLES[2:]
                for a in (math.tau*j/24 for j in range(24)) for y in (1,2,3.2) for r in (PIN["d"]/2+1.6,))
        assert _cc<.6, _cc
        print(f"NEGATIVE CONTROL OK: PN-collar {side} r hole+1.6 -> {_cc:.3f} (<0.6, fails)")
    for name,slot,lower,upper,x_end,keel in BANDS:
        stripe_part=add(group,partition(obj,band(name,lower,upper,x_end,keel)),slot,name)
    for c in collars:
        union(obj,c)
    add(group,obj,1)
    if C31_WINDOWS and not draft:
        # Partition only the dark band, after all other volumes (stable STL names).
        assert name=="Dark upper band" and slot==4
        cutter=shells("Cabin windows",[([[p-n*.8 for p in pts],[p+n*.12 for p in pts]],False)
                                       for _,pts,(_,n) in window_sites[side]+door_window_sites[side]])
        add(group,partition(stripe_part,cutter),3,"Cabin windows")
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


T3_SKIPPED=[]


def skin_dev(trees,xs_,phis):
    # Gate T3: inward radial rays from 3 mm outside the analytic skin.
    # C27 R7: the stab root now sits on the cone side at x 188.9-190.1; rays whose skin point lies within 0.30
    # of the root section's z band are skipped (logged), as the rays avoid every other appendage.
    devs=[]
    for x in xs_:
        for sign in (-1,1):
            for f in phis:
                p,n,_=skin(x,math.radians(f) if sign>0 else math.pi-math.radians(f))
                sb=stab_root_band(x)
                if sb and sb[0]-.3<=p.z<=sb[1]+.3:
                    T3_SKIPPED.append((x,f,sign))
                    continue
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
    phis=(-75,-60,-30,0,20,45,60)
    dev=skin_dev(trees,(188.9,189.5,190.1),phis)
    print(f"T3 rays skipped at the stab root band: {sorted(set((x,f) for x,f,_ in T3_SKIPPED))} of {len(phis)*6} per side pair")
    assert len(T3_SKIPPED)<=len(phis)*6/2, T3_SKIPPED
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
    # C27 R5e: witness levels re-registered to the swept bands (white upper edge wu at the tail: c26 19.45, now
    # edge(BANDS[1][3])); same offsets -0.12/-0.08/-0.04 and detector +0.15. Rays start at |y| 1.8, inboard of the
    # raised stab trailing edge (te 192.39 at |y| 1.8), outboard of the cone (half-breadth 1.33).
    hook,hdet=[],[]
    wu=edge(BANDS[1][3],192.4)
    for sy in (1,-1):
        for x in (192.41,192.44):
            for z in (wu-.12,wu-.08,wu-.04):
                h=first_hit(trees,Vector((x,1.8*sy,z)),Vector((0,-sy,0)))
                if not h or h[2]!=1 or not 1.0<abs(h[1].y)<1.5:
                    hook.append((x,sy,round(z,3),h and h[2],h and round(abs(h[1].y),3)))
            h=first_hit(trees,Vector((x,1.8*sy,wu+.15)),Vector((0,-sy,0)))
            hdet.append(bool(h and h[2]==4))
    print(f"T4(f) hook witness: {len(hook)} dark hits / 12 {hook}; detector at z {wu+.15:.2f} sees dark {sum(hdet)}/4")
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
    if C33:
        assert min(ys)*C30_S>=66.
        print("C33 DH: existing stations all outboard of seam; first Y",min(ys)*C30_S)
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
    ok_dh=lambda d:6.3<=d[0]<=7.3 and 4.65<=d[1]<=5.25   # FINAL-J J4c: upper 4.95 +-0.30 (C20 window 3.6-4.6 retired)
    ok_cowl=lambda c:all((3.23<=z<=3.88) if g.endswith("In") else (5.16<=z<=6.03) for g,z in c.items())
    # C29: B7's ruled upper contour raises the upper-envelope slope above the C20 window. Strict by default; the
    # C29_DH_UPPER=report flag (iteration builds only) prints the conflict and checks every other DH predicate.
    _dhu=[d[1] for d in dh.values()]
    if os.environ.get("C29_DH_UPPER")=="report" and not all(3.6<=u<=4.6 for u in _dhu):
        print(f"DH-UPPER CONFLICT (B7 vs C20 window 3.6-4.6): upper slopes {_dhu} -- NOT A PASS, needs a lead ruling")
        ok_dh=lambda d:6.3<=d[0]<=7.3
    assert all(map(ok_dh,dh.values())) and ok_cowl(cowl) and abs(span-168.802)<=.01, (dh,cowl,span)
    ok_dh=lambda d:6.3<=d[0]<=7.3 and 4.65<=d[1]<=5.25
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
            if C33:
                o=Vector(R33.point(x,y,24.13644695,sg))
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
        if C33:
            pts=[(x,y) for x in (162.35,171.91,181.46) for y in (30.2,35.,39.2)]
        mw[side]=[(outer(x,y,1)[1]-outer(x,y,1)[0],outer(x,y,-1)[0]-outer(x,y,-1)[1]) for x,y in pts]
        if C33:
            mw[side+"c"]=[r-2. for r,f in mw[side]]
        else:
            mw[side+"c"]=[outer(x,y,1)[1]-13.37 for x,y in pts+[(85.82,13.47),(85.82,16),(85.82,18.0)] if outer(x,y,1)[1] is not None]
    roof=min(w[0] for s in "LR" for w in mw[s])
    floor=min(w[1] for s in "LR" for w in mw[s])
    roof_c=min(min(mw[s+"c"]) for s in "LR")
    print(f"MW: mortise roof wall {roof:.3f}, floor wall {floor:.3f} (>=0.55; control unshortened box roof {roof_c:.3f})")
    if C33:
        # AM1 MW' is on the installed mortise, in final mm and along the
        # mortise normals. Keep the legacy vertical-ray reading for comparison.
        print("C33 MW legacy vertical witness only",roof*C30_S,floor*C30_S)
    else:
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
    if C31_BELLY!=0.:
        # C31 FINAL-B B3: KP control = the ruled-then-replaced forward blend 49.5 -> 87.0 (x160), applied analytically to the
        # built keel (lower lobe at the centreline, sin a = -1: the keel drops by exactly -Delta/scale * w).
        kel_r={x:v-(-C31_BELLY/_C31_SB)*(belly_w(x,(49.5,87.0,270.0,307.5))-belly_w(x)) for x,v in kel.items()}
        dkr,okkr=kp(kel_r)
        print(f"KP-C31: blend {C31_BELLY_X[0]:g}->{C31_BELLY_X[1]:g} x32 {dk[32]:+.4f} (+-0.30); control ruled blend 49.5->87.0 "
              f"x32 {dkr[32]:+.4f} (w {belly_w(32.,(49.5,87.0,270.0,307.5)):.3f})")
        assert not okkr, dkr
        print("NEGATIVE CONTROL OK: KP 49.5->87.0 blend fails")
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
    # C27 R5: the aft body x > 121 is re-lofted by ruling; the freeze holds on the constant section x 69-121.
    frz=max([abs(crn[x]-c20c[x]) for x in NP_X if 69<=x<=121]+[abs(kel[x]-c20k[x]) for x in NP_X if 69<=x<=121 and not sock(x)])
    if C31_BELLY!=0.:
        # C31 Z2 (FINAL F5): the crown stays frozen; the keel must equal the frozen c20 keel moved by exactly the ruled
        # analytic change of the lowest underside: min(barrel keel lowered Delta(x)/scale, fairing bottom lowered
        # C31_FAIR/scale) - min(C30 barrel keel, C30 fairing bottom). Any other keel change still fails at 0.01.
        # Control: the frozen keel fails.
        def bex(x):
            lo=profile(x)[1]-belly_d(x)
            lo0=lo-C31_BELLY/_C31_SB*belly_w(x)
            if 52<x<138:
                fb=surface_at(fairing_stations,x,2)
                return min(lo,fb)-min(lo0,fb-C31_FAIR/C30_S)
            return lo-lo0
        kx=[x for x in NP_X if 69<=x<=121 and not sock(x)]
        frz=max([abs(crn[x]-c20c[x]) for x in NP_X if 69<=x<=121]+[abs(kel[x]-(c20k[x]+bex(x))) for x in kx])
        frz_k0=max(abs(c20k[x]-(c20k[x]+bex(x))) for x in kx)
        print("NO-C31 keel dev by x: "+" ".join(f"x{x:g} {kel[x]-(c20k[x]+bex(x)):+.3f}/{kel[x]-c20k[x]:+.3f}" for x in kx))
        print(f"NO-C31: crown frozen, keel = c20 keel + belly Delta/scale on x 69-121: max dev {frz:.4f} (<=0.01); "
              f"control frozen c20 keel {frz_k0:.4f}")
        assert frz<=.01 and frz_k0>.01, (frz,frz_k0)
        print("NEGATIVE CONTROL OK: NO-C31 frozen keel fails")
    run_ok=lambda r,f:all(RUN[x][0]<=r[x]<=RUN[x][1] for x in RUN) and all(abs(r[x])<=.03 for x in (16,16.25,16.5)) and f<=.01
    sh=dict(crn)
    sh[80.]+=.05
    frz_sh=max(abs(sh[x]-c20c[x]) for x in NP_X if 69<=x<=121)
    run20={x:0. for x in run}
    print("NO: runout vs frozen c20 crown "+" ".join(f"x{x} {v:+.3f}" for x,v in run.items())+
          f"; x 69-121 crown/keel freeze {frz:.4f} (<=0.01; keel excl. stand socket); "
          f"controls: aft shift +0.05 at x80 {frz_sh:.3f}, c20 nose x13 {run20[13]:+.3f}")
    assert run_ok(run,frz) and not run_ok(run,frz_sh) and not run_ok(run20,0), (run,frz)
    print("NEGATIVE CONTROL OK: SP-C, SP-S, KP, HP and NO-runout controls all fail")

print("G9: socket roof wall / E "+", ".join(f"{g[5:]} {w:.3f}/{e:.3f}" for g,(w,e) in g9.items())+
      f" (>=0.70 / >=1.30; control c19 D 2.83 at the wing: roof {min(g9c[g] for g in g9c if 'Wing' in g):.3f})")
if C33:
    checked33("G9",all(w>=.70 and e>=1.30 for w,e in g9.values()),
              min(g9c[g] for g in g9c if "Wing" in g)>=.70,f"{g9}, full 2.83 {g9c}")
else:
    assert all(w>=.70 and e>=1.30 for w,e in g9.values()) and min(g9c[g] for g in g9c if "Wing" in g)<.70
# ---------------------------------------------------------------------------
# C29 B1: one-piece Fuselage. Weld every L/R pair of colour volumes across y = 0 (C26 A1 weld, ported: EXACT ->
# MANIFOLD -> JOIN; keep the first with 0 same-slot seams, 0 non-manifold edges, |dV| <= 0.1 % and fewer islands).


# ---------------------------------------------------------------------------
# c26 A1: weld every L/R pair of colour volumes across y = 0 into one Fuselage.
def _verts(o):
    return [o.matrix_world@v.co for v in o.data.vertices]


def _y0_faces(o):
    return sum(all(abs((o.matrix_world@o.data.vertices[i].co).y)<1e-5 for i in p.vertices) for p in o.data.polygons)


def _vol(o):
    bm=bmesh.new()
    bm.from_mesh(o.data)
    v=bm.calc_volume(signed=True)
    bm.free()
    return v


def _bvh_w(o):
    mw=o.matrix_world
    return BVHTree.FromPolygons([mw@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])


_BVH_CACHE={}


def _inside_w(o,p):
    """Ray parity along two skew directions (both must agree)."""
    key=(id(o),len(o.data.vertices),len(o.data.polygons))
    t=_BVH_CACHE.get(key) or _BVH_CACHE.setdefault(key,_bvh_w(o))
    res=[]
    for d in (Vector((.577,.211,.789)).normalized(),Vector((-.433,-.719,.543)).normalized()):
        n=0;q=p.copy()
        while True:
            loc,nrm,i,dist=t.ray_cast(q,d)
            if loc is None:
                break
            n+=1;q=loc+d*1e-5
        res.append(n%2==1)
    return res[0] and res[1]


def _y0_same_slot(objs,eps=.002):
    """Every remaining y = 0 polygon of a Fuselage volume: probe +-eps in y at its centre. A face is a same-slot
    seam if the probe on the far side lies inside the same object or inside another volume of the same slot.
    Faces against a different slot (colour boundary on the centreline) or against air are legitimate."""
    bad=[];legit=0
    for o,slot in objs:
        mw=o.matrix_world
        bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(mw)
        y0=[f for f in bm.faces if all(abs(v.co.y)<1e-5 for v in f.verts)]
        tris=bmesh.ops.triangulate(bm,faces=y0)["faces"] if y0 else []
        cents=[(sum((v.co for v in f.verts),Vector())/3,f.calc_area()) for f in tris]
        bm.free()
        for c,area in cents:
            if area<1e-6:
                continue
            qa,qb=c+Vector((0,-eps,0)),c+Vector((0,eps,0))
            ia,ib=_inside_w(o,qa),_inside_w(o,qb)
            if ia and ib:
                bad.append((o["source_feature"],slot,tuple(round(v,3) for v in c),round(area,4),"internal"))
                continue
            q=qb if ia else qa
            other=[o2["source_feature"] for o2,s2 in objs if o2 is not o and s2==slot and _inside_w(o2,q)]
            if other:
                bad.append((o["source_feature"],slot,tuple(round(v,3) for v in c),round(area,4),other[0]))
            else:
                legit+=1
    return bad,legit


def _nonmanifold(o):
    bm=bmesh.new(); bm.from_mesh(o.data)
    n=sum(not e.is_manifold for e in bm.edges)
    bm.free()
    return n


def _join_weld(a,b):
    """Third weld path for mirror-matched halves: join, merge coincident vertices, delete the paired y = 0 faces
    (identical on both halves by construction) and keep the result only if it is closed and manifold."""
    c=clone(a);d=clone(b)
    bpy.ops.object.select_all(action='DESELECT')
    c.select_set(True);d.select_set(True);bpy.context.view_layer.objects.active=c
    bpy.ops.object.join()
    bm=bmesh.new();bm.from_mesh(c.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
    y0=[f for f in bm.faces if all(abs(v.co.y)<1e-6 for v in f.verts)]
    bmesh.ops.delete(bm,geom=y0,context='FACES_ONLY')
    loose=[e for e in bm.edges if not e.link_faces]
    bmesh.ops.delete(bm,geom=loose,context='EDGES')
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_edges],context='VERTS')
    bm.to_mesh(c.data);bm.free();c.data.update()
    return c


def _purge_internal_y0(o,eps=.01):
    """Residual zero-thickness y = 0 sheets left inside a welded volume: merge coincident vertices on y = 0, delete
    every y = 0 face whose both sides are material, then dissolve loose geometry. Accepted only if the result is
    manifold and the volume is unchanged to 1e-6 relative."""
    v0=_vol(o)
    bm=bmesh.new(); bm.from_mesh(o.data)
    yv=[v for v in bm.verts if abs(v.co.y)<1e-5]
    bmesh.ops.remove_doubles(bm,verts=yv,dist=2e-5)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    _BVH_CACHE.clear()
    bm=bmesh.new(); bm.from_mesh(o.data)
    kill=[]
    for f in bm.faces:
        if all(abs(v.co.y)<1e-5 for v in f.verts):
            c=f.calc_center_median()
            if _inside_w(o,c+Vector((0,eps,0))) and _inside_w(o,c-Vector((0,eps,0))):
                kill.append(f)
    bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
    loose=[e for e in bm.edges if not e.link_faces]
    bmesh.ops.delete(bm,geom=loose,context='EDGES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_edges],context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    _BVH_CACHE.clear()
    nm,v1=_nonmanifold(o),_vol(o)
    print(f"A1 purge {o['source_feature']}: {len(kill)} internal y = 0 faces deleted, non-manifold edges {nm}, volume {v0:.4f} -> {v1:.4f}")
    assert nm==0 and abs(v1-v0)<=1e-6*abs(v0)+1e-6, (nm,v0,v1)
    return f"purge{len(kill)}"


def _snap_y0(a,b,tol=1e-4):
    """Before welding, make the two split faces bit-identical: every y = 0 vertex gets y = 0.0 exactly and each of b's
    y = 0 vertices within tol (1e-4 mm) of one of a's is moved onto it. Returns the number snapped and the max move."""
    from mathutils.kdtree import KDTree
    av=[v for v in a.data.vertices if abs(v.co.y)<1e-5]
    for v in av:
        v.co.y=0.0
    kd=KDTree(len(av))
    for i,v in enumerate(av):
        kd.insert(v.co,i)
    kd.balance()
    n=0;mx=0.
    for v in b.data.vertices:
        if abs(v.co.y)<1e-5:
            v.co.y=0.0
            co,i,d=kd.find(v.co)
            if co is not None and 0<d<=tol:
                v.co=co.copy(); n+=1; mx=max(mx,d)
    a.data.update(); b.data.update()
    return [n,round(mx,6)]

_L,_R=groups.pop("Fuselage_L"),groups.pop("Fuselage_R")
_ctl_seams,_=None,None
assert len(_L)==len(_R), (len(_L),len(_R))
_ctl_seams,_=_y0_same_slot(_L+_R)
groups["Fuselage"]=[]
fuse_log=[]
_y0_before=_y0_after=0
_a1_fail=False
_weld_ctl=None


def _mesh_clean(o,amax=1e-4):
    """Exporter-equivalent clean of a fin colour piece: drop twin faces, triangulate (BEAUTY), merge vertices at 1e-6, then
    delete dangling sliver triangles (>= 2 boundary edges, area <= amax); returns (slivers dropped, non-manifold edges)."""
    bm=bmesh.new();bm.from_mesh(o.data)
    seen={}
    for f in bm.faces:
        seen.setdefault(frozenset(v.index for v in f.verts),[]).append(f)
    twins=[f for fs in seen.values() if len(fs)>1 for f in fs]
    if twins:
        bmesh.ops.delete(bm,geom=twins,context='FACES')
    bmesh.ops.triangulate(bm,faces=list(bm.faces),ngon_method='BEAUTY')
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-6)
    n=0
    for _ in range(5):
        bad=[f for f in bm.faces if sum(len(e.link_faces)==1 for e in f.edges)>=2 and f.calc_area()<=amax]
        if not bad:
            break
        n+=len(bad)
        bmesh.ops.delete(bm,geom=bad,context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    nm=sum(not e.is_manifold for e in bm.edges)
    bm.to_mesh(o.data);o.data.update()
    bm.free()
    return n,nm


def _islands(o):
    bm=bmesh.new();bm.from_mesh(o.data);bm.faces.ensure_lookup_table()
    seen=set();n=0
    for f in bm.faces:
        if f.index in seen:
            continue
        n+=1;stack=[f]
        while stack:
            g=stack.pop()
            if g.index in seen:
                continue
            seen.add(g.index)
            for e in g.edges:
                stack.extend(h for h in e.link_faces if h.index not in seen)
    bm.free()
    return n


def _exports(o):
    # The weld must also survive the exporter (twin removal + triangulation): run16-27 Shell/1 passed the bmesh check as
    # MANIFOLD but exported with 12 open edges at the fin/tailplane colour borders.
    import tempfile
    try:
        with tempfile.TemporaryDirectory(dir=str(out)) as td:
            export_mesh(o,Path(td)/"w.stl")
        return True
    except ValueError:
        return False


def _weld_try(a,b,sa):
    va,vb=_vol(a),_vol(b);ni=_islands(a)+_islands(b)
    tries=[]
    for path in ('EXACT','MANIFOLD','JOIN'):
        if path=='JOIN':
            ax=_join_weld(a,b)
        else:
            ax,bx=clone(a),clone(b)
            boolean(ax,bx,'UNION',solver=path)
        sv,sn,nm,nis=_vol(ax),len(_y0_same_slot([(ax,sa)])[0]),_nonmanifold(ax),_islands(ax)
        tries.append((path,round(sv,4),sn,nm,f"{nis}/{ni}"))

        if sn==0 and nm==0 and abs(sv-va-vb)<=1e-3*(va+vb) and nis<ni:
            if _exports(ax):
                return ax,path,tries
            tries.append((path,"export-fail"))
        remove(ax)
    return None,None,tries


def _weld_control(a,b,sa):
    """D27-3 control: an R half moved 0.01 off y = 0, and an L half with 4 injected non-manifold edges, must both be
    rejected by EXACT, MANIFOLD and JOIN."""
    res={}
    bo=clone(b)
    for v in bo.data.vertices:
        v.co.y+=.01
    bo.data.update()
    r,p,t=_weld_try(a,bo,sa);res["offset_0.01"]=(p,t)
    if r: remove(r)
    remove(bo)
    an=clone(a)
    bm=bmesh.new();bm.from_mesh(an.data);bm.faces.ensure_lookup_table()
    f0=next(f for f in bm.faces if min(abs(v.co.y) for v in f.verts)>.2)
    f1=next(h for e in f0.edges for h in e.link_faces if h is not f0)
    bmesh.ops.delete(bm,geom=[f0,f1],context='FACES_ONLY')
    bm.to_mesh(an.data);bm.free();an.data.update()
    nm0=_nonmanifold(an)
    r,p,t=_weld_try(an,b,sa);res[f"nonmanifold_{nm0}"]=(p,t)
    if r: remove(r)
    remove(an)
    return res


for (a,sa),(b,sb) in zip(_L,_R):
    fa,fb=a["source_feature"],b["source_feature"]
    norm=lambda f:re.sub(r"\.\d{3}$","",f.replace("Fuselage_L_","Fuselage_").replace("Fuselage_R_","Fuselage_"))
    assert sa==sb and norm(fa)==norm(fb), (fa,fb)
    fa=norm(fa)
    touch=min(abs(p.y) for p in _verts(a))<1e-5 and min(abs(p.y) for p in _verts(b))<1e-5
    if touch:
        va,vb=_vol(a),_vol(b)
        _y0_before+=_y0_faces(a)+_y0_faces(b)
        # MANIFOLD union leaves coincident face pairs where the two split faces do not share vertices
        # (T-junctions); EXACT welds them. Try EXACT on a copy first and keep whichever leaves no seam.
        _snapped=_snap_y0(a,b)
        if DEBUG_WELD:
            (out/"debug").mkdir(exist_ok=True)
            export_mesh(a,out/"debug"/f"{len(fuse_log)}_{fa}_L.stl"); export_mesh(b,out/"debug"/f"{len(fuse_log)}_{fa}_R.stl")
        # D27-3: EXACT, MANIFOLD, JOIN in that order; keep the first with 0 seams, 0 non-manifold edges,
        # |dV| <= 0.10 % and fewer islands than the two halves (the weld must actually join them).
        if _weld_ctl is None and fa=="Fin stripe":
            _weld_ctl=_weld_control(a,b,sa)
        ax,solver_used,tries=_weld_try(a,b,sa)
        if ax is None:
            # C29 B3: the fin colour pieces carry concave n-gons at region corners; as exported (twin-free, triangulated,
            # coincident vertices merged at 1e-6) they leave dangling sliver triangles (area <= 1e-4 mm2, no volume).
            # Weld the cleaned copies (run17 debug STLs: EXACT then closes with |dV| 0).
            a2,b2=clone(a),clone(b)
            cl=(_mesh_clean(a2),_mesh_clean(b2))
            ax,solver_used,tries2=_weld_try(a2,b2,sa)
            tries=tries+[("CLEAN",cl)]+tries2
            print("A1 fin weld on cleaned pieces:",fa,sa,cl,tries2)
            if ax is not None:
                va,vb=_vol(a2),_vol(b2)
                solver_used+="+clean"
            remove(a2);remove(b2)
        if ax is not None:
            remove(a); remove(b); a=ax; a.name=fa
        if solver_used is None:
            print("A1 WELD FAIL both solvers",fa,sa,round(va,4),round(vb,4),tries)
            _a1_fail=True
            union(a,b); solver_used="FAILED"
        vu=_vol(a)
        n0=_y0_faces(a)
        _y0_after+=n0
        fuse_log.append(dict(feature=fa,slot=sa,path=solver_used,tries=tries,snapped=_snapped,vol_l=round(va,4),vol_r=round(vb,4),vol=round(vu,4),y0_faces=n0))
        # G1 volume budget is +-0.5% on the whole kit; per pair the union must conserve volume to 0.1%.
        if abs(vu-va-vb)>1e-3*(va+vb):
            print("A1 WELD FAIL volume",fa,sa,round(va,4),round(vb,4),round(vu,4))
            _a1_fail=True
        add("Fuselage",a,sa,fa)
    else:
        add("Fuselage",a,sa,fa)
        add("Fuselage",b,sb,fb)


_seams,_legit=_y0_same_slot(groups["Fuselage"])
_seams10,_=_y0_same_slot(groups["Fuselage"],eps=.01)
print(f"A1 probe at eps 0.010: {len(_seams10)} flags, total {sum(b[3] for b in _seams10):.4f} mm2 (eps 0.002: {len(_seams)})")
print(f"A1: {len(fuse_log)} L/R pairs welded across y = 0 ({_y0_before} split-face polygons before, {_y0_after} after: "
      f"{len(_seams)} same-slot, {_legit} colour-boundary/air); {len(groups['Fuselage'])} Fuselage volumes; 0 pin holes")
for b in _seams:
    print("A1 SEAM",b)
print("A1 fuse_log",fuse_log)
assert not _seams and _y0_before>0 and not _a1_fail
assert len(_ctl_seams)>0
print("A1 weld paths: "+", ".join(f"{e['feature']}/{e['slot']}={e['path']}" for e in fuse_log))
print(f"A1 weld control: {_weld_ctl}")
assert _weld_ctl and all(p is None for p,_ in _weld_ctl.values()), _weld_ctl
print("NEGATIVE CONTROL OK: D27-3 weld rejects an R half 0.01 off y = 0 and an L half with injected non-manifold edges "
      "on all three paths (EXACT, MANIFOLD, JOIN)")
print(f"NEGATIVE CONTROL OK: A1 seam probe on the unwelded C25-style L/R halves finds {len(_ctl_seams)} same-slot y = 0 seams "
      f"(area {sum(b[3] for b in _ctl_seams):.1f} mm2; welded 0)")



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
    if group=="Fuselage":
        rot=I    # C29 B1: one-piece body prints upright, keel down, at identity
    elif group.startswith("Fuselage"):
        rot=rotation("X",90 if group.endswith("R") else -90)
    elif group.startswith("Wing"):
        rot=rotation("X",7.0 if group.endswith("L") else -7.0)
    elif group.startswith("Engine"):
        rot=rotation("Y",-90)
    elif group.startswith("Gear_"):
        # C27: mains print on their outboard face, the nose on its starboard face (o=+1).
        rot=rotation("X",-90 if group.startswith("Gear_R") or group=="Gear_Nose" else 90)
    elif group=="Stand":
        # Base flat on the bed; the neck prints vertically, the S-curve at most 33 deg off it.
        rot=rotation("Y",STAND_PITCH)
    else:
        rot=I
    layout[group]=[list(row) for row in rot]
# A1 gauge: its own STL outside the kit groups (white, printed top-plane down).
gauge_info.update(stl="Gear_Gauge.stl",slot=1,volume_mm3=round(export_mesh(gauge,out/"stl"/"Gear_Gauge.stl"),4))
remove(gauge)
# C31 Z2 / FINAL-B B3: barrel loft export for c31belly.py (installed mm): section() H, W, crown, bottom, max-breadth waterline,
# with the ruled belly and the no-belly reference (d = 0) of the SAME build, every 2.5 mm x160, plus the blend stations.
def _c31_ring(x,d=None):
    P=section(x,d)
    ys=[abs(p[1]) for p in P]; zs=[p[2] for p in P]
    i=max(range(len(P)),key=lambda j:(ys[j],-abs(zs[j]-(max(zs)+min(zs))/2)))
    return [round(v*C30_S,5) for v in (2*ys[i],max(zs)-min(zs),max(zs),min(zs),zs[i])]
c31_belly=dict(stations_x160=C31_BELLY_X,delta=C31_BELLY,mode=C31_BELLY_MODE,fair=C31_FAIR,scale=C30_S,
               cols=["x160","w","W","H","crown","bottom","wl","W0","H0","crown0","bottom0","wl0"],
               rings=[[round(k*2.5,3),round(belly_w(k*2.5/C30_S),6)]+_c31_ring(k*2.5/C30_S)+_c31_ring(k*2.5/C30_S,0.)
                      for k in range(4,int(stations[-1][0]*C30_S/2.5)+1)])
(out/"geometry.json").write_text(json.dumps(dict(colors=colors,parts=stats,joints=joints,rotations=layout,gauge=gauge_info,
                                                c31_belly=c31_belly,
                                                stand=stand_info,grooves=groove_log,z6=z6_log,
                                                fg1=dict(enabled=bool(C30_Z6 and FG1),side=FG1_SIDE,top=FG1_TOP,residual=FG1_RES,blend=[.65,.75],
                                                         cargo_r_mm=CARGO_R_MM,tail_dx=TAIL_DX,tail_tip_dz=TAIL_TIP_DZ,ff4=C30_FF4,
                                                         pad_widen=PAD_WIDEN,pad_rim=PAD_RIM,samples=fg1_log),pins=PIN,d3=globals().get("geo_d3",{}),
                                                gear_doors=gear_door_log if not draft else [],
                                                door_windows={s:[[round(c,4) for c in (*c_,*n_)] for _,_,(c_,n_) in w]
                                                              for s,w in door_window_sites.items()},
                                                door_window_outlines={s:[[[round(c,4) for c in q] for q in door_outline[(x,sg)]] for x,_,_ in w]
                                                                      for (s,sg),w in zip((("L",-1),("R",1)),door_window_sites.values())}
                                                if not draft else {},
                                                engines=engine_axes,canoe_tabs=canoe_tabs,fan_ribs=fan_ribs,tire_contacts=tire_contacts,hubs=hubs,
                                                gear_features=gear_features,gear_variant=GEAR_VARIANT,gear_colours=GEAR_COLOURS,tyre_cores=tyre_core_log,gear=gear_log,key_support=key_support_log,gear_wells=gear_wells,
                                                nose_profile=nose_profile if not draft else {},
                                                acap_half_breadth=sorted(ACAP_HB.items()),apu_z=APU_Z,
                                                cockpit={g:cockpit_export(cockpit_info,s) for g,s in (("Fuselage_L",-1),("Fuselage_R",1))},
                                                windows={s:[[round(c,4) for c in (*c_,*n_)] for _,_,(c_,n_) in w]
                                                         for s,w in window_sites.items()}),
                                           indent=2)+"\n")
scene.world=bpy.data.worlds.new("Studio")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Boeing747.blend"))
KIT=["Fuselage","Wing_L","Wing_R","Engine_L_In","Engine_L_Out","Engine_R_In","Engine_R_Out",
     "Gear_Nose","Gear_L_Wing","Gear_R_Wing","Gear_L_Body","Gear_R_Body","Stand"]
assert sorted(groups)==sorted(KIT if not draft else KIT[:-1]), sorted(groups)
print("AIRFRAME:",len(groups),"assemblies;",len(joints),"joints")
if C33:
    assert all("PASS / NEGATIVE CONTROL OK" in row for row in c33_checks), "C33 blocker: see root-gates.txt"
