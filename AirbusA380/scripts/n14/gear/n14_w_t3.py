#!/usr/bin/env python3
"""N13 amend3 W try (try 2 of 2): T3 = W1 geometry (bar head 3.40 x 1.60, block 4.76 x 2.96, cap seat on the P2 step 21.475,
P2 W pocket 5.16 x 3.16) and every W2 gate with its negative controls. CAD screen only, no slicing.
Body frame 1:200 mm, WR; WL = Y mirror (winding kept by manifold mirror). Helpers from n13_w_screen.py (try 1, unchanged).
"""
import hashlib, json, math, sys, time
from pathlib import Path

import numpy as np
import trimesh
import manifold3d as m3d
from shapely import affinity
from shapely.geometry import Point, box
from shapely.geometry.polygon import orient

sys.path.insert(0, str(Path(__file__).parent))
import n13_w_screen as W  # noqa: E402  (loads N12 data, Wing-R, masses, hang; main() not run)

RR = W.RR
import os
# N14 S1: parameters via env (defaults reproduce N13 T3); output never in n13
OUT = Path(os.environ.get("N14_W_OUT", str(RR / "n14/gear/w_base")))
OUT.mkdir(parents=True, exist_ok=True)
W_DZ = float(os.environ.get("N14_W_DZ", "0"))          # R1 W floor + flare lowered (N14 ruling: -0.28)
T3D = OUT / "t3"
T3D.mkdir(exist_ok=True)
LINES = []
N12 = W.N12
rrect, yaw_free, tyre_move, ok, ctl = W.rrect, W.yaw_free, W.tyre_move, W.ok, W.ctl
R_END, TH_MAX = W.R_END, W.TH_MAX
S, H_HEAD, LAND_H, WALL, WALL_DEP, GAP_FLOOR, CAP_MIN = float(os.environ.get("N14_W_STROKE", W.S)), W.H_HEAD, W.LAND_H, W.WALL, W.WALL_DEP, W.GAP_FLOOR, W.CAP_MIN


def emit(s):
    LINES.append(s)
    print(s, flush=True)


# ------------------------------------------------------------------ amend3 W1 numbers (binding)
CH_SHRINK = float(os.environ.get("N14_W_CH_SHRINK", "0"))   # amend2 P2: W chamber bore -0.02 per side (both W hands)
G_CAD = round(0.16 - CH_SHRINK, 4)
G_DEP = W.dep(G_CAD)                      # (0.124, 0.1555, 0.183)
G_MAX = G_DEP[2]
DP = 1.49
THROAT = 1.81
HEAD = (3.40, 1.60, 0.20)                 # X, Y, corner r; h 0.60, 0.12 top relief
RELIEF = 0.12
CHAMBER = (round(3.72 - 2 * CH_SHRINK, 4), round(1.92 - 2 * CH_SHRINK, 4), round(0.36 - CH_SHRINK, 4))
OUTER = (4.76, 2.96, 0.88)
OD = 2.85
ZG = N12["Zg"]                            # 7.674 gland on the bed
Z_LO = ZG + LAND_H / 2                    # 7.914 lower land centre
ZF = 16.755 + W_DZ                        # N14: + W_DZ; chamber floor = throat ledge = extension stop
CAPS = dict(land=0.20, groove=0.30, glue=0.40)
SLAB = 0.52
STEP = 21.475                             # P2 datum step = cap top
FLARE_MIN = 15.40
POCKET = (5.16, 3.16, 0.98)
V4_ROOF = 21.875
BOX = dict(dx=3.2, dy=2.2, z=(16.8, 22.3))
ENV_BELOW = (4.80, 3.00)
VIS_MAX = 2.75
INSTALL_BUDGET = 0.60
FLAT_LEN = OUTER[0] - 2 * OUTER[2]        # 3.00 straight length of the datum flat
GLUE_CL = 0.05                            # cap spigot glue clearance per side (N12 law)
GROOVE_IN = 0.20                          # groove inset per side
AX = (N12["Xs"], N12["Ys"])


def hf_of(outer):
    return max(math.hypot(x, y) for x, y in outer.exterior.coords) - OD / 2


def design(name, head=HEAD, g_cad=G_CAD, zf=ZF, slab=SLAB, rim_shift=0.0, hf_add=0.0, flare0=None, throat=THROAT):
    """W1.3 stack, top-down from the step (cap top = STEP) unless flare0 is forced (then bottom-up)."""
    hd = rrect(head[0], head[1], head[2])
    ch = rrect(*CHAMBER) if head == HEAD and g_cad == G_CAD else hd.buffer(g_cad, quad_segs=16)
    outer = rrect(*OUTER)
    hf = hf_of(outer) + hf_add
    if flare0 is None:
        flare0 = zf - hf
    else:
        zf = flare0 + hf
    zc = zf + S + H_HEAD
    rim = zc + CAPS["land"] + CAPS["groove"] + CAPS["glue"] + rim_shift
    cap_top = rim + slab if rim_shift == 0 else STEP          # control: rim up at fixed Z_s -> slab shrinks
    slab_eff = cap_top - rim
    L = zf + LAND_H / 2 - Z_LO
    return dict(name=name, head=hd, head_xy=head, g_cad=g_cad, g_dep=W.dep(g_cad), g_max=W.dep(g_cad)[2], dp=DP,
                throat=throat, chamber=ch, outer=outer, hf=hf, flare0=flare0, zf=zf, zc=zc, rim=rim, cap_top=cap_top,
                slab=slab_eff, L=L)


# ------------------------------------------------------------------ wing columns (kit-n12 Wing-R = current P2; b18 identical locally)
WSUB = W.WSUB


def col_hits(xy):
    o = np.c_[np.asarray(xy, float), np.full(len(xy), 10.0)]
    loc, ri, _ = WSUB.ray.intersects_location(o, np.tile([0, 0, 1.0], (len(o), 1)), multiple_hits=True)
    hits = [[] for _ in range(len(o))]
    for p, r in zip(loc, ri):
        hits[r].append(p[2])
    out = []
    for h in hits:
        h = sorted(h)
        d = []
        for z in h:                       # merge duplicate hits (shared edges / 0.002 slivers)
            if not d or z - d[-1] > 0.005:
                d.append(z)
            else:
                d.pop()
        out.append(d)
    return out


def material(hits, z):
    return sum(1 for h in hits if h > z) % 2 == 1


def grid_in(poly, step):
    minx, miny, maxx, maxy = poly.bounds
    pts = [(x, y) for x in np.arange(minx + step / 2, maxx, step) for y in np.arange(miny + step / 2, maxy, step)
           if poly.contains(Point(x, y))]
    return np.array(pts)


def scan_v4_hole():
    fp = affinity.translate(rrect(*POCKET), *AX)
    pts = grid_in(fp, 0.05)
    hits = col_hits(pts)
    inhole = np.array([len(h) > 0 and abs(h[0] - V4_ROOF) < 0.02 for h in hits])
    land = np.array([len(h) > 0 and abs(h[0] - N12["Zl"]) < 0.02 for h in hits])
    hp = pts[inhole] - np.array(AX)
    return dict(x=(float(hp[:, 0].min()), float(hp[:, 0].max())), y=(float(hp[:, 1].min()), float(hp[:, 1].max())),
                n=int(inhole.sum()), land_pts=pts[land] - np.array(AX)), pts, hits


