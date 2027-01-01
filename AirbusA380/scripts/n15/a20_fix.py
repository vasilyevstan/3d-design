#!/usr/bin/env python3
"""N15 A20.8 (PENDING the lead's confirmation): gate-only fixes for the challenger's four A20 false passes
(reviews/N15-V-challenger.md C11-C14; conductor 20:58). Geometry, thresholds and a20_seat.py (3761432b) are unchanged; this
script imports a20_seat and the sha-pinned seat_mains.py 51a7c7ab reader and replaces only the four predicates named below.

  C11 G-SEAT-HEIGHT: earliest collision by a swept search. The old first_contact bisects the instantaneous overlap
      ovol(leg + t, host) > 1e-7, which is not monotone in t (a transient lip is skipped). The new predicate is the swept
      overlap ovol(leg, host (+) [-t, 0] ez) > 1e-7, monotone in t, so the bisection brackets the EARLIEST collision.
      host (+) [-t, 0] ez = host U (hull(f, f - t ez) for every down-facing host triangle f) (exact for vertical travel).
      Same travel (from 0.6 below, 1.2), same 1e-7 mm3 contact volume, same 20 halvings, same |shift| <= 0.025.
      Plant C-LIP-TRANSIENT: a 0.30 x 0.30 x 0.02 lug on the leg and a 0.60 x 0.60 x 0.02 host lip 0.10 below it at the seat,
      in a column clear of the leg footprint and the host: the lug crosses the lip at shift ~ -0.14 .. -0.10 only.
  C12 G-SOCKET-SEAT-A20: contact resolved in Z per pad. Old: patch = host section at zc + 0.012 & leg section at zc - 0.012
      (two planes, 0.024 apart: stacked footprints count). New: contact = the xy footprint of (seated leg + g ez) & host
      inside the datum band zc - 0.012 .. zc + 0.012 + g, g = 0.002 (the reader's own zc step), tenon buffer 0.05 removed
      as before; each pad is reported with its resolved gap. The plane (|zc - land| <= 0.025), the seated overlap (< 1e-6)
      and the side rule (X-, X+ and inboard > 1e-3 mm2; outboard reported) are unchanged.
      Plant C-SEAT-PAD-AIR: a 0.20 x 0.20 pad on X- under the land with its top 0.010 below zc (same plane, same shift);
      positive twin P-SEAT-PAD-FLUSH (top at zc) must PASS, so the control isolates the Z separation.
  C13 dep binding: the deposited rows are recomputed from the G1 member bytes for all 5 units (never read from a JSON);
      an A6 seat_mains JSON is accepted only if it has all 5 rows, its log's INPUT line names the same G1 / P1F bytes and
      every row equals the recompute of the same reader (seat shift, zc, quadrants within 1e-5); the output JSON carries the
      G1 member, layout, part/host, reader and recipe digests and is re-verified (verify_json) before any use.
      Plants: C-STALE-JSON-EDIT (the challenger's edit: W shifts 0, B X- 0.002), C-STALE-JSON-V02 (the real lay_v02 JSONs),
      C-ROWS-4 (N row dropped), C-STALE-DIGEST (one digest of the output JSON replaced).
  C14 G-TRANSFER-A20 (4): per-unit print/body pair guard: the printed white (to the body frame by (Xpin, Ys, -1.80 - e))
      and the body white of the same run have symmetric difference <= 1e-6 mm3, on NEW and REF.
      Plant C-TRANSFER-PAIR-CUT: the challenger's 0.36 x 0.36 x 0.40 in-box cut into print/WR__white only.
usage:
  a20_fix.py selftest --log F                 toy geometry only (no candidate data): each fixed predicate, its plant, the old one
  a20_fix.py pairs RUN [RUN2 ...] --log F     C14 (4) guard alone on finished runs (light)
  a20_fix.py cad NEW REF --log F              C11 G-SEAT-HEIGHT[CAD] swept x5 + C-LIP-TRANSIENT[CAD] WR/BR; C14 G-TRANSFER-A20 (1)-(4)
                                              + C-TRANSFER-BUMP-A20 + C-TRANSFER-PAIR-CUT
  a20_fix.py dep LAY RUN --seat-json J:LOG[,J:LOG] --stale-json J:LOG[,J:LOG] --out-json F --log F
                                              C13 bound rows; C11 G-SEAT-HEIGHT[dep] x5; C12 G-SOCKET-SEAT-A20 BR/BL (W reported);
                                              controls C-LIP-TRANSIENT[dep] BR, C-SEAT-PAD-AIR BR (+ P-SEAT-PAD-FLUSH), C13 plants
"""
import sys, json, argparse, time, zipfile, hashlib, copy
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import a20_seat as AS
from a20_seat import LAND, MAINS, box3, vol, sock, height_ok, relief_rules, RHO
import manifold3d as md
import shapely
from shapely.geometry import Point, Polygon, box
import common_a380 as CA
from common_a380 import gate, ctl, info, emit, sha, section, tm2mf, prism_xy

AS_SHA = "3761432b"
G_CONTACT = 0.002     # C12 contact resolution = the reader's zc plane step (seat_mains.read: arange(..., -0.002))
BAND = 0.012          # the reader's datum window half-height (zc +- 0.012)
BIND_TOL = 1e-5       # C13: JSON row == recompute (same reader, same bytes); float noise only
PAIR_TOL = 1e-6       # C14: print/body pair symmetric difference (the (1) outside-volume cap)
T0 = time.time()


# ===================================================================================================== C11 swept height
def _mesh(m):
    q = m.to_mesh(); return np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts)


