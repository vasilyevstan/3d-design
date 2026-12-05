"""Transport sled for Margaret (Revision 24): one flat-printed PLA part that carries the boat AND her rig.

* Ladder floor (two rails + ribs).  The mast (with its shroud frame), the furler and the boom lie flat on the ribs in
  their print pose; a pin-guard rib protects the masthead pins, end-stop pegs and side pegs locate every spar, and two
  keeper bands (rubber bands round the floor, in notches under the rails) hold them down.
* Four half-saddles (two stations) whose top edge is the hull bottom minus 0.2 mm: the boat lowers straight in, sits
  on the turn of the bilge either side of the keel, and cannot slide fore/aft (the sections rise either side).
* One rubber band over the coachroof on two raised ears at x +8 keeps her seated.

Sled-local frame: X along the sled (bed x), Y lateral (boat y), Z up from the bed.  Boat = (X-XB, Y, Z+ZB).
Run: MARGARET_OUT=<v7 build dir> SLED_OUT=<dir> blender -b --factory-startup -P transport_sled.py
Writes Sled.stl (boat coordinates), Sled-bed.stl (on the 256 mm bed), Sled_rig-bed.stl (rig in place, renders only)
and sled.json."""
import os, json, math, struct, bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

OUT, SOUT = os.environ["MARGARET_OUT"], os.environ["SLED_OUT"]
os.makedirs(SOUT, exist_ok=True)
PLATE = os.path.join(OUT, "plate")
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

L = 255.6                 # sled length (bed is 256)
XB, ZB = 128.6, 66.0      # boat x = X - XB, boat z = Z - ZB
RAIL_Y, RAIL_W, RAIL_H = 40.0, 2.0, 4.0
RIB_W, RIB_H = 2.0, 3.0   # rib top = rig support plane (boat z -63)
GAP = 1.5                 # end clearance at stops
CLR = 0.3                 # side clearance at pegs
PEG_H = 2.5
BAND_X = (41.2, 189.2)    # keeper bands (boat x -87.4, +60.6)
SADDLE_X = (40.0, -60.0)  # boat x of the half-saddle pairs
SAD_T = 2.0
EAR_X, EAR_T = 8.0, 3.0   # band ears (boat x)
SEAT_GAP = 0.2

# ---------------- geometry helpers ----------------


