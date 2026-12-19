"""SG01 simple nose gear: one host, one leg, the paired-04 N1 rotor, two doors.

All coordinates are aircraft millimetres (x aft, y starboard, z up). The leg is
modelled deployed (fold angle 0) and folds +119.4 deg about +Y at the datum J.
Usage: python -B -u c3_gear_nose.py build|gates|slice OUT
"""
from pathlib import Path
import json
import shutil
import sys

import manifold3d as md
import numpy as np
from scipy.spatial.transform import Rotation

from c2_geometry import array_mesh, read, ref, save_mesh, write
from c2r_crown import encode
from c3_cradle import envelope
from c3_detail import arr, box, union

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
FOLD = 119.4
Y = np.array([0., 1., 0.])

# Leg (deployed pose). Fit clearances per side from the brief: 0.15-0.25.
HUB_R, SLAB = .85, .55           # hub disc and strut slab half-width (|y|)
STRUT_HW = .55                   # strut half-width in the leg plane
SAD_RO, SAD_HW = 1.62, .28      # proven N1 saddle outer radius and width
SHAFT_R, SHAFT_DEP = .50, .493   # nominal and deposited N1 shaft radius
SHAFT_PLAY = .15                 # v2: bore = deposited shaft + 0.15 (proven minimum fit)
SAD_RI = SHAFT_DEP+SHAFT_PLAY    # 0.643 (v1 used the proven 0.73: stowed shell gap 0.058)
MOUTH_W = .43                    # mouth half-width: 0.063 snap per side on the deposit
MOUTH = float(np.rad2deg(np.arcsin(MOUTH_W/SAD_RI)))
MOUTH_PSI = 270.                 # v2: mouth faces aft (v1 down: shaft drop toward the roof)
MOUTH_DROP = float(np.sqrt(SAD_RI**2-MOUTH_W**2)-np.sqrt(SHAFT_DEP**2-MOUTH_W**2))
TABLE_CLEAR = .15
B_SHIFT = .02
PIN_RO, PIN_RI, PIN_SLOT, PIN_Y = .80, .35, .30, 1.95  # v5: 1.50 -> 1.95
PIN_FIT = .15                    # trunnion bore clearance (bore R 0.95)
LIP_HW = .74                     # trunnion mouth half-width: 0.06 snap per side
ARM_RI, ARM_RO, ARM_A, ARM_B = 1.15, 1.60, 55., 160.
BUMP_R, BUMP_AT, BUMP_PSI = .20, 1.75, 157.
EAR_Y, EAR_X, EAR_Z = (1.05, 1.60), (0., 1.25), (-.35, .10)  # v5r3: ear |y| .55-1.10 -> 1.05-1.60 (0.50 axial off the centre slab)
STOP_GAP = .05
GAP = .20                        # host relief: insertion columns, detent cam
GAP_F = .50                      # v4: in-plane fold relief (gate subtracts trunnion 0.15 + bore 0.15)
GAP_Y = .50                      # v5: axial (y) fold relief, same subtraction
BLK_Y = 2.45                     # v5: host block half-width (was 2.05) for the longer pins


def datum():
    rec = read(R/"fair-06/one-piece.json")
    d = read(ref(*rec["nose"]["source"])[0])["datum"]
    J, C, L = (np.array(d[k], float) for k in "JCL")
    # Loaded: shaft on the top of its bore and trunnions on the top of theirs.
    B = np.array([L[0], 0., L[2]-SHAFT_PLAY-PIN_FIT])
    # v2 deviation: +0.02 toward leg-frame aft-up (45 deg) keeps the stowed N1
    # 0.15 below the fair-06 roof with the shaft anywhere in its 0.15 play;
    # the loaded axle moves 0.014 aft and 0.014 up from L.
    B = B+B_SHIFT*np.array([np.cos(np.pi/4), 0., np.sin(np.pi/4)])
    global TABLE_Z
    TABLE_Z = L[2]-1.746  # loaded tyre contact
    return rec, J, C, L, B


def slab(cs, y0, y1):
    """CrossSection in (x, z) extruded over y0..y1."""
    return cs.extrude(y1-y0).translate((0, 0, -y1)).rotate((90, 0, 0))


def sym(cs, y0, y1):
    return slab(cs, y0, y1) + slab(cs, -y1, -y0)


def circ(c, r, n=96):
    return md.CrossSection.circle(r, n).translate(tuple(c))


def poly(p):
    p = np.asarray(p, float)
    if (np.roll(p[:, 0], -1)-p[:, 0])@(np.roll(p[:, 1], -1)+p[:, 1]) > 0:
        p = p[::-1]
    return md.CrossSection([p])


def rot2(p, c, deg):
    a = np.deg2rad(deg)
    # +deg about +Y: x' = x cos + z sin, z' = -x sin + z cos.
    q = np.asarray(p, float)-c
    return c+q@np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])


def rot_cs(cs, c, deg):
    a = np.deg2rad(deg)
    m = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    t = np.asarray(c)-m@np.asarray(c)
    return cs.transform(np.c_[m, t])


def turn(c, deg):
    M = np.eye(4)
    M[:3, :3] = Rotation.from_rotvec(np.deg2rad(deg)*Y).as_matrix()
    M[:3, 3] = c-M[:3, :3]@c
    return M


def place(m, M):
    return m.transform(np.ascontiguousarray(M[:3, :4]))


def psi_dir(psi):
    a = np.deg2rad(psi)
    return np.array([-np.sin(a), -np.cos(a)])


def annulus(c, ri, ro, a, b, n=64):
    t = np.linspace(a, b, n)
    out = [c+ro*psi_dir(s) for s in t]
    inn = [c+ri*psi_dir(s) for s in t[::-1]]
    return poly(np.array(out+inn))


def leg_profiles(J, B, dilate=0.):
    """2D (x, z) leg profiles keyed by y band. dilate grows every profile."""
    j, b = J[[0, 2]], B[[0, 2]]
    u = (b-j)/np.linalg.norm(b-j)
    n = np.array([-u[1], u[0]])
    end = b-1.45*u
    hw = STRUT_HW+dilate
    strut = poly([j+hw*n, end+hw*n, end-hw*n, j-hw*n])
    hub = circ(j, HUB_R+dilate)
    ring = circ(b, SAD_RO+dilate)
    psi_u = np.rad2deg(np.arctan2(-u[0], -u[1]))
    arm = annulus(j, ARM_RI-dilate, ARM_RO+dilate, ARM_A, ARM_B)
    spoke = annulus(j, HUB_R-.05, ARM_RI+.05, ARM_A-5, ARM_A+7)
    ex = np.array([j[0]+EAR_X[0]-dilate, j[0]+EAR_X[1]+dilate])
    ez = np.array([j[1]+EAR_Z[0]-dilate, j[1]+EAR_Z[1]+dilate])
    ear = poly([(ex[0], ez[0]), (ex[1], ez[0]), (ex[1], ez[1]), (ex[0], ez[1])])
    return dict(j=j, b=b, u=u, psi_u=psi_u, strut=strut, hub=hub, ring=ring,
                arm=arm, spoke=spoke, ear=ear)


def leg_part(J, B, bump=True, pins=True, arm=True):
    p = leg_profiles(J, B)
    j, b = p["j"], p["b"]
    body = p["hub"]+p["strut"]+(p["arm"]+p["spoke"] if arm else md.CrossSection())
    # The open saddle: proven R1.62/R0.73 ring, mouth along the strut axis.
    wedge = poly([b, b+4*psi_dir(MOUTH_PSI-MOUTH), b+4*psi_dir(MOUTH_PSI+MOUTH)])
    # Loaded, the leg rides 0.15 up in its trunnion bores: keep 0.15 off the table.
    floor = poly([(b[0]-3, -5), (b[0]+3, -5), (b[0]+3, TABLE_Z+TABLE_CLEAR-PIN_FIT),
                  (b[0]-3, TABLE_Z+TABLE_CLEAR-PIN_FIT)])
    saddle = p["ring"]-circ(b, SAD_RI)-wedge-floor
    body = body-circ(b, SAD_RI)-wedge
    parts = [slab(body, -SLAB, SLAB), slab(saddle, -SAD_HW, SAD_HW)]
    if bump:
        parts.append(slab(circ(j+BUMP_AT*psi_dir(BUMP_PSI), BUMP_R, 48), -SLAB, SLAB))
    slot = poly([j+(-PIN_SLOT/2, 0), j+(PIN_SLOT/2, 0), j+(PIN_SLOT/2, 2), j+(-PIN_SLOT/2, 2)])
    c = circ(j, PIN_RO)-circ(j, PIN_RI)-slot
    if pins:
        parts.append(sym(c, SLAB-.01, PIN_Y))
        parts.append(sym(p["ear"]+c, *EAR_Y))
    else:
        parts.append(sym(p["ear"]-circ(j, PIN_RO+.01), EAR_Y[0]-.01, EAR_Y[1]))
    leg = union(parts)
    return leg, p


def swept2d(cs, c, a0, a1, step=.5):
    """Exact-enough 2D swept area: hull of consecutive poses (convex input)."""
    out = []
    angles = np.arange(a0, a1+step/2, step)
    for a, b in zip(angles[:-1], angles[1:]):
        out.append(md.CrossSection.batch_hull([rot_cs(cs, c, a), rot_cs(cs, c, b)]))
    return md.CrossSection.batch_boolean(out, md.OpType.Add)


def host_seat(rec):
    # fair-06 already has the carrier aperture cut; the carrier envelope is
    # taken from its un-cut parent body (open-wells-03, slot 1).
    body = read(R/"open-wells-03/one-piece.json")
    stock = array_mesh(ref(*body["slots"]["1"]["native64"])[0])
    host = stock ^ box((0, -7, -1), (29, 7, 18))
    return host ^ envelope(.15), host


