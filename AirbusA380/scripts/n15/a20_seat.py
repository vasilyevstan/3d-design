#!/usr/bin/env python3
"""N15 Amendment 20 (rulings/N15-lead-final.md A20.2-A20.6): main-leg seat relief + W tenon centring, gates and controls.
usage:
  a20_seat.py cad NEW REF --log F --tenon0 RUN --v0 RUN
      G-SEAT-RELIEF (1)-(5) on WR WL BR BL (each against its own host), G-SEAT-HEIGHT[CAD] on all 5 units,
      G-TRANSFER-A20 (1)-(3); controls C-SEAT-V01[CAD], C-LIP[CAD], C-TENON-N12, C-TRANSFER-BUMP-A20, and the builder
      controls C-SEAT-RELIEF-V01 / C-SEAT-RELIEF-V0 (disclosed).  NEW = gear/run8/run_v02, REF = gear/run7/run_v01.
  a20_seat.py local NEW_LAY REF_LAY NEW_RUN --log F
      G-G1-LOCAL (A20.4): every G1 road outside the 4 relief boxes and the W tenons (dilated 0.50) matches REF_LAY with H <= 0.002
      (the A19.3 reader, a19_v01.py local_read); C-G1-LOCAL as A19.3 (one REF Outer wall road moved +0.010 must be caught).
  a20_seat.py dep NEW_LAY NEW_RUN --seat-json J --v01-seat-json J1,J2 --log F
      G-SEAT-HEIGHT[dep] on all 5 units (seat_mains.json seat_shift), G-SOCKET-SEAT-A20 B (A20.3 datum), W SEAT REPORT;
      controls C-SEAT-V01[dep], C-LIP[dep] WR/BR, C-SEAT-XP-OFF BR, C-SPACER-A20 BR (the existing 0.10 X- spacer under the A20.3 datum).
The seat reader is seat_mains.py 51a7c7ab itself: its function definitions are AST-extracted (sha verified) and executed
unchanged; the hosts are the seat_mains hosts (W = KIT12 Wing-R/L + P1F white; B, N = P1F white; crop +-8, Z land -3 .. +9).
Ruled numbers are pinned here (never read from build.json): socket centres W (167.875, +-31.140), B (184.875, +-13.160), box
half 2.25, z land - 1.00 .. land, lands W 17.875 / B 10.320 / N 19.875, W tenon dy -0.059 (R; L +0.059)."""
import sys, re, json, ast, argparse, math, time
from pathlib import Path
import numpy as np
import manifold3d as md
import trimesh
import shapely
from shapely.geometry import Point, Polygon, MultiPolygon, box
from shapely.geometry.polygon import orient
from shapely import affinity
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/Boeing747/scripts")
from common_a380 import *  # noqa
import common_a380 as CA

SM = HERE / "seat_mains.py"; SM_SHA = "51a7c7ab"
LAND = {"W": 17.875, "B": 10.320, "N": 19.875}
SOCK = {"W": (167.875, 31.140), "B": (184.875, 13.160)}
HALF, DEPTH, DY_W = 2.25, 1.00, -0.059
MAINS = ("WR", "WL", "BR", "BL")
RHO = 1.24e-3
T0 = time.time()


def sock(name):
    x, y = SOCK[name[0]]; return x, (y if name[1] == "R" else -y)


def box3(x, y, z): return md.Manifold.cube((x[1] - x[0], y[1] - y[0], z[1] - z[0])).translate((x[0], y[0], z[0]))


def relief_box(name):
    x, y = sock(name); land = LAND[name[0]]
    return box3((x - HALF, x + HALF), (y - HALF, y + HALF), (land - DEPTH, land))


def vol(m): return 0.0 if m.is_empty() else float(m.volume())


