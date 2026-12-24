"""N10 A0: x1.25 N9 body, split at X 263.584, gable key (receiver fore, male aft).  Body frame mm (X aft, Y stbd, Z up).
usage: a0_build.py OUT [--male-rot180] [--key20 ZC] [--key-w W] [--stub X0]
  --male-rot180 : J-SEAM control, male rolled 180 deg about its own X axis (centroid of the key section)
  --key20 ZC    : J-STOCK control, 20x20 square receiver centred at Z ZC instead of the gable
  --stub X0     : fore part truncated at X0 (controls only; same placement/rotation as the full fore part)
"""
import os, sys, json, hashlib, numpy as np, trimesh, manifold3d as M, shapely
from shapely.geometry import Polygon, box
from shapely import affinity
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import air3mf
R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
A = sys.argv[2:]
ROT180 = "--male-rot180" in A
K20 = float(A[A.index("--key20")+1]) if "--key20" in A else None
KW = float(A[A.index("--key-w")+1]) if "--key-w" in A else 18.0
STUB = float(A[A.index("--stub")+1]) if "--stub" in A else None
XC = 263.584; ENG = 12.0; TIP = 0.30; CL = 0.15; LEAD = 0.50; GR = 0.6; ZG = 31.0
c45 = np.sqrt(.5); RB = np.array([[c45, c45, 0], [-c45, c45, 0], [0, 0, 1.]])   # body->bed rows: bed = body @ RB  (inverse of N9 RZ.T)

def key_poly(w=KW):
    h = w/2
    return Polygon([(-h, 25.0), (h-3.0, 25.0), (h, 28.0), (h, 34.0), (0.0, 34.0+h), (-h, 34.0)])   # (y,z); chamfer lower stbd (+Y)
KEY = key_poly()
POCKET = KEY.buffer(CL, join_style="mitre", mitre_limit=10) if K20 is None else box(-10-CL, K20-10-CL, 10+CL, K20+10+CL)
FLOOR = 25.0-0.14   # deviation D1: pocket floor CAD clearance 0.14 (not 0.15) so the fore layer at mid 24.855 is kept -> deposited floor 0.135 (0.15 gives 0.255 > 0.22 on the 0.12 layer grid)
if K20 is None and "--floor015" not in A: POCKET = POCKET.intersection(box(-50, FLOOR, 50, 100))
def prism(poly, x0, x1):
    yz = np.array(poly.exterior.coords[:-1])
    pts = np.vstack([np.c_[np.full(len(yz), x), yz] for x in (x0, x1)])
    return M.Manifold.hull_points(pts.astype(np.float64))
def to_man(tri):
    m = trimesh.Trimesh(tri.reshape(-1, 3), np.arange(len(tri)*3).reshape(-1, 3)); m.merge_vertices(digits_vertex=5)
    return M.Manifold(M.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32))), m
def tri_of(man):
    mm = man.to_mesh(); v = np.asarray(mm.vert_properties)[:, :3].astype(np.float64); return v[np.asarray(mm.tri_verts)]

D = np.load(R/"n11/air/air-prep/work/n9x125.npz")
names = {1: "white", 2: "charcoal", 3: "alloy", 4: "red"}
fore, aft = {}, {}
# --- male (aft) and receiver (fore)
cen = np.array(KEY.centroid.coords[0])
male_poly = KEY if not ROT180 else affinity.rotate(KEY, 180, origin=tuple(cen))
inset = male_poly.buffer(-LEAD, join_style="mitre", mitre_limit=10)
male = M.Manifold.hull_points(np.vstack([np.c_[np.full(len(inset.exterior.coords)-1, XC-ENG), np.array(inset.exterior.coords[:-1])],
                                        np.c_[np.full(len(male_poly.exterior.coords)-1, XC-ENG+LEAD), np.array(male_poly.exterior.coords[:-1])],
                                        np.c_[np.full(len(male_poly.exterior.coords)-1, XC+0.5), np.array(male_poly.exterior.coords[:-1])]]))
