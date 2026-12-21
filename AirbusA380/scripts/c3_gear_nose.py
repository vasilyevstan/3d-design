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
                nopad=nopad, nonotch=nonotch, filled=filled, blk=blk, roof=union(fold_cuts),
                cuts=cuts, padm=padm, notches=notches)  # N2: the kit-07g cut set, reused by n2_bay_cutter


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
    elif mode == "n2doors":
        n2_doors_main(out)
    elif mode == "n2build":
        n2_build(out)
    elif mode == "n2gates":
        n2_gates(out)
    elif mode == "n2fold":
        n2_fold(out, Path(sys.argv[3]))
    elif mode == "n2print":
        n2_print(out, sys.argv[3] if len(sys.argv) > 3 else "n2")
    elif mode == "n2brace":  # G2-print control: the ruled 39 deg drag brace (critic) on the strut
        leg, J, Bj = n2_leg(brace=((13.20, 5.40), 39, 2.80))
        export(out, "leg-brace39", leg)
        st = slab(md.CrossSection.batch_hull([circ((13.20, 5.40), .275, 32), circ((13.20-2.8*np.cos(np.deg2rad(39)), 5.40+2.8*np.sin(np.deg2rad(39))), .275, 32)]), -.275, .275)
        export(out, "brace-only", st.translate((0, 0, -PIN_FIT)))
        write(out/"brace.json", dict(angle=39, start=[13.20, 5.40], length=2.8))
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
    if which in ("n2", "n2k", "n2b"):  # N2: leg inverted (strut vertical; links/boss self-supporting); n2k = kit-07g leg pose (control)
        poses = {"leg": (-90, 0, 0) if which == "n2k" else (180, 0, 0), "rotor": (0, 0, 0)}
    if which == "doorsonly":  # doors3: host cannot be conditioned (float32 self-crossings), slice the doors alone
        poses = {"door-stbd": (180, 0, 0), "door-port": (180, 0, 0)}
    supports = dict(support_type="normal(auto)", support_style="snug",
                    support_on_build_plate_only="0", support_remove_small_overhang="0",
                    support_threshold_angle="40", support_top_z_distance="0.24",
                    support_object_xy_distance="0.22", support_interface_spacing="0.2")
    src = dict(host=array_mesh(out/"host.npz"), leg=array_mesh(out/"leg.npz"),
               rotor=solid(out/"rotor-N1.stl")) if which == "gear" else {}
    centres = dict(host=(110, 128), leg=(140, 128), rotor=(156, 128))
    if which in ("n2", "n2k", "n2b"):
        src = dict(leg=array_mesh(out/("leg-brace39.npz" if which == "n2b" else "leg.npz")), rotor=array_mesh(out/"rotor.npz"))
    if which in ("doors", "doorsonly"):
        src = {k: array_mesh(out/f"{k}.npz") for k in poses}
        ax = read(out/"door-axis.json")  # doors4: outer face down, hinge axis horizontal (pins/barrels on the lug plates)
        for k, sy in (("door-stbd", 1.), ("door-port", -1.)):
            av, ev = np.array(ax["a"])*[1, sy, 1], np.array(ax["e3"])*[1, sy, 1]
            poses[k] = Rotation.from_euler("x", sy*DOOR_ROLL, degrees=True).as_matrix()@np.array([av, np.cross(ev, av), ev])
        centres = {"host": (110, 128), "door-stbd": (140, 128), "door-port": (156, 128)}
    if which == "n2doors":  # 00:45 doors: four captive doors alone, outer face UP (clean visible skin; bosses/ribs on the supported inner side)
        names = ["door-stbd", "door-port", "door-aft-stbd", "door-aft-port"]
        src = {k: array_mesh(out/f"{k}.npz") for k in names}  # 02:20: simplify(.001) made the fwd door fail conditioned() (collapsed faces)
        poses, centres = {}, {}
        for k, c in zip(names, ((118, 122), (118, 136), (138, 122), (138, 136))):
            ax = read(out/("door-aft-axis.json" if "aft" in k else "door-axis.json"))
            ax = {q: (np.array(v) if isinstance(v, list) else v) for q, v in ax.items()}
            ax["A0"] = ax["P0"]
            _, up, _ = n2a_frame(ax, .5*(ax["sf"]+ax["sa"]))
            sy = -1. if "port" in k else 1.
            av, ev = ax["a"]*[1, sy, 1], -up*[1, sy, 1]
            poses[k] = np.array([av, np.cross(ev, av), ev])
            if "aft" not in k and __import__("os").environ.get("N2_FWD_PRINT", "axis") == "axis":
                # 03:43 Run 7: fwd doors stand on their flat front face (normal a), hinge axis vertical, so the 0.60-long
                # bosses print as R0.85 annuli instead of 0.60-wide single-bead strips (lobe islands L5/L6 outer-face-up)
                poses[k] = np.array([np.cross(ev, av), ev, av])
            centres[k] = c
    objects, spec, layout = [], {}, {}
    for i, (name, part) in enumerate(src.items()):
        m = (conditioned(part, simplify=.00012) if name != "rotor" else part)
        m = m.transform(np.c_[poses[name], np.zeros(3)]) if np.ndim(poses[name]) == 2 else m.rotate(poses[name])
        if which == "n2doors" and "aft" in name and __import__("os").environ.get("N2_AFT_PIN", "1") == "1":
            # 04:01 Run 7: the inboard-aft panel corner (inner face, outer face up) starts mid-air at print z 0.84 (L7 island
            # 0.146 mm2, deterministic). LESSONS "back a floating start": a Ø0.8 snip-off pin from the bed to the corner start
            # +0.15, 0.35 in from both edges, on the hidden inner face; print-only (snip before assembly), both aft doors
            b = np.array(m.bounding_box()).reshape(2, 3)
            cx, cy = b[1, 0]-.35, (b[0, 1]+.35 if "port" in name else b[1, 1]-.35)
            hit = md.Manifold.cylinder(b[1, 2]-b[0, 2]+2., .40, .40, 32).translate((cx, cy, b[0, 2]-1.)) ^ m
            zt = hit.bounding_box()[2]+.15
            m = union([m, md.Manifold.cylinder(zt-b[0, 2], .40, .40, 32).translate((cx, cy, b[0, 2]))])
            pin_air = (np.asarray(poses[name]).T@np.array([cx, cy, .5*(b[0, 2]+zt)])).round(3).tolist()
            print("AFT DOOR SNIP PIN", name, "print h %.3f" % (zt-b[0, 2]), "aircraft centre", pin_air, flush=True)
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
    per_door = {}
    pieces = {k: [] for k in layout}
    for i, layer in enumerate(layers, 1):
        obj = footprint([q for q in layer.beads if not q.auxiliary])
        support = footprint([q for q in layer.beads if "support" in q.feature.lower()])
        inter = obj.intersection(support)
        if inter.area > 0:
            contacts.append((i, inter.area))
            for q in sh.get_parts(inter):   # 04:16 ruling: support overlap bounded per door
                c = np.asarray(q.centroid.coords[0])
                nm = min(layout, key=lambda n: np.linalg.norm(np.asarray(layout[n]["centre"])-c))
                per_door[nm] = per_door.get(nm, 0.)+q.area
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
    bound = .01   # 04:16 ruling: layer-1 support overlap accepted up to 0.01 mm2 per door
    def overlap_ok(per):
        return max(per.values(), default=0.) <= bound
    worst = max(per_door.values(), default=0.)
    print("SUPPORT-OVERLAP per door max %.4f mm2 <= %.2f %s" % (worst, bound, "PASS" if overlap_ok(per_door) else "FAIL"),
          {k: round(v, 4) for k, v in per_door.items()}, flush=True)
    ctl = dict(per_door or {next(iter(layout)): 0.}); k0 = max(ctl, key=ctl.get); ctl[k0] = .02
    print("SUPPORT-OVERLAP control %s = 0.02 mm2: %s" % (k0, "FAIL NEGATIVE CONTROL OK" if not overlap_ok(ctl) else "PASS CONTROL BROKEN"), flush=True)
    write(dst/"support-overlap.json", dict(per_door=per_door, bound_mm2=bound, control=ctl, control_fails=not overlap_ok(ctl)))
    ok = not errors and not warning and set(beds) == set(poses) and all(v == 1 for v in comps.values()) and overlap_ok(per_door)
    print("SLICE GATE", "PASS" if ok else "FAIL", flush=True)


# ---------------------------------------------------------------- N2 (amendment N2-R): strut + R22 wheel pair on the kit-07g pivot
N2_AXLE = np.array([13.67, 0., 1.75])     # installed loaded axle centre (ruling datum)
N2_RAKE = 1.8                             # deg, aft-bottom
N2_AX_R, N2_CLR, N2_LIP = .375, .20, .12  # axle R, journal radial clearance, snap lip per side
N2_BORE = N2_AX_R+N2_CLR                  # 0.575
N2_MOUTH = N2_AX_R-N2_LIP                 # mouth half-width 0.255, mouth faces down (print-up when inverted)
# Conductor decision 02:00 (fix 1): wheel gap 1.50 -> 0.86 on the same axle (tyre faces |y| 0.43..1.63, pair 3.88 -> 3.24);
# tyre width 1.20, OD and hubs unchanged. try1h values: yi .75, yo 1.95, block half-width .60, piston R0.36 down to z 2.20.
N2_TYRE = dict(R=1.746, yi=.43, yo=1.63, sh=.25, flat=.10, dish_r=.80, dish_d=.40, bevel=.20, cap_r=.30, cap_h=.15)
N2_BLK_HY = float(__import__("os").environ.get("N2_BLK_HY", ".27"))                           # journal block half-width (0.54 >= 0.45 ruled; 0.16 to the tyre inner faces)
N2_BLK_HX = float(__import__("os").environ.get("N2_BLK_HX", "1.05"))  # 05:21 N03: x 12.62-14.72 (R <= 1.60 from the axle); was 1.55
# 02:00: block half-length 1.05 -> 1.35 so the 0.54-wide fork walls slice as real beads
                                          # (1.05: 0.54 x 0.62 islands, Bambu dropped the z 10.40 layer); inside the tyre disc
N2_ZB_MIN = float(__import__("os").environ.get("N2_ZB_MIN", ".585"))  # 05:21 N03: block bottom z >= 0.585 installed
N2_STEP_Z = float(__import__("os").environ.get("N2_STEP_Z", "3.65"))  # 05:21 N03: 0.54 -> 0.72 step starts z 3.65 installed (3.50 pose)
N2_PIST_LO = dict(r=.27, rx=.598, bx=.60, z1=3.40, zt=2.64)  # 02:50: rect ends z 3.40 (round R0.36 from 3.50 = tyre top: G2b run
                                          # >= 1.00 with dX <= 0.80 outside the window); bx .60 = rect: fork-wall shoulder k 1.45 -> 1.69
                                          # (L81 island: fork fwd wall min length 0.64 -> 0.88 per layer, walls >= 0.45 kept)
N2_PIST_LO_1N = dict(r=.27, rx=.60, bx=.39, z1=3.75)  # 02:38 C2: rect 1.20 (x) x 0.54 (y) (coupon-thin prints it every layer); bx = block shoulder top  # piston 0.78 x 0.54 (rectangle, 02:15) between the tyres (round R0.27 had no medial axis:
                                          # Bambu dropped its layers, try1k isolated islands), R0.36 round above the tyres


def n2_axis_x(z):
    """installed strut axis x at height z (axis through the loaded journal centre, rake aft-bottom)."""
    zc = N2_AXLE[2]-N2_CLR
    return N2_AXLE[0]-(z-zc)*np.tan(np.deg2rad(N2_RAKE))


def n2_cyl(z0, z1, r, n=48, sx=1., sy=1.):
    """cylinder (or ellipse sx, sy) along the raked strut axis between installed heights z0..z1."""
    c = md.Manifold.cylinder(z1-z0, r, r, n).scale((sx, sy, 1.))
    zc = N2_AXLE[2]-N2_CLR
    c = c.translate((0, 0, z0-zc)).rotate((0, -N2_RAKE, 0))
    return c.translate((N2_AXLE[0], 0, zc))


# N4 ruling N-2/N-3/N-7 (02:15): piston 1.00 x 0.54 (Y 0.80 impossible at track 2.06: tyre gap 0.86, float stop 0.16),
# boss = block inside R1.25 of the installed axle (bottom 0.585 kept: snap lip 0.45 below the bore/mouth junction z 1.035),
# open aft torque link "<" apex x 15.25 z 3.10 arms 0.58 (y 0.54), forward steering bar 0.55 at 46 deg to x 12.195,
# drag brace 0.55 (13.40,4.60)->(12.00,6.60) with a 51 deg knee back to the upper fitting (print root; no free start).
N4_NOSE = dict(pist=dict(r=.27, rx=.50, bx=.50, z1=3.40, zt=2.64), boss_r=1.25,
               link=[(14.15, 4.25), (14.95, 3.10), (14.30, 2.10)], link_r=.29, link_hy=.27,  # 02:50 v7: apex centre 14.95 (xmax 15.24 >= 15.20), arms 55/57 deg (v5 46 deg: support 0.0094; v6 root in the collar shoulder: 0.0378)
               bar=[(13.10, 4.68), (12.47, 4.03)], bar_r=.275,
               brace=[(13.40, 4.60), (12.00, 6.60)], knee=[(12.00, 6.60), (12.85, 7.65)], brace_r=.275)


def n4_feature(n4, k, r=None, hy=None):
    """one N4 strut feature (installed frame): hull of circles in x-z along the polyline, extruded |y| <= hy."""
    pts, r = n4[k], r or n4.get(k+"_r", n4.get("brace_r"))
    hy = hy or n4.get(k+"_hy", r)
    return union([slab(md.CrossSection.batch_hull([circ(a, r, 48), circ(b, r, 48)]), -hy, hy) for a, b in zip(pts[:-1], pts[1:])])