def down_faces(host, leg, dmax):
    """host triangles that face down and can meet the leg during an upward travel <= dmax (xy bbox overlap, z reach)"""
    V, F = _mesh(host); T = V[F]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1)
    lb = np.array(leg.bounding_box())
    sel = (a > 1e-12) & (n[:, 2] < -1e-9 * np.maximum(a, 1e-30))
    sel &= (T[:, :, 0].max(1) >= lb[0] - 1e-3) & (T[:, :, 0].min(1) <= lb[3] + 1e-3)
    sel &= (T[:, :, 1].max(1) >= lb[1] - 1e-3) & (T[:, :, 1].min(1) <= lb[4] + 1e-3)
    sel &= (T[:, :, 2].max(1) >= lb[2] - 1e-6) & (T[:, :, 2].min(1) - dmax <= lb[5] + 1e-6)
    return T[sel]


def host_swept(host, tris, t):
    """host (+) [-t, 0] ez: host U hull(f, f - t ez) over the down-facing triangles f"""
    if t <= 0 or len(tris) == 0: return host
    parts = [host]
    dz = np.array([0, 0, t])
    for tri in tris:
        h = md.Manifold.hull_points(np.vstack([tri, tri - dz]).tolist())
        if not h.is_empty(): parts.append(h)
    return md.Manifold.batch_boolean(parts, md.OpType.Add)


def first_contact_swept(part, host, dmax, iters=20):
    """earliest upward travel at which the part meets the host (swept overlap > 1e-7 mm3); dmax if none"""
    if vol(part ^ host) > 1e-7: return 0.0
    tris = down_faces(host, part, dmax)
    if vol(part ^ host_swept(host, tris, dmax)) < 1e-7: return dmax
    lo, hi = 0.0, dmax
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if vol(part ^ host_swept(host, tris, mid)) < 1e-7 else (lo, mid)
    return lo


def shift_swept(leg, host):
    L0 = 0.6; return first_contact_swept(leg.translate((0, 0, -L0)), host, 2 * L0) - L0


def shift_old(ns, leg, host): return AS.seat_shift(ns, leg, host)


def footprint(m):
    """xy projection of a manifold as a shapely geometry"""
    if m.is_empty(): return Polygon()
    cs = m.project(); g = Polygon()
    for comp in cs.decompose():
        q = Polygon()
        for r_ in comp.to_polygons():
            if len(r_) >= 3: q = q.symmetric_difference(Polygon(r_).buffer(0))
        g = g.union(q)
    return g


def lip_plant(leg, host, land, xc, yc, s0):
    """C-LIP-TRANSIENT: lug on the leg + host lip, in a column clear of the leg footprint and the host (searched)"""
    fp = footprint(leg).buffer(0.05)
    zh = land - 0.60; zl = zh + 0.02 + 0.10 - s0           # lip z zh..zh+0.02; lug 0.10 above the lip at the seated pose
    col_z = (zh - 0.02, zl + 0.62)
    for r in (6.5, 6.0, 5.5, 5.0, 4.5, 7.0):
        for ang in range(0, 360, 15):
            px, py = xc + r * np.cos(np.radians(ang)), yc + r * np.sin(np.radians(ang))
            col = box(px - 0.31, py - 0.31, px + 0.31, py + 0.31)
            if col.intersects(fp): continue
            if vol(host ^ box3((px - 0.31, px + 0.31), (py - 0.31, py + 0.31), col_z)) > 0: continue
            lug = box3((px - 0.15, px + 0.15), (py - 0.15, py + 0.15), (zl, zl + 0.02))
            lip = box3((px - 0.30, px + 0.30), (py - 0.30, py + 0.30), (zh, zh + 0.02))
            return lug, lip, (round(float(px), 3), round(float(py), 3), round(float(zh), 4), round(float(zl), 4))
    return None, None, None


# ===================================================================================================== C12 resolved seat
def quads(xc, yc):
    return dict(xm=box(xc - 50, yc - 50, xc, yc + 50), xp=box(xc, yc - 50, xc + 50, yc + 50),
                ym=box(xc - 50, yc - 50, xc + 50, yc), yp=box(xc - 50, yc, xc + 50, yc + 50))


def old_patch(leg, host, land, cen, comp_at):
    """seat_mains.read's plane + two-plane patch block (51a7c7ab lines 157-171), replicated for the C12 comparison and
    bound to the A6 JSON rows by C13 (exact same operations)"""
    xc, yc = cen
    ten = comp_at(section(leg, land + 0.10), Point(xc, yc)); tb = ten.buffer(0.05)
    zc = None
    for z in np.round(np.arange(land + 0.06, land - 0.30, -0.002), 4):
        s = section(leg, z).difference(tb)
        if s.area > 1e-4: zc = float(z); break
    if zc is None: return dict(zc=None, patch=0.0, quad=dict(xm=0.0, xp=0.0, ym=0.0, yp=0.0), tb=tb)
    hs = section(host, zc + 0.012); ls = section(leg, zc - 0.012).difference(tb)
    patch = hs.intersection(ls)
    return dict(zc=zc, patch=patch.area, quad={k: patch.intersection(b).area for k, b in quads(xc, yc).items()}, tb=tb)