# glue grooves 0.6x0.6 along both vertical sides (centred Z 31.0 on the 28-34 flat), X from tip to the shoulder
for s in (-1, 1):
    y0 = s*KW/2
    g = M.Manifold.cube([ENG+0.2, GR+0.05, GR]).translate([XC-ENG-0.1, (y0-s*GR) if s > 0 else (y0-0.05), ZG-GR/2])
    if ROT180: g = g.rotate([180, 0, 0]).translate([0, 2*cen[0], 2*cen[1]])   # roll about X through (0, cen_z)
    male = male-g
pocket = prism(POCKET, XC-ENG-TIP, XC+0.2)
# ---- B2 crush ribs (receiver): half-round base 0.40 along X over the engagement, 1.0 entry ramp at the mouth
def argf(k, d): return float(A[A.index(k)+1]) if k in A else d
RIBS = "--ribs" in A
RH = dict(floor=argf("--rh-floor", .20), side=argf("--rh-side", .20), roof=argf("--rh-roof", .20))
RW = dict(floor=.40, side=argf("--rw-side", .40), roof=.40)
RZS = (28.6, 32.0)   # deviation: ruled Z 27.0 lies on the starboard chamfer face (Z 25-28); both sides use 28.6 to keep the pair opposed
def rib_specs():
    pc = np.array(POCKET.exterior.coords)
    out = [("floor", (y, FLOOR), (0., 1.)) for y in (-5.0, 5.0)]
    ys = (KW/2+CL)
    for z in RZS: out += [("side", (-ys, z), (1., 0.)), ("side", (ys, z), (-1., 0.))]
    # roof faces: midpoint of the offset roof edges (h,34)-(0,34+h) offset by CL along the outward normal
    h = KW/2; c = CL*np.sqrt(2)/2
    for sg in (-1, 1):
        mid = np.array([sg*h/2, 34.0+h/2])+np.array([sg*c, c]); out.append(("roof", tuple(mid), (-sg*np.sqrt(.5), -np.sqrt(.5))))
    return out
def rib_solid(kind, base, n):
    base = np.array(base); n = np.array(n); t = np.array([-n[1], n[0]]); w = RW[kind]/2; hgt = RH[kind]
    a = np.linspace(0, np.pi, 17)
    sec = np.array([base+t*w*np.cos(q)+n*hgt*np.sin(q) for q in a])          # half-ellipse into the pocket
    sec = np.vstack([sec, base-n*0.05])                                       # root embedded 0.05 into the wall
    flat = np.array([base+t*w*np.cos(q)+n*0.001*np.sin(q) for q in a]); flat = np.vstack([flat, base-n*0.05])
    x0, x1 = XC-ENG-TIP-0.05, XC
    body = M.Manifold.hull_points(np.vstack([np.c_[np.full(len(sec), x), sec] for x in (x0, x1-1.0)]))
    ramp = M.Manifold.hull_points(np.vstack([np.c_[np.full(len(sec), x1-1.0), sec], np.c_[np.full(len(flat), x1), flat]]))
    return body+ramp
RIBSPEC = []
if RIBS:
    for kind, base, n in rib_specs():
        RIBSPEC.append(dict(kind=kind, base=list(base), normal=list(n), h=RH[kind], w=RW[kind]))
        pocket = pocket-rib_solid(kind, base, n)