def n2_strut(blk_hy=N2_BLK_HY, boss=False, links=True, brace=None, n4=None):  # 23:42: faired boss still drew support (try1g 0.0144 mm2) -> deleted, disclosed
    """N2-2 strut in the INSTALLED loaded frame (trunnion seated up, axle on top of its bore)."""
    zc = N2_AXLE[2]-N2_CLR                       # journal centre 1.55
    J = datum()[1]+np.array([0, 0, PIN_FIT])     # installed (loaded) pivot
    parts = [n2_cyl(4.70, J[2], .56)]            # upper fitting R0.56 up into the kit-07g hub
    # steering collar 1.50 x 1.60, 0.10 chamfer below, 45 deg shoulder to the fitting above (print-underside inverted)
    parts.append(md.Manifold.batch_hull([n2_cyl(3.90, 3.901, .65, 64, 1.50/1.60*.75/.65*1.6/1.5, 1.), n2_cyl(4.00, 4.71, .5, 64, 1.50, 1.60)]))
    parts.append(md.Manifold.batch_hull([n2_cyl(4.70, 4.71, .5, 64, 1.50, 1.60), n2_cyl(4.99, 5.00, .56)]))  # N2-2 fallback 3: shoulders >= 50 deg
    pl = n4["pist"] if n4 else N2_PIST_LO  # 02:00: piston R0.36 above the tyres, R0.27 between them (0.16 to the tyre inner faces), 45 deg step
    # 02:15: between the tyres a 0.78 x 0.54 rectangle (coupon-thin: Bambu Arachne drops 0.54-minor ellipses/circles in most
    # layers; the 1.20 x 0.54 rectangle printed every layer). n2_cyl with n=4 rotated 45 deg = a box along the raked axis.
    ell = dict(r=pl["rx"]*np.sqrt(2.), sy=pl["r"]/pl["rx"])
    sq = lambda z0, z1: n2_cyl(z0, z1, 1., 4)  # unit-ish diamond -> rescaled below
    rect = lambda z0, z1: (md.Manifold.cube((2*pl["rx"], 2*pl["r"], z1-z0)).translate((-pl["rx"], -pl["r"], z0-(N2_AXLE[2]-N2_CLR)))
                           .rotate((0, -N2_RAKE, 0)).translate((N2_AXLE[0], 0, N2_AXLE[2]-N2_CLR)))
    zs = max(N2_STEP_Z, pl["z1"])  # 05:21 N03: rect 1.20 ends z1 (window); rect n circle R0.36 (0.72 x 0.54) up to zs, 45 deg step above
    if zs > pl["z1"]+1e-6:
        mid = lambda z0, z1: rect(z0, z1)^n2_cyl(z0-.001, z1+.001, .36)
        parts += [n2_cyl(zs+.09, 4.00, .36), rect(2.20, pl["z1"]), mid(pl["z1"]-.001, zs),
                  md.Manifold.batch_hull([mid(zs-.01, zs), n2_cyl(zs+.09, zs+.10, .36)])]
    else:
        parts += [n2_cyl(pl["z1"]+.09, 4.00, .36), rect(2.20, pl["z1"]),
                  md.Manifold.batch_hull([rect(pl["z1"]-.01, pl["z1"]), n2_cyl(pl["z1"]+.09, pl["z1"]+.10, .36)])]
    # journal block x +-1.00, |y| <= blk_hy, 45 deg hull to the piston (print-underside when inverted)
    hx = N2_BLK_HX                               # block half-length (try1h 1.05; 02:00 gap 0.86: 1.35, see N2_BLK_HX)
    bx0, bx1 = N2_AXLE[0]-hx, N2_AXLE[0]+hx
    zb = zc-np.sqrt(N2_BORE**2-N2_MOUTH**2)-.45  # lip >= 0.45 below the bore at the mouth
    zb = max(zb, N2_ZB_MIN)  # 05:21 N03: ruled z >= 0.585 (formula 0.5846)
    k = (N2_BORE+.45)*np.sqrt(2.)                # 45 deg shoulder tangent to the bore + 0.45 wall: |dx| + dz = k
    top, zt = zc+k-hx, zc+k-.36
    if "zt" in pl:  # 02:50: 45 deg shoulder from the rect corner (x +-bx at zt, below the G2b window): thicker fork walls
        zt = pl["zt"]
        k = zt-zc+pl["bx"]
        top = zc+k-hx
    blk = md.Manifold.batch_hull([box((bx0, -blk_hy, zb+.25), (bx1, blk_hy, top)), box((bx0+.25, -blk_hy, zb), (bx1-.25, blk_hy, zb+.3)),
                                  box((N2_AXLE[0]-pl["bx"], -min(blk_hy, pl["r"]), zt-.01), (N2_AXLE[0]+pl["bx"], min(blk_hy, pl["r"]), zt))])  # x +-0.39 keeps the 0.45 shoulder wall
    rd = float(__import__("os").environ.get("N2_BLK_DISC", "0"))  # 05:21 N03 variant: block inside R rd of the axle, installed AND pose (+0.15) frames
    if rd:
        blk = blk ^ slab(circ((N2_AXLE[0], N2_AXLE[2]), rd, 128), -2., 2.) ^ slab(circ((N2_AXLE[0], N2_AXLE[2]+PIN_FIT), rd, 128), -2., 2.)
    if n4 and n4.get("boss_r"):  # N-2 boss: block inside R boss_r of the installed axle centre
        bz = zc if n4.get("boss_at_bore") else N2_AXLE[2]  # 02:50 v4: concentric with the bore (v3 at the axle: fork wall 0.65, Bambu dropped L86)
        blk = blk ^ slab(circ((N2_AXLE[0], bz), n4["boss_r"], 128), -2., 2.)
    jr = md.CrossSection.circle(N2_BORE, 64).translate((N2_AXLE[0], zc))+md.CrossSection.square((2*N2_MOUTH, 5.)).translate((N2_AXLE[0]-N2_MOUTH, zc-5.))
    parts.append(blk-slab(jr, -2., 2.))
    if boss == "fair":  # 23:42 decision: boss faired into the collar, one convex hull (no valley lines) of the boss
        # base (front corners r0.40), the whole collar and the fitting circle at z 5.00: every print-underside face >= 45 deg
        foot = md.CrossSection.batch_hull([circ((12.65, .25), .40, 48), circ((12.65, -.25), .40, 48),
                                           md.CrossSection.square((.01, 1.30)).translate((13.29, -.65))])
        parts.append(md.Manifold.batch_hull([foot.extrude(.05).translate((0, 0, 4.10)), n2_cyl(4.00, 4.71, .5, 64, 1.50, 1.60),
                                             n2_cyl(4.99, 5.00, .56)]))
    elif boss:  # lamp/tow boss x 12.25-12.90, z 4.10-4.60, |y| <= .65; 45 deg fairing on its print-underside (aircraft top)
        parts.append(md.Manifold.batch_hull([box((12.25, -.65, 4.10), (13.30, .65, 4.15)), box((13.10, -.30, 5.29), (13.30, .30, 5.30))]))  # 53.5 deg wedge
    if n4:
        for k in ("link", "bar", "brace", "knee"):
            if n4.get(k):
                parts.append(n4_feature(n4, k))
        links = False
    if links:  # torque links: (14.15,4.05)->(14.85,3.05)->(14.05,2.05), arm 0.48 in-plane x 0.50 in y, open triangle
        pts = [(14.15, 4.05), (14.85, 3.05), (14.20, 2.05)]  # 02:50: lower end 14.05 -> 14.20 so the lower arm clears the
                                                              # 1.20 rect in the G2b window (z 2.65: 0.07 gap), still joins below
        arms = [md.CrossSection.batch_hull([circ(a, .24, 32), circ(b, .24, 32)]) for a, b in zip(pts[:-1], pts[1:])]
        parts.append(slab(arms[0]+arms[1], -.25, .25))
    if brace:  # brace stub control (ruling control: 39 deg brace)
        (x0, z0), ang, L = brace
        a = np.deg2rad(ang)
        parts.append(slab(md.CrossSection.batch_hull([circ((x0, z0), .275, 32), circ((x0-L*np.cos(a), z0+L*np.sin(a)), .275, 32)]), -.275, .275))
    return union(parts), zc, J


def n2_leg(blk_hy=N2_BLK_HY, **kw):
    """kit-07g pivot hub, detent arm/bump, trunnion pins and ears + the N2 strut; LEG frame (installed - PIN_FIT)."""
    rec, J, C, L, B = datum()
    p = leg_profiles(J, B)
    j = p["j"]
    body = p["hub"]+p["arm"]+p["spoke"]
    parts = [slab(body, -SLAB, SLAB), slab(circ(j+BUMP_AT*psi_dir(BUMP_PSI), BUMP_R, 48), -SLAB, SLAB)]
    slot = poly([j+(-PIN_SLOT/2, 0), j+(PIN_SLOT/2, 0), j+(PIN_SLOT/2, 2), j+(-PIN_SLOT/2, 2)])
    c = circ(j, PIN_RO)-circ(j, PIN_RI)-slot
    parts.append(sym(c, SLAB-.01, PIN_Y))
    parts.append(sym(p["ear"]+c, *EAR_Y))
    st, zc, Ji = n2_strut(blk_hy, **kw)
    leg = union(parts+[st.translate((0, 0, -PIN_FIT))])
    Bj = np.array([N2_AXLE[0], 0., zc-PIN_FIT])  # journal centre, leg frame
    return leg, J, Bj


def n2_rotor(flat=True):
    """R22 twin-wheel axle pair, axle along y at the origin. Charcoal, one body; prints on its treads (flat down)."""
    t = N2_TYRE
    R0, yi, yo, sh = t["R"], t["yi"], t["yo"], t["sh"]
    arc = lambda c, a0, a1: [(c[0]+sh*np.cos(a), c[1]+sh*np.sin(a)) for a in np.linspace(a0, a1, 9)]
    prof = [(0., yi), (R0-sh, yi)]+arc((R0-sh, yi+sh), -np.pi/2, 0.)[1:]+arc((R0-sh, yo-sh), 0., np.pi/2)[1:]
    dr = t["dish_r"]+t["bevel"]
    prof += [(dr, yo), (t["dish_r"], yo-t["bevel"]), (t["dish_r"], yo-t["dish_d"]), (t["cap_r"], yo-t["dish_d"]),
             (t["cap_r"], yo-t["dish_d"]+t["cap_h"]), (0., yo-t["dish_d"]+t["cap_h"])]
    tyre = md.Manifold.revolve(md.CrossSection([np.array(prof)]), 96).rotate((-90, 0, 0))
    axle = md.Manifold.cylinder(2*(yi+.05), N2_AX_R, N2_AX_R, 48).translate((0, 0, -(yi+.05))).rotate((-90, 0, 0))
    rot = union([tyre, tyre.mirror((0, 1, 0)), axle])
    if flat:
        rot = rot-box((-3, -3, -3), (3, 3, -(R0-t["flat"])))
    return rot


def n2_sections(m, z, axis_pt=None):
    cs = m.slice(float(z))
    comps = cs.decompose()
    if axis_pt is not None:
        comps = [c for c in comps if (c ^ md.CrossSection.circle(.01, 8).translate(tuple(axis_pt))).area() > 0]
    if not comps:
        return None
    b = np.array(union_cs(comps).bounds())
    return dict(dX=float(b[2]-b[0]), dY=float(b[3]-b[1]), xmax=float(b[2]))


def union_cs(cs):
    return md.CrossSection.batch_boolean(list(cs), md.OpType.Add)


def n2_g2(leg_inst, x_axle=N2_AXLE[0]):
    """G2 a-d on an installed-frame leg."""
    r = {}
    a = [n2_sections(leg_inst, z) for z in np.arange(5.5, 6.501, .1)]
    rnd = [leg_inst.slice(float(z)).area()/(np.pi/4*s["dX"]*s["dY"]) for z, s in zip(np.arange(5.5, 6.501, .1), a)]
    r["a"] = dict(max_dX_dY=max(abs(s["dX"]-s["dY"]) for s in a), dia=[min(s["dY"] for s in a), max(s["dY"] for s in a)],
                  roundness=[float(min(rnd)), float(max(rnd))])  # area / ellipse area: circle 1.00, square 1.27 (added: a square passes |dX-dY|)
    r["a"]["pass"] = bool(r["a"]["max_dX_dY"] <= .10 and 1.05 <= r["a"]["dia"][0] and r["a"]["dia"][1] <= 1.20 and .95 <= min(rnd) and max(rnd) <= 1.05)
    # 23:42 decision: window z 2.65-3.50 (above the journal-block print chamfer) + exposed piston length >= 1.00 at dia <= 0.80
    # decision 02:50: the window z 2.65-3.50 is inside the tyre silhouette (side view hides the piston dX): dY <= 0.80,
    # cylinder dia - dY >= 0.30, over >= 1.00 of length; dX <= 1.20 allowed inside the window only (0.80 elsewhere)
    W0, W1 = 2.65, 3.50
    b = [n2_sections(leg_inst, z, (n2_axis_x(z), 0.)) for z in np.arange(W0, W1+.001, .05)]
    dp = max(s["dY"] if s else 9. for s in b)
    dxw = max(s["dX"] if s else 9. for s in b)
    zs = np.arange(1.80, 5.001, .01)
    lim = lambda z: 1.20 if W0-1e-6 <= z <= W1+1e-6 else .80
    thin = [bool(q) and q["dY"] <= .80 and q["dX"] <= lim(z) for z, q in ((z, n2_sections(leg_inst, z, (n2_axis_x(z), 0.))) for z in zs)]
    run, best, z0 = 0, (0., None), None
    for z, t in zip(zs, thin):
        run = run+1 if t else 0
        if run == 1:
            z0 = z
        if run and (run-1)*.01 > best[0]:
            best = ((run-1)*.01, [round(float(z0), 2), round(float(z), 2)])
    r["b"] = dict(piston_dia=dp, piston_dX_window=dxw, step=r["a"]["dia"][0]-dp, piston_len=float(best[0]), piston_z=best[1],
                  pass_=bool(dp <= .80 and dxw <= 1.20 and r["a"]["dia"][0]-dp >= .30 and best[0] >= 1.00))
    c = [n2_sections(leg_inst, z) for z in np.arange(2.9, 3.201, .05)]
    pr = min(s["xmax"] for s in c)-x_axle
    r["c"] = dict(aft_projection=pr, pass_=bool(pr >= .95))
    d = [n2_sections(leg_inst, z) for z in np.arange(4.2, 4.601, .05)]
    r["d"] = dict(collar_dY=min(s["dY"] for s in d), pass_=bool(min(s["dY"] for s in d) >= 1.45))
    return r


def n2_thin(m, lo, hi, r=.2249, step=.05):
    """G2(e)/G4 wall: section opening in z/x/y families; returns worst thin area per family (0 = none < 2r)."""
    fams = {"z": (np.eye(4)[:3], 2), "x": (np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0.]]), 0),
            "y": (np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0.]]), 1)}
    out = {}
    for k, (M, ax) in fams.items():
        hm = m.transform(M)
        worst = (0., None)
        for h in np.arange(lo[ax]+step/2, hi[ax], step):
            P = hm.slice(float(h))
            if P.area() < 1e-9:
                continue
            th = P-P.offset(-r, md.JoinType.Round).offset(r+.10, md.JoinType.Round)  # +0.10: convex-corner slivers are not walls
            if th.area() > worst[0]:
                worst = (th.area(), (round(float(h), 3), np.round(th.bounds(), 3).tolist()))
        out[k] = worst
    return out


def n2_wall(m, lo, hi, tmin=.45, tol=.005):
    """G2(e): inward ray along -normal from every face centre in [lo, hi]; a wall/rod is thinner than tmin when the
    ray exits through a face whose normal is anti-parallel (dot < -0.7). Corner/grazing hits are not walls."""
    import trimesh
    v, f = arr(m)
    tm = trimesh.Trimesh(v, f, process=False)
    c, n = tm.triangles_center, tm.face_normals
    sel = np.all((c >= lo) & (c <= hi), 1) & (tm.area_faces > 1e-7)
    o = c[sel]-n[sel]*1e-4
    loc, ri, ti = tm.ray.intersects_location(o, -n[sel], multiple_hits=False)
    t = np.linalg.norm(loc-o[ri], axis=1)
    dot = np.einsum("ij,ij->i", n[sel][ri], n[ti])
    bad = (t < tmin-tol) & (dot < -.7)
    worst = int(np.argmin(np.where(bad, t, 9.))) if bad.any() else None
    return dict(faces=int(sel.sum()), thin=int(bad.sum()), min_t=float(t[dot < -.7].min()),
                witness=(o[ri][worst].round(3).tolist(), float(t[worst])) if worst is not None else None)