def link(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def box(name, x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
    return link(name, bm)


def prism(name, poly, x0, x1):
    """Polygon in the (Y, Z) plane extruded from X=x0 to X=x1."""
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in poly]
    b = [bm.verts.new((x1, y, z)) for y, z in poly]
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    n = len(poly)
    for i in range(n):
        j = (i+1) % n
        bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return link(name, bm)


def boolean(a, b, op, keep=False):
    m = a.modifiers.new("b", "BOOLEAN"); m.operation = op; m.object = b; m.solver = "EXACT"
    me = bpy.data.meshes.new_from_object(a.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    a.modifiers.remove(m)
    old = a.data; a.data = me; bpy.data.meshes.remove(old)
    if not keep:
        bpy.data.objects.remove(b, do_unlink=True)


def volume(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    v = bm.calc_volume(signed=False); bm.free()
    return v


def load_stl(path, M=Matrix()):
    bpy.ops.wm.stl_import(filepath=path)
    ob = bpy.context.selected_objects[0]
    ob.data.transform(M @ ob.matrix_world); ob.matrix_world = Matrix()
    return ob


def bvh(ob, off=Vector()):
    return BVHTree.FromPolygons([v.co+off for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])


def bounds(ob):
    vs = np.array([v.co[:] for v in ob.data.vertices])
    return vs.min(0), vs.max(0)


# ---------------- rig in its print pose (plate STLs), moved onto the sled ----------------
T = Matrix.Translation
RIG = {   # name: (plate STLs, translation plate->sled)
    "Mast": (["Mast-1", "Mast-3"], Vector((1.7, -227.0, RIB_H))),
    "Furler": (["Furler-1", "Furler-3"], Vector((-5.5, -150.0+32.0, RIB_H))),
    "Boom": (["Boom-1"], Vector((1.3, -184.1-32.3, RIB_H))),
}
rig = {}
for k, (parts, d) in RIG.items():
    obs = [load_stl(os.path.join(PLATE, p+".stl"), T(d)) for p in parts]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = "rig_"+k
    rig[k] = obs[0]
rb = {k: bounds(o) for k, o in rig.items()}
for k, (lo, hi) in rb.items():
    print("RIG", k, np.round(lo, 2), np.round(hi, 2))
mv = np.array([v.co[:] for v in rig["Mast"].data.vertices])


def spar_half(xc, w=24.0):
    m = (np.abs(mv[:, 0]-xc) < w/2) & (np.abs(mv[:, 1]) < 4)
    return float(np.abs(mv[m, 1]).max())


# the wide (upper) spreader: frame vertices with |Y| > 18 in the X 140..170 window -> its heel-side edge
sp = mv[(np.abs(mv[:, 1]) > 18) & (mv[:, 0] > 140) & (mv[:, 0] < 175)]
SPREADER_X0, SPREADER_X1 = float(sp[:, 0].min()), float(sp[:, 0].max())
print("SPREADER X", round(SPREADER_X0, 2), round(SPREADER_X1, 2))
STOP_GAP = 0.2            # the spreader, not the masthead pins, stops the mast going toward the guard rib

# ---------------- floor ----------------
parts = []
for s in (1, -1):
    parts.append(box("rail", 0, L, s*(RAIL_Y-RAIL_W), s*RAIL_Y, 0, RAIL_H))
f_lo, f_hi = rb["Furler"]
b_lo, b_hi = rb["Boom"]
m_lo, m_hi = rb["Mast"]
RIBS = {
    "guard": (0.0, 6.0),                                   # pin guard: 3 mm above the support plane
    "band1": (BAND_X[0]-RIB_W/2, RIB_H),
    "boomstop": (b_hi[0]+GAP, RIB_H),
    "mid": (118.0, RIB_H),
    "spreader": (SPREADER_X1+0.4, RIB_H),
    "spreader0": (SPREADER_X0-STOP_GAP-2.0, RIB_H),
    "band2": (BAND_X[1]-RIB_W/2, RIB_H),
    "furlstop": (f_hi[0]+GAP, RIB_H),
    "heel": (L-RIB_W, RIB_H),
}
GUARD_W = 2.4
for k, (x0, h) in RIBS.items():
    w = GUARD_W if k == "guard" else RIB_W
    parts.append(box("rib_"+k, x0, x0+w, -RAIL_Y+0.01, RAIL_Y-0.01, 0, h))
assert min(m_lo[0], f_lo[0], b_lo[0]) >= 2.4+GAP-0.05, (m_lo, f_lo, b_lo)
assert m_hi[0] <= L+0.05, m_hi


def peg(x0, y0, y1, h=RIB_H+PEG_H):
    parts.append(box("peg", x0, x0+RIB_W, min(y0, y1), max(y0, y1), RIB_H-0.5, h))


# end stops (furler at its rib, boom at its rib)
peg(RIBS["furlstop"][0], f_lo[1]-0.5, f_hi[1]+0.5, RIB_H+3.6)
peg(RIBS["boomstop"][0], b_lo[1]-0.5, b_hi[1]+0.5)
# mast: heel-ward stop just behind the wide spreader, both sides of the spar
for s in (1, -1):
    peg(RIBS["spreader"][0], s*8.0, s*16.0)
    peg(RIBS["spreader0"][0], s*8.0, s*16.0)
# side pegs: spar at mid/band2, furler at band1/mid/band2, boom at band1
for rk in ("mid", "band2"):
    x0 = RIBS[rk][0]; h = spar_half(x0+RIB_W/2)
    for s in (1, -1):
        peg(x0, s*(h+CLR), s*(h+CLR+1.2))
def lane(k, xc, w=12.0):
    v = np.array([q.co[:] for q in rig[k].data.vertices])
    v = v[np.abs(v[:, 0]-xc) < w/2]
    return float(v[:, 1].min()), float(v[:, 1].max())


LANES = {}
for rk in ("band1", "mid", "band2"):
    x0 = RIBS[rk][0]; a, b = lane("Furler", x0+RIB_W/2); LANES["Furler@"+rk] = (a, b)
    peg(x0, a-CLR-1.2, a-CLR)
    peg(x0, b+CLR, RAIL_Y-RAIL_W+0.01)
x0 = RIBS["band1"][0]; a, b = lane("Boom", x0+RIB_W/2); LANES["Boom@band1"] = (a, b)
peg(x0, b+CLR, b+CLR+1.2)
peg(x0, a-CLR, -RAIL_Y+RAIL_W-0.01)
print("LANES", {k: (round(a, 2), round(b, 2)) for k, (a, b) in LANES.items()})

# ---------------- boat (for the saddle fit and the checks) ----------------
BOAT = ["Upper_white", "Upper_teak", "Upper_ink", "Window_ink", "Lower_blue", "Lower_white", "Lower_ink",
        "Fin_cap", "Ballast_cup", "Rudder", "Rudder_ink", "Prop_strut", "Prop_unit", "Wheel_Port", "Wheel_Starboard",
        "WheelSpokes_Port", "WheelSpokes_Starboard"]
TOB = T(Vector((XB, 0, ZB)))          # boat -> sled local
boat = []
for n in BOAT:
    p = os.path.join(OUT, n+".stl")
    if os.path.exists(p):
        o = load_stl(p, TOB); o.name = "boat_"+n; boat.append(o)
hullbvh = [bvh(o) for o in boat if o.name in ("boat_Lower_blue", "boat_Upper_white", "boat_Lower_white")]


def hull_z(X, y):
    best = None
    for t in hullbvh:
        h = t.ray_cast(Vector((X, y, -50.0)), Vector((0, 0, 1)))
        if h[0] is not None and (best is None or h[0].z < best):
            best = h[0].z
    return best


Z_RAIL_TOP = RAIL_H
SADDLES = []
HOLES = []
for bx in SADDLE_X:
    X = bx+XB
    ys = np.arange(8.0, 24.01, 0.5)
    top = []
    for y in ys:
        zs = [hull_z(X+dx, yy) for dx in np.linspace(-SAD_T/2-0.3, SAD_T/2+0.3, 7) for yy in (y-0.25, y, y+0.25)]
        top.append(min(zs)-SEAT_GAP)
    SADDLES.append({"x": bx, "top": [(float(y), float(z)) for y, z in zip(ys, top)]})
    z8, z24 = top[0], top[-1]
    for s in (1, -1):
        poly = [(8.0, z8-4.0)]+[(y, z) for y, z in zip(ys, top)]+[(40.0, z24), (40.0, 0.0), (36.0, 0.0),
                                                                      (36.0, z8-4.0-28.0)]
        if s < 0:
            poly = [(-y, z) for y, z in reversed(poly)]
        parts.append(prism("saddle", poly, X-SAD_T/2, X+SAD_T/2))
        zu = lambda y: z8-4.0-(y-8.0)
        zt13 = float(np.interp(13.0, ys, top))
        hole = [(13.0, zu(13.0)+3.5), (33.5, zu(33.5)+3.5), (33.5, zt13-3.0), (13.0, zt13-3.0)]
        if s < 0:
            hole = [(-y, z) for y, z in reversed(hole)]
        HOLES.append(prism("saddle_hole", hole, X-SAD_T/2-1, X+SAD_T/2+1))

# ---------------- band ears at x +8 ----------------
EX = EAR_X+XB
Z_EAR_TOP = ZB-4.0                       # boat z -4
for s in (1, -1):
    leg = [(37.0, 0.0), (47.0, 0.0), (40.0, 28.0), (40.0, Z_EAR_TOP), (35.0, Z_EAR_TOP), (35.0, 10.0), (37.0, 8.0)]
    horn = [(39.5, ZB-15.0), (45.0, ZB-9.5), (45.0, ZB-6.0), (43.6, ZB-6.0), (43.6, ZB-8.6), (39.5, ZB-8.6)]
    for poly in (leg, horn):
        q = [(s*y, z) for y, z in poly]
        if s < 0:
            q = list(reversed(q))
        parts.append(prism("ear", q, EX-EAR_T/2, EX+EAR_T/2))

# ---------------- fore/aft gussets: 45 deg fins along each rail at every saddle and ear leg ----------------
GUS = 10.0
for xc, half in [(bx+XB, SAD_T/2) for bx in SADDLE_X]+[(EX, EAR_T/2)]:
    for s in (1, -1):
        for d in (1, -1):
            a = xc+d*half
            tri = [(a-d*0.3, 0.0), (a+d*GUS, 0.0), (a+d*GUS, RAIL_H), (a-d*0.3, RAIL_H+GUS)]
            bm = bmesh.new()
            y0, y1 = s*(RAIL_Y-RAIL_W), s*RAIL_Y
            A = [bm.verts.new((x, y0, z)) for x, z in tri]; B = [bm.verts.new((x, y1, z)) for x, z in tri]
            bm.faces.new(A); bm.faces.new(list(reversed(B)))
            for i in range(4):
                j = (i+1) % 4; bm.faces.new((A[i], B[i], B[j], A[j]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            parts.append(link("gusset", bm))

# ---------------- union ----------------
sled = parts[0]; sled.name = "Sled"
for p in parts[1:]:
    boolean(sled, p, "UNION")
for h in HOLES:
    boolean(sled, h, "DIFFERENCE")
# keeper-band notches under the rails (4 wide, 1 deep)
for bxk in BAND_X:
    for s in (1, -1):
        c = box("notch", bxk-2.0, bxk+2.0, s*(RAIL_Y-RAIL_W-0.5), s*(RAIL_Y+0.5), -1.0, 1.0)
        boolean(sled, c, "DIFFERENCE")
bm = bmesh.new(); bm.from_mesh(sled.data)
bmesh.ops.triangulate(bm, faces=bm.faces)
bm.to_mesh(sled.data); bm.free()
VOL = volume(sled)
bm = bmesh.new(); bm.from_mesh(sled.data)
NONMAN = sum(1 for e in bm.edges if not e.is_manifold)
lo = np.array([min(v.co[i] for v in bm.verts) for i in range(3)])
hi = np.array([max(v.co[i] for v in bm.verts) for i in range(3)])
tris = [tuple(v.co.copy() for v in f.verts) for f in bm.faces]
# overhangs: downward faces off the bed steeper than 45 deg from vertical (area)
over = 0.0
for f in bm.faces:
    c = f.calc_center_median()
    if f.normal.z < -0.7072 and c.z > 0.05 and f.calc_area() > 1e-4:
        over += f.calc_area()
bm.free()
print("SLED vol %.2f cm3 nonmanifold %d bbox %s..%s overhang>45 %.1f mm2" % (VOL/1000, NONMAN, lo.round(2), hi.round(2),
                                                                             over))

# ---------------- checks ----------------
sbvh = bvh(sled)


def overlaps(tree, ob, off):
    return len(tree.overlap(bvh(ob, off))) > 0


def boat_hits(off):
    return [o.name[5:] for o in boat if overlaps(sbvh, o, off)]


sweep = []
z = 60.0
while z >= -0.1-1e-9:
    h = boat_hits(Vector((0, 0, z)))
    if h:
        sweep.append((round(z, 2), h))
    z = round(z-0.5, 3) if z > 0.5 else round(z-0.1, 3)
SEATED = -SEAT_GAP
rests = boat_hits(Vector((0, 0, SEATED-0.4)))
fa = {d: boat_hits(Vector((d, 0, -0.15))) for d in (-2.0, -1.0, 1.0, 2.0)}
print("SWEEP hits", sweep, "| sinks into (must be non-empty):", rests)
print("FORE/AFT at gap 0.05:", fa)
# rig vs sled and vs seated boat (exact boolean volumes)


def inter(a, b):
    c = a.copy(); c.data = a.data.copy(); bpy.context.scene.collection.objects.link(c)
    boolean(c, b, "INTERSECT", keep=True)
    v = volume(c); bpy.data.objects.remove(c, do_unlink=True)
    return v


rigclash = {k: round(inter(o, sled), 3) for k, o in rig.items()}
for o in boat:
    o.data.transform(T(Vector((0, 0, SEATED))))
rigboat = {k: max(round(inter(o, b), 3) for b in boat) for k, o in rig.items()}
bulb = [o for o in boat if o.name == "boat_Ballast_cup"][0]
rig_top = max(rb[k][1][2] for k in rb)
bulb_gap = bounds(bulb)[0][2]-rig_top
print("RIG vs sled mm3", rigclash, "| vs seated boat", rigboat, "| bulb-to-rig gap %.2f" % bulb_gap)
# rig held: every spar blocked both ways along X and in Y (peg/rib within reach), checked by shifting 1.0 mm
held = {}
for k, o in rig.items():
    res = {}
    for name, d in {"+X": (1.6, 0, 0.05), "-X": (-1.6, 0, 0.05), "+Y": (0, 1.0, 0.05), "-Y": (0, -1.0, 0.05)}.items():
        res[name] = overlaps(sbvh, o, Vector(d))
    held[k] = res
# the mast's travel toward the guard: the spreader must stop it before the pins reach the guard rib
d = 0.0
while not overlaps(sbvh, rig["Mast"], Vector((-d, 0, 0.05))) and d < 3:
    d = round(d+0.05, 2)
PIN_MARGIN = (m_lo[0]-2.4)-d
held["Mast"]["travel_to_guard_mm"] = d
held["Mast"]["pin_tip_to_guard_at_stop_mm"] = PIN_MARGIN
print("MAST travel to stop %.2f mm, pin tips then %.2f mm from the guard" % (d, PIN_MARGIN))
print("RIG blocked by 1.6 mm X / 1.0 mm Y shift:", held)

# band over the coachroof: upper convex hull of the x +8 section plus the ear notches
pts = [(43.6-0.6, ZB-8.6), (-(43.6-0.6), ZB-8.6), (40.0, Z_EAR_TOP), (-40.0, Z_EAR_TOP), (37.0, Z_EAR_TOP),
       (-37.0, Z_EAR_TOP)]
for o in boat:
    if o.name[5:] in ("Upper_white", "Upper_teak", "Upper_ink", "Window_ink", "Lower_blue", "Lower_white"):
        for v in o.data.vertices:
            if abs(v.co.x-EX) < 1.5:
                pts.append((v.co.y, v.co.z))
pts = sorted(set(pts))


def cross(o, a, b):
    return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])


up = []
for p in reversed(pts):
    while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
        up.pop()
    up.append(p)
KZ = RIB_H+3.5
BAND_PATH = sum(math.dist(a, b) for a, b in zip(up, up[1:]))
print("BAND path %.1f mm over the coachroof -> #33 band (89 mm lay-flat) stretch %.2fx" % (BAND_PATH, BAND_PATH/89.0))


# ---------------- export ----------------
def write_stl(path, ts, off):
    with open(path, "wb") as f:
        f.write(bytes(80)+struct.pack("<I", len(ts)))
        for t in ts:
            a, b, c = [p+off for p in t]
            n = (b-a).cross(c-a)
            n = n.normalized() if n.length > 0 else n
            f.write(struct.pack("<12fH", *n, *a, *b, *c, 0))


BED = Vector((128.0-L/2, 128.0, 0.0))
write_stl(os.path.join(SOUT, "Sled.stl"), tris, Vector((-XB, 0, -ZB)))
write_stl(os.path.join(SOUT, "Sled-bed.stl"), tris, BED)
rt = []
for o in rig.values():
    o.data.calc_loop_triangles()
    rt += [tuple(o.data.vertices[i].co.copy() for i in t.vertices) for t in o.data.loop_triangles]
write_stl(os.path.join(SOUT, "Sled_rig.stl"), rt, Vector((-XB, 0, -ZB)))
json.dump({
    "length": L, "width": float(hi[1]-lo[1]), "height": float(hi[2]), "volume_cm3": VOL/1000, "nonmanifold": NONMAN,
    "overhang_area_mm2": over, "boat_x_of_X0": -XB, "boat_z_of_Z0": -ZB, "ribs": {k: v[0] for k, v in RIBS.items()},
    "saddles": SADDLES, "seat_gap": SEAT_GAP, "lower_sweep_hits": sweep, "sinks_into_when_lowered_further": rests,
    "fore_aft_shift_hits": {str(k): v for k, v in fa.items()}, "rig_vs_sled_mm3": rigclash,
    "rig_vs_seated_boat_mm3": rigboat, "bulb_to_rig_gap": bulb_gap, "rig_blocked": held,
    "band_path_mm": BAND_PATH, "band_pts_boat": [(EX-XB, y, z-ZB) for y, z in up],
    "keeper_pts_boat": [[(bx-XB, y, z-ZB) for y, z in ((-RAIL_Y, 1.0), (-RAIL_Y, RAIL_H), (-29.0, KZ), (0.0, KZ+1.3),
                                                      (29.0, KZ), (RAIL_Y, RAIL_H), (RAIL_Y, 1.0))] for bx in BAND_X], "band_stretch_33": BAND_PATH/89.0, "rig_bounds": {k: [v[0].tolist(), v[1].tolist()]
                                                                                  for k, v in rb.items()},
}, open(os.path.join(SOUT, "sled.json"), "w"), indent=1)
print("SLED DONE")