def load_reader(extra):
    """seat_mains.py 51a7c7ab function definitions (AST), executed in a namespace with the seat_mains globals"""
    s = sha(SM)
    if not s.startswith(SM_SHA): raise SystemExit("seat_mains.py sha %s != %s" % (s[:8], SM_SHA))
    tree = ast.parse(SM.read_text())
    defs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    P1F3 = BUILD / "p1f/m-padp/fore.3mf"
    NI = json.load(open(BUILD / "p1f/nose1-a3/nose-info.json"))
    spec = json.load(open(RR / "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]
    ns = dict(np=np, shapely=shapely, Point=Point, Polygon=Polygon, MultiPolygon=MultiPolygon, box=box, orient=orient,
              affinity=affinity, md=md, trimesh=trimesh, json=json, re=re, Path=Path, section=section, prism_xy=prism_xy,
              tm2mf=tm2mf, DZ=0.020, LAND=LAND, P1F3=P1F3, NI=NI, RB=np.array(spec["bed_rot_body_to_bed"]),
              OFF=np.array(spec["bed_offset"]), C=np.array(NI["C"]), BUILD=BUILD, RR=RR, KIT12=KIT12)
    import zipfile; ns["zipfile"] = zipfile
    ns.update(extra)
    exec(compile(ast.Module(body=defs, type_ignores=[]), str(SM), "exec"), ns)
    info("reader: seat_mains.py sha %s, %d function definitions AST-extracted unchanged (%s)" % (s[:12], len(defs), ", ".join(d.name for d in defs)))
    return ns


class Hosts:
    def __init__(self, ns):
        self.ns = ns; self.P1W = ns["p1f_white"]()
        self.WING = {"R": tm2mf(KIT12 / "Wing-R.stl"), "L": tm2mf(KIT12 / "Wing-L.stl")}
        info("hosts: P1F white %d tris vol %.1f; W = KIT12 Wing-R/L + P1F white (%.0f s)" % (self.P1W.num_tri(), self.P1W.volume(), time.time() - T0))

    def crop(self, xc, yc, land): return box3((xc - 8, xc + 8), (yc - 8, yc + 8), (land - 3.0, land + 9.0))

    def host(self, name, xc, yc):
        k = name[0] if name != "N" else "N"; land = LAND[k]; cr = self.crop(xc, yc, land)
        h = self.P1W ^ cr
        if k == "W": h = (self.WING[name[1]] ^ cr) + h
        return h, cr


def tenon_centre(ns, run, name):
    """seat_mains.py's tenon centre: the CAD leg section at land + 1.0 nearest the unit's strut station (bbox centre)"""
    ns["RUN"] = Path(run).resolve(); cl = ns["cad_leg"](name)
    k = name[0] if name != "N" else "N"; land = LAND[k]
    ten = section(cl, land + 1.0); gs = list(ten.geoms) if hasattr(ten, "geoms") else [ten]
    if name == "N": tc = Point(24.85, 0.0)
    else:
        b = json.loads((Path(run) / "build.json").read_text())["units"][name]; tc = Point(float(b["Xpin"]) + float(b["us"]), float(b["Ys"]))
    tp = min(gs, key=lambda g: g.distance(tc))
    return cl, tp, ((tp.bounds[0] + tp.bounds[2]) / 2, (tp.bounds[1] + tp.bounds[3]) / 2)


def seat_shift(ns, leg, host):
    """the reader's seat shift (seat_mains.read: first_contact from 0.6 below, +-0.6)"""
    L0 = 0.6
    return ns["first_contact"](leg.translate((0, 0, -L0)), host, 2 * L0) - L0


def height_ok(s): return abs(s) <= 0.025


def vgap(leg, host, land, xc, yc):
    """A20.4 (4) vertical air (the lead's spot_seat_final.vgap): rays up on a 0.05 grid over |dx|, |dy| <= 2.25 from land - 3;
    per ray the leg top at or below land + 0.001 is taken when it is at or below land - 0.005, and the air is the first host
    hit above it. Returns (min air, (dx, dy, leg top - land), host z)"""
    import collections
    def tm(m):
        q = m.to_mesh(); return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)
    H, L = tm(host), tm(leg)
    g = np.arange(-2.25, 2.2501, 0.05)
    o = np.array([(xc + a, yc + b, land - 3.0) for b in g for a in g]); d = np.tile([0, 0, 1.0], (len(o), 1))
    hl = collections.defaultdict(list); ll = collections.defaultdict(list)
    for M, D in ((H, hl), (L, ll)):
        loc, ri, _ = M.ray.intersects_location(o, d, multiple_hits=True)
        for p, r in zip(loc, ri): D[r].append(p[2])
    best = (9.9, None, None)
    for r, zs in ll.items():
        lt = max([z for z in zs if z <= land + 0.001], default=None)
        if lt is None or lt > land - 0.005: continue
        hu = min([z for z in hl.get(r, []) if z > lt], default=None)
        if hu is None: continue
        if hu - lt < best[0]: best = (float(hu - lt), (round(float(o[r][0] - xc), 2), round(float(o[r][1] - yc), 2), round(float(lt - land), 3)), float(hu))
    return best


def sliver(leg, land, xc, yc):
    """F12 sliver in the box (the lead's spot_seat_final.sliver): per 0.02 slab the leg section area lost to a 0.225 opening"""
    bb = box(xc - 2.25, yc - 2.25, xc + 2.25, yc + 2.25); v = 0.0
    for z in np.round(np.arange(land - 1.00, land, 0.02), 4):
        a = section(leg, z + 0.01).intersection(bb)
        if a.is_empty: continue
        v += a.difference(a.buffer(-0.225, join_style=2).buffer(0.225, join_style=2)).area * 0.02
    return v


def body_leg(run, name): return tm2mf(Path(run) / "stl/body" / ("%s-leg__white.stl" % name))


# ======================================================================================= A20.8 fixed readers (C10 - C14)
# Ruled numbers (N15-lead-final.md A20.8.1, A20.8.3), pinned here.
SCAN = (-0.60, 0.60, 0.002)   # C11 G-SEAT-HEIGHT (b): leg pose scan, first step with overlap > 1e-7 mm3, then bisect 20
H_TOL = 0.001                 # C11 |swept - reader| <= 0.001
GRID, CT_GAP, CT_CELLS = 0.02, 0.005, 1e-3   # C12 rays on a 0.02 grid in the 4.5 x 4.5 box; contact 0 .. 0.005; side > 1e-3 mm2
BIND_TOL = 1e-4               # C13 recomputed seat shift == JSON on every unit
PAIR_TOL = 0.001              # C14 (1a) print/body pair symmetric difference
RECIPE_TOL = 0.001            # C10 G-SEAT-RELIEF (6) recipe identity
OUT_S = 1e-6                  # C10 G-SEAT-RELIEF (1) effective limit: removed volume outside the box
UNITS = ("WR", "WL", "BR", "BL", "N")


def ovol(a, b): return vol(a ^ b)


def swept_shift(leg, host, scan=SCAN, iters=20):
    """C11 G-SEAT-HEIGHT (b): the leg pose s (leg in the table pose moved s in Z) scanned lo..hi in steps; the first step with
    overlap > 1e-7 mm3 brackets the earliest collision, bisected 20 times inside that bracket. Returns (s, steps read)."""
    lo, hi, st = scan; n = int(round((hi - lo) / st)); prev = None
    for k in range(n + 1):
        s = round(lo + k * st, 6)
        if ovol(leg.translate((0, 0, s)), host) > 1e-7:
            if prev is None: return lo, k + 1
            a_, b_ = prev, s
            for _ in range(iters):
                m = 0.5 * (a_ + b_)
                a_, b_ = (m, b_) if ovol(leg.translate((0, 0, m)), host) <= 1e-7 else (a_, m)
            return a_, k + 1
        prev = s
    return hi, n + 1


def height_pair(ns, leg, host):
    r = seat_shift(ns, leg, host); s, k = swept_shift(leg, host)
    return r, s, k, (abs(s) <= 0.025 and abs(s - r) <= H_TOL)


def height_txt(r, s, k):
    return ("reader seat shift %+.4f; swept (C11: scan %.2f..%+.2f step %.3f, first overlap > 1e-7 mm3 at step %d, bisected 20) %+.4f; "
            "|swept| <= 0.025 %s, |swept - reader| %.4f <= %.3f %s" % (r, SCAN[0], SCAN[1], SCAN[2], k, s, abs(s) <= 0.025, abs(s - r), H_TOL, abs(s - r) <= H_TOL))


def _tris(m):
    if m.is_empty(): return np.zeros((0, 3, 3))
    q = m.to_mesh(); V = np.asarray(q.vert_properties, float)[:, :3]; F = np.asarray(q.tri_verts, np.int64)
    return V[F]


def _raster(T, gx0, gy0, h, nx, chunk=2_000_000):
    """vertical rays through the cell centres (gx0 + i h, gy0 + j h), i, j < nx: (cell j*nx+i, z) of every ray-triangle hit"""
    if not len(T): return np.zeros(0, np.int64), np.zeros(0)
    mn = T[:, :, :2].min(1); mx = T[:, :, :2].max(1)
    i0 = np.maximum(np.ceil((mn[:, 0] - gx0) / h - 1e-9), 0).astype(np.int64); i1 = np.minimum(np.floor((mx[:, 0] - gx0) / h + 1e-9), nx - 1).astype(np.int64)
    j0 = np.maximum(np.ceil((mn[:, 1] - gy0) / h - 1e-9), 0).astype(np.int64); j1 = np.minimum(np.floor((mx[:, 1] - gy0) / h + 1e-9), nx - 1).astype(np.int64)
    ni = np.maximum(i1 - i0 + 1, 0); nj = np.maximum(j1 - j0 + 1, 0); cnt = ni * nj
    k = cnt > 0; T, i0, j0, ni, cnt = T[k], i0[k], j0[k], ni[k], cnt[k]
    cells, zs = [], []; a = 0
    while a < len(T):
        cs = np.cumsum(cnt[a:]); b = a + max(1, int(np.searchsorted(cs, chunk, "right")))
        c = cnt[a:b]; idx = np.repeat(np.arange(a, b), c); st = np.repeat(np.cumsum(c) - c, c); off = np.arange(int(c.sum())) - st
        ii = i0[idx] + off % ni[idx]; jj = j0[idx] + off // ni[idx]
        px = gx0 + ii * h; py = gy0 + jj * h
        A_, B_, C_ = T[idx, 0], T[idx, 1], T[idx, 2]
        v0 = B_[:, :2] - A_[:, :2]; v1 = C_[:, :2] - A_[:, :2]; v2x = px - A_[:, 0]; v2y = py - A_[:, 1]
        den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
        u = (v2x * v1[:, 1] - v1[:, 0] * v2y) / den; w = (v0[:, 0] * v2y - v2x * v0[:, 1]) / den
        ins = (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9)
        z = A_[:, 2] + u * (B_[:, 2] - A_[:, 2]) + w * (C_[:, 2] - A_[:, 2])
        cells.append((jj * nx + ii)[ins]); zs.append(z[ins]); a = b
    return np.concatenate(cells), np.concatenate(zs)


def contact_read(leg, host, land, xc, yc, tb, h=GRID, half=HALF, gap=CT_GAP):
    """C12 G-SOCKET-SEAT-A20 contact reader (A20.8.3): vertical rays on a 0.02 grid over |dx|, |dy| <= 2.25 of the tenon centre
    (cell centres off the quadrant lines), cells in the tenon buffer tb excluded. Per ray: the seated leg top (highest
    up-facing leg surface) and the host underside (lowest down-facing host surface at or above it); the cell is in contact
    when host underside - leg top is within 0 .. 0.005. Float floor: -eps, eps = the manifold boolean tolerance (precision x max
    |coordinate| of leg and host, about 2.2e-5 mm at X 187), the depth within which the reader's own first_contact sees no overlap
    (the seated pose can sit up to eps into the host; toy: 0 mm3 at +2e-5, 2.16e-5 mm3 at +3e-5). Area = cells x 0.0004 mm2."""
    nx = int(round(2 * half / h)); gx0, gy0 = xc - half + h / 2, yc - half + h / 2
    bb = np.r_[np.abs(np.asarray(leg.bounding_box(), float)), np.abs(np.asarray(host.bounding_box(), float))]
    eps = max(leg.get_precision(), host.get_precision()) * float(bb.max())
    def faces(m, up):
        T = _tris(m)
        if not len(T): return T
        nz = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 2, 0] - T[:, 0, 0]) * (T[:, 1, 1] - T[:, 0, 1])
        mn = T[:, :, :2].min(1); mx = T[:, :, :2].max(1)
        k = ((nz > 1e-14) if up else (nz < -1e-14)) & (mx[:, 0] >= xc - half) & (mn[:, 0] <= xc + half) & (mx[:, 1] >= yc - half) & (mn[:, 1] <= yc + half)
        return T[k]
    cL, zL = _raster(faces(leg, True), gx0, gy0, h, nx); cH, zH = _raster(faces(host, False), gx0, gy0, h, nx)
    N = nx * nx
    lt = np.full(N, -np.inf); np.maximum.at(lt, cL, zL)
    ok = zH >= lt[cH] - eps
    hu = np.full(N, np.inf); np.minimum.at(hu, cH[ok], zH[ok])
    g = hu - lt
    ii = np.arange(N) % nx; jj = np.arange(N) // nx; X = gx0 + ii * h; Y = gy0 + jj * h
    inten = shapely.contains_xy(tb, X, Y) if not tb.is_empty else np.zeros(N, bool)
    con = np.isfinite(g) & (g >= -eps) & (g <= gap) & ~inten
    a = h * h
    quad = dict(xm=float(np.sum(con & (X < xc)) * a), xp=float(np.sum(con & (X > xc)) * a), ym=float(np.sum(con & (Y < yc)) * a), yp=float(np.sum(con & (Y > yc)) * a))
    zr = (float(lt[con].min()), float(lt[con].max())) if con.any() else None
    gr = (float(g[con].min()), float(g[con].max())) if con.any() else None
    near = np.isfinite(g) & ~inten & (g > gap) & (g <= 0.05)
    return dict(quad=quad, area=float(con.sum() * a), cells=int(con.sum()), zr=zr, gr=gr, con=con, eps=eps, X=X, Y=Y, g=g, lt=lt, inten=inten,
                near=float(near.sum() * a), gmin_off=float(g[np.isfinite(g) & ~inten & ~con].min()) if (np.isfinite(g) & ~inten & ~con).any() else None)


def seat_plane(ns, sl, land, xc, yc):
    """seat_mains.read (51a7c7ab) contact plane, unchanged: tenon = section at land + 0.10 (component at the centre), buffer 0.05;
    z_c = first z from land + 0.06 down in 0.002 steps with leg area outside the buffer > 1e-4"""
    ten = ns["comp_at"](section(sl, land + 0.10), Point(xc, yc)); tb = ten.buffer(0.05)
    for z in np.round(np.arange(land + 0.06, land - 0.30, -0.002), 4):
        if section(sl, z).difference(tb).area > 1e-4: return float(z), tb
    return None, tb


def seat_read(ns, leg, host, land, xc, yc, shift=None):
    """C12 seat read: the reader's seat shift (or the given one), seated overlap, the reader's plane z_c, the contact reader"""
    s = seat_shift(ns, leg, host) if shift is None else shift
    sl = leg.translate((0, 0, s)); zc, tb = seat_plane(ns, sl, land, xc, yc)
    cr = contact_read(sl, host, land, xc, yc, tb)
    return dict(seat_shift=s, seat_ovl=ovol(sl, host), zc=zc, quad=cr["quad"], patch=cr["area"], cr=cr, old_quad=old_quad(sl, host, land, xc, yc, zc, tb))


