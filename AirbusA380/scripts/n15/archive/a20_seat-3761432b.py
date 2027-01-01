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
    r["ok1"] = r["add"] <= 0.001 and r["rem_out"] <= 0.001 and r["rem_in_box"]
    r["ok2"] = 0.20 <= r["rem"] <= 0.60
    r["ok3"] = r["ten_sym"] <= 0.001
    return r


def seat_relief_gate(ns, H, new_run, old_run, name, label, emit_gate=True):
    new, old = body_leg(new_run, name), body_leg(old_run, name)
    land = LAND[name[0]]; xs, ys = sock(name)
    r = relief_rules(new, old, name)
    host, cr = H.host(name, xs, ys)
    legc = new ^ cr
    r["ovl"] = vol(legc ^ host)
    air, at, hu = vgap(legc, host, land, xs, ys); r["vair"], r["vair_at"], r["vair_hu"] = air, at, hu
    r["sl_old"], r["sl_new"] = sliver(old ^ cr, land, xs, ys), sliver(legc, land, xs, ys)
    r["ok4"] = r["ovl"] <= 1e-6 and air >= 0.090
    r["ok5"] = r["sl_new"] - r["sl_old"] <= 0.005
    ok = r["ok1"] and r["ok2"] and r["ok3"] and r["ok4"] and r["ok5"]
    t = ("(1) removal only: added %.6f mm3 (<= 0.001, %s), removed outside the box %.6f (<= 0.001), removed-material bbox %s (raw boolean components %s) inside |dX|,|dY| <= 2.25, "
         "z %.3f..%.3f (outside volume <= 1e-6): %s; (2) removed %.4f mm3 (0.20-0.60); (3) tenon %s: symmetric difference %.6f mm3 (<= 0.001); "
         "(4) CAD table-pose overlap with the host %.7f mm3 (<= 1e-6), vertical air %.3f at (dx, dy, top-land) %s, host z %s (>= 0.090); "
         "(5) F12 sliver %.4f -> %.4f mm3 (%+.4f, <= +0.005)" % (
             r["add"], "below the land; the tenon by (3)" if name[0] == "W" else "whole leg", r["rem_out"], r["rem_bbox"], r["rem_bbox_raw"], land - DEPTH, land,
             r["rem_in_box"], r["rem"], ("= v01 tenon moved (0, %+.3f, 0)" % r["ten_dy"]) if name[0] == "W" else "unchanged", r["ten_sym"],
             r["ovl"], air, at, ("%.3f" % hu) if hu is not None else None, r["sl_old"], r["sl_new"], r["sl_new"] - r["sl_old"]))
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
    info("a20_seat.py cad sha %s; upright_a380.py %s; NEW %s REF %s" % (sha(__file__)[:12], sha(HERE / "upright_a380.py")[:12], a.new, a.ref))
    ns = load_reader({}); H = Hosts(ns)
    nbj = json.loads((Path(a.new) / "build.json").read_text())
    info("NEW build a20 records: %s" % {n: nbj["units"][n]["upper"].get("a20") for n in MAINS})
    # ---------------- G-SEAT-RELIEF x4
    RS = {}
    for name in MAINS:
        RS[name] = seat_relief_gate(ns, H, a.new, a.ref, name, "A20")
        info("%s done (%.0f s)" % (name, time.time() - T0))
    # ---------------- G-SEAT-HEIGHT[CAD] x5 (+ C-SEAT-V01 CAD on the 4 mains)
    for name in MAINS + ("N",):
        cl, tp, (xc, yc) = tenon_centre(ns, a.new, name)
        host, cr = H.host(name, xc, yc)
        s = seat_shift(ns, cl ^ cr, host)
        gate("G-SEAT-HEIGHT[CAD] %s" % name, height_ok(s), "seat shift vs the CAD table pose %+.4f (|.| <= 0.025); tenon centre (%.3f, %.3f) %.3f x %.3f" % (
            s, xc, yc, tp.bounds[2] - tp.bounds[0], tp.bounds[3] - tp.bounds[1]))
        if name != "N":
            clo, tpo, (xo, yo) = tenon_centre(ns, a.ref, name)
            ho, cro = H.host(name, xo, yo)
            so = seat_shift(ns, clo ^ cro, ho)
            ctl("C-SEAT-V01[CAD] %s" % name, height_ok(so), "run_v01 leg: seat shift %+.4f (|.| <= 0.025 required; ruling CAD W -0.4922 / B -0.3447)" % so)
    # ---------------- C-LIP[CAD] WR, BR: 0.30 x 0.30 block at the minimum-air point of (4), top 0.05 into the host underside
    LIPS = {}
    for name in ("WR", "BR"):
        r = RS[name]; land = LAND[name[0]]; xs, ys = sock(name)
        dx, dy_, tl = r["vair_at"]; x0, y0 = xs + dx, ys + dy_
        blk = box3((x0 - 0.15, x0 + 0.15), (y0 - 0.15, y0 + 0.15), (land + tl - 0.10, r["vair_hu"] + 0.05))
        LIPS[name] = dict(x=x0, y=y0, z0=land + tl - 0.10, z1=r["vair_hu"] + 0.05)
        cl, tp, (xc, yc) = tenon_centre(ns, a.new, name)
        host, cr = H.host(name, xc, yc)
        s = seat_shift(ns, (cl + blk) ^ cr, host)
        ctl("C-LIP[CAD] %s" % name, height_ok(s), "0.30 x 0.30 block at (%.3f, %.3f) (min-air point, leg top %+.3f to land), z %.3f..%.3f (top 0.05 into the host underside %.3f) -> seat shift %+.4f (|.| <= 0.025; expected about -0.05)" % (
            x0, y0, tl, land + tl - 0.10, r["vair_hu"] + 0.05, r["vair_hu"], s))
    json.dump(LIPS, open(Path(a.log).with_name("a20-lips.json"), "w"), indent=1)
    # ---------------- C-TENON-N12: relief + dy 0 on WR -> FIT fails
    if a.tenon0:
        cl, tp, (xc, yc) = tenon_centre(ns, a.tenon0, "WR")
        host, cr = H.host("WR", xc, yc)
        rr = ns["read"](cl ^ cr, host, LAND["W"], (xc, yc), "WR tenon0 CAD", key=False)
        ctl("C-TENON-N12 WR", ns["fit_ok"](rr), "relief with dy 0 (tenon centre (%.3f, %.3f)), CAD read: %s; seat shift %+.4f" % (xc, yc, ns["t_fit"](rr), rr["seat_shift"]))
        cl, tp, (xc, yc) = tenon_centre(ns, a.new, "WR")
        host, cr = H.host("WR", xc, yc)
        rp = ns["read"](cl ^ cr, host, LAND["W"], (xc, yc), "WR v02 CAD", key=True)
        info("WR v02 CAD read (the C-TENON-N12 comparator, same reader): fit %s; insert %s; lead %s; seat %s; key %s" % (
            ns["t_fit"](rp), ns["t_insert"](rp), ns["t_lead"](rp), ns["t_seat"](rp, LAND["W"]), ns["t_key"](rp)))
    # ---------------- builder controls for G-SEAT-RELIEF (disclosed): the v01 legs, and the relief with v 0
    for name in ("WR", "BR"):
        r0 = seat_relief_gate(ns, H, a.ref, a.ref, name, "v01", emit_gate=False)
        ctl("C-SEAT-RELIEF-V01 %s" % name, r0["ok"], "G-SEAT-RELIEF on the run_v01 leg (no relief): " + r0["t"])
        if a.v0:
            r1 = seat_relief_gate(ns, H, a.v0, a.ref, name, "v0", emit_gate=False)
            ctl("C-SEAT-RELIEF-V0 %s" % name, r1["ok"], "G-SEAT-RELIEF on the --seat-relief-v 0 build (same c, v 0): " + r1["t"])
    # C-RELIEF-OUT (builder, with the 20:3x in-box reader): the NEW WR leg with a 0.10 cube removed just below the box
    # (z land-1.10 .. land-1.00, under the socket centre, inside the leg) must fail G-SEAT-RELIEF (1)
    xs_, ys_ = sock("WR"); lw = LAND["W"]
    cube = box3((xs_ - 0.05, xs_ + 0.05), (ys_ - 0.05, ys_ + 0.05), (lw - DEPTH - 0.10, lw - DEPTH))
    newl = body_leg(a.new, "WR"); inside = vol(newl ^ cube)
    rr = relief_rules(newl - cube, body_leg(a.ref, "WR"), "WR")
    ctl("C-RELIEF-OUT WR", rr["ok1"], "NEW WR leg minus a 0.10 cube at (%.3f, %.3f) z %.3f..%.3f (below the box; %.6f mm3 of it inside the leg) -> (1) removed outside the box %.6f, material bbox %s, in-box %s" % (
        xs_, ys_, lw - DEPTH - 0.10, lw - DEPTH, inside, rr["rem_out"], rr["rem_bbox"], rr["rem_in_box"]))
    # ---------------- G-TRANSFER-A20
    ok1, t1, rows, dm = transfer(a.new, a.ref)
    gn = json.loads((Path(a.new) / "gates_cad.json").read_text())["res"]; gr = json.loads((Path(a.ref) / "gates_cad.json").read_text())["res"]
    lines, ok2 = [], True
    for name in MAINS:
        sn, sr = gn[name]["stops"], gr[name]["stops"]
        dd = {k: (sn[k][0], sr[k][0]) for k in ("hang_dep", "hang_cad", "over_tab", "tab_hang")}
        okn = all(abs(x - y) <= 0.004 + 1e-9 for x, y in dd.values()) and all(gn[name][g]["ok"] for g in ("G-HANG", "G-OVER", "G-TABLE-CLEAR"))
        ok2 &= okn
        lines.append("%s %s" % (name, " ".join("%s %.3f (v01 %.3f)" % (k, x, y) for k, (x, y) in dd.items())))
    ok3 = abs(dm) <= 0.01
    gate("G-TRANSFER-A20(1)", ok1, t1)
    gate("G-TRANSFER-A20(2)", ok2, "F4 angles vs run_v01 (+-0.004; gates_cad.json of both runs, same reader): " + "; ".join(lines))
    gate("G-TRANSFER-A20(3)", ok3, "total dmass over the 4 printed main-leg whites (all other print STLs SHA-identical) %+.5f g (|.| <= 0.01); per printed leg %s" % (
        dm, ", ".join("%s %+.5f g" % (n.split("/")[1][:2], (rows[n]["add"] - rows[n]["rem"]) * RHO) for n in rows if n.startswith("print/"))))
    gate("G-TRANSFER-A20", ok1 and ok2 and ok3, "(1) %s (2) %s (3) %s -> stand chain (S-STAND, G-LIFT CAD/dep, world, tail-strike) and assembly gates (G-TRACK, G-STANCE) %s from run_v01" % (
        ok1, ok2, ok3, "CARRY OVER" if ok1 and ok2 and ok3 else "do NOT carry over"))
    # C-TRANSFER-BUMP-A20: a 0.12 cube on the WR leg outside the box: on the plain strut (r 1.05) face at body Z 8.80 (between
    # the collar top 8.02 and the stay web 9.94), 0.01 into the strut
    xs_, ys_ = 167.875, 31.14
    bump = box3((xs_ + 1.05 - 0.01, xs_ + 1.05 + 0.11), (ys_ - 0.06, ys_ + 0.06), (8.80, 8.92))
    okb, tb, rb, _ = transfer(a.new, a.ref, plant={"body/WR-leg__white.stl": bump})
    ctl("C-TRANSFER-BUMP-A20", okb, "0.12 cube at X %.3f..%.3f Y %.3f..%.3f Z 8.80..8.92 (WR strut face, outside the box) -> body/WR-leg__white add %.6f mm3 -> G-TRANSFER-A20(1): %s" % (
        xs_ + 1.04, xs_ + 1.16, ys_ - 0.06, ys_ + 0.06, rb["body/WR-leg__white.stl"]["add"], tb[:160]))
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


