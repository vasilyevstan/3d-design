"""Optional printed DISPLAY mainsail for Margaret (white + black PLA, flat on the bed, one-sided relief).
Same outline as the full paper sail; the head is a slim headboard with a round eye lug that drops over the starboard
masthead pin, tack and clew tie to the boom.  Display only: it weighs ~10x the
paper sail and sits high, so sail on the water with the paper sails.
Markings (sail_marks.py, same as the paper PDF): sail number "MGT 43" on both faces, staggered (starboard higher), each
reading correctly from its own side - port set as a first-layer black inlay in the bed face, starboard set as a one-layer
black relief; a full-thickness black wave insignia near the head; two reef rows (white relief cringle and reef-point patches).
Run: MARGARET_OUT=<v7 build dir> SAIL_OUT=<dir> blender -b --factory-startup -P display_sail.py
Writes Display_sail.stl + Display_sail_ink.stl (assembled boat coordinates, mm), Display_sail-bed.stl +
Display_sail_ink-bed.stl (flat, relief up, with three 0.2 mm mouse ears at head, tack and clew that keep the thin corners
down; snip them off) and display_sail.json."""
import os, sys, json, math, struct, bpy, bmesh
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sail_marks

OUT, SOUT = os.environ["MARGARET_OUT"], os.environ["SAIL_OUT"]
os.makedirs(SOUT, exist_ok=True)
ST = json.load(open(os.path.join(OUT, "stats.json")))
S = ST["sails"]["full"]
L, F = S["luff_mm"], S["foot_mm"]
LUFF_X, TACK_Z = ST["sail"]["luff_x"], ST["sail"]["tack_z"]
MH = ST["masthead"]
TAB_W = 4.5                                     # head tab width
TAB_H = MH["main_eye_z"][1]-0.3-TACK_Z-L        # head tab stops 0.3 under the top of the eye lug (the lug crowns the head)
Y_BED = -0.3                                    # bed (port) face of the sheet: the eye block grows from it to -y
EYE_Y = MH["pin_main"][0]                       # eye hole centre = main pin y (-1.6)
EYE_ROOF = 0.8
T, RELIEF, BATTEN = 0.52, 0.16, 0.32            # 0.2 + 2 x 0.16 layers; relief one / two layers
INK = 0.2                                       # port-face inlay depth = the 0.2 mm first layer
FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
TABLING, SEAM_W, SEAM_STEP, BATTEN_W = 1.2, 0.6, 24.0, 1.4
PLA = 1.24
PAPER_G = 0.5                                   # the paper sail it replaces (already in the 64 g budget)
EAR_R, EAR_T = 5.0, 0.2                         # print-only mouse ears (one first layer)

zl = L*(1-TAB_W/F)
OUTLINE = [(0.0, 0.0), (F, 0.0), (TAB_W, zl), (TAB_W, L+TAB_H), (0.0, L+TAB_H)]   # (u aft along the foot, v up the luff)


HOLES = [((2.2, 3.0), 0.6, "tack"), ((F-4.0, 2.5), 0.6, "clew")]


def inset(poly, d):
    """Miter offset of a CCW polygon by d (inwards)."""
    n = len(poly)
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i+1) % n]
        dx, dy = x1-x0, y1-y0
        k = math.hypot(dx, dy)
        nx, ny = -dy/k, dx/k
        lines.append(((x0+nx*d, y0+ny*d), (dx, dy)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i-1], lines[i]
        den = r[0]*s[1]-r[1]*s[0]
        t = ((q[0]-p[0])*s[1]-(q[1]-p[1])*s[0])/den
        out.append((p[0]+t*r[0], p[1]+t*r[1]))
    return out


def area(poly):
    return 0.5*sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(poly, poly[1:]+poly[:1]))


def to3(u, v, y):
    return (LUFF_X-u, y, TACK_Z+v)