def n2_g3(rot):
    """G3 on a rotor in its own frame (axle along y)."""
    ys = np.arange(-2.2, 2.2001, .01)
    rad = []
    for y in ys:
        cs = rot.transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0.]])).slice(float(y))
        pts = [np.asarray(p) for p in cs.to_polygons()]
        rad.append(max((np.hypot(p[:, 0], p[:, 1]).max() for p in pts if len(p)), default=0.))
    rad = np.array(rad)
    on = ys[rad >= 1.50]
    stb, prt = on[on > 0], on[on < 0]
    W = [float(stb.max()-stb.min()), float(prt.max()-prt.min())] if len(stb) and len(prt) else [0., 0.]
    gap = float(stb.min()-prt.max()) if len(stb) and len(prt) else 9.
    tot = float(on.max()-on.min()) if len(on) else 0.
    yq = .8*N2_TYRE["yi"]  # no cone/skirt between the tyres: radius at 0.8 of the inner face (try1h: |y| 0.60)
    r06 = float(max(rad[np.argmin(abs(ys-yq))], rad[np.argmin(abs(ys+yq))]))
    g0, t0 = 2*N2_TYRE["yi"], 2*N2_TYRE["yo"]  # 02:00 targets 0.86 / 3.24; same tolerances as the 1.50 / 3.88 windows
    ok = all(1.15 <= w <= 1.28 for w in W) and g0-.05 <= gap <= g0+.20 and t0-.08 <= tot <= t0+.32 and r06 <= .55
    return dict(W=W, gap=gap, total=tot, r_at_y060=r06, pass_=bool(ok))


def n2_roll(leg, Bj, rot, fl=0.):
    """G3-roll: rotor 0-330 deg about its axle x 9 positions in the radial bore play; min gap to the leg.
    fl > 0 (05:21 N03): also axial float y +-fl; at the float positions the thrust slab |y| <= N2_BLK_HY+0.005 (block and
    rect sides = the axial stop faces, links |y| .25) is excluded: the gap is measured to all leg material outboard of it."""
    if fl:
        out = leg^box((-50, N2_BLK_HY+.005, -50), (50, 50, 50))
        out = out+out.mirror((0, 1, 0))
        g = n2_roll(leg, Bj, rot)
        for dy in (-fl, fl):
            g = min(g, n2_roll(out, Bj+np.array([0, dy, 0]), rot))
        return g
    play = N2_BORE-N2_AX_R
    offs = [np.zeros(3)]+[play*np.array([np.cos(a), 0, np.sin(a)]) for a in np.linspace(0, 2*np.pi, 8, endpoint=False)]
    g = 9.
    rot = rot-md.Manifold.cylinder(2*N2_TYRE["yi"]+.002, N2_AX_R+.002, N2_AX_R+.002, 64).translate((0, 0, -N2_TYRE["yi"]-.001)).rotate((-90, 0, 0))  # tyres only: the axle rides in the bore
    for ang in range(0, 360, 30):
        rr = rot.rotate((0, ang, 0))
        for d in offs:
            g = min(g, rr.translate(Bj+d).min_gap(leg, .6))
    return g


def n2_build(out):
    out.mkdir(parents=True, exist_ok=True)
    t0 = __import__("time").time()
    log = lambda *a: print(f"[{__import__('time').time()-t0:6.1f}s]", *a, flush=True)
    leg, J, Bj = n2_leg()
    rot = n2_rotor()
    log("leg", leg.volume(), "bodies", len(leg.decompose()), "rotor", rot.volume(), len(rot.decompose()))
    parts = dict(leg=export(out, "leg", leg), rotor=export(out, "rotor", rot))
    write(out/"parts.json", dict(parts=parts, J=J.tolist(), Bj=Bj.tolist(), axle_installed=N2_AXLE.tolist(), rake_deg=N2_RAKE,
                                 bore_R=N2_BORE, mouth_hw=N2_MOUTH, tyre=N2_TYRE, block_hy=N2_BLK_HY))
    return leg, J, Bj, rot


def n2_gates(out):
    t0 = __import__("time").time()
    log = lambda *a: print(f"[{__import__('time').time()-t0:6.1f}s]", *a, flush=True)
    leg, J, Bj, rot = array_mesh(out/"leg.npz"), *[np.array(read(out/"parts.json")[k]) for k in ("J", "Bj")], array_mesh(out/"rotor.npz")
    inst = leg.translate((0, 0, PIN_FIT))
    res = {}
    res["G2"] = g = n2_g2(inst)
    ax_top, ax_bot = np.array([n2_axis_x(7.6), 7.6]), np.array([n2_axis_x(4.95), 4.95])
    g["rake_deg"] = float(np.rad2deg(np.arctan2(ax_bot[0]-ax_top[0], ax_top[1]-ax_bot[1])))
    # measured rake from the fitting section centres at z 5.0 and 7.5
    cz = [np.mean(np.array(inst.slice(z).bounds()).reshape(2, 2), 0) for z in (5.6, 7.4)]
    g["rake_measured_deg"] = float(np.rad2deg(np.arctan2(cz[0][0]-cz[1][0], 1.8)))
    log("G2", g)
    ctl = array_mesh(R/"pose-09g/down/N-leg.npz")
    cb = np.array(ctl.bounding_box())
    xa = float(np.mean(np.array(array_mesh(R/"pose-09g/down/N1.npz").bounding_box()).reshape(2, 3)[:, 0]))
    try:
        res["G2_control_pose09g"] = c = n2_g2(ctl, xa)
    except Exception as e:  # noqa
        res["G2_control_pose09g"] = c = dict(error=repr(e))
    log("G2 control", c)
    # 02:50 control: a dY 0.90 piston section in the window must fail G2(b)
    zc9 = (2.65+3.50)/2
    cb9 = n2_g2(inst+box((n2_axis_x(zc9)-.30, -.45, 2.60), (n2_axis_x(zc9)+.30, .45, 3.55)))["b"]
    res["G2b_control_dY090"] = cb9
    log("G2b control dY0.90", cb9)
    # (e) walls of the new strut (below the hub), installed frame
    lo, hi = np.array([11.0, -1.0, 0.0]), np.array([15.5, 1.0, J[2]-1.0+PIN_FIT])
    res["G2e"] = e = n2_wall(inst, lo, hi)
    log("G2e", e)
    rod = inst+box((14.0, -.15, 3.0), (15.4, .15, 3.30))  # control: a 0.30 rod on the piston
    res["G2e_control_rod030"] = n2_wall(rod, lo, np.array([15.5, 1.0, hi[2]]))
    res["G3"] = n2_g3(rot); log("G3", res["G3"])
    n1 = array_mesh(R/"pose-09g/down/N1.npz")
    nb = np.array(n1.bounding_box()).reshape(2, 3).mean(0)
    res["G3_control_pose09g_N1"] = n2_g3(n1.translate(-nb)); log("G3 control", res["G3_control_pose09g_N1"])
    res["G3roll_gap"] = n2_roll(leg, Bj, rot); log("G3-roll", res["G3roll_gap"])
    wide, _, _ = n2_leg(blk_hy=N2_TYRE["yi"])  # control: block flush with the tyre inner faces (try1h: 0.75)
    res["G3roll_control_block150"] = n2_roll(wide, Bj, rot); log("G3-roll control", res["G3roll_control_block150"])
    res["leg_bodies"], res["rotor_bodies"] = len(leg.decompose()), len(rot.decompose())
    # 05:21 N03: G3-roll with axial float +-0.15; block R <= 1.60 from the axle and z >= 0.585; new leg subset of the old
    def blk_r(m):  # m: LEG frame; installed = +PIN_FIT; pose (c3_gear_pose places leg.npz as is) = leg frame
        v = np.asarray((m^box((10.5, -1.2, -1.), (17., 1.2, 2.64-PIN_FIT))).to_mesh().vert_properties)[:, :3]
        ri = np.hypot(v[:, 0]-N2_AXLE[0], v[:, 2]+PIN_FIT-N2_AXLE[2]).max()
        rp = np.hypot(v[:, 0]-N2_AXLE[0], v[:, 2]-N2_AXLE[2]).max()
        return dict(R_installed=float(ri), R_pose=float(rp), zmin_installed=float(v[:, 2].min()+PIN_FIT), zmin_pose=float(v[:, 2].min()),
                    x=[float(v[:, 0].min()), float(v[:, 0].max())],
                    pass_=bool(max(ri, rp) <= 1.60+1e-6 and v[:, 2].min()+PIN_FIT >= .585-1e-6))
    res["G3roll_float015"] = n2_roll(leg, Bj, rot, .15); log("G3-roll float", res["G3roll_float015"])
    res["BLK"] = blk_r(leg); log("BLK", res["BLK"])
    import os
    if os.environ.get("N2_OLD_LEG"):
        old = array_mesh(Path(os.environ["N2_OLD_LEG"]))
        res["G3roll_float015_control_old"] = n2_roll(old, Bj, rot, .15)
        res["BLK_control_old"] = blk_r(old)
        res["subset_new_minus_old_mm3"] = (leg-old).volume()
        res["old_minus_new_mm3"] = (old-leg).volume()
        log("old", res["G3roll_float015_control_old"], res["BLK_control_old"], res["subset_new_minus_old_mm3"])
    write(out/"gates-g2g3.json", res)
    ok2 = g["a"]["pass"] and g["b"]["pass_"] and g["c"]["pass_"] and g["d"]["pass_"] and 1.5 <= g["rake_measured_deg"] <= 2.1
    print("G2 GATE", "PASS" if ok2 else "FAIL", "a dXdY %.3f dia %s round %s | b(z2.65-3.50, 02:50) piston dY %.3f dX %.3f step %.3f len %.2f %s | c aft %.3f | d collar %.3f | rake %.2f" % (
        g["a"]["max_dX_dY"], np.round(g["a"]["dia"], 3).tolist(), np.round(g["a"]["roundness"], 3).tolist(), g["b"]["piston_dia"], g["b"]["piston_dX_window"], g["b"]["step"], g["b"]["piston_len"], g["b"]["piston_z"], g["c"]["aft_projection"],
        g["d"]["collar_dY"], g["rake_measured_deg"]), flush=True)
    print("NEGATIVE CONTROL OK" if not cb9["pass_"] else "CONTROL DID NOT FAIL", "G2b dY 0.90 piston: dY %.3f dX %.3f len %.2f" % (cb9["piston_dia"], cb9["piston_dX_window"], cb9["piston_len"]), flush=True)
    if "error" not in c:
        fails = [k for k in "abcd" if not (c[k].get("pass") if k == "a" else c[k]["pass_"])]
        print("NEGATIVE CONTROL OK" if len(fails) == 4 else "CONTROL DID NOT FAIL ALL", "G2 pose-09g N-leg fails", fails, flush=True)
    print("G2e GATE", "PASS" if not e["thin"] else "FAIL", "faces %d thin<0.45 %d min wall %.3f witness %s" % (e["faces"], e["thin"], e["min_t"], e["witness"]), flush=True)
    ce = res["G2e_control_rod030"]
    print("NEGATIVE CONTROL OK" if ce["thin"] and ce["min_t"] < .35 else "CONTROL DID NOT FAIL", "G2e 0.30 rod thin faces %d min %.3f" % (ce["thin"], ce["min_t"]), flush=True)
    g3 = res["G3"]
    print("G3 GATE", "PASS" if g3["pass_"] else "FAIL", "W %s gap %.3f total %.3f r(|y|.60) %.3f" % (np.round(g3["W"], 3).tolist(), g3["gap"], g3["total"], g3["r_at_y060"]), flush=True)
    c3 = res["G3_control_pose09g_N1"]
    print("NEGATIVE CONTROL OK" if not c3["pass_"] else "CONTROL DID NOT FAIL", "G3 pose-09g N1 W %s gap %.3f r %.3f" % (np.round(c3["W"], 3).tolist(), c3["gap"], c3["r_at_y060"]), flush=True)
    print("G3-ROLL GATE", "PASS" if res["G3roll_gap"] >= .15-1e-6 else "FAIL", "min gap %.4f (360 deg x 9 float positions)" % res["G3roll_gap"], flush=True)
    print("NEGATIVE CONTROL OK" if res["G3roll_control_block150"] < .15-1e-6 else "CONTROL DID NOT FAIL", "G3-roll block 1.50 gap %.4f" % res["G3roll_control_block150"], flush=True)
    print("G3-ROLL FLOAT GATE", "PASS" if res["G3roll_float015"] >= .15-1e-6 else "FAIL", "min gap %.4f (360 deg x 9 play x y float 0/+-0.15; thrust slab |y|<=%.3f excluded at float)" % (res["G3roll_float015"], N2_BLK_HY+.005), flush=True)
    bk = res["BLK"]
    print("BLOCK-R GATE", "PASS" if bk["pass_"] else "FAIL", "x %.3f-%.3f max R %.3f installed / %.3f pose (<=1.60) zmin %.3f installed / %.3f pose (>=0.585 installed) clr %.2f lip %.2f" % (
        *bk["x"], bk["R_installed"], bk["R_pose"], bk["zmin_installed"], bk["zmin_pose"], N2_CLR, N2_LIP), flush=True)
    if "BLK_control_old" in res:
        co, cg = res["BLK_control_old"], res["G3roll_float015_control_old"]
        print("NEGATIVE CONTROL OK" if not co["pass_"] else "CONTROL DID NOT FAIL", "BLOCK-R try1p block: max R %.3f installed / %.3f pose" % (co["R_installed"], co["R_pose"]), flush=True)
        print("NEGATIVE CONTROL OK" if cg < .15-1e-6 else "CONTROL DID NOT FAIL", "G3-roll float try1p (step z 3.40): gap %.4f" % cg, flush=True)
        print("SUBSET", "PASS" if res["subset_new_minus_old_mm3"] < 1e-4 else "FAIL", "new - try1p leg %.6f mm3 (old - new %.4f mm3)" % (res["subset_new_minus_old_mm3"], res["old_minus_new_mm3"]), flush=True)