def seat_a20_ok(r, name):
    """A20.3 B datum: |z_c - land| <= 0.025, seated overlap 0, patch > 1e-3 on X- and X+ and on the inboard Y side (BR Y-, BL Y+)"""
    land = LAND["B"]; inb = "ym" if name == "BR" else "yp"
    return r["zc"] is not None and abs(r["zc"] - land) <= 0.025 and r["seat_ovl"] < 1e-6 and r["quad"]["xm"] > 1e-3 and r["quad"]["xp"] > 1e-3 and r["quad"][inb] > 1e-3


def dep(a):
    CA.LOGF[0] = a.log; open(a.log, "w").close()
    import paths_gear as PG
    LAY, RUN = Path(a.new_lay).resolve(), Path(a.new_run).resolve()
    G1 = LAY / "G1/G1.gcode.3mf"
    info("a20_seat.py dep sha %s; NEW %s (%s) RUN %s; seat json %s (%s)" % (sha(__file__)[:12], G1, sha(G1)[:8], RUN, a.seat_json, sha(a.seat_json)[:8]))
    J = json.load(open(a.seat_json))
    # ---------------- G-SEAT-HEIGHT[dep] x5, SEAT per A20.3
    for name in ("WR", "WL", "BR", "BL", "N"):
        r = J[name]
        gate("G-SEAT-HEIGHT[dep] %s" % name, height_ok(r["seat_shift"]), "deposited G1 leg, seat shift vs the CAD table pose %+.4f (|.| <= 0.025)" % r["seat_shift"])
    for name in ("BR", "BL"):
        r = J[name]; inb = "Y-" if name == "BR" else "Y+"; outb = "yp" if name == "BR" else "ym"
        gate("G-SOCKET-SEAT-A20 %s" % name, seat_a20_ok(r, name), "A20.3 B datum: contact plane z %s vs land %.3f (|d| <= 0.025); seated overlap %.6f; patch %.4f mm2 by side %s; binding X-, X+ and inboard %s > 1e-3; outboard %s %.4f REPORTED" % (
            ("%.3f" % r["zc"]) if r["zc"] is not None else "none", LAND["B"], r["seat_ovl"], r["patch"], quad_txt(r["quad"]), inb, "Y+" if name == "BR" else "Y-", r["quad"][outb]))
    for name in ("WR", "WL"):
        r = J[name]
        info("REPORT G-SOCKET-SEAT-A20 %s (W: reported, not binding, A20.3; W height binds through G-SEAT-HEIGHT): contact plane z %s vs land %.3f; seated overlap %.6f; patch %.4f mm2 by side %s" % (
            name, ("%.3f" % r["zc"]) if r["zc"] is not None else "none", LAND["W"], r["seat_ovl"], r["patch"], quad_txt(r["quad"])))
    # ---------------- C-SEAT-V01[dep]
    for p in a.v01_seat_json.split(","):
        Jo = json.load(open(p))
        for name, r in Jo.items():
            if name == "N": continue
            ctl("C-SEAT-V01[dep] %s" % name, height_ok(r["seat_shift"]), "run_v01 deposited leg (%s): seat shift %+.4f (|.| <= 0.025 required; ruling W -0.346 / B -0.368)" % (Path(p).parent.name, r["seat_shift"]))
    # ---------------- deposited controls on WR / BR: reader functions, G1 stream
    R = PG.load_stream(G1)
    build = json.loads((RUN / "build.json").read_text()); lay = json.loads((LAY / "layout.json").read_text())
    ns = load_reader(dict(R=R, RUN=RUN, LAY=LAY, LU={u["unit"]: u for u in lay["units"]}, PG=PG, build=build, trimesh=trimesh))
    H = Hosts(ns)
    LIPS = json.load(open(a.lips))
    for name in ("WR", "BR"):
        land = LAND[name[0]]
        cl, tp, (xc, yc) = tenon_centre(ns, RUN, name)
        host, cr = H.host(name, xc, yc)
        leg, off = ns["dep_leg"](name, land - 3.0); leg = leg ^ cr
        s0 = seat_shift(ns, leg, host)
        info("%s deposited leg loaded (%.0f s): seat shift %+.4f (seat-mains.json %+.4f)" % (name, time.time() - T0, s0, J[name]["seat_shift"]))
        L_ = LIPS[name]
        blk = box3((L_["x"] - 0.15, L_["x"] + 0.15), (L_["y"] - 0.15, L_["y"] + 0.15), (L_["z0"], L_["z1"]))
        s = seat_shift(ns, (leg + blk) ^ cr, host)
        ctl("C-LIP[dep] %s" % name, height_ok(s), "deposited leg + 0.30 x 0.30 block at (%.3f, %.3f) z %.3f..%.3f (the CAD min-air point, top 0.05 into the host underside) -> seat shift %+.4f (|.| <= 0.025; expected about -0.05)" % (
            L_["x"], L_["y"], L_["z0"], L_["z1"], s))
        if name == "BR":
            ten = tp.buffer(0.05)
            cut = box3((xc, xc + 9), (yc - 9, yc + 9), (land - 0.10, land + 0.06)) - prism_xy(ten, land - 0.3, land + 0.3)
            rx = ns["read"](leg - cut, host, land, (xc, yc), "BR xp-off", key=False)
            ctl("C-SEAT-XP-OFF BR", seat_a20_ok(rx, "BR"), "deposited BR tread lowered 0.10 on x > xc (tenon kept) -> A20.3 datum: contact plane z %s, %s" % (
                ("%.3f" % rx["zc"]) if rx["zc"] is not None else "none", quad_txt(rx["quad"])))
            hole = tp.buffer(0.08, join_style=2)
            spacer = (box3((xc - 6, xc), (yc - 6, yc + 6), (land - 0.10, land + 0.001)) - prism_xy(hole, land - 0.2, land + 0.2))
            rs = ns["read"](leg, host + spacer, land, (xc, yc), "BR spacer", key=False)
            ctl("C-SPACER-A20 BR", seat_a20_ok(rs, "BR"), "the seat_mains 0.10 spacer on the X- half of the land, A20.3 datum: contact plane z %s, %s" % (
                ("%.3f" % rs["zc"]) if rs["zc"] is not None else "none", quad_txt(rs["quad"])))
    emit("A20 DEP EXIT (%.0f s)" % (time.time() - T0))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd")
    c = sp.add_parser("cad"); c.add_argument("new"); c.add_argument("ref"); c.add_argument("--log", required=True)
    c.add_argument("--tenon0"); c.add_argument("--v0")
    l_ = sp.add_parser("local"); l_.add_argument("new_lay"); l_.add_argument("ref_lay"); l_.add_argument("new_run"); l_.add_argument("--log", required=True)
    d_ = sp.add_parser("dep"); d_.add_argument("new_lay"); d_.add_argument("new_run"); d_.add_argument("--seat-json", required=True)
    d_.add_argument("--v01-seat-json", required=True); d_.add_argument("--lips", required=True); d_.add_argument("--log", required=True)
    a = ap.parse_args()
    dict(cad=cad, local=local, dep=dep)[a.cmd](a)