def resolved_patch(leg, host, land, cen, comp_at, g=G_CONTACT):
    """C12: contact where the seated leg raised by g meets the host, inside the datum band; per pad (component) the gap"""
    xc, yc = cen
    o = old_patch(leg, host, land, cen, comp_at); zc, tb = o["zc"], o["tb"]
    out = dict(zc=zc, seat_ovl=vol(leg ^ host), old=dict(patch=o["patch"], quad=o["quad"]), pads=[])
    if zc is None:
        out.update(patch=0.0, quad=dict(xm=0.0, xp=0.0, ym=0.0, yp=0.0)); return out
    band = box3((xc - 9, xc + 9), (yc - 9, yc + 9), (zc - BAND, zc + BAND + g))
    O = (leg.translate((0, 0, g)) ^ host) ^ band
    fp = footprint(O).difference(tb)
    out["patch"] = fp.area; out["quad"] = {k: fp.intersection(b).area for k, b in quads(xc, yc).items()}
    for c in ([] if O.is_empty() else O.decompose()):
        bb = np.array(c.bounding_box()); f = footprint(c).difference(tb)
        if f.area <= 1e-9: continue
        out["pads"].append(dict(area=round(f.area, 5), at=np.round([f.centroid.x - xc, f.centroid.y - yc], 3).tolist(),
                                host_z=round(float(bb[2]), 4), gap=round(g - float(bb[5] - bb[2]), 4)))
    return out


def seat_ok(r, name):
    """A20.3 B datum unchanged: |zc - land| <= 0.025, seated overlap < 1e-6, X-, X+ and inboard > 1e-3 mm2"""
    inb = "ym" if name == "BR" else "yp"; land = LAND["B"]
    return r["zc"] is not None and abs(r["zc"] - land) <= 0.025 and r["seat_ovl"] < 1e-6 and all(r["quad"][k] > 1e-3 for k in ("xm", "xp", inb))


def seat_ok_old(r, name):
    q = dict(r); q["quad"] = r["old"]["quad"]; return seat_ok(q, name)


def seat_txt(r, name):
    outb = "yp" if name == "BR" else "ym"
    return ("contact plane z %s vs land %.3f (|d| <= 0.025); seated overlap %.6f; resolved contact (leg + %.3f meets the host in zc -%.3f..+%.3f) "
            "%.4f mm2, X- %.4f X+ %.4f Y- %.4f Y+ %.4f; binding X-, X+, inboard %s > 1e-3; outboard %s %.4f REPORTED; pads %s; "
            "[old two-plane projection: %.4f mm2, X- %.4f X+ %.4f Y- %.4f Y+ %.4f]" % (
                ("%.4f" % r["zc"]) if r["zc"] is not None else "none", LAND["B"] if name[0] == "B" else LAND[name[0]], r["seat_ovl"], G_CONTACT, BAND, BAND + G_CONTACT,
                r["patch"], r["quad"]["xm"], r["quad"]["xp"], r["quad"]["ym"], r["quad"]["yp"], "Y-" if name == "BR" else "Y+",
                "Y+" if name == "BR" else "Y-", r["quad"][outb], r["pads"][:6], r["old"]["patch"], *[r["old"]["quad"][k] for k in ("xm", "xp", "ym", "yp")]))


def pad_plant(leg, host, zc, xc, yc, tb, top):
    """a 0.20 x 0.20 pad on X- under the host land (host covers the pad at zc + 0.004, nothing of the host below zc there)"""
    hs = section(host, zc + 0.004)
    for dx in np.arange(-2.0, -0.35, 0.05):
        for dy in (0.0, 0.3, -0.3, 0.6, -0.6, 0.9, -0.9, 1.2, -1.2):
            px, py = xc + dx, yc + dy
            sq = box(px - 0.10, py - 0.10, px + 0.10, py + 0.10)
            if sq.intersects(tb.buffer(0.02)) or not hs.buffer(-0.01).contains(sq): continue
            if vol(host ^ box3((px - 0.1, px + 0.1), (py - 0.1, py + 0.1), (zc - 0.06, zc - 0.0005))) > 0: continue
            return box3((px - 0.10, px + 0.10), (py - 0.10, py + 0.10), (top - 0.05, top)), (round(dx, 3), round(dy, 3))
    return None, None


# ===================================================================================================== C14 pair guard
def pair_guard(run, plant=None):
    """print white (body frame by (Xpin, Ys, -1.80 - e), as transfer()) vs body white of the same run, per main unit"""
    P = Path(run) / "stl"; nb = json.loads((Path(run) / "build.json").read_text())["units"]; rows = {}
    for n in MAINS:
        u = nb[n]; a = tm2mf(P / "print" / ("%s__white.stl" % n)).translate((u["Xpin"], u["Ys"], -1.80 - u["e"]))
        if plant and n in plant: a = a - plant[n]
        b = tm2mf(P / "body" / ("%s-leg__white.stl" % n))
        rows[n] = vol(a - b) + vol(b - a)
    return all(v <= PAIR_TOL for v in rows.values()), rows


def pair_txt(run, rows): return "%s: %s (each <= %.0e mm3)" % (Path(run).name, ", ".join("%s %.7f" % (n, v) for n, v in rows.items()), PAIR_TOL)


def cut_plant(run, name, edge=(0.36, 0.36, 0.40)):
    """the challenger's C10/C14 in-box cut: a 0.36 x 0.36 x 0.40 cube fully inside the body white leg, inside the relief box"""
    nb = json.loads((Path(run) / "build.json").read_text())["units"][name]
    leg = tm2mf(Path(run) / "stl/body" / ("%s-leg__white.stl" % name)); xs, ys = sock(name); land = LAND[name[0]]
    B = AS.relief_box(name); full = edge[0] * edge[1] * edge[2]
    for dx in np.arange(-2.0, 2.01, 0.1):
        for dy in np.arange(-2.0, 2.01, 0.1):
            c = box3((xs + dx - edge[0] / 2, xs + dx + edge[0] / 2), (ys + dy - edge[1] / 2, ys + dy + edge[1] / 2), (land - edge[2], land))
            if vol(c - B) > 1e-9: continue
            if abs(vol(c ^ leg) - full) < 1e-7:
                # the same cut in the print frame
                return c, c.translate((-nb["Xpin"], -nb["Ys"], 1.80 + nb["e"])), (round(dx, 2), round(dy, 2))
    return None, None, None