def n2_print(out, which="n2"):
    """G2-print / G3-print on the sliced G-code: support beads under the torque links and the lamp boss (plate
    footprint of each feature, every layer below its top), tyre first-layer contact, axle-bridge anchoring."""
    import io
    import zipfile
    import shapely as sh
    from coupon_paths import parse_gcode
    dst = out/("slice-"+which)
    lay = read(dst/"layout.json")
    with zipfile.ZipFile(dst/"sliced.3mf") as z, z.open("Metadata/plate_1.gcode") as stream:
        layers, _ = parse_gcode(io.TextIOWrapper(stream))
    F = lambda bs: sh.union_all(sh.buffer([q.path for q in bs], [q.radius for q in bs], quad_segs=8)) if bs else sh.Polygon()
    leg = lay["leg"]
    feats = dict(links=box((13.80, -.26, 1.80-PIN_FIT), (15.10, .26, 4.30-PIN_FIT)),
                 boss=box((12.25, -.66, 4.10-PIN_FIT), (12.95, .66, 5.01-PIN_FIT)))  # boss forward of the collar/fitting
    if (out/"brace.json").exists() and which == "n2b":
        feats["brace"] = array_mesh(out/"brace-only.npz")
    res = {}
    for k, m in feats.items():
        m = m.rotate(tuple(leg["rotation"])).translate(tuple(leg["offset"]))
        b = np.array(m.bounding_box()).reshape(2, 3)
        # support ON the feature: the feature's own deposited section in layer i (object beads inside the feature's
        # plate section at that z) overlapped by support beads of layers i-1..i-3 (top z distance 0.24 = 1-2 layers)
        L, n, sups = 0., [], []
        for i, layer in enumerate(layers, 1):
            sup = F([q for q in layer.beads if "support" in q.feature.lower()])
            if b[0, 2]-.01 <= layer.z <= b[1, 2]+.01:
                sec = m.slice(float(layer.z-layer.h/2))
                fs = sh.union_all([sh.Polygon(np.asarray(q)) for q in sec.to_polygons() if len(q) > 2]) if sec.area() > 0 else sh.Polygon()
                obj = F([q for q in layer.beads if not q.auxiliary and "support" not in q.feature.lower()]).intersection(fs.buffer(.05))
                a = sum(obj.intersection(t).area for t in sups[-3:])
                if a > 1e-4:
                    L += a; n.append(i)
            sups.append(sup)
        res[k] = dict(support_contact_mm2=round(L, 4), layers=n[:3]+n[-2:], z=[float(b[0, 2]), float(b[1, 2])])
    rot = lay["rotor"]
    c = np.array(rot["centre"])
    l1 = F([q for q in layers[0].beads if not q.auxiliary and q.feature.lower() not in ("skirt", "brim") and "brim" not in q.feature.lower()])
    parts = [p for p in sh.get_parts(l1) if np.linalg.norm(np.asarray(p.centroid.coords[0])-c) < 3.]
    tyres = sorted([(round(p.bounds[2]-p.bounds[0], 3), round(p.bounds[3]-p.bounds[1], 3)) for p in parts])
    res["tyre_first_layer_xy"] = tyres
    # axle bridge: first layer with rotor material at the axle centre; must be one piece reaching both tyres
    br = None
    for i, layer in enumerate(layers, 1):
        o = F([q for q in layer.beads if not q.auxiliary and "brim" not in q.feature.lower() and "skirt" not in q.feature.lower()])
        hit = [p for p in sh.get_parts(o) if p.buffer(0).contains(sh.Point(*c))]
        if hit:
            p = hit[0]; y0, y1 = p.bounds[1]-c[1], p.bounds[3]-c[1]
            br = dict(layer=i, z=layer.z, y_span=[round(y0, 3), round(y1, 3)], both=bool(y0 < -N2_TYRE["yi"]-.1 and y1 > N2_TYRE["yi"]+.1))
            break
    res["axle_bridge"] = br
    write(dst/"print-gates.json", res)
    sup_ok = all(res[k]["support_contact_mm2"] <= .003 for k in feats)
    print("G2-PRINT", which, "PASS" if sup_ok else "FAIL", {k: res[k] for k in feats}, flush=True)
    ok3 = len(tyres) == 2 and all(min(t) >= .6 for t in tyres) and br and br["both"]
    print("G3-PRINT", which, "PASS" if ok3 else "FAIL", "tyre L1 contact", tyres, "bridge", br, flush=True)
    return res


def n2_fold(out, host_dir):
    """kit-07g retraction re-run with the N2 strut + R22 wheels: fold sweep vs the host (net of trunnion play),
    stowed wheels vs the closed doors (control: tyres lowered 0.20), seated gap."""
    from c3_axles import fold
    leg, J, Bj = array_mesh(out/"leg.npz"), *[np.array(read(out/"parts.json")[k]) for k in ("J", "Bj")]
    rot = array_mesh(out/"rotor.npz")
    play = N2_BORE-N2_AX_R
    slop = union([rot.translate(Bj+play*np.array([np.cos(a), 0, np.sin(a)])) for a in np.linspace(0, 2*np.pi, 8, endpoint=False)]+[rot.translate(Bj)])
    st, _, _ = n2_strut()
    strut = st.translate((0, 0, -PIN_FIT)) ^ box((-50, -5, -5), (50, 5, J[2]-HUB_R-.05))
    host = array_mesh(host_dir/"host.npz")
    doors = union([array_mesh(host_dir/f"door-{k}.npz") for k in ("stbd", "port")])
    res = {}
    for k, m in (("strut", strut), ("wheels", slop)):
        res[f"fold_{k}_host"] = r = fold(m, host, J, Y, FOLD)
        r["net_mm"] = r["lower_mm"]-PIN_FIT
        print("fold", k, r, flush=True)
    stow = lambda m: place(m, turn(J, FOLD))
    res["stowed_wheels_doors_closed_mm"] = stow(slop).min_gap(doors, 1.)
    res["stowed_strut_doors_closed_mm"] = stow(strut).min_gap(doors, 1.)
    res["control_tyres_lowered_020_mm"] = (stow(slop).translate((0, 0, -.20))).min_gap(doors, 1.)
    res["stowed_wheels_doors_closed_full_mm"] = g = stow(slop).min_gap(doors, 4.)
    import trimesh
    dv, df = arr(doors)
    wv = np.asarray(arr(stow(slop))[0])
    from scipy.spatial import cKDTree
    ds = trimesh.Trimesh(dv, df, process=False).sample(300000)
    dist, j = cKDTree(ds).query(wv)
    cp = ds[j]
    i = int(np.argmin(dist))
    u = (cp[i]-wv[i])/dist[i]
    res["stowed_witness"] = dict(wheel=wv[i].round(3).tolist(), door=cp[i].round(3).tolist(), dir=u.round(3).tolist(), d=float(dist[i]))
    res["control_tyres_lowered_gap_minus_010_mm"] = stow(slop).translate(tuple(u*(g-.10))).min_gap(doors, 1.)
    big = union([rot.scale((1.172, 1., 1.172)).translate(Bj+play*np.array([np.cos(a), 0, np.sin(a)])) for a in np.linspace(0, 2*np.pi, 8, endpoint=False)])
    res["control_fold_tyre_R2046"] = r = fold(big, host, J, Y, FOLD)
    r["net_mm"] = r["lower_mm"]-PIN_FIT
    res["host_dir"] = str(host_dir)
    write(out/"fold-n2.json", res)
    net = min(res["fold_strut_host"]["net_mm"], res["fold_wheels_host"]["net_mm"])
    print("FOLD GATE", "PASS" if net >= .15 else "FAIL", "net %.3f (strut %.3f wheels %.3f, trunnion play %.2f subtracted; wheel bore play in the slop)" % (
        net, res["fold_strut_host"]["net_mm"], res["fold_wheels_host"]["net_mm"], PIN_FIT), flush=True)
    sw = min(res["stowed_wheels_doors_closed_mm"], res["stowed_strut_doors_closed_mm"])-PIN_FIT
    print("UP-RETENTION GATE", "PASS" if sw >= .15 else "FAIL", "stowed to closed doors net %.3f (wheels %.3f strut %.3f)" % (
        sw, res["stowed_wheels_doors_closed_mm"], res["stowed_strut_doors_closed_mm"]), flush=True)
    c = res["control_tyres_lowered_020_mm"]-PIN_FIT
    print("NEGATIVE CONTROL OK" if c < .15 else "CONTROL DID NOT FAIL", "tyres lowered 0.20: net %.3f (stowed wheel-door gap %.3f)" % (c, res["stowed_wheels_doors_closed_full_mm"]), flush=True)
    c = res["control_tyres_lowered_gap_minus_010_mm"]-PIN_FIT
    print("NEGATIVE CONTROL OK" if c < .15 else "CONTROL DID NOT FAIL", "tyres moved toward the door by (gap-0.10) along the witness: net %.3f" % c, flush=True)
    c = res["control_fold_tyre_R2046"]["net_mm"]
    print("NEGATIVE CONTROL OK" if c < .15 else "CONTROL DID NOT FAIL", "fold with tyre R2.046 (+0.30): net %.3f" % c, flush=True)


# ---- N2-R R-A forward doors: two captive outward doors, hinge axis inside the skin ----
N2_FD = dict(x0=3.60, x1=9.60, yh=2.60, yc=.08, t=.45, h=.85, pin_r=.30, bore_r=.40, slot=.50, lug_y=2.15, lug_l=.45,
             pin_len=.60, end_gap=.15, open=90., stop=95., det_h=.10, det_arc=.40, det_ramp=15., clear=.15)


def n2_U():
    return array_mesh(R/"open-wells-03/uncut-detailed-support.npz") ^ box((0, -7, 3), (16, 7, 16))


def n2_fd_axis(U, yh=None, x0=None, x1=None, beta=1., h=None):
    """A at each door end: 0.85 along the inward OML normal (cross-section plane) from the edge corner E=(x, yh, OML)."""
    f = N2_FD
    yh, x0, x1 = yh or f["yh"], x0 or f["x0"], x1 or f["x1"]
    out = []
    for x in (x0, x1):
        z = _probe_oml(U, x, yh)
        s = (_probe_oml(U, x, yh+.05)-_probe_oml(U, x, yh-.05))/.10
        n = np.array([0., -s*beta, 1.])/np.hypot(1., s*beta)  # beta 1: local inward normal; 0: ruled vertical (y_h, OML+0.85)
        E = np.array([x, yh, z])
        out.append((E, E+(h or f["h"])*n, float(np.arctan(s))))
    (E0, A0, a0), (E1, A1, a1) = out
    return dict(E0=E0, A0=A0, al0=a0, E1=E1, A1=A1, al1=a1, a=(A1-A0)/np.linalg.norm(A1-A0), yh=yh, x0=x0, x1=x1)


def n2_ax_at(ax, x):
    return ax["A0"]+(x-ax["A0"][0])/ax["a"][0]*ax["a"]


def n2_edge_half(ax, w=(0., 7.), u=(-4., 4.), xr=None):
    """inboard half of the door edge surface: the plane through A(x) and E(x) (twisting linearly with x)."""
    xa, xb = xr or (ax["x0"]-1.2, ax["x1"]+1.2)
    b = box((xa, w[0], u[0]), (xb, w[1], u[1])).refine(16)
    def warp(v):
        t = (v[:, 0]-ax["x0"])/(ax["x1"]-ax["x0"])
        al = ax["al0"]+t*(ax["al1"]-ax["al0"])
        A = ax["A0"][None, :]+t[:, None]*(ax["A1"]-ax["A0"])[None, :]
        er = np.c_[np.zeros_like(al), np.sin(al), -np.cos(al)]
        ei = np.c_[np.zeros_like(al), -np.cos(al), -np.sin(al)]
        o = A+v[:, 2:3]*er+v[:, 1:2]*ei
        o[:, 0] = v[:, 0]
        return o
    return b.warp_batch(warp)


def n2_shell(U, t, xr, yr=(-.5, 4.5)):
    Uc = U ^ box((xr[0], yr[0], 5.), (xr[1], yr[1], 13.))
    sh = []
    for th in range(-10, 61, 10):
        for ph in (-20, -10, 0, 10, 20):
            th_, ph_ = np.deg2rad(th), np.deg2rad(ph)
            sh.append(Uc.translate(tuple(t*np.array([np.sin(ph_), -np.sin(th_)*np.cos(ph_), np.cos(th_)*np.cos(ph_)]))))
    inner = md.Manifold.batch_boolean(sh, md.OpType.Intersect)
    return Uc-inner


def n2_fwd_doors(out, U=None, yh=None, x0=None, detent=True, beta=1.):
    """stbd door (closed) + mirrored port door; pins on the axis; returns the parts and the axis record."""
    f = N2_FD
    U = U if U is not None else n2_U()
    ax = n2_fd_axis(U, yh, x0, beta=beta)
    x0, x1, yh = ax["x0"], ax["x1"], ax["yh"]
    shell = n2_shell(U, f["t"], (x0-.8, x1+.8))
    H = n2_edge_half(ax)
    panel = shell ^ H ^ box((x0, f["yc"], 5.), (x1, 5., 13.))
    a = ax["a"]
    def cyl(xa, xb, r):
        P = n2_ax_at(ax, xa)
        return _cyl(P, a, r, (xb-xa)/a[0])
    lugs = []
    for xa, xb in ((x0, x0+f["lug_l"]), (x1-f["lug_l"], x1)):
        root = panel ^ box((xa, f["lug_y"], 5.), (xb, 5., 13.))
        lugs.append(md.Manifold.batch_hull([root, cyl(xa, xb, .45)]) ^ box((xa, -1, 5.), (xb, 5., 13.)))
    pins = cyl(x0-f["pin_len"], x0+.01, f["pin_r"])+cyl(x1-.01, x1+f["pin_len"], f["pin_r"])
    door = union([panel]+lugs+[pins])
    n = len(door.decompose())
    mirror = np.c_[np.diag([1., -1., 1.]), np.zeros(3)]
    return dict(door=door, door_p=door.transform(mirror), panel=panel, lugs=union(lugs), pins=pins, ax=ax, bodies=n, U=U)


def n2_open_sign(door, ax):
    P0 = ax["A0"]
    return 1. if place(door, axis_turn(P0, ax["a"], 10.)).bounding_box()[2] < door.bounding_box()[2] else -1.


def n2_doors_main(out):
    out.mkdir(parents=True, exist_ok=True)
    t0 = __import__("time").time()
    log = lambda *a: print(f"[{__import__('time').time()-t0:6.1f}s]", *a, flush=True)
    d = n2_fwd_doors(out)
    ax = d["ax"]
    sg = n2_open_sign(d["door"], ax)
    log("door bodies", d["bodies"], "vol", d["door"].volume(), "bbox", np.round(d["door"].bounding_box(), 3).tolist(), "open sign", sg)
    for k, m in (("door-stbd", d["door"]), ("door-port", d["door_p"])):
        save_mesh(out/f"{k}.npz", m)
        v, f = arr(m); encode(out/f"{k}.stl", v, f)
    op = place(d["door"], axis_turn(ax["A0"], ax["a"], sg*N2_FD["open"]))
    log("open 90 bbox", np.round(op.bounding_box(), 3).tolist())
    write(out/"door-axis.json", dict({k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in ax.items()}, open_sign=sg, open_deg=N2_FD["open"],
                                     stop_deg=N2_FD["stop"], spec=N2_FD))
    return d


def n2_gear(src):
    """try1h gear in the deployed pose: the whole leg (trunnion play is subtracted by the gates) and the rotor with its bore slop."""
    J, Bj = [np.array(read(src/"parts.json")[k]) for k in ("J", "Bj")]
    rot = array_mesh(src/"rotor.npz")
    play = N2_BORE-N2_AX_R
    slop = union([rot.translate(Bj+play*np.array([np.cos(a), 0, np.sin(a)])) for a in np.linspace(0, 2*np.pi, 8, endpoint=False)]+[rot.translate(Bj)])
    return array_mesh(src/"leg.npz"), slop, J


def n2_gear_sweep(src, out, step=.5):
    leg, slop, J = n2_gear(src)
    g = union([leg, slop])
    sw = union([place(g, turn(J, t)) for t in np.arange(0., FOLD+1e-9, step)]+[place(g, turn(J, FOLD))])
    save_mesh(out/"gear-sweep.npz", sw)
    print("gear sweep", np.round(sw.bounding_box(), 3).tolist(), "vol", sw.volume(), flush=True)
    return sw