def build(out, gap_f=GAP_F):
    rec, J, C, L, B = datum()
    seat0, stock = host_seat(rec)
    leg, p = leg_part(J, B)
    j, b = p["j"], p["b"]
    # --- host block hung from the roof around J -------------------------
    blk = box((J[0]-1.9, -BLK_Y, 7.95), (J[0]+2.4, BLK_Y, 15.6))  # v5r: 8.05 coplanar crossings
    host = seat0+blk
    d = leg_profiles(J, B, dilate=GAP)
    df = leg_profiles(J, B, dilate=gap_f)
    cuts = []
    # hub, strut, saddle, arm (slab |y| <= 0.55 + gap): convex pieces swept
    sweep = [swept2d(df[k], j, 0., FOLD) for k in ("hub", "strut", "ring")]
    # the arm arc is not convex: sweep its outer disc sector as chords
    arm_pieces = []
    da = np.rad2deg(gap_f/ARM_RI)
    for a0 in np.arange(ARM_A-da, ARM_B+da-1e-9, 10.):
        piece = annulus(j, ARM_RI-gap_f, ARM_RO+GAP, a0, min(a0+10., ARM_B+da), 8)
        arm_pieces.append(md.CrossSection.batch_hull([piece]))
        sweep.append(swept2d(arm_pieces[-1], j, 0., FOLD))
    centre = md.CrossSection.batch_boolean(sweep, md.OpType.Add)
    cuts.append(slab(centre, -(SLAB+GAP_Y), SLAB+GAP_Y))
    # saddle-to-tyre rotor envelope sweep (disc of max envelope radius)
    rot = rotor_env()
    rmax = float(np.linalg.norm(arr(rot)[0][:, [0, 2]], axis=1).max())
    ry = float(np.abs(arr(rot)[0][:, 1]).max())
    rotor_disc = circ(b, rmax+max(SHAFT_PLAY, MOUTH_DROP)+gap_f)
    cuts.append(slab(swept2d(rotor_disc, j, 0., FOLD, 1.), -(ry+GAP_Y), ry+GAP_Y))
    # trunnion bores and ears
    cuts.append(sym(circ(j, PIN_RO+PIN_FIT), SLAB, PIN_Y+PIN_FIT))
    ear = swept2d(df["ear"], j, 0., FOLD)
    # v5: the ear exists only at |y| >= 0.55, so its sweep spares the detent cam at |y| < 0.55
    cuts.append(sym(ear, SLAB, EAR_Y[1]+GAP_Y))
    # straight insertion from below (fold 0): everything but the trunnions
    lo = 6.
    def column(cs):
        # vertical projection of a convex piece down to below the belly
        return md.CrossSection.batch_hull([cs, cs.translate((0, lo-12.))])
    col_arm = [md.CrossSection.batch_hull([annulus(j, ARM_RI-GAP, ARM_RO+GAP, a0, min(a0+10., ARM_B+1.), 8)])
               for a0 in np.arange(ARM_A-1., ARM_B+1.-1e-9, 10.)]
    pieces = [d["hub"], d["strut"], d["ring"]]+col_arm
    cuts.append(slab(md.CrossSection.batch_boolean([column(c) for c in pieces], md.OpType.Add),
                     -(SLAB+GAP), SLAB+GAP))
    cuts.append(slab(column(d["ear"]), -(EAR_Y[1]+GAP), EAR_Y[1]+GAP))  # convex box
    mouth = poly([(j[0]-LIP_HW, lo), (j[0]+LIP_HW, lo), (j[0]+LIP_HW, j[1]), (j[0]-LIP_HW, j[1])])
    cuts.append(sym(mouth, SLAB, PIN_Y+PIN_FIT))
    fold_cuts, ins_cuts = [cuts[i] for i in (0, 1, 3)], [cuts[i] for i in (2, 4, 5, 6)]
    host = host-union(cuts)
    open_host = host
    # down-stop: restore the host face 0.05 above the ears at fold 0
    top = j[1]+EAR_Z[1]
    px = j[0]+1.00  # v5r: pad 0.15 in-plane off the hub R0.85 (radial play 0.15)
    pad = poly([(px, top+STOP_GAP), (j[0]+EAR_X[1], top+STOP_GAP),
                (j[0]+EAR_X[1], top+gap_f+.3), (px, top+gap_f+.3)])
    padm = sym(pad, SLAB+.05, EAR_Y[1]+GAP_Y)
    host = host+padm
    # detent notches at deployed and stowed bump positions
    bump0 = j+BUMP_AT*psi_dir(BUMP_PSI)
    notches = union([slab(circ(rot2(bump0, j, a), BUMP_R+.05, 48), -(SLAB+GAP), SLAB+GAP)
                     for a in (0., FOLD)])
    host = host-notches
    nopad = open_host-notches
    nonotch = open_host+padm
    comps = sorted((m.volume() for m in host.decompose()), reverse=True)
    if len(comps) > 1:
        raise ValueError(("host split", comps[:5]))
    # control: host relieved for insertion only (fold path left filled)
    filled = (seat0+blk)-union(ins_cuts)+padm-notches
    return dict(rec=rec, J=J, C=C, L=L, B=B, host=host, leg=leg, seat0=seat0, stock=stock,
                nopad=nopad, nonotch=nonotch, filled=filled, blk=blk, roof=union(fold_cuts))


_ROT = {}


def rotor_env():
    if "N1" not in _ROT:
        from c3_axles import envelopes
        solids, _ = envelopes(R/"paired-04")
        _ROT["N1"] = solids["N1"]
    return _ROT["N1"]


def export(out, name, m):
    if len(m.decompose()) != 1:
        raise ValueError((name, "not one body", len(m.decompose())))
    save_mesh(out/f"{name}.npz", m)
    v, f = arr(m)
    encode(out/f"{name}.stl", v, f)
    return dict(volume_mm3=m.volume(), bounds=np.round(np.r_[m.bounding_box()], 3).tolist())


AIR = R/"pose-08/air"          # R5d: fair-07b airframe in aircraft coordinates (P1 unchanged)


def stowed_nose(host, ds, dp, leg=None):
    """R5d: the stowed nose as c3_gear_pose places it (host, doors as built; leg + N1 folded about J)."""
    rec, J, C, L, B = datum()
    leg = array_mesh(R/"sg01-nose/v5r3/leg.npz") if leg is None else leg
    n1 = array_mesh(R/"pose-08/stowed/N1.npz")
    folded = place(leg, turn(J, FOLD))
    return {"N-host": host, "N-door-R": ds, "N-door-L": dp, "N-leg": folded, "N1": n1}


def bay_survey(parts, depth=1.0, tag="", seam=None):
    """R5d upward-ray survey: clip every posed triangle to the hull's bottom `depth` layer (below OML+depth),
    project to XY and measure the largest clear disk of each uncovered region inside the nose footprint."""
    Uf = array_mesh(R/"open-wells-03/uncut-detailed-support.npz")
    nose = box((1.0, -8, 2), (28, 8, 18))
    below = nose-Uf.translate((0, 0, depth))
    air = [array_mesh(p) for p in sorted(AIR.glob("Fuselage-*.npz"))]
    air = [m ^ nose for m in air if not (m ^ nose).is_empty()]
    cov = union([(m ^ below) for m in air+list(parts.values())]).project()
    foot = (Uf ^ nose).project().offset(-.30, md.JoinType.Round) ^ parts["N-host"].project().offset(.50, md.JoinType.Round)
    opn = foot-cov
    rows = []
    for c in opn.decompose():
        if c.area() < 1e-4:
            continue
        lo, hi = 0., 3.
        for _ in range(22):
            r = (lo+hi)/2
            lo, hi = (r, hi) if c.offset(-r, md.JoinType.Round).area() > 1e-9 else (lo, r)
        core = c.offset(-lo*.98, md.JoinType.Round)
        b = core.bounds() if core.area() > 0 else c.bounds()
        rows.append(dict(dia=round(2*lo, 4), centre=[round((b[0]+b[2])/2, 3), round((b[1]+b[3])/2, 3)],
                         bounds=np.round(c.bounds(), 3).tolist(), area=round(c.area(), 4)))
        if seam is not None:  # R5e: an opening bordering a door outline is a designed door/door or door/host seam
            rows[-1]["seam"] = bool((c ^ seam).area() > 1e-6)
    rows.sort(key=lambda q: -q["dia"])
    print("SURVEY", tag, "depth", depth, "openings", len(rows), "largest", rows[:8], flush=True)
    return rows


def r5d_fill(out, dfill=1.6, zone_grow=.6, gear_grow=.45, D6=None):
    """R5d: host fill/lips under every surveyed opening, kept out of the door cutter and the grown gear fold sweep."""
    t0 = __import__("time").time()
    log = lambda *a: print(f"[{__import__('time').time()-t0:6.1f}s]", *a, flush=True)
    D6 = R/"sg01-nose/doors6" if D6 is None else D6
    rec, J, C, L, B = datum()
    host, ds, dp = (array_mesh(D6/f"{n}.npz") for n in ("host", "door-stbd", "door-port"))
    cutter = array_mesh(D6/"host-door-cutter.npz")
    Uf = array_mesh(R/"open-wells-03/uncut-detailed-support.npz")
    nose = box((1.0, -8, 2), (28, 8, 18))
    parts = stowed_nose(host, ds, dp)
    below = nose-Uf.translate((0, 0, 2.0))
    air = [m ^ nose for m in (array_mesh(p) for p in sorted(AIR.glob("Fuselage-*.npz"))) if not (m ^ nose).is_empty()]
    cov = union([(m ^ below) for m in air+list(parts.values())]).project()
    foot = (Uf ^ nose).project().offset(-.30, md.JoinType.Round) ^ host.project().offset(.50, md.JoinType.Round)
    zone = (foot-cov).offset(zone_grow, md.JoinType.Round).extrude(16).translate((0, 0, 2))
    gear, _ = leg_part(J, B, bump=False, pins=False, arm=False)
    moving = gear+rotor_slop(B)
    sw = union([place(moving, turn(J, t)) for t in np.arange(0., FOLD+.01, 1.5)])
    d26 = [np.array((i, j, k), float)/np.linalg.norm((i, j, k)) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)
           if (i, j, k) != (0, 0, 0)]
    swg = union([sw]+[sw.translate(tuple(gear_grow*d)) for d in d26]); log("gear sweep grown", gear_grow, swg.volume())
    slab = (Uf-Uf.translate((0, 0, dfill))) ^ nose
    airg = union([union([m]+[m.translate(tuple(.15*d)) for d in d26[::2]]) for m in air])
    F = ((slab ^ zone)-cutter-swg-airg) ^ host.project().offset(.0, md.JoinType.Round).extrude(16).translate((0, 0, 2))
    log("fill raw", F.volume(), np.round(np.r_[F.bounding_box()], 3).tolist())
    hn = host+F
    hp = sorted(hn.decompose(), key=lambda p: -p.volume())
    log("host+fill bodies", [round(p.volume(), 5) for p in hp[:6]], len(hp))
    return dict(host=hp[0], fill=F, specks=[p.volume() for p in hp[1:]], ds=ds, dp=dp, moving=moving, cutter=cutter,
                swg=swg, air=air, J=J, B=B)


