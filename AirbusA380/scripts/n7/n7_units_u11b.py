"""N7 ruling R2-R5: whole gear units (leg + piston + links + braces + BTA + door + beam + wheels), one printed body each,
stand set (extended, R2 attitude) and table set (static, N6 fb4 axle centres), body frame (+X aft, +Y stbd, +Z up, z 0 =
table ground). Three colour meshes per unit (slot 1 white, 2 charcoal, 3 alloy), disjoint, union = one body.
The tenon, keys, chamfers, A2 yaw, WLG tip -0.15 and the seat are the shipped N6 (= N5 g9s) leg above the cut plane.
    n7_units.py OUT            writes OUT/parts/<unit>-{white,charcoal,alloy,all}.npz (body frame, posed),
                               OUT/print/<unit>-*.npz (print frame: beam level, treads on z 0), OUT/units.json
"""
import json, math, sys
from pathlib import Path
import numpy as np, manifold3d as md, shapely as sh

sys.path.insert(0, str(Path(__file__).parent))
import n5_gear as G
from c3_detail import box, union

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
G9 = R/"n5/gear/g9s"
SEG = 64

# ---------------- ruled numbers ----------------
STAND = dict(WR=dict(trim=19.0, rake=0.8, pz=1.15), BR=dict(trim=10.0, rake=2.7, pz=0.60), N=dict(trim=0., rake=-8.5, pz=0.69))
import os as _os
STAND['BR']['trim'] = float(_os.environ.get('N7_BLG_TRIM', STAND['BR']['trim']))  # A1 fallback hook
EXPOSED = dict(WR=2.87, BR=3.60, N=2.60)          # stand, gland bottom to the top of the lower torque-link lug, along the axis
MEM = dict(N=dict(cyl=1.50, pis=1.05, gland=1.70), WR=dict(cyl=1.70, pis=.95, gland=1.90), BR=dict(cyl=2.05, pis=1.20, gland=2.25))
TENON = dict(WR=(134.40, 24.912, 14.30), BR=(148.00, 10.528, 8.256), N=(20.2999+.10, 0., 15.90))  # tenon-shoulder centre
STRUT = dict(WR=(134.30, 24.912), BR=(147.90, 10.528))
CUT = dict(WR=13.90, BR=7.756, N=15.35)            # seat flange bottom: <= 0.60 below the skin (R3 rule 1)
# table set = N6 fb4 level sets: axle centres (x list, z) and the N6 strut axis
N6AX = dict(WR=([130.90, 137.70], 2.80), BR=([140.604, 147.404, 154.204], 2.80))
N6_NOSE_AXLE = (19.88-.0043975, 2.54-.13993092)   # n5_legfix F-B: nose axle in the shipped assembly frame
OFF = dict(WR=[2.70, 2.70], BR=[3.06, 3.10, 3.06])
TYRE = dict(main=dict(d=5.60, w=2.12, rs=.40, hub=2.70), nose=dict(d=5.08, w=1.82, rs=.35, hub=2.50))
RECESS, BACK = .20, .60
BEAM_W, BEAM_D = 1.00, 1.00
BEAM_Z0 = -.25                                     # u4: beam bottom 0.30 above the axle bottom (u3 -0.45/1.20, u1/u2 -0.60/1.20)
TREAD_FLAT = float(__import__('os').environ.get('N7_TREAD_FLAT', '0.10'))   # u4: tread-down flat (challenger: N5 nose flat 0.08)
SL = dict(WR=1.35, BR=1.35, N=1.20)                # lower torque-link lug top above the pivot, along the axis
NOSE_TY = 2.100
NOSE_BRACE_END = (16.00, 0., 11.90)               # N6 drag brace upper end (inside the bay)
WING_PT = dict(WR=(130.40, 24.912))                # WLG forward drag brace upper end (wing underside - 0.20)
BELLY_PT = dict(BR=(144.40, 10.528))               # BLG upper drag brace end (belly - 0.20)


def load(p):
    d = np.load(p)
    return md.Manifold(md.Mesh64(np.ascontiguousarray(d["v"], float), np.ascontiguousarray(d["f"], "u8")))


def save(p, m):
    a = m.to_mesh64()
    np.savez_compressed(p, v=a.vert_properties[:, :3], f=a.tri_verts)


AIR = None
WAIR = None
LINK = (.75, .75)
BTA_R = .375
N_TIP, N_SEAT_DZ = .12, float(_os.environ.get("N7_N_SEAT_DZ", ".05"))
N_SEAT = dict(table=N_SEAT_DZ, stand=float(_os.environ.get("N7_N_SEAT_DZ_STAND", ".075")))   # A3 2a: N-table +0.05, N-stand +0.075
B_SHOULDER_DZ = float(_os.environ.get("N7_B_SHOULDER_DZ", ".140"))                          # A3 2a: B shoulder face +0.140, tenon top kept
SHOULDER_RELIEF = .08                                                                        # A3 2a: BR-stand spot, W-stand corner
WLG_SPLIT = (.026, .033) if _os.environ.get("N7_WLG_SPLIT", "1") == "1" else None           # A3 1.2.2 (front, aft)
W_TENON_Y = 2.23
STAY_CLR = .10
GLAND_BEVEL = float(_os.environ.get("N7_GLAND_BEVEL", "56"))   # u6 G-WIDTH: W/B gland underside cone (deg from the axis-normal plane; WR stand pose tilts it 18 deg)
# ---- a5 prep: env-gated patches, all default OFF (no env = u6 geometry) ----
SNAP_SEAT = _os.environ.get("N7_SNAP_SEAT", "0") == "1"                  # shoulder face -> nearest print layer top
SNAP_OFFSET = float(_os.environ.get("N7_SNAP_SEAT_OFFSET", "0"))        # control (ii): deliberate print-z offset after the snap
SNAP_OFFSET_ONLY = [s for s in _os.environ.get("N7_SNAP_SEAT_OFFSET_ONLY", "").split(",") if s]   # R names, e.g. N-table (default all)
SNAP_OFFSET_MAP = {k: float(v) for k, v in (x.split("=") for x in _os.environ.get("N7_SNAP_SEAT_OFFSET_MAP", "").split(",") if x)}   # diagnostic: per-R-unit print-z offset, e.g. N-stand=0.03,BR-stand=0.09
F3_UNITS = {s for s in _os.environ.get("N7_F3_UNITS", "").split(",") if s}   # A3/R9 F3 vertical-leg print, e.g. BR-stand (both sides)
SEAT_DELTA_MAP = {k: float(v) for k, v in (x.split("=") for x in _os.environ.get("N7_SEAT_DELTA_MAP", "").split(",") if x)}   # A6 s1/s2: per-R-unit ruled rigid delta (print z) replacing the grid snap, e.g. N-stand=0.025,BR-stand=0; control offsets add on top
SNAP_W_EXTRA = float(_os.environ.get("N7_SNAP_SEAT_W_EXTRA", "0"))      # (prep hook, unused by u7: W uses N7_W_DW_*)
FLANGE_CHAMFER = float(_os.environ.get("N7_FLANGE_CHAMFER", "0"))       # deg: N seat-flange underside rim chamfer, worst-side print slope
FLANGE_CHAMFER_B = float(_os.environ.get("N7_FLANGE_CHAMFER_B", str(FLANGE_CHAMFER)))   # deg: B flange, worst-side print slope
B_FLANGE_MIN = 52.5                            # A5 s6.1: B chamfer >= 52.5 deg in the flange frame
CHAMFER_UNITS = [s for s in _os.environ.get("N7_FLANGE_CHAMFER_UNITS", "N-table,BR-stand").split(",") if s]   # A5 s6: only the failing units
W_DW = dict(stand=float(_os.environ.get("N7_W_DW_STAND", "0")), table=float(_os.environ.get("N7_W_DW_TABLE", "0")))  # A5 s7/s8: W face offset (body z), tenon fixed
LAYER1, LAYER_H = .20, .12
SNAP_BAND = .10                                # W face offset: stretch plane below the shoulder face (under the 0.08 reliefs)
CHAMFER_W, CHAMFER_KEEP = .50, float(_os.environ.get("N7_CHAMFER_KEEP", ".24"))   # A5 s6.3: radial <= 0.50; flange rim land >= 0.24 (2 layers)
FACE = {}
# ---------------- u9 (A9 s1-s4): env-gated, stand units only; N7_U9 unset = u8-fb2 bit-identical ----------------
U9 = _os.environ.get("N7_U9", "0") == "1"
U9_ITEMS = {s for s in _os.environ.get("N7_U9_ITEMS", "V1,V2,V3,V4").split(",") if s}
U9_BETA = float(_os.environ.get("N7_U9_BETA", "22"))            # V2 hinge shear angle (R3-P control: 0)
U9_HINGE = float(_os.environ.get("N7_U9_HINGE", "10.25"))        # V2 hinge |Y|
U9_FLANGE_DZ = float(_os.environ.get("N7_U9_FLANGE_DZ", "0"))    # R3-P control: BLG flange slab moved along body z
U9_BRACE_X = float(_os.environ.get("N7_U9_BRACE_X", "149.70"))   # V1 BLG drag-brace end X
U9_BTA_R = float(_os.environ.get("N7_U9_BTA_D", ".65"))/2         # V1 BTA (A9: 0.65; u2 R9 F2 had raised it to 0.75)
U9_GAP = float(_os.environ.get("N7_U9_GAP", ".06"))               # V3 end-face gap to the skin, as-seated (0.04-0.08)
U9_NCEIL = float(_os.environ.get("N7_U9_NCEIL", ".075"))          # V3 N brace top below the bay ceiling, as-seated (0.05-0.10)
U9_STAY_PRINT = float(_os.environ.get("N7_U9_STAY_PRINT", "43.5"))   # V3 W side stay print angle (own axis 47.6 > the 44 limit)
U9_NBRACE = _os.environ.get("N7_U9_NBRACE", "1") == "1"          # V3 N brace; 0 = fallback revert to u8-fb2 (own axis passes 0.162 from the N-doors)
U9_STAY = _os.environ.get("N7_U9_STAY", "1") == "1"              # u9f: V3 W side stay; 0 = A9 s7 revert to u8-fb2 (own-axis extension 47.6 deg in print > 44; the re-aim is not ruled)
U9_BTA = _os.environ.get("N7_U9_BTA", "1") == "1"                # u9f: V1 BTAs (W and B); 0 = A9 s7 revert to the u8-fb2 BTA (the ruled 0.65 rod is not deposited: G-WIDTH)
U9_WBRACE = _os.environ.get("N7_U9_WBRACE", "1") == "1"          # u9f: V3 W forward drag brace; 0 = A9 s7 revert to u8-fb2 (flat-cut end not deposited: G-WIDTH)
U9_BBRACE = _os.environ.get("N7_U9_BBRACE", "1") == "1"          # u9f: V1 BLG aft drag brace; 0 = A9 s7 revert to u8-fb2 (its flat end meets the deposited P1 belly: G-JOINT seat -0.063)
U9_GAP_WBRACE = float(_os.environ.get("N7_U9_GAP_WBRACE", str(U9_GAP)))   # u9f: V3 fallback end gap (0.10-0.15) for the W forward drag brace only
U9_ONLY = [s for s in _os.environ.get("N7_U9_ONLY", "").split(",") if s]   # controls: build only these R handles (stand)
U9_SEAT = json.loads((R/"n7/r1/gjoint-u8-fb2/seats.json").read_text())["stand"] if U9 else {}
U9_MEM = {}
# ---------------- u10 (A10 s2/s3): env-gated on top of N7_U9; N7_U10 unset = u9 bit-identical ----------------
U10 = U9 and _os.environ.get("N7_U10", "0") == "1"
U10_VGAP = float(_os.environ.get("N7_U10_VGAP", ".20"))       # A10 s2: CAD vertical gap, member-end top -> skin above, as-seated
U10_VGAP_MAP = {k: float(v) for k, v in (x.split("=") for x in _os.environ.get("N7_U10_VGAP_MAP", "").split(",") if x)}   # fallback 0.25 per member, e.g. WR:stay=0.25
U10_EXT_MAP = {k: float(v) for k, v in (x.split("=") for x in _os.environ.get("N7_U10_EXT_MAP", "").split(",") if x)}     # control: member moved +x along its own axis after s2, e.g. WR:brace=0.10
U10_LIP = U10 and _os.environ.get("N7_U10_LIP", "1") == "1"   # A10 s3.2: outside the P1 land the BLG flange is 0.30 (underside up 0.062)
U10_LIP_UP = float(_os.environ.get("N7_U10_LIP_UP", ".062"))
U10_LAND_Z = 8.256
U10_CUT = float(_os.environ.get("N7_U10_CUT", "0"))           # A10 s3 fallback 2: vertical cut at |Y| U10_CUT instead of the hinge
U10_REC = {}
U10_BTA_CORE = float(_os.environ.get("N7_U10_BTA_CORE", "0.70"))     # white core radius kept inside the cylinder (> the G-COLOUR 0.8 r disc, 0.68)
U10_BTA_ZC = float(_os.environ.get("N7_U10_BTA_ZC", "7.40")) if _os.environ.get("N7_U10_BTA_ZC", "7.40") != "none" else None   # print z above which the core applies
U10_PZ = (-0.3255681544571567, 0.9455185755993168, 45.42879460423617)   # W-stand print_M row 2 (print z = a x + b z + c), u10 units.json
U10_BTA_ALLOY = _os.environ.get("N7_U10_BTA_ALLOY", "W") if U10 else ""   # u10 G-WIDTH fix: on these handles (prefix) alloy, not white, owns the BTA rod volume (interior split only)
# ---------------- u11 (A12 s1): env-gated on top of N7_U10, BR/BL-stand only; N7_U11 unset = u10 bit-identical ----------------
U11 = U10 and _os.environ.get("N7_U11", "0") == "1"
U11_GAP = float(_os.environ.get("N7_U11_GAP", ".24"))        # A12 s1.1: cylinder top = loft skin - gap, as-seated (fallback 0.28)
U11_ZCLIP = float(_os.environ.get("N7_U11_ZCLIP", "8.95"))   # A12 s1.2: tenon clipped inside the cylinder below this Z, as-seated (fallback 8.80)
U11_YCLIP = 10.00
# ---------------- u11b (A13 prep): four env knobs on top of N7_U11; all unset = u11 bit-identical ----------------
U11B_BGAP = _os.environ.get("N7_U11B_BGAP", "")                 # item 1: B aft brace CAD end gap (overrides N7_U10_VGAP_MAP BR:brace)
if U11 and U11B_BGAP:
    U10_VGAP_MAP["BR:brace"] = float(U11B_BGAP)