# ===================================================================================================== C13 binding
UNITS = ("WR", "WL", "BR", "BL", "N")


def g1_member_sha(g1):
    with zipfile.ZipFile(g1) as z:
        return hashlib.sha256(z.read("Metadata/plate_1.gcode")).hexdigest()


def digests(lay, run, extra_args=None):
    lay, run = Path(lay), Path(run); G1 = lay / "G1/G1.gcode.3mf"
    parts = {}
    for n in UNITS:
        for f in (["print/%s__white.stl" % n, "body/%s-leg__white.stl" % n] if n != "N" else ["print/N__white.stl", "body/N__white.stl", "body/N__alloy.stl"]):
            parts[f] = sha(run / "stl" / f)
    d = dict(g1_3mf=sha(G1), g1_plate_gcode=g1_member_sha(G1), layout=sha(lay / "layout.json"), parts=parts,
             hosts=dict(p1f_fore_3mf=sha(CA.BUILD / "p1f/m-padp/fore.3mf"), wing_r=sha(CA.KIT12 / "Wing-R.stl"), wing_l=sha(CA.KIT12 / "Wing-L.stl")),
             readers={f: sha(HERE / f) for f in ("seat_mains.py", "a20_seat.py", "a20_fix.py", "paths_gear.py", "common_a380.py")},
             recipe=dict(upright=sha(HERE / "upright_a380.py"), build_json=sha(run / "build.json")))
    if extra_args: d["recipe"]["args"] = sha(extra_args)
    return d


def verify_json(path, now):
    """C13: a stored dep JSON is usable only with all 5 rows and digests equal to the current inputs"""
    J = json.load(open(path)); bad = []
    if set(J.get("rows", {})) != set(UNITS): bad.append("rows %s" % sorted(J.get("rows", {})))
    def walk(a, b, p=""):
        if isinstance(b, dict):
            for k in set(a) | set(b):
                if k not in a or k not in b: bad.append("%s%s missing" % (p, k))
                else: walk(a[k], b[k], p + k + ".")
        elif a != b: bad.append("%s %s != %s" % (p[:-1], str(a)[:12], str(b)[:12]))
    walk(J.get("digests", {}), now)
    return not bad, bad


def a6_input(log):
    """the seat_mains log INPUT line: G1 sha12, run, P1F sha12"""
    import re
    for l in Path(log).read_text().splitlines():
        m = re.match(r"INPUT G1 (\S+) sha (\w+); run (\S+); P1F host (\S+) sha (\w+)", l)
        if m: return dict(g1=m.group(1), g1_sha=m.group(2), run=m.group(3), p1f_sha=m.group(5))
    return None


def bind_a6(pairs, rec, now, lay, run):
    """C13: the A6 seat_mains JSON rows (possibly split over runs) against the recompute of the same reader on the same bytes"""
    rows, prov, bad = {}, [], []
    for js, lg in pairs:
        J = json.load(open(js)) if isinstance(js, (str, Path)) else js
        inp = a6_input(lg)
        if inp is None: bad.append("%s: no INPUT line" % lg); continue
        if inp["g1_sha"] != now["g1_3mf"][:12]: bad.append("%s: G1 sha %s != %s" % (Path(lg).parent.name, inp["g1_sha"], now["g1_3mf"][:12]))
        if inp["p1f_sha"] != now["hosts"]["p1f_fore_3mf"][:12]: bad.append("%s: P1F sha %s" % (Path(lg).parent.name, inp["p1f_sha"]))
        if Path(inp["run"]).resolve() != Path(run).resolve(): bad.append("%s: run %s" % (Path(lg).parent.name, inp["run"]))
        for k, v in J.items():
            if k in rows: bad.append("row %s twice" % k)
            rows[k] = v
        prov.append("%s G1 %s" % (Path(lg).parent.name, inp["g1_sha"]))
    if set(rows) != set(UNITS): bad.append("rows %s != %s" % (sorted(rows), list(UNITS)))
    dmax = 0.0
    for n in UNITS:
        if n not in rows or n not in rec: continue
        a, b = rows[n], rec[n]
        ds = [abs(a["seat_shift"] - b["shift_old"]),
              0.0 if (a["zc"] is None and b["old"]["zc"] is None) else (abs(a["zc"] - b["old"]["zc"]) if None not in (a["zc"], b["old"]["zc"]) else 9.9)]
        ds += [abs(a["quad"][k] - b["old"]["quad"][k]) for k in ("xm", "xp", "ym", "yp")]
        dmax = max(dmax, max(ds))
        if max(ds) > BIND_TOL: bad.append("%s row != recompute (shift %+.5f vs %+.5f, zc %s vs %s, quad %s vs %s)" % (
            n, a["seat_shift"], b["shift_old"], a["zc"], b["old"]["zc"], {k: round(v, 4) for k, v in a["quad"].items()}, {k: round(v, 4) for k, v in b["old"]["quad"].items()}))
    return not bad, bad, prov, dmax


# ===================================================================================================== selftest (toy)
def _old_first_contact(part, host, dmax):
    """seat_mains.py 51a7c7ab first_contact, verbatim semantics (for the toy comparison; the real runs use the AST-extracted one)"""
    if vol(part ^ host) > 1e-7: return 0.0
    if vol(part.translate((0, 0, dmax)) ^ host) < 1e-7: return dmax
    lo, hi = 0.0, dmax
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if vol(part.translate((0, 0, mid)) ^ host) < 1e-7 else (lo, mid)
    return lo