info = {}
for k in (1, 2, 3, 4):
    t = D["Fuselage-%d" % k]
    m = trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t)*3).reshape(-1, 3)); m.merge_vertices(digits_vertex=5)
    fs, as_ = [], []
    for comp in m.split(only_watertight=False):
        lo, hi = comp.bounds[:, 0]
        if hi <= XC: fs.append(comp.triangles)
        elif lo >= XC: as_.append(comp.triangles)
        else:
            assert k == 1, ("only the white shell may cross the cut", k, lo, hi)
            man, _ = to_man(comp.triangles); assert man.status() == M.Error.NoError
            f_, a_ = man.split_by_plane([1, 0, 0], XC)        # returns (above, below) = (aft, fore)
            if f_.bounding_box()[0] < a_.bounding_box()[0]: f_, a_ = a_, f_
            assert a_.bounding_box()[3] <= XC+1e-3 and f_.bounding_box()[0] >= XC-1e-3, (a_.bounding_box(), f_.bounding_box())
            fm = a_-pocket; am = f_+male
            if "--stand-tilt" in A:      # A2: stand socket axis re-cut (N9 15.0 -> ruled +10.0 stand pitch)
                import stand10
                vv = tri_of(fm).reshape(-1, 3); w = (vv[:, 0] > 158) & (vv[:, 0] < 188) & (np.abs(vv[:, 1]) < 8) & (vv[:, 2] < 26)
                fm, sinfo = stand10.recut(fm, argf("--stand-tilt", 10.0), M.Manifold.hull_points(vv[w]))
                info["stand_socket"] = dict(sinfo, tilt=argf("--stand-tilt", 10.0))
            if STUB is not None: fm = fm.trim_by_plane([1, 0, 0], STUB)
            info["white_fore_vol"] = fm.volume(); info["white_aft_vol"] = am.volume()
            info["pocket_removed"] = a_.volume()-fm.volume() if STUB is None else None
            info["male_added"] = am.volume()-f_.volume()
            info["fore_genus"] = fm.genus(); info["aft_genus"] = am.genus()
            fs.append(tri_of(fm)); as_.append(tri_of(am))
    F_ = np.concatenate(fs) if fs else np.zeros((0, 3, 3)); A_ = np.concatenate(as_) if as_ else np.zeros((0, 3, 3))
    if STUB is not None and len(F_): F_ = F_[F_[:, :, 0].min(1) >= STUB-1e-6] if k != 1 else F_
    fore[k], aft[k] = F_, A_
if "--chamfer" in A and STUB is None:   # B6 D1: socket key chamfer leg (N9 x1.25 0.573 -> ruled 0.88) on N, BR, BL
    import chamfer
    fv, cinfo = chamfer.apply({k: fore[k] for k in (1, 2, 3, 4)}, ("N", "BR", "BL"), argf("--chamfer", 0.88))
    for k in (1, 2, 3, 4): fore[k] = fv[k]
    info["chamfer"] = cinfo
if "--nlg-dx" in A and STUB is None:   # B8 §1: NLG socket axis +dx (25.431 -> 27.490), nose-bay aft wall to X --bay-wall
    import nlg_move
    fv, ninfo, NEWVOID = nlg_move.apply({k: fore[k] for k in (1, 2, 3, 4) if len(fore[k])}, argf("--nlg-dx", 2.059), argf("--bay-wall", 29.20))
    for k in fv: fore[k] = fv[k]
    info["nlg_move"] = ninfo
    trimesh.Trimesh(tri_of(NEWVOID).reshape(-1, 3), np.arange(len(tri_of(NEWVOID))*3).reshape(-1, 3)).export(OUT/"socket-N-void.stl")