U11B_FILL = U11 and _os.environ.get("N7_U11B_FILL", "0") == "1"   # item 2: fill the tenon slot inside the cylinder at |Y| >= 10
U11B_CLIP = _os.environ.get("N7_U11B_CLIP", "plane")             # item 3: 'plane' (Z = N7_U11_ZCLIP) or 'surface' (Z = skin - N7_U11B_CLIP_GAP)
U11B_CLIP_GAP = float(_os.environ.get("N7_U11B_CLIP_GAP", ".24"))
U11B_TRIM = _os.environ.get("N7_U11B_TRIM", "")                 # item 4: cylinder extension kept only at |Y| >= this
U11_DZ = (json.loads((R/"n7/r1/u10/gates/gjoint/seats.json").read_text())["absolute_offset"]["BR-stand"] if U11 else 0.)   # frozen B datum -0.075
U11_FIT = {}


def u11_skin_fit(c, rad=2.0, step=.025):
    """A12 s1.1: N6 P1 loft skin before the socket cut near the BLG socket: robust cubic z(x, y) fitted to the airframe
    first-up columns within rad of c, excluding the socket bore (first-up > 9.3), the 8.256 land and a 0.08 rim around both."""
    import n7_u9_air as UA9
    key = (round(c[0], 4), round(c[1], 4))
    if key in U11_FIT:
        return U11_FIT[key]
    xs = np.arange(c[0]-rad, c[0]+rad+1e-9, step); ys = np.arange(c[1]-rad, c[1]+rad+1e-9, step)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    T = UA9.crop(UA9.air_tris(), np.r_[c[0]-rad-.5, c[1]-rad-.5, 6.5], np.r_[c[0]+rad+.5, c[1]+rad+.5, 13.])
    Z = UA9.first_up(T, np.c_[X.ravel(), Y.ravel()], 7.0).reshape(X.shape)
    bad = (Z > 9.3) | (np.abs(Z-U10_LAND_Z) < .003) | ~np.isfinite(Z)
    k = int(round(.08/step))
    badd = bad.copy()
    for di in range(-k, k+1):
        for dj in range(-k, k+1):
            badd |= np.roll(np.roll(bad, di, 0), dj, 1)
    ok = ~badd & (np.hypot(X-c[0], Y-c[1]) <= rad)
    def basis(x, y):
        u, v = x-c[0], y-c[1]
        return np.stack([np.ones_like(u), u, v, u*u, u*v, v*v, u**3, u*u*v, u*v*v, v**3], -1)
    A, z = basis(X[ok], Y[ok]), Z[ok]
    keep = np.ones(len(z), bool)
    for _ in range(5):
        co = np.linalg.lstsq(A[keep], z[keep], rcond=None)[0]
        res = z-A@co
        keep = np.abs(res) < max(.004, 3*np.std(res[keep]))
    co = np.linalg.lstsq(A[keep], z[keep], rcond=None)[0]
    res = z-A@co
    f = lambda x, y: basis(np.asarray(x, float), np.asarray(y, float))@co
    st = dict(n=int(ok.sum()), kept=int(keep.sum()), rms=float(np.sqrt(np.mean(res[keep]**2))), max=float(np.abs(res[keep]).max()),
              coef=co.tolist(), c=list(c), rad=rad, step=step)
    U11_FIT[key] = (f, st)
    print("  u11 loft fit at %s: %d/%d columns, rms %.4f max %.4f" % (np.round(c, 3), st["kept"], st["n"], st["rms"], st["max"]), flush=True)
    return f, st


def u11_heightfield(fz, lo, hi, zbot, step=.02):
    """closed solid {lo <= (x, y) <= hi, zbot <= z <= fz(x, y)} (grid top surface)."""
    xs = np.linspace(lo[0], hi[0], int(math.ceil((hi[0]-lo[0])/step))+1)
    ys = np.linspace(lo[1], hi[1], int(math.ceil((hi[1]-lo[1])/step))+1)
    nx, ny = len(xs), len(ys)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    Zt = fz(X, Y)
    N = nx*ny
    V = np.r_[np.c_[X.ravel(), Y.ravel(), Zt.ravel()], np.c_[X.ravel(), Y.ravel(), np.full(N, zbot)]]
    I = np.arange(N).reshape(nx, ny)
    a, b, c, d = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel()
    F = [np.c_[a, b, c], np.c_[a, c, d], np.c_[a+N, c+N, b+N], np.c_[a+N, d+N, c+N]]
    e0 = I[:, 0]; F += [np.c_[e0[:-1], e0[:-1]+N, e0[1:]+N], np.c_[e0[:-1], e0[1:]+N, e0[1:]]]          # y-min wall (-y)
    e1 = I[:, -1]; F += [np.c_[e1[:-1], e1[1:]+N, e1[:-1]+N], np.c_[e1[:-1], e1[1:], e1[1:]+N]]         # y-max wall (+y)
    e2 = I[0, :]; F += [np.c_[e2[:-1], e2[1:], e2[1:]+N], np.c_[e2[:-1], e2[1:]+N, e2[:-1]+N]]          # x-min wall (-x)
    e3 = I[-1, :]; F += [np.c_[e3[:-1], e3[1:]+N, e3[1:]], np.c_[e3[:-1], e3[:-1]+N, e3[1:]+N]]         # x-max wall (+x)
    m = md.Manifold(md.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(np.vstack(F), "u8")))
    assert m.volume() > 0, "heightfield orientation"
    return m