def seat_txt(r, land, binding):
    cr = r["cr"]
    return ("contact plane z %s vs land %.3f (|d| <= 0.025); seated overlap %.6f; seat shift %+.4f; contact (C12 rays, 0.02 grid, host underside - leg top "
            "0 .. 0.005, float floor -%.1e) %.4f mm2 (%d cells), %s; leg-top z %s, gap %s; binding %s > 1e-3; %.4f mm2 more within 0.005..0.05" % (
                ("%.4f" % r["zc"]) if r["zc"] is not None else "none", land, r["seat_ovl"], r["seat_shift"], cr["eps"], r["patch"], cr["cells"], quad_txt(r["quad"]),
                ("%.4f..%.4f" % cr["zr"]) if cr["zr"] else "-", ("%.6f..%.5f" % cr["gr"]) if cr["gr"] else "-", binding, cr["near"]))


def seat_ok_sides(r, land, sides):
    return r["zc"] is not None and abs(r["zc"] - land) <= 0.025 and r["seat_ovl"] < 1e-6 and all(r["quad"][k] > CT_CELLS for k in sides)


def b_sides(name): return ("xm", "xp", "ym" if name == "BR" else "yp")


# ----------------------------------------------------------------- toy plants (the challenger's C11 / C12 constructions)
def toy_lip():
    """C11 C-LIP-TRANSIENT (challenger): leg = 1 x 1 body (top at the land) + arm + 0.30 x 0.30 x 0.02 lug; host = land slab + a
    0.02 lip under the lug on a side hanger. Lug crosses the lip for shifts (-0.500, -0.460) (0.0018 mm3 at -0.480, 0 at -0.300);
    the late land overlaps 0.05 mm3 at +0.050."""
    L = 10.32
    leg = box3((0, 1), (0, 1), (L - 1, L)) + box3((1, 2.0), (0, 0.3), (L - 0.12, L - 0.10)) + box3((2.0, 2.3), (0, 0.3), (L - 0.12, L - 0.10))
    host = box3((-0.5, 2.65), (-0.5, 1.5), (L, L + 0.5)) + box3((2.0, 2.35), (0, 0.3), (L - 0.60, L - 0.58)) + box3((2.35, 2.65), (0, 0.3), (L - 0.60, L))
    return leg, host, dict(at_m480=ovol(leg.translate((0, 0, -0.48)), host), at_m300=ovol(leg.translate((0, 0, -0.30)), host), at_p050=ovol(leg.translate((0, 0, 0.05)), host),
                           legs=len(leg.decompose()), hosts=len(host.decompose()))


def toy_pads(fore="flush", aft=True):
    """C12 toy BR (challenger): socket centre (184.875, 13.160), land 10.320; tenon 1.0 x 1.0 in a 1.2 x 1.2 through hole; 0.6 x 0.6 pads
    fore (X-, inboard Y-) and aft (X+, inboard Y-) on a base 0.20 below the land. fore = flush | air (pad 0.009 low, host recessed
    0.009 above it: 0.018 vertical air) | none; aft False deletes the aft pad."""
    L = 10.32; xc, yc = SOCK["B"]
    host = box3((xc - 2.25, xc + 2.25), (yc - 2.25, yc + 2.25), (L, L + 2.0)) - box3((xc - 0.6, xc + 0.6), (yc - 0.6, yc + 0.6), (L - 0.1, L + 2.1))
    leg = box3((xc - 2.0, xc + 2.0), (yc - 2.0, yc + 2.0), (L - 1.0, L - 0.2)) + box3((xc - 0.5, xc + 0.5), (yc - 0.5, yc + 0.5), (L - 0.2, L + 1.5))
    fx, fy, ax, ay = xc - 1.5, yc - 1.5, xc + 1.5, yc - 1.5
    if fore == "flush": leg = leg + box3((fx - 0.3, fx + 0.3), (fy - 0.3, fy + 0.3), (L - 0.2, L))
    if fore == "air":
        leg = leg + box3((fx - 0.3, fx + 0.3), (fy - 0.3, fy + 0.3), (L - 0.2, L - 0.009))
        host = host - box3((fx - 0.35, fx + 0.35), (fy - 0.35, fy + 0.35), (L - 0.1, L + 0.009))
    if aft: leg = leg + box3((ax - 0.3, ax + 0.3), (ay - 0.3, ay + 0.3), (L - 0.2, L))
    return leg, host, L, xc, yc


# ----------------------------------------------------------------- C10 recipe identity, in-box cut
def recipe_leg(ref_run, name, rec):
    """G-SEAT-RELIEF (6): seat_relief(v01 leg, logged v, c, dy) with upright_a380.py's seat_relief / seat_host (R hand; L by the mirror)"""
    import upright_a380 as U
    k = name[0]; s = U.SEAT[k]; land = s["land"]
    m = body_leg(ref_run, name)
    if name[1] == "L": m = m.mirror((0, 1, 0))
    host = U.seat_host(k)
    if k == "W":
        top = m.trim_by_plane((0, 0, 1), land); bot = m.trim_by_plane((0, 0, -1), -land)
        rel = U.seat_relief(bot, host, land, s["xc"], s["yc"], rec["v"], rec["c"])[1]
        m2 = top.translate((0, rec["tenon_dy"], 0)) + (bot - rel)
    else:
        m2 = U.seat_relief(m, host, land, s["xc"], s["yc"], rec["v"], rec["c"])[0]
    return m2.mirror((0, 1, 0)) if name[1] == "L" else m2


def recipe_rule(new_leg, ref_run, name, rec):
    m2 = recipe_leg(ref_run, name, rec); sd = vol(m2 - new_leg) + vol(new_leg - m2)
    return sd <= RECIPE_TOL, sd


def cut_plant(run, name, edge=(0.36, 0.36, 0.40)):
    """C10 / C14 in-box cut (challenger): a 0.36 x 0.36 x 0.40 cube (0.05184 mm3) fully inside the body white leg and inside the
    relief box; returned in the body frame and in the print frame"""
    nb = json.loads((Path(run) / "build.json").read_text())["units"][name]
    leg = body_leg(run, name); xs, ys = sock(name); land = LAND[name[0]]
    B = relief_box(name); full = edge[0] * edge[1] * edge[2]
    for dx in np.arange(-2.0, 2.01, 0.1):
        for dy in np.arange(-2.0, 2.01, 0.1):
            c = box3((xs + dx - edge[0] / 2, xs + dx + edge[0] / 2), (ys + dy - edge[1] / 2, ys + dy + edge[1] / 2), (land - edge[2] - 0.001, land - 0.001))
            if vol(c - B) > 1e-9: continue
            if abs(vol(c ^ leg) - full) < 1e-7:
                return c, c.translate((-nb["Xpin"], -nb["Ys"], 1.80 + nb["e"])), (round(float(dx), 2), round(float(dy), 2))
    return None, None, None


# ----------------------------------------------------------------- C14 pair guard, bound angle evidence
def pair_guard(run, cut=None):
    """G-TRANSFER-A20 (1a): print/XX__white.stl mapped to the body frame by the layout transform (Xpin, Ys, -1.80 - e) vs
    body/XX-leg__white.stl: symmetric difference <= 0.001 mm3 on all 4 mains. cut = {name: print-frame solid removed}"""
    P = Path(run) / "stl"; nb = json.loads((Path(run) / "build.json").read_text())["units"]; rows = {}
    for n in MAINS:
        u = nb[n]; p = tm2mf(P / "print" / ("%s__white.stl" % n))
        if cut and n in cut: p = p - cut[n]
        a = p.translate((u["Xpin"], u["Ys"], -1.80 - u["e"])); b = tm2mf(P / "body" / ("%s-leg__white.stl" % n))
        rows[n] = vol(a - b) + vol(b - a)
    return all(v <= PAIR_TOL for v in rows.values()), rows


def bound_inputs(run, J):
    """G-TRANSFER-A20 (2) binding: gates_cad.json 'inputs' = SHA-256 of every STL gates_cad.py read (recorded at read time by
    bind_inputs.py cad); each must equal the run file now, and the 4 main-leg print whites (the F4 reader's source for every
    main) must be among them. 15067ff4 also required body/BR-, BL-leg__white.stl, which gates_cad.py never reads (its B
    F4 path reads print/B?__white.stl; body == print is clause (1a)), so that clause could not pass on any run: reader
    defect, fixed 21:40 with C-BIND-OMIT (a bound set without print/BR__white.stl) as the control of the presence clause"""
    inp = J.get("inputs"); run = Path(run).resolve()
    if not inp: return False, "no 'inputs' digests bound to gates_cad.json (gates_cad-bound.json missing or not equal to gates_cad.json)"
    bad = [p for p, s in inp.items() if not Path(p).exists() or sha(Path(p)) != s]
    need = ["print/%s__white.stl" % n for n in MAINS]
    miss = [q for q in need if str(run / "stl" / q) not in inp]
    ok = not bad and not miss
    return ok, "%d STL digests, %d differ from %s now%s%s" % (len(inp), len(bad), run.name, (" (%s)" % ", ".join(Path(p).parent.name + "/" + Path(p).name for p in bad[:8])) if bad else "",
                                                           (" MISSING %s" % miss) if miss else "")


# ----------------------------------------------------------------- C13 binding of the seat JSON
def zip_recorder():
    """record the SHA-256 of every zip member read (zipfile.ZipFile.read), at read time"""
    import zipfile, hashlib
    rec = {}
    if getattr(zipfile.ZipFile.read, "_a208", False): return zipfile.ZipFile.read._rec
    orig = zipfile.ZipFile.read
    def read(self, name, pwd=None):
        b = orig(self, name, pwd)
        fn = getattr(self, "filename", None)
        rec[(str(Path(fn).resolve()) if fn else "?", name if isinstance(name, str) else name.filename)] = hashlib.sha256(b).hexdigest()
        return b
    read._a208 = True; read._rec = rec
    zipfile.ZipFile.read = read
    return rec


def seat_digests_now(lay, run, G1, member_sha, files):
    lay, run = Path(lay).resolve(), Path(run).resolve(); bj = json.loads((run / "build.json").read_text())["units"]
    return dict(g1_3mf=sha(G1), g1_plate_gcode=member_sha, layout=sha(lay / "layout.json"), build=sha(run / "build.json"),
                hosts={k: sha(Path(p)) for k, p in files["hosts"].items()}, parts={p: sha(Path(p)) for p in files["parts"]},
                reader=sha(SM), recipe={n: {k: bj[n]["upper"]["a20"][k] for k in ("v", "c", "tenon_dy")} for n in MAINS})