def r5e_build(out, x_aft=14.25, y_ext=1.70, extend=True, fill=True, aft_fill=True, grow_d=.43, dfill=1.6, plan=None, gear_g=.45, ext_relief=0., door_clear=False, trim=True, true_r=None, lip=None, pin_keep=None, segs=0, whole=False, relief_asbuilt=False, pin_down=None, lip2=None, fill_box=None, pd_in=None, fill_cols=None, thin_r=None, fill_ymax=None):
    """R5e: doors6 doors extended aft over the strut fold slot (doors6 axis/pins/open angle unchanged); host gets a
    belly fill slab (OML..OML+dfill) minus the new door sweep (grown grow_d), the grown gear fold sweep, the leg
    insertion shadow and the doors6 cutter (sockets/snap mouths kept)."""
    t0 = __import__("time").time()
    log = lambda *a: print(f"[{__import__('time').time()-t0:6.1f}s]", *a, flush=True)
    D6 = R/"sg01-nose/doors6"
    rec, J, C, L, B = datum()
    ax, g6 = read(D6/"door-axis.json"), read(D6/"door-gates.json")
    P0, a, sgn = np.array(ax["P0"]), np.array(ax["a"]), g6["open_sign"]
    host6, ds6 = array_mesh(D6/"host.npz"), array_mesh(D6/"door-stbd.npz")
    cut6 = array_mesh(D6/"host-door-cutter.npz")
    U = array_mesh(R/"open-wells-03/uncut-detailed-support.npz")
    nose = box((1.0, -8, 2), (28, 8, 18))
    mirror = np.c_[np.diag([1., -1., 1.]), np.zeros(3)]
    d26 = [np.array((i, j, k), float)/np.linalg.norm((i, j, k)) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)
           if (i, j, k) != (0, 0, 0)]
    grow = lambda m, g: union([m]+[m.translate(tuple(g*d)) for d in d26])
    layer = (U-U.translate((0, 0, DOOR_T))) ^ box((0, -7, 3), (16, 7, 13))
    ds = ds6
    if extend:
        ext = layer ^ (box((DOOR_X[1]-.60, .10, 3), (x_aft, y_ext, 13)) if plan is None else
                       md.CrossSection([np.asarray(plan, float)]).extrude(10).translate((0, 0, 3)))
        gear0, _ = leg_part(J, B, bump=False, pins=False, arm=False)
        stow = place(gear0+rotor_slop(B), turn(J, FOLD))
        ext_plain = ext  # the sweep cutter uses the unrelieved extension (superset; the relieved mesh blew up to 49 GB)
        if relief_asbuilt:  # try3e: relief from the as-built stowed leg + N1 (and the envelope), 26 + 64 directions
            st = stowed_nose(host6, ds6, ds6)
            stow = stow+st["N-leg"]+st["N1"]
            fib = [np.array((np.cos(2.39996*i)*np.sqrt(1-z*z), np.sin(2.39996*i)*np.sqrt(1-z*z), z)) for i, z in enumerate(np.linspace(-1+1/64, 1-1/64, 64))]
            ext = ext-union([stow]+[stow.translate(tuple(ext_relief*d)) for d in d26+fib])
        else:
            ext = ext-grow(stow, ext_relief) if ext_relief > 0 else ext  # inner-face relief: stowed gear >= ext_relief
        ds = sorted((ds6+ext).decompose(), key=lambda p: -p.volume())[0]
        log("door ext", round(ext.volume(), 3), "door bodies", len((ds6+ext).decompose()), np.round(np.r_[ds.bounding_box()], 3).tolist())
    dp = ds.transform(mirror)
    new = ext_plain if extend else None
    res = dict(door=ds, door_p=dp, P0=P0, a=a, sgn=sgn, J=J, B=B)
    host = host6
    if fill:
        cutter = cut6
        if extend:
            if true_r is None:
                fat = grow(new, grow_d)
                sw = union([place(fat, axis_turn(P0, a, sgn*t)) for t in np.arange(0., DOOR_OPEN+6.1, 3.)])
                swc = sw+sw.transform(mirror)
                swcF = grow(swc, .01)
            else:  # try3d: exact-in-plan clearance (2D Round offset of the extension plan) x OML band, swept at 1 deg
                band = (U.translate((0, 0, -.55))-U.translate((0, 0, DOOR_T+.45))) ^ box((0, -8, 2), (17, 8, 13))
                sbp = lambda pl, r: band ^ pl.offset(r, md.JoinType.Round, 2., segs).extrude(30).translate((0, 0, -5))
                sb = lambda r: sbp(new.project(), r)
                swp = lambda m: (lambda q: q+q.transform(mirror))(union([place(m, axis_turn(P0, a, sgn*t)) for t in np.arange(0., DOOR_OPEN+6.1, 1.)]))
                swc = swp(sb(true_r))
                swcF = swp(sbp((ds6+new).project(), true_r+.01)) if whole else swp(sb(true_r+.01))  # try3e: whole door (doors6 part included)
                sw = swc
            cutter = cut6+swc
            log("new door sweep", round(sw.volume(), 2))
        gear, _ = leg_part(J, B, bump=False, pins=False, arm=False)
        moving = gear+rotor_slop(B)
        gsw = union([place(moving, turn(J, t)) for t in np.r_[np.arange(0., FOLD, 1.5), FOLD]])  # incl. the stowed pose
        gswg = grow(gsw, gear_g); log("gear sweep grown", gear_g)
        leg = array_mesh(R/"sg01-nose/v5r3/leg.npz")
        shadow = leg.project().offset(GAP, md.JoinType.Round).extrude(30).translate((0, 0, -10))  # straight insertion
        air = [m ^ nose for m in (array_mesh(p) for p in sorted(AIR.glob("Fuselage-*.npz"))) if not (m ^ nose).is_empty()]
        airg = union([grow(m, .15) for m in air])
        slab = (U.translate((0, 0, .01))-U.translate((0, 0, dfill))) ^ box((1.5, -8, 2), (16.5, 8, 18))  # 0.01 off the host6 OML face (coincident faces collapsed)
        F = (slab ^ host6.project().extrude(30).translate((0, 0, -5)))-(grow(cutter, .01) if true_r is None else grow(cut6, .01)+swcF)-gswg-shadow-airg  # 0.01 off the host cut faces (coincident -> collapsed)
        if door_clear:  # redundant: the cutter already holds both closed doors grown (0-deg pose of each sweep); its
            F = F-grow(ds+dp, grow_d)  # coincident copies left collapsed faces in the host (try3a), so off by default
        if trim:  # try3c: fill above the closed doors' plan closes nothing and started a mid-air island (L62, x7.6-8.5)
            tp = (ds+dp).project().offset(.013, md.JoinType.Miter)
            if lip:  # try3d: keep the fill over the extension's aft edge (x_aft-lip..) as an internal lip above the door
                tp = tp-md.CrossSection.square([lip+.6, 2*(y_ext+.6)]).translate((x_aft-lip, -(y_ext+.6)))
            if lip2:  # try3e: internal lip over the doors6 aft-inner corner (aft seam); only above the swept-door band
                x0, x1, y0, y1 = lip2
                tp = tp-(md.CrossSection.square([x1-x0, y1-y0]).translate((x0, y0))+md.CrossSection.square([x1-x0, y1-y0]).translate((x0, -y1)))
            F = F-tp.extrude(30).translate((0, 0, -5))  # off host6's y2.45 wall
        if lip2:  # try3e: the lip box keeps fill above the band (OML+DOOR_T+0.46..dfill) though grow(cut6) removed it
            x0, x1, y0, y1 = lip2
            lb = box((x0, y0, 2), (x1, y1, 18))+box((x0, -y1, 2), (x1, -y0, 18))
            Lp = ((U.translate((0, 0, DOOR_T+.46))-U.translate((0, 0, dfill))) ^ lb ^ host6.project().extrude(30).translate((0, 0, -5)))-swcF-gswg-shadow-airg
            F = F+Lp
            log("lip2", round(Lp.volume(), 4))
        if pin_keep:  # try3d: no fill inside R pin_keep of either hinge axis (host6 sockets carry the pins)
            cy = _cyl(P0-2*a, a, pin_keep, 16.)
            if pin_down:  # try3e: keep-out extended straight down to the hull inside the door plan + pin_down (no slivers)
                cyo = _cyl(P0-2*a, a, pin_keep+.01, 16.)  # +0.01: the hull's tangent walls on cy left crossings (try3e r1)
                hd = md.Manifold.batch_hull([cyo, cyo.translate((0, 0, -8))]) ^ (ds+dp).project().offset(pin_down, md.JoinType.Round, 2., 64).extrude(40).translate((0, 0, -10))
                cy = cy+hd
                if pd_in:  # try3f fallback: pin_down column extended inward to |y| pd_in (fill wedge island at L45)
                    zt = float(hd.bounding_box()[5])  # column top; the hull-of-column form grew the fill (try3f-pd r0)
                    cy = cy+box((4.19, pd_in-.01, 2.), (4.76, 3.31, zt))
            F = F-(cy+cy.transform(mirror))
        if fill_box:  # try3f: island fix, the fill wedge between the pin_down column and the door cutter (+0.01 each face)
            (bx0, by0, bz0), (bx1, by1, bz1) = fill_box
            fb = box((bx0-.01, by0-.01, bz0-.01), (bx1+.01, by1+.01, bz1+.01))
            F = F-(fb+fb.transform(mirror))
            log("fill_box removed", round(fb.volume(), 4))
        if fill_cols:  # try3g: automated island loop -- full-depth fill columns over each isolated start (+0.30 +0.01)
            from functools import reduce
            cs = [md.CrossSection([np.asarray(q, float)], md.FillRule.NonZero) for q in fill_cols]
            cols = reduce(lambda u, v: u+v, cs).offset(.31, md.JoinType.Round, 2., 64)
            F = F-cols.extrude(16.02).translate((0, 0, 1.99))
            log("fill_cols", len(fill_cols), "area", round(cols.area(), 4))
            if thin_r:  # drop fill left < 2*thin_r thick next to the columns: local opening by 14 translates
                near = cols.offset(.6, md.JoinType.Round, 2., 64).extrude(16.02).translate((0, 0, 1.99))
                loc = F ^ cols.offset(1.2, md.JoinType.Round, 2., 64).extrude(16.02).translate((0, 0, 1.99))
                dirs = [d/np.linalg.norm(d) for d in map(np.array, [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
                        + [(i,j,k) for i in (1,-1) for j in (1,-1) for k in (1,-1)])]
                E = reduce(lambda u, v: u ^ v, [loc.translate(tuple(-thin_r*d)) for d in dirs])
                O = reduce(lambda u, v: u+v, [E.translate(tuple(thin_r*d)) for d in dirs])
                thin = (loc ^ near)-O
                log("thin fill removed", round(thin.volume(), 5))
                F = (F-near)+(O ^ near)
        if fill_ymax:  # try3h: fill clipped to |y| <= fill_ymax (cutter grown 0.01: keep |y| <= fill_ymax-0.01)
            F = F ^ box((-5, -(fill_ymax-.01), -5), (40, fill_ymax-.01, 30))
            log("fill clipped |y| <=", fill_ymax-.01, "fill", round(F.volume(), 4))
        if not aft_fill:
            F = F-box((14.6, -3, 2), (16.5, 3, 18))
        host = (host6-swc if extend else host6)+F  # host6 already carries the doors6 cut: re-cutting it left collapsed faces
        hp = sorted(host.decompose(), key=lambda p: -p.volume())
        log("fill", round(F.volume(), 3), "host bodies", [round(p.volume(), 6) for p in hp[:4]])
        host = hp[0]
        res.update(fill=F, cutter=cutter, specks=[p.volume() for p in hp[1:]], moving=moving, leg=leg, air=air)
    res["host"] = host
    return res


def main():
    mode, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if mode == "build":
        g = build(out)
        parts = {}
        for k in ("host", "leg"):
            parts[k] = export(out, k, g[k])
        save_mesh(out/"fair07-roof-cutter.npz", g["roof"])
        n1 = R/"paired-04/N1.stl"
        shutil.copyfile(n1, out/"rotor-N1.stl")
        parts["rotor-N1"] = dict(source=ref(n1))
        print(json.dumps(parts, indent=1), flush=True)
        write(out/"parts.json", dict(parts=parts, count=len(parts), J=g["J"].tolist(),
                                     B=g["B"].tolist(), L=g["L"].tolist()))
    elif mode == "slice":
        slice_unit(out, *(sys.argv[3:4] or ["gear"]))
    elif mode == "figure":
        figure(out)
    elif mode == "gates":
        gates(out)
    elif mode == "roofclip":
        roof_clip(Path(sys.argv[3]), out)
    elif mode == "doorfeas":
        door_feasibility(out)
    elif mode == "doors":
        door_gates(out, Path(sys.argv[3]), Path(sys.argv[4]))
    elif mode == "bearing":
        res = bearing_check(out)
        ctl = bearing_check(out, shift=-.30)
        write(out/"bearing.json", dict(gate=res, control_shift_minus030_closed_side=ctl))
        print("BEARING", res, flush=True)
        print("BEARING GATE", "PASS" if res["gap_mm"] > 0 else "FAIL", res["gap_mm"], flush=True)
        if ctl["gap_mm"] < 0 < res["gap_mm"] or (res["gap_mm"] <= 0 and ctl["gap_mm"] < res["gap_mm"]):
            print("NEGATIVE CONTROL OK bearing", ctl["gap_mm"], flush=True)


SKIN_MIN = .45
LIP_ZONE, LIP_MOVE_MAX = ((2.5, -1.6, 9.), (3.2, 1.6, 11.2)), .25  # roofclip2: front-lip exception
SEAM_WANDER_MAX = .36            # conductor ruling: plan-curved seam wander cap
DOOR_X = (3.0, 10.75)            # host opening |y| < 2.7 (x 3.0-10.75); aft bay x 11-16.25 |y| < 2.1 stays open
PIN_X = (2.75, 11.0)             # hinge pin ends (host sockets) just outside the opening


def door_feasibility(out):
    """Best straight hinge axis for a door covering the opening: seam = constant radius Re about the axis."""
    from scipy.optimize import minimize
    U = array_mesh(R/"open-wells-03/uncut-detailed-support.npz") ^ box((1, -7, 4), (13, 7, 16))
    xs, ys = np.arange(2.5, 11.51, .25), np.arange(0, 6.01, .05)
    OM = []
    for x in xs:
        v = arr(U ^ box((x-.005, -7, 4), (x+.005, 7, 16)))[0]
        z = np.array([v[np.abs(v[:, 1]-y) < .04, 2].min() if (np.abs(v[:, 1]-y) < .04).any() else np.nan for y in ys])
        OM.append((ys[~np.isnan(z)], z[~np.isnan(z)]))
    sel = [i for i, x in enumerate(xs) if DOOR_X[0]-1e-9 <= x <= DOOR_X[1]+1e-9]

    def zo(x, y):
        yy, zz = OM[int(np.argmin(abs(xs-x)))]
        return np.interp(y, yy, zz, right=np.nan)

    def ev(p):
        y0, y1, h0, h1, Re = p
        if min(h0, h1) < .6 or Re < .8:  # socket R0.45 keeps 0.15 of host under it
            return None
        z0, z1 = zo(PIN_X[0], y0)+h0, zo(PIN_X[1], y1)+h1
        if np.isnan(z0) or np.isnan(z1):
            return None
        ye, am, hs = [], 999., []
        for i in sel:
            t = (xs[i]-PIN_X[0])/(PIN_X[1]-PIN_X[0])
            ya, za = y0+t*(y1-y0), z0+t*(z1-z0)
            yy, zz = OM[i]
            if ya > yy.max():
                return None
            hs.append(za-np.interp(ya, yy, zz))
            dist = np.hypot(yy-ya, zz-za)
            k = np.where((yy[:-1] < ya) & (dist[:-1] >= Re) & (dist[1:] < Re))[0]
            if hs[-1] < .35 or len(k) == 0:
                return None
            k = k[-1]
            f = (dist[k]-Re)/(dist[k]-dist[k+1])
            y_e, z_e = yy[k]+f*(yy[k+1]-yy[k]), zz[k]+f*(zz[k+1]-zz[k])
            a = np.degrees(np.arctan2(ya-y_e, za-z_e))
            ko = np.where((yy > ya) & (dist >= Re))[0]
            b = 180. if len(ko) == 0 else np.degrees(np.arctan2(yy[ko[0]]-ya, za-zz[ko[0]]))
            am = min(am, a+b-90.)  # free angle left after a 90 deg opening
            ye.append(y_e)
        ye, xx = np.array(ye), xs[sel]
        dv = ye-np.polyval(np.polyfit(xx, ye, 1), xx)
        return dict(wander_mm=float(dv.max()-dv.min()), free_deg=float(am), seam_y=[float(ye.min()), float(ye.max())],
                    depth_h=[float(min(hs)), float(max(hs))])

    def cost(p):
        r = ev(p)
        if r is None:
            return 9.
        return r["wander_mm"]+10*max(0., 2.72-r["seam_y"][0])+.1*max(0., 10.-r["free_deg"])
    rng = np.random.default_rng(1)
    starts = [(3.5, 5.5, .6, .6, 2.2), (3.75, 5.5, .9, .6, 3.6), (3.75, 5.5, .6, .6, 3.2), (3.6, 5.3, .7, .7, 2.8)]
    starts += [tuple(rng.uniform([3, 4.5, .6, .6, 1.5], [4.2, 5.6, 1.2, 1.2, 4])) for _ in range(6)]
    best = []
    for s in starts:
        m = minimize(cost, s, method="Nelder-Mead", options=dict(xatol=1e-3, fatol=1e-4, maxiter=400))
        r = ev(m.x)
        if r is not None and r["seam_y"][0] >= 2.7:
            best.append(dict(axis_y_end=[float(m.x[0]), float(m.x[1])], axis_h_end=[float(m.x[2]), float(m.x[3])],
                             Re=float(m.x[4]), **r))
    best.sort(key=lambda b: b["wander_mm"])
    # control: the same search over the straight mid-belly part x 5-10.75 must fit the cap
    res = dict(door_x=DOOR_X, pin_x=PIN_X, cap_mm=SEAM_WANDER_MAX, best=best[:4])
    write(out/"door-feasibility.json", res)
    w = best[0]["wander_mm"] if best else None
    print("DOOR AXIS", best[:2], flush=True)
    print("DOOR SEAM GATE", "PASS" if w is not None and w <= SEAM_WANDER_MAX else "FAIL", "min wander", w,
          "cap", SEAM_WANDER_MAX, flush=True)


DOOR_AXIS = dict(y=(3.647, 5.27), h=(.60, .60), Re=2.655)  # picked from door-feasibility (min wander 0.41)
DOOR_T, DOOR_G, DOOR_PIN, DOOR_SOCK, DOOR_OPEN, DOOR_GROW = .60, .35, .30, .45, 90., .43  # doors5: grow .42 -> .43 (open sweep was 0.0004 short)
LUG_W = .80  # doors5: end arms 0.6 -> 0.8 wide (0.6 strips printed as isolated bead starts)
PIN_TIP = .40  # doors4: teardrop pin tip (socket R.45)
PIN_FLAT = .20  # doors5: D pin flat 0.20 below the axis (0.45 wide)
DOOR_ROLL = float(__import__("os").environ.get("DOOR_ROLL", "0"))  # doors4r: door print roll about the hinge axis
DOOR_AFT_X, DOOR_GROW_AFT = 10.3, .55   # doors3: aft-end witness (shell 0.179 at x 10.5) grown to >= 0.30 nominal
BOSS_R, BOSS_RELIEF = DOOR_SOCK+.45, .20  # doors5: boss wall 0.30 -> 0.45 (one bead was isolated); shell relief 0.20


def _probe_oml(U, x, y):
    v = arr(U ^ box((x-.02, y-.02, 3), (x+.02, y+.02, 16)))[0]
    return float(v[:, 2].min())


def _axis_frame(P0, P1):
    a = (P1-P0)/np.linalg.norm(P1-P0)
    e3 = np.cross(a, Y)
    return a, -e3 if e3[2] < 0 else e3


def _cyl(P, a, r, length):
    """Cylinder of radius r along unit a from P over [0, length]."""
    z = np.array([0., 0., 1.])
    rot = Rotation.align_vectors([a], [z])[0].as_matrix()
    return md.Manifold.cylinder(length, r, r, 128).transform(np.c_[rot, P])


def door_build(out, roofsrc):
    """SG01 doors: two panels hinged on a straight axis inside the skin; seam = radius Re about the axis."""
    from c3_axles import fold
    rec, J, C, L, B = datum()
    U = array_mesh(R/"open-wells-03/uncut-detailed-support.npz") ^ box((0, -7, 3), (14, 7, 16))
    y0, y1 = DOOR_AXIS["y"]
    P0 = np.array([PIN_X[0], y0, _probe_oml(U, PIN_X[0], y0)+DOOR_AXIS["h"][0]])
    P1 = np.array([PIN_X[1], y1, _probe_oml(U, PIN_X[1], y1)+DOOR_AXIS["h"][1]])
    a, e3 = _axis_frame(P0, P1)
    Re = DOOR_AXIS["Re"]
    ext = (P1-P0)@a
    def cyl(r, s0=-1., s1=None):
        return _cyl(P0+s0*a, a, r, (ext+1. if s1 is None else s1)-s0)
    zb = box((0, -7, 3), (14, 7, 13))  # belly only (U is boxed at z 16)
    layer = (U-U.translate((0, 0, DOOR_T))) ^ zb
    def yplan(x):
        return y0+(x-PIN_X[0])/(PIN_X[1]-PIN_X[0])*(y1-y0)
    x0, x1 = 2.93, DOOR_X[1]  # shell lip edge 2.607 + 0.32 seam; host skin covers 2.607-2.93
    inb = md.CrossSection([np.array([(x0, .10), (x1, .10), (x1, yplan(x1)), (x0, yplan(x0))])]).extrude(13).translate((0, 0, 3))
    panel = (layer ^ inb)-cyl(Re+DOOR_G)
    # end lugs (0.6 wide, inside the door length) reach the axis; pins R0.30 x 0.6 into host sockets
    def xs(xa, xb):
        return box((xa, -.1, 3), (xb, 7, 16))
    lugzone = (xs(x0, x0+LUG_W)+xs(x1-LUG_W, x1)) ^ md.CrossSection([np.array([(x0, .10), (x1, .10), (x1, yplan(x1)+.6),
                                                                       (x0, yplan(x0)+.6)])]).extrude(13).translate((0, 0, 3))
    lug = (layer ^ lugzone ^ cyl(Re+DOOR_G+.2))+(cyl(DOOR_SOCK) ^ (xs(x0, x0+LUG_W)+xs(x1-LUG_W, x1)))
    s_front, s_aft = (np.array([x0, 0, 0])-P0)@a/a[0]*a[0], None
    # doors4: teardrop pins (R0.30 core, 45-deg flanks to a tip at PIN_TIP on -e3 = print-down, outer face down)
    def tpin(Q):
        return md.Manifold.batch_hull([_cyl(Q, a, DOOR_PIN, .6), _cyl(Q-(PIN_TIP-.02)*e3, a, .02, .6)])
    def tpin(Q, n=.9):  # doors4r: 0.3 of each pin runs inside the R0.45 barrel so its tip line starts on the barrel
        return md.Manifold.batch_hull([_cyl(Q, a, DOOR_PIN, n), _cyl(Q-(PIN_TIP-.02)*e3, a, .02, n)])
    # doors5: the teardrop tip line printed as a stray sub-bead strand beyond the aft arm (isolated start L28).
    # Flat-bottomed (D) pin: R0.30 cut 0.20 below the axis gives a 0.45-wide first strip joined to the arm.
    w3 = e3/np.linalg.norm(e3)
    frame = np.c_[a, np.cross(w3, a), w3]
    def tpin(Q, n=.9):
        keep = md.Manifold.cube((n+2., 4., 4.)).translate((-1., -2., -PIN_FLAT)).transform(np.c_[frame, Q])
        return _cyl(Q, a, DOOR_PIN, n) ^ keep
    pins = tpin(P0+((x0-P0[0])/a[0]-.6)*a)+tpin(P0+((x1-P0[0])/a[0]-.3)*a)
    door = panel+lug+pins
    parts = door.decompose()
    if len(parts) != 1:
        raise ValueError(("door not one body", [p.volume() for p in parts]))
    mirror = np.diag([1., -1., 1.])
    door_p = door.transform(np.c_[mirror, np.zeros(3)])
    # host cutter = door body (no pins) grown by DOOR_GROW, swept 0..96 deg about the axis; + R0.45 sockets with an
    # inward snap mouth (half-width 0.24 < pin R0.30) so the doors snap in from inside before the host enters the shell
    body = panel+lug
    sgn = 1. if place(body, axis_turn(P0, a, 10.)).bounding_box()[2] < body.bounding_box()[2] else -1.
    dirs = [np.array(d, float) for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))]
    dirs += [np.array((i, j, k))/np.sqrt(3) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    d26 = [np.array((i, j, k), float)/np.linalg.norm((i, j, k)) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)
           if (i, j, k) != (0, 0, 0)]
    def grow(m, g):
        return union([m]+[m.translate(tuple(g*d)) for d in d26])
    ends = xs(x0, x0+LUG_W)+xs(x1-LUG_W, x1)
    pan = panel-ends
    aftb = box((DOOR_AFT_X, -1, 3), (14, 7, 16))
    fat = grow(pan, DOOR_GROW)+grow(pan ^ aftb, DOOR_GROW_AFT)
    sweep = union([place(fat, axis_turn(P0, a, sgn*t)) for t in np.arange(0., DOOR_OPEN+6.1, 3.)])
    # doors3r: each door end (lug + barrel + panel end) is swept as ONE convex hull of its grown copies (no rotated
    # near-coplanar copies -> no float32 self-crossings in the host)
    hulls = []
    for e, g in ((xs(x0, x0+LUG_W), DOOR_GROW), (xs(x1-LUG_W, x1), DOOR_GROW_AFT)):
        f = grow(body ^ e, g)
        hulls.append(md.Manifold.batch_hull([place(f, axis_turn(P0, a, sgn*t)) for t in np.arange(-3., DOOR_OPEN+6.1, 6.)]))
    sweep = sweep+union(hulls)
    sa, sb = (x0-P0[0])/a[0], (x1-P0[0])/a[0]
    # doors3r: the rotated copies of the grown barrel/lug near the axis left float32 self-crossings in the host.
    # Replace the swept near-axis region by one coaxial hub per end (core cut 0.01 inside the hub, no shared faces).
    Rf, Ra = DOOR_SOCK+DOOR_GROW, DOOR_SOCK+DOOR_GROW_AFT
    sock = cyl(DOOR_SOCK, sa-.7, sa+.05)+cyl(DOOR_SOCK, sb-.05, sb+.7)
    mouth = union([md.Manifold.batch_hull([cyl(.24, s0, s1), cyl(.24, s0, s1).translate(tuple(3.*e3))])
                   for s0, s1 in ((sa-.69, sa-.01), (sb+.01, sb+.69))])  # no end faces shared with the sockets
    cutter_s = (sweep ^ box((0, -.05, 3), (13.5, 7, 14)))+sock+mouth
    cutter = cutter_s+cutter_s.transform(np.c_[mirror, np.zeros(3)])
    half = box((0, 0, 3), (14, 7, 16))
    boss = cyl(BOSS_R, sa-.8, sa-.2) ^ U.translate((0, 0, .01)) ^ half  # 0.01 above the OML: no face shared with the host skin
    # doors4: inboard column from the boss up to the host floor so the boss grows from the floor (host prints floor down)
    # doors4r: the boss front (x<2.45, ahead of the host body) gets a 45-deg gusset rising aft into the host body
    # (host prints model +z down), clipped inboard of the host side wall (|y|<=3.30)
    bf = cyl(BOSS_R, sa-.8, sa-.2) ^ box((1.5, 0, 3), (2.45, 7, 16))
    gus = md.Manifold.batch_hull([bf, bf.translate((.7, 0, .7))]) ^ U.translate((0, 0, .01)) ^ box((0, 0, 3), (14, 3.30, 14.10))  # top kept 0.1 inside the host side wall (wall top z 14.2)
    boss = boss+gus
    relief = cyl(BOSS_R+BOSS_RELIEF, sa-.8-BOSS_RELIEF, sa-.2+BOSS_RELIEF) ^ half  # through the shell skin
    boss, relief = (m+m.transform(np.c_[mirror, np.zeros(3)]) for m in (boss, relief))
    save_mesh(out/"door-stbd.npz", door); save_mesh(out/"door-port.npz", door_p)
    write(out/"door-axis.json", dict(P0=P0.tolist(), P1=P1.tolist(), a=a.tolist(), e3=e3.tolist()))
    save_mesh(out/"fair07-door-seam-socket-cutter.npz", cutter+relief)  # body (fair-07): seam/sweep, sockets, boss relief
    save_mesh(out/"host-door-cutter.npz", cutter); save_mesh(out/"host-socket-boss.npz", boss)
    for n, m in (("door-stbd", door), ("door-port", door_p)):
        v, f = arr(m); encode(out/f"{n}.stl", v, f)
    return dict(P0=P0, P1=P1, a=a, door=door, door_p=door_p, cutter=cutter, U=U, x=(x0, x1), Re=Re, sgn=sgn,
                body=body, body_p=body.transform(np.c_[mirror, np.zeros(3)]), pins=pins, boss=boss, relief=relief)