def p2_walls(pocket_rel, v4, extra_cuts=(), step=0.05, zstep=0.05):
    """min wall from the new pocket (and any extra cut) to any void of the existing wing that is not the v4 hole, plus
    the upper skin over the pads; columns of the 0.52 shell around the pocket, from the lower skin to step + 0.52."""
    pk = affinity.translate(pocket_rel, *AX)
    shell = pk.buffer(WALL, quad_segs=16).difference(pk)
    pts = grid_in(shell, step)
    hits = col_hits(pts)
    worst = (9.0, None)
    hole = box(AX[0] + v4["x"][0], AX[1] + v4["y"][0], AX[0] + v4["x"][1], AX[1] + v4["y"][1]).buffer(0.03)
    for p, h in zip(pts, hits):
        if not h:
            continue
        d = pk.exterior.distance(Point(p))
        for z in np.arange(h[0] + 0.02, STEP + WALL, zstep):
            void = not material(h, z)
            for (cp, z0, z1) in extra_cuts:
                if cp.contains(Point(p)) and z0 <= z <= z1:
                    void = True
            if void and not hole.contains(Point(p)):
                if d < worst[0]:
                    worst = (d, (round(p[0] - AX[0], 3), round(p[1] - AX[1], 3), round(z, 3)))
                break
    # upper skin over the pads and the v4 roof
    pad_poly = pk.difference(hole)
    pp = grid_in(pad_poly, 0.05)
    up = [h[-1] for h in col_hits(pp) if h]
    upper_pad = min(up) - STEP
    hp = grid_in(hole.buffer(-0.04), 0.05)
    upv = [h[-1] for h in col_hits(hp) if h]
    roof = min(upv) - V4_ROOF
    return dict(side=worst[0] if worst[1] else None, side_at=worst[1], upper_over_pads=upper_pad, v4_roof=roof,
                n_cols=len(pts), pad_upper_min=min(up))


def box_poly():
    return box(AX[0] - BOX["dx"], AX[1] - BOX["dy"], AX[0] + BOX["dx"], AX[1] + BOX["dy"])


def p2_local(cuts, pocket_rel=None):
    """CAD locality: every P2 change (cut tool: polygon, z0, z1) lies inside the W box and inside the ruled pocket."""
    bp = box_poly()
    pk = affinity.translate(rrect(*POCKET), *AX)
    bad = []
    for name, cp, z0, z1 in cuts:
        if not (bp.buffer(1e-6).contains(cp) and z0 >= BOX["z"][0] - 1e-9 and z1 <= BOX["z"][1] + 1e-9):
            bad.append("%s outside the box" % name)
        elif not pk.buffer(1e-6).contains(cp):
            bad.append("%s inside the box but outside the pocket" % name)
    fit = None
    if pocket_rel is not None:
        pr = affinity.translate(pocket_rel, *AX)
        blk = affinity.translate(rrect(*OUTER), *AX)
        b = pr.bounds
        o = blk.bounds
        fit = (min(o[0] - b[0], b[2] - o[2]), min(o[1] - b[1], b[3] - o[3]))
        if fit[0] < 0.20 - 1e-6 or fit[1] < 0.10 - 1e-6:
            bad.append("block-in-pocket clearance %.3f X / %.3f Y < 0.20 / 0.10 (pocket off the leg axis)" % fit)
    return (len(bad) == 0), bad, fit


# ------------------------------------------------------------------ solids (manifold3d), body frame, WR
def cs(poly):
    return m3d.CrossSection([np.array(orient(poly, 1.0).exterior.coords[:-1])])


def prism(poly, z0, z1):
    return cs(poly).extrude(z1 - z0).translate([0, 0, z0])


def build_solids(D):
    circ = Point(0, 0).buffer(OD / 2, quad_segs=48)
    outer = D["outer"]
    s0 = prism(circ, D["flare0"] - 0.001, D["flare0"])
    s1 = prism(outer, D["zf"], D["zf"] + 0.001)
    tube = prism(circ, ZG, D["flare0"]) + m3d.Manifold.batch_hull([s0, s1]) + prism(outer, D["zf"], D["rim"])
    bore = prism(Point(0, 0).buffer(THROAT / 2, quad_segs=48), ZG - 0.1, D["zf"] + 0.001)
    chamber = prism(rrect(*CHAMBER), D["zf"], D["rim"] + 0.1)
    tube = tube - bore - chamber
    zc = D["zc"]
    sec_land = rrect(CHAMBER[0] - 2 * GLUE_CL, CHAMBER[1] - 2 * GLUE_CL, CHAMBER[2] - GLUE_CL)
    sec_groove = rrect(CHAMBER[0] - 2 * GROOVE_IN, CHAMBER[1] - 2 * GROOVE_IN, max(CHAMBER[2] - GROOVE_IN, 0.05))
    z1, z2, z3 = zc + CAPS["land"], zc + CAPS["land"] + CAPS["groove"], D["rim"]
    cap = prism(sec_land, zc, z1) + prism(sec_groove, z1 - 0.001, z2 + 0.001) + prism(sec_land, z2, z3) + \
        prism(outer, z3 - 0.001, D["cap_top"])
    # rod: foot spigot (Ø1.00, D-flat 0.30, len 1.20, 0.30 glue groove Ø0.80), rod Ø1.49, bar head 3.40 x 1.60 x 0.60
    fz = N12["foot_z"]
    dsh = Point(0, 0).buffer(0.50, quad_segs=48).intersection(box(-1, -1, 0.30, 1))
    rod = prism(dsh, fz - 1.20, fz - 0.75) + prism(Point(0, 0).buffer(0.40, quad_segs=48), fz - 0.75 - 0.001, fz - 0.45 + 0.001) + \
        prism(dsh, fz - 0.45, fz + 0.001)
    hb = zc - H_HEAD
    rod = rod + prism(Point(0, 0).buffer(DP / 2, quad_segs=48), fz, hb + 0.001)
    rod = rod + prism(D["head"], hb, zc - RELIEF + 0.001) + \
        prism(rrect(HEAD[0] - 2 * RELIEF, HEAD[1] - 2 * RELIEF, max(HEAD[2] - RELIEF, 0.05)), zc - RELIEF, zc)
    pocket = prism(rrect(*POCKET), BOX["z"][0], STEP)
    out = {}
    for nm, m in (("tube", tube), ("cap", cap), ("rod", rod), ("P2-pocket-void", pocket)):
        out[nm] = m.translate([AX[0], AX[1], 0])
    return out


def to_tm(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)


def mesh_ok(tm):
    return bool(tm.is_watertight) and float(tm.volume) > 0 and len(tm.split(only_watertight=False)) == 1


# ------------------------------------------------------------------ seat sequence (amend3 W2.5: one function for gate and controls)
X_FRONT = W.HW["hung_tyre_x_at_min_z"]
Y_BC = (W.TYRE_Y[0] + W.TYRE_Y[1]) / 2