def u11_top(topm, info, Ax, rc, zc_cyl, W):
    """A12 s1.1/s1.2 (right hand, body CAD frame; as-seated = CAD + U11_DZ along z):
    1. the white D 2.05 cylinder rises to Z_top = loft skin - U11_GAP (as-seated) -> CAD loft - U11_GAP - U11_DZ;
    2. the seat member at Y >= 10.00 below Z U11_ZCLIP (as-seated) is intersected with the same cylinder (tenon corners
       and the 0.0005 outboard flange residue outside the tenon); the inboard lip (Y < 10.00) is not touched."""
    Bx = 1e3
    cxy = (float(TENON["BR"][0]), float(TENON["BR"][1]))
    f, st = u11_skin_fit(cxy)
    ztop = lambda x, y: f(x, y)-U11_GAP-U11_DZ
    lo, hi = np.array(cxy)-rc-.12, np.array(cxy)+rc+.12
    zb = zc_cyl-.30
    HF = u11_heightfield(ztop, lo, hi, zb)
    s0 = (zb-.2-Ax.P[2])/Ax.u[2]; s1 = (9.80-Ax.P[2])/Ax.u[2]
    ext = Ax.cyl(rc, s0, s1) ^ HF
    if U11B_TRIM:
        ext = ext ^ box((-Bx, float(U11B_TRIM), -Bx), (Bx, Bx, Bx))
    W.append(ext)
    zc_cad = U11_ZCLIP-U11_DZ
    cyl = Ax.cyl(rc, (5.0-Ax.P[2])/Ax.u[2], (zc_cad+.5-Ax.P[2])/Ax.u[2])
    rem = box((-Bx, U11_YCLIP, -Bx), (Bx, Bx, zc_cad)) - cyl
    u11b = dict(bgap=U11B_BGAP or None, fill=U11B_FILL, clip=U11B_CLIP, trim=U11B_TRIM or None)
    if U11B_CLIP == "surface":   # inside the tenon zone the clip top is the loft skin - CLIP_GAP (as-seated); the plane elsewhere
        zone_lo, zone_hi = np.array([cxy[0]-2.5, U11_YCLIP]), np.array([cxy[0]+2.5, cxy[1]+2.0])
        zcs = lambda x, y: f(x, y)-U11B_CLIP_GAP-U11_DZ
        zone = box((zone_lo[0], zone_lo[1], -Bx), (zone_hi[0], zone_hi[1], Bx))
        rem = ((box((-Bx, U11_YCLIP, -Bx), (Bx, Bx, zc_cad)) - zone) + u11_heightfield(zcs, zone_lo, zone_hi, zc_cyl-1.0)) - cyl
        u11b["clip_gap"] = U11B_CLIP_GAP
    elif U11B_CLIP != "plane":
        raise SystemExit("N7_U11B_CLIP must be plane or surface")
    v0 = topm.volume()
    out = topm - rem
    zf = info["seat_face_body_z"]
    if U11B_FILL:   # tenon section just above the seat face at Y >= 10, extruded down to below the cylinder top, inside the cylinder
        zs_ = zf+.03
        sec = out.slice(zs_) ^ md.CrossSection([[(-Bx, U11_YCLIP), (Bx, U11_YCLIP), (Bx, Bx), (-Bx, Bx)]])
        fill = md.Manifold.extrude(sec, zs_-zb).translate((0, 0, zb)) ^ cyl
        if fill.volume() > 0:
            W.append(fill)
        u11b.update(fill_vol=float(fill.volume()), fill_bbox=np.asarray(fill.bounding_box()).tolist(), fill_top_cad=zs_)
    eb = np.asarray(ext.bounding_box())
    info["u11"] = dict(gap=U11_GAP, zclip_as=U11_ZCLIP, zclip_cad=zc_cad, yclip=U11_YCLIP, datum=U11_DZ, fit=st,
                       cyl_r=rc, ext_vol=float(ext.volume()), ext_bbox=eb.tolist(), clip_vol=float(v0-out.volume()), z_face=zf)
    if U11B_BGAP or U11B_FILL or U11B_CLIP != "plane" or U11B_TRIM:
        info["u11b"] = u11b
        print("  u11b BR: %s" % u11b, flush=True)
    U9_MEM[("BR", "cyltop")] = ext
    print("  u11 BR cylinder top: loft - %.3f as-seated (datum %+.3f), ext vol %.4f z %.4f..%.4f; tenon clip |Y|>=%.2f below %.3f as-seated (CAD %.3f): vol -%.5f" % (
        U11_GAP, U11_DZ, ext.volume(), eb[2], eb[5], U11_YCLIP, U11_ZCLIP, zc_cad, v0-out.volume()), flush=True)
    return out


def u10_vgap(m, h, step=.01, region=1.2):
    """A10 s2: CAD vertical gap at the as-seated pose (body z + U9_SEAT[h]) from the top of the member end to the airframe
    skin directly above, min over the end footprint (columns whose member top lies within `region` of the member top)."""
    import n7_u9_air as UA9
    dz = float(U9_SEAT.get(h, 0.))
    a = m.to_mesh64(); MT = np.asarray(a.vert_properties[:, :3], float)[np.asarray(a.tri_verts, int)].copy(); MT[:, :, 2] += dz
    zmax = MT[:, :, 2].max()
    sel = MT[(MT[:, :, 2] >= zmax-region).any(1)]
    lo, hi = sel.reshape(-1, 3).min(0), sel.reshape(-1, 3).max(0)
    xs = np.arange(lo[0], hi[0]+1e-9, step); ys = np.arange(lo[1], hi[1]+1e-9, step)
    X, Y = np.meshgrid(xs, ys, indexing="ij"); P = np.c_[X.ravel(), Y.ravel()]
    top = np.array([max([z for z, s in hq], default=-np.inf) for hq in UA9.hits(sel, P)])
    ok = top >= zmax-region
    P, top = P[ok], top[ok]
    T = UA9.crop(UA9.air_tris(), lo-np.array([.6, .6, 1.5]), hi+np.array([.6, .6, 3.0]))
    skin = np.array([min([z for z, s in hq if z >= t-1.0], default=np.inf) for hq, t in zip(UA9.hits(T, P), top)])
    g = skin-top
    k = int(np.argmin(g))
    return float(g[k]), P[k].tolist(), float(top[k]), int(len(P))


def u10_target(h, name):
    return U10_VGAP_MAP.get("%s:%s" % (h, name), U10_VGAP)


def u9on(item, state):
    return U9 and state == "stand" and item in U9_ITEMS


def u9_cut(rod, Q, n):
    """remove the half-space n.(p - Q) > 0 from rod (flat end face on the plane)."""
    import n7_u9_air as UA9
    B = UA9.frame(n)
    hs = box((-20, -20, 0), (20, 20, 40)).transform(np.c_[B, Q])
    return rod - hs


def u9_member(h, name, p0, E0, r, k, gap_as, info, fix_end_x=None, plane=None):
    """V1/V3 member: rod from p0 through E0 (direction), ended by a flat cut parallel to the local skin (fitted along k
    near the axis end), the cut at gap_as below the skin at the as-seated pose (seat residual dz along body z).
    fix_end_x: aim the axis at the cut-plane point with this X (V1 BLG brace) instead of keeping the direction."""
    import n7_u9_air as UA9
    p0, E0 = np.asarray(p0, float), np.asarray(E0, float)
    T = UA9.crop(UA9.air_tris(), np.minimum(p0, E0)-4, np.maximum(p0, E0)+4)
    dz = float(U9_SEAT.get(h, 0.))
    d = (E0-p0)/np.linalg.norm(E0-p0)
    E = E0
    for _ in range(3):
        S, n, rms, _P = (UA9.fit_plane(T, E, k) if plane is None else plane)
        g_cad = gap_as+dz*n[2]                      # as-seated normal gap = g_cad - dz n_z
        Q = S-g_cad*n
        if fix_end_x is not None:
            y = E0[1]
            z = Q[2]-(n[0]*(fix_end_x-Q[0])+n[1]*(y-Q[1]))/n[2]
            E = np.array([fix_end_x, y, z]); d = (E-p0)/np.linalg.norm(E-p0)
        else:
            t = n@(Q-p0)/(n@d); E = p0+t*d
    c = abs(n@d); L = float(np.linalg.norm(E-p0))+r*math.sqrt(max(1-c*c, 0))/c+r+.05
    rod = u9_cut(G.rod(tuple(p0), tuple(p0+L*d), r), Q, n)
    rec = dict(p0=p0.tolist(), d=d.tolist(), r=r, E=E.tolist(), Q=Q.tolist(), n=n.tolist(), S=S.tolist(), g_cad=float(g_cad),
               gap_as=gap_as, seat_dz=dz, fit_rms=rms, len=float(np.linalg.norm(E-p0)))
    if U10:   # A10 s2: shorten along the own axis (cut plane moved along -n, flat end form kept) to the ruled vertical gap
        tgt = u10_target(h, name); nd = float(n@d); dl = 0.
        g, at, tp, nc = u10_vgap(rod, h)
        g_u9 = g
        for _ in range(6):
            if tgt <= g <= tgt+.003:
                break
            dl += (tgt+.0012-g)*abs(n[2])
            rod = u9_cut(G.rod(tuple(p0), tuple(p0+L*d), r), Q-dl*n, n)
            g, at, tp, nc = u10_vgap(rod, h)
        x = U10_EXT_MAP.get("%s:%s" % (h, name), 0.)
        if x:   # control: the end moved +x along the own axis after s2
            rod = u9_cut(G.rod(tuple(p0), tuple(p0+(L+x)*d), r), Q-(dl-x*nd)*n, n)
            gx = u10_vgap(rod, h)[0]
        rec.update(E_u9=rec["E"], Q_u9=rec["Q"], len_u9=rec["len"])
        s_ax = dl/nd-x
        E2 = E-s_ax*d
        rec.update(E=E2.tolist(), Q=(Q-(dl-x*nd)*n).tolist(), len=float(np.linalg.norm(E2-p0)),
                   u10=dict(target=tgt, vgap_u9=g_u9, vgap=g, at=at, top=tp, ncol=nc, delta_n=dl, s_axis=dl/nd, ext=x,
                            vgap_ext=(gx if x else None), form="flat cut parallel to the fitted skin (kept)"))
        print("  u10 %s %s: A10 s2 vertical gap %.4f (u9 %.4f) -> shortened %.4f along the own axis (cut plane -%.4f along n) -> %.4f at %s%s" % (
            h, name, tgt, g_u9, dl/nd, dl, g, np.round(at, 3), (" ; CONTROL +%.2f along the axis -> vgap %.4f" % (x, gx)) if x else ""), flush=True)
    info.setdefault("u9", {})[name] = rec
    U9_MEM[(h, name)] = rod
    print("  u9 %s %s: p0 %s E %s d %s n %s g_cad %+.4f (as-seated %.3f) fit rms %.4f" % (
        h, name, np.round(p0, 3), np.round(E, 3), np.round(d, 4), np.round(n, 3), g_cad, gap_as, rms), flush=True)
    return rod


def u9_nbrace(p0, info):
    """V3 N drag brace: own axis (root -> N6 end) extended up the bay; the axis leaves the bay through the vertical
    forward bay wall before the ceiling, so the end is a flat cut parallel to that wall (the local skin), placed so the
    end-face top edge is U9_NCEIL below the bay ceiling Z 15.90 as-seated."""
    import n7_u9_air as UA9
    p0 = np.asarray(p0, float); E0 = np.asarray(NOSE_BRACE_END, float)
    d = (E0-p0)/np.linalg.norm(E0-p0); r = .40
    dz = float(U9_SEAT.get("N", 0.))
    T = UA9.crop(UA9.air_tris(), np.array([10., -3, 5]), np.array([24., 3, 18]))
    Eg = p0+((15.1-p0[2])/d[2])*d
    S, n, rms, _P = UA9.fit_plane(T, Eg, (-1., 0, 0))
    gv = np.array([0, 0, 1.])-(d[2]/(n@d))*n
    gv = gv-(gv@d)*d
    ztop = 15.90-U9_NCEIL-dz                        # CAD
    E = p0+((ztop-r*np.linalg.norm(gv)-p0[2])/d[2])*d
    g_cad = float(n@(S-E))
    Q = S-g_cad*n
    c = abs(n@d); L = float(np.linalg.norm(E-p0))+r*math.sqrt(max(1-c*c, 0))/c+r+.05
    rod = u9_cut(G.rod(tuple(p0), tuple(p0+L*d), r), Q, n)
    rec = dict(p0=p0.tolist(), d=d.tolist(), r=r, E=E.tolist(), Q=Q.tolist(), n=n.tolist(), S=S.tolist(), g_cad=g_cad,
               wall_gap_as=float(g_cad-dz*n[2]), ceil_gap_as=float(U9_NCEIL), top_cad=float(ztop), seat_dz=dz, fit_rms=rms,
               len=float(np.linalg.norm(E-p0)))
    info.setdefault("u9", {})["brace"] = rec
    U9_MEM[("N", "brace")] = rod
    print("  u9 N brace: p0 %s E %s d %s wall n %s S %s fit rms %.4f wall gap %.4f, top %.4f CAD (as-seated %.3f below 15.90)" % (
        np.round(p0, 3), np.round(E, 3), np.round(d, 4), np.round(n, 3), np.round(S, 3), rms, g_cad, ztop, U9_NCEIL), flush=True)
    return rod


