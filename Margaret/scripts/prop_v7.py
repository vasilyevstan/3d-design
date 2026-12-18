"""Margaret rev 21: free-spinning propeller on a glue-on shaft strut (Blender -b --factory-startup -P prop_v7.py).

Adds three printable parts to a finished boat build in MARGARET_OUT (final mm, x forward, z up) without touching the
hull, so an already printed hull takes it as a retrofit:
  Prop_strut  shaft + strut boss + web + 0.6 mm saddle pad, glued on the hull bottom centreline; blind 4.8 mm bore
              for the axle (a 10 mm piece of the owner's 1.75 mm filament)
  Propeller   3-blade helicoidal prop, D 8.0, hub D 4.0 x 3.0 on a D 2.2 through bore (spins free on the axle)
  Prop_cap    push-on spinner D 3.8, blind D 1.85 x 2.2 bore (axle engages 1.8), glued to the axle tip with a 0.4 mm spacer for end play
Writes <part>.stl (assembled) and <part>-bed.stl (print orientation) into MARGARET_OUT, prop.json with the
clearances, and adds the parts (+ Preview_Axle) to MARGARET_OUT/Margaret.blend.
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hullgen as G

OUT = os.environ["MARGARET_OUT"]
COLOUR = os.environ.get("PROP_COLOUR", "black")
HEX = {"black": "#1E1E1E", "ink": "#173347", "blue": "#15499D"}[COLOUR]

ALPHA = math.radians(10.0)                      # shaft angle, rising forward
F = Vector((-67.6, 0.0, -10.55))                # hub forward-face centre
A = Vector((math.cos(ALPHA), 0.0, math.sin(ALPHA)))  # axis, forward
UP = Vector((-math.sin(ALPHA), 0.0, math.cos(ALPHA)))  # perpendicular, towards the hull
Y = Vector((0.0, 1.0, 0.0))
# print frame (prop, cap): z = aft along the axis, z=0 the forward face on the bed; columns e1=UP, e2=Y, e3=-A
M3 = Matrix((UP, Y, -A)).transposed()

D, HUB_R, HUB_L, BORE_R = 8.0, 2.0, 3.0, 1.1
PITCH, BLADE_H, BLADE_W, R_IN, R_ROUND = 21.0, 2.6, 0.9, 1.7, 2.9   # blade: z extent at the root, horizontal width
GAP = 0.2                                        # each side of the hub: 0.4 mm end play in total
BOSS_R, BOSS_S0, BOSS_S1, SHAFT_R = 2.0, GAP, GAP+5.6, 0.9
AX_R, AX_BORE_R, AX_DEPTH = 0.875, 1.0, 4.8      # 1.75 filament, blind teardrop bore in the boss (roof prints clean)
CAP_R, CAP_L, CAP_CYL, CAP_BORE_R, CAP_BORE_L = 1.9, 3.0, 1.2, 0.925, 2.2
CAP_S0 = -(HUB_L+GAP)                            # cap forward face on the axis
AXLE_L = 10.0
WEB_HW, PAD_HW, PAD_T = 0.45, 1.2, 0.6
N = 48


def log(*a):
    print("PROP", *a, flush=True)


def link(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def solid(name, rings, caps=True, strip_caps=False):
    """Loft closed rings; caps as one n-gon each, or as lead/trail quad strips for thin curved sections."""
    bm = bmesh.new()
    R = [[bm.verts.new(p) for p in r] for r in rings]
    for r0, r1 in zip(R, R[1:]):
        L = len(r0)
        for j in range(L):
            bm.faces.new((r0[j], r0[(j+1) % L], r1[(j+1) % L], r1[j]))
    if caps:
        for r in (R[0], R[-1]):
            if strip_caps:
                n = len(r)//2
                for j in range(n-1):
                    bm.faces.new((r[j], r[j+1], r[len(r)-2-j], r[len(r)-1-j]))
            else:
                bm.faces.new(r)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(name, bm)


def revolve(name, prof, n=N):
    """Closed (r, z) profile turned about the print-frame z axis; points with r == 0 become single pole vertices."""
    bm = bmesh.new()
    V = []
    for r, z in prof:
        if r < 1e-9:
            V.append([bm.verts.new((0.0, 0.0, z))]*n)
        else:
            V.append([bm.verts.new((r*math.cos(2*math.pi*k/n), r*math.sin(2*math.pi*k/n), z)) for k in range(n)])
    L = len(prof)
    for j in range(L):
        a, b_ = V[j], V[(j+1) % L]
        pa, pb = prof[j][0] < 1e-9, prof[(j+1) % L][0] < 1e-9
        if pa and pb:
            continue
        for k in range(n):
            k1 = (k+1) % n
            if pa:
                bm.faces.new((a[0], b_[k], b_[k1]))
            elif pb:
                bm.faces.new((a[k], b_[0], a[k1]))
            else:
                bm.faces.new((a[k], b_[k], b_[k1], a[k1]))
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(name, bm)


def stats(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    vol = bm.calc_volume(signed=False); bm.free()
    return {"faces": len(ob.data.polygons), "nonmanifold": bad, "vol_mm3": round(vol, 3)}


def blade(name, theta0, r_in=R_IN):
    def h(r):
        if r <= R_ROUND:
            return BLADE_H
        u = (r-R_ROUND)/(D/2-R_ROUND)
        return max(BLADE_H*math.sqrt(max(1.0-u*u, 0.0)), 0.45)
    rs = [r_in+(D/2-r_in)*i/24 for i in range(25)]
    rings, nv = [], 10
    for r in rs:
        hz = h(r)
        lead = [(theta0+2*math.pi*(hz*j/nv)/PITCH, hz*j/nv) for j in range(nv+1)]
        ring = [(r*math.cos(t), r*math.sin(t), z) for t, z in lead]
        ring += [(r*math.cos(t+BLADE_W/r), r*math.sin(t+BLADE_W/r), z) for t, z in reversed(lead)]
        rings.append(ring)
    return solid(name, rings, strip_caps=True)


def propeller(name):
    hub = revolve(name, [(BORE_R+0.25, 0.0), (HUB_R-0.1, 0.0), (HUB_R, 0.1), (HUB_R, HUB_L-0.2), (HUB_R-0.2, HUB_L),
                         (BORE_R+0.2, HUB_L), (BORE_R, HUB_L-0.2), (BORE_R, 0.25)])
    for k in range(3):
        G.boolean(hub, blade(name+"Blade%d" % k, 2*math.pi*k/3+0.0137), "UNION")   # offset: avoids a degenerate coplanar union
        if os.environ.get("PROP_DEBUG"):
            bm = bmesh.new(); bm.from_mesh(hub.data)
            bad = [e for e in bm.edges if not e.is_manifold]
            pts = sorted({(round(math.hypot(*((e.verts[0].co+e.verts[1].co)/2).xy), 2), round(((e.verts[0].co+e.verts[1].co)/2).z, 2)) for e in bad})
            log("blade", k, "bad", len(bad), pts[:12], pts[-6:]); bm.free()
    return hub


def cap(name):
    prof = [(CAP_BORE_R+0.2, 0.0), (CAP_R-0.1, 0.0), (CAP_R, 0.1)]
    for k in range(13):
        u = k/12
        z = CAP_CYL+(CAP_L-CAP_CYL)*u
        prof.append((max(CAP_R*math.sqrt(max(1-u*u, 0.0)), 0.0), z))
    prof[-1] = (0.0, CAP_L)
    prof += [(0.0, CAP_BORE_L), (CAP_BORE_R, CAP_BORE_L), (CAP_BORE_R, 0.2)]
    # revolve needs r > 0 except on the axis: collapse the axis points with remove_doubles
    return revolve(name, prof)


def place(ob, s0):
    """print frame -> assembled: forward face centre at F + s0*A."""
    T = Matrix.Translation(F+A*s0) @ M3.to_4x4()
    ob.data.transform(T)
    return ob


# ---------------------------------------------------------------- strut (built in assembled coordinates)
HULL_STL = os.path.join(OUT, "Lower_blue.stl")


def load_stl(path, name):
    bpy.ops.wm.stl_import(filepath=path)
    ob = bpy.context.selected_objects[0]; ob.name = name
    return ob


hull_ob = load_stl(HULL_STL, "HullRef")
lower_vol = stats(hull_ob)["vol_mm3"]
bm = bmesh.new(); bm.from_mesh(hull_ob.data); hull_bvh = BVHTree.FromBMesh(bm); bm.free()


def hull_z(x, y=0.0):
    hit = hull_bvh.ray_cast(Vector((x, y, -60.0)), Vector((0, 0, 1)), 100)
    return hit[0].z


def axis(s):
    return F+A*s


# saddle plane z = c + b*x through the hull bottom under the strut, shifted down so the hull never pokes through it
XS = [-52.0-0.5*k for k in range(31)]                  # x -52 .. -67
HZ = [min(hull_z(x, y) for y in (-PAD_HW, 0.0, PAD_HW)) for x in XS]
n_ = len(XS); mx = sum(XS)/n_; mz = sum(HZ)/n_
b = sum((x-mx)*(z-mz) for x, z in zip(XS, HZ))/sum((x-mx)**2 for x in XS)
c = mz-b*mx
c += min(z-(c+b*x) for x, z in zip(XS, HZ))
PLANE_GAP_MAX = max(z-(c+b*x) for x, z in zip(XS, HZ))
log("saddle plane z = %.3f + %.4f x (%.2f deg), max gap to hull %.3f" % (c, b, math.degrees(math.atan(b)), PLANE_GAP_MAX))


def plane_z(x):
    return c+b*x


def teardrop_ring(s, r, n=40):
    """section square to the axis, apex towards the hull (= down when the strut prints saddle-down)."""
    pts = []
    for k in range(n):
        phi = math.radians(45.0)+math.radians(270.0)*k/(n-1)
        pts.append((r*math.sin(phi), r*math.cos(phi)))
    pts.append((0.0, r*math.sqrt(2.0)))
    return [axis(s)+Y*y+UP*u for y, u in pts]


def boss_r(s):
    if s <= BOSS_S1:
        return BOSS_R
    if s <= BOSS_S1+1.0:
        return BOSS_R+(SHAFT_R-BOSS_R)*(s-BOSS_S1)
    return SHAFT_R


SS = [BOSS_S0+0.2*k for k in range(int((22.0-BOSS_S0)/0.2)+1)]
strut = solid("Prop_strut", [teardrop_ring(s, boss_r(s)) for s in SS])
log("strut loft", stats(strut))
# web: vertical plate from the axis up through the saddle plane, from 0.6 mm ahead of the boss's aft face
s_w0 = BOSS_S0+0.6
p0 = axis(s_w0)
x_f = -55.0                                   # shaft still below the saddle plane here (no bow-tie)
web_poly = [(p0.x, p0.z), (p0.x, plane_z(p0.x)+1.0), (x_f, plane_z(x_f)+1.0), (x_f, axis((x_f-F.x)/A.x).z)]
bm = bmesh.new()
vs = [bm.verts.new((x, yy, z)) for yy in (-WEB_HW, WEB_HW) for x, z in web_poly]
n4 = len(web_poly)
bm.faces.new(vs[:n4]); bm.faces.new(list(reversed(vs[n4:])))
for j in range(n4):
    bm.faces.new((vs[j], vs[n4+j], vs[n4+(j+1) % n4], vs[(j+1) % n4]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
G.boolean(strut, link("Web", bm), "UNION")
log("strut+web", stats(strut))
# rev 25: the same strut printed as part of the blue lower hull: no pad, web and shaft sunk HULL_SINK into the
# 1.2 mm bottom wall (a union only adds material, so the wall keeps its full thickness)
HULL_SINK = 0.6
hstrut = strut.copy(); hstrut.data = strut.data.copy(); hstrut.name = "Prop_strut_hull"
bpy.context.scene.collection.objects.link(hstrut)
# saddle pad under the plane, rounded plan ends
pad_x1 = p0.x
pad_x0 = -50.5
for k in range(200):                     # forward until the shaft's underside is inside the pad
    x = pad_x1+0.25*k
    if axis((x-F.x)/A.x).z-SHAFT_R*1.05 > plane_z(x)-PAD_T:
        pad_x0 = min(x+1.0, -50.5)
        break
L_pad = pad_x0-pad_x1


def pad_hw(x):
    e = min(x-pad_x1, pad_x0-x)
    return PAD_HW*math.sqrt(max(1.0-max(0.0, (PAD_HW-e)/PAD_HW)**2, 0.0)) if e < PAD_HW else PAD_HW


rings = []
nk = 60
for k in range(nk+1):
    x = pad_x1+(pad_x0-pad_x1)*k/nk
    hw = max(pad_hw(x), 0.12)
    z0, z1 = plane_z(x)-PAD_T, plane_z(x)+0.02
    rings.append([(x, -hw, z0), (x, hw, z0), (x, hw, z1), (x, -hw, z1)])
G.boolean(strut, solid("Pad", rings), "UNION")
log("strut+pad", stats(strut))
# keep only what is below the saddle plane
clip = []
for x in (-40.0, -80.0):
    clip.append([(x, -5.0, plane_z(x)-25), (x, 5.0, plane_z(x)-25), (x, 5.0, plane_z(x)), (x, -5.0, plane_z(x))])
clip = solid("ClipBelow", clip)
log("clip", stats(clip))
G.boolean(strut, clip, "INTERSECT")
log("strut clipped", stats(strut))
# blind axle bore with a chamfered mouth
bore = revolve("AxleBore", [(0.0, -0.5), (AX_BORE_R+0.25, -0.5), (AX_BORE_R+0.25, 0.0), (AX_BORE_R, 0.25),
                            (AX_BORE_R, AX_DEPTH), (0.0, AX_DEPTH)], 32)
r = AX_BORE_R                                      # truncated teardrop roof, away from the hull (= up in print)
kite = [(0.0, 0.0), (0.7071*r, -0.7071*r), (0.214*r, -1.2*r), (-0.214*r, -1.2*r), (-0.7071*r, -0.7071*r)]
G.boolean(bore, solid("BoreRoof", [[(yy, u, z) for yy, u in kite] for z in (0.3, AX_DEPTH)]), "UNION")
bore.data.transform(Matrix.Translation(axis(BOSS_S0)) @ Matrix((Y, UP, A)).transposed().to_4x4())
bore2 = bore.copy(); bore2.data = bore.data.copy(); bpy.context.scene.collection.objects.link(bore2)
G.boolean(strut, bore, "DIFFERENCE")
st_strut = stats(strut)
hclip = solid("ClipHull", [[(x, -5.0, plane_z(x)-25), (x, 5.0, plane_z(x)-25), (x, 5.0, plane_z(x)+HULL_SINK),
                             (x, -5.0, plane_z(x)+HULL_SINK)] for x in (-40.0, -80.0)])
G.boolean(hstrut, hclip, "INTERSECT")
G.boolean(hstrut, bore2, "DIFFERENCE")
log("hull strut", stats(hstrut))
log("strut", st_strut, "pad x %.2f .. %.2f" % (pad_x1, pad_x0))

prop = place(propeller("Propeller"), 0.0)
cp = place(cap("Prop_cap"), CAP_S0)
for o in (prop, cp):
    log(o.name, stats(o))
axle = revolve("Preview_Axle", [(0.0, 0.0), (AX_R, 0.0), (AX_R, AXLE_L), (0.0, AXLE_L)], 24)
place(axle, BOSS_S0+AX_DEPTH)                     # bottomed in the boss bore, pointing aft

# ---------------------------------------------------------------- clearances
rud = load_stl(os.path.join(OUT, "Rudder.stl"), "RudderRef")


def bvh(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); t = BVHTree.FromBMesh(bm); bm.free(); return t


def min_dist(src, tree):
    best = 99.0
    for v in src.data.vertices:
        n = tree.find_nearest(v.co)
        if n[0] is not None:
            best = min(best, n[3])
    return round(best, 3)


# swept prop disc: blade tips at every angle (rotate the prop mesh about the axis in 10 deg steps)
rot_pts = []
for k in range(36):
    Rk = Matrix.Translation(F) @ Matrix.Rotation(math.radians(10*k), 4, A) @ Matrix.Translation(-F)
    rot_pts += [Rk @ v.co for v in prop.data.vertices]
rt, ht = bvh(rud), hull_bvh
clear = {
    "prop_tip_to_hull_mm": round(min(ht.find_nearest(p)[3] for p in rot_pts), 3),
    "prop_to_rudder_mm": round(min(rt.find_nearest(p)[3] for p in rot_pts), 3),
    "cap_to_rudder_mm": min_dist(cp, rt),
    "strut_to_rudder_mm": min_dist(strut, rt),
}
# rudder turned +-35 deg about its stock (x of the stock from stats.json)
st = json.load(open(os.path.join(OUT, "stats.json")))
rx = st["rudder_x"]
for ang in (-35, -20, 20, 35):
    Rr = Matrix.Translation((rx, 0, 0)) @ Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Translation((-rx, 0, 0))
    bm = bmesh.new(); bm.from_mesh(rud.data); bm.transform(Rr); t = BVHTree.FromBMesh(bm); bm.free()
    clear["prop_to_rudder_%+d_mm" % ang] = round(min(min(t.find_nearest(p)[3] for p in rot_pts),
                                                     min(t.find_nearest(v.co)[3] for v in cp.data.vertices)), 3)
# strut must not poke into the hull shell deeper than its outer skin (it is glued on, not sunk in)
inside = sum(1 for v in strut.data.vertices if v.co.z > hull_z(v.co.x, v.co.y)+0.01)
clear["strut_vertices_above_hull_skin"] = inside
clear["hull_strut_max_depth_into_wall_mm"] = round(max(v.co.z-hull_z(v.co.x, v.co.y) for v in hstrut.data.vertices
                                                       if abs(v.co.y) < 1.3 and v.co.x < -40.5), 3)
rad = max(math.hypot((v.co-F).dot(Y), (v.co-F).dot(UP)) for v in prop.data.vertices)
clear["prop_diameter_mm"] = round(2*rad, 3)
clear["cap_tip_x"] = round(min(v.co.x for v in cp.data.vertices), 3)
log("clearances", clear)

# ---------------------------------------------------------------- rev 22: one-piece print-in-place unit (rotor + captive pin)
# Printed aft face down (blades' aft edges on the bed). Frame: z = h along +A from the hub's aft face, columns (Y, UP, A).
UNIT = os.environ.get("PROP_UNIT", "1") == "1"
U_HUB_R, U_PIN_R, U_GAP, U_CONE = 2.3, 0.6, 0.3, 0.3*math.sqrt(2.0)   # radial gap 0.30; cones 0.30 normal = 0.42 axial
U_BORE_R = U_PIN_R+U_GAP
U_HEAD_R, U_CB_R, U_HEAD_H = 1.15, 1.55, 0.5      # head (the "prop nut") in a counterbore: 0.40 radial (slices ~0.33)
U_HEAD_CH, U_CB_CH = 0.2, 0.3                     # first-layer reliefs: 0.6 mm gap in the first layer
U_SH0 = HUB_L+0.3                                 # stub flare starts 0.3 above the hub's forward face
U_COLLAR_R, U_STUB_R = 0.95, 0.85                 # collar D1.9 > bore D1.8 keeps the unit together; stub D1.7
U_END = HUB_L+BOSS_S0+AX_DEPTH                    # stub bottoms in the strut bore: that sets the 0.2 boss gap
U_R_IN = 1.85
Faft = F-A*HUB_L
TU = Matrix.Translation(Faft) @ Matrix((Y, UP, A)).transposed().to_4x4()
if UNIT:
    hc0 = U_HEAD_H+U_CONE-(U_CB_R-U_HEAD_R)
    rotor = revolve("Prop_unit", [(U_CB_R+U_CB_CH, 0.0), (U_HUB_R-0.2, 0.0), (U_HUB_R, 0.2), (U_HUB_R, HUB_L-0.2),
                                  (U_HUB_R-0.2, HUB_L), (U_BORE_R+0.15, HUB_L), (U_BORE_R, HUB_L-0.15),
                                  (U_BORE_R, hc0+U_CB_R-U_BORE_R), (U_CB_R, hc0), (U_CB_R, U_CB_CH)])
    for k in range(3):
        G.boolean(rotor, blade("UBlade%d" % k, 2*math.pi*k/3+0.0137, U_R_IN), "UNION")
    zc = U_SH0+U_COLLAR_R-U_PIN_R
    pin = revolve("Prop_unit_pin", [(0.0, 0.0), (U_HEAD_R-U_HEAD_CH, 0.0), (U_HEAD_R, U_HEAD_CH), (U_HEAD_R, U_HEAD_H),
                                    (U_PIN_R, U_HEAD_H+U_HEAD_R-U_PIN_R), (U_PIN_R, U_SH0), (U_COLLAR_R, zc),
                                    (U_COLLAR_R, zc+0.3), (U_STUB_R, zc+0.3+U_COLLAR_R-U_STUB_R),
                                    (U_STUB_R, U_END-0.1), (U_STUB_R-0.1, U_END), (0.0, U_END)])
    for o in (rotor, pin):
        o.data.transform(TU)
        log(o.name, stats(o))
    tr, tp = bvh(rotor), bvh(pin)
    unit_gap = round(min(min(tp.find_nearest(v.co)[3] for v in rotor.data.vertices),
                         min(tr.find_nearest(v.co)[3] for v in pin.data.vertices)), 3)
    # sliced-layer gaps: horizontal rotor-pin gap at each layer mid-plane (first layer 0.2, then 0.16)
    layer_gaps = []
    hs = [0.1]+[0.2+0.16*(k+0.5) for k in range(int((HUB_L-0.2)/0.16))]
    rprof = [(U_CB_R+U_CB_CH, 0.0), (U_CB_R, U_CB_CH), (U_CB_R, hc0), (U_BORE_R, hc0+U_CB_R-U_BORE_R),
             (U_BORE_R, HUB_L-0.15), (U_BORE_R+0.15, HUB_L)]
    sprof = [(U_HEAD_R-U_HEAD_CH, 0.0), (U_HEAD_R, U_HEAD_CH), (U_HEAD_R, U_HEAD_H),
             (U_PIN_R, U_HEAD_H+U_HEAD_R-U_PIN_R), (U_PIN_R, U_SH0)]
    for h in hs:
        def interp(prof, h):
            for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
                if z0 <= h <= z1:
                    return r0+(r1-r0)*(h-z0)/(z1-z0) if z1 > z0 else min(r0, r1)
        layer_gaps.append(round(interp(rprof, h)-interp(sprof, h), 3))
    log("unit gap", unit_gap, "layer gaps", list(zip([round(h, 2) for h in hs], layer_gaps)))
    # play: axial travel to first contact (aft: head cones; forward: strut boss face), tilt about the best axial pivot
    obst_bm = bmesh.new(); obst_bm.from_mesh(pin.data); obst_bm.from_mesh(strut.data)
    obst = BVHTree.FromBMesh(obst_bm); obst_bm.free()

    def hits(T):
        bm = bmesh.new(); bm.from_mesh(rotor.data); bm.transform(T); t = BVHTree.FromBMesh(bm); bm.free()
        return bool(t.overlap(obst))

    play = {}
    for sgn, key in ((-1, "aft_mm"), (1, "fwd_mm")):
        d = 0.0
        while d < 2.0 and not hits(Matrix.Translation(A*sgn*(d+0.01))):
            d += 0.01
        play[key] = round(d, 2)
    tilt = {}
    for axn, ax in (("Y", Y), ("UP", UP)):
        for sgn in (-1, 1):
            best = (0.0, 0.0)
            for hp in [0.25*k for k in range(13)]:
                piv = Faft+A*hp
                a_ = 0.0
                while a_ < 30.0 and not hits(Matrix.Translation(piv) @ Matrix.Rotation(math.radians(sgn*(a_+0.25)), 4, ax)
                                             @ Matrix.Translation(-piv)):
                    a_ += 0.25
                best = max(best, (a_, hp))
            tilt["%s%+d" % (axn, sgn)] = {"deg": best[0], "pivot_h": best[1], "axis": axn, "sign": sgn}
    log("unit play", play, "tilt", tilt)
    # clearances of the swept blades at nominal, pushed aft, and rocked to each tilt limit
    states = {"nominal": Matrix.Identity(4), "aft": Matrix.Translation(-A*play["aft_mm"])}
    for k_, v_ in tilt.items():
        piv = Faft+A*v_["pivot_h"]
        states["tilt_"+k_] = (Matrix.Translation(piv) @ Matrix.Rotation(math.radians(v_["sign"]*v_["deg"]), 4,
                              Y if v_["axis"] == "Y" else UP) @ Matrix.Translation(-piv))
    rud_t = {0: rt}
    for ang in (-35, -20, 20, 35):
        Rr = Matrix.Translation((rx, 0, 0)) @ Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Translation((-rx, 0, 0))
        bm = bmesh.new(); bm.from_mesh(rud.data); bm.transform(Rr); rud_t[ang] = BVHTree.FromBMesh(bm); bm.free()
    unit_clear = {}
    for sk, ST in states.items():
        pts = []
        for k in range(36):
            Rk = Matrix.Translation(F) @ Matrix.Rotation(math.radians(10*k), 4, A) @ Matrix.Translation(-F)
            pts += [ST @ (Rk @ v.co) for v in rotor.data.vertices]
        pts += [ST @ v.co for v in pin.data.vertices if (v.co-Faft).dot(A) < 0.05]   # the visible head
        unit_clear[sk] = {"hull": round(min(ht.find_nearest(p)[3] for p in pts), 3)}
        for ang, t in rud_t.items():
            unit_clear[sk]["rudder_%+d" % ang] = round(min(t.find_nearest(p)[3] for p in pts), 3)
    unit_min = {"hull": min(v["hull"] for v in unit_clear.values()),
                "rudder": min(vv for v in unit_clear.values() for kk, vv in v.items() if kk.startswith("rudder"))}
    log("unit clearances", unit_clear, "min", unit_min)
    bm = bmesh.new(); bm.from_mesh(rotor.data); bm.from_mesh(pin.data); bm.to_mesh(rotor.data); bm.free()
    bpy.data.objects.remove(pin, do_unlink=True)
    unit = rotor
    log("unit joined", stats(unit))
for o in (hull_ob, rud):
    bpy.data.objects.remove(o, do_unlink=True)


# ---------------------------------------------------------------- export
def write_stl(ob, path, T=Matrix.Identity(4)):
    import struct
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(T)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    with open(path, "wb") as f:
        f.write(bytes(80)+struct.pack("<I", len(bm.faces)))
        for fa in bm.faces:
            a, b_, c_ = [v.co for v in fa.verts]
            n = (b_-a).cross(c_-a); n = n.normalized() if n.length else n
            f.write(struct.pack("<12fH", *n, *a, *b_, *c_, 0))
    bm.free()


def to_bed(ob, T):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(T)
    zmin = min(v.co.z for v in bm.verts); bm.free()
    return Matrix.Translation((0, 0, -zmin)) @ T


inv_prop = (Matrix.Translation(F) @ M3.to_4x4()).inverted()
inv_cap = (Matrix.Translation(F+A*CAP_S0) @ M3.to_4x4()).inverted()
nrm = Vector((-b, 0.0, 1.0)).normalized()             # saddle plane normal, into the hull
Rs = nrm.rotation_difference(Vector((0, 0, -1))).to_matrix().to_4x4()
def weld(ob):                                          # float32 STL welds what the booleans left 1e-6 apart: do it first
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()


# rev 25: lower hull with the strut printed on (plate 2 uses Lower_blue_strut.stl instead of Lower_blue.stl)
hull2 = load_stl(HULL_STL, "Lower_blue_strut")
ONE_PIECE = json.load(open(os.path.join(OUT, "stats.json"))).get("one_piece", "")
KEEL_FLAT_Z = min(v.co.z for v in hull2.data.vertices)
if ONE_PIECE:   # rev 29: the hull prints deck-up; the boss bottom is trimmed to the keel flat so both land on the bed
    _cut = G.box("StrutBedCut", -200.0, 200.0, -50.0, 50.0, KEEL_FLAT_Z-20.0, KEEL_FLAT_Z)
    G.boolean(hstrut, _cut, "DIFFERENCE")
    _zmin = min(v.co.z for v in hstrut.data.vertices)
    log("strut boss trimmed to the keel flat", round(KEEL_FLAT_Z, 3), "strut min z", round(_zmin, 3))
    if abs(_zmin-KEEL_FLAT_Z) > 0.01:
        raise SystemExit("STRUT BED TRIM FAILED: strut min z %.3f vs keel flat %.3f" % (_zmin, KEEL_FLAT_Z))
hs2 = hstrut.copy(); hs2.data = hstrut.data.copy(); bpy.context.scene.collection.objects.link(hs2)
G.boolean(hull2, hs2, "UNION")
PARTS = [strut, prop, cp, hstrut, hull2]+([unit] if UNIT else [])
for ob in PARTS:
    weld(ob)
st_strut = stats(strut)
beds = {"Propeller": to_bed(prop, inv_prop), "Prop_cap": to_bed(cp, inv_cap), "Prop_strut": to_bed(strut, Rs)}
if UNIT:
    beds["Prop_unit"] = to_bed(unit, TU.inverted())
for ob in PARTS:
    write_stl(ob, os.path.join(OUT, ob.name+".stl"))
    if ob.name in beds:
        write_stl(ob, os.path.join(OUT, ob.name+"-bed.stl"), beds[ob.name])
# print-orientation check: what touches the bed
bed_check = {}
for ob in [o for o in PARTS if o.name in beds]:
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(beds[ob.name])
    area = sum(f.calc_area() for f in bm.faces if all(v.co.z < 0.02 for v in f.verts))
    bed_check[ob.name] = {"bed_area_mm2": round(area, 2), "height_mm": round(max(v.co.z for v in bm.verts), 2)}
    bm.free()
log("bed", bed_check)

info = {"colour": COLOUR, "hex": HEX, "shaft_angle_deg": math.degrees(ALPHA), "hub_forward_face": list(map(lambda v: round(v, 3), F)),
        "prop": {"diameter": D, "blades": 3, "pitch_mm": PITCH, "hub_d": 2*HUB_R, "hub_l": HUB_L, "bore_d": 2*BORE_R,
                 "blade_horizontal_width": BLADE_W},
        "cap": {"d": 2*CAP_R, "l": CAP_L, "bore_d": 2*CAP_BORE_R, "bore_depth": CAP_BORE_L},
        "strut": {"boss_d": 2*BOSS_R, "shaft_d": 2*SHAFT_R, "web_t": 2*WEB_HW, "pad_w": 2*PAD_HW, "pad_t": PAD_T,
                  "pad_x": [round(pad_x1, 2), round(pad_x0, 2)], "bore_d": 2*AX_BORE_R, "bore_depth": AX_DEPTH,
                  "saddle_plane": {"c": round(c, 4), "b": round(b, 5), "max_gap_to_hull": round(PLANE_GAP_MAX, 3)}},
        "axle": {"filament_d": 2*AX_R, "length": AXLE_L, "in_boss": AX_DEPTH,
                 "in_cap": round(AXLE_L-AX_DEPTH-2*GAP-HUB_L, 2), "end_play": 2*GAP},
        "mesh": {"Prop_strut": st_strut, "Propeller": stats(prop), "Prop_cap": stats(cp), "Prop_strut_hull": stats(hstrut),
                 "Lower_blue_strut": stats(hull2)},
        "strut_on_hull": {"sink_into_wall": HULL_SINK, "file": "Lower_blue_strut.stl", "keel_flat_z": round(KEEL_FLAT_Z, 3),
                          "bed_trim": bool(ONE_PIECE), "min_z": round(min(v.co.z for v in hstrut.data.vertices), 3),
                          "volume_added_mm3": round(stats(hull2)["vol_mm3"]-lower_vol, 3)},
        "clearance": clear, "bed": bed_check}
if UNIT:
    info["unit"] = {"hub_d": 2*U_HUB_R, "pin_d": 2*U_PIN_R, "bore_d": 2*U_BORE_R, "radial_gap": U_GAP,
                    "cone_gap_normal": 0.3, "cone_gap_axial": round(U_CONE, 3), "head_d": 2*U_HEAD_R,
                    "counterbore_d": 2*U_CB_R, "head_h": U_HEAD_H, "head_ch": U_HEAD_CH, "cb_ch": U_CB_CH,
                    "roof_h": round(hc0, 4), "first_layer_gap": layer_gaps[0], "collar_d": 2*U_COLLAR_R,
                    "stub_d": 2*U_STUB_R, "stub_tip_h": U_END, "boss_gap": BOSS_S0, "min_gap_mm": unit_gap,
                    "layer_gaps": dict(zip(["%.2f" % h for h in hs], layer_gaps)), "play": play, "tilt": tilt,
                    "clearance": unit_clear, "clearance_min": unit_min, "mesh": stats(unit)}
json.dump(info, open(os.path.join(OUT, "prop.json"), "w"), indent=1)
bad = [k for k, v in info["mesh"].items() if v["nonmanifold"] or not v["faces"]]
for ob in PARTS:                                       # the gate plate_v7.py applies: re-import the written STLs
    for suf in (("", "-bed") if ob.name in beds else ("",)):
        bpy.ops.wm.stl_import(filepath=os.path.join(OUT, ob.name+suf+".stl"))
        im = bpy.context.selected_objects[0]
        bm = bmesh.new(); bm.from_mesh(im.data); bmesh.ops.triangulate(bm, faces=list(bm.faces))
        nb = sum(1 for e in bm.edges if not e.is_manifold); bm.free(); bpy.data.objects.remove(im, do_unlink=True)
        log("stl", ob.name+suf, "nonmanifold", nb)
        if nb:
            bad.append(ob.name+suf)
if bad:
    raise SystemExit("PROP MESH BAD %s" % bad)

# ---------------------------------------------------------------- add to the boat scene
if os.environ.get("PROP_BLEND", "1") == "1":
    names = [o.name for o in (strut, prop, cp, axle)]+["Prop_unit", "Prop_strut_hull"]
    shown = ["Prop_strut_hull", "Prop_unit"] if UNIT else names[:3]     # rev 25: the strut is part of the blue hull    # rev 22: the one-piece unit replaces prop + cap + axle
    blend = os.path.join(OUT, "Margaret.blend")
    bpy.ops.wm.open_mainfile(filepath=blend)
    for n in names:
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    # meshes from the previous file are gone after open_mainfile: rebuild from the written STLs
    for n in shown:
        bpy.ops.wm.stl_import(filepath=os.path.join(OUT, n+".stl"))
        ob = bpy.context.selected_objects[0]; ob.name = n; ob.data.name = n
        col, hx = ("blue", "#15499D") if n == "Prop_strut_hull" else (COLOUR, HEX)
        ob["printable"] = True; ob["print_colour"] = col
        c4 = tuple(((v/12.92) if v <= 0.04045 else ((v+0.055)/1.055)**2.4) for v in
                   (int(hx[i:i+2], 16)/255.0 for i in (1, 3, 5)))+(1.0,)
        mat = bpy.data.materials.get("PLA %s %s" % (col, hx)) or bpy.data.materials.new("PLA %s %s" % (col, hx))
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = c4; bsdf.inputs["Roughness"].default_value = 0.45
        ob.data.materials.clear(); ob.data.materials.append(mat)
        ob.select_set(False)
    if not UNIT:
        me = bpy.data.meshes.new("Preview_Axle")
        bm = bmesh.new()
        prof = [(0.0, 0.0), (AX_R, 0.0), (AX_R, AXLE_L), (0.0, AXLE_L)]
        ring = [[bm.verts.new((r*math.cos(2*math.pi*k/24), r*math.sin(2*math.pi*k/24), z)) for r, z in prof] for k in range(24)]
        for k in range(24):
            r0, r1 = ring[k], ring[(k+1) % 24]
            for j in range(4):
                bm.faces.new((r0[j], r1[j], r1[(j+1) % 4], r0[(j+1) % 4]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bm.transform(Matrix.Translation(F+A*(BOSS_S0+AX_DEPTH)) @ M3.to_4x4())
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new("Preview_Axle", me); bpy.context.scene.collection.objects.link(ob)
        ob["printable"] = False
        m2 = bpy.data.materials.get("Filament axle preview") or bpy.data.materials.new("Filament axle preview")
        m2.use_nodes = True
        m2.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.75, 0.75, 0.72, 1)
        ob.data.materials.append(m2)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    log("blend updated", shown)
log("DONE")