def axis_turn(P, a, deg):
    M = np.eye(4)
    M[:3, :3] = Rotation.from_rotvec(np.deg2rad(deg)*a).as_matrix()
    M[:3, 3] = P-M[:3, :3]@P
    return M


def door_gates(out, src, roofsrc):
    from c3_axles import fold
    t0 = __import__("time").time()
    log = lambda *a: print(f"[{__import__('time').time()-t0:6.1f}s]", *a, flush=True)
    D = door_build(out, roofsrc)
    rec, J, C, L, B = datum()
    P0, a = D["P0"], D["a"]
    hfull = (array_mesh(src/"host.npz")+D["boss"])-D["cutter"]
    hp = sorted(hfull.decompose(), key=lambda p: -p.volume())
    specks = [dict(volume_mm3=p.volume(), bounds=np.round(np.r_[p.bounding_box()], 4).tolist()) for p in hp[1:]]
    noise = all(q["volume_mm3"] < 1e-5 and max(np.subtract(q["bounds"][3:], q["bounds"][:3])) < .05 for q in specks)
    log("host specks", len(specks), specks, "noise" if noise else "NOT NOISE")
    if not noise:
        raise ValueError(("host fragments are not noise", specks))
    hostp = hp[0]
    hinfo = export(out, "host", hostp)
    shell = union([array_mesh(ref(*s["mesh"])[0]) ^ box((-1, -7, -1), (30, 7, 20)) for s in rec["slots"].values()])
    shell0 = shell-array_mesh(roofsrc/"fair07-roof-cutter-clipped.npz")-D["cutter"]
    crop = box((0, -7, 3), (13.5, 7, 14))
    shell0 = shell0 ^ crop
    host, shell = hostp ^ crop, shell0-D["relief"]
    fixed = host+shell
    sgn = D["sgn"]
    D["door"], D["door_p"] = D["body"], D["body_p"]  # pins are checked separately (designed 0.15 radial play)
    res = dict(P0=P0.tolist(), P1=D["P1"].tolist(), Re=D["Re"], open_sign=sgn,
               volumes=dict(stbd=D["door"].volume(), port=D["door_p"].volume()))
    # seam wander measured on the built door: OML-level outboard edge y(x)
    ye = []
    xx = np.arange(D["x"][0]+LUG_W+.1, D["x"][1]-LUG_W-.05, .25)  # panel edge only, clear of the end arms
    for x in xx:
        v = arr(D["door"] ^ box((x-.01, 0, 3), (x+.01, 7, 16)))[0]
        ye.append(float(v[:, 1].max()))
    ye = np.array(ye); dv = ye-np.polyval(np.polyfit(xx, ye, 1), xx)
    res["seam_wander_mm"] = float(dv.max()-dv.min()); res["seam_y"] = [float(ye.min()), float(ye.max())]
    log("seam", res["seam_wander_mm"], res["seam_y"])
    res["closed_vs_fixed_mm"] = D["door"].min_gap(fixed, 1.5); log("closed vs host+shell", res["closed_vs_fixed_mm"])
    res["pin_vs_host_mm"] = D["pins"].min_gap(host, 1.); log("pin vs host socket", res["pin_vs_host_mm"])
    res["host_specks_dropped"] = specks; res["host"] = hinfo
    res["boss_vs_shell_mm"] = D["boss"].min_gap(shell, 1.); log("boss vs relieved shell", res["boss_vs_shell_mm"])
    res["control_boss_vs_unrelieved_shell_mm"] = D["boss"].min_gap(shell0, 1.)
    log("BOSS GATE", "PASS" if res["boss_vs_shell_mm"] >= BOSS_RELIEF-.02 else "FAIL", res["boss_vs_shell_mm"],
        "control (no relief)", res["control_boss_vs_unrelieved_shell_mm"])
    hu = (array_mesh(src/"host.npz")+D["boss"]) ^ crop
    ring = union([_cyl(D["P0"]+((xe-D["P0"][0])/D["a"][0]+o)*D["a"], D["a"], DOOR_SOCK+.30, .7) for xe, o in ((D["x"][0], -.7), (D["x"][1], 0.))])
    res["socket_wall_outside_host_mm3"] = ((ring ^ D["U"])-hu).volume(); log("socket R0.75 ring outside host mm3", res["socket_wall_outside_host_mm3"])
    res["open_sweep"] = fold(D["door"], fixed, P0, sgn*a, DOOR_OPEN); log("door open sweep vs host+shell", res["open_sweep"])
    ctl_fixed = (array_mesh(src/"host.npz") ^ crop)+shell
    res["control_no_seam_cut"] = fold(D["door"], ctl_fixed, P0, sgn*a, DOOR_OPEN); log("control no seam cut", res["control_no_seam_cut"])
    gear, _ = leg_part(J, B, bump=False, pins=False, arm=False)
    moving = gear+rotor_slop(B)
    opn = union([place(D["door"], axis_turn(P0, a, sgn*DOOR_OPEN)),
                 place(D["door_p"], axis_turn(P0*np.r_[1, -1, 1], a*np.r_[1, -1, 1], -sgn*DOOR_OPEN))])
    res["gear_fold_vs_open_doors"] = fold(moving, opn, J, Y, FOLD, search=1.5); log("gear fold vs open doors", res["gear_fold_vs_open_doors"])
    shut = D["door"]+D["door_p"]
    res["control_gear_fold_vs_closed_doors"] = fold(moving, shut, J, Y, FOLD); log("control closed doors", res["control_gear_fold_vs_closed_doors"])
    res["stowed_gear_vs_closed_doors_mm"] = place(moving, turn(J, FOLD)).min_gap(shut, 1.5); log("stowed vs closed", res["stowed_gear_vs_closed_doors_mm"])
    play_d, play_g = DOOR_SOCK-DOOR_PIN, PIN_FIT+SHAFT_PLAY
    net = dict(open_sweep=res["open_sweep"]["lower_mm"]-play_d,
               gear_vs_open=res["gear_fold_vs_open_doors"]["lower_mm"]-play_d-play_g,
               stowed_vs_closed=res["stowed_gear_vs_closed_doors_mm"]-play_d-play_g)
    res["net_mm"] = net
    res["closed_vs_fixed_aft_mm"] = (D["door"] ^ box((DOOR_AFT_X, -1, 3), (14, 7, 16))).min_gap(fixed, 1.5)
    log("aft-end closed gap", res["closed_vs_fixed_aft_mm"])
    write(out/"door-gates.json", res)
    ok = all(v >= .15 for v in net.values())
    print("DOOR GATE", "PASS" if ok else "FAIL", net, flush=True)
    print("DOOR SEAM GATE", "PASS" if res["seam_wander_mm"] <= SEAM_WANDER_MAX else "FAIL", res["seam_wander_mm"], "cap", SEAM_WANDER_MAX, flush=True)
    if res["control_no_seam_cut"]["lower_mm"] < .15 and res["control_gear_fold_vs_closed_doors"]["lower_mm"] < .15:
        print("NEGATIVE CONTROL OK doors", res["control_no_seam_cut"]["lower_mm"], res["control_gear_fold_vs_closed_doors"]["lower_mm"], flush=True)