# ---- Conductor decision 00:16 (option A): normal hinge axis (y_h 2.45), bearings at x 7.6-8.2 (bracket) and the aft end ----
# door: panel x 3.60-9.45 (cl) with end faces perpendicular to the axis, cantilevered forward; two door bosses R0.85 (full
# bores R0.40, 0.50 snap entry along one insertion vector v) on two body pins R0.30: the front pin on a body bracket web
# aft of the front boss, the aft pin in the end wall. Shut detent: radial rib on the aft boss into a 0.10 notch.
N2A = dict(yh=2.45, xf=3.60, xa=9.45, yc=.08, t=.45, boss_f=(7.60, 8.20), boss_a=.60, boss_r=.85, bore_r=.40,
           pin_r=.30, slot=.50, web_gap=.10, web_t=.45, web_phi=75., core_r=.47, grow=.19, ndir=14, front_gap=.152,
           det_phi=35., det_w=.10, det_out=.29, det_len=.30, ins=.90, ins_grow=.10, stop=95., step=2.5, det_free=15.)


def lbox(P, ex, ey, ez, lo, hi):
    return box(lo, hi).transform(np.ascontiguousarray(np.c_[ex, ey, ez, P]))


def n2a_frame(ax, s):
    """axis point at axial station s, up (inward normal at the hinge edge, perpendicular to a), e2 = up x a (outboard-up)."""
    a = ax["a"]
    P = ax["A0"]+s*a
    t = (P[0]-ax["x0"])/(ax["x1"]-ax["x0"])
    al = ax["al0"]+t*(ax["al1"]-ax["al0"])
    up = np.array([0., -np.sin(al), np.cos(al)])
    up = up-(up@a)*a
    up /= np.linalg.norm(up)
    return P, up, np.cross(up, a)


def n2a_dir(ax, s, phi):
    P, up, e2 = n2a_frame(ax, s)
    p = np.deg2rad(phi)
    return P, np.cos(p)*e2+np.sin(p)*up


def n2a_half(P, nrm, s=30.):
    rot = Rotation.align_vectors([nrm], [[0, 0, 1]])[0].as_matrix()
    return box((-s, -s, 0), (s, s, s)).transform(np.ascontiguousarray(np.c_[rot, P]))


def n2a_rib(ax, s0, s1, phi, r0, r1, w):
    """radial rib with a rounded tip: from r0 to r1 at angle phi, tangential width 2w, axial s0..s1; 45 deg chamfer below
    (print: door stands on its front face, axis vertical)."""
    a = ax["a"]
    P, d = n2a_dir(ax, s0, phi)
    t = np.cross(d, a)
    rib = lbox(P, t, d, a, (-w, r0, 0.), (w, r1-w, s1-s0))
    tip = _cyl(P+(r1-w)*d, a, w, s1-s0)
    foot = lbox(P-(r1-r0+.05)*a, t, d, a, (-w, r0, 0.), (w, r0+.05, .01))
    return md.Manifold.batch_hull([rib+tip, foot])


def n2a_boss(A0, a, s0, s1, r, cone=.40, rmin=.45):
    """boss cylinder s0..s1 with a 45 deg cone below s0 (r -> rmin over `cone`), so it prints with the axis vertical."""
    if cone <= 0:  # 01:25: no cone (doors print outer face up; the cone sat 0.11 from the wheel sweep)
        return _cyl(A0+s0*a, a, r, s1-s0)
    rot = Rotation.align_vectors([a], [[0, 0, 1]])[0].as_matrix()
    c = md.Manifold.cylinder(cone, rmin, r, 128).transform(np.ascontiguousarray(np.c_[rot, A0+(s0-cone)*a]))
    return _cyl(A0+s0*a, a, r, s1-s0)+c


def n2a_doors(U=None, detent=True, pin_x=None, f=None):
    f = f or N2A
    if f.get("pins"):
        return n2c4_doors(U, detent, f)
    U = U if U is not None else n2_U()
    axx = f.get("ax_x", (f["xf"], 9.60))
    ax = n2_fd_axis(U, yh=f["yh"], x0=axx[0], x1=axx[1], beta=f.get("beta", 1.), h=f.get("h"))  # beta 0: axis 0.85 straight up from the hinge edge
    a, A0 = ax["a"], ax["A0"]
    Pf = np.array([f["xf"], f["yc"], _probe_oml(U, f["xf"], f["yc"]+.02)])
    Pa = np.array([f["xa"], f["yc"], _probe_oml(U, f["xa"], f["yc"]+.02)])
    sf, sa = float((Pf-A0)@a), float((Pa-A0)@a)
    shell = n2_shell(U, f["t"], (f["xf"]-.8, f["xa"]+.8))
    panel = shell ^ n2_edge_half(ax) ^ box((0, f["yc"], 3.), (16, 6., 14.)) ^ n2a_half(Pf, a) ^ n2a_half(Pa, -a)
    panel = max(panel.decompose(), key=lambda m: m.volume())  # drop the shell's end-cap layer (x-clip face of n2_shell)
    s_of = lambda x: (x-A0[0])/a[0]
    cylA = lambda s0, s1, r: _cyl(A0+s0*a, a, r, s1-s0)
    bf0, bf1 = (s_of(x) for x in f["boss_f"]) if pin_x is None else (s_of(pin_x[0]), s_of(pin_x[1]))
    if f.get("front_only"):  # 02:38 C4 (c'): no aft-end boss; the door hangs on its front bearing (>= 1.2 long), snap + detent
        return n2a_front_only(U, ax, panel, sf, sa, Pf, Pa, bf0, bf1, cylA, detent, f)
    ba0, ba1 = sa-f["boss_a"], sa
    _, _, v = n2a_frame(ax, .5*(bf0+ba1))  # one insertion vector (e2 between the bosses): door snaps on moving +v
    core = cylA(sf-1., sa+1., f["core_r"])
    # 02:28 decision 02:00 (b): boss_trim shortens the aft boss at its front end (full R0.85 / 0.45 wall and 360 deg engagement
    # kept over the rest); the body pin (keep) and the bore/slot cuts are unchanged, so the bay cutter stays a superset.
    bosses = n2a_boss(A0, a, bf0, bf1, f["boss_r"], cone=f.get("cone", .40))+n2a_boss(A0, a, ba0+f.get("boss_trim", 0.), ba1, f["boss_r"], cone=f.get("cone", .40))
    bores = cylA(bf0-.1, bf1+.1, f["bore_r"])+cylA(ba0-.1, ba1+.1, f["bore_r"])
    w = np.cross(v, a)
    slots = union([lbox(A0+s0*a, w, v, a, (-f["slot"]/2, 0., -.1), (f["slot"]/2, 1.2, s1-s0+.1)) for s0, s1 in ((bf0, bf1), (ba0, ba1))])
    door = union([panel-core, bosses])-bores-slots
    bump = None
    if detent:
        r = f["boss_r"]+f["det_out"]
        bump = n2a_rib(ax, ba1-f["det_len"]-.15, ba1-.15, f["det_phi"], f["boss_r"]-.15, r, f["det_w"])
        door = door+bump
    # body: front pin on a bracket web aft of the front boss; aft pin in the end wall
    sw = bf1+f["web_gap"]
    Pw, dw = n2a_dir(ax, sw, f["web_phi"])
    pin_f = cylA(bf0+.05, sw+f["web_t"], f["pin_r"])
    web = lbox(Pw, np.cross(dw, a), dw, a, (-f["pin_r"], 0., 0.), (f["pin_r"], 4., f["web_t"]))
    pin_a = cylA(ba0+.05, sa+f["grow"]+.6, f["pin_r"])
    keep = union([pin_f, web, pin_a])
    mirror = np.c_[np.diag([1., -1., 1.]), np.zeros(3)]
    return dict(door=door, door_p=door.transform(mirror), panel=panel, ax=ax, sf=sf, sa=sa, Pf=Pf, Pa=Pa, keep=keep,
                keep_p=keep.transform(mirror), bump=bump, U=U, v=v, bf=(bf0, bf1), ba=(ba0, ba1), sw=sw,
                bodies=len(door.decompose()), f=f)


def n2a_front_only(U, ax, panel, sf, sa, Pf, Pa, bf0, bf1, cylA, detent, f):
    """02:38 C4 (c'): aft door carried on its front bearing only. Door boss R0.85 / bore R0.40 (wall 0.45) s bf0..bf1 (>= 1.2),
    0.50 snap slot along v onto a body pin R0.30 held by webs at both boss ends (axial capture, gaps web_gap); detent rib on the
    boss into a 0.10 notch; the aft end rests on the opening edge (closed)."""
    a, A0 = ax["a"], ax["A0"]
    _, _, v = n2a_frame(ax, .5*(bf0+bf1))
    core = cylA(sf-1., sa+1., f["core_r"])
    boss = n2a_boss(A0, a, bf0, bf1, f["boss_r"], cone=0.)
    w = np.cross(v, a)
    slot = lbox(A0+bf0*a, w, v, a, (-f["slot"]/2, 0., -.1), (f["slot"]/2, 1.2, bf1-bf0+.1))
    if f.get("notch"):  # 03:00 C4 (b): the boss's inboard side met the strut-fitting sweep (raw 0.101 at phi -39..40 about
        # -y at the 69.2 open pose, rotation-invariant). A +-beta sector notch facing -y AT THE OPEN POSE replaces the slot:
        # chord at the bore 2*0.40*sin(beta) < pin 0.60 = the snap; engagement 360-2*beta >= 180; walls 0.45 elsewhere.
        be, sg0, ang = np.deg2rad(f["notch"]), f.get("notch_sign", 1.), f["open"]
        e1 = np.cross(a, [0., 0., 1.]); e1 /= np.linalg.norm(e1)
        v = Rotation.from_rotvec(np.deg2rad(-sg0*ang)*a).as_matrix()@e1
        w = np.cross(v, a)
        L = 1.6
        tri = md.CrossSection([np.array([(0., 0.), (L*np.cos(be), -L*np.sin(be)), (L, -L*np.sin(be)), (L, L*np.sin(be)), (L*np.cos(be), L*np.sin(be))])])
        slot = tri.extrude(bf1-bf0+.2).translate((0, 0, -.1)).transform(np.ascontiguousarray(np.c_[v, -w, a, A0+bf0*a]))
        if f.get("ins_deg") is not None:  # cut-h4: at the closed pose -v points outboard-down through the skin (seam 0.898),
            # at the open pose outboard-level (seam 1.62). Snap on at door pose ins_deg (< 0 = inside the closed position):
            # -20.8 -> notch faces straight up, boss channel straight down through the opening
            v = Rotation.from_rotvec(np.deg2rad(sg0*(f["ins_deg"]-ang))*a).as_matrix()@e1
    door = union([panel-cylA(sf-1., bf0-f["web_gap"]-.03, f["core_r"])-cylA(bf1+f["web_gap"]+.03, sa+1., f["core_r"]), boss])-cylA(bf0-f.get("bore_front", .1), bf1+f.get("bore_aft", .1), f["bore_r"])-slot
    door = union([q for q in door.decompose() if q.volume() > 1e-4])  # zero-volume boolean debris
    bump = None
    if detent:
        bump = n2a_rib(ax, bf1-f["det_len"]-.15, bf1-.15, f["det_phi"], f["boss_r"]-.15, f["boss_r"]+f["det_out"], f["det_w"])
        door = door+bump
    sw_a, sw_f = bf1+f["web_gap"], bf0-f["web_gap"]-f["web_t"]
    Pw, dw = n2a_dir(ax, sw_a, f["web_phi"])
    Pv, dv = n2a_dir(ax, sw_f, f["web_phi"])
    pin = cylA(sw_f, sw_a+f["web_t"], f["pin_r"])
    webs = [lbox(P, np.cross(d, a), d, a, (-f["pin_r"], 0., 0.), (f["pin_r"], 4., f["web_t"])) for P, d in ((Pw, dw), (Pv, dv))]
    keep = union([pin]+webs)
    mirror = np.c_[np.diag([1., -1., 1.]), np.zeros(3)]
    return dict(door=door, door_p=door.transform(mirror), panel=panel, ax=ax, sf=sf, sa=sa, Pf=Pf, Pa=Pa, keep=keep,
                keep_p=keep.transform(mirror), bump=bump, U=U, v=v, bf=(bf0, bf1), ba=None, sw=sw_a, bodies=len(door.decompose()), f=f)


def n2c4_doors(U=None, detent=True, f=None):
    """Conductor decision 01:37 (doors-c4): integral door pins R0.30 on the hinge axis in host sockets R0.35, no R0.85 bosses.
    pins 'both' (fwd doors, vertical axis): front pin out of the door front face into a blind socket in the opening's front
    wall (axial entry), aft pin out of the aft face into an end-wall socket with a 0.50 snap slot toward the bay (radial
    entry: front pin in, swing the aft end in); detent rib on the aft pin (0.10 into the socket wall, notch at 0 deg).
    pins 'aft' (aft doors, normal axis): the front boss on the body pin/web is kept; the aft-end R0.85 boss (it hit the leg
    sweep) becomes a door pin in an end-wall socket with its slot along -v; detent rib on the front boss."""
    U = U if U is not None else n2_U()
    axx = f.get("ax_x", (f["xf"], 9.60))
    ax = n2_fd_axis(U, yh=f["yh"], x0=axx[0], x1=axx[1], beta=f.get("beta", 1.), h=f.get("h"))
    a, A0 = ax["a"], ax["A0"]
    Pf = np.array([f["xf"], f["yc"], _probe_oml(U, f["xf"], f["yc"]+.02)])
    Pa = np.array([f["xa"], f["yc"], _probe_oml(U, f["xa"], f["yc"]+.02)])
    sf, sa = float((Pf-A0)@a), float((Pa-A0)@a)
    shell = n2_shell(U, f["t"], (f["xf"]-.8, f["xa"]+.8))
    panel = shell ^ n2_edge_half(ax) ^ box((0, f["yc"], 3.), (16, 6., 14.)) ^ n2a_half(Pf, a) ^ n2a_half(Pa, -a)
    panel = max(panel.decompose(), key=lambda m: m.volume())
    s_of = lambda x: (x-A0[0])/a[0]
    cylA = lambda s0, s1, r: _cyl(A0+s0*a, a, r, s1-s0)
    L, pl, pr, sr, fg = f["lug_len"], f["pin_len"], f["pin_r"], f["sock_r"], f["front_gap"]
    lug = lambda s0, s1: md.Manifold.batch_hull([panel ^ cylA(s0, s1, .80), cylA(s0, s1, pr)])
    parts, sock = [panel, lug(sa-L, sa), cylA(sa-L, sa+pl, pr)], [cylA(sa, sa+pl+.05, sr)]
    keep, bf, bump = md.Manifold(), None, None
    if f["pins"] == "both":
        parts += [lug(sf, sf+L), cylA(sf-pl, sf+L, pr)]
        sock.append(cylA(sf-pl-.05, sf-fg+.02, sr))
        P, d = n2a_dir(ax, sa, f["slot_phi"])
        v = -d  # the door moves +v (= -slot direction) to snap the aft pin in
        door = union(parts)
        if detent:
            bump = n2a_rib(ax, sa+pl-.30, sa+pl-.05, f["slot_phi"]-180., pr-.15, sr+f["det_w"], f["det_w"])
    else:
        bf0, bf1 = (s_of(x) for x in f["boss_f"])
        bf = (bf0, bf1)
        _, _, v = n2a_frame(ax, .5*(bf0+sa))
        boss = n2a_boss(A0, a, bf0, bf1, f["boss_r"], cone=f.get("cone", .40))
        w = np.cross(v, a)
        slot_b = lbox(A0+bf0*a, w, v, a, (-f["slot"]/2, 0., -.1), (f["slot"]/2, 1.2, bf1-bf0+.1))
        sw = bf1+f["web_gap"]
        door = union([panel-cylA(sf-1., sw+f["web_t"]+.2, f["core_r"]), boss]+parts[1:])-cylA(bf0-.1, bf1+.1, f["bore_r"])-slot_b
        if detent:
            bump = n2a_rib(ax, bf1-f["det_len"]-.15, bf1-.15, f["det_phi"], f["boss_r"]-.15, f["boss_r"]+f["det_out"], f["det_w"])
        Pw, dw = n2a_dir(ax, sw, f["web_phi"])
        keep = union([cylA(bf0+.05, sw+f["web_t"], pr), lbox(Pw, np.cross(dw, a), dw, a, (-pr, 0., 0.), (pr, 4., f["web_t"]))])
        d = -v
    if bump is not None:
        door = door+bump
    w = np.cross(d, a)
    slot = lbox(A0+sa*a, w, d, a, (-f["slot"]/2, 0., 0.), (f["slot"]/2, f["slot_len"], pl+.05))
    sockets = union(sock+[slot])
    mirror = np.c_[np.diag([1., -1., 1.]), np.zeros(3)]
    return dict(door=door, door_p=door.transform(mirror), panel=panel, ax=ax, sf=sf, sa=sa, Pf=Pf, Pa=Pa, keep=keep,
                keep_p=keep.transform(mirror), bump=bump, U=U, v=v, bf=bf, ba=None, sw=None, sockets=sockets,
                pins_only=door-(bump if bump is not None else md.Manifold()), bodies=len(door.decompose()), f=f)