def _comp_at(g, pt):
    gs = list(g.geoms) if hasattr(g, "geoms") else [g]
    gs = [q for q in gs if not q.is_empty]
    if not gs: return Polygon()
    for q in gs:
        if q.buffer(1e-6).contains(pt): return q
    return max(gs, key=lambda q: q.area)


def selftest_run(a):
    CA.LOGF[0] = a.log; open(a.log, "w").close()
    info("a20_fix.py selftest sha %s; a20_seat.py %s (expected %s); toy geometry only (no candidate data)" % (sha(__file__)[:12], sha(HERE / "a20_seat.py")[:12], AS_SHA))
    ok_all = True
    # ---- C11 toy: land host (slab with a socket), leg (tread + tenon) seated at 0; a lug/lip pair crossing at -0.50..-0.46
    land = 10.0; xc, yc = 0.0, 0.0
    host = box3((-4, 4), (-4, 4), (land, land + 1.0)) - box3((-1, 1), (-1, 1), (land - 1, land + 0.8))
    leg = box3((-2, 2), (-2, 2), (land - 1.0, land)) + box3((-0.9, 0.9), (-0.9, 0.9), (land, land + 0.5))
    s_o, s_n = _old_first_contact(leg.translate((0, 0, -0.6)), host, 1.2) - 0.6, shift_swept(leg, host)
    gate("SELFTEST C11 clean seat (old == swept)", abs(s_o) < 1e-5 and abs(s_n) < 1e-5, "old %+.6f swept %+.6f (both 0)" % (s_o, s_n))
    lug = box3((2.5, 2.8), (-0.15, 0.15), (land - 0.40, land - 0.38))          # lug 0.02 thick, top land - 0.38
    lip = box3((2.35, 2.95), (-0.3, 0.3), (land - 0.90, land - 0.88))           # lip: crossed for shifts -0.52 .. -0.48
    legp, hostp = leg + lug, host + lip
    s_o, s_n = _old_first_contact(legp.translate((0, 0, -0.6)), hostp, 1.2) - 0.6, shift_swept(legp, hostp)
    info("SELFTEST C11 transient lip: old reader shift %+.4f -> G-SEAT-HEIGHT %s (the challenger's false pass reproduced)" % (s_o, "PASS" if height_ok(s_o) else "FAIL"))
    ok_all &= ctl("C-LIP-TRANSIENT[toy]", height_ok(s_n), "swept reader shift %+.4f (earliest collision; expected -0.52; |.| <= 0.025 required)" % s_n)
    ok_all &= gate("SELFTEST C11 swept == analytic", abs(s_n + 0.52) < 1e-4, "swept %+.6f vs -0.520000" % s_n)
    # the reader's plant constructor on the toy
    lug2, lip2, at = lip_plant(leg, host, land, xc, yc, 0.0)
    s_o2 = _old_first_contact((leg + lug2).translate((0, 0, -0.6)), host + lip2, 1.2) - 0.6 if lug2 is not None else None
    s_n2 = shift_swept(leg + lug2, host + lip2) if lug2 is not None else None
    info("SELFTEST C11 lip_plant at %s: old %+.4f (%s), swept %+.4f" % (at, s_o2, "PASS" if height_ok(s_o2) else "FAIL", s_n2))
    ok_all &= ctl("C-LIP-TRANSIENT[toy plant constructor]", height_ok(s_n2), "swept reader shift %+.4f (expected about -0.14)" % s_n2)
    # ---- C12 toy: seated B-like tread touching the land only on the aft/inboard quadrant; fore pad 0.018 below (separated)
    landB = LAND["B"]; xc, yc = 0.0, 0.0
    hostB = box3((-4, 4), (-4, 4), (landB, landB + 1.0)) - box3((-1, 1), (-1, 1), (landB - 1, landB + 0.8))
    ten = box3((-0.9, 0.9), (-0.9, 0.9), (landB - 0.5, landB + 0.5))
    aft_in = box3((1.2, 2.0), (-2.0, -1.2), (landB - 0.5, landB))                 # X+, Y- pad touching (BR inboard = Y-)
    fore = box3((-2.0, -1.2), (-0.4, 0.4), (landB - 0.5, landB - 0.010))          # X- pad, top 0.010 below: 0.010 air
    legB = ten + aft_in + fore
    r = resolved_patch(legB, hostB, landB, (xc, yc), _comp_at)
    info("SELFTEST C12 separated fore pad: old two-plane reader %s -> G-SOCKET-SEAT-A20 %s (the challenger's false pass reproduced)" % (
        {k: round(v, 4) for k, v in r["old"]["quad"].items()}, "PASS" if seat_ok_old(r, "BR") else "FAIL"))
    ok_all &= ctl("C-SEAT-PAD-AIR[toy]", seat_ok(r, "BR"), seat_txt(r, "BR"))
    fore_f = box3((-2.0, -1.2), (-0.4, 0.4), (landB - 0.5, landB))
    r2 = resolved_patch(ten + aft_in + fore_f, hostB, landB, (xc, yc), _comp_at)
    ok_all &= gate("P-SEAT-PAD-FLUSH[toy] (positive twin: flush fore pad, same plane)", seat_ok(r2, "BR") and abs(r2["zc"] - r["zc"]) < 1e-9, seat_txt(r2, "BR"))
    # ---- C13 toy: binding predicate
    now = dict(g1_3mf="a" * 64, g1_plate_gcode="b" * 64, layout="c" * 64, parts={"x": "d" * 64}, hosts={"p": "e" * 64}, readers={"r": "f" * 64}, recipe={"u": "0" * 64})
    tmp = Path(a.log).with_suffix(".toy.json")
    json.dump(dict(digests=now, rows={u: {} for u in UNITS}), open(tmp, "w"))
    v1 = verify_json(tmp, now)
    st = copy.deepcopy(now); st["g1_plate_gcode"] = "9" * 64
    json.dump(dict(digests=st, rows={u: {} for u in UNITS}), open(tmp, "w")); v2 = verify_json(tmp, now)
    json.dump(dict(digests=now, rows={u: {} for u in UNITS if u != "N"}), open(tmp, "w")); v3 = verify_json(tmp, now)
    tmp.unlink()
    ok_all &= gate("SELFTEST C13 verify_json on matching digests and 5 rows", v1[0], str(v1[1]))
    ok_all &= ctl("C-STALE-DIGEST[toy]", v2[0], "G1 member digest replaced: %s" % v2[1])
    ok_all &= ctl("C-ROWS-4[toy]", v3[0], "N row dropped: %s" % v3[1])
    # ---- C14 toy: print/body pair with a print-only cut
    body = box3((0, 3), (0, 3), (0, 3)); prnt = body.translate((-1.0, -2.0, 1.5))
    a_ = prnt.translate((1.0, 2.0, -1.5)); sd0 = vol(a_ - body) + vol(body - a_)
    cut = box3((1.0, 1.36), (1.0, 1.36), (2.6, 3.0))
    a_c = (prnt - cut.translate((-1.0, -2.0, 1.5))).translate((1.0, 2.0, -1.5)); sd1 = vol(a_c - body) + vol(body - a_c)
    ok_all &= gate("SELFTEST C14 identical pair", sd0 <= PAIR_TOL, "symmetric difference %.7f" % sd0)
    ok_all &= ctl("C-TRANSFER-PAIR-CUT[toy]", sd1 <= PAIR_TOL, "print-only 0.36 x 0.36 x 0.40 cut: symmetric difference %.5f mm3 (<= %.0e required)" % (sd1, PAIR_TOL))
    emit("SELFTEST %s (%.0f s)" % ("OK" if ok_all else "NOT OK", time.time() - T0))


