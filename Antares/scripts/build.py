"""Private Mk1-era saloon study. Blender 5.x; millimetres, nose at -X."""
import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("ANTARES_OUT", HERE.parent)).resolve()
ROOT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0, str(HERE))
from math import cos, sin, pi, sqrt

SCENE = bpy.context.scene
if not bpy.app.background:
    raise RuntimeError("Run the generator in a fresh background Blender; do not overwrite a live scene")
bpy.ops.wm.read_factory_settings(use_empty=True)
SCENE = bpy.context.scene
SCENE.name = "Antares | private saloon study"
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
        shader.inputs["Coat Weight"].default_value = .06
        shader.inputs["Coat Roughness"].default_value = .45
    return m


MATS = {"green": mat("01 • Midnight pine satin", (.0056, .0185, .0116), .08, .62),
        "black": mat("02 • Graphite / rubber", (.023, .026, .03), .03, .62),
        "silver": mat("03 • Satin aluminium", (.49, .54, .58), .70, .29),
        "red": mat("04 • Garnet lens", (.195, .0137, .0232), .15, .26)}   # owner's photo: dark wine red, not bright red
# Render-only finish for black-PLA glazing (the slicer still takes these parts as "black").
GLAZING = mat("02 • Graphite / glazing", (.004, .005, .006), 0, .18)
GLAZED = ("Windscreen", "Rear screen", "glass", "quarter light", "B-pillar", "lamp lens", "lamp bridge")
groups, cols, rigs = {}, {}, {}
# Per-side running clearances. Substitute measured coupon choices before a production print.
FIT = {"door": .40, "lid": .40, "wheel": .40}
poses = {"bonnet": ((-33.5, 0, 27), 1, 53), "boot": ((50.5, 0, 27.6), 1, -52)}
for s, label in ((-1, "L"), (1, "R")):
    for x, name in ((-29.9, "front"), (6.95, "rear")):
        poses[f"{label}_{name}_door"] = ((x, 24.65 * s, 17), 2, 34 * s)
    for x, name in ((-46.5, "front"), (40.8, "rear")):
        poses[f"{label}_{name}_wheel"] = ((x, 23.6 * s, 9.6), 1, 360)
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
    obj.data.materials.append(GLAZING if glazed else MATS[colour])
    groups[group].append((obj, colour))
    if group in rigs:
        obj.parent = rigs[group]
        obj.matrix_parent_inverse = Matrix.Translation(-Vector(poses[group][0]))
    return obj


def mesh(name, vs, fs, group, colour, bevel=0, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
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
XF, XR, YP, ZP = -29.9, 6.95, 24.65, 17.0           # door pivots (front, rear), pivot |y|, pivot z
AX = (-46.5, 40.8); ARC_Z, AR = 9.8, 12.2            # axle x positions, wheel-arch centre z and radius
Z_SILL, SKIN, SHUT = 7.2, 1.3, .45
WK=[(-75,23.2),(-74,24.6),(-72,25.8),(-68,27.0),(-62,27.45),(-52,27.62),(-30,27.7),(0,27.75),(30,27.74),(45,27.68),(55,27.6),(64,27.3),(68.5,26.8),(72,25.8),(74,24.6),(75,23.2)]
ZBK=[(-73.5,24.0),(-71.5,24.25),(-64,25.6),(-55,27.0),(-45,28.4),(-38,29.3),(-31,30.0),(-15,30.6),(5.6,31.1),(30.6,31.7),(41,31.9),(52,31.6),(63,31.0),(73.8,30.2)]
LOW=[(6.6,-2.3),(7.2,-1.55),(8.5,-.9),(11,-.38),(14,-.08),(16.8,0)]
HIGH=[(0,0),(.225,-.08),(.507,-.30),(.75,-.62),(.894,-.95),(.972,-1.45),(1,-2.1)]
ROWS=[0,.03,.07,.12,.18,.25,.33,.42,.52,.62,.71,.79,.855,.905,.945,.972,.99,1]
ZCK=[(-71.5,24.8),(-68,25.9),(-62,27.2),(-55,28.25),(-45,29.6),(-38,30.45),(-34.3,31.0)]
def W(x): return curve(x,WK)
def ZB(x): return curve(x,ZBK)
def Y(x,z): return W(x)+(curve(z,LOW) if z<=16.8 else curve((z-16.8)/(ZB(x)-16.8),HIGH))
def inner_y(x,z): return Y(x,z)-SKIN if z<=16.8 else max(Y(x,z)-SKIN, W(x)-2.9)
def arch_top(x):
    for ax in AX:
        if abs(x-ax)<=AR+1e-6: return ARC_Z+sqrt(max(0,AR*AR-(x-ax)**2))
    return ARC_Z
def r_fix(xp,z): return sqrt(1.75**2+(Y(xp-1.75,min(z,ZB(xp-1.75)))-YP)**2)+SHUT
def arc(xp): return lambda z,y: xp-sqrt(max(0,r_fix(xp,z)**2-(y-YP)**2))
def solve(xc,z,yf):
    if not callable(xc): return xc
    x=xc(z,26.0)
    for _ in range(4): x=xc(z,yf(x))
    return x
def door_tin(xp): return lambda x,z: max(inner_y(x,z)-YP, min(1.58-.16*(x-xp), Y(x,z)-YP-.9))
def glass_y(z): return 25.8-.26*(z-31)
def fy(z): return glass_y(z)-.35
def bonnet_hw(x): return W(x)-3.3
def bonnet_top(x,y):
    ze=ZB(x)+.35; zk=curve(x,ZCK); return ze+(zk-ze)*(1-min(1,(y/bonnet_hw(x))**2))
def land(x,y): return bonnet_top(x,y)-2.24
def rear_lo(x):
    if x<=27.38: return Z_SILL
    if x<36.839: return ARC_Z+sqrt(max(0,13.4**2-(x-AX[1])**2))
    return 24.99-sqrt(max(0,6.25-(x-36.1)**2))
def slab(name, top, base, g="fixed", c="green", r=.1):
    n,m=len(top),len(top[0]); vs=[tuple(v) for col in top for v in col]+[tuple(v) for col in base for v in col]
    fs=[[i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1] for i in range(n-1) for j in range(m-1)]
    fs+=[[v+n*m for v in reversed(f)] for f in fs.copy()]
    border=[i*m for i in range(n)]+[(n-1)*m+j for j in range(1,m)]+[i*m+m-1 for i in range(n-2,-1,-1)]+list(range(m-2,0,-1))
    fs+=[[a,b,b+n*m,a+n*m] for a,b in zip(border,border[1:]+border[:1])]
    return mesh(name,vs,fs,g,c,r)
def side(name, cols, s, g="fixed", c="green", r=.1, curl=True):
    top,base=[],[]
    for xo,xi,zlo,zhi,tin in cols:
        if zhi is None: zhi=ZB(solve(xo,28,lambda x:W(x)-2.1))
        iy=(lambda x,z: YP+tin(x,z)) if tin else inner_y
        o_,i_=[],[]
        for f in ROWS:
            z=zlo+(zhi-zlo)*f
            x=solve(xo,z,lambda x:Y(x,z)); o_.append((x,s*Y(x,z),z))
            x=solve(xi,z,lambda x:iy(x,z)); i_.append((x,s*iy(x,z),z))
        if curl:
            x=solve(xo,zhi,lambda x:W(x)-2.4); o_.append((x,s*(W(x)-2.4),ZB(x)+.28))
            x=solve(xi,zhi,lambda x:W(x)-2.9); i_.append((x,s*(W(x)-2.9),ZB(x)+.35))
        top.append(o_); base.append(i_)
    return slab(name,top,base,g,c,r)
def path(pts,u):
    i=min(int(u),len(pts)-2); t=u-i
    p0,p1,p2,p3=[Vector(pts[max(0,min(len(pts)-1,k))]) for k in (i-1,i,i+1,i+2)]
    return .5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3)
