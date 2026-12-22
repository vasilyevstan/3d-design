"""C30 Z7 stand (B7 / G8 geometry part) in manifold3d.

usage: c30stand.py SRC_RUN DST_RUN CG_JSON
  SRC_RUN: run with stage-A STLs + geometry.json; DST_RUN: fresh run (copied, then Stand + Fore socket rewritten).
  CG_JSON: c30cg.py output (installed deposited CG, aircraft frame) -- the socket is placed so the 15 deg peg axis passes through it.

Design = C29 build.py 3239-3375 x S in plan, height and centreline, with Z7 changes: neck r 2.9 (O5.8), base skins 1.4 ABSOLUTE
(0.3 chamfer / 0.6 bevel absolute), base footprint NOT enlarged (C29 52 x 44 semi x S).  Peg sized to the O5.8 neck (deviation: the
scaled C29 peg 5.65 x 4.24 has a 7.07 diagonal > 5.8): peg 4.0 x 3.2, socket 4.4 x 3.6 (0.20/side), lead-in +1.41 at the mouth,
depths C29 x S.  Old (C29 x S) socket refilled from the local belly hull, new socket cut through every Fore colour body.
Gate geometry terms (tip, offset, neck, seat, rock, walls) are written to DST_RUN/stand30.json; G8 itself is evaluated in c30g8.py.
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

S = G.S
M = G.M
PITCH, H = 15.0, 60.0 * S
BASE_A, BASE_B, BASE_T = 52.0 * S, 44.0 * S, 1.4
NECK_R = 2.9
BEZ = [(16 * S, 0, -60 * S), (16 * S, 0, -34 * S), (0, 0, -34 * S), (0, 0, -10 * S)]
TOP = 1.0 * S
PZ = 5.4 * S
OLD_PIVOT = np.array([100.861 * S, 0, PZ])
PEG = (2.0, 1.6)
SOCK = (2.2, 1.8)
LEAD = 0.8 * S


def rot_y(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


RQ = rot_y(-PITCH)                    # q -> aircraft rotation (Blender rotation("Y", -15))
AX = RQ @ np.array([0, 0, 1.0])       # peg axis (up, forward)


def post(m, pivot):
    A = np.c_[RQ, np.asarray(pivot, float)]
    return m.transform(tuple(tuple(float(x) for x in r) for r in A))


def to_q(p, pivot):
    return (np.asarray(p, float) - pivot) @ RQ


def radius(z, neck=NECK_R):
    dz = z + H
    root, leg, fil, fr = 3.0 * S, 2.4 * S, 7.0 * S, 4.0 * S
    if dz <= fr:
        return fil - math.sqrt(max(0, fr * fr - (min(dz, fr) - fr) ** 2)) if dz >= 0 else fil
    if z <= -56 * S:
        return root
    if z <= -10 * S:
        return root + (leg - root) * (z + 56 * S) / (46 * S)
    if z <= -7.5 * S:
        return leg + (neck - leg) * (z + 10 * S) / (2.5 * S)
    return neck


def centre(z):
    P = BEZ
    if z <= P[0][2] or z >= P[3][2]:
        return np.array([P[0][0] if z <= P[0][2] else P[3][0], 0, z]), np.array([0, 0, 1.0])
    lo, hi = 0., 1.
    for _ in range(60):
        t = (lo + hi) / 2; u = 1 - t
        if u ** 3 * P[0][2] + 3 * u * u * t * P[1][2] + 3 * u * t * t * P[2][2] + t ** 3 * P[3][2] < z:
            lo = t
        else:
            hi = t
    u = 1 - t
    p = np.array([u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * d for a, b, c, d in zip(*P)])
    d = np.array([3 * (u * u * (b - a) + 2 * u * t * (c - b) + t * t * (d_ - c)) for a, b, c, d_ in zip(*P)])
    return p, d / np.linalg.norm(d)


def heights():
    fil = [-H + dz * S for dz in (-.05 / S, .25, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4)]
    n = round(46 / .8)
    return [-H - .4] + fil + [-56 * S + 46 * S * i / n for i in range(1, n + 1)] + [-9.2 * S, -8.35 * S, -7.5 * S] + \
        [-7.5 * S + (TOP + 7.5 * S) * i / 9 for i in range(1, 10)]


def loft_hull(rings):
    return G.union([M.hull_points([tuple(map(float, p)) for p in a + b]) for a, b in zip(rings[:-1], rings[1:])])


def tube(neck=NECK_R, n=48):
    rings = []
    for z in heights():
        c, t = centre(z)
        n1 = np.cross(t, [0, 1, 0]); n1 /= np.linalg.norm(n1)
        r = radius(z, neck)
        rings.append([c + r * (n1 * math.cos(a) + np.array([0, 1, 0]) * math.sin(a)) for a in (math.tau * j / n for j in range(n))])
    return loft_hull(rings)


def ring(z, rx, ry, n=128):
    return [np.array([rx * math.cos(a), ry * math.sin(a), z]) for a in (math.tau * j / n for j in range(n))]


def rect(z, hx, hy):
    return [np.array(p) for p in ((-hx, -hy, z), (hx, -hy, z), (hx, hy, z), (-hx, hy, z))]


def base(a=BASE_A, b=BASE_B):
    t = BASE_T
    return M.hull_points([tuple(map(float, p)) for z, d in ((-H - t, .3), (-H - t + .3, 0), (-H - .6, 0), (-H, .6))
                          for p in ring(z, a - d, b - d)])


def peg(shift=0.0):
    hx, hy = PEG
    m = loft_hull([rect(-1.5 * S, hx, hy), rect(6.6 * S, hx, hy), rect(7.0 * S, hx - .5, hy - .5)])
    return m.translate((shift, 0, 0))


def socket():
    hx, hy = SOCK
    return loft_hull([rect(-3 * S, hx + LEAD, hy + LEAD), rect(.6 * S, hx, hy), rect(7.0 * S, hx, hy)])


def old_socket():
    return loft_hull([rect(-3 * S, 2.6 * S, 2.2 * S), rect(.6 * S, 1.8 * S, 1.4 * S), rect(7.0 * S, 1.8 * S, 1.4 * S)])


def stand_q(neck=NECK_R, a=BASE_A, b=BASE_B, peg_shift=0.0):
    st = base(a, b) + tube(neck)
    # C29 neck clearance box (aircraft 85..110, +-6, 4.75..14) relative to the pivot, x S; expressed in q via the post rotation
    clr = G.box(-15.861 * S, 9.139 * S, -6 * S, 6 * S, -0.65 * S, 8.6 * S)
    clr_q = clr.transform(tuple(tuple(float(x) for x in r) for r in np.c_[RQ.T, np.zeros(3)]))
    return (st - clr_q) + peg(peg_shift)


def tip_deg(cg_q_xy, h, a=BASE_A, b=BASE_B, n=8192):
    """Rigid all-edge tip: min over tangent lines of the contact ellipse of atan(distance(CG proj, line) / h)."""
    a, b = a - .3, b - .3
    t = np.linspace(0, math.tau, n, endpoint=False)
    P = np.c_[a * np.cos(t), b * np.sin(t)]
    N = np.c_[np.cos(t) / a, np.sin(t) / b]; N /= np.linalg.norm(N, axis=1)[:, None]
    d = ((P - np.asarray(cg_q_xy)) * N).sum(1)
    k = int(np.argmin(d))
    return math.degrees(math.atan2(d[k], h)), float(d[k]), float(math.degrees(t[k]))


def mesh_cg(m):
    v, f = G.mesh_arrays(m)
    t = trimesh.Trimesh(v, f, process=False)
    return float(t.volume), np.asarray(t.center_mass)


def neck_diameter(st_q, zs=None):
    zs = zs or [-7.0 * S, -5.0 * S, -3.0 * S]
    out = []
    for z in zs:
        sec = st_q.slice(z)
        b = sec.bounds()
        out.append(round(max(b[2] - b[0], b[3] - b[1]), 4))
    return max(out)


def main():
    src, dst, cgj = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text())
    if dst.exists():
        raise SystemExit(f"{dst} exists: use a fresh run folder")
    shutil.copytree(src / "stl", dst / "stl")
    shutil.copy(src / "geometry.json", dst / "geometry.json")
    geo = json.loads((dst / "geometry.json").read_text())
    C = np.array(cgj["cg"])
    t = (C[2] - PZ) / AX[2]
    pivot = np.array([C[0] - AX[0] * t, 0.0, PZ])
    # ---------------------------------------------------------------- Fore: refill old socket, cut new
    fore = [p for p in geo["parts"]["Fuselage_Fore"]]
    meshes = {p["stl"]: trimesh.load(dst / "stl" / p["stl"], process=True) for p in fore}
    mf = {k: G.from_arrays(m.vertices, m.faces) for k, m in meshes.items()}
    fu = G.union(list(mf.values()))
    old = post(old_socket(), OLD_PIVOT)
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
    # walls to gear sockets
    walls = {}
    for g in G.UNITS:
        void, _, _ = G.socket_cut(g)
        walls[g] = round(new.min_gap(void, 20.0), 4)
    # ---------------------------------------------------------------- stand
    st_q = stand_q()
    st = post(st_q, pivot)
    v, f = G.mesh_arrays(st)
    sname = next(p["stl"] for p in geo["parts"]["Stand"])
    trimesh.Trimesh(v, f).export(dst / "stl" / sname)
    vol, cgs = mesh_cg(st)
    # seat: lowest q at which a ring 0.4 outside the socket is fully enclosed by the Fore solid
    fum = trimesh.Trimesh(*G.mesh_arrays(fu2))
    q_enc = None
    for qz in np.arange(-3 * S, 7.0 * S, 0.05):
        pts = [np.array([x, y, qz]) for x in np.linspace(-SOCK[0] - .4, SOCK[0] + .4, 7) for y in (-SOCK[1] - .4, SOCK[1] + .4)] + \
              [np.array([x, y, qz]) for y in np.linspace(-SOCK[1] - .4, SOCK[1] + .4, 7) for x in (-SOCK[0] - .4, SOCK[0] + .4)]
        if fum.contains(np.array(pts) @ RQ.T + pivot).all():
            q_enc = float(qz); break
    seat = 7.0 * S - .4 / 1.0 * 0 - q_enc if q_enc is not None else 0.0
    rock = math.degrees(math.atan2(2 * (SOCK[0] - PEG[0]), seat)) if seat > 0 else 90.0
    # stand vs aircraft (excl. peg + socket mouth zone) clearance and straight lift
    stand_nopeg = post(stand_q() - G.box(-5, 5, -5, 5, -1.5 * S, 8 * S), pivot)
    others = [fu2] + [G.from_arrays(*(lambda m: (m.vertices, m.faces))(trimesh.load(dst / "stl" / p["stl"])))
                      for k in geo["parts"] if k not in ("Stand", "Fuselage_Fore") for p in geo["parts"][k]]
    clear = min(stand_nopeg.min_gap(o, 5.0) for o in others)
    geo["stand30"] = dict(pivot=pivot.tolist(), axis=AX.tolist(), pitch_deg=PITCH, height=H, base_semi=[BASE_A, BASE_B], base_t=BASE_T,
                          neck_r=NECK_R, peg_half=PEG, socket_half=SOCK, lead=LEAD, socket_q=[-3 * S, .6 * S, 7.0 * S],
                          peg_q=[-1.5 * S, 6.6 * S, 7.0 * S], refill_host=host, refill_vol=round(refill.volume(), 3),
                          old_pivot=OLD_PIVOT.tolist())
    (dst / "geometry.json").write_text(json.dumps(geo))
    rep = dict(pivot=pivot.tolist(), cg_used=C.tolist(), volume=vol, cg_stand_mesh=cgs.tolist(), seat=round(seat, 3), q_enclosed=q_enc,
               rock_deg=round(rock, 3), clear_per_side=[round(SOCK[0] - PEG[0], 3), round(SOCK[1] - PEG[1], 3)],
               neck_d=neck_diameter(st_q), walls_to_gear_sockets=walls, stand_to_aircraft_gap=round(clear, 4),
               refill_vol=round(refill.volume(), 3), refill_host=host, old_socket_vol=round((old ^ hull).volume(), 3))
    (dst / "stand30.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