def roof_clip(src, out):
    """Clip the fair-07 roof cutter to keep >= 0.45 of skin under the closed OML."""
    from c3_axles import fold
    rec, J, C, L, B = datum()
    U = array_mesh(R/"open-wells-03/uncut-detailed-support.npz") ^ box((-2, -9, -2), (32, 9, 22))
    dirs = [np.array(d, float) for d in np.ndindex(3, 3, 3)]
    dirs = [(d-1)/np.linalg.norm(d-1) for d in dirs if np.any(d != 1)]
    er = U
    for d in dirs:  # 26-direction erosion: inside U and >= 0.45 from its surface (sampled)
        er = er ^ U.translate(tuple((SKIN_MIN+.07)*d))  # +0.07 covers the 26-direction sampling
    roof = array_mesh(src/"fair07-roof-cutter.npz")
    # roofclip2 ruling: the bay opening's front lip may move forward <= 0.25 (rotor pass at 93.5 deg)
    lipzone = box(LIP_ZONE[0], LIP_ZONE[1])
    clipped = (roof ^ er)+(roof ^ lipzone)
    outside = box((-1, -8, -1), (31, 8, 21))-U
    shell06 = union([array_mesh(ref(*s["mesh"])[0]) ^ box((-1, -7, -1), (30, 7, 20)) for s in rec["slots"].values()])
    lipcut = (shell06 ^ roof ^ lipzone)-er  # lip material removed within the skin band
    res = dict(source=ref(src/"fair07-roof-cutter.npz"), lip_zone=LIP_ZONE,
               volume_before_after=[roof.volume(), clipped.volume()],
               bodies_before_after=[len(roof.decompose()), len(clipped.decompose())],
               min_skin_mm=(clipped-lipzone).min_gap(outside, 1.), control_unclipped_min_skin_mm=roof.min_gap(outside, 1.),
               lip_removed_mm3=lipcut.volume(),
               lip_bounds=None if lipcut.is_empty() else np.round(np.r_[lipcut.bounding_box()], 3).tolist())
    if not lipcut.is_empty():
        b = np.r_[lipcut.bounding_box()]
        res["lip_edge_move_mm"] = float(b[3]-b[0])
    gear, _ = leg_part(J, B, bump=False, pins=False, arm=False)
    moving = gear+rotor_slop(B)
    res["fold_shell_clipped"] = fold(moving, shell06-clipped, J, Y, FOLD)
    res["fold_shell_clipped"]["net_mm"] = res["fold_shell_clipped"]["lower_mm"]-(PIN_FIT+SHAFT_PLAY)
    res["outline_change_mm3"] = ((shell06 ^ clipped) ^ (box((-1, -8, -1), (31, 8, 21))-er)).volume()
    save_mesh(out/"fair07-roof-cutter-clipped.npz", clipped)
    write(out/"roofclip.json", res)
    print("ROOFCLIP", res, flush=True)
    ok = (res["min_skin_mm"] >= SKIN_MIN and res["fold_shell_clipped"]["net_mm"] >= .15
          and res.get("lip_edge_move_mm", 0.) <= LIP_MOVE_MAX)
    print("SKIN GATE", "PASS" if ok else "FAIL", res["min_skin_mm"], res["fold_shell_clipped"]["net_mm"], flush=True)
    if res["control_unclipped_min_skin_mm"] < SKIN_MIN-.1:
        print("NEGATIVE CONTROL OK skin (unclipped)", res["control_unclipped_min_skin_mm"], flush=True)