def u10_outside(slab, zf, zu, step=.02):
    """A10 s3.2: XY region over the flange where the P1 CAD skin is above the land Z 8.256 (bore columns, skin > land + 1.0,
    excluded) as a prism over the flange band [zu - 0.01, zf + 0.001]."""
    import n7_u9_air as UA9
    bb = np.asarray(slab.bounding_box())
    xs = np.arange(bb[0]-.05, bb[3]+.05, step)+step/2; ys = np.arange(bb[1]-.05, bb[4]+.05, step)+step/2
    X, Y = np.meshgrid(xs, ys, indexing="ij"); P = np.c_[X.ravel(), Y.ravel()]
    T = UA9.crop(UA9.air_tris(), np.r_[bb[:2]-.5, U10_LAND_Z-.5], np.r_[bb[3:5]+.5, U10_LAND_Z+5.])
    sk = UA9.first_up(T, P, U10_LAND_Z-.30)
    out = (sk > U10_LAND_Z+.002) & (sk < U10_LAND_Z+1.0)
    cells = [sh.box(x-step/2, y-step/2, x+step/2, y+step/2) for (x, y) in P[out]]
    poly = sh.union_all(cells).buffer(1e-4).buffer(-1e-4) if cells else sh.Polygon()
    geoms = list(poly.geoms) if hasattr(poly, "geoms") else [poly]
    ms = []
    for g in geoms:
        if g.is_empty or g.area < step*step/2:
            continue
        cs = md.CrossSection([np.asarray(g.exterior.coords)[:-1]]+[np.asarray(r.coords)[:-1] for r in g.interiors], md.FillRule.EvenOdd)
        ms.append(cs.extrude(zf+.001-(zu-.01)).translate((0, 0, zu-.01)))
    return (union(ms) if ms else md.Manifold()), dict(cells=int(out.sum()), area=float(poly.area), n=int(len(P)))


def u9_hinge(topm, info, Ax, rc, zc_cyl):
    """V2: BLG flange inboard of |Y| U9_HINGE unchanged; outboard slab (underside .. face, chamfer kept) sheared
    z += tan(beta) (|Y| - hinge); the cylinder top extended up to the sheared slab inside its own footprint.
    u10 (A10 s3.2): before the shear, outside the P1 land the flange band is raised U10_LIP_UP and clipped at the face
    (0.30 thick, the 45 deg rim chamfer moves up with it); the land crescent keeps 0.362."""
    zf, zu = info["seat_face_body_z"], info["flange_under_body_z"]
    t, hy, Bx = math.tan(math.radians(U9_BETA)), U9_HINGE, 1e3
    slab = topm ^ box((-Bx, -Bx, -Bx), (Bx, Bx, zf+.0005))
    rest = topm - box((-Bx, -Bx, -Bx), (Bx, Bx, zf))
    lip = None
    if U10_LIP:
        O, oinfo = u10_outside(slab, zf, zu)
        band = O ^ box((-Bx, -Bx, zu-.01), (Bx, Bx, zf+.001))
        v0 = slab.volume()
        raised = (slab ^ band).translate((0, 0, U10_LIP_UP)) ^ box((-Bx, -Bx, -Bx), (Bx, Bx, zf+.0005))
        slab = union([slab-band, raised])
        lip = dict(up=U10_LIP_UP, thick=float(zf-zu-U10_LIP_UP), outside=oinfo, vol_removed=float(v0-slab.volume()))
        print("  u10 BR V2 lip: outside the P1 land (%d cells, %.3f mm2) the flange underside rises %.3f -> %.3f thick; vol -%.4f" % (
            oinfo["cells"], oinfo["area"], U10_LIP_UP, zf-zu-U10_LIP_UP, v0-slab.volume()), flush=True)
    if U10_CUT:   # A10 s3 fallback 2: vertical cut at |Y| U10_CUT (no shear), 0.30 outside the land
        sl = slab ^ box((-Bx, -Bx, -Bx), (Bx, U10_CUT, Bx))
        out = union([sl, rest])
        info["u9_hinge"] = dict(beta=0., hinge=99., cut=U10_CUT, z_face=zf, z_under=zu, flange_dz=U9_FLANGE_DZ, vol_before=topm.volume(), vol_after=out.volume(), u10_lip=lip)
        print("  u10 BR V2 fallback 2: vertical cut at |Y| %.3f: vol %.3f -> %.3f" % (U10_CUT, topm.volume(), out.volume()), flush=True)
        return out
    Msh = np.array([[1., 0, 0, 0], [0, 1, 0, 0], [0, t, 1, -t*hy]])
    s_in = slab ^ box((-Bx, -Bx, -Bx), (Bx, hy, Bx))
    s_out = (slab ^ box((-Bx, hy-.002, -Bx), (Bx, Bx, Bx))).transform(Msh)
    below = union([box((-Bx, -Bx, zc_cyl-.01), (Bx, hy, zf)), box((-Bx, hy-.002, zc_cyl-6), (Bx, Bx, zf)).transform(Msh)])
    below = below ^ box((-Bx, -Bx, zc_cyl-.01), (Bx, Bx, Bx))
    ext = Ax.cyl(rc, (zc_cyl-.3-Ax.P[2])/Ax.u[2], (zf+1.0-Ax.P[2])/Ax.u[2]) ^ below
    sl = union([s_in, s_out])
    if U9_FLANGE_DZ:
        sl = sl.translate((0, 0, U9_FLANGE_DZ))
    out = union([sl, rest, ext])
    info["u9_hinge"] = dict(beta=U9_BETA, hinge=hy, z_face=zf, z_under=zu, flange_dz=U9_FLANGE_DZ, vol_before=topm.volume(), vol_after=out.volume(), u10_lip=lip)
    print("  u9 BR V2 hinge beta %.2f at |Y| %.3f, flange dz %+.4f: vol %.3f -> %.3f" % (U9_BETA, hy, U9_FLANGE_DZ, topm.volume(), out.volume()), flush=True)
    return out


def u9_collar(Ax, info):
    """V4: NLG steering collar (white, D 2.00 x 1.20 at s 4.10-5.30, 45 deg underside bevel from r 0.88) and the
    forward lamp bar (white, 1.50 W x 0.55 H x 0.50 D past the collar face, 45 deg bottom chamfer)."""
    c0, c1, rb, rcl = 4.10, 5.30, .88, 1.00
    parts = [md.Manifold.cylinder(rcl-rb, rb, rcl, SEG).transform(Ax.M(Ax.pt(c0))), Ax.cyl(rcl, c0+(rcl-rb)-.001, c1)]
    sb0, Hh, Dd, Ww = 4.475, .55, .50, 1.50
    a_in = -.45
    prof = sh.Polygon([(a_in, sb0-(1.0+a_in)), (-rcl-Dd, sb0+Dd), (-rcl-Dd, sb0+Hh), (a_in, sb0+Hh)])   # (a, s); bottom = one 45 deg plane
    prof = sh.geometry.polygon.orient(prof, 1.)
    bar = md.Manifold.extrude(G.cs(prof), Ww).transform(np.array([[1., 0, 0, 0], [0, 0, -1, Ww/2], [0, 1, 0, 0]]))   # (a, s, e) -> (a, y, s), proper rotation
    bar = bar.transform(np.c_[Ax.a, Ax.y, Ax.u, Ax.P])
    parts.append(bar)
    info["u9_collar"] = dict(s=(c0, c1), d=2*rcl, bevel_r0=rb, lamp=dict(s0=sb0, H=Hh, D=Dd, W=Ww, a_front=-rcl-Dd))
    return parts


def stretch_z(m, z0, d):
    """move everything above z0 by d along body z (shoulder face + tenon, tenon length kept); the band at z0 is
    extruded with the z0 section (d > 0) or removed (d < 0)."""
    B = 1e3
    lo = m ^ box((-B, -B, -B), (B, B, z0+min(d, 0.)+.001))
    parts = [lo, (m ^ box((-B, -B, z0), (B, B, B))).translate((0, 0, d))]
    if d > 0:
        parts.append(md.Manifold.extrude(m.slice(z0), d+.002).translate((0, 0, z0-.001)))
    return union(parts)


def w_face_offset(m, zf, d):
    """A5 s7/s8: W shoulder face zf moved along its normal (body z) by d >= 0, tenon (above zf) fixed: the block above
    zf - SNAP_BAND is stretched up by d, cut at the new face, and the original (tenon, fillet, reliefs) is kept."""
    assert d >= 0, "W face offset < 0 not implemented"
    B = 1e3
    st = stretch_z(m, zf-SNAP_BAND, d) ^ box((-B, -B, -B), (B, B, zf+d))
    return union([st, m])


def flange_chamfer(m, z_u, z_face, tau, info, deg=None, amin=0.):
    """seat flange with flat underside z_u (body): chamfer its outer underside edge at body angle max(deg + tau, amin)
    (tau = print tilt of body z, so the worst-side print slope >= deg); radial depth <= CHAMFER_W and rise
    <= flange - CHAMFER_KEEP, so the seat face and tenon are untouched. Keep region = hull(inset outline at z_u, outline at z_u + H)."""
    deg = FLANGE_CHAMFER if deg is None else deg
    a = math.radians(min(max(deg+tau, amin), 85.))
    w = min(CHAMFER_W, (z_face-z_u-CHAMFER_KEEP)/math.tan(a))
    H = w*math.tan(a)
    sec = m.slice(z_u+.002)
    keep = md.Manifold.hull(union([md.Manifold.extrude(sec.offset(-w, md.JoinType.Round), .002).translate((0, 0, z_u-.001)),
                                   md.Manifold.extrude(sec, .002).translate((0, 0, z_u+H-.001))]))
    B = 1e3
    out = union([m - box((-B, -B, -B), (B, B, z_u+H-.001)), (m ^ box((-B, -B, -B), (B, B, z_u+H))) ^ keep])
    info["flange_chamfer"] = dict(deg=deg, tau=tau, body_deg=math.degrees(a), w=w, rim_height_lost=H, rim_land=z_face-z_u-H, z_under=z_u,
                                  vol_removed=m.volume()-out.volume())
    return out