# ===================================================================================================== pairs / cad / dep
def pairs(a):
    CA.LOGF[0] = a.log; open(a.log, "w").close()
    info("a20_fix.py pairs sha %s" % sha(__file__)[:12])
    for run in a.runs:
        ok, rows = pair_guard(run)
        gate("G-TRANSFER-A20(4) pair guard %s" % Path(run).name, ok, pair_txt(run, rows))


def cad(a):
    CA.LOGF[0] = a.log; open(a.log, "w").close()
    info("a20_fix.py cad sha %s; a20_seat.py %s; upright_a380.py %s; NEW %s REF %s; A20.8 (C11, C14)" % (
        sha(__file__)[:12], sha(HERE / "a20_seat.py")[:12], sha(HERE / "upright_a380.py")[:12], a.new, a.ref))
    ns = AS.load_reader({}); H = AS.Hosts(ns)
    for name in UNITS:
        cl, tp, (xc, yc) = AS.tenon_centre(ns, Path(a.new).resolve(), name)
        host, cr = H.host(name, xc, yc); leg = cl ^ cr
        s_o, s_n = shift_old(ns, leg, host), shift_swept(leg, host)
        gate("G-SEAT-HEIGHT[CAD] %s" % name, height_ok(s_n), "A20.8 swept earliest collision: seat shift vs the CAD table pose %+.4f (|.| <= 0.025); old bisection %+.4f (%.0f s)" % (s_n, s_o, time.time() - T0))
        if name in ("WR", "BR"):
            lug, lip, at = lip_plant(leg, host, LAND[name[0]], xc, yc, s_n)
            if lug is None:
                emit("CONTROL C-LIP-TRANSIENT[CAD] %s PASSES -> CONTROL BROKEN: no clear column found" % name); continue
            so2, sn2 = shift_old(ns, leg + lug, host + lip), shift_swept(leg + lug, host + lip)
            ctl("C-LIP-TRANSIENT[CAD] %s" % name, height_ok(sn2), "lug 0.30 x 0.30 x 0.02 on the leg + host lip 0.60 x 0.60 x 0.02 0.10 below it at the seat, column (x, y, lip z, lug z) %s: swept shift %+.4f (|.| <= 0.025 required); [old bisection %+.4f: %s]" % (
                at, sn2, so2, "PASS = the C11 false pass" if height_ok(so2) else "FAIL"))
    # ---- C14: G-TRANSFER-A20 (1) and (3) by a20_seat.transfer (unchanged) + (4) pair guard; (2) read as before from a20-cad
    ok1, t1, rows, dm = AS.transfer(a.new, a.ref)
    okn, pn = pair_guard(a.new); okr, pr = pair_guard(a.ref)
    gate("G-TRANSFER-A20(4)", okn and okr, "A20.8 per-unit print/body pair guard, print white in the body frame by (Xpin, Ys, -1.80 - e): NEW %s; REF %s" % (pair_txt(a.new, pn), pair_txt(a.ref, pr)))
    c_b, c_p, at = cut_plant(a.new, "WR")
    if c_b is None: emit("CONTROL C-TRANSFER-PAIR-CUT PASSES -> CONTROL BROKEN: no in-box site"); return
    # (1)/(3) on the planted print: a20_seat.transfer adds plants; the cut is a removal, so read relief_rules directly
    nb = json.loads((Path(a.new) / "build.json").read_text())["units"]["WR"]; off = (nb["Xpin"], nb["Ys"], -1.80 - nb["e"])
    pn_ = tm2mf(Path(a.new) / "stl/print/WR__white.stl"); pr_ = tm2mf(Path(a.ref) / "stl/print/WR__white.stl")
    rc = relief_rules((pn_ - c_p).translate(off), pr_.translate(off), "WR")
    dmc = dm - vol(c_b) * RHO
    okc, pc = pair_guard(a.new, plant={"WR": c_b})
    ctl("C-TRANSFER-PAIR-CUT", okc, "0.36 x 0.36 x 0.40 cut (%.5f mm3) inside the WR relief box at (dx, dy) %s into print/WR__white only: pair guard %s; "
        "[(1) on the planted print: add %.6f out %.6f in-box %s -> %s; (3) dmass %+.5f g -> %s: the C14 false pass without (4)]" % (
            vol(c_b), at, pair_txt(a.new, pc), rc["add"], rc["rem_out"], rc["rem_in_box"], "PASS" if rc["ok1"] and rc["ok3"] else "FAIL", dmc, "PASS" if abs(dmc) <= 0.01 else "FAIL"))
    emit("A20.8 CAD EXIT (%.0f s)" % (time.time() - T0))