def figure(out):
    from PIL import Image, ImageDraw
    g = build(out)
    J, B = g["J"], g["B"]
    rot = rotor_env().translate(B)
    stow = turn(J, FOLD)
    items = [("host", g["host"], (150, 150, 150)), ("leg", g["leg"], (200, 60, 40)),
             ("rotor", rot, (40, 40, 40)), ("leg stowed", place(g["leg"], stow), (230, 150, 120)),
             ("rotor stowed", place(rot, stow), (120, 120, 120))]
    k, x0, z1 = 40, 0., 18.
    panels = []
    for y in (0., 1.0):
        im = Image.new("RGB", (int(28*k), int(20*k)), "white")
        dr = ImageDraw.Draw(im)
        for name, m, col in items:
            cs = m.rotate((-90, 0, 0)).slice(-y)
            for pl in cs.to_polygons():
                pts = [((px-x0)*k, (z1-pz)*k) for px, pz in pl]
                if len(pts) > 2:
                    dr.polygon(pts, outline=col)
        dr.text((10, 10), f"SG01 nose {out.name}, section y={y:+.1f} mm (x aft ->, z up); grey host, red leg deployed, "
                          f"pale leg stowed {FOLD} deg, black/grey N1 envelope", fill="black")
        panels.append(im)
    W = Image.new("RGB", (panels[0].width, 2*panels[0].height), "white")
    for i, im in enumerate(panels):
        W.paste(im, (0, i*im.height))
    W.save(out/"section.png")