def up_face_z(m, zlo, zhi):
    """z of the largest up-facing flat (the real seat face) between zlo and zhi (body)."""
    g = m.to_mesh(); v = np.asarray(g.vert_properties)[:, :3]; f = np.asarray(g.tri_verts); t = v[f]
    n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); a = .5*np.linalg.norm(n, axis=1)
    zc = t[:, :, 2].mean(axis=1)
    up = (n[:, 2] > .999*2*a) & (np.ptp(t[:, :, 2], axis=1) < 1e-4) & (zc > zlo) & (zc < zhi+1e-3)
    zs = np.round(zc[up], 4)
    best = max(set(zs.tolist()), key=lambda z: a[up][zs == z].sum())
    return float(best)


def seat_patch(m, h, state, z_face, z_under, tau, shift, info):
    """a5 hooks on the final seat block + tenon (body frame); identity when the env is off.
    A5 s7: N/B shift = rigid move of the whole upper unit (flange underside, face and tenon); W shift = face-only offset."""
    if h == "BR" and SNAP_SEAT:      # the B seat face is the top of the 0.36 flange (u5 8.256), not zs + B_SHOULDER_DZ (8.396, mid-tenon)
        zr = up_face_z(m, z_under+.05, z_face)
        info["b_face_detected"] = dict(given=z_face, real=zr)
        z_face = zr
    if shift and h in ("N", "BR"):
        m = m.translate((0, 0, shift))
        z_face += shift; z_under += shift
        info["snap_rigid"] = dict(body_dz=shift, z_face=z_face, z_under=z_under)
    elif shift and h == "WR":
        m = w_face_offset(m, z_face, shift)
        z_face += shift
        info["w_face_offset"] = dict(body_dz=shift, z_face=z_face)
    deg = FLANGE_CHAMFER if h == "N" else FLANGE_CHAMFER_B
    if deg > 0 and h in ("N", "BR") and "%s-%s" % (h, state) in CHAMFER_UNITS:
        m = flange_chamfer(m, z_under, z_face, tau, info, deg, B_FLANGE_MIN if h == "BR" else 0.)
    if SNAP_SEAT:
        FACE[(h, state)] = (z_face, [np.asarray(p, float) for p in m.slice(z_face-.005).to_polygons()])
        info["seat_face_body_z"] = z_face
        info["flange_under_body_z"] = z_under
    return m


def snap_dz(h, state, M):
    """lowest seat-face contact in the print frame (M = print_M after the tread flat) -> (dz to the nearest layer top, z)."""
    zf, polys = FACE[(h, state)]
    xy = np.vstack(polys)
    zp = float((M[2, 0]*xy[:, 0]+M[2, 1]*xy[:, 1]+M[2, 2]*zf+M[2, 3]).min())
    return LAYER1+LAYER_H*round((zp-LAYER1)/LAYER_H)-zp, zp


def wing_air():
    global WAIR
    if WAIR is None:
        WAIR = union([load(f) for f in sorted((G9/"air").glob("*.npz")) if f.stem.startswith("Wing")])
    return WAIR


def skin_low(x, y):
    global AIR
    if AIR is None:
        AIR = union([load(f) for f in sorted((G9/"air").glob("*.npz")) if not f.stem.startswith(("Stabilizer", "Tail"))])
    s = AIR ^ md.Manifold.cylinder(40, .01, .01, 6).translate((x, y, 0))
    return float(np.asarray(s.bounding_box())[2])


class Axis:
    """leg axis from pivot P (s = 0) to top T; u up the leg, a aft (in the xz plane), y."""
    def __init__(self, P, T):
        self.P, self.T = np.asarray(P, float), np.asarray(T, float)
        d = self.T-self.P
        self.L = float(np.linalg.norm(d))
        self.u = d/self.L
        self.a = np.array([self.u[2], 0., -self.u[0]])
        self.y = np.array([0., 1., 0.])

    def pt(self, s, a=0., y=0.):
        return self.P+s*self.u+a*self.a+y*self.y

    def M(self, origin):
        return np.c_[self.a, self.y, self.u, origin]

    def cyl(self, r, s0, s1, seg=SEG):
        return md.Manifold.cylinder(s1-s0, r, r, seg).transform(self.M(self.pt(s0)))

    def block(self, lo, hi):       # lo/hi in (a, y, s) about the axis
        b = box(np.asarray(lo, float), np.asarray(hi, float))
        return b.transform(self.M(self.P))

    def rake(self):                # + = pivot aft of the top
        return math.degrees(math.atan2(self.P[0]-self.T[0], self.T[2]-self.P[2]))


def strap(A, a0, b0, w, t):
    """flat strap in the leg plane between (s,a) points a0 -> b0: in-plane width w, y thickness t, round ends."""
    p0, p1 = A.pt(a0[0], a0[1]), A.pt(b0[0], b0[1])
    c = md.Manifold.cylinder(t, w/2, w/2, 24).transform(np.array([[1., 0, 0, 0], [0, 0, 1, -t/2], [0, -1, 0, 0]]))
    return md.Manifold.batch_hull([c.translate(tuple(p0)), c.translate(tuple(p1))])


def y_cyl(c, r, y0, y1, seg=SEG):
    return G.cyl_y(c[0], c[2], r, y0, y1, seg)


def wheel(xa, z, yc, outer, kind, axle_y=None):
    """returns (charcoal tyre, alloy hub core). Profile: r from hub/2 to d/2, width w, rounded shoulders rs.
    Hub core r = hub/2 across the width minus the 0.20 recess on both faces (alloy backing >= 0.60)."""
    T = TYRE[kind]
    R0, R1, w, rs = T["hub"]/2, T["d"]/2, T["w"]/2, T["rs"]
    # u2 hub-lip fix: tyre starts at R0 on both faces (no charcoal over the hub face); R0-0.10 only inside the hub core
    prof = sh.box(R0, -w, R1-rs, w).union(sh.box(R0, -w+rs, R1, w-rs)).union(sh.box(R0-.10, -w+RECESS+.10, R0+.01, w-RECESS-.10))
    prof = prof.union(sh.Point(R1-rs, w-rs).buffer(rs, quad_segs=12)).union(sh.Point(R1-rs, -w+rs).buffer(rs, quad_segs=12))
    t = md.Manifold.revolve(G.cs(prof), 96).transform(np.array([[1., 0, 0, xa], [0, 0, 1, yc], [0, -1, 0, z]]))
    hub = G.cyl_y(xa, z, R0, yc-w+RECESS, yc+w-RECESS, 96)
    return t, hub


def cone_y(x, z, y0, y1, r0, r1, seg=48):
    """truncated cone along y from y0 (radius r0) to y1 (radius r1); y1 may be < y0."""
    if y1 < y0:
        return cone_y(x, z, y1, y0, r1, r0, seg)
    return md.Manifold.cylinder(y1-y0, r0, r1, seg).transform(np.array([[1., 0, 0, x], [0, 0, 1, y0], [0, -1, 0, z]]))


def hub_cones(xa, z, yfaces, r0, h):
    """u5 G-WIDTH: 45 deg inner hub/brake cones (alloy) from each inner hub face toward the centre, so the axle-bottom
    bridge between the twins starts on printed cone stock (no air-start)."""
    return [cone_y(xa, z, yf, yf-np.sign(yf)*h, r0, r0-h) for yf in yfaces]


def step_wedges(xa, z, y_step, zb, d=.24, xh=.30):
    """u6 G-WIDTH: 45 deg chamfer wedge (alloy, x-width 2 xh) under the axle/boss bottom zb at each cone step face
    |y| = y_step, reaching d toward the centre. Its top stays below the bridge layer, so the layer under the single
    axle/boss bead holds stock d - 0.09 beyond the step and the bead lands on it."""
    out = []
    for s in (1, -1):
        q = sh.Polygon([(s*(y_step+.05), zb), (s*(y_step-d), zb), (s*(y_step+.05), zb-d-.05)])
        q = sh.geometry.polygon.orient(q, 1.)
        out.append(md.Manifold.extrude(G.cs(q), 2*xh).transform(np.array([[0., 0, 1, xa-xh], [1, 0, 0, 0], [0, 1, 0, z]])))
    return out


def bogie_parts(h, axles_local, beam_pivot=0.):
    """bogie frame: origin = pivot at the axle line, x along the beam (aft +), z normal. Returns (charcoal, alloy)."""
    C, A = [], []
    offs = OFF[h]
    for xa, off in zip(axles_local, offs):
        for s in (1, -1):
            t, hb = wheel(xa, 0., s*off, s, "main")
            C.append(t); A.append(hb)
        A.append(G.cyl_y(xa, 0., 1.10/2, -off, off, 48))
        w_in = off-(TYRE["main"]["w"]/2-RECESS)
        A += hub_cones(xa, 0., (w_in, -w_in), 1.25, .45)   # u6: r 1.25->0.80 then a vertical step to the axle
        A += step_wedges(xa, 0., w_in-.45, -1.10/2)
    x0, x1 = min(axles_local)-.55, max(axles_local)+.55
    A.append(box((x0, -BEAM_W/2, BEAM_Z0), (x1, BEAM_W/2, BEAM_Z0+BEAM_D)))   # u3: beam bottom above the axle bottom (starts on the axle bridges)
    for s in (1, -1):                                   # brake-rod rib 0.50 W x 0.20 raised on each beam side
        y0, y1 = (BEAM_W/2-.01, BEAM_W/2+.20) if s > 0 else (-BEAM_W/2-.20, -BEAM_W/2+.01)
        A.append(box((x0+.35, y0, BEAM_Z0+.40), (x1-.35, y1, BEAM_Z0+.90)))
    A.append(G.cyl_y(beam_pivot, BEAM_Z0+.45, .45, -.65, .65, 48))   # pivot trunnion boss (u3: r 0.45, bottom = beam bottom)
    return C, A, (x0, x1)