if "--tail" in A and STUB is None:   # N11 section 2: tail detail T1-T7 on aft[1..4] (tail_detail.py; item-modular; off = N10 byte-identical)
    import tail_detail as TD
    _it = A[A.index("--tail-items")+1].split(",") if "--tail-items" in A else TD.ITEMS_P1A
    _op = {"bore": argf("--tail-bore", TD.R_BORE), "m5_x": argf("--m5-x", TD.M5_X)}
    if "--m5-vert" in A: _op["m5_ramp"] = "vert"   # G-APU-OPEN control: vertical aft wall
    if "--m5-roof" in A: _op["m5_roof"] = argf("--m5-roof", 50.0)   # deviation: the print-ceiling (upper) wall ramped (P1A prints body Z up)
    if "--m5-port" in A: TD.M5_PORT = int(A[A.index("--m5-port")+1])   # N11 lead fixes F1: 0 = port opening withdrawn (run10)
    if "--m5-port-big" in A: TD.M5_SPEC[-1] = ("port cooling-air inlet", 3.00, 1.60)   # N11 addendum M5 fallback (1): port G-VIS 1.966 < 2.0 at tail-ams -> 3.0 x 1.6 once
    if "--t7-alloyfloor" in A: _op["t7_mode"] = "alloyfloor"   # ruling section 6 T7 fallback (2)
    AFT_PRE = {k: aft[k] for k in (1, 2, 3, 4)}   # bed placement pinned to the N10 (pre-tail) aft so untouched faces keep their bed coordinates
    av = TD.apply_p1a({k: aft[k] for k in (1, 2, 3, 4)}, _it, _op)
    for k in av: aft[k] = av[k]
    info["tail_detail"] = TD.INFO
    json.dump(TD.LINES, open(OUT/"tail-lines-p1a.json", "w"), indent=0)
# pocket/male must not touch any non-white volume
for k in (2, 3, 4):
    for nm, part in (("fore", fore[k]), ("aft", aft[k])):
        if len(part) == 0: continue
        v = part.reshape(-1, 3)
        sel = (v[:, 0] > XC-ENG-TIP-0.5) & (v[:, 0] < XC+0.5)
        if sel.any():
            d = shapely.distance(POCKET.buffer(0.0), shapely.points(v[sel][:, 1:]))
            info["min_dist_%s_%s_to_key" % (names[k], nm)] = float(d.min())
# blockers (N9 body boxes x1.25): BR/BL/N in fore, APU in aft
BLK = {"Blocker-BR": ((146.9, 9.228, 7.256), (148.9, 11.828, 12.256)), "Blocker-BL": ((146.9, -11.828, 7.256), (148.9, -9.228, 12.256)),
       "Blocker-N": ((19.356+(argf("--nlg-dx", 0)/1.25), -1.3, 14.9), (21.356+(argf("--nlg-dx", 0)/1.25), 1.3, 19.926)), "Blocker-APU": ((281.20, -1.50, 31.30), (282.70, 1.50, 34.60))}
def boxtri(lo, hi):
    return trimesh.creation.box(bounds=np.array([lo, hi])*1.25).triangles
def place(parts):
    allv = np.concatenate([p.reshape(-1, 3) for p in parts.values() if len(p)])@RB
    off = np.array([128.0, 128.0, 0.0])-np.r_[(allv[:, :2].min(0)+allv[:, :2].max(0))/2, allv[:, 2].min()]
    return off, allv
out = {}
if "--tail-blocker" in A:   # N11 SUP 0: block the new tree support to the T2/T3 groove ceilings and T2 notch (N10 had 0 support above body Z 44)
    BLK["Blocker-TAIL"] = ((200.0, -20.0, 35.6), (292.0, 20.0, 100.0))
    BLK["Blocker-SHROUD"] = ((280.24, -1.6, 28.0), (283.2, 1.6, 33.0))   # under the T7 shroud (body X 350.3-354, |Y| 2, Z 35-41.25): N10 Blocker-APU practice extended to the new shroud underside
