"""C31 Z12 / R18 stand (F8-LIFT item 3) in manifold3d, on the c30stand design.

usage: c31stand.py SRC_KIT DST_KIT CG_JSON [--peg-x X] [--neck-r R]
  SRC_KIT: kit with STLs + geometry.json (run76kit).  DST_KIT: fresh folder (copied, then the Stand STL and the Fore socket rewritten).
  CG_JSON: c31cg.py output (deposited installed CG, route A).  The 15 deg peg axis passes through it (R18 peg <= 0.50).
  --peg-x / --neck-r build control variants only (never shipped).

Design = c30stand (C29 build.py stand x S in plan, height and centreline; base skins 1.4 ABSOLUTE; footprint NOT enlarged), with R18:
  - neck O6.8 nominal (r 3.4);
  - peg 5.0 x 4.0 (C30 4.0 x 3.2 x K 1.25; diagonal 6.40 < 6.8), socket 5.4 x 4.4 (0.20 / side, inside 0.15-0.25), lead-in
    0.8 S at the mouth, depths C29 x S;
  - neck cut (the shoulder under the belly) at the MEASURED belly: z = min belly z over the shoulder disc + 2.0 - 1.0 (gap) - 0.35
    (5 deg extraction tilt at the shoulder) - 0.05.  The C29 x S cut (pivot - 0.65 S = 10.49) leaves only 0.17-0.30 to the
    C31 belly (10.66-10.79), under R18's 1.0.  The peg root runs down to q -2.5 S, inside the neck, so it stays one body.
  - the old C29 x S socket (pivot 100.861 S) refilled from the local belly hull; the new socket cut through every Fore colour body.
Geometry terms for the gate (seat, rock, walls, static / swept / extraction clearances) go to DST_KIT/stand31.json; geometry.json
gets "stand31" (read by slice_c31.stand_socket_blocker and c31standg.py).
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
import c30stand as T  # noqa: E402
import c31geo as C  # noqa: E402

S = G.S
M = G.M
PITCH, H = T.PITCH, T.H
BASE_A, BASE_B, BASE_T = T.BASE_A, T.BASE_B, T.BASE_T
NECK_R = 3.4
PEG = (2.5, 2.0)
SOCK = (2.7, 2.2)
LEAD = T.LEAD
PZ = T.PZ
RQ, AX = T.RQ, T.AX
OLD_PIVOT = T.OLD_PIVOT
PEG_ROOT = -2.5 * S
CLR, TILT_ALLOW, CUT_MARGIN = 1.0, 0.35, 0.05
EXTRACT, EXTRACT_STEP, TILT = 18.0, 0.5, 5.0
SWEEP_STEP = 1.0
PLAY = 0.35


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def mt(A):
    return tuple(tuple(float(x) for x in r) for r in A)


def post(m, pivot):
    return m.transform(mt(np.c_[RQ, np.asarray(pivot, float)]))


def peg(shift=0.0):
    hx, hy = PEG
    m = T.loft_hull([T.rect(PEG_ROOT, hx, hy), T.rect(6.6 * S, hx, hy), T.rect(7.0 * S, hx - .5, hy - .5)])
    return m.translate((shift, 0, 0))


def socket():
    hx, hy = SOCK
    return T.loft_hull([T.rect(-3 * S, hx + LEAD, hy + LEAD), T.rect(.6 * S, hx, hy), T.rect(7.0 * S, hx, hy)])


def clr_q(cut_z):
    """the aircraft-frame clearance box (C29 x S plan, z from the neck cut) relative to the pivot, expressed in q"""
    clr = G.box(-15.861 * S, 9.139 * S, -6 * S, 6 * S, cut_z - PZ, 8.6 * S)
    return clr.transform(mt(np.c_[RQ.T, np.zeros(3)]))


def stand_body_q(cut_z, neck=NECK_R, a=BASE_A, b=BASE_B):
    """base + tube - clearance box: the stand WITHOUT the peg (its top face is the shoulder)"""
    return (T.base(a, b) + T.tube(neck)) - clr_q(cut_z)


def stand_q(cut_z, neck=NECK_R, a=BASE_A, b=BASE_B, peg_shift=0.0):
    return stand_body_q(cut_z, neck, a, b) + peg(peg_shift)


def neck_diameter(st_q, zs=None):
    zs = zs or [-7.0 * S, -5.0 * S, -3.0 * S]
    out = []
    for z in zs:
        b = st_q.slice(z).bounds()
        out.append(round(min(b[2] - b[0], b[3] - b[1]), 4))
    return min(out)


def belly_min(fore_tm, pivot, cut_guess):
    """lowest Fore surface z over the shoulder disc (+2.0 in plan) of a cut at cut_guess"""
    q = (cut_guess - PZ) / AX[2]
    c = pivot + AX * q
    rx, ry = NECK_R / math.cos(math.radians(PITCH)) + 2.0, NECK_R + 2.0
    pts = [(c[0] + rx * u, ry * v) for u in np.linspace(-1, 1, 41) for v in np.linspace(-1, 1, 41) if u * u + v * v <= 1.0]
    o = np.array([[x, y, -50.0] for x, y in pts])
    loc, ray, _ = fore_tm.ray.intersects_location(o, np.tile([0, 0, 1.0], (len(o), 1)))
    first = np.full(len(o), np.inf)
    np.minimum.at(first, ray, loc[:, 2])
    return float(first[np.isfinite(first)].min()), int(np.isfinite(first).sum()), len(o)


def rot_about(pts, c, axis, deg):
    a = math.radians(deg)
    k = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    return (np.asarray(pts) - c) @ R.T + c, R


def swept_envelope(kit, geo, g, extra=0.0):
    """Truck + Tyres swept about the unit pivot (y axis) over +-(climb + 2) deg in 1 deg steps: union of the convex hulls of
    consecutive poses (a superset of the swept solid), offset outward by the play bound later (gap - PLAY)."""
    u = C.unit_info(g)
    V = np.vstack([trimesh.load(kit / "stl" / p["stl"]).vertices for p in geo["parts"][g] if p["feature"] in ("Truck", "Tyres")])
    c = np.array([u["X"], u["Y"], u["Z0"]])
    lim = u["climb"] + 2.0 + extra
    upright=geo.get("c32_gear",{}).get(g)
    if upright:
        c=np.asarray(upright["pivot"])
        lim=max(lim,14.+extra)
    angs = np.arange(-lim, lim + 1e-9, SWEEP_STEP)
    if upright:
        # Include the full arc and the translation of the *printed* pin.
        # The enclosing hull of poses is conservative; the added .001
        # covers chord sag of a <=10 mm radius under a 1 degree sweep.
        from scipy.spatial import ConvexHull
        V=V[ConvexHull(V).vertices]
        assert np.linalg.norm(V-c,axis=1).max()<=10
        poses=np.vstack([rot_about(V,c,(0,1,0),a)[0] for a in angs])
        hull=M.hull_points(poses.tolist())
        pose=upright["stop"]
        extension=pose["drop"]+upright["datum"]["leg_shift"]
        assert extension<=.80 and abs(pose["du"])<=.20
        env=hull.minkowski_sum(G.box(-.201,.201,-.161,.161,-.801,.401))
        return env,dict(pivot=c.tolist(),range_deg=[float(-lim),float(lim)],step=SWEEP_STEP,n=len(angs),
                        translation=[.2,.16,-.80,.40],chord_allowance=.001)
    poses = [rot_about(V, c, (0, 1, 0), a)[0] for a in angs]
    hulls = [M.hull_points([tuple(map(float, p)) for p in np.vstack([A, B_])]) for A, B_ in zip(poses[:-1], poses[1:])]
    return G.union(hulls), dict(pivot=c.tolist(), range_deg=[float(-lim), float(lim)], step=SWEEP_STEP, n=len(angs))


def main():
    src, dst, cgj = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text())
    if dst.exists():
        raise SystemExit(f"{dst} exists: use a fresh run folder")
    shutil.copytree(src / "stl", dst / "stl")
    shutil.copy(src / "geometry.json", dst / "geometry.json")
    geo = json.loads((dst / "geometry.json").read_text())
    Cg = np.array(cgj["cg"])
    if arg("--peg-x"):
        pivot = np.array([float(arg("--peg-x")), 0.0, PZ])
    else:
        t = (Cg[2] - PZ) / AX[2]
        pivot = np.array([Cg[0] - AX[0] * t, 0.0, PZ])
    neck = float(arg("--neck-r", NECK_R))
    # ---------------------------------------------------------------- Fore: refill old socket, cut new
    fore = list(geo["parts"]["Fuselage_Fore"])
    meshes = {p["stl"]: trimesh.load(dst / "stl" / p["stl"], process=True) for p in fore}
    mf = {k: G.from_arrays(m.vertices, m.faces) for k, m in meshes.items()}
    fu = G.union(list(mf.values()))
    old = post(T.old_socket(), OLD_PIVOT)
    ob = np.array(old.bounding_box())
    loc = fu ^ G.box(ob[0] - 4, ob[3] + 4, ob[1] - 4, ob[4] + 4, ob[2] - 2, ob[5] + 2)
    vv, _ = G.mesh_arrays(loc)
    hull = M.hull_points([tuple(map(float, p)) for p in vv])
    refill = (old ^ hull) - fu
    shell = G.box(ob[0] - .6, ob[3] + .6, ob[1] - .6, ob[4] + .6, ob[2] - .6, ob[5] + .6) - G.box(*ob[[0, 3, 1, 4, 2, 5]])
    host = max(mf, key=lambda k: (mf[k] ^ (old ^ hull)).volume() + (mf[k] ^ shell).volume())
    mf[host] = mf[host] + refill
    new = post(socket(), pivot)
    for k in mf:
        mf[k] = mf[k] - new
    for k, m in mf.items():
        v, f = G.mesh_arrays(m)
        trimesh.Trimesh(v, f).export(dst / "stl" / k)
    fu2 = G.union(list(mf.values()))
    fum = trimesh.Trimesh(*G.mesh_arrays(fu2))
    # ---------------------------------------------------------------- neck cut from the measured belly (2 passes)
    cut = PZ - 0.65 * S
    for _ in range(3):
        bz, nhit, npts = belly_min(fum, pivot, cut)
        cut = bz - CLR - TILT_ALLOW - CUT_MARGIN
    walls = {}
    for g in [k for k in geo["parts"] if k.startswith("Gear_") and "Gauge" not in k]:
        void = C.socket_cut(g)[0]
        walls[g] = round(new.min_gap(void, 20.0), 4)
    # ---------------------------------------------------------------- stand
    st_q = stand_q(cut, neck)
    st = post(st_q, pivot)
    sname = next(p["stl"] for p in geo["parts"]["Stand"])
    v, f = G.mesh_arrays(st)
    tm = trimesh.Trimesh(v, f)
    tm.export(dst / "stl" / sname)
    gens = st.num_genus() if hasattr(st, "num_genus") else None
    parts_n = len(tm.split(only_watertight=False))
    # seat: lowest q at which a ring 0.4 outside the socket is fully enclosed by the Fore solid
    q_enc = None
    for qz in np.arange(-3 * S, 7.0 * S, 0.05):
        pts = [np.array([x, y, qz]) for x in np.linspace(-SOCK[0] - .4, SOCK[0] + .4, 7) for y in (-SOCK[1] - .4, SOCK[1] + .4)] + \
              [np.array([x, y, qz]) for y in np.linspace(-SOCK[1] - .4, SOCK[1] + .4, 7) for x in (-SOCK[0] - .4, SOCK[0] + .4)]
        if fum.contains(np.array(pts) @ RQ.T + pivot).all():
            q_enc = float(qz)
            break
    seat = 7.0 * S - q_enc if q_enc is not None else 0.0
    rock = math.degrees(math.atan2(2 * (SOCK[0] - PEG[0]), seat)) if seat > 0 else 90.0
    # ---------------------------------------------------------------- clearances (stand WITHOUT the peg = shoulder + tube + base)
    body = post(stand_body_q(cut, neck), pivot)
    airframe = [fu2]
    for k in geo["parts"]:
        if k in ("Stand", "Fuselage_Fore"):
            continue
        for p in geo["parts"][k]:
            m = trimesh.load(dst / "stl" / p["stl"])
            airframe.append(G.from_arrays(m.vertices, m.faces))
    af = G.union(airframe)
    static = round(body.min_gap(af, 10.0), 4)
    env, sweep_info = {}, {}
    for g in [k for k in geo["parts"] if k.startswith("Gear_") and "Nose" not in k and "Gauge" not in k]:
        env[g], sweep_info[g] = swept_envelope(dst, geo, g)
    swept = {g: round(body.min_gap(e, 10.0) - PLAY, 4) for g, e in env.items()}
    obst = G.union([af] + list(env.values()))
    # extraction: d 0..18 at 0.5 along the (tilted) axis, tilt 0 / +-5 pitch / +-5 roll about the socket-mouth centre
    m0 = pivot + AX * (bz - PZ) / AX[2]          # the axis at the belly (lowest belly z around the mouth)
    ext = []
    for nm, ax_ in (("0", None), ("pitch+5", (0, 1, 0)), ("pitch-5", (0, -1, 0)), ("roll+5", (1, 0, 0)), ("roll-5", (-1, 0, 0))):
        R = np.eye(3) if ax_ is None else rot_about(np.zeros((1, 3)), np.zeros(3), ax_, TILT)[1]
        dvec = R @ AX
        worst = (9e9, None)
        for d in np.arange(0.0, EXTRACT + 1e-9, 0.05):
            Tm = np.c_[R, m0 - R @ m0 - d * dvec]
            gp = body.transform(mt(Tm)).min_gap(obst, 10.0)
            if gp < worst[0]:
                worst = (gp, float(d))
        # whole path at 0.05: Lipschitz bound = min - 0.025 (pure translation: the body moves <= 0.025 to the nearest sample)
        ext.append(dict(tilt=nm, min_gap=round(worst[0], 4), at_d=round(worst[1], 3), step=0.05, bound=round(worst[0] - 0.025, 4)))
    stand31 = dict(pivot=pivot.tolist(), axis=AX.tolist(), pitch_deg=PITCH, height=H, base_semi=[BASE_A, BASE_B], base_t=BASE_T,
                   neck_r=neck, peg_half=PEG, socket_half=SOCK, lead=LEAD, socket_q=[-3 * S, .6 * S, 7.0 * S],
                   peg_q=[PEG_ROOT, 6.6 * S, 7.0 * S], neck_cut_z=cut, refill_host=host, refill_vol=round(refill.volume(), 3),
                   old_pivot=OLD_PIVOT.tolist(), cg_used=Cg.tolist(), cg_src=sys.argv[3])
    geo["stand31"] = stand31
    (dst / "geometry.json").write_text(json.dumps(geo))
    rep = dict(stand31=stand31, volume=float(tm.volume), stand_parts=parts_n, genus=gens, belly_min_z=bz, belly_rays=[nhit, npts],
               neck_cut_z=round(cut, 4), seat=round(seat, 3), q_enclosed=q_enc, rock_deg=round(rock, 3),
               clear_per_side=[round(SOCK[0] - PEG[0], 3), round(SOCK[1] - PEG[1], 3)], neck_d_cad=neck_diameter(st_q),
               walls_to_gear_sockets=walls, static_gap=static, swept_gap_minus_play=swept, sweep=sweep_info, play=PLAY,
               extraction=ext, mouth_centre=m0.tolist(), refill_vol=round(refill.volume(), 3), refill_host=host,
               old_socket_vol=round((old ^ hull).volume(), 3))
    (dst / "stand31.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