def unit(h, state, shift=0.):
    """right-hand unit, body frame. Returns dict(white, alloy, charcoal, info). shift = a5 seat snap along body z."""
    W, A, C = [], [], []
    bta_rod = None
    m = MEM[h]
    rc, rp, rg = m["cyl"]/2, m["pis"]/2, m["gland"]/2
    T = np.array(TENON[h], float)
    info = dict(unit=h, state=state)
    if h == "N":
        if state == "stand":
            st = STAND["N"]
            P = np.array([T[0]+(T[2]-st["pz"])*math.tan(math.radians(st["rake"])), 0., st["pz"]])
            top = T
        else:
            P = np.array([N6_NOSE_AXLE[0], 0., N6_NOSE_AXLE[1]])
            top = np.array([20.2999, 0., 15.90])          # N6 strut axis at the roof (rake +1.8 through the axle)
        Ax = Axis(P, top)
        # wheels + axle + fork boss
        for s in (1, -1):
            t, hb = wheel(P[0], P[2], s*NOSE_TY, s, "nose")
            C.append(t); A.append(hb)
        A.append(G.cyl_y(P[0], P[2], .40, -NOSE_TY, NOSE_TY, 48))
        A.append(G.cyl_y(P[0], P[2], .65, -1.04, 1.04, 48))
        w_in = NOSE_TY-(TYRE["nose"]["w"]/2-RECESS)
        A += hub_cones(P[0], P[2], (w_in, -w_in), 1.15, .35)   # u6: r 1.15->0.80, step face at the boss end (y 1.04)
        A += step_wedges(P[0], P[2], 1.04, -.65)
        axles = [P.tolist()]
    else:
        Y = TENON[h][1]
        if state == "stand":
            st = STAND[h]
            P = np.array([T[0]+(T[2]-st["pz"])*math.tan(math.radians(st["rake"])), Y, st["pz"]])
            top, trim = T, st["trim"]
            n = len(N6AX[h][0])
            sp = 6.80 if h == "BR" else 6.80
            loc = [-sp/2, sp/2] if n == 2 else [-sp, 0., sp]
            bp = 0.
        else:
            xs, za = N6AX[h]
            X = STRUT[h][0]
            P = np.array([X, Y, za])                        # N6 strut axis, vertical, meets the beam axis
            top, trim = np.array([X, Y, T[2]]), 0.
            loc = [x-X for x in xs]
            if h == "WR" and WLG_SPLIT:                      # A3 1.2.2: aft axle +0.033, front +0.026 (re-trim -0.06 deg)
                fa, aa = min(loc), max(loc)
                dzf, dza = WLG_SPLIT
                trim = math.degrees(math.atan2(dza-dzf, aa-fa))
                P = P+np.array([0, 0, dzf-fa*(dza-dzf)/(aa-fa)])   # beam-axis height at the strut x
                info["wlg_split"] = (dzf, dza)
            bp = 0.
        Ax = Axis(P, top)
        Cb, Ab, (bx0, bx1) = bogie_parts(h, loc, bp)
        Mb = np.c_[G.rot_y(trim), P]
        C += [c.transform(Mb) for c in Cb]
        A += [a.transform(Mb) for a in Ab]
        axles = [(G.rot_y(trim)@np.array([x, 0, 0])+P).tolist() for x in loc]
        info.update(trim=trim, beam=(bx0, bx1), loc=loc)
    sl = SL[h]
    # exposed piston: stand ruled; table = stand - extension along the axis (same cylinder length)
    if state == "stand":
        e = EXPOSED[h]
    else:
        Ts = np.array(TENON[h], float)
        st = STAND[h]
        Ps = np.array([Ts[0]+(Ts[2]-st["pz"])*math.tan(math.radians(st["rake"])), 0, st["pz"]])
        Ls = float(np.hypot(Ts[0]-Ps[0], Ts[2]-Ps[2]))
        e = EXPOSED[h]-(Ls-Ax.L)
    sg = sl+e
    zc = CUT[h]
    zc_cyl = zc+.05+(N_SEAT[state] if h == "N" else (B_SHOULDER_DZ if h == "BR" else 0.))+(max(shift, 0.) if h in ("N", "BR") else 0.)
    s_top = (zc_cyl-Ax.P[2])/Ax.u[2]+1.2              # beyond the cut; clipped below
    clip = box((Ax.P[0]-30, -60, -5), (Ax.P[0]+30, 60, zc_cyl))
    # piston (alloy) from the pivot up into the cylinder; gland + cylinder (white)
    A.append(Ax.cyl(rp, 0., sg+.60))
    if h == "N":
        W.append(Ax.cyl(rg, sg, sg+.30))
        W.append(Ax.cyl(rc, sg+.30, s_top) ^ clip)
        if u9on("V4", state):
            W += u9_collar(Ax, info)
    else:   # u6 G-WIDTH: gland underside bevelled (cone rp -> rg at GLAND_BEVEL from the axis-normal plane), then a 0.10 rg band
        ds = (rg-rp)*math.tan(math.radians(GLAND_BEVEL))
        W.append(md.Manifold.cylinder(ds, rp, rg, SEG).transform(Ax.M(Ax.pt(sg))))
        W.append(Ax.cyl(rg, sg+ds-.001, sg+ds+.10))
        W.append(Ax.cyl(rc, sg+ds+.099, s_top) ^ clip)
        info["gland_bevel"] = dict(deg=GLAND_BEVEL, ds=ds)
    # lower lug fitting (alloy) and torque links (alloy), apex aft
    lw, lt = LINK                                      # u2: R9 F2 thicken to 0.75 (u1 0.60/0.70 dropped by the slicer)
    a0 = rp+.20
    lo_s, up_s = sl-.20, sg+.15
    A.append(Ax.block((-rp*.6, -lt/2, sl-.55), (a0+lw/2, lt/2, sl)))
    A.append(Ax.block((rp, -lt/2, sg+.02), (a0+lw/2, lt/2, sg+.28)))
    Lst = (sl+EXPOSED[h])+.15-(sl-.20)             # stand lug separation (same links both sets)
    d_st = .85
    larm = math.hypot(Lst/2, d_st)
    sep = up_s-lo_s
    d = math.sqrt(max(larm**2-(sep/2)**2, 0.))
    apex = ((lo_s+up_s)/2, a0+d)
    A.append(strap(Ax, (lo_s, a0), apex, lw, lt))
    A.append(strap(Ax, apex, (up_s, a0), lw, lt))
    if U9 and state == "stand":
        U9_MEM[(h, "links")] = union(A[-2:])
    info.update(link_arm=larm, link_apex_offset=d, web_open=a0+d-lw/2-rp)
    # braces / stays / BTA / door / top
    shipped = load(G9/"parts"/("%s-leg.npz" % h))
    if h == "N":
        topm = shipped ^ box((10, -5, zc), (30, 5, 30))
        # u2 G-JOINT: flange aft corners clear the frozen P1 nose-bay walls; tenon tip -0.12 (roof); unit +N_SEAT_DZ
        topm = topm - box((20.66, .86, zc-1), (30, 5, 30)) - box((20.66, -5, zc-1), (30, -.86, 30))
        ztop = float(np.asarray(topm.bounding_box())[5])
        topm = (topm - box((10, -5, ztop-N_TIP), (30, 5, 30))).translate((0, 0, N_SEAT[state]))   # A3: shoulder up (table 0.05 / stand 0.075); axle stays
        info["n_tenon_top"] = float(np.asarray(topm.bounding_box())[5])
        if info["n_tenon_top"] > 19.29+1e-6:                 # A3 2a: N tenon top <= 19.29
            topm = topm - box((10, -5, 19.29), (30, 5, 30)); info["n_tenon_top"] = 19.29
        topm = seat_patch(topm, h, state, TENON["N"][2]+N_SEAT[state], zc+N_SEAT[state], 0., shift, info)
        if shift:                                            # a5 snap: tenon length kept (top may pass 19.29 by <= |dz|)
            info["n_tenon_top"] = float(np.asarray(topm.bounding_box())[5])
        W.append(topm)
        if U9 and state == "stand":
            U9_MEM[(h, "seat")] = topm
        sb = (6.70-Ax.P[2])/Ax.u[2]
        if u9on("V3", state) and U9_NBRACE:
            W.append(u9_nbrace(Ax.pt(sb), info))
        else:
            W.append(G.rod(tuple(Ax.pt(sb)), NOSE_BRACE_END, .40))
            if u9on("V3", state):
                info["u9_nbrace_reverted"] = True
        info["brace_root_s"] = sb
    elif h == "WR":
        X, Y = STRUT[h]
        topm = (shipped ^ box((120, 10, zc), (150, 40, 30))) - box((120, 25.852, zc-1), (150, 40, 30))
        # u2 G-JOINT: tenon (above the 14.30 shoulder) widened in y about its centre to W_TENON_Y (socket ~2.41)
        ten = topm ^ box((120, 10, TENON[h][2]+.001), (150, 40, 30))
        tb = np.asarray(ten.bounding_box()); yc0 = (tb[1]+tb[4])/2; f = W_TENON_Y/(tb[4]-tb[1])
        ten2 = ten.transform(np.array([[1., 0, 0, 0], [0, f, 0, yc0*(1-f)], [0, 0, 1, 0]]))
        topm = union([topm - box((120, 10, TENON[h][2]+.001), (150, 40, 30)), ten2])
        # u6 G-WIDTH: the widened tenon overhangs the lower block 0.28 on -y at the 14.30 shoulder (flat in print);
        # 59 deg fillet under it on the -y side only (hull of the tenon foot and the block 0.39 lower, above the 13.90 flange bottom)
        zt = TENON[h][2]
        fil = md.Manifold.hull(union([ten2 ^ box((120, 10, zt+.001), (150, 40, zt+.02)),
                                      topm ^ box((120, 10, zt-.395), (150, 40, zt-.385))])) ^ box((120, 10, zt-.39), (150, 24.30, zt+.002))
        if state == "table":
            topm = union([topm, fil])
        else:                                                # stand: clipped to the block x-range (no x-flare, which the 19 deg trim flattened)
            lb = np.asarray((topm ^ box((120, 10, zt-.395), (150, 24.30, zt-.385))).bounding_box())
            topm = union([topm, fil ^ box((lb[0], 10, zt-.39), (lb[3], 24.30, zt+.002))])
        info["w_tenon_y"] = (float(tb[4]-tb[1]), W_TENON_Y)
        if state == "stand":                                 # A3 2a / G-JOINT item 6: forward-outboard shoulder corner -0.08
            zs = TENON[h][2]
            rel = box((131.9, 25.30, zs-SHOULDER_RELIEF), (132.70, 26.5, zs+.001)) - md.Manifold.hull(union([ten2, ten2.translate((0, 0, -.3))]))
            topm = topm - rel; info["w_relief"] = np.asarray(rel.bounding_box()).tolist()
        topm = seat_patch(topm, h, state, TENON[h][2], zc, abs(trim), shift, info)
        W.append(topm)
        if U9 and state == "stand":
            U9_MEM[(h, "seat")] = topm
        # u3: self-supporting bottom edge in the print pose (trim 19 levelled): V from the cylinder contact C (x 134.9, z 6.7),
        # fore edge 28 deg and aft edge 66 deg in the body frame = >= 47 deg from the bed after levelling (no support between twins)
        cx = 134.9
        door = sh.Polygon([(132.5, 6.7+(cx-132.5)*math.tan(math.radians(28))), (cx, 6.7),
                           (136.5, 6.7+(136.5-cx)*math.tan(math.radians(66))), (136.5, 14.20), (132.5, 14.20)])
        W.append(G.prism_xz(door, 25.452, 26.252))
        # u6 G-WIDTH: 41 deg y-z fillet under the door V tip, rooted in the gland/cylinder (the tip was a 0.6-0.7 y-cantilever)
        W.append(md.Manifold.hull(union([box((134.50, 25.25, 5.93), (134.96, 25.27, 5.95)),
                                         box((134.50, 25.25, 6.78), (134.96, 26.252, 6.80))])))
        info["door"] = [list(map(float, c)) for c in door.exterior.coords]
        # side stay (N6, inboard, Ø0.85) + its trimmed wing pad (shipped)
        # u3: stay ends 0.10 below the wing underside at its inboard end (no pad inside the wing; pad = rounded end)
        wz_s = skin_low(X, 19.5)-STAY_CLR-.425
        e0, e1 = np.array([X, 24.9, 7.5]), np.array([X, 19.5, 13.0])
        tt = (wz_s-e0[2])/(e1[2]-e0[2]); e2 = e0+(e1-e0)*min(tt, 1.)
        if u9on("V3", state) and U9_STAY:   # A9 s3: own axis is 47.6 deg in print (> 44): steepened about e0 to U9_STAY_PRINT, flat end 0.06 below the skin as-seated
            k_, c_, s_ = math.tan(math.radians(U9_STAY_PRINT)), math.cos(math.radians(trim)), math.sin(math.radians(trim))
            dd = np.array([0., -math.sqrt(k_*k_*c_*c_-s_*s_), 1.]); dd /= np.linalg.norm(dd)
            sr = u9_member(h, "stay", e0, e0+6.95*dd, .425, (0, 0, 1), U9_GAP, info)
            e2 = np.array(info["u9"]["stay"]["E"])
        else:
            sr = G.rod(tuple(e0), tuple(e2), .425) - wing_air().translate((0, 0, -STAY_CLR))
            if u9on("V3", state):   # u9f: A9 s7 likeness fallback, the u8-fb2 stay (own axis e0 -> e1)
                info["u9_stay_reverted"] = dict(e0=e0.tolist(), e1=e1.tolist(), e2=e2.tolist())
        if state == "table":   # u6 G-WIDTH: end dome cut flat at e2 +0.25 (the slicer dropped its Ø0.63 L101 section -> isolated L102 tip, 2 bodies)
            sr = sr - box((e2[0]-2, e2[1]-2, e2[2]+.25), (e2[0]+2, e2[1]+2, e2[2]+2))
        W.append(sr)
        info["stay_end"] = e2.tolist()
        # forward drag brace Ø0.75: cylinder (z 9.2) -> wing underside - 0.20
        wx, wy = WING_PT[h]
        wz = skin_low(wx, wy)-.20
        sb = (9.2-Ax.P[2])/Ax.u[2]
        if u9on("V3", state) and U9_WBRACE:   # A9 s3: extended along its own axis, flat end 0.06 below the wing skin as-seated
            p0 = Ax.pt(sb); dd = (np.array([wx, wy, wz])-p0)/np.linalg.norm(np.array([wx, wy, wz])-p0)
            W.append(u9_member(h, "brace", p0, p0+6.455*dd, .375, (0, 0, 1), U9_GAP_WBRACE, info))
            info.update(brace_end=info["u9"]["brace"]["E"])
            if U9_GAP_WBRACE != U9_GAP:
                info["u9_wbrace_gap_fallback"] = U9_GAP_WBRACE
        else:
            p0w, ew = np.asarray(Ax.pt(sb), float), np.array([wx, wy, wz], float)
            if U10 and state == "stand":   # A10 s2: the u8-fb2 brace shortened along its own axis, hemispherical cap kept, to the ruled vertical gap
                dw = (ew-p0w)/np.linalg.norm(ew-p0w); tgt = u10_target(h, "brace"); s = 0.
                g, at, tp, nc = u10_vgap(G.rod(tuple(p0w), tuple(ew), .375), h); g_u8 = g
                for _ in range(8):
                    if tgt <= g <= tgt+.003:
                        break
                    s += (tgt+.0012-g)/max(dw[2], .3)
                    g, at, tp, nc = u10_vgap(G.rod(tuple(p0w), tuple(ew-s*dw), .375), h)
                x = U10_EXT_MAP.get("%s:brace" % h, 0.)
                gx = u10_vgap(G.rod(tuple(p0w), tuple(ew-(s-x)*dw), .375), h)[0] if x else None
                e_u8 = ew.copy(); ew = ew-(s-x)*dw
                info.setdefault("u10", {})["wbrace"] = dict(p0=p0w.tolist(), e=ew.tolist(), e_u8=e_u8.tolist(), d=dw.tolist(), r=.375, target=tgt,
                                                            vgap_u8=g_u8, vgap=g, at=at, top=tp, ncol=nc, s_axis=s, ext=x, vgap_ext=gx,
                                                            form="u8-fb2 rod, hemispherical cap (kept)")
                print("  u10 %s forward drag brace (u8-fb2 form): A10 s2 vertical gap %.4f (u8-fb2 %.4f) -> shortened %.4f along the own axis -> %.4f at %s%s" % (
                    h, tgt, g_u8, s, g, np.round(at, 3), (" ; CONTROL +%.2f along the axis -> vgap %.4f" % (x, gx)) if x else ""), flush=True)
            wbr = G.rod(tuple(p0w), tuple(ew), .375)
            W.append(wbr)
            info.update(brace_end=ew.tolist())
            if U10 and state == "stand":
                U9_MEM[(h, "brace")] = wbr
            if u9on("V3", state):   # u9f: A9 s7 revert to the u8-fb2 W forward drag brace
                info["u9_wbrace_reverted"] = dict(p0=p0w.tolist(), e=ew.tolist())
    else:  # BR
        topm = shipped ^ box((120, 0, zc), (160, 20, 30))
        # A3 2a: shoulder face +0.140 relative to the axles, tenon top kept (engagement -0.14): lower block up 0.14
        zs = TENON[h][2]
        ten = topm ^ box((120, 0, zs+B_SHOULDER_DZ), (160, 20, 30))
        low = (topm ^ box((120, 0, zc), (160, 20, zs+.001))).translate((0, 0, B_SHOULDER_DZ))
        fill = (topm ^ box((120, 0, zs-.02), (160, 20, zs+.001)))
        fill = union([fill.translate((0, 0, k*.02)) for k in range(int(B_SHOULDER_DZ/.02)+2)]) ^ box((120, 0, zs), (160, 20, zs+B_SHOULDER_DZ+.001))
        topm = union([low, ten, fill ^ md.Manifold.hull(ten.translate((0, 0, -B_SHOULDER_DZ-.01)))]) if False else union([low, ten])
        info["b_shoulder"] = zs+B_SHOULDER_DZ
        if state == "stand":                                 # A3 2a / G-JOINT item 7: proud staircase spot -0.08
            zs2 = zs+B_SHOULDER_DZ
            rel = box((146.66, 9.31, zs2-SHOULDER_RELIEF), (147.66, 10.09, zs2+.001)) - md.Manifold.hull(union([ten, ten.translate((0, 0, -.3))]))
            topm = topm - rel; info["b_relief"] = np.asarray(rel.bounding_box()).tolist()
        topm = seat_patch(topm, h, state, zs+B_SHOULDER_DZ, zc+B_SHOULDER_DZ, abs(trim), shift, info)
        if u9on("V2", state):
            topm = u9_hinge(topm, info, Ax, rc, zc_cyl)
            if U11:
                topm = u11_top(topm, info, Ax, rc, zc_cyl, W)
        W.append(topm)
        if U9 and state == "stand":
            U9_MEM[(h, "seat")] = topm
        if u9on("V1", state) and not U9_BBRACE:
            info["u9_bbrace_reverted"] = True   # u9f: A9 s7 revert, the u8-fb2 forward brace + knee is built below
        if u9on("V1", state) and U9_BBRACE:   # A9 s1.2: drag brace aft (root s 5.60 aft face, end X <= U9_BRACE_X on the flat cut), knee boss Ø0.90
            W.append(u9_member(h, "brace", (148.2, Y, 6.2), (U9_BRACE_X, Y, 8.48), .375, (0, 0, 1), U9_GAP, info, fix_end_x=U9_BRACE_X))
            mb = info["u9"]["brace"]; Km = (np.array(mb["p0"])+np.array(mb.get("E_u9", mb["E"])))/2   # u10: knee kept at the u9 midpoint
            W.append(md.Manifold.sphere(.45, 48).translate(tuple(Km)))
            info["u9"]["knee"] = dict(c=Km.tolist(), r=.45)
            info.update(brace_end=mb["E"], knee=Km.tolist())
        else:
            bx, by = BELLY_PT[h]
            bz = skin_low(bx, by)-.20
            sb = (6.30-Ax.P[2])/Ax.u[2]
            r0 = Ax.pt(sb)
            B = np.array([bx, by, bz])
            mid = (r0+B)/2
            dvec = (B-r0)/np.linalg.norm(B-r0)
            nrm = np.array([dvec[2], 0, -dvec[0]])         # in-plane normal (aft-down side when the brace runs fwd-up)
            if nrm[2] > 0:
                nrm = -nrm
            K = mid+.25*nrm
            W.append(G.rod(tuple(r0), tuple(K), .375))
            W.append(G.rod(tuple(K), tuple(B), .375))
            # u5: knee y-boss removed (its bottom was an air-start bridge); the rods' spherical ends form the knee
            info.update(brace_end=B.tolist(), knee=K.tolist())
    if h != "N" and u9on("V1", state) and not U9_BTA:
        info["u9_bta_reverted"] = True   # u9f: A9 s7 revert, the u8-fb2 BTA is built below
    if h != "N" and u9on("V1", state) and U9_BTA:
        # A9 s1.1/s1.3: BTA Ø0.65 alloy; BR aft: beam_pos +2.80 -> aft cylinder face s 5.85; WR: beam_pos -1.80 -> s 4.80
        Mb = np.c_[G.rot_y(info["trim"]), Ax.P]
        bpos, bt = (2.80, (148.62, Y, 6.45)) if h == "BR" else (-1.80, (133.9, Y, 5.95))
        be = Mb[:, :3]@np.array([bpos, 0, 0])+Mb[:, 3]
        bt = np.array(bt, float)
        A.append(G.rod(tuple(be), tuple(bt), U9_BTA_R))
        if U10_BTA_ALLOY and h.startswith(U10_BTA_ALLOY):
            # G-COLOUR: the cylinder core (0.85 rc > the 0.8 r disc) stays white; alloy owns the rod volume outside it
            # the white core is applied only above the print-z plane U10_BTA_ZC (layers below keep the full alloy rod section)
            core = Ax.cyl(U10_BTA_CORE, sg-1., s_top+1.)
            if U10_BTA_ZC is not None:
                nrm = np.array([U10_PZ[0], 0., U10_PZ[1]]); nrm = nrm/np.linalg.norm(nrm)
                e1 = np.cross([0., 1., 0.], nrm); e1 = e1/np.linalg.norm(e1)
                Rh = np.c_[e1, [0., 1., 0.], nrm]
                p0 = nrm*(U10_BTA_ZC-U10_PZ[2])
                core = core ^ box((-400, -400, 0.), (400, 400, 400)).transform(np.c_[Rh, p0])
            bta_rod = G.rod(tuple(be), tuple(bt), U9_BTA_R)-core
            info["u10_bta_alloy"] = dict(core_r=U10_BTA_CORE, print_zc=U10_BTA_ZC, print_z_row=U10_PZ)
        info["bta"] = (be.tolist(), bt.tolist())
        info.setdefault("u9", {})["bta"] = dict(p0=be.tolist(), p1=bt.tolist(), beam_pos=bpos, r=U9_BTA_R, len=float(np.linalg.norm(bt-be)))
        U9_MEM[(h, "bta")] = G.rod(tuple(be), tuple(bt), U9_BTA_R)
    elif h != "N":
        # BTA Ø0.65: forward face of the cylinder (s = sg + 0.90) -> beam front end top
        x0 = info["beam"][0]
        Mb = np.c_[G.rot_y(info["trim"]), Ax.P]
        be = Mb[:, :3]@np.array([x0+.25, 0, BEAM_D/2-.15])+Mb[:, 3]
        bt = Ax.pt(sg+.90, -(rc-.15))
        A.append(G.rod(tuple(be), tuple(bt), BTA_R))   # u2: R9 F2 0.75 (u1 0.65 dropped by the slicer)
        info["bta"] = (be.tolist(), bt.tolist())
    Wm, Am, Cm = union(W), union(A), union(C)
    full = union([Wm, Am, Cm])
    if bta_rod is not None:   # u10: the white leg yields the BTA rod volume, so the alloy BTA end is not a sub-bead crescent (exterior colours unchanged)
        Wm = Wm-bta_rod
    Am = Am-Wm
    Cm = Cm-Wm-Am
    info.update(P=Ax.P.tolist(), top=Ax.T.tolist(), L=Ax.L, rake_axis=Ax.rake(), s_gland=sg, exposed=e, s_lug=sl,
                axles=axles, cyl_len=float((zc-Ax.pt(sg+.30)[2])/Ax.u[2]), u=Ax.u.tolist())
    return dict(white=Wm, alloy=Am, charcoal=Cm, full=full, info=info)