def prism(name, poly, y0, y1):
    """Prism of a (u, v) polygon between the planes y0 and y1 (assembled coordinates)."""
    bm = bmesh.new()
    a = [bm.verts.new(to3(u, v, y0)) for u, v in poly]
    b = [bm.verts.new(to3(u, v, y1)) for u, v in poly]
    n = len(poly)
    for i in range(n):
        bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def boolean(a, b, op):
    m = a.modifiers.new("b", "BOOLEAN"); m.operation = op; m.object = b; m.solver = "EXACT"
    me = bpy.data.meshes.new_from_object(a.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    a.modifiers.remove(m)
    old = a.data; a.data = me; bpy.data.meshes.remove(old)
    bpy.data.objects.remove(b, do_unlink=True)


def strip(p, d, length, w):
    """Rectangle from point p along unit direction d."""
    nx, ny = -d[1], d[0]
    q = (p[0]+d[0]*length, p[1]+d[1]*length)
    return [(p[0]+nx*w/2, p[1]+ny*w/2), (q[0]+nx*w/2, q[1]+ny*w/2), (q[0]-nx*w/2, q[1]-ny*w/2), (p[0]-nx*w/2, p[1]-ny*w/2)]


Y0, Y1 = Y_BED, Y_BED-T                            # +y = port (smooth, bed side); relief on starboard (-y)


def yprism(name, pts, y0, y1):
    """Prism of an (x, z) polygon (assembled coordinates) between the planes y0 and y1."""
    return prism(name, [(LUFF_X-x, z-TACK_Z) for x, z in pts], y0, y1)


def zprism(name, pts, z0, z1):
    """Prism of an (x, y) polygon (assembled coordinates) between the planes z0 and z1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in pts]
    b = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


EX0, EX1 = MH["eye_x"]
MAST_AFT = MH["cap_x"][0]
EYE_Y1 = EYE_Y-MH["eye_r"]*1.3-EYE_ROOF             # roof over the teardrop peak
# rev 28: the 3.3 mm slab is gone. The head is a 1.0 mm triangular headboard (soft top edge) on the tab, a round eye
# lug (0.8 walls round the same teardrop eye, sitting on the mast crown) and a gusset that ramps up from the
# headboard into the lug at ~48 deg (an upward-facing slope when printed port face down: no overhang).
HB_T, HB_SOFT, HB_IN = 1.0, 0.25, 0.06              # headboard thickness, soft top edge, inset from the sheet edges
HB_X0, HB_ZT = LUFF_X-TAB_W+0.3, MH["main_eye_z"][1]-0.3-HB_IN
HB_Z0 = MH["main_eye_z"][0]-5.6                     # the headboard meets the luff 5.6 mm below the cap top
GUS_A, GUS_B, GUS_T = 0.8, 0.75, 2.3                # gusset: 2.3 high at its top-forward corner, falls 0.8/mm aft, 0.75/mm down


def fillet(pts, radii, seg=6):
    """Round each corner of a closed 2D polygon with its own radius (clipped to 45 % of the shorter edge)."""
    out, n = [], len(pts)
    for i in range(n):
        A, P, B = pts[i-1], pts[i], pts[(i+1) % n]
        la, lb = math.dist(A, P), math.dist(B, P)
        u1 = ((A[0]-P[0])/la, (A[1]-P[1])/la); u2 = ((B[0]-P[0])/lb, (B[1]-P[1])/lb)
        th = math.acos(max(-1.0, min(1.0, u1[0]*u2[0]+u1[1]*u2[1])))
        t = min(radii[i]/math.tan(th/2), 0.45*min(la, lb)); rr = t*math.tan(th/2)
        bis = (u1[0]+u2[0], u1[1]+u2[1]); lbis = math.hypot(*bis); bis = (bis[0]/lbis, bis[1]/lbis)
        c = (P[0]+bis[0]*rr/math.sin(th/2), P[1]+bis[1]*rr/math.sin(th/2))
        a1 = math.atan2(P[1]+u1[1]*t-c[1], P[0]+u1[0]*t-c[0]); a2 = math.atan2(P[1]+u2[1]*t-c[1], P[0]+u2[0]*t-c[0])
        da = (a2-a1+math.pi) % (2*math.pi)-math.pi
        out += [(c[0]+rr*math.cos(a1+da*k/seg), c[1]+rr*math.sin(a1+da*k/seg)) for k in range(seg+1)]
    return out


def loft(name, rings):
    """Closed solid through equal-length 3D rings (capped at both ends)."""
    bm = bmesh.new()
    R = [[bm.verts.new(p) for p in r] for r in rings]
    for r0, r1 in zip(R, R[1:]):
        m = len(r0)
        for j in range(m):
            bm.faces.new((r0[j], r0[(j+1) % m], r1[(j+1) % m], r1[j]))
    bm.faces.new(list(reversed(R[0]))); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


HB_OUT = fillet([(LUFF_X-HB_IN, HB_ZT), (HB_X0, HB_ZT), (HB_X0, HB_ZT-1.4), (LUFF_X-HB_IN, HB_Z0)], [0.3, 0.8, 0.5, 0.6])


def lug_outline(d, n=10):
    """Hull of the eye wall circle and the teardrop-peak circle, offset inwards by d, flat on the bed face y = Y0
    forward of the luff; over the sheet it stops 0.1 above the bed (inside the sheet: no coplanar faces)."""
    xc, R, r = MH["pin_xc"], MH["eye_r"]+MH["eye_wall"]-d, 0.7-d
    yc2 = EYE_Y-MH["eye_r"]*math.sqrt(2)
    phi = math.degrees(math.acos((R-r)/(EYE_Y-yc2)))
    th0 = 180-math.degrees(math.asin((Y0-0.1-EYE_Y)/R))   # wall circle at y = Y0-0.1 (aft side, inside the sheet)
    th1 = math.degrees(math.asin((Y0-EYE_Y)/R))           # wall circle on the bed face (forward side)
    arc = lambda cy, rad, a0, a1, m: [(xc+rad*math.cos(math.radians(a0+(a1-a0)*k/m)), cy+rad*math.sin(math.radians(a0+(a1-a0)*k/m))) for k in range(m+1)]
    return (arc(EYE_Y, R, th0, 270-phi, n)+arc(yc2, r, 270-phi, 270+phi, n)+arc(EYE_Y, R, 270+phi-360, th1, n)
            + [(LUFF_X+0.1, Y0), (LUFF_X+0.1, Y0-0.1)])
sail = prism("Display_sail", OUTLINE, Y0, Y1)
e = 0.05
# relief layer 1: tabling round every edge, cross-cut seams, corner patches
inner = inset(OUTLINE, TABLING)
edge = inset(OUTLINE, 0.03)                         # relief stops 0.03 mm inside the edge (no coplanar side faces)
r1 = prism("tabling", edge, Y1+e, Y1-RELIEF)
boolean(r1, prism("tab_in", inner, Y1+2*e, Y1-RELIEF-e), "DIFFERENCE")
C, P = OUTLINE[1], OUTLINE[2]
ll = math.dist(C, P)
dl = ((P[0]-C[0])/ll, (P[1]-C[1])/ll)              # up the leech
di = (-dl[1], dl[0])                                # perpendicular, into the sail (towards the luff)
if di[0] > 0:
    di = (-di[0], -di[1])
parts = []
s = SEAM_STEP*0.75
while s < ll-12.0:
    q = (C[0]+dl[0]*s, C[1]+dl[1]*s)
    parts.append(strip((q[0]-di[0]*2, q[1]-di[1]*2), di, 120.0, SEAM_W))
    s += SEAM_STEP
seams = None
for k, poly in enumerate(parts):
    ob = prism("seam%d" % k, poly, Y1+e, Y1-RELIEF)
    if seams is None:
        seams = ob
    else:
        boolean(seams, ob, "UNION")
boolean(seams, prism("clip", inset(OUTLINE, TABLING-0.15), Y1+2*e, Y1-RELIEF-e), "INTERSECT")
boolean(r1, seams, "UNION")
patches = [[(0.0, 0.0), (13.0, 0.0), (0.0, 13.0)],
           [(F, 0.0), (F-13.0, 0.0), (F+dl[0]*13.0, dl[1]*13.0)],
           [(0.0, L+TAB_H), (TAB_W, L+TAB_H), (TAB_W, zl-2.0), (0.0, L-14.0)]]
edge2 = inset(OUTLINE, 0.08)                        # patches/battens end inside the tabling band


def clipped(name, poly, y0, y1):
    ob = prism(name, poly, y0, y1)
    boolean(ob, prism("c", edge2, y0+e, y1-e), "INTERSECT")
    return ob


for k, poly in enumerate(patches):
    if area(poly) < 0:
        poly = poly[::-1]
    boolean(r1, clipped("patch%d" % k, poly, Y1+e, Y1-RELIEF), "UNION")
MK = sail_marks.layout(L, F)
# reef rows: cringle patches at luff and leech, reef-point patches between them (white relief layer 1)
reef = None
for r in MK["reefs"]:
    pieces = [clipped("cringle", sail_marks.circle(r["luff"], r["patch_r"], 40), Y1+e, Y1-RELIEF),
              clipped("cringle", sail_marks.circle(r["leech"], r["patch_r"], 40), Y1+e, Y1-RELIEF)]
    pieces += [prism("reefpt", sail_marks.circle(p, r["point_r"], 16), Y1+e, Y1-RELIEF) for p in r["points"]]
    for ob in pieces:
        if reef is None:
            reef = ob
        else:
            boolean(reef, ob, "UNION")
boolean(r1, reef, "UNION")
# relief layer 2: four batten pockets square to the leech, between the seams
battens = []
for k, f in enumerate((0.2, 0.4, 0.6, 0.8)):
    q = (C[0]+dl[0]*ll*f, C[1]+dl[1]*ll*f)
    chord = q[0]
    blen = min(18.0, 0.32*chord) if k < 3 else min(12.0, 0.45*chord)
    battens.append((q, blen))
    ob = clipped("batten%d" % k, strip((q[0]-di[0]*0.5, q[1]-di[1]*0.5), di, blen, BATTEN_W), Y1+e, Y1-BATTEN)
    boolean(r1, ob, "UNION")
# ---- black markings ----
FONT = bpy.data.fonts.load(FONT_PATH)


def glyph_bm(s):
    """Extruded Arial Bold text as a bmesh: x along the line (advance-centred), y up from the baseline, z -0.5..0.5."""
    cu = bpy.data.curves.new("txt", "FONT"); cu.body = s; cu.font = FONT; cu.size = 1.0
    cu.align_x = "CENTER"; cu.extrude = 0.5; cu.resolution_u = 10
    ob = bpy.data.objects.new("txt", cu); bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob, do_unlink=True); bpy.data.curves.remove(cu)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    return bm


_h = glyph_bm("H")
H_BASE, H_CAP = min(v.co.y for v in _h.verts), max(v.co.y for v in _h.verts)-min(v.co.y for v in _h.verts)
Z_LO, Z_HI = min(v.co.z for v in _h.verts), max(v.co.z for v in _h.verts)
_h.free()


def text_obj(name, s, uc, vb, cap, mirror, y0, y1):
    """Text line between the planes y0, y1; reads +u (port view) or -u when mirror (starboard view)."""
    bm = glyph_bm(s)
    sc = cap/H_CAP
    for vt in bm.verts:
        x, y, z = vt.co
        u = uc-x*sc if mirror else uc+x*sc
        vt.co = Vector(to3(u, vb+(y-H_BASE)*sc, y0+(z-Z_LO)/(Z_HI-Z_LO)*(y1-y0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def number_set(n, y0, y1, tag):
    obs = [text_obj("%s%d" % (tag, i), s, n["uc"], vb, n["cap"], n["mirror"], y0, y1) for i, (s, vb) in enumerate(n["lines"])]
    for ob in obs[1:]:
        boolean(obs[0], ob, "UNION")
    return obs[0]


def merged(name, obs):
    bm = bmesh.new()
    for ob in obs:
        bm.from_mesh(ob.data)
        bpy.data.objects.remove(ob, do_unlink=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


NP, NS = (next(n for n in MK["numbers"] if n["face"] == f) for f in ("port", "starboard"))
BANDS = [b[::-1] if area(b) < 0 else b for b in MK["insignia"]["bands"]]
NUM_PATCH = 0.6                                     # seams/relief stop this far short of each starboard number line


def line_patch(n, m, y0, y1):
    """Rounded rectangle round each line of a number set (the number reads as a sticker panel over the seams)."""
    patch = None
    for i, (s, vb) in enumerate(n["lines"]):
        t = text_obj("np%d" % i, s, n["uc"], vb, n["cap"], n["mirror"], y0, y1)
        us = [LUFF_X-v.co.x for v in t.data.vertices]
        vs = [v.co.z-TACK_Z for v in t.data.vertices]
        bpy.data.objects.remove(t, do_unlink=True)
        u0, u1, v0, v1 = min(us)-m, max(us)+m, min(vs)-m, max(vs)+m
        poly = []
        for cu, cv, a0 in ((u1-m, v0+m, -90), (u1-m, v1-m, 0), (u0+m, v1-m, 90), (u0+m, v0+m, 180)):
            poly += [(cu+m*math.cos(math.radians(a0+90*k/8)), cv+m*math.sin(math.radians(a0+90*k/8))) for k in range(9)]
        ob = prism("np%d" % i, poly, y0, y1)
        if patch is None:
            patch = ob
        else:
            boolean(patch, ob, "UNION")
    return patch


# starboard number replaces the white relief under and round it (a sticker over the seams), then the relief joins
boolean(r1, line_patch(NS, NUM_PATCH, Y1+2*e, Y1-BATTEN-e), "DIFFERENCE")
boolean(r1, number_set(NS, Y1+2*e, Y1-RELIEF-e, "cut_s"), "DIFFERENCE")
boolean(sail, r1, "UNION")
# head (rev 28): headboard plate with a soft top edge, gusset ramp, round eye lug
plate = loft("headboard", [[(x, Y0-0.2, z) for x, z in HB_OUT], [(x, Y0-HB_T+HB_SOFT, z) for x, z in HB_OUT],
                           [(x, Y0-HB_T, z) for x, z in inset(HB_OUT, HB_SOFT)]])
gus = yprism("gusset", inset(HB_OUT, 0.35), Y0-0.6, EYE_Y1)
_xr, _zr = LUFF_X-HB_IN-0.35, HB_ZT-0.35
_t = lambda x, z: GUS_T+GUS_A*(x-_xr)+GUS_B*(z-_zr)
_bm = bmesh.new()
for _x in (HB_X0-2.0, LUFF_X+3.0):
    for _z in (HB_Z0-2.0, HB_ZT+2.0):
        _bm.verts.new((_x, Y0-_t(_x, _z), _z)); _bm.verts.new((_x, Y0-12.0, _z))
bmesh.ops.convex_hull(_bm, input=list(_bm.verts))
bmesh.ops.recalc_face_normals(_bm, faces=_bm.faces)
_me = bpy.data.meshes.new("gus_cut"); _bm.to_mesh(_me); _bm.free()
_cut = bpy.data.objects.new("gus_cut", _me); bpy.context.scene.collection.objects.link(_cut)
boolean(gus, _cut, "DIFFERENCE")
_z0, _z1 = MH["main_eye_z"]
lug = loft("eye_lug", [[(x, y, _z0) for x, y in lug_outline(0.0)], [(x, y, _z1-0.2) for x, y in lug_outline(0.0)],
                       [(x, y, _z1) for x, y in lug_outline(0.2)]])
for _ob in (plate, gus, lug):
    boolean(sail, _ob, "UNION")
# insignia: black right through the cloth (and any relief over it); port number: black first layer of the bed face
boolean(sail, merged("cut_i", [prism("band", b, Y0+0.1, Y1-BATTEN-0.1) for b in BANDS]), "DIFFERENCE")
boolean(sail, number_set(NP, Y0+0.1, Y0-INK, "cut_p"), "DIFFERENCE")
ink = merged("Display_sail_ink", [number_set(NP, Y0, Y0-INK, "port"), number_set(NS, Y1, Y1-RELIEF, "stbd")]
             + [prism("band", b, Y0, Y1) for b in BANDS])
tst_a = sail.copy(); tst_a.data = sail.data.copy(); bpy.context.scene.collection.objects.link(tst_a)
tst_b = ink.copy(); tst_b.data = ink.data.copy(); bpy.context.scene.collection.objects.link(tst_b)
boolean(tst_a, tst_b, "INTERSECT")
_bm = bmesh.new(); _bm.from_mesh(tst_a.data); OVERLAP = _bm.calc_volume(signed=False); _bm.free()
bpy.data.objects.remove(tst_a, do_unlink=True)
EARS = [(0.0, 0.0), (F, 0.0), (TAB_W/2, L+TAB_H)]
pr = sail.copy(); pr.data = sail.data.copy(); pr.name = "Display_sail_print"
bpy.context.scene.collection.objects.link(pr)
for k, (u, v) in enumerate(EARS):
    disc = [(u+EAR_R*math.cos(a*math.tau/48), v+EAR_R*math.sin(a*math.tau/48)) for a in range(48)]
    boolean(pr, prism("ear%d" % k, disc, Y0, Y0-EAR_T), "UNION")
# tie holes through everything (and through the ears)
for ob in (sail, pr):
    for (u, v), rad, _ in HOLES:
        poly = [(u+rad*math.cos((a+0.5)*math.tau/24), v+rad*math.sin((a+0.5)*math.tau/24)) for a in range(24)]
        boolean(ob, prism("hole", poly, Y0+1.0, Y1-1.0), "DIFFERENCE")
    # pin eye: vertical hole, teardrop peak towards -y (the top when printed port face down)
    r_e, xc = MH["eye_r"], MH["pin_xc"]
    eye = [(xc+r_e*math.cos(math.radians(a)), EYE_Y+r_e*math.sin(math.radians(a))) for a in range(-45, 226, 9)] + [(xc, EYE_Y-r_e*math.sqrt(2))]
    boolean(ob, zprism("eye", eye, MH["main_eye_z"][0]-1.0, MH["main_eye_z"][1]+1.0), "DIFFERENCE")


def mesh_tris(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    nm = sum(1 for ed in bm.edges if not ed.is_manifold)
    for ed in bm.edges:
        if not ed.is_manifold:
            print("NM", ob.name, [tuple(round(c, 3) for c in v.co) for v in ed.verts], len(ed.link_faces))
    vl = bm.calc_volume(signed=False)
    ts = [tuple(v.co.copy() for v in f.verts) for f in bm.faces]
    bm.free()
    return nm, vl, ts


CLASH = {}
for nm in ("Mast", "Furler", "Shrouds"):
    bpy.ops.wm.stl_import(filepath=os.path.join(OUT, nm+".stl"))
    other = bpy.context.selected_objects[0]
    tst = sail.copy(); tst.data = sail.data.copy(); bpy.context.scene.collection.objects.link(tst)
    boolean(tst, other, "INTERSECT")
    _bm = bmesh.new(); _bm.from_mesh(tst.data); CLASH[nm] = round(_bm.calc_volume(signed=False), 4); _bm.free()
    bpy.data.objects.remove(tst, do_unlink=True)
nonman, vol, tris = mesh_tris(sail)
nm_print, vol_print, tris_print = mesh_tris(pr)
nm_ink, vol_ink, tris_ink = mesh_tris(ink)
nonman += nm_print+nm_ink
cvol, cmom = 0.0, Vector()
for a, b, c in tris+tris_ink:
    v6 = a.dot(b.cross(c)); cvol += v6; cmom += v6*(a+b+c)/4.0
cg = cmom/cvol


def write_stl(path, ts, tf):
    with open(path, "wb") as f:
        f.write(bytes(80)+struct.pack("<I", len(ts)))
        for t in ts:
            a, b, c = [tf(p) for p in t]
            n = (b-a).cross(c-a)
            n = n.normalized() if n.length > 0 else n
            f.write(struct.pack("<12fH", *n, *a, *b, *c, 0))


write_stl(os.path.join(SOUT, "Display_sail.stl"), tris, lambda p: p)
write_stl(os.path.join(SOUT, "Display_sail_ink.stl"), tris_ink, lambda p: p)
rot = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))     # port face down on the bed, relief up
pts = [rot @ v for t in tris_print for v in t]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
off = Vector((128-(lo.x+hi.x)/2, 128-(lo.y+hi.y)/2, -lo.z))
write_stl(os.path.join(SOUT, "Display_sail-bed.stl"), tris_print, lambda p: rot @ p+off)
write_stl(os.path.join(SOUT, "Display_sail_ink-bed.stl"), tris_ink, lambda p: rot @ p+off)
ink_lo = min((rot @ v).z+off.z for t in tris_ink for v in t)


def mark(n):
    return {"face": n["face"], "reads": "mirrored in the port view" if n["mirror"] else "normally from port",
            "text": [s for s, _ in n["lines"]], "cap_mm": round(n["cap"], 2),
            "u_mm": [round(x, 1) for x in n["u_range"]], "v_mm": [round(x, 1) for x in n["v_range"]]}


rep = {"nonmanifold_edges": nonman, "volume_cm3": round((vol+vol_ink)/1000, 3), "mass_g": round((vol+vol_ink)/1000*PLA, 2),
       "white_volume_cm3": round(vol/1000, 3), "ink_volume_cm3": round(vol_ink/1000, 4),
       "ink_mass_g": round(vol_ink/1000*PLA, 3), "white_ink_overlap_mm3": round(OVERLAP, 4),
       "replaces_paper_g": PAPER_G, "centroid": [round(v, 2) for v in cg], "area_cm2": round(area(OUTLINE)/100, 2),
       "luff_mm": round(L, 2), "foot_mm": round(F, 2), "thickness_mm": T, "relief_mm": RELIEF, "batten_relief_mm": BATTEN,
       "relief_face": "starboard", "seams": len(parts), "seam_free_margin_round_starboard_number_mm": NUM_PATCH, "battens": [round(b, 1) for _, b in battens],
       "markings": {"font": os.path.basename(FONT_PATH), "code": MK["code"], "number": MK["number"],
                    "port": dict(mark(NP), layer="black inlay, first 0.2 mm layer of the bed face"),
                    "starboard": dict(mark(NS), layer="black relief, one 0.16 mm layer on the relief face"),
                    "insignia": {"type": "two symmetric waves, black through the full thickness",
                                 "u_mm": round(MK["insignia"]["uc"], 1), "v_mm": round(MK["insignia"]["vc"], 1),
                                 "w_mm": round(MK["insignia"]["w"], 2), "h_mm": round(MK["insignia"]["h"], 2)},
                    "reefs": [{"v_mm": round(r["v"], 1), "points": len(r["points"]), "patch_r_mm": r["patch_r"]}
                              for r in MK["reefs"]],
                    "ink_on_bed": abs(ink_lo) < 1e-3},
       "clash_mm3": CLASH,
       "head_eye": {"pin_xc": round(MH["pin_xc"], 3), "y": EYE_Y, "z": MH["main_eye_z"], "d_mm": 2*MH["eye_r"],
                    "lug_y": [Y0, round(EYE_Y1, 3)], "lug_wall_mm": MH["eye_wall"],
                    "headboard": {"t_mm": HB_T, "x0": round(HB_X0, 3), "luff_z0": HB_Z0, "soft_edge_mm": HB_SOFT},
                    "gusset": {"max_t_mm": GUS_T, "slope_per_mm": {"aft": GUS_A, "down": GUS_B}}},
       "holes": [{"name": n, "u": round(u, 2), "v": round(v, 2), "d": 2*r} for (u, v), r, n in HOLES],
       "bed_size_mm": [round(hi[i]-lo[i], 2) for i in range(3)],
       "mouse_ears": {"d_mm": 2*EAR_R, "t_mm": EAR_T, "at": ["tack", "clew", "head"], "print_only": True,
                      "mass_g": round((vol_print-vol)/1000*PLA, 2)}}
json.dump(rep, open(os.path.join(SOUT, "display_sail.json"), "w"), indent=1)
print("DISPLAY SAIL", json.dumps(rep))
if max(CLASH.values()) > 1e-3:
    raise RuntimeError("display sail clashes with the rig: %s" % CLASH)
if nonman:
    raise RuntimeError("display sail non-manifold")
if OVERLAP > 1e-3 or vol_ink < 10.0:
    raise RuntimeError("black markings: overlap %.4f mm3, volume %.2f mm3" % (OVERLAP, vol_ink))