def bind_check(Jb, now, shifts):
    """C13: returns the list of refusal reasons (empty = bound)"""
    why = []
    b = Jb.get("bind") if isinstance(Jb, dict) else None
    if not b: return ["no bind block (seat JSON not produced by bind_inputs.py seat)"]
    for k in ("g1_3mf", "g1_plate_gcode", "layout", "build"):
        if b.get(k) != now[k]: why.append("%s %s != %s" % (k, str(b.get(k))[:12], now[k][:12]))
    for k, v in now["hosts"].items():
        if b.get("hosts", {}).get(k) != v: why.append("host %s %s != %s" % (k, str(b.get("hosts", {}).get(k))[:12], v[:12]))
    for k, v in now["parts"].items():
        if b.get("parts", {}).get(k) != v: why.append("part %s %s != %s" % (Path(k).parent.name + "/" + Path(k).name, str(b.get("parts", {}).get(k))[:12], v[:12]))
    if not str(b.get("reader", "")).startswith(SM_SHA) or b.get("reader") != now["reader"]: why.append("reader %s != %s" % (str(b.get("reader"))[:12], now["reader"][:12]))
    if b.get("recipe") != now["recipe"]: why.append("recipe %s != %s" % (b.get("recipe"), now["recipe"]))
    rows = Jb.get("rows", {})
    if sorted(rows) != sorted(UNITS): why.append("rows %s (all 5 of %s required)" % (sorted(rows), list(UNITS)))
    for n in UNITS:
        if n not in rows or n not in shifts: continue
        r, q = rows[n], shifts[n]
        if abs(float(r["seat_shift"]) - q["seat_shift"]) > BIND_TOL:
            why.append("%s seat shift JSON %+.5f != recomputed %+.5f (> %.0e)" % (n, float(r["seat_shift"]), q["seat_shift"], BIND_TOL))
        if (r.get("zc") is None) != (q["zc"] is None) or (q["zc"] is not None and abs(float(r["zc"]) - q["zc"]) > BIND_TOL):
            why.append("%s plane z_c JSON %s != recomputed %s" % (n, r.get("zc"), q["zc"]))
        dq = [k for k in ("xm", "xp", "ym", "yp") if abs(float(r.get("quad", {}).get(k, -1)) - q["quad"][k]) > BIND_TOL]
        if dq: why.append("%s two-plane patch JSON %s != recomputed %s" % (n, quad_txt(r.get("quad", dict(xm=-1, xp=-1, ym=-1, yp=-1))), quad_txt(q["quad"])))
    return why


def old_quad(sl, host, land, xc, yc, zc, tb):
    """seat_mains.read (51a7c7ab) two-plane patch, unchanged (the JSON row's 'quad'): host section at z_c + 0.012 & leg section at
    z_c - 0.012 outside the tenon buffer, split by the quadrant half-planes"""
    if zc is None: return dict(xm=0.0, xp=0.0, ym=0.0, yp=0.0)
    patch = section(host, zc + 0.012).intersection(section(sl, zc - 0.012).difference(tb))
    q = dict(xm=box(xc - 50, yc - 50, xc, yc + 50), xp=box(xc, yc - 50, xc + 50, yc + 50), ym=box(xc - 50, yc - 50, xc + 50, yc), yp=box(xc - 50, yc, xc + 50, yc + 50))
    return {k: patch.intersection(b).area for k, b in q.items()}


# ================================================================================================================= CAD
def relief_rules(new, old, name):
    """rules (1)-(3) of G-SEAT-RELIEF on body-frame white legs; returns dict"""
    land = LAND[name[0]]; B = relief_box(name); r = {}
    if name[0] == "W":
        nb, ob = new.trim_by_plane((0, 0, -1), -land), old.trim_by_plane((0, 0, -1), -land)
        nt, ot = new.trim_by_plane((0, 0, 1), land), old.trim_by_plane((0, 0, 1), land)
        dyh = DY_W if name[1] == "R" else -DY_W
        ot = ot.translate((0, dyh, 0))
    else:
        nb, ob = new, old
        nt, ot = new.trim_by_plane((0, 0, 1), land), old.trim_by_plane((0, 0, 1), land)
        dyh = 0.0
    rem = ob - nb
    r["add"] = vol(nb - ob); r["rem"] = vol(rem); r["rem_out"] = vol(rem - B)
    bbx = [c.bounding_box() for c in rem.decompose() if abs(c.volume()) > 1e-9]
    bb = np.array(B.bounding_box())
    r["rem_bbox_raw"] = (np.round(np.min([b[:3] for b in bbx], 0), 3).tolist() + np.round(np.max([b[3:] for b in bbx], 0), 3).tolist()) if bbx else None
    # "every removal lies inside the box" (A20.4(1)) read on the removed MATERIAL: (a) removed volume outside the box <= 1e-6 mm3
    # and (b) the bbox of the removal's sections with area > 1e-6 mm2 (planes every 0.005, offset 0.0025 from the 0.02 slab
    # faces) inside the box +-0.0025. Builder 20:3x: the first reader (bbox of every boolean component) tripped on zero-volume
    # boolean debris (coplanar retriangulated faces, 0.000000000 mm3 below the box) on the v 0.15 / c 0.18 W leg; disclosed,
    # with C-RELIEF-OUT (a 0.10 cube removed below the box must fail).
    mb = None
    if bbx:
        rb = np.array(r["rem_bbox_raw"])
        for z in np.arange(rb[2] + 0.0025, rb[5], 0.005):
            sc = section(rem, float(z))
            if sc.is_empty or sc.area <= 1e-6: continue
            b0 = np.array(sc.bounds)
            mb = np.r_[b0[:2], z - 0.0025, b0[2:], z + 0.0025] if mb is None else np.r_[np.minimum(mb[:2], b0[:2]), min(mb[2], z - 0.0025), np.maximum(mb[3:5], b0[2:]), max(mb[5], z + 0.0025)]
    r["rem_bbox"] = np.round(mb, 3).tolist() if mb is not None else None
    r["rem_in_box"] = r["rem_out"] <= 1e-6 and (mb is None or (np.all(mb[:3] >= bb[:3] - 0.0025 - 1e-9) and np.all(mb[3:] <= bb[3:] + 0.0025 + 1e-9)))
    r["ten_sym"] = vol(nt - ot) + vol(ot - nt); r["ten_dy"] = dyh
    r["ok1"] = r["add"] <= 0.001 and r["rem_out"] <= OUT_S and r["rem_in_box"]     # A20.8.1: effective limit 1e-6 mm3 outside
    r["ok2"] = 0.20 <= r["rem"] <= 0.60
    r["ok3"] = r["ten_sym"] <= 0.001
    return r


def seat_relief_gate(ns, H, new_run, old_run, name, label, emit_gate=True, rec=None, new_leg=None):
    new, old = (body_leg(new_run, name) if new_leg is None else new_leg), body_leg(old_run, name)
    land = LAND[name[0]]; xs, ys = sock(name)
    r = relief_rules(new, old, name)
    host, cr = H.host(name, xs, ys)
    legc = new ^ cr
    r["ovl"] = vol(legc ^ host)
    air, at, hu = vgap(legc, host, land, xs, ys); r["vair"], r["vair_at"], r["vair_hu"] = air, at, hu
    r["sl_old"], r["sl_new"] = sliver(old ^ cr, land, xs, ys), sliver(legc, land, xs, ys)
    r["ok4"] = r["ovl"] <= 1e-6 and air >= 0.090
    r["ok5"] = r["sl_new"] - r["sl_old"] <= 0.005
    if rec is not None: r["ok6"], r["rec_sd"] = recipe_rule(new, old_run, name, rec)
    else: r["ok6"], r["rec_sd"] = False, None
    ok = r["ok1"] and r["ok2"] and r["ok3"] and r["ok4"] and r["ok5"] and r["ok6"]
    t = ("(1) removal only: added %.6f mm3 (<= 0.001, %s), removed outside the box %.7f mm3 (<= 1e-6 mm3), removed-material bbox %s (sections > 1e-6 mm2; raw boolean components %s) inside |dX|,|dY| <= 2.25, "
         "z %.3f..%.3f: %s; (2) removed %.4f mm3 (0.20-0.60); (3) tenon %s: symmetric difference %.6f mm3 (<= 0.001); "
         "(4) CAD table-pose overlap with the host %.7f mm3 (<= 1e-6), vertical air %.3f at (dx, dy, top-land) %s, host z %s (>= 0.090); "
         "(5) F12 sliver %.4f -> %.4f mm3 (%+.4f, <= +0.005); (6) recipe identity: seat_relief(run_v01 leg, v %s, c %s, dy %s) vs the shipped body white, symmetric difference %s mm3 (<= 0.001)" % (
             r["add"], "below the land; the tenon by (3)" if name[0] == "W" else "whole leg", r["rem_out"], r["rem_bbox"], r["rem_bbox_raw"], land - DEPTH, land,
             r["rem_in_box"], r["rem"], ("= v01 tenon moved (0, %+.3f, 0)" % r["ten_dy"]) if name[0] == "W" else "unchanged", r["ten_sym"],
             r["ovl"], air, at, ("%.3f" % hu) if hu is not None else None, r["sl_old"], r["sl_new"], r["sl_new"] - r["sl_old"],
             rec and rec["v"], rec and rec["c"], rec and rec["tenon_dy"], ("%.7f" % r["rec_sd"]) if r["rec_sd"] is not None else "n/a (no recipe)"))
    if emit_gate: gate("G-SEAT-RELIEF %s" % name, ok, t)
    r["ok"] = ok; r["t"] = t; r["legc"] = legc; r["host"] = host
    return r