def mirror(u):
    out = {k: (v.mirror((0, 1, 0)) if k != "info" else dict(v)) for k, v in u.items()}
    i = out["info"]
    for k in ("P", "top"):
        i[k] = [i[k][0], -i[k][1], i[k][2]]
    i["axles"] = [[a[0], -a[1], a[2]] for a in i["axles"]]
    if "u9" in i:
        fy = lambda v: [v[0], -v[1], v[2]] if isinstance(v, (list, tuple)) and len(v) == 3 and not isinstance(v[0], (list, tuple)) else v
        i["u9"] = {m: {k: fy(x) for k, x in rec.items()} for m, rec in i["u9"].items()}
    if "u10" in i:   # u10 records are flipped like u9 (2-vector 'at' too)
        fy3 = lambda k, v: ([v[0], -v[1], v[2]] if len(v) == 3 else ([v[0], -v[1]] if (k == "at" and len(v) == 2) else v)) if isinstance(v, (list, tuple)) and v and not isinstance(v[0], (list, tuple)) else v
        i["u10"] = {m: {k: fy3(k, x) for k, x in rec.items()} for m, rec in i["u10"].items()}
    return out


def u9_save(out, h, nm, side):
    if not U9:
        return
    (out/"u9members").mkdir(exist_ok=True)
    for (hh, name), m in U9_MEM.items():
        if hh == h:
            save(out/"u9members"/("%s-%s.npz" % (nm, name)), m if side == "R" else m.mirror((0, 1, 0)))