def rotor_slop(B):
    """N1 envelope at every shaft position in its 0.23 bore play (9 poses)."""
    rot = rotor_env()
    poses = [np.zeros(3), MOUTH_DROP*np.r_[1., 0, 0]]+[SHAFT_PLAY*np.array([np.cos(a), 0, np.sin(a)])
                           for a in np.linspace(0, 2*np.pi, 16, endpoint=False)]
    return union([rot.translate(B+d) for d in poses])


def gates(out):
    from c3_axles import fold
    from c3_interfaces import sweep
    t0 = __import__("time").time()
    g = build(out)
    J, B, L, host = g["J"], g["B"], g["L"], g["host"]
    if abs(host.volume()-read(out/"parts.json")["parts"]["host"]["volume_mm3"]) > 1e-6:
        raise ValueError("stale host export")
    rec = g["rec"]
    shell06 = union([array_mesh(ref(*s["mesh"])[0]) ^ box((-1, -7, -1), (30, 7, 20))
                   for s in rec["slots"].values()])
    roof = array_mesh(out/"fair07-roof-cutter.npz")
    relief = shell06 ^ roof
    shell = shell06-roof
    bare, _ = leg_part(J, B, bump=False, pins=False)
    # v4: the detent arm/spoke are the cam pair (detent gate); fold gate on the rest
    gear, _ = leg_part(J, B, bump=False, pins=False, arm=False)
    moving = gear+rotor_slop(B)
    res = {}
    log = lambda *a: print(f"[{__import__('time').time()-t0:6.1f}s]", *a, flush=True)
    res["roof_relief_fair07"] = dict(volume_mm3=relief.volume(), bounds=np.round(np.r_[relief.bounding_box()], 3).tolist(),
                                     bodies=len(relief.decompose()))
    stock = g["stock"]
    zone = box((-1, -7, 12.), (30, 7, 20))
    outer = (box((-1, -7, -1), (30, 7, 20))-stock) ^ zone
    res["roof_relief_fair07"]["min_wall_to_oml_above_z12_mm"] = (roof ^ zone).min_gap(outer, 2.)
    res["roof_relief_fair07"]["shell_bodies_before_after"] = [len(shell06.decompose()), len((shell06-roof).decompose())]
    log("roof relief", res["roof_relief_fair07"])
    play = PIN_FIT+SHAFT_PLAY
    res["fold_host"] = fold(moving, g["nopad"], J, Y, FOLD); log("fold host", res["fold_host"])
    res["fold_shell"] = fold(moving, shell, J, Y, FOLD); log("fold shell", res["fold_shell"])
    res["fold_shell_fair06_unrelieved"] = fold(moving, shell06, J, Y, FOLD); log("fold shell06", res["fold_shell_fair06_unrelieved"])
    res["fold_arm_host_info"] = fold(bare-gear, g["nopad"], J, Y, FOLD); log("fold arm (cam pair)", res["fold_arm_host_info"])
    for k in ("fold_host", "fold_shell"):
        res[k]["play_subtracted_mm"] = play
        res[k]["net_mm"] = res[k]["lower_mm"]-play
    # control: v3 relief (in-plane 0.20) must fail the play-subtracted gate
    g3 = build(out, gap_f=GAP)
    res["control_v3_relief"] = fold(moving, g3["nopad"], J, Y, FOLD)
    res["control_v3_relief"]["net_mm"] = res["control_v3_relief"]["lower_mm"]-play
    log("control v3 relief", res["control_v3_relief"])
    res["seated_leg_gap_mm"] = g["leg"].min_gap(host, .6)
    res["pin_bore_radial_mm"] = PIN_FIT
    # control 1: journal path filled -> fold must fail
    res["control_filled_journal"] = fold(moving, g["filled"], J, Y, FOLD)
    res["control_filled_journal"]["max_overlap_mm3"] = max(
        (place(moving, turn(J, a)) ^ g["filled"]).volume() for a in np.linspace(0, FOLD, 25))
    log("control filled", res["control_filled_journal"])
    # down-stop: load moment sign and first-contact angle in the load direction
    tau = -(L[0]-J[0])
    def contact(h):
        for a in np.arange(0., -12.01, -.1):
            if (place(bare, turn(J, a)) ^ h).volume() > 1e-6:
                return round(float(a), 2)
        return None
    res["stop"] = dict(tau_y_per_N=tau, gap_at_0_mm=place(bare, turn(J, 0.)).min_gap(host, .6),
                       contact_deg=contact(host), control_nopad_contact_deg=contact(g["nopad"]))
    log("stop", res["stop"])
    # detent: bump in notches at 0 and FOLD, rides the cam between
    bump = slab(circ(J[[0, 2]]+BUMP_AT*psi_dir(BUMP_PSI), BUMP_R, 48), -SLAB, SLAB)
    res["detent"] = dict(
        notch_gap_0=place(bump, turn(J, 0.)).min_gap(host, .6),
        notch_gap_stow=place(bump, turn(J, FOLD)).min_gap(host, .6),
        cam_overlap_mm3={a: (place(bump, turn(J, a)) ^ host).volume() for a in (15., 60., 105.)},
        control_no_notch_mm3=(place(bump, turn(J, 0.)) ^ g["nonotch"]).volume(),
        interference_mm=BUMP_AT+BUMP_R-(ARM_RO+GAP))
    log("detent", res["detent"])
    # insertion: leg into host from below, rotor into the open saddle
    res["insert_leg"] = sweep(g["leg"], host, [0, 0, -19]); log("insert leg", res["insert_leg"])
    res["insert_leg_without_pins"] = sweep(bare+bump, host, [0, 0, -19]); log("insert bare", res["insert_leg_without_pins"])
    rot = rotor_env().translate(B)
    res["insert_rotor"] = sweep(rot, g["leg"], [5, 0, 0]); log("insert rotor", res["insert_rotor"])
    res["snap"] = dict(trunnion_mm_per_side=PIN_RO-LIP_HW, saddle_mm_per_side_nominal=SHAFT_R-MOUTH_W,
                       saddle_mm_per_side_deposit=SHAFT_DEP-MOUTH_W, mouth_drop_mm=MOUTH_DROP)
    ok = (res["fold_host"]["net_mm"] >= .15 and res["fold_shell"]["net_mm"] >= .15)
    nc = (res["control_filled_journal"]["lower_mm"] < 0 and res["control_filled_journal"]["max_overlap_mm3"] > .05
          and res["control_v3_relief"]["net_mm"] < .10)
    stop_ok = res["stop"]["contact_deg"] is not None and res["stop"]["contact_deg"] > -3. and (
        res["stop"]["control_nopad_contact_deg"] is None or res["stop"]["control_nopad_contact_deg"] <= -3.)
    det_ok = res["detent"]["control_no_notch_mm3"] > 0 and min(res["detent"]["cam_overlap_mm3"].values()) > 0
    res["verdict"] = dict(fold=ok, control=nc, stop=stop_ok, detent=det_ok)
    write(out/"gates.json", res)
    print("FOLD GATE", "PASS" if ok else "FAIL", "net (lower - 0.15 trunnion - 0.15 bore)",
          res["fold_host"]["net_mm"], res["fold_shell"]["net_mm"])
    if nc and stop_ok and det_ok:
        print("NEGATIVE CONTROL OK", res["control_filled_journal"]["lower_mm"], res["control_v3_relief"]["net_mm"],
              res["stop"]["control_nopad_contact_deg"], res["detent"]["control_no_notch_mm3"])