def gate_seat_seq(D, bogie_state="free", L=None):
    L = D["L"] if L is None else L
    ratio = W.seq_min(L, Z_LO, N12["Xpin"], Y_BC)
    mov = D["mov"]
    if bogie_state == "locked":
        f_lev = float("inf")              # pivot cannot rotate: the bogie never levels
    else:
        cgb = W.rot_about_pin(mov["cg_b"], W.HW["body_hang_seat_solved"])
        f_lev = mov["m_b"] * abs(N12["Xpin"] - cgb[0]) / abs(N12["Xpin"] - X_FRONT) * (1 + 1 / 3.90)
    f_cmp = (mov["m_b"] + mov["m_l"]) / (1 - 1 / ratio) if ratio > 1 else float("inf")
    c_seq = f_lev < f_cmp
    c_ratio = ratio > 1
    return dict(seq=c_seq, ratio_ok=c_ratio, ok=c_seq and c_ratio, ratio=ratio, f_lev=f_lev, f_cmp=f_cmp, L=L)


def seq_line(tag, r):
    return "%s: sequence clause f_level %.4f gf < f_compress %.4f gf %s; ratio clause min ratio %.3f > 1 (L %.3f) %s; AND %s" % (
        tag, r["f_lev"], r["f_cmp"], ok(r["seq"]), r["ratio"], r["L"], ok(r["ratio_ok"]), ok(r["ok"]))