def n2a_grow(m, r, n=14):
    d = [np.array(v, float) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    d += [np.array((sx, sy, sz))/np.sqrt(3.) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    return union([m]+[m.translate(tuple(r*v)) for v in d[:n]])


# ---- 02:38 C1: valid-mesh sweeps. Every swept cutter = union of hull(piece at t_i u piece at t_i+1) over convex pieces;
# growth = hull(piece (+) icosphere r) (scaled so its inradius is r: growth >= r in every direction). No simplify.
def n2h_ico(r, sub=2):
    import trimesh
    s = trimesh.creation.icosphere(subdivisions=sub, radius=1.)
    d = np.abs(np.einsum("ij,ij->i", s.face_normals, s.vertices[s.faces[:, 0]])).min()
    return np.asarray(s.vertices)*(r/d)


def n2h_pts(m):
    mg = m.to_mesh64()
    return np.asarray(mg.vert_properties)[:, :3].astype(float)


def n2h_grow(m, r):
    """convex hull of m grown by r (Minkowski with the icosphere, inradius r)."""
    v = n2h_pts(m.hull())
    if r <= 0:
        return md.Manifold.hull_points(v)
    return md.Manifold.hull_points((v[:, None, :]+n2h_ico(r)[None]).reshape(-1, 3))


def n2h_chunks(m, dx=.6, dy=.4, dz=None, ov=.02):
    """convex pieces: hulls of m cut on an x/y (or z) grid, cells overlapping by ov (no coincident faces)."""
    bb = m.bounding_box()
    out = []
    xs = np.arange(bb[0], bb[3], dx) if dx else [bb[0]]
    ys = np.arange(bb[1], bb[4], dy) if dy else [bb[1]]
    zs = np.arange(bb[2], bb[5], dz) if dz else [bb[2]]
    for x0 in xs:
        for y0 in ys:
            for z0 in zs:
                c = m ^ box((x0-ov if dx else bb[0]-1, y0-ov if dy else bb[1]-1, z0-ov if dz else bb[2]-1),
                            (x0+dx+ov if dx else bb[3]+1, y0+dy+ov if dy else bb[4]+1, z0+dz+ov if dz else bb[5]+1))
                if not c.is_empty() and c.volume() > 1e-7:
                    out.append(c.hull())
    return out


def n2h_sweep(pieces, Ts):
    """union over pieces of hull(place(piece, T_i) u place(piece, T_i+1))."""
    segs = []
    for g in pieces:
        P = [n2h_pts(place(g, T)) for T in Ts]
        segs += [md.Manifold.hull_points(np.vstack([p0, p1])) for p0, p1 in zip(P[:-1], P[1:])]
    return md.Manifold.batch_boolean(segs, md.OpType.Add)


def n2h_exact(m):
    """exact (CGAL, igl mesh_boolean) self-union: resolves the near-degenerate slivers/crossings that the float boolean of
    many hull pairs leaves (02:38 C1; not a simplify: geometry unchanged, aft cutter vol 23.9242 -> 23.9242)."""
    import igl.copyleft.cgal as cg
    v0, f = n2h_pts(m), np.asarray(m.to_mesh64().tri_verts).astype("i8")
    # cut-h4: the CGAL result rounded to double can itself carry crossings (doors-c3b aft 270 -> 305). Retry with the INPUT
    # vertices snapped to a 2^-k grid (move <= 2^-(k+1) mm per coordinate) and keep the first topo-clean result.
    best = None
    for k in (None, 17, 16, 15):
        v = v0 if k is None else np.round(v0*2.**k)/2.**k
        VC, FC, _ = cg.mesh_boolean(v, f, np.zeros((0, 3)), np.zeros((0, 3), "i8"), "union")
        r = md.Manifold(md.Mesh64(np.ascontiguousarray(VC, "d"), np.ascontiguousarray(FC, "u8")))
        t = n2h_topo(r)
        n = t["crossings"]+t["bowties"]+t["zero"]
        if best is None or n < best[0]:
            best = (n, r, k)
        if n == 0:
            break
    print("   n2h_exact: snap", "none" if best[2] is None else "2^-%d" % best[2], "residual crossings+bowties+zero", best[0], flush=True)
    return best[1]


def n2h_topo(m):
    from c3_audit import topo
    t = topo(n2h_pts(m), np.asarray(m.to_mesh64().tri_verts))
    return {k: t[k] for k in ("triangles", "open", "three", "bowties", "duplicates", "zero", "crossings")}


def n2h_valid(t):
    return not any(t[k] for k in ("open", "three", "bowties", "duplicates", "zero", "crossings"))


def n2a_open_sign(D):
    ax = D["ax"]
    return 1. if place(D["panel"], axis_turn(ax["A0"], ax["a"], 10.)).bounding_box()[2] < D["panel"].bounding_box()[2] else -1.


def n2a_door_cutter(D, stop=None, step=None):
    """stbd: swept door 0..stop grown, clipped 0.152 ahead of the front face; + insertion channel (bosses and rib along -v);
    + detent notch (0 deg) and relief (det_free..stop+2.5); minus the body pins and web."""
    f = D["f"]
    ax, sg = D["ax"], n2a_open_sign(D)
    stop = f["stop"] if stop is None else stop
    step = f["step"] if step is None else step
    a, A0 = ax["a"], ax["A0"]
    # 02:38 C1: convex pieces (panel grid chunks 0.6 x 0.4, full bosses) grown by hull(+ icosphere 0.816 grow = the old
    # 14-direction minimum 0.155), swept as hull pairs every `step` deg
    gi = .816*f["grow"]
    cylA0 = lambda s0, s1, r: _cyl(A0+s0*a, a, r, s1-s0)
    pieces = n2h_chunks(D["panel"], .6, .4)
    for q in [q for q in (D["bf"], D["ba"]) if q is not None]:
        pieces.append(cylA0(q[0], q[1], f["boss_r"]))
    pieces = [n2h_grow(q, gi) for q in pieces]
    Ts = [axis_turn(A0, a, sg*t) for t in list(np.arange(0., stop, step))+[stop]]
    sw = n2h_sweep(pieces, Ts)
    sw = sw ^ n2a_half(A0+(D["sf"]-f["front_gap"])*a, a)
    cylA = lambda s0, s1, r: _cyl(A0+s0*a, a, r, s1-s0)
    sh = -f["ins"]*D["v"]
    ch = []
    for s0, s1 in [q for q in (D["bf"], D["ba"]) if q is not None]:
        c = n2a_boss(A0, a, s0-f["ins_grow"], s1+f["ins_grow"], f["boss_r"]+f["ins_grow"], cone=.40, rmin=.45+f["ins_grow"])
        ch.append(md.Manifold.batch_hull([c, c.translate(tuple(sh))]))
    cut = union([sw]+ch)
    if D["bump"] is not None:
        b2 = n2h_grow(D["bump"], .02)
        if f.get("ins_deg") is not None:  # bump at the assembly pose
            b2 = place(b2, axis_turn(A0, a, sg*f["ins_deg"]))
        groove = md.Manifold.batch_hull([b2, b2.translate(tuple(sh))])
        relief = n2h_sweep([n2h_grow(D["bump"], .05)], [axis_turn(A0, a, sg*t) for t in np.arange(f["det_free"], stop+2.5+1e-9, 2.5)])
        cut = union([cut, groove, relief])
    if D.get("sockets") is not None:  # doors-c4: the R0.35 sockets + snap slot are cut after the keep (pins never in the keep)
        return union([cut-D["keep"], D["sockets"]]), sg
    return cut-D["keep"], sg


def n2a_main(out, pin_x=None, f=None, tag="", stop=None):
    """tag '' = forward doors (door-stbd/port, door-axis.json), 'aft-' = aft doors (door-aft-stbd/port, door-aft-axis.json)."""
    out.mkdir(parents=True, exist_ok=True)
    f = f or N2A
    t0 = __import__("time").time()
    log = lambda *a: print(f"[{__import__('time').time()-t0:6.1f}s]", *a, flush=True)
    D = n2a_doors(pin_x=pin_x, f=f)
    sg = n2a_open_sign(D)
    log(tag or "fwd-", "door bodies", D["bodies"], "vol %.3f" % D["door"].volume(), "bbox", np.round(D["door"].bounding_box(), 3).tolist(), "open sign", sg)
    for k in ("door", "door_p", "keep", "keep_p", "panel"):
        if not D[k].is_empty():
            save_mesh(out/f"{tag}{k}.npz", D[k])
    for k, m in ((f"door-{tag}stbd", D["door"]), (f"door-{tag}port", D["door_p"])):
        save_mesh(out/f"{k}.npz", m)
        v, fc = arr(m); encode(out/f"{k}.stl", v, fc)
    ax = D["ax"]
    rec = {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in ax.items()}
    rec.update(P0=ax["A0"].tolist(), open_sign=sg, open_deg=f["open"], stop_deg=f["stop"], sf=D["sf"], sa=D["sa"], v=D["v"].tolist(),
               bf=None if D["bf"] is None else list(D["bf"]), ba=None if D["ba"] is None else list(D["ba"]), sw=D["sw"], Pf=D["Pf"].tolist(), Pa=D["Pa"].tolist(), spec=f)
    write(out/f"door-{tag}axis.json", rec)
    cut, _ = n2a_door_cutter(D, stop=stop)
    save_mesh(out/f"door-{tag}cutter-stbd.npz", cut)
    log("door cutter bbox", np.round(cut.bounding_box(), 3).tolist(), "vol %.3f" % cut.volume())
    return D, cut


# ---- Conductor decision 00:45: real A380 swings. Forward doors stop 62 (seam <= 0.70), door front x 3.00 so the opening
# starts at x 2.85 (GA5 front 2.85); same axis (0.85 deep, y_h 2.45, defined at x 3.60 / 9.60). Aft doors (R-B fallback 2):
# hand-hinged captive, stop 69.2, axis 0.79 deep at the bay edge |y| 1.75 (seam 0.79 tan(34.6) + 0.15 = 0.695).
N2A.update(xf=3.00, ax_x=(3.60, 9.60), h=.85, stop=62., open=62., cone=0.)  # 02:20: bracket-boss cone deleted (free-corner trim, 01:09): door@62 raw 0.229 -> 0.302
N2B_OLD = dict(N2A, cone=.40, yh=1.75, h=.79, ax_x=(9.60, 14.80), xf=9.60, xa=14.60, boss_f=(10.60, 11.20), stop=69.2, open=69.2)
N2B_C3A = dict(N2A, cone=0., front_only=True, boss_f=(10.60, 11.82), yh=1.75, h=.79, ax_x=(9.60, 14.80), xf=9.60, xa=14.60, stop=69.2, open=69.2)  # 02:38 C4 (c'): front bearing x 10.60-11.82 (1.21 along a), no aft boss
# 03:00 C4 (b): bearing 0.30 forward (aft web/pin end 12.37 -> 12.05: it met the hub sweep from above at x >= 12.2, raw -0.038)
# and a +-43 deg notch facing -y at the 69.2 open pose (strut-fitting sweep at phi -39..40) instead of the v slot
N2B = dict(N2B_C3A, boss_f=(10.30, 11.50), notch=43., notch_sign=1.)
N2B_C3B = dict(N2B)
N2B = dict(N2B_C3B, boss_f=(10.20, 11.40), ins_deg=float(__import__("os").environ.get("N2B_INS_DEG", "-20.8")))  # 03:16: bearing 0.10 fwd: body pins/web raw 0.218 -> 0.319  # cut-h4: snap-on pose (c3b closed: seam 0.898; open 69.2: 1.62)
N2B = dict(N2B, boss_f=(10.22, 11.40), bore_front=float(__import__("os").environ.get("N2B_BORE_FRONT", ".14")),
           bore_aft=float(__import__("os").environ.get("N2B_BORE_AFT", ".15")))   # 04:42 ruling fallback: bore end bf1+0.10 -> +0.15 (off the web-front plane s = bf1+0.10; cut-h6f export sliver)   # 04:16 ruling 3: front boss shortened 0.02 at the front face -> axial gap to the body pin-root web >= 0.05 (was 0.037)
# 04:16 r3 measured: the 0.037 was radial, pin R0.30 to the panel ring (inner r 0.337) between the core relief (bf0-0.13) and the
# bore start (bf0-0.10); boss -0.02 alone gives 0.0378 -> bore starts at bf0-0.14 (covers that ring); body web/pin keep stays at the c3e place.
# 01:25 doors-c3: axis 0.85 straight up from the hinge edge (beta 0; the normal axis put it at y 1.95 = the wheel plane, so the
# open door sat raw 0.000 from the wheel sweep) and no boss cone (raw 0.109). Measured: fwd bosses raw 0.400, panel @62 raw 0.367.
# cut-v5 (beta 0): GA5 FAIL (|y| 3.544, footprint outside 0.213 mm3) and the R0.85 bosses pierce the OML -> not adopted.
N2_BETA0 = dict(beta=0., cone=0.)
# Conductor decision 01:37: doors-c4 (vertical axis for the fwd doors, integral R0.30 door pins in R0.35 host sockets; the
# socket-to-OML wall may be >= 0.30 at the sockets only, proven by a deposited-path gate on the body G-code).
N2A4 = dict(N2A, beta=0., pins="both", lug_len=.45, pin_len=.60, sock_r=.35, slot=.50, slot_len=1.2, slot_phi=160., det_w=.10)
N2B4 = dict(N2B, pins="aft", lug_len=.45, pin_len=.60, sock_r=.35, slot=.50, slot_len=1.2)
# 03:40 (Run 7, slice islands): the 0.60-long fwd bosses print as single-bead strips that Bambu drops on L4/L5 (lobe islands
# at L5/L6). Tried bosses 0.90 long (front 7.00-7.90, web 8.00-8.45, aft 8.55-9.45) as N2A_BOSS=c5: door@62 raw 0.302 -> -0.014
# FAIL (front boss into the wheel sweep) -> not adopted; default c3a (0.60 bosses); the islands are fixed by print orientation.
if __import__("os").environ.get("N2A_BOSS", "c3a") == "c5":
    N2A.update(boss_f=(7.00, 7.90), boss_a=.90)


def n2_mindist(A, B, n=40000):
    """exact two-sided min distance between closed meshes A, B (trimesh closest point on dense surface samples); < 0 if they overlap."""
    import trimesh
    ov = A ^ B
    if not ov.is_empty() and ov.volume() > 1e-6:
        return -float(ov.volume())
    mk = lambda m: trimesh.Trimesh(*arr(m), process=False)
    ta, tb = mk(A), mk(B)
    best = np.inf
    for s_, t_ in ((ta, tb), (tb, ta)):
        lo, hi = t_.bounds
        p = np.vstack([s_.vertices, trimesh.sample.sample_surface_even(s_, n, seed=1)[0]])
        p = p[np.all((p > lo-.6) & (p < hi+.6), axis=1)]
        for i in range(0, len(p), 600):  # small chunks: trimesh candidate-face memory limit
            _, d, _ = trimesh.proximity.closest_point(t_, p[i:i+600])
            best = min(best, float(d.min()))
    return best


def n2_seam(D, cut, U):
    """hinge-line seam: per 0.25 x-slab, the chord from E(x) = OML at y_h to the outermost (e2 > 0) cutter footprint vertex."""
    fp, _ = n2_footprint(cut, U)
    v = arr(fp)[0]
    v = v[v[:, 1] > 0]
    ax, f = D["ax"], D["f"]
    res = []
    for x0 in np.arange(f["xf"], f["xa"], .25):
        sl = v[(v[:, 0] >= x0) & (v[:, 0] < x0+.25)]
        if not len(sl):
            continue
        xm = x0+.125
        E = np.array([xm, f["yh"], _probe_oml(U, xm, f["yh"])])
        _, up, e2 = n2a_frame(ax, (xm-ax["A0"][0])/ax["a"][0])
        o = sl[(sl-E)@e2 > 0]
        if len(o):
            res.append((round(xm, 3), round(float(np.linalg.norm(o-E, axis=1).max()), 3)))
    return res


def n2_door_gates(out, doors, src):
    """00:45 door gates (fwd stop 62 / aft 69.2): hinge seam (control stop 95), open-door clearance to the full try1h gear
    sweep >= 0.15 net = raw >= 0.30 (control open 45), closed doors vs stowed/down gear, body pins vs sweep (control pin x 3-7)."""
    out.mkdir(parents=True, exist_ok=True)
    t0 = __import__("time").time()
    log = lambda *a: print(f"[{__import__('time').time()-t0:6.1f}s]", *a, flush=True)
    U = n2_U_full()
    leg, slop, J = n2_gear(src)
    g = union([leg, slop])
    sweep = array_mesh(Path(__import__("os").environ.get("N2_SWEEP", R/"sg01-nose/n2-try1/n2r/gear-sweep.npz")))  # 02:00: sweep of the 0.86-gap gear
    log("sweep", sweep.bounding_box())
    down, stow = g, place(g, turn(J, FOLD))
    play, net = PIN_FIT, .15
    res = {}
    c4 = (doors/"door-axis.json").exists() and json.loads((doors/"door-axis.json").read_text())["spec"].get("pins")
    for tag, f, cap in (("", N2A4 if c4 else N2A, .75), ("aft-", N2B4 if c4 else N2B, .75)):  # 01:09: seam caps <= 0.75
        D = n2a_doors(pin_x=None, f=f)
        a, A0, sg = D["ax"]["a"], D["ax"]["A0"], n2a_open_sign(D)
        dc = array_mesh(doors/f"door-{tag}cutter-stbd.npz")
        sm = n2_seam(D, dc, U)
        seam = max(q[1] for q in sm)
        cut95, _ = n2a_door_cutter(D, stop=95.)
        seam95 = max(q[1] for q in n2_seam(D, cut95, U))
        r = dict(seam=seam, seam_x=[q for q in sm if q[1] == seam][0][0], seam_cap=cap, seam_stop95=seam95)
        log(tag or "fwd-", "HINGE SEAM %.3f (cap %.2f)" % (seam, cap), "PASS" if seam <= cap else "FAIL",
            "| control stop 95: %.3f" % seam95, "NEGATIVE CONTROL OK" if seam95 > cap else "CONTROL FAILED")
        door = D["door"]
        op = lambda t: place(door, axis_turn(A0, a, sg*t))
        dopen = n2_mindist(op(f["open"]), sweep)
        d45 = n2_mindist(op(45.), sweep)
        r.update(open_raw=dopen, open_net=dopen-play, open45_raw=d45)
        log(tag or "fwd-", "OPEN %.1f vs full gear sweep: raw %.3f net %.3f (>= 0.15)" % (f["open"], dopen, dopen-play),
            "PASS" if dopen-play >= net else "FAIL", "| control open 45: raw %.3f net %.3f" % (d45, d45-play),
            "NEGATIVE CONTROL OK" if d45-play < net else "CONTROL FAILED")
        cs = n2_mindist(door, stow)
        cd = n2_mindist(door if tag == "" else op(f["open"]), down)
        r.update(closed_vs_stowed_raw=cs, down_pose_raw=cd)
        log(tag or "fwd-", "closed vs stowed gear raw %.3f net %.3f" % (cs, cs-play), "PASS" if cs-play >= net else "FAIL",
            "| gear-down pose (%s) raw %.3f net %.3f" % ("closed" if tag == "" else "open %.1f" % f["open"], cd, cd-play),
            "PASS" if cd-play >= net else "FAIL")
        if not D["keep"].is_empty():
            kp = n2_mindist(D["keep"], sweep)
            r.update(keep_raw=kp)
            log(tag or "fwd-", "body pins/web vs full gear sweep raw %.3f net %.3f" % (kp, kp-play), "PASS" if kp-play >= net else "FAIL")
        if D.get("sockets") is not None:  # c4: the host socket walls (R0.35..0.65 around each socket) vs the full gear sweep
            ax = D["ax"]
            wall = n2a_grow(D["sockets"], .30, 26)-D["sockets"]
            ws = n2_mindist(wall, sweep)
            r.update(socket_wall_vs_sweep_raw=ws)
            log(tag or "fwd-", "socket walls (0.30) vs full gear sweep raw %.3f" % ws, "PASS" if ws > 0. else "FAIL")
        res[tag or "fwd"] = r
    # control (00:16): a body pin along the forward axis at x 3-7 must FAIL the bearing clearance
    D = n2a_doors(pin_x=None, f=N2A4 if c4 else N2A)
    a, A0 = D["ax"]["a"], D["ax"]["A0"]
    s3, s7 = ((x-A0[0])/a[0] for x in (3., 7.))
    pc = n2_mindist(_cyl(A0+s3*a, a, N2A["pin_r"], s7-s3), sweep)
    res["pin_x3_7_raw"] = pc
    log("control pin x 3-7 vs sweep raw %.3f net %.3f" % (pc, pc-play), "NEGATIVE CONTROL OK" if pc-play < net else "CONTROL FAILED")
    def finite(v):  # 04:42 ruling: JSON has no inf (gear-down pose with no contact = inf) -> null
        if isinstance(v, dict):
            return {k: finite(w) for k, w in v.items()}
        if isinstance(v, (list, tuple)):
            return [finite(w) for w in v]
        if isinstance(v, (float, np.floating)) and not np.isfinite(v):
            return None
        return v
    write(out/"door-gates-n2.json", finite(res))
    return res


# ---- n2-bay-cutter: everything the N2 nose needs, carved from the SOLID nose (c3_detail --n2-nose) ----
N2C = dict(pocket_r=.38, pocket_x0=2.86, step=1., bay=(9.60, 14.80), bay_y=1.75, mouth_x=(12.53, 14.01), mouth_y=2.25, seam_t=.60, simplify=.01)
GA5 = dict(x=(2.85, 14.95), y=3.20, z=9.85, chin=dict(x1=5.0, z=10.6))  # 00:58: chin band x < 5.0, |y| <= 3.2: z <= 10.6


def n2_ga5_box():
    g = GA5
    return box((g["x"][0], -g["y"], -1.), (g["x"][1], g["y"], g["z"]))+box((g["x"][0], -g["y"], -1.), (g["chin"]["x1"], g["y"], g["chin"]["z"]))


def n2_U_full():
    return array_mesh(R/"open-wells-03/uncut-detailed-support.npz") ^ box((0, -8, 0), (20, 8, 22))


def n2_carrier(tmp=None):
    """kit-07g pivot cuts for the N2 leg (00:45: the old strut/ring profiles are dropped; the try1h strut and rotor are in
    the pocket): hub + arm fold sweeps (in-plane GAP_F, |y| <= SLAB+GAP_Y), trunnion bores, ear sweep, insertion columns of
    hub/arm/ear, trunnion mouths; minus the down-stop pad; plus the deployed/stowed detent notches."""
    rec, J, C, L, B = datum()
    d = leg_profiles(J, B, dilate=GAP)
    df = leg_profiles(J, B, dilate=GAP_F)
    j = d["j"]
    sweep = [swept2d(df["hub"], j, 0., FOLD)]
    da = np.rad2deg(GAP_F/ARM_RI)
    for a0 in np.arange(ARM_A-da, ARM_B+da-1e-9, 10.):
        piece = annulus(j, ARM_RI-GAP_F, ARM_RO+GAP, a0, min(a0+10., ARM_B+da), 8)
        sweep.append(swept2d(md.CrossSection.batch_hull([piece]), j, 0., FOLD))
    cuts = [slab(md.CrossSection.batch_boolean(sweep, md.OpType.Add), -(SLAB+GAP_Y), SLAB+GAP_Y)]
    cuts.append(sym(circ(j, PIN_RO+PIN_FIT), SLAB, PIN_Y+PIN_FIT))
    cuts.append(sym(swept2d(df["ear"], j, 0., FOLD), SLAB, EAR_Y[1]+GAP_Y))
    lo = 6.
    column = lambda cs: md.CrossSection.batch_hull([cs, cs.translate((0, lo-12.))])
    col_arm = [md.CrossSection.batch_hull([annulus(j, ARM_RI-GAP, ARM_RO+GAP, a0, min(a0+10., ARM_B+1.), 8)])
               for a0 in np.arange(ARM_A-1., ARM_B+1.-1e-9, 10.)]
    cuts.append(slab(md.CrossSection.batch_boolean([column(c) for c in [d["hub"]]+col_arm], md.OpType.Add), -(SLAB+GAP), SLAB+GAP))
    cuts.append(slab(column(d["ear"]), -(EAR_Y[1]+GAP), EAR_Y[1]+GAP))
    mouth = poly([(j[0]-LIP_HW, lo), (j[0]+LIP_HW, lo), (j[0]+LIP_HW, j[1]), (j[0]-LIP_HW, j[1])])
    cuts.append(sym(mouth, SLAB, PIN_Y+PIN_FIT))
    top = j[1]+EAR_Z[1]
    px = j[0]+1.00
    pad = poly([(px, top+STOP_GAP), (j[0]+EAR_X[1], top+STOP_GAP), (j[0]+EAR_X[1], top+GAP_F+.3), (px, top+GAP_F+.3)])
    padm = sym(pad, SLAB+.05, EAR_Y[1]+GAP_Y)
    bump0 = j+BUMP_AT*psi_dir(BUMP_PSI)
    notches = union([slab(circ(rot2(bump0, j, a), BUMP_R+.05, 48), -(SLAB+GAP), SLAB+GAP) for a in (0., FOLD)])
    return union(cuts)-padm+notches, dict(padm=padm, notches=notches)


def n2_pocket(src, r=None, step=None):
    """N2 gear stowage pocket: the try1h strut below the hub + the rotor with its bore slop, swept 0..FOLD about J,
    then grown r (14-direction: >= 0.816 r = 0.326 >= 0.15 net + PIN_FIT 0.15)."""
    r = N2C["pocket_r"] if r is None else r
    step = N2C["step"] if step is None else step
    # 02:38 C1: convex pieces = strut-low z-slab hulls (0.5) + the rotor hull with its bore slop (hull of the 8 offsets),
    # each grown by hull(+ icosphere r_in), swept as hull pairs every 2 deg (sagitta <= 0.003 at R 12). r_in = 0.33
    # (old 14-direction minimum 0.816 x 0.38 = 0.31; + sagitta)
    J, Bj = [np.array(read(src/"parts.json")[k]) for k in ("J", "Bj")]
    leg, rot = array_mesh(src/"leg.npz"), array_mesh(src/"rotor.npz")
    low = leg ^ box((-50, -5, -5), (50, 5, J[2]-HUB_R-.05))
    play = N2_BORE-N2_AX_R
    rv = n2h_pts(rot.hull())+Bj
    offs = np.array([[0., 0., 0.]]+[[play*np.cos(t), 0., play*np.sin(t)] for t in np.linspace(0, 2*np.pi, 16, endpoint=False)])
    rpiece = md.Manifold.hull_points((rv[:, None, :]+offs[None]).reshape(-1, 3))
    rin = .33
    pieces = [n2h_grow(q, rin) for q in n2h_chunks(low, None, None, .5)+[rpiece]]
    sw = n2h_sweep(pieces, [turn(J, t) for t in list(np.arange(0., FOLD, 2.))+[FOLD]])
    return n2h_exact(sw ^ box((N2C["pocket_x0"], -9., -9.), (40., 9., 40.))), sw


def n2_aft_opening(U):
    """v1 aft bay opening (R-B bay outline): the 0.45 skin + 0.15 inside x 9.60-14.80, |y| <= 1.75, locally |y| <= 2.25 at
    x 12.53-14.01 (trunnion mouths). Superseded by the aft-door sweep when the aft doors exist."""
    f = N2C
    sh = n2_shell(U, f["seam_t"], (f["bay"][0]-1., f["bay"][1]+1.), yr=(-3., 3.))
    foot = union([box((f["bay"][0], -f["bay_y"], 3.), (f["bay"][1], f["bay_y"], 12.)),
                  box((f["mouth_x"][0], -f["mouth_y"], 3.), (f["mouth_x"][1], f["mouth_y"], 12.))])
    return (sh ^ foot)+(foot ^ box((0, -8, 0), (20, 8, 7.2)))


def n2_footprint(cut, U, d=.05):
    """the cutter's OML footprint: the part of the cutter in a d-thin layer just outside the hull."""
    layer = n2a_grow(U, d, 14)-U
    fp = cut ^ layer
    if fp.is_empty():
        return fp, None
    v = arr(fp)[0]
    return fp, dict(x=[round(float(v[:, 0].min()), 3), round(float(v[:, 0].max()), 3)], y=round(float(np.abs(v[:, 1]).max()), 3),
                    z=round(float(v[:, 2].max()), 3))


def n2_skin_wall(cut, U, t=.45):  # renamed: shadowed the G2e n2_wall
    """OML wall check outside GA5: hull material within t/0.816 (14-dir erosion) of the OML that the cutter removes."""
    inner = md.Manifold.batch_boolean([U.translate(tuple(-t/.816*v)) for v in
                                       [np.array(v, float)/np.linalg.norm(v) for v in
                                        ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))+
                                        tuple((sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1))]]+[U],
                                      md.OpType.Intersect)
    skin = U-inner
    bad = (cut ^ skin)-n2_ga5_box()
    return bad, (0. if bad.is_empty() else bad.volume())