def bearing_check(out, shift=0.):
    """c3_cradle.bearing() pattern: deposited saddle beads vs every N1 slab
    (outer radius over full rotation, +/-0.20 axial float), shaft centred.
    shift (mm) offsets the bore centre outward to make the negative control."""
    import io
    import zipfile
    import shapely as sh
    from c3_axles import envelopes
    from coupon_paths import parse_gcode
    with zipfile.ZipFile(out/"slice/sliced.3mf") as z, z.open("Metadata/plate_1.gcode") as s:
        layers, _ = parse_gcode(io.TextIOWrapper(s))
    row = read(out/"slice/layout.json")["leg"]
    B = np.array(read(out/"parts.json")["B"])
    rot = Rotation.from_euler("xyz", row["rotation"], degrees=True)
    centre3 = rot.apply(B)+row["offset"]
    axis = rot.apply([0, 1, 0])
    if abs(axis[2]) < 1-1e-9:
        raise ValueError("saddle axis not vertical")
    rows = envelopes(R/"paired-04")[1]
    lay = read(R/"paired-04/axles.json")["layout"]["N1"]
    half = (lay["pitch"]+lay["width"])/2
    slabs = rows["N1"]["outer_by_layer"]
    centre = sh.Point(centre3[:2]+shift*np.array([1., 0.]))
    gaps = []
    for i, layer in enumerate(layers, 1):
        lo, hi = sorted(axis[2]*(np.array([layer.z-layer.h, layer.z])-centre3[2]))
        if lo > SAD_HW+.2 or hi < -SAD_HW-.2:
            continue
        bs = [b for b in layer.beads if not b.auxiliary and b.path.distance(centre) < 2.25]
        if not bs:
            continue
        stock = sh.union_all(sh.buffer([b.path for b in bs],
                   [(b.radius+b.error)/np.cos(np.pi/64) for b in bs], quad_segs=16))
        d = stock.distance(centre)
        for j, low, high, radius in slabs:
            dy = max(0., lo-(high-half+.20), low-half-.20-hi)
            gaps.append(((np.hypot(dy, max(0., d-radius)) if dy else d-radius), i, j, d, radius))
    if not gaps:
        raise ValueError("missing saddle")
    g = min(gaps)
    return dict(gap_mm=g[0], layer=g[1], axle_layer=g[2], deposited_bore_mm=g[3],
                shaft_radius_mm=g[4], saddle_layers=len({x[1] for x in gaps}))


def slice_unit(out, which="gear"):
    import io
    import zipfile
    import shapely as sh
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2_geometry import solid
    from c3_cradle import components, conditioned
    from c3_slice import SET, groups, meta, putzip
    from coupon_paths import parse_gcode
    from coupon_slice import BS

    dst = out/("slice" if which == "gear" else "slice-"+which)
    dst.mkdir(exist_ok=False)
    poses = dict(host=(180, 0, 0), leg=(-90, 0, 0), rotor=(0, 0, 0))
    if which == "doors":
        poses = {"host": (180, 0, 0), "door-stbd": (180, 0, 0), "door-port": (180, 0, 0)}
    if which == "doorsonly":  # doors3: host cannot be conditioned (float32 self-crossings), slice the doors alone
        poses = {"door-stbd": (180, 0, 0), "door-port": (180, 0, 0)}
    supports = dict(support_type="normal(auto)", support_style="snug",
                    support_on_build_plate_only="0", support_remove_small_overhang="0",
                    support_threshold_angle="40", support_top_z_distance="0.24",
                    support_object_xy_distance="0.22", support_interface_spacing="0.2")
    src = dict(host=array_mesh(out/"host.npz"), leg=array_mesh(out/"leg.npz"),
               rotor=solid(out/"rotor-N1.stl")) if which == "gear" else {}
    centres = dict(host=(110, 128), leg=(140, 128), rotor=(156, 128))
    if which in ("doors", "doorsonly"):
        src = {k: array_mesh(out/f"{k}.npz") for k in poses}
        ax = read(out/"door-axis.json")  # doors4: outer face down, hinge axis horizontal (pins/barrels on the lug plates)
        for k, sy in (("door-stbd", 1.), ("door-port", -1.)):
            av, ev = np.array(ax["a"])*[1, sy, 1], np.array(ax["e3"])*[1, sy, 1]
            poses[k] = Rotation.from_euler("x", sy*DOOR_ROLL, degrees=True).as_matrix()@np.array([av, np.cross(ev, av), ev])
        centres = {"host": (110, 128), "door-stbd": (140, 128), "door-port": (156, 128)}
    objects, spec, layout = [], {}, {}
    for i, (name, part) in enumerate(src.items()):
        m = (conditioned(part, simplify=.00012) if name != "rotor" else part)
        m = m.transform(np.c_[poses[name], np.zeros(3)]) if np.ndim(poses[name]) == 2 else m.rotate(poses[name])
        b = np.array(m.bounding_box()).reshape(2, 3)
        centre = np.array(centres[name], float)
        off = np.r_[centre-b[:, :2].mean(0), -b[0, 2]]
        stl = encode(dst/(name+".stl"), *arr(m.translate(off)))
        layout[name] = dict(rotation=np.asarray(poses[name]).tolist(), offset=off.tolist(), centre=centre.tolist(), stl=stl)
        objects.append(dict(path=stl[0], count=1, filaments=[1], assemble_index=[i+1]))
        opts = dict(wall_loops="3", brim_type="outer_only", brim_width="2")
        if name != "rotor":
            opts.update(enable_support="1", **supports)
        if name == "leg":
            opts.update(support_object_xy_distance="0.34", support_line_width="0.35")
        spec[str(i+1)] = dict(name=name, extruder=1, settings=opts)
    write(dst/"plates.json", dict(plates=[dict(plate_name="A380 SG01 nose", need_arrange=False, objects=objects)]))
    write(dst/"objects.json", spec)
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    previous = dst/"registered.3mf"
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", elefant_foot_compensation="0.05", **supports)
        putzip(previous, z, {SET: json.dumps(process).encode()})

    def footprint(beads):
        return sh.union_all(sh.buffer([q.path for q in beads], [q.radius-q.error for q in beads], quad_segs=16))

    target = dst/"sliced.3mf"
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", target, previous])
    cost, = plate_costs(target)[0]
    warning = read(dst/"result.json")["sliced_plates"][0]["warning_message"]
    with zipfile.ZipFile(target) as z:
        owners = groups(z)[2]
        if set(owners) != set(poses):
            raise ValueError("changed parts")
        for item in spec.values():
            obj = owners[item["name"]][0]
            if meta(obj, "extruder") != "1" or any(meta(obj, k) != v for k, v in item["settings"].items()):
                raise ValueError(("changed settings", item["name"]))
        with z.open("Metadata/plate_1.gcode") as stream:
            layers, _ = parse_gcode(io.TextIOWrapper(stream))
    last, sup, errors, beds, contacts, wkts = sh.Polygon(), [], [], {}, [], []
    pieces = {k: [] for k in layout}
    for i, layer in enumerate(layers, 1):
        obj = footprint([q for q in layer.beads if not q.auxiliary])
        support = footprint([q for q in layer.beads if "support" in q.feature.lower()])
        if obj.intersection(support).area > 0:
            contacts.append((i, obj.intersection(support).area))
        for p in sh.get_parts(obj):
            c = np.asarray(p.centroid.coords[0])
            name = min(layout, key=lambda n: np.linalg.norm(np.asarray(layout[n]["centre"])-c))
            pieces[name].append((i, p))
            if i == 1:
                beds[name] = beds.get(name, 0.)+p.area
            elif not p.intersection(last).area and not any(p.intersection(t).area for t in sup[-3:]):
                errors.append([name, i, p.area, p.bounds])
                wkts.append([name, i, p.wkt])
        last = obj
        sup.append(support)
    comps = {k: int(components(rows)) for k, rows in pieces.items()}
    res = dict(project=ref(target), cost=cost, warning=warning, isolated=errors, bed=beds,
               support_overlap=contacts, components=comps, layers=len(layers), isolated_wkt=wkts)
    write(dst/"starts.json", res)
    print("SLICE", cost, "isolated", len(errors), errors[:6], "components", comps, "bed", list(beds),
          "support overlaps", contacts[:4], "warning", warning, flush=True)
    ok = not errors and not warning and set(beds) == set(poses) and all(v == 1 for v in comps.values()) and not contacts
    print("SLICE GATE", "PASS" if ok else "FAIL", flush=True)


if __name__ == "__main__":
    main()