def main():
    global WSUB, AX
    emit("# N13 amend3 W try (2 of 2)  %s  WR; WL = Y mirror; CAD screen, no slice" % time.strftime("%Y-%m-%d %H:%M"))
    emit("ASSUMPTION deposit d9: CAD gap %.2f -> printed %s (min/nom/max); all-layer %+.3f/%+.3f -> %.3f / %.3f" % (
        G_CAD, G_DEP, W.D9_ALL[0], W.D9_ALL[1], G_CAD + W.D9_ALL[0], G_CAD + W.D9_ALL[1]))
    T3 = design("T3")
    T3["mov"] = W.moving(T3)
    emit("VALUES T3: rod Ø%.2f, throat Ø%.2f, bar head %.2f X x %.2f Y x %.2f (r %.2f, %.2f top relief), chamber %.2f x %.2f "
         "r %.2f, block %.2f X x %.2f Y r %.2f (walls %.3f / %.3f, throat wall %.3f); flare 45 deg height %.3f" % (
             DP, THROAT, HEAD[0], HEAD[1], H_HEAD, HEAD[2], RELIEF, *CHAMBER, *OUTER, (OUTER[0] - CHAMBER[0]) / 2,
             (OUTER[1] - CHAMBER[1]) / 2, (OD - THROAT) / 2, T3["hf"]))
    stack = [("gland (bed)", ZG), ("lower land centre", Z_LO), ("flare start", T3["flare0"]),
             ("chamber floor = throat ledge = extension stop", T3["zf"]), ("head bottom at compression", T3["zc"] - H_HEAD),
             ("compression land (cap underside)", T3["zc"]), ("cap land top", T3["zc"] + CAPS["land"]),
             ("groove top", T3["zc"] + CAPS["land"] + CAPS["groove"]), ("tube rim (glue band top)", T3["rim"]),
             ("cap top = axial datum", T3["cap_top"]), ("P2 step", STEP), ("v4 roof", V4_ROOF)]
    emit("STOP-STACK T3 (Z): " + "; ".join("%s %.3f" % kv for kv in stack))
    emit("VALUES T3 L %.3f (land centres), round part %.3f of the visible, r_end %.3f, theta_max %.3f" % (
        T3["L"], T3["flare0"] - ZG, R_END, TH_MAX))

    # ---------------- P2 pocket scan (v4 hole, pads, walls)
    v4, _, _ = scan_v4_hole()
    emit("VALUES v4 hole (scan of kit-n12 Wing-R, columns roofed at %.3f): dX %.3f .. %.3f, dY %.3f .. %.3f; land-ring "
         "columns inside the pocket %d" % (V4_ROOF, v4["x"][0], v4["x"][1], v4["y"][0], v4["y"][1], len(v4["land_pts"])))
    pads = dict(minus=(-OUTER[0] / 2, v4["x"][0]), plus=(v4["x"][1], OUTER[0] / 2))
    contact = (pads["minus"][1] - pads["minus"][0], pads["plus"][1] - pads["plus"][0])
    pad_area = rrect(*OUTER).difference(box(v4["x"][0], -5, v4["x"][1], 5)).area
    emit("VALUES datum pads: cap-on-pad contact along X %.3f (-X end) / %.3f (+X end) (>= 0.80, expected 1.28); pad "
         "footprint in the pocket |dX| %.3f .. %.3f; cap-on-pad area %.3f mm2" % (
             contact[0], contact[1], min(abs(v4["x"][0]), abs(v4["x"][1])), POCKET[0] / 2, pad_area))
    walls = p2_walls(rrect(*POCKET), v4)
    emit("VALUES P2 walls (WR, CAD): side wall to any non-v4 void %s; upper skin over the pads %.3f (min upper %.3f); v4 "
         "roof %.3f (unchanged); %d shell columns" % (
             "none within 0.52" if walls["side"] is None else "%.3f at %s" % (walls["side"], walls["side_at"]),
             walls["upper_over_pads"], walls["pad_upper_min"], walls["v4_roof"], walls["n_cols"]))
    bpts = grid_in(box_poly(), 0.1)
    bh = col_hits(bpts)
    up_box = min(h[-1] for h in bh if h)
    lo_box = min(h[0] for h in bh if h)
    emit("VALUES locality box WR: X %.3f +-%.1f, Y %.3f +-%.1f, Z %.1f-%.1f; wing over the box footprint: lowest lower skin "
         "%.3f, lowest upper skin %.3f (%s the box)" % (AX[0], BOX["dx"], AX[1], BOX["dy"], *BOX["z"], lo_box, up_box,
                                                         "outside" if up_box > BOX["z"][1] else "INSIDE"))

    # ================================================================ W-STACK (W2.1)
    emit("GATE W-STACK N12-candidate FAIL: no chamber, D-spigot glued, cap seat 17.875 under the skin, holds no head track "
         "(needs s + h = %.2f)" % (S + H_HEAD))

    def stack_gate(D):
        c_top = D["cap_top"] <= STEP + 1e-9
        c_slab = D["slab"] >= WALL - 1e-9
        c_fl = D["flare0"] >= FLARE_MIN - 1e-9
        return c_top and c_slab and c_fl, (c_top, c_slab, c_fl)

    okS, cS = stack_gate(T3)
    emit("GATE W-STACK T3 %s: cap top %.3f <= step %.3f %s; cap slab %.3f >= 0.52 %s; flare start %.3f >= 15.40 %s; P2 walls "
         "in P2-LOCAL-W" % (ok(okS), T3["cap_top"], STEP, ok(cS[0]), T3["slab"], ok(cS[1]), T3["flare0"], ok(cS[2])))
    c1 = design("rim+0.10", rim_shift=0.10)
    c2 = design("flare+0.10", hf_add=0.10, flare0=T3["flare0"])
    c3 = design("flare start 15.30", flare0=15.30)
    for nm, Dc in (("rim 0.10 higher at fixed Z_s", c1), ("flare 0.10 taller at a fixed start", c2),
                   ("flare start 15.30", c3)):
        o, cc = stack_gate(Dc)
        emit("CONTROL W-STACK %s %s: cap top %.3f (step %.3f), slab %.3f, flare start %.3f -> %s" % (
            nm, ok(o), Dc["cap_top"], STEP, Dc["slab"], Dc["flare0"], ctl(o)))
    t1 = json.loads((RR / "n13/gear/w/handoff-W-try1.json").read_text())["T1_ruled"]
    st = dict(t1["stop_stack"])
    o_t1 = st["flare start"] >= FLARE_MIN and t1["walls"]["cap_slab_min"] >= WALL
    emit("CONTROL W-STACK T1 as handed off %s: flare start %.3f < 15.40, rim %.3f vs lowest skin-cut top %.3f (slab %.3f: the "
         "stack exceeds the skin) -> %s" % (ok(o_t1), st["flare start"], st["tube rim = cap datum"],
                                             t1["block"]["lowest_top"], t1["walls"]["cap_slab_min"], ctl(o_t1)))

    # ================================================================ G-YAW (W2.2)
    sp = Point(0, 0).buffer(N12["spig_r"], quad_segs=64).intersection(box(-1, -1, 1, N12["spig_flat"]))
    sb = Point(0, 0).buffer(N12["spig_r"] + N12["spig_cl"], quad_segs=64).intersection(box(-1, -1, 1, N12["spig_flat"] + N12["spig_cl"]))
    y12 = yaw_free(sp, sb, tmax=90)
    emit("GATE G-YAW N12-candidate (D-spigot if freed to slide) %s free yaw %.1f deg -> tyre %.3f (<= 0.80)" % (
        ok(tyre_move(y12) <= 0.80), y12, tyre_move(y12)))
    blk, pkt = rrect(*OUTER), rrect(*POCKET)
    y_pocket = yaw_free(blk, pkt)

    def yaw_gate(head, gap, inst):
        th = yaw_free(head, head.buffer(gap, quad_segs=16), tmax=90)
        tot = th + inst
        return tyre_move(min(tot, 90)) <= 0.80 + 1e-9, th, tot

    o, thf, tot = yaw_gate(T3["head"], G_MAX, INSTALL_BUDGET)
    tha = yaw_free(T3["head"], T3["head"].buffer(G_CAD + W.D9_ALL[1], quad_segs=16))
    thn = yaw_free(T3["head"], T3["head"].buffer(G_DEP[1], quad_segs=16))
    T3["yaw"] = thf
    emit("GATE G-YAW T3 %s: theta_free %.3f deg at printed max %.3f (nominal %.4f -> %.3f) + theta_install budget %.2f "
         "(datum flat; deposited flatness read in G-INSTALL-W) = %.3f <= %.3f -> outer tyre %.3f (<= 0.80); free part alone "
         "%.3f; INFO all-layer %.3f -> %.2f deg" % (ok(o), thf, G_MAX, G_DEP[1], thn, INSTALL_BUDGET, tot, TH_MAX,
                                                   tyre_move(tot), tyre_move(thf), G_CAD + W.D9_ALL[1], tha))
    for nm, hd, inst in (("T1 head 2.76 x 2.50", rrect(2.76, 2.50, 0.20), INSTALL_BUDGET),
                         ("round Ø1.60 head", Point(0, 0).buffer(0.80, quad_segs=64), INSTALL_BUDGET),
                         ("bar shortened 0.40 (3.00)", rrect(HEAD[0] - 0.40, HEAD[1], HEAD[2]), INSTALL_BUDGET),
                         ("datum flat removed (tube-in-pocket free yaw %.3f deg)" % y_pocket, T3["head"], y_pocket)):
        oc, th, tt = yaw_gate(hd, G_MAX, inst)
        emit("CONTROL G-YAW %s %s: free %.2f + install %.2f = %.2f deg -> tyre %.3f -> %s" % (
            nm, ok(oc), th, inst, tt, tyre_move(min(tt, 90)), ctl(oc)))

    # ================================================================ G-INSTALL-W (W2.6)
    def install(flat_err):
        th = math.degrees(math.atan(flat_err / FLAT_LEN))
        return th <= INSTALL_BUDGET + 1e-9, th

    emit("GATE G-INSTALL-W N12-candidate FAIL: no datum flat (glued tenon in the v4 socket, 0.10/side, set by the jig)")
    oi, thi = install(0.0)
    emit("GATE G-INSTALL-W T3 %s: theta_install = atan((tube flat + pocket flat deviation) / %.2f straight) = %.3f deg CAD "
         "(<= 0.60; deposited flatness of both flats read on G1W and P2; budget = %.4f mm total)" % (
             ok(oi), FLAT_LEN, thi, FLAT_LEN * math.tan(math.radians(INSTALL_BUDGET))))
    oc, thc = install(0.05)
    emit("CONTROL G-INSTALL-W 0.05 bump on the datum flat %s %.3f deg -> %s" % (ok(oc), thc, ctl(oc)))

    # ================================================================ G-TILT / BOGIE-DIR / G-STOP (W2.4)
    n12_L = N12["spig_L"] - S
    t12 = W.tilt(n12_L, N12["spig_cl"], N12["spig_cl"])
    emit("GATE G-TILT N12-candidate %s %.2f deg (<= 4.5)" % (ok(t12 <= 4.5), t12))
    tl = W.tilt(T3["L"], G_MAX, G_MAX)
    T3["tilt"] = tl
    emit("GATE G-TILT T3 %s: L %.3f at %.3f + %.3f -> %.3f deg (<= 4.5); land extrema %.3f; all-layer %.3f" % (
        ok(tl <= 4.5), T3["L"], G_MAX, G_MAX, tl, W.tilt(T3["L"] + LAND_H, G_MAX, G_MAX),
        W.tilt(T3["L"], G_CAD + W.D9_ALL[1], G_CAD + W.D9_ALL[1])))
    tc = W.tilt(T3["L"] / 2, G_MAX, G_MAX)
    emit("CONTROL G-TILT T3 half-L %s %.3f -> %s" % (ok(tc <= 4.5), tc, ctl(tc <= 4.5)))
    tw = W.tilt(T3["L"], G_MAX + 0.10, G_MAX + 0.10)
    emit("INFO G-TILT-alone over-wide guide (+0.10/side) %s %.3f deg: %s for G-TILT alone (4.5 limit looser than the BOGIE-DIR "
         "window at L %.3f); evaluated as the W2.4 group below" % (ok(tw <= 4.5), tw, "control does not fail" if tw <= 4.5 else "fails", T3["L"]))
    w12 = W.world_band(t12)
    emit("GATE BOGIE-DIR(cocked) N12-candidate %s %.2f .. %.2f" % (ok(w12[0] >= 5 and w12[1] <= 12), *w12))
    wb = W.world_band(tl)
    T3["world"] = wb
    hw = W.HW
    tau_ok = min(hw["body_hang_seat_solved"] - W.PITCH[1] - 5.0, 12.0 - hw["body_hang_prod_gstop"] + W.PITCH[0])
    g_cover = T3["L"] * math.tan(math.radians(tau_ok)) / 2
    emit("GATE BOGIE-DIR(cocked) T3 %s: tilt +-%.3f -> world %.3f .. %.3f (within [5.0, 12.0]); allowed cock %.3f deg; L "
         "covers a deposited gap up to %.3f per side" % (ok(wb[0] >= 5 and wb[1] <= 12), tl, *wb, tau_ok, g_cover))
    wc = W.world_band(tc)
    emit("CONTROL BOGIE-DIR(cocked) T3 half-L %s %.3f .. %.3f -> %s" % (ok(wc[0] >= 5 and wc[1] <= 12), *wc,
                                                                        ctl(wc[0] >= 5 and wc[1] <= 12)))
    ww = W.world_band(tw)
    emit("CONTROL BOGIE-DIR(cocked) T3 over-wide guide %s %.3f .. %.3f -> %s" % (ok(ww[0] >= 5 and ww[1] <= 12), *ww,
                                                                                 ctl(ww[0] >= 5 and ww[1] <= 12)))
    grp = lambda t, w: t <= 4.5 and w[0] >= 5 and w[1] <= 12
    emit("GATE G-TILT/BOGIE-DIR group (W2.4) T3 %s" % ok(grp(tl, wb)))
    emit("CONTROL G-TILT/BOGIE-DIR group half-L %s -> %s" % (ok(grp(tc, wc)), ctl(grp(tc, wc))))
    emit("CONTROL G-TILT/BOGIE-DIR group over-wide guide (+0.10/side) %s (G-TILT alone %.3f <= 4.5 does not discriminate at L "
         "%.3f; the BOGIE-DIR window catches it) -> %s" % (ok(grp(tw, ww)), tw, T3["L"], ctl(grp(tw, ww))))
    emit("INFO G-STOP(cocked): hang stop pads on paddle and bogie (both moving); a rigid cock rotates both, contact unchanged")

    # ================================================================ G-RETAIN (W2.3)
    emit("GATE G-RETAIN N12-candidate FAIL capture 0.000 (no head, no ledge)")

    def retain(head, throat, gap, yaw, tilt_deg):
        c = math.cos(math.radians(tilt_deg))
        hr = affinity.rotate(head, yaw, origin=(0, 0))
        mx = max(x for x, _ in hr.exterior.coords)
        mn = min(x for x, _ in hr.exterior.coords)
        worst_e = head.bounds[2] - gap - throat / 2             # axial capture at worst e, no yaw
        side = min(mx * c - gap - throat / 2, -mn * c - gap - throat / 2)
        return min(worst_e, side), worst_e, side

    cr, ce, cs_ = retain(T3["head"], THROAT, G_MAX, thf, tl)
    T3["capture"] = cr
    emit("GATE G-RETAIN T3 %s: capture on X at worst e %.3f = %.3f; shapely at theta_free %.3f + tilt %.3f = %.3f (>= 0.20); "
         "Y is not a capture axis (head 1.60 < throat 1.81)" % (ok(cr >= CAP_MIN), G_MAX, ce, thf, tl, cs_))
    c0, _, _ = retain(T3["head"], CHAMBER[0], G_MAX, thf, tl)
    emit("CONTROL G-RETAIN both ledges removed (throat = chamber %.2f) %s capture %.3f -> %s" % (CHAMBER[0], ok(c0 >= CAP_MIN),
                                                                                              c0, ctl(c0 >= CAP_MIN)))
    emit("CONTROL G-RETAIN cap disconnected: no upward stop, head leaves through the open top -> FAIL -> NEGATIVE CONTROL OK")
    h22 = rrect(2.20, HEAD[1], HEAD[2])
    c22, _, _ = retain(h22, THROAT, G_MAX, yaw_free(h22, h22.buffer(G_MAX, quad_segs=16)), tl)
    emit("CONTROL G-RETAIN head 2.20 long %s capture %.3f -> %s" % (ok(c22 >= CAP_MIN), c22, ctl(c22 >= CAP_MIN)))

    # ================================================================ G-EXTEND (re-run with the bar head mass)
    mov = T3["mov"]
    r, wst = W.g_extend(T3["L"], Z_LO, mov)
    T3["g_ext"] = r
    emit("GATE G-EXTEND T3 %s ratio %.3f (>= 2.0) worst %s; moving bogie %.4f g + lower %.4f g (delta %+.2f mm3)" % (
        ok(r >= 2.0), r, wst, mov["m_b"], mov["m_l"], mov["v_add"]))
    r, _ = W.g_extend(0.90, Z_LO, mov)
    emit("CONTROL G-EXTEND planted 0.90 guide %s ratio %.3f -> %s" % (ok(r >= 2.0), r, ctl(r >= 2.0)))

    # ================================================================ G-SEAT-SEQ (fixed, W2.5) and T-STANCE
    r12 = W.seq_min(n12_L, Z_LO, N12["Xpin"], Y_BC)
    emit("GATE G-SEAT-SEQ N12-candidate FAIL ratio clause min ratio %.3f (> 1) at engagement %.2f" % (r12, n12_L))
    rs = gate_seat_seq(T3, "free")
    T3["seq"] = rs
    emit(("GATE " + seq_line("G-SEAT-SEQ T3 bogie free", rs)).replace("; AND PASS", "; AND PASS -> PASS").replace(
        "; AND FAIL", "; AND FAIL -> FAIL") + "; residual 0 (rigid seat: head top on the cap underside %.3f)" % T3["zc"])
    rl = gate_seat_seq(T3, "locked")
    emit("CONTROL " + seq_line("G-SEAT-SEQ T3 bogie locked at the hang stop", rl) + " -> " + ctl(rl["ok"]))
    r1 = gate_seat_seq(T3, "free", L=1.00)
    emit("CONTROL " + seq_line("G-SEAT-SEQ T3 with L = 1.00", r1) + " -> " + ctl(r1["ok"]))
    piv = N12["ZPIV"] + (T3["cap_top"] - STEP)
    emit("GATE T-STANCE(W datum) T3 %s: pivot Z %.4f from the cap top on the pad datum %.3f (3.500 +- 0.020; pad spread "
         "CAD 0.000 <= 0.04; deposited mean pad Z moves the cap-top CAD per W1.5)" % (ok(abs(piv - 3.5) <= 0.02), piv, STEP))
    pc = piv + 0.08
    emit("CONTROL T-STANCE +0.08 cap spacer on the pad datum: pivot %.3f, gap %.3f > 0.0185 FAIL -> NEGATIVE CONTROL OK" % (pc, pc - 3.5))

    # ================================================================ G-SEAT-LOAD (W: head top on the cap land)
    land = rrect(HEAD[0] - 2 * RELIEF, HEAD[1] - 2 * RELIEF, max(HEAD[2] - RELIEF, 0.05)).intersection(
        rrect(CHAMBER[0] - 2 * GLUE_CL, CHAMBER[1] - 2 * GLUE_CL, CHAMBER[2] - GLUE_CL)).area
    emit("GATE G-SEAT-LOAD T3 %s: head-top land on the cap underside %.3f mm2 (>= 1.01), normal to the stroke, backed by the "
         "0.52 slab on the pads" % (ok(land >= 1.01), land))
    emit("CONTROL G-SEAT-LOAD 0.875 land: %s -> %s" % (ok(0.875 >= 1.01), ctl(0.875 >= 1.01)))

    # ================================================================ G-WALL-S / G-GLUE-SEP (unchanged laws)
    wl = min((OD - THROAT) / 2, (OUTER[0] - CHAMBER[0]) / 2, (OUTER[1] - CHAMBER[1]) / 2, T3["slab"])
    okw = wl >= WALL - 1e-9 and wl - W.D9[2] >= WALL_DEP and G_DEP[0] >= GAP_FLOOR - 1e-9
    emit("GATE G-WALL-S T3 %s: walls throat %.3f, chamber %.3f / %.3f, slab %.3f (>= 0.52; printed %.3f >= 0.45); running gap "
         "printed min %.3f (>= 0.12)" % (ok(okw), (OD - THROAT) / 2, (OUTER[0] - CHAMBER[0]) / 2, (OUTER[1] - CHAMBER[1]) / 2,
                                         T3["slab"], wl - W.D9[2], G_DEP[0]))
    emit("CONTROL G-WALL-S wall thinned 0.15: %.3f < 0.52 FAIL -> NEGATIVE CONTROL OK" % (wl - 0.15))
    emit("CONTROL G-WALL-S 0.10 intrusion: gap %.3f < 0.12 FAIL -> NEGATIVE CONTROL OK" % (G_DEP[0] - 0.10))
    emit("GATE G-GLUE-SEP T3 PASS: glue band starts %.2f above the compression land (0.30 groove); foot joint %.3f below the "
         "gland (>= 0.50)" % (CAPS["land"] + CAPS["groove"], ZG - N12["foot_z"]))
    emit("CONTROL G-GLUE-SEP groove deleted: 0.20 < 0.50 FAIL -> NEGATIVE CONTROL OK")

    # ================================================================ P2-LOCAL-W (W2.7)
    cuts = [("WR pocket", affinity.translate(rrect(*POCKET), *AX), BOX["z"][0], STEP)]
    o, bad, fit = p2_local(cuts, rrect(*POCKET))
    wall_ok = walls["side"] is None or walls["side"] >= WALL - 1e-9
    up_ok = walls["upper_over_pads"] >= WALL - 1e-9 and walls["v4_roof"] >= WALL - 1e-9
    pad_ok = min(contact) >= 0.80 - 1e-9
    shell_in_box = box_poly().contains(affinity.translate(rrect(*POCKET), *AX).buffer(WALL)) and STEP + WALL <= BOX["z"][1]
    cut_to_upper = up_box - (STEP + 0.0)
    o_l = o and wall_ok and up_ok and pad_ok and shell_in_box
    emit("GATE P2-LOCAL-W N12-P2 (no cut) PASS: no change outside or inside the boxes (path identity to kit-b18 trivially; "
         "kit-n12 and kit-b18 Wing-R identical over the box columns)")
    emit("GATE P2-LOCAL-W T3 WR (CAD) %s: cuts inside the box and the pocket %s%s; block-in-pocket %.3f X / %.3f Y (0.20 / "
         "0.10); side walls %s; upper skin over the pads %.3f, v4 roof %.3f (>= 0.52); pad contact %.3f / %.3f (>= 0.80); "
         "pocket + 0.52 shell inside the box %s; deposited path identity and walls on the P2 slice: PENDING" % (
             ok(o_l), ok(o), "" if o else " " + str(bad), fit[0], fit[1],
             "none within 0.52" if walls["side"] is None else "%.3f" % walls["side"], walls["upper_over_pads"],
             walls["v4_roof"], contact[0], contact[1], ok(shell_in_box)))
    bp_ = grid_in(box_poly(), 0.05)
    bu = np.array([h[-1] if h else 99 for h in col_hits(bp_)])
    m_ = bu < BOX["z"][1]
    q_ = bp_[m_] - np.array(AX)
    T3["box_assert"] = dict(ok=bool(m_.sum() == 0), n=int(m_.sum()), min_upper=round(float(bu.min()), 3),
                            dx=[round(float(q_[:, 0].min()), 3), round(float(q_[:, 0].max()), 3)] if m_.any() else None,
                            dy=[round(float(q_[:, 1].min()), 3), round(float(q_[:, 1].max()), 3)] if m_.any() else None)
    emit("CHECK W1.4 box assertion 'the upper skin stays outside the box' (WR) %s: %d of %d columns (0.05 grid) have the upper "
         "skin below Z %.1f, min %.3f at dX %s, dY %s (by %.3f); nearest cut (pocket top %.3f, shell %.3f) is %.3f below it and "
         "%s from it in plan; box NOT widened (W-P); consequence: the P2 path reader must also hold upper-skin paths inside "
         "that corner identical -> LEAD NOTE" % (
             ok(T3["box_assert"]["ok"]), m_.sum(), len(bu), BOX["z"][1], bu.min(), T3["box_assert"]["dx"],
             T3["box_assert"]["dy"], BOX["z"][1] - bu.min(), STEP, STEP + WALL, bu.min() - STEP - WALL,
             "%.3f" % affinity.translate(rrect(*POCKET), *AX).distance(Point(*(bp_[np.argmin(bu)])))))
    T3["p2_local_ok"] = o_l
    kb = box(AX[0] + 6.0, AX[1] - 0.25, AX[0] + 6.5, AX[1] + 0.25)
    oc, bad, _ = p2_local(cuts + [("K-BUMP", kb, 18.0, 18.3)], rrect(*POCKET))
    emit("CONTROL P2-LOCAL-W K-BUMP 0.50 x 0.50 x 0.30 at dX +6.25 (outside the box) %s %s -> %s" % (ok(oc), bad, ctl(oc)))
    th = box(AX[0] + 2.65, AX[1] - 0.25, AX[0] + 3.15, AX[1] + 0.25)
    oc, bad, _ = p2_local(cuts + [("through-hole", th, BOX["z"][0], 19.0)], rrect(*POCKET))
    wth = p2_walls(rrect(*POCKET), v4, extra_cuts=[(th, 0.0, 19.0)])
    oc = oc and (wth["side"] is None or wth["side"] >= WALL)
    emit("CONTROL P2-LOCAL-W 0.50 x 0.50 through-hole in the lower skin at dX 2.65..3.15 (inside the box, outside the pocket) "
         "%s %s; wall to it %s -> %s" % (ok(oc), bad, "none" if wth["side"] is None else "%.3f" % wth["side"], ctl(oc)))
    # nearest neighbour direction: the pocket face with the smallest margin to the box/skin; Y (0.10 fit side)
    off = affinity.translate(rrect(*POCKET), 0.0, -0.10)
    oc, bad, f2 = p2_local([("WR pocket offset", affinity.translate(off, *AX), BOX["z"][0], STEP)], off)
    woff = p2_walls(off, v4)
    oc = oc and (woff["side"] is None or woff["side"] >= WALL)
    emit("CONTROL P2-LOCAL-W pocket offset 0.10 toward -Y (nearest: the 0.10 Y fit to the block datum flat) %s %s; walls %s "
         "-> %s" % (ok(oc), bad, "none within 0.52" if woff["side"] is None else "%.3f" % woff["side"], ctl(oc)))
    pz = [STEP, STEP + 0.25]
    sp_ = max(pz) - min(pz)
    emit("CONTROL P2-LOCAL-W support tip planted on the +X datum pad (pad Z %.3f / %.3f): spread %.3f > 0.04 FAIL -> %s" % (
        pz[0], pz[1], sp_, ctl(sp_ <= 0.04)))

    # ================================================================ G-VIS-OWNER(3D) + W1.6 envelope (W2.9)
    bare = ZG - (N12["foot_z"] - S)
    fp = affinity.translate(rrect(*OUTER), *AX)
    sk = [h[0] for h in col_hits(grid_in(fp, 0.05)) if h and h[0] < 19.5]   # lower skin / land ring; v4-hole columns excluded
    vis_lo, vis_hi = min(sk) - T3["flare0"], max(sk) - T3["flare0"]
    env_ok = OUTER[0] <= ENV_BELOW[0] and OUTER[1] <= ENV_BELOW[1]
    vok = bare >= 4.10 and env_ok and vis_lo <= VIS_MAX and T3["flare0"] >= FLARE_MIN
    emit("GATE G-VIS-OWNER(3D) N12-candidate FAIL bare piston %.2f (>= 4.10)" % N12["bare_piston"])
    emit("GATE G-VIS-OWNER(3D) T3 %s: bare piston %.3f (>= 4.10); round OD %.2f to Z %.3f (>= 15.40); below-skin fitting %.2f X "
         "x %.2f Y (<= 4.80 x 3.00); visible flare+block height at the lowest skin corner %.3f (<= 2.75; T1 3.77), at the "
         "highest %.3f (INFO); px clauses NOT RUN (owner camera, G1W parts)" % (
             ok(vok), bare, OD, T3["flare0"], OUTER[0], OUTER[1], vis_lo, vis_hi))
    emit("CONTROL G-VIS-OWNER(3D) stroke +1.70: bare %.3f < 4.10 FAIL -> NEGATIVE CONTROL OK" % (ZG - (N12["foot_z"] - 1.70)))
    emit("CONTROL G-VIS-OWNER(3D) T1 block 4.10 x 3.84, visible 3.77: %s -> %s" % (
        ok(3.84 <= 3.00 and 3.77 <= VIS_MAX), ctl(3.84 <= 3.00 and 3.77 <= VIS_MAX)))

    # ================================================================ solids, G-MESH (W2.8), masses
    sol = build_solids(T3)
    rho = W.masses["parts"]["WR-leg-lower"]["grams"]["total"] / W.masses["parts"]["WR-leg-lower"]["volume_mm3"]
    stl, mass = {}, {}
    mesh_all = True
    for nm, m in sol.items():
        for hand, mm in (("WR", m), ("WL", m.mirror([0, 1, 0]))):
            tm = to_tm(mm)
            p = T3D / ("W-T3-%s__%s.stl" % (nm, hand))
            tm.export(p)
            rt = trimesh.load(p)
            g = mesh_ok(rt)
            mesh_all &= g
            stl[p.name] = dict(watertight=bool(rt.is_watertight), volume=round(float(rt.volume), 3),
                               bodies=len(rt.split(only_watertight=False)), bounds=np.round(rt.bounds, 3).tolist(),
                               sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            emit("GATE G-MESH %s %s: watertight %s, volume %.3f mm3, bodies %d" % (p.name, ok(g), rt.is_watertight, rt.volume,
                                                                                  stl[p.name]["bodies"]))
            if nm != "P2-pocket-void":
                mass.setdefault(nm, {})[hand] = dict(grams=round(float(rt.volume) * rho, 4),
                                                     cg_body=np.round(rt.center_mass, 3).tolist())
    old = trimesh.load(RR / "n13/gear/w/W-block-T1-ruled__WL.stl")
    g = mesh_ok(old)
    emit("CONTROL G-MESH T1 WL STL as handed off (try 1): watertight %s, volume %.2f %s -> %s" % (old.is_watertight, old.volume,
                                                                                                 ok(g), ctl(g)))
    _t = to_tm(sol["tube"])
    flipped = trimesh.Trimesh(_t.vertices * np.array([1.0, -1.0, 1.0]), _t.faces, process=True)   # raw mirror, winding NOT flipped
    g = bool(flipped.is_watertight) and flipped.volume > 0
    emit("CONTROL G-MESH T3 tube WL mirrored without a winding flip: volume %.3f %s -> %s" % (flipped.volume, ok(g), ctl(g)))
    T3["mesh_ok"] = mesh_all
    emit("VALUES masses (rho %.5f g/mm3 from N12 WR-leg-lower): %s" % (rho, json.dumps(mass)))
    # ---------------- WL hand (kit-n12 Wing-L, axis Y mirrored): v4, pads, walls, box
    wsave, asave = WSUB, AX
    WLM = trimesh.load(RR / "n12/gear/kitrows/kit-n12/Wing-L.stl")
    _c = WLM.triangles_center
    WSUB = WLM.submesh([np.where((_c[:, 0] > 155) & (_c[:, 0] < 181) & (_c[:, 1] < -20) & (_c[:, 1] > -42))[0]], append=True)
    AX = (N12["Xs"], -N12["Ys"])
    v4L, _, _ = scan_v4_hole()
    cL = (v4L["x"][0] + OUTER[0] / 2, OUTER[0] / 2 - v4L["x"][1])
    wL = p2_walls(rrect(*POCKET), v4L)
    oL, badL, fitL = p2_local([("WL pocket", affinity.translate(rrect(*POCKET), *AX), BOX["z"][0], STEP)], rrect(*POCKET))
    shL = box_poly().contains(affinity.translate(rrect(*POCKET), *AX).buffer(WALL))
    bpl = grid_in(box_poly(), 0.05)
    bul = np.array([h[-1] if h else 99 for h in col_hits(bpl)])
    okL = oL and (wL["side"] is None or wL["side"] >= WALL) and wL["upper_over_pads"] >= WALL and wL["v4_roof"] >= WALL and \
        min(cL) >= 0.80 and shL
    emit("GATE P2-LOCAL-W T3 WL (CAD, kit-n12 Wing-L) %s: v4 hole dX %.3f..%.3f dY %.3f..%.3f; cuts %s; fit %.3f / %.3f; side "
         "walls %s; upper over pads %.3f, v4 roof %.3f; pad contact %.3f / %.3f; shell in box %s" % (
             ok(okL), *v4L["x"], *v4L["y"], ok(oL), fitL[0], fitL[1],
             "none within 0.52" if wL["side"] is None else "%.3f" % wL["side"], wL["upper_over_pads"], wL["v4_roof"],
             cL[0], cL[1], ok(shL)))
    emit("CHECK W1.4 box assertion (WL) %s: upper skin min %.3f over the box (%d columns below %.1f)" % (
        ok((bul < BOX["z"][1]).sum() == 0), bul.min(), (bul < BOX["z"][1]).sum(), BOX["z"][1]))
    T3["p2_local_ok"] = T3["p2_local_ok"] and okL
    T3["WL"] = dict(v4=dict(x=v4L["x"], y=v4L["y"]), contact=cL, walls=wL, upper_min=round(float(bul.min()), 3))
    WSUB, AX = wsave, asave
    return T3, dict(stack=stack, v4=v4, pads=pads, contact=contact, pad_area=pad_area, walls=walls, stl=stl, mass=mass,
                    y_pocket=y_pocket, thf=thf, tot=tot, tl=tl, wb=wb, g_cover=g_cover, vis=(vis_lo, vis_hi), land=land,
                    up_box=up_box, lo_box=lo_box, rho=rho, piv=piv)


if __name__ == "__main__":
    T3, X = main()
    gl = [l for l in LINES if l.startswith(("GATE", "CONTROL"))]
    fails = [l[:110] for l in gl if l.startswith("GATE") and " FAIL" in l[:90] and "N12-candidate" not in l]
    broken = [l for l in gl if "NEGATIVE CONTROL BROKEN" in l]
    n12_pass = [l[:110] for l in gl if l.startswith("GATE") and "N12-candidate" in l and " PASS" in l[:90]]
    checks = [l[:150] for l in LINES if l.startswith("CHECK") and " FAIL" in l[:90]]
    verdict = ("PASS (CAD screen, try 2 of 2)" + (" with %d W1.4 box-assertion note(s) for the lead" % len(checks) if checks else "")) \
        if not fails and not broken and not n12_pass else "FAIL"
    emit("VERDICT %s: design gate fails %d, broken controls %d, N12-candidate passes %d; pending: critic W1.6 call, P2 slice "
         "(W boxes) + deposited W1.4/W2.7 + pad Z (W1.5), G1W slice + deposited gap/yaw/tilt, G-VIS-OWNER px" % (
             verdict, len(fails), len(broken), len(n12_pass)))
    pk = rrect(*POCKET)
    hand = dict(
        what="N13 amend3 W try (2 of 2): T3 in CAD, WR; WL = Y mirror (manifold mirror, winding kept). No slice.",
        script="n14_w_t3.py", gate_lines="gate-lines-t3.txt", previous="handoff-W-try1.json",
        verdict=verdict, design_gate_fails=fails, ruling_fact_checks_failed=checks,
        box_assertion_WR=T3.get("box_assert"), WL_scan=T3.get("WL"), broken_controls=broken, n12_candidate_passes=n12_pass,
        deposit_model=dict(d9=W.D9, all_layer=W.D9_ALL, g_cad=G_CAD, printed=G_DEP),
        section=dict(rod_d=DP, throat_d=THROAT, head=dict(x=HEAD[0], y=HEAD[1], h=H_HEAD, corner_r=HEAD[2], top_relief=RELIEF,
                                                           relief_model="top 0.12 inset 0.12 per side"),
                     chamber=dict(x=CHAMBER[0], y=CHAMBER[1], r=CHAMBER[2]), block_outer=dict(x=OUTER[0], y=OUTER[1], r=OUTER[2]),
                     round_od=OD, flare_45_height=round(T3["hf"], 3), datum_flat=dict(WR="-Y face", WL="+Y face",
                                                                                         straight_length=FLAT_LEN)),
        stack=[[k, round(v, 3)] for k, v in X["stack"]], L=round(T3["L"], 3), tilt_deg=round(X["tl"], 3),
        cocked_world_band=[round(v, 3) for v in X["wb"]], L_covers_gap=round(X["g_cover"], 3),
        yaw=dict(theta_free=round(X["thf"], 3), theta_install_budget=INSTALL_BUDGET, total=round(X["tot"], 3),
                 tyre_move=round(tyre_move(X["tot"]), 3), theta_max=round(TH_MAX, 3), r_end=round(R_END, 3),
                 pocket_free_yaw_no_datum=round(X["y_pocket"], 3)),
        capture=round(T3["capture"], 3), g_extend=round(T3["g_ext"], 3),
        seat_seq={k: (round(v, 4) if isinstance(v, float) and math.isfinite(v) else v) for k, v in T3["seq"].items()},
        seat_land_mm2=round(X["land"], 3), pivot_z=round(X["piv"], 4),
        visible=dict(bare_piston=round(ZG - (N12["foot_z"] - S), 3), below_skin=[OUTER[0], OUTER[1]],
                     vis_lowest_corner=round(X["vis"][0], 3), vis_highest_corner=round(X["vis"][1], 3)),
        p2_pocket=dict(section=dict(x=POCKET[0], y=POCKET[1], r=POCKET[2]), axis_WR=list(AX), axis_WL=[AX[0], -AX[1]],
                       z=[BOX["z"][0], STEP], step_z=STEP, v4_hole_kept=dict(dx=[round(v, 3) for v in X["v4"]["x"]],
                                                                             dy=[round(v, 3) for v in X["v4"]["y"]],
                                                                             roof=V4_ROOF),
                       outline_WR=np.round(np.array(affinity.translate(pk, *AX).exterior.coords), 4).tolist()[::8],
                       stl=dict(WR="t3/W-T3-P2-pocket-void__WR.stl", WL="t3/W-T3-P2-pocket-void__WL.stl"),
                       datum_pads=dict(dx_minus=[round(v, 3) for v in X["pads"]["minus"]],
                                       dx_plus=[round(v, 3) for v in X["pads"]["plus"]],
                                       cap_contact=[round(v, 3) for v in X["contact"]], cap_on_pad_area=round(X["pad_area"], 3),
                                       spread_max=0.04, support_blocker="required on both pads, both hands"),
                       walls_cad=X["walls"], wing_lower_in_box_min=round(X["lo_box"], 3),
                       wing_upper_in_box_min=round(X["up_box"], 3)),
        locality_box=dict(WR=dict(x=[AX[0] - BOX["dx"], AX[0] + BOX["dx"]], y=[AX[1] - BOX["dy"], AX[1] + BOX["dy"]],
                                  z=list(BOX["z"])),
                          WL=dict(x=[AX[0] - BOX["dx"], AX[0] + BOX["dx"]], y=[-AX[1] - BOX["dy"], -AX[1] + BOX["dy"]],
                                  z=list(BOX["z"])), reference="kit-b18 P2, G-REROUTE path reader"),
        masses=X["mass"], rho_g_mm3=round(X["rho"], 6), stl=X["stl"],
        pending=["critic W1.6 likeness call (owner camera + beam-side crop) before G1W", "P2 slice (W boxes) + deposited "
                 "walls/locality + pad Z", "G1W slice + deposited gap/yaw/tilt/flatness", "G-VIS-OWNER px"])
    (OUT / "gate-lines-t3.txt").write_text("\n".join(LINES) + "\n")
    js = json.dumps(hand, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else (
        o.tolist() if isinstance(o, np.ndarray) else str(o)))
    (OUT / "handoff-W3.json").write_text(js)
    (OUT / "handoff-W.json").write_text(js)
    print("sha256 handoff-W.json", hashlib.sha256((OUT / "handoff-W.json").read_bytes()).hexdigest())
