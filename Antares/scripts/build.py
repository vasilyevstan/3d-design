"""Private early-1990s sedan study. Blender 5.x; millimetres, nose at -X."""
import bisect
import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import intersect_point_tri_2d
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("ANTARES_OUT", HERE.parent)).resolve()
ROOT.mkdir(parents=True,exist_ok=True)
shell_only = "--shell-only" in sys.argv
# Round 16 study flags: the side glass, windscreen and backlight panes are on unless --no-glass; the cabin and engine-bay
# parts are kept (a hidden collection) and shown only with --show-interior.
no_glass = "--no-glass" in sys.argv
show_interior = "--show-interior" in sys.argv
sys.path.insert(0, str(HERE))
from math import cos, sin, pi, sqrt

SCENE = bpy.context.scene
if not bpy.app.background:
    raise RuntimeError("Run the generator in a fresh background Blender; do not overwrite a live scene")
bpy.ops.wm.read_factory_settings(use_empty=True)
SCENE = bpy.context.scene
SCENE.name = "Antares | private sedan study"
SCENE.unit_settings.system = "METRIC"
SCENE.unit_settings.scale_length = 0.001
SCENE.unit_settings.length_unit = "MILLIMETERS"
SCENE.render.engine = "CYCLES"
SCENE.cycles.samples = 12
SCENE.cycles.use_denoising = True
SCENE.render.resolution_x, SCENE.render.resolution_y = 1200, 780
SCENE.render.resolution_percentage = 100
SCENE.world = bpy.data.worlds.new("Softbox studio")
SCENE.world.use_nodes = True
SCENE.world.node_tree.nodes["Background"].inputs[0].default_value = (.65, .71, .8, 1)
SCENE.world.node_tree.nodes["Background"].inputs[1].default_value = .55


def mat(name, rgb, metallic, roughness):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    shader = m.node_tree.nodes.get("Principled BSDF")
    for k, v in (("Base Color", (*rgb, 1)), ("Metallic", metallic), ("Roughness", roughness)):
        shader.inputs[k].default_value = v
    if name.startswith("01"):
        shader.inputs["Specular IOR Level"].default_value = .3   # satin PLA: keep the roof reading dark green
        shader.inputs["Coat Weight"].default_value = .24
        shader.inputs["Coat Roughness"].default_value = .28
    return m


MATS = {"green": mat("01 • Midnight pine satin", (.0056, .0185, .0116), .16, .37),
        "black": mat("02 • Graphite / rubber", (.023, .026, .03), .03, .62),
        "silver": mat("03 • Satin aluminium", (.49, .54, .58), .08, .45),   # c21 item 1: satin pigmented plastic, not a mirror
        "red": mat("04 • Garnet lens", (.092, .007, .011), .09, .32),
        "lens": mat("05 • Clear lamp lens", (.80, .82, .84), 0.0, .18)}   # c22 I1: headlamp lens faces only; they still print (and export) as silver
MATS["red"].node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value=.22
# Render-only finish for black-PLA glazing (the slicer still takes these parts as "black").
GLAZING = mat("02 • Graphite / glazing", (.004, .005, .006), 0, .18)
GLAZED = ("Windscreen", "Rear screen", "glass", "quarter light", "B-pillar", "lamp lens", "lamp bridge")
SMOKE = mat("02 • Smoked lamp panel", (.004,.003,.004), .02, .38)
SMOKE.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value=.18
groups, cols, rigs = {}, {}, {}
# Saved 3D-view and camera clip. 1 BU is 1 mm, so Blender's stock 0.01 near clip leaves ~0.5 mm of depth resolution at
# 300 mm and makes the sub-millimetre trim shells z-fight (crackle, white patches). 0.5 keeps ~0.01 mm.
CLIP_NEAR, CLIP_FAR = 0.5, 2000
# Per-side running clearances. Substitute measured coupon choices before a production print.
FIT = {"door": .40, "lid": .40, "wheel": .40}
BOOT_X=51.5
XF, XR = -27.4, 6.95   # door pivots (front, rear). The front door's shut line sits 1.75 ahead of XF; in the photographs it stands 2.55 mm further aft than the first draft had it
# W1 (round 16): the photographed tyre is 18.9 finished across, standing on its axis at 9.45 finished (9.2645 design; it was 9.6
# with 19.71 visible and the bottom clamped flat).
HUB_Z = 9.45/1.02002
# c7 O1: one axle datum for the wheels, their rig pivots and everything that follows the arch. The rear axle stands 87.300
# finished behind the front one (audited side camera; it was 40.8, a wheelbase of 89.048).
AX = (-46.5, 39.08623266232655)
# c20: I1 bonnet lip lowered with the lens (C18_A on), I2 roof front keys + pillar top (R1_A), I3 rear arch fore lip; each ships alone
C20_I1, C20_I2, C20_I3 = 0, 0, 1   # I1 OPEN (G3 top 0.540, no-slot, G2s v1200 after fallbacks XA .15/0, DL 1.10); I2 OPEN (G2 photo-side 0.779, photo-front 1.052; R1_A=1 fails _r1_pillar_check)
# c21: I1 silver read (MATS + compare palette/key; F2, G1 OPEN); I2 cabin roster OPEN (not built: self-check keeps the bench,
# bulkhead, shelf, tunnel, console and dash hidden and G2 then fails); I3 rear lower cover aft (cover-only field after r1_shift), I4 A-pillar surround inboard (y only); each ships alone
C21_I3, C21_I4 = 1, 0   # I4 OPEN: bA fixed the front gaps (0.335) but the trim reads jagged in the close-up and the side u1220 got worse; c22
C21_I3_ZLO = 10.0   # ruled F1: 9.5
C21_I3_CAP = (74.80, 74.99)   # finished x: smooth cap knee / limit, so the cover stays ahead of the strip's 75.000 (bake length datum)
# c22: I1 headlamp lens material (MATS "lens" on the lens slots; compare palette row "lens", emission 0.20), I2 cabin roster shown
# with the 9 body-crossing objects trimmed clear, I3 A-pillar surround depth as one C2 field D(s) along the trim centre line
# I2 is OPEN and reverted (0): bB (ruled planes + F1 on the bench back) passed G2 (-51.0 % / -67.9 %, 0 intersections), but the
# ruled > 0.90 volume floor cannot hold (dispute below at C22_I2_DISPUTE) and the packet's welded topology flags Rear bench back multi 2
# I3 is OPEN and reverted (0): G4/G4S passed (F2 foot seeds) but the close-ups show a mid-height jog in the trim and a sunken band on the pillar face
C22_I1, C22_I2, C22_I3 = 1, 0, 0
# c23: I1 the cabin per the c22 dispute ruling (C22_I2's ruled planes + F1, then a 0.002 mm weld on the Rear bench back F1 result);
# I2 the A-pillar depth as D(x) = Q(x) T(x), a rigid inboard move of the section and its coupled roster. Both OPEN (0): the weld
# cannot remove the bench back's two welded-edge errors (a sliver ear, not a near-duplicate), and the ruled field fails its own
# |D''| <= 0.15 bound (header taper) and cannot reach G4 at x -26 with T = 0 at the foot; see C23_I2 below and the c23 dispute
C23_I1, C23_I2 = 1, 0
# c23 retry (dispute-c23 ruling): I1 = bB cabin + scoped retriangulation of the bench back (c23_retri, weld withdrawn); I2 parked;
# C4 = the A-foot lower trim turn: the belt track drops by dz(x) and the sweep is re-solved tangent into it (c4_dz)
C23_C4=0; C4_L=1.00
# c27: 1a the bonnet crown re-fit to the audited photo-side camera (crown27 in bonnet_top), 1b the cowl/louvre top rising out of
# the bonnet line to the screen base (cowl27_top: panel, ribs and the L/R cowl slabs); each ships alone. ANTARES_C27_* override
# them for the gate's control builds only (WY1: crown27 without its side fade, the shut-moving control).
C27_1A=int(os.environ.get("ANTARES_C27_1A","0")); C27_1B=int(os.environ.get("ANTARES_C27_1B","1"))   # c27 1a held: DISPUTE (its crown fails the packet G-crown, CRV T +-0.30, by +0.73 at x -42)
C27_WY1=os.environ.get("ANTARES_C27_WY1","0")=="1"; C27_E1D=2.0   # ruled fallback 1 (applied after bA failed G27-F): E1 starts at d 2.0
# c28 (spec-c28): region rebuilds of the face and the wheels; each flag at 0 gives back 81daaac bit for bit
C28_FACE=int(os.environ.get("ANTARES_C28_FACE","1")); C28_WHEEL=int(os.environ.get("ANTARES_C28_WHEEL","1"))
C29_GLASS,C29_FLANK,C29_FACE2=(int(os.environ.get("ANTARES_C29_"+k,"1")) for k in ("GLASS","FLANK","FACE2"))   # c29 region flags
C29_REFL=int(os.environ.get("ANTARES_C29_REFL","0"))   # c29 2C-2 reflector bowls: off (owner: the bowls read as a dented lens; the lens stays as c28)
C30_TAIL,C30_SAIL,C30_FIX=(int(os.environ.get("ANTARES_C30_"+k,"1")) for k in ("TAIL","SAIL","FIX"))   # c30 region flags (spec-c30); 0 gives back 7f5fbc0
C30_TIDY=C30_TAIL and int(os.environ.get("ANTARES_C30_TIDY","1"))   # c30 owner fixes: dark lamp frames, short pipe stub, underbody closed
C31_HEADER,C31_NOSE,C31_FIX=(int(os.environ.get("ANTARES_C31_"+k,"1")) for k in ("HEADER","NOSE","FIX"))   # c31 region flags (spec-c31); 0 gives back 30b9d32
C32_FLANK,C32_TAIL,C32_AFOOT=(int(os.environ.get("ANTARES_C32_"+k,d)) for k,d in (("FLANK","1"),("TAIL","1"),("AFOOT","0")))   # c32 region flags (spec-c32); 0 gives back 1126194. AFOOT defaults 0 (F: b3 gave 6 new H1 pairs, trim d2 0.133)
C33_FACE,C33_VALUE,C33_CLEAN=(int(os.environ.get("ANTARES_C33_"+k,"1")) for k in ("FACE","VALUE","CLEAN"))   # c33 region flags (spec-c33); 0 gives back 0ed4167
C33_LENSCUT,C33_CORNER=(int(os.environ.get("ANTARES_C33_"+k,"1")) for k in ("LENSCUT","CORNER"))   # c33 eye fixes: the lens line cut clean (no staircase); the lip33 drop fades out at the bonnet corner (no stub at the wing end)
C34_LID,C34_TAIL,C34_CABIN=(int(os.environ.get("ANTARES_C34_"+k,"1")) for k in ("LID","TAIL","CABIN"))   # c34 region flags (spec-c34); 0 gives back 4b3f781
C33_FLOOR=int(os.environ.get("ANTARES_C33_FLOOR","0"))   # c33 2.12 held (F3): the photo-rear-right u660 rays hit the floor's top and outboard face (x 61.7-66.9, |y| 14.7-17.6) through the cover scallop at |y| ~20, not its rear end, so the ruled polygon (and F1/F2) leave them; it also moved the S underside outline 0.46
if C33_VALUE:   # c33 2.9/2.10 (display only; the filaments are unchanged): the body x0.60 linear (hue 148 held), the lens glassy
    for _m,_c,_r in ((MATS["green"],(.0034,.0111,.0070),None),(MATS["lens"],(.62,.66,.70),.06)):
        _m.diffuse_color=(*_c,1); _sp=_m.node_tree.nodes.get("Principled BSDF"); _sp.inputs["Base Color"].default_value=(*_c,1)
        if _r is not None: _sp.inputs["Roughness"].default_value=_r; _sp.inputs["Coat Weight"].default_value=.5
if C32_TAIL:   # c32 M5: the smoked middle tier reads grey and translucent (display only; the filament stays 02 graphite)
    SMOKE.diffuse_color=(SM32:=(.07,.07,.075,1)); _sp=SMOKE.node_tree.nodes.get("Principled BSDF")   # c32 eye fix: .16 read pale grey beside the photo's dark smoked tier
    _sp.inputs["Base Color"].default_value=SM32; _sp.inputs["Roughness"].default_value=.25
poses = {"bonnet": ((-33.5, 0, 27), 1, 53), "boot": ((BOOT_X, 0, 27.6), 1, -52)}
for s, label in ((-1, "L"), (1, "R")):
    for x, name in ((XF, "front"), (XR, "rear")):
        poses[f"{label}_{name}_door"] = ((x, 24.65 * s, 17), 2, 34 * s)
    for x, name in ((AX[0], "front"), (AX[1], "rear")):
        poses[f"{label}_{name}_wheel"] = ((x, 23.6 * s, HUB_Z), 1, 360)
for g in ["fixed", *poses]:
    groups[g] = []
    coll = bpy.data.collections.new(g.replace("_", " ").title())
    SCENE.collection.children.link(coll)
    cols[g] = coll
    if g in poses:
        pivot = bpy.data.objects.new(g.replace("_", " ") + " • pivot", None)
        coll.objects.link(pivot)
        pivot.location = poses[g][0]
        pivot.empty_display_size = 1.4
        rigs[g] = pivot


def add(obj, group="fixed", colour="green"):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    cols[group].objects.link(obj)
    obj.data.materials.clear()
    glazed = colour == "black" and any(k in obj.name for k in GLAZED) and "trim" not in obj.name
    smoked=colour=="black" and any(k in obj.name.lower() for k in ("lamp lens","lamp bridge","plate plinth")) and not (C32_TAIL and "lamp bridge" in obj.name.lower())   # c32 eye fix: the plate panel stays dark (glazing black), only the lamp tier is smoked
    obj.data.materials.append(SMOKE if smoked else GLAZING if glazed else MATS[colour])
    groups[group].append((obj, colour))
    if group in rigs:
        obj.parent = rigs[group]
        obj.matrix_parent_inverse = Matrix.Translation(-Vector(poses[group][0]))
    return obj


def mesh(name, vs, fs, group, colour, bevel=0, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in vs], [], fs)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    me.update()
    o = bpy.data.objects.new(name, me)
    for p in me.polygons:
        p.use_smooth = smooth
    if bevel:
        b = o.modifiers.new("Tool radius", "BEVEL")
        b.width, b.segments = bevel, 3
        b.limit_method = "ANGLE"
        b.harden_normals = True
        w = o.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
        w.keep_sharp = True
    return add(o, group, colour)


def rings(name, rows, g, c, bevel=0, smooth=True, loop=False):
    n, m = len(rows), len(rows[0])
    fs = [[i*m+j, ((i+1)%n)*m+j, ((i+1)%n)*m+(j+1)%m, i*m+(j+1)%m]
          for i in range(n if loop else n-1) for j in range(m)]
    if not loop:
        fs += [list(range(m-1, -1, -1)), list(range((n-1)*m, n*m))]
    return mesh(name, [v for r in rows for v in r], fs, g, c, bevel, smooth)


def box(name, p, size, g="fixed", c="black", r=.22):
    x,y,z = p
    a,b,h = (d/2 for d in size)
    return rings(name, [[(x+i*a,y+j*b,z+k*h) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                        for k in (-1,1)], g,c,r,False)


def tube(name, path, r, g="fixed", c="black", n=12, ellipse=1):
    pts = list(map(Vector,path))
    ref = Vector((0,0,1))
    if abs((pts[-1]-pts[0]).normalized().dot(ref)) > .82:
        ref = Vector((0,1,0))
    rows = []
    for i,p in enumerate(pts):
        tangent = (pts[min(len(pts)-1,i+1)]-pts[max(i-1,0)]).normalized()
        a = tangent.cross(ref).normalized()
        b = tangent.cross(a).normalized()
        rows.append([p+r*(a*cos(2*pi*j/n)+ellipse*b*sin(2*pi*j/n)) for j in range(n)])
    return rings(name,rows,g,c,.04)


def patch(name,grid,offset,g,c,r=.12):
    # Two gridded surfaces and only their outside rim, so every panel is a closed solid.
    n,m = len(grid),len(grid[0])
    top = [Vector(v) for row in grid for v in row]
    base = [v+Vector(offset(v) if callable(offset) else offset) for v in top]
    fs = [[i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1] for i in range(n-1) for j in range(m-1)]
    fs += [[v+n*m for v in reversed(f)] for f in fs.copy()]
    border = [i*m for i in range(n)]+[(n-1)*m+j for j in range(1,m)]+[i*m+m-1 for i in range(n-2,-1,-1)]+list(range(m-2,0,-1))
    fs += [[a,b,b+n*m,a+n*m] for a,b in zip(border,border[1:]+border[:1])]
    return mesh(name,top+base,fs,g,c,r)


def curve(x,keys):
    if x <= keys[0][0]: return keys[0][1]
    if x >= keys[-1][0]: return keys[-1][1]
    for i,((a,u),(b,v)) in enumerate(zip(keys,keys[1:])):
        if x<=b:
            t=(x-a)/(b-a)
            p=keys[max(0,i-1)]; q=keys[min(len(keys)-1,i+2)]
            m=(v-p[1])/(b-p[0]); n=(q[1]-u)/(q[0]-a)
            return (2*t**3-3*t*t+1)*u+(t**3-2*t*t+t)*(b-a)*m+(-2*t**3+3*t*t)*v+(t**3-t*t)*(b-a)*n


def seq(a,b,n):
    return [a+(b-a)*i/(n-1) for i in range(n)]


# ---------------------------------------------------------------- A. master surfaces and helpers
YP, ZP = 24.65, 17.0                                # door pivot |y|, pivot z (the pivot x values XF, XR are set with the rig poses above)
ARC_Z, AR = 9.35, 11.6            # wheel-arch centre z and radius (the axle x positions AX are set with the rig poses above). W1: the centre drops 0.46 finished with the hub (was 9.8)
Z_SILL, SKIN, SHUT = 7.2, 1.3, .45
# The front overhang (x < XA) is NOSE_C shorter than the first draft, which put the lamps 3 units too far forward against
# the owner's side photograph. Everything is then scaled up (bake_scale) so the finished car is exactly 150 mm long.
NOSE_C, XA = 3.0, -58.75
def NX(x): return x if x>=XA else XA+(x-XA)*(1-NOSE_C/(XA+75))
WK=[(NX(-75),23.2),(NX(-74),24.6),(NX(-72),25.8),(NX(-68),27.0),(NX(-62),27.45),(-52,27.62),(-30,27.7),(0,27.75),(30,27.74),(45,27.68),(55,27.6),(64,27.3),(68.5,26.8),(72,25.8),(74,24.6),(75,23.2)]
# Belt/shoulder height, fitted to the owner's side photograph: wing top, a step down at the door front, then a 2 deg wedge to the deck.
ZBK=[(-73.5,20.7),(-71.5,20.95),(-64,22.4),(-55,25.1),(-45,26.95),(-38,28.0),(XF-1.1,28.6),(XF+4.9,27.2),(-15,27.35),(-7,27.7),(1,27.9),(9,28.23),(13,28.4),(21,28.72),(29,29.07),(37,29.4),(41,29.45),(52,31.6),(63,31.0),(73.8,30.2)]
LOW=[(6.6,-1.88),(7.2,-1.65),(8.5,-1.20),(11,-.60),(14,-.18),(16.8,0)]
ROWS=[0,.03,.07,.12,.18,.25,.33,.42,.52,.62,.71,.79,.855,.905,.945,.972,.99,1]
ZCK=[(-71.5, 17.6652), (-68.0, 20.9715), (-66.0, 22.7032), (-64.0, 23.6497), (-62.0, 24.1158), (-59.0, 24.897), (-55.0, 25.9738), (-50.0, 27.275), (-45.0, 28.3278), (-41.5, 29.1004), (-38.0, 29.8), (-34.3, 30.8)]   # L2.4 crown (design x): fitted to the photo target T over finished x -66..-42 (|z-T| <= 0.30) with the lump, surface and loft terms; -38 / -34.3 held
ZCK0=[(-71.5,21.3),(-68,22.45),(-62,24.2),(-55,26.45),(-45,28.45),(-38,29.8),(-34.3,30.8)]   # the pre-L2.4 crown: kept at the side shut line (see bonnet_base)
_NS={}
def ncurve(x,keys):   # natural cubic spline through keys (C2), clamped outside the key range
    k=id(keys)
    if k not in _NS:
        xs=[p[0] for p in keys]; ys=[p[1] for p in keys]; n=len(xs); h=[xs[i+1]-xs[i] for i in range(n-1)]
        a=[0.0]*n; bb=[1.0]*n; c=[0.0]*n; r=[0.0]*n
        for i in range(1,n-1):
            a[i]=h[i-1]; bb[i]=2*(h[i-1]+h[i]); c[i]=h[i]; r[i]=6*((ys[i+1]-ys[i])/h[i]-(ys[i]-ys[i-1])/h[i-1])
        for i in range(1,n):
            m=a[i]/bb[i-1]; bb[i]-=m*c[i-1]; r[i]-=m*r[i-1]
        M=[0.0]*n; M[-1]=r[-1]/bb[-1]
        for i in range(n-2,-1,-1): M[i]=(r[i]-c[i]*M[i+1])/bb[i]
        _NS[k]=(xs,ys,M,h)
    xs,ys,M,h=_NS[k]
    if x<=xs[0]: return ys[0]
    if x>=xs[-1]: return ys[-1]
    i=0
    while x>xs[i+1]: i+=1
    hh=h[i]; t=x-xs[i]; s=xs[i+1]-x
    return (M[i]*s**3+M[i+1]*t**3)/(6*hh)+(ys[i]/hh-M[i]*hh/6)*s+(ys[i+1]/hh-M[i+1]*hh/6)*t
def W(x): return curve(x,WK)
# G5 (round 16): the photographed belt stands +0.75 / +0.5 / +0.5 / +0.25 higher at x -20 / 0 / 20 / 38 (final mm); the lift
# fades to nothing at the front door's shut-line step and at the quarter's kick-up, with ease blends (no spline overshoot).
ZB_LIFT=[(-25.0,0),(-18.14,.735),(1.47,.49),(21.08,.49),(38.73,.245),(42.16,0)]
def zb_lift(x):
    for (a,u),(b,v) in zip(ZB_LIFT,ZB_LIFT[1:]):
        if a<=x<=b: return u+(v-u)*ease5((x-a)/(b-a))
    return 0
def ZB(x): return curve(x,ZBK)+zb_lift(x)
def ease(t):
    t=max(0,min(1,t)); return t*t*(3-2*t)
def ease5(t):   # smoother than ease: no curvature jump at either end, so a blend that finishes on a surface leaves no shading crease
    t=max(0,min(1,t)); return t*t*t*(t*(6*t-15)+10)
def shoulder_h(x): return 3.55-1.65*ease((x-29)/27)   # the rear quarter's shoulder is a crisper 1.9 high, the doors' stays 3.55
# c29 2B-4 (M7): the sill kick. On the door skins only (_KICK set round their builds): from the break at finished z 9.85 the
# skin runs 0.30 outward over a 1.0-tall ramp, then straight down to the bottom.
K29_Z, K29_H, K29_D = 9.85/1.02002, 1.0/1.02002, .30/1.02002   # finished/FIN (FIN is defined later)
_KICK=[0]
_C32F=[C32_FLANK]   # c32 M2 switch
K32_G,K32_V,K32_D,K32_R=.225/1.02002,.25/1.02002,.45/1.02002,.30/1.02002   # c32 M2 (design): groove half width, groove depth, ledge, ramp
XB32=(5.67+1.5017904043197632)/1.0200238725679893   # c32 M3: the rear frame B-side's aft edge, finished 6.87 -> 5.67 (design 7.031)
def Y(x,z):
    h=shoulder_h(x); start=ZB(x)+.35-h
    if _KICK[0] and _C32F[0] and z<K29_Z+K32_G:   # c32 M2: a 0.45 groove at the break, then the skin steps out 0.45 over 0.30
        if z<K29_Z-K32_G: return W(x)+curve(K29_Z,LOW)+K32_D*min(1.0,(K29_Z-K32_G-z)/K32_R)
        return W(x)+curve(max(z,K29_Z),LOW)-K32_V*sin(pi*(z-K29_Z+K32_G)/(2*K32_G))
    if _KICK[0] and z<K29_Z: return W(x)+curve(K29_Z,LOW)+K29_D*min(1.0,(K29_Z-z)/K29_H)
    if z<=16.8: return W(x)+curve(z,LOW)
    if z<start: return W(x)-.54*ease((z-16.8)/(start-16.8))
    t=min(1,(z-start)/h)
    return W(x)-2.4+1.86*sqrt(max(0,1-t*t))
def inner_y(x,z): return Y(x,z)-SKIN if z<=16.8 else max(Y(x,z)-SKIN, W(x)-2.9)
def arch_top(x):
    for ax in AX:
        if abs(x-ax)<=AR+1e-6: return ARC_Z+sqrt(max(0,AR*AR-(x-ax)**2))
    return ARC_Z
# c5 W4: the front arch's fore flank follows the owner's side photograph. Its edge (angle a about (AX[0], ARC_Z), 0 = aft) is
# the larger of a fit circle and a floor about the hub (9.887, 10.085 finished, so the tyre keeps 0.40), bridged by their outer
# bitangent arc of radius W4_RB (max() alone leaves a reflex notch at 139.4 deg that no inner fillet makes convex; the straight
# common tangent, R infinite, printed 0.003 deg concave once the roll's 3D edge is seen in perspective, D7). The flank blends
# C1 into the unchanged AR-.53 circle over 75-105 deg; the rear arch is untouched.
W4_CF, W4_RF, W4_RH, W4_RB = (AX[0]+1.020, 10.510), 9.970, 9.887, 50.0
def _w4_bitangent():
    (fx,fz),hx,hz=W4_CF,AX[0],HUB_Z; d1,d2=W4_RB-W4_RF,W4_RB-W4_RH; D=sqrt((hx-fx)**2+(hz-fz)**2); ex,ez=(hx-fx)/D,(hz-fz)/D
    a=(d1*d1-d2*d2+D*D)/(2*D); h=sqrt(d1*d1-a*a); best=None
    for sg in (1,-1):   # the big circle holds both and touches each from outside; keep the one on the fore-upper side
        cx,cz=fx+a*ex-sg*h*ez,fz+a*ez+sg*h*ex
        tf=(cx+W4_RB*(fx-cx)/d1,cz+W4_RB*(fz-cz)/d1); th=(cx+W4_RB*(hx-cx)/d2,cz+W4_RB*(hz-cz)/d2)
        if best is None or -tf[0]+tf[1]>-best[1][0]+best[1][1]: best=((cx,cz),tf,th)
    return best
W4_CB, W4_T1, W4_T2 = _w4_bitangent()
W4_A1, W4_A2 = (math.atan2(p[1]-ARC_Z,p[0]-AX[0]) for p in (W4_T1,W4_T2))
assert abs(math.degrees(W4_A1)-133.61)<.01 and abs(math.degrees(W4_A2)-145.19)<.01, (math.degrees(W4_A1),math.degrees(W4_A2))
def _ray_circle(c,R,a,ax=None):   # c20 I3: the ray from (ax, ARC_Z), the front axle unless given
    ux,uz=cos(a),sin(a); wx,wz=(AX[0] if ax is None else ax)-c[0],ARC_Z-c[1]; b=ux*wx+uz*wz
    return -b+sqrt(b*b-(wx*wx+wz*wz-R*R))
# c20 I3: the rear arch's fore flank moves aft onto the photo's inner metal edge (C6): its edge is the intersection of the
# AR-.53 disc and the least-squares circle C6 through the aft-moved lip points, so it stays convex by construction.
C6_C, C6_R = (40.688, 6.662), 13.751
def arch_edge(ax,a):
    if ax==AX[1] and C20_I3: return min(AR-.53,_ray_circle(C6_C,C6_R,a,AX[1]))
    w=(math.degrees(a)-75)/30
    if ax!=AX[0] or w<=1e-9: return AR-.53
    w=min(1,w); w=w*w*(3-2*w)
    fore=_ray_circle(W4_CF,W4_RF,a) if a<=W4_A1 else _ray_circle((AX[0],HUB_Z),W4_RH,a) if a>=W4_A2 else _ray_circle(W4_CB,W4_RB,a)
    return (AR-.53)*(1-w)+fore*w
def arch_d(ax,a): return arch_edge(ax,a)-(AR-.53)
def r_fix(xp,z): return sqrt(1.75**2+(Y(xp-1.75,min(z,ZB(xp-1.75)))-YP)**2)+SHUT
def arc(xp): return lambda z,y: xp-sqrt(max(0,r_fix(xp,z)**2-(y-YP)**2))
def solve(xc,z,yf):
    if not callable(xc): return xc
    x=xc(z,26.0)
    for _ in range(4): x=xc(z,yf(x))
    return x
def k29_lo(z0):   # a row map that puts rows 2 and 3 on the kick's foot and break, so the break runs level
    if not (C29_FLANK and z0==Z_SILL): return z0
    if _C32F[0]:   # c32 M2: rows on the ledge's foot and top, three across the groove and its upper edge
        m={ROWS32[1]:K29_Z-K32_G-K32_R,ROWS32[2]:K29_Z-K32_G,ROWS32[3]:K29_Z-K32_G/2,ROWS32[4]:K29_Z,ROWS32[5]:K29_Z+K32_G/2,ROWS32[6]:K29_Z+K32_G}
        return lambda f,zhi: m[f] if f in m else z0+(zhi-z0)*f
    return lambda f,zhi: K29_Z-K29_H if f==ROWS[2] else K29_Z if f==ROWS[3] else z0+(zhi-z0)*f
ROWS32=sorted(set(ROWS)|{.09,.105,.15})   # c32 M2: the door skins' rows (three more low down for the groove)
def door_tin(xp): return lambda x,z: max(inner_y(x,z)-YP, min(1.58-.16*(x-xp), Y(x,z)-YP-.9))
def glass_y(z): return 25.8-.33*(z-30.5)
def fy(z): return glass_y(z)-.35
def bonnet_hw0(x): return W(x)-3.3   # the bonnet's full width: the crown's section is scaled to it
# The owner's photographs show the bonnet's front corner at the lamp divider (|y| about 22.3 in the finished car), well inside
# the wing's full width, with the shut line running diagonally back from the corner to the full width. The wing's top (the
# brow, built with the nose below) fills the triangle between that line and the wing's inner top edge.
DN, XN0, LN = 2.0, -61.9, 12.0   # the corner stands DN inside the full width; the side edge widens back to it over LN from XN0
def bonnet_hw(x): return bonnet_hw0(x)-DN*(1-ease((x-XN0)/LN))
CR = 2.45   # the corner's radius in plan
YCS = bonnet_hw(XN0)-CR   # where the leading edge starts to turn back along the corner
_OLD31=[0]   # c31 H2: 1 while the under-bonnet followers are laid out, so they keep c30's nose (corner, lip, crease run-out)
def N31(): return C31_NOSE and not _OLD31[0]
def corner_s(y):   # how far the leading edge stands back of the face line at |y|: a quarter circle from YCS to the side edge
    u=min(CR,max(0.0,abs(y)-YCS))
    if N31(): return CR*ease(u/CR)   # c31 N3: monotone (CR smoothstep), no vertical-tangent overshoot at the side edge
    return CR-sqrt(CR*CR-u*u)
def crease_y(x): return 10.1+8.65*ease((x+70.2)/36.2)
def bonnet_y(x,v):
    a=abs(v); rail=crease_y(x); w=min(bonnet_hw(x),23.2+.85*(-34.3-x))
    for (a0,y0),(a1,y1) in zip(((0,0),(.46,rail-1.25),(.56,rail+.75)),((.46,rail-1.25),(.56,rail+.75),(1,w))):
        if a<=a1: return math.copysign(y0+(y1-y0)*(a-a0)/(a1-a0),v)
def bonnet_swage(x,y): return .3*ease5((x+66.5)/6)*(1-ease((abs(y)-crease_y(x)+1.25)/2))   # starts 3.5 behind the leading edge, so the edge itself carries no pressing
# c28 2A-3: crease28, the crisp swage (0.30 high over 0.70) from the leading edge (the nose loft holds the edge itself, so it emerges
# behind the lip) to the lamp's inner corner, and 0.4 further out over the middle of the bonnet (photo point x -57.1, |y| 14.45).
C28_CH, C28_CW = .30, .70
_SW27=[0]
def crease28_y(x):
    xf=x*S_BAKE+X_BAKE
    return crease_y(x)+.4*ease((xf+62)/6)-1.3*ease((-65.5-xf)/3.8)
def crease28(x,y): return C28_CH*(1-ease((abs(y)-crease28_y(x)+C28_CW/2)/C28_CW))*((1-ease5((FIN*abs(y)-20.0)/2.0)) if N31() else 1)   # c31 N3: run-out clipped at |y| 22
# c29 2C-1: the step plus a C2 valley (0.25 deep, half-width 0.80) just inboard of the step, so the swage casts a line
C29_VD, C29_VW = .25, .80
def crease29(x,y):
    v=abs(y)-crease28_y(x)+.10
    return crease28(x,y)-(C29_VD*(1-(v/C29_VW)**2)**3 if abs(v)<C29_VW else 0.0)
def swage(x,y):
    if C28_FACE and not _SW27[0]: return crease29(x,y) if C29_FACE2 else crease28(x,y)
    return bonnet_swage(x,y)
# The nose, from the owner's photographs: the bonnet's leading edge runs level over the grille, rises in one S over the lamp's inner
# end and runs level over the lamp (the keys T_KEYS below), and the lens's inner end is the round arc under that rise.
GY = 8.38   # grille half-width (8.55 in the finished car; the 1991-94 front photographs show a narrower grille than round 14's)
YF = GY+.42    # the lamps' inner ends: the black surround between grille and lens is a thin strip (0.43 in the finished car)
GT = 19.32   # top of the full-width lower nose panel: the bonnet's lip prints over it, 0.24 up, as the skins do over landings, so over the grille the lip's bottom sits on the photographs' edge height (19.95 finished). The grille's top sits right under the bonnet's edge
FIN = 1.02002   # design -> finished-car scale (bake_scale): the judges' numbers are finished-car mm
# c9: the exact shell bake (scale, x shift) that finished-unit targets are solved with; bake_scale() asserts it is unchanged.
S_BAKE, X_BAKE = 1.0200238725679893, -1.5017904043197632
# The crown's section is a round dome (1-t^2) over the front half and stiffens to the flat-shouldered (1-t^2)^2 aft of x -42,
# so the bonnet falls away evenly to its shoulders in the owner's three-quarter photographs instead of ridging along the middle.
def bonnet_base(x,y):
    edge=ZB(x)+.35; t=min(1,abs(y)/bonnet_hw0(x)); k=ease((-42-x)/10)
    # the L2.4 crown change c1-c0 fades to 0 at the side row's actual width, so the shut line and the wing step stay put
    S=lambda u:(1-k)*(1-u*u)**2+k*(1-u*u); t2=min(1,abs(y)/bonnet_y(x,1))
    c0=(curve(x,ZCK0)-edge)+.68*ease((x+70)/8)*ease((-34-x)/7)
    c1=(ncurve(x,ZCK)-edge)+(-0.7044)*ease((-34-x)/7)
    return edge+c0*S(t)+(c1-c0)*S(t2)+swage(x,y)
# The owner's photographs show a taller headlamp than the crown leaves under the bonnet's lip, so the leading edge is set over the
# whole nose, not left to the crown. What the photographs show is the lip's lower edge, so T_KEYS (finished-car mm: |y|, z) are
# that edge plus the lip's thickness (LIP0, finished): level over the grille at the photographed edge height, a radius-1.0
# fillet into an arc 0.45 outside the lens's round inner end (radius 4.0 about the corner centre read from the lamps), then 0.45
# over the lens top line; past |y| 21.5 the lift fades out over the wing, as before. The keys are 0.25 apart through the
# fillet and arc and 0.5 elsewhere, so the spline cannot dip between them (asserted below).
# The lens top, its landing and the lip all hang from the leading edge, so they follow the corner and the dark line between
# lens and lip stays a constant width round it.
ZLT = 22.2
T_KEYS=[(0,20.46),(0.5,20.46),(1,20.46),(1.5,20.46),(2,20.46),(2.5,20.46),(3,20.46),(3.5,20.46),(4,20.46),
        (4.5,20.46),(5,20.46),(5.5,20.46),(6,20.46),(6.5,20.46),(7,20.46),(7.5,20.46),(8,20.46),(8.25,20.46),
        (8.5,20.46),(8.75,20.4664),(9,20.5281),(9.25,20.6698),(9.5,20.9544),(9.75,21.3449),(10,21.6625),(10.25,21.929),(10.5,22.1565),
        (10.75,22.3524),(11,22.5216),(11.25,22.6676),(11.5,22.7929),(11.75,22.8994),(12,22.9884),(12.25,23.0612),(12.5,23.1184),(12.75,23.1608),
        (13,23.1887),(13.25,23.2023),(13.5,23.2109),(13.75,23.2241),(14,23.2373),(14.5,23.2637),(15,23.2901),(15.5,23.3164),(16,23.3428),
        (16.5,23.3692),(17,23.3956),(17.5,23.422),(18,23.4484),(18.5,23.4748),(19,23.5012),(19.5,23.5276),(20,23.554),(20.07,23.5577),
        (20.5,23.5804),(21,23.6068),(21.5,23.6332),(22,23.6596),(22.5,23.686),(22.57,23.6897),(40,23.6897)]
# c18 F3: the climb over the lamps is scaled by K18 about the protected level 20.46 (finished |y| <= 8.5 untouched), and the lamp
# stack drops with it: D18T(a) is the drop at |y| a (design), 0.16 / 0.39 / 0.67 / 0.82 / 0.90 / 1.05 finished at 9.5 / 10 / 11 / 12 / 14 / 22.57.
C18_A=1 if C20_I1 else 0   # c20 I1 (the lip lowered with the lens; c19 left it, G3 0.509 and no-slot); c19 Part A (A2 bumper/strip/plate D18 + brow c5; A1 lamp stack; the bonnet lip keeps c18's T16): ships whole or not at all
C19=1 if C18_A else 0   # c19 A1: the lens stack is a rigid translation by d19 = D18 (lens-referenced consumers read c16 through ref16)
EDGE16=0   # c19: 1 inside ref16 only, where edge_T and D18T read c16's
D18=1.03 if C18_A else 0.0
C18_F3=1
K18=.675
DL20,XA20=1.06,.20   # c20 I1: the lens group's drop (design) and the extra lip drop over the lens's inner end (finished)
def smax20(a,b,k):
    h=max(k-abs(a-b),0)/k
    return max(a,b)+h*h*k/4
def D18T(a):
    if EDGE16 or not (C18_F3 and C18_A): return 0.0
    t=a*FIN
    if t<=8.5: return 0.0
    if not C20_I1: return (1-K18)*(curve(t,T_KEYS)-20.46)/FIN
    T=curve(t,T_KEYS); DLf=FIN*DL20   # c20 I1: the lip drops with the lens group, plus X over the lens's inner end
    X=XA20*(1-ease((t-10.3)/2.4))
    cap=20.46+.15*ease((t-8.637)/1.2)   # the edge's floor: leaves the level at y_f as the edge-plan assert needs
    E=smax20(cap,T-DLf-X,.3)
    return (T-E if t<22.0 else min(T-E,DLf*(1-ease5((t-22.0)/4.0))))/FIN
def edge_T0(a): return (curve(a*FIN,T_KEYS)/FIN-D18T(a)) if (C18_F3 and C18_A and not EDGE16) else curve(a*FIN,T_KEYS)/FIN   # the edge's top over |y| a, in design units
# c28 face (M2): the lamp stack's drop d28 (finished, positive down) at finished |y| t: 0.10 inboard of 11, 1.05 outboard of 21.
# M1: the lip over the lens drops with it plus C28_RV more (the reveal closes from about 0.55 to 0.30, the spec's first fallback,
# since the landing behind the lens keeps 0.08 under the lip), easing in over |y| 8.75-11 (P03 holds the lip at |y| <= 8.5)
# and out over 22-26 where the edge fades on to the wing.
D28K=[(11.0,.10),(15.3,.84),(18.3,1.00),(21.0,1.05)]
C28_RV=.20   # c28 M1 (c31 N3 replaces it by RV31 over the lens: the lip no longer drops further than the lens, the hook at the outer end)
C31_RO=6.0 if C31_NOSE else 4.0   # c31 N3: the roll-out ease widened /4 -> /6
def d28f(t):
    if t<=D28K[0][0]: return D28K[0][1]
    for (t0,v0),(t1,v1) in zip(D28K,D28K[1:]):
        if t<=t1: return v0+(v1-v0)*ease5((t-t0)/(t1-t0))
    return D28K[-1][1]
def RV31(t): return C28_RV if not N31() else .20*(1-ease5((t-10.5)/2.0))   # c31 N3: the extra drop is kept over the inner end (|y| < 10.5, where the landing meets the nose panel) and gone by 12.5
def L28(t): return (d28f(t)+RV31(t))*ease5((t-8.75)/2.25)*(1-ease5((t-22.0)/(C31_RO if N31() else 4.0)))*((1-ease5((t-18.0)/2.5)) if N31() else 1)   # c31 N3 F3: the corner back on its c27 path outboard of |y| 18 (by 20.5) (the dropped lip under the undropped wing brow was the hook)
def edge_T(a): return edge_T0(a)-(L28(a*FIN)/FIN if (C28_FACE and not EDGE16) else 0.0)
if C18_F3 and C18_A:   # T16 at 0.01 over |y| 0-40 finished: never falls where c16's own curve does not (its Hermite keys overshoot by up to 1.2e-4), and equals c16's over 0-8.5
    _t16=[FIN*edge_T(i*.01/FIN) for i in range(4001)]; _t=[curve(i*.01,T_KEYS) for i in range(4001)]
    _d16=[b-a for a,b in zip(_t16,_t16[1:])]; _d=[b-a for a,b in zip(_t,_t[1:])]
    assert all(e>=min(0,f)-1e-9 for e,f in zip(_d16,_d)), "C18 F3 T16 falls where c16 does not"
    assert all(abs(_t16[i]-_t[i])<1e-12 for i in range(851)), "C18 F3 protected level moved"
    print("C18 F3 T16: K %.3f, finished drop at |y| 9.5/10/11/12/14/22.57: %s; largest fall at 0.01 steps %.2e (c16 %.2e)"
          %(K18," / ".join("%.2f"%(FIN*D18T(a/FIN)) for a in (9.5,10,11,12,14,22.57)),min(_d16),min(_d)))
_dip=[edge_T(i*.01) for i in range(int((12.0 if C28_FACE else 13.368)/FIN/.01)+2)]   # c28 M1: the lip peaks at |y| 12.3 and falls outboard with the dropped lens (photo-front), so the check stops at 12.0
_dip=min(z-max(_dip[:i+1]) for i,z in enumerate(_dip))
print(f"edge_T dip depth below its running maximum over [0, y_c]: {_dip:.4f} design (limit -0.005)")
if _dip<-.005: raise SystemExit(f"edge_T dips {_dip:.4f} below its running maximum over the lamp's inner end (keys too sparse or a sharp junction)")
# The edge in plan, from the owner's photographs: straight across at X_E over the grille, then easing back onto the lamp face
# line at the edge's own height, so the lip never stands ahead of the lens beside it. On a leaning face a climbing lip recedes
# as it climbs (the side photograph's silhouette rakes about 0.83 aft per mm of z through z 20-22), so the ease starts where
# the edge leaves the level (y_f, C_f's fillet start) and ends as far past the lamp's inner end y_in as it started before it
# (y_e = 2 y_in - y_f). EDGE_PLAN is finished-car mm and is written into the scene for the face gate; y_c (the lens corner)
# stays in it for the lamp read and the YCS window.
EDGE_PLAN={"X_E":-70.26,"y_f":8.637,"y_in":9.75,"y_c":13.368}
EDGE_PLAN["y_e"]=round(2*EDGE_PLAN["y_in"]-EDGE_PLAN["y_f"],4)
XE_D,YF_D,YE_D=(EDGE_PLAN["X_E"]+1.5018)/FIN,EDGE_PLAN["y_f"]/FIN,EDGE_PLAN["y_e"]/FIN
def plan_asserts(y_f,y_e,y_in=EDGE_PLAN["y_in"],y_c=EDGE_PLAN["y_c"]):   # finished |y|; raises if the ease no longer starts where the edge leaves the level
    T0=edge_T(0)
    if abs(edge_T(y_f/FIN)-T0)>.002: raise SystemExit(f"edge_plan y_f {y_f}: edge_T is not level there ({edge_T(y_f/FIN)-T0:+.4f} design, limit 0.002)")
    if edge_T((y_f+.25)/FIN)-T0<.010: raise SystemExit(f"edge_plan y_f {y_f}: edge_T has not left the level by y_f + 0.25 ({edge_T((y_f+.25)/FIN)-T0:+.4f} design, needs 0.010)")
    if y_in-y_f<.50 or y_e+.50>y_c: raise SystemExit(f"edge_plan interval [{y_f}, {y_e}] does not clear y_in {y_in} - 0.50 / y_c {y_c} - 0.50")
plan_asserts(EDGE_PLAN["y_f"],EDGE_PLAN["y_e"])
def edge_plan(a,xf):   # the leading edge's x over |y| a, given the face line's x there
    if a<=YF_D: return XE_D
    if a>=YE_D: return xf
    return XE_D+(xf-XE_D)*ease5((a-YF_D)/(YE_D-YF_D))
# F1 (round 16): the bonnet's front is a LOFT from the held leading edge (T_KEYS) to one clean section at x -62 finished (NOSE_XC):
# the edge's offset from the plain crown fades by ease5 over the whole run, so value, slope and curvature all meet the crown at the
# section (no slope break at x -64 as the old 5-unit fade over the lamp gave). A floor keeps every row from dipping below the
# centre line's height at the same x (the old valley at |y| 8-9 between grille and lamp); it fades out over the
# lamp's rise (|y| 9.5-12) and toward the clean section (u 0.5-1), where the crown's own fall takes over.
NOSE_XC = (-62.0+1.5018)/FIN
NOSE_FLOOR_K = .15   # soft-max width of the floor
_NXE={}
def nose_xe(a):
    k=(round(a,6),_OLD31[0])
    if k not in _NXE: _NXE[k]=edge_plan(a,xface_z(a,edge_T(a)-.2))+corner_s(a)   # the edge actually built, stood back round the corner
    return _NXE[k]
def nose_loft(x,a):   # the loft's height over (x, |y| a), before the floor
    T=edge_T(a); xe=nose_xe(a); F=max(1.0,NOSE_XC-xe); u=(x-xe)/F
    if u<=0: return T,u   # ahead of the edge (only edge_dx and edge_top read there): the edge's own height
    if u>=1: return bonnet_base(x,a),u
    return bonnet_base(x,a)+(T-bonnet_base(xe,a))*(1-ease5(u)),u
def nose_lift(x,y):   # raises (or, over the grille, lowers) the plain crown so that the edge's top is T and the run to x -62 is one loft
    a=abs(y)
    if a>=25.5: return 0.0
    z,u=nose_loft(x,a)
    if u>=1: return 0.0
    wf=(1-ease((a-9.5)/2.5))*(1-ease((u-.5)/.5))*ease(u/.12)
    if wf>0:
        zc,_=nose_loft(x,0.0)   # the centre line's height at the same x: rows across the nose never dip below it
        g=zc-z; k=NOSE_FLOOR_K   # C1 soft max(z, zc): 0 below -k, quadratic over |g| < k, g above
        z+=wf*(0.0 if g<=-k else g if g>=k else (g+k)**2/(4*k))
    return (z-bonnet_base(x,a))*(1-ease((a-21.5)/4.0))
def bonnet_top0(x,y): return bonnet_base(x,y)+nose_lift(x,y)
def bonnet_top27(x,y):   # c28: bonnet_top0 with c27's swage (the crown's lead, the ribs and rails stay off crease28)
    if not C28_FACE: return bonnet_top0(x,y)
    _SW27[0]=1
    try: return bonnet_top0(x,y)
    finally: _SW27[0]=0
_LEAD27=[]
def lead27():   # c27 1a: the leading edge's finished x at finished |y| 0, 2 .. 24, as bonnet_lead() finds it on the uncrowned top
    if not _LEAD27:
        for af in range(0,25,2):
            a=af/S_BAKE; x=xface_z(a,ZLT+.8)
            for _ in range(14): x+=.6*(xface_z(a,bonnet_top27(x,a)-.2)+corner_s(a)-x)
            _LEAD27.append((float(af),x*S_BAKE+X_BAKE))
    return _LEAD27
def crown27(x,y):   # c27 1a, finished mm: the crown's lift to the audited photo-side silhouette, 0 over the edge, the rear edge and the side shut
    xf=x*S_BAKE+X_BAKE; a=abs(y)*S_BAKE
    if xf>=-38.5: return 0.0
    E1=ease((xf-curve(a,lead27())-C27_E1D)/2.5)
    if E1<=0: return 0.0
    WY=1.0 if C27_WY1 else 1-ease((a-(bonnet_hw(x)*S_BAKE-4.0))/3.0)
    return E1*(1-ease((xf+43.0)/4.5))*(.55+.22*math.exp(-((xf+53.5)/3.5)**2))*WY
def bonnet_top(x,y): return bonnet_top0(x,y)+(crown27(x,y)/S_BAKE if C27_1A else 0.0)
_EDX={}
def edge_dx(a):   # plan point -> where the skin's leading edge stands over |y| a: the face line meets the edge's own height, as bonnet_front finds it
    k=(round(a,6),_OLD31[0])
    if k not in _EDX:
        x=edge_plan(a,xface_z(a,edge_T(a)-.2))+corner_s(a)
        for _ in range(5): x=edge_plan(a,xface_z(a,bonnet_top(x,a)-.2))+corner_s(a)
        _EDX[k]=x-xof(LP,a)
    return _EDX[k]
def edge_top(x,y): return bonnet_top(x+edge_dx(abs(y)),y)   # the skin's top where its leading edge stands over plan point (x, y), for the lens stack
# The outer pressing is not a feature of the bearing face of the inner rib.
def land(x,y):   # c27: the under-bonnet followers keep the uncrowned surface (frozen roster); c28: and c27's swage, not crease28
    if not C28_FACE: return bonnet_top0(x,y)-bonnet_swage(x,y)-2.24
    _SW27[0]=1
    try: return bonnet_top0(x,y)-bonnet_swage(x,y)-2.24
    finally: _SW27[0]=0
RG = .05   # extra clearance under the bonnet's ribs and side rails: with ZLT 22.2 the lift's taper over the gutter landing (|y| 22-23) takes the bearing to 0.196 without it, and 0.216 at .02; .05 gives about 0.246, so every landing is at least the coupon's 0.24 plate
# c7 Item 2: the rear door's lower cut is concentric with the arch, one 0.40 kerf outside the rolled lip's outer edge (AR+.33).
# Its rear corner (r RC_R, tangent to the vertical rear edge x 38.6) drops until it touches that circle, so the cut runs on tangent from the sill to the
# door's vertical rear edge (x 38.6), and the fixed side follows it 0.40 away along the normal on both arcs.
KERF=.404   # c7 T4 (dispute4 A3): nominal; the cut's chords stray at most KERF_ERR inward and the ring scans read edges to 0.002, so 0.40 holds as measured
RC_CUT=AR+.33+KERF
RC_R=1.5   # c7 T4 (dispute6): the corner radius, 1.53 finished as photographed (the shut bends over about 1.05 x 1.0 finished); 2.5 was larger than the photograph's
assert "ANTARES_RC_R" not in os.environ, "the rear door's corner radius is fixed at 1.5 (c7 dispute6); no override"
# c29 2B-1 (M5 lower): the rear door's shut comes forward onto the photographed seam: vertical at finished x 35.78 from the
# corner up to z 26.6, then leaning forward to the frame's foot (34.32, 30.29); the corner and the arch cut keep their c7 rule.
XE29=(35.78-X_BAKE)/S_BAKE if C29_FLANK else 38.6
XS29K=[(z/S_BAKE,(x-X_BAKE)/S_BAKE) for z,x in ((25.5,35.78),(26.62,35.78),(27.61,35.60),(28.60,35.19),(29.57,34.75),(30.29,34.32))]
def xs29(z):   # the door's aft edge (design), above the corner
    if not C29_FLANK: return 38.6
    K=XS29K
    if z>K[-1][0]: return K[-1][1]+(z-K[-1][0])*(K[-1][1]-K[-2][1])/(K[-1][0]-K[-2][0])
    return _pchip28(K,z) if z>K[0][0] else XE29
RC_CNR=(XE29-RC_R,ARC_Z+sqrt((RC_CUT+RC_R)**2-(XE29-RC_R-AX[1])**2))   # the corner's centre
RC_TAN=tuple(c+(k-c)*RC_CUT/(RC_CUT+RC_R) for c,k in zip((AX[1],ARC_Z),RC_CNR))   # where the corner meets the cut circle
# c7 T4b (dispute6 §7): the cut leaves the sill on the circle's tangent 5 degrees short of vertical (RC_T0, 0.9 above the
# arch centre), not on a 3.1 jump between two stations 0.04 apart: that strip's quads were 0.0085 across, under the tool
# radius, so the bevel folded through the next row, and its chord ran 0.027 inside the cut circle. The tangent stays outside
# the circle, so the kerf only widens below it (0.83 at the sill)
RC_PHI=math.radians(5)
RC_T0=(AX[1]-RC_CUT*cos(RC_PHI),ARC_Z+RC_CUT*sin(RC_PHI))
RC_X0=RC_T0[0]-(RC_T0[1]-Z_SILL)*math.tan(RC_PHI)
def rear_lo(x):
    if x<=RC_X0: return Z_SILL
    if x<RC_T0[0]: return Z_SILL+(x-RC_X0)/math.tan(RC_PHI)
    if x<RC_TAN[0]: return ARC_Z+sqrt(max(0,RC_CUT**2-(x-AX[1])**2))
    return RC_CNR[1]-sqrt(max(0,RC_R**2-(x-RC_CNR[0])**2))
def rear_lo6(x):   # c6's cut, kept only to rebuild c6's door-skin grid above it (c7 T4, dispute4 B1)
    if x<=27.38: return Z_SILL
    if x<36.839: return 9.8+sqrt(max(0,13.4**2-(x-40.8)**2))
    return 24.99-sqrt(max(0,6.25-(x-36.1)**2))
KERF_ERR=.002   # c7 T4: the door cut's and the sliver top's chords stray at most this far, so the polygonal kerf keeps 0.40
def chord_xs(f,x0,x1,dx=.30,err=.025/1.02002,mn=.01):
    # stations from x0 to x1: even steps of at most dx, each halved until no chord of z = f(x) strays more than err
    # (0.025 finished) from the curve
    def split(a,b):
        L=math.hypot(b-a,f(b)-f(a))
        if b-a<mn or max(abs((b-a)*(f(t)-f(a))-(f(b)-f(a))*(t-a))/L for t in seq(a,b,41)[1:-1])<err: return [b]
        return split(a,(a+b)/2)+split((a+b)/2,b)
    ends=seq(x0,x1,math.ceil((x1-x0)/dx-1e-9)+1)
    return [x0]+[x for a,b in zip(ends,ends[1:]) for x in split(a,b)]
def slab(name, top, base, g="fixed", c="green", r=.1):
    n,m=len(top),len(top[0]); vs=[tuple(v) for col in top for v in col]+[tuple(v) for col in base for v in col]
    fs=[[i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1] for i in range(n-1) for j in range(m-1)]
    fs+=[[v+n*m for v in reversed(f)] for f in fs.copy()]
    border=[i*m for i in range(n)]+[(n-1)*m+j for j in range(1,m)]+[i*m+m-1 for i in range(n-2,-1,-1)]+list(range(m-2,0,-1))
    fs+=[[a,b,b+n*m,a+n*m] for a,b in zip(border,border[1:]+border[:1])]
    return mesh(name,vs,fs,g,c,r)
def side(name, cols, s, g="fixed", c="green", r=.1, curl=True, rows=ROWS, grids=False):
    top,base=[],[]
    for xo,xi,zlo,zhi,tin in cols:
        if zhi is None: zhi=ZB(solve(xo,28,lambda x:W(x)-2.1))
        iy=(lambda x,z: YP+tin(x,z)) if tin else inner_y
        o_,i_=[],[]
        for f in rows:
            z=zlo(f,zhi) if callable(zlo) else zlo+(zhi-zlo)*f   # a callable zlo is the column's own row map (c5 W4)
            x=solve(xo,z,lambda x:Y(x,z)); o_.append((x,s*Y(x,z),z))
            x=solve(xi,z,lambda x:iy(x,z)); i_.append((x,s*iy(x,z),z))
        if curl:
            for f in (.35,.65,.85,.96,1):
                z=zhi+.35*f
                x=solve(xo,z,lambda x:Y(x,z)); o_.append((x,s*Y(x,z),z))
                x=solve(xi,z,lambda x:W(x)-2.9); i_.append((x,s*(W(x)-2.9),z))
        top.append(o_); base.append(i_)
    return (top,base) if grids else slab(name,top,base,g,c,r)
def path(pts,u):
    i=min(int(u),len(pts)-2); t=u-i
    p0,p1,p2,p3=[Vector(pts[max(0,min(len(pts)-1,k))]) for k in (i-1,i,i+1,i+2)]
    return .5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3)
# c28 M7: strip28_dz, the bright strip's drop (design; finished keys / FIN): 0 on the front face at |y| <= 12, -0.90 round the
# corner (|y| >= 24), then along the side -0.90 at x <= -60 to 0 at +6 (monotone cubic through the D15 stations).
S28K=[(-60.0,-.90),(-34.0,-.70),(-18.0,-.43),(-3.0,-.19),(6.0,0.0)]
def _pchip28(K,x):
    if x<=K[0][0]: return K[0][1]
    if x>=K[-1][0]: return K[-1][1]
    h=[b[0]-a[0] for a,b in zip(K,K[1:])]; d=[(b[1]-a[1])/hh for a,b,hh in zip(K,K[1:],h)]
    m=[d[0]]+[0.0 if d[i-1]*d[i]<=0 else 3*(h[i-1]+h[i])/((2*h[i]+h[i-1])/d[i-1]+(h[i]+2*h[i-1])/d[i]) for i in range(1,len(d))]+[d[-1]]
    for i in range(len(h)):
        if x<=K[i+1][0]:
            t=(x-K[i][0])/h[i]; t2,t3=t*t,t*t*t
            return (2*t3-3*t2+1)*K[i][1]+(t3-2*t2+t)*h[i]*m[i]+(-2*t3+3*t2)*K[i+1][1]+(t3-t2)*h[i]*m[i+1]
def strip31_dz(x,y):   # c31 N6: level (0) right across the face and round the wrap (the strip ends at x -61.4, ahead of the arch, inside the wing strip's z band)
    if C33_FACE: return -.90*ease5((FIN*abs(y)-12)/12)/FIN   # c33 M3: c30's drop back on the c31 section (photo S u430 v1252, F u1800 v1598)
    return 0.0
S29=[z/FIN for z in (16.30,15.95,15.40,14.45,.45)]   # c29 M7 (design): top, insert top, centre top, lip bottom; lip height
def strip28_dz(x,y=None):
    if not C28_FACE: return 0.0
    if y is not None and C31_NOSE: return strip31_dz(x,y)
    if y is not None: return -.90*ease5((FIN*abs(y)-12)/12)/FIN
    return _pchip28(S28K,x)/FIN
def strip(name,x0,x1,z0,z1,s,g="fixed",c="black",out=.3,inn=.4,xb=None,dz=None,grids=False):
    xb=xb or (x0,x1); n=max(3,int(abs(x1-x0)/1.5)+2)
    if dz: n=max(n,int(abs(x1-x0)/.5)+2)
    D=dz or (lambda x: 0.0)
    top=[[(x,s*(Y(x,z)+out),z) for z in seq(z0+D(x),z1+D(x),4)] for x in seq(x0,x1,n)]
    base=[[(x,s*(Y(x,z)-inn),z) for z in seq(z0+D(x),z1+D(x),4)] for x in seq(xb[0],xb[1],n)]
    return (top,base) if grids else slab(name,top,base,g,c,.06)
def handle(name,x,z,s,g,k=1.0):
    rows=[]
    for dx,h,stand in ((-2.2,.35,.08),(-1.85,.9,.36),(-1.35,1,.46),(1.4,1,.46),(2,.76,.32),(2.2,.30,.08)):
        h*=k
        rows.append([(x+dx,s*(Y(x+dx,z+dz*h)+off),z+dz*h)
                     for dz,off in ((-.85,-.35),(-.74,stand),(.42,stand+.12),(.85,.08),(.85,-.35))])
    return rings(name,rows,g,"black",.13)
def bx(name,x0,x1,y0,y1,z0,z1,g="fixed",c="black",r=.15):
    return box(name,((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(abs(x1-x0),abs(y1-y0),abs(z1-z0)),g,c,r)
def weld_slivers(o,d=1e-4):
    # Acute bevel ends below 0.1 micron collapse when the slicer translates the mesh onto the plate.
    w=o.modifiers.new("Weld bevel slivers","WELD"); w.mode,w.merge_threshold="CONNECTED",d
    return o


def surface_tree(*objects):
    deps=bpy.context.evaluated_depsgraph_get(); verts=[]; faces=[]
    for obj in objects:
        ev=obj.evaluated_get(deps); me=ev.to_mesh(); me.calc_loop_triangles()
        offset=len(verts); verts.extend(ev.matrix_world@v.co for v in me.vertices)
        faces.extend(tuple(i+offset for i in t.vertices) for t in me.loop_triangles)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts,faces)


def band(name,half,z0,z1,depth,g="fixed",c="black",C=(-40,0),lean=0,nz=4,r=.12,sub=3,mirror=True,out=0,zl=None,ymin=0,inset=None,zs=None,zq=None,slide=None,soft=0,hi_at=None,crisp=None,cut=0,step=None,clamp=True,split=None):
    # A plan-following strip: outer face on the plan (moved out by `out`), `depth` deep towards C, leaning in by `lean`
    # (degrees, or a function z -> inward offset).
    # ymin clips the solid at |y| = ymin and caps the cut, clear of a lid that moves past it.
    # inset(x,y,z) moves the face further in at height z; zs(x,y,lo,hi) replaces the even z samples.
    # zq(x,y) in 0..1 reads the end heights z0/z1 where the face stands at that height (not at the plan point), so an edge that
    # follows a sloping surface stays smooth where the plan turns and the offset swings the face sideways.
    # slide(x,y,z) moves each point that far along the plan's direction of travel (outward on the lamps, which run from the
    # middle out), so a face edge can be stood up or tilted either way without moving its feet.
    # hi_at(P,N,face,depth), when given, replaces the top height: it sees the column's offset direction and face, so a top
    # edge can be laid where the solid stands rather than at the plan point.
    # crisp(i,j,m) marks vertices (column i, row j of m, front and back) whose edges get no tool radius and shade sharp: a
    # face that continues in another part (the lamp chin under its surround) meets it flush, not in a rounded groove.
    # cut drops that many leading columns after the averaging: a part that continues another part's plan (the lamp chin under
    # its surround) takes the same plan and stands on the same columns, so the two faces coincide. step=(k,z0b) repeats column k
    # and reads the bottom from z0b past it, so the bottom edge steps straight up at one column rather than over a plan segment.
    # Blender's clamped bevel scales the whole object's tool radius down to its tightest spot (the repeated column's zero-length
    # edges take it to nothing), so the columns either side of a step are kept crisp; clamp=False gives a part the full radius.
    # split=(k,zf,name,colour,ns) cuts a second part out of the finished band: from column k on, below the seam zf (read where the
    # face stands, like zq). Those columns carry ns rows up to the seam and nz from it; the columns before k carry the same count,
    # their extra rows on the chords of the lowest intervals, so their surface is that of nz even rows. The band is built whole
    # with its tool radius, which is then baked, and the part is cut out with a block whose faces run through the band's own
    # seam row and column k: both parts keep the unsplit surface exactly and meet flush along a sharp seam.
    # soft (mm of arc) averages the offset direction over that arc. The lean of a tall face is a sizeable offset (1.5 mm over
    # the lamp), and a plan corner tighter than that folds the offset curve; the averaged direction bends smoothly round it.
    ln=lean if callable(lean) else (lambda z: z*math.tan(math.radians(lean)))
    pts=([(x,-y) for x,y in reversed(half[1:])]+half) if mirror else half
    cols=[]
    for u in seq(0,len(pts)-1,(len(pts)-1)*sub+1):
        P=path(pts,u)
        T=(path(pts,min(u+.01,len(pts)-1))-path(pts,max(u-.01,0))).normalized()
        N=Vector((-T.y,T.x))
        if N.dot(Vector(C)-P)<0: N=-N
        cols.append((P,T,N))
    if soft:
        arc=[0]
        for i in range(1,len(cols)): arc.append(arc[-1]+(cols[i][0]-cols[i-1][0]).length)
        smooth=[]
        for i in range(len(cols)):
            v=Vector((0,0))
            for j in range(len(cols)):
                w=1-abs(arc[j]-arc[i])/soft
                if w>0: v+=cols[j][2]*w
            smooth.append((cols[i][0],cols[i][1],v.normalized()))
        cols=smooth
    cols=cols[cut:]
    if step: cols.insert(step[0]+1,cols[step[0]])
    top,base,blk=[],[],[]
    for ci,(P,T,N) in enumerate(cols):
        P=P-N*out; P=Vector((min(75,max(-75,P.x)),P.y))   # nothing may pass the 150 mm end planes
        zb=step[1] if step and ci>step[0] else z0
        lo=zb(P.x,P.y) if callable(zb) else zb; hi=z1(P.x,P.y) if callable(z1) else z1
        ref=lo if zl is None else zl
        def face(h):
            F=P+N*((ln(h,(P.x,P.y)) if getattr(ln,"xdep",False) else ln(h))-getattr(ln,"ref",ln)(ref)+(inset(P.x,P.y,h) if inset else 0))
            return F+T*slide(P.x,P.y,h) if slide else F
        if hi_at: hi=hi_at(P,N,face,depth)
        k=zq(P.x,P.y) if zq else 0
        if k>0:
            def at_face(zf,z):
                h=z
                for _ in range(3):
                    F=face(h); h=zf(F.x,F.y)
                return h
            if callable(z1): hi+=k*(at_face(z1,hi)-hi)
            if callable(zb): lo+=k*(at_face(zb,lo)-lo)
        tc,bc=[],[]
        if split:
            sk,zf,_,_,ns=split; Z=seq(lo,hi,nz)
            if ci>=sk:
                sz=zf(P.x,P.y)
                if k>0: sz+=k*(at_face(zf,sz)-sz)
                ZR=seq(lo,sz,ns)+seq(sz,hi,nz)[1:]
            else: ZR=[w for i in range(nz-1) for w in ((Z[i],(Z[i],Z[i+1])) if i<ns-1 else (Z[i],))]+[Z[-1]]
        else: ZR=zs(P.x,P.y,lo,hi) if zs else seq(lo,hi,nz)
        for z in ZR:
            if isinstance(z,tuple): Q=(face(z[0])+face(z[1]))/2; z=(z[0]+z[1])/2
            else: Q=face(z)
            R=Q+N*(depth(Q.x,Q.y,z) if callable(depth) else depth)
            tc.append((Q.x,Q.y,z)); bc.append((R.x,R.y,z))
        top.append(tc); base.append(bc)
        if split and ci>=sk: blk.append((tc[:ns],bc[:ns],N,T))
    o=slab(name,top,base,g,c,r)
    if crisp and r:   # the front wing's bulkhead rule: tool radius only on edges over 30 degrees outside the kept set
        n,m=len(top),len(top[0]); keep={k for i in range(n) for j in range(m) if crisp(i,j,m) for k in (i*m+j,n*m+i*m+j)}
        me=o.data; bm=bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table()
        weight=me.attributes.new("bevel_weight_edge","FLOAT","EDGE")
        for e in bm.edges:
            kept=all(v.index in keep for v in e.verts)
            weight.data[e.index].value=float(not kept and e.calc_face_angle(0)>.523599)
            if kept: me.edges[e.index].use_edge_sharp=True
        bm.free(); o.modifiers[0].limit_method="WEIGHT"
    if r and not clamp: o.modifiers[0].use_clamp_overlap=False
    if split and blk: SPLITS.append((o,blk,split[2],g,split[3]))   # cut after bake_scale: the tool radius is in finished mm
    if ymin:   # a per-vertex clamp would fold the solid into zero-area faces
        bm=bmesh.new(); bm.from_mesh(o.data)
        s=math.copysign(1,sum(v.co.y for v in bm.verts))
        cut=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=1e-6,
                                   plane_co=(0,s*ymin,0),plane_no=(0,s,0),clear_inner=True)["geom_cut"]
        bmesh.ops.holes_fill(bm,edges=[e for e in cut if isinstance(e,bmesh.types.BMEdge)])
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        bm.to_mesh(o.data); bm.free(); o.data.update()
        weld_slivers(o)
    return o
SPLITS=[]
def cut_part(o,blk,name,g,c,T,m=.4,drop=1.0,ext=1.0):
    # band(split=...): bake o's tool radius, then o keeps o - block and the new part `name` is o & block. The block's columns are
    # the band's from k on (plus one ext beyond the end), its rows the band's up to the seam (plus one drop below), and across
    # the depth it runs m out of the face, through the face and back points, and m behind the back: so the cut follows the
    # band's own seam row and column-k edges.
    V=lambda p: Vector(p)
    N3=lambda N: Vector((N.x,N.y,0))
    grid=[]
    for tc,bc,N,_ in blk:
        rows=[(V(tc[0])-Vector((0,0,drop)),V(bc[0])-Vector((0,0,drop)))]+[(V(a),V(b)) for a,b in zip(tc,bc)]
        grid.append([(F-N3(N)*m,F,B,B+N3(N)*m) for F,B in rows])
    tc,bc,N,Tc=blk[-1]; t=Vector((Tc.x,Tc.y,0))*ext
    grid.append([tuple(p+t for p in d) for d in grid[-1]])
    nc,nr,nd=len(grid),len(grid[0]),4
    idx=lambda a,b,d: (a*nr+b)*nd+d
    vs=[tuple(grid[a][b][d]) for a in range(nc) for b in range(nr) for d in range(nd)]
    fs=[]
    for a in range(nc-1):
        for b in range(nr-1):
            fs+=[[idx(a,b,0),idx(a+1,b,0),idx(a+1,b+1,0),idx(a,b+1,0)],[idx(a,b,3),idx(a,b+1,3),idx(a+1,b+1,3),idx(a+1,b,3)]]
        for d in range(nd-1):
            fs+=[[idx(a,0,d),idx(a,0,d+1),idx(a+1,0,d+1),idx(a+1,0,d)],[idx(a,nr-1,d),idx(a+1,nr-1,d),idx(a+1,nr-1,d+1),idx(a,nr-1,d+1)]]
    for b in range(nr-1):
        for d in range(nd-1):
            fs+=[[idx(0,b,d),idx(0,b+1,d),idx(0,b+1,d+1),idx(0,b,d+1)],[idx(nc-1,b,d),idx(nc-1,b,d+1),idx(nc-1,b+1,d+1),idx(nc-1,b+1,d)]]
    me=bpy.data.meshes.new(name+" cutter"); me.from_pydata(vs,[],fs)   # a bare block, never registered as a part
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    me.transform(T); me.update()   # the band's own float32 transform, so the shared edges stay identical
    cutter=bpy.data.objects.new(name+" cutter",me); bpy.context.scene.collection.objects.link(cutter)
    with bpy.context.temp_override(object=o,active_object=o): bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
    part=o.copy(); part.data=o.data.copy(); part.name=part.data.name=name; add(part,g,c)
    kd=KDTree(len(o.data.vertices))
    for v in o.data.vertices: kd.insert(v.co,v.index)
    kd.balance()
    for t,op in ((o,"DIFFERENCE"),(part,"INTERSECT")):
        b=t.modifiers.new("Split "+name,"BOOLEAN"); b.operation=op; b.solver="EXACT"; b.object=cutter
        with bpy.context.temp_override(object=t,active_object=t):
            bpy.ops.object.modifier_move_to_index(modifier=b.name,index=0)
            bpy.ops.object.modifier_apply(modifier=b.name)
        bm=bmesh.new(); bm.from_mesh(t.data); new={v for v in bm.verts if kd.find(v.co)[2]>1e-6}   # only the cut's slivers: the
        bmesh.ops.dissolve_degenerate(bm,dist=.003,edges=[e for e in bm.edges if e.verts[0] in new or e.verts[1] in new])   # tool radius's own short edges stay
        bm.to_mesh(t.data); bm.free()
    weld_slivers(part)
    bpy.data.objects.remove(cutter,do_unlink=True); bpy.data.meshes.remove(me)
    return o
def bar(p,q,w,n=6,m=3):   # (x,z) grid of a member of width w on the upper side of p->q
    d=Vector((q[0]-p[0],q[1]-p[1])); L=d.length; d=d/L; nr=Vector((-d.y,d.x))
    if nr.y<0: nr=-nr
    return [[(p[0]+d.x*L*i/(n-1)+nr.x*w*j/(m-1),p[1]+d.y*L*i/(n-1)+nr.y*w*j/(m-1)) for j in range(m)] for i in range(n)]
def belt_tuck(x,z): return .55*(1-ease((z-ZB(x)-.2)/2.2))   # pulls frame/trim bands in over the shoulder, which the lowered belt left proud
def fslab(name,cols,g,s,c="black",lo=-.6,hi=.65,tuck=None,r=.08):
    # Round 16 (G3): every frame, trim and pane is laid on the leaning greenhouse surface fy(z) - gh_d(x, z) rather than on fy.
    # A black frame core (lo -.6) thins towards the header to 0.64, so its inner face stays clear of the roof's eave; lo and hi
    # may also be functions of (x, z).
    tk=tuck or (lambda x,z: 0)
    H=hi if callable(hi) else (lambda x,z: hi)
    if callable(lo): Lo=lo
    elif lo==-.6: Lo=lambda x,z: max(-.6,H(x,z)-.64-.61*(1-gh_r(x,z)))
    else: Lo=lambda x,z: lo
    def at(x,z,o): return (x,s*(fy(z)-gh_d(x,z)+o-tk(x,z)),z)
    return slab(name,[[at(x,z,H(x,z)) for x,z in col] for col in cols],
                [[at(x,z,Lo(x,z)) for x,z in col] for col in cols],g,c,r)
def slab_grids(name,grids,g="fixed",c="green",r=.1):   # c29: several closed slabs (top, base grids) in one object
    VS,FS=[],[]
    for top,base in grids:
        n,m=len(top),len(top[0]); o=len(VS); vs=[tuple(v) for col in top for v in col]+[tuple(v) for col in base for v in col]
        fs=[[i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1] for i in range(n-1) for j in range(m-1)]
        fs+=[[v+n*m for v in reversed(f)] for f in fs.copy()]
        border=[i*m for i in range(n)]+[(n-1)*m+j for j in range(1,m)]+[i*m+m-1 for i in range(n-2,-1,-1)]+list(range(m-2,0,-1))
        fs+=[[a,b,b+n*m,a+n*m] for a,b in zip(border,border[1:]+border[:1])]
        VS+=vs; FS+=[[v+o for v in f] for f in fs]
    return mesh(name,VS,FS,g,c,r)
def shell(name,grid,th,up,g="fixed",c="black",r=.08):
    # A gridded surface thickened by th against the side facing `up`.
    n,m=len(grid),len(grid[0]); top,base=[],[]
    for i in range(n):
        tc,bc=[],[]
        for j in range(m):
            du=grid[min(i+1,n-1)][j]-grid[max(i-1,0)][j]; dv=grid[i][min(j+1,m-1)]-grid[i][max(j-1,0)]
            N=du.cross(dv).normalized()
            if N.dot(Vector(up))<0: N=-N
            tc.append(tuple(grid[i][j])); bc.append(tuple(grid[i][j]-N*th))
        top.append(tc); base.append(bc)
    return slab(name,top,base,g,c,r)
# Roof crown fitted to the owner's side photograph (camera-corrected): front edge x -8, crest near x 10, then a steady fall to the C-pillar head.
ZCR=([(-8.0,43.80),(-5,44.00),(-1,44.20),(3,44.25)] if C20_I2 else [(-8.0,43.0),(-5,43.45),(-1,43.8),(3,44.05)])+[(10,44.1),(17,43.9),(24,43.7),(29.2,43.35),(32.5,42.85)]
def zc(x): return curve(x,ZCR)            # never name a local variable zc
def ry(x): return fy(zc(x)-1.2)-1.05      # about 20.7
def roof_top(x,y): return zc(x)-1.2*(y/ry(x))**2
def zc2(x): return zc(x) if x<=32.5 else 42.85-.15*(x-32.5)   # zc continued past its last key at the same slope
def ry2(x): return fy(zc2(x)-1.2)-1.05
RROLL,RX0,RX1=.5,27.0,34.0   # the roof rolls over into the rear screen along its last 7 mm, as the photographed roofline does
def roll_off(x): return RROLL*ease((x-RX0)/(RX1-RX0))
def crown(x): return 1-.85*ease((x-28.0)/5.0)   # the crown flattens over the last 5 mm, so the roof's rear corners stand as high as the photographed outline
def roof_top2(x,y): return zc2(x)-roll_off(x)-1.2*crown(x)*(y/ry2(x))**2
TX,TY=32.0,18.1          # rear-screen top corner = C-pillar inner top
RBOW=1.8                 # the screen's top edge bows rearward at the centre, as the real glass does
def xs_top(y): return TX+RBOW*(1-min(1,abs(y)/TY)**2)    # roof rear edge, i.e. the screen opening's top
# A-pillar top line: the windscreen pillar's apparent edge from its foot at the scuttle up to the roof's front corner.
A_KEYS0=[(-31,29.95),(-28,30.9),(-24.8,32.8),(-19.8,35.9),(-14.8,39.05),(-11.8,40.5),(-9.3,41.4),(-6.5,41.95)]
# The first draft stood 1.0-1.6 mm low from the scuttle to the roof's front corner against the owner's side photograph at the
# registered camera (elevation 5 degrees); the roof's own front corner is already right, so the lift fades out there.
A_LIFT=[.98,1.08,1.23,1.52,1.08,.98,.69,.29]
A_KEYS=[(x,z+l) for (x,z),l in zip(A_KEYS0,A_LIFT)]
def a_line(x): return curve(x,A_KEYS)
def a_lift(x): return a_line(x)-curve(x,A_KEYS0)
# c31 N2: the A-trim seen from the side is one straight line from the mirror base to the header corner: zA31 (finished) is the
# line through the photo-side rays of (1300, 854) and (1600, 722) on the trim's plane; the lift is zA31 less the c30 trim centre
# (probe, finished), faded to 0 at the header (x -9) and, below the mirror base (x -25), to 0 at the belt join (x -29).
ZA31=((-25.03,34.55),(-10.56,41.35))
TRIM30=[(-29.0,29.62),(-27.0,31.20),(-25.0,32.98),(-23.0,34.40),(-21.0,35.81),(-19.0,37.08),(-17.0,38.35),(-15.0,39.93),(-13.0,40.68),(-11.0,41.43),(-9.0,41.95)]
def zA31(xf): (x0,z0),(x1,z1)=ZA31; return z0+(z1-z0)*(xf-x0)/(x1-x0)
def dzA31(xf):
    if xf<-25.0: return dzA31(-25.0)*ease5((xf+29.0)/4.0)
    k=max(i for i in range(len(TRIM30)-1) if TRIM30[i][0]<=xf) if xf>TRIM30[0][0] else 0; (x0,z0),(x1,z1)=TRIM30[k],TRIM30[k+1]
    return (zA31(xf)-(z0+(z1-z0)*max(0.,min(1.,(xf-x0)/(x1-x0)))))*(1-ease5((xf+13.5)/4.5))
if C31_HEADER:
    _ax=sorted(set([x for x,_ in A_KEYS0]+[(xf-X_BAKE)/S_BAKE for xf in (-29.0,-25.0,-23.0,-19.0)]))
    A_KEYS31=[(x,a_line(x)+dzA31(x*S_BAKE+X_BAKE)/S_BAKE) for x in _ax]
    A_KEYS=A_KEYS31
    _d2=[zA31(x-1)-2*zA31(x)+zA31(x+1) for x in (-24.,-18.,-12.)]; assert max(map(abs,_d2))<1e-9
    assert abs(zA31(-25.03)-34.55)<=.1 and abs(zA31(-10.56)-41.35)<=.1
    print("C31 zA31 OK: linear (2nd diff %.1e); lift at x -27/-25/-21/-17/-15.4/-13/-11/-9: %s"%(max(map(abs,_d2)),
          " ".join("%+.2f"%dzA31(x) for x in (-27,-25,-21,-17,-15.4,-13,-11,-9))))
# c16 R1 (a): the A-pillar's top (only the pillar band reads it; the frame and its trim keep a_line, see the c16 report).
# R1_A=0: ruled fallback 2 -- (a) is OPEN: aft of x -14.2 the roof cap clips the lifted top, so the photo-side outline stays
# 1.096 at u1588 (R A-pillar); read literally in f_hi/f_lo too it gives 0.802 and moves the R2 trim off the photo (p95 1.253).
# c20 I2 fallback 2: with R1_A=1 _r1_pillar_check fails (band bottom - (trim top - 0.10) max 0.880 > 0; it reads a_line16, any ZCR keys)
R1_ON=1; R1_A=0; R1_LA=.98; R1_B=.82
def LA(x): return R1_LA*ease((x+19.8)/7.0) if R1_ON and R1_A else 0.
def a_line16(x): return a_line(x)+LA(x)
def _r1_aline_check():
    xs=[-31+.05*i for i in range(521)]; a=[a_line16(x) for x in xs]; d=min(b-c for c,b in zip(a,a[1:]))
    print("C16 R1 self-check a_line16: min step %.5f over [-31,-5] (non-decreasing %s); fin lift at x -14.5/-13.3/-12.0:"%(d,d>=-1e-12),
          [round(FIN*LA(x),3) for x in (-14.5,-13.3,-12.0)])
    assert d>=-1e-12
if R1_ON: _r1_aline_check()
def _r1_pillar_check(s,a_top,a_bot):
    xs=[-31+.1*i for i in range(261)]; zt=[a_top(x) for x in xs]; d=min(b-a for a,b in zip(zt,zt[1:]))
    sw=[i for i in range(1,len(xs)) if (a_line16(xs[i])>zt[i]+1e-9)!=(a_line16(xs[i-1])>zt[i-1]+1e-9)]
    gap=max([abs(a_line16(xs[j])-zt[j]) for i in sw for j in (i-1,i)] or [0.])   # the cap's distance from a_line16 at the hand-off
    tt=[(x,a_line(x)-1.15+r2_t(x)/S_BAKE,a_bot(x)) for x in R2_X]
    worst=max(b-(t-.10) for x,t,b in tt)
    print("C16 R1 self-check pillar %s: top min step %.5f (non-decreasing %s); hand-off to roof_z-.3 at x %s, gap there %.4f; "
          "bottom - (trim top - 0.10) at the trim stations max %.4f:"%("L" if s<0 else "R",d,d>=-1e-9,[round(xs[i],1) for i in sw],gap,worst),
          [round(b-t,3) for x,t,b in tt])
    assert d>=-1e-9 and gap<=.05 and worst<=1e-9
ZBC=[(51,32.2),(56,32.0),(62,31.6),(68,31.1),(73.8,30.4)]
TAIL_CROWN=.55   # round 15: at the trailing edge the lid's centre line stands about .55 above its corners (the first model had none); the lower edge is not touched
def dz_deck(xf):   # c30 T2 (D12): the deck centre line's raise, finished x in, finished mm out
    s_=lambda t: (lambda u: u*u*(3-2*u))(max(0.,min(1.,t)))
    if C32_TAIL and xf<=58: return .40*ease5((xf-50)/8)   # c32 2.12 (D16): the rise eases over 8 mm, so no facet at x 52
    if xf<=52: return .40*s_((xf-50)/2)
    if xf<=64: return .40
    return .40*(1-s_((xf-64)/5))
if C30_TAIL:
    _xs=[48+.01*i for i in range(2301)]; _d=[dz_deck(x) for x in _xs]
    print("T2 keys ok dz(50,52,64,69)=%s max|f''|=%.3f /mm2 (self-check 0.10) C1=%s"%([round(dz_deck(x),3) for x in (50,52,64,69)],
          max(abs(_d[i+1]-2*_d[i]+_d[i-1])/1e-4 for i in range(1,len(_d)-1)),max(abs(_d[i+1]-_d[i]) for i in range(len(_d)-1))<.01))
    if C32_TAIL: print("C32 2.12 deck: ramp 50-58 max|f''|=%.4f /mm2 (spec 0.03), fall 64-69 max|f''|=%.4f (unchanged)"%(
          max(abs(_d[i+1]-2*_d[i]+_d[i-1])/1e-4 for i in range(1,len(_d)-1) if _xs[i]<=58.5),max(abs(_d[i+1]-2*_d[i]+_d[i-1])/1e-4 for i in range(1,len(_d)-1) if _xs[i]>=63.5)))
def boot_top(x,y):
    zs=ZB(x)+.35; cf=1-min(1,(y/(W(x)-2.9))**2); z=zs+(curve(x,ZBC)-zs)*cf
    if C30_TAIL: z+=dz_deck(x*S_BAKE+X_BAKE)/S_BAKE*cf   # c30 T2: scaled by the crown's own factor, so the shoulder holds
    return z-TAIL_CROWN*ease((x-62)/8)*ease((abs(y)-12)/10)
LID_END=20.8+1.4   # round 15: the photographed lid's shut lines stand 1.4 further out at the tail (|y| 22.9 against 21.5)
def lid_hw(x): return 19.45+1.35*ease((x-49.4)/12)+(LID_END-20.8)*ease((x-57.4)/12.6)   # the extra 1.4 starts behind the C-pillar feet (to x 57.7): a taper twice as steep beside them lets the opening lid's edge catch their front ends
# The shallow taper is shared by the lid, gutter and deck. Their offsets leave room for the opening sweep.
JD,JR=.85,.8
def lid_rs(x): return lid_hw(x-JR)-.3      # outer edge of the boot lid side rail
def jx(x0,x1,n0,n1): return seq(x0,x1,n0+n1+8)
def xd_c8(z): return 37.35-.88*(z-29.4)   # c8's divider line: the C-pillar's outer jamb keeps it (c9 R3 write set)
# c9 R3 (ruling-c9-final): the divider's visible rear edge (xd - .325) runs through the side photograph's finished targets
# x 31.00 / 27.78 / 24.57 at z 31.00 / 36.45 / 41.90: a least-squares line in design units through the unbaked targets.
def _r3_fit():
    Z=[z/S_BAKE for z in (31.00,36.45,41.90)]; X=[(x-X_BAKE)/S_BAKE for x in (31.00,27.78,24.57)]
    zm,xm=sum(Z)/3,sum(X)/3; b=sum((z-zm)*(x-xm) for z,x in zip(Z,X))/sum((z-zm)**2 for z in Z)
    return xm+b*(29.4-zm),-b
XDR0,XDS=_r3_fit()
assert abs(XDR0+.325-32.774)<.02 and abs(XDS-.59)<.01, ("R3 solved divider line",XDR0+.325,XDS)
def xd_rear(z): return XDR0-XDS*(z-29.4)
R3_FB=0   # c9 R3 dispute ruling: the cheek, the backers, the C-pillar's jamb and the loop follow the divider (1: c8 x)
def xdb(z): return xd_c8(z) if R3_FB>=1 else xd(z)   # the backers' line
def xd(z): return (xd29(z) if C29_GLASS else xd_rear(z))+.325          # rear-door divider line: its rear edge is .325 aft of the columns' mean -.75+.425k
# c29 2A-3 (M5): the divider's rear edge through the side photograph's frame line, finished (x, z): the top held at c28's x at
# z 41.95, then (27.9, 38.3), (31.1, 34.4) and the belt foot (34.32, 30.29); PCHIP in z, linear beyond the end keys.
def _xd29_keys():
    pts=[(41.95,None),(38.3,27.9),(34.4,31.1),(30.29,34.32)]
    K=[]
    for zf,xf in pts:
        zd=zf/S_BAKE; K.append((zd,xd_rear(zd) if xf is None else (xf-X_BAKE)/S_BAKE))
    return sorted(K)
XD29K=_xd29_keys()
def xd29(z):
    K=XD29K
    if z<K[0][0]: return K[0][1]+(z-K[0][0])*(K[1][1]-K[0][1])/(K[1][0]-K[0][0])
    if z>K[-1][0]: return K[-1][1]+(z-K[-1][0])*(K[-1][1]-K[-2][1])/(K[-1][0]-K[-2][0])
    return _pchip28(K,z)
def wt(x): return zc(x)-3.5               # window-opening top = underside of the door header
CFK=[(30.3,43.9),(31.1,43.7),(32.9,42.2),(34.2,40.4),(36.0,38.1),(38.6,34.9),(39.8,32.4),(40.6,30.0),(41.3,26.4)]
def CF(z): return curve(z,CFK)-(dX29(z) if C29_GLASS else 0.)            # rear quarterlight to C-pillar: x as a function of z
# c29 2A-4 (M6): the quarter light's rear edge forward by dX(z), finished (z, forward mm), PCHIP; returned in design units
C29_M6=1.0   # fallbacks: 0.75, then apex only
DX29K=[(31.3,1.80),(33.0,1.75),(36.0,1.30),(38.5,1.70),(39.5,1.68),(40.9,1.55),(42.5,.80),(43.9,0.)]
def dX29(z): return C29_M6*_pchip28(DX29K,z*S_BAKE)/S_BAKE
# Round 16 greenhouse (G3). The side glass leans in: the door-frame trims' outer line runs from the photographed belt to
# |y| 21.35 at the front header (x <= 12 final), 20.3 at x 22 and 19.4 at the C-pillar top (x 30). gh_d is how far a frame,
# trim or pane at (x, z) stands inside fy; it grows linearly from the belt top to gh_top and is held there above. Near the
# windscreen the frame's inner face keeps 0.42 clear of the screen's side seal, which stays where it was.
GH_OUT=[(-40,20.93),(13.24,20.93),(23.04,19.90),(30.88,19.02),(36,18.6)]
def gh_out(x): return curve(x,GH_OUT)
def gh_top(x): return zc2(x)-2.2
def gh_r(x,z):
    z0=ZB(x)+.5; return max(0.,min(1.,(z-z0)/max(.5,gh_top(x)-z0)))
SEAL_V=.98   # G3: the windscreen's side seals end at v .98 (0.6-0.7 wide, was 1.2); the glass opening (v .948) is unchanged
def seal_y(x): u=max(0.,min(1.,(x+29.5)/22.7)); return SEAL_V*(23.5*(1-u)+19.7*u)   # the windscreen side seal's outer edge
def gh_d(x,z):
    r=gh_r(x,z); d=(fy(gh_top(x))+.85-gh_out(x))*r
    if x<-6.0: d=min(d,fy(z)+.85-(seal_y(x)+.42+.84+.61*(1-r)))
    return max(0.,d)
def gy(x,z): return fy(z)+.85-gh_d(x,z)   # the trims' outer line
WT_UP,HD_UP=.88,1.68   # G5: the window opening's top stands 0.9 higher; the header rail above it is 0.8 deep
def yawed(add_fn,p,deg):
    M=Matrix.Translation(Vector(p))@Matrix.Rotation(math.radians(deg),4,"Z")@Matrix.Translation(-Vector(p))
    def inner(obj,group="fixed",colour="green"):
        obj.data.transform(M); obj.data.update(); return add_fn(obj,group,colour)
    return inner
def skin(name,xs,yr,topf,th,g,c="green",r=.1,n=9):
    top=[[(x,y,topf(x,y)) for y in seq(*yr(x),n)] for x in xs]
    return slab(name,top,[[(x,y,z-th) for x,y,z in col] for col in top],g,c,r)
def prism(name,poly,y0,y1,g="fixed",c="black",r=.15):
    return rings(name,[[(x,y,z) for x,z in poly] for y in (y0,y1)],g,c,r)
def xof(plan,y): return curve(abs(y),[(p[1],p[0]) for p in plan])
def part(plan,y0,y1,s=1,n=9): return [(xof(plan,y),s*y) for y in seq(y0,y1,n)]
# Bumper plan (design x after the nose cut). The corner rounds off into the wing's side, 1 unit inside the lamps' sweep.
FB=[(-71.76,0),(-71.66,7),(-71.25,13),(-70.7,16.5),(-69.75,20),(-68.95,22.4),(-68.15,24.5),(-67.2,25.95),(-65.48,26.93),(-63.03,27.48),(-60.585,27.75),(-58.79,27.85)]
# Nose and lamp plan. Flat across the beak, then swept back about 17 degrees: the owner's side photograph, registered with
# the model's camera, shows the lamps no further forward than that sweep. The corner meets the wing's front end flush.
LP=[(-70.86,0),(-70.86,3),(-70.5,6),(-69.8,8.6),(-68.85,12),(-67.65,16),(-66.4,20),(-65.5,23),(-65.0,25),(-64.65,26.3),(-63.45,27.15)]
def arc_plan(xf,ys,R,angles):   # corner arc tangent to the rear face x=xf and to the side y=ys
    cx,cy=xf-R,ys-R
    return [(round(cx+R*cos(math.radians(a)),3),round(cy+R*sin(math.radians(a)),3)) for a in angles]
# Tail plan: the owner's photographs show a flat tail face and a tight plan corner, with the lamps wrapping only about
# 4 mm onto the quarter. Bumper corner R5 about (70,22.8); body corner R4.6 about (68.8,22.7); both flat across the face.
RB=[(75,0),(75,16),(75,17.7),(75,19.4),(75,21.1)]+arc_plan(75,27.8,5.0,(0,15,30,45,60,75,90))+[(68.2,27.8),(65.5,27.8),(62,27.8),(58,27.8),(55.5,27.8),(53.15,27.65)]   # even spacing round the corner keeps the spline's normals true
RB_C9=RB
# c10 R1: the photographed bumper's lower end sweeps forward from the centre (x 75) to 72.25 at |y| 26.5 (finished mm): a PCHIP
# over the ruled anchors, then one monotone cubic join, tangent to it and to the c9 side run at the side run's first knot
# (design (70, 27.8) = finished (69.898, 28.357)); the side knots are c9's. Knots about 0.5 apart, so the band's spline
# stays on the curve. RB_HOME maps a point of the new plan to its homologous c9 station (same |y| up to 26.5, the same
# fraction of arc length along c9's corner from |y| 26.5 to the side run), where the chrome and rubber read c9's height.
def _pchip(X,Y):
    h=[b-a for a,b in zip(X,X[1:])]; d=[(Y[i+1]-Y[i])/h[i] for i in range(len(h))]; m=[0.]*len(X)
    for i in range(1,len(X)-1):
        if d[i-1]*d[i]>0:
            w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    def end(h0,h1,d0,d1):
        e=((2*h0+h1)*d0-h0*d1)/(h0+h1)
        if e*d0<=0: return 0.
        if d0*d1<=0 and abs(e)>abs(3*d0): return 3*d0
        return e
    m[0]=end(h[0],h[1],d[0],d[1]); m[-1]=end(h[-1],h[-2],d[-1],d[-2])
    def f(x):
        i=max(0,min(len(h)-1,next((k for k in range(len(h)) if x<=X[k+1]),len(h)-1))); t=(x-X[i])/h[i]
        return (2*t**3-3*t*t+1)*Y[i]+(t**3-2*t*t+t)*h[i]*m[i]+(-2*t**3+3*t*t)*Y[i+1]+(t**3-t*t)*h[i]*m[i+1]
    return f,m[-1]
# c21 I4 (defender D1): the A-pillar surround's section depth. Inboard move P(x) w(x) (finished mm, finished x, near side; the
# fslab sign mirrors it) through the six photo-front seeds, PCHIP held flat beyond them, cosine-tapered to 0 over 3 mm beyond
# each end (header join aft of -12.67, belt/foot join ahead of -29.017). y only: x and z of every vertex stay.
C21_P=[(-26.017,2.299),(-24.127,2.327),(-22.242,2.255),(-20.202,2.010),(-18.010,1.830),(-15.670,1.573)]
C21_PK=1.0   # ruled F1: 1.15
_c21p,_=_pchip([x for x,_ in C21_P],[y for _,y in C21_P])
def c21_dyf(xf):   # finished in, finished out (the inboard magnitude, >= 0)
    x0,x1=C21_P[0][0],C21_P[-1][0]
    if xf<=x0-3 or xf>=x1+3: return 0.
    w=1. if x0<=xf<=x1 else .5*(1+math.cos(math.pi*min(abs(xf-x0),abs(xf-x1))/3))
    return C21_PK*_c21p(min(max(xf,x0),x1))*w
def c21_a(x):   # design x in, design inboard offset out (0 with the item off)
    return c21_dyf(x*S_BAKE+X_BAKE)/S_BAKE if C21_I4 else 0.
C21_ZS=[]   # design z of the A-foot sweep's pillar-end / belt-end columns (set in the front-door loop)
def c21_az(x,z): return c21_a(x)*ease((z-C21_ZS[1])/(C21_ZS[0]-C21_ZS[1]))
if C21_I4:   # ruled self-checks: the seeds are met (x PK), and nothing moves at the header and belt/foot joins
    for _x,_p in C21_P: assert abs(c21_dyf(_x)-C21_PK*_p)<=.02,(_x,c21_dyf(_x))
    assert c21_dyf(-12.67)==0. and c21_dyf(-29.017)==0. and c21_dyf(-10.)==0. and c21_dyf(-31.)==0.
# c22 I3 (defender D1): the same seeds as one C2 field D(s) along the trim centre line (finished mm, inboard, near side; the
# fslab sign mirrors it). s = arc length down the line (x, zA(x)) from the header end and on round the A-foot sweep's arc; PCHIP
# through the seeds (end slopes 0, so D' is continuous into the tapers), a quintic taper q over C22_HT of arc above the header
# seed and from the foot seed to the belt tangent xb (+ C22_FX along the front belt trim, ruled F1). y only; the pillar, frame,
# frame trim, sweep (and the belt trim's ramp) all read D at their own column's s, so the trim translates with the skin.
# bA carried ruled F1 (D = 0 at xb + 2.0, C22_FX 2.0), because with D = 0 at xb the 4.71 mm foot arc gives max |D''| 0.60 > 0.50;
# bA's side u1220 rose to 1.548 (> 1.498). bB: ruled F2 instead (both foot seeds - 0.40): D = 0 at xb again, max |D''| 0.49
C22_HT, C22_FX = 6.0, 0.0
C22_F2 = {-24.127: .40, -26.017: .40}   # ruled F2: foot seeds lowered (finished mm)
C22={}
def q5(t):
    t=min(max(t,0.),1.); return t**3*(10-15*t+6*t*t),30*t*t*(1-t)**2,60*t*(1-t)*(1-2*t)
def _c22_pchip(X,Y):   # PCHIP (X increasing) with 0 end slopes; returns value, d/dx, d2/dx2
    h=[b-a for a,b in zip(X,X[1:])]; d=[(Y[i+1]-Y[i])/h[i] for i in range(len(h))]; m=[0.]*len(X)
    for i in range(1,len(X)-1):
        if d[i-1]*d[i]>0:
            w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    def f(x):
        i=max(0,min(len(h)-1,next((k for k in range(len(h)) if x<=X[k+1]),len(h)-1))); H=h[i]; t=(x-X[i])/H
        a,b,c,e=Y[i],H*m[i],Y[i+1],H*m[i+1]
        v=(2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*b+(-2*t**3+3*t*t)*c+(t**3-t*t)*e
        d1=((6*t*t-6*t)*a+(3*t*t-4*t+1)*b+(-6*t*t+6*t)*c+(3*t*t-2*t)*e)/H
        d2=((12*t-6)*a+(6*t-4)*b+(-12*t+6)*c+(6*t-2)*e)/H**2
        return v,d1,d2
    return f
def c22_D(sv):   # finished s in; (D, D', D'') finished out
    c=C22
    if sv<=c["s0"] or sv>=c["se"]: return 0.,0.,0.
    if sv<c["sh"]:
        q,q1,q2=q5(1-(c["sh"]-sv)/C22_HT); return c["Dh"]*q,c["Dh"]*q1/C22_HT,c["Dh"]*q2/C22_HT**2
    if sv>c["sf"]:
        L=c["se"]-c["sf"]; q,q1,q2=q5((c["se"]-sv)/L); return c["Df"]*q,-c["Df"]*q1/L,c["Df"]*q2/L**2
    return c["P"](sv)
def _c22_interp(X,Y,x):
    i=max(1,min(len(X)-1,bisect.bisect_left(X,x))); t=(x-X[i-1])/(X[i]-X[i-1]); return Y[i-1]+t*(Y[i]-Y[i-1])
def c22_sline(x): return _c22_interp(C22["lx"],C22["ls"],x)
def c22_t(x): return c22_D(c22_sline(x))[0]/S_BAKE if C22_I3 else 0.   # design x in, design inboard offset out
def c22_sw(x,z):   # the A-foot sweep: its end columns at xa / xb, its radial columns by their angle round the arc centre
    c=C22
    if abs(x-c["xa"])<1e-9: sv=c["sa"]
    elif abs(x-c["xb"])<1e-9: sv=c["sb"]
    else:
        ph=math.atan2(z-c["C"][1],x-c["C"][0])
        while ph<c["phA"]-1e-6: ph+=2*pi
        assert ph<=c["phB"]+1e-6, ("c22 sweep column off the arc",x,z)
        sv=c["sa"]+S_BAKE*c["RS"]*(ph-c["phA"])
    return c22_D(sv)[0]/S_BAKE
def c22_bt(x): return c22_D(_c22_interp(C22["bx"],C22["bs"],x))[0]/S_BAKE   # the front belt trim's ramp (x >= xb)
def c22_setup(zA,zBl,xa,xb,C,phA,phB,RS):
    if C22: return
    S=S_BAKE; c=C22
    lx=seq(-31.6,5.2,7361); ls=[0.]*len(lx)
    for i in range(len(lx)-2,-1,-1):
        ls[i]=ls[i+1]+S*math.hypot(lx[i+1]-lx[i],zA(lx[i+1])-zA(lx[i]))
    c.update(lx=lx,ls=ls,xa=xa,xb=xb,C=(C.x,C.y),phA=phA,phB=phB,RS=RS)
    sa=c22_sline(xa); sb=sa+S*RS*(phB-phA)
    bx_=seq(xb,4.8,3101); bs=[sb]
    for i in range(1,len(bx_)): bs.append(bs[-1]+S*math.hypot(bx_[i]-bx_[i-1],zBl(bx_[i])-zBl(bx_[i-1])))
    c.update(sa=sa,sb=sb,bx=bx_,bs=bs)
    ss=[c22_sline((xf-X_BAKE)/S) for xf,_ in C21_P]; P=sorted(zip(ss,[C21_PK*d-C22_F2.get(xf,0.) for xf,d in C21_P]))
    c["P"]=_c22_pchip([a for a,_ in P],[b for _,b in P])
    c.update(sh=P[0][0],Dh=P[0][1],sf=P[-1][0],Df=P[-1][1]); c["s0"]=c["sh"]-C22_HT; c["se"]=sb+C22_FX
    for sv,dv in P: assert abs(c22_D(sv)[0]-dv)<=.02, ("c22 seed",sv,dv,c22_D(sv))
    for e in (c["s0"],c["se"]):
        for k in (-1e-9,1e-9): assert all(abs(v)<=1e-6 for v in c22_D(e+k)), ("c22 end not C2",e,c22_D(e+k))
    for j in (c["sh"],c["sf"]):
        jump=abs(c22_D(j-1e-7)[1]-c22_D(j+1e-7)[1]); assert jump<=.02, ("c22 D' jump",j,jump)
    smp=[c22_D(c["s0"]+k*.002) for k in range(int((c["se"]-c["s0"])/.002)+1)]
    m1,m2=max(abs(v[1]) for v in smp),max(abs(v[2]) for v in smp)
    assert m1<=1.10 and m2<=.50, ("c22 D'/D'' bound",m1,m2)
    print("C22 I3 field: s header end %.3f, header seed %.3f, foot seed %.3f, xa %.3f, xb %.3f, ramp end %.3f; foot taper %.3f mm; "
          "max |D'| %.3f, max |D''| %.3f; D at xa %.3f, at xb %.3f"%(c["s0"],c["sh"],c["sf"],sa,sb,c["se"],c["se"]-c["sf"],m1,m2,c22_D(sa)[0],c22_D(sb)[0]))
def c22_pillar(x,n):   # the A-pillar's rows: the door-side half moves by D, the windscreen half eases (q) to 0 at the windscreen row
    d=c22_t(x); return [d*(1. if j/(n-1)<=.5 else q5(2-2*j/(n-1))[0]) for j in range(n)]
# c23 I2 (lead D1 retry): D(x) = Q(x) T(x), finished x and mm, inboard. Q is the least-squares quadratic through the six seeds;
# T = q5 rising from 0 at the A-foot end (the belt tangent xb, as c22_t) over C23_LF, times q5 falling over x -16 -> -10. The whole
# A-pillar section (every row) and its coupled roster move inboard by D at each vertex's x (y only), so no row inverts.
C23_Q=(-0.00645,-0.34422,-2.25727); C23_LF=5.0; C23_H=(-16.0,-10.0); C23_QR=0.0   # ruled F2 would be C23_QR 0.40
C23={}
def c23_Q(x): a,b,c=C23_Q; return a*x*x+b*x+c-C23_QR,2*a*x+b,2*a
def c23_D(xf):   # finished x in; (D, dD/dx, d2D/dx2)
    q,q1,q2=c23_Q(xf); f,f1,f2=q5((xf-C23["xf"])/C23_LF); f1/=C23_LF; f2/=C23_LF**2
    h,h1,h2=q5((C23_H[1]-xf)/(C23_H[1]-C23_H[0])); L=C23_H[1]-C23_H[0]; h1/=-L; h2/=L*L
    T,T1,T2=f*h,f1*h+f*h1,f2*h+2*f1*h1+f*h2
    return q*T,q1*T+q*T1,q2*T+2*q1*T1+q*T2
def c23_setup(zA,xb):
    if C23: return
    S=S_BAKE; C23["xf"]=xb*S+X_BAKE
    for x,v in ((-26.017,2.332),(-22.242,2.208),(-18.010,1.850),(-15.670,1.553)): assert abs(c23_Q(x)[0]+C23_QR-v)<=.002, ("c23 Q",x,c23_Q(x))
    q1=[c23_Q(-26.0)[1],c23_Q(-15.7)[1]]; print("C23 I2 self-check: Q(-26.017) %.3f Q(-22.242) %.3f Q(-18.010) %.3f Q(-15.670) %.3f; Q' %.3f at -26.0, %.3f at -15.7"%(
        *(c23_Q(x)[0]+C23_QR for x in (-26.017,-22.242,-18.010,-15.670)),*q1))
    # D'' along the trim centre line's arc s (the c22 metric) and along x; d2D/ds2 = (D_xx - D_x z' z''/(1+z'^2)) / (1+z'^2), z = zA finished
    zf=lambda xf: zA((xf-X_BAKE)/S)*S; m2x=m2s=0.; at=None
    for k in range(int((C23_H[1]-C23["xf"])/.005)+1):
        xf=C23["xf"]+k*.005; d,d1,d2=c23_D(xf); h=.01; z1=(zf(xf+h)-zf(xf-h))/(2*h); z2=(zf(xf+h)-2*zf(xf)+zf(xf-h))/(h*h); g=1+z1*z1
        ds2=(d2-d1*z1*z2/g)/g; m2x=max(m2x,abs(d2))
        if abs(ds2)>m2s: m2s,at=abs(ds2),xf
    print("C23 I2 field: foot end x %.3f, LF %.2f, header taper %.1f..%.1f, Q reduced %.2f; D at x -26.06 %.3f (G4 v800 needs >= %.2f for 0.50), max |D''| s %.3f at x %.2f, x %.3f"%(
        C23["xf"],C23_LF,*C23_H,C23_QR,c23_D(-26.06)[0],2.009-.50,m2s,at,m2x))
    assert m2s<=.15, ("c23 I2 |D''| > 0.15",m2s,at)
    assert c23_D(-26.06)[0]>=2.009-.50, ("c23 I2 G4 v800 out of reach",c23_D(-26.06)[0])
C23_ROSTER=("A-pillar","front frame","front frame trim","A-foot trim sweep")
def c23_move():   # the rigid section move, design space, before the bake
    S=S_BAKE; names=[f"{L} {n}" for L in "LR" for n in C23_ROSTER]+["Windscreen seal left edge","Windscreen seal right edge","Windscreen side web left","Windscreen side web right"]
    for n in names:
        me=bpy.data.objects[n].data; k=0
        for v in me.vertices:
            d=c23_D(v.co.x*S+X_BAKE)[0]
            if d: v.co.y-=math.copysign(d/S,v.co.y); k+=1
        me.update(); print("C23 I2 %s: %d vertices moved"%(n,k))
C4_SEEDS=((-28.63,-1.33),(-28.14,-0.98),(-27.66,-0.83),(-26.68,-0.52),(-21.85,-0.37),(-19.91,-0.44),(-17.48,-0.47))
C4_XR=4.75   # design x of the front belt trim's rear end (bcols); the -0.42 term tapers to 0 over its last 6 finished mm
def c4_dzf(xf):   # finished mm in and out
    xr=C4_XR*S_BAKE+X_BAKE; return -.42*(1-q5((xf-(xr-6.))/6.)[0])-.91*math.exp((-28.63-xf)/C4_L)
def c4_dz(x): return c4_dzf(x*S_BAKE+X_BAKE)/S_BAKE if C23_C4 else 0.   # design in and out
def c4_check():
    v={x:round(c4_dzf(x),3) for x in (-28.63,-28.14,-27.66,-26.68,-21.85)}; res=[round(c4_dzf(x)-z,3) for x,z in C4_SEEDS]
    print("C23 C4 self-check: L %.2f, belt rear end x %.2f; dz"%(C4_L,C4_XR*S_BAKE+X_BAKE),v,"; seed residuals",res)
    if C4_L==1.00:
        for x,z in zip(v,(-1.33,-.98,-.77,-.55,-.42)): assert abs(v[x]-z)<=.006, ("c23 C4 dz",x,v[x],z)
    if C4_L==1.00: assert max(map(abs,res))<=.07, ("c23 C4 seed residuals",res)
    elif max(map(abs,res))>.07: print("C23 C4 WARNING: fallback L %.2f seed residuals exceed 0.07"%C4_L,res)
def _r1_plan():
    S,X=S_BAKE,X_BAKE
    ya=[0,1.0,4,8,13,16.5,20,24.5,26.5]; xa=[75.0,75.0,74.85,74.40,73.75,73.15,72.70,72.30,72.25]
    f,m=_pchip(ya,xa)
    run=[(f(y),y) for y in [0,.5,1.0]+seq(1.5,26.5,51)]
    P0=Vector((xa[-1],ya[-1])); P3=Vector(((70-0)*S+X,27.8*S)); t0=Vector((m,1)).normalized()
    a=.5523*(P3.y-P0.y); b=.5523*(P0.x-P3.x); P1=P0+t0*a; P2=P3+Vector((b,0))
    bz=lambda t:(1-t)**3*P0+3*(1-t)**2*t*P1+3*(1-t)*t*t*P2+t**3*P3
    join=[bz(t) for t in seq(0,1,2001)]
    L=[0.]
    for p,q in zip(join,join[1:]): L.append(L[-1]+(q-p).length)
    knots=[(x,y) for x,y in run]+[tuple(join[min(range(len(L)),key=lambda k:abs(L[k]-L[-1]*i/6))]) for i in range(1,6)]
    des=[((x-X)/S,y/S) for x,y in knots]+RB_C9[-6:]
    return [((75.0 if abs(x-75)<1e-6 else x),y) for x,y in des],join,L
def rb_plan_table(R=4.0,q=3.0,ds=0.0005):
    # c12 R1.1 (lead plan4.py, ported to numpy): the chrome strip's outer track, finished mm, as a (|y|, x) table at ~0.0005 mm.
    # x 75 to |y| 1; slope PCHIP through (1,0) (2,-.06) (4,-.10) (8,-.115) (13,-.13) (16.5,-.15) integrated from x(1) 75; a
    # power-ramp clothoid k = k16+(1/R-k16)(s/L)^q from |y| 16.5 whose length L lands the closing arc of radius R, from its end
    # heading to 90 deg, tangent to the side at |y| 28.357.
    import numpy as np
    KY=np.array([1.,2.,4.,8.,13.,16.5]); KP=np.array([0.,-.06,-.10,-.115,-.13,-.15]); B,Y0=28.357,1.0
    h=np.diff(KY); d=np.diff(KP)/h; m=np.zeros(len(KY))
    for i in range(1,len(KY)-1):
        if d[i-1]*d[i]>0:
            w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    def end(h0,h1,d0,d1):
        e=((2*h0+h1)*d0-h0*d1)/(h0+h1)
        if np.sign(e)!=np.sign(d0): return 0.
        if np.sign(d0)!=np.sign(d1) and abs(e)>abs(3*d0): return 3*d0
        return e
    m[0]=end(h[0],h[1],d[0],d[1]); m[-1]=end(h[-1],h[-2],d[-1],d[-2])
    def P(y):
        i=np.clip(np.searchsorted(KY,y,side="right")-1,0,len(h)-1); t=(y-KY[i])/h[i]
        return (2*t**3-3*t*t+1)*KP[i]+(t**3-2*t*t+t)*h[i]*m[i]+(-2*t**3+3*t*t)*KP[i+1]+(t**3-t*t)*h[i]*m[i+1]
    ctr=lambda f,s: np.r_[0,np.cumsum((f[1:]+f[:-1])/2*np.diff(s))]
    yc=np.arange(Y0,16.5+ds/2,ds); xc=75+ctr(P(yc),yc); k16=-m[-1]/(1+KP[-1]**2)**1.5
    th0=np.arctan(.15)
    def corner(L,dd):
        s=np.arange(0,L+dd/2,dd); k=k16+(1/R-k16)*(s/L)**q; th=th0+ctr(k,s)
        if th[-1]>=np.pi/2: return None
        y=yc[-1]+ctr(np.cos(th),s); x=xc[-1]-ctr(np.sin(th),s)
        ph=np.linspace(th[-1],np.pi/2,6000)
        return np.r_[y,(y[-1]+R*(np.sin(ph)-np.sin(th[-1])))[1:]],np.r_[x,(x[-1]-R*(np.cos(th[-1])-np.cos(ph)))[1:]],th[-1]
    Ls=np.linspace(.2,60,600); v=np.array([np.nan if (r:=corner(L,.005)) is None else r[0][-1] for L in Ls])
    i=np.where((v[:-1]-B)*(v[1:]-B)<=0)[0][0]; lo,hi=Ls[i],Ls[i+1]
    f=lambda L: corner(L,ds)[0][-1]-B; flo=f(lo)
    for _ in range(50):
        L=(lo+hi)/2; fm=f(L)
        if (fm<0)==(flo<0): lo,flo=L,fm
        else: hi=L
    y,x,th1=corner(L,ds)
    Y=np.r_[np.linspace(0,Y0,200,endpoint=False),yc,y[1:]]; X=np.r_[np.full(200,75.),xc,x[1:]]
    return Y,X,dict(L=float(L),k16=float(k16),xs=float(x[-1]),yend=float(y[-1]),th1=float(np.degrees(th1)))
R1_R,R1_Q=4.0,3.0   # c12 R1.1 (fallback 2: R 3.0, q 3)
_RBT_Y,_RBT_X,_RBT_I=rb_plan_table(R1_R,R1_Q); _R1_XT=_RBT_I["xs"]
def rb_plan(absy):   # finished |y| -> finished x of the strip's outer track (linear in the 0.0005 table)
    import numpy as np
    return 75.0 if absy<=1.0 else (_RBT_X[-1] if absy>=_RBT_Y[-1] else float(np.interp(absy,_RBT_Y,_RBT_X)))
def _c12_plan(step=.25):
    # knots every `step` of arc along the table (design units), then c9's side run forward of the tangent point, graded
    import numpy as np
    S,X=S_BAKE,X_BAKE; Y,Xt=_RBT_Y,_RBT_X
    d=np.r_[0,np.cumsum(np.hypot(np.diff(Y),np.diff(Xt)))]; n=max(2,int(round(d[-1]/step)))
    s=np.linspace(0,d[-1],n+1); ky=np.interp(s,d,Y); kx=np.interp(s,d,Xt); ky[-1],kx[-1]=Y[-1],Xt[-1]
    knots=[(float(x),float(y)) for x,y in zip(kx,ky)]
    XT=(Xt[-1]-X)/S; side=[(XT-a,27.8) for a in (.25,.5,1.0,1.75,3.0)]+[p for p in RB_C9[-6:] if p[0]<XT-3.5]
    des=[((x-X)/S,y/S) for x,y in knots]; des[-1]=(XT,27.8); des+=side
    join=[Vector((float(x),float(y))) for x,y in zip(Xt,Y) if y>=26.5-1e-9][::20]+[Vector((float(Xt[-1]),float(Y[-1])))]
    L=[0.]
    for p,q in zip(join,join[1:]): L.append(L[-1]+(q-p).length)
    print(f"c12 R1 plan R {R1_R} q {R1_Q}: L {_RBT_I['L']:.4f} th1 {_RBT_I['th1']:.2f} tangent x {Xt[-1]:.4f} finished; {len(des)} knots; "
          "x at |y| "+" ".join(f"{a}:{rb_plan(a):.3f}" for a in (0,2,4,8,13,16.5,20,22,24,25,26,27,27.5,28,28.2,28.357)))
    return [((75.0 if abs(x-75)<1e-6 else x),y) for x,y in des],join,L
R1_FB=0   # c10 R1 fallback in force: 0 ruled plan; 3 bumper rows deferred (cover, rubber, strip, corners and pads stay c9);
          # 4 R1 reverted (3, and the pipe held: with c9's cover no inlet ring is buried, so the pipe preflight fails)
R2_FB=0   # c10 R2: 0 ruled -1.50; 1 -1.00; 2 deferred (the tail face stays c9)
RB,_R1_JOIN,_R1_JL=_c12_plan()
if R1_FB>=3: RB=RB_C9
def _c9_corner():   # c9's plan through band()'s spline, finished units, the corner from |y| 26.5 to the side run's first knot
    pts=[(x,-y) for x,y in reversed(RB_C9[1:])]+RB_C9; n=len(RB_C9)-1; out=[]
    for u in seq(n,2*n,4001):
        P=path(pts,u); out.append(Vector((P.x*S_BAKE+X_BAKE,P.y*S_BAKE)))
    return out
_R1_C9=_c9_corner()
def _c9_x_at(yf):
    for p,q in zip(_R1_C9,_R1_C9[1:]):
        if p.y<=yf<=q.y and q.y>p.y: return p.x+(q.x-p.x)*(yf-p.y)/(q.y-p.y)
    raise ValueError(yf)
_R1_C9J=[p for p in _R1_C9 if p.y>=26.5-1e-9 and p.x>=70*S_BAKE+X_BAKE-1e-9]
_R1_C9J=[Vector((_c9_x_at(26.5),26.5))]+_R1_C9J
if _R1_XT<70*S_BAKE+X_BAKE-1e-6:   # the new corner ends ahead of c9's, on c9's side run; its homolog runs on along that side
    _R1_C9J+=[Vector((x,27.8*S_BAKE)) for x in seq(70*S_BAKE+X_BAKE,_R1_XT,41)[1:]]
_R1_C9L=[0.]
for p,q in zip(_R1_C9J,_R1_C9J[1:]): _R1_C9L.append(_R1_C9L[-1]+(q-p).length)
def RB_HOME(x,y):   # design point on the c10 plan -> design point of its homologous c9 station
    xf,yf=x*S_BAKE+X_BAKE,abs(y)*S_BAKE; sg=1 if y>=0 else -1
    if yf<=26.5: return ((_c9_x_at(yf)-X_BAKE)/S_BAKE,y)
    if xf<_R1_XT-1e-6: return (x,y)
    P=Vector((xf,yf)); best=None
    for i,(p,q) in enumerate(zip(_R1_JOIN,_R1_JOIN[1:])):
        d=q-p; t=max(0,min(1,(P-p).dot(d)/d.length_squared)); e=(p+d*t-P).length
        if best is None or e<best[0]: best=(e,(_R1_JL[i]+t*d.length)/_R1_JL[-1])
    s=best[1]*_R1_C9L[-1]
    for i in range(len(_R1_C9L)-1):
        if _R1_C9L[i]<=s<=_R1_C9L[i+1]:
            p,q=_R1_C9J[i],_R1_C9J[i+1]; t=(s-_R1_C9L[i])/max(1e-12,_R1_C9L[i+1]-_R1_C9L[i]); Q=p+(q-p)*t
            return ((Q.x-X_BAKE)/S_BAKE,sg*Q.y/S_BAKE)
    Q=_R1_C9J[-1]; return ((Q.x-X_BAKE)/S_BAKE,sg*Q.y/S_BAKE)
TSH=1.8   # round 15: the photographed tail face stands 1.8 further forward than the first model's (x 71.0-71.2 over the lamps against 72.8); the bumper's end stays at 75
TXF,TYS,TR=73.4-TSH,27.3,4.6      # tail face x (at z 18), body half-width at the corner, corner radius
TCX,TCY=TXF-TR,TYS-TR         # corner centre
RP=[(73.6-TSH,0),(73.6-TSH,8),(73.5-TSH,15),(TXF,TCY)]   # the flat face; the corner itself is the analytic arc in rx()
# Tail lamp tiers (z): lower red optic, smoked lens, upper red optic - a tall narrow unit that hugs the tail.
LZ=(19.0,21.3,24.35,26.3)   # outer values from the registered side photograph (grid z / 1.044, hedged +0.25); band split (bottom red / smoked / top red) 32/42/27 % of the design height, which reads 31/43/26 % on screen; two rear photographs measure 30/40/25 and 29/38/26 % per pixel column
LAMP_WRAP=3.25   # how far the fixed lamp group runs on along the quarter's side after the corner arc: the photographs show 3.0-3.8 (round 15; 2.4 before)
RDS_END=AX[1]-sqrt(RC_CUT**2-(13.7-ARC_Z)**2)   # R6, c7: the rear-door rubbing strip ends flush with the door's cut at its foot (z 13.7), so it keeps the 0.40 kerf to the arch lip
QF=18.0+.30/1.02002   # R3: the quarters' lower edge, one 0.30 x 0.20 groove above the bumper cover's top
RB_TOP=18.0     # top of the rear bumper cover, where the quarter and the lid's foot meet it; its chrome strip runs level with the door strips (14.75-15.3)
NOSE_LEAN=20   # degrees: the photographed lamp face and bonnet edge lean back 20-25 degrees; the earlier 10 left the nose cap 1-2 mm too far forward at z 23-25
LEAN=math.tan(math.radians(NOSE_LEAN))
def NOSE_LD0(z): return (z-18.2)*LEAN   # the c1 lean: a straight 20 degree face
# c2 L2.2 (lead L2.1 rulings R3 and 2): the face profile is keyed from CRV, the photographed centreline (data/curves.json),
# over its face knots z 16.75-21.51 (finished): the grille bars' face at y 0 stands FACE_PROUD in front of CRV, so the bars
# and the pocket 0.45 behind them both lie within the +-0.40 gate. Below and above the knots the c1 lean carries on.
# FDX(z) is the rearward offset this adds to NOSE_LD0, in design mm at design height z.
FACE_PROUD=.20
FACE_FDX=os.environ.get("ANTARES_FDX","1")!="0"   # 0: the c1 face (no profile), kept for the identity check
GRILLE_OUT=-.55
GRILLE_BACK=GRILLE_OUT-.25
def _fdx_keys():
    cl=json.loads((HERE.parent/"data"/"curves.json").read_text())["centreline"]["pts"]
    kn=sorted((p[2],p[0]) for p in cl if p[0]<-66 and 16.7<=p[2]<=21.6)
    bar0=xof(LP,0)-(GRILLE_OUT+.2)   # the bars' face at y 0, z 18.2 (design)
    return [(zf/FIN,(xf-FACE_PROUD+1.5018)/FIN-(bar0+NOSE_LD0(zf/FIN))) for zf,xf in kn]
FDX_K=_fdx_keys() if FACE_FDX else [(0.0,0.0)]
def _fdx_c1(z): return curve(z,FDX_K)
_FZE=FDX_K[-1][0]; _FS=(_fdx_c1(_FZE)-_fdx_c1(_FZE-1e-4))/1e-4; _FH=.5/FIN
def FDX(z):
    d=z-_FZE
    if d<=-_FH/2: return _fdx_c1(z)
    if d>=_FH/2: return _fdx_c1(_FZE)
    fext=_fdx_c1(z) if d<=0 else _fdx_c1(_FZE)+_FS*d; u=(d+_FH/2)/_FH
    return fext-_FS*_FH*(u**3-u**4/2)
# Lead L2.2 ruling: FDX eases out over |y| from the lamp's inner end (9.0) to 23.5 (design mm), so the outboard lamp keeps the
# side photo's setback against the centre (G-plan P1) and the swept corners, the wing's front end and its closed ports keep
# the c1 geometry (finished |y| 11: 0.95, 15: 0.65, 18: 0.35, 22: 0.05, from 24: 0). band() offsets along the plan normal,
# which turns sideways at the corners, so an ease in plan x reversed the sweep there (ruled fallback 2, withdrawn).
FDX_Y0,FDX_Y1=9.0,23.5
def FDXW(p): return 1.0 if p is None else 1-ease((abs(p[1])-FDX_Y0)/(FDX_Y1-FDX_Y0))
def NOSE_LD(z,p=None):   # how far the nose face (lamps, beak, grille, bonnet lip) stands back of the plan at height z (and plan point p); every nose part reads it
    return NOSE_LD0(z)+FDX(z)*FDXW(p)
NOSE_LD.ref=NOSE_LD0   # band(): the face at its reference height stays on the plan for the c1 lean; FDX moves it absolutely
NOSE_LD.xdep=True   # band() and plan_offset() pass the plan point
# The tail face is nearly vertical through the lamps (the owner's side photograph shows the lamp faces upright) and eases
# forward into the roll above them. LD(z) is its inward offset at height z.
LEAN_LO,LEAN_HI,LEAN_Z,LEAN_R=math.tan(math.radians(1.0)),math.tan(math.radians(5.0)),LZ[3]+1.5,1.5   # round 13's 10 deg ease from just over the lamps read, with the roll, as one 4.4 mm pillow; now the face stays upright to the roll
def LD(z):
    if z<=18: return 0.
    u=max(0,z-LEAN_Z)/LEAN_R
    return LEAN_LO*(z-18)+(LEAN_HI-LEAN_LO)*LEAN_R*((u**3-u**4/2) if u<=1 else (u-.5))
def partys(plan,ys,s=1): return [(xof(plan,y),s*y) for y in ys]
def plan_offset(plan,d,n=241):   # band()'s normal maths on the mirrored plan, moved d (or d(p) at the plan point p) towards (-40,0); y >= 0 half
    pts=[(x,-y) for x,y in reversed(plan[1:])]+plan; out=[]; dd=d if callable(d) else (lambda x: d)
    for u in seq(0,len(pts)-1,n):
        P=path(pts,u); T=(path(pts,min(u+.01,len(pts)-1))-path(pts,max(u-.01,0))).normalized()
        N=Vector((-T.y,T.x))
        if N.dot(Vector((-40,0))-P)<0: N=-N
        q=P+N*dd((P.x,P.y))
        if q.y>=0: out.append((q.x,q.y))
    return out
FACE=plan_offset(LP,lambda p: -.12+NOSE_LD(24.0,p))   # lamp and beak faces at bonnet-edge height
def xface(y): return curve(abs(y),[(q[1],q[0]) for q in FACE])
def yface(x): return curve(x,[(q[0],q[1]) for q in FACE if q[1]>20])
# The bonnet's leading edge stands on the beak band's face line (SK_OUT proud of the lamp plan, leaning back 10 degrees from
# z 18.2) at its own height, so the edge is one curve in plan across the beak and over the lamps, with no step where the two meet.
SK_OUT=.38
FACE_ZS=(16.0,17.0,18.0,19.0,20.0,21.0,22.0,24.0) if FACE_FDX else (20.0,24.0)   # heights whose face lines are drawn exactly; between them (and beyond) the line is interpolated in offset (a grid once FDX bends the lean)
FACE_Z=sorted({round(NOSE_LD(z)-SK_OUT,9):[(q[1],q[0]) for q in plan_offset(LP,lambda p,z=z: NOSE_LD(z,p)-SK_OUT)] for z in FACE_ZS}.items())
def plan_monotone():   # lead L2.2-b ruling D1/D2: the face carrier rows (nose face moved by the bands' outs), z 16-24.5
    # (i) |y| 3 -> FDX_Y1: no fold (min dx/d|y| >= -0.002 and every reversing segment |dx| <= 0.001; certifies no fold, not
    # strict monotonicity). (ii) plan |y| >= FDX_Y1 (where FDXW is 0): every row point equals the FDX-off (c1) row within 1e-6,
    # so c2 leaves the corner alone; the c1 corner's offset swallowtail (|y| 24.8-25.8, z >= 20.75) is inherited and OPEN for
    # the seam rewrite.
    worst,n,dxw,dev=(9e9,0,0,0),0,0.0,(0.0,0,0,0)
    rowP=plan_offset(LP,0.0)
    for z in seq(16.0,24.5,35):
        for o in (-SK_OUT,-.15,0.0):
            row=plan_offset(LP,lambda p,z=z,o=o: NOSE_LD(z,p)+o); row0=plan_offset(LP,lambda p,z=z,o=o: NOSE_LD0(z)+o)
            for (x0,y0),(x1,y1) in zip(row,row[1:]):
                if y1<3.0 or y0>FDX_Y1: continue
                sl=(x1-x0)/(y1-y0) if y1>y0 else -9e9
                if not (y1>y0 and x1>x0): n+=1; dxw=max(dxw,abs(x1-x0))
                if sl<worst[0]: worst=(sl,z,o,y0)
            for q,q0,P in zip(reversed(row),reversed(row0),reversed(rowP)):
                if P[1]<FDX_Y1: break
                d=max(abs(q[0]-q0[0]),abs(q[1]-q0[1]))
                if d>dev[0]: dev=(d,z,o,q0[1])
    print("PLAN inboard: %d reversing segments, max |dx| %.4f; min dx/d|y| %.4f at z %.2f, out %.2f, |y| %.2f (design)"%((n,dxw)+worst))
    print("PLAN corner, plan |y| >= %.1f: max deviation from the FDX-off row %.2e at z %.2f, out %.2f, |y| %.2f"%((FDX_Y1,)+dev))
    assert worst[0]>=-0.002 and dxw<=0.001, "a face carrier row folds forward as |y| grows (plan sweep reversed)"
    assert dev[0]<=1e-6, "the face carrier rows move at the corner, where FDXW is 0"
plan_monotone()
def xface_z(y,z):
    d=NOSE_LD(z)-SK_OUT; k=1
    while k<len(FACE_Z)-1 and d>FACE_Z[k][0]: k+=1
    (d0,f0),(d1,f1)=FACE_Z[k-1],FACE_Z[k]; t=(d-d0)/(d1-d0)
    return curve(abs(y),f0)*(1-t)+curve(abs(y),f1)*t
WALLS={}
FW_R=.55   # the wing front end's top edge rolls over this radius at the cap's level, as the brow's front edge does where they meet
FW_TOP=ZB(-63.5)+.35   # the front end's top row: the column's cap level (its zhi + .35)
def wing_roll(z):   # how far the front face is drawn back at height z: a quarter round over the last FW_R of the column
    if z>FW_TOP+1e-6: return 0.0
    e=max(0.0,min(FW_R,z-(FW_TOP-FW_R)))
    return FW_R-sqrt(FW_R*FW_R-e*e)
def wing_end(z,y):
    # The wing's front end runs back along the lamp corner, just behind the lens face, between the lamp's foot and top, so
    # the lens wraps on to the wing's side with no end wall of body colour between them. Above the lamp (z 21.9-22.3) it steps
    # forward on to the bonnet lip's face line (SK_OUT proud), where the wing's top runs on into the brow and the bonnet's corner.
    m=ease((z-17.0)/.9); x0=NX(-66)
    if m<=0: return x0
    if z not in WALLS: WALLS[z]=plan_offset(LP,lambda p: NOSE_LD(z,p)-(.09+(SK_OUT-.09)*ease((z-21.9)/.4)))
    return x0+(min(-63.5,max(x0,curve(y,[(q[1],q[0]) for q in WALLS[z]])))-x0)*m+wing_roll(z)
def rx(y):
    a=abs(y); return xof(RP,a) if a<=TCY else TCX+sqrt(max(0,TR*TR-(a-TCY)**2))
def rxz(y,z): return rx(y)-LD(z)   # tail panel: upright through the lamps, leaning forward into the roll above them
# Owner's car: the boot's trailing edge and the tail corners' tops roll over, and the lamps start right under the roll.
# Lid skin, lid tail panel, rear deck and tail corners all follow this one arc, so the shut lines show no step.
RR=.45/1.02002 if C30_TAIL else .69   # c30 T3: 0.45 finished (the bead limit; still a roll). c6 Item 3: the roll's radius, 0.704 finished: both rear photographs show a crisp crease between deck and tail face (c5's 2.2 read as a cushion, R17/R26)
def rz0(y): return boot_top(rxz(y,30.5)-.6,y)   # height of the tail's top edge (30.7-31.3)
# c6 D4: the crisp roll keeps c5's crease height, its 45-degree point (P45). Round 0.69 from c5's top edge it stood 0.26
# (centre) to 0.36 (lid corner) finished above c5's as measured on c5's faceted lid, so the deck's trailing top sags by
# rhp aft of c5's roll start (rxc5) and the roll is built under the sagged line; the deck ahead of rxc5 does not move.
def rhp(y): return .257+.0045*min(abs(y),LID_END)
def rzc(y): return rz0(y)-rhp(y)-RR              # roll centre and lower tangent: clear of the lamps' top at LZ[3]
def rxc(y): return rxz(y,rzc(y))-RR              # roll centre x = upper tangent
def rsag(x,y):    # the sag: ease5 from c5's roll start to this roll's upper tangent, so the roll meets a deck of the old slope
    a=rxc5(y); return rhp(y)*ease5((x-a)/(rxc(y)-a))
def rdrop(x,y):   # top surfaces sag and curve down on to the roll ...
    d=x-rxc(y); return rsag(x,y)+(RR-sqrt(max(0,RR*RR-d*d)) if d>0 else 0)
def rpull(y,z):   # ... and the tail faces curve forward under it
    e=z-rzc(y); return RR-sqrt(max(0,RR*RR-e*e)) if e>0 else 0
RR_C5=2.2   # c5's roll radius: the lid keeps c5's deck and face samples outside the new corner (see "Boot lid")
def rzc5(y): return rz0(y)-RR_C5
def rxc5(y): return rxz(y,rzc5(y))-RR_C5
SIDES=((-1,"L"),(1,"R"))

# ---------------------------------------------------------------- B. fixed body sides, sills and posts
def arch_xs(ax,lo=-99,hi=99): return [x for x in (ax-AR*cos(pi*j/36) for j in range(37)) if lo<=x<=hi]
W4_PIN=22.0   # design z: G-regress c5's box top is 22.5 fin (22.06 d)
def front_arch_col(x):   # c5 W4: the wing's fore cut follows arch_edge; samples outside the blend keep their exact values
    a=math.acos(max(-1,min(1,(x-AX[0])/AR))); d=arch_d(AX[0],a)
    if d==0: return (x,x,arch_top(x),None,None)
    # The column keeps its c4 x and rows from row kp up, where row kp+1 is the highest row at or under W4_PIN, so every face whose
    # shape or shading changes stays under the pin (moving the whole column to the new edge point resampled the wing to its belt,
    # up to 0.034 fin off the c4 surface above the box). Below row kp the rows blend from the new edge point to row kp's c4 vertex.
    r=AR+d; xn,zn=AX[0]+r*cos(a),ARC_Z+r*sin(a); z0=arch_top(x); zhi=ZB(x)
    zs=[z0+(zhi-z0)*f for f in FWROWS]; kp=max(k for k in range(len(zs)-1) if zs[k+1]<=W4_PIN); zp=zs[kp]
    assert kp>=1 and zp-zn>.3, (x,kp,zp,zn)
    def zmap(f,zh):
        z=z0+(zh-z0)*f
        return z if z>=zp else zn+(z-z0)*(zp-zn)/(zp-z0)
    xmap=lambda z,y: x+(xn-x)*min(1,max(0,(zp-z)/(zp-zn)))
    return (xmap,xmap,zmap,zhi,None)
# The wing's front end (wing_end) steps back to the lamp's corner between z 17 and 17.9 and forward on to the lip's face line over
# z 21.9-22.3. ROWS has a single row in each step, which cut it into facets; these extra rows let each step round off as one smooth S.
R4_ON=1   # c15 R4: B-post, its inner return and the rear arch flange stop at the rocker's line
R4_Z=7.14; R4_DZ=R4_Z-6.5 if R4_ON else 0.
FW_Z0, FW_ZT = 13, ZB(NX(-66))   # foot and top of the front end's column
FWROWS=sorted(set(ROWS)|{round((z-FW_Z0)/(FW_ZT-FW_Z0),4) for z in (17.1,17.25,17.4,17.55,17.7,21.9,21.96,22.07,22.13,22.23)})
for s,L in SIDES:
    cs=[(wing_end,wing_end,13,None,None)]+[(x,x,13,None,None) for x in map(NX,(-63.1,-62,-60.3,-58.75))]
    cs+=[front_arch_col(x) for x in arch_xs(AX[0])]
    cs+=[(x,x,6.6,None,None) for x in (-34.22,-33.75)]+[(arc(XF),arc(XF),6.6,None,None)]
    if shell_only:
        if s == -1: wing_sections = {}
        wing_sections[s] = side("",cs,s,rows=FWROWS,grids=True)
    else:
        weld_slivers(side(L+" front wing",cs,s,rows=FWROWS))
    def shut_face(name,zs,cols,end,cap=None):
        top,base=[],[]
        for k in range(cols):
            tc,bc=[],[]
            for z in zs:
                zz=min(z,ZB(XF-1.75)); R=r_fix(XF,zz)
                xi=solve(arc(XF),zz,lambda x:inner_y(x,zz))
                p0=math.asin(max(-1,min(1,(inner_y(xi,zz)-YP+.3)/R))); ph=p0+(end(R)-p0)*k/(cols-1)
                zo=z if cap is None else zs[0]+(z-zs[0])*(min(zs[-1],cap(YP+(R+1.2 if ph<0 else R)*sin(ph)))-zs[0])/(zs[-1]-zs[0])
                tc.append((XF-R*cos(ph),s*(YP+R*sin(ph)),zo)); bc.append((XF-(R+1.2)*cos(ph),s*(YP+(R+1.2)*sin(ph)),zo))
            top.append(tc); base.append(bc)
        slab(name,top,base,"fixed","green",.08)
    # The inner face stops below the bonnet's swept rear corner; the visible outer shut face (|y| >= 24.8) keeps full height.
    shut_face(L+" A-post shut face",[7.0]+seq(5.9,28.4,15)[1:],10,lambda R:math.radians(-50),cap=lambda y:27.9+.5*ease((y-23.4)/1.0))   # starts on the rocker's bottom line (5.9): from 5.0 it hung a green stub below the sill
    shut_face(L+" A-post shut face top",seq(28.0,ZB(XF-4.2)+.18,5),4,lambda R:math.asin(.15/R))
    bx(L+" rocker",-34.5,AX[1]-11.8,s*21,s*23.85,7.0,7.9,c="green")   # c8 Item 2: the side line under the doors at the photographed 7.0 (was 5.9)   # c7: its end follows the rear axle, 0.20 inside the arch's fore edge
    # The post starts inside the rocker with its face 0.25 behind the rocker's and steps out at the rocker's top line, so the sill band
    # runs unbroken under the shut gap (its foot used to stand 0.48 proud of the rocker as a block).
    # c15 R4: the post's foot stands on the rocker's line (design 7.14) instead of hanging 0.5 below it as a tab in the sill line;
    # the step-out rows keep their spacing, 0.64 higher (still behind the rocker's face).
    zs=[z+R4_DZ for z in (6.5,6.78,6.82)]+seq(8.0,31.5,6)
    pout=lambda z: YP-.31-.42*(z-4.6)/26.9 if z>6.8+R4_DZ else 23.6
    slab(L+" B-post",[[(x,s*pout(z),z) for z in zs] for x in (2.35,4.05)],
         [[(x,s*(YP-3.2),z) for z in zs] for x in (2.35,4.05)],"fixed","green",.1)
    # G3: the fixed post behind the B band's 0.40 shut gap (design 5.10-5.49), 0.6 inside the door frames' cores and 0.2 clear
    # of the roof eave's inner face.
    # from just above the belt: backs the gap's foot too; its outer face keeps 0.45 inside the B-sides' cores, which the belt
    # tuck (0.55) and the rear B-side's deeper foot (-0.9) pull inwards near the belt
    bp_hi=lambda x,z: -1.3-belt_tuck(x,z)-.35*(1-ease((z-ZB(x)-.3)/.6))
    fslab(L+" B-pillar",[[(x,z) for z in seq(ZB(x)+.3,zc(x)-1.6,12)] for x in (5.0,5.6)],"fixed",s,"black",lo=lambda x,z: bp_hi(x,z)-.75,hi=bp_hi)
    # Backers behind the three shut gaps, so the gaps read as dark lines instead of see-through slots.
    bx(L+" kick panel",XF-3.3,XF-.7,s*14.6,s*21.7,7.7,27.9,c="green")
    bx(L+" B-post inner return",4.0,6.0,s*21.45,s*21.8,R4_Z if R4_ON else 5.9,29.8,c="green")   # c15 R4: visible under the sill at x 3 (0.81 EXCESS)
    if C29_FLANK:   # c29 2B-1: the shut face and flange follow the door's new aft edge (same offsets from it as c28's from x 38.6)
        zs_=seq(22.0,29.9,12)   # starts above the arch flange's top (finished 22.28)
        slab(L+" rear shut face",[[(xs29(z)-1.4+3.0*u,s*24.0,z) for z in zs_] for u in (0,.5,1)],
             [[(xs29(z)-1.4+3.0*u,s*22.5,z) for z in zs_] for u in (0,.5,1)],"fixed","green",.15)
        zf=seq(21.5,30.05,12)
        slab(L+" rear shut flange",[[(xs29(z)+d,s*(inner_y(xs29(z)+d,z)+.3),z) for z in zf] for d in (.8,1.6)],
             [[(xs29(z)+d,s*22.5,z) for z in zf] for d in (.8,1.6)],"fixed","green",.06)
    else:
        bx(L+" rear shut face",37.2,40.2,s*22.5,s*24.0,21.5,29.9,c="green")
        zf=seq(21.5,30.05,6)
        slab(L+" rear shut flange",[[(x,s*(inner_y(x,z)+.3),z) for z in zf] for x in (39.4,40.2)],
             [[(x,s*22.5,z) for z in zf] for x in (39.4,40.2)],"fixed","green",.06)
    # c7: the sliver's top is the door corner's r RC_R offset by the 0.40 kerf (r RC_R+.40, concentric); it starts where that circle
    # touches the lip's outer edge (the tangent point's normal offset)
    # T4: 15 degrees short of vertical it leaves the circle on its tangent up to z_c, so the columns stay at least 0.03 apart
    # (at the vertical tangent a 0.002 chord needs 0.008, which left sub-micron bevel faces); outside the circle the kerf only
    # widens, to about 0.45 at the corner's top, where the 0.50 vertical shut takes over
    RQ=RC_R+KERF; T15=math.radians(15); xf=RC_CNR[0]+RQ*cos(T15); zf=RC_CNR[1]-RQ*sin(T15); xt=xf+(RC_CNR[1]-zf)*math.tan(T15)
    zq=lambda x: RC_CNR[1]-sqrt(max(0,RQ**2-(x-RC_CNR[0])**2)) if x<=xf else min(RC_CNR[1],zf+(x-xf)/math.tan(T15))
    sl0=AX[1]+(RC_TAN[0]-AX[1])*(RC_CUT-KERF)/RC_CUT
    # c7 T4 (dispute4 A6): the sliver's foot is 0.30 inside the arch, buried in the rolled lip, so the joined stock under the kerf is 0.63 deep
    sl_lo=lambda x: ARC_Z+sqrt(max(0,(AR-.30)**2-(x-AX[1])**2))
    RL29=AR+.33
    if C29_FLANK:   # c29 2B-1: the quarter gains the skin the door gives up: the sliver under the corner plus a fill above it, one object
        # its columns start at x 36.3 (0.14 tall there): ahead of that the arch flange's leg fills the lip under the door's corner
        # ahead of x 37.0 its foot stands on the lip's outer edge (+0.02) instead of 0.30 inside it, clear of the flange's leg
        x_sl=36.3; sl29=lambda x: sl_lo(x)+(ARC_Z+sqrt(max(0,(RL29+.02)**2-(x-AX[1])**2))-sl_lo(x))*(1-ease((x-36.6)/.4))
        g1=side(None,[(x,x,sl29(x),zq(x),None) for x in [x_sl]+[x for x in chord_xs(zq,sl0,xf,err=KERF_ERR,mn=.03)+[xt]+seq(xt,39.1,6)[1:-1] if x>x_sl+.02]+[39.1,39.3,39.7]],s,curl=False,grids=True)
        z0_=RC_CNR[1]-.3; RF=ROWS[:-1]
        def fpt(u,f,curlf=None):
            x=39.4; z=z0_
            for _ in range(6):
                zt=ZB(x)
                z=z0_+(zt-z0_)*f if curlf is None else zt+.35*curlf
                xk=xs29(z)+KERF; x=xk+(39.4-xk)*u
            return x,z
        cols_o,cols_i=[],[]
        for u in seq(0,1,14):
            o_,i_=[],[]
            for f in ROWS:
                x,z=fpt(u,f); o_.append((x,s*Y(x,z),z)); i_.append((x,s*inner_y(x,z),z))
            for cf in (.35,.65,.85,.96,1):
                x,z=fpt(u,None,cf); o_.append((x,s*Y(x,z),z)); i_.append((x,s*(W(x)-2.9),z))
            cols_o.append(o_); cols_i.append(i_)
        slab_grids(L+" quarter sliver",[g1,(cols_o,cols_i)])
    else: side(L+" quarter sliver",[(x,x,sl_lo(x),zq(x),None) for x in chord_xs(zq,sl0,xf,err=KERF_ERR,mn=.03)+[xt,39.1,39.3,39.7]],s,curl=False)   # c7 T4 (A6): its end runs 0.7 into the quarter, so the fixed side of the vertical shut is 0.7 deep, not 0.3
    # c7 T4 (dispute4 A5, B1): the quarter keeps c6's own stations and, from its fifth row (f .18) up, c6's own columns, so
    # the crown band, the tail and the tool radius's overlap clamp (global; the 52.36-52.40 pair sets it) are c6's; the
    # four rows under that are spread from the moved arch, inside the excised annuli. Aft of x 48.26 both floors are the
    # groove's QF and the columns are c6's whole.
    xs=[39.1]+arch_xs(40.8,39.3,52.9)+[52.9,53.3,54.2,55.0,56.2,57.5]
    def quarter_floor(x):   # R3: down to the 0.30 groove above the bumper cover (was 18.6, leaving a 0.61 open slot)
        return max(arch_top(x),QF) if x>AX[1] else arch_top(x)
    def quarter_floor6(x):   # c6's, about its axle at 40.8
        a6=ARC_Z+sqrt(max(0,AR*AR-(x-40.8)**2)) if abs(x-40.8)<=AR else ARC_Z
        return max(a6,QF) if x>40.8 else a6
    top,base=side(None,[(x,x,quarter_floor6(x),None,None) for x in xs],s,grids=True)
    for x,o_,i_ in zip(xs,top,base):
        lo=quarter_floor(x)
        if lo!=quarter_floor6(x):
            zk=o_[4][2]
            assert zk-lo>.5 and min(math.hypot(x-c,zk-ARC_Z) for c in (AX[1],40.8))<=AR+.33+1.5, (x,lo,zk)
            for j in range(4):
                z=lo+(zk-lo)*ROWS[j]/ROWS[4]; o_[j]=(x,s*Y(x,z),z); i_[j]=(x,s*inner_y(x,z),z)
    slab(L+" rear quarter",top,base)
    th=[math.radians(a) for a in seq(104,195,24)]
    def ap(R,t,face,dd=0):   # face 0: the inner y 20.5; 1: just under the skin; 2 (c7 X3): SKIN+0.40 behind it, and dd deeper
        x,z=AX[1]+R*cos(t),ARC_Z+R*sin(t)
        # c15 R4: the flange's aft foot (to 6.15) stops at the rocker's line. A hard clamp folded the flattened rings (2 degenerate
        # faces, 2 crossings), so z in [6.0, R4_Z+.3] is compressed linearly into [R4_Z, R4_Z+.3]: one monotone map of z, no folds.
        if R4_ON and z<R4_Z+.3: assert z>6.0, z; z=R4_Z+.3*(z-6.0)/(R4_Z+.3-6.0)
        return (x,s*(20.5 if face==0 else Y(x,z)-(.05 if face==1 else SKIN+.40+dd)),z)
    # c7 X3: beyond the lip's outer edge (AR+.33) the flange stands back behind the skin, so it backs the door's kerf without
    # showing as a second band; inside that edge it is as before
    RL=AR+.33
    # c7 T4 (dispute4 A2): the leg under the skin stands 0.15 further into the opening, inside the rolled lip and in its shadow,
    # so the leg is 0.48 thick (0.33 left a 0.34 neck between the flange's back face and the lip); for 0.25 under the leg the web's
    # inner face stays there too and then returns to AR at 45 degrees, so the leg's joint to the web is 0.48 as well (it was RL-AR, 0.33)
    # c7 T4 (dispute4 A6): the leg's first three rings (104-111.9 degrees, under the door's corner) are 0.60 thick, the corner's
    # free-feature floor, and their joint step 0.55 deep keeps 0.60 to the leg's outer corner; it tapers to 0.48 by the fourth
    def leg(k): return (.27,.25,.55) if k<=2 else (.15,.25,.40)
    rings(L+" rear arch flange",[[ap(AR,t,0),ap(12.9,t,0),ap(12.9,t,2),ap(RC_CUT,t,2),ap(RL,t,2),ap(RL,t,1),ap(AR-li,t,1),ap(AR-li,t,2),
          ap(AR-li,t,2,d1),ap(AR,t,2,d2)] for k,t in enumerate(th) for li,d1,d2 in [leg(k)]],"fixed","green",.08)
    _sd=strip28_dz if C28_FACE else None
    if C32_FLANK:   # c32 M1: one body-green moulding (14.45-15.95, 0.30 proud) with the crease ledge above it (15.95-16.30, 0.12 proud) in
        # the same object, and one 0.45 chrome insert (14.60-15.05, 0.36 proud); the wing takes the same section with c29's ease
        Z32=[z/FIN for z in (16.30,15.95,15.05,14.60,14.45)]
        def _sw32(x): return strip28_dz(x)*(1-ease((S_BAKE*x+X_BAKE+38.4)/6))
        def strip32(name,x0,x1,g_,xb=None,dz=None):
            xb=xb or (x0,x1); n=max(int(abs(x1-x0)/.5)+2,3); D=dz or (lambda x: 0.)
            prof=[(Z32[4],.30),(Z32[4]+.5,.30),(Z32[4]+1.0,.30),(Z32[1],.30),(Z32[1]+.04,.12),(Z32[0],.12)]
            top=[[(x,s*(Y(x,z+D(x))+o),z+D(x)) for z,o in prof] for x in seq(x0,x1,n)]
            base=[[(x,s*(Y(x,z+D(x))-.4),z+D(x)) for z,o in prof] for x in seq(xb[0],xb[1],n)]
            return slab(name,top,base,g_,"green",.06)
        strip32(L+" front door rubbing strip",XF-1.0,4.3,L+"_front_door",xb=(XF-1.0,3.95))
        strip32(L+" rear door rubbing strip",6.0,RDS_END,L+"_rear_door")
        strip32(L+" wing rubbing strip",-36.0,XF-2.7,"fixed",xb=(-36.0,XF-3.0),dz=_sw32)
        strip(L+" wing strip chrome",-35.1,XF-2.8,Z32[3],Z32[2],s,c="silver",out=.36,inn=.1,xb=(-35.1,XF-3.0),dz=_sw32)   # 0.4 further aft: 0.15 lower, its nose met the arch lip
        for nm,x0,x1 in (("front door",XF-1.0,4.3),("rear door",6.0,RDS_END+.6-.350234)):
            strip(f"{L} {nm} strip chrome",x0+.6,x1-.6,Z32[3],Z32[2],s,f"{L}_{nm.split()[0]}_door","silver",out=.36,inn=.1)
        print("C32 M1 %s strip: chrome %.2f-%.2f (%.3f tall), moulding %.2f-%.2f green 0.30, crease to %.2f green 0.12; wing ease to 0 by x -32.4"%(
              L,Z32[3]*FIN,Z32[2]*FIN,(Z32[2]-Z32[3])*FIN,Z32[4]*FIN,Z32[1]*FIN,Z32[0]*FIN))
    if C32_FLANK: pass
    elif C29_FLANK:   # c29 2B-5 (M7): the door moulding's section, level along both doors: silver top edge, black insert, silver centre,
        # black lip (finished 16.30-15.95-15.40-14.90-14.45). The 6 mm ease sits on the wing strip, whose aft end rises onto the doors'
        # centre band: eased on the door's front end it read as a hook, and the photo's door moulding is straight
        _sh29=None
        def _sw29(x): return strip28_dz(x)+ease((S_BAKE*x+X_BAKE+38.4)/6)*(S29[2]-15.3-strip28_dz(x))
        _sd=_sw29
        strip(L+" front door rubbing strip",XF-1.0,4.3,S29[3],S29[0]-.1,s,L+"_front_door",out=.3,xb=(XF-1.0,3.95))
        strip(L+" rear door rubbing strip",6.0,RDS_END,S29[3],S29[0]-.1,s,L+"_rear_door",out=.3)
    else:
        strip(L+" front door rubbing strip",XF-1.0,4.3,13.7,15.2,s,L+"_front_door",out=.3,xb=(XF-1.0,3.95),dz=_sd)   # the black stops 0.1 under the chrome insert's top, so the two tops are not coplanar
        strip(L+" rear door rubbing strip",6.0,RDS_END,13.7,15.2,s,L+"_rear_door",out=.3)   # R6: ends 0.40 from the arch lip
    if not C32_FLANK:
        strip(L+" wing rubbing strip",-36.0,XF-2.7,13.7,15.2,s,out=.3,xb=(-36.0,XF-3.0),dz=_sd)   # like the door strips: the black stops 0.1 under the chrome cap's top
        strip(L+" wing strip chrome",-35.9+(.4 if C28_FACE else 0),XF-2.8,14.75,15.3,s,c="silver",out=.36,inn=.1,xb=(-35.9+(.4 if C28_FACE else 0),XF-3.0),dz=_sd)
    strip(L+" side repeater",XF-4.95,XF-3.45,17.05,18.05,s,c="silver",out=.1,inn=.3)   # the wing's indicator repeater, 1.5 ahead of the door's shut line and 1.75 above the chrome (photographs); silver like the front indicator lens
    for nm,x0,x1 in (() if C32_FLANK else (("front door",XF-1.0,4.3),("rear door",6.0,RDS_END+.6-.350234))):   # chrome insert along the top of each moulding; on the rear door it stops 0.35 short of the black, as before
        if C29_FLANK:
            d29=_sh29 if nm=="front door" else None
            # the silver top edge and the silver centre band are one object (two closed slabs), so the moulding adds no new part
            slab_grids(f"{L} {nm} strip chrome",[strip(None,x0+.6,x1-.6,S29[1],S29[0],s,out=.36,inn=.1,dz=d29,grids=True),
                       strip(None,x0+.6,x1-.6,S29[3]+S29[4],S29[2],s,out=.36,inn=.1,dz=d29,grids=True)],f"{L}_{nm.split()[0]}_door","silver",.06)
        else:
            strip(f"{L} {nm} strip chrome",x0+.6,x1-.6,14.75,15.3,s,f"{L}_{nm.split()[0]}_door","silver",out=.36,inn=.1,dz=_sd if nm=="front door" else None)
bx("Cabin floor",-31.8,AX[1]-12.8,-23,23,7.0,7.9)   # c8 Item 2: at 5.9 it owns 6922 side rays under the raised rocker (probe), so it rises with it; c7: its end follows the rear axle, 1.29 ahead of the arch
bx("Rear floor pan",AX[1]-13.3,41.5,-17,17,7.0,7.9)   # c7: its front edge follows the cabin floor's end with the same 0.5 overlap; the lowest visible side line is the rocker's bottom (5.9): the pan, tray and firewall ends used to hang 1.3 below it in the gaps beside the wheels
prism("Engine undertray",[(-54.6,6.4),(-54.6,4.6),(-39.5,4.6),(-37.2,5.9),(-35.3,5.9),(-35.3,6.4)],-17,17)   # the tray's leading edge stays behind the front tyre's (-54.7 at z 4.6), so daylight shows between the valance's end and the wheel as in the photographs; behind the wheel it comes up to the sill line
for y0,y1 in ((-9.2,9.2),(14.8,17),(-17,-14.8)):
    bx("Undertray tongue",-35.6,-34.0,y0,y1,5.9,6.4)
bx("Sump",-52.5,-40.5,-3.5,3.5,5.5,9)
box("Radiator feet",(-64.33,0,8.85),(2,26,2.5))
# The round filler door is on the right rear quarter only. Follow the curved wing rather than mounting a flat coin.
def filler_ring(radius,offset):
    row=[]
    for a in seq(0,2*pi,41)[:-1]:
        x,z=53.3+radius*cos(a),21.25+radius*sin(a)
        row.append((x,Y(x,z)+offset,z))
    return row
# R4: no raised reveal and no coin: the flap is the quarter's own skin inside a cut shut line 0.40 wide and 0.20 deep,
# whose outer edge is the flap's 5.1 diameter. The skin below the groove backs it.
def cut_groove(target,r0,r1,depth):
    rows=[filler_ring(r1,.5),filler_ring(r1,-depth),filler_ring(r0,-depth),filler_ring(r0,.5)]
    n,m=len(rows),len(rows[0])
    me=bpy.data.meshes.new("Filler groove cutter")   # a bare solid ring, never registered as a part
    me.from_pydata([v for r in rows for v in r],[],[[i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m] for i in range(n) for j in range(m)])
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    cutter=bpy.data.objects.new("Filler groove cutter",me); bpy.context.scene.collection.objects.link(cutter)
    t=bpy.data.objects[target]
    bm_=t.modifiers.new("Filler groove","BOOLEAN"); bm_.operation="DIFFERENCE"; bm_.solver="EXACT"; bm_.object=cutter
    with bpy.context.temp_override(object=t,active_object=t):
        bpy.ops.object.modifier_move_to_index(modifier=bm_.name,index=0)
        bpy.ops.object.modifier_apply(modifier=bm_.name)
    bm=bmesh.new(); bm.from_mesh(t.data); bmesh.ops.dissolve_degenerate(bm,dist=.003,edges=bm.edges); bm.to_mesh(t.data); bm.free()
    print("FILLER GROOVE",target,"faces",len(t.data.polygons),"modifiers",[m.type for m in t.modifiers])
    bpy.data.objects.remove(cutter,do_unlink=True); bpy.data.meshes.remove(me)
FILLER_R=5.1/2/1.02002
cut_groove("R rear quarter",FILLER_R-.40/1.02002,FILLER_R,.20/1.02002)

# ---------------------------------------------------------------- C. four opening doors
# c15 R2 (ruling-c15): the A-pillar bright trim comes down to the photographed ridge. Finished-z offset
# t(x) = -1.80 (1 - ease((x - x1255)/(x1610 - x1255)))^p between the ten ridge stations u1255...1610 (design x of the c14 ray
# hits on `L front frame trim`), p fitted by least squares in [0.9, 1.6] to the stations' re-read residuals (R1 is OPEN, so
# the re-read is c14's). Y is not moved; the A-foot sweep refits its tangents to both limbs.
R2_X=[(x-X_BAKE)/S_BAKE for x in (-27.093,-25.441,-23.546,-21.642,-19.826,-18.29,-15.882,-13.463,-11.516,-10.047)]
R2_R=[1.7955,1.6746,1.6400,1.5187,1.2609,1.0641,.7558,.5086,.2856,.1615]   # model high, finished mm (c15gates.py on c14)
R2_ON=1   # c16 R1: ships with the A-pillar band (no slot). c15 R2 built and gated (p95 0.256) but held: the lowered trim and front frame open a see-through slot under the A-pillar skin; ships with the A-pillar/header lift (c16)
def _r2_raw(x,p):
    u=max(0.,min(1.,(x-R2_X[0])/(R2_X[-1]-R2_X[0]))); return -1.80*(1-ease(u))**p
def _r2_fit():
    best=None
    for i in range(701):
        p=.9+.001*i; e=sum((_r2_raw(x,p)+r)**2 for x,r in zip(R2_X,R2_R))
        if best is None or e<best[1]: best=(p,e)
    return best[0]
R2_P=_r2_fit()
def r2_t(x): return _r2_raw(x,R2_P) if R2_ON else 0.
def _r2_check():
    xs=[R2_X[0]-3+.01*i for i in range(int((R2_X[-1]-R2_X[0]+6)/.01))]; d=[r2_t(b)-r2_t(a) for a,b in zip(xs,xs[1:])]
    print("C15 R2 self-check: p %.3f; t at the stations"%R2_P,[round(r2_t(x),3) for x in R2_X],"seeds",[-r for r in R2_R],
          "; monotone %s; t(x1610) %.4f; gap at the header join (x -9) %.4f"%(min(d)>=0,r2_t(R2_X[-1]),abs(r2_t(-9.0))))
    assert min(d)>=0 and r2_t(R2_X[-1])==0 and abs(r2_t(-9.0))<=.05
if R2_ON: _r2_check()
for s,L in SIDES:
    g=L+"_front_door"; tin=door_tin(XF)
    xs=[XF-1.75,XF-1.4,XF-.9,XF-.3,XF+.4,XF+1.4,XF+2.9,-22,-18,-14,-10,-6,-2,.5,2.1,3.0]
    _KICK[0]=C29_FLANK
    side(L+" front door skin",[(x,x,k29_lo(Z_SILL),None,tin) for x in xs]+[(arc(XR),arc(XR),k29_lo(Z_SILL),None,tin)],s,g,rows=ROWS32 if C32_FLANK else ROWS)
    _KICK[0]=0
    bx(L+" front door hinge pad",XF+2,XF+4.4,s*(YP+.8),s*(YP+2),14.2,19.8,g,"green")
    xs=seq(XF+4.6,2.1,14)
    slab(L+" front door card",[[(x,s*(YP+tin(x,z)+.15),z) for z in seq(8.5,ZB(x)-.9,6)] for x in xs],
         [[(x,s*(YP+tin(x,z)-.9),z) for z in seq(8.5,ZB(x)-.9,6)] for x in xs],g,"black",.1)
    bx(L+" front armrest",-20,-8,s*(YP-.15),s*(YP+1.05),17.4,18.9,g)
    handle(L+" front door handle",-1.4,24.0,s,g)
    if C29_FLANK:   # c29 2B-3 (M8): the lock cylinder, finished dia 0.90 standing 0.30 proud at x -0.10, z 24.88
        lx,lz,lr=(-.10-X_BAKE)/S_BAKE,24.88/S_BAKE,.45/S_BAKE
        prism(L+" front door lock",[(lx+lr*cos(t),lz+lr*sin(t)) for t in [2*pi*q/24 for q in range(24)]],
              *sorted((s*(ly:=max(Y(lx+lr*u,lz+lr*v) for u in seq(-1,1,9) for v in seq(-1,1,9))+.005),s*(ly+.30/S_BAKE))),g=g,c="silver",r=.05)   # seated 0.005 off the skin's highest point under it, so it adds no intersection
    # One continuous window frame: a slim band up the A-pillar that eases into the header running back to the B-pillar.
    # Round 16 (G5): the opening's top (the header's underside) stands WT_UP higher and the header rail is 0.8 deep.
    def f_hi(x):
        a=a_line(x)-1.15; h=wt(x)+HD_UP; return a+(h-a)*ease((x+9.0)/3.0)+r2_t(x)/S_BAKE
    def f_lo(x):
        a=max(a_line(x)-3.1-.5*a_lift(x),ZB(x)+.5+c4_dz(x)); h=wt(x)+WT_UP; return a+(h-a)*ease((x+12.5)/5.5)   # the opening's edge follows half the pillar's lift: the photographed glass corner sits between the two
    # The frame stops 0.12 under the trim's top edge: coplanar tops z-fought along the whole bead.
    # G3 B band (final x 3.1-6.9): the front upright 4.46-5.10 (design), a 0.40 shut gap backed by the fixed B-pillar, then the
    # rear door's upright 5.49-8.24. Below the belt bead's top + 0.4 the front upright stops at 4.75, 0.45 ahead of the rear door skin.
    zb_cut=lambda x: ZB(x)+.9
    fslab(L+" front frame B-side",[[(x,z) for z in seq(ZB(x)-.35,wt(x)+HD_UP-.12,9)] for x in ((4.46-.6/S_BAKE if C32_FLANK else 4.46),4.6,4.75)]+   # c32 M3: the front edge 0.6 forward (finished 3.06 -> 2.46)
         
          [[(x,z) for z in seq(zb_cut(x),wt(x)+HD_UP-.12,9)] for x in (4.77,5.10)],g,s,tuck=belt_tuck)
    # Small radiused returns join the upright to the header; the cabin opening is empty, not black PLA.
    def window_return(name,x,z,sign,r):
        cols=[]
        for a in seq(.04,pi/2,11):
            dx=r*(1-cos(a)); dz=r*(1-sin(a))
            cols.append([(x+sign*dx,z+e) for e in (-dz-.15,.38)])
        weld_slivers(fslab(L+" "+name,cols,g,s,lo=lambda x,z: max(-.6,.01-.61*(1-gh_r(x,z)))+.1))   # inner face 0.1 proud of the uprights' (no shared plane)   # the first return segment is so short that its bevel collapsed into 8 zero-area triangles per door
    window_return("front header return",4.52,wt(4.52)+WT_UP+.07,-1,2.4)   # starts inside the upright
    # G6: the A-pillar bead and the belt bead are one bright sweep at the A-foot: the bead comes down the pillar, turns through
    # r 0.78 on the door and runs aft along the belt. All bright beads share one section (0.55, 0.3-0.85 proud of fy).
    zA=lambda x: f_hi(x)-.275; zBl=lambda x: ZB(x)+.225
    def slope(f,x): return (f(x+.01)-f(x-.01))/.02
    RS=.78
    def a_centre(xa):
        m=slope(zA,xa); n=Vector((m,-1)).normalized(); return Vector((xa,zA(xa)))+RS*n
    def belt_miss(xa):
        c=a_centre(xa); mb=slope(zBl,c.x); return (c.y-zBl(c.x))/sqrt(1+mb*mb)-RS
    lo_,hi_=XF-1.6,XF+8.0   # c8 Item 1: the old bracket XF+.4 had no sign change, so the turn ran up the pillar
    assert belt_miss(lo_)<0<belt_miss(hi_), "A-foot sweep: no sign change in the tangent bracket (%.3f, %.3f)"%(belt_miss(lo_),belt_miss(hi_))
    for _ in range(50):
        mid=(lo_+hi_)/2
        if belt_miss(mid)<0: lo_=mid
        else: hi_=mid
    xa=(lo_+hi_)/2
    FRONT_MIN=-28.95   # c8 Item 1 fallback (a): the turn's front stays 0.20 aft of the door shut line (XF-1.75)
    if a_centre(xa).x-RS-.275<FRONT_MIN:
        lo_,hi_=xa,XF+8.0
        for _ in range(50):
            mid=(lo_+hi_)/2
            if a_centre(mid).x-RS-.275<FRONT_MIN: lo_=mid
            else: hi_=mid
        xa=hi_
    if C23_C4:   # c23 C4: the belt track drops by dz; the turn keeps its pillar tangent xa (the frame trim's first column) and
        # its radius grows until it is tangent to the lowered track, so the turn stays one smooth tangent arc
        if L=="L": c4_check()
        zBl=lambda x: ZB(x)+.225+c4_dz(x); lo_,hi_=RS,8.
        assert belt_miss(xa)>0, ("c23 C4: the lowered track already crosses the r 0.78 turn",belt_miss(xa))
        for _ in range(60):
            RS=(lo_+hi_)/2
            if belt_miss(xa)>0: lo_=RS
            else: hi_=RS
        RS=(lo_+hi_)/2; print(L,"C23 C4 turn radius %.3f (design), tangent miss %.1e"%(RS,belt_miss(xa)))
        if L=="L":   # the u1220 column (finished x -28.63): z cover of the turn band there (finished), as the side gate reads it
            _C=a_centre(xa); _x=(-28.63-X_BAKE)/S_BAKE; _a0=math.atan2(*(Vector((xa,zA(xa)))-_C).yx); _zs=[]
            for _z in seq(_C.y-RS-.3,_C.y+RS+.3,2000):
                _r=math.hypot(_x-_C.x,_z-_C.y); _ph=math.atan2(_z-_C.y,_x-_C.x)
                while _ph<=_a0: _ph+=2*pi
                if RS-.275<=_r<=RS+.275 and _ph<=_a0+pi: _zs.append(_z*S_BAKE)
            print("C23 C4 u1220 column: band z %.3f..%.3f, median %.3f (finished)"%(min(_zs),max(_zs),sorted(_zs)[len(_zs)//2]))
    C=a_centre(xa); mb=slope(zBl,C.x); nb=Vector((-mb,1)).normalized()
    PA=Vector((xa,zA(xa))); PB=C-RS*nb; xb=PB.x
    phA=math.atan2(*(PA-C).yx); phB=math.atan2(*(PB-C).yx)
    while phB<=phA: phB+=2*pi
    sweep=[[(xa,zA(xa)-.275),(xa,zA(xa)+.275)]]
    for ph in seq(phA,phB,19)[1:-1]:
        d=Vector((cos(ph),sin(ph))); sweep.append([tuple(C+(RS-.275)*d),tuple(C+(RS+.275)*d)])
    sweep.append([(xb,zBl(xb)+.275),(xb,zBl(xb)-.275)])
    print(L,"A-foot sweep: A tangent x %.2f, belt tangent x %.2f, front extreme x %.2f"%(xa,xb,C.x-RS-.275))
    assert C.x-RS-.275>=FRONT_MIN-1e-6, "A-foot sweep: front extreme %.3f is within 0.20 of the door shut line"%(C.x-RS-.275)
    # c21 I4: along the A-foot sweep the move also fades in z, from its pillar-end column (which matches the frame trim's first
    # column) to 0 at its belt-end column, so the belt join keeps c20's y
    C21_ZS[:]=[zA(xa)-.275,zBl(xb)+.275]
    assert not (C21_I4 and C22_I3)
    if C22_I3: c22_setup(zA,zBl,xa,xb,C,phA,phB,RS)
    if C23_I2: c23_setup(zA,xb)
    fslab(L+" front frame",[[(x,z) for z in seq(f_lo(x),f_hi(x)-.12,3)] for x in seq(min(XF+.4,xa-.2),4.6,80 if C22_I3 else 25)],g,s,
          tuck=(lambda x,z: c21_a(x)) if C21_I4 else (lambda x,z: c22_t(x)) if C22_I3 else None)   # c8 Item 1: backs the bead's new lower run
    fslab(L+" front frame trim",[[(x,z) for z in seq(f_hi(x)-.55,f_hi(x),2)] for x in seq(xa,5.10,85 if C22_I3 else 27)],g,s,"silver",lo=.3,hi=.85,
          tuck=(lambda x,z: belt_tuck(x,z)+c21_a(x)) if C21_I4 else (lambda x,z: belt_tuck(x,z)+c22_t(x)) if C22_I3 else belt_tuck)
    weld_slivers(fslab(L+" A-foot trim sweep",sweep,g,s,"silver",lo=.3,hi=.85,
                       tuck=(lambda x,z: belt_tuck(x,z)+c21_az(x,z)) if C21_I4 else (lambda x,z: belt_tuck(x,z)+c22_sw(x,z)) if C22_I3 else belt_tuck))
    bcols=seq(xb,4.75,18)
    if C22_I3 and C22_FX>0:   # the ramp's columns <= 0.40 apart up to the first c21 column past its end, c21's beyond
        xr=next(x for x in bcols if _c22_interp(C22["bx"],C22["bs"],x)>=C22["se"]); bcols=seq(xb,xr,int(math.ceil((xr-xb)/.38))+1)+[x for x in bcols if x>xr+1e-9]
    if C23_C4: bcols=seq(xb,C4_XR,int(math.ceil((C4_XR-xb)/(.38/S_BAKE)))+1)   # c23 C4: columns <= 0.38 apart carry the dip
    fslab(L+" front belt trim",[[(x,z+c4_dz(x)) for z in seq(ZB(x)-.05,ZB(x)+.5,2)] for x in bcols],g,s,"silver",lo=.3,hi=.85,
          tuck=(lambda x,z: belt_tuck(x,z)+c22_bt(x)) if C22_I3 and C22_FX>0 else belt_tuck)
    if not no_glass:   # G1: a 0.7 pane, 0.40 inside the beads, fused 0.35 into the frame, header and belt bead
        def pane_lo(top):
            return lambda x,z: -.25+(max(-.6,.01-.61*(1-gh_r(x,z)))+.45)*ease((z-top(x))/.35)
        fslab(L+" front door glass",[[(x,z) for z in seq(ZB(x)+.15,f_lo(x),9)+[f_lo(x)+.35]] for x in seq(XF+1.0,4.81,30)],
              g,s,"black",lo=pane_lo(f_lo),hi=.45,tuck=belt_tuck)
    rows=[]
    for x,cy,cz,hw,hh in ((-27.35,28.9,32.35,.86,.54),(-26.9,29.03,32.48,1.66,1.12),
                           (-26.05,29.15,32.62,2.13,1.48),(-24.4,29.15,32.65,2.25,1.53),
                           (-23.35,29.19,32.67,2.13,1.47),(-23.12,29.2,32.67,1.98,1.30)):
        def signed(u): return math.copysign(abs(u)**.65,u)
        # G7 (round 16): the housing keeps its front tip and reaches back to final x -19.9 (1.75x the source rows; was 1.32x).
        x2=-21.995+(x+25.235)*1.747
        # Its underside is a 45-degree keel under the same lowest line, so the longer housing prints without support.
        def keel(y,z): return max(z,cz-2.2-1.25*hh+abs(y-cy))
        rows.append([(x2+.17*signed(cos(a)),s*(cy+hw*signed(cos(a))),keel(cy+hw*signed(cos(a)),cz-2.2+1.25*hh*signed(sin(a)))) for a in seq(0,2*pi,41)[:-1]])
    face=[(x+.09,s*(29.2+(s*y-29.2)*.86),30.47+(z-30.47)*.79) for x,y,z in rows[-1]]
    if C29_GLASS:   # c29 2A-7 (M8): the housing the photo's size, finished x -29.6..-19.8, z 28.0..32.9 (keel kept, steeper)
        _P=[p for r in rows for p in r]; _x0,_x1=min(p[0] for p in _P),max(p[0] for p in _P); _z0,_z1=min(p[2] for p in _P),max(p[2] for p in _P)
        _T=lambda p: ((-29.6-X_BAKE)/S_BAKE+(p[0]-_x0)*(9.8/S_BAKE)/(_x1-_x0),p[1],28.0/FIN+(p[2]-_z0)*(4.9/FIN)/(_z1-_z0))
        rows=[[_T(p) for p in r] for r in rows]; face=[_T(p) for p in face]
    weld_slivers(rings(L+" mirror housing",rows,g,"black",.07))
    rings(L+" mirror face",[[(x-.37,y,z) for x,y,z in face],face],g,"silver",.05)
    bx(L+" mirror arm",-23.7,-20.2,s*25.4,s*27.3,30.9,32.0,g)   # runs on under the longer housing
    g=L+"_rear_door"; tin=door_tin(XR)
    # c7: stations no more than 0.30 apart that keep every chord of the
    # cut within KERF_ERR, through the corner's tangent point to the vertical rear edge. T4 (dispute4 B1): they refine c6's
    # own stations, and above the lowest c6 row under z 24.99 every column is c6's grid (c6's cut spread its rows), a new
    # station interpolated on it, so the protected skin is not re-sampled; only the rows under that are spread from the new cut.
    # Stations stay 0.03 apart (at the corner's vertical end a 0.002 chord needs 0.008, narrower than the pinned tool radius);
    # a door-side chord of the corner lies inside its circle, so it only widens the kerf (at most 0.006 at r 1.0)
    # T4b (dispute6 §7): from the sill the cut runs up its 5-degree tangent with stations no more than 0.03 apart, so each
    # strip's rows start 0.32 apart, as on the circle beyond it
    XS6=[5.2,5.55,6.0,6.6,7.4,8.5,10,12,14.5,17,19.5,22,24.5,26.3,27.38,27.42,28.3,29.5,31,32.5,34,35,36,36.835,37.2,37.6,38.0,38.3,38.45,38.55,38.6]
    if C29_FLANK: XS6=[x for x in XS6 if x<XE29-RC_R-.05]+[x for x in (XE29-RC_R,XE29-1.0,XE29-.6,XE29-.3,XE29-.15,XE29-.05,XE29)]   # c29 2B-1: the door ends at XE29 with c7's corner
    kn=sorted({x for x in XS6 if x<RC_X0 or x>RC_T0[0]}|{RC_X0,RC_T0[0],RC_TAN[0]})
    xs=([x for x in kn if x<=RC_X0]+seq(RC_X0,RC_T0[0],math.ceil((RC_T0[0]-RC_X0)/.03-1e-9)+1)[1:]
        +[x for a,b in zip(kn,kn[1:]) if a>=RC_T0[0] for x in chord_xs(rear_lo,a,b,err=KERF_ERR,mn=.03)[1:]])
    _KICK[0]=C29_FLANK
    RW32=ROWS32 if C32_FLANK else ROWS; i6=RW32.index(.33)   # c32 M2: the rear skin takes the same rows; c6's sixth row is .33's index
    top6,base6=side(None,[(x,x,k29_lo(rear_lo6(x)),None,tin) for x in XS6],s,grids=True,rows=RW32)
    top,base=[],[]
    for x in xs:
        i=max(k for k in range(len(XS6)-1) if XS6[k]<=x+1e-9); t=(x-XS6[i])/(XS6[i+1]-XS6[i])
        o_,i_=([tuple(a[q]+(b[q]-a[q])*t for q in range(3)) for a,b in zip(G[i],G[i+1])] for G in (top6,base6))
        if rear_lo(x)!=rear_lo6(x):
            # one row index for every column (c6's sixth row, f .33), so the rows under it stay continuous from column to column
            lo=rear_lo(x); zk=o_[i6][2]; assert zk-lo>1, (x,lo,zk)
            for j in range(i6):
                z=lo+(zk-lo)*RW32[j]/RW32[i6]; o_[j]=(x,s*Y(x,z),z); i_[j]=(x,s*(YP+tin(x,z)),z)
        top.append(o_); base.append(i_)
    _KICK[0]=0
    if C29_FLANK:   # c29 2B-1: above the corner the aft columns lean forward onto the seam (shear eased over 7 ahead of the end)
        sh=lambda x,z: (xs29(z)-XE29)*ease((x-(XE29-7.))/7.)
        top=[[(p[0]+sh(p[0],p[2]),p[1],p[2]) for p in col] for col in top]
        base=[[(p[0]+sh(p[0],p[2]),p[1],p[2]) for p in col] for col in base]
    o=slab(L+" rear door skin",top,base,g,"green",.1)
    # c6's tool radius, pinned: the overlap clamp is global, so the cut's dense stations would shrink it on the whole skin
    o.modifiers[0].width,o.modifiers[0].use_clamp_overlap=.014257744420321052,False
    bx(L+" rear door hinge pad",8.95,11.35,s*(YP+.8),s*(YP+2),14.2,19.8,g,"green")
    def card_lo(x):   # 0.9 above the cut, and 0.9 out from it along the normal where the cut runs steep round the arch
        return max(8.5,rear_lo(x)+.9,ARC_Z+sqrt(max(0,(RC_CUT+.9)**2-(x-AX[1])**2)) if abs(x-AX[1])<=RC_CUT+.9 else 0)
    xc1=min(36,xs29(29.0)-.9) if C29_FLANK else 36   # c29 2B-1: the card stays >= 0.45 inside the new shut
    xs=sorted(set(seq(11.6,xc1,16))|set(chord_xs(card_lo,AX[1]-RC_CUT-.9,xc1,err=.01)))
    slab(L+" rear door card",[[(x,s*(YP+tin(x,z)+.15),z) for z in seq(card_lo(x),ZB(x)-.9,6)] for x in xs],
         [[(x,s*(YP+tin(x,z)-.9),z) for z in seq(card_lo(x),ZB(x)-.9,6)] for x in xs],g,"black",.1)
    if C29_FLANK:   # c29 2B-2 (M8): 1.85 finished forward and 1.4x taller (2.05 visible)
        handle(L+" rear door handle",30.04,24.9,s,g,k=1.4)
    else: handle(L+" rear door handle",31.85,24.9,s,g)
    # below the belt bead the upright's inner face stands 0.3 further in, clear of the door skin's own inner face
    fslab(L+" rear frame B-side",[[(x,z) for z in seq(ZB(x)-.35,wt(x)+HD_UP-.12,9)] for x in ((5.49,(5.49+XB32)/2,XB32) if C32_FLANK else (5.49,6.87,8.24))],g,s,tuck=belt_tuck,
          lo=lambda x,z: -.9 if z<ZB(x)+.6 else max(-.6,.01-.61*(1-gh_r(x,z))))
    header_x=25.4; header_z0=wt(header_x)+WT_UP; header_z1=header_z0+HD_UP-WT_UP   # the header ends ahead of the divider's lowest point
    # c9 R3: the rail's fixed columns end before x 24.8 and before the divider's own columns, so x rises strictly
    hx1=min(24.8,min(xd(z)-.75 for z in seq(header_z0,header_z1-.12,3))-.1)
    header_cols=[[(x,z) for z in seq(wt(x)+WT_UP,wt(x)+HD_UP-.12,3)] for x in seq(5.9,hx1,12)]   # starts inside the upright
    header_cols.append([(xd(z)-.75,z) for z in seq(header_z0,header_z1-.12,3)])
    assert all(max(p[0] for p in a)<min(p[0] for p in b) for a,b in zip(header_cols,header_cols[1:])), "R3 header rail order"
    fslab(L+" rear frame header",header_cols,g,s)
    # G4: the divider is 0.65 wide square to its lean (0.85 in x), on the same centre line; its foot is at final x 35.6.
    fslab(L+" rear frame divider",[[(xd(z)-.75+.425*k,z) for k in (-1,0,1)]
                                    for z in seq(ZB(38)-.05,header_z1-.12,9)],g,s)   # up into the header: no hole above its top
    # G4: the door carries a black cheek from the divider's foot back to its own shut line (final x 34.7-37.9), so the door's
    # 0.40 shut line runs on unbroken behind it; the fixed quarter light starts 0.40 aft.
    dxf=0. if R3_FB>=1 else xd(ZB(38)-.05)-xd_c8(ZB(38)-.05)   # c9 R3: the cheek follows the divider's foot (fallback 1: c8 x)
    CHEEK_X0,CHEEK_X1=35.49+dxf,38.43+dxf; cheek_top=ZB(38)+.5+.8   # ends 0.2 ahead of the belt bead's end
    if not C29_GLASS: fslab(L+" quarter cheek",[[(x,z) for z in seq(ZB(x)+.3,cheek_top,4)] for x in seq(CHEEK_X0,CHEEK_X1,9)],g,s,tuck=belt_tuck)   # c29 2A-3: deleted, the divider's foot meets the shut   # tucked like the frames: the belt bead stays proud of it
    xr32=XB32 if C32_FLANK else 8.24   # c32 M3: the return starts at the B-side's new aft edge, as it did at the old one (0.05 inside it overlaps the upright)
    window_return("rear header return",xr32,wt(xr32)+WT_UP,1,2.4)
    tx1=min(24.8,min(xd(z)-.85 for z in (header_z1-.55,header_z1))-.1)
    trim_cols=[[(x,z) for z in seq(wt(x)+HD_UP-.55,wt(x)+HD_UP,2)] for x in seq(5.49,tx1,14)]
    trim_cols.append([(xd(z)-.85,z) for z in (header_z1-.55,header_z1)])
    assert all(max(p[0] for p in a)<min(p[0] for p in b) for a,b in zip(trim_cols,trim_cols[1:])), "R3 trim rail order"
    assert tx1<=hx1+.2, "R3: the trim's end stays with the header's"
    fslab(L+" rear frame header trim",trim_cols,g,s,"silver",lo=.3,hi=.85)
    fslab(L+" rear belt trim",[[(x,z) for z in seq(ZB(x)-.05,ZB(x)+.5,2)] for x in seq(5.25,(xs29(ZB(35)+.5)+.03 if C29_FLANK else 38.63),18)],g,s,"silver",lo=.3,hi=.85,tuck=belt_tuck)
    if not no_glass:   # G1: the rear door's pane, up to the divider (0.35 into it, square to its lean)
        zdiv=lambda x: 29.4+(xd(29.4)-1.175+.47-x)/XDS
        top=lambda x: min(wt(x)+WT_UP,zdiv(x)-.35)
        xg=(XB32 if C32_FLANK else 8.24)-.35; xe=xg
        while top(xe+.2)+.35-(ZB(xe+.2)+.15)>=.7: xe+=.2
        fslab(L+" rear door glass",[[(x,z) for z in seq(ZB(x)+.15,top(x),9)+[top(x)+.35]] for x in seq(xg,xe,40)],
              g,s,"black",lo=pane_lo(top),hi=.45,tuck=belt_tuck)

# ---------------------------------------------------------------- D. roof, rails, pillars
# Round 16 (G3): one roof with a rolled edge replaces the old flat-sided roof panel and the separate cant rails. Across any
# station the section runs crown -> r 1.08 roll -> short vertical eave; the eave's outer face stands 0.40 inside the door
# frames' thinned inner face (gy - 0.84), so the eave hangs down past the header top without touching the doors. Behind the
# rear door (fixed quarter light and C-pillar) the eave eases out onto the greenhouse's outer line.
ROLL_R=1.08
def x_end(y):
    a=abs(y)
    return xs_top(a) if a<=TY else TX-1.35*ease((a-TY)/(ry2(TX)-TY))
def roof_fix(x): return ease((x-26.8)/1.7)    # 0 over the doors, 1 behind the rear door's shut line
def roof_rw(x):
    d=gy(x,wt(x)+HD_UP)-1.24; f=roof_fix(x); return d*(1-f)+(gh_out(x)-.1)*f
RR32_A,RR32_X0,RR32_L=.95,27.0,6.0   # c32 M4 (finished): the roof-rear return's amplitude, start and length (F1: .85, 26, 7)
def rr32(x):   # c32 M4: the roof top falls into the C-pillar head over x 27 -> 33 (finished); 0 ahead of 27, so the crown is untouched
    return -RR32_A*ease5(((S_BAKE*x+X_BAKE)-RR32_X0)/RR32_L)/FIN if C32_TAIL else 0.
def roof_sec(x):
    RW=roof_rw(x); R=ROLL_R; c=1.2*crown(x); r2=ry2(x)**2; z0=zc2(x)-roll_off(x)+rr32(x)
    th=.3
    for _ in range(30):
        y0=RW-R+R*sin(th); th=math.atan(2*c*y0/r2)
    y0=RW-R+R*sin(th); zcen=z0-c*(y0*y0)/r2-R*cos(th)
    eb=(wt(x)+1.28)*(1-roof_fix(x))+(zcen-.3)*roof_fix(x)
    return RW,R,th,y0,zcen,eb,z0,c,r2
def roof_z(x,y):
    RW,R,th,y0,zcen,eb,z0,c,r2=roof_sec(x); a=abs(y)
    if a<=y0: return z0-c*a*a/r2
    if a<RW: return zcen+sqrt(max(0.,R*R-(a-(RW-R))**2))
    return zcen
def roof_profile(x):   # (y, z) from the left eave's foot over the crown to the right eave's foot
    RW,R,th,y0,zcen,eb,z0,c,r2=roof_sec(x)
    half=[(RW,z) for z in seq(eb,zcen,3)[:-1]]
    half+=[(RW-R+R*sin(a),zcen+R*cos(a)) for a in seq(pi/2,th,10)[:-1]]
    crownp=[(y,z0-c*y*y/r2) for y in seq(y0,-y0,41)]
    return [(-y,z) for y,z in half]+[(-y,z) for y,z in crownp]+[(y,z) for y,z in reversed(half)]
C30_LI=(6.0 if C31_HEADER else 3.5)/S_BAKE   # c31 N9: 6.0, a longer, softer lead-in; c30 2C-1 (M4): the roof's lead-in length from the windscreen's top (finished x -9.7 to -6.2)
def c30_lead(x,y,z):   # the roof's front C1 from the windscreen's top line (value and slope) into roof_z over C30_LI
    a=min(1.,abs(y)/19.7); x0=-8.0+1.2*a*a; t=(x-x0)/C30_LI
    wy=1-ease((abs(y)-18.7)/1.0)
    if t>=1 or wy<=0: return z
    t=max(0.,t); z0=roof_z(x0,19.7*a)-.35; m0=(z0-31.2)/(x0+29.5+1.0*(1-a*a))   # the screen's top WH(v) and its base WB(v), as defined below
    x1=x0+C30_LI; z1=roof_z(x1,y); m1=(roof_z(x1+.05,y)-roof_z(x1-.05,y))/.1
    h00,h10,h01,h11=2*t**3-3*t*t+1,t**3-2*t*t+t,-2*t**3+3*t*t,t**3-t*t
    zh=h00*z0+h10*C30_LI*m0+h01*z1+h11*C30_LI*m1
    return z+(zh-z)*wy
def roof_build():
    top,base=[],[]
    fs=seq(0,1,41)
    if C30_FIX:   # dense rows over the lead-in, so its curve is smooth
        lf=C30_LI/(x_end(0.)+8.0); fs=[lf*i/14 for i in range(15)]+[f for f in seq(0,1,41) if f>lf+.01]
    for f in fs:
        n=len(roof_profile(0.0)); xs=[0.0]*n
        for _ in range(3):
            pts=[]
            for k in range(n):
                prof=roof_profile(xs[k]); y,z=prof[k]
                x=(-8.0+1.2*min(1,abs(y)/19.7)**2)*(1-f)+x_end(y)*f
                if C30_FIX: z=c30_lead(x,y,z)
                pts.append((x,y,z)); xs[k]=x
        prof=[(y,z) for _,y,z in pts]
        tc,bc=[],[]
        for k,(x,y,z) in enumerate(pts):
            a=prof[max(0,k-1)]; b=prof[min(n-1,k+1)]
            ty,tz=b[0]-a[0],b[1]-a[1]; L=sqrt(ty*ty+tz*tz); ny,nz=tz/L,-ty/L   # inward (down / towards the centre line)
            tc.append((x,y,z)); bc.append((x,y+.7*ny,z+.7*nz))
        top.append(tc); base.append(bc)
    return slab("Roof panel",top,base,"fixed","green",.15)
roof_build()
for s,L in SIDES:
    top,base=[],[]
    def a_out(x,z):
        r=gh_r(x,z); v0=gy(x,z)-.84-.61*(1-r)-.45
        return v0-.22*max(0.,1-(v0-seal_y(x))/.5)-.15*ease((x+9.5)/2.5)   # clear of the side seal; 0.40 from the pane's fused top aft of x -9.5
    # c16 R1: the band's top follows a_line16 (the photographed pillar is a wider band, its top up to 1.0 higher); its bottom
    # reaches 0.10 below the lowered trim's top all the way along (c15 R2 opened a see-through slot between them).
    def a_top(x):
        a=a_line16(x); return min(a,roof_z(x,min(a_out(x,a),roof_rw(x)-.01))-.3)
    def a_bot(x): return max(a_line16(x)-1.25+(min(0.,r2_t(x))/FIN-.10 if R1_ON else 0.),28.4,ZB(x)+.73)
    if R1_ON: _r1_pillar_check(s,a_top,a_bot)
    for x in seq(-31.0,-5.0,66 if C22_I3 else 24):   # runs on under the roof's front edge, so the pillar flows into the roof line
        RW=roof_rw(x)
        zt=a_top(x); zs=seq(a_bot(x),zt,9 if C22_I3 else 4)
        bl=c22_pillar(x,len(zs)) if C22_I3 else [c21_a(x)*(len(zs)-1-j)/(len(zs)-1) for j in range(len(zs))]   # c21 I4: full move on the door-side row, 0 on the windscreen-side row
        top.append([(x,s*(a_out(x,z)-d),z) for z,d in zip(zs,bl)]); base.append([(x,s*(min(fy(z)-3.0,a_out(x,z)-.65)-d),z) for z,d in zip(zs,bl)])
    slab(L+" A-pillar",top,base,"fixed","green",.1)
    # G3 roof slot: the 0.44 running gap between the eave and the door headers is backed by a fixed black skirt that hangs
    # from inside the eave to 1.7 below the window top, 0.40 inside the panes' inner face and 0.57 inside the frames' core.
    def eoff(x,z): return roof_rw(x)-(fy(z)-gh_d(x,z))
    def sk_hi(x,z):   # 0.40 inside the pane's inner face (-.25) low down, 0.30 inside the eave's outer face from the window top up
        T=wt(x)+WT_UP; return -.72+(eoff(x,z)-.3+.72)*ease((z-T+.9)/.4)
    sk29=lambda x: 1.2*ease((x+7)/3)*(1-ease((x-24.0)/3.6)) if C29_GLASS else 0.   # c29 2A-1 (M1): the skirt's foot 1.2 up over the door windows
    fslab(L+" roof eave skirt",[[(x,z) for z in seq(wt(x)+WT_UP-1.7+sk29(x),wt(x)+1.58,10)] for x in seq(-7.0,27.6,54)],"fixed",s,"black",
          lo=lambda x,z: sk_hi(x,z)-.85,hi=sk_hi)
    # One uninterrupted sail: the bottom feathers into the fixed deck and the head underlaps the roof.
    n,m=21,13; grid=[]
    # Outer line fitted to the photographed outline (a cubic through the side photograph's top line, camera-corrected): 0.58 slope from the roof's corner to the boot.
    SB=[(30.25,50.0),(31.3,49.2),(32.45,48.25),(34.48,46.56),(35.63,44.60),(36.80,42.64),(37.98,40.68),(39.11,38.72),(40.19,36.76),(41.17,34.80),(42.02,32.84),(42.74,30.88)]
    if C30_SAIL:   # c30 2B-1: the sail's rear edge moves forward by the same dX(z) as the quarter light's loop (c29 M6), so it translates
        _sb0=list(SB); SB=[(z,x-dX29(z)) for z,x in SB]
        print("c30 SAIL",L,"rear edge dX at z %.2f/%.2f: %.3f/%.3f finished; chord %.3f -> %.3f design"%(SB[0][0],SB[-1][0],dX29(SB[0][0])*S_BAKE,dX29(SB[-1][0])*S_BAKE,
              math.dist(_sb0[0],_sb0[-1]),math.dist(SB[0],SB[-1])))
    def sail_out(z): return Vector((curve(z,SB),18.2+.4418*(41.73-z),z))   # the pillar's rear edge runs along the rear screen's side edge
    def sail(f,u,c8=False):
        z=30.25+(42.7-roll_off(31.5)-30.25)*f   # the head ends where the rolled-over roof's underside is
        def jamb_at(xl):
            jx_=max(CF(z),xl(z)+.5)+.2*ease((z-40.0)/1.0)   # the head stands 0.2 further aft: 0.40 from the door's header corner
            return Vector((jx_,fy(z)-gh_d(jx_,z)+.3+.45*gh_r(jx_,z),z))   # G3: the jamb leans in with the quarter light's loop
        p=jamb_at(xd if u==0 and not c8 else xd_c8).lerp(sail_out(z),u)   # c9 R3: only the jamb follows the divider; the sail beyond it holds c8
        if f>.68:
            t=ease((f-.68)/.32)
            p.x+=t*t*ease(u/.7)*(x_end(p.y)-.35-p.x)   # only the rear of the head follows the roof's rear edge: dragging the front tab aft folded the strip back on itself
            p.z+=(roof_z(p.x,p.y)-.21-p.z)*t
        return p
    def sail_grid(c8):
      grid=[]
      for f in seq(0,1,n):
        row=[]
        for u in seq(0,1,m):
            p=sail(f,u,c8)
            if f<.32:
                # Quadratic runout: horizontal where it leaves the deck, tangent to the sail at its upper end.
                turn=sail(0,u,c8); end=sail(.32,u,c8)
                foot=turn+Vector((3.35*ease(u),.85*ease(u),0))
                foot.z=boot_top(foot.x,foot.y)-.16; turn.z=foot.z+.05
                t=f/.32
                p=p.lerp(foot*(1-t)**2+turn*2*t*(1-t)+end*t*t,ease(u/.45))
            row.append(p)
        grid.append(row)
      return grid
    grid_j,grid_8=sail_grid(False),sail_grid(True)   # c9 R3: the jamb column follows the divider; every column beyond it is c8's
    top,base=[],[]
    for i in range(n):
        tc,bc=[],[]
        for j in range(m):
            grid=grid_j if j==0 else grid_8
            du=grid[min(i+1,n-1)][j]-grid[max(i-1,0)][j]; dv=grid[i][min(j+1,m-1)]-grid[i][max(j-1,0)]
            N=du.cross(dv).normalized()
            if N.y+N.z<0: N=-N
            p=grid[i][j]+N*(.4*sin(pi*j/(m-1))*sin(pi*i/(n-1)))
            q=p-N*1.2
            q.x=max(q.x,xd(q.z)+.5)   # the inward offset must not reach forward into the rear-door frame
            tc.append((p.x,s*p.y,p.z)); bc.append((q.x,s*q.y,q.z))
        top.append(tc); base.append(bc)
    slab(L+" C-pillar",top,base,"fixed","green",.12)
    # Fixed quarter light: 0.65 behind the door divider (0.42 square to its slanted edge from the door skin's top curl),
    # its rear edge stopping at the C-pillar's front edge.
    Cf=CF
    # The quarter light closes at z 41.15 where its rear edge meets the divider: the seal, loop and pane run up to it, held
    # 0.40 behind the divider's rear face (xd - .325).
    QTOP=41.05
    fslab(L+" quarter light seal",[[(max(Cf(z)-.85+k*.55,xd(z)+.075+.15*k),z) for z in seq(30.6,QTOP,14)] for k in range(3)],"fixed",s)   # foot inside the loop's corner
    # G4: one bright loop round the quarter light: a 0.39 bar along the belt from x 39.03, an r 0.98 corner, then a 0.55 leg up
    # the C-pillar's front edge. Its section matches the door beads (0.3-0.85 proud).
    zo,zi,RQ=29.9,30.29,.98; czq=zo+RQ
    # The photographed rear edge leans further aft low down (opus M1): the leg eases 0.4 aft below z 33.
    def CQ(z): return CF(z)+.4*(1-ease((z-30.4)/2.6))
    def leg_dist(cx):
        return min(math.hypot(CQ(z)-.1-cx,z-czq) for z in seq(29.0,34.0,201))
    lo_,hi_=36.0,44.0
    for _ in range(50):
        mid=(lo_+hi_)/2
        if leg_dist(mid)>RQ: lo_=mid
        else: hi_=mid
    cxq=(lo_+hi_)/2
    zt_=min(seq(29.0,34.0,201),key=lambda z: math.hypot(CQ(z)-.1-cxq,z-czq))
    phT=math.atan2(zt_-czq,CQ(zt_)-.1-cxq)
    x_ls=max(xd(zi)-.325,xs29(zo))+.40 if C29_FLANK else 39.03   # c29: the belt bar runs forward to 0.40 behind the divider's foot
    loop=[[(x,zo),(x,zi)] for x in seq(x_ls,cxq,max(8,int((cxq-x_ls)/.6)))[:-1]]
    for ph in seq(-pi/2,phT,17):
        t=(ph+pi/2)/(phT+pi/2); w=.39+(.55*cos(phT)-.39)*t
        d=Vector((cos(ph),sin(ph))); C2=Vector((cxq,czq))
        loop.append([tuple(C2+RQ*d),tuple(C2+(RQ-w)*d)])
    loop+=[[(CQ(z)-.1,z),(max(CQ(z)-.65,xd(z)+.075),z)] for z in seq(zt_+.15,QTOP,16)]
    # The door's 0.40 shut slots round its divider and cheek are backed from inside by one fixed black L: a vertical strip
    # behind the divider and a low strip behind the cheek and the shut line. It sits 0.4 behind the door's deepest inner face
    # (the cheek's, pulled in by the belt tuck) and rises to fuse into the quarter pane's inner face only where the pane is.
    zh0=wt(25.4)+WT_UP; zct=ZB(38)+.5+.8
    def bk_hi(x,z):
        if z>zct+.42 and x>xdb(z)+.22: return -.2
        if x>39.0 and z>30.25: return -.2
        return -1.6
    fslab(L+" quarter shut backer",[[(xdb(z)+dx,z) for z in seq(zct-.5,zh0+.4,14)] for dx in (-1.0,-.1,.22,.23,.28)],
          "fixed",s,"black",lo=-2.2,hi=bk_hi)   # up into the roof eave, faces 0.2 off its own
    # c10 R3: across the whole window opening aft of the divider (its c9 line, finished x 30.98 at z 31) the low backer's top
    # is tucked to 0.35 above the belt (0.15 under the belt trim's top), so none of it shows above the trim; ahead of the
    # divider, behind its strip, the columns keep c9's top. One column is added at the divider so the drop happens behind it.
    # The divider leans forward, so above z 31 the opening starts ahead of x 30.98: every column aft of the divider's rear
    # edge at the c9 top's height is tucked, so no c9-height column stands aft of the divider; the one slope down to the
    # tucked top stays ahead of the divider's edge. No column is added (a step column folds the slab).
    x_div=(30.98-X_BAKE)/S_BAKE   # the ruled c9 divider edge, finished x 30.98 at z 31
    x_tk=(xd29 if C29_GLASS else xd_rear)(zct+.6)          # the same edge at the c9 top (zct+.6)
    xs_lo=seq(xdb(zct)-1.0,39.6,16)
    fslab(L+" quarter shut backer low",[[(x,z) for z in seq(ZB(x)+.1,(ZB(x)+.35 if x>=x_tk-1e-9 else zct+.6),5)] for x in xs_lo],"fixed",s,"black",lo=-2.45,hi=lambda x,z: bk_hi(x,z)-(.25 if bk_hi(x,z)<-1 else 0))   # 0.25 off the strip's faces
    print(L,"c10 R3 low backer: divider x %.3f design at z31, %.3f at the c9 top z %.3f; C-pillar front edge at the belt x %.3f, columns %d, first column %.3f"%(x_div,x_tk,zct+.6,CQ(ZB(39.6)+.5),len(xs_lo),xs_lo[0]))
    print(L,"quarter loop: corner centre (%.2f, %.2f), leg tangent z %.2f"%(cxq,czq,zt_))
    weld_slivers(fslab(L+" quarter light loop",loop,"fixed",s,"silver",lo=.3,hi=.85))
    if not no_glass:   # G1: the fixed quarter pane, 0.40 behind the door's cheek and divider, fused 0.35 under the loop
        zct=ZB(38)+.5+.8
        rows_q=[]
        for z in seq(30.22,zct+.4,4)+seq(zct+.45,QTOP,18):   # foot inside the loop bar, 0.2 above the quarter top
            x0=39.2 if z<=zct+.4 else xd(z)+.22   # 0.17 behind the loop's front end; 0.40 square to the divider's lean
            x1=min(CQ(z)-.3,cxq+.2+sqrt(max(0.,(RQ-.39)**2-(z-czq)**2)) if z<czq else 99)   # in the corner: 0.2 under the loop, clear of the C-pillar foot
            if x1-x0<.7: break
            rows_q.append([(x,z) for x in seq(x1,x0,8)])
        fslab(L+" quarter glass",rows_q,"fixed",s,"black",lo=lambda x,z: -.45 if z<30.6 else -.25,hi=.45)   # thicker at the foot, clear of the quarter's inner wall
    yl=lambda x: 25.35-.98*(x-43.1)
    weld_slivers(skin(L+" C-pillar foot",seq(42.9,57.7,34),lambda x:(s*max(lid_hw(x+JD)+.48,min(W(x)-2.7,yl(x)-.4)),s*(W(x)-2.45)),
                      boot_top,1.12,"fixed"))
# Windscreen: a ruled surface from the scuttle line to the roof's front edge, 0.35 under the crown (about 30 deg, no support).
WBOW=1.0   # in plan the glass bows forward at the centre, parallel to the bonnet's rear edge
def WB(v): return Vector((-29.5-WBOW*(1-v*v),23.5*v,31.2))   # the base stands 1.0 higher with the pillar line
def WH(v):
    x=-8.0+1.2*v*v; y=19.7*v; return Vector((x,y,roof_z(x,y)-.35))
def screen_b(u):   # c16 R1 (c): the screen's top rolls into the roof; zero at the base and at the roof joint
    if not R1_ON or u<.60: return 0.
    return R1_B*(ease((u-.60)/.26) if u<=.86 else 1-ease((u-.86)/.14))
def screen(u,v): return WB(v)*(1-u)+WH(v)*u+Vector((0,0,screen_b(u)))
def _r1_screen_check():
    us=[i/1000 for i in range(1001)]; z=[screen(u,0).z for u in us]; d=[(b-a)/.001 for a,b in zip(z,z[1:])]
    bs=[screen_b(u) for u in us]
    print("C16 R1 self-check screen: min dz/du %.3f (strictly rising %s); b min %.4f, b(0) %.4f, b(1) %.4f; fin lift at u .860/.888/.916:"%(
        min(d),min(d)>0,min(bs),bs[0],bs[-1]),[round(FIN*screen_b(u),3) for u in (.860,.888,.916)])
    assert min(d)>0 and min(bs)>=0 and bs[0]==0 and bs[-1]==0
if R1_ON: _r1_screen_check()
# The scuttle wedge carries the windscreen's lower edge, clear of the bonnet's swept lip, and reads as the dash top under the open glass.
wb=[WB(v) for v in seq(-1,1,33)]
slab("Screen base",[[(x,b.y,b.z+.57*(x-b.x)-.45) for x in (-30.4,b.x+2.6)] for b in wb],
     [[(x,b.y,28.6) for x in (-30.4,b.x+2.6)] for b in wb],"fixed","black",.1)
def u0_34(v): return .944+(.9836-.944)*ease5((abs(v)-.70)/.16)   # c34 M3: c31's outer taper, the start 0.024 u higher
SEAL34=float(os.environ.get("ANTARES_C34_SEAL",".022"))   # visible seal 0.022 u (about 0.53 along the rake); ruled F1 .030
def bisect34(f,a,b):   # f(a)>0>=f(b): the root
    for _ in range(60):
        m=(a+b)/2
        if f(m)>0: a=m
        else: b=m
    return a
if C34_LID:
    for _v,_a,_b in ((0,.944,.966),(.70,.944,.966),(.78,.9638,.9858),(.86,.9836,1.)):
        assert abs(u0_34(_v)-_a)<.0005 and abs(min(1.,u0_34(_v)+SEAL34)-_b)<.0005 or SEAL34!=.022,(_v,u0_34(_v))
def screen_seal(name,surface,base_at_end):
    # Rubber perimeter only. A wider front scuttle supports the wipers without a solid panel across the opening.
    for label,u0,u1,v0,v1 in (
        ("front edge",0,.08 if base_at_end else .14,-SEAL_V,SEAL_V),
        ("back edge",.92,1,-SEAL_V,SEAL_V),
        ("left edge",.045,.99 if C31_HEADER else .965,-SEAL_V,-.948),   # c31 N9: runs on to the tapered back edge's start (u .98 out here), no notch
        ("right edge",.045,.99 if C31_HEADER else .965,.948,SEAL_V),
    ):
        if C34_LID and label=="back edge":   # c34 M3: the seal starts 0.024 u higher and stops SEAL34 later; a green header fills the rest
            vs=seq(v0,v1,49)
            shell(name+" "+label,[[surface(u0_34(v)+(min(1.,u0_34(v)+SEAL34)-u0_34(v))*k/3,v) for v in vs] for k in range(4)],1.0,(0,0,1))
            vh=bisect34(lambda v: 1-(u0_34(v)+SEAL34)-.002,0.,.86)
            vs=seq(-vh,vh,49)
            shell("Roof front header",[[surface(u0_34(v)+SEAL34+(1-u0_34(v)-SEAL34)*k/3,v) for v in vs] for k in range(4)],1.0,(0,0,1),"fixed","green")
            print("C34 M3 header: |v| <= %.4f, seal depth at v 0/.5/.8 %s finished"%(vh,[round((surface(min(1.,u0_34(v)+SEAL34),v)-surface(u0_34(v),v)).length*S_BAKE,3) for v in (0,.5,.8)]))
            assert all((surface(min(1.,u0_34(v)+SEAL34),v)-surface(u0_34(v),v)).length*S_BAKE>=.45 for v in (0,.5,.8)), "c34 M3 seal under 0.45"
            continue
        if C31_HEADER and label=="back edge":   # c31 N9: over its outer 4 mm the back edge tapers to 0.45 visible depth (u .92 -> .9836 over |v| .70-.86)
            u0v=lambda v: .92+.0636*ease5((abs(v)-.70)/.16)
            vs=seq(v0,v1,49)
            shell(name+" "+label,[[surface(u0v(v)+(1-u0v(v))*k/3,v) for v in vs] for k in range(4)],1.0,(0,0,1)); continue
        shell(name+" "+label,[[surface(u,v) for v in seq(v0,v1,25 if v1-v0>1 else 4)]
                              for u in seq(u0,u1,16 if u1-u0>.5 else 4)],1.0,(0,0,1))
screen_seal("Windscreen seal",screen,False)
if not no_glass:   # G1: the windscreen, 0.7 thick, 0.46 under the seal's face and fused 0.5 under it all round
    shell("Windscreen glass",[[screen(u,v)-Vector((0,0,.46)) for v in seq(-.97,.97,33)] for u in seq(.06,.96,17)],.7,(0,0,1))
# Under each side seal a fixed black web, 1.2 deep, closes the cabin behind the A-pillar's running gap (no sky through the slot).
WEB_U1=.95
if C31_HEADER:   # c31 N9: the web's top end stops 1.0 (finished) under the header, so it no longer stacks under the trim
    _lo,_hi=.5,.95; _zt=screen(.95,.95).z-1.0/FIN
    for _ in range(40): _m=(_lo+_hi)/2; _lo,_hi=(_m,_hi) if screen(_m,.95).z<_zt else (_lo,_m)
    WEB_U1=_lo; print("C31 N9 side web top u %.4f (was .95); seal back edge depth at |y| 18: %.2f"%(WEB_U1,FIN*(screen(1,.88)-screen(.92+.0636*ease5((.88-.70)/.16),.88)).length))
for v0,v1 in ((-.995,-.90),(.90,.995)):
    vs=seq(v0,v1,3)
    slab("Windscreen side web "+("left" if v0<0 else "right"),[[screen(u,v)-Vector((0,0,.8)) for v in vs] for u in seq(.25,WEB_U1,15)],
         [[screen(u,v)-Vector((0,0,2.0)) for v in vs] for u in seq(.25,WEB_U1,15)],"fixed","black",.08)
# The open rear screen meets the short deck at x 48.5. Its lower seal sits on the shelf web, clear of the moving boot.
SBW=22.2
RBB=.5   # the lower edge bows rearward too, so the opening keeps an even depth
def RBX(v): return 48.5+RBB*(1-v*v)
def rtop(v):
    y=v*TY; x=xs_top(y)-.6; return Vector((x,y,roof_z(x,y)-.35))
def sb_z(x):   # height of the pillar's rear edge at depth x (curve(z,SB) falls as z rises)
    lo,hi=SB[0][0],SB[-1][0]
    if x>=curve(lo,SB): return lo
    if x<=curve(hi,SB): return hi
    for _ in range(40):
        mid=(lo+hi)/2
        if curve(mid,SB)>x: lo=mid
        else: hi=mid
    return (lo+hi)/2
def rside_lift(u):   # the side edge climbs onto the pillar's rear edge and stays 0.25 under it, so no daylight shows between them
    e=rtop(1).lerp(Vector((RBX(1),SBW,33.0-.55)),u)
    return max(0,min(sb_z(e.x),42.13)-.25-e.z)*ease(u/.3)
def rscreen(u,v):
    p=rtop(v).lerp(Vector((RBX(v),v*SBW,33.0-.55*v*v)),u)
    p.z+=rside_lift(u)*abs(v)**4
    return p
# A single ring with rounded corners; both sides and both headers use the same curved screen.
def seal_station(a,b):
    return rscreen(b/21+.5,a/20)
rows=[]
CORN=((16.6,7.1,3.4),(-16.6,7.1,3.4),(-16.6,-7.1,3.4),(16.6,-7.1,3.4))
def corner_pt(k,a):
    cx,cy,R=CORN[k]; return (cx+R*cos(a),cy+R*sin(a))
def station(po,a):   # outer edge at po, inner edge .7 further in along the outward direction a
    dx,dy=cos(a),sin(a)
    p,q=seal_station(*po),seal_station(po[0]-.7*dx,po[1]-.7*dy)
    down=Vector((-.20,0,-.96))*.65
    return [p,q,q+down,p+down]
for k in range(4):
    a0,a1=math.radians(90*k),math.radians(90*(k+1))
    for a in seq(a0,a1,11):
        rows.append(station(corner_pt(k,a),a))
    P0,P1=corner_pt(k,a1),corner_pt((k+1)%4,a1)
    for t in seq(0,1,25)[1:-1]:
        rows.append(station((P0[0]+(P1[0]-P0[0])*t,P0[1]+(P1[1]-P0[1])*t),a1))
rings("Rear screen seal",rows,"fixed","black",.09,loop=True)
for s_ in (-1,1):   # closes the top-down slit at the roof's rear corner between the roof edge, the screen seal and the C-pillar head
    bx(("L" if s_<0 else "R")+" roof corner backer",31.5,33.0,*sorted((s_*16.9,s_*18.3)),39.6,40.0,"fixed","black",.05)
if not no_glass:   # G1: the rear screen, 0.7 thick, 0.2 under the seal's face and fused 0.5 under its inner edge
    def rglass(u,v):
        p=rscreen(u,v); q=rscreen(min(u+.01,1),v); r=rscreen(u,min(v+.01,1))
        n=(q-p).cross(r-p).normalized()
        if n.z<0: n=-n
        return p-n*.2
    shell("Rear screen glass",[[rglass(u,v) for v in seq(-.94,.94,33)] for u in seq(.06,.94,17)],.7,(0,0,1))
def rsz(x,y):   # outer-face z of the rear screen at (x, y)
    v=y/20.5
    for _ in range(6):
        t=rtop(v); u=(x-t.x)/(RBX(v)-t.x); v=y/(TY*(1-u)+SBW*u)
    return rscreen(u,v).z
ys=seq(-SBW+.15,SBW-.15,27)
slab("Rear screen web",[[(RBX(y/SBW)-d,y,rsz(RBX(y/SBW)-d,y)-.55) for y in ys] for d in (.85,0)],
     [[(x,y,z) for y in ys] for x,z in ((45.4,29.2),(46.45,29.0))],"fixed","black",.08)

# ---------------------------------------------------------------- E. scuttle, bonnet, boot lid and their landings
if not C31_HEADER: bx("Cowl",-34.3,-30.4,-7.4,7.4,26.8,28.3)   # c31 N8: the Cowl is rebuilt in cowl_louvre as the body-colour fill
COWL31=2.4 if C31_HEADER else 0.0   # c31 N8: the forward 2.4 of the scuttle is body colour; the dark band is the aft 2.5 (x -34.7..-32.3 + seal)
# F5 (round 16): the open trench between the bonnet's rear edge and the screen base becomes the photographed black louvre panel:
# a backed plate rising from 29.1 to 30.5 (finished) over x -37.0..-32.55, carrying fore-and-aft ribs 0.45 wide at 0.9 pitch
# (slots 0.45, 0.3 deep: the print floor), and a ledge under the bonnet's edge that closes the view down past the hinge risers
# (0.47 under them). Every number below is finished mm, converted once.
# c27 1b: the photographed cowl rises straight out of the bonnet line to the screen base. One top surface (finished mm) carries the
# rib tops, the slot floor 0.30 under it and the L/R cowl slabs: z_top = B - 0.10 + (S - 0.05 - (B - 0.10)) (1 - (1 - t)^2), t from the
# panel front (0.45 behind the bonnet's rear edge) to xb. B = the bonnet skin's top at its rear edge, S = the screen base's top at
# xb + 0.2, both probed on the C27_1B = 0 blend (c23) at |y| 0, 1 .. 24 / 23.
B27=[(0,31.394),(1,31.382),(2,31.365),(3,31.344),(4,31.300),(5,31.260),(6,31.202),(7,31.136),(8,31.061),(9,30.974),(10,30.885),(11,30.787),
     (12,30.686),(13,30.574),(14,30.462),(15,30.357),(16,30.246),(17,30.136),(18,30.027),(19,29.742),(20,29.537),(21,29.455),(22,29.391),(23,29.339),(24,29.273)]
S27=[(0,31.66),(2,31.65),(4,31.64),(6,31.62),(8,31.59),(10,31.56),(12,31.51),(14,31.46),(16,31.40),(18,31.33),(20,31.25),(22,31.17),(23,31.12)]
EDGE27=[(0,-37.42),(8,-37.32),(12,-37.18),(14,-37.10),(16,-37.00),(18,-36.88),(20,-36.76),(21,-36.685),(22,-36.615),(23,-36.54)]   # the bonnet's rear edge (probe, finished)
XB27=-32.3
def lin27(a,keys):
    if a<=keys[0][0]: return keys[0][1]
    if a>=keys[-1][0]: return keys[-1][1]
    k=max(i for i in range(len(keys)-1) if keys[i][0]<=a); (y0,x0),(y1,x1)=keys[k],keys[k+1]; return x0+(x1-x0)*(a-y0)/(y1-y0)
def cowl27_front(y,ext=False): return lin27(abs(y) if ext else min(abs(y),20.0),EDGE27)+.45
def cowl27_top(x,y,ext=False):   # finished x, y -> finished z
    a=abs(y); f=cowl27_front(y,ext); t=max(0.0,min(1.0,(x-f)/(XB27-f))); b=lin27(a,B27)-.10
    z=b+(lin27(a,S27)-.05-b)*(1-(1-t)**2)
    xs=lin27(a,SEAL27)   # ruled fallback 2, applied from the probe: 0.10 under the windscreen seal's front lip (31.79 at xs, underside falling 2.15 per mm behind it)
    return z if x<xs-.15 else min(z,31.69-2.3*max(0.0,x-xs))
SEAL27=[(0,-32.58),(2,-32.57),(4,-32.55),(6,-32.52),(8,-32.47),(10,-32.40),(11,-32.36),(12,-32.32),(13,-32.28),(14,-32.23),(15,-32.18),(16,-32.12),(17,-32.07),(18,-32.00),(19,-31.94)]   # the seal's front x (probe, finished)
AP27=[(22.70,31.70),(22.80,31.41),(22.90,31.11),(23.00,30.81),(23.10,30.50),(23.20,30.20),(23.30,29.976),(23.40,29.935)]   # the A-pillar foot's underside (probe, finished), front face x -33.12
def cowl27_clip(x,y,z):   # >= 0.10 under the A-pillar foot (front face x -33.15), read 0.15 outboard (the underside falls outboard) and 0.25 ahead of the face
    a=abs(y)
    if x<-33.40 or a<22.4: return z
    return min(z,lin27(a+.15,AP27)-.10)
if C27_1B:
    print("c27 1b self-check y 0: B %.3f S %.3f front %.3f; z_top at x -36.61 -35.61 -34.61 -33.60 -32.59: %s"%(lin27(0,B27),lin27(0,S27),cowl27_front(0),
          " ".join("%.3f"%cowl27_top(x,0) for x in (-36.61,-35.61,-34.61,-33.60,-32.59))))
def cowl_louvre():
    X=lambda xf:(xf+1.5018)/FIN; Z=lambda zf:zf/FIN; Yd=lambda yf:yf/FIN
    fl=lambda xf:29.1+(xf+37.0)*1.4/4.45   # slot floor (finished)
    EDGE=[(0,-37.42),(8,-37.32),(12,-37.18),(14,-37.10),(16,-37.00),(18,-36.88),(20,-36.76)]   # the bonnet's rear edge (probe, finished)
    def front(y):   # 0.45 behind the moving edge, so the plate never runs under the swept corner
        a=min(abs(y),20.0); k=max(i for i in range(len(EDGE)-1) if EDGE[i][0]<=a)
        (y0,x0),(y1,x1)=EDGE[k],EDGE[k+1]; return x0+(x1-x0)*(a-y0)/(y1-y0)+.45
    xb,yw=-32.3,18.5
    ys=seq(-yw,yw,75)
    if C27_1B:   # c27 1b: rib tops on cowl27_top, the slot floor 0.30 under them, the plate 0.8 under the floor
        TS=[0,.03,.07,.12,.18,.25,.33,.42,.52,.63,.75,.87,1]
        def q(x,y,h): return (X(x),Yd(y),Z(cowl27_top(x,y)+h))
        cols=lambda y,t0: front(y)+COWL31+(xb-front(y)-COWL31)*t0
        RH=.20 if C31_HEADER else .30   # c31 N8: the ribs stand 0.20 (engraved slots, no standing ribs)
        slab("Cowl louvre panel",[[q(cols(y,t),y,-RH) for y in ys] for t in TS],[[q(cols(y,t),y,-RH-.8) for y in ys] for t in TS],"fixed","black",0)
        if C31_HEADER:   # c31 N8: the body-colour fill from the panel's old front, 2.4 aft, on the same top (0.45 behind the bonnet's edge), out under the A-pillar foot
            yo=23.4; ysg=sorted(set([round(y,4) for y in seq(-yo,yo,105)]))
            def cx(y,t): x0=cowl27_front(y,True); return x0+(COWL31-.05)*t
            zt=lambda x,y: cowl27_clip(x,y,cowl27_top(x,y,True))
            top=[[(X(cx(y,t)),Yd(y),Z(zt(cx(y,t),y))) for y in ysg] for t in (0,.25,.5,.75,1)]
            slab("Cowl",top,[[(p[0],p[1],p[2]-.75/FIN) for p in r] for r in top],"fixed","green",0)
            print("C31 N8 scuttle: dark span %.2f at y 0 (x %.2f..%.2f), was %.2f; slot pitch 0.90"%(xb-front(0)-COWL31,front(0)+COWL31,xb,xb-front(0)))
        vs,fs=[],[]
        for k in range(-20,21):
            y0,y1=k*.9-.225,k*.9+.225; x0=front(k*.9)+COWL31; n=len(vs)   # the rib fronts stand on the panel front, so the join is B - z_top(front) = 0.10
            xs=[x0+(xb-x0)*t for t in TS]; m=len(xs)
            for hh in ((0,-.3) if C31_HEADER else (0,-.4)):
                for x in xs: vs+=[q(x,y0,hh),q(x,y1,hh)]
            T=lambda i,j:i*2+j; Bo=lambda i,j:2*m+i*2+j
            for i in range(m-1):
                fs+=[(n+T(i,0),n+T(i,1),n+T(i+1,1),n+T(i+1,0)),(n+Bo(i,0),n+Bo(i+1,0),n+Bo(i+1,1),n+Bo(i,1)),
                     (n+T(i,0),n+T(i+1,0),n+Bo(i+1,0),n+Bo(i,0)),(n+T(i,1),n+Bo(i,1),n+Bo(i+1,1),n+T(i+1,1))]
            fs+=[(n+T(0,0),n+Bo(0,0),n+Bo(0,1),n+T(0,1)),(n+T(m-1,0),n+T(m-1,1),n+Bo(m-1,1),n+Bo(m-1,0))]
        mesh("Cowl louvre ribs",vs,fs,"fixed","black",smooth=False)
    else:
        def pt(x,y,h): return (X(x),Yd(y),Z(fl(x)+h))
        slab("Cowl louvre panel",[[pt(front(y),y,0) for y in ys],[pt(xb,y,0) for y in ys]],
             [[pt(front(y),y,-.8) for y in ys],[pt(xb,y,-.8) for y in ys]],"fixed","black",0)
        vs,fs=[],[]
        for k in range(-20,21):
            y0,y1=k*.9-.225,k*.9+.225; x0=front(k*.9)+.25; n=len(vs)
            vs+=[pt(x,y,h) for x in (x0,xb) for y in (y0,y1) for h in (-.1,.3)]
            fs+=[(n+a,n+b,n+c,n+d) for a,b,c,d in ((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5))]
        mesh("Cowl louvre ribs",vs,fs,"fixed","black",smooth=False)
    bx("Cowl louvre ledge",X(-37.55),X(-36.3),-Yd(14.9),Yd(14.9),Z(27.9),Z(28.5))   # under the gap: the hinge risers end at -37.41, 0.47 above it
cowl_louvre()
bx("Firewall",-35,-33,-9.4,9.4,5.9,28.3)   # its foot used to show 1.3 below the sill line in the gap behind the front wheel
for s,L in SIDES:
    if C27_1B:   # c27 1b: a slab on cowl27_top (the corner's own B), 0.75 thick, from the louvre panel's edge out to W - 3.5, clipped under the A-pillar foot
        xs0,xs1=-34.3*S_BAKE+X_BAKE,min(-30.4*S_BAKE+X_BAKE,-32.62);   # ruled fallback 2: stops 0.10 ahead of the screen base's front face (x -32.52; its underside 29.2 is below the slab)
        ys=sorted(s*y for y in seq(18.55,22.5,9)+seq(22.6,23.4,9)+seq(23.5,(W(-32.35)-3.5)*S_BAKE,4))
        TS=[0,.04,.1,.18,.28,.4,.52,.64,.76,.88,1]
        def cx(y,t): x0=max(xs0,cowl27_front(y,True)+COWL31); return x0+(xs1-x0)*t
        def zt(x,y): return cowl27_clip(x,y,cowl27_top(x,y,True))
        cx27=[sorted([cx(y,t) for t in TS]+[-33.40]) for y in ys]
        top=[[((cx27[j][i]-X_BAKE)/S_BAKE,ys[j]/S_BAKE,zt(cx27[j][i],ys[j])/S_BAKE) for j in range(len(ys))] for i in range(len(TS)+1)]
        base=[[(p[0],p[1],p[2]-.75/S_BAKE) for p in row] for row in top]
        slab(L+" cowl",top,base,"fixed","black",0)
    else:
        bx(L+" cowl",-34.3,-30.4,s*16.6,s*(W(-32.35)-3.5),26.8,27.55)   # tops sit under the bonnet's swept rear corner
    bx(L+" firewall",-35,-33,s*14.6,s*22.5,5.9,27.45)
DASH=[(-30.7,7.7),(-30.7,29.8),(-22.3,29.8),(-20.5,28.0),(-20.5,22.5),(-22.0,21.0),(-29.2,13.8),(-29.2,7.7)]
prism("Dashboard and toe board",DASH,-21.4,21.4,r=.3)
for s,L in SIDES:   # the ends stay above the door hinge barrels' sweep
    if C29_GLASS:   # c29 2A-8: the top clipped to 0.10 under the belt line, so it no longer stands over the belt behind the mirror
        _de=lambda x: min(29.8 if x<=-22.3 else 29.8-(x+22.3),ZB(x)-.10)
        prism(L+" dashboard end",[(-30.7,20.5)]+[(x,_de(x)) for x in seq(-30.7,-20.5,35)]+[(-20.5,22.5),(-22.0,21.0),(-22.5,20.5)],*sorted((s*21.0,s*23.2)),r=.3)
    else: prism(L+" dashboard end",[(-30.7,20.5),(-30.7,29.8),(-22.3,29.8),(-20.5,28.0),(-20.5,22.5),(-22.0,21.0),(-22.5,20.5)],*sorted((s*21.0,s*23.2)),r=.3)
def bonnet_front0(v):   # the lip's thickening is measured from here, so it stays where the lens clearances were set
    x=-70.0
    for _ in range(14):
        y=bonnet_y(x,v); x+=.6*(xface(y)+corner_s(y)-x)
    return x
def bonnet_front(v):   # row v's leading edge follows the edge plan onto the beak/lamp face line at the edge's own height, stood back round the corner
    x=-70.0
    for _ in range(14):
        y=bonnet_y(x,v); x+=.6*(edge_plan(abs(y),xface_z(y,bonnet_top(x,y)-.2))+corner_s(y)-x)
    return x
LIP0=.5   # the bonnet's hanging lip: thin enough to read as a sheet-metal edge (0.45 is the slicer's bead limit; the leading edge's roll takes 0.2 off it)
def lip(d): return LIP0 if d<=1.2 else LIP0+(1.2-LIP0)*min(1,(d-1.2)/.4)   # the lip reaches 0.4 past the lamp tops' rear edge
def bonnet_rear(v):   # the rear edge bows forward at the centre, parallel to the windscreen's base, so the scuttle band keeps one width; the corners stay put because the swept corner clears the A-post by only 0.39
    x=-34.3
    for _ in range(5): x=-35.2+.9*(bonnet_y(x,v)/23.2)**2
    return x
RA,RL=.25,.8   # the leading edge's roll: a quarter ellipse, RA down over RL back, which is as round as the lip's 0.5 allows (the tip keeps 0.25)
def roll(d):
    u=1-min(1,max(0,d)/RL)
    return RA*(1-sqrt(1-u*u))
top,base=[],[]
# The rows are denser (0.13 apart over v .38-.68, |y| about 8.5-15) where the edge's S and the lens's inner top corner climb: a
# coarser skin adds facet spikes to the surface curvature there that read as a crumpled highlight. The columns follow the roll
# (0.06-0.2 apart over its first 0.8, so no facet turns more than about 30 degrees), then 0.2, about 0.5 out to x -56, then about 1.1.
VH=[k/34 for k in range(13)]+seq(13/34,23/34,51)+seq(24/34,1,30)   # the last rows are 0.24 apart in y, so the corner's quarter circle has about ten of them
for v in [-u for u in reversed(VH[1:])]+VH:
    x0=bonnet_front(v); xo=bonnet_front0(v)
    xs=[x0+d for d in (0,.06,.13,.22,.33,.46,.62,.8,1.0,1.2,1.4,1.6,1.9)]+seq(x0+2.3,-56,32)+seq(-56,-36.3,19)[1:]+seq(-36.1,bonnet_rear(v),7)
    row=[(x,bonnet_y(x,v)) for x in xs]
    top.append([(x,y,bonnet_top(x,y)-roll(x-x0)) for x,y in row])
    base.append([(x,y,max(bonnet_top(x,y)-lip(x-xo)+.35*ease((x+36.3)/2),GT+.24)) for x,y in row])   # over the grille the lip runs on level, 0.24 over the nose panel's landing
slab("Bonnet skin",top,base,"bonnet","green",.12)
if C27_1A:   # c27 1a self-check: the ruled fn at the ruling's points, and (ANTARES_C27_SELF = the c23 side_top.json) measured - fn over u 480-1080
    f27=lambda xf,yf: crown27((xf-X_BAKE)/S_BAKE,yf/S_BAKE)
    print("c27 1a LEAD27 %s; fn(-69.8,0) %.3f fn(-37.4,0) %.3f fn(-53.7,0) %.3f fn(-47.0,0) %.3f fn(-40.9,0) %.3f"%(
          " ".join("%g:%.3f"%k for k in lead27()),f27(-69.8,0),f27(-37.4,0),f27(-53.7,0),f27(-47.0,0),f27(-40.9,0)))
    if os.environ.get("ANTARES_C27_SELF"):
        rr=[r[8]-f27(r[4],r[5]) for r in json.load(open(os.environ["ANTARES_C27_SELF"])) if 480<=r[0]<=1080 and r[8] is not None]
        print("c27 1a self-check %d points: residual rms %.3f max %.3f mean %+.3f"%(len(rr),math.sqrt(sum(v*v for v in rr)/len(rr)),max(abs(v) for v in rr),sum(rr)/len(rr)))
_OLD31[0]=1
for k in range(3,12):   # the first rib (x -62.9) is gone: the nose's 20 degree lean moved the radiator landing back under it, and the next rib stands only 1.6 further on
    x0=max(-69.4+2.7*k,-62.9); ys=seq(-(bonnet_hw(x0)-.8),bonnet_hw(x0)-.8,33)   # ends buried .5 inside the side rails; the first rib stays well back from the lamps' rear faces
    slab("Bonnet stiffening rib",[[(x,y,bonnet_top27(x,y)-.55) for y in ys] for x in (x0-.4,x0+.4)],
         [[(x,y,land(x,y)+.24+RG) for y in ys] for x in (x0-.4,x0+.4)],"bonnet","green",.06)
ST_CLAMP, TUB_RO = 18.80, AR+.4   # c5 D5a: the strut towers' |y| clamp; the wheel tubs' outer radius (design)
GXS=seq(-64.6,-59.6,9)+seq(-57.93,-34.6,15)   # gutter-landing rows, shared with the rails: denser where the lifted nose curves the surface, so both chords agree
for s,L in SIDES:   # inner-frame side rails cap the rib ends, as on the boot lid
    xs=[x for x in GXS if -62.8<=x<=-39.5]   # the rails' front ends stay 0.6 further back than before: the leaning lamp faces came back to within 0.17 of them
    slab(L+" bonnet side rail",[[(x,s*y,bonnet_top27(x,s*y)-.55) for y in seq(bonnet_hw(x)-1.6,bonnet_hw(x)-.3,3)] for x in xs],
         [[(x,s*y,land(x,s*y)+.24+RG) for y in seq(bonnet_hw(x)-1.6,bonnet_hw(x)-.3,3)] for x in xs],"bonnet","green",.06)
for s,L in SIDES:
    xs=seq(-38.3,-35.2,4); ys=seq(s*9.8,s*14.2,4)
    slab(L+" bonnet hinge riser",[[(x,y,bonnet_top27(x,y)-.1) for y in ys] for x in xs],[[(x,y,28.4) for y in ys] for x in xs],"bonnet","green",.08)
    top,base=[],[]
    for x in GXS:   # stops behind the lamp face at the front, which it would otherwise show through
        y0=bonnet_hw(x)-2.6; ys=seq(y0,min(inner_y(x,land(x,y0))+.3,yface(x)),5)
        # c5 D5 B3: over the front arch the base rests on the wheel tub's outer surface (r 12.0 about the tub centre, 0.05
        # into it) instead of hanging through the tub's ceiling into the arch; the tub carries it in print
        # The base mesh stays c4's; c5_post_bake cuts the floor from the bevelled stock, so the bevel's global clamp-overlap
        # does not move the landing's vertices above the floor (flooring the base vertices here moved them by up to 0.025).
        tub=9.7+sqrt(TUB_RO**2-(x-AX[0])**2)-.05 if abs(x-AX[0])<TUB_RO else -99
        top.append([(x,s*y,land(x,y)) for y in ys]); base.append([(x,s*y,land(x,y)-1.0-(y-y0),tub) for y in ys])
    th=min(t[2]-max(b[2],b[3]) for tc,bc in zip(top,base) for t,b in zip(tc,bc)); print(f"{L} bonnet gutter landing: thinnest {th:.3f}")
    base=[[b[:3] for b in bc] for bc in base]
    assert th>=.5, "c5 D5 B3: the gutter landing must stay a solid slab"
    slab(L+" bonnet gutter landing",top,base,"fixed","green",.06)
    A=[2*pi*i/24 for i in range(24)]; ring=[(-46.5+1.9*cos(a),s*16.8+1.9*sin(a)) for a in A]
    zr=min(land(x,y) for x,y in ring)-.35   # the collar's underside and the tower top follow the lowered bonnet's landing
    tw=tube(L+" strut tower",[(-46.5,s*16.8,15.7),(-46.5,s*16.8,zr+.1)],2.58,c="green",n=24)
    # c5 D5a A: the tower's outboard side is flattened at |y| 18.80, 0.05 inside the front liner's outer face, so it no longer
    # shows in the front arch above the tyre (it reached |y| 19.38)
    # (the clamp itself is applied in c5_post_bake, on the bevelled stock, so the vertices inside it stay c4's)
    rings(L+" strut top landing",[[(x,y,zr) for x,y in ring],[(x,y,land(x,y)) for x,y in ring]],"fixed","silver",.04)
ys=seq(-24.6,24.6,99)   # fine enough that its chords follow the surface the lifted nose curves, under the rails' front ends
xc=lambda y,d: max(-65.6,xface(y)+.35)+d   # follows the lamp face where the swept nose comes back behind x -65.6
# Behind the headlamps the wall rises 0.62 and runs 0.7 thicker (stopping 0.4 ahead of the first rib): its top stands 0.42 under
# the bonnet skin, so the 1 mm slit above the old wall, through which the engine's intake runners showed, is closed.
# The last column always steps 0.15 beyond the third, so no two columns coincide where the extra height and depth fade out.
BAF=lambda y: 1-ease((abs(y)-18.5)/2.5)
slab("Radiator crossmember landing",[[(xc(y,d(y)),y,land(xc(y,d(y)),y)+.62*BAF(y)) for y in ys] for d in (lambda y:0,lambda y:.6,lambda y:1.2,lambda y:1.35+.55*BAF(y))],
     [[(xc(y,d(y)),y,17.5) for y in ys] for d in (lambda y:0,lambda y:.6,lambda y:1.2,lambda y:1.35+.55*BAF(y))],"fixed","black",.08)
_OLD31[0]=0
xs=seq(-54,-39,8); ys=seq(-3.5,3.5,5)
slab("Intake plenum landing",[[(x,y,land(x,y)) for y in ys] for x in xs],[[(x,y,19.8) for y in ys] for x in xs],"fixed","silver",.25)
# One lid face from corner to corner. Between the outer lamp units (|y| < LS) it runs down to the bumper; outboard of them
# only a foot above the lamps remains, so the lid wraps the unit's top corner as the photographed lid does and the lid
# and body part at the unit's inner end, never through a lamp. The 0.15 between the last two columns slants the lid's edge by 1 degree.
LS=17.65   # R5 (c6): the lid's edge is the lamp split, at 18.0 finished
LENS_UP=.20/1.02002-.08   # R5: lens face 0.20 finished proud of its host (0.08 seat + this)
LID_FOOT=19.36/1.02002   # R3: the lid's foot, level with the lamps' foot
LS_FIXED=18.05   # R5: 0.40 finished running gap beyond the lid's edge
#  # the outer unit starts .55 beyond the lid's edge at the foot and .41 at the top of its 1 degree lean
IZ=(LZ[0],LZ[0]+2.0,23.6,(26.8 if C30_TAIL else 26.5)/1.02002)   # c30: the inner lens top level with the outer (26.8 finished)   # R5: the inner red's top at 26.5 finished   # the inner unit's two red bands: flush with the lamp foot, and .7 below its top (straight rear photograph)
# c6 Item 3: the boot lid is ONE slab from its front edge over the deck, round the tail roll and down the tail face (the
# skin and tail panel were two slabs fused by a boolean, which left a 0.03 notch at their shared station). Each of its
# 25 rows runs deck -> face:
#   A  c5's deck samples, to c5's roll's upper tangent (rxc5), with c5's base: unchanged;
#   B  the corner: LID_SAG_N deck samples over the sag (rsag) on to this roll's upper tangent, the roll (LID_ROLL_N steps on the deck side by x,
#      LID_ROLL_N-1 on the face side by z, about 0.045 apart), and 3 face samples down to c5's lower tangent (rzc5);
#   C  c5's face samples below rzc5, with c5's base: unchanged, so the lamp hosts do not move.
# In B the base is a quarter ellipse from A's last base point to C's first: the 1.2 stock round a 0.69 roll would fold
# as a normal offset. The inner rows move from
# the deck's rail-edge spacing to the face's column spacing over B's deck samples; the edge rows keep lid_hw.
LID_ROLL_N,LID_SAG_N=12,10
def lid_fx(z,y):
    # X1: on the roll the face is the skin's own surface z = boot_top - rdrop, solved for x; below it the leaning face
    g=lambda x: boot_top(x,y)-rdrop(x,y)
    lo,hi=rxc(y),rxc(y)+RR
    if z<=rzc(y) or z<g(hi): return rxz(y,min(z,rzc(y)))-rpull(y,z)
    if z>=g(lo): return lo
    for _ in range(40):
        m=(lo+hi)/2
        if g(m)>z: lo=m
        else: hi=m
    return (lo+hi)/2
def boot_lid(name,ys,foot):
    top,base=[],[]
    for j in range(25):     # edge rows at the lid edge, 23 inner rows across the rail outer edges (on the deck)
        e=j in (0,24); u=(-1 if j==0 else 1) if e else -1+2*(j-1)/22
        yf=(lambda x,u=u:u*lid_hw(x)) if e else (lambda x,u=u:u*lid_rs(x))
        yc=ys[j]; f=foot(yc); ye=yf(80)
        # A: the deck
        T=[];Bs=[]
        for x in jx(50.4,rxc5(ye),8,16):
            y=yf(x); T.append((x,y,boot_top(x,y)-rdrop(x,y)))
            bx=x+.75*(1-ease((x-50.4)/2)); Bs.append((bx,yf(bx),boot_top(bx,yf(bx))-rdrop(x,y)-1-.2*ease((x-51.15)/3)))
        x0,y0=T[-1][0],T[-1][1]
        # B: the corner
        TB=[]
        for i in range(1,LID_SAG_N+1):
            x=x0+(rxc(yc)-x0)*i/LID_SAG_N; y=yf(x) if e else y0+(yc-y0)*ease(i/LID_SAG_N)
            TB.append((x,y,boot_top(x,y)-rdrop(x,y)))
        for k in range(1,LID_ROLL_N+1):
            x=rxc(yc)+RR*sin(pi/4*k/LID_ROLL_N); TB.append((x,yc,boot_top(x,yc)-rdrop(x,yc)))
        zt=TB[-1][2]; zc=rzc(yc); pe=math.asin(max(0,min(1,(zt-zc)/RR)))
        for k in range(1,LID_ROLL_N):
            z=zc+RR*sin(pe*(LID_ROLL_N-k)/LID_ROLL_N); TB.append((lid_fx(z,yc),yc,z))
        for i in (0,1,2):
            z=zc-(zc-rzc5(yc))*i/3; TB.append((lid_fx(z,yc),yc,z))
        # C: the face; R3: the foot is chamfered 45 degrees, inner side higher, so the lid prints without a flat overhang
        zb=lambda z: z if z>=f+3.0 else f+1.25+(z-f)*(3.0-1.25)/3.0
        zs=list(reversed(seq(min(f,rzc5(yc)-.05),rzc5(yc),4)))
        TC=[(lid_fx(z,yc),yc,z) for z in zs]; BC=[(lid_fx(zb(z),yc)-1.2,yc,zb(z)) for z in zs]
        # B's base: a quarter ellipse from A's last base to C's first, spaced as the skin above it
        a0,c0=Bs[-1],BC[0]; P=[T[-1]]+TB+[TC[0]]
        L=[0.0]
        for p_,q_ in zip(P,P[1:]): L.append(L[-1]+math.dist(p_,q_))
        BB=[]
        for (x,y,z),l in zip(TB,L[1:-1]):
            w=pi/2*l/L[-1]; BB.append((a0[0]+(c0[0]-a0[0])*sin(w),y,c0[2]+(a0[2]-c0[2])*cos(w)))
        top.append(T+TB+TC); base.append(Bs+BB+BC)
    o=slab(name,top,base,"boot","green",.12)
    # B0's tool radius reached only the deck (A): it came from the old skin, and the fused part's own bevel was clamped by
    # the boolean's slivers to under 0.002. Bevel weights keep the deck's: A's edges over 30 degrees, none on the corner or face.
    m=len(top[0]); nm=len(top)*m; bm=bmesh.new(); bm.from_mesh(o.data)
    bw=bm.edges.layers.float.get("bevel_weight_edge") or bm.edges.layers.float.new("bevel_weight_edge")
    # (not on the underside at A's last column: B's first base sample can lie 0.06 behind it, inside the 0.12 radius, and the
    # clamped bevel then ends 5e-5 from it, a collapsed triangle)
    for e in bm.edges:
        if all((v.index%nm)%m<len(T) for v in e.verts) and e.is_manifold and e.calc_face_angle(0)>math.radians(30) and \
                not any(v.index>=nm and (v.index%nm)%m==len(T)-1 for v in e.verts): e[bw]=1.0
    # C's rows run down the face here but ran up it in c5's tail panel: each C quad starts one corner on, so it splits on
    # c5's diagonal and the lamps hosted on the face (non-planar near the outer units) stay where they were
    c0=len(T)+len(TB)
    for f in [f for f in bm.faces if all((v.index%nm)%m>=c0 for v in f.verts)]:
        vs=[l.vert for l in f.loops]; mi,sm=f.material_index,f.smooth; bm.faces.remove(f)
        nf=bm.faces.new(vs[1:]+vs[:1]); nf.material_index,nf.smooth=mi,sm
    bm.to_mesh(o.data); bm.free(); o.modifiers["Tool radius"].limit_method="WEIGHT"
boot_lid("Boot lid tail panel",[-LID_END,-LID_END+.8,-LS-.15]+seq(-LS,LS,19)+[LS+.15,LID_END-.8,LID_END],
         lambda y: LID_FOOT if abs(y)<=LS+.01 else LZ[3]+.45)
# R3: under the lid a painted fixed strip closes the old open slot above the bumper; the lid's foot stands 0.40 above it,
# level with the lamps' foot, and a dark web 1.6 behind the face (0.40 behind the lid and its lamps) backs the running gap.
band("Tail shut strip",[(rx(y),y) for y in seq(0,LS_FIXED,24)],RB_TOP-.6,LID_FOOT-.40/1.02002,1.7,"fixed","green",C=(40,0),lean=LD,zl=18,sub=2)
for s_ in (-1,1):   # R3: a web 0.40 behind the lid's inner face backs the lid's side and lamp-top shut lines (the old open shelf at z 27.08)
    band("Lid side shut web",[(rx(y),s_*y) for y in seq(LS-.6,LID_END+(0. if C30_TAIL else .3),12)],LID_FOOT-.40/1.02002,LZ[3]+1.6,.6,"fixed","black",C=(40,0),lean=LD,zl=18,sub=2,out=-1.62/1.02002,mirror=False)
band("Tail shut web",[(rx(y),y) for y in seq(0,LS_FIXED,24)],RB_TOP-.6,LID_FOOT+.5,.6,"fixed","black",C=(40,0),lean=LD,zl=18,sub=2,out=-1.62/1.02002)
# Black tail panel across the lid between the outer units, carrying the inner units; it follows the lid face.
def pl32(y):   # c32 M6 (finished in and out): the recess over the plate, 1.30 at the centre, 0 outside |y| 10.3
    return 1.30*(1-ease5((abs(y)-8.8)/1.5))
if C32_TAIL:   # c32 M6: the bridge's top rises into a recess over the plate (dense columns, so the ease is resolved)
    if C33_CLEAN:   # c33 2.11: dense columns only over the recess (|y| < 11.3 finished), sub=2 beyond, so the end column carries no zero-area triangles
        _yb=[y for y in seq(0,LS-.1,18)]; _yd=11.3/FIN; _ys=[y for y in seq(0,_yd,int(_yd/(_yb[1]-_yb[0])*4)+1)]+[y for y in _yb if y>_yd+.05]
        band("Tail lamp bridge",[(rx(y),y) for y in _ys],LZ[0],lambda x,y: LZ[3]+pl32(y*S_BAKE)/FIN,.6,"boot","black",C=(40,0),lean=LD,zl=18,out=.12,sub=2)
    else: band("Tail lamp bridge",[(rx(y),y) for y in seq(0,LS-.1,18)],LZ[0],lambda x,y: LZ[3]+pl32(y*S_BAKE)/FIN,.6,"boot","black",C=(40,0),lean=LD,zl=18,out=.12,sub=8)
    _p=[pl32(.01*i) for i in range(1201)]
    print("C32 M6 pl32: 0 at 0 %.3f, at 8.8 %.3f, at 10.3 %.4f; C1 max|dp| %.5f, max|d2p|/h2 %.3f"%(_p[0],pl32(8.8),pl32(10.3),
          max(abs(a-b) for a,b in zip(_p,_p[1:])),max(abs(_p[i+1]-2*_p[i]+_p[i-1])/1e-4 for i in range(1,1200))))
else: band("Tail lamp bridge",[(rx(y),y) for y in seq(0,LS-.1,18)],LZ[0],LZ[3],.6,"boot","black",C=(40,0),lean=LD,zl=18,out=.12,sub=2)
PL32=1.40/FIN if C32_TAIL else 0.   # c32 M6: plate, bezels and lock up 1.40 finished
# The plate sits 1 mm lower than first drawn: in the straight rear photograph its frame top is 2.3 below the lamp tops, its foot 6.1.
# Round 15: 17.2 x 4.0 outside (the photographed plate is 4.3 times as wide as it is tall) and its face sits .5 inside the frame.
for y0,y1,z0,z1 in ((-8.6,-8.1,20.1,24.1),(8.1,8.6,20.1,24.1),
                     (-8.2,8.2,20.1,20.6),(-8.2,8.2,23.6,24.1)):
    weld_slivers(band("Rear plate bezel",[(rx(y),y) for y in seq(y0,y1,8)],z0+PL32,z1+PL32,.82,"boot","black",C=(40,0),
                      lean=LD,zl=18,mirror=False,out=.74,r=.16,sub=1))   # the frame stands .5 proud of the plate blank, so the plate sits recessed in it
band("Rear plate blank",[(rx(y),y) for y in seq(-8.1,8.1,7)],20.6+PL32,23.6+PL32,.6,"boot","silver",C=(40,0),lean=LD,zl=18,mirror=False,out=.24,sub=2)   # fills the bezel's aperture exactly (overlapping it by 0.1 left a ragged fringe where the blank's face crossed the bezel's rounded edge) and stands 0.12 off the panel behind, so no pixel of it z-fights
def badge(name,yc,zc,a,b,out,n=28):
    # A low oval relief on the tail panel: a buried base, the outline at the face, a rounded shoulder and a flat top.
    rows=[[(rxz(yc+a*k*cos(t),zc+b*k*sin(t))+o,yc+a*k*cos(t),zc+b*k*sin(t)) for t in seq(0,2*pi,n+1)[:-1]]
          for k,o in ((1,-.5),(1,0),(.92,out*.6),(.8,out))]
    return rings(name,rows,"boot","silver")
# c6 Item 0: no badges on the tail panel (the rear oval is removed; the boot lock stays)
badge("Boot lock",0,25.3+PL32,.45,.45,.3)           # the lock cylinder above the plate, level with the inner units' upper bands
for s,L in SIDES:
    xs=jx(54.6,68.0,2,10)
    slab(L+" boot lid side rail",[[(x,s*y,boot_top(x,s*y)-1.0) for y in seq(lid_rs(x)-1.3,lid_rs(x),3)] for x in xs],
         [[(x,s*y,boot_top(x,s*y)-2.0) for y in seq(lid_rs(x)-1.3,lid_rs(x),3)] for x in xs],"boot","green",.06)
    xs=jx(52.3,68.0,3,10)
    slab(L+" boot gutter landing",[[(x,s*y,boot_top(x,s*y)-2.24) for y in seq(lid_hw(x-JR)-1.8,lid_hw(x+JD)+.9,4)] for x in xs],
         [[(x,s*y,boot_top(x,s*y)-3.24) for y in seq(lid_hw(x-JR)-1.8,lid_hw(x+JD)+.9,4)] for x in xs],"fixed","green",.06)
    slab(L+" boot gutter web",[[(x,s*y,boot_top(x,s*y)-.6) for y in (lid_hw(x+JD)+.5,lid_hw(x+JD)+.9)] for x in xs],
         [[(x,s*y,boot_top(x,s*y)-3.24) for y in (lid_hw(x+JD)+.5,lid_hw(x+JD)+.9)] for x in xs],"fixed","green",.04)
    xs=seq(53.3,56.3,4); ys=seq(s*9.8,s*14.2,4)
    slab(L+" boot lid hinge riser",[[(x,y,boot_top(x,y)-.1) for y in ys] for x in xs],[[(x,y,29.0) for y in ys] for x in xs],"boot","black",.08)   # dark in the deck shut line
    if C30_TAIL:   # c30 T5 (fallback b): outboard of the lid's edge the corner rises to the deck -0.30, so the shut line no longer opens into a 4 mm notch
        def _tc_hi(P,N,face,depth):
            if abs(P.y)<LID_END+.03 or abs(P.y)>22.58+1e-6: return LZ[3]+.02   # clear of the rolled quarter's inner edge (|y| 22.61 design)
            xr=P.x-RR-.3; return boot_top(xr,P.y)-rdrop(xr,P.y)-.30/S_BAKE
        band(L+" tail corner under lid",[(xof(RP,y),s*y) for y in seq(LS_FIXED,LID_END,5)+[LID_END+.03,22.4,22.58,TCY]],RB_TOP-.5,LZ[3]+.02,3.0,
             "fixed","green",C=(40,0),lean=LD,zl=18,mirror=False,sub=2,ymin=LS_FIXED,hi_at=_tc_hi)
    else:
        band(L+" tail corner under lid",part(RP,LS_FIXED,TCY,s,5),RB_TOP-.5,LZ[3]+.02,3.0,"fixed","green",C=(40,0),lean=LD,zl=18,mirror=False,sub=2,ymin=LS_FIXED)
    # One quarter pressing from rubbing strip to boot shut. The side shoulder turns continuously
    # into the tail roll rather than leaving three intersecting skins visible above the lamp.
    # The plan corner is the same R4.6 arc as rx(), tangent to the flat tail face and to the side.
    # R1: starts on the side pressing's last station (x 57.5), so the two skins share one section and do not overlap.
    stations=[(57.5,W(57.5)),(60,W(60)),(62.5,W(62.5)),(64.7,TYS)]+\
             list(reversed(arc_plan(TXF,TYS,TR,(15,30,45,60,75,90))))+[(rx(LID_END+.54),LID_END+.54)]   # the last station stands .12 outboard of the deck strip's inner edge, so the strip keeps width and its 0.42 from the lid
    top,base=[],[]
    # R2: the shoulder tapers in above the lamps (photographed rear view); zero with zero slope at the shared x 57.5 section.
    TAPE_K,TPW_L=.25,12.5   # c6 Item 2 trial 1: the taper x0.25, its fade lengthened to x 57.5-70.0 (the pinch and its 1.82 inward step go)
    TAPE=[(z,v*TAPE_K) for z,v in [(25.98,0.0),(26.47,.255),(27.45,.627),(28.431,1.284),(29.411,1.951),(29.901,2.059),(30.392,1.971),(30.882,1.51),(31.568,.98),(32.352,.588)]]
    # c6 D3: the taper fades out aft (ease5) between these finished x, so its bell no longer kinks the sections into the corner
    TAPE_FADE=[(f+1.5017904)/1.0200238726 for f in (65.0,67.0)]
    # c6 D4: the tail-top roll sits under the lid's sagged line (rhp) aft of the 1d sections (from design x 69.6), as the lid does
    HQ_X=(69.6,71.2)
    # c6 D2: the first columns lie on the frozen rear quarter's last section, its corners on its breakpoints, and ease5 back to
    # their own section by finished x 58.5, so the two sheets' facets meet at x 57.15 (the coarse section kinks 15 degrees at z 30.9)
    SEAM_X0,SEAM_X1=[(f+1.5017904)/1.0200238726 for f in (57.08,58.5)]
    me_=bpy.data.objects[L+" rear quarter"].data; xm_=max(v.co.x for v in me_.vertices); rqs={}; nb_={}
    for e in me_.edges:   # each terminal vertex's edge forward, so the section is carried on along the quarter's own facets
        a_,b_=(me_.vertices[i].co for i in e.vertices)
        for p_,q_ in ((a_,b_),(b_,a_)):
            if p_.x>xm_-1e-5 and q_.x<xm_-1e-3 and abs(q_.y)>abs(p_.y)-.5:
                d_=p_.x-q_.x; nb_.setdefault(round(p_.z,6),[]).append(((p_.z-q_.z)/d_,(abs(p_.y)-abs(q_.y))/d_,d_))
    for v in me_.vertices:
        if v.co.x>xm_-1e-5:
            k_=round(v.co.z,6)
            if abs(v.co.y)>rqs.get(k_,(0,))[0]: rqs[k_]=(abs(v.co.y),)+min(nb_.get(k_,[(0.0,0.0,1.0)]),key=lambda t:t[2])[:2]
    rqs=sorted(rqs.items()); rq_z=[a for a,_ in rqs]; rq_y=[b[0] for _,b in rqs]; rq_s=[b[1:] for _,b in rqs]
    def rq_at(x):   # the quarter's last section carried aft to x along its facets (linear, as the facets are flat)
        d=x-xm_; return [(z+sz*d,yy+sy*d) for z,yy,(sz,sy) in zip(rq_z,rq_y,rq_s)]
    def lin(z,pts):
        if z<=pts[0][0]: return pts[0][1]
        for (a,u),(b,v) in zip(pts,pts[1:]):
            if z<=b: return u+(v-u)*(z-a)/(b-a)
        return pts[-1][1]
    def seam_match(tc,x,nx,ny,y,w):
        pts=rq_at(tc[2][0]); bz=[a for a,_ in pts]
        ks=[k for k in range(2,35) if bz[0]<=tc[k][2]<=bz[-1]]; zo={k:tc[k][2] for k in ks}; zt=dict(zo); last=-1
        for b in bz:   # each breakpoint takes the nearest later sample, if it moves under half a pitch (so the order holds)
            c=[k for k in ks if k>last]
            if not c: break
            k=min(c,key=lambda k:abs(zo[k]-b)); p=min(abs(zo[k]-zo.get(k-1,-9)),abs(zo.get(k+1,99)-zo[k]))
            if abs(zo[k]-b)<.5*p: zt[k]=b; last=k
        out=list(tc)
        for k in ks:
            xk=tc[k][0]
            for _ in range(2):   # the sample's own x (it sits nx*q forward of the station), so the carried plane is exact there
                yt=lin(zt[k],rq_at(xk)); yy=yt+(abs(tc[k][1])-yt)*w; q=(y-yy)/ny; xk=x-nx*q
            out[k]=(xk,s*yy,zt[k]+(zo[k]-zt[k])*w)
        return out
    QRB=2.2; ymaxb={}   # c6 Item 3: the inner surface's roll radius and its own R1 ratchet
    ymax={}   # R1: per row, the widest |y| met so far aft of x 60, so the side never bulges outward towards the tail
    for t in seq(0,len(stations)-1,97):
        P=path(stations,t); x,y=P; direction=(path(stations,min(t+.01,len(stations)-1))-path(stations,max(0,t-.01))).normalized()
        nx,ny=-direction.y,direction.x
        d=math.hypot(nx,ny); nx/=d; ny/=d
        if x>=TCX:   # the corner is an exact arc and the face is flat; the spline's slanted end tangent tipped the last roll .3 inboard, to .14 from the lid
            ang=math.atan2(max(0,y-TCY),x-TCX); nx,ny=cos(ang),sin(ang)
        # c6 Item 3: the skin is built round the roll radius RR; its inner surface is the same column built round QRB (c5's 2.2),
        # whose offset stays clear of the corner (1.15 stock round a 0.69 roll turned the normal offset inside out, a 180 degree
        # fold). Both share the flat side and top lines, so the crisper skin lies outside the softer one and the stock only grows.
        def col(Rq,ymax):
            side_w=1-ease((x-61+TSH)/9)
            edge_h=(ZB(x)+.35)*side_w+(rz0(y)-rhp(y)*ease5((x-HQ_X[0])/(HQ_X[1]-HQ_X[0])))*(1-side_w)
            h=shoulder_h(x)*side_w+Rq*(1-side_w)
            rad=1.86*side_w+Rq*(1-side_w)
            z0=edge_h-h
            def inset(z):
                return (W(x)-Y(x,min(z,z0)))*side_w+LD(z)*(1-side_w)
            TPW=ease5((x-57.5)/TPW_L)*ease((abs(ny)-.2)/.6)*ease((y-LID_END-.42)/2.5)*(1-ease5((x-TAPE_FADE[0])/(TAPE_FADE[1]-TAPE_FADE[0])))   # fades out before the lid's corner so the roll keeps 0.40 from it
            def tape(z): return TPW*curve(z,TAPE)
            tc,bc=[],[]
            def put(xx,yy,z,bx,by,bz):
                tc.append((xx,s*yy,z)); bc.append((bx,s*by,bz))
            def clamp(k,q):   # R1: hold |y| at or below the widest value met further forward (from x 60, side stations only)
                yy=y-ny*q
                if x>=60 and ny>.3 and k in ymax and yy>ymax[k]: q+=(yy-ymax[k])/ny
                if x>=59.5 and ny>.3: ymax[k]=min(ymax.get(k,9e9),y-ny*q)
                return q
            k=0
            # R3: the skin's foot turns in 0.50 and drops behind the bumper cover's top, so the groove above the cover is backed
            q0=clamp(k,inset(QF)+tape(QF))+.5; k+=1; put(x-nx*q0,y-ny*q0,RB_TOP-.25,x-nx*(q0+.85),y-ny*(q0+.85),RB_TOP-.25)
            q0-=.0; k+=1; put(x-nx*q0,y-ny*q0,QF-.03,x-nx*(q0+.85),y-ny*(q0+.85),QF-.03)
            for z in seq(QF,z0,14)[:-1]:
                q=clamp(k,inset(z)+tape(z)); k+=1; put(x-nx*q,y-ny*q,z,x-nx*(q+1.25),y-ny*(q+1.25),z)
            for a in seq(0,pi/2,20):
                z=z0+h*sin(a); q=clamp(k,inset(z0)+rad*(1-cos(a))+tape(z)); k+=1
                xx,yy=x-nx*q,y-ny*q
                put(xx,yy,z,xx-1.15*nx*cos(a),yy-1.15*ny*cos(a),z-1.15*sin(a))
            inner=lid_hw(xx+JD)+.42
            for f in seq(0,1,9)[1:]:
                by=yy+(inner-yy)*f; bz=edge_h+(boot_top(xx,by)-rdrop(xx,by)-edge_h)*f
                put(xx,by,bz,xx,by,bz-1.15)
            return tc,bc
        tc,_=col(RR,ymax); _,bc=col(QRB,ymaxb)
        w_=ease5((x-SEAM_X0)/(SEAM_X1-SEAM_X0))
        if w_<1: tc=seam_match(tc,x,nx,ny,y,w_)
        top.append(tc); base.append(bc)
    q_=weld_slivers(slab(L+" rolled rear quarter",top,base,"fixed","green",.06),.004)   # the tight plan-corner roll pinches its skin into ~2 micron slivers
    q_.modifiers.remove(q_.modifiers["Tool radius"])   # c6 Item 3: B0's 0.06 tool radius here was clamped to nothing (its evaluated mesh had fewer triangles than its raw one); keep that
    # (its hardened normals went with it: the post-bake sharp pass below shades its edges over 30 degrees sharp)


# Seat the coloured tiers on the actual exterior of their moving/fixed parent.
# Keep the boot split at constant y so the two lamp groups retain their running gap.
lamp_hosts={"boot":surface_tree(bpy.data.objects["Boot lid tail panel"])}
def rcorner(dist,r): return r-sqrt(max(0,r*r-max(0,r-dist)**2))   # how far a lamp's edge drops at `dist` from its end
def lamp_plan(group,near,far):
    # Samples (x, y, outward normal, on the corner) along a lamp's outer face, about 0.17 mm apart, from the lid's shut line.
    # The boot group runs straight up the flat face in y. The fixed group follows the face, then the R4.6 corner arc, then
    # runs `far` mm back along the quarter's side at y = TYS, so the lens wraps round the corner as on the real car.
    def face(y):
        d=(rx(y+.01)-rx(y-.01))/.02; k=1/sqrt(1+d*d); return (rx(y),y,k,-d*k,False)
    if group=="boot": return [face(y) for y in seq(near,far,54)]
    return ([face(y) for y in seq(near,TCY,19)[:-1]]+
            [(TCX+TR*cos(a),TCY+TR*sin(a),cos(a),sin(a),True) for a in seq(0,pi/2,43)]+
            [(x,TYS,0.,1.,True) for x in seq(TCX,TCX-far,15)[1:]])
def closed_lamp_station(l,total,z,raw):
    # One line across both colour breaks. Move the side end in X on the
    # existing plan; beyond the straight wrap it must walk round the arc.
    # Keep the flat inboard jamb and rounded last 1.3 mm in native spacing.
    flat=TCY-LS_FIXED
    if l<=flat:return raw
    # 3.1 -> 4.0 finished mm over the measured band; one continuous tangent.
    h=max(0.,min(1.,(z-19.58)/(24.35-19.58)))
    # Ease the slope to zero at both clamps, without bending the central
    # station line back toward the old wrap or notching it at a colour break.
    e=min(h,1-h)
    if e<.12:
        u=e/.12; e=.12*u*u*(2-u)
        h=e if h<.5 else 1-e
    dx=(3.08+.90*h)/1.02002
    dl=dx if dx<=LAMP_WRAP else LAMP_WRAP+TR*math.asin((dx-LAMP_WRAP)/TR)
    u=min(1.,(l-flat)/(total-flat-1.3))
    arc=l-flat-dl*u
    a=min(pi/2,arc/TR); run=max(0.,arc-pi*TR/2)
    return TCX+TR*cos(a)-run,TCY+TR*sin(a),cos(a),sin(a),True
# c6 T10: the two hosts are kept apart and chosen by one rule on both sides (see host_nearest): in one tree the nearest
# point at the arc's start (y 22.7) fell on the rolled quarter's end cap on one side and its face on the other
def host_nearest(hosts,nominal,nx,ny,s):
    pn=Vector((nx,s*ny,0)); best=None
    for h in hosts:   # the tail corner first: it keeps a tie within 1e-4
        p_,n_,i_,d_=h.find_nearest(nominal)
        if p_ is None: continue
        if abs(n_.z)<.7 and abs(Vector((n_.x,n_.y,0)).normalized().dot(pn))<.3: continue   # an end cap across the plan
        if best is None or d_<best[3]-1e-4: best=(p_,n_,h,d_)
    if best is None:
        best=min(((h,)+tuple(h.find_nearest(nominal)) for h in hosts),key=lambda t:t[4] if t[1] is not None else 9e9)
        best=(best[1],best[2],best[0],best[4])
    return best
# c30 2A-1: framed lamp units. Smoke ribs (0.45 wide, 0.15 proud, 0.90 pitch) are part of the smoked lens; the satin frame
# (0.45 bars, 0.20 proud of the lens, top edge 27.25 finished) and the two dividers (0.15 proud) lie 0.03 off the lens face or,
# above the lens, 0.03 off its host, so they touch nothing. The top rib stands 0.05 low so it clears the upper divider.
C30_RIBS=[(c-.225)/S_BAKE for c in (22.6,23.5,24.35)]; C30_RW,C30_RP=.45/S_BAKE,.15/S_BAKE
def c30_rib(z):
    for a in C30_RIBS:
        if a-.02<=z<=a+C30_RW+.02: return C30_RP*min(1.,(z-a+.02)/.02,(a+C30_RW+.02-z)/.02)
    return 0.
def c30_rib_zs(lo,hi):
    zs=set(seq(lo,hi,7))
    for a in C30_RIBS: zs|={a-.02,a,a+C30_RW,a+C30_RW+.02}
    return sorted(z for z in zs if lo<=z<=hi)
C30_TOP=27.25/S_BAKE; C30_W,C30_FP,C30_DP=.45/S_BAKE,.20/S_BAKE,.15/S_BAKE
C30_DIV=[(z/S_BAKE,z/S_BAKE+C30_W) for z in (24.6,21.75)]
def c30_lamp_trims(L,s,group,near,far,tree,ulift):
    def face(raw,l,total,z,first,last):   # the lens face exactly as the tier loop builds it (lens point, section normal, host point)
        px,y,nx,ny,corner=closed_lamp_station(l,total,z,raw) if shell_only and group=="fixed" else raw
        u=(z-LZ[0])/(LZ[3]-LZ[0]); p=.21+.13*4*u*(1-u)-LD(z)
        nominal=Vector((px+nx*p,s*(y+ny*p),z))
        if group=="boot": point,normal,_,_=tree.find_nearest(nominal)
        else: point,normal,_,_=host_nearest(tree,nominal,nx,ny,s)
        if normal.dot(Vector((1,s,0)))<0: normal=-normal
        sn=Vector((normal.x,0,normal.z)); sn=Vector((1,0,0)) if sn.length<.15 else sn.normalized()
        if sn.x<0: sn=-sn
        if corner: sn=normal.normalized()
        hp=Vector((point.x,s*y if first or (group=="boot" and last) else point.y,point.z))
        return hp+sn*(.08+ulift*(1-ease((abs(ny)-.15)/.35))),sn,hp
    def bar(plan,z0,z1,proud,ext=False,js=None):
        length=[0.]
        for a,b in zip(plan,plan[1:]): length.append(length[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
        n=len(plan); top,base=[],[]
        for j in (range(n) if js is None else js(length)):
            tc,bc=[],[]
            for z in seq(z0,z1,3):
                if ext:   # above the lens: carried up the leaning face from the lens top, its base 0.03 off the host
                    zr=LZ[3]-.01; lf,sn,hp=face(plan[j],length[j],length[-1],zr,j==0,j==n-1); d=Vector((-(LD(z)-LD(zr)),0,z-zr))
                    bc.append(tuple(hp+d+sn*.03)); tc.append(tuple(lf+d+sn*proud))
                else:
                    lf,sn,hp=face(plan[j],length[j],length[-1],z,j==0,j==n-1)
                    bc.append(tuple(lf+sn*.03)); tc.append(tuple(lf+sn*proud))
            top.append(tc); base.append(bc)
        return top,base
    ends=lambda length: [j for j,l in enumerate(length) if l<=C30_W+1e-6]
    ende=lambda length: [j for j,l in enumerate(length) if l>=length[-1]-C30_W-1e-6]
    mids=lambda length: [j for j,l in enumerate(length) if C30_W+.03<l<length[-1]-C30_W-.03]   # dividers stop 0.03 short of the end members
    plan=lamp_plan(group,near,far)
    tplan=lamp_plan("boot",(10.3/FIN if C32_TAIL else .01),far) if group=="boot" else plan   # the inner frame's top line runs on across the plate panel to the centre; c32 M6: it stops at the plate recess's edge
    ztop=LZ[3] if group=="fixed" else IZ[3]
    grids=[bar(tplan,LZ[3]+.03,C30_TOP,C30_FP,ext=True),bar(plan,LZ[0],LZ[0]+C30_W,C30_FP),
           bar(plan,LZ[0],ztop,C30_FP,js=ends),bar(plan,LZ[0],ztop,C30_FP,js=ende)]
    trim="black" if C30_TIDY else "silver"   # owner: the photographed units are framed dark, not in a bright cage
    weld_slivers(slab_grids(L+" tail lamp frame",grids,group,trim,.03))
    if group=="fixed":
        for z0,z1 in C30_DIV: weld_slivers(slab_grids(L+" tail lamp divider",[bar(plan,z0,z1,C30_DP,js=mids)],group,trim,.03))
    print("c30 lamp frame",L,group,"stations",len(plan),"top bar z %.3f-%.3f finished"%((LZ[3]+.03)*S_BAKE,C30_TOP*S_BAKE))
for s,L in SIDES:
    lamp_hosts[(s,L)]=(surface_tree(bpy.data.objects[L+" tail corner under lid"]),
                       surface_tree(bpy.data.objects[L+" rolled rear quarter"]))
for s,L in SIDES:
    for group,near,far,host_key,tiers in (
            # inner unit on the lid: two red bands on the black panel, raised .12 so they stand clear of the panel's own .12
            ("boot",10.8/1.02002,LS-.03,"boot",   # R5: inner end at |y| 10.8 finished; outer end at the lid edge
            (("upper optic","red",IZ[2],IZ[3],.12),("lower optic","red",IZ[0],IZ[1],.12))),
            # R5: the outer unit is one tiered lens face standing 0.20 proud of the quarter it is sunk 1.0 into
            ("fixed",LS_FIXED,LAMP_WRAP,(s,L),(("upper optic","red",LZ[2],LZ[3],LENS_UP),("smoked lamp lens","black",LZ[1],LZ[2],LENS_UP),
                                              ("lower optic","red",LZ[0],LZ[1],LENS_UP)))):
        tree=lamp_hosts[host_key]; plan=lamp_plan(group,near,far); length=[0.]
        for a,b in zip(plan,plan[1:]): length.append(length[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
        max_offset=0; max_seat_error=0
        for name,c,z0,z1,lift in tiers:
            top,base=[],[]
            for j,(raw,l) in enumerate(zip(plan,length)):
                drop_lo=max(rcorner(l,.52),rcorner(length[-1]-l,1.0 if group=="fixed" else .52))
                # no drop at the split between the two lamp groups (one clean step in the shut line); the outer top corner follows the R4.6 body corner
                drop_hi=max(0 if group=="fixed" else rcorner(l,.52), 0 if group=="boot" else rcorner(length[-1]-l,1.2))
                lo=z0+(drop_lo if z0==LZ[0] else 0); hi=z1-(drop_hi if z1==LZ[3] else 0)
                tc,bc=[],[]
                rib=C30_TAIL and not C32_TAIL and name=="smoked lamp lens"   # c32 M5: the smoked tier runs smooth
                for z in (c30_rib_zs(lo,hi) if rib else seq(lo,hi,7)):
                    px,y,nx,ny,corner=closed_lamp_station(l,length[-1],z,raw) if shell_only and group=="fixed" else raw
                    u=(z-LZ[0])/(LZ[3]-LZ[0])
                    p=.21+.13*4*u*(1-u)-LD(z)
                    nominal=Vector((px+nx*p,s*(y+ny*p),z))
                    if group=="boot": host=tree; point,normal,_,_=tree.find_nearest(nominal)
                    else: point,normal,host,_=host_nearest(tree,nominal,nx,ny,s)
                    if point is None:
                        raise RuntimeError(f"No parent surface under {L} {name} at y={s*y:.3f}, z={z:.3f}")
                    if normal.dot(Vector((1,s,0)))<0: normal=-normal
                    section_normal=Vector((normal.x,0,normal.z))
                    if section_normal.length<.15: section_normal=Vector((1,0,0))
                    else: section_normal.normalize()
                    if section_normal.x<0: section_normal=-section_normal   # the seam between two hosts has caps facing the wrong way
                    if corner: section_normal=normal.normalized()   # round the corner: the lens keeps its depth
                    max_offset=max(max_offset,(point-nominal).length)
                    y_point=s*y if j==0 or (group=="boot" and j==len(plan)-1) else point.y
                    top_point=Vector((point.x+section_normal.x*.08,y_point+section_normal.y*.08,
                                      point.z+section_normal.z*.08))
                    seat_error=host.find_nearest(top_point)[3]
                    max_seat_error=max(max_seat_error,seat_error)
                    if seat_error>.20:
                        raise RuntimeError(f"{L} {group} {name} misses its parent by {seat_error:.3f} mm")
                    # R1: the 0.20 proud face is for the tail; on the side wrap the lens stays at its 0.08 seat, so it does not stand out of the quarter's taper aft of x 60
                    tc.append(tuple(top_point+section_normal*(lift*(1-ease((abs(ny)-.15)/.35))+(c30_rib(z)*ease((min(l,length[-1]-l)-C30_W-.05)/.25) if rib else 0.))))   # the ribs run out before the frame's end members
                    inward=section_normal
                    bc.append((point.x-inward.x,y_point-inward.y,point.z-inward.z))
                # where the top row meets the host's rounded top edge, the inner chain can fold back on itself
                for k in range(1,len(bc)):
                    floor=bc[k-1][2]+.6*(tc[k][2]-tc[k-1][2])
                    if bc[k][2]<floor: bc[k]=(bc[k][0],bc[k][1],floor)
                top.append(tc);base.append(bc)
            # c6 T10c: the outer tiers' radius is the 0.006 c5 realised (its 0.07 was clamped to its tightest spot, which moved
            # with every host change), so each bevel stays inside the 0.002 seat on its neighbours and its host's end cap
            weld_slivers(slab(L+" "+name,top,base,group,c,.006 if group=="fixed" else .07))
        print(f"LAMP SEAT {L} {group}: profile shift {max_offset:.3f} mm, seat error {max_seat_error:.3f} mm")
        if C30_TAIL: c30_lamp_trims(L,s,group,near,far,tree,LENS_UP if group=="fixed" else .12)

prism("Parcel shelf",[(30.5,28.3),(45.9,28.3),(46.7,25.8),(48.3,25.8),(48.3,27.0),
                      (47.0,27.0),(45.8,29.5),(30.5,29.5)],-21,21)
for y0,y1 in ((-9.4,9.4),(14.6,21),(-21,-14.6)):
    prism("Parcel shelf rear",[(48.1,25.8),(49.1,25.8),(49.8,28.3),(51.6,28.3),(51.6,29.5),
                               (49.8,29.5),(48.75,27.0),(48.1,27.0)],y0,y1)
if C34_TAIL:   # c34 M5: the rear bottom tucks 0.30 above the cover's centre bottom; beyond the flutes (|y| 14) the rear end
    # sweeps forward to x 64 at |y| 17.3, since there the cover's underside lifts to 10.6-11.5 and the floor's corners would show beneath it
    _p5=[(41.6,5.9),(49.2,8.35),(64.0,8.75),(70.6,9.35),(70.6,10.2),(41.6,10.2)]; _p5o=[(41.6,5.9),(49.2,8.35),(62.0,8.73),(64.0,8.75),(64.0,10.2),(41.6,10.2)]
    rings("Boot floor",[[(x,y,z) for x,z in p] for p,y in ((_p5o,-17.3),(_p5,-14.0),(_p5,14.0),(_p5o,17.3))],"fixed","black",.15)
else: prism("Boot floor",
      [(41.6,5.9),(49.2,8.35),(64.0,8.70),(68.3,9.60),(68.3,10.2),(41.6,10.2)] if C33_CLEAN and C33_FLOOR else [(41.6,5.9),(49.2,8.35),(70.6,8.95),(70.6,10.2),(41.6,10.2)],-17.3,17.3)   # c33 2.12: the rear edge behind the closers, 0.55 above the cover's bottom
bx("Rear seat bulkhead",40.5,42,-17.4,17.4,4.6,28.5)
prism("Tail panel inner",[(69.8,8.95),(71.5,8.95),(72.65,10.8),(73.3,RB_TOP-.05),(72.1,RB_TOP-.05),(71.35,11.0)],-16.3,16.3)
# beyond |y| 16.3 the cover's underside lifts, so only the part of the panel above its lifted lower edge continues to the corners.
# Each corner reaches 0.1 mm into the centre panel, so the two solids overlap instead of meeting exactly along one edge.
for y0,y1 in ((-20,-16.2),(16.2,20)):
    prism("Tail panel inner corner",[(71.35,11.0),(72.67,11.0),(73.3,RB_TOP-.05),(72.1,RB_TOP-.05)],y0,y1)

# ---------------------------------------------------------------- F. nose and tail
# Body-coloured wrap-around bumpers (early-1990s sedan): chrome strip, black intake slot and a thin black lip.
# Colour overlaps print by volume order (slice.py: green first), so every accent below wins over green.
# FBf/RBf set the bumper faces .25 further in across nose and tail only: the strips stand .45 proud there,
# while the bumper sides still meet the wings and quarters as before.
FBf=[(x+.25*(1-ease((y-16)/10)),y) for x,y in FB]
RBf=[(x-.25*(1-ease((y-16)/10)),y) for x,y in RB]
# F2 (round 16): under the indicator's outer corner the bumper's painted top climbs to the lamp's black frame (FB_TOP_GAP under
# the lens's foot) and its rounded brow tucks in further, so the corner is one faired painted plane from the bumper face to the
# lens: the notch to the recessed jamb landing behind (a ledge, a 2.7 mm hole and the wing's end wall) is gone. The climb fades
# in over |y| 21.5-24.5 (where the frame leaves the bumper's ledge) and out before the wing's front end (x -67.2 finished).
# c17 C5 (dispute ruling): outboard of the plate the bumper's brow and its rubbing strip stand back by c5 (x only; the side
# photograph's bumper and strip sit 1.4 finished further aft at |y| 15). Heights stay c16's; C17_C5=0 keeps c16's.
C17_C5=0   # c17 C5 brow roll: gate passed (0.356) but the strip jogs back beside the plate and the bumper face reads as a ledge; held for c18 with the plate, heights and lamps together
# c18 Part A (F1 + F3, dispute-c18 item 3): bumper top, bend, strip and plate drop D18 together; the brow rolls back by c5 uniformly
# across the plate span and fades over |y| 14.0-24.5, the bumper face and the strip alike; the lamp stack drops with the edge (F3).
C5_AMP=1.37 if (C17_C5 or C18_A) else 0.0
def c5_g(y): return (1-ease((abs(y)-14.0)/10.5)) if C18_A else ease((abs(y)-8.2)/2.0)*(1-ease((abs(y)-21.5)/3.0))
def c5(y,z): return C5_AMP*c5_g(y)*ease((z+D18-13.6)/1.6)
FB_TOP, FB_TUCK = 17.0-D18, .80
FB_BEND=14.58-D18
def fb_w(x,y): return ease((abs(y)-21.5)/3.0)*(1-ease((x+65.0)/.7))
def fb_top(x,y):
    if C28_FACE: return shelf28(x,y)
    w=fb_w(x,y)
    return FB_TOP if w<=0 else FB_TOP+w*max(0.0,surround_lo(x,y)+.05-FB_TOP)
# c28 M6: the bumper's top is a crisp level shelf 0.60 under the dropped lens's foot, joining 16.65 (finished) at the centre;
# no corner climb. The brow's roll becomes a parabola (finite slope at the top), so the shelf's front edge is a line, not a hump.
def shelf28(x,y):
    a=FIN*abs(y); w=ease5((a-8.5)/4.5)
    return (1-w)*16.65/FIN+w*(lamp_lo(x,y)-TIP(x)-.60/FIN)   # without the tip's rise: the shelf stays level round the corner
def bumper_brow(x,y,z):
    hi=fb_top(x,y); t=max(0,(z-FB_BEND)/(hi-FB_BEND))
    if C28_FACE: return (.98+FB_TUCK*fb_w(x,y))*t*t+c5(y,z)
    return (.98+FB_TUCK*fb_w(x,y))*(1-sqrt(max(0,1-t*t)))+c5(y,z)
def front_bumper():   # built once the lamp's frame (surround_lo) is defined, below
    if C33_FACE:   # c33 M5: below the strip's foot the face is va33 back from the face at 15.10 (rows every 0.2 for the roll)
        def fb33_in(x,y,z):
            b=bumper_brow(x,y,z)
            if z>=Z15: return b
            return b+wa33(x)*(bumper_brow(x,y,Z15)+VA(z)-b)
        _fz=[12.5+.01*i for i in range(int((Z15-12.5)/.01)+1)]
        _fw=max(fb33_in(xof(FBf,_y),_y,_z)-bumper_brow(xof(FBf,_y),_y,_z) for _y in [i*.25 for i in range(111)] for _z in _fz if _z*FIN>13)
        _fwd=min(fb33_in(xof(FBf,_y),_y,_z)-bumper_brow(xof(FBf,_y),_y,_z) for _y in [i*.25 for i in range(111)] for _z in _fz if _z*FIN>13)
        print("C33 M5 front bumper: setback added above z 13 finished max %.3f, most forward of c32 %.3f (limit -0.05)"%(_fw*FIN,_fwd*FIN))
        assert _fwd*FIN>=-.05
        band("Front bumper",FBf,12.5,fb_top,2.0,c="green",inset=fb33_in,
             zs=lambda x,y,lo,hi:[lo+(FB_BEND-lo)*i/10 for i in range(10)]+[FB_BEND]+[FB_BEND+(hi-FB_BEND)*sin(a) for a in seq(pi/24,pi/2,12)])
        return
    band("Front bumper",FBf,12.5,fb_top,2.0,c="green",inset=bumper_brow,
         zs=lambda x,y,lo,hi:([lo]+[12.5+.1*i for i in range(1,7)]+[13.2]+[13.2+(FB_BEND-13.2)*i/4 for i in range(1,4)] if C18_A else [lo,13.2])+[FB_BEND]+[FB_BEND+(hi-FB_BEND)*sin(a) for a in seq(pi/24,pi/2,12)])   # c18: rows every 0.1 under the bend, where c5 starts
for s,L in SIDES:   # the strip ends at the plate's frame, which hides it in the photographs
    band(L+" front bumper rubbing strip",[(xof(FB,8.2),s*8.2)]+[(x,s*y) for x,y in FB if y>8.2],*((lambda x,y: 14.80+strip28_dz(x,y),lambda x,y: 15.25+strip28_dz(x,y)) if C31_NOSE else (lambda x,y: 14.75+strip28_dz(x,y),lambda x,y: 15.3+strip28_dz(x,y)) if C28_FACE else (14.75-D18,15.3-D18)),.8,c="silver",out=.2,mirror=False,inset=(lambda x,y,z: c5(y,z)) if (C17_C5 or C18_A) else None,sub=12 if C18_A else 3)   # same level as the door and wing chrome; c19: plan sampled 4x finer, so the fade's curvature is not carried by 1.0-long facets
# c13 N1: the chin bar stands .25 back to 11.0, then the air dam steps CH_D back over 11.0-9.8 and falls nearly plumb (.1 per mm)
# to the lowered lip, as the side photograph's foot does. The step is 69 degrees off vertical at its steepest; it overhangs the
# recessed dam, which prints from the wheels-down orientation's bridges like c12's chin underside did.
# c14 C14-1: the step is one convex roll R1, a straight run at CH_TH from vertical and a concave roll R2 into the dam (s = CH_ZH - z):
# c13's ease5 step turned on a 0.156 radius at both corners and stood 78.7 degrees off vertical; the photo bar's roll is 74.5.
CH_D,CH_H,CH_R1,CH_R2,CH_ZH=3.2,1.5,.40,.40,11.2
def _ch_g(th): return (CH_R1+CH_R2)*(1-cos(th))+((CH_H-(CH_R1+CH_R2)*sin(th))/cos(th))*sin(th)-CH_D
_lo,_hi=1e-6,pi/2-1e-4
for _ in range(200):
    _m=(_lo+_hi)/2
    if _ch_g(_m)<0: _lo=_m
    else: _hi=_m
CH_TH=(_lo+_hi)/2; CH_S1=CH_R1*sin(CH_TH); CH_S2=CH_H-CH_R2*sin(CH_TH)
assert abs(math.degrees(CH_TH)-74.414)<.01 and CH_S1<CH_S2, (math.degrees(CH_TH),CH_S1,CH_S2)
def ch_step(z):
    s=CH_ZH-z
    if s<=0: return 0
    if s<=CH_S1: return CH_R1-sqrt(CH_R1*CH_R1-s*s)
    if s<=CH_S2: return CH_R1*(1-cos(CH_TH))+(s-CH_S1)*math.tan(CH_TH)
    if s<CH_H: return CH_D-(CH_R2-sqrt(max(0,CH_R2*CH_R2-(CH_H-s)**2)))
    return CH_D
assert all(abs(ch_step(z)-v)<2e-3 for z,v in ((11.2,0),(11.0,.054),(10.8,.345),(10.6,1.062),(10.4,1.779),(10.2,2.496),(10.0,3.065),(9.8,3.187),(9.7,3.2)))
def chin(x,y,z): return .25*(1-ease5((z-11.8)/1.0))+ch_step(z)+.1*max(0,CH_ZH-CH_H-z)
# The intake and fog pockets are dished PKD into the lower bumper with soft walls (.4 below, .6 above, .5 at the sides), so
# their green walls catch the light and the pockets read as recesses; the inserts lie on the dish floor, .08 proud of it.
PKD,N1_DZ=.5,2.1
C14_2=1   # c14 C14-2 (lip band, dam bottom 7.35, the fog and intake windows with it): 1 = Build A's (shipped: absolute fog witness, c14 dispute ruling), 0 = c13's
def pocket(y,z):
    a=abs(y)
    z=z+N1_DZ   # c13 N1: the pockets and their inserts drop 2.1 with the air dam
    # c14: the dishes move with their inserts' windows (intake +0.35; fog frame bottom +0.70, top +0.25)
    di,fb,ft=(.35,.70,.25) if C14_2 else (0,0,0)
    wi=ease((11.5-a)/.5)*ease((z-di-8.9)/.4)*ease((11.0-(z-di))/.6)   # the intake's
    wf=ease((a-13.8)/.5)*ease((20.2-a)/.5)*ease((z-fb-8.5)/.4)*ease(((12.5 if C31_NOSE else 12.0)-(z-ft))/.6)   # c31 N7: 0.5 taller for the taller frame   # the fog lamp's, taller: the photographed lamps are about twice as wide as high, where round 13's slits were four times
    return PKD*max(wi,wf)
def lower_in(x,y,z): return chin(x,y,z)+pocket(y,z)
if C33_FACE:   # c33 M5 va33: one convex roll from the strip's foot (15.10 finished) to the black lip (7.57), as a setback from the
    # bumper face at 15.10; the chin bar's 3.2 step and the 0.3 bumper-to-lower step go. Hermite on the ruled knots; the knot slopes
    # are taken inside the convexity bounds (plain pchip gives d2 < 0 on 8.6-10.0), so d2 keeps one sign. The fog and intake pockets
    # ride on it; the nose and the arch ends are held (faded back to c32 over plan x -62.5..-60.0 design).
    VA_K=[(7.57,2.10),(8.60,1.55),(10.00,.85),(12.50,.25),(15.10,0.0)]; VA_M=[-.55,-.52,-.475,-.11,-.075]
    def va33(zf):
        zf=min(max(zf,VA_K[0][0]),VA_K[-1][0])
        for i in range(len(VA_K)-1):
            if zf<=VA_K[i+1][0]: break
        (x0,y0),(x1,y1)=VA_K[i],VA_K[i+1]; h=x1-x0; t=(zf-x0)/h; t2,t3=t*t,t*t*t
        return (2*t3-3*t2+1)*y0+(t3-2*t2+t)*h*VA_M[i]+(-2*t3+3*t2)*y1+(t3-t2)*h*VA_M[i+1]
    Z15=15.10/FIN
    def VA(z): return va33(z*FIN)/FIN
    def wa33(x): return 1-ease5((x+62.5)/2.5)
    # the lower parts are built before the lamp (and so the shelf) exists: their reference is the brow at 15.10 under the centre
    # shelf height (16.65 finished); it differs from the bumper's own by < 0.01 and only sets the 0.3 step's top, which the bumper hides
    def brow15(x,y):
        t=(Z15-FB_BEND)/(16.65/FIN-FB_BEND); return (.98+FB_TUCK*fb_w(x,y))*t*t+c5(y,Z15)
    def lower33(x,y,z):
        w=wa33(x); o=lower_in(x,y,z)
        if w<=0: return o
        n=brow15(x,y)+VA(z)-.3+.05*ease((z-12.2)/.3)+pocket(y,z)
        return o+w*(n-o)
    _vz=[7.57+.01*i for i in range(754)]; _vv=[va33(z) for z in _vz]; _d2=[_vv[i-1]-2*_vv[i]+_vv[i+1] for i in range(1,len(_vv)-1)]
    _mono=sum(1 for a,b in zip(_vv,_vv[1:]) if b>a+1e-12); _neg=sum(1 for d in _d2 if d<-1e-12)
    print("C33 M5 va33 self-check: monotone (rises %d), d2 single sign (negative %d of %d, min %.2e /0.01mm2), va33(15.10)=%.4f, va33(7.57)=%.3f, va33(10)=%.3f"%(_mono,_neg,len(_d2),min(_d2),va33(15.10),va33(7.57),va33(10.0)))
    assert _mono==0 and _neg==0 and abs(va33(15.10))<1e-9 and abs(va33(7.57)-2.10)<1e-9
else:
    lower33=lower_in
LBP=[(xof(FBf,y),y) for y in seq(0,20.75,84)]+[(xof(FBf,21.4),21.4)]+[p for p in FBf if p[1]>22]   # dense across the pockets, then the plan's own corner
# c14 C14-1/2: the dam's bottom is LB_Z0 (the lip's top hides 0.07 behind it); rows every 0.15 to 9.6, every 0.05 over the rolls (9.6-11.3)
LB_Z0=7.35 if C14_2 else 6.6
LBZ=([round(LB_Z0+.15*i,2) for i in range(16)] if C14_2 else [6.6,6.7,6.8,6.9,7.0,7.1,7.2,7.3,7.5,7.8,8.1,8.3,8.4,8.5,8.6,8.7,8.8,8.9,9.1,9.3,9.4,9.5,9.6])+[round(9.65+.05*i,2) for i in range(34)]+[round(11.4+.2*i,1) for i in range(8)]
_k=LBZ.index(9.6)
assert LBZ[_k+1]==9.65 and LBZ[_k+34]==11.3 and LBZ[-1]==12.8 and sum(9.6-1e-9<=z<=11.3+1e-9 for z in LBZ)==35 and all(a<b for a,b in zip(LBZ,LBZ[1:])), LBZ
weld_slivers(band("Front lower bumper",LBP,LB_Z0,12.8,1.5,c="green",out=-.3,inset=lower33,sub=1,zs=lambda x,y,lo,hi:LBZ,soft=6.0))   # c14: depth 1.5 and a 6 mm soft offset, so the inset+depth offset no longer folds at the plan corner (SI 341 -> 0)
band("Front intake slot",part(FBf,0,11.15,1,46),*((7.45,8.75) if C14_2 else (9.2-N1_DZ,10.5-N1_DZ)),.6,c="black",out=-.22,inset=lower33,sub=1,nz=4)
# One rolled lip, fused to the chin: its face continues the chin's curve (.06 proud of the green face, so the colour change is a clean
# line) and rolls under on a quarter circle of up to LIPR, which also leaves the underside no flat ledge at its front edge.
# At the corners the lip rises towards the wheel arch, as the photographed valance does.
# F4 (round 16): the lip hangs to 6.5 finished (6.37 design) across the nose and round the corner to |y| 25.5, as the side photograph
# shows, and kicks up to its old 8.0 at the corner only over the plan's last 0.8 before the arch (finished x -62 to -61).
# c13 N1: the lip hangs to 5.49 across the nose (1.18 tall) and kicks up to the c12 8.0/8.6 at the arch over the plan's last 1.6.
# c14 C14-2: the band's top is LIP_HI (the photo's dam-to-lip line); C14-3: no kick-up, the lip runs at full height to the plan's end
# and stops square with the lower bumper there.
LIPZ,LIPR=5.49,.5
LIP_HI=7.42 if C14_2 else LIPZ+1.18   # held at C14-2: c13's 1.18 band
def lip_lo(x,y): return LIPZ
def lip_hi(x,y): return LIP_HI
def lip_r(x,y): return min(LIPR,lip_hi(x,y)-lip_lo(x,y)-.2)
assert all(lip_r(x,0)>.35 for x in seq(-63,-58,101))
_lip_end=S_BAKE*max(p[0] for p in FBf)+X_BAKE
assert -58.41-_lip_end>=2.5, ("C14-3 tyre clearance", _lip_end)
print("C14-3 lip end x %.3f finished, tyre clearance %.3f"%(_lip_end,-58.41-_lip_end))
def lip_in(x,y,z):
    z0=lip_lo(x,y); R=lip_r(x,y); t=(z0+R-z)/R
    return chin(x,y,z)+.24+(R*(1-sqrt(max(0,1-t*t))) if t>0 else 0)
if C33_FACE:   # c33 M5: the lip keeps its z and moves in x to meet va33(7.57), still 0.06 proud of the lower bumper's face
    _lip_in32=lip_in
    def lip_in(x,y,z):
        o=_lip_in32(x,y,z); w=wa33(x)
        if w<=0: return o
        R=lip_r(x,y); t=(lip_lo(x,y)+R-z)/R
        n=brow15(x,y)+VA(LIP_HI)-.06+(R*(1-sqrt(max(0,1-t*t))) if t>0 else 0)
        return o+w*(n-o)
def lip_rows(x,y,lo,hi):
    Z=[lo+lip_r(x,y)*(1-cos(a)) for a in seq(0,pi/2,9)]+[hi]; assert all(a<b for a,b in zip(Z,Z[1:])), Z; return Z
weld_slivers(band("Front spoiler lip",FBf,lip_lo,lip_hi,2.0,r=.2,inset=lip_in,zs=lip_rows))
PX=NX(-74.7)+74.7   # the plate keeps its 0.3 stand-off from the compressed bumper
bx("Plate mounting pad",-74.64+PX,-73.25+PX,-8.45,8.45,11.7-D18,15.1-D18)
# c18 F1: where the brow rolls back (c5 > 0) the plate's back runs aft to the bumper's face + .05, a solid mount with no slot behind it
def plate_face_x(y,z): x=xof(FBf,y); return x+bumper_brow(x,y,z)
def plate_depth(x0):
    if not C18_A: return .8
    return lambda x,y,z: .8 if c5(y,z)<=0 else max(.8,plate_face_x(y,z)+.05-x0)
PLATE_NZ=dict(nz=41) if C18_A else {}
band("Front plate blank",[(-75+PX,y) for y in seq(-8.2,8.2,5)],11.9-D18,14.9-D18,plate_depth(-75+PX),c="silver",mirror=False,sub=1,**PLATE_NZ)  # top of the plate flush with the strip (1991 photo); the blank stands .15 proud of its black border
_PF33=.45/FIN if C33_FACE else .4   # c33 M8: an even 0.45 black border all round the held blank (c32: 0.41)
band("Front plate frame",[(-75+PX+.15,y) for y in seq(-8.2-_PF33,8.2+_PF33,5)],11.9-_PF33-D18,14.9+_PF33-D18,plate_depth(-75+PX+.15),c="black",mirror=False,sub=1,**PLATE_NZ)   # 17.2 x 3.8 outside: the photographed plate is 4.3-4.5 times as wide as it is tall
# Early-1990s sedan nose (reference photographs): one lamp unit per side runs right up under the bonnet's thin
# leading edge, and between the lamps that same edge runs level over a low black grille: the lip and the beak are one surface.
YN=GY+1.05   # the fixed nose panel steps back from under the flank inboard of this
# The grille is a recess: the black pocket sits 0.8 behind the lamps' plan with two bars 0.459 proud of it (photo-front, back-projected:
# a top rail at 19.30-19.50 and a mid bar at 18.04-18.21; the member closing row 2 is the body-colour bumper top, not a bar, and the
# 0.05-0.07 photo dividers are below the print floor); the green floor behind it drops a further 0.1.
if C28_FACE:   # c28 M5 grille28: two black openings (19.15-18.10 and 17.65 to the bumper's 16.65, finished) between a black top bar
    # and one slat, each with a 45 degree up-facing chamfer on its top (the photographs' lit edges); the black pocket stands 1.5
    # behind the slat's face, so the openings read near-black. The green landing only backs the top bar. Depths are clamped
    # 0.10 short of the radiator core's front (frozen), so no new pair opens.
    XL28=(-68.63-.10-X_BAKE)/S_BAKE
    _dl28=[]
    def _dep28(D):
        def f(x,y,z):
            d=min(D,XL28-x); _dl28.append((d,z*FIN,y)); return max(.12,d)
        return f
    band("Nose panel landing",[(xof(LP,y),y) for y in seq(-GY,GY,7)],19.10/FIN,GT,2.0,c="green",lean=NOSE_LD,zl=16.8,mirror=False,out=GRILLE_BACK-.1)
    if C33_FACE:   # c33 M4 gr33: three openings (16.65-17.18, 17.63-18.17, 18.62-19.15) between two 0.45 black bars with 45 x 0.20
        # chamfered upper front edges; the black floor 0.60 behind the bar faces; the top bar held; a 0.45 black frame 0.30 proud on the
        # aperture's sides, over the grille's ends. New parts stop 0.03 short of the floor and the bars, so no new pair opens.
        band("Grille",[(xof(LP,y),y) for y in seq(-GY,GY,7)],16.68/FIN,19.12/FIN,_dep28(.6),lean=NOSE_LD,zl=18.2,mirror=False,out=GRILLE_OUT+.4-.60/FIN,sub=2)   # 0.03 off the bumper's shelf and the held top bar
        _gb=[]
        for z0,z1,ch,D,yh in ((17.18,17.63,.20,.57,GY+.1),(19.15,19.55,.20,1.2,GY+.1),(18.17,18.62,.20,.57,7.70)):   # the new bar ends behind the frame post, short of the lamp surround   # `Grille bar`, `Grille bar.001` (held), `Grille bar.002`
            z0,z1,ch=z0/FIN,z1/FIN,ch/FIN; D=D if D>1 else D/FIN
            _gb.append(band("Grille bar",[(xof(LP,y),y) for y in seq(-yh,yh,7)],z0,z1,_dep28(D) if D>1 else (lambda x,y,z,D=D,z1=z1,ch=ch: D-max(0.0,z-(z1-ch))),c="black",lean=NOSE_LD,zl=18.2,mirror=False,out=GRILLE_OUT+.4,sub=2,
                 inset=lambda x,y,z,z1=z1,ch=ch: max(0.0,z-(z1-ch)),zs=lambda x,y,lo,hi,ch=ch: [lo,lo+(hi-ch-lo)/2,hi-ch,hi]))
        assert [o.name for o in _gb]==["Grille bar","Grille bar.001","Grille bar.002"], [o.name for o in _gb]
        _fr=[]
        for sg in (-1,1):
            _fr.append(band("Grille frame",[(xof(LP,y),sg*y) for y in seq(GY-.45/FIN,GY,4)],16.68/FIN,19.15/FIN,(.30-.03)/FIN,c="black",lean=NOSE_LD,zl=18.2,mirror=False,out=GRILLE_OUT+.4+.30/FIN,sub=2,r=.06))
        groups["fixed"][:]=[(o,c) for o,c in groups["fixed"] if o!=_fr[1]]
        with bpy.context.temp_override(active_object=_fr[0],object=_fr[0],selected_objects=_fr,selected_editable_objects=_fr): bpy.ops.object.join()
        _fr=_fr[:1]; assert _fr[0].name=="Grille frame" and "Grille frame.001" not in bpy.data.objects
        _gz=[(17.18-16.65),(18.17-17.63),(19.15-18.62)]; _gbw=[17.63-17.18,18.62-18.17]
        print("C33 M4 gr33 self-check: openings %s (0.53 +-0.03), bars %s (0.45 +-0.01), floor 0.60 behind the bar faces, chamfer 0.20, frame 0.45 wide x 0.30 proud, over the grille ends by 0.45, top bar held"%(["%.2f"%v for v in _gz],["%.2f"%v for v in _gbw]))
        assert all(abs(v-.53)<=.03 for v in _gz) and all(abs(v-.45)<=.01 for v in _gbw)
    else:
      band("Grille",[(xof(LP,y),y) for y in seq(-GY,GY,7)],16.65/FIN,19.15/FIN,_dep28(.6),lean=NOSE_LD,zl=18.2,mirror=False,out=GRILLE_OUT+.4-1.5,sub=2)
      for z0,z1,ch,D in ((17.65,18.10,.15,1.6),(19.15,19.55,.20,1.2)):   # slat first (`Grille bar`), then the top bar (`Grille bar.001`)
        z0,z1,ch=z0/FIN,z1/FIN,ch/FIN
        band("Grille bar",[(xof(LP,y),y) for y in seq(-GY-.1,GY+.1,7)],z0,z1,_dep28(D),c="black",lean=NOSE_LD,zl=18.2,mirror=False,out=GRILLE_OUT+.4,sub=2,
             inset=lambda x,y,z,z1=z1,ch=ch: max(0.0,z-(z1-ch)),zs=lambda x,y,lo,hi,ch=ch: [lo,lo+(hi-ch-lo)/2,hi-ch,hi])
    print("c28 grille28: depth clamp to the radiator core, min unclamped depth %.3f design at z %.2f |y| %.2f (%d samples)"%(min(_dl28)+(len(_dl28),)))
else:
    band("Nose panel landing",[(xof(LP,y),y) for y in seq(-GY,GY,7)],16.8-D18,GT,2.0,c="green",lean=NOSE_LD,zl=16.8,mirror=False,out=GRILLE_BACK-.1)
    band("Grille",[(xof(LP,y),y) for y in seq(-GY,GY,7)],17.0-D18,GT-.1,.6,lean=NOSE_LD,zl=18.2,mirror=False,out=GRILLE_BACK,sub=2)
    for z0,z1 in ((17.534,18.004),(GT-.1-.4706,GT-.1)):   # mid first (`Grille bar`), then top (`Grille bar.001`): finished 17.885-18.364 and 19.124-19.605, openings 0.76 / 0.545
        band("Grille bar",[(xof(LP,y),y) for y in seq(-GY-.1,GY+.1,7)],z0,z1,1.2,c="green",lean=NOSE_LD,zl=18.2,mirror=False,out=GRILLE_OUT+.2,sub=2,nz=2)
def clear(x,y,g):   # the vertical gap that leaves `g` square to the lip where the leading edge climbs over the lamp
    a=abs(y); s=(edge_top(x,a+.08)-edge_top(x,a-.08))/.16
    return g*sqrt(1+s*s)
LDROP=lambda y: L_DROP*ease((abs(y)-19.0)/8.0)   # the lamp's top edge falls toward its outer end, as the cat-eye outline in the photographs does, and stays down to the tip: letting the drop end lifted the top by L_DROP just before it (an "ear")
# c13 N2: N2_RET=1 moves the indicator's return aft (XC, TIP_X0, EXT); 0 keeps c12's.
# c14 C14-4: the return's end face leans: finished x_end(z) = -64.03 + 0.72 ease5((20.45 - z)/1.05), so the lens, its top landing,
# its surround and chin end on one line that runs aft from the top (-64.03 above z 20.45) to the foot (-63.31 below 19.40).
# EXT's stations stand at the top's end XC_T; end_slide moves each point to its row's x_k(z) along the plan.
N2_RET=1   # c18 Part B (F4, dispute-c18 item 1): shipped with repair 1 and the shared join base lowered; c16 R2 OPEN (fallback 3): the leaning return with the three local repairs (R16_REP) read 502/475 self-intersections, fallback 1 (+1.20) 503/474, over the 499/466 caps
N2_LEAN=1
N2_DX=1.55   # c16 R2 fallback 1: the lean's X (finished mm aft of c12's end); 1.20 moves the end face and TIP_X0 forward in proportion
def x_end_d(z):   # design z -> design x of the end face
    zf=(z+(D18 if C19 and not C20_I1 else 0.0))*FIN; return ((-64.03-(1.55-N2_DX)+.72*(ease5((20.45-zf)/1.05) if N2_LEAN else 0))-X_BAKE)/S_BAKE
XC_T=x_end_d(30.0)
XC=XC_T if N2_RET else NX(-63.3)   # the indicator's aft end at its top, on the wing's side
XC_LO=XC   # its foot's (set below from lamp_lo when N2_RET)
# Past the plan's corner the lens's edges depend on |y| alone, so on the wing's side they stayed level for the last 1.3: a flat
# tab with a square end. TIP closes both edges in from x -63.8 at the rate the corner was closing (0.1 each) and rounds the end
# off over the last TIP_RL, so the lens ends as a tongue about 0.55 tall.
TIP_X0, TIP_RL, TIP_RR = ((-62.28 if N2_DX==1.55 else -63.8+1.52*N2_DX/1.55) if N2_RET else -63.8), .8, .8
TIPT_RL, TIPT_RR = 2.1, 1.2   # the top edge rounds off over a longer run than the bottom: the photographed lens ends as a bullet whose top slopes into the wing, where round 13's ended in a near-vertical cut under a notched brow
CAT_FALL, LO_RISE, L_DROP = .8, .45, .3   # how far the lens's top falls and its bottom rises toward the outer end: the photographed indicator ends nearly as tall as the lamp
def tip(x,rl,rr,xc=None):   # xc: the end's x at the edge being rounded (the leaning end's foot sits aft of its top)
    t=min(1,max(0,(x-((XC if xc is None else xc)-rl))/rl))
    return .1*max(0,x-TIP_X0)+rr*(1-sqrt(1-t*t))
def TIP(x): return tip(x,TIP_RL,TIP_RR,XC_LO)
# The lens top falls to the tip in one convex curve. Left to the bonnet's edge it dipped, then kicked up where the plan turns
# on to the wing and dropped at the very end: the "ear". The cap leaves the surface alone up to |y| 24.5.
cat=lambda x,y: ZLT+.35-CAT_FALL*max(0,(abs(y)-20.0)/7.15)**1.5-tip(x,TIPT_RL,TIPT_RR)-D18T(abs(y))
R93=0   # the lip's reveal over each lens keeps the full 0.4: the coupon's smallest tested gap, so no untested exception remains
RV=.05   # the lens's inner top corner sits beside the steeper lift (it starts inboard of YF), which squeezed the lip's reveal over the silver lens to 0.27; a little more clearance there brings it back above 0.29
ARCG=.07   # the lip's steeper S over the lens's inner end (|y| 9-11) left the landing .16 and the black wedge .32 from its underside: this much more clearance over the climb, fading out by |y| 12
E3C=.40
wE3=lambda a: ease((a-8.6)/.6)*(1-ease((a-11.6)/1.2))
CLR=lambda y,g: g-R93*ease((abs(y)-12.5)/2.5)+RV*(1-ease((abs(y)-YF)/1.5))+ARCG*ease((abs(y)-8.6)/.6)*(1-ease((abs(y)-10.8)/1.2))+E3C*wE3(abs(y))   # the lens and its landing sit that much closer under the bonnet's lip along the straight run; the inner end keeps the full clearance and RV more
LTE=lambda x,y,g: edge_top(x,y)-LIP0-clear(x,y,CLR(y,g))-LDROP(y)   # the height that leaves `g` under the bonnet's lip
# Past the divider the lip's corner has turned back, so the indicator's top is free of it. It eases from the lip-derived height
# to the cat-eye curve in one S; crossing over it instead made a dip, a rise and then the tip's fall (a jag in the top edge).
YD0, YD1 = 21.6, 27.15
GAP=.45   # the lip's clearance over the lens, square to the lip: the coupon's 0.4 plus 0.05 for the facets of the steep rise
DOFF=cat(xof(LP,YD0),YD0)-LTE(xof(LP,YD0),YD0,GAP)
if C19 or C28_FACE:   # c16's DOFF and edge memo caches, for ref16 (c28: the c27 lip, which the lens stack is dropped from)
    EDGE16=1; _s19=(_NXE,_EDX); _NXE,_EDX={},{}
    DOFF16=cat(xof(LP,YD0),YD0)-LTE(xof(LP,YD0),YD0,GAP); _NXE16,_EDX16=_NXE,_EDX; _NXE,_EDX=_s19; EDGE16=0
LTD=lambda x,y: cat(x,y)-DOFF*(1-ease5((abs(y)-YD0)/(YD1-YD0)))
LT=lambda x,y: min(LTE(x,y,GAP),cat(x,y)) if abs(y)<YD0 else LTD(x,y)   # the lamp tops' ceiling: GAP under the bonnet's lip, with a landing strip on top
d19=lambda y: (DL20*(1-ease5((FIN*abs(y)-22.0)/4.0)) if C20_I1 else D18) if C19 else 0.0   # c19 A1: the one drop of the lens and bumper stack (design), every |y|
if C28_FACE and not C19: d19=lambda y: d28f(FIN*abs(y))/FIN   # c28 M2: the lamp stack drops rigidly per |y| station by d28
_R16={}
def ref16(f,x,y):   # c19 A1: f evaluated as c16 built it (c16 edge, c16 DOFF, c16 edge memo caches), memoised on (f, x, y)
    global EDGE16,_NXE,_EDX,DOFF
    if not (C19 or C28_FACE): return f(x,y)
    k=(f,round(x,6),round(y,6))
    if k not in _R16:
        sv=(_NXE,_EDX,DOFF); EDGE16=1; _NXE,_EDX,DOFF=_NXE16,_EDX16,DOFF16
        try: _R16[k]=f(x,y)
        finally: _NXE,_EDX,DOFF=sv; EDGE16=0
    return _R16[k]
LTc=lambda x,y: ref16(LT,x,y)-d19(y)   # c19 A1: the lens top, c16's translated down d19
# The lens's inner end is not a wall: in the photographs it is an inclined, rounded arc that climbs from the lens's foot at the
# grille to the lamp's full height over about 5 mm of |y|. ARC_YZ is that arc, (z, |y|) in finished-car mm; the lens's top at a
# given |y| is the height where the arc stands there, and it meets the gap line under the lip in one rounded corner (smin).
# The black surround fills the wedge between the arc and the lip, so it runs on into the grille's black without a seam.
def smin(a,b,k=.25):
    h=max(k-abs(a-b),0)/k
    return min(a,b)-h*h*k/4
# c2 L2.5 item 2: the arc is the quarter circle frozen from photo-front (the mean of the R and L lamps): centre |y| 13.367,
# z 18.242, radius 4.0 finished mm, sampled every 7.5 degrees from its inner foot (9.367, 18.242) to its top (13.367, 22.242).
ARC_YZ=[(18.242,9.367),(18.7641,9.4012),(19.2773,9.5033),(19.7727,9.6715),(20.242,9.9029),(20.677,10.1936),(21.0704,10.5386),
        (21.4154,10.932),(21.7061,11.367),(21.9375,11.8363),(22.1057,12.3317),(22.2078,12.8449),(22.242,13.367)]
ARC_YZ16=list(ARC_YZ)
YARC=13.105   # past this the arc is above the gap line and the lens top is the gap line alone
DARC=d19(0) if C19 else D18T(YARC)   # c19 A1: the circle drops d19; c18 F3: the whole circle drops by the edge's drop at YARC (design); ARC_YZ is regenerated from it, not offset per point
if DARC:
    ARC_YZ=[(18.242-FIN*DARC+4.0*math.sin(math.radians(7.5*k)),13.367-4.0*math.cos(math.radians(7.5*k))) for k in range(13)]
ARC_DY=0.0   # registration allowance of the arc, finished-car mm of |y| (positive moves it outboard); set by the closed-loop comparison with the photographs
_ARC={}
def arc_top(a):   # the arc's height at |y| a (design units), by bisection on the arc's |y|(z)
    k=round(a,5)
    if k not in _ARC:
        y=a*FIN-ARC_DY; lo,hi=ARC_YZ[0][0],ARC_YZ[-1][0]
        for _ in range(40):
            m=(lo+hi)/2
            if curve(m,ARC_YZ)<y: lo=m
            else: hi=m
        _ARC[k]=(lo+hi)/2/FIN
    return _ARC[k]
def LTF(x,y,am=None):   # am: the |y| the arc is read at (default the plan point's)
    a=abs(y) if am is None else am
    return smin(LTc(x,y),arc_top(a)-(d19(a) if (C28_FACE and not C19) else 0.0)) if a<YARC else LTc(x,y)   # c28: the arc drops by d28 at its own |y|
# c2 L2.5 item 3 (E3): over the lens's inner end the bonnet's underside came down 0.15 into the landing; the landing takes
# E3C more clearance there (|y| 8.6-13.4 design), so it stands clear of the skin by +0.20 at every site.
E3D=.12/FIN   # c2 L2.5-b: band() leans the face inboard, so the landing's top at finished |y| 11.4-12.2 is read at plan |y| 12.9-13.1; only a drop after the min, in plan |y|, reaches it
wE3b=lambda a: ease((a-11.4)/.6)*(1-ease((a-13.3)/.6))
LTL=lambda x,y: min(LTE(x,y,.28),ref16(cat,x,y)-d19(y)+.12)-E3D*wE3b(abs(y)) if abs(y)<YD0 else ref16(LTD,x,y)-d19(y)+.12   # c19 A1: the lip term follows the lip, the lens terms the lens
if C28_FACE and not C19:   # c28: the landing is c27's, dropped rigidly with the lens (it keeps 0.08 under the lowered lip)
    _LTE28=lambda x,y: LTE(x,y,.28)
    LTL=lambda x,y: (min(ref16(_LTE28,x,y),ref16(cat,x,y)+.12)-E3D*wE3b(abs(y)) if abs(y)<YD0 else ref16(LTD,x,y)+.12)-d19(y)
# The lower edge sweeps up toward the corner, and its inner end rounds up on a quarter circle of LR (the real lamps' inner foot is a round corner).
LR=0   # c2 L2.5 item 2: no round foot; the lens's inner end is the circle alone and its foot a square corner at (9.367, 18.10)
def corner_lift(a):
    u=min(LR,max(0,a-YF))
    return LR-sqrt(max(0,LR*LR-(LR-u)**2))
lamp_lo=lambda x,y: 17.75+LO_RISE*max(0,(abs(y)-17.5)/9.65)**1.7+corner_lift(abs(y))+TIP(x)-(d19(y) if (C19 or C28_FACE) else (max(DARC,D18T(abs(y))) if abs(y)<=YARC else D18T(abs(y))))
def _r3(p,q,r):
    (x1,y1),(x2,y2),(x3,y3)=p,q,r; d=2*(x1*(y2-y3)+x2*(y3-y1)+x3*(y1-y2))
    ux=((x1*x1+y1*y1)*(y2-y3)+(x2*x2+y2*y2)*(y3-y1)+(x3*x3+y3*y3)*(y1-y2))/d; uy=((x1*x1+y1*y1)*(x3-x2)+(x2*x2+y2*y2)*(x1-x3)+(x3*x3+y3*y3)*(x2-x1))/d
    return sqrt((x1-ux)**2+(y1-uy)**2)
if C19:   # c19 gate G-H (lens rigidity), sampled every 0.01 finished |y| at plan x = xof(LP,|y|) and x -/+ 0.3
    def _arc16(a):
        y=a*FIN-ARC_DY; lo,hi=ARC_YZ16[0][0],ARC_YZ16[-1][0]
        for _ in range(40):
            m=(lo+hi)/2
            if curve(m,ARC_YZ16)<y: lo=m
            else: hi=m
        return (lo+hi)/2/FIN
    def _top16(x,a): t=ref16(LT,x,a); return smin(t,_arc16(a)) if a<YARC else t
    _LTEG=lambda x,y: LTE(x,y,GAP)
    _fall=lambda L: min(z-max(L[:i+1]) for i,z in enumerate(L))
    _dh=_dhc=0.0; _lo={-.3:[],0:[],.3:[]}; _clr=(9,0)
    for i in range(850,2716):
        a=i*.01/FIN; x0=xof(LP,a)
        for dx in (-.3,0,.3):
            x=x0+dx; lo=lamp_lo(x,a); _lo[dx].append(lo)
            if i>=937:
                h16=_top16(x,a)-(lo+d19(a))
                _dh=max(_dh,FIN*abs((LTF(x,a)-lo)-h16))
                _ctl=smin(LT(x,a),arc_top(a)) if a<YARC else LT(x,a)   # negative control: LTF reading LT (c18 Part A's lens top)
                _dhc=max(_dhc,FIN*abs((_ctl-lo)-h16))
        if i>=937: _clr=min(_clr,(FIN*(_LTEG(x0,a)-LTF(x0,a)+CLR(a,0.0)),i*.01))   # c20: the real lens-to-lip clearance above GAP
    _lf=min(_fall(L) for L in _lo.values())
    LH16={9.4:.6296,11.0:2.8295,14.0:4.1629,20.0:4.4400}   # c16's lens heights (finished |y|: height), frozen from the c16 read
    _LH={a:FIN*(LTF(xof(LP,a/FIN),a/FIN)-lamp_lo(xof(LP,a/FIN),a/FIN)) for a in LH16}
    _dl=max(abs(_LH[a]-LH16[a]) for a in LH16); _ar=_r3(ARC_YZ[0],ARC_YZ[6],ARC_YZ[-1])
    print("C19 G-H: (i) lens height |dH| vs c16 max %.5f fin over |y| 9.37-27.15 (x, x-/+0.3) [control LTF<-LT %.4f]; (ii) lamp_lo fall below running max %.6f; (iii) clearance LTE(GAP) - lens top + extras min %.4f fin at |y| %.2f; LH16 %s (c16 %s) max |d| %.4f; arc drop %.4f design, 3-point R %.4f, foot %.4f top %.4f fin"
          %(_dh,_dhc,_lf,_clr[0],_clr[1]," ".join("%.1f:%.4f"%(a,_LH[a]) for a in LH16)," ".join("%.4f"%LH16[a] for a in LH16),_dl,DARC,_ar,ARC_YZ[0][0],ARC_YZ[-1][0]))
    assert abs(_ar-4.0)<=.05, "C19 arc radius"
    assert _dh<=.02 and _lf>=-1e-6 and _clr[0]>=-.002 and _dl<=.02, "C19 G-H"
    assert _dhc>.02, "C19 G-H negative control passed"
if N2_RET:   # the lens's foot ends where the end face stands at the foot's own height
    for _ in range(30): XC_LO=x_end_d(lamp_lo(XC_LO,27.17)+(d19(27.17) if C28_FACE and not C19 else 0.0))
    print("C14-4 end face: top x %.4f, foot x %.4f at z %.4f design; finished %.3f / %.3f"%(XC_T,XC_LO,lamp_lo(XC_LO,27.17),S_BAKE*XC_T+X_BAKE,S_BAKE*XC_LO+X_BAKE))
HTOP_AT={}   # c2 L2.5 item 2: the headlamp's top per plan point where head_hi_at moved it, so the dome closes at the actual top
def lens_bow(x,y,z):   # the lens domes in the front; the wing's wrap (wing_wrap) takes the dome over on the corner, so the face never flattens between the two (a fade of its own made a ridge there)
    lo,hi=lamp_lo(x,y),HTOP_AT.get((x,y)) or LTF(x,y)
    t=max(0,min(1,(z-lo)/(hi-lo)))
    return -.3*(4*t*(1-t))
# c2 L2.5 item 2: band() offsets the lens's face and back along the plan normal (FDX, the lean, out .15, depth .6), and at the
# inner end that normal points inboard, so the solid stands inboard of its plan |y| (it2: 0.55-0.82 finished). The foot column
# is placed so that its mid-depth stands on the circle's inner foot (9.367 finished): S_FOOT is that column's mid-depth shift
# at z 18.2, closed-loop from it2b (back face 0.534, half the depth 0.072). Above the foot, head_hi_at reads the arc where the
# column's mid-depth stands.
S_FOOT=.461
YL0=(9.367+S_FOOT)/FIN   # the lens's inner end, design units; the black junction runs GY..YL0
HL=[YL0+d for d in (0,.1,.22,.36,.52,.7,.9,1.12,1.36,1.62,1.9,2.2,2.55,2.95,3.4)]+seq(YL0+4.2,21.6,14); IND=[21.9,22.5,23.0,23.5,24.2,24.9,25.5,26.0,26.35,26.65,26.95,27.15]   # the lens's arc (inner 3.4) is sampled finely: its steep part turns the top edge by up to 45 degrees; 28 plan segments, a 0.3 divider between the two lenses, a third of the lamp's width in from its outer end as in the photographs
# The junction GY..YL0 is graded down to the lens's 0.1 spacing: path() is a uniform Catmull-Rom, and a 1.25 segment against
# a 0.1 one swings the tangent at YL0 to nearly seven chords, so the plan doubles back past YL0 and the band folds through itself.
JUN=[GY]+[YL0-d for d in (.6,.25,.1) if YL0-d>GY+.05]; JC=3*len(JUN)   # JC: YL0's column in a band on JUN+HL+IND
# The owner's side photographs show the indicator lens running about 2.5 round the corner on to the wing: past the plan's end
# the lens, its surround and its top strip follow the wing's side (Y), each a constant step proud of it, and stop square at XC.
EXT=[(-63.0+(XC+63.0)*k/6,27.15+.02*k/6) for k in range(7)] if N2_RET else [(-63.0,27.15),(XC,27.17)]
# c14 C14-4 (probes P1-P3): the surround's unclamped full-radius bevel and its split cut leave the surround and chin empty when
# EXT's stations are close (7 at 0.09 or 0.34 apart); 2 or 4 stations build. The surround and chin take EXT's first and last.
EXT_S=[EXT[0],EXT[-1]]
def end_slide(x,y,z):   # past the plan's end (x > -63) a point at height z moves to the leaning end's x_k(z)
    if not N2_RET or x<=-63.0 or abs(y)<27.0: return 0
    return (x_end_d(z+(d19(y) if C28_FACE and not C19 else 0.0))-XC_T)*min(1,(x+63.0)/(XC_T+63.0))   # c28: the end face drops with the stack
def wing_wrap(x,y,z,proud,bow=0,tuck=0):
    x=x+end_slide(x,y,z)   # the wing is read where the point stands after the end's slide
    w=ease5((x+64.9)/1.5)   # complete at the plan's last corner, so the lens does not stand proud of the wing there
    if w<=0: return bow
    # over the last 1.0 the lens sinks `tuck` toward the wing's skin, so its end is a soft run-out rather than a standing cap
    return (1-w)*bow+w*(abs(y)-NOSE_LD(z,(x,y))-Y(x,z)-proud+tuck*ease((x-((x_end_d(z) if N2_RET else XC)-1.0))/1.0))
lens_in=lambda x,y,z: wing_wrap(x,y,z,.15,lens_bow(x,y,z),.12)
# c2 L2.5 item 5 (X_IN): the inner lamp stack (headlamp lens, its top strip, the surround with its chin and junction) moves out
# along its own normal by XIN_A finished mm, w = 1 to finished plan |y| 10.05 (the X_IN station y_in + 0.30), ease5 to 0 at
# 13.37 (y_c). A normal inset, not an x translation; the indicators and the wrap round the corner are untouched.
# Ruled a = 0 (L2.5-d): at 0.20 the landing's clearance under the bonnet (E3) and the black trim below the lamp already fail,
# so X_IN stays OPEN at +0.61. XIN_A is the knob for that open item and its controls; never above 0 in a published build.
XIN_A=0.0
xin_w=lambda y: 1-ease5((FIN*abs(y)-10.05)/(13.37-10.05))
strip_in=lambda x,y,z: wing_wrap(x,y,z,.08,0,.14)-XIN_A/FIN*xin_w(y)   # the black strip and surround sink under the wing's skin at the lens's end, clear of the lens (.03 proud there): at .02 proud their faces crossed the lens's and showed as a ragged black flame
surround_in=lambda x,y,z: wing_wrap(x,y,z,.08,0,.14)-XIN_A/FIN*xin_w(y)
corner_q=lambda x,y: ease((abs(y)-24.0)/1.5)   # round the corner the lamps' top and bottom edges follow the wing where the face stands
# F3 (round 16): the lenses stop reading as flat grey slabs.
#  - c2 L2.5 item 3: the photographed lens top stands 0.07 under the lamp line T (photo-front u1840-2160); round 16's RIM
#    (0.45 of black frame over the headlamp) held it 0.23-0.41 under. The lens top is the line under the lip less HTOP.
#  - c2 L2.5 item 1: the photographed covers are one clear continuous surface (photo-front u1620-2295/v1260-1480): the round-16
#    reflector bowls (read as dishes) and indicator flutes (read as slats) are gone; only the lens_bow dome remains.
HTOP = .09/FIN
def head_hi(x,y,am=None):
    return LTF(x,y,am)-HTOP
def head_hi_at(P,N,face,depth,w=.5):   # the top where the arc, read at the column's mid-depth |y|, meets it (bisection: monotone in h)
    if abs(P.y)>=YARC+2.5: return head_hi(P.x,P.y)
    key=(P.x,P.y); lo,hi=15.0,25.0
    for _ in range(40):
        h=HTOP_AT[key]=(lo+hi)/2   # the dome closes at the trial top, so the top vertex has no bow
        am=abs((face(h)+N*depth*w).y)
        if head_hi(P.x,P.y,am)>h: lo=h
        else: hi=h
    h=HTOP_AT[key]=(lo+hi)/2
    if abs((face(h)+N*depth*w).y)>=YARC:   # past the arc: the plan point's top and dome, as before
        del HTOP_AT[key]; return head_hi(P.x,P.y)
    return h
head_in=lambda x,y,z: lens_in(x,y,z)-XIN_A/FIN*xin_w(y)
# c6 Item 0: the c3 Item 4 headlamp wiper (blade, arm, pivot) is removed: the owner's trim sheet excludes headlamp wipers.
ind_in=lens_in
# c28 2A-4: lamp28_relief on the dense clear-lens faces only (perimeter and first-hit outline as moved by d28). Finished mm; the
# relief fades to 0 over the lens's top and bottom 8 %, so the edges stay where they are. Positive = into the lens.
C29_DD=.35   # c29 2C-2 dish depth: fallback .35 taken (at .55 the dishes read as dark "eyes")
C28_BOWL, C28_DISH = 1, 1   # fallback 1 (if the bowl reads as eyes): C28_DISH 0 keeps the rim ring and the lands
def _lens_t(x,y,z):
    lo,hi=lamp_lo(x,y),HTOP_AT.get((x,y)) or LTF(x,y)
    return max(0.0,min(1.0,(z-lo)/(hi-lo))),(hi-lo)*FIN
def head28_rel(x,y,z):
    if C31_NOSE: return 0.0   # c31 N5: no box recess; the lens is one continuous cover (its read is a colour graphic, c31_lamp_graphic)
    t,H=_lens_t(x,y,z); a=FIN*abs(y); f=ease(t/.08)*ease((1-t)/.08); r=0.0
    if C28_BOWL:
        rho=math.hypot(a-11.8,(t-.58)*H)
        if rho<2.2: r+=.35*(1-(rho/2.2)**2)**2*C28_DISH
        elif rho<2.6: r-=.10*math.sin(math.pi*(rho-2.2)/.4)
    if C29_FACE2 and C29_REFL:   # c29 2C-2: two round reflectors (no compartment): dishes 0.55 deep, each with a 0.12 proud rim ring 0.40 wide
        r=0.0; rim=0.0   # the outboard one at |y| 16.45, the cast of F (2015,1372)
        for ac,rc in ((11.8,2.2),(16.45,1.9)):
            rho=math.hypot(a-ac,(t-.58)*H)
            if rho<rc: r+=C29_DD*(1-(rho/rc)**2)**2
            elif rho<rc+.4: rim=min(rim,-.12*math.sin(math.pi*(rho-rc)/.4))
        return f*(r+rim*ease((1-t)/.25)*ease(t/.15))/FIN   # the proud rim fades out towards the lens's top and foot, clear of the landing
    r+=.20*ease((a-14.85)/.15)*(1-ease((a-20.85)/.15))*ease((t-.05)/.08)*(1-ease((t-.77)/.08))
    return f*r/FIN
def ind28_rel(x,y,z):
    if C31_NOSE: return 0.0   # c31 N4: one smooth lens, no slats
    t,H=_lens_t(x,y,z); f=ease(t/.06)*ease((1-t)/.06)
    return f*sum(.12*max(0.0,1-abs((t-(k+.5)/6)*H)/.15) for k in range(6))/FIN
head28_in=lambda x,y,z: head_in(x,y,z)+head28_rel(x,y,z)
if C30_FIX:   # c30 2C-2 (§6 fallback: fill the V only, no corner change): over finished |y| 9.5-12.5 the lens's face stood only
    # 0.03-0.10 in front of the black surround's, which broke through it as a dark V; the lens's inner end stands 0.15 further out there
    _h28=head28_in
    head28_in=lambda x,y,z: _h28(x,y,z)-.15/FIN*ease((FIN*abs(y)-9.5)/.3)*(1-ease5((FIN*abs(y)-12.0)/.5))
ind28_in=lambda x,y,z: ind_in(x,y,z)+ind28_rel(x,y,z)
LTLc=lambda x,y: LTL(x,y)-.16*ease((abs(y)-25.0)/2.1)   # the landing comes down flush with the lens top at the corner, so it does not end in a raised tab
# c2 L2.5 item 3: the landing's top stands at least 0.05 (finished) over the headlamp lens's top all along |y| 9.37-22.03.
_e3f=[(round(9.37+.05*i,2),(LTLc(xof(LP,a),a)-head_hi(xof(LP,a),a))*FIN) for i in range(254) for a in [(9.37+.05*i)/FIN]]
_e3b=[y for y,d in _e3f if d<.05-1e-9]
assert not _e3b, f"item 3: landing top under lens top + 0.05 over |y| {_e3b[0]}-{_e3b[-1]} ({len(_e3b)} stations), min {min(d for _,d in _e3f):.4f}; table {[(y,round(d,3)) for y,d in _e3f][::4]}"
print("ITEM3 landing over lens: min %.4f at |y| %.2f"%min((d,y) for y,d in _e3f))
# The headlamp lens is plain: dimples in it read as a pair of eyes.
# The divider between headlamp and indicator stands up the other way from the leaned face. In the photographs its top is about
# 5 degrees further out than its foot in a front view, where the face's lean alone tilts it 6 degrees the other way (a
# three-quarter view adds the lean's depth and reads about 17). The slide stands it up over |y| 17.5-26, clear of the lamp's ends.
DIV_K, DIV_Z = .21, 20.0-d19(0)   # c19 A1: the divider's pivot moves with the lens, so the slide translates with it
div_w=lambda y: ease((abs(y)-17.5)/4.2)*(1-ease((abs(y)-21.7)/4.3))
lamp_slide=lambda x,y,z: DIV_K*div_w(y)*(z-(20.0-d19(y) if (C28_FACE and not C19) else DIV_Z))+end_slide(x,y,z)
LSOFT=1.5   # mm of plan arc the face's lean direction is averaged over where the lamp turns on to the wing
# The black frame under the lens runs down on to the bumper's ledge (z 17.0), so the lens does not sit on a hairline between two
# faces; it fades back to the lens's own foot toward the wing.
SB_LO=16.75-D18
surround_lo=lambda x,y: lamp_lo(x,y)-.3-(lamp_lo(x,y)-.3-SB_LO)*(1-ease((abs(y)-21.5)/3.0))
if C28_FACE:   # c28 M6: outboard of |y| 10.5 the black frame and green chin run down into the shelf; over the junction they keep c27's foot
    _slo27=surround_lo   # (a lower foot there folds the leaned face's offset round the plan's tight corner), and the jamb landing fills under it
    surround_lo=lambda x,y: min(lamp_lo(x,y)-.3,SB_LO+(shelf28(x,y)-.25-SB_LO)*ease5((FIN*abs(y)-10.5)/2.0))
front_bumper()
if C17_C5 or C18_A:   # c17 C5 / c18 F1 sampled self-check: |y| 0-26 every 0.1, z 12.5-top every 0.05 (x on the bumper plan FBf)
    def _brow16(x,y,z):
        hi=fb_top(x,y)+D18; t=max(0,(z-14.58)/(hi-14.58))
        return (.98+FB_TUCK*fb_w(x,y))*(1-sqrt(max(0,1-t*t)))
    _n=_neg=_mono=_fwd=_gap=0; _gmax=-9
    for _y in [i*.1 for i in range(261)]:
        _x=xof(FBf,_y); _hi=fb_top(_x,_y); _prev=None
        for _z in [12.5+.05*i for i in range(int((_hi-12.5)/.05)+1)]+[_hi]:
            _v=bumper_brow(_x,_y,_z); _n+=1
            if _v<-1e-9: _neg+=1
            if _z>13.2 and _prev is not None and _v<_prev-1e-9: _mono+=1
            _prev=_v
            if _v<_brow16(_x,_y,_z)-1e-9: _fwd+=1
            if _y>8.2 and 14.75-D18-1e-9<=_z<=15.3-D18+1e-9:   # strip back (FB + .6 behind its front, which is .2 out and c5 in) vs the face
                _g=.25*(1-ease((_y-16)/10))+_v-c5(_y,_z)-.6; _gmax=max(_gmax,_g)
                if _g>.05: _gap+=1
    print("C17 C5 self-check: c5 %.2f, D %.2f; %d samples, inset<0 %d, non-monotone above 13.2 %d, forward of c16 %d; strip-to-face gap max %.3f (>0.05: %d)"%(C5_AMP,D18,_n,_neg,_mono,_fwd,_gmax,_gap))
    assert _neg==0 and _mono==0 and _fwd==0 and _gap==0, "C17 C5 self-check"
    if C18_A:
        _gs=[c5_g(i*.01) for i in range(2601)]; _gi=sum(1 for a,b in zip(_gs,_gs[1:]) if b>a+1e-12)
        _cz=[c5(10.0,12.0+.01*i) for i in range(501)]; _ci=sum(1 for a,b in zip(_cz,_cz[1:]) if b<a-1e-12)
        _ft=15.3-D18; _st=15.3-D18; _x0=-75+PX
        _so=min(min(xof(FBf,_y)+.3+lower_in(xof(FBf,_y),_y,_z) for _z in [max(11.5-D18,LB_Z0)+.05*k for k in range(int((12.8-max(11.5-D18,LB_Z0))/.05)+1)])-_x0 for _y in [i*.1 for i in range(87)])
        _sb=min(min(xof(FBf,_y)+.3+lower_in(xof(FBf,_y),_y,_z) for _z in [max(11.5-D18,LB_Z0)+.05*k for k in range(int((12.8-max(11.5-D18,LB_Z0))/.05)+1)])-(_x0+.15+.8) for _y in [i*.1 for i in range(87)])
        _ov=min(_x0+.15+plate_depth(_x0+.15)(0,_y,_z)-plate_face_x(_y,_z) for _y in [i*.1 for i in range(87)] for _z in [11.5-D18+.05*k for k in range(77)] if c5(_y,_z)>0)
        _fe=S_BAKE*_x0+X_BAKE if 'S_BAKE' in globals() else None
        print("C18 F1 self-check: g non-increasing (rises %d), c5 non-decreasing in z (falls %d), frame top - strip top %.3f, plate front stand-off to the chin bar min %.3f (frame back to chin %.3f), plate back overlap into the face where c5>0 min %.3f, plate front x %.4f design (finished %s)"
              %(_gi,_ci,_ft-_st,_so,_sb,_ov,_x0,"%.3f"%_fe if _fe is not None else "n/a"))
        assert _gi==0 and _ci==0 and abs(_ft-_st)<1e-9 and _so>=.30 and _ov>=.05-1e-6, "C18 F1 self-check"
# The wing's top (the brow) runs forward over the lamp's outer top corner and meets the bonnet's rounded corner: one painted
# surface from the lip's end across the wing, cut by the bonnet's corner and its diagonal shut line (BROW_GAP clear all round).
# Its front edge stands on the lip's face line and falls from the lip's height to the wing's; its inner edge follows the
# bonnet's outline, 0.1 under the bonnet's top, and the top eases from there down to the wing cap's level across the strip.
BROW_GAP, BROW_E, BROW_M = .40, -50.5, 7   # the shut line's clearance, where the strip ends (the bonnet's top is the cap's by -50), points across
BROW_R, BROW_K = .55, 4   # the front edge rolls over this radius, in this many more columns
def wtop(x,y):   # the wing's top: the flat cap, then the shoulder rounding down
    t=max(0,min(1,(y-W(x)+2.4)/1.86))
    return ZB(x)+.35-shoulder_h(x)*(1-sqrt(max(0,1-t*t)))
def bonnet_lead(a):   # x of the bonnet's leading edge at |y| a, as the skin's rows find it
    x=xface_z(a,ZLT+.8)
    for _ in range(14): x+=.6*(xface_z(a,bonnet_top(x,a)-.2)+corner_s(a)-x)
    return x
def along(pts):   # a polyline by length: at(d) interpolates every component of the points
    cum=[0.0]
    for p,q in zip(pts,pts[1:]): cum.append(cum[-1]+math.hypot(q[0]-p[0],q[1]-p[1]))
    def at(d):
        d=max(0.0,min(cum[-1],d)); i=1
        while i<len(cum)-1 and cum[i]<d: i+=1
        t=(d-cum[i-1])/(cum[i]-cum[i-1])
        return tuple(a+(b-a)*t for a,b in zip(pts[i-1],pts[i]))
    return at,cum
BROW_A={}
def brow_grid(s,tree):
    # Inner edge P: the bonnet's outline (the corner's arc, then the side edge aft) moved BROW_GAP outwards, from where it
    # comes in behind the face line. Outer edge G: the face line out to F, where it meets the wing cap, then along the cap.
    O=[(bonnet_lead(YCS+CR*k/40),YCS+CR*k/40) for k in range(41)]; n_arc=len(O)
    O+=[(x,bonnet_hw(x)) for x in seq(O[-1][0],BROW_E,40)[1:]]
    PO=[]
    for k,(x,a) in enumerate(O):
        p,q=O[max(0,k-1)],O[min(len(O)-1,k+1)]; tx,ta=q[0]-p[0],q[1]-p[1]; n=math.hypot(tx,ta)
        PO.append((x-BROW_GAP*ta/n,a+BROW_GAP*tx/n,x,a))
    ahead=[px-(bonnet_lead(pa)-corner_s(pa)) for px,pa,_,_ in PO]
    k0=next(k for k,d in enumerate(ahead) if d>=0); assert k0>0
    t=-ahead[k0-1]/(ahead[k0]-ahead[k0-1])
    A=tuple(u+(v-u)*t for u,v in zip(PO[k0-1],PO[k0]))
    PO=[A]+PO[k0:]; iE=n_arc-k0   # PO[iE] is the arc's end
    aA=A[1]; zA=bonnet_top(A[2],A[3])-.10; fr0=zA-wtop(A[0],aA)   # the front edge starts at the lip's height ...
    xF=-63.9
    for _ in range(8): aF=W(xF)-2.6; xF=xface_z(aF,ZB(xF)+.15)   # ... and ends where the face line meets the cap's flat top
    G=[(A[0],aA,fr0,1.0)]
    for k in range(1,13):
        a=aA+(aF-aA)*k/12; fr=fr0*(1-ease((a-aA)/(aF-aA))); x=xface_z(a,zA-.2)
        for _ in range(3): x=xface_z(a,wtop(x,a)+fr-.2)
        G.append((x,a,fr,1.0))
    G+=[(x,W(x)-2.6,0.0,0.0) for x in seq(xF,BROW_E,30)[1:]]   # along the cap the edge sinks .3 into its flat top
    atP,cP=along(PO); atG,cG=along(G)
    dPe,dGF=cP[iE],cG[12]
    s1,s2=dGF/dPe,(cG[-1]-dGF)/(cP[-1]-dPe); w=1.2
    def gd(d):   # arclength on G for arclength d on P: the corner's fan and the straight run each keep their own share, the two rates blending over 2w so the rows turn gradually
        t=(d-(dPe-w))/(2*w)
        if t<=0: return s1*d
        if t>=1: return s1*d+(s2-s1)*(d-dPe)
        return s1*d+(s2-s1)*2*w*(t**3-t**4/2)
    def match(d): return atG(gd(d))
    d0=next(d for d in (k*.02 for k in range(400)) if math.hypot(atP(d)[0]-match(d)[0],atP(d)[1]-match(d)[1])>=.45)   # the tongue starts blunt, 0.45 wide
    top,base=[],[]; lt_prev=99.0; miss=0
    for d in seq(d0,dPe,16)+seq(dPe,cP[-1],28)[1:]:
        p,q=atP(d),match(d)
        zw,zb=wtop(p[0],p[1]),bonnet_top(p[2],p[3])-.10; zP=max(zw,zb); zQ=wtop(q[0],q[1])+q[2]
        lt=lt_prev if q[3]>0 else 99.0
        if q[3]>0:   # over the lamps' landing the strip stands on it, .12 deep into it
            hit=tree.ray_cast(Vector((xface_z(q[1],zQ-.2)+.2,s*q[1],40.0)),Vector((0,0,-1)))[0]
            if hit: lt=lt_prev=hit.z-.12
            else: miss+=1
        g=1.0 if q[3]>0 else 1-ease5((q[0]-xF)/1.2)   # along the cap the roll fades out, so the strip ends level with the cap: no dip, no groove
        D=math.hypot(q[0]-p[0],q[1]-p[1]); R=max(.12,min(BROW_R*g,.5*D)); uR=1-R/D   # the top rolls down over the last R of the strip
        zm=lambda u: zQ+(zP-zQ)*(1-ease5(u))
        tc,bc=[],[]
        for j in range(BROW_M):
            u=uR*j/(BROW_M-1); z=zm(u)
            tc.append((p[0]+(q[0]-p[0])*u,s*(p[1]+(q[1]-p[1])*u),z)); bc.append((tc[-1][0],tc[-1][1],min(z-1.15,lt)))
        bR=bc[-1][2]
        for k in range(1,BROW_K+1):
            th=pi/2*k/BROW_K; u=1-(R/D)*(1-sin(th)); z=zm(u)-R*(1-cos(th)); x=p[0]+(q[0]-p[0])*u; a=p[1]+(q[1]-p[1])*u
            tc.append((x,s*a,z)); bc.append((x-(max(0.0,NOSE_LD(z,(x,a))-NOSE_LD(bR+.2,(x,a)))*q[3] if k==BROW_K else 0.0),s*a,bR))   # the front wall leans back like the lip's face
        top.append(tc); base.append(bc)
    print("BROW A (%.2f, %.2f) F (%.2f, %.2f) first row %.2f long, %d rows, landing misses %d"%(A[0],aA,xF,aF,d0,len(top),miss))
    BROW_A[s]=A[0]
    return top,base

# c13 N2.1: the port is found from geometry, not from c12's indices. J is the wing station whose tip-to-join x gap is nearest
# N2_GAP (design); with none within N2_GAP_TOL an interpolated station is inserted at exactly N2_GAP. The seal-drop landmarks are
# arc lengths back from the tip (c12's A[28]-A[20] and A[28]-A[25]); N2_TIPZ keeps the tip height the stitch's port starts at.
N2_GAP, N2_GAP_TOL = 2.405, .10
I3_D0, I3_D1 = 2.206162963088569, 1.3126237817434285
N2_TIPZ, N2_PORT = {}, {}
def n2_join(s,out,inside,tx):
    gaps=[c[0][0]-tx for c in out]
    J=min(range(len(out)),key=lambda j:abs(gaps[j]-N2_GAP))
    if abs(gaps[J]-N2_GAP)>N2_GAP_TOL:
        j=next(j for j in range(len(out)-1) if gaps[j]<N2_GAP<=gaps[j+1]); f=(N2_GAP-gaps[j])/(gaps[j+1]-gaps[j])
        lerp=lambda A,B:[tuple(a+(b-a)*f for a,b in zip(p,q)) for p,q in zip(A,B)]
        out.insert(j+1,lerp(out[j],out[j+1])); inside.insert(j+1,lerp(inside[j],inside[j+1])); J=j+1
        print("N2 J side %d: station inserted at gap %.6f (between %.4f and %.4f)"%(s,out[J][0][0]-tx,gaps[j],gaps[j+1]))
    print("N2 J side %d = %d, tip x %.6f, gap %.6f design"%(s,J,tx,out[J][0][0]-tx))
    return J,out[J][0][0]
# c16 R2: three local repairs at the port, one per owner pair of the c15 locate table (no global re-spacing).
R16_REP={1}   # c18 F4: repair 1 (tongue clamp) only; repair 3 stays reverted
F4_DZ=.10   # c18 F4: the shared join base (bases[i][-1], one vertex set shared by the skin's and the lining's join) drops this much over rows 48-56
def c16_repairs(s,L,top,base,tops,bases,params):
    nseal=sum(1 for p in params if p[2]==0)
    if 1 in R16_REP:   # (1) seal-edge rows 12-19: every vertex on the inboard (aft) side of the seal-edge perimeter wall + .05
        def wall_x(p):
            best=None
            for i in range(nseal-1):
                a,b,c=top[i][-1],top[i+1][-1],base[i][-1]
                if not min(a.y,b.y)-1e-9<=p.y<=max(a.y,b.y)+1e-9: continue
                n=(b-a).cross(c-a)
                if abs(n.x)<1e-9: continue
                x=a.x-(n.y*(p.y-a.y)+n.z*(p.z-a.z))/n.x; best=x if best is None else max(best,x)
            return best
        moved=0; dmax=0.; gaps=[]
        for i in range(12,20):
            for g in (top[i],base[i]):
                for v in g[:-1]:
                    wx=wall_x(v)
                    if wx is None: continue
                    if v.x<wx+.05: dmax=max(dmax,wx+.05-v.x); v.x=wx+.05; moved+=1
                    gaps.append(v.x-wall_x(v))
        print("C16 R2 repair 1 %s: %d vertices clamped (largest shift %.4f); self-check min(p.x - wall_x) rows 12-19 %.4f over %d vertices %s"
              %(L,moved,dmax,min(gaps),len(gaps),"PASS" if min(gaps)>=.05-1e-5 else "FAIL"))   # mathutils stores float32
        assert min(gaps)>=.05-1e-5
    if 2 in R16_REP:   # (2) fade rows 48-56: x_i(t) = x_old(t) + (x_join - x_old(1)) ease((t-.7)/.3), t along the row (seam 0 -> join 1)
        rows=[i for i in range(48,57) if 2 in R16_REP and (R16_REP2_ROWS is None or i in R16_REP2_ROWS)]
        moved=0; err=0.; mono=True
        for i in rows:
            q=params[i][0]; xj=q.x; row=top[i]; n=len(row)-1; x1=row[-1].x
            for j,v in enumerate(row):
                t=j/n; d=(xj-x1)*ease((t-.7)/.3)
                if abs(d)>0: v.x+=d; moved+=1
            err=max(err,abs(row[-1].x-xj)); xs=[v.x for v in row]
            sg=[b-a for a,b in zip(xs,xs[1:])]; mono&=all(x<=1e-12 for x in sg) or all(x>=-1e-12 for x in sg)
        print("C16 R2 repair 2 %s: rows %s, %d vertices moved; self-check max |x_i(1)-x_join| %.6f, monotone x along t %s"%(L,rows[0:1]+rows[-1:],moved,err,mono))
        assert err<=.01 and mono
    if 3 in R16_REP:   # (3) n2_join lining rows 12-17 under the fade skin: z_lin = z_fade - .05 (lowered only)
        fade=[r for r,p in zip(top,params) if p[2]>0]
        tris=[]
        for a,b in zip(fade,fade[1:]):
            for j in range(len(a)-1): tris+=[(a[j],b[j],b[j+1]),(a[j],b[j+1],a[j+1])]
        def zf(x,y):
            P=Vector((x,y))
            for a,b,c in tris:
                if min(a.x,b.x,c.x)>x or max(a.x,b.x,c.x)<x or min(a.y,b.y,c.y)>y or max(a.y,b.y,c.y)<y: continue
                if intersect_point_tri_2d(P,a.xy,b.xy,c.xy):
                    d=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y)
                    if abs(d)<1e-14: continue
                    la=((b.y-c.y)*(x-c.x)+(c.x-b.x)*(y-c.y))/d; lb=((c.y-a.y)*(x-c.x)+(a.x-c.x)*(y-c.y))/d
                    return la*a.z+lb*b.z+(1-la-lb)*c.z
            return None
        moved=0; sep=[]; dmax=0.
        for i in range(12,18):
            for v in bases[i][:-1]:   # the last column is the join's base, shared with the fade rows' lining
                z=zf(v.x,v.y)
                if z is None: continue
                if v.z>z-.05: dmax=max(dmax,v.z-(z-.05)); v.z=z-.05; moved+=1
                sep.append(z-v.z)
        print("C16 R2 repair 3 %s: %d lining vertices lowered (largest %.4f); self-check min separation under the fade rows 12-17 %.4f over %d %s"
              %(L,moved,dmax,min(sep) if sep else 9,len(sep),"PASS" if not sep or min(sep)>=.04-1e-5 else "FAIL"))
        assert not sep or min(sep)>=.04-1e-5
R16_REP2_ROWS=None
def closed_return(s,L,lens,head,old,under):
    """Lay the painted skin out from the optical tooling edge, not from a second plan.
    The side starts on the lens foot/end, then shares its upper rail with the crown.
    The unmodified wing and brow grids resume at the fourth original wing station."""
    # band/slab stores outside columns, then inside columns. Use its computed 3D
    # points (including end-height iteration, mean normal, inset, lean and slide).
    def rails(obj):
        v=obj.data.vertices; n=len(v)//22
        return [[v[i*11+j].co.copy() for j in range(11)] for i in range(n)], [
            (v[(n+i)*11+10].co-v[i*11+10].co).normalized() for i in range(n)]
    ic,ni=rails(lens); hc,nh=rails(head)
    # Seat a narrow graphite seal on the unbevelled part of the lens's top face.
    # It has no independent plan, no proud end cap, and ends at the same station.
    def seal(q,n): return q+n*.11+Vector((0,0,.43-.21*ease((q.x+63.7)/1.25)))
    raw=[seal(c[-1],n) for c,n in zip(ic,ni)]
    # The optical tooling has a small change of heading where its normal field
    # turns the corner. Fair the *paint/seal* edge in arclength, not the silver.
    # The other edge of the seal still bears on every real lens station.
    at,ar=along(raw); upper=[]
    for i,q in enumerate(raw):
        weights=[math.exp(-.5*(h/.72)**2) for h in seq(-1.8,1.8,31)]
        p=sum((Vector(at(ar[i]+h))*w for h,w in zip(seq(-1.8,1.8,31),weights)),Vector())/sum(weights)
        v=q.lerp(p,ease(ar[i]/1.1)*ease((ar[-1]-ar[i])/.85)); v.z=q.z
        turn=ease((q.x+63.8)/1.15)
        v.y+=turn*(s*Y(v.x,v.z)-v.y)
        upper.append(v)
    front=[seal(c[-1],n) for c,n in zip(hc[-2:],nh[-2:])]+upper
    normals=nh[-2:]+ni
    # c3 Item 3(a): the photographed wing edge over the lamp is a crisp roll of r 0.45-0.60 (finished) down to a thin dark
    # line on the lamp top (far_lamp.png x 900-980, y 200-260), not a ramp. The front rows keep the natural wing top and
    # the seam blend, roll over I3_R by the plan distance square to the seal edge, then drop I3_V as a face; the seal sinks
    # where the roll needs the depth, never below the lens top + I3_SEAT. Where the wing has no depth above the seal (its
    # outer tip) the rows keep the round-16 ramp (weight g).
    I3_R,I3_V,I3_SEAT,I3_E1=.48,.06,.04,.63
    out,inside=wing_sections[s]; J,xj=n2_join(s,out,inside,upper[-1].x)
    # Below the optical cut, retain the actual original outside AND inside
    # columns. Above it the old extruded front wall ends behind the silver lens.
    j0=next(j for j,p in enumerate(out[0]) if p[2]>17.9)
    start=list(map(Vector,out[0][:j0+1])); foot=start[-1]
    for j in range(j0+1,len(out[0])):
        a=(j-j0)/(len(out[0])-1-j0); p=foot.lerp(upper[-1],a)
        p.x=foot.x+(upper[-1].x-foot.x)*ease(a/.42)
        p.y=s*Y(p.x,p.z); start.append(p)
    tip=upper[-1]; zf=lambda x: ZB(x)+.35; N2_TIPZ[s]=tip.z
    print("BROW A %.2f ahead of the lens tip x %.2f"%(tip.x-BROW_A[s],tip.x))
    assert tip.x-BROW_A[s]>=.80, "lead L2.2 ruling: the brow's start A must stand at least 0.80 ahead of the lens tip"
    theta0=math.asin(1-(zf(tip.x)-tip.z)/shoulder_h(tip.x))
    lower=lambda x:curve(x,[(row[j0][0],row[j0][2]) for row in out[:J+1]])
    def height(x):
        th=theta0+(pi/2-theta0)*ease((x-tip.x)/(xj-tip.x))
        return zf(x)-shoulder_h(x)*(1-sin(th))
    ds=seq(0,1,19); tops=[]; bases=[]; join=[]
    for t in ds:
        x=tip.x+(xj-tip.x)*t
        theta=theta0+(pi/2-theta0)*ease(t)
        h=zf(x)-shoulder_h(x)*(1-sin(theta))
        a=W(x)-2.4+1.86*cos(theta)
        a+=(s*tip.y-(W(tip.x)-2.4+1.86*cos(theta0)))*(1-ease(t))
        col=[]; base=[]
        for j,(v,d,inn) in enumerate(zip(start,out[J],inside[J])):
            i=min(J-1,int(t*J)); f=t*J-i
            if j<=j0:
                col.append(Vector(out[i][j]).lerp(Vector(out[i+1][j]),f))
                base.append(Vector(inside[i][j]).lerp(Vector(inside[i+1][j]),f))
                continue
            xx=v.x+(d[0]-v.x)*t
            mixz=ease((xx-tip.x)/(xj-tip.x))
            f=(v.z-lower(v.x))/(height(v.x)-lower(v.x))*(1-mixz)+(d[2]-out[J][j0][2])/(zf(xj)-out[J][j0][2])*mixz
            z=lower(xx)+f*(height(xx)-lower(xx))
            y=Y(xx,z)
            if j==len(start)-1: y=a
            p=Vector((xx,s*y,z)); col.append(p)
            depth=(d[1]-inn[1])*s
            base.append(p+Vector((0,-s*depth,-.42*f*(1-ease(t)))))
        if t==1: col=list(map(Vector,out[J])); base=list(map(Vector,inside[J]))
        tops.append(col); bases.append(base); join.append(col[-1])
    wing=slab(L+" front wing",out[J:],inside[J:],"fixed","green",.1)
    # Only the bulkhead at the shared section is not a tool edge.
    me=wing.data; bm=bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table()
    weight=me.attributes.new("bevel_weight_edge","FLOAT","EDGE")
    m=len(start); n=len(out[J:]); rim=set(range(m))|set(range(n*m,n*m+m))
    for e in bm.edges:
        i,j=(v.index for v in e.verts)
        weight.data[e.index].value=float(not (i in rim and j in rim) and e.calc_face_angle(0)>.523599)
        if i in rim and j in rim: me.edges[e.index].use_edge_sharp=True
    for poly in me.polygons:
        if all(v in rim for v in poly.vertices): poly.use_smooth=False
    bm.free(); wing.modifiers[0].limit_method="WEIGHT"; weld_slivers(wing)
    # c3 Item 3(b): the front wing's flat top strip (|y| W-2.9..W-2.4 at ZB+.35) stands proud of the round-16 brow
    # (0.08 at the port, fading to 0 by x -55 finished) and the front rows dip 0.03-0.10 below its front cap, so the cap,
    # the strip's inner wall and the lining top show as a notch. One height rule, a function of (x,|y|) only, lifts the
    # brow rows (here), the splice row and the front rows (below), so rows that meet in plan meet in height: ahead of the
    # port the wing top is I3B_E over its own level, which buries the cap; aft of it that lip fades out by 0.55 and the
    # brow meets the strip's inner edge I3B_M below it, running on under the strip at slope I3B_S beyond a plateau of
    # I3B_P*lip. Inboard of the inner edge a quadratic ramp tangent to the row carries the step. The lift fades out
    # 0.3-0.9 ahead of the port and 0.3-1.25 aft of it. Lifts only; the shared join, the seam, the lining, the strip and the C09 port are untouched.
    I3B_M,I3B_W,I3B_E,I3B_S,I3B_P=.003,(.30,1.20),.02/FIN,.25,.30
    yin=lambda x: W(x)-2.9
    lip=lambda x: 1-ease((x-xj-.05)/.5)
    # The lift also fades out aft between build x -59.70 and -58.75, so row old25 (finished x -61.34) and everything aft of
    # it stay exactly as before and every changed face stays inside the Item 3 outer box (finished x <= -61.0).
    reach=lambda x: (1-ease((xj-.3-x)/.6))*(1-ease((x+59.70)/.95))
    def target(x,a):
        # The lip is 1 up to 0.05 aft of the port (continuous across it) and tapers linearly from I3B_P inside the inner
        # edge to 0 at the outer edge, where the strip corner (the shared join) is fixed; aft of the lip the brow runs
        # I3B_M under the strip's inner edge and I3B_S down under the strip.
        w0=lip(x); e=a-yin(x); g=min(1.,max(0.,1-(e-I3B_P)/(.5-I3B_P)))
        return wtop(x,a)+I3B_E*w0*g-(1-w0)*(I3B_M+I3B_S*max(0.,e))
    def along_a(row,a):   # the row's point (x,z) at |y| a, linear between its columns
        for p,q in zip(row,row[1:]):
            pa,qa=s*p[1],s*q[1]
            if min(pa,qa)<=a<=max(pa,qa) and pa!=qa:
                f=(a-pa)/(qa-pa); return p[0]+(q[0]-p[0])*f,p[2]+(q[2]-p[2])*f
        return None
    i3b=[0,0.]
    def lift(row,keep_last,tag=""):
        """New z for every point of one skin row; the last point is kept when it is a shared rail."""
        zs=[p[2] for p in row]; x=row[-1][0]; hit=None
        for _ in range(4):
            hit=along_a(row,yin(x))
            if hit is None: return zs
            x=hit[0]
        yi=yin(hit[0]); rw=reach(hit[0])
        if rw<=0: return zs
        dl=(target(hit[0],yi)-hit[1])*rw
        inb=along_a(row,yi-.5)
        sl=max(1e-3,(inb[1]-hit[1])/.5) if inb else .25
        wd=min(I3B_W[1],max(I3B_W[0],2*max(dl,0.)/sl))
        for n_,p in enumerate(row):
            if keep_last and n_==len(row)-1: continue
            a=s*p[1]; z=p[2]
            if a>=yin(p[0]): zs[n_]=z+max(0.,target(p[0],a)-z)*reach(p[0])
            elif dl>0:
                u=(a-(yi-wd))/wd
                if u>0: zs[n_]=z+dl*u*u
        d=[z-p[2] for p,z in zip(row,zs)]
        if any(abs(v)>1e-9 for v in d):
            i3b[0]+=sum(abs(v)>1e-9 for v in d); i3b[1]=max(i3b[1],max(d))
        return zs
    for ri,row in enumerate(old):
        zs=lift(row,False,"old%d"%ri)
        old[ri]=[(p[0],p[1],z) for p,z in zip(row,zs)]
    # Use the original inboard bonnet seam and the exact rows of the aft brow.
    k=next(k for k,row in enumerate(old) if row[-1][0]>=xj)
    mix=lambda p,q,t: Vector(p).lerp(Vector(q),t)
    f=(xj-old[k-1][-1][0])/(old[k][-1][0]-old[k-1][-1][0])
    end=[mix(p,q,f) for p,q in zip(old[k-1],old[k])]
    endbase=[mix(p,q,f) for p,q in zip(under[k-1],under[k])]
    p0=Vector(old[0][0]); p0.x-=.46; p0.y-=s*.39
    p0.z=bonnet_top(p0.x,abs(p0.y))-.12
    line=[tuple(p0)]+[row[0] for row in old[:k]]+[tuple(end[0])]
    seam,arc=along(line); stop=next(i for i,p in enumerate(line) if p[0]>=tip.x+.45)
    st=arc[stop-1]+(arc[stop]-arc[stop-1])*(tip.x+.45-line[stop-1][0])/(line[stop][0]-line[stop-1][0])
    arcfront=[0.]
    for p,q in zip(front,front[1:]): arcfront.append(arcfront[-1]+(q-p).length)
    top=[]; base=[]
    # Sample the inherited section in its native spacing, flattening ONLY the
    # submerged old cap roll at the splice. This avoids dragging a steep old
    # .12-mm roll across the visible shoulder during the transition.
    oldend=list(end)
    full=Vector(join[-1]); chord=full-end[0]; chord.z=0
    us=[min(1,max(0,(q-end[0]).dot(chord)/chord.length_squared)) for q in end]
    us[-1]=1
    end=[end[0].lerp(full,u) for u in us]
    for j,v in enumerate(end):
        v.z=max(oldend[j].z,target(v.x,s*v.y)) if s*v.y>W(v.x)-2.9 else oldend[j].z   # c3 3(b): the one height rule
    end[-1]=full
    params=[(q,st*d/arcfront[-1],0) for q,d in zip(front,arcfront)]
    params += [(q,st+(arc[-1]-st)*t,t) for q,t in zip(join[1:],ds[1:])]
    fpl=[(q.x,q.y) for q in front]
    w=lambda v:wtop(v.x,s*v.y)
    def rnorm(ir):   # plan normal of the seal edge at front[ir], pointing back over the wing (toward the seam)
        tg=Vector(fpl[min(ir+1,len(fpl)-1)])-Vector(fpl[max(ir-1,0)]); nrm=Vector((tg.y,-tg.x)).normalized()
        return -nrm if nrm.x<0 else nrm   # the wing lies aft of the seal edge (which runs along y); at the tongue the seam start stands over the edge
    def near(v):   # plan distance from v to the seal edge, the edge's roll radius and weight there, and the edge normal
        best=None
        for i in range(len(fpl)-1):
            (ax,ay),(bx,by)=fpl[i],fpl[i+1]; dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
            h=0. if L2<1e-12 else max(0.,min(1.,((v.x-ax)*dx+(v.y-ay)*dy)/L2))
            e=math.hypot(v.x-ax-h*dx,v.y-ay-h*dy)
            if best is None or e<best[0]: best=(e,i,h)
        e,i,h=best; nr=rnorm(i).lerp(rnorm(i+1),h).normalized()
        L=lambda a:a[i]+(a[i+1]-a[i])*h
        return e,L(Rr),L(gg),nr,L(T0),L(K)
    # The wing top as round 16 built it, without the front ramp: the seam blend over the native shoulder (front rows),
    # the join rows and the tops grid unchanged. The roll is cut into the TANGENT of this top taken I3_E1 behind the
    # edge, so the old ramp and the soft lip of the seam blend in front of it are replaced by the top's own slope.
    def natural(q,d,t,u,j):
        p=Vector(seam(d)); v=p.lerp(q,u)
        z=w(v)+(p.z-w(p))*(1-ease(u))
        if t>0: z+=(q.z-w(q))*u**3
        fade=ease5(t)
        if fade:
            last=end[0].lerp(full,u)
            last.z=w(last)+(end[0].z-w(end[0]))*(1-ease(u))+(full.z-w(full))*u**3
            z+=(end[j].z-last.z)*fade
        v.z=z; return v
    field=[[natural(q,d,t,u,j) for j,u in enumerate(us)] for q,d,t in params]+[list(col) for col in tops]
    tris=[]
    for gr in (field[:len(params)],field[len(params):]):
        for i in range(len(gr)-1):
            for j in range(len(gr[i])-1):
                a,b,c,d4=gr[i][j],gr[i+1][j],gr[i+1][j+1],gr[i][j+1]
                tris+=[(a,b,c),(a,c,d4)]
    def zat(x,y):
        P=Vector((x,y))
        for a,b,c in tris:
            if min(a.x,b.x,c.x)>x or max(a.x,b.x,c.x)<x or min(a.y,b.y,c.y)>y or max(a.y,b.y,c.y)<y: continue
            if intersect_point_tri_2d(P,a.xy,b.xy,c.xy):
                d=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y)
                if abs(d)<1e-14: continue
                la=((b.y-c.y)*(x-c.x)+(c.x-b.x)*(y-c.y))/d; lb=((c.y-a.y)*(x-c.x)+(a.x-c.x)*(y-c.y))/d
                return la*a.z+lb*b.z+(1-la-lb)*c.z
        return None
    # Tangent of the top at each seal-edge point (height at the edge T0, slope K rising aft), from the top I3_E1 and
    # I3_E1+.3 behind it; faired along the edge (sigma .5) with the roll weight so neither the tongue (no top behind
    # it) nor the tip (where "behind" climbs the shoulder) steps the line.
    lt=[c[-1].z for c in hc[-2:]+ic]
    Hm=[w(q)-(z+I3_SEAT) for q,z in zip(front,lt)]
    gg=[ease((h-.30)/.25) for h in Hm]
    raw=[]
    for ir,q in enumerate(front):
        nr=rnorm(ir); a=q.xy+nr*I3_E1; b=q.xy+nr*(I3_E1+.3)
        z1=zat(a.x,a.y); z2=zat(b.x,b.y)
        raw.append(None if z1 is None or z2 is None else ((z2-z1)/.3,z1-(z2-z1)/.3*I3_E1-w(q)))
    T0=[];K=[]
    for i,q in enumerate(front):
        sw=sk=sd=0.
        for j,r in enumerate(raw):
            if r is None: continue
            wt=math.exp(-.5*((arcfront[i]-arcfront[j])/.5)**2)*gg[j]
            sw+=wt; sk+=wt*r[0]; sd+=wt*r[1]
        kk,dT=(sk/sw,sd/sw) if sw>1e-6 else (0.,0.)
        K.append(kk); T0.append(w(q)+dT)
    def circ(R,k): return R*(sqrt(1+k*k)-k)   # depth of the face top below the tangent line's edge height
    Rr=[min(I3_R,max(.03,(t-(z+I3_SEAT)-I3_V)/circ(1.,k))) for t,z,k in zip(T0,lt,K)]
    seat=[q.z+(max(z+I3_SEAT,min(q.z,t-circ(R,k)-I3_V))-q.z)*g for q,t,z,R,k,g in zip(front,T0,lt,Rr,K,gg)]
    # c3 3(a) (ruling-a5 1): at the lamp's outer tip the seal drop fell 0.22 -> 0.09 between seal points 21 and 22
    # (a V-step in the seal line). From I3_TIP on, the drop is a Hermite fade in arc length that leaves point 20 with its
    # own drop and slope and reaches 0 with zero slope at point 25, so the seal line descends monotonically into the c2 tip.
    pick=lambda d: next(i for i,a in enumerate(arcfront) if a>=arcfront[-1]-d-1e-8)
    a0,a1=pick(I3_D0),pick(I3_D1); I3_TIP=(a0+1,a1)
    print("N2.1 landmarks side %d: %d columns, ramp start %d, first changed %d, zero end %d"%(s,len(front),a0,I3_TIP[0],a1))
    D=[q.z-z for q,z in zip(front,seat)]
    D0=D[a0]; S0=(D[a0]-D[a0-1])/max(1e-6,arcfront[a0]-arcfront[a0-1]); Lh=arcfront[a1]-arcfront[a0]
    for i in range(I3_TIP[0],a1):
        t_=(arcfront[i]-arcfront[a0])/Lh
        seat[i]=front[i].z-(D0*(2*t_**3-3*t_**2+1)+Lh*S0*(t_**3-2*t_**2+t_))
    print("N2 seal line side %d: z %s monotone %s"%(s," ".join("%.3f"%z for z in seat[a0:]),all(seat[i+1]<=seat[i]+1e-9 for i in range(a0,len(seat)-1))))
    print("I3 roll: dT "+" ".join("%.2f"%(t-w(q)) for t,q in zip(T0,front))+" | K "+" ".join("%.2f"%k for k in K))
    print("I3 roll: R "+" ".join("%.2f"%R for R in Rr)+" | g "+" ".join("%.2f"%g for g in gg))
    sealed=[Vector((q.x,q.y,z)) for q,z in zip(front,seat)]
    seal_face=[[c[-1]+n*.085-Vector((0,0,.055)),q] for c,n,q in zip(hc[-2:]+ic,normals,sealed)]
    gasket=slab(L+" indicator top landing",seal_face,[[p+n*.32 for p in row] for row,n in zip(seal_face,normals)],"fixed","black",0)
    for poly in gasket.data.polygons: poly.use_smooth=poly.index<len(front)-1
    def drop(e,R): return R-sqrt(max(0.,R*R-(R-e)**2)) if e<R else 0.
    for ir,(q,d,t) in enumerate(params):
        p=Vector(seam(d)); row=[]; inner=[]
        uu=list(us); g=0.
        if t==0:
            g=gg[ir]; R=Rr[ir]; D=(q-p).xy.length
            nrm=rnorm(ir)
            span=max(1e-6,D*abs((p-q).xy.normalized().dot(nrm))) if D>1e-9 else 1e-6
            sc=min(1.,.8*span/R)
            ur=[1-R*sc*(1-sin(pi/2*(j-5)/4))/span for j in range(5,10)]
            ur=[us[j]/us[5]*ur[0] for j in range(5)]+ur+[1.]
            uu=[a+(b-a)*g for a,b in zip(us,ur)]
            nin=Vector((nrm.x*.35,nrm.y*.35,-.10))
            # c3 3(a) tongue: row 0 is the wing's inner boundary. Its lining must stay under its own skin row, or the
            # shallow roll lining surfaces inboard of the wing (under the lamp landings) and shows from above.
            if ir==0: nin=Vector((0,0,-.10))
        # Cross profiles follow the native elliptical shoulder. Corrections vanish
        # at both rails; those rails, not overlapping slabs, own the aperture.
        for j in range(len(end)):
            u=uu[j]
            v=p.lerp(q,u)
            if t==0:
                e,Rv,gv,nr,t0,kv=near(v)
                if ir>=I3_TIP[0]: gv=g   # ruling-a5 1: the tip rows blend the c2 ramp and the roll by their own weight only
                zn=w(v)+(p.z-w(p))*(1-ease(u))
                zt=zn
                if e<I3_E1:
                    # circle of radius Rv tangent to the vertical face at e=0 and to the line t0+k*e at et
                    et=Rv*(1-kv/sqrt(1+kv*kv))
                    if e<et: zt=t0+kv*Rv-Rv*sqrt(1+kv*kv)+sqrt(max(0.,Rv*Rv-(e-Rv)**2))
                    else: zt=t0+kv*e+(zn-t0-kv*e)*ease((e-et)/(I3_E1-et))
                v.z=zn+(seat[ir]-w(q))*u**3*(1-g)+gv*ease(u/.25)*(zt-zn)
                if j==len(end)-1: v.z=seat[ir]
            else:
                v.z=w(v)+(p.z-w(p))*(1-ease(u))+(q.z-w(q))*u**3
            # Recover the existing brow section gradually at its native station.
            # Pull only the final narrow fraction into the unchanged wing cap.
            fade=ease5(t)
            if fade:
                # Carry the measured end profile back along the same two rails,
                # rather than pulling intermediate stations aft toward xj.
                last=end[0].lerp(full,u)
                last.z=w(last)+(end[0].z-w(end[0]))*(1-ease(u))+(full.z-w(full))*u**3
                v.z+=(end[j].z-last.z)*fade
            row.append(v)
            # Return folds inward below the visible edge; never hang a vertical
            # print wall in front of the lens. Only the aft original slab is deep.
            n=Vector((.24,-s*.17,-.52))
            if t==0 and j>5: n=n.lerp(nin,g*(j-5)/5)
            inner.append(v+n.lerp(endbase[j]-end[j],fade))
        if t>0 or q==front[-1]:
            ii=min(range(len(join)),key=lambda i:(q-join[i]).length_squared)
            row[-1]=join[ii]; inner[-1]=bases[ii][-1]
        if t>0:
            zs=lift([tuple(v) for v in row],True,"t%.3f"%t)
            for v,z in zip(row[:-1],zs[:-1]): v.z=z
        top.append(row); base.append(inner)
    # c3 3(a) tongue: row 1 runs along the seal edge (its points lie on the edge segment front[0]-front[1]), so the
    # roll's edge distance is 0 for every column and the row fell to seal height, a groove between rows 0 and 2.
    # Row 1 takes the plan-weighted height of rows 0 and 2 at each column; its seam point and seal points stay.
    for j in range(1,len(end)-2):
        a,b,c=top[0][j],top[1][j],top[2][j]
        da=(b.xy-a.xy).length; dc=(c.xy-b.xy).length
        dz=a.z+(c.z-a.z)*da/max(1e-9,da+dc)-b.z; b.z+=dz; base[1][j].z+=dz
    print("I3 tongue row 1 %s: "%L+" ".join("%.3f"%v.z for v in top[1]))
    if N2_RET and R16_REP: c16_repairs(s,L,top,base,tops,bases,params)
    if N2_RET and F4_DZ:
        _seen={}
        for _i in range(48,57):
            _v=base[_i][-1]
            if id(_v) not in _seen: _seen[id(_v)]=_v; _v.z-=F4_DZ
        def _grid(g):
            V=[];F=[]
            for i in range(len(g)-1):
                for j in range(len(g[0])-1):
                    a,b,c,d=g[i][j],g[i+1][j],g[i+1][j+1],g[i][j+1]
                    for t in ((a,b,c),(a,c,d)): k=len(V); V+=[Vector(q) for q in t]; F.append((k,k+1,k+2))
            return V,F
        _sv,_sf=_grid(top); _lv,_lf=_grid(base); _key=lambda v:tuple(round(c,7) for c in v)
        _nx=sum(1 for i,j in BVHTree.FromPolygons(_sv,_sf,epsilon=0).overlap(BVHTree.FromPolygons(_lv,_lf,epsilon=0)) if not ({_key(_sv[k]) for k in _sf[i]}&{_key(_lv[k]) for k in _lf[j]}))
        _U={tuple(v) for r in top+base for v in r}; _kd=KDTree(len(_U)); [_kd.insert(Vector(u),n) for n,u in enumerate(_U)]; _kd.balance()
        _dup=sum(1 for u in _U for _,_,d in _kd.find_range(Vector(u),1e-5) if d>0)//2
        print("C18 F4 %s: %d shared join-base vertices lowered %.2f (rows 48-56); skin x lining crossings %d; duplicate vertices within 1e-5 %d"%(L,len(_seen),F4_DZ,_nx,_dup))
        assert _nx==0 and _dup==0, "C18 F4 self-check"
    top+=old[k:]; base+=under[k:]
    print("I3B %s: %d points lifted, largest %.3f"%(L,i3b[0],i3b[1]))
    # The return and the fore-wing are ONE solid. Stitch their outer AND inner
    # rail indices; generate walls only on the perimeter of the combined sheet.
    vertices=[]; faces=[]; lookup={}; border={}; exterior=[]
    def vid(p):
        key=tuple(p)
        if key not in lookup: lookup[key]=len(vertices); vertices.append(key)
        return lookup[key]
    for skin,lining in ((top,base),(tops,bases)):
        a,b=([[vid(v) for v in row] for row in g] for g in (skin,lining))
        for i in range(len(a)-1):
            for j in range(len(a[0])-1):
                ij=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
                surf=[a[k][h] for k,h in ij]; back=[b[k][h] for k,h in ij]
                exterior.append(len(faces)); faces.extend([surf,back[::-1]])
                for h in range(4):
                    v,w=surf[h],surf[(h+1)%4]; key=tuple(sorted((v,w)))
                    if key in border: del border[key]
                    else: border[key]=[v,w,back[(h+1)%4],back[h]]
    rep=sum(len(set(f))<len(f) for f in faces+list(border.values()))
    assert rep==0, f"{L} wing front top: {rep} faces with a repeated vertex (collapsed rows)"
    cap=mesh(L+" wing front top",vertices,faces+list(border.values()),"fixed","green")
    # Keep the outside smooth without averaging its perimeter with its backing.
    me=cap.data; normals=[(0,0,0)]*len(me.loops); sums={}
    for f in exterior:
        poly=me.polygons[f]
        for j,v in enumerate(poly.vertices):
            p=me.vertices[v].co; a=me.vertices[poly.vertices[j-1]].co-p; b=me.vertices[poly.vertices[(j+1)%4]].co-p
            sums[v]=sums.get(v,Vector())+poly.normal*a.angle(b,0)
    for f in exterior:
        for li in me.polygons[f].loop_indices: normals[li]=tuple(sums[me.loops[li].vertex_index].normalized())
    me.normals_split_custom_set(normals)
dense=[]
def swap_mesh(dst,src):   # dst takes src's mesh (and keeps its own name, group and modifiers); src is dropped from the build
    old=dst.data; dst.data=src.data; dst.data.name=dst.name
    for g in groups.values():
        g[:]=[(o,c) for o,c in g if o is not src]
    bpy.data.objects.remove(src); bpy.data.meshes.remove(old)
for s,L in SIDES:
    weld_slivers(band(L+" nose panel jamb landing",part(LP,GY,27.15,s,14),(lambda x,y: shelf28(x,y)-.10) if C28_FACE else 16.8-D18,GT,2.0,c="green",lean=NOSE_LD,zl=16.8,mirror=False),4e-4)   # the beak's landing: it sits 0.24 above
    if C33_FACE:   # c33 M7 fg33: a 4.4 x 1.7 lens centred at the c32 centre (|y| 16.97, z 8.90 finished), recessed 0.30 behind a 0.45
        # satin frame (outer 5.3 x 2.6) on the va33 face. Grooves: ruled fallback F1 (4 x 0.45 grooves do not fit a 1.7 lens).
        # Plan y (design) are set so the faces land on the finished targets after the inward offset; the window is a step in the
        # frame's own face at exact columns and rows (the valance is one surface, so the frame is built up 0.36 proud of it and the
        # window floor is 0.04 proud), and the lens fills it 0.02 proud of the window floor.
        FG33=dict(f0=14.36,f1=19.84,w0=14.81,w1=19.38,z0=7.60/FIN,z1=10.20/FIN,wz0=8.05/FIN,wz1=9.75/FIN)
        def _ny(y):
            d=(xof(FBf,y+.05)-xof(FBf,y-.05))/.1; return abs(d)/sqrt(1+d*d)
        _t0=FG33["w0"]-.26*_ny(FG33["w0"]); _t1=FG33["w1"]-.26*_ny(FG33["w1"])
        def _win(y,z): return _t0-.005<=abs(y)<=_t1+.005 and FG33["wz0"]-1e-6<=z<=FG33["wz1"]+1e-6
        _fys=sorted(set([round(v,4) for v in seq(FG33["f0"],FG33["w0"]-.03,5)+seq(FG33["w0"],FG33["w1"],41)+seq(FG33["w1"]+.03,FG33["f1"],5)]))
        _fzs=lambda x,y,lo,hi: [lo,(lo+FG33["wz0"]-.03)/2,FG33["wz0"]-.03]+seq(FG33["wz0"],FG33["wz1"],7)+[FG33["wz1"]+.03,(FG33["wz1"]+.03+hi)/2,hi]
        band(L+" fog lamp",partys(FBf,seq(FG33["w0"],FG33["w1"],41),s),FG33["wz0"],FG33["wz1"],.5,c="silver",mirror=False,out=-.26,inset=lambda x,y,z: lower33(x,y,z)-.02/FIN,sub=1,nz=8,r=.06)
        band(L+" fog lamp frame",partys(FBf,_fys,s),FG33["z0"],FG33["z1"],.5,c="silver",mirror=False,out=-.26,sub=1,zs=_fzs,r=0,
             inset=lambda x,y,z: lower33(x,y,z)+(0.0 if _win(y,z) else -.32/FIN))
        if s>0: print("C33 M7 fg33: frame plan %.2f-%.2f, window %.2f-%.2f (design), z %.3f-%.3f / window %.3f-%.3f; the frame stands 0.36 proud of the valance, the lens 0.30 behind its face (the valance is one surface, so the recess is built up, not cut), grooves F1 (none)"%(FG33["f0"],FG33["f1"],FG33["w0"],FG33["w1"],FG33["z0"],FG33["z1"],FG33["wz0"],FG33["wz1"]))
    elif C28_FACE:   # c28 2A-8: 1.0 further outboard (z frozen) and 3 horizontal V flutes (0.30 wide, 0.10 deep) on the lens
        C28_FOGFL=0   # §6 fallback: the 3 flutes (0.30 V, 0.10 deep) cut behind the frame's face and read as black slats, so they are omitted
        if C28_FOGFL:
            _fc=[7.65+1.65*k/4 for k in (1,2,3)]
            _fin=lambda x,y,z: lower_in(x,y,z)+sum(.10*max(0.0,1-abs(z-c)/.15) for c in _fc)
            band(L+" fog lamp",part(FBf,14.6,19.4+1.0/FIN,s,27),7.65,9.30,.5,c="silver",mirror=False,out=-.22,inset=_fin,sub=1,
                 zs=lambda x,y,lo,hi: [lo]+[z for c in _fc for z in (c-.15,c,c+.15)]+[hi],crisp=lambda i,j,m: 1<=j<=m-2)   # flute rows unbevelled (a 0.12 radius on 0.15 rows collapses)
        elif C31_NOSE: band(L+" fog lamp",part(FBf,14.6,19.4+1.0/FIN,s,27),7.85,9.60,.5,c="silver",mirror=False,out=-.22,inset=lower_in,sub=1,nz=4)   # c31 N7 (fix: the lens back in c30's satin silver) in a bright 0.45 ring (the frame is a solid plate, so the lens stays 0.04 proud of it)
        else: band(L+" fog lamp",part(FBf,14.6,19.4+1.0/FIN,s,27),7.65,9.30,.5,c="silver",mirror=False,out=-.22,inset=lower_in,sub=1,nz=4)
    else: band(L+" fog lamp",part(FBf,14.6,19.4,s,23),*((7.65,9.30) if C14_2 else (9.1-N1_DZ,11.1-N1_DZ)),.5,c="silver",mirror=False,out=-.22,inset=lower_in,sub=1,nz=4)
    if C33_FACE: pass
    elif C31_NOSE: band(L+" fog lamp frame",part(FBf,14.15,19.85+1.0/FIN,s,29),7.40,10.05,.5,c="silver",mirror=False,out=-.26,inset=lower_in,sub=1,nz=4)   # c31 N7: a bright 0.45 ring, 0.5 taller (the dam's bottom 7.35 holds its foot)
    else: band(L+" fog lamp frame",part(FBf,14.2,19.8+(1.0/FIN if C28_FACE else 0),s,25+(4 if C28_FACE else 0)),*((7.40,9.55) if C14_2 else (8.8-N1_DZ,11.4-N1_DZ)),.5,c="black",mirror=False,out=-.26,inset=lower_in,sub=1,nz=4)   # the lens stands .04 proud of its frame
    _OLD31[0]=1
    if C28_FACE:   # c28: the wing brow follows the dropped lamp tops, so the panel stops at |y| 26.0 under it (no new crossing)
        band(L+" nose panel",part(LP,YN,26.0,s,12),lambda x,y: min(GT-.2,land(x,y)-.4),land,2.0,c="green",lean=NOSE_LD,zl=18.2,mirror=False)
    else: band(L+" nose panel",part(LP,YN,27.15,s,12),lambda x,y: min(GT-.2,land(x,y)-.4),land,2.0,c="green",lean=NOSE_LD,zl=18.2,mirror=False)
    _OLD31[0]=0
    # The black surround shows as a thin outline and as the divide between headlamp and indicator (|y| 21.6-21.9).
    side_plan=lambda ys,ext=EXT: partys(LP,ys,s)+[(x,s*y) for x,y in ext]
    # Item 3's E3 clearance (E3C in CLR) drops the junction's top by .65 just before the lens's inner climb, a concave corner
    # tighter than the full tool radius: the unclamped bevel folded over itself there (14 self-crossings). The top row of the
    # junction segment YL0-.6..YL0-.25 (columns 3-6) keeps a sharp edge instead; every other edge keeps its radius.
    SURR_CRISP=lambda i,j,m: j==m-1 and 3<=i<=6
    # c2 L2.5 item 2: under the lens the photographs show body paint, not black. The surround is black over the junction GY..YL0
    # (full height, surround_lo..LT) and above lamp_lo outboard of it; below lamp_lo a green chin of the same plan and face.
    lands=[weld_slivers(band(L+" lamp surround",side_plan(JUN+HL+IND,EXT_S),surround_lo,LTc if (C19 or C28_FACE) else LT,.5,c="black",lean=NOSE_LD,zl=18.2,mirror=False,out=.08,inset=surround_in,zq=corner_q,nz=6,slide=lamp_slide,soft=LSOFT,clamp=bool(C18_A),crisp=SURR_CRISP,split=(JC,lamp_lo,L+" lamp chin","green",3)))]   # one band surround_lo..LT, full tool radius; from YL0 (column JC) out, the part below lamp_lo is cut off as the green chin   # the brow stands on these; the surround fills the wedge between the lens's arc and the lip
    for n,ys in (("headlamp",HL),("indicator",IND)):
        plan=side_plan(ys) if n=="indicator" else partys(LP,ys,s)
        hi_f,in_f,nzs=(head_hi,head_in,25) if n=="headlamp" else (LTF,ind_in,41)
        hat=head_hi_at if n=="headlamp" else None
        # closed_return() reads the lens's columns as 11 rows each, so the lens is first built at 11 rows; the dense one that
        # carries the dome finely replaces its mesh once the wing has been laid out from it (same outline, same rails).
        optic=weld_slivers(band(L+" "+n,plan,lamp_lo,hi_f,.6,c="silver",lean=NOSE_LD,zl=18.2,mirror=False,out=.15,inset=in_f,nz=11,zq=corner_q,slide=lamp_slide,soft=LSOFT,sub=2,hi_at=hat),4e-4)
        if C28_FACE: in_f=head28_in if n=="headlamp" else ind28_in
        dense.append((optic,lambda plan=plan,hi_f=hi_f,in_f=in_f,nzs=nzs,n=n,hat=hat: weld_slivers(band(L+" "+n+" dense",plan,lamp_lo,hi_f,.6,c="silver",lean=NOSE_LD,zl=18.2,mirror=False,out=.15,inset=in_f,zs=lambda x,y,lo,hi,k=nzs: seq(lo,hi,k),zq=corner_q,slide=lamp_slide,soft=LSOFT,sub=2,hi_at=hat),4e-4)))
        if n=="headlamp": head=optic
        if shell_only and n=="indicator": continue
        lands.append(weld_slivers(band(L+" "+n+" top landing",plan,lambda x,y: hi_f(x,y)-.2,LTLc,.6,c="black",lean=NOSE_LD,zl=18.2,mirror=False,out=.10,nz=2,inset=strip_in,zq=corner_q,slide=lamp_slide,soft=LSOFT,sub=2),4e-4))   # its face stands .05 behind the lens's, so the two never share a plane where the strip overlaps the lens top
    top,base=brow_grid(s,surface_tree(*lands))
    if shell_only: closed_return(s,L,optic,head,top,base)
    else: slab(L+" wing front top",top,base,"fixed","green",.06)
    for low,make in dense: swap_mesh(low,make())
    dense.clear()
# F2 (round 16): the wing's lower front end stood 0.4-0.5 proud of the bumper's corner as a square end wall under the indicator
# (x -67.46 finished). Over its last WT_RUN the wing's outer skin tucks in on to the bumper's surface (WT_IN inside it), so the
# painted corner runs from the bumper on to the wing as one faired face with only the shut line between them.
WT_RUN, WT_IN = 1.2/FIN, .03
def tuck_wing_end(L):
    wing=bpy.data.objects[L+" wing front top"]; tree=surface_tree(bpy.data.objects["Front bumper"])
    me=wing.data; x_end=min(v.co.x for v in me.vertices)
    for v in me.vertices:
        x,y,z=v.co
        w=1-ease((x-x_end)/WT_RUN)
        if w<=0 or abs(y)<20: continue
        sg=1 if y>0 else -1
        hit=tree.ray_cast(Vector((x,sg*40.0,z)),Vector((0,-sg,0)))
        if hit[0] is None: continue
        yb=abs(hit[0].y)-WT_IN
        if abs(y)>yb: v.co.y=sg*(abs(y)-w*(abs(y)-yb))
    me.update()
if shell_only:
    for s,L in SIDES: tuck_wing_end(L)
# The strip is the rear extreme (x 75), 1.12 below the lamps, and runs on to the arch.
rear_section=[(9.05,2.55),(9.45,1.80),(10.3,1.15),(11.6,.77),(13.0,.48),(14.6,.30),
              (15.25,.39),(16.0,.15),(16.9,.08),(17.65,.2),(18.0,.38)]
def end_at_arch(o):
    for v in o.data.vertices:
        x,y,z=v.co
        if x<58:
            end=AX[1]+sqrt(max(0,AR**2-(z-ARC_Z)**2))+.06
            v.co.x+=(end-53.15)*min(1,(58-x)/(58-53.15))
    o.data.update()
    return weld_slivers(o)
# The underside sweeps up and tucks in round the corners (owner's photographs): the section rows keep their shape and are
# lifted by rlift(), so rinset() reads the section at the row's original height.
def rlift(x,y,z): return 1.2*ease((abs(y)-16)/8)*ease((x-60)/10)*(1-ease((z-9.05)/5.55))
# The tuck is capped at .5: more leaves under 1.2 mm radius beneath the R5 corner's bevel and folds the surface.
# c30 T6: the underside kicks up aft of finished x 61 (S bottom-edge columns). The rows below the rubber moulding's foot are
# re-spaced linearly between the new bottom and that foot, so the section keeps its shape and nothing moves above the foot.
ZUS30=[(61.0,9.23),(63.4,10.00),(65.4,10.63),(67.4,11.41),(69.4,12.25),(70.4,12.81),(71.4,14.30),(72.4,15.6)]
_C30ZB={}
def c30_zb(x,y):   # design plan point -> (c29 bottom, new bottom, moulding foot), design
    k=(x,y)
    if k not in _C30ZB:
        zb0=9.05+rlift(x,y,9.05); zm=13.7+trimrise(x,y); yf=abs(y)*S_BAKE
        w=1. if yf>=23.2 else ease((yf-13)/(23.2-13))   # c30: across the tail face it falls back to c29's bottom by |y| 13
        if C31_FIX: w*=1-ease5((yf-21.6)/2.4)   # c31 FIX1: outboard of the pipe the edge returns to c27's z by |y| 24 (starting at 21.6, clear of the tail panel corner's tidy ray at 20.4) (no scallop at the corners)
        zt=ncurve(min(x*S_BAKE+X_BAKE,72.4),ZUS30)/S_BAKE
        zb=min(zb0+max(0.,zt-zb0)*w,zm-.45/S_BAKE)   # a 0.45 bead of cover stays under the moulding
        zb=max(zb0,zb)
        if CAP34[0]:   # c34 M4: the tail cap only ever lowers the bottom, never below c29's zb0
            xf,ys=x*S_BAKE+X_BAKE,y*S_BAKE
            zb=zb-(zb-max(zb0,min(zb,zcap34(ys)/S_BAKE)))*ease5((xf-67.6)/1.0)*(1-ease5((abs(ys)-23.2)/1.2))
        _C30ZB[k]=(zb0,zb,zm)
    return _C30ZB[k]
CAP34=[False]
def zcap34(yf):   # finished: the pipe side arches to 11.32 over the pipe
    if yf<0: return 10.40+.92*(1-ease5((abs(yf+19.7)-2.0)/1.0))
    return 10.40
def c30_map(x,y,z):
    zb0,zb,zm=c30_zb(x,y)
    return z if zb<=zb0+1e-9 or z>=zm else zb+(z-zb0)*(zm-zb)/(zm-zb0)
def c30_unmap(x,y,z):
    zb0,zb,zm=c30_zb(x,y)
    return z if zb<=zb0+1e-9 or z>=zm else zb0+(z-zb)*(zm-zb0)/(zm-zb)
def rinset(x,y,z):
    if C30_TAIL: z=c30_unmap(x,y,z)
    zo=z
    for _ in range(6): zo=z-rlift(x,y,zo)
    # R3: the cover's top 0.8 steps out to the quarter above the groove (it stood 0.3 inside it on the side)
    return curve(zo,rear_section)+.5*ease((abs(y)-16)/8)*(1-ease((zo-9.05)/3.0))-(RB_OUT+.16*(1-ease((x-53.15)/3)))*(1-ease((x-56)/8))*ease((abs(y)-24)/2)*ease5((zo-RB_TOP+.8)/.8)
RB_OUT=.29
def rear_cover(name,plan): return end_at_arch(band(name,plan,9.05,RB_TOP,2.0,c="green",C=(40,0),out=-.2,inset=rinset,
                 zs=(lambda x,y,lo,hi:[c30_map(x,y,z+rlift(x,y,z)) for z in seq(lo,hi,27)]) if C30_TAIL else
                    (lambda x,y,lo,hi:[z+rlift(x,y,z) for z in seq(lo,hi,27)])))
RS0,RS1=14.75,15.3   # the chrome is level with the door chrome at the arch ...
RISE=.75   # ... and climbs to this much higher on the tail: the real rear chrome sits ~1 mm above the door chrome (side photographs)
def rrise(x): return RISE*ease((x-54)/16)   # a gentle 2.5 degree sweep behind the arch, level across the tail face, so the line never steps
def trimrise(x,y):
    if not shell_only:return rrise(x)
    # Closed exterior: lift both corner trim pieces together; keep the centre and arch ends fixed.
    old=rrise(x)+(.85/1.02002)*ease5((x-58)/11)*ease5((abs(y)-8)/(23-8))
    # R6: along the side the strip is one straight rise, centre 15.8 -> 16.7 finished over x 48 -> 71 finished; it hands over
    # to the tail's lifted corner round the bumper's plan corner.
    x0,x1=(48+1.5018)/1.02002,(71+1.5018)/1.02002
    lin=(15.8/1.02002-(RS0+RS1)/2)+(16.7-15.8)/1.02002*max(0.,min(1.,(x-x0)/(x1-x0)))
    w=ease5((x-x1)/3.5)
    return lin*(1-w)+old*w
_RB_HOME={}
def trimhome(x,y):   # c10 R1: the chrome and rubber keep c9's heights at their homologous c9 station
    k=(x,y)
    if k not in _RB_HOME: _RB_HOME[k]=trimrise(x,y) if R1_FB>=3 else trimrise(*RB_HOME(x,y))
    return _RB_HOME[k]
# c12 R1.3: the cover and the rubber take a section x move (finished mm, + aft) keyed on the height below the chrome's top
# at the same |y| (h = z_strip_top(|y|) - z, finished; photo-side rows at |y| 9), PCHIP in h and held beyond its ends. The
# strip itself takes none: its outer track is rb_plan. As in c11 the move fades out forward of design x 69 (nothing at 62).
R1_H=[0.,.52,1.55,2.59,4.66,6.22,6.74,7.25]
R1_DX=[-1.00,-.38,-.34,0.,.31,-.26,-.95,-1.20]
_r1dxh,_=_pchip(R1_H,R1_DX)
_ZTOP={}
def r1_ztop(x,y):   # design point -> design z of the chrome's top at that |y| (on the plan; along the side run forward of it)
    yf=abs(y)*S_BAKE; sg=1 if y>=0 else -1; on=yf<28.357-1e-6
    k=("p",round(yf,4)) if on else ("s",round(x,3))
    if k not in _ZTOP: _ZTOP[k]=RS1+(trimhome((rb_plan(yf)-X_BAKE)/S_BAKE,sg*abs(y)) if on else trimhome(x,sg*27.8))
    return _ZTOP[k]
# The ruled h values are measured below z 17.84 finished at |y| 9 (the v1210 row there); the model's chrome top at |y| 9 stands
# lower, so h is read from it raised by that constant, and still follows its rise with |y|.
_R1_HOFF=17.84/S_BAKE-r1_ztop((rb_plan(9.0)-X_BAKE)/S_BAKE,9.0/S_BAKE)
def r1_dx(x,y,z):   # design in, design out
    if R1_FB>0: return 0.
    h=min(max((r1_ztop(x,y)+_R1_HOFF-z)*S_BAKE,R1_H[0]),R1_H[-1])
    return _r1dxh(h)/S_BAKE*ease((x-62)/7)
def r1_shift(o):
    for v in o.data.vertices: v.co.x+=r1_dx(*v.co)
    o.data.update(); return o
print("c12 R1 chrome top at |y| 9: z %.3f finished; h datum offset %.3f finished"%(r1_ztop((rb_plan(9.0)-X_BAKE)/S_BAKE,9.0/S_BAKE)*S_BAKE,_R1_HOFF*S_BAKE))
r1_shift(rear_cover("Rear bumper cover",RBf))
def r1_inner_corner():
    if R1_FB>=3: return
    # c11/c12 R1.4: the tail panel inner and both inner corners follow the cover: every vertex takes the cover's own x move (its
    # outer face, new against c9's, read along x at the vertex's |y| and its height held to finished z 11.3-18.0; the nearest
    # hit within 4 mm of height where the ray misses), so the panel stays behind the cover.
    ref=rear_cover("c9 rear bumper cover (reference)",[(x-.25*(1-ease((y-16)/10)),y) for x,y in RB_C9])
    new=bpy.data.objects["Rear bumper cover"]
    def tree(o): return BVHTree.FromPolygons([v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    tn,tr=tree(new),tree(ref)
    def face_x(t,y,z):
        h=t.ray_cast(Vector((90,y,z)),Vector((-1,0,0)))[0]; return None if h is None else h.x
    def follow(y,z):
        z=min(max(z,11.3/S_BAKE),18.0/S_BAKE)
        for dz in [0]+[s*k*.1/S_BAKE for k in range(1,40) for s in (-1,1)]:
            a,c=face_x(tn,y,z+dz),face_x(tr,y,z+dz)
            if a is not None and c is not None: return a-c
        return 0.
    for o in [bpy.data.objects[n] for n in ("Tail panel inner","Tail panel inner corner","Tail panel inner corner.001")]:
        ds=[]
        for v in o.data.vertices:
            d=follow(v.co.y,v.co.z); v.co.x+=d; ds.append(d)
        o.data.update()
        print("c12 R1 follow",o.name,"%d vertices dx %.4f..%.4f design"%(len(ds),min(ds),max(ds)))
    # the ruled escalation (the corner following the cover's inner face minus 0.10) is not built: that face lies at x 69.8-70.4
    # here, ahead of the corner's fixed fore vertices (71.35 / 72.1), so it would turn the prism inside out
    for o in [bpy.data.objects[n] for n in ("Tail panel inner corner","Tail panel inner corner.001")]:
        for v in o.data.vertices:
            h=tn.ray_cast(Vector((60,v.co.y,v.co.z)),Vector((1,0,0)))[0]
            print("c10 R1 inner corner",o.name,"vertex (%.3f, %.2f, %.2f): cover inner face %s"%(v.co.x,v.co.y,v.co.z,None if h is None else round(h.x,3)))
    for g in groups.values(): g[:]=[(o,c) for o,c in g if o!=ref]
    me=ref.data; bpy.data.objects.remove(ref,do_unlink=True); bpy.data.meshes.remove(me)
r1_inner_corner()
def c21_i3_dx(xf,zf):   # finished in, finished out: the ruled lower-cover field dx = A(z) s(x)
    zlo=C21_I3_ZLO
    if zf>=15.5 or zf<=zlo: A=0.
    elif zf>=13.49: A=.63*(1+math.cos(math.pi*(zf-13.49)/(15.5-13.49)))/2
    elif zf<=11.80: A=1.04*(1-math.cos(math.pi*(zf-zlo)/(11.80-zlo)))/2
    else: A=1.04+(zf-11.80)*(.63-1.04)/(13.49-11.80)
    return A*ease((xf-67)/(72.3-67))
def c21_i3_cap(xf):   # identity below the knee, smooth (C1) and monotone above it, never past the limit
    k,L=C21_I3_CAP
    return xf if xf<=k else k+(L-k)*math.tanh((xf-k)/(L-k))
def c21_i3_apply(_o):
    _me=_o.data
    _n0=[p.normal.copy() for p in _me.polygons]; _dmax=0.; _ncap=0
    for v in _me.vertices:
        xf,zf=v.co.x*S_BAKE+X_BAKE,v.co.z*S_BAKE
        xn=xf+c21_i3_dx(xf,zf); xc=c21_i3_cap(xn); _ncap+=xc!=xn
        v.co.x=(xc-X_BAKE)/S_BAKE; _dmax=max(_dmax,xc-xf)
    _me.update()
    for X0,Z0,D in ((72.90,13.49,.63),(72.32,11.80,1.04)): assert abs(c21_i3_dx(X0,Z0)-D)<=.02,(X0,Z0,c21_i3_dx(X0,Z0))
    for z in seq(C21_I3_ZLO-1,16.5,111):
        assert c21_i3_dx(66.9,z)==0.
        xs=[c21_i3_cap(x+c21_i3_dx(x,z)) for x in seq(60,75,301)]; assert all(b>=a for a,b in zip(xs,xs[1:])),("not monotone",z)
    for x in seq(60,75,31): assert c21_i3_dx(x,15.5)==0. and c21_i3_dx(x,C21_I3_ZLO)==0.
    _flip=sum(1 for p,n in zip(_me.polygons,_n0) if n.length>.5 and p.normal.dot(n)<=0); assert _flip==0,("face flips",_flip)
    print("C21 I3 %s: max dx %.3f finished, %d vertices capped, max x %.4f finished, 0 face flips"%(
        _o.name,_dmax,_ncap,max(v.co.x for v in _me.vertices)*S_BAKE+X_BAKE))
if C21_I3: c21_i3_apply(bpy.data.objects["Rear bumper cover"])
# R3: a dark web 0.20 behind the cover's face closes the groove between the cover and the quarters (and the slot under the lid).
end_at_arch(band("Rear groove web",[(58.6,27.8),(55.5,27.8),(53.15,27.65)],RB_TOP-.25,QF+.25,.6,c="black",C=(40,0),out=-.2-.196,inset=rinset,mirror=False))
end_at_arch(band("Rear groove web",[(58.6,-27.8),(55.5,-27.8),(53.15,-27.65)],RB_TOP-.25,QF+.25,.6,c="black",C=(40,0),out=-.2-.196,inset=rinset,mirror=False))
r1_shift(end_at_arch(band("Rear bumper rubber moulding",RB,lambda x,y:13.7+trimhome(x,y),lambda x,y:15.2+trimhome(x,y),1.0,C=(40,0),r=.28,c="green" if C31_FIX else "black",   # c31 FIX2 (fallback F2): body colour, so the concave band reads as the photo's body recess
                 inset=lambda x,y,z:.12+.4*(z-14.45-trimhome(x,y))**2,nz=9)))
end_at_arch(band("Rear bumper rubbing strip",RB,lambda x,y:RS0+trimhome(x,y),lambda x,y:RS1+trimhome(x,y),.8,c="silver",C=(40,0)))
# Two black pads between the chrome strip and the cover's top edge (straight rear photograph: 4.7 either side of the centre,
# 2.1 wide, .6 tall), and the tailpipe on the car's left, emerging from under the bumper cover.
for s,L in SIDES:
    r1_shift(weld_slivers(band(L+" rear bumper pad",partys(RBf,seq(3.65,5.75,4),s),16.1+RISE,16.7+RISE,.6,"fixed","black",C=(40,0),
                      inset=rinset,out=.05,mirror=False,r=.12,nz=3)))
def pipe_rows(profile,yc,zc,n=24): return [[(x,yc+r*cos(t),zc+r*sin(t)) for t in seq(0,2*pi,n+1)[:-1]] for x,r in profile]
# The pipe's top is buried 1.2 in the cover's underside at its front end; that is its only support: nothing else reaches it.
# Round 15: a plain tube, 2.4 across, whose tip stands 1.0 past the cover's lower edge (73.4 at the pipe's top) and never past x 75.
# c10 R1: the photographed pipe ends at finished x 71.20 (photo-side u 3212), its rim centre at v 1365 (S5: raised 0.60 design);
# the whole c9 profile moves rigidly, the inlet staying 3.80 ahead of the tip.
PIPE_Y,PIPE_Z,PIPE_R,PIPE_X=-18.7,9.35+.88,1.2,(71.20-X_BAKE)/S_BAKE   # c12 R1.5: rim centre raised 0.88 design (fallback 4: +.60)
def pipe_burial(xi):   # the pipe's top above the cover's underside at the inlet (design); None: no cover over it
    o=bpy.data.objects["Rear bumper cover"]
    t=BVHTree.FromPolygons([v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    h=t.ray_cast(Vector((xi,PIPE_Y,-5)),Vector((0,0,1)))[0]
    return None if h is None else PIPE_Z+PIPE_R-h.z
PIPE_IN=PIPE_X-3.80
if R1_FB==0: PIPE_IN=69.80   # c11/c12 R1.5: the inlet 0.22 ahead of the core
if R1_FB>=4: PIPE_Z,PIPE_X,PIPE_IN=9.35,74.4,70.6   # c9's pipe
if C30_TAIL:   # c30 T8: 1.0 outboard, centre z 10.0 finished, and 6.0 of straight tube so it reads under the kicked underside
    PIPE_Y,PIPE_Z=-19.7/S_BAKE,9.97/S_BAKE; PIPE_IN=PIPE_X-6.0   # 9.97: its top clears the Tail panel inner corner by 0.03
_b=pipe_burial(PIPE_IN)
if C30_TAIL: print("c30 T8 pipe: tip x %.3f, inlet x %.3f finished, burial at the inlet %s design"%(PIPE_X*S_BAKE+X_BAKE,PIPE_IN*S_BAKE+X_BAKE,_b))
elif R1_FB<4 and (_b is None or _b<1.0):   # preflight failed: R1 fallback 1, the inlet at 69.80 design (0.22 ahead of the core)
    print("c10 R1 pipe preflight: burial at the inlet %.3f %s design -> fallback 1"%(PIPE_IN,_b)); PIPE_IN=69.80
print("c10 R1 pipe: tip x %.4f design, inlet %.3f, burial at the inlet %s design"%(PIPE_X,PIPE_IN,pipe_burial(PIPE_IN)))
ZCUT30={("Tail panel inner corner",-20.40):"0x1.ce74a253490bap+3",("Tail panel inner corner",-16.52):"0x1.6be49253490bap+3",
        ("Tail panel inner corner.001",16.52):"0x1.6be49c53490bap+3",("Tail panel inner corner.001",20.40):"0x1.ce772c53490bap+3"}   # c31 H2: c30's cut heights (design, exact) at the tail corners' ends, read from a C31_FIX=0 build
def c30_tidy():
    # Owner fix: the pipe shows only as a 2.25 stub (photo-side, photo-rear-left), standing 0.03 off a dark closer that shuts the
    # underbody behind the kicked-up cover, and the inner corner's end wall is cut up to the cover's lifted lower edge.
    # All finished mm; built in design units before the bake. Returns the pipe's inlet x (design).
    sc_=bpy.context.scene
    def up_hit(x,y,z0=8.0/S_BAKE):
        dg_=bpy.context.evaluated_depsgraph_get(); r=sc_.ray_cast(dg_,Vector((x,y,z0)),Vector((0,0,1)))
        return r[1].z if r[0] else None
    cv=bpy.data.objects["Rear bumper cover"].evaluated_get(bpy.context.evaluated_depsgraph_get())   # with its modifiers
    cm=cv.to_mesh(); cm.transform(cv.matrix_world)
    ctree=BVHTree.FromPolygons([v.co.copy() for v in cm.vertices],[p.vertices[:] for p in cm.polygons]); cv.to_mesh_clear()
    for n in ("Tail panel inner corner","Tail panel inner corner.001"):
        vs=bpy.data.objects[n].data.vertices
        for yv in sorted({round(v.co.y,4) for v in vs}):
            ring=[v for v in vs if abs(v.co.y-yv)<1e-3]; zb=min(v.co.z for v in ring); zt=max(v.co.z for v in ring)
            bot=sorted([v for v in ring if v.co.z<zb+1e-4],key=lambda v:v.co.x); top=sorted([v for v in ring if v.co.z>zt-1e-4],key=lambda v:v.co.x)
            hs=[h[0].z for v in bot for h in [ctree.ray_cast(Vector((v.co.x,yv,0)),Vector((0,0,1)))] if h[0] is not None]
            zcut=min(max([zb]+[h+.10/S_BAKE for h in hs]),zt-.6/S_BAKE)
            if C31_FIX:   # c31 H2: FIX1 re-evaluates the cover's bevel (global clamp), which moves these hits by float noise (1e-5); the cut keeps c30's value
                zp=float.fromhex(ZCUT30[(n,round(yv*S_BAKE,2))]); assert abs(zp-zcut)<1e-3, "c31 FIX: the tail corner's cut moved %.5f"%(zcut-zp); zcut=zp
            print("c31 zcut %s %.2f %s"%(n,yv*S_BAKE,zcut.hex()))
            t=(zcut-zb)/(zt-zb)
            for v0,v1 in zip(bot,top): v0.co=v0.co.lerp(v1.co,t)
            print("c30 tidy: %s end y %.2f bottom %.2f -> %.2f finished"%(n,yv*S_BAKE,zb*S_BAKE,zcut*S_BAKE))
        bpy.data.objects[n].data.update()
    XA,XF=(68.92-X_BAKE)/S_BAKE,(68.32-X_BAKE)/S_BAKE
    for s_,L in SIDES:
        yo=99.
        for x in (XA,XF):
            for z in seq(8.7/S_BAKE,14.2/S_BAKE,30):   # the side skin's inner face (higher up the lifted underside runs out past 20.5)
                o_=Vector((x,s_*17.72/S_BAKE,z))
                for _ in range(8):   # inboard of 20.5 the hits are the lifted underside
                    h=ctree.ray_cast(o_,Vector((0,s_,0)))[0]
                    if h is None: break
                    if abs(h.y)>20.5/S_BAKE: yo=min(yo,abs(h.y)-.10/S_BAKE); break
                    o_=h+Vector((0,s_*1e-4,0))
        ys=seq(17.72/S_BAKE,yo,14); zlo=10.0/S_BAKE   # down to the pipe's centre only: lower it reads as a mud flap
        tops=[min(min([z for z in (up_hit(x,s_*y) for x in (XA,XF)) if z is not None]+[17.1/S_BAKE])-.10/S_BAKE,17.0/S_BAKE) for y in ys]
        # outboard of the pipe (|y| 21) the lower edge climbs to 1.5 under the lifted lip, so no flap hangs at the corner
        bots=[zlo+(max(zlo,zt_-1.5/S_BAKE)-zlo)*ease((y*S_BAKE-21.0)/(yo*S_BAKE-21.0)) for y,zt_ in zip(ys,tops)]
        if C32_TAIL:   # c32 2.10: the closer's foot rises to 0.3 above the cover's lower edge at its |y|, so it hides behind the cover
            def low32(y):
                hs=[h[0].z for x in seq(XF,75.0,60) for h in [ctree.ray_cast(Vector((x,s_*y,0)),Vector((0,0,1)))] if h[0] is not None]
                return min(hs) if hs else None
            lows=[low32(y) for y in ys]
            bots=[max(b,(lw+.30/S_BAKE) if lw is not None else b) for b,lw in zip(bots,lows)]
            bots=[min(b,t-.45/S_BAKE) for b,t in zip(bots,tops)]
            print("C32 2.10 %s closer: cover lower edge %.2f-%.2f, foot %.2f-%.2f, top %.2f-%.2f finished"%(L,min(l for l in lows if l)*S_BAKE,
                  max(l for l in lows if l)*S_BAKE,min(bots)*S_BAKE,max(bots)*S_BAKE,min(tops)*S_BAKE,max(tops)*S_BAKE))
        grid=lambda x:[[(x,s_*y,zb_+(zt_-zb_)*k/8) for k in range(9)] for y,zt_,zb_ in zip(ys,tops,bots)]
        slab(L+" tail underbody closer",grid(XA),grid(XF),"fixed","black",.05)
        print("c30 tidy: %s closer |y| %.2f-%.2f, top %.2f-%.2f finished"%(L,ys[0]*S_BAKE,ys[-1]*S_BAKE,min(tops)*S_BAKE,max(tops)*S_BAKE))
    return XA+.03/S_BAKE
if C30_TIDY: PIPE_IN=c30_tidy()
if C34_TAIL: PIPE_X-=1.00/S_BAKE; PIPE_IN-=1.00/S_BAKE   # c34 M6: the pipe rigidly 1.00 forward (finished), inlet with it
P32_DX,P32_K=(.65/S_BAKE,.70/(2*PIPE_R*S_BAKE)) if C32_TAIL else (0.,0.)   # c32 2.11: the tip 0.65 further out at its centre, cut so its top stands +1.0 and its foot +0.3
PIPE_X+=P32_DX
def p32(rows):   # c32 2.11: every ring past the inlet leans about y (top aft), so the tube ends in a slanted cut
    return [rows[0]]+[[(x+P32_K*(z-PIPE_Z),y,z) for x,y,z in r] for r in rows[1:]] if P32_K else rows
if C32_TAIL: print("C32 2.11 pipe: tip centre x %.3f finished (top %.3f, foot %.3f), cut %.1f deg, inlet %.3f"%(PIPE_X*S_BAKE+X_BAKE,
      (PIPE_X+P32_K*PIPE_R)*S_BAKE+X_BAKE,(PIPE_X-P32_K*PIPE_R)*S_BAKE+X_BAKE,math.degrees(math.atan(P32_K)),PIPE_IN*S_BAKE+X_BAKE))
if C30_TAIL:   # c30 T8: the tip rolls over on a 0.45 lip (quarter round, r .22) into the 0.5 bore
    _lr=.45/2/S_BAKE
    rings("Tailpipe",p32(pipe_rows([(PIPE_IN,PIPE_R)]+[(PIPE_X-_lr+_lr*sin(a),PIPE_R-_lr+_lr*cos(a)) for a in seq(0,pi/2,6)]+
                               [(PIPE_X,.7),(PIPE_X-.2,.5),(PIPE_X-1.1,.5),(PIPE_X-1.2,.3)],PIPE_Y,PIPE_Z)),"fixed","silver",.04)
else:
    rings("Tailpipe",pipe_rows([(PIPE_IN,PIPE_R),(PIPE_X-.25,PIPE_R),(PIPE_X,PIPE_R-.1),(PIPE_X,.7),(PIPE_X-.2,.5),(PIPE_X-1.1,.5),(PIPE_X-1.2,.3)],PIPE_Y,PIPE_Z),"fixed","silver",.04)   # the bore is .5, so the wall is 0.7
rings("Tailpipe core",pipe_rows([(PIPE_X-1.25,.53),(PIPE_X-.6,.53)],PIPE_Y,PIPE_Z) if not P32_K else [[(x+P32_K*(z-PIPE_Z),y,z) for x,y,z in r] for r in pipe_rows([(PIPE_X-1.25,.53),(PIPE_X-.6,.53)],PIPE_Y,PIPE_Z)],"fixed","black")   # .03 into the wall, so their surfaces never share a plane
if C34_TAIL:   # c34 M4: the capped cover is built last, so everything that read the c33 cover (inner corners, closers, cuts) is unchanged
    CAP34[0]=True; _C30ZB.clear()
    _t=r1_shift(rear_cover("c34 capped cover",RBf))
    if C21_I3: c21_i3_apply(_t)
    _c=bpy.data.objects["Rear bumper cover"]
    _z0=min(v.co.z for v in _c.data.vertices)
    _on=[c30_zb((_xf-X_BAKE)/S_BAKE,_yf/S_BAKE) for _xf in seq(60,75,31) for _yf in seq(-26,26,105)]
    CAP34[0]=False; _C30ZB.clear()
    _off=[c30_zb((_xf-X_BAKE)/S_BAKE,_yf/S_BAKE) for _xf in seq(60,75,31) for _yf in seq(-26,26,105)]
    assert all(a[1]<=b[1]+1e-12 and a[1]>=a[0]-1e-12 for a,b in zip(_on,_off)), "c34 M4 cap out of [zb0, zb]"
    assert 10.40+.92>=9.97+1.2*S_BAKE+.12, "c34 M4 arch under the pipe top + 0.12"
    _bm=bmesh.new(); _bm.from_mesh(_t.data); _bm.to_mesh(_c.data); _bm.free(); _c.data.update()
    for g in groups.values(): g[:]=[(o,c) for o,c in g if o!=_t]
    _me=_t.data; bpy.data.objects.remove(_t,do_unlink=True); bpy.data.meshes.remove(_me)
    CAP34[0]=False; _C30ZB.clear()
    print("C34 M4 cover capped: lowest z %.3f -> %.3f finished, zcap at y -23/-21.7/-19.7/-17.7/-16.7/0/19.7 %s"%(_z0*S_BAKE,min(v.co.z for v in _c.data.vertices)*S_BAKE,[round(zcap34(y),2) for y in (-23,-21.7,-19.7,-17.7,-16.7,0,19.7)]))

# ---------------------------------------------------------------- G. wheels, interior, engine bay
# c5 (round 18, ruling-c5-final): the exterior study's wheels, built only with --shell-only; Phase B keeps the c4 wheel
# below verbatim until its joint is redesigned (c5J). Finished targets (design = finished / 1.02002): tyre 19.33 across at
# the hub row, flat on the ground over a 4.06 chord; a bright lip band r 6.40-7.05; a flat face 0.30 behind the lip tip
# with five windows r 4.00-6.25 (27 deg wide at r 4.2, 34 at 4.5, 38 from 5.0 to 5.9) over a black floor 0.60 deep; a flat
# cap 1.96 across, 0.15 proud. D2 (ruling-c5-d2): five dark lug rings 1.12 across, 0.35 deep, on PCD 3.56 between the
# windows, each a black floor (tyre filament) with a silver nut standing to 0.10 below the face; D3/D4: a silver brake
# disc r 5.85-6.20 (0.60 thick, 0.40 behind the face's back) on a black hat ring shows in the windows' outer part.
# The slicer clips overlapping volumes in the order green, black, red, silver (silver wins), so the black floors are cut
# out of the silver face and the silver nuts and disc may overlap black.
C5_TR=lambda r: 6.912+(r-6.27)*(9.4753-6.912)/(9.72-6.27)
C5_TYRE=[(-2.87,6.27),(-2.84,8.3),(-2.48,9.24),(-1.85,9.63),(-1.25,9.72),(-1.10,9.52),(-.86,9.72),(.78,9.72),(.95,9.54),
         (1.15,9.72),(1.90,9.63),(2.55,9.2),(2.90,8.24),(2.88,6.27)]
C5_LIP=[(1.75,6.274),(1.75,7.12),(2.78,7.12),(2.83,6.95),(2.86,6.85),(2.86,6.274)]   # front band to the bead (6.912), keyed 0.208 into the rubber (W1: >= 0.20) and 0.23 over the face
# 0.85 thick, back 0.245 into the well; the hub boss (r <= 3.725) runs back to 0.940, so 0.86 of stock stands behind each lug floor
C5_FACE=[(.940,0.0),(.940,3.725),(1.733,3.725),(1.733,6.50),(2.566,6.50),(2.566,.961),(2.713,.961),(2.713,0.0)]
# Brake disc (r in, r out, front, thickness) behind the windows' outer part (D3/D4: the first inner radius of 5.70, 5.85,
# 6.00 to pass both photo rows; its band, 0.281 front, is nearest the photograph's own 0.294). None leaves the floor plain.
C5_DISC=(5.85/FIN,6.20/FIN,1.733-.40/FIN,.60/FIN)
C5_WELL=[(-2.60,3.70),(-2.60,6.60),(1.978,6.60),(1.978,3.70)]
if C5_DISC:   # the floor, grooved where the disc shows
    C5_WELL[2:3]=[(1.978,6.60),(1.978,C5_DISC[1]),(C5_DISC[2]-C5_DISC[3],C5_DISC[1]),(C5_DISC[2]-C5_DISC[3],C5_DISC[0]),(1.978,C5_DISC[0])]
C5_WIN=[(4.118,.2356),(4.412,.2967),(4.902,.3316),(5.784,.3316)]   # window half-angle (rad) by radius
C5_WIN_R,C5_WIN_RC=(3.922,6.127),(.294,.392)                        # window radial span; inner and outer corner radius (ruling-c5-d12:
# D-b withdrawn: the F4 strand is on the outer-arc ceiling, not the corner; R .588 failed A-kink, .490 and .294 kept the strand)
# PCD radius, ring radius, nut radius, ring depth, floor, nut below face. The nut is 0.54 across (D2: 0.50 +- 0.04): a
if C28_WHEEL:
    # wheel28 (spec-c28 2B): real windows (the floor at 1.10 inside the disc, so they are 1.47 deep and the disc stands 0.24
    # proud of it), crisper corners, a 0.20 x 45 deg chamfer on the face side of every window edge, a dark ring between the
    # spokes and the lip (face r 6.20-6.50 back to 2.20; the lip's inner edge moves out to 6.45 so the ring shows) and a
    # cap 0.30 proud. Windows, lugs, tyre, lip diameter, HUB_Z and AX are kept.
    C28_FLOOR,C28_CH=1.10,.20
    C5_WIN_RC=(.15,.20)
    C5_FACE=[(.940,0.0),(.940,3.725),(1.733,3.725),(1.733,6.50),(2.20,6.50),(2.20,6.20),(2.566,6.20),(2.566,.961),(2.866,.961),(2.866,0.0)]
    C5_LIP=[(1.75,6.45),(1.75,7.12),(2.78,7.12),(2.83,6.95),(2.86,6.85),(2.86,6.45)]
    C5_WELL=[(-2.60,3.70),(-2.60,6.60),(1.978,6.60),(1.978,C5_DISC[1]),(C5_DISC[2]-C5_DISC[3],C5_DISC[1]),
             (C5_DISC[2]-C5_DISC[3],C5_DISC[0]),(C28_FLOOR,C5_DISC[0]),(C28_FLOOR,3.70)]
# horizontal pin prints only where its chord is a bead wide, so 0.50 left 2 layers at some phases and 0.54 keeps >= 3.
C29_SPK=1.49   # c29 2C-4 spoke half-width (fallback 1.55)
C29_PH={'front':15.0,'rear':19.0}   # c29 2C-4 window phase, degrees anticlockwise seen from the L side (K04, measured +15/+21)
C5_LUG=(1.78/FIN,.56/FIN,.27/FIN,.35/FIN,.45/FIN,.10/FIN)
def c5_hw(r):
    """Window half-angle at radius r: monotone cubic (Fritsch-Carlson) through C5_WIN, so the sides are smooth and never
    overshoot the table; below the first row it runs on at the end slope, flat beyond the last."""
    k=C5_WIN; h=[b-a for (a,u),(b,v) in zip(k,k[1:])]
    d=[(v-u)/(b-a) for (a,u),(b,v) in zip(k,k[1:])]
    def end(h0,h1,d0,d1):
        e=((2*h0+h1)*d0-h0*d1)/(h0+h1)
        return 0.0 if e*d0<=0 else (3*d0 if d0*d1<=0 and abs(e)>3*abs(d0) else e)
    m=[end(h[0],h[1],d[0],d[1])]+[0.0 if d0*d1<=0 else 3*(h0+h1)/((2*h1+h0)/d0+(h1+2*h0)/d1)
       for h0,h1,d0,d1 in zip(h,h[1:],d,d[1:])]+[end(h[-1],h[-2],d[-1],d[-2])]
    if C29_FACE2: return pi/5-math.asin(C29_SPK/r)   # c29 2C-4: parallel-sided flat spokes 2*C29_SPK wide, straight window sides
    if r<=k[0][0]: return k[0][1]+(r-k[0][0])*m[0]   # the wedge keeps narrowing into the hub, as photographed
    if r>=k[-1][0]: return k[-1][1]
    for i,((a,u),(b,v)) in enumerate(zip(k,k[1:])):
        if r<=b:
            h=b-a; t=(r-a)/h
            return (2*t**3-3*t**2+1)*u+(t**3-2*t**2+t)*h*m[i]+(-2*t**3+3*t**2)*v+(t**3-t**2)*h*m[i+1]
def c5_window():
    """The window outline in its own frame (x along the window's centre line). Each corner is a true circle tangent to
    the arc and to the side curve itself (the side bends within a corner's reach, so straight tangents would notch it)."""
    r0,r1=C5_WIN_R; Ri,Ro=C5_WIN_RC
    side=[Vector((r*cos(c5_hw(r)),r*sin(c5_hw(r)),0)) for r in seq(r0,r1,442)]
    def near(c):
        best=None
        for a,b in zip(side,side[1:]):
            e=b-a; t=min(1,max(0,(c-a).dot(e)/e.dot(e))); q=a+e*t; d=(c-q).length
            if best is None or d<best[0]: best=(d,q)
        return best
    def corner(rc,R):
        lo,hi=0.0,c5_hw(rc)
        for _ in range(40):
            t=(lo+hi)/2
            if near(Vector((rc*cos(t),rc*sin(t),0)))[0]>R: lo=t
            else: hi=t
        t=(lo+hi)/2; c=Vector((rc*cos(t),rc*sin(t),0)); return t,c,near(c)[1]
    def arc(c,R,p,q,n=12):
        a0=math.atan2((p-c).y,(p-c).x); da=(math.atan2((q-c).y,(q-c).x)-a0+pi)%(2*pi)-pi
        return [c+Vector((R*cos(a0+da*k/n),R*sin(a0+da*k/n),0)) for k in range(n+1)]
    ti,ci,si=corner(r0+Ri,Ri); to,co,so=corner(r1-Ro,Ro)
    pt=lambda r,t: Vector((r*cos(t),r*sin(t),0))
    half=[pt(r0,t) for t in seq(0,ti,max(3,int(ti*r0/.04)))][:-1]
    half+=arc(ci,Ri,pt(r0,ti),si)
    half+=[p for p in side[::8] if si.length+.02<p.length<so.length-.02]
    half+=arc(co,Ro,so,pt(r1,to))
    half+=[pt(r1,t) for t in seq(to,0,max(3,int(to*r1/.04)))][1:]
    return half+[Vector((p.x,-p.y,0)) for p in half[-2:0:-1]]
def c28_grow(poly,d):
    """A closed outline moved out by d along its mitred vertex normals (the window is smooth, so the mitre stays short)."""
    m=len(poly); P=[Vector((p[0],p[1],0)) for p in poly]; ar=sum(a.x*b.y-b.x*a.y for a,b in zip(P,P[1:]+P[:1]))
    out=[]
    for i in range(m):
        a,b,c=P[i-1],P[i],P[(i+1)%m]
        n1=Vector(((b-a).y,-(b-a).x,0)).normalized(); n2=Vector(((c-b).y,-(c-b).x,0)).normalized()
        if ar<0: n1,n2=-n1,-n2
        nb=(n1+n2).normalized(); out.append(b+nb*(d/max(.5,nb.dot(n1))))
    return [(p.x,p.y) for p in out]
def c5_wheel(x,n,s,L,g):
    def lathe_rows(profile,angles): return [[(x+r*cos(a),s*(23.6+o),max(0,HUB_Z+r*sin(a))) for o,r in profile] for a in angles]
    deg=[360*j/96 for j in range(96)]
    for o,r in C5_TYRE:
        rd=C5_TR(r)
        if rd>HUB_Z: p=math.degrees(math.acos(HUB_Z/rd)); deg+=[270-p,270+p]
    ang=[]
    for d in sorted(deg):
        if not ang or d-ang[-1]>.05: ang.append(d)
    rings(f"{L} {n} tyre",lathe_rows([(o,C5_TR(r)) for o,r in C5_TYRE],[math.radians(d) for d in ang]),g,"black",loop=True)
    uni=[2*pi*j/96 for j in range(96)]
    rings(f"{L} {n} wheel well",lathe_rows(C5_WELL,uni),g,"black",loop=True)
    rings(f"{L} {n} rim lip",lathe_rows(C5_LIP,uni),g,"silver",loop=True)
    # the face, hub disc and cap: one closed lathe with the windows and stud recesses cut out of it
    ring=C5_FACE[1:-1]; vs=[]
    for a in uni: vs+=[(x+r*cos(a),s*(23.6+o),HUB_Z+r*sin(a)) for o,r in ring]
    k=len(ring); c0,c1=len(vs),len(vs)+1
    vs+=[(x,s*(23.6+C5_FACE[0][0]),HUB_Z),(x,s*(23.6+C5_FACE[-1][0]),HUB_Z)]
    fs=[[i*k+j,((i+1)%96)*k+j,((i+1)%96)*k+j+1,i*k+j+1] for i in range(96) for j in range(k-1)]
    fs+=[[c0,((i+1)%96)*k,i*k] for i in range(96)]+[[c1,i*k+k-1,((i+1)%96)*k+k-1] for i in range(96)]
    cv,cf=[],[]
    def prism(poly,o0,o1):
        b=len(cv); m=len(poly)
        for o in (o0,o1): cv.extend((x+p[0],s*(23.6+o),HUB_Z+p[1]) for p in poly)
        cf.extend([b+i,b+(i+1)%m,b+m+(i+1)%m,b+m+i] for i in range(m))
        cf.append(list(range(b+m-1,b-1,-1))); cf.append(list(range(b+m,b+2*m)))
    def loft(rows):   # a closed tube through equal-count outlines at the given o, capped at both ends
        b=len(cv); m=len(rows[0][0])
        for poly,o in rows: cv.extend((x+p[0],s*(23.6+o),HUB_Z+p[1]) for p in poly)
        for r in range(len(rows)-1):
            q=b+r*m; cf.extend([q+i,q+(i+1)%m,q+m+(i+1)%m,q+m+i] for i in range(m))
        cf.append(list(range(b+m-1,b-1,-1))); q=b+(len(rows)-1)*m; cf.append(list(range(q,q+m)))
    win=c5_window(); front=C5_FACE[-3][0]; pr,rr,nr,dp,fl,nb=C5_LUG; floor=front-dp
    circ=lambda c,r,m=32: [(c[0]+r*cos(t),c[1]+r*sin(t)) for t in [2*pi*q/m for q in range(m)]]
    lugs=[]
    for j in range(5):
        a=-pi/2+2*pi*j/5+(math.radians(C29_PH[n]) if C29_FACE2 else 0)
        if C28_WHEEL:   # the outline to o front-CH, then 45 deg out to outline+CH at the face front and on through it
            wp=[(p.x*cos(a)-p.y*sin(a),p.x*sin(a)+p.y*cos(a)) for p in win]
            loft([(wp,1.60),(wp,front-C28_CH),(c28_grow(wp,C28_CH),front),(c28_grow(wp,C28_CH+.134),front+.134)])
        else:
            prism([(p.x*cos(a)-p.y*sin(a),p.x*sin(a)+p.y*cos(a)) for p in win],1.60,2.70)
        b=a+pi/5; c=(pr*cos(b),pr*sin(b)); lugs.append(c)
        prism(circ(c,rr),floor-fl,2.80)   # the pocket: the lug's black floor and the open ring above it
    def bare(name,v,f):
        me=bpy.data.meshes.new(name); me.from_pydata(v,[],f)
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
        o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
    face,cut=bare("c5 face blank",vs,fs),bare("c5 face cutter",cv,cf)
    bo=face.modifiers.new("Windows and studs","BOOLEAN"); bo.operation="DIFFERENCE"; bo.solver="EXACT"; bo.object=cut
    dg=bpy.context.evaluated_depsgraph_get(); ev=face.evaluated_get(dg)
    # the boolean leaves n-gons with collinear points on a radial lathe edge; a plain fill of those makes zero-area
    # triangles (d10 R front: 2), so the n-gons are triangulated BEAUTY here and none may be left under 1e-10 mm^2
    bm=bmesh.new(); bm.from_mesh(ev.to_mesh()); ev.to_mesh_clear()
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)   # coincident cut points (a hole through the hub) give zero-length edges
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4],quad_method="BEAUTY",ngon_method="BEAUTY")
    flat=lambda t:any((t[i]-t[0]).cross(t[i+1]-t[0]).length/2<1e-10 for i in range(1,len(t)-1))   # the exporter's fan (quads: 0-2)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)==4 and flat([v.co for v in f.verts])],quad_method="BEAUTY",ngon_method="BEAUTY")
    for _ in range(4):   # a narrower window (wheel_probe fb12) leaves a triangle of 3 collinear points: merge it into its
        bad=[f for f in bm.faces if len(f.verts)==3 and flat([v.co for v in f.verts])]   # neighbour over its long edge, refill
        if not bad: break
        bmesh.ops.dissolve_edges(bm,edges=list({max(f.edges,key=lambda e:e.calc_length()) for f in bad}))
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3 and flat([v.co for v in f.verts])],quad_method="BEAUTY",ngon_method="BEAUTY")
    bm.faces.ensure_lookup_table()
    sliver=[f.index for f in bm.faces if flat([l.vert.co for l in f.loops])]
    assert not sliver,f"{L} {n} wheel face: zero-area triangles {sliver[:5]}"
    rv=[tuple(v.co) for v in bm.verts]; rf=[tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    for o in (face,cut):
        d=o.data; bpy.data.objects.remove(o,do_unlink=True); bpy.data.meshes.remove(d)
    mesh(f"{L} {n} perforated wheel face",rv,rf,g,"silver",smooth=False)
    def cyls(name,cs,r,o0,o1,col,m=32):   # coaxial-free cylinders (axis along y), one island each
        v,f=[],[]
        for c in cs:
            b=len(v)
            for o in (o0,o1): v.extend((x+px,s*(23.6+o),HUB_Z+pz) for px,pz in circ(c,r,m))
            f.extend([b+i,b+(i+1)%m,b+m+(i+1)%m,b+m+i] for i in range(m))
            f.append(list(range(b+m-1,b-1,-1))); f.append(list(range(b+m,b+2*m)))
        mesh(name,v,f,g,col,smooth=False)
    cyls(f"{L} {n} lug floors",lugs,rr+.02,floor-fl-.02,floor,"black")    # 0.02 into the face all round: the face wins there
    # rooted 0.20, so the nut is 0.45 long and prints (rooted 0.05 it was 0.30, under a bead, and vanished); behind it 0.25
    # of black is under a bead too, so at the nut's own layers the ring prints as an open slot 0.80 deep (slice diagnostic)
    cyls(f"{L} {n} wheel nuts",lugs,nr,floor-.20,front-nb,"silver")
    if C5_DISC:
        r0,r1,o1,t=C5_DISC
        rings(f"{L} {n} brake disc",lathe_rows([(o1-t-.02,r0-.012),(o1-t-.02,r1+.012),(o1,r1+.012),(o1,r0-.012)],uni),g,"silver",loop=True)
        oh=C28_FLOOR-.02 if C28_WHEEL else o1   # c28: the hat follows the floor, so the disc alone stands proud of it
        rings(f"{L} {n} disc hat",lathe_rows([(o1-t,3.627),(o1-t,r0),(oh,r0),(oh,3.627)],uni),g,"black",loop=True)   # joins the hub boss (r 3.725)
for s,L in SIDES:
    for x,n in ((AX[0],"front"),(AX[1],"rear")):
        g=f"{L}_{n}_wheel"
        def lathe(name,profile,col):
            rows=[[(x+r*cos(a),s*(23.6+o),max(0,HUB_Z+r*sin(a))) for o,r in profile] for a in [2*pi*j/96 for j in range(96)]]
            return rings(f"{L} {n} {name}",rows,g,col,loop=True)
        if shell_only:
            c5_wheel(x,n,s,L,g)
        else:
            # W1/W2 (round 16): the tread (old r 9.72) lands on HUB_Z, so the tyre is 18.9 across, and the bead (old r 6.27) on the
            # 12.7 rim lip (r 6.225 design): the sidewall reads 3.1 deep, as photographed. Old radii map linearly between the two.
            TR=lambda r: 6.225+(r-6.27)*(HUB_Z-6.225)/(9.72-6.27)
            lathe("tyre",[(o,TR(r)) for o,r in [(-2.87,6.27),(-2.84,8.3),(-2.48,9.24),(-1.85,9.63),(-1.25,9.72),(-1.10,9.52),(-.86,9.72),(.78,9.72),(.95,9.54),(1.15,9.72),(1.90,9.63),(2.55,9.2),(2.90,8.24),(2.88,6.27)]],"black")
            lathe("wheel well",[(-2.60,3.2),(-2.6,5.6),(2.37,5.6),(2.37,3.2)],"black")
            # The lip's visible edge is the tyre's bead (r 6.225); its buried outer part (to 6.29) and its inner edge (5.30, 0.225 inside
            # the face's outer edge) make lip, face and tyre one overlapping body: no 0.03 film between face and lip.
            lathe("rim lip",[(2.24,5.30),(2.24,6.26),(2.77,6.29),(2.86,6.05),(2.79,5.30)],"silver")   # the tip stays 0.03 inside the sidewall (2.89 there): at 2.90 it broke through as a hairline sliver along the whole rim
            # The owner's five-spoke alloy: one continuous face, five wide wedge windows (about 40 deg at their widest,
            # narrowing towards the hub) with a window pointing straight down. The face plate runs in over the bearing
            # race (r 3.40), so only the fixed axle head and its 0.4 gap show as a hub. Only the silver face turns.
            WIN_HW=[(4.30,.19),(4.45,.235),(4.70,.28),(5.00,.31),(5.35,.335),(5.70,.345),(6.10,.349),(6.40,.349)]   # window half-angle (rad) by radius, measured from the photograph
            verts,faces,indices=[],[],{}
            FACE_K=.85   # W2: the face scales inside the 12.7 lip (outer edge 6.5 -> 5.525, 0.225 into the lip)
            def face_vertex(r,t,o):
                r*=FACE_K; p=(x+r*cos(t),s*(23.6+o),HUB_Z+r*sin(t)); k=tuple(round(v,5) for v in p)
                if k not in indices: indices[k]=len(verts); verts.append(p)
                return indices[k]
            for j in range(5):
                a=-pi/2+2*pi*j/5; ringset=[[],[],[],[]]
                for t in seq(0,2*pi,65)[:-1]:
                    u,v=cos(t),sin(t); q=1/max(abs(u),abs(v))
                    r0,t0=4.95+1.55*u*q,a+.2*pi*v*q
                    u=math.copysign(abs(u)**(1/3),u);v=math.copysign(abs(v)**(1/3),v)
                    r1=5.175+.875*u; t1=a+curve(r1,WIN_HW)*v
                    for ring,(r,ang,o) in zip(ringset,((r0,t0,2.94),(r1,t1,2.94),(r1,t1,2.23),(r0,t0,2.23))):
                        ring.append(face_vertex(r,ang,o))
                for h in range(4):
                    front,back=ringset[h],ringset[(h+1)%4]
                    for i in range(len(front)):
                        k=(i+1)%len(front)
                        if h==3 and abs((verts[front[i]][0]-x)**2+(verts[front[i]][2]-HUB_Z)**2-
                                        ((verts[front[k]][0]-x)**2+(verts[front[k]][2]-HUB_Z)**2))>.0001*FACE_K**2: continue
                        faces.append((front[i],front[k],back[k],back[i]))
            weld_slivers(mesh(f"{L} {n} perforated wheel face",verts,faces,g,"silver",.075))
            # W3 (round 16): a 4.0 (finished) centre cap on a closed hub plate. The plate runs 0.21 under the face's inner edge (r 2.89),
            # 0.64 behind its front, so the square sightline through the wheel centre is shut; the cap stands just proud of the face.
            def solid(name,profile,col):   # a closed lathe whose first and last profile points lie on the axis: one centre vertex each, fans
                ring=[(o,r) for o,r in profile[1:-1]]; n=96; vs=[]
                for a in [2*pi*j/n for j in range(n)]:
                    vs+=[(x+r*cos(a),s*(23.6+o),HUB_Z+r*sin(a)) for o,r in ring]
                m=len(ring); c0,c1=len(vs),len(vs)+1
                vs+=[(x,s*(23.6+profile[0][0]),HUB_Z),(x,s*(23.6+profile[-1][0]),HUB_Z)]
                fs=[[i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+j+1,i*m+j+1] for i in range(n) for j in range(m-1)]
                fs+=[[c0,((i+1)%n)*m,i*m] for i in range(n)]+[[c1,i*m+m-1,((i+1)%n)*m+m-1] for i in range(n)]
                return mesh(f"{L} {n_} {name}",vs,fs,g,col)
            n_=n
            solid("hub plate",[(2.20,0.0),(2.20,3.10),(2.60,3.10),(2.60,0.0)],"silver")
            solid("centre cap",[(2.50,0.0),(2.50,1.96),(2.88,1.96),(2.98,1.80),(3.02,1.2),(3.03,0.0)],"silver")
        box(f"{L} {n} axle carrier",(x,s*17.65,9.7),(8.2,3.15,6.0),r=.8)
        # The web's ends rise to 9.9 so neither hangs below the bumper covers' lower edge; the slopes stay steeper than 45 degrees.
        # The rear web's top stays below the highest ray that can pass the boot lid's shut line, so the slit shows only the dark bulkhead.
        WT=17.15 if n=="front" else 15.0
        prism(f"{L} {n} wheelhouse web",[(x-11.35,WT),(x-11.35,9.9),(x-8.0,4.6),(x+8.0,4.6),(x+11.35,9.9),(x+11.35,WT)],s*16.63,s*18.18,r=.5)
        rows=[]
        for a in seq(.03,pi-.03,49):
            xo,zo=x+TUB_RO*cos(a),9.7+TUB_RO*sin(a)
            yo=min(inner_y(xo,zo)+.3,25.4)
            rows.append([(x+10.7*cos(a),s*17.35,9.7+10.7*sin(a)),(x+10.7*cos(a),s*yo,9.7+10.7*sin(a)),(xo,s*yo,zo),(xo,s*17.35,zo)])
        rings(f"{L} {n} wheel tub",rows,"fixed","black",.12)
        if n=="front":   # c5 D6: the green landing rests on the black tub face to face; the 0.05 overlap is cut from the landing
            gl=bpy.data.objects[L+" bonnet gutter landing"]
            bo=gl.modifiers.new("Tub contact","BOOLEAN"); bo.operation="DIFFERENCE"; bo.solver="EXACT"; bo.object=bpy.data.objects[f"{L} {n} wheel tub"]
        inner=[(x+12.45*cos(a),9.7+12.45*sin(a)) for a in seq(0,pi,49)]
        prism(f"{L} {n} inner arch liner",inner, *sorted((s*17.85,s*18.85)),r=.08)
        rows=[]
        # c5 D7: the front roll runs on round the fore flank to pi-.035 (it stopped at pi-.72, z 16.65, leaving the wing's cut
        # 0.16-0.53 outside the edge below it), in 97 rows (1.8 deg facets), its fore taper 0.10 rad so it ends below 170 deg
        a0,a1=(.72 if n=="rear" else .035),pi-.035
        for a in seq(a0,a1,97 if n=="front" else 49):
            # The roll is 0.8 wide (it was 1.3) and tapers over its last 0.16 rad at both ends, so no square end face shows.
            f=.3+.7*ease(min((a-a0)/.16,(a1-a)/(.10 if n=="front" else .16)))
            row=[]
            for radius,stand in ((AR+.33,-.42),(AR+.26,.06),(AR-.06,.31),(AR-.30,.35),(AR-.50,.12),(AR-.53,-.55),(AR-.50,-1.18),(AR+.33,-1.18)):
                if radius<AR: radius=AR-(AR-radius)*f
                if n=="front" or radius<AR: radius+=arch_d(x,a)   # c5 W4: the front roll follows the arch edge (0 below 75 deg); c20 I3: on the rear only the rows inside AR, so the lip's outer edge stays under the door cut
                if stand>0: stand*=f
                xx,zz=x+radius*cos(a),ARC_Z+radius*sin(a)
                row.append((xx,s*(Y(xx,zz)+stand),zz))
            rows.append(row)
        rings(f"{L} {n} rolled arch lip",rows,"fixed","green",.06)
def cushion(name,center,sections):
    x,y,z=center; rows=[]
    for dz,dx,a,b in sections:
        sp=lambda u: math.copysign(abs(u)**.44,u)
        rows.append([(x+dx+a*sp(cos(t)),y+b*sp(sin(t)),z+dz) for t in [2*pi*j/40 for j in range(40)]])
    return weld_slivers(rings(name,rows,"fixed","black",.18))
for s in (-1,1):
    y=s*11.05
    box("Seat rail",(-7.8,y,9.5),(13.1,9.9,3.55),r=.76)
    cushion("Front seat cushion",(-7.6,y,10.4),[(0,0,6.1,5.5),(1.3,0,7.2,6.2),(3.7,0,7.2,6.15),(4.25,.3,6.5,5.4)])
    cushion("Front seat back",(-1.3,y,13.2),[(0,0,1.9,5.85),(3,.54,2.04,6.05),(10,2.2,1.70,5.3),(12,2.52,1.25,4.60)])
    for k in (-1,1):
        tube("Head restraint stay",[(1.2,y+k*2,24.6),(1.65,y+k*2,27.6)],.52,c="silver")
        tube("Seat bolster",[(-13,y+k*4.85,14.4),(-8,y+k*5.0,14.98),(-3.1,y+k*4.8,14.8)],.62)
    box("Head restraint",(1.68,y,28.15),(3.15,8.4,3.6),r=1.12)
cushion("Rear bench cushion",(22,0,7.8),[(0,0,7.2,18.8),(3,0,7.65,19.65),(6,.2,7.45,19.45),(6.6,.5,6.86,18.67)])
cushion("Rear bench back",(29,0,13.9),[(0,0,2.3,19.25),(2,.6,2.35,19.36),(8,2.30,1.7,18.66),(10.5,3.1,1.2,17.80)])
for y in (-10.9,10.9):
    box("Rear head restraint",(31.85,y,25.15),(3.11,7.35,3.22),r=.96)
for y in (-15,-9,-3,3,9,15):
    tube("Bench piping",[(16,y,14.04),(22,y,14.44),(27.5,y,14.08)],.33)
box("Transmission tunnel",(-5.3,0,10.0),(31,5.76,5.4),r=1.55)
bx("Centre console stack",-24.5,-20.5,-2.5,2.5,7.7,21,r=.4)
box("Console top",(-6.2,0,13.2),(12,4.85,2.35),r=.83)
tube("Gear lever",[(-7,0,14.1),(-6.55,0,16.6)],.51)
box("Gear knob",(-6.5,0,16.9),(1.35,1.35,1.55),r=.52)
box("Instrument binnacle",(-19.9,-10.65,27.0),(2.4,11.6,4.0),r=.8)
for y in (-13.15,-8.2):
    tube("Gauge bezel",[(-18.75,y,27.0),(-18.45,y,27.0)],1.35,c="silver",n=28)
    tube("Gauge dial",[(-18.45,y,27.0),(-18.25,y,27.0)],1.05,n=28)
for y in (-2.2,2.2,15.5):
    box("Dash vent",(-20.4,y,25.8),(.5,3.63,1.56),r=.2)
    for z in (25.52,26.08):
        box("Vent louvre",(-20.1,y,z),(.35,3.11,.34),c="silver",r=.08)
hub=Vector((-15.8,-10.7,24.6))
tube("Steering column",[(-21.0,-10.7,22.6),tuple(hub)],.85)
u,v=Vector((0,1,0)),Vector((-.38,0,.925))
def steer(t): return hub+3.55*(u*cos(t)+v*sin(t))
rows=[]
for t in seq(0,2*pi,57)[:-1]:
    radial=u*cos(t)+v*sin(t)
    rows.append([steer(t)+.56*(radial*cos(a)+u.cross(v)*sin(a)) for a in seq(0,2*pi,13)[:-1]])
rings("Steering wheel",rows,"fixed","black",loop=True)
for t in (.26,2.87,4.13,5.22):
    tube("Steering spoke",[hub,steer(t)],.54)
box("Horn pad",tuple(hub),(1.7,3.08,1.65),r=.51)
box("V6 block",(-46.5,0,12.6),(17,11,8),r=1.0)
for s in (-1,1):   # graphite, not satin aluminium: the nose's shut lines look into this bay, where a bright head or runner read as a speck beside the lamp
    box("Cylinder head",(-46.4,s*5.6,17.2),(17.4,4.6,2.2),r=.6)
    box("Cam cover",(-46.4,s*5.6,18.9),(16.6,4.0,1.6),r=.6)
    for x in (-52,-46.5,-41):
        tube("Intake runner",[(x,s*3.3,22.5),(x,s*5.0,21.6),(x,s*5.6,19.6)],.7)
for f,x,y,sz in (("Air cleaner",-49.8,-12.8,(7.4,6.4,4.4)),("Battery",-39.5,12.5,(7.3,6.9,5.7))):   # the air cleaner stands wholly on the undertray, behind the tyre's leading edge, so its tray does not show in the gap ahead of the wheel
    bx(f+" tray",x-sz[0]/2-.5,x+sz[0]/2+.5,y-sz[1]/2-.5,y+sz[1]/2+.5,6.2,12.8,r=.5)
    box(f,(x,y,12.6+sz[2]/2),sz,r=.53)
    for j in range(4):
        box(f+" rib",(x-2.5+j*1.55,y,12.6+sz[2]),(.55,sz[1]-.65,.65),r=.15)
box("Radiator core",(-64.33,0,14.2),(2.96,30.23,9.17),r=.67)
for y in seq(-12.5,12.5,12):
    box("Radiator fin",(-62.85,y,14.2),(.68,.59,7.72),c="silver",r=.17)
for s in (-1,1):
    for i in range(5):
        yy=s*(1.9+2.9*i)
        tube("Boot floor flute",[(45,yy,10.25),(57,yy,10.45),(70,yy,10.25)],.45)
    tube("Wiper arm",[(p.x,s*p.y,p.z+.15) for p in (screen(.06,v) for v in (.15,.5,.8))],.4)

# === BODY ===


def stage():
    studio=bpy.data.collections.new("Studio • not for print")
    SCENE.collection.children.link(studio)
    floor=bpy.data.meshes.new("Cyclorama")
    floor.from_pydata([(-4000,-4000,-.17),(4000,-4000,-.17),(4000,4000,-.17),(-4000,4000,-.17)],[],[(0,1,2,3)])
    backdrop=bpy.data.objects.new("Shadow floor • render only",floor); studio.objects.link(backdrop)
    floor.materials.append(mat("Studio slate",(.135,.155,.17),.01,.70))
    backdrop.hide_set(True)
    def light(name,pos,power,size):
        d=bpy.data.lights.new(name,"AREA")
        d.energy,d.shape,d.size=power,"DISK",size
        o=bpy.data.objects.new(name,d); studio.objects.link(o)
        o.location=pos; o.rotation_euler=(Vector((0,0,15))-o.location).to_track_quat("-Z","Y").to_euler()
    light("Key softbox",(-95,-120,160),530000,120)
    light("Long rim",(30,85,125),410000,110)
    light("Front fill",(115,-52,65),170000,85)
    d=bpy.data.cameras.new("Product camera")
    cam=bpy.data.objects.new("Product camera",d); studio.objects.link(cam); SCENE.camera=cam
    d.type="ORTHO"; d.ortho_scale=180; d.clip_start=CLIP_NEAR; d.clip_end=CLIP_FAR
    return cam


def point_camera(cam,pos,scale=180):
    cam.location=pos
    quat=(Vector((0,0,19))-cam.location).to_track_quat("-Z","Y")
    cam.rotation_euler=quat.to_euler(); cam.data.ortho_scale=scale
    bpy.context.scene.display.viewport_aa="16"
    for sc in bpy.data.screens:
        for a in sc.areas:
            if a.type=="VIEW_3D":
                for s in a.spaces:
                    if s.type=="VIEW_3D": s.clip_start,s.clip_end=CLIP_NEAR,CLIP_FAR
                sp=a.spaces.active
                sp.overlay.show_overlays=False
                sp.shading.color_type="MATERIAL"; sp.shading.light="STUDIO"
                sp.shading.show_cavity=True; sp.shading.cavity_type="WORLD"
                sp.region_3d.view_rotation=quat; sp.region_3d.view_location=(0,0,19)
                sp.region_3d.view_distance=180


def export():
    out=ROOT/"stl"; out.mkdir(exist_ok=True)
    dep=bpy.context.evaluated_depsgraph_get()
    allpts=[]
    for g,items in groups.items():
        for c in MATS:
            bm=bmesh.new()
            for o,col in items:
                if col!=c: continue
                ev=o.evaluated_get(dep); m=ev.to_mesh(); m.transform(ev.matrix_world)
                allpts.extend([tuple(v.co) for v in m.vertices])
                bm.from_mesh(m); ev.to_mesh_clear()
            if bm.verts:
                m=bpy.data.meshes.new("print"); bm.to_mesh(m)
                o=bpy.data.objects.new("print",m); SCENE.collection.objects.link(o)
                bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active=o
                bpy.ops.wm.stl_export(filepath=str(out/f"{g}--{c}.stl"),export_selected_objects=True,apply_modifiers=False)
                bpy.data.objects.remove(o,do_unlink=True); bpy.data.meshes.remove(m)
            bm.free()
    bounds=[[round(min(p[i] for p in allpts),3),round(max(p[i] for p in allpts),3)] for i in range(3)]
    print("SEDAN bounds mm:",bounds)
    assert abs(bounds[0][1]-bounds[0][0]-150)<.04 and abs(bounds[2][0])<.02, bounds
    (ROOT/"data").mkdir(exist_ok=True)
    (ROOT/"data"/"geometry.json").write_text(json.dumps({"bounds_mm":bounds,"running_gap_mm":FIT,"pivot_and_preview_angles":poses,
          "mesh_counts":{g:len(v) for g,v in groups.items()}},indent=2))


if not shell_only:
    from joints import door_joint, lid_joint, wheel_joint, wheel_print_stem
    def sacrificial(obj,group,colour):
        add(obj,group,colour)
        obj["purpose"]="Print only: clip the outboard nib after bed removal."
        obj.hide_render=True
        obj.hide_set(True)
    for s,label in ((-1,"L"),(1,"R")):
        for x,n in [(XF,"front"),(XR,"rear")]:
            door_joint(yawed(add,(x,s*YP,ZP),25*s),f"{label}_{n}_door",x,s*YP,ZP,s,FIT["door"])
        for x,n in [(AX[0],"front"),(AX[1],"rear")]:
            wheel_joint(add,f"{label}_{n}_wheel",x,s*23.6,HUB_Z,s,FIT["wheel"])
            wheel_print_stem(sacrificial,f"{label}_{n}_wheel",x,s*23.6,HUB_Z,s)
    for g,x,z,d in [("bonnet",-33.5,27,-1),("boot",BOOT_X,27.6,1)]:
        lid_joint(add,g,x,z,d,FIT["lid"])
def bake_scale():
    # Uniform scale S and an x shift: the nose was cut by NOSE_C design units, so the finished car is scaled back up to
    # exactly 150 mm. Meshes, pivots and the preview camera move together; the analysis scripts read the two scene
    # properties to place their design-unit cameras, so their images stay registered to the photographs.
    dep=bpy.context.evaluated_depsgraph_get(); xs=[]
    for items in groups.values():
        for o,_ in items:
            ev=o.evaluated_get(dep); m=ev.to_mesh(); m.transform(ev.matrix_world)
            xs.extend(v.co.x for v in m.vertices); ev.to_mesh_clear()
    S=150/(max(xs)-min(xs)); T=Matrix.Translation((-75-S*min(xs),0,0))@Matrix.Scale(S,4)
    for me in {o.data for items in groups.values() for o,_ in items}:
        me.transform(T); me.update()
    for g,pivot in rigs.items():
        p=T@Vector(poses[g][0]); poses[g]=(tuple(p),)+tuple(poses[g][1:]); pivot.location=p
        for o,_ in groups[g]: o.matrix_parent_inverse=Matrix.Translation(-p)
    if shell_only: assert abs(S-S_BAKE)<1e-8 and abs(T.translation.x-X_BAKE)<1e-6, ("c9 targets were solved with the c8 bake",S,T.translation.x)
    SCENE["antares_scale"],SCENE["antares_shift_x"]=S,T.translation.x
    SCENE["antares_edge_plan"]=json.dumps(EDGE_PLAN)
    print(f"SEDAN bake: scale {S:.5f}, x shift {T.translation.x:.4f}")
    return T
# c22 I2: the cabin roster is shown, so the nine cabin forms that cross the body (lead exact-boolean overlap boxes) are trimmed
# clear of it by >= 0.02 (finished) before the bake: keep half-spaces and removed boxes, each an EXACT boolean DIFFERENCE on the
# base mesh (the bevel then rounds the new edges). Planes are finished mm: ("x", ">=", v) keeps x >= v; a box is a list of such
# conditions whose intersection is removed. Nothing else about the objects changes.
C22_I2_HIDE=("Dash vent","Gauge bezel","Gauge dial","Gear knob","Gear lever","Seat rail")
C22_CLEAR={"Centre console stack":([("z",">=",8.08)],[]),
    "Transmission tunnel":([("z",">=",8.08)],[]),
    "Dashboard and toe board":([("x",">=",-30.12),("z",">=",8.08)],[[("x","<=",-29.07),("z",">=",29.13)]]),
    "L dashboard end":([("x",">=",-30.12)],[] if C29_GLASS else [[("x","<=",-28.43),("z",">=",29.13)]]),   # c29 2A-8: the belt clip already takes the top below the old corner box
    "R dashboard end":([("x",">=",-30.12)],[] if C29_GLASS else [[("x","<=",-28.43),("z",">=",29.13)]]),   # c29 2A-8: the belt clip already takes the top below the old corner box
    "Parcel shelf":([],[[("x",">=",44.80),("z",">=",29.65)]]),
    "Rear bench back":([],[[("y",">=",16.94),("z","<=",20.45)],[("y","<=",-16.94),("z","<=",20.45)]]),
    "Rear bench cushion":([("z",">=",8.08)],[[("x",">=",25.60),("y",">=",16.94)],[("x",">=",25.60),("y","<=",-16.94)]]),
    "Rear seat bulkhead":([("z",">=",10.42),("y","<=",17.68),("y",">=",-17.68)],[[("y",">=",16.38),("z","<=",15.34)],[("y","<=",-16.38),("z","<=",15.34)]])}
C22_VMIN={"Rear seat bulkhead":.85}
# c22 I2 dispute: the ruled > 0.90 volume floor cannot hold with the ruled planes, nor with F1, for the tunnel (its floor overlap alone is
# 113.7 of 922.5 mm3), the dashboard and both dashboard ends; the clip keeps the ruled planes and asserts instead that nothing outside them changes
C22_I2_DISPUTE=1
def _c22_des(ax,v): return (v-X_BAKE)/S_BAKE if ax=="x" else v/S_BAKE
def _c22_eval(o):
    dg=bpy.context.evaluated_depsgraph_get(); bm=bmesh.new(); bm.from_object(o,dg); bm.transform(o.matrix_world)
    V=[v.co.copy() for v in bm.verts]; vol=bm.calc_volume(); bm.free(); return V,vol
def interior_clear(o,keep,cuts):
    assert o.matrix_world==Matrix.Identity(4) and o.parent is None, o.name
    AX="xyz"; BIG=500.
    boxes=[[(ax,"<=" if op==">=" else ">=",v)] for ax,op,v in keep]+cuts
    V0,vol0=_c22_eval(o); me=o.data; smooth=me.polygons[0].use_smooth; B0=[tuple(v.co) for v in me.vertices]
    tmp=bpy.data.objects.new("c22 clear tmp",me.copy()); SCENE.collection.objects.link(tmp); cutters=[]
    for k,box in enumerate(boxes):
        lo,hi=[-BIG]*3,[BIG]*3
        for ax,op,v in box:
            i=AX.index(ax); d=_c22_des(ax,v)
            if op=="<=": hi[i]=d
            else: lo[i]=d
        cm=bpy.data.meshes.new("c22 cutter"); vs=[(x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
        cm.from_pydata(vs,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); cm.update()
        bm=bmesh.new(); bm.from_mesh(cm); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(cm); bm.free()
        c=bpy.data.objects.new("c22 cutter",cm); SCENE.collection.objects.link(c); cutters.append(c)
        b=tmp.modifiers.new("c%d"%k,"BOOLEAN"); b.operation="DIFFERENCE"; b.solver="EXACT"; b.object=c
    dg=bpy.context.evaluated_depsgraph_get(); new=bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bm=bmesh.new(); bm.from_mesh(new); bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth=smooth; p.material_index=0
    corners=[box for box in boxes if len(box)>=2]
    if corners:   # an L-shaped cut leaves a concave edge, which the 30-degree tool radius would fillet back into the removed box:
        # the same 30-degree rule by weight, minus the edges on a removed box's inner corner line
        assert o.modifiers[0].type=="BEVEL" and o.modifiers[0].limit_method=="ANGLE" and abs(o.modifiers[0].angle_limit-.523599)<1e-5
        on=lambda p,box: all(abs(p[AX.index(ax)]-_c22_des(ax,v))<=1e-4 for ax,op,v in box)
        bm=bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table()
        weight=me.attributes.get("bevel_weight_edge") or me.attributes.new("bevel_weight_edge","FLOAT","EDGE"); nx=0
        for e in bm.edges:
            corner=any(on(e.verts[0].co,b) and on(e.verts[1].co,b) for b in corners); nx+=corner
            weight.data[e.index].value=float(not corner and e.calc_face_angle(0)>.523599)
        bm.free(); o.modifiers[0].limit_method="WEIGHT"; assert nx>0, ("c22 I2 no corner edge",o.name)
        print("C22 I2 %s: %d inner-corner edges left sharp"%(o.name,nx))
    for c in cutters: m=c.data; bpy.data.objects.remove(c); bpy.data.meshes.remove(m)
    m=tmp.data; bpy.data.objects.remove(tmp); bpy.data.meshes.remove(m); bpy.data.meshes.remove(new)
    V,vol=_c22_eval(o); S=S_BAKE
    fin=lambda p: (p.x*S+X_BAKE,p.y*S,p.z*S)
    F=[fin(p) for p in V]
    F0=[fin(p) for p in V0]
    for ax,op,v in keep:   # the evaluated bbox sits on each keep plane (+-0.01 finished), or the plane was already clear of the object
        i=AX.index(ax); ext=(min if op==">=" else max); e,e0=ext(f[i] for f in F),ext(f[i] for f in F0)
        clear=(e0>=v) if op==">=" else (e0<=v)
        if clear: print("C22 I2 %s: keep %s %s %.2f not binding (c21 extreme %.3f), unchanged %.3f"%(o.name,ax,op,v,e0,e)); assert abs(e-e0)<=.01
        else:   # nothing beyond the plane; it sits on it unless another ruled cut removed everything near it
            assert (e>=v-.01) if op==">=" else (e<=v+.01), ("c22 I2 keep plane",o.name,ax,op,v,e)
            if abs(e-v)>.01: print("C22 I2 %s: keep %s %s %.2f clear after the other cuts, extreme %.3f (c21 %.3f)"%(o.name,ax,op,v,e,e0))
    def inside(p):   # design-space base vertex strictly inside a removed region (1e-4 design)
        for box in boxes:
            if all((p[AX.index(ax)]<_c22_des(ax,v)-1e-4) if op=="<=" else (p[AX.index(ax)]>_c22_des(ax,v)+1e-4) for ax,op,v in box): return True
        return False
    def near(p):
        return any(abs(p[AX.index(ax)]-_c22_des(ax,v))<=1e-4 for box in boxes for ax,op,v in box)
    for box in cuts:   # nothing remains inside a removed box (0.01 finished inside its faces)
        n=sum(all((f[AX.index(ax)]<=v-.01) if op=="<=" else (f[AX.index(ax)]>=v+.01) for ax,op,v in box) for f in F)
        assert n==0, ("c22 I2 removed box not empty",o.name,box,n)
    r=vol/vol0; vmin=C22_VMIN.get(o.name,.90)
    if not C22_I2_DISPUTE: assert r>vmin, ("c22 I2 volume",o.name,r)
    # dispute check: the clip removes only what lies in the ruled regions; every c21 base vertex outside them survives unmoved and
    # every new base vertex is a c21 vertex or lies on a cut plane
    K0={tuple(round(c,6) for c in p) for p in B0 if not inside(p)}; B1=[tuple(v.co) for v in me.vertices]
    K1={tuple(round(c,6) for c in p) for p in B1}
    lost=K0-K1; extra=[p for p in B1 if tuple(round(c,6) for c in p) not in K0 and not near(p)]
    assert not lost and not extra, ("c22 I2 clip changed geometry outside the ruled regions",o.name,len(lost),len(extra))
    print("C22 I2 %s: ruled volume check %s (%.3f vs > %.2f)%s; outside-region base vertices kept %d/%d, new off-plane 0"%(o.name,
        "PASS" if r>vmin else "FAIL",r,vmin," - dispute: not asserted" if C22_I2_DISPUTE else "",len(K0),len(K0)))
    print("C22 I2 %s: volume %.1f -> %.1f finished mm3 (%.3f), %d verts"%(o.name,vol0*S**3,vol*S**3,r,len(me.vertices)))
# c22 I2 ruled F1 (bB): bA's ruled boxes on the bench back (|y| >= 16.94, z <= 20.45) opened the view onto the R rear tub at
# owner-front34-high (tub + flange 11.17 % > 10.70 %: -47.8 %, needs -50 %). The bench back instead loses only what lies inside its
# listed neighbours, each grown 0.02 finished mm along its vertex normals (EXACT DIFFERENCE).
C22_F1={"Rear bench back":[f"{L} rear {n}" for L in "LR" for n in ("inner arch liner","wheel tub","wheelhouse web")]}
def interior_clear_f1(o,names):
    assert o.matrix_world==Matrix.Identity(4) and o.parent is None, o.name
    V0,vol0=_c22_eval(o); me=o.data; smooth=me.polygons[0].use_smooth; B0={tuple(round(c,6) for c in v.co) for v in me.vertices}
    dg=bpy.context.evaluated_depsgraph_get(); tmp=bpy.data.objects.new("c22 clear tmp",me.copy()); SCENE.collection.objects.link(tmp); cutters=[]
    for k,n in enumerate(names):
        nb=bpy.data.objects[n]; bm=bmesh.new(); bm.from_object(nb,dg); bm.transform(nb.matrix_world)
        assert all(e.is_manifold for e in bm.edges), ("c22 I2 F1 neighbour not closed",n)
        bm.normal_update(); grow=.02/S_BAKE
        for v in bm.verts: v.co+=v.normal*grow
        cm=bpy.data.meshes.new("c22 cutter"); bm.to_mesh(cm); bm.free()
        c=bpy.data.objects.new("c22 cutter",cm); SCENE.collection.objects.link(c); cutters.append(c)
        b=tmp.modifiers.new("c%d"%k,"BOOLEAN"); b.operation="DIFFERENCE"; b.solver="EXACT"; b.object=c
    dg=bpy.context.evaluated_depsgraph_get(); new=bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bm=bmesh.new(); bm.from_mesh(new); bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth=smooth; p.material_index=0
    # the 30-degree tool radius by weight, without the new (cut) edges: a fillet there would grow back into the neighbour
    assert o.modifiers[0].type=="BEVEL" and o.modifiers[0].limit_method=="ANGLE" and abs(o.modifiers[0].angle_limit-.523599)<1e-5
    bm=bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table()
    weight=me.attributes.get("bevel_weight_edge") or me.attributes.new("bevel_weight_edge","FLOAT","EDGE"); nx=0
    for e in bm.edges:
        cut=any(tuple(round(c,6) for c in v.co) not in B0 for v in e.verts); nx+=cut
        weight.data[e.index].value=float(not cut and e.calc_face_angle(0)>.523599)
    bm.free(); o.modifiers[0].limit_method="WEIGHT"
    for c in cutters: m=c.data; bpy.data.objects.remove(c); bpy.data.meshes.remove(m)
    m=tmp.data; bpy.data.objects.remove(tmp); bpy.data.meshes.remove(m); bpy.data.meshes.remove(new)
    V,vol=_c22_eval(o); r=vol/vol0; vmin=C22_VMIN.get(o.name,.90)
    assert r>vmin, ("c22 I2 F1 volume",o.name,r)
    print("C22 I2 %s (F1, neighbours %s): volume %.1f -> %.1f finished mm3 (%.3f > %.2f PASS), %d verts, %d cut edges left sharp"%(
        o.name,", ".join(names),vol0*S_BAKE**3,vol*S_BAKE**3,r,vmin,len(me.vertices),nx))
def c23_retri(o):
    # c23 I1 (dispute-c23 ruling 1): F1 leaves two upright quads whose middle bottom corner sits ~0.001 off the line through its
    # neighbours, on the floor face's edge; the quad's short diagonal and the floor's triangulation both emit that sliver (an edge
    # used 4 times). Split each such quad along its other diagonal (from the middle corner) and triangulate the adjacent floor face
    # only. No vertex moves (asserted).
    me=o.data; bm=bmesh.new(); bm.from_mesh(me); bm.normal_update(); V0=[v.co.copy() for v in bm.verts]; tol=.005/S_BAKE; hits=[]
    for f in list(bm.faces):
        if len(f.verts)!=4: continue
        vs=list(f.verts)
        for i in range(4):
            p,q,r=vs[i-1].co,vs[i].co,vs[(i+1)%4].co; d=r-p; t=(q-p).dot(d)/d.length_squared
            fl=[g for g in vs[i].link_faces if g is not f and abs(g.normal.z)>.9]
            if 0<t<1 and (p+d*t-q).length<tol and fl: hits.append((f,vs[i],[v for v in vs if v not in (vs[i-1],vs[i],vs[(i+1)%4])][0],fl)); break
    floors={g for *_,fl in hits for g in fl}
    print("C23 I1 %s: sliver quads %s, floor faces %s"%(o.name,[f.index for f,*_ in hits],sorted((g.index,len(g.verts)) for g in floors)))
    assert len(hits)==2 and len(floors)==1, ("c23 I1 scope",len(hits),len(floors))
    for f,q,w,_ in hits: bmesh.ops.connect_verts(bm,verts=[q,w])
    bmesh.ops.triangulate(bm,faces=[g for g in floors if g.is_valid],quad_method="BEAUTY",ngon_method="BEAUTY")
    assert len(bm.verts)==len(V0) and all((v.co-V0[v.index]).length==0 for v in bm.verts), "c23 I1 moved a vertex"
    bm.to_mesh(me); bm.free(); me.update()
if C22_I2 or C23_I1:
    for _n,(_k,_c) in C22_CLEAR.items():
        if _n in C22_F1:
            interior_clear_f1(bpy.data.objects[_n],C22_F1[_n])
            if C23_I1: c23_retri(bpy.data.objects[_n])
        else: interior_clear(bpy.data.objects[_n],_k,_c)
if C23_I2: c23_move()
# c31 N1 (A-section inboard and narrower, F rays) and N10 (mirror seated on the moved trim). Design space, before the bake; y only.
def dYo31(z): return 2.69-.0486*(max(z,30.8)-30.8)
def dYi31(z): return .65+.137*(max(z,30.8)-32.5)
def mir31_dy(xf): return -1.25*max(0.,min(1.,(xf+28.67)/8.22))   # c31 N10 fallback F3 (head -1.25 only, root held): with the foot held, any root move drives the housing into the frame foot and the door skin's top (H1)
C31_FOOT=0   # c31 N1 deviation: the foot stays (the fixed Screen base's outer wedge, |y| 22.47-23.97 up to z 32.9, and the cowl end show beside any moved foot)
A32_Z0,A32_L=28.8,4.0   # c32 2.13 (AFOOT): the foot's weight runs in over z 28.8-32.8 (F1: 28.8-31.8)
def wfoot31(zf): return 1.0 if C31_FOOT else ease5((zf-A32_Z0)/A32_L) if C32_AFOOT else ease5((zf-33.4)/5.0)   # c31 N1 deviation: the section move is weighted in over z 33.4-38.4 (a product, so no kink where a cap would take over), above the fixed Screen base's outer wedge (top z 32.84 plus its bevel), behind the mirror head in F
def fade31(xf): return 1-ease5((xf+16.0)/8.0)   # c31 N1 deviation: 0 at x >= -8, so the header corner and the cant rail stay on the roof edge (H1)
C31_ROSTER=("A-pillar","front frame","front frame trim","A-foot trim sweep")
def c31_move():
    S,X=S_BAKE,X_BAKE
    for L,side in (("L","left"),("R","right")):
        objs=[bpy.data.objects[f"{L} {n}"] for n in C31_ROSTER]+[bpy.data.objects[f"Windscreen seal {side} edge"],bpy.data.objects[f"Windscreen side web {side}"]]
        pts=[]
        for o in objs:
            M=o.matrix_world; pts+=[M@v.co for v in o.data.vertices]
        fz=[(p.z*S,abs(p.y)*S) for p in pts if p.x*S+X<-6.0 and p.z*S>=30.0]
        bins={}
        for z,a in fz:
            k=int(z/.5); lo,hi=bins.get(k,(99.,-99.)); bins[k]=(min(lo,a),max(hi,a))
        def fit(i):
            xs=[(k+.5)*.5 for k in bins]; ys=[bins[k][i] for k in bins]; n=len(xs); mx=sum(xs)/n; my=sum(ys)/n
            b=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs); return lambda z: my+b*(z-mx)
        yin,yout=fit(0),fit(1)
        print("C31 N1 %s section fit: inner |y| %.2f at z 31, %.2f at z 41; outer %.2f / %.2f"%(L,yin(31),yin(41),yout(31),yout(41)))
        for o in objs:
            M=o.matrix_world; Mi=M.inverted(); me=o.data; dm=0.
            for v in me.vertices:
                w=M@v.co; xf,zf,a=w.x*S+X,w.z*S,abs(w.y)*S; zc=max(zf,30.8)
                f=max(0.,min(1.,(a-yin(zc))/max(.5,yout(zc)-yin(zc))))
                d=(dYi31(zf)+f*(dYo34(zf)-dYi31(zf)))*fade31(xf) if C34_LID else (dYi31(zf)+f*(dYo31(zf)-dYi31(zf)))*wfoot31(zf)*fade31(xf)
                if d>0:
                    w.y-=math.copysign(d/S,w.y); v.co=Mi@w; dm=max(dm,d)
            me.update(); print("C31 N1 %s: max inboard move %.2f"%(o.name,dm))
        dfoot=dYo34(30.8) if C34_LID else dYo31(30.8)*wfoot31(30.8)
        o=bpy.data.objects[f"{L} front belt trim"]; M=o.matrix_world; Mi=M.inverted(); dm=0.
        for v in o.data.vertices:   # its forward end follows the foot, faded out over 6 mm aft of x -24
            w=M@v.co; d=dfoot*(1-ease5((w.x*S+X+24.0)/6.0))
            if d>0: w.y-=math.copysign(d/S,w.y); v.co=Mi@w; dm=max(dm,d)
        o.data.update(); print("C31 N1 %s: max inboard move %.2f"%(o.name,dm))
        for n in ("mirror housing","mirror face","mirror arm"):
            o=bpy.data.objects[f"{L} {n}"]; M=o.matrix_world; Mi=M.inverted()
            for v in o.data.vertices:
                w=M@v.co; d=mir31_dy(w.x*S+X); w.y-=math.copysign(abs(d)/S,w.y); v.co=Mi@w
            o.data.update()
        if C34_LID: continue   # c34: the arm is seated last, after the followers (c34_foot)
        tp=[]
        for n in ("front frame trim","front frame","A-pillar"):
            ob=bpy.data.objects[f"{L} {n}"]; tp+=[(ob.matrix_world@v.co)*S for v in ob.data.vertices]
        o=bpy.data.objects[f"{L} mirror arm"]; M=o.matrix_world; Mi=M.inverted(); W_=[M@v.co for v in o.data.vertices]
        ym=sum(abs(w.y) for w in W_)/len(W_); gaps=[]
        x0,x1=min(w.x for w in W_)*S,max(w.x for w in W_)*S; z0,z1=min(w.z for w in W_)*S,max(w.z for w in W_)*S
        near=[abs(p.y) for p in tp if x0-.7<=p.x<=x1+.7 and z0-.7<=p.z<=z1+.7]
        if near:
            t=max(near)+.05
            for v,w in zip(o.data.vertices,W_):
                if abs(w.y)<ym:
                    gaps.append(abs(w.y)*S-max(near)); w.y=math.copysign(t/S,w.y); v.co=Mi@w
            o.data.update()
        print("C31 N10 %s: head dy %.2f, root 0 (F3); arm inboard gap before seating %s -> 0.05"%(L,mir31_dy(-20.45),"%.2f..%.2f"%(min(gaps),max(gaps)) if gaps else "none"))
def c32_foot():   # c32 2.13: the followers take the outer section's field dYo31*wfoot31*fade31, so nothing fixed shows beside the foot
    S,X=S_BAKE,X_BAKE
    def mv(o,g):
        M=o.matrix_world; Mi=M.inverted(); dm=0.
        for v in o.data.vertices:
            w=M@v.co; xf,zf,a=w.x*S+X,w.z*S,abs(w.y)*S
            d=dYo31(zf)*wfoot31(zf)*fade31(xf)*g(xf,zf,a)
            if d>1e-9: w.y-=math.copysign(d/S,w.y); v.co=Mi@w; dm=max(dm,d)
        o.data.update(); print("C32 AFOOT %s: max inboard move %.2f"%(o.name,dm))
    mv(bpy.data.objects["Screen base"],lambda xf,zf,a: ease5((a-21.97)/.5))   # the outer wedge (|y| 22.47-23.97) moves whole
    for L in ("L","R"):
        mv(bpy.data.objects[f"{L} front door skin"],lambda xf,zf,a: 1-ease5((xf+31.2)/6.0))   # the skin's top front 6 mm
        for n in ("mirror housing","mirror face","mirror arm"): mv(bpy.data.objects[f"{L} {n}"],lambda xf,zf,a: 1.)
    # trim smoothness (c12 style): the A-foot trim sweep's centre line, |d2 y| between 0.5 mm samples over z 28-40
    for L in ("L","R"):
        o=bpy.data.objects[f"{L} A-foot trim sweep"]; P=[(o.matrix_world@v.co)*S for v in o.data.vertices]
        bins={}
        for p in P:
            if 28.0<=p.z<=40.0: bins.setdefault(int(p.z/.5),[]).append(p)
        c=[sum((q for q in bins[k]),Vector())/len(bins[k]) for k in sorted(bins)]
        ys=[abs(q.y) for q in c]; d2=[abs(ys[i+1]-2*ys[i]+ys[i-1]) for i in range(1,len(ys)-1)]; d1=[abs(b-a) for a,b in zip(ys,ys[1:])]
        print("C32 AFOOT %s trim sweep: %d bins z 28-40, max|d2| %.3f (limit 0.10), max step %.3f"%(L,len(c),max(d2) if d2 else -1,max(d1) if d1 else -1))
def dYo34(z): return 2.21+.0835*(min(max(z,30.0),43.0)-35.45)   # c34 M1: the A-section outer field, least squares through the four F targets; the foot released (w = 1)
def c34_foot():   # c34 M2: the followers take d = dYo34(zf) fade31(xf) g, no z ramp; then the arm is re-seated on the union
    S,X=S_BAKE,X_BAKE
    def mv(o,g):
        M=o.matrix_world; Mi=M.inverted(); dm=0.
        for v in o.data.vertices:
            w=M@v.co; xf,zf,a=w.x*S+X,w.z*S,abs(w.y)*S
            d=dYo34(zf)*fade31(xf)*g(xf,zf,a)
            if d>1e-9: w.y-=math.copysign(d/S,w.y); v.co=Mi@w; dm=max(dm,d)
        o.data.update(); print("C34 foot %s: max inboard move %.2f"%(o.name,dm))
    def tree(o):
        return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    # Screen base: the outer wedge moves whole; the ramp runs in over |y| 19.5-22.0 so no column (1.5 pitch) passes its inboard neighbour and the wiper seat (|y| < 19.47) stays
    # (a 0.5 ramp at 21.97 folds the 1.5-pitch slab), and beside the dash's outer end the moved columns stop 0.10 outboard of it
    o=bpy.data.objects["Screen base"]; A0=[abs((o.matrix_world@v.co).y)*S for v in o.data.vertices]; mv(o,lambda xf,zf,a: ease5((a-19.5)/2.5))
    dp=[(bpy.data.objects["Dashboard and toe board"].matrix_world@v.co)*S for v in bpy.data.objects["Dashboard and toe board"].data.vertices]
    dp=[p for p in dp if abs(p.y)>18.0 and 28.0<=p.z<=33.0]; dx0,dy1=min(p.x for p in dp)+X,max(abs(p.y) for p in dp)
    M=o.matrix_world; Mi=M.inverted(); nc=0
    for v,a0 in zip(o.data.vertices,A0):
        w=M@v.co
        if a0>18.0 and w.x*S+X>=dx0-.10 and abs(w.y)*S<dy1+.10: w.y=math.copysign((dy1+.10)/S,w.y); v.co=Mi@w; nc+=1
    o.data.update(); print("C34 foot Screen base: %d vertices aft of x %.2f held 0.10 outboard of the dash end (|y| %.2f)"%(nc,dx0-.10,dy1))
    # the seal's front edge runs out to |y| 23.96 under the released foot; it follows the Screen base ramp so its end stays under the pillar
    mv(bpy.data.objects["Windscreen seal front edge"],lambda xf,zf,a: ease5((a-19.5)/2.5))
    for L,side in (("L","left"),("R","right")):
        o=bpy.data.objects[f"{L} cowl"]; am=max(abs((o.matrix_world@v.co).y) for v in o.data.vertices)*S
        mv(o,lambda xf,zf,a,am=am: ease5((a-(am-C34_CW))/C34_CW))
        mv(bpy.data.objects[f"{L} front door skin"],lambda xf,zf,a: (1-ease5((xf+31.2)/6.0))*ease5((zf-27.5)/1.5))
        # the mirror: g = 1, scaled back (k, one factor for the three parts) only as far as it must to stay clear of the door skin and belt trim
        ms=[bpy.data.objects[f"{L} {n}"] for n in ("mirror housing","mirror face","mirror arm")]
        W0={o.name:[o.matrix_world@v.co for v in o.data.vertices] for o in ms}
        c=sum(W0[ms[0].name],Vector())/len(W0[ms[0].name]); dc=dYo34(c.z*S)*fade31(c.x*S+X)   # rigid: one d at the housing's centre (per vertex, the z slope shears the face's ngons into zero-area triangles)
        D0={o.name:[dc for w in W0[o.name]] for o in ms}
        def put(k):
            for o in ms:
                Mi=o.matrix_world.inverted()
                for v,w,d in zip(o.data.vertices,W0[o.name],D0[o.name]): v.co=Mi@Vector((w.x,w.y-math.copysign(k*d/S,w.y),w.z))
                o.data.update()
        fx=[tree(bpy.data.objects[f"{L} {n}"]) for n in ("front door skin","front belt trim")]
        def hit(): return any(tree(o).overlap(t) for o in ms[:2] for t in fx)
        k=1.; put(k)
        if hit():
            lo,hi=0.,1.
            for _ in range(14):
                k=(lo+hi)/2; put(k)
                if hit(): hi=k
                else: lo=k
            k=lo; put(k)
        print("C34 foot %s mirror: g 1 scaled by k %.3f (inboard move %.2f at the root)"%(L,k,k*max(D0[ms[0].name])))
    for L,side in (("L","left"),("R","right")):
        tp=[]
        for n in ("front frame trim","front frame","A-pillar"):
            ob=bpy.data.objects[f"{L} {n}"]; tp+=[(ob.matrix_world@v.co)*S for v in ob.data.vertices]
        ob=bpy.data.objects[f"Windscreen side web {side}"]; tp+=[(ob.matrix_world@v.co)*S for v in ob.data.vertices]
        o=bpy.data.objects[f"{L} mirror arm"]; M=o.matrix_world; Mi=M.inverted(); W_=[M@v.co for v in o.data.vertices]
        ym=sum(abs(w.y) for w in W_)/len(W_); gaps=[]
        x0,x1=min(w.x for w in W_)*S,max(w.x for w in W_)*S; z0,z1=min(w.z for w in W_)*S,max(w.z for w in W_)*S
        near=[abs(p.y) for p in tp if x0-.7<=p.x<=x1+.7 and z0-.7<=p.z<=z1+.7]
        if near:
            t=max(near)+C34_ARM
            for v,w in zip(o.data.vertices,W_):
                if abs(w.y)<ym:
                    gaps.append(abs(w.y)*S-max(near)); w.y=math.copysign(t/S,w.y); v.co=Mi@w
            o.data.update()
        o=bpy.data.objects[f"{L} A-foot trim sweep"]; P=[(o.matrix_world@v.co)*S for v in o.data.vertices]
        bins={}
        for p in P:
            if 28.0<=p.z<=43.0: bins.setdefault(int(p.z/.5),[]).append(p)
        c=[sum((q for q in bins[k]),Vector())/len(bins[k]) for k in sorted(bins)]
        ys=[abs(q.y) for q in c]; d2=[abs(ys[i+1]-2*ys[i]+ys[i-1]) for i in range(1,len(ys)-1)]
        print("C34 foot %s: trim max|d2| %.3f (limit .10), arm gap min %s -> %.2f"%(L,max(d2) if d2 else -1,"%.2f"%min(gaps) if gaps else "none",C34_ARM))
C34_CW,C34_ARM=(4.0,.10) if int(os.environ.get("ANTARES_C34_F1","1")) else (3.0,.05)   # ruled F1: the cowl's g over 4 mm, the arm at +0.10
if C34_LID:
    _z=[i*.5 for i in range(56,87)]; _d=[dYo34(z) for z in _z]; _d2=max(abs(_d[i+1]-2*_d[i]+_d[i-1]) for i in range(1,len(_d)-1))
    _r=[dYo34(z)-t for z,t in ((31.8,2.28),(33.8,1.69),(36.6,2.07),(39.6,2.80))]
    print("C34 M1 dYo34 at 31.8/33.8/36.6/39.6: %s; residuals %s; max|d2| %.3f"%([round(dYo34(z),3) for z in (31.8,33.8,36.6,39.6)],[round(r,2) for r in _r],_d2))
    assert all(abs(r)<=.40 for r in _r) and _d2<=.10 and fade31(-8)==0
if C31_HEADER:
    assert abs(dYo31(30.8)-2.69)<.02 and abs(dYo31(39.6)-2.26)<.02 and abs(dYi31(32.5)-.65)<.02 and abs(dYi31(39.7)-1.64)<.02 and fade31(-8)==0
    print("C31 dY31 OK (fade 0 at x -8, foot held, weight z 33.4-38.4, %.2f); C31 mir31 F3 %.2f"%(C31_FOOT,mir31_dy(-20.45)))
    c31_move()
    if C34_LID: c34_foot()
    elif C32_AFOOT: c32_foot()
if os.environ.get("ANTARES_SELFCHECK"): print("SELFCHECK: in-build self-checks passed; stopping before the bake (nothing saved)"); sys.exit(0)
T_BAKE=bake_scale()
for job in SPLITS: cut_part(*job,T_BAKE)
if N2_RET or C17_C5:   # c14 C14-4 fail-closed (c17: also with C5, which re-cuts the bumper under the surround): the surround and chin exist, within 15 % of c12's triangle counts
    for n,k12 in (("L lamp surround",5444),("R lamp surround",5442),("L lamp chin",3078),("R lamp chin",3078)):
        me=bpy.data.objects[n].data; me.calc_loop_triangles(); k=len(me.loop_triangles)
        print("C14-4 %s: %d triangles (c12 %d, %+.1f %%)"%(n,k,k12,100*(k-k12)/k12))
        assert k>0 and abs(k-k12)<=.15*k12, ("C14-4 empty or changed", n, k, k12)
def c5_post_bake(T):
    """c5 D5a and D6 B3 on the evaluated stock, in finished units. The bevel's clamp-overlap is global per object, so a base-mesh edit
    moves bevel arcs far from it (the landing by up to 0.025, the tower's arcs on the facets next to the clamp); applying the bevel
    first keeps every vertex inside the tower clamp and above the landing floor exactly c4's."""
    S,sx=T.to_scale().x,T.translation.x
    def apply(o,name):
        assert o.matrix_world==Matrix.Identity(4) and o.modifiers[0].name==name, (o.name,[m.name for m in o.modifiers])
        with bpy.context.temp_override(object=o,active_object=o): bpy.ops.object.modifier_apply(modifier=name)
    for s,L in SIDES:
        tw=bpy.data.objects[L+" strut tower"]; apply(tw,"Tool radius"); yc=ST_CLAMP*S
        for v in tw.data.vertices:
            if abs(v.co.y)>yc: v.co.y=s*yc
        tw.data.update()
        gl=bpy.data.objects[L+" bonnet gutter landing"]; gl["antares_bevel_width"]=gl.modifiers["Tool radius"].width; apply(gl,"Tool radius")
        # B3's floor z >= 9.7+sqrt(12^2-(x-AX0)^2)-.05 d over |x-AX0| < 12: the circle r 12 about (AX0, 9.65), 720 facets (sag 1e-4),
        # turned half a facet so no corner sits on x = AX0, where the tub has a row (a = pi/2): the two cuts met there in 2 slivers
        n=720; cx,cz,R=S*AX[0]+sx,S*9.65,S*TUB_RO; y0,y1=sorted((s*15*S,s*30*S))
        vs=[(cx+R*cos(2*pi*(i+.5)/n),y,cz+R*sin(2*pi*(i+.5)/n)) for y in (y0,y1) for i in range(n)]
        fs=[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]+[list(range(n))[::-1],list(range(n,2*n))]
        me=bpy.data.meshes.new(L+" landing floor cutter"); me.from_pydata(vs,[],fs)
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
        cutter=bpy.data.objects.new(me.name,me); bpy.context.scene.collection.objects.link(cutter)
        b=gl.modifiers.new("Tub floor","BOOLEAN"); b.operation="DIFFERENCE"; b.solver="EXACT"; b.object=cutter
        with bpy.context.temp_override(object=gl,active_object=gl):
            bpy.ops.object.modifier_move_to_index(modifier=b.name,index=0); bpy.ops.object.modifier_apply(modifier=b.name)
        bpy.data.objects.remove(cutter,do_unlink=True); bpy.data.meshes.remove(me)
        while len(gl.data.materials)>1 and gl.data.materials[-1] is None: gl.data.materials.pop()   # the cutter's empty slot
        assert [m.name for m in gl.data.materials]==[m.name for m in tw.data.materials] and {p.material_index for p in gl.data.polygons}=={0}
        print(f"c5 post-bake: {tw.name} clamped at |y| {yc:.4f}; {gl.name} floored, modifiers {[m.name for m in gl.modifiers]}")
c5_post_bake(T_BAKE)
# c6 Item 3: c5's deck bevel was the old skin's, baked into the lid in design units before the scale; the one slab's
# live bevel is evaluated after it, so its width takes the scale to keep the deck where it was
bpy.data.objects["Boot lid tail panel"].modifiers["Tool radius"].width*=T_BAKE.to_scale().x
def sharp_over_30():
    """c6 T10d/T10e: without a hardening bevel a 90-degree end smooths into its flank (the quarter's end cap, the lid's y-end
    to underside), and the lid's live bevel marks its own 18-22 degree strip boundaries sharp. On the final evaluated mesh,
    just before the weighted normals, an edge is sharp exactly when its dihedral is over 30 degrees."""
    ng=bpy.data.node_groups.new("Sharp over 30 degrees","GeometryNodeTree")
    for io in ("INPUT","OUTPUT"): ng.interface.new_socket("Geometry",in_out=io,socket_type="NodeSocketGeometry")
    N,L=ng.nodes,ng.links; gi,go=N.new("NodeGroupInput"),N.new("NodeGroupOutput"); ang=N.new("GeometryNodeInputMeshEdgeAngle")
    le=N.new("FunctionNodeCompare"); le.data_type,le.operation="FLOAT","LESS_EQUAL"; le.inputs[1].default_value=math.radians(30)
    ss=N.new("GeometryNodeSetShadeSmooth"); ss.domain="EDGE"
    L.new(gi.outputs[0],ss.inputs["Geometry"]); L.new(ang.outputs["Unsigned Angle"],le.inputs[0])
    L.new(le.outputs[0],ss.inputs["Shade Smooth"]); L.new(ss.outputs[0],go.inputs[0])
    for n in ["Boot lid tail panel"]+[L_+" rolled rear quarter" for _,L_ in SIDES]:
        o=bpy.data.objects[n]; g=o.modifiers.new("Sharp over 30 degrees","NODES"); g.node_group=ng
        o.modifiers.move(len(o.modifiers)-1,[m.name for m in o.modifiers].index("Weighted corner normals"))
sharp_over_30()
# c10 R2: the photographed tail face over the lamps stands 1.50 further forward. Every vertex of the tail's parts moves in x only,
# by tail_dx of its c9 (finished) x: nothing at or ahead of x 62.25 moves, everything from the corner arc's first station
# (x 66.84) back moves rigidly by -1.50, and a smoothstep joins them, so the deck roll and the corner keep c9's shape.
R2_ROSTER=["Boot lid tail panel","Tail lamp bridge","Tail shut strip","Tail shut web","Lid side shut web","Lid side shut web.001",
           "Rear plate bezel","Rear plate bezel.001","Rear plate bezel.002","Rear plate bezel.003","Rear plate blank",
           "Plate mounting pad","Boot lock"]+[L_+" "+n for _,L_ in SIDES for n in ("smoked lamp lens","upper optic","upper optic.001",
           "lower optic","lower optic.001","rolled rear quarter","tail corner under lid","boot lid side rail","boot gutter web",
           "boot gutter landing")]
if C30_TAIL: R2_ROSTER+=[L_+" "+n for _,L_ in SIDES for n in ("tail lamp frame","tail lamp frame.001","tail lamp divider","tail lamp divider.001")]
def tail_dx(x,a=61.75,b=66.84,d=(-1.50,-1.00,0.)[R2_FB]): return d*ease((x-a)/(b-a))
if shell_only and R2_FB<2:
    for n in R2_ROSTER:
        o=bpy.data.objects[n]; bpy.context.view_layer.update(); mw=o.matrix_world.copy(); inv=mw.inverted()
        for v in o.data.vertices:
            w=mw@v.co; w.x+=tail_dx(w.x); v.co=inv@w
        o.data.update()
def stitch_closed_wing(label):
    """Join only the buried, complementary ten-cell port after both tool stacks.
    Everything outside the two open disks comes from the evaluated stock sheets."""
    objects=[bpy.data.objects[label+" "+n] for n in ("wing front top","front wing")]
    dg=bpy.context.evaluated_depsgraph_get();ev=[o.evaluated_get(dg) for o in objects]
    meshes=[o.to_mesh() for o in ev];points=[[v.co[:] for v in m.vertices] for m in meshes]
    def edge(a,b): return tuple(sorted((a,b)))
    # c13 N2.1: the port is the run of coincident opposed quads (sheet 0 facing +x, sheet 1 -x) in the end wall, inside the
    # return's swept window, from the first row at or over the lens tip's seal height up to the first row where the sheets part.
    side_=next(s for s,L in SIDES if L==label); zlo=S_BAKE*N2_TIPZ[side_]-1e-6
    win=lambda q: all(S_BAKE*-64.9+X_BAKE<=x and abs(y)>=S_BAKE*24.0 for x,y,z in q)
    wall=[{},{}]
    for k,m in enumerate(meshes):
        for p in m.polygons:
            q=tuple(points[k][v] for v in p.vertices)
            if p.normal.x*(1-2*k)>.999999 and win(q): wall[k].setdefault(frozenset(q),p)
    col=sorted(((min(c[2] for c in q),max(c[2] for c in q),q) for q,p in wall[0].items() if len(q)==4),key=lambda t:(t[0],t[1]))
    xs={round(c[0],6) for t in col for c in t[2]}; assert len(xs)==1, xs
    run=[]
    for z0,z1,q in col:
        if z0<zlo: continue
        if run and abs(z0-run[-1][1])>1e-6: break
        if q not in wall[1]:
            if run: break
            continue
        run.append((z0,z1,q))
    disks=[];loops=[];keys=[]
    for k,m in enumerate(meshes):
        disk={};boundary={}
        for z0,z1,q in run:
            p=wall[k][q]; vs=p.vertices[:]; disk[p.index]=tuple(points[k][v] for v in vs)
            for a,b in zip(vs,vs[1:]+vs[:1]):
                e=edge(a,b)
                if e in boundary:del boundary[e]
                else:boundary[e]=(a,b)
        area=sum(m.polygons[i].area for i in disk)
        assert len(disk)>=1 and len(boundary)==2*len(disk)+2 and area>0, (len(disk),len(boundary),area)
        if not N2_RET: assert len(disk)==10 and len(boundary)==22 and abs(area-2.99521)<.00003, (len(disk),len(boundary),area)
        disks.append(disk);loops.append(boundary);keys.append({frozenset(q) for q in disk.values()})
    xport=next(iter(run[0][2]))[0]; N2_PORT[label]=(xport,run[-1][1])
    print("N2.1 port %s: x %.6f, %d opposed quads, %d boundary edges, area %.5f, z %.6f..%.6f"%(label,xport,len(disks[0]),len(loops[0]),area,run[0][0],run[-1][1]))
    directed=[{(points[k][a],points[k][b]) for a,b in loop.values()} for k,loop in enumerate(loops)]
    assert keys[0]==keys[1] and directed[0]=={(b,a) for a,b in directed[1]}
    port={points[0][v]:v for pair in loops[0] for v in pair}
    aftport={v for pair in loops[1] for v in pair};assert len(port)==len(aftport)==len(loops[0])
    # C09: the port is frozen at round 16's (vertex count, index order and position within 5e-6 on both sheets), so the
    # donor faces extend_closed_port names stay valid; a nose change that moves it must rewrite the seam, not drift it.
    got=[[k,len(points[k])]+[[i]+list(points[k][i]) for i in sorted({v for pair in loops[k] for v in pair})] for k in (0,1)]
    ref_path=HERE.parent/"data"/"c09_port.json"
    if os.environ.get("ANTARES_C09_RECORD"):
        rec=json.loads(ref_path.read_text()) if ref_path.exists() else {}
        rec[label]=got; ref_path.write_text(json.dumps(rec,indent=0))
    if os.environ.get("ANTARES_C13_RECORD"):   # c13 N2.1: the port as the geometric finder finds it
        p13=HERE.parent/"data"/"c13_port.json"; rec=json.loads(p13.read_text()) if p13.exists() else {}
        rec[label]=got; p13.write_text(json.dumps(rec,indent=0))
    ref=json.loads(ref_path.read_text())[label]
    if not N2_RET: assert [[g[0],g[1]]+[q[0] for q in g[2:]] for g in got]==[[r[0],r[1]]+[q[0] for q in r[2:]] for r in ref], f"C09 {label}: port vertex count or order changed"
    if not N2_RET: assert all(abs(a-b)<5e-6 for g,r in zip(got,ref) for p,q in zip(g[2:],r[2:]) for a,b in zip(p[1:],q[1:])), f"C09 {label}: port moved"
    verts=points[0][:];aft={}
    for i,p in enumerate(points[1]):
        if i in aftport:aft[i]=port[p]
        else:aft[i]=len(verts);verts.append(p)
    maps=[range(len(points[0])),aft];faces=[];origin=[];smooth=[];norm=[];sharp=set()
    for k,m in enumerate(meshes):
        ids=maps[k];cn=[q.vector[:] for q in m.corner_normals]
        for e in m.edges:
            if e.use_edge_sharp:sharp.add(edge(*(ids[j] for j in e.vertices)))
        for p in m.polygons:
            if p.index in disks[k]:continue
            faces.append([ids[j] for j in p.vertices]);origin.append((1 if not k else -1)*(p.index+1))
            smooth.append(p.use_smooth);norm.extend(cn[i] for i in p.loop_indices)
    m=bpy.data.meshes.new(label+" wing, joined port");m.from_pydata(verts,[],faces);m.update()
    nv=len(points[0])+len(points[1])-len(port); nf=sum(len(q.polygons) for q in meshes)-len(disks[0])-len(disks[1])
    assert (len(m.vertices),len(m.polygons))==(nv,nf), (len(m.vertices),len(m.edges),len(m.polygons),nv,nf)   # the joined sheet: both stock sheets less the shared port
    # Materials on evaluated mesh copies are transient IDs, not saveable links.
    paint=objects[0].data.materials[0]
    assert paint==objects[1].data.materials[0] and not paint.is_evaluated
    m.materials.append(paint);m.polygons.foreach_set("use_smooth",smooth)
    for e in m.edges:e.use_edge_sharp=edge(*e.vertices) in sharp
    # Literal final-space Blender 5 free corner normals, not quantized fan-relative
    # normals. Both original edge fans remain exactly as they were before stitching.
    m.attributes.new("custom_normal","FLOAT_VECTOR","CORNER").data.foreach_set("vector",[v for n in norm for v in n])
    m.attributes.new("wing_source_face","INT","FACE").data.foreach_set("value",origin)
    m.update()
    for o in ev:o.to_mesh_clear()
    fore,old=objects;fore.data=m
    fore.vertex_groups.new(name="Aft wing").add(list(aft.values()),1.0,'REPLACE')
    groups["fixed"][:]=[(o,c) for o,c in groups["fixed"] if o!=old]
    bpy.data.objects.remove(old,do_unlink=True)
def extend_closed_port(side,label):
    """Cancel only the common lower ribbon of the next three opposed caps.
    Exact 2D intersections; shared knots are rounded once, never distance-welded."""
    from fractions import Fraction as Q
    from collections import defaultdict
    o=bpy.data.objects[label+" wing front top"];m=o.data;m.calc_loop_triangles()
    pos=[v.co[:] for v in m.vertices];cn=[v.vector[:] for v in m.attributes["custom_normal"].data]
    src=[a.value for a in m.attributes["wing_source_face"].data]
    # c13 N2.1: the donors are the three sheet-0 end-wall caps stacked on the port's top and, for each, the sheet-1 cap facing it
    # over the same z interval and the same outer (largest |y|) points; signed (source face + 1).
    xq,ztop=N2_PORT[label]
    def wallcap(f):
        q=[pos[i] for i in f.vertices]
        if abs(f.normal.x)<.999 or any(abs(c[0]-xq)>1e-6 for c in q): return None
        zs=[c[2] for c in q]; ym=max(abs(c[1]) for c in q)
        return min(zs),max(zs),ym,sorted(c for c in q if abs(abs(c[1])-ym)<1e-7)
    caps0=sorted((wc,src[f.index]) for f in m.polygons if src[f.index]>0 and f.normal.x>0 for wc in [wallcap(f)] if wc)
    donor=[];zc=ztop
    for wc,s0 in caps0:
        if len(donor)==3: break
        if wc[0]<ztop-1e-6: continue
        assert abs(wc[0]-zc)<1e-6, ("caps not stacked",wc[0],zc); zc=wc[1]
        mate=[src[f.index] for f in m.polygons if src[f.index]<0 and f.normal.x<0 for w2 in [wallcap(f)] if w2 and abs(w2[0]-wc[0])<1e-6 and abs(w2[1]-wc[1])<1e-6 and abs(w2[2]-wc[2])<1e-7]
        assert len(mate)==1, (s0,mate); donor.append((s0,mate[0]))
    donor=tuple(donor); assert len(donor)==3
    print("N2.1 donors",label,donor)
    level={s:j for j,row in enumerate(donor) for s in row}
    sub=lambda a,b:(a[0]-b[0],a[1]-b[1])
    cross=lambda a,b:a[0]*b[1]-a[1]*b[0]
    mix=lambda a,b,t:(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))
    yz=lambda i:(Q(abs(pos[i][1])),Q(pos[i][2]))
    cap={s:m.polygons[src.index(s)].vertices[:] for s in level}
    outer=[];alias={}
    for sign in (0,1):
        rows=[]
        for pair in donor:
            ids=cap[pair[sign]];zs=sorted({pos[i][2] for i in ids})
            a,b=[max((i for i in ids if pos[i][2]==z),key=lambda i:abs(pos[i][1])) for z in (zs[0],zs[-1])]
            if rows:assert rows[-1]==a
            else:rows.append(a)
            rows.append(b)
        if not sign:outer=rows
        else:
            assert rows[0]==outer[0] and all(pos[a]==pos[b] for a,b in zip(rows,outer))
            alias=dict(zip(rows[1:],outer[1:]))
    xp=pos[outer[0]][0];assert all(pos[i][0]==xp for ids in cap.values() for i in ids)
    O=list(map(yz,outer));P=[(y-(Q(1,10) if i<3 else 0),z) for i,(y,z) in enumerate(O)]
    assert all(P[i][1]<P[i+1][1] for i in range(len(P)-1)), P
    if not N2_RET: assert abs(float(P[3][1])-24.299921)<1e-6
    knots=[{a,b} for a,b in zip(P,P[1:])];frags=defaultdict(list)
    for tri in m.loop_triangles:
        fi=tri.polygon_index
        if src[fi] not in level:continue
        j=level[src[fi]];a=P[j];u=sub(P[j+1],a)
        q=list(map(yz,tri.vertices));h=[cross(u,sub(t,a)) for t in q];keep=[]
        for k,r in enumerate(q):
            l=(k+1)%3
            if h[k]>=0:keep.append(r)
            if h[k]*h[l]<0:keep.append(mix(r,q[l],h[k]/(h[k]-h[l])))
        if len(keep)<3:continue
        knots[j].update(t for t in keep if not cross(u,sub(t,a)))
        frags[fi].append((tri.index,tri.vertices[:],tri.loops[:],q,keep))
    print("N2.1 knots",label,[len(k)-2 for k in knots])
    assert all(len(k)>=2 for k in knots)
    if not N2_RET: assert [len(k)-2 for k in knots]==([3,2,1] if side>0 else [2,1,1])
    # P0 lies on the formerly shared cap-cap end edge; O0-P0 disappears.
    # The only identified old vertices are the coincident O1/O2/O3 pairs.
    cut={P[-1]:outer[-1]}
    for t in sorted(set.union(*knots),key=lambda a:a[::-1]):
        if t not in cut:cut[t]=len(pos);pos.append((xp,side*float(t[0]),float(t[1])))
    assert len({tuple(Vector(pos[i])) for i in cut.values()})==len(cut)
    faces=[];normals=[];tags=[];parents=[];smooth=[];diagonals=set()
    def emit(ids,ns,f,parent=-1):
        faces.append([alias.get(i,i) for i in ids]);normals.extend(ns);tags.append(src[f])
        parents.append(parent);smooth.append(m.polygons[f].use_smooth)
    for f in m.polygons:
        fi=f.index
        if src[fi] not in level:
            emit(f.vertices,[cn[i] for i in f.loop_indices],fi);continue
        j=level[src[fi]];a=P[j];u=sub(P[j+1],a)
        for tid,ids,ll,q,keep in frags[fi]:
            ring=[]
            for t,r in zip(keep,keep[1:]+keep[:1]):
                ring.append(t)
                if t in knots[j] and r in knots[j]:
                    ring+=sorted((n for n in knots[j] if min(t[1],r[1])<n[1]<max(t[1],r[1])),key=lambda n:n[1],reverse=t[1]>r[1])
            denom=cross(sub(q[1],q[0]),sub(q[2],q[0]));nodes={}
            for t in ring:
                if t in q:k=q.index(t);idx=ids[k];n=cn[ll[k]]
                else:
                    idx=cut[t];b=cross(sub(t,q[0]),sub(q[2],q[0]))/denom
                    c=cross(sub(q[1],q[0]),sub(t,q[0]))/denom
                    n=sum((float(w)*Vector(cn[l]) for w,l in zip((1-b-c,b,c),ll)),Vector()).normalized()[:]
                nodes[t]=(cut.get(t,idx),n)
            if ring!=q:
                # The old inboard endpoint is already shared. Don't give two
                # coincident hidden donor fragments the same *interior* chord.
                for k in sorted(range(len(ring)),key=lambda k:cross(u,sub(ring[k],a)),reverse=True):
                    if cross(u,sub(ring[k],a))<=0:continue
                    r=ring[k:]+ring[:k];chords={tuple(sorted((nodes[r[0]][0],nodes[t][0]))) for t in r[2:-1]}
                    if not chords.isdisjoint(diagonals):continue
                    diagonals.update(chords);ring=r;break
                else:raise ValueError("no conforming hidden triangulation")
            for k in range(1,len(ring)-1):
                a0,b0,c0=(nodes[t] for t in (ring[0],ring[k],ring[k+1]))
                emit((a0[0],b0[0],c0[0]),(a0[1],b0[1],c0[1]),fi,tid)
    ids=[i for i in range(len(pos)) if i not in alias];index={i:k for k,i in enumerate(ids)}
    group=o.vertex_groups["Aft wing"];aft={alias.get(v.index,v.index) for v in m.vertices if any(w.group==group.index for w in v.groups)}|set(cut.values())
    sharp={tuple(sorted(index[alias.get(i,i)] for i in e.vertices)) for e in m.edges if e.use_edge_sharp}
    me=bpy.data.meshes.new(label+" wing, extended buried port")
    me.from_pydata([pos[i] for i in ids],[],[[index[i] for i in f] for f in faces]);me.materials.append(m.materials[0])
    me.polygons.foreach_set("use_smooth",smooth)
    for e in me.edges:e.use_edge_sharp=tuple(sorted(e.vertices)) in sharp
    me.attributes.new("custom_normal","FLOAT_VECTOR","CORNER").data.foreach_set("vector",[v for n in normals for v in n])
    me.attributes.new("wing_source_face","INT","FACE").data.foreach_set("value",tags)
    me.attributes.new("port_parent_triangle","INT","FACE").data.foreach_set("value",parents)
    me.update();o.data=me;group.add([index[i] for i in sorted(aft)],1.0,'REPLACE')
    print("Extended buried port",label,"V/E/F",len(me.vertices),len(me.edges),len(me.polygons),"inner knots",[len(k)-2 for k in knots])
if shell_only:
    for s,label in SIDES:
        stitch_closed_wing(label)
        extend_closed_port(s,label)
# c6 Item 0: no headlamp wipers (the owner's trim sheet excludes them; c3 Item 4's wiper is removed)
if not shell_only:
    for g,(pt,axis,angle) in poses.items():
        o=rigs[g]
        for f,factor in [(1,0),(65,1),(125,0)]:
            o.rotation_euler[axis]=math.radians(angle)*factor
            o.keyframe_insert(data_path="rotation_euler",frame=f)
SCENE.frame_end=1 if shell_only else 125; SCENE.frame_set(1)
cam=stage(); point_camera(cam,tuple(T_BAKE@Vector((-267.769,140.6035,48.9729))))
# Preserve the owner's selected front-right view, fitted to the plate and wheel hubs.
az,el=map(math.radians,(150.5783,4.817))
cam.rotation_euler=Vector((-cos(el)*cos(az),-cos(el)*sin(az),-sin(el))).to_track_quat("-Z","Y").to_euler()
cam.data.type="PERSP"; cam.data.lens=36*1893.649/759
SCENE.render.resolution_x,SCENE.render.resolution_y=1518,886
for sc in bpy.data.screens:
    for area in sc.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
SCENE.render.image_settings.file_format="PNG"
SCENE.view_settings.view_transform="AgX"
if C33_FACE:   # c33 M1 lip33 + M2 landings, on the finished mesh: the bonnet's lower visible lip is laid 0.40 over the lens top
    # (LT, read from the built lenses by 0.5 bins) and over the indicator top (IT); only the lip's lower skin moves (its top surface and
    # the bonnet's crown are untouched), faded back from the leading edge over 3 mm. The lamp top landings and the surround take
    # their tops to lip33 - 0.15 (black), so the seam reads as one thin dark line and nothing behind it shows.
    def c33_lip():
        dg=bpy.context.evaluated_depsgraph_get()
        def wverts(n):
            o=bpy.data.objects[n]; e=o.evaluated_get(dg); me=e.to_mesh(); V=[o.matrix_world@v.co for v in me.vertices]; e.to_mesh_clear(); return V
        def topbins(names,lo,hi):
            B={}
            for n in names:
                for v in wverts(n):
                    k=round(abs(v.y)*2)/2
                    if lo<=k<=hi: B[k]=max(B.get(k,-1e9),v.z)
            return B
        LTb=topbins(("L headlamp","R headlamp"),11.5,22.0); ITb=topbins(("L indicator","R indicator"),22.0,27.5)
        T=[i*.5 for i in range(0,60)]
        raw={}
        for t in T:
            if 11.5<=t<=22.0: raw[t]=LTb[t]+.40
            elif 22.0<t<=27.5: raw[t]=ITb[t]+.40
        # fair: the taut curve inside the seam band (0.36-0.44 over the lens top / indicator top): (1,2,1)/4 smoothing with a level
        # start at 11.5 (where the ease5 ramp ends flat), projected back into the band each pass
        K=sorted(raw); F=dict(raw); it=4000
        lo={t:raw[t]-.04 for t in K}; hi={t:raw[t]+.04 for t in K}
        for _ in range(it):
            P=[F[K[1]]]+[F[t] for t in K]+[2*F[K[-1]]-F[K[-2]]]
            F={t:min(hi[t],max(lo[t],(P[i]+2*P[i+1]+P[i+2])/4)) for i,t in enumerate(K)}
        def d2(F): return [2*(F[K[1]]-F[K[0]])/.25]+[(F[K[i-1]]-2*F[K[i]]+F[K[i+1]])/.25 for i in range(1,len(K)-1)]
        seam=[F[t]-LTb[t] for t in K if t<=22.0]
        def lip33(t):
            t=abs(t)
            if t<=9.0: return 19.963
            if t<=11.5: return 19.963+(F[11.5]-19.963)*ease5((t-9.0)/2.5)
            if t>=27.5: return F[27.5]
            i=int(t*2)/2; j=i+.5; u=(t-i)/.5
            return F[i]*(1-u)+F[j]*u
        dd=d2(F); sg=[1 if v>1e-4 else -1 if v<-1e-4 else 0 for v in dd]; sg=[v for v in sg if v]; flips=sum(1 for a,b in zip(sg,sg[1:]) if a!=b)
        print("C33 M1 lip33 self-check: LT %.2f-%.2f over 11.5-22, IT %.2f-%.2f over 22-27.5; taut %d passes; seam lip33-LT %.3f-%.3f (0.35-0.45); max |d2| %.3f /mm2 over 11.5-27.5 (<=0.25), d2 sign changes %d (<=2); centre %.3f; ramp 9-11.5 to %.3f"%(
            min(LTb[t] for t in K if t<=22),max(LTb[t] for t in K if t<=22),min(ITb[t] for t in K if t>22),max(ITb[t] for t in K if t>22),it,min(seam),max(seam),max(abs(v) for v in dd),flips,lip33(0),F[11.5]))
        assert .35-1e-6<=min(seam) and max(seam)<=.45+1e-6 and max(abs(v) for v in dd)<=.25+1e-9 and flips<=2 and abs(lip33(0)-19.963)<1e-3
        globals()["lip33"]=lip33
        def prep(n):
            o=bpy.data.objects[n]
            if o.modifiers and o.modifiers[0].type=="BEVEL":
                with bpy.context.temp_override(object=o,active_object=o): bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
            assert o.matrix_world==Matrix.Identity(4); return o
        # bonnet: the lip line (frontmost x and lowest z within 1 mm behind it) per 0.25 bin, then the lower skin moves by lip33 - lip
        o=prep("Bonnet skin"); me=o.data; V=[v.co.copy() for v in me.vertices]
        XE={}; 
        for v in V:
            k=round(abs(v.y)*4)/4; XE[k]=min(XE.get(k,1e9),v.x)
        LB={}
        for v in V:
            k=round(abs(v.y)*4)/4
            if v.x<=XE[k]+1.0: LB[k]=min(LB.get(k,1e9),v.z)
        ks=sorted(XE)
        def at(D,t):
            t=min(max(t,ks[0]),ks[-1]); i=max(0,min(len(ks)-2,bisect.bisect_right(ks,t)-1)); a,b=ks[i],ks[i+1]; u=(t-a)/(b-a); return D[a]*(1-u)+D[b]*u
        C={}
        for v in V:
            c=(round(abs(v.y)*4),round(v.x*4)); lo,hi=C.get(c,(1e9,-1e9)); C[c]=(min(lo,v.z),max(hi,v.z))
        TE={}
        for v in V:
            k=round(abs(v.y)*4)/4
            if v.x<=XE[k]+.25: TE[k]=max(TE.get(k,-1e9),v.z)
        H33=sorted(TE[k]-LB[k] for k in TE if 13.0<=k<=18.0)[len([k for k in TE if 13.0<=k<=18.0])//2]   # the lip face's own height over the lamps (median)
        TMAX=22.0; dzs=[]; nmv=0; ncl=0
        _xm=bpy.data.objects["Radiator crossmember landing"].evaluated_get(dg); _xmm=_xm.to_mesh(); _xmm.calc_loop_triangles()
        XM=BVHTree.FromPolygons([bpy.data.objects["Radiator crossmember landing"].matrix_world@v.co for v in _xmm.vertices],[tuple(t.vertices) for t in _xmm.loop_triangles]); _xm.to_mesh_clear()
        _DTM=os.environ.get("ANTARES_C33_DT","0")   # c33 eye fix: levelling the lip face's top edge (raw b6, or smoothed: s) folded the crown over the lamps, so it is off: the top edge stays c32's
        DT0={k:(min(0.0,lip33(min(k,TMAX))+H33-TE[k]) if _DTM!="0" else 0.0) for k in TE}
        DTS={k:sum(DT0[j]*math.exp(-.5*((j-k)/2.0)**2) for j in DT0 if abs(j-k)<=6.0)/sum(math.exp(-.5*((j-k)/2.0)**2) for j in DT0 if abs(j-k)<=6.0) for k in DT0}
        for i,v in enumerate(V):
            t=abs(v.y)
            if t<=9.0: continue
            tt=min(t,TMAX); D=(lip33(tt)-at(LB,tt))*((1-ease5((t-19.75)/1.25)) if C33_CORNER else 1.0); Dt=min(0.0,at(DTS,tt))*(1-ease5((t-22.0)/1.5))   # the face's top edge comes down level with it (never up), tapering out over the corner
            dx=v.x-at(XE,tt); wx=1.0 if dx<=.6 else 1-ease5((dx-.6)/1.4); wt=1.0 if dx<=.3 else 1-ease5((dx-.3)/15.7)   # a long fade, so the crown takes it as a gentle slope, not a dent
            if (wx<=0 or abs(D)<1e-6) and (wt<=0 or Dt>-1e-6): continue
            lo,hi=C[(round(t*4),round(v.x*4))]; sz=min(1.0,max(0.0,(hi-v.z)/max(.05,hi-lo)))
            dz=D*max(0.0,wx)*sz+Dt*max(0.0,wt)*(1-sz)
            if dz<0:   # never down on to the (frozen) crossmember: 0.08 over it
                h=XM.ray_cast(Vector((v.x,v.y,v.z+.01)),Vector((0,0,-1)),3.0)
                if h[0] is not None and h[0].z+.08>v.z+dz: dz=min(0.0,h[0].z+.08-v.z); ncl+=1
            if dz: me.vertices[i].co.z+=dz; nmv+=1; dzs.append(dz)
        me.update()
        V2=[v.co for v in me.vertices]; LB2={}
        for v in V2:
            k=round(abs(v.y)*4)/4
            if v.x<=XE[k]+1.0: LB2[k]=min(LB2.get(k,1e9),v.z)
        err=[(k,LB2[k]-lip33(k)) for k in sorted(LB2) if 11.5<=k<=21.0]
        TE2={}
        for v in me.vertices:
            k=round(abs(v.co.y)*4)/4
            if v.co.x<=XE[k]+.25: TE2[k]=max(TE2.get(k,-1e9),v.co.z)
        _te=[TE2[k]-lip33(k) for k in sorted(TE2) if 11.5<=k<=22.0]
        print("C33 M1 Bonnet skin: %d held 0.08 over the crossmember; lip face height H33 %.3f; top edge - lip33 over 11.5-22: %.3f..%.3f (c32 %.3f..%.3f)"%(ncl,H33,min(_te),max(_te),
              min(TE[k]-lip33(k) for k in TE if 11.5<=k<=22.0),max(TE[k]-lip33(k) for k in TE if 11.5<=k<=22.0)))
        print("C33 M1 Bonnet skin: %d vertices moved, dz %.3f..%.3f; lip after - lip33 over 11.5-21.0: %.3f..%.3f; centre lip %.3f"%(nmv,min(dzs),max(dzs),min(e for _,e in err),max(e for _,e in err),LB2[0.0]))
        # landings and surround: the top to lip33 - 0.15, the top 0.4 mm stretched
        for L in "LR":
            for n in (L+" headlamp top landing",L+" indicator top landing",L+" lamp surround"):
                o=prep(n); me=o.data; TB={}
                for v in me.vertices:
                    k=round(abs(v.co.y)*4)/4; TB[k]=max(TB.get(k,-1e9),v.co.z)
                nm=0
                for v in me.vertices:
                    t=abs(v.co.y); k=round(t*4)/4
                    if t<9.0 or t>27.5: continue
                    D=((lip33(t)-.15)-TB[k])*ease5((t-9.4)/.8); w=max(0.0,1-(TB[k]-v.co.z)/.4)   # inboard of 9.4 (the jamb landing) the landing keeps c32's
                    if w>0: v.co.z+=D*w; nm+=1
                me.update()
                TB2={}
                for v in me.vertices:
                    k=round(abs(v.co.y)*4)/4
                    if 11.5<=k<=27.5: TB2[k]=max(TB2.get(k,-1e9),v.co.z)
                e=[TB2[k]-(lip33(k)-.15) for k in TB2]
                print("C33 M2 %s: %d vertices; top - (lip33-0.15) %.3f..%.3f over %d bins"%(n,nm,min(e),max(e),len(e)))
    c33_lip()
bpy.context.preferences.filepaths.save_version=0
if not shell_only: export()
if C22_I1:   # c22 I1: the headlamps' lens faces take the clear lens material; the print part stays silver (4 filament colours)
    for n in ("L headlamp","R headlamp"):
        o=bpy.data.objects[n]; k=0
        for sl in o.material_slots:
            if sl.material==MATS["silver"]: sl.material=MATS["lens"]; k+=1
        assert k==1 and [c for ob,c in groups["fixed"] if ob==o]==["silver"], (n,k)
    C33_FOGLENS=1   # c33 2.10: 0 keeps c32's satin display on the fog lenses (2.7 fallback "c32 lens")
    if C33_VALUE and C33_FOGLENS:   # c33 2.10: the fog lenses take the same display lens; their print colour stays silver
        for n in ("L fog lamp","R fog lamp"):
            o=bpy.data.objects[n]; k=0
            for sl in o.material_slots:
                if sl.material==MATS["silver"]: sl.material=MATS["lens"]; k+=1
            assert k==1 and [c for ob,c in groups["fixed"] if ob==o]==["silver"], (n,k)
    assert not any(c=="lens" for items in groups.values() for _,c in items)
    assert {c for items in groups.values() for _,c in items}<={"green","black","silver","red"}
    assert [m.name for m in bpy.data.materials if "lamp lens" in m.name]==["05 • Clear lamp lens"]
    assert sorted(o.name for o in bpy.data.objects if any(sl.material==MATS["lens"] for sl in o.material_slots))==(["L fog lamp","L headlamp","R fog lamp","R headlamp"] if C33_VALUE and C33_FOGLENS else ["L headlamp","R headlamp"])
if C33_FACE:   # c33 M6 le33: no crescent, no rings; the lens is one clear field with a 0.45 graphite perimeter line, and the
    # indicator's body-colour outer end is an exact bisected curve (ends at xe - 2.0, rounded r 1.2), so its edge is smooth, not torn
    PER33=.45
    def c33_lamp_graphic():
        from mathutils.kdtree import KDTree
        for L in "LR":
            o=bpy.data.objects[L+" headlamp"]; me=o.data; M=o.matrix_world; R3=M.to_3x3()
            me.materials.append(MATS["black"]); kd=len(me.materials)-1
            W=[M@v.co for v in me.vertices]
            fr=[(R3@p.normal).normalized().x<-.35 for p in me.polygons]
            ef={}
            for p in me.polygons:
                for ek in p.edge_keys: ef.setdefault(ek,[]).append(fr[p.index])
            B=[]
            for (a,b),fl in ef.items():
                if any(fl) and not all(fl):
                    va,vb=W[a],W[b]; n=max(1,int((vb-va).length/.02))
                    B+=[va.lerp(vb,i/n) for i in range(n+1)]
            T=KDTree(len(B))
            for i,v in enumerate(B): T.insert(v,i)
            T.balance()
            nd=0; dmax=0.0; nfr=0
            if C33_LENSCUT:   # c33 fix: the line's inner edge is cut exactly on the 0.45 offset (edges split, faces split), not picked face by face, so it is one clean edge, not a staircase
                bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
                frb={f:fr[f.index] for f in bm.faces}
                # the boundary samples smoothed over 0.8 mm (the front/side split steps along the inboard curve), and the bottom is one straight
                # line in the front view: through the outboard and inboard (|y| 10) bottom corners + 0.45, raised until it clears the bottom + 0.45 everywhere
                Bs=[sum((B[j] for _,j,_ in T.find_range(v,.8)),Vector())/len(T.find_range(v,.8)) for v in B]
                Ts=KDTree(len(Bs))
                for i,v in enumerate(Bs): Ts.insert(v,i)
                Ts.balance()
                ZL={}
                for v in B:
                    k=round(abs(v.y)*2)/2; ZL[k]=min(ZL.get(k,1e9),v.z)
                to,ti=max(ZL),10.0; zo,zi=ZL[to]+PER33,ZL[ti]+PER33
                zline=lambda t:zo+(zi-zo)*(to-t)/(to-ti)
                rz=max(0.0,max(ZL[k]+PER33-zline(k) for k in ZL if ti<=k<=to)); zline0=zline; zline=lambda t:zline0(t)+rz
                FV={}
                for f in bm.faces:
                    if frb[f]:
                        for v in f.verts:
                            if v not in FV:
                                w=M@v.co; d=min(Ts.find(w)[2]-PER33,w.z-zline(abs(w.y))); FV[v]=0.0 if abs(d)<.03 else d
                for e in [e for e in bm.edges if e.link_faces and all(frb[f] for f in e.link_faces)]:
                    a,b=e.verts; fa,fb=FV[a],FV[b]
                    if fa*fb<0:
                        ne,nv=bmesh.utils.edge_split(e,a,fa/(fa-fb)); FV[nv]=0.0
                ns=0
                for f in [f for f in bm.faces if frb.get(f)]:
                    vs=list(f.verts); z=[i for i,v in enumerate(vs) if FV[v]==0.0]
                    if len(z)==2 and (z[1]-z[0]) not in (1,len(vs)-1) and any(FV[v]<0 for v in vs) and any(FV[v]>0 for v in vs):
                        r=bmesh.utils.face_split(f,vs[z[0]],vs[z[1]])
                        frb[f]=True; frb[r[0]]=True; ns+=1
                for f in bm.faces:
                    if not frb.get(f): continue
                    nfr+=1
                    if sum(FV[v] for v in f.verts)/len(f.verts)<0:
                        f.material_index=kd; nd+=1
                        if all((M@v.co).z>zline(abs((M@v.co).y))+.03 for v in f.verts): dmax=max(dmax,max(Ts.find(M@v.co)[2] for v in f.verts))
                bm.to_mesh(me); bm.free(); me.update()
                bw=[zline(k)-ZL[k] for k in ZL if ti<=k<=to]
                print("C33 fix %s headlamp: graphite line cut on the %.2f offset of the boundary smoothed over 0.8, %d faces split; bottom one straight line z %.2f (|y| %.1f) to %.2f (|y| %.1f), band %.2f-%.2f"%(L,PER33,ns,zline(to),to,zline(ti),ti,min(bw),max(bw)))
            else:
                for p in me.polygons:
                    if not fr[p.index]: continue
                    nfr+=1
                    if T.find(M@p.center)[2]<PER33-.05:
                        p.material_index=kd; nd+=1; dmax=max(dmax,max(T.find(W[i])[2] for i in p.vertices))
            assert dmax<=.50, dmax
            print("C33 M6 %s headlamp: %d front faces, %d graphite perimeter faces (line %.2f), max graphite vertex distance %.3f <= 0.50, 0 ring faces, 0 crescent"%(L,nfr,nd,PER33,dmax))
            o=bpy.data.objects[L+" indicator"]; me=o.data; M=o.matrix_world; Mi=M.inverted()
            me.materials.append(MATS["green"]); kg=len(me.materials)-1
            V=[M@v.co for v in me.vertices]; xe=max(v.x for v in V); z0=min(v.z for v in V); z1=max(v.z for v in V); R=1.2
            def xb(z):   # the boundary: x = xe-2.0 on the straight, rounded r 1.2 into the top and bottom edges
                d=min(R,z-z0,z1-z); return xe-2.0-(R-math.sqrt(max(0.,R*R-(R-d)**2)))
            K=8; P=[]   # chord points, top and bottom arcs, as (x,z)
            for k in range(K+1):
                th=.5*math.pi*k/K; P.append((xe-2.0-(R-R*math.sin(th)),z0+R-R*math.cos(th)))
            Pb=sorted(P,key=lambda q:q[1]); Pt=[(x,z0+z1-z) for x,z in Pb][::-1]
            chords=list(zip(Pb,Pb[1:]))+[((xe-2.0,z0+R),(xe-2.0,z1-R))]+list(zip(Pt,Pt[1:]))
            bm=bmesh.new(); bm.from_mesh(me); bm.transform(M)
            for (xa,za),(xb_,zb) in chords:
                if abs(zb-za)<1e-6: continue
                t=Vector((xb_-xa,0,zb-za)).normalized(); nrm=Vector((t.z,0,-t.x))
                bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=Vector((xa,0,za)),plane_no=nrm,dist=1e-5)
            def xpoly(z):
                for (xa,za),(xb_,zb) in chords:
                    if za-1e-9<=z<=zb+1e-9 and zb>za: return xa+(xb_-xa)*(z-za)/(zb-za)
                return xe-2.0-R
            ng=0
            for f in bm.faces:
                c=f.calc_center_median()
                if c.x>xpoly(c.z): f.material_index=kg; ng+=1
            bmesh.ops.dissolve_degenerate(bm,dist=1e-5,edges=bm.edges[:])
            bm.transform(Mi); bm.to_mesh(me); bm.free(); me.update()
            dev=max(abs(xpoly(z)-xb(z)) for z in [z0+.25*i for i in range(int((z1-z0)/.25)+1)])
            stp=max(abs(xpoly(z0+.25*(i+1))-xpoly(z0+.25*i)) for i in range(int((z1-z0)/.25)))
            print("C33 M6 %s indicator: outer end x %.2f (wrap end %.2f), %d faces body colour, exact bisect on %d chords; chord-to-arc deviation %.3f, largest 0.25 mm sample step %.3f"%(L,xe-2.0,xe,ng,len(chords),dev,stp))
    c33_lamp_graphic()
elif C31_NOSE:   # c31 N5/N4: the lamp read as colour on the existing faces (no dents). 'lens dark' is not a filament: it maps to the black.
    R31I,R31O=1.725,1.975   # c31 fix: the rings half as wide (0.25, was 1.6-2.1) and satin silver
    def c31_lamp_graphic():
        for L in "LR":
            o=bpy.data.objects[L+" headlamp"]; me=o.data; M=o.matrix_world; Mi=M.inverted()
            me.materials.append(MATS["black"]); kd=len(me.materials)-1
            me.materials.append(MATS["silver"]); ks=len(me.materials)-1   # c31 fix: thin light reflector rings, not black
            V=[M@v.co for v in me.vertices]; ya=[abs(v.y) for v in V]; y0,y1=min(ya),max(ya)
            def edge(lo):   # the lens's bottom (lo) / top z as a line in |y|, from the outer 10 % at each end
                r=[]
                for yy in (y0,y1):
                    zs=[v.z for v in V if abs(abs(v.y)-yy)<.1*(y1-y0)]; r.append(min(zs) if lo else max(zs))
                return lambda y,r=r: r[0]+(r[1]-r[0])*(y-y0)/(y1-y0)
            zlo,zhi=edge(True),edge(False); sg=1 if V[0].y>0 else -1
            bm=bmesh.new(); bm.from_mesh(me); bm.transform(M)
            def cut(co,no):
                g=bm.verts[:]+bm.edges[:]+bm.faces[:]; bmesh.ops.bisect_plane(bm,geom=g,plane_co=co,plane_no=no,dist=1e-5)
            # the crescent: the plane through t = 0.30 at both ends (normal in y-z)
            pa=Vector((0,sg*y0,zlo(y0)+.30*(zhi(y0)-zlo(y0)))); pb=Vector((0,sg*y1,zlo(y1)+.30*(zhi(y1)-zlo(y1))))
            dv=(pb-pa).normalized(); nrm=Vector((0,-dv.z,dv.y)); cut(pa,nrm)
            NP=32; RC=[]
            for ac in (11.8,16.45):
                zc=zlo(ac)+.58*(zhi(ac)-zlo(ac)); RC.append((sg*ac,zc))
                for r in (R31I,R31O):
                    for k in range(NP):
                        th=2*math.pi*k/NP; n=Vector((0,math.cos(th),math.sin(th))); cut(Vector((0,sg*ac,zc))+r*n,n)
            def ngon(y,z,yc,zc,r): return max(math.cos(2*math.pi*k/NP)*(y-yc)+math.sin(2*math.pi*k/NP)*(z-zc) for k in range(NP))<=r
            nd=nr=nf=0
            for f in bm.faces:
                n=f.normal
                if n.x>=-.35: continue
                nf+=1; c=f.calc_center_median()
                cres=(c-pa).dot(nrm)*(1 if nrm.z>0 else -1)<0
                ring=any(ngon(c.y,c.z,yc,zc,R31O) and not ngon(c.y,c.z,yc,zc,R31I) for yc,zc in RC)
                if cres: f.material_index=kd; nd+=1
                elif ring: f.material_index=ks; nr+=1
            bm.transform(Mi); bm.to_mesh(me); bm.free(); me.update()
            print("C31 N5 %s headlamp: %d front faces after the cuts, %d dark, %d silver ring; crescent below t 0.30, rings %.3f-%.3f (%d-gons) at |y| 11.8 / 16.45, t .58"%(L,nf,nd,nr,R31I,R31O,NP))
            o=bpy.data.objects[L+" indicator"]; me=o.data; M=o.matrix_world
            me.materials.append(MATS["green"]); kg=len(me.materials)-1
            V=[M@v.co for v in me.vertices]; xe=max(v.x for v in V); z0=min(v.z for v in V); z1=max(v.z for v in V); R=1.2; ng=0
            for p in me.polygons:
                c=M@p.center; d=min(R,c.z-z0,z1-c.z); xc=xe-2.0-(R-math.sqrt(max(0.,R*R-(R-d)**2)))   # the lens's outer end 2.0 in along the wrap, rounded r 1.2
                if c.x>xc: p.material_index=kg; ng+=1
            print("C31 N4 %s indicator: outer end at x %.2f (wrap end %.2f), %d faces to body colour"%(L,xe-2.0,xe,ng))
    c31_lamp_graphic()
# G2: the cabin and engine bay stay in the file (and in the print groups) but sit in one hidden collection, so the closed
# exterior reads like the photographs; --show-interior brings them back.
# The cabin floor and rear floor pan stay: they are body structure and close the roof's running gap and the shut gaps from below.
INTERIOR=("Bench piping","Centre console stack","Console top","Dash vent","Dashboard and toe board","dashboard end",
          "Front seat back","Front seat cushion","Gauge bezel","Gauge dial","Gear knob","Gear lever","Head restraint","Horn pad",
          "Instrument binnacle","Parcel shelf","Rear bench back","Rear bench cushion","Rear head restraint",
          "Rear seat bulkhead","Seat bolster","Seat rail","Steering column","Steering spoke","Steering wheel","Transmission tunnel")
if not show_interior:
    hid=bpy.data.collections.new("Interior • hidden"); SCENE.collection.children.link(hid)
    for o in list(SCENE.objects):
        if o.type=="MESH" and any(o.name.startswith(k) or o.name[2:].startswith(k) for k in (C22_I2_HIDE if C22_I2 or C23_I1 else INTERIOR)):
            for c in list(o.users_collection): c.objects.unlink(o)
            hid.objects.link(o)
    hid.hide_render=True; hid.hide_viewport=True
    if C22_I2 or C23_I1:   # the ruled shown roster: 43 cabin forms in view, 11 small parts still hidden
        _sh=[o.name for o in SCENE.objects if o.type=="MESH" and o.name not in hid.objects and any(o.name.startswith(k) or o.name[2:].startswith(k) for k in INTERIOR)]
        assert len(_sh)==43 and len(hid.objects)==11, (len(_sh),len(hid.objects))
        if C34_CABIN:   # c34 item 4 (display only; the print filament stays 02): the shown cabin matte, no satin highlights
            CABIN=mat("02 • Graphite / cabin",(.023,.026,.03),.03,.95); CABIN.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value=.05
            _n=0
            for _o in (bpy.data.objects[n] for n in _sh):
                for _i,_m in enumerate(_o.data.materials):
                    if _m==MATS["black"]: _o.data.materials[_i]=CABIN; _n+=1
            print("C34 cabin: %d of the %d shown cabin objects take the matte display (the silver ones keep 03)"%(_n,len(_sh)))
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.collection==hid: lc.exclude=True
bpy.ops.object.select_all(action="DESELECT")
dest=ROOT/("Exterior-study.blend" if shell_only else "Antares.blend")
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
if "--render" in sys.argv:
    from render_views import render
    render(SCENE,ROOT)
print("Built",dest,sum(map(len,groups.values())),"print meshes")