for side, parts, blk in (("fore", fore, ("Blocker-BR", "Blocker-BL", "Blocker-N")), ("aft", aft, ("Blocker-APU",) + (("Blocker-TAIL", "Blocker-SHROUD") if "--tail-blocker" in A else ()))):
    off, allv = place(parts)
    if side == "aft" and "--tail" in A and STUB is None:
        off = place(AFT_PRE)[0]
    bed = allv+off
    margin = float(min(bed[:, 0].min(), bed[:, 1].min(), 256-bed[:, 0].max(), 256-bed[:, 1].max()))
    objparts = []
    for k in (1, 2, 3, 4):
        if not len(parts[k]): continue
        trimesh.Trimesh(parts[k].reshape(-1, 3), np.arange(len(parts[k])*3).reshape(-1, 3)).export(OUT/("%s-body-%d.stl" % (side, k)))
        objparts.append(dict(name="%s-%s" % (side, names[k]), tri=parts[k]@RB+off, extruder=k))
    if side == "fore" and RIBS:   # B2: the ribs' small undersides must not grow support inside the receiver (gate: 0 support in the receiver)
        objparts.append(dict(name="Blocker-Receiver", tri=trimesh.creation.box(bounds=np.array([[XC-ENG-TIP-0.1, -9.3, FLOOR+0.01], [XC+0.2, 9.3, 43.3]])).triangles@RB+off, extruder=1, subtype="support_blocker"))
    if side == "fore" and "--ncg-mod" in A:   # A2 N-CG means 1: 100 % sparse infill modifier, fore body X 6-100 (interior only: density only)
        nx1 = argf("--ncg-x1", 100.0); nd = int(argf("--ncg-dens", 100))   # defaults = A2 ruled X 6-100 at 100 %
        ntri = trimesh.load(A[A.index("--ncg-mesh")+1]).triangles if "--ncg-mesh" in A else trimesh.creation.box(bounds=np.array([[6.0, -40.0, 0.0], [nx1, 40.0, 70.0]])).triangles   # B5: inset modifier mesh (body frame)
        objparts.append(dict(name="NCG-ballast-X6-%g%s" % (nx1, "-inset" if "--ncg-mesh" in A else ""), tri=ntri@RB+off,
                             extruder=None, subtype="modifier_part", settings={"sparse_infill_density": "%d%%" % nd}))   # B4 fix: no extruder key, so the modifier does not repaint colour volumes
    if side == "fore" and os.environ.get("NSOCK_SOLID"):   # B12: 100 % infill collar over the new bay ceiling around the N socket (interior density only)
        zr = [float(v) for v in os.environ["NSOCK_SOLID"].split(",")]   # r, z0, z1
        cyl = trimesh.creation.cylinder(radius=zr[0], segment=[[27.49, 0, zr[1]], [27.49+0.0314*(zr[2]-zr[1]), 0, zr[2]]], sections=48)
        objparts.append(dict(name="NSOCK-solid-collar", tri=cyl.triangles@RB+off, extruder=None, subtype="modifier_part", settings={"sparse_infill_density": "100%"}))
    if side == "fore" and os.environ.get("NBAY_FILL"):   # B13 C07: support blocker over the N socket + the leg envelope above the closure top
        import nlg_move as _nm
        BLKN = (_nm.LAST_ENV + NEWVOID) ^ M.Manifold.cube([12.0, 12.0, 12.0]).translate([21.0, -6.0, 13.3])
        if os.environ.get("NBAY_BLKBOX"):   # b15 deviation: f121 tree support grew from the fore bay roof X 24.0-24.7 into ENV (9.78 mm3); block the whole hidden bay box
            bx = [float(v) for v in os.environ["NBAY_BLKBOX"].split(",")]   # x0,x1,ymax,z0,z1
            BLKN = BLKN + M.Manifold.cube([bx[1]-bx[0], 2*bx[2], bx[4]-bx[3]]).translate([bx[0], -bx[2], bx[3]])
            if os.environ.get("NBAY_BLK_ONLYBOX"):   # b15 C07 fallback 1: block only the box (socket void column above the land); the leg path below may carry support
                BLKN = M.Manifold.cube([bx[1]-bx[0], 2*bx[2], bx[4]-bx[3]]).translate([bx[0], -bx[2], bx[3]])
            if os.environ.get("NBAY_BLKBOX2"):   # f136 (B14d G-NBAY-SUP(a)): also block the forward insertion channel column (bridged roof needs no support)
                b2 = [float(v) for v in os.environ["NBAY_BLKBOX2"].split(",")]
                BLKN = BLKN + M.Manifold.cube([b2[1]-b2[0], 2*b2[2], b2[4]-b2[3]]).translate([b2[0], -b2[2], b2[3]])
        trimesh.Trimesh(tri_of(BLKN).reshape(-1, 3), np.arange(len(tri_of(BLKN))*3).reshape(-1, 3)).export(OUT/"blocker-nbay.stl")
        trimesh.Trimesh(tri_of(_nm.LAST_ENV).reshape(-1, 3), np.arange(len(tri_of(_nm.LAST_ENV))*3).reshape(-1, 3)).export(OUT/"nbay-env.stl")
        trimesh.Trimesh(tri_of(_nm.LAST_FILL).reshape(-1, 3), np.arange(len(tri_of(_nm.LAST_FILL))*3).reshape(-1, 3)).export(OUT/"nbay-fill.stl")
        if getattr(_nm, "LAST_LANDFILL", None) is not None: trimesh.Trimesh(tri_of(_nm.LAST_LANDFILL).reshape(-1, 3), np.arange(len(tri_of(_nm.LAST_LANDFILL))*3).reshape(-1, 3)).export(OUT/"landfill.stl")
        objparts.append(dict(name="Blocker-NBAY", tri=tri_of(BLKN)@RB+off, extruder=1, subtype="support_blocker"))
        if os.environ.get("NBAY_ENFBOX"):   # b15 C07 fallback 1: force support under the land ring inside the leg envelope only (slicer left the 2.03 cantilever unsupported)
            ex = [float(v) for v in os.environ["NBAY_ENFBOX"].split(",")]   # x0,x1,ymax,z0,z1
            ENF = M.Manifold.cube([ex[1]-ex[0], 2*ex[2], ex[4]-ex[3]]).translate([ex[0], -ex[2], ex[3]])
            trimesh.Trimesh(tri_of(ENF).reshape(-1, 3), np.arange(len(tri_of(ENF))*3).reshape(-1, 3)).export(OUT/"enforcer-nbay.stl")
            objparts.append(dict(name="Enforcer-NBAY", tri=tri_of(ENF)@RB+off, extruder=1, subtype="support_enforcer"))
    for b in blk:
        lo, hi = BLK[b]
        if STUB is not None and b != "Blocker-APU" and hi[0]*1.25 < STUB: continue
        objparts.append(dict(name=b, tri=boxtri(lo, hi)@RB+off, extruder=1, subtype="support_blocker"))
    ost = {"sparse_infill_density": "%d%%" % int(argf("--aft-infill", 15))} if (side == "aft" and "--aft-infill" in A) else {}
    air3mf.write(OUT/("%s.3mf" % side), [dict(name="MERIDIAN380-%s" % side, parts=objparts, settings=ost)], {1: "N10 A0 %s" % side})
    out[side] = dict(bed_offset=off.tolist(), bed_rot_body_to_bed=RB.tolist(), body_zmin=float(allv[:, 2].min()),
                     bed_bounds=[bed.min(0).tolist(), bed.max(0).tolist()], bed_margin=margin)
    print(side, "bed bounds", np.round(bed.min(0), 2), np.round(bed.max(0), 2), "margin", round(margin, 2))
spec = dict(XC=XC, key_width=KW, key_poly_yz=list(KEY.exterior.coords), pocket_poly_yz=list(POCKET.exterior.coords),
            male_poly_yz=list(male_poly.exterior.coords), engagement=ENG, tip_gap=TIP, clearance=CL, lead_in=LEAD,
            groove=dict(size=GR, z_centre=ZG, y=[-KW/2, KW/2]), rot180=ROT180, ribs=RIBSPEC, rib_z=RZS if RIBS else None, key20=K20, stub=STUB, info=info, place=out)
json.dump(spec, open(OUT/"a0-spec.json", "w"), indent=1)
print(json.dumps(info, indent=1))