def transfer(new_run, ref_run, plant=None):
    """G-TRANSFER-A20 (1) and (3)"""
    P, Q = Path(new_run) / "stl", Path(ref_run) / "stl"
    names = sorted(str(p.relative_to(Q)) for p in Q.glob("*/*.stl"))
    white8 = {"print/%s__white.stl" % n for n in MAINS} | {"body/%s-leg__white.stl" % n for n in MAINS}
    same, diff = [], []
    for n in names:
        if n in white8: continue
        (same if (P / n).exists() and sha(P / n) == sha(Q / n) else diff).append(n)
    extra = sorted(str(p.relative_to(P)) for p in P.glob("*/*.stl") if str(p.relative_to(P)) not in names)
    nb = json.loads((Path(new_run) / "build.json").read_text())["units"]
    rows, dm = {}, 0.0
    for n in sorted(white8):
        a = tm2mf(P / n); b = tm2mf(Q / n)
        name = n.split("/")[1][:2]
        if n.startswith("print/"):   # print white -> body frame by the unit's table-pose offset (Xpin, Ys, -DROP - e)
            u = nb[name]; off = (u["Xpin"], u["Ys"], -1.80 - u["e"])
            a, b = a.translate(off), b.translate(off)
        if plant and n in plant: a = a + plant[n]
        r = relief_rules(a, b, name)
        rows[n] = r
        if n.startswith("print/"): dm += (vol(a) - vol(b)) * RHO     # printed parts only (body copies are not printed)
    ok1 = not diff and not extra and len(same) == len(names) - 8 and all(r["ok1"] and r["ok3"] for r in rows.values())
    t1 = "%d/%d STLs other than the 8 main-leg whites SHA-identical to run_v01%s%s; the 8 whites (print in the body frame): %s" % (
        len(same), len(names) - 8, (" DIFF %s" % diff) if diff else "", (" EXTRA %s" % extra) if extra else "",
        "; ".join("%s (i) add %.6f out %.6f in-box %s (iii) tenon symdiff %.6f" % (n, r["add"], r["rem_out"], r["rem_in_box"], r["ten_sym"]) for n, r in rows.items()))
    return ok1, t1, rows, dm