# ---- Run 7 (03:34 / 04:07): aft-door snap path and body-print snip pins
N2_SNIP = [(6.89, 2.07, 9.16), (6.89, -2.07, 9.16), (7.44, 1.21, 9.89), (7.44, -1.21, 9.89), (2.71, 0., 9.51)]


def n2_snap_ext(doors, U, cut, keep, grow=.06, step=1., cell=.5, skin=.50):
    """aft-door snap-on path: the door (no detent rib) turned closed -> ins_deg about its axis must stay >= 0.05 inside the
    cutter. Hull-pair sweep (C1) of the door chunks whose swept hull (grown 0.06) meets the body, inside U, minus the 0.45
    skin shell (opening edges / OML untouched) and minus keep (pins, webs)."""
    ax = read(doors/"door-aft-axis.json")
    P0, a = np.array(ax["P0"]), np.array(ax["a"])
    a = a/np.linalg.norm(a)
    th, sg = ax["spec"].get("ins_deg", -20.8), ax["open_sign"]
    door = n2a_doors(None, detent=False, f=N2B)["door"]
    body = U-cut
    Ts = [axis_turn(P0, a, sg*t) for t in np.linspace(0., th, int(np.ceil(abs(th)/step))+1)]
    ico = n2h_ico(grow)
    segs = []
    for g in n2h_chunks(door, cell, cell, cell):
        gg = md.Manifold.hull_points((n2h_pts(g)[:, None, :]+ico[None]).reshape(-1, 3))
        sw = n2h_sweep([gg], Ts)
        hit = sw ^ body
        if not hit.is_empty() and hit.volume() > 1e-9:
            segs.append(sw)
    if not segs:
        return None, 0, 0.
    bb = door.bounding_box()
    # cut-h6b: a 0.45 shell put the ext face on the panel/carrier n2_shell surface (near-coincident: 107 slivers per side at
    # x 11.67 |y| 1.17 z 9.05, body export 24 collapsed faces) -> trim at 0.50 so the face lies 0.05 inside the existing pocket
    shell = n2_shell(U, skin, (bb[0]-1., bb[3]+1.))
    ext = ((md.Manifold.batch_boolean(segs, md.OpType.Add) ^ U)-shell)-keep
    if not ext.is_empty():
        # cut-h6c: the swept chunk hulls graze the existing pocket faces (107 slivers per side at x 11.5 |y| 1.0 z 9.0 either
        # way) -> cut only the body the sweep really meets: convex hull of each hit piece, grown 0.05 (superset of ext ^ body,
        # so the snap clearance can only grow), inside U minus the skin shell and keep
        hit = [q for q in (ext ^ body).decompose() if q.volume() > 1e-8]
        ico5 = n2h_ico(.05)
        blobs = [md.Manifold.hull_points((n2h_pts(q)[:, None, :]+ico5[None]).reshape(-1, 3)) for q in hit]
        ext = ((union(blobs) ^ U)-shell)-keep if blobs else md.Manifold()
    if not ext.is_empty() and __import__("os").environ.get("N2_SNAP_END", "0") == "1":  # tried 04:45 (cut-h6g): ext 0.133 -> 0.00004, snap gap 0.000 FAIL -> off
        # 04:42 ruling: cut-h6f body export had 1 collapsed face at (11.50, 1.815, 8.28): a sliver fan on the plane normal to the
        # aft axis at the bore end / web front face s = sw (bf1+0.10), r 0.30 -> end the snap sweep 0.05 short of that plane
        v = np.array(ax["v"])/np.linalg.norm(ax["v"])
        s_end = ax["sw"]-.05
        half = lbox(P0+s_end*a, v, np.cross(a, v), a, (-20., -20., 0.), (20., 20., 20.))
        before = (ext ^ body).volume()
        ext = ext-half
        print("   snap-path sweep ended at s %.4f (bore-end plane %.4f - 0.05): body cut %.5f -> %.5f mm3 per side"
            % (s_end, ax["sw"], before, (ext ^ body).volume() if not ext.is_empty() else 0.))
    return ext, len(segs), ((ext ^ body).volume() if not ext.is_empty() else 0.)