def dep(a):
    CA.LOGF[0] = a.log; open(a.log, "w").close()
    import paths_gear as PG
    LAY, RUN = Path(a.lay).resolve(), Path(a.run).resolve(); G1 = LAY / "G1/G1.gcode.3mf"
    now = digests(LAY, RUN, a.args)
    info("a20_fix.py dep sha %s; G1 %s member plate_1.gcode %s; layout %s; readers %s; A20.8 (C11, C12, C13)" % (
        sha(__file__)[:12], now["g1_3mf"][:12], now["g1_plate_gcode"][:12], now["layout"][:12], {k: v[:8] for k, v in now["readers"].items()}))
    R = PG.load_stream(G1)
    build = json.loads((RUN / "build.json").read_text()); lay = json.loads((LAY / "layout.json").read_text())
    ns = AS.load_reader(dict(R=R, RUN=RUN, LAY=LAY, LU={u["unit"]: u for u in lay["units"]}, PG=PG, build=build))
    H = AS.Hosts(ns); comp_at = ns["comp_at"]
    rec, legs = {}, {}
    for name in UNITS:
        land = LAND[name[0]] if name != "N" else LAND["N"]
        cl, tp, (xc, yc) = AS.tenon_centre(ns, RUN, name)
        host, cr = H.host(name, xc, yc)
        leg, off = ns["dep_leg"](name, land - 3.0); leg = leg ^ cr
        s_o = shift_old(ns, leg, host); s_n = shift_swept(leg, host)
        seated_o = leg.translate((0, 0, s_o)); seated_n = leg.translate((0, 0, s_n))
        ro = old_patch(seated_o, host, land, (xc, yc), comp_at)        # the A6 reader's rows (C13 binding)
        rn = resolved_patch(seated_n, host, land, (xc, yc), comp_at)   # C12 on the swept seat
        rec[name] = dict(shift_old=s_o, shift=s_n, old=dict(zc=ro["zc"], patch=ro["patch"], quad=ro["quad"]),
                         zc=rn["zc"], seat_ovl=rn["seat_ovl"], patch=rn["patch"], quad=rn["quad"], pads=rn["pads"], cen=(xc, yc))
        legs[name] = (leg, host, cr, (xc, yc), tp, s_n, rn)
        info("%s deposited leg (%.0f s): swept shift %+.6f, old bisection %+.6f; resolved seat %s" % (name, time.time() - T0, s_n, s_o, seat_txt(rn, name) if name[0] != "W" else "zc %s quad %s" % (rn["zc"], {k: round(v, 4) for k, v in rn["quad"].items()})))
    # ---- C13: bind the A6 JSON rows to this recompute; refuse to gate on an unbound JSON
    pairs_ = [tuple(p.split(":")) for p in a.seat_json.split(",")]
    okb, bad, prov, dmax = bind_a6(pairs_, rec, now, LAY, RUN)
    gate("G-SEAT-BIND", okb, "A20.8 C13: A6 seat_mains rows %s bound to G1 %s / P1F %s / run %s; 5 rows; every row == the recompute of the same reader on these bytes (max |d| %.2e <= %.0e)%s" % (
        prov, now["g1_3mf"][:12], now["hosts"]["p1f_fore_3mf"][:12], RUN.name, dmax, BIND_TOL, ("; " + "; ".join(bad)) if bad else ""))
    # plants
    J0 = {}
    for js, lg in pairs_: J0.update(json.load(open(js)))
    Je = copy.deepcopy(J0)
    for n in ("WR", "WL"): Je[n]["seat_shift"] = 0.0
    for n in ("BR", "BL"): Je[n]["quad"]["xm"] = 0.002
    info("C13 edit plant evaluated the old way (rows read from the JSON): %s (the challenger's 4 FAIL -> 4 PASS)" % (
        ["%s %s" % (n, "PASS" if (height_ok(Je[n]["seat_shift"]) if n[0] == "W" else (Je[n]["zc"] is not None and abs(Je[n]["zc"] - LAND["B"]) <= 0.025 and AS.seat_a20_ok(Je[n], n))) else "FAIL") for n in ("WR", "WL", "BR", "BL")]))
    lg0 = pairs_[0][1]
    okc, badc, _, _ = bind_a6([(Je, lg0)], rec, now, LAY, RUN)
    ctl("C-STALE-JSON-EDIT", okc, "the A6 rows with W shifts 0 and B X- 0.002 (G-code untouched): %s" % "; ".join(badc)[:600])
    if a.stale_json:
        okv, badv, _, _ = bind_a6([tuple(p.split(":")) for p in a.stale_json.split(",")], rec, now, LAY, RUN)
        ctl("C-STALE-JSON-V02", okv, "the lay_v02 seat_mains JSONs against lay_v02b: %s" % "; ".join(badv)[:600])
    J4 = {k: v for k, v in J0.items() if k != "N"}
    ok4, bad4, _, _ = bind_a6([(J4, lg0)], rec, now, LAY, RUN)
    ctl("C-ROWS-4", ok4, "the A6 rows without N: %s" % "; ".join(bad4)[:400])
    # ---- C11 G-SEAT-HEIGHT[dep] x5 and C12 G-SOCKET-SEAT-A20 from the recompute (never from a JSON)
    for name in UNITS:
        r = rec[name]
        gate("G-SEAT-HEIGHT[dep] %s" % name, height_ok(r["shift"]), "A20.8 swept earliest collision on the deposited G1 leg: seat shift vs the CAD table pose %+.4f (|.| <= 0.025); old bisection %+.4f" % (r["shift"], r["shift_old"]))
    for name in ("BR", "BL"):
        gate("G-SOCKET-SEAT-A20 %s" % name, seat_ok(rec[name], name), "A20.8 resolved contact: " + seat_txt(legs[name][6], name))
    for name in ("WR", "WL"):
        info("REPORT G-SOCKET-SEAT-A20 %s (W: reported, not binding, A20.3): zc %s; resolved contact %.4f mm2, %s; pads %s" % (
            name, rec[name]["zc"], rec[name]["patch"], {k: round(v, 4) for k, v in rec[name]["quad"].items()}, rec[name]["pads"][:4]))
    # ---- controls on BR: transient lip (C11) and separated fore pad (C12)
    leg, host, cr, (xc, yc), tp, s_n, rn = legs["BR"]; land = LAND["B"]
    lug, lip, at = lip_plant(leg, host, land, xc, yc, s_n)
    if lug is None: emit("CONTROL C-LIP-TRANSIENT[dep] BR PASSES -> CONTROL BROKEN: no clear column found")
    else:
        so2, sn2 = shift_old(ns, leg + lug, host + lip), shift_swept(leg + lug, host + lip)
        ctl("C-LIP-TRANSIENT[dep] BR", height_ok(sn2), "deposited BR + lug/lip, column %s: swept shift %+.4f (|.| <= 0.025 required); [old bisection %+.4f: %s]" % (
            at, sn2, so2, "PASS = the C11 false pass" if height_ok(so2) else "FAIL"))
    seated = leg.translate((0, 0, s_n)); zc = rn["zc"]
    tb = comp_at(section(seated, land + 0.10), Point(xc, yc)).buffer(0.05)
    pad_a, at_a = pad_plant(seated, host, zc, xc, yc, tb, zc - 0.010) if zc is not None else (None, None)
    if pad_a is None: emit("CONTROL C-SEAT-PAD-AIR BR PASSES -> CONTROL BROKEN: no X- land site")
    else:
        ra = resolved_patch(seated + pad_a, host, land, (xc, yc), comp_at)
        ctl("C-SEAT-PAD-AIR BR", seat_ok(ra, "BR"), "0.20 x 0.20 pad on X- at (dx, dy) %s, top zc - 0.010 (same plane %s, same shift %+.4f): %s; [old two-plane reader: %s]" % (
            at_a, ra["zc"], s_n, seat_txt(ra, "BR"), "PASS = the C12 false pass" if seat_ok_old(ra, "BR") else "FAIL"))
        pad_f = box3(*[(b0, b1) for b0, b1 in zip(np.array(pad_a.bounding_box())[:2], np.array(pad_a.bounding_box())[3:5])], (zc - 0.05, zc))
        rf = resolved_patch(seated + pad_f, host, land, (xc, yc), comp_at)
        gate("P-SEAT-PAD-FLUSH BR (positive twin of C-SEAT-PAD-AIR: the same pad flush with the plane)", seat_ok(rf, "BR") and rf["zc"] == ra["zc"], seat_txt(rf, "BR"))
    # ---- output JSON with digests; re-verify it; stale-digest plant
    out = dict(digests=now, rows={n: {k: v for k, v in r.items()} for n, r in rec.items()})
    Path(a.out_json).write_text(json.dumps(out, indent=1, default=float))
    okv, badv = verify_json(a.out_json, digests(LAY, RUN, a.args))
    gate("G-DEP-JSON-BOUND", okv, "A20.8 C13: %s carries the G1 member, layout, part/host, reader and recipe digests and all 5 rows; re-verified against the inputs: %s" % (a.out_json, badv or "equal"))
    st = json.loads(Path(a.out_json).read_text()); st["digests"]["g1_plate_gcode"] = "0" * 64
    tmp = Path(a.out_json).with_suffix(".stale-plant.json"); tmp.write_text(json.dumps(st))
    oks, bads = verify_json(tmp, now); tmp.unlink()
    ctl("C-STALE-DIGEST", oks, "the output JSON with the G1 member digest replaced: %s" % bads)
    emit("A20.8 DEP EXIT (%.0f s)" % (time.time() - T0))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd")
    s = sp.add_parser("selftest"); s.add_argument("--log", required=True)
    p = sp.add_parser("pairs"); p.add_argument("runs", nargs="+"); p.add_argument("--log", required=True)
    c = sp.add_parser("cad"); c.add_argument("new"); c.add_argument("ref"); c.add_argument("--log", required=True)
    d = sp.add_parser("dep"); d.add_argument("lay"); d.add_argument("run"); d.add_argument("--seat-json", required=True)
    d.add_argument("--stale-json"); d.add_argument("--out-json", required=True); d.add_argument("--args"); d.add_argument("--log", required=True)
    a = ap.parse_args()
    dict(selftest=selftest_run, pairs=pairs, cad=cad, dep=dep)[a.cmd](a)