def cad(a):
    CA.LOGF[0] = a.log; open(a.log, "w").close()
    info("a20_seat.py cad sha %s (A20.8: C10 (1) effective limit + (6) recipe, C11 swept height, C14 (1a) pair guard + (2) bound; previous 3761432b archived); "
         "upright_a380.py %s; NEW %s REF %s" % (sha(__file__)[:12], sha(HERE / "upright_a380.py")[:12], a.new, a.ref))
    ns = load_reader({}); H = Hosts(ns)
    nbj = json.loads((Path(a.new) / "build.json").read_text())
    REC = {n: nbj["units"][n]["upper"]["a20"] for n in MAINS}
    info("NEW build a20 records: %s" % REC)
    # ---------------- G-SEAT-RELIEF x4, clauses (1)-(6)
    RS = {}
    for name in MAINS:
        RS[name] = seat_relief_gate(ns, H, a.new, a.ref, name, "A20", rec=REC[name])
        info("%s done (%.0f s)" % (name, time.time() - T0))
    # ---------------- G-SEAT-HEIGHT[CAD] x5: reader and C11 swept (+ C-SEAT-V01 CAD on the 4 mains)
    for name in MAINS + ("N",):
        cl, tp, (xc, yc) = tenon_centre(ns, a.new, name)
        host, cr = H.host(name, xc, yc)
        r, s, k, ok = height_pair(ns, cl ^ cr, host)
        gate("G-SEAT-HEIGHT[CAD] %s" % name, ok, height_txt(r, s, k) + "; tenon centre (%.3f, %.3f) %.3f x %.3f" % (xc, yc, tp.bounds[2] - tp.bounds[0], tp.bounds[3] - tp.bounds[1]))
        if name != "N":
            clo, tpo, (xo, yo) = tenon_centre(ns, a.ref, name)
            ho, cro = H.host(name, xo, yo)
            ro, so, ko, oko = height_pair(ns, clo ^ cro, ho)
            ctl("C-SEAT-V01[CAD] %s" % name, oko, "run_v01 leg: %s (ruling CAD W -0.4922 / B -0.3447)" % height_txt(ro, so, ko))
    # ---------------- C-LIP[CAD] WR, BR: 0.30 x 0.30 block at the minimum-air point of (4), top 0.05 into the host underside
    LIPS = {}
    for name in ("WR", "BR"):
        r = RS[name]; land = LAND[name[0]]; xs, ys = sock(name)
        dx, dy_, tl = r["vair_at"]; x0, y0 = xs + dx, ys + dy_
        blk = box3((x0 - 0.15, x0 + 0.15), (y0 - 0.15, y0 + 0.15), (land + tl - 0.10, r["vair_hu"] + 0.05))
        LIPS[name] = dict(x=x0, y=y0, z0=land + tl - 0.10, z1=r["vair_hu"] + 0.05)
        cl, tp, (xc, yc) = tenon_centre(ns, a.new, name)
        host, cr = H.host(name, xc, yc)
        rr_, s_, k_, ok_ = height_pair(ns, (cl + blk) ^ cr, host)
        ctl("C-LIP[CAD] %s" % name, ok_, "0.30 x 0.30 block at (%.3f, %.3f) (min-air point, leg top %+.3f to land), z %.3f..%.3f (top 0.05 into the host underside %.3f) -> %s (expected about -0.05)" % (
            x0, y0, tl, land + tl - 0.10, r["vair_hu"] + 0.05, r["vair_hu"], height_txt(rr_, s_, k_)))
    json.dump(LIPS, open(Path(a.log).with_name("a20-lips.json"), "w"), indent=1)
    # ---------------- C-LIP-TRANSIENT (C11): the challenger's toy through the production height predicate
    tl_, th_, tinfo = toy_lip()
    rr_, s_, k_, ok_ = height_pair(ns, tl_, th_)
    info("C-LIP-TRANSIENT toy: leg %d body, host %d bodies; overlap at -0.480 %.6f mm3, at -0.300 %.6f, at +0.050 %.6f; old reader alone (bisection) %+.4f -> %s" % (
        tinfo["legs"], tinfo["hosts"], tinfo["at_m480"], tinfo["at_m300"], tinfo["at_p050"], rr_, "PASS (the challenger's false pass reproduced)" if abs(rr_) <= 0.025 else "FAIL"))
    ctl("C-LIP-TRANSIENT", ok_, "challenger's plant (lug crosses a host lip over shifts (-0.500, -0.460), late land +0.050) -> G-SEAT-HEIGHT: %s (expected swept about -0.50)" % height_txt(rr_, s_, k_))
    # ---------------- C-TENON-N12: relief + dy 0 on WR -> FIT fails
    if a.tenon0:
        cl, tp, (xc, yc) = tenon_centre(ns, a.tenon0, "WR")
        host, cr = H.host("WR", xc, yc)
        rr = ns["read"](cl ^ cr, host, LAND["W"], (xc, yc), "WR tenon0 CAD", key=False)
        ctl("C-TENON-N12 WR", ns["fit_ok"](rr), "relief with dy 0 (tenon centre (%.3f, %.3f)), CAD read: %s; seat shift %+.4f" % (xc, yc, ns["t_fit"](rr), rr["seat_shift"]))
        cl, tp, (xc, yc) = tenon_centre(ns, a.new, "WR")
        host, cr = H.host("WR", xc, yc)
        rp = ns["read"](cl ^ cr, host, LAND["W"], (xc, yc), "WR NEW CAD", key=True)
        info("WR NEW CAD read (the C-TENON-N12 comparator, same reader): fit %s; insert %s; lead %s; seat %s; key %s" % (
            ns["t_fit"](rp), ns["t_insert"](rp), ns["t_lead"](rp), ns["t_seat"](rp, LAND["W"]), ns["t_key"](rp)))
    # ---------------- builder controls for G-SEAT-RELIEF (disclosed): the v01 legs, and the relief with v 0
    for name in ("WR", "BR"):
        r0 = seat_relief_gate(ns, H, a.ref, a.ref, name, "v01", emit_gate=False, rec=REC[name])
        ctl("C-SEAT-RELIEF-V01 %s" % name, r0["ok"], "G-SEAT-RELIEF on the run_v01 leg (no relief): " + r0["t"])
        if a.v0:
            r1 = seat_relief_gate(ns, H, a.v0, a.ref, name, "v0", emit_gate=False, rec=REC[name])
            ctl("C-SEAT-RELIEF-V0 %s" % name, r1["ok"], "G-SEAT-RELIEF on the --seat-relief-v 0 build (same c, v 0): " + r1["t"])
    xs_, ys_ = sock("WR"); lw = LAND["W"]; newl = body_leg(a.new, "WR"); refl = body_leg(a.ref, "WR")
    # C-RELIEF-OUT (builder): a 0.10 cube removed just below the box
    cube = box3((xs_ - 0.05, xs_ + 0.05), (ys_ - 0.05, ys_ + 0.05), (lw - DEPTH - 0.10, lw - DEPTH))
    inside = vol(newl ^ cube); rr = relief_rules(newl - cube, refl, "WR")
    ctl("C-RELIEF-OUT WR", rr["ok1"], "NEW WR leg minus a 0.10 cube at (%.3f, %.3f) z %.3f..%.3f (below the box; %.7f mm3 of it inside the leg) -> (1) removed outside the box %.7f (<= 1e-6), material bbox %s, in-box %s" % (
        xs_, ys_, lw - DEPTH - 0.10, lw - DEPTH, inside, rr["rem_out"], rr["rem_bbox"], rr["rem_in_box"]))
    # C-RELIEF-OUT-S (A20.8.1): a 0.03 cube (2.7e-5 mm3) whose top is 0.10 below the box floor, at the box centre
    cube = box3((xs_ - 0.015, xs_ + 0.015), (ys_ - 0.015, ys_ + 0.015), (lw - DEPTH - 0.13, lw - DEPTH - 0.10))
    inside = vol(newl ^ cube); rr = relief_rules(newl - cube, refl, "WR")
    ctl("C-RELIEF-OUT-S WR", rr["ok1"], "NEW WR leg minus a 0.03 cube at (%.3f, %.3f) z %.3f..%.3f (top 0.10 below the box floor; %.7f mm3 of it inside the leg) -> (1) added %.7f, removed outside the box %.7f mm3 (<= 1e-6), in-box %s" % (
        xs_, ys_, lw - DEPTH - 0.13, lw - DEPTH - 0.10, inside, rr["add"], rr["rem_out"], rr["rem_in_box"]))
    # C-RELIEF-RECIPE (A20.8.1): the 0.05184 mm3 in-box cut on the WR body white -> (6) must fail ((1)-(3) still pass: C10)
    cb, cp, at = cut_plant(a.new, "WR")
    if cb is None: emit("GATE C-RELIEF-RECIPE WR FAIL: no 0.36 x 0.36 x 0.40 site fully inside the WR leg and the box (control not built)")
    else:
        cutl = newl - cb
        rr = relief_rules(cutl, refl, "WR"); ok6, sd = recipe_rule(cutl, a.ref, "WR", REC["WR"])
        info("C-RELIEF-RECIPE WR: (1) %s (2) %s removed %.5f (3) %s -> clauses (1)-(3) alone pass the cut (C10)" % (rr["ok1"], rr["ok2"], rr["rem"], rr["ok3"]))
        ctl("C-RELIEF-RECIPE WR", ok6, "NEW WR body white minus a 0.36 x 0.36 x 0.40 cube (%.5f mm3) at (dx, dy) %s inside the box, top 0.001 under the land -> (6) recipe symmetric difference %.5f mm3 (<= 0.001)" % (
            vol(newl) - vol(cutl), at, sd))
    # ---------------- G-TRANSFER-A20 (1), (1a), (2), (3)
    ok1, t1, rows, dm = transfer(a.new, a.ref)
    ok1a, pr = pair_guard(a.new); ok1r, prr = pair_guard(a.ref)
    def gload(run):
        """gates_cad-bound.json (bind_inputs.py cad): gates_cad.json + the digests of the STLs it read; its res must equal gates_cad.json"""
        p = Path(run) / "gates_cad-bound.json"; q = Path(run) / "gates_cad.json"
        if not p.exists(): return json.loads(q.read_text())
        J = json.loads(p.read_text())
        if J.get("bound_json") != sha(q) or json.dumps(J["res"], sort_keys=True) != json.dumps(json.loads(q.read_text())["res"], sort_keys=True): J["inputs"] = None
        return J
    gn = gload(a.new); gr = gload(a.ref)
    bn, tbn = bound_inputs(a.new, gn); br, tbr = bound_inputs(a.ref, gr)
    lines, ok2a = [], True
    for name in MAINS:
        sn, sr = gn["res"][name]["stops"], gr["res"][name]["stops"]
        dd = {k: (sn[k][0], sr[k][0]) for k in ("hang_dep", "hang_cad", "over_tab", "tab_hang")}
        okn = all(abs(x - y) <= 0.004 + 1e-9 for x, y in dd.values()) and all(gn["res"][name][g]["ok"] for g in ("G-HANG", "G-OVER", "G-TABLE-CLEAR"))
        ok2a &= okn
        lines.append("%s %s" % (name, " ".join("%s %.3f (v01 %.3f)" % (k, x, y) for k, (x, y) in dd.items())))
    ok2 = ok2a and bn and br
    ok3 = abs(dm) <= 0.01
    gate("G-TRANSFER-A20(1)", ok1, t1)
    gate("G-TRANSFER-A20(1a)", ok1a, "per pair (C14): print/XX__white.stl mapped to the body frame (Xpin, Ys, -1.80 - e) vs body/XX-leg__white.stl, symmetric difference %s (each <= 0.001 mm3); run_v01 %s" % (
        ", ".join("%s %.7f" % kv for kv in pr.items()), ", ".join("%s %.7f" % kv for kv in prr.items())))
    gate("G-TRANSFER-A20(2)", ok2, "F4 angles vs run_v01 (+-0.004; gates_cad.json of both runs, same reader): %s; inputs bound (C14): NEW %s %s; REF %s %s" % ("; ".join(lines), bn, tbn, br, tbr))
    gate("G-TRANSFER-A20(3)", ok3, "total dmass over the 4 printed main-leg whites (all other print STLs SHA-identical) %+.5f g (|.| <= 0.01); per printed leg %s" % (
        dm, ", ".join("%s %+.5f g" % (n.split("/")[1][:2], (rows[n]["add"] - rows[n]["rem"]) * RHO) for n in rows if n.startswith("print/"))))
    gate("G-TRANSFER-A20", ok1 and ok1a and ok2 and ok3, "(1) %s (1a) %s (2) %s (3) %s -> stand chain (S-STAND, G-LIFT CAD/dep, world, tail-strike) and assembly gates (G-TRACK, G-STANCE) %s from run_v01" % (
        ok1, ok1a, ok2, ok3, "CARRY OVER" if ok1 and ok1a and ok2 and ok3 else "do NOT carry over"))
    # C-TRANSFER-BUMP-A20 (unchanged)
    xb, yb = 167.875, 31.14
    bump = box3((xb + 1.05 - 0.01, xb + 1.05 + 0.11), (yb - 0.06, yb + 0.06), (8.80, 8.92))
    okb, tb, rb, _ = transfer(a.new, a.ref, plant={"body/WR-leg__white.stl": bump})
    ctl("C-TRANSFER-BUMP-A20", okb, "0.12 cube at X %.3f..%.3f Y %.3f..%.3f Z 8.80..8.92 (WR strut face, outside the box) -> body/WR-leg__white add %.6f mm3 -> G-TRANSFER-A20(1): %s" % (
        xb + 1.04, xb + 1.16, yb - 0.06, yb + 0.06, rb["body/WR-leg__white.stl"]["add"], tb[:160]))
    # C-PRINT-ONLY-CUT (C14): the 0.05184 mm3 cut in print/WR__white.stl only
    if cp is not None:
        okc, prc = pair_guard(a.new, cut={"WR": cp})
        ctl("C-PRINT-ONLY-CUT", okc, "0.36 x 0.36 x 0.40 cube (0.05184 mm3) cut from print/WR__white.stl only (print frame, in the box) -> (1a) WR %.5f mm3 (<= 0.001); others %s" % (
            prc["WR"], ", ".join("%s %.7f" % (n, v) for n, v in prc.items() if n != "WR")))
    # C-STALE-ANGLE (C14): the v02b angle JSON with the v01 STL digests
    gs = dict(gn); gs["inputs"] = {p.replace(str(Path(a.ref).resolve()), str(Path(a.new).resolve())): v for p, v in (gr.get("inputs") or {}).items()}
    oks, tbs = bound_inputs(a.new, gs)
    ctl("C-STALE-ANGLE", ok2a and oks and br, "NEW gates_cad.json angles with the run_v01 STL digests (paths mapped to NEW) -> (2) inputs bound %s: %s" % (oks, tbs))
    # C-BIND-OMIT (builder, the presence clause of (2)): the real bound digests with print/BR__white.stl dropped
    go = dict(gn); go["inputs"] = {p: v for p, v in (gn.get("inputs") or {}).items() if not p.endswith("/print/BR__white.stl")}
    oko, tbo = bound_inputs(a.new, go)
    ctl("C-BIND-OMIT", ok2a and oko and br, "NEW gates_cad.json angles with print/BR__white.stl dropped from the bound digests -> (2) inputs bound %s: %s" % (oko, tbo))
    emit("A20 CAD EXIT (%.0f s)" % (time.time() - T0))