def n2_snip_pins(U, cut, pts=None, r=.40, top=.15):
    """body print (crown down, print z = aircraft z - 4.551): a Ø0.8 snip-off pin from the material below up to each isolated
    start (LESSONS: back a floating start with a feature the nozzle can draw); returns pins and rows (x, y, z_from, z_to)."""
    pts = pts if pts is not None else json.loads(__import__("os").environ["N2_SNIP_JSON"]) if __import__("os").environ.get("N2_SNIP_JSON") else N2_SNIP
    body = U-cut
    pins, rows = [], []
    for x, y, z in pts:
        col = md.Manifold.cylinder(z-.05-2., r, r, 32).translate((x, y, 2.))
        hit = col ^ body
        zs = [c.bounding_box()[5] for c in hit.decompose()] if not hit.is_empty() else []
        if not zs:
            raise ValueError(("no material below snip pin", x, y, z))
        z0 = max(zs)-.20
        pins.append(md.Manifold.cylinder(z+top-z0, r, r, 32).translate((x, y, z0)))
        rows.append([x, y, round(z0, 3), round(z+top, 3)])
    return union(pins), rows


def n2_bay_cutter(out, doors, src, aft=None):
    out.mkdir(parents=True, exist_ok=True)
    t0 = __import__("time").time()
    log = lambda *a: print(f"[{__import__('time').time()-t0:6.1f}s]", *a, flush=True)
    mirror = np.c_[np.diag([1., -1., 1.]), np.zeros(3)]
    U = n2_U_full()
    dc = n2h_exact(array_mesh(doors/"door-cutter-stbd.npz"))
    opt = lambda q: array_mesh(q) if q.exists() else md.Manifold()  # doors-c4 fwd: no body keep
    keep = opt(doors/"keep.npz")
    if (doors/"door-aft-cutter-stbd.npz").exists() and aft is None:
        ac = n2h_exact(array_mesh(doors/"door-aft-cutter-stbd.npz"))
        aft = n2h_exact(ac+ac.transform(mirror))
        # 03:43 Run 7 snap path: the fwd door's aft body pin (keep, to x 10.61) ran into the aft door's front bearing
        # (door ^ body 0.076 mm3 at x 10.18-10.61, every pose 0..-20.8); the fwd keep yields to the aft door's own pocket.
        keep = n2h_exact(keep-ac)+opt(doors/"aft-keep.npz")
    keep = keep+keep.transform(mirror)
    car, b = n2_carrier(out)
    log("carrier", np.round(car.bounding_box(), 3).tolist())
    pk, sw = n2_pocket(src)
    save_mesh(out/"pocket-sweep.npz", sw)
    log("pocket", np.round(pk.bounding_box(), 3).tolist())
    aft = n2_aft_opening(U) if aft is None else aft
    cut = union([dc, dc.transform(mirror), car, pk, aft])-keep
    cut = union([b for b in cut.decompose() if b.volume() > 1e-4])  # drop zero-volume boolean debris
    log("no simplify (02:38 C1): triangles %d" % cut.num_tri())
    # conductor 01:5x: no host crumbs where the fwd and aft openings meet (x 9.6-10.0): any enclosed host piece < 0.01 mm3 in the
    # junction box is grown 0.05 and added to the cutter, then the cutter is simplified again (simplify stays the last step)
    Jb = box((9.0, -3.2, 7.0), (10.8, 3.2, 11.0))
    crumbs = [q for q in ((U ^ Jb)-cut).decompose() if q.volume() < 1e-2]
    if crumbs:
        cut = union([cut]+[n2h_grow(q, .05) for q in crumbs])
        cut = union([b for b in cut.decompose() if b.volume() > 1e-4])
    left = [q for q in ((U ^ Jb)-cut).decompose() if q.volume() < 1e-2]
    log("junction crumbs filled %d (vol %.2e) -> left %d" % (len(crumbs), sum(q.volume() for q in crumbs), len(left)))
    if (doors/"door-aft-axis.json").exists() and __import__("os").environ.get("N2_SNAP_EXT", "1") == "1":
        ext, nseg, hv = n2_snap_ext(doors, U, cut, keep)
        if ext is not None and not ext.is_empty():
            cut = union([cut, ext, ext.transform(mirror)])
        log("snap-path extension (aft door 0 -> ins_deg, grown 0.06, inside 0.45 skin, minus keep): chunks %d, body removed %.5f mm3 per side" % (nseg, hv))
    if __import__("os").environ.get("N2_LIP", "1") == "1":
        # 04:16 ruling 2(a): fair-08n L45 one-layer dot at (2.875, -1.805, z 9.97) = the skin ear at the GA5 front-outboard corner
        # (door-sweep cut top 10.10 at x 2.95, bay tongue to 11.0 at y 1.65) -> straighten the opening front face at x 2.85
        # (= GA5 front) for |y| 1.50-2.15 up to z 10.00; inside GA5 (chin band z <= 10.6), interior to the opening, carries nothing
        # h6e used box ^ U: its bottom face = U's OML, near-coincident with the body OML -> 59 export crossings at the lip
        # (fair-08n MICRO-FOLD x 2.76-2.98, z 9.75-10.03). The plain box reaches below the OML into air (no shared face).
        lip = box((2.85, 1.50, 8.0), (3.10, 2.15, 10.0))
        cut = union([cut, lip, lip.transform(mirror)])
        log("L45 lip cut (both sides) vol %.4f per side, bbox %s" % (lip.volume(), np.round(lip.bounding_box(), 3).tolist()))
    cut = n2h_exact(cut)  # exact resolve of the final float booleans (C1 topo gate runs on exactly this mesh)
    # 03:20: the exact union leaves micro-facets (cut-h3 66k altitude < 20 nm) that flip on the body export -> simplify(1e-4)
    # as the last step (1e-3 brings crossings back); the topo gate below runs on this simplified mesh
    def _alt(m):
        mm = m.to_mesh64(); v = np.asarray(mm.vert_properties)[:, :3]; t = v[np.asarray(mm.tri_verts)]
        ar = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)
        le = np.max(np.linalg.norm(t-np.roll(t, 1, axis=1), axis=2), axis=1)
        return int((ar/np.maximum(le, 1e-30) < 2e-5).sum())
    v_ex, n_ex, a_ex = cut.volume(), cut.num_tri(), _alt(cut)
    tol = 1e-4
    cut = n2h_exact(cut.simplify(tol))  # cut-h4d: simplify(1e-4) alone kept 4 crossings; a second exact pass clears them
    log("simplify(%g)+exact: triangles %d -> %d, altitude<2e-5 %d -> %d, vol %.4f -> %.4f" % (tol, n_ex, cut.num_tri(), a_ex, _alt(cut), v_ex, cut.volume()))
    drop = lambda m: max(m.decompose(), key=lambda q: q.volume())  # Run 7: exact pass left zero-volume point bodies (no boolean)
    cut = drop(cut)
    save_mesh(out/"n2-bay-cutter-nopins.npz", cut)  # assembled state (snip pins removed): clearance / snap-path gates
    if __import__("os").environ.get("N2_SNIP", "1") == "1":
        pins, rows = n2_snip_pins(U, cut)
        cut = drop(n2h_exact(cut-pins))
        write(out/"snip-pins.json", dict(diameter=.80, pins=rows, note="aircraft frame; print z = z - 4.551; snip after printing"))
        log("snip pins (Ø0.8, from material below to isolated start +0.15):", rows)
    save_mesh(out/"n2-bay-cutter.npz", cut)
    log("cutter bodies", len(cut.decompose()), "vol %.2f" % cut.volume(), "bbox", np.round(cut.bounding_box(), 3).tolist())
    tops = {}
    for k, m in (("final", cut), ("door-cutter-stbd", dc), ("door-cutter-port", dc.transform(mirror)), ("carrier", car), ("pocket", pk),
                 ("aft", aft), ("keep", keep)):
        if m.is_empty():
            continue
        tops[k] = n2h_topo(m)
        log("TOPO", k, tops[k], "PASS" if n2h_valid(tops[k]) else "FAIL")
    topo_ok = all(n2h_valid(t) for t in tops.values())
    log("TOPO GATE (final cutter + every input: crossings = bowties = zero = 0)", "PASS" if topo_ok else "FAIL")
    fp, ext = n2_footprint(cut, U)
    fout = fp-n2_ga5_box()
    fo = 0. if fout.is_empty() else fout.volume()
    ga5 = ext is not None and fo < 1e-6
    log("footprint outside GA5 (chin z<=10.6 for x<5.0) vol %.6f" % fo, "" if fout.is_empty() else np.round(fout.bounding_box(), 3).tolist())
    g1b = ext is not None and ext["x"][0] >= 3.45 and ext["x"][1] <= 14.95 and ext["y"] <= 2.50 and ext["z"] <= 9.80
    log("GA5 footprint", ext, "PASS" if ga5 else "FAIL", "| G1b (|y|<=2.50, z<=9.80)", "PASS" if g1b else "FAIL")
    bad, bv = n2_skin_wall(cut, U)
    log("OML wall >= 0.45 outside GA5: removed skin vol %.4f" % bv, "PASS" if bv < 1e-4 else "FAIL",
        "" if bad.is_empty() else np.round(bad.bounding_box(), 3).tolist())
    # control: the cutter grown 0.3 sideways (|y| shift +0.40) must fail GA5/wall
    ctl = cut.translate((0, .40, 0))+cut.translate((-.30, 0, 0))
    _, e2 = n2_footprint(ctl, U)
    _, bv2 = n2_skin_wall(ctl, U)
    fo2 = (n2_footprint(ctl, U)[0]-n2_ga5_box())
    c_ok = (not fo2.is_empty() and fo2.volume() > 1e-4) or bv2 > 1e-4
    log("control (cutter shifted y+0.40 and x-0.30): footprint", e2, "wall vol %.4f" % bv2, "NEGATIVE CONTROL OK" if c_ok else "CONTROL FAILED")
    write(out/"cutter-gates.json", dict(GA5=dict(ext=ext, outside_vol=fo, pass_=ga5), G1b=g1b, wall_removed=bv, control=dict(ext=e2, wall=bv2, ok=c_ok),
                                        topo=tops, topo_pass=topo_ok))
    return cut




if __name__ == "__main__":
    if sys.argv[1] == "n2a":
        which = sys.argv[3] if len(sys.argv) > 3 else "fwd"
        n2a_main(Path(sys.argv[2]), f=dict(aft=N2B, fwd4=N2A4, aft4=N2B4).get(which, N2A), tag="aft-" if which.startswith("aft") else "",
                 stop=float(sys.argv[4]) if len(sys.argv) > 4 else None)
        sys.exit(0)
    if sys.argv[1] == "n2cut":
        n2_bay_cutter(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
        sys.exit(0)
    if sys.argv[1] == "n2slice":
        slice_unit(Path(sys.argv[2]), sys.argv[3])
        sys.exit(0)
    if sys.argv[1] == "n2dg":
        n2_door_gates(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
        sys.exit(0)
    if sys.argv[1] == "n2sweep":
        n2_gear_sweep(Path(sys.argv[3]), Path(sys.argv[2]), float(sys.argv[4]) if len(sys.argv) > 4 else .5)
        sys.exit(0)
    main()