def strip(name,x0,x1,z0,z1,s,g="fixed",c="black",out=.3,inn=.4,xb=None):
    xb=xb or (x0,x1); n=max(3,int(abs(x1-x0)/1.5)+2)
    top=[[(x,s*(Y(x,z)+out),z) for z in seq(z0,z1,4)] for x in seq(x0,x1,n)]
    base=[[(x,s*(Y(x,z)-inn),z) for z in seq(z0,z1,4)] for x in seq(xb[0],xb[1],n)]
    return slab(name,top,base,g,c,.06)
def bx(name,x0,x1,y0,y1,z0,z1,g="fixed",c="black",r=.15):
    return box(name,((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(abs(x1-x0),abs(y1-y0),abs(z1-z0)),g,c,r)
def band(name,half,z0,z1,depth,g="fixed",c="black",C=(-40,0),lean=0,nz=4,r=.12,sub=3,mirror=True,out=0,zl=None,ymin=0,inset=None,zs=None):
    # A plan-following strip: outer face on the plan (moved out by `out`), `depth` deep towards C, leaning in by `lean`.
    # ymin clips the solid at |y| = ymin and caps the cut, clear of a lid that moves past it.
    # inset(x,y,z) moves the face further in at height z; zs(x,y,lo,hi) replaces the even z samples.
    pts=([(x,-y) for x,y in reversed(half[1:])]+half) if mirror else half
    top,base=[],[]
    for u in seq(0,len(pts)-1,(len(pts)-1)*sub+1):
        P=path(pts,u)
        T=(path(pts,min(u+.01,len(pts)-1))-path(pts,max(u-.01,0))).normalized()
        N=Vector((-T.y,T.x))
        if N.dot(Vector(C)-P)<0: N=-N
        P=P-N*out; P=Vector((min(75,max(-75,P.x)),P.y))   # nothing may pass the 150 mm end planes
        lo=z0(P.x,P.y) if callable(z0) else z0; hi=z1(P.x,P.y) if callable(z1) else z1
        ref=lo if zl is None else zl
        tc,bc=[],[]
        for z in (zs(P.x,P.y,lo,hi) if zs else seq(lo,hi,nz)):
            Q=P+N*((z-ref)*math.tan(math.radians(lean))+(inset(P.x,P.y,z) if inset else 0)); R=Q+N*depth
            tc.append((Q.x,Q.y,z)); bc.append((R.x,R.y,z))
        top.append(tc); base.append(bc)
    o=slab(name,top,base,g,c,r)
    if ymin:   # a per-vertex clamp would fold the solid into zero-area faces
        bm=bmesh.new(); bm.from_mesh(o.data)
        s=math.copysign(1,sum(v.co.y for v in bm.verts))
        cut=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=1e-6,
                                   plane_co=(0,s*ymin,0),plane_no=(0,s,0),clear_inner=True)["geom_cut"]
        bmesh.ops.holes_fill(bm,edges=[e for e in cut if isinstance(e,bmesh.types.BMEdge)])
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        bm.to_mesh(o.data); bm.free(); o.data.update()
        # The bevel leaves sub-micron edges at the acute cap corners; they would collapse at plate float precision.
        w=o.modifiers.new("Weld bevel slivers","WELD"); w.mode,w.merge_threshold="CONNECTED",1e-4
    return o
def bar(p,q,w,n=6,m=3):   # (x,z) grid of a member of width w on the upper side of p->q
    d=Vector((q[0]-p[0],q[1]-p[1])); L=d.length; d=d/L; nr=Vector((-d.y,d.x))
    if nr.y<0: nr=-nr
    return [[(p[0]+d.x*L*i/(n-1)+nr.x*w*j/(m-1),p[1]+d.y*L*i/(n-1)+nr.y*w*j/(m-1)) for j in range(m)] for i in range(n)]
def fslab(name,cols,g,s,c="black",lo=-.6,hi=.65):
    return slab(name,[[(x,s*(fy(z)+hi),z) for x,z in col] for col in cols],
                [[(x,s*(fy(z)+lo),z) for x,z in col] for col in cols],g,c,.08)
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
ZCR=[(-11.4,44.8),(4,45.2),(33.8,43.8)]
def zc(x): return curve(x,ZCR)            # never name a local variable zc
def ry(x): return fy(zc(x)-1.2)-1.05      # about 21.07
def roof_top(x,y): return zc(x)-1.2*(y/ry(x))**2
def zc2(x): return zc(x) if x<=33.8 else 43.8-.047*(x-33.8)   # zc continued past its last key at the same slope
def ry2(x): return fy(zc2(x)-1.2)-1.05
def roof_top2(x,y): return zc2(x)-1.2*(y/ry2(x))**2
TX,TY=40.0,19.9          # rear-screen top corner = C-pillar inner top (S4, S2: slim pillars, roof corners swept back)
def xs_top(y): return 33.8+(TX-33.8)*min(1,abs(y)/TY)**2    # roof rear edge, i.e. the screen opening's top
ZBC=[(51,32.2),(56,32.0),(62,31.6),(68,31.1),(73.8,30.4)]
def boot_top(x,y):
    zs=ZB(x)+.35; return zs+(curve(x,ZBC)-zs)*(1-min(1,(y/(W(x)-2.9))**2))
def lid_hw(x):
    t=min(1,max(0,(x-55)/2.5)); return 16.4+4.4*t*t*(3-2*t)
# The boot lid widens through a jog at x 55-57.5 and opens forwards over it. Each y-section sweeps independently,
# so the deck and its web stop JD further forward and the lid side rails start JR further back; between a rail and
# the lid edge the skin thins to 0.6 where the jog is steep. Swept radial clearance >= 0.37 (2D section model).
JD,JR=.85,.8
def lid_rs(x): return lid_hw(x-JR)-.3      # outer edge of the boot lid side rail
def lid_te(x):                             # lid edge thickness
    t=min(1,max(0,(x-55)/2.5)); return 1.2-.6*min(1,max(0,10.56*t*(1-t)-.5))
def jx(x0,x1,n0,n1): return seq(x0,54,n0)[:-1]+seq(54,58.4,30)+seq(58.4,x1,n1)[1:]   # 0.15 steps across the jog
def xd(z): return 38.6-.511*(z-31.85)     # rear-door divider rear edge
def CF(z): return 46.6-1.05*(z-31.3)      # fixed quarter light's rear edge = C-pillar sail's front edge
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
FB=[(-74.7,0),(-74.7,18),(-74.5,21),(-73.95,23.4),(-72.8,25),(-71.4,26),(-69,26.9),(-66,27.4),(-62,27.75),(-58.8,27.85)]
# Nose and lamp plan. Its corner wraps out to the wing's side face, so the lamp's outer end meets the wing flush.
LP=[(-73.6,0),(-73.6,8),(-73.4,14),(-72.9,19),(-71.9,22.6),(-70.2,24.9),(-68,26.35),(-66,26.95)]
RB=[(75,0),(75,18),(74.8,21),(74.2,23.4),(73,25),(71.5,26),(69,26.9),(66,27.4),(62,27.75),(58,27.8),(55.6,27.8)]
RP=[(-x,y) for x,y in [(-73.6,0),(-73.6,8),(-73.4,14),(-72.9,19),(-71.9,22.6),(-70.2,24.9),(-68,26),(-66,26.5)]]
TAN8=math.tan(math.radians(8))
LEAN=math.tan(math.radians(10))
def partys(plan,ys,s=1): return [(xof(plan,y),s*y) for y in ys]
def plan_offset(plan,d,n=241):   # band()'s normal maths on the mirrored plan, moved d towards (-40,0); y >= 0 half
    pts=[(x,-y) for x,y in reversed(plan[1:])]+plan; out=[]
    for u in seq(0,len(pts)-1,n):
        P=path(pts,u); T=(path(pts,min(u+.01,len(pts)-1))-path(pts,max(u-.01,0))).normalized()
        N=Vector((-T.y,T.x))
        if N.dot(Vector((-40,0))-P)<0: N=-N
        q=P+N*d
        if q.y>=0: out.append((q.x,q.y))
    return out
FACE=plan_offset(LP,-.12+(24.0-18.2)*LEAN)   # lamp and beak faces at bonnet-edge height (10 deg lean from z 18.2)
def xface(y): return curve(abs(y),[(q[1],q[0]) for q in FACE])
def yface(x): return curve(x,[(q[0],q[1]) for q in FACE if q[1]>20])
def rx(y): return xof(RP,y)
def rxz(y,z): return rx(y)-max(0,z-18)*TAN8   # tail panel leans forward 8 degrees above z 18
# Owner's car: the boot's trailing edge and the tail corners' tops roll over, and the lamps start right under the roll.
# Lid skin, lid tail panel, rear deck and tail corners all follow this one arc, so the shut lines show no step.
RR=2.5
def rz0(y): return boot_top(rxz(y,30.5)-.6,y)   # height of the tail's top edge (30.7-31.3)
def rzc(y): return rz0(y)-RR                     # roll centre and lower tangent: >= 28.2, clear of the lamps' top at 27.4
def rxc(y): return rxz(y,rzc(y))-RR              # roll centre x = upper tangent
def rdrop(x,y):   # top surfaces curve down on to the roll ...
    d=x-rxc(y); return RR-sqrt(max(0,RR*RR-d*d)) if d>0 else 0
def rpull(y,z):   # ... and the tail faces curve forward under it
    e=z-rzc(y); return RR-sqrt(max(0,RR*RR-e*e)) if e>0 else 0
def rzs(y,lo,hi,m=7):   # z samples: the leaning face, then evenly round the roll up to `hi`
    zc=rzc(y); pe=math.asin(max(0,min(1,(hi-zc)/RR))); return seq(lo,zc,4)+[zc+RR*sin(pe*k/m) for k in range(1,m+1)]
def rxs(y,xe,m=8):      # x samples round the roll from its upper tangent to `xe`
    pe=math.asin(max(0,min(1,(xe-rxc(y))/RR))); return [rxc(y)+RR*sin(pe*k/m) for k in range(1,m+1)]
SIDES=((-1,"L"),(1,"R"))

# ---------------------------------------------------------------- B. fixed body sides, sills and posts
def arch_xs(ax,lo=-99,hi=99): return [x for x in (ax-AR*cos(pi*j/36) for j in range(37)) if lo<=x<=hi]
for s,L in SIDES:
    cs=[(x,x,13,None,None) for x in (-66,-64,-62,-60.3,-58.75)]
    cs+=[(x,x,arch_top(x),None,None) for x in arch_xs(AX[0])]
    cs+=[(x,x,6.6,None,None) for x in (-34.22,-33.75)]+[(arc(XF),arc(XF),6.6,None,None)]
    side(L+" front wing",cs,s)
    def shut_face(name,zs,cols,end):
        top,base=[],[]
        for k in range(cols):
            tc,bc=[],[]
            for z in zs:
                zz=min(z,ZB(XF-1.75)); R=r_fix(XF,zz)
                xi=solve(arc(XF),zz,lambda x:inner_y(x,zz))
                p0=math.asin(max(-1,min(1,(inner_y(xi,zz)-YP+.3)/R))); ph=p0+(end(R)-p0)*k/(cols-1)
                tc.append((XF-R*cos(ph),s*(YP+R*sin(ph)),z)); bc.append((XF-(R+1.2)*cos(ph),s*(YP+(R+1.2)*sin(ph)),z))
            top.append(tc); base.append(bc)
        slab(name,top,base,"fixed","green",.08)
    # The inner face stops below the bonnet's swept rear corner; the visible outer shut face (|y| >= 24.8) keeps full height.
    shut_face(L+" A-post shut face",seq(5.0,28.4,16),10,lambda R:math.radians(-50))
    shut_face(L+" A-post shut face top",seq(28.0,ZB(XF-4.2)+1.6,5),4,lambda R:math.asin(.15/R))
    bx(L+" rocker",-34.5,29,s*21,s*23.85,4.6,6.8,c="green")
    zs=seq(4.6,31.5,8)
    slab(L+" B-post",[[(x,s*(YP-.31-.42*(z-4.6)/26.9),z) for z in zs] for x in (2.35,4.05)],
         [[(x,s*(YP-3.2),z) for z in zs] for x in (2.35,4.05)],"fixed","green",.1)
    fslab(L+" B-pillar",[[(x,z) for z in seq(30.5,zc(x)-1.6,8)] for x in (2.7,4.65)],"fixed",s,"black",lo=-2.6,hi=-1.05)
    # Backers behind the three shut gaps, so the gaps read as dark lines instead of see-through slots.
    bx(L+" kick panel",-33.2,-30.6,s*14.6,s*21.7,7.7,28.8,c="green")
    bx(L+" B-post inner return",4.0,6.0,s*21.45,s*21.8,4.6,29.8,c="green")
    bx(L+" rear shut face",37.2,40.2,s*22.5,s*24.0,21.5,31.6,c="green")
    zf=seq(21.5,31.6,6)
    slab(L+" rear shut flange",[[(x,s*(inner_y(x,z)+.3),z) for z in zf] for x in (39.4,40.2)],
         [[(x,s*22.5,z) for z in zf] for x in (39.4,40.2)],"fixed","green",.06)
    zq=lambda x: 24.99-sqrt(max(0,9-(x-36.1)**2)) if x<39.1 else 24.99
    side(L+" quarter sliver",[(x,x,arch_top(x),zq(x),None) for x in (36.99,37.2,37.5,37.8,38.1,38.4,38.7,38.9,39.1,39.3)],s,curl=False)
    xs=[39.1]+arch_xs(AX[1],39.3,52.9)+[52.9,53.3,55,57.5,60,62.5,64.5,66.5]
    side(L+" rear quarter",[(x,x,arch_top(x) if x<52.9 else 12,None,None) for x in xs],s)
    th=[math.radians(a) for a in seq(104,195,24)]
    def ap(R,t,outer):
        x,z=AX[1]+R*cos(t),ARC_Z+R*sin(t); return (x,s*((Y(x,z)-.05) if outer else 20.5),z)
    slab(L+" rear arch flange",[[ap(12.9,t,0),ap(12.9,t,1)] for t in th],[[ap(12.2,t,0),ap(12.2,t,1)] for t in th],"fixed","green",.08)
    strip(L+" front door rubbing strip",-30.9,4.3,15.6,16.7,s,L+"_front_door",out=.3,xb=(-30.9,3.95))
    strip(L+" rear door rubbing strip",6.0,28.3,15.6,16.7,s,L+"_rear_door",out=.3)
    strip(L+" wing rubbing strip",-34.2,-32.6,15.6,16.7,s,out=.3,xb=(-34.2,-32.9))
    strip(L+" quarter rubbing strip",51.0,56,17.4,18.1,s,c="silver",out=.22)   # rear bumper strip carried to the arch
    for nm,x0,x1 in (("front door",-30.9,4.3),("rear door",6.0,28.3)):   # chrome insert along the top of each moulding
        strip(f"{L} {nm} strip chrome",x0+.6,x1-.6,16.2,16.7,s,f"{L}_{nm.split()[0]}_door","silver",out=.36,inn=.1)
bx("Cabin floor",-31.8,28,-23,23,4.6,7.9)
bx("Rear floor pan",27.5,41.5,-17,17,4.6,7.9)
bx("Engine undertray",-73.6,-35.3,-17,17,4.6,6.4)
for y0,y1 in ((-9.2,9.2),(14.8,17),(-17,-14.8)):
    bx("Undertray tongue",-35.6,-34.0,y0,y1,4.6,6.4)
bx("Sump",-52.5,-40.5,-3.5,3.5,5.5,9)
box("Radiator feet",(-64.33,0,8),(2,26,4.2))

# ---------------------------------------------------------------- C. four opening doors
for s,L in SIDES:
    g=L+"_front_door"; tin=door_tin(XF)
    xs=[-31.65,-31.3,-30.8,-30.2,-29.5,-28.5,-27,-25,-22,-18,-14,-10,-6,-2,.5,2.1,3.0]
    side(L+" front door skin",[(x,x,Z_SILL,None,tin) for x in xs]+[(arc(XR),arc(XR),Z_SILL,None,tin)],s,g)
    bx(L+" front door hinge pad",XF+2,XF+4.4,s*(YP+.8),s*(YP+2),14.2,19.8,g,"green")
    xs=seq(XF+4.6,2.1,14)
    slab(L+" front door card",[[(x,s*(YP+tin(x,z)+.15),z) for z in seq(8.5,ZB(x)-.9,6)] for x in xs],
         [[(x,s*(YP+tin(x,z)-.9),z) for z in seq(8.5,ZB(x)-.9,6)] for x in xs],g,"black",.1)
    bx(L+" front armrest",-20,-8,s*(YP-.15),s*(YP+1.05),17.4,18.9,g)
    strip(L+" front door handle",-3.6,.8,25,26.5,s,g,out=.35)
    zA=ZB(-29.6); sl=(34.8-zA)/6.5
    fslab(L+" mirror sail",[[(x,z) for z in seq(ZB(x)-.6,max(ZB(x)+.1,zA+sl*(x+29.6)+.3),4)] for x in seq(-29.6,-23.1,7)],g,s)
    fslab(L+" front frame A-side",bar((-26.0,34.8-2.9*7.6/10.3),(-12.8,42.4),1.3),g,s)
    fslab(L+" front frame header",[[(x,z) for z in seq(42.63,43.53+.6*(x+13.9)/17.4,3)] for x in seq(-13.9,3.5,6)],g,s)   # flat underside: one bridge between the side bars
    fslab(L+" front frame B-side",[[(x,z) for z in seq(ZB(x)-.6,44.1,8)] for x in (2.7,3.5,4.3)],g,s)
    # Opaque black glazing, 0.3 under the frame face and buried in the sail, A-bar, header and B-side.
    za=lambda x: 32.66+(x+26)*.738
    fslab(L+" front door glass",[[(x,z) for z in seq(ZB(x)-.6,min(za(x)+.7,43.3),8)] for x in seq(-23.6,3.5,16)],g,s,lo=-.6,hi=.35)
    # Bright trim (S3, S4): a 0.55 silver bead, 0.05 proud, on the frame's outer edge and along the belt.
    p0=Vector((-26.0,34.8-2.9*7.6/10.3)); q0=Vector((-12.8,42.4)); d=(q0-p0).normalized(); nr=Vector((-d.y,d.x))
    fslab(L+" front frame A trim",bar(tuple(p0+nr*.75),tuple(q0+nr*.75),.55),g,s,"silver",lo=.3,hi=.7)
    ft=lambda x: min(43.53+.6*(x+13.9)/17.4,44.1)
    fslab(L+" front frame header trim",[[(x,z) for z in seq(ft(x)-.55,ft(x),2)] for x in seq(-13.9,4.3,10)],g,s,"silver",lo=.3,hi=.7)
    fslab(L+" front belt trim",[[(x,z) for z in seq(ZB(x)-.05,ZB(x)+.5,2)] for x in seq(-23.1,4.3,14)],g,s,"silver",lo=.25,hi=.75)
    bx(L+" mirror head",-26.9,-23.1,s*27.2,s*31.4,31,34.2,g,r=.7)
    bx(L+" mirror arm",-25.5,-23.6,s*25.5,s*28.2,31.4,32.8,g)
    g=L+"_rear_door"; tin=door_tin(XR)
    xs=[5.2,5.55,6.0,6.6,7.4,8.5,10,12,14.5,17,19.5,22,24.5,26.3,27.38,27.42,28.3,29.5,31,32.5,34,35,36,36.835,37.2,37.6,38.0,38.3,38.45,38.55,38.6]
    side(L+" rear door skin",[(x,x,rear_lo(x),None,tin) for x in xs],s,g)
    bx(L+" rear door hinge pad",8.95,11.35,s*(YP+.8),s*(YP+2),14.2,19.8,g,"green")
    xs=seq(11.6,36,16)
    slab(L+" rear door card",[[(x,s*(YP+tin(x,z)+.15),z) for z in seq(max(8.5,rear_lo(x)+.9),ZB(x)-.9,6)] for x in xs],
         [[(x,s*(YP+tin(x,z)-.9),z) for z in seq(max(8.5,rear_lo(x)+.9),ZB(x)-.9,6)] for x in xs],g,"black",.1)
    strip(L+" rear door handle",29.7,34,25.5,27.4,s,g,out=.35)
    wt=lambda x: zc(x)-2.3
    fslab(L+" rear frame B-side",[[(x,z) for z in seq(ZB(x)-.6,wt(x)+1.2,8)] for x in (5.2,5.9,6.6)],g,s)
    fslab(L+" rear frame header",[[(x,z) for z in seq(wt(x),wt(x)+1.2,3)] for x in seq(5.2,33.0,12)],g,s)
    fslab(L+" rear frame divider",[[(min(xd(z),38.6)-1.3+.65*k,z) for k in range(3)] for z in seq(ZB(38)-.6,42.7,8)],g,s)
    gcols=[]   # never name this `cols`: that is the collection map add() uses
    for u in seq(0,1,14):
        col=[]
        for w in seq(0,1,8):
            z=31+11.5*w
            for _ in range(4):
                x=5.9+u*(min(xd(z),38.6)-.65-5.9); z=ZB(x)-.6+w*(zc(x)-1.7-ZB(x)+.6)
            col.append((x,z))
        gcols.append(col)
    fslab(L+" rear door glass",gcols,g,s,lo=-.6,hi=.35)
    fslab(L+" rear frame header trim",[[(x,z) for z in seq(wt(x)+.65,wt(x)+1.2,2)] for x in seq(5.2,33.0,14)],g,s,"silver",lo=.3,hi=.7)
    fslab(L+" rear belt trim",[[(x,z) for z in seq(ZB(x)-.05,ZB(x)+.5,2)] for x in seq(5.2,38.6,18)],g,s,"silver",lo=.25,hi=.75)

# ---------------------------------------------------------------- D. roof, rails, pillars
top=[]
for i in range(30):
    f=i/29; col=[]
    for j in range(25):
        v=-1+2*j/24; x=(-11.4+.6*v*v)*(1-f)+33.8*f; y=v*ry(x); col.append((x,y,roof_top(x,y)))
    top.append(col)
slab("Roof panel",top,[[(x,y,z-1.0) for x,y,z in c] for c in top],"fixed","green",.15)
def x_end(y): return xs_top(y) if y<=TY else TX-2.35*(y-TY)
for s,L in SIDES:   # the roof corners sweep back over the C-pillars to the screen's top corners
    top=[[(x,s*y,roof_top2(x,y)) for x in seq(33.3,x_end(y),8)] for y in seq(2,ry2(36.5)-.02,18)]
    slab(L+" roof corner",top,[[(x,y,z-1.0) for x,y,z in c] for c in top],"fixed","green",.15)
def wtop(x): return 42.4+(x+12.8)*.5/15.5 if x<=4 else zc(x)-2.3
def a_line(x): return 31.69+(x+33.2)*(44.6-31.69)/21.2
for s,L in SIDES:
    xs=seq(-12.0,33.3,24); top,base=[],[]
    for x in xs:
        zs=seq(wtop(x)+.2,roof_top(x,fy(wtop(x))-2.25)-.7,3)
        top.append([(x,s*(fy(z)-1.6),z) for z in zs]); base.append([(x,s*(fy(z)-2.9),z) for z in zs])
    slab(L+" cant rail",top,base,"fixed","black",.08)
    top,base=[],[]
    for x in seq(-32.6,-10.4,20):   # foot kept above the bonnet's swept rear edge
        zt=min(a_line(x),roof_top(x,fy(44)-2.0)-.02); zs=seq(max(30.9,a_line(x)-2.2,31.52-1.05*(x+32.8)),zt,4)
        top.append([(x,s*(fy(z)-1.05),z) for z in zs]); base.append([(x,s*(fy(z)-3.0),z) for z in zs])
    slab(L+" A-pillar",top,base,"fixed","green",.1)
    # C-pillar sail, flush with the rear screen: its inner edge runs 0.2 above / outboard of the screen's side edge
    # down to the screen's base corner, then ends in a short foot at x 48.6, clear of the boot lid's jog sweep.
    n,m=12,9; grid=[]
    SA,SB_,ST=Vector((48.6,21.3,33.0)),Vector((46.5,21.2,33.6)),Vector((TX,TY,roof_top2(TX,TY)-.8))
    for i in range(n):
        f=i/(n-1); z=31.3+(42.7-31.3)*f
        Fp=Vector((max(CF(z),xd(z)+.5),fy(z)+.3,z))
        Ip=SA if i==0 else SB_.lerp(ST,(i-1)/(n-2))
        grid.append([Fp.lerp(Ip,j/(m-1)) for j in range(m)])
    top,base=[],[]
    for i in range(n):
        tc,bc=[],[]
        for j in range(m):
            du=grid[min(i+1,n-1)][j]-grid[max(i-1,0)][j]; dv=grid[i][min(j+1,m-1)]-grid[i][max(j-1,0)]
            N=du.cross(dv).normalized()
            if N.y+N.z<0: N=-N
            p=grid[i][j]+N*(.6*sin(pi*j/(m-1))*(1-.7*i/(n-1)))
            if p.x>=33.3 and abs(p.y)<=ry2(p.x): p.z=min(p.z,roof_top2(p.x,p.y)-.4)
            q=p-N*1.2
            q.x=max(q.x,xd(q.z)+.5)   # the inward offset must not reach forward into the rear-door frame
            tc.append((p.x,s*p.y,p.z)); bc.append((q.x,s*q.y,q.z))
        top.append(tc); base.append(bc)
    slab(L+" C-pillar",top,base,"fixed","green",.12)
    # Fixed quarter light: 0.65 behind the door divider (0.42 square to its slanted edge from the door skin's top curl),
    # its rear edge stopping at the C-pillar's front edge.
    zs=seq(31.3,41.5,10); Cf=CF
    fslab(L+" quarter light",[[(xd(z)+.65+k*(Cf(z)-.75-xd(z))/4,z) for z in zs] for k in range(5)],"fixed",s,lo=-.6,hi=.1)
    fslab(L+" quarter light trim",[[(Cf(z)-.65+.55*k,z) for z in seq(31.3,40.8,10)] for k in range(2)],"fixed",s,"silver",lo=0,hi=.45)
    fslab(L+" quarter belt trim",[[(x,z) for z in seq(ZB(x)-.05,ZB(x)+.5,2)] for x in seq(xd(31.9)+.65,Cf(31.9)-.1,6)],"fixed",s,"silver",lo=0,hi=.45)
    yl=lambda x: 25.67-2.185*(x-46.6)    # sail foot: from the quarter-light corner to the sail's end
    skin(L+" C-pillar foot",seq(46.4,51.4,6),lambda x:(s*max(17.0,min(W(x)-2.7,yl(x)-.4)),s*(W(x)-2.6)),
         lambda x,y:ZB(x)+.35,1.2,"fixed")
for x0 in (-10.6,4,19,33):
    ys=seq(-ry(x0)+.8,ry(x0)-.8,15)
    slab("Roof bow",[[(x,y,roof_top(x,y)-.7) for y in ys] for x in (x0-.6,x0+.6)],
         [[(x,y,roof_top(x,y)-1.8) for y in ys] for x in (x0-.6,x0+.6)],"fixed","black",.08)
xs=seq(-10.6,33,16)
slab("Roof spine",[[(x,y,roof_top(x,y)-.7) for y in (-.6,.6)] for x in xs],[[(x,y,roof_top(x,y)-1.8) for y in (-.6,.6)] for x in xs],"fixed","black",.08)
bx("Screen base",-30.3,-28.5,-23.5,23.5,29.5,32.2)   # carries the windscreen's lower edge, clear of the bonnet's swept lip
# Windscreen: edges 0.5 under the A-pillar tops, centre 0.35 under the roof's front edge (30.4 deg, no support).
ZE=lambda x: min(a_line(x),43.69)-.5
ZM=lambda x: 33.01+(x+30.3)*(44.46-33.01)/19.5
def screen(u,v):
    x=-30.3
    for _ in range(3):
        y=v*(fy(ZE(x))-2.2); x=-30.3+u*(-11.4+.6*(y/ry(-11))**2+.6+30.3)
    y=v*(fy(ZE(x))-2.2); return Vector((x,y,ZM(x)-(ZM(x)-ZE(x))*v*v))
shell("Windscreen",[[screen(u,v) for v in seq(-1,1,25)] for u in seq(0,1,14)],1.0,(0,0,1))
# Rear screen: from under the roof down to x 46.3, ahead of the boot lid's swept tongue; a black web carries its
# lower edge so it never starts in mid-air. It widens to |y| 21.0 at its toe, flush with the sails.
SBW=21.0
def rtop(v):
    y=v*TY; x=xs_top(y)-.6; return Vector((x,y,roof_top2(x,y)-.35))
def rscreen(u,v):
    return rtop(v).lerp(Vector((46.3,v*SBW,34.0-.6*v*v)),u)
shell("Rear screen",[[rscreen(u,v) for v in seq(-1,1,25)] for u in seq(0,1,14)],1.0,(0,0,1))
def rsz(x,y):   # outer-face z of the rear screen at (x, y)
    v=y/20.5
    for _ in range(6):
        t=rtop(v); u=(x-t.x)/(46.3-t.x); v=y/(TY*(1-u)+SBW*u)
    return rscreen(u,v).z
ys=seq(-21.2,21.2,17)
slab("Rear screen web",[[(x,y,rsz(45.8,y)-.55) for y in ys] for x in (45.8,46.75)],[[(x,y,29.4) for y in ys] for x in (45.8,46.75)],"fixed","black",.08)

# ---------------------------------------------------------------- E. scuttle, bonnet, boot lid and their landings
bx("Cowl",-34.3,-30.4,-7.4,7.4,26.8,28.3)
bx("Firewall",-35,-33,-9.4,9.4,4.6,28.3)
for s,L in SIDES:
    bx(L+" cowl",-34.3,-30.4,s*16.6,s*(W(-32.35)-3.5),26.8,28.3)
    bx(L+" firewall",-35,-33,s*14.6,s*22.5,4.6,28.3)
DASH=[(-30.7,7.7),(-30.7,29.8),(-22.3,29.8),(-20.5,28.0),(-20.5,22.5),(-22.0,21.0),(-29.2,13.8),(-29.2,7.7)]
prism("Dashboard and toe board",DASH,-21.4,21.4,r=.3)
for s,L in SIDES:   # the ends stay above the door hinge barrels' sweep
    prism(L+" dashboard end",[(-30.7,20.5),(-30.7,29.8),(-22.3,29.8),(-20.5,28.0),(-20.5,22.5),(-22.0,21.0),(-22.5,20.5)],*sorted((s*21.0,s*23.2)),r=.3)
def bonnet_front(v):   # row v's leading edge sits on the lamp/beak face line
    x=-72.0
    for _ in range(6): x=xface(v*bonnet_hw(x))
    return x
def lip(d): return .6 if d<=1.2 else .6+.6*min(1,(d-1.2)/.4)   # a 0.6 lip reaches 0.4 past the lamp tops' rear edge
def roll(d): return .2*max(0,1-d/.6)**2                       # rounded leading edge
top,base=[],[]
for j in range(25):
    v=-1+2*j/24; x0=bonnet_front(v)
    xs=[x0+d for d in (0,.15,.3,.45,.6,.9,1.2,1.4,1.6,1.9)]+seq(x0+2.3,-36.3,27)
    top.append([(x,v*bonnet_hw(x),bonnet_top(x,v*bonnet_hw(x))-roll(x-x0)) for x in xs])
    base.append([(x,v*bonnet_hw(x),bonnet_top(x,v*bonnet_hw(x))-lip(x-x0)) for x in xs])
slab("Bonnet skin",top,base,"bonnet","green",.12)
for k in range(12):
    x0=-69.4+2.7*k; ys=seq(-(bonnet_hw(x0)-.8),bonnet_hw(x0)-.8,17)   # ends buried .5 inside the side rails
    slab("Bonnet stiffening rib",[[(x,y,bonnet_top(x,y)-.55) for y in ys] for x in (x0-.4,x0+.4)],
         [[(x,y,bonnet_top(x,y)-2.0) for y in ys] for x in (x0-.4,x0+.4)],"bonnet","green",.06)
for s,L in SIDES:   # inner-frame side rails cap the rib ends, as on the boot lid
    xs=seq(-69.6,-39.4,14)
    slab(L+" bonnet side rail",[[(x,s*y,bonnet_top(x,s*y)-.55) for y in seq(bonnet_hw(x)-1.6,bonnet_hw(x)-.3,3)] for x in xs],
         [[(x,s*y,bonnet_top(x,s*y)-2.0) for y in seq(bonnet_hw(x)-1.6,bonnet_hw(x)-.3,3)] for x in xs],"bonnet","green",.06)
skin("Bonnet rear lip",seq(-36.6,-34.3,4),lambda x:(-7.45,7.45),bonnet_top,1.2,"bonnet")
for s,L in SIDES:
    # The outer rear corner is chamfered so the open front door's top curl clears the raised bonnet.
    skin(L+" bonnet rear lip",seq(-36.6,-34.3,4),lambda x:(s*16.55,s*min(bonnet_hw(x),23.2+.85*(-34.3-x))),bonnet_top,1.2,"bonnet")
    xs=seq(-38.3,-35.2,4); ys=seq(s*9.8,s*14.2,4)
    slab(L+" bonnet hinge riser",[[(x,y,bonnet_top(x,y)-.1) for y in ys] for x in xs],[[(x,y,28.4) for y in ys] for x in xs],"bonnet","green",.08)
    top,base=[],[]
    for x in seq(-69.8,-34.6,20):   # stops behind the lamp face at the front, which it would otherwise show through
        y0=bonnet_hw(x)-2.6; ys=seq(y0,min(inner_y(x,land(x,y0))+.3,yface(x)),5)
        top.append([(x,s*y,land(x,y)) for y in ys]); base.append([(x,s*y,land(x,y)-1.0-(y-y0)) for y in ys])
    slab(L+" bonnet gutter landing",top,base,"fixed","green",.06)
    tube(L+" strut tower",[(-46.5,s*16.8,15.7),(-46.5,s*16.8,26.3)],2.58,c="green",n=24)
    A=[2*pi*i/24 for i in range(24)]; ring=[(-46.5+1.9*cos(a),s*16.8+1.9*sin(a)) for a in A]
    rings(L+" strut top landing",[[(x,y,26.2) for x,y in ring],[(x,y,land(x,y)) for x,y in ring]],"fixed","silver",.04)
ys=seq(-25.5,25.5,21)
slab("Radiator crossmember landing",[[(x,y,land(x,y)) for y in ys] for x in (-65.6,-64.4)],[[(x,y,17.5) for y in ys] for x in (-65.6,-64.4)],"fixed","black",.08)
xs=seq(-54,-39,8); ys=seq(-3.5,3.5,5)
slab("Intake plenum landing",[[(x,y,land(x,y)) for y in ys] for x in xs],[[(x,y,19.8) for y in ys] for x in xs],"fixed","silver",.25)
# Boot lid
skin("Boot lid front tongue",seq(51,53.6,4),lambda x:(-7.45,7.45),boot_top,1.2,"boot")
top,base=[],[]
for j in range(25):     # edge rows at the lid edge, 23 inner rows across the rail outer edges
    e=j in (0,24); u=(-1 if j==0 else 1) if e else -1+2*(j-1)/22
    yf=(lambda x,u=u:u*lid_hw(x)) if e else (lambda x,u=u:u*lid_rs(x))
    ye=yf(80); row=[(x,yf(x),boot_top(x,yf(x))) for x in jx(53.3,rxc(ye),2,14)+rxs(ye,rxz(ye,30.5)-.6)]
    top.append([(x,y,z-rdrop(x,y)) for x,y,z in row]); base.append([(x,y,z-(lid_te(x) if e else 1.2)) for x,y,z in row])
slab("Boot lid skin",top,base,"boot","green",.12)
ys=seq(-17.4,17.4,17); top,base=[],[]
for y in ys:   # the panel's top folds over the roll to meet the skin's rolled end
    xe=rxz(y,30.5)-.6; zs=rzs(y,19.6,rz0(y)-rdrop(xe,y))
    fx=lambda z,y=y: rxz(y,min(z,rzc(y)))-rpull(y,z)
    top.append([(fx(z),y,z) for z in zs]); base.append([(fx(z)-1.2,y,z) for z in zs])
slab("Boot lid tail panel",top,base,"boot","green",.12)
TIERS=(("red",25.4,27.4),("black",22.3,25.4),("red",20.0,22.3))   # owner's car: red top 27%, smoked middle 42%, red foot 31%
for s,L in SIDES:
    for c,z0,z1 in TIERS:   # the lid units carry the same bands, so the lamps read as one band across the tail
        band(L+" boot-lid lamp lens",part(RP,10.8,17.4,s,6),z0,z1,.6,"boot",c,C=(40,0),lean=8,zl=18,mirror=False,out=.25,sub=2)
        band(L+" tail lamp lens",part(RP,17.8,26.0,s,9),z0,z1,.6,"fixed",c,C=(40,0),lean=8,zl=18,mirror=False,out=.25,ymin=17.8)
band("Tail lamp bridge",[(rx(y),y) for y in seq(0,10.9,6)],20.0,27.4,.6,"boot","black",C=(40,0),lean=8,zl=18,out=.2,sub=2)
band("Rear plate blank",[(rx(y),y) for y in seq(-8.2,8.2,7)],21.5,25.0,.6,"boot","silver",C=(40,0),lean=8,zl=18,mirror=False,out=.45,sub=2)
for s,L in SIDES:
    xs=jx(53.6,65.5,2,10)
    slab(L+" boot lid side rail",[[(x,s*y,boot_top(x,s*y)-1.0) for y in seq(lid_rs(x)-1.3,lid_rs(x),3)] for x in xs],
         [[(x,s*y,boot_top(x,s*y)-2.0) for y in seq(lid_rs(x)-1.3,lid_rs(x),3)] for x in xs],"boot","green",.06)
    xs=jx(51.3,65.5,3,10)
    slab(L+" boot gutter landing",[[(x,s*y,boot_top(x,s*y)-2.24) for y in seq(lid_hw(x-JR)-1.8,lid_hw(x+JD)+.9,4)] for x in xs],
         [[(x,s*y,boot_top(x,s*y)-3.24) for y in seq(lid_hw(x-JR)-1.8,lid_hw(x+JD)+.9,4)] for x in xs],"fixed","green",.06)
    slab(L+" boot gutter web",[[(x,s*y,boot_top(x,s*y)-.6) for y in (lid_hw(x+JD)+.5,lid_hw(x+JD)+.9)] for x in xs],
         [[(x,s*y,boot_top(x,s*y)-3.24) for y in (lid_hw(x+JD)+.5,lid_hw(x+JD)+.9)] for x in xs],"fixed","green",.04)
    xs=seq(52.3,55.3,4); ys=seq(s*9.8,s*14.2,4)
    slab(L+" boot lid hinge riser",[[(x,y,boot_top(x,y)-.1) for y in ys] for x in xs],[[(x,y,29.0) for y in ys] for x in xs],"boot","black",.08)   # dark in the deck shut line
    top,base=[],[]
    for j in range(7):   # each row ends 0.6 thick on the tail corner's roll, which carries the arc on down
        v=j/6; ye=21.2+2.6*v
        row=[(x,s*dy,boot_top(x,s*dy)) for x in jx(51,rxc(ye),4,15)+rxs(ye,rxc(ye)+sqrt(RR*RR-(RR-.6)**2),5) for dy in [lid_hw(x+JD)+.4+v*(W(x)-3.0-lid_hw(x+JD))]]
        top.append([(x,y,z-rdrop(x,y)) for x,y,z in row]); base.append([(x,y,z-1.2) for x,y,z in row])
    slab(L+" rear deck",top,base,"fixed","green",.1)
    band(L+" tail corner under lid",part(RP,17.8,21.2,s,5),18.0,lambda x,y:boot_top(x,y)-1.65,3.0,"fixed","green",C=(40,0),lean=8,zl=18,mirror=False,sub=2,ymin=17.8)
    band(L+" tail corner",part(RP,21.2,26.5,s,8),18.0,boot_top,3.0,"fixed","green",C=(40,0),lean=8,zl=18,mirror=False,ymin=21.2,
         inset=lambda x,y,z: rpull(y,z)-max(0,z-rzc(y))*TAN8,zs=lambda x,y,lo,hi: rzs(y,lo,hi))   # pure arc above the lean
bx("Parcel shelf",30.5,47.6,-21,21,28.3,29.5)
for y0,y1 in ((-9.4,9.4),(14.6,21),(-21,-14.6)):
    bx("Parcel shelf rear",47.6,50.6,y0,y1,28.3,29.5)
bx("Boot floor",42,48.9,-17.3,17.3,4.6,10.2)
bx("Boot floor",52.1,73.3,-17.3,17.3,4.6,10.2)
for y0,y1 in ((-9.4,9.4),(14.6,17.3),(-17.3,-14.6)):
    bx("Boot floor bridge",48.9,52.1,y0,y1,4.6,10.2)
bx("Rear seat bulkhead",40.5,42,-17.4,17.4,4.6,28.5)
bx("Tail panel inner",72.2,73.4,-20,20,4.6,19.15)

# ---------------------------------------------------------------- F. nose and tail
# Body-coloured wrap-around bumpers (1991-94 saloon): chrome strip, black intake slot and a thin black lip.
# Colour overlaps print by volume order (slice.py: green first), so every accent below wins over green.
# FBf/RBf set the bumper faces .25 further in across nose and tail only: the strips stand .45 proud there,
# while the bumper sides still meet the wings and quarters as before.
FBf=[(-74.45,0),(-74.45,18),(-74.3,21),(-73.85,23.4)]+FB[4:]
RBf=[(74.75,0),(74.75,18),(74.6,21),(74.1,23.4)]+RB[4:]
band("Front bumper",FBf,12.5,18.2,2.0,c="green")
band("Front bumper rubbing strip",FB,15.8,16.5,.8,c="silver",out=.2)
band("Front lower bumper",FBf,7.6,12.8,2.0,c="green",out=-.3,lean=-10,zl=12.8)
band("Front intake slot",part(FBf,0,11.5,1,6),9.0,11.2,.6,c="black",out=-.15,lean=-10,zl=12.8,sub=2)
band("Front spoiler lip",FBf,6.0,7.6,2.0,out=-1.2)
band("Front plate blank",[(-75,y) for y in seq(-8.2,8.2,5)],13.0,16.5,.8,c="silver",mirror=False,sub=1)  # top flush with the strip (1991 photo)
# 1992-94 saloon nose (blue 1994 and white 1991 photos): one lamp unit per side runs right up under the bonnet's thin
# leading edge, and between the lamps the bonnet drops in a body-coloured beak to a low black grille.
GT=21.6   # top of the full-width lower nose panel: the beak prints over it, 0.24 up, as the skins do over landings
YF=10.75  # 1991 nose: from the grille's top (|y| 7.75) the bonnet's leading edge sweeps up over the lamps' inner corners
def ebot(x,y):   # underside of the bonnet's leading edge: the beak's flat bottom, its rising flanks, then the 0.6 lip
    a=abs(y); t=min(1,max(0,(a-7.75)/(YF-7.75)))
    return GT+.24+(bonnet_top(x,y)-.6-GT-.24)*(1-(1-t)**2)
def under(x,y,gap):   # `gap` measured square to the flank: the vertical offset grows with its slope
    a=abs(y); t=min(1,max(0,(a-7.75)/(YF-7.75)))
    dz=(bonnet_top(x,y)-.6-GT-.24)*2*(1-t)/(YF-7.75) if 7.75<a<YF else 0
    return ebot(x,y)-gap*sqrt(1+dz*dz)
YN=8.8    # the fixed nose panel steps back from under the flank inboard of this
band("Nose panel landing",LP,18.2,GT,2.0,c="green",lean=10)
band("Nose panel centre",[(xof(LP,y),y) for y in seq(-YN-.05,YN+.05,9)],GT-.2,land,.9,c="green",lean=10,zl=18.2,mirror=False,out=-1.1)   # 0.5 behind the beak
band("Bonnet nose",[(xof(LP,y),y) for y in seq(-YF,YF,33)],ebot,lambda x,y: bonnet_top(x,y)-.3,.8,"bonnet","green",lean=10,zl=18.2,mirror=False,out=.2,sub=2)   # flush with the leading edge
band("Grille",[(xof(LP,y),y) for y in seq(-7.4,7.4,5)],18.75,21.35,.4,lean=10,zl=18.2,mirror=False,out=.1,sub=2)
for z in (19.3,20.35):   # 0.4 slats, >=0.55 open gaps: printable and read as a slatted grille
    band("Grille slat",[(xof(LP,y),y) for y in seq(-7.1,7.1,5)],z,z+.4,.6,lean=10,zl=18.2,mirror=False,out=.35,sub=2,nz=2)
LT=lambda x,y: bonnet_top(x,y)-1.0   # lamp tops: 0.4 under the bonnet's 0.6 lip, with a 0.24 landing strip on top
LTF=lambda x,y: LT(x,y) if abs(y)>=YF else min(LT(x,y),under(x,y,.42))   # dipping under the beak's flank
LTL=lambda x,y: bonnet_top(x,y)-.84 if abs(y)>=YF else under(x,y,.24)
lamp_lo=lambda x,y: 18.5+1.8*max(0,(abs(y)-22.0)/4.5)**2
HL=seq(8.6,YF,9)+seq(11.57,19.0,6); IND=[19.45]+seq(20.2,22.6,4)+[23.4,24.2,24.9,25.5,26.0,26.35,26.65,26.95]   # dense round the flank and the wrap
for s,L in SIDES:
    band(L+" fog lamp",part(FBf,14,20,s,5),9.0,10.7,.5,c="silver",mirror=False,out=-.15,lean=-10,zl=12.8,sub=2)
    band(L+" nose panel",part(LP,YN,26.95,s,12),GT-.2,land,2.0,c="green",lean=10,zl=18.2,mirror=False)
    # The black surround shows as a thin outline and as the divide between headlamp and indicator (|y| 19.0-19.45).
    band(L+" lamp surround",partys(LP,[8.25]+HL+IND,s),lambda x,y: lamp_lo(x,y)-.3,LTF,.5,c="black",lean=10,zl=18.2,mirror=False,out=.08)
    for n,ys in (("headlamp",HL),("indicator",IND)):
        band(L+" "+n,partys(LP,ys,s),lamp_lo,LTF,.6,c="silver",lean=10,zl=18.2,mirror=False,out=.15)
        band(L+" "+n+" top landing",partys(LP,ys,s),lambda x,y: LTF(x,y)-.2,LTL,.6,c="silver",lean=10,zl=18.2,mirror=False,out=.15,nz=2)
    # The wing's top runs on to the lamp's outer top corner, closing the wing's front end above the lamp.
    def wtop(x,y):
        k=W(x)-y
        if k>=2.4: return ZB(x)+.3
        if k>=2.1: return ZB(x)+(k-2.1)
        return 16.8+curve(k,[(.95,.894),(1.45,.972),(2.1,1.0)])*(ZB(x)-16.8)   # down the wing's shoulder (HIGH)
    top,base=[],[]
    for x in seq(-69.9,-65.4,10):
        ys=seq(bonnet_hw(x)+.4,yface(x),6)
        top.append([(x,s*y,wtop(x,y)) for y in ys]); base.append([(x,s*y,ZB(x)-.85) for y in ys])
    slab(L+" wing front top",top,base,"fixed","green",.06)
# The strip is the rear extreme (x 75), ~1.9 under the lamps as on the owner's car, and runs on to the arch.
band("Rear bumper",RBf,11.8,19.15,2.0,c="green",C=(40,0),out=-.2)
band("Rear bumper rubbing strip",RB,17.4,18.1,.8,c="silver",C=(40,0))
band("Rear lower bumper",RBf,7.4,12.0,2.0,c="green",C=(40,0),out=-.5,lean=-10,zl=12.0)
band("Rear spoiler lip",RBf,6.0,7.4,2.0,C=(40,0),out=-1.3)

# ---------------------------------------------------------------- G. wheels, interior, engine bay
for s,L in SIDES:
    for x,n in ((AX[0],"front"),(AX[1],"rear")):
        g=f"{L}_{n}_wheel"
        def lathe(name,profile,col):
            rows=[[(x+r*cos(a),s*(23.6+o),max(0,9.6+r*sin(a))) for o,r in profile] for a in [2*pi*j/96 for j in range(96)]]
            return rings(f"{L} {n} {name}",rows,g,col,loop=True)
        lathe("tyre",[(-2.87,6.27),(-2.84,8.3),(-2.48,9.24),(-1.85,9.63),(-1.25,9.72),(-1.10,9.52),(-.86,9.72),(.78,9.72),(.95,9.54),(1.15,9.72),(1.90,9.63),(2.55,9.2),(2.90,8.24),(2.88,6.27)],"black")
        lathe("wheel well",[(-2.60,3.75),(-2.6,6.5),(2.37,6.5),(2.37,3.75)],"black")
        lathe("rim lip",[(2.24,5.63),(2.24,6.51),(2.77,6.53),(2.88,6.10),(2.78,5.62)],"silver")
        lathe("centre collar",[(2.24,3.76),(2.24,4.65),(2.83,4.58),(2.99,3.95),(2.91,3.76)],"silver")
        # The owner's flat aero disc: a plain silver face with nine 0.8 x 1.0 holes near the rim (printable on edge).
        lathe("disc inner",[(2.24,4.3),(2.24,4.9),(2.80,4.9),(2.80,4.3)],"silver")
        lathe("disc outer",[(2.24,5.7),(2.24,6.0),(2.80,6.0),(2.80,5.7)],"silver")
        for j in range(9):
            a=2*pi*j/9
            rows=[[(x+r*cos(a+t),s*(23.6+o),9.6+r*sin(a+t)) for r,t in [(4.8,-(pi/9-.5/4.8)),(5.8,-(pi/9-.5/5.8)),(5.8,pi/9-.5/5.8),(4.8,pi/9-.5/4.8)]] for o in (2.24,2.80)]
            rings("Wheel disc spoke",rows,g,"silver",.06)
        box(f"{L} {n} axle carrier",(x,s*17.65,9.7),(8.2,3.15,6.0),r=.8)
        bx(f"{L} {n} wheelhouse web",x-11.35,x+11.35,s*16.63,s*18.18,4.6,17.15,r=.5)
        rows=[]
        for a in seq(.03,pi-.03,49):
            xo,zo=x+12.6*cos(a),9.7+12.6*sin(a)
            yo=min(inner_y(xo,zo)+.3,25.4)
            rows.append([(x+10.7*cos(a),s*17.35,9.7+10.7*sin(a)),(x+10.7*cos(a),s*yo,9.7+10.7*sin(a)),(xo,s*yo,zo),(xo,s*17.35,zo)])
        rings(f"{L} {n} wheel tub",rows,"fixed","black",.12)
def cushion(name,center,sections):
    x,y,z=center; rows=[]
    for dz,dx,a,b in sections:
        sp=lambda u: math.copysign(abs(u)**.44,u)
        rows.append([(x+dx+a*sp(cos(t)),y+b*sp(sin(t)),z+dz) for t in [2*pi*j/40 for j in range(40)]])
    return rings(name,rows,"fixed","black",.18)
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
for s in (-1,1):
    box("Cylinder head",(-46.4,s*5.6,17.2),(17.4,4.6,2.2),c="silver",r=.6)
    box("Cam cover",(-46.4,s*5.6,18.9),(16.6,4.0,1.6),r=.6)
    for x in (-52,-46.5,-41):
        tube("Intake runner",[(x,s*3.3,22.5),(x,s*5.0,21.6),(x,s*5.6,19.6)],.7,c="silver")
for f,x,y,sz in (("Air cleaner",-57.8,-12.8,(7.4,6.4,4.4)),("Battery",-39.5,12.5,(7.3,6.9,5.7))):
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
    wz=lambda x,y: ZM(x)-(ZM(x)-ZE(x))*(y/(fy(ZE(x))-2.2))**2+.33
    tube("Wiper arm",[(x,s*y,wz(x,y)) for x,y in ((-29.5,3.5),(-29.0,11.5),(-28.6,19.0))],.4)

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
    d.type="ORTHO"; d.ortho_scale=180; d.clip_end=1600
    return cam


def point_camera(cam,pos,scale=180):
    cam.location=pos
    quat=(Vector((0,0,19))-cam.location).to_track_quat("-Z","Y")
    cam.rotation_euler=quat.to_euler(); cam.data.ortho_scale=scale
    for sc in bpy.data.screens:
        for a in sc.areas:
            if a.type=="VIEW_3D":
                sp=a.spaces.active
                sp.clip_end=1800; sp.overlay.show_overlays=False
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
    print("SAL00N bounds mm:",bounds)
    assert abs(bounds[0][1]-bounds[0][0]-150)<.04 and abs(bounds[2][0])<.02, bounds
    (ROOT/"data").mkdir(exist_ok=True)
    (ROOT/"data"/"geometry.json").write_text(json.dumps({"bounds_mm":bounds,"running_gap_mm":FIT,"pivot_and_preview_angles":poses,
          "mesh_counts":{g:len(v) for g,v in groups.items()}},indent=2))


shell_only="--shell-only" in sys.argv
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
            wheel_joint(add,f"{label}_{n}_wheel",x,s*23.6,9.6,s,FIT["wheel"])
            wheel_print_stem(sacrificial,f"{label}_{n}_wheel",x,s*23.6,9.6,s)
    for g,x,z,d in [("bonnet",-33.5,27,-1),("boot",50.5,27.6,1)]:
        lid_joint(add,g,x,z,d,FIT["lid"])
for g,(pt,axis,angle) in poses.items():
    o=rigs[g]
    for f,factor in [(1,0),(65,1),(125,0)]:
        o.rotation_euler[axis]=math.radians(angle)*factor
        o.keyframe_insert(data_path="rotation_euler",frame=f)
SCENE.frame_end=125; SCENE.frame_set(1)
cam=stage(); point_camera(cam,(129,-177,89))
SCENE.render.image_settings.file_format="PNG"
SCENE.view_settings.view_transform="AgX"
bpy.context.preferences.filepaths.save_version=0
if not shell_only: export()
bpy.ops.object.select_all(action="DESELECT")
dest=ROOT/("Exterior-study.blend" if shell_only else "Antares.blend")
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
if "--render" in sys.argv:
    from render_views import render
    render(SCENE,ROOT)
print("Built",dest,sum(map(len,groups.values())),"print meshes")