def print_frame(u):
    """beam level (rotate -trim about y through the pivot), treads on z 0, centred on x/y 0."""
    i = u["info"]
    trim = i.get("trim", 0.)
    if "%s-%s" % (i.get("unit"), i.get("state")) in F3_UNITS:     # A3/R9 F3: leg vertical, bogie tilted (diagnostic)
        trim = 0.
    P = np.array(i["P"])
    Rm = G.rot_y(-trim)
    M = np.c_[Rm, P-Rm@P]
    out = {k: u[k].transform(M) for k in ("white", "alloy", "charcoal")}
    allm = union(list(out.values()))
    bb = np.asarray(allm.bounding_box())
    off = (-(bb[0]+bb[3])/2, -(bb[1]+bb[4])/2, -bb[2])
    out = {k: v.translate(off) for k, v in out.items()}
    M2 = np.r_[np.c_[Rm, P-Rm@P], [[0, 0, 0, 1]]]
    T2 = np.eye(4); T2[:3, 3] = off
    return out, (T2@M2).tolist()


NAMES = {("WR", "R"): "WR", ("WR", "L"): "WL", ("BR", "R"): "BR", ("BR", "L"): "BL", ("N", "R"): "N"}


def main(out):
    out = Path(out)
    (out/"parts").mkdir(parents=True, exist_ok=False)
    (out/"print").mkdir()
    res = {}
    for state in ("stand", "table"):
        for h in ("N", "WR", "BR"):
            if U9_ONLY and (h not in U9_ONLY or state != "stand"):
                continue
            u = unit(h, state)
            if SNAP_SEAT:      # a5: lowest seat contact (print frame after the tread flat) -> nearest layer top; rebuild moved along body z
                M0 = np.asarray(print_frame(u)[1])
                if TREAD_FLAT > 0:
                    M0[2, 3] -= TREAD_FLAT
                dzp, zp0 = snap_dz(h, state, M0)
                nm0 = "%s-%s" % (NAMES[(h, "R")], state)
                off = SNAP_OFFSET if (not SNAP_OFFSET_ONLY or nm0 in SNAP_OFFSET_ONLY) else 0.
                off = SNAP_OFFSET_MAP.get(nm0, off)
                if h == "WR":    # A5 s7/s8: W face-only offset dW along its normal (body z), no grid snap
                    bdz = W_DW[state]
                    u = unit(h, state, shift=bdz) if bdz else u
                    u["info"].update(seat_snap_dz=bdz*M0[2, 2], seat_snap=dict(kind="w_face_offset", grid_dz=0., offset=0., w_dw=bdz,
                                                                               face_print_z_before=zp0, body_dz=bdz))
                else:            # A5 s7: N/B rigid move of the whole upper unit by the grid dz (+ control offset); A6: ruled delta replaces the grid dz
                    base = SEAT_DELTA_MAP.get(nm0, dzp)
                    if nm0 in SEAT_DELTA_MAP:
                        print("  a6 seat delta %s: ruled print dz %+.4f (+ control offset %+.4f) = body %+.4f; grid snap would be %+.4f (not used)"
                              % (nm0, base, off, (base+off)/M0[2, 2], dzp), flush=True)
                    u = unit(h, state, shift=(base+off)/M0[2, 2])
                    u["info"].update(seat_snap_dz=base+off, seat_snap=dict(kind="rigid", grid_dz=dzp, a6_delta=SEAT_DELTA_MAP.get(nm0), offset=off,
                                                                          face_print_z_before=zp0, body_dz=(base+off)/M0[2, 2]))
            for side in (("R",) if h == "N" else ("R", "L")):
                v = u if side == "R" else mirror(u)
                nm = "%s-%s" % (NAMES[(h, side)], state)
                allm = v["full"]
                nb = sum(p.volume() > 1e-3 for p in allm.decompose())
                if nb > 1:
                    print("  pieces", [round(p.volume(), 3) for p in allm.decompose()], [np.round(p.bounding_box(), 2).tolist() for p in allm.decompose() if p.volume() < 50])
                for k in ("white", "alloy", "charcoal"):
                    save(out/"parts"/("%s-%s.npz" % (nm, k)), v[k])
                save(out/"parts"/("%s.npz" % nm), allm)
                if state == "stand":
                    u9_save(out, h, nm, side)
                pf, M = print_frame(v)
                if TREAD_FLAT > 0:      # u4: cut the treads flat in the print frame (bed/table side), body-frame parts cut identically
                    Mi = np.linalg.inv(np.asarray(M))
                    keep = md.Manifold.cube((400, 400, 400)).translate((-200, -200, TREAD_FLAT))
                    pf["charcoal"] = pf["charcoal"] ^ keep
                    v = dict(v); v["charcoal"] = v["charcoal"] ^ keep.transform(Mi[:3])
                    pf = {k: mm.translate((0, 0, -TREAD_FLAT)) for k, mm in pf.items()}
                    M = np.asarray(M); M[2, 3] -= TREAD_FLAT; M = M.tolist()
                    for k in ("white", "alloy", "charcoal"):
                        save(out/"parts"/("%s-%s.npz" % (nm, k)), v[k])
                    allm = union([v["white"], v["alloy"], v["charcoal"]]); save(out/"parts"/("%s.npz" % nm), allm)
                    nb = sum(p.volume() > 1e-3 for p in allm.decompose())
                for k, mm in pf.items():
                    save(out/"print"/("%s-%s.npz" % (nm, k)), mm)
                inf = dict(v["info"]); inf.update(bodies=nb, vol={k: v[k].volume() for k in ("white", "alloy", "charcoal")},
                                                  print_M=M, bbox=np.asarray(allm.bounding_box()).tolist(),
                                                  print_bbox=np.asarray(union(list(pf.values())).bounding_box()).tolist())
                if SNAP_SEAT:  # a5 check with the final print_M: lowest seat contact vs the layer grid
                    r1, zp1 = snap_dz(h, state, np.asarray(M))
                    inf["seat_snap"] = dict(inf["seat_snap"], face_print_z=zp1, grid_residual=-r1)
                    print("  a5 seat snap %s dz %+.4f face print z %.4f grid residual %+.4f" % (nm, inf["seat_snap_dz"], zp1, -r1), flush=True)
                if "flange_chamfer" in inf:
                    print("  a5 flange chamfer %s" % {k: round(x, 4) for k, x in inf["flange_chamfer"].items()}, flush=True)
                res[nm] = inf
                print(nm, "bodies", nb, "P", np.round(inf["P"], 3), "rake %.2f" % inf["rake_axis"], "exposed %.3f" % inf["exposed"],
                      "cyl %.3f" % inf["cyl_len"], "web %.2f" % inf["web_open"], "vol", {k: round(x, 2) for k, x in inf["vol"].items()},
                      "print bbox", np.round(inf["print_bbox"], 2).tolist(), flush=True)
    (out/"units.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1])