# =============================================================================================================== LOCAL
def local(a):
    CA.LOGF[0] = a.log; open(a.log, "w").close()
    import a19_v01 as V
    ga, gb = Path(a.new_lay) / "G1/G1.gcode.3mf", Path(a.ref_lay) / "G1/G1.gcode.3mf"
    info("a20_seat.py local sha %s; a19_v01.py %s (local_read, g1_roads, reader unchanged); NEW %s (%s) REF %s (%s)" % (
        sha(__file__)[:12], sha(V.__file__)[:12], ga, sha(ga)[:8], gb, sha(gb)[:8]))
    nb = json.loads((Path(a.new_run) / "build.json").read_text())["units"]
    U = {u["unit"]: u for u in json.loads((Path(a.new_lay) / "layout.json").read_text())["units"]}
    D = 0.50; boxes = []
    for name in MAINS:
        u = nb[name]; T = np.asarray(U[name]["vols"][0]["translate"], float)
        off = np.array([-u["Xpin"] + T[0], -u["Ys"] + T[1], 1.80 + u["e"] + T[2]])     # body -> plate
        xs, ys = sock(name); land = LAND[name[0]]
        bxs = [("relief", (xs - HALF, ys - HALF, land - DEPTH), (xs + HALF, ys + HALF, land))]
        if name[0] == "W":   # both tenon positions (v01 Y +-31.199 and v02 +-31.140), N12 tenon 2.05 x 2.80, land .. top 21.575
            yt = [31.199, 31.140] if name[1] == "R" else [-31.199, -31.140]
            bxs.append(("tenon", (166.85, min(yt) - 1.40, land), (168.90, max(yt) + 1.40, 21.575)))
        for k, lo, hi in bxs:
            lo = np.array(lo) + off - D; hi = np.array(hi) + off + D
            boxes.append((name, k, (lo[0], lo[1], hi[0], hi[1]), (lo[2], hi[2])))
    info("G-G1-LOCAL zones (A20.4; builder definition, disclosed): the 4 relief boxes (|dX|,|dY| <= 2.25 of the socket centre, z land - 1.00 .. land) "
         "and the W tenons (v01 and v02 positions, land .. 21.575), dilated 0.50 in x, y and z; a road is in a zone when it touches the zone's "
         "plate-frame XY box on a course whose 0.12 slab (ztop - 0.12 .. ztop) meets the zone's z range; every extruding road counts. Boxes: %s" % (
             "; ".join("%s %s x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (n, k, b[0], b[2], b[1], b[3], z[0], z[1]) for n, k, b, z in boxes)))
    def in_zone_mask(R, m, _boxes=None, zmin=None):
        idx = np.where(m)[0]; hit = np.zeros(len(R["x0"]), bool)
        if not len(idx): return hit
        zt = R["ztop"][idx]
        ls = shapely.linestrings(np.stack([np.c_[R["x0"][idx], R["y0"][idx]], np.c_[R["x1"][idx], R["y1"][idx]]], 1))
        for _, _, b, (z0, z1) in boxes:
            sel = (zt > z0 + 1e-9) & (zt - 0.12 < z1 - 1e-9)
            if not sel.any(): continue
            ii = np.where(sel)[0]
            hit[idx[ii[shapely.intersects(ls[ii], shapely.box(*b))]]] = True
        return hit
    V.in_zone_mask = in_zone_mask
    RA, mA = V.g1_roads(ga); RB, mB = V.g1_roads(gb)
    info("streams loaded (%.0f s)" % (time.time() - T0))
    r = V.local_read(RA, mA, RB, mB, boxes)
    t = ("two-way point-sampled H outside the zones: max %.4f (<= %.3f), roads over %d; roads read A->B %d / B->A %d; in-zone roads %d / %d; "
         "courses %d / %d (union %d); INFO exact road tuples outside the zones not in the other stream %d / %d" % (
             r["hmax"], V.H_LIM, len(r["over"]), r["n_out"][0], r["n_out"][1], r["n_in"][0], r["n_in"][1], r["ca"], r["cb"], r["courses"], r["exact_diff"][0], r["exact_diff"][1]))
    ok = not r["over"] and r["ca"] == r["cb"]
    gate("G-G1-LOCAL[A20]", ok, t)
    for row in r["over"][:40]: info("G-G1-LOCAL over: %s" % (row,))
    if len(r["over"]) > 40: info("G-G1-LOCAL over: ... %d more" % (len(r["over"]) - 40))
    from collections import Counter
    if r["over"]:
        info("G-G1-LOCAL over-roads by object %s, by role %s, by tool %s, course z %.2f..%.2f" % (
            dict(Counter(RA["names"].get(o[3]) for o in r["over"])), dict(Counter(o[2] for o in r["over"])), dict(Counter(o[4] for o in r["over"])),
            min(o[1] for o in r["over"]), max(o[1] for o in r["over"])))
    info("G-G1-LOCAL %s" % ("PASS -> the deposited G1 set carries over from lay_v01 (A20.4)" if ok else "FAIL -> rerun the A19.3 full deposited G1 set on lay_v02 (A20.4)"))
    rs = V.local_read(RB, mB, RB, mB, boxes)
    emit("SANITY S-G1-SELF %s: REF vs REF max H %.3g (<= 1e-9), over %d" % ("PASS" if rs["hmax"] <= 1e-9 and not rs["over"] else "FAIL", rs["hmax"], len(rs["over"])))
    # C-G1-LOCAL (as A19.3): on REF, one WR Outer wall road at z 2.00 moved +0.010 in u (plate x), outside every zone
    import paths_gear as PG
    zB = np.round(RB["ztop"], 4); ow = [i for i, f in enumerate(RB["feats"]) if f == "Outer wall"]
    cand = np.where(mB & (zB == 2.0) & np.isin(RB["feat"], ow) & (RB["obj"] == PG.obj_of(RB, 1)))[0]
    cand = cand[~in_zone_mask(RB, np.isin(np.arange(len(RB["x0"])), cand))[cand]]
    L = np.hypot(RB["x1"][cand] - RB["x0"][cand], RB["y1"][cand] - RB["y0"][cand])
    j = cand[int(np.argmax(np.abs(RB["y1"][cand] - RB["y0"][cand]) * (L >= 0.3)))]
    RP = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in RB.items()}
    RP["x0"][j] += 0.010; RP["x1"][j] += 0.010
    rc = V.local_read(RP, mB, RB, mB, boxes)
    ctl("C-G1-LOCAL[A20]", not rc["over"] and rc["ca"] == rc["cb"], "REF with one WR Outer wall road at z 2.00 (line %d, outside the zones) moved +0.010 in u -> max H %.4f (<= %.3f), roads over %d" % (
        int(RB["line"][j]), rc["hmax"], V.H_LIM, len(rc["over"])))
    emit("A20 LOCAL EXIT (%.0f s)" % (time.time() - T0))


# ================================================================================================================= DEP
def quad_txt(q): return "X- %.4f X+ %.4f Y- %.4f Y+ %.4f" % (q["xm"], q["xp"], q["ym"], q["yp"])


def seat_files(RUN):
    """C13: the inputs a seat read depends on (besides the G1 member, layout, build and reader): hosts and the unit STLs"""
    RUN = Path(RUN).resolve()
    hosts = {"P1F fore.3mf": str(BUILD / "p1f/m-padp/fore.3mf"), "KIT12 Wing-R.stl": str(KIT12 / "Wing-R.stl"), "KIT12 Wing-L.stl": str(KIT12 / "Wing-L.stl")}
    parts = [str(RUN / "stl/print" / ("%s__white.stl" % n)) for n in UNITS] + [str(RUN / "stl/body" / ("%s-leg__white.stl" % n)) for n in MAINS] + \
            [str(RUN / "stl/body/N__white.stl"), str(RUN / "stl/body/N__alloy.stl")]
    return dict(hosts=hosts, parts=parts)


def g1_member(rec, G1):
    k = (str(Path(G1).resolve()), "Metadata/plate_1.gcode")
    if k not in rec: raise SystemExit("G1 member Metadata/plate_1.gcode was not read through zipfile (recorder keys %s)" % list(rec)[:4])
    return rec[k]


def pads_controls(ns):
    """C12 toy controls (the challenger's BR constructions), all read at the flush twin's plane and seat shift"""
    leg, host, L, xc, yc = toy_pads("flush")
    s0 = seat_shift(ns, leg, host)
    r0 = seat_read(ns, leg, host, L, xc, yc, shift=s0)
    emit("SANITY S-PAD-FLUSH %s: toy BR, both pads flush -> %s" % ("PASS" if seat_ok_sides(r0, L, b_sides("BR")) else "FAIL", seat_txt(r0, L, "X-, X+, Y-")))
    out = {"flush": r0}
    for nm, kw in (("C-PAD-AIR", dict(fore="air")), ("C-PAD-DEL-FORE", dict(fore="none")), ("C-PAD-DEL-AFT", dict(aft=False))):
        lg, hs, _, _, _ = toy_pads(**kw)
        r = seat_read(ns, lg, hs, L, xc, yc, shift=s0)
        oq = r["old_quad"]; old = r["zc"] is not None and abs(r["zc"] - L) <= 0.025 and r["seat_ovl"] < 1e-6 and all(oq[k] > 1e-3 for k in b_sides("BR"))
        same = r["zc"] == r0["zc"]
        if not same: emit("SANITY S-PAD-PLANE FAIL: %s plane z_c %s != the flush twin's %s (control not at the same plane)" % (nm, r["zc"], r0["zc"]))
        ctl(nm, seat_ok_sides(r, L, b_sides("BR")), "toy BR %s at the flush twin's seat shift %+.4f and plane (z_c %s, same %s) -> %s; old two-plane reader (z_c +- 0.012) %s: %s" % (
            kw, s0, r["zc"], same, seat_txt(r, L, "X-, X+, Y-"), quad_txt(oq), "PASS (the challenger's false pass reproduced)" if old else "FAIL"))
        out[nm] = r
    return out


def dep(a):
    CA.LOGF[0] = a.log; open(a.log, "w").close()
    rec = zip_recorder()
    import paths_gear as PG
    LAY, RUN = Path(a.new_lay).resolve(), Path(a.new_run).resolve()
    G1 = LAY / "G1/G1.gcode.3mf"
    info("a20_seat.py dep sha %s (A20.8: C11 swept height, C12 contact reader, C13 bound seat JSON; previous 3761432b archived); NEW %s (%s) RUN %s; bound seat json %s (%s)" % (
        sha(__file__)[:12], G1, sha(G1)[:8], RUN, a.seat_json, sha(a.seat_json)[:8]))
    Jb = json.load(open(a.seat_json))
    R = PG.load_stream(G1); msha = g1_member(rec, G1)
    info("G1 stream loaded (%.0f s): %d roads; Metadata/plate_1.gcode sha256 at read time %s" % (time.time() - T0, len(R["ztop"]), msha[:12]))
    build = json.loads((RUN / "build.json").read_text()); lay = json.loads((LAY / "layout.json").read_text())
    ns = load_reader(dict(R=R, RUN=RUN, LAY=LAY, LU={u["unit"]: u for u in lay["units"]}, PG=PG, build=build, trimesh=trimesh))
    H = Hosts(ns)
    files = seat_files(RUN); now = seat_digests_now(LAY, RUN, G1, msha, files)
    # ---------------- all 5 deposited legs: reader shift, plane, two-plane patch (the JSON's), contact reader, swept height
    D = {}
    for name in UNITS:
        k = name[0] if name != "N" else "N"; land = LAND[k]
        cl, tp, (xc, yc) = tenon_centre(ns, RUN, name)
        host, cr = H.host(name, xc, yc)
        leg, off = ns["dep_leg"](name, land - 3.0); leg = leg ^ cr
        r = seat_read(ns, leg, host, land, xc, yc)
        D[name] = dict(leg=leg, host=host, cr=cr, xc=xc, yc=yc, tp=tp, land=land, r=r)
        info("%s deposited leg (%d tris) read (%.0f s): seat shift %+.5f, z_c %s, two-plane patch %s, contact %s" % (
            name, leg.num_tri(), time.time() - T0, r["seat_shift"], r["zc"], quad_txt(r["old_quad"]), quad_txt(r["quad"])))
    shifts = {n: dict(seat_shift=D[n]["r"]["seat_shift"], zc=D[n]["r"]["zc"], quad=D[n]["r"]["old_quad"]) for n in UNITS}
    why = bind_check(Jb, now, shifts)
    if why:
        emit("REFUSE seat JSON %s not bound to this G1 / run / reader (C13): %s" % (a.seat_json, "; ".join(why)))
        emit("A20 DEP EXIT REFUSED (%.0f s)" % (time.time() - T0)); sys.exit(3)
    info("C13 binding: seat JSON %s bound: G1 %s, plate_1.gcode %s, layout %s, build %s, hosts %s, %d parts, reader %s, recipe %s; all 5 rows; recomputed seat shift, z_c and "
         "two-plane patch equal the JSON within %.0e on every unit" % (Path(a.seat_json).name, now["g1_3mf"][:8], now["g1_plate_gcode"][:8], now["layout"][:8], now["build"][:8],
                                                                     {k: v[:8] for k, v in now["hosts"].items()}, len(now["parts"]), now["reader"][:8], now["recipe"], BIND_TOL))
    # ---------------- G-SEAT-HEIGHT[dep] x5 (C11), G-SOCKET-SEAT-A20 (C12)
    for name in UNITS:
        d = D[name]; s, k_ = swept_shift(d["leg"], d["host"]); r = d["r"]["seat_shift"]
        d["swept"] = s
        gate("G-SEAT-HEIGHT[dep] %s" % name, abs(s) <= 0.025 and abs(s - r) <= H_TOL, "deposited G1 leg: " + height_txt(r, s, k_))
        info("%s swept done (%.0f s)" % (name, time.time() - T0))
    for name in ("BR", "BL"):
        r = D[name]["r"]; outb = "yp" if name == "BR" else "ym"
        gate("G-SOCKET-SEAT-A20 %s" % name, seat_ok_sides(r, LAND["B"], b_sides(name)), seat_txt(r, LAND["B"], "X- (fore), X+ (aft) and inboard %s" % ("Y-" if name == "BR" else "Y+"))
             + "; outboard %s %.4f REPORTED" % ("Y+" if name == "BR" else "Y-", r["quad"][outb]))
    r = D["N"]["r"]
    gate("G-SOCKET-SEAT-A20 N", seat_ok_sides(r, LAND["N"], ("xm", "xp", "ym", "yp")), seat_txt(r, LAND["N"], "all four sides"))
    for name in ("WR", "WL"):
        info("REPORT G-SOCKET-SEAT-A20 %s (W: reported, not binding, A20.3 / A20.8.3; W height binds through G-SEAT-HEIGHT): %s" % (name, seat_txt(D[name]["r"], LAND["W"], "none (report)")))
    # ---------------- C-SEAT-V01[dep] (the run7 seat JSONs: reader seat shifts of the run_v01 deposited legs)
    for p in a.v01_seat_json.split(","):
        Jo = json.load(open(p))
        for name, r in Jo.items():
            if name == "N": continue
            ctl("C-SEAT-V01[dep] %s" % name, height_ok(r["seat_shift"]), "run_v01 deposited leg (%s, sha %s): reader seat shift %+.4f (|.| <= 0.025 required; a swept shift cannot be nearer 0 than the first contact; ruling W -0.346 / B -0.368)" % (
                Path(p).parent.name, sha(p)[:8], r["seat_shift"]))
    # ---------------- C-LIP[dep] WR, BR (C11 predicate), C-SEAT-XP-OFF / C-SPACER-A20 BR (C12 reader)
    LIPS = json.load(open(a.lips))
    for name in ("WR", "BR"):
        d = D[name]; land = d["land"]; xc, yc = d["xc"], d["yc"]; L_ = LIPS[name]
        blk = box3((L_["x"] - 0.15, L_["x"] + 0.15), (L_["y"] - 0.15, L_["y"] + 0.15), (L_["z0"], L_["z1"]))
        rr_, s_, k_, ok_ = height_pair(ns, (d["leg"] + blk) ^ d["cr"], d["host"])
        ctl("C-LIP[dep] %s" % name, ok_, "deposited leg + 0.30 x 0.30 block at (%.3f, %.3f) z %.3f..%.3f (the CAD min-air point, top 0.05 into the host underside) -> %s (expected about -0.05)" % (
            L_["x"], L_["y"], L_["z0"], L_["z1"], height_txt(rr_, s_, k_)))
        if name == "BR":
            ten = d["tp"].buffer(0.05)
            cut = box3((xc, xc + 9), (yc - 9, yc + 9), (land - 0.10, land + 0.06)) - prism_xy(ten, land - 0.3, land + 0.3)
            rx = seat_read(ns, d["leg"] - cut, d["host"], land, xc, yc)
            ctl("C-SEAT-XP-OFF BR", seat_ok_sides(rx, land, b_sides("BR")), "deposited BR tread lowered 0.10 on x > xc (tenon kept) -> " + seat_txt(rx, land, "X-, X+, Y-"))
            hole = d["tp"].buffer(0.08, join_style=2)
            spacer = (box3((xc - 6, xc), (yc - 6, yc + 6), (land - 0.10, land + 0.001)) - prism_xy(hole, land - 0.2, land + 0.2))
            rs = seat_read(ns, d["leg"], d["host"] + spacer, land, xc, yc)
            ctl("C-SPACER-A20 BR", seat_ok_sides(rs, land, b_sides("BR")), "the seat_mains 0.10 spacer on the X- half of the land -> " + seat_txt(rs, land, "X-, X+, Y-"))
    # ---------------- C12 toy controls (C-PAD-AIR, C-PAD-DEL-FORE, C-PAD-DEL-AFT; flush twin S-PAD-FLUSH)
    pads_controls(ns)
    # ---------------- C13 controls
    Js = json.loads(json.dumps(Jb))
    for n in ("WR", "WL"): Js["rows"][n]["seat_shift"] = 0.0
    for n in ("BR", "BL"): Js["rows"][n]["quad"]["xm"] = 0.002
    w = bind_check(Js, now, shifts)
    ctl("C-STALE-JSON", not w, "bound JSON with the W seat shifts set to 0 and the B two-plane X- set to 0.002 -> %s" % (("REFUSE: " + "; ".join(w)) if w else "accepted"))
    Jr = json.loads(json.dumps(Jb)); del Jr["rows"]["BL"]
    w = bind_check(Jr, now, shifts)
    ctl("C-JSON-ROW", not w, "bound JSON with the BL row dropped -> %s" % (("REFUSE: " + "; ".join(w)) if w else "accepted"))
    if a.json_g1:
        Jg = json.load(open(a.json_g1)); w = bind_check(Jg, now, shifts)
        ctl("C-JSON-G1", not w, "the bound seat JSON of %s (sha %s; G1 %s) read against this G1 %s -> %s" % (
            a.json_g1, sha(a.json_g1)[:8], str(Jg.get("bind", {}).get("g1_3mf"))[:8], now["g1_3mf"][:8], (("REFUSE: " + "; ".join(w)) if w else "accepted")))
    else: emit("GATE C-JSON-G1 FAIL: no --json-g1 given (control not run)")
    json.dump({n: dict(seat_shift=D[n]["r"]["seat_shift"], swept=D[n]["swept"], zc=D[n]["r"]["zc"], seat_ovl=D[n]["r"]["seat_ovl"], contact=D[n]["r"]["quad"], contact_area=D[n]["r"]["patch"],
                       cells=D[n]["r"]["cr"]["cells"], zr=D[n]["r"]["cr"]["zr"], gr=D[n]["r"]["cr"]["gr"], two_plane=D[n]["r"]["old_quad"]) for n in UNITS},
              open(Path(a.log).with_name("a20-dep-rows.json"), "w"), indent=1)
    emit("A20 DEP EXIT (%.0f s)" % (time.time() - T0))


def selftest(a):
    CA.LOGF[0] = a.log; open(a.log, "w").close()
    info("a20_seat.py selftest sha %s: the challenger's toy plants through the production C11 / C12 predicates" % sha(__file__)[:12])
    ns = load_reader({})
    tl_, th_, tinfo = toy_lip()
    rr_, s_, k_, ok_ = height_pair(ns, tl_, th_)
    info("toy lip: overlap at -0.480 %.6f, -0.300 %.6f, +0.050 %.6f; old reader %+.4f (%s)" % (tinfo["at_m480"], tinfo["at_m300"], tinfo["at_p050"], rr_, "false pass reproduced" if abs(rr_) <= 0.025 else "FAIL"))
    ctl("C-LIP-TRANSIENT", ok_, height_txt(rr_, s_, k_))
    pads_controls(ns)
    emit("A20 SELFTEST EXIT (%.0f s)" % (time.time() - T0))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd")
    c = sp.add_parser("cad"); c.add_argument("new"); c.add_argument("ref"); c.add_argument("--log", required=True)
    c.add_argument("--tenon0"); c.add_argument("--v0")
    l_ = sp.add_parser("local"); l_.add_argument("new_lay"); l_.add_argument("ref_lay"); l_.add_argument("new_run"); l_.add_argument("--log", required=True)
    d_ = sp.add_parser("dep"); d_.add_argument("new_lay"); d_.add_argument("new_run"); d_.add_argument("--seat-json", required=True)
    d_.add_argument("--v01-seat-json", required=True); d_.add_argument("--lips", required=True); d_.add_argument("--log", required=True)
    d_.add_argument("--json-g1", help="C-JSON-G1: a bound seat JSON of another G1 (lay_v02)")
    t_ = sp.add_parser("selftest"); t_.add_argument("--log", required=True)
    a = ap.parse_args()
    dict(cad=cad, local=local, dep=dep, selftest=selftest)[a.cmd](a)
