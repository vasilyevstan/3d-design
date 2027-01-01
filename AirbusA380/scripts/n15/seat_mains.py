#!/usr/bin/env python3
"""N15 F6 / A6 sockets and seats (N15-lead-final.md F6), read with the G1 deposit of every hand (WR WL BR BL) and N.
usage: seat_mains.py LAYOUT_DIR RUN [--log F] [--units WR,WL,BR,BL,N] [--no-controls]
Tenons: the G1 deposit (LAYOUT_DIR/G1/G1.gcode.3mf roads -> course solids, all tools, paths_gear.course_solid) of each unit,
  moved to the table pose (offset = CAD body leg white - CAD print white, i.e. + (Xpin, Ys, -DROP - e); N + (NX, 0, -DROP)),
  then seated by its own first vertical contact (the deposit may stand proud or low of the CAD land).
Hosts (body frame): W = N12 Wing-R / Wing-L (P2 is byte-identical bf56fa76 to N12, so its socket is N12's) + the N15 P1F white;
  B and N = the N15 P1F white body (p1f/m-padp/fore.3mf object 1, the source of the packed P1F a691d6bc).
  Socket walls are the host meshes (CAD). The deposited socket walls are N12's: W on P2 byte-identical, B outside every N15 P1F
  edit (G-LOCAL-N / G-DRIFT), read deposited by N12 G-JOINT at 0.100-0.105 per side against the same CAD tenon.
Reader: host and leg cropped to +-8 around the tenon and Z >= land - 3.0; planes every 0.020 (offset 0.01 off the CAD land);
  vertical insertion from below the crop: the swept footprint at plane z is the union of every seated leg section at or above z.
Gates per hand:
  G-SOCKET-INSERT  intrusion 0.00000 mm2 at every plane, strict (no +-0.025 contact band), and seated 3D overlap 0;
                   approach air >= 0.020 at every plane without contact
  G-SOCKET-FIT     side fit 0.07-0.13 per side (X-, X+, Y-, Y+): median over the socket planes (land + 0.15 .. top - 0.15) of the
                   per-plane median distance from the straight tenon faces (normal within 10 deg of the axis) to the host; centred
                   follows (|X- - X+|, |Y- - Y+| <= 0.06)
  G-SOCKET-LEAD    the shoulder is the seating contact; tip gap >= 0.250; shoulder lead >= 0.025 over every other face
  G-SOCKET-KEY     the mirrored (wrong hand) and the 180 deg tenon collide >= 0.30 before the seat (N: 180 deg only)
  G-SOCKET-SEAT    contact plane on the land (|z_c - land| <= 0.025) with contact on all four sides of the tenon (no rock); area
                   reported (designed opposing contact on N and B)
Controls (WR and BR): a 0.10 spacer on the X- half of the land (SEAT fails); the socket roof lowered 0.40 (LEAD fails); the leg
  moved +0.12 in Y (INSERT and FIT fail); the KEY reader on the correct tenon (KEY fails). G-TRACK and the pivot station are
  assembly_a380.py gates with their own controls (track +0.30, pivot X 184.875)."""
import sys, re, json, zipfile, hashlib, argparse, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/Boeing747/scripts")
from common_a380 import *          # noqa: E402,F401
import common_a380 as CA           # noqa: E402
import paths_gear as PG            # noqa: E402
import shapely                     # noqa: E402
from shapely.geometry import Point, Polygon, MultiPolygon, box  # noqa: E402
from shapely.geometry.polygon import orient  # noqa: E402
from shapely import affinity        # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("layout"); ap.add_argument("run"); ap.add_argument("--log", default=None)
ap.add_argument("--units", default="WR,WL,BR,BL,N"); ap.add_argument("--no-controls", action="store_true")
A = ap.parse_args()
LAY, RUN = Path(A.layout).resolve(), Path(A.run).resolve()
if A.log:
    CA.LOGF[0] = A.log; open(A.log, "w").close()
DZ = 0.020
LAND = {"W": 17.875, "B": 10.320, "N": 19.875}          # N12 lands (G-INSERT lines; N: N15 receiver land, nose-info)
P1F3 = BUILD / "p1f/m-padp/fore.3mf"
NI = json.load(open(BUILD / "p1f/nose1-a3/nose-info.json"))
spec = json.load(open(RR / "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]
RB = np.array(spec["bed_rot_body_to_bed"]); OFF = np.array(spec["bed_offset"]); C = np.array(NI["C"])
t0 = time.time()


def l2b(q): return (np.asarray(q) + C - OFF) @ RB.T


def obj_tris(path, oid):
    z = zipfile.ZipFile(path); X = z.read("3D/Objects/object_1.model").decode()
    b = re.search(r'<object id="%d"[^>]*>(.*?)</object>' % oid, X, re.S).group(1); del X
    vt = np.array([" ".join(q) for q in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', b)])
    f = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', b), np.int64)
    return vt, f


def p1f_white():
    vt, f = obj_tris(P1F3, 1)
    uv, inv = np.unique(vt, return_inverse=True)
    P = l2b(np.array([[float(x) for x in c.split()] for c in uv]))
    return md.Manifold(md.Mesh64(vert_properties=P, tri_verts=inv[f].astype(np.uint64)))


def bx(x, y, z): return md.Manifold.cube((x[1] - x[0], y[1] - y[0], z[1] - z[0])).translate((x[0], y[0], z[0]))


def ovol(a, b): return (a ^ b).volume()


def first_contact(part, host, dmax):
    """upward travel from the part's pose to the first overlap with the host (> 1e-7 mm3); dmax if none"""
    if ovol(part, host) > 1e-7: return 0.0
    if ovol(part.translate((0, 0, dmax)), host) < 1e-7: return dmax
    lo, hi = 0.0, dmax
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if ovol(part.translate((0, 0, mid)), host) < 1e-7 else (lo, mid)
    return lo


def comp_at(g, pt):
    """component of a (multi)polygon containing pt (else the largest)"""
    gs = list(g.geoms) if hasattr(g, "geoms") else [g]
    gs = [q for q in gs if not q.is_empty]
    if not gs: return Polygon()
    for q in gs:
        if q.buffer(1e-6).contains(pt): return q
    return max(gs, key=lambda q: q.area)


# ------------------------------------------------------------------ inputs
build = json.loads((RUN / "build.json").read_text())
lay = json.loads((LAY / "layout.json").read_text())
LU = {u["unit"]: u for u in lay["units"]}
G1 = LAY / "G1/G1.gcode.3mf"
emit("INPUT G1 %s sha %s; run %s; P1F host %s sha %s; W hosts N12 %s / %s" % (G1, sha(G1)[:12], RUN, P1F3.relative_to(BUILD), sha(P1F3)[:12],
     KIT12 / "Wing-R.stl", KIT12 / "Wing-L.stl"))
R = PG.load_stream(G1)
emit("INFO G1 stream loaded: %d roads (%.0f s)" % (len(R["ztop"]), time.time() - t0))
P1W = None
if any(u[0] in "BN" for u in A.units.split(",")):
    P1W = p1f_white()
    emit("INFO P1F white host: %d tris, volume %.1f (%.0f s)" % (P1W.num_tri(), P1W.volume(), time.time() - t0))
WING = {"R": tm2mf(KIT12 / "Wing-R.stl"), "L": tm2mf(KIT12 / "Wing-L.stl")}


def kind(name): return name[0] if name != "N" else "N"


def unit_off(name):
    pw = "%s__white.stl" % name
    bw = ("%s-leg__white.stl" % name) if name != "N" else "N__white.stl"
    a = trimesh.load(RUN / "stl/print" / pw).bounds[0]; b = trimesh.load(RUN / "stl/body" / bw).bounds[0]
    return b - a


def dep_leg(name, zlo):
    u = LU[name]; T = np.asarray(u["vols"][0]["translate"], float); off = unit_off(name)
    oid = PG.obj_of(R, int(u["index"]))
    zb = np.round(R["ztop"], 4) - T[2] + off[2]
    m = R["model"] & (R["obj"] == oid) & (zb >= zlo)
    sol = {c: s.translate(tuple(-T)).translate(tuple(off)) for c, s in PG.course_solid(R, m).items() if not s.is_empty()}
    if name == "N":     # the G-INSERT-N leg set: N white + N alloy |Y| <= 1.45 (yoke, doors); no charcoal
        sol = dict(white=sol.get("white", md.Manifold()), alloy=sol.get("alloy", md.Manifold()) ^ bx((15, 35), (-1.45, 1.45), (-5, 30)))
    parts = [s for s in sol.values() if not s.is_empty()]
    leg = md.Manifold.batch_boolean(parts, md.OpType.Add) if len(parts) > 1 else parts[0]
    return leg, off


def cad_leg(name):
    p = RUN / "stl/body" / (("%s-leg__white.stl" % name) if name != "N" else "N__white.stl")
    m = tm2mf(p)
    if name == "N":     # G-INSERT-N leg set: N white + the N alloy |Y| <= 1.45 (yoke, doors)
        m = m + (tm2mf(RUN / "stl/body/N__alloy.stl") ^ bx((15, 35), (-1.45, 1.45), (-5, 30)))
    return m


# ------------------------------------------------------------------ reader
def read(leg_tab, host, land, cen, tag, key=True, mirror_ok=True):
    """leg_tab: leg in the table pose (body frame); host: cropped host. Returns the measures dict."""
    xc, yc = cen; out = dict(tag=tag)
    L0 = 0.6
    c = first_contact(leg_tab.translate((0, 0, -L0)), host, 2 * L0)
    out["seat_shift"] = c - L0
    leg = leg_tab.translate((0, 0, c - L0))       # seated
    out["seat_ovl"] = ovol(leg, host)
    zt = float(np.array(leg.bounding_box())[5])
    # ---- contact plane and patch
    ten = comp_at(section(leg, land + 0.10), Point(xc, yc))
    tb = ten.buffer(0.05)
    zc = None
    for z in np.round(np.arange(land + 0.06, land - 0.30, -0.002), 4):
        s = section(leg, z).difference(tb)
        if s.area > 1e-4: zc = float(z); break
    out["zc"] = zc
    if zc is not None:
        hs = section(host, zc + 0.012); ls = section(leg, zc - 0.012).difference(tb)
        patch = hs.intersection(ls)
        q = dict(xm=box(xc - 50, yc - 50, xc, yc + 50), xp=box(xc, yc - 50, xc + 50, yc + 50),
                 ym=box(xc - 50, yc - 50, xc + 50, yc), yp=box(xc - 50, yc, xc + 50, yc + 50))
        out["patch"] = patch.area; out["quad"] = {k: patch.intersection(b).area for k, b in q.items()}
    else:
        out["patch"] = 0.0; out["quad"] = dict(xm=0.0, xp=0.0, ym=0.0, yp=0.0)
    # ---- first contacts from the seat (tip = tenon above land + 0.02; shoulder = land - 0.30 .. land + 0.02; rest = below)
    big = 60.0
    tip = leg ^ bx((xc - 9, xc + 9), (yc - 9, yc + 9), (land + 0.02, big))
    sho = leg ^ bx((xc - 9, xc + 9), (yc - 9, yc + 9), (land - 0.30, land + 0.02))
    rest = leg ^ bx((xc - 9, xc + 9), (yc - 9, yc + 9), (-big, land - 0.30))
    out["g_tip"], out["g_sh"], out["g_rest"] = (first_contact(p, host, 1.0) for p in (tip, sho, rest))
    # ---- sweep (strict intrusion, air) on planes every DZ
    zg = np.round(np.arange(land - 3.0 + 0.01, max(zt, land) + 0.60, DZ), 4)
    # perf fix (builder 19:5x, conductor 19:45; same measure): the swept footprint fp(z) = union of every leg section at or
    # above z is no longer built by a cumulative union (it grew to ~4.7 M vertices with GEOS snapping retries on the deposited
    # WR leg). Same quantities from the section list: fp(z) & hs = union of (section & hs) over the sections that intersect hs;
    # dist(fp(z), hs) = min over the sections of dist(section, hs) (distance to a union = min of the distances).
    secs = []; wi, wa, wia, waa = 0.0, 9.9, None, None
    for z in zg[::-1]:
        ls = section(leg, z)
        if not ls.is_empty: secs.append(ls)
        if not secs: continue
        hs = section(host, z)
        if hs.is_empty: continue
        arr = np.array(secs, dtype=object)
        shapely.prepare(hs); hit = shapely.intersects(hs, arr); shapely.destroy_prepared(hs)
        clip = shapely.union_all(shapely.intersection(arr[hit], hs)) if hit.any() else Polygon()
        ia = clip.area
        if ia > wi: wi, wia = ia, "Z %.2f %s" % (z, np.round(clip.bounds, 3).tolist())
        d = float(shapely.distance(arr, hs).min()) if ia < 1e-9 else 0.0
        if d < wa: wa, waa = d, "Z %.2f" % z
    out.update(intr=wi, intr_at=wia, air=wa, air_at=waa)
    # ---- side fit
    sides = dict(xm=[], xp=[], ym=[], yp=[]); dirs = dict(xm=(-1, 0), xp=(1, 0), ym=(0, -1), yp=(0, 1))
    zf = np.round(np.arange(land + 0.15, min(zt, land + 9) - 0.15, DZ), 4)
    for z in zf:
        T_ = comp_at(section(leg, z), Point(xc, yc))
        if T_.is_empty: continue
        H_ = section(host, z).intersection(T_.buffer(1.0))
        if H_.is_empty: continue
        T_ = orient(T_, 1.0)
        ring = np.asarray(shapely.segmentize(T_.exterior, 0.02).coords)[:-1]
        n = len(ring)
        if n < 20: continue
        tng = np.roll(ring, -3, 0) - np.roll(ring, 3, 0); tng /= np.linalg.norm(tng, axis=1)[:, None] + 1e-12
        nrm = np.stack([tng[:, 1], -tng[:, 0]], 1)
        pts = shapely.points(ring)
        dist = shapely.distance(H_, pts)
        for k, dv in dirs.items():
            sel = nrm @ np.asarray(dv, float) > np.cos(np.radians(10))
            if sel.sum() >= 5: sides[k].append(float(np.median(dist[sel])))
    out["fit"] = {k: (float(np.median(v)), float(np.min(v)), float(np.max(v)), len(v)) if v else None for k, v in sides.items()}
    # ---- key: wrong hand (mirror about y = yc) and 180 deg about (xc, yc); tenon above land + 0.02
    if key:
        ten3 = tip
        Lk = (zt - land) + 0.30
        def early(p): return Lk - first_contact(p.translate((0, 0, -Lk)), host, Lk)
        def pen(p):
            best = 0.0
            for z in np.round(np.arange(land + 0.30, zt - 0.10, 0.10), 4):
                t_ = section(p, z); h_ = section(host, z)
                if t_.is_empty or h_.is_empty: continue
                ring = np.vstack([np.asarray(shapely.segmentize(g.exterior, 0.02).coords) for g in (t_.geoms if hasattr(t_, "geoms") else [t_])])
                P_ = shapely.points(ring); shapely.prepare(h_); ins = shapely.contains(h_, P_); shapely.destroy_prepared(h_)  # perf: prepared, same predicate
                if ins.any(): best = max(best, float(shapely.distance(h_.boundary, P_[ins]).max()))
            return best
        mir = ten3.translate((0, -yc, 0)).mirror((0, 1, 0)).translate((0, yc, 0))
        r180 = ten3.translate((-xc, -yc, 0)).rotate((0, 0, 180)).translate((xc, yc, 0))
        out["key_mirror"] = (early(mir), pen(mir)) if mirror_ok else None
        out["key_180"] = (early(r180), pen(r180))
        out["key_correct"] = (early(ten3), pen(ten3))
    return out


def insert_ok(r): return r["intr"] < 1e-6 and r["seat_ovl"] < 1e-6 and r["air"] >= 0.020
def fit_ok(r): return all(r["fit"][k] is not None and 0.07 <= r["fit"][k][0] <= 0.13 for k in ("xm", "xp", "ym", "yp"))
def lead_ok(r): return r["g_sh"] < 1e-3 and r["g_tip"] >= 0.250 and min(r["g_tip"], r["g_rest"]) >= 0.025
def seat_ok(r, land): return r["zc"] is not None and abs(r["zc"] - land) <= 0.025 and r["seat_ovl"] < 1e-6 and all(v > 1e-3 for v in r["quad"].values())
def key_ok(r, which=("key_mirror", "key_180")): return all(r[w] is None or r[w][0] >= 0.30 for w in which)


def t_insert(r): return ("swept from below the crop, planes every %.3f: max intrusion %.5f mm2 (%s); min approach air %.3f (%s, >= 0.020); seated overlap %.6f mm3; seat shift vs CAD table pose %+.3f"
                         % (DZ, r["intr"], r["intr_at"], r["air"], r["air_at"], r["seat_ovl"], r["seat_shift"]))
def t_fit(r): return "per side median (min..max, planes): " + ", ".join("%s %s" % (k, ("%.3f (%.3f..%.3f, %d)" % r["fit"][k]) if r["fit"][k] else "none") for k in ("xm", "xp", "ym", "yp")) + " (0.07-0.13)"
def t_lead(r): return "first vertical contact from the seat: shoulder %.4f (the seating face = 0), tenon tip %.3f (>= 0.250), other faces %.3f; lead %.3f (>= 0.025)" % (r["g_sh"], r["g_tip"], r["g_rest"], min(r["g_tip"], r["g_rest"]))
def t_seat(r, land): return "contact plane z %s vs land %.3f (|d| <= 0.025); contact patch %.3f mm2, by side X- %.3f X+ %.3f Y- %.3f Y+ %.3f (all > 0: no rock)" % (("%.3f" % r["zc"]) if r["zc"] is not None else "none", land, r["patch"], r["quad"]["xm"], r["quad"]["xp"], r["quad"]["ym"], r["quad"]["yp"])
def t_key(r): return "collision before the seat (plan penetration): wrong hand %s, 180 deg %.3f (%.3f), correct tenon %.3f (%.3f) (>= 0.30)" % (("%.3f (%.3f)" % r["key_mirror"]) if r["key_mirror"] else "n/a (N)", *r["key_180"], *r["key_correct"])


units = A.units.split(",")
RES = {}
for name in units:
    k = kind(name); land = LAND[k]
    cl = cad_leg(name)
    ten = section(cl, land + 1.0)
    gs = list(ten.geoms) if hasattr(ten, "geoms") else [ten]
    if name == "N": tc = Point(24.85, 0.0)
    else:
        b = build["units"][name]; xs = float(b["Xpin"]) + float(b["us"]); ys = float(b["Ys"]); tc = Point(xs, ys)
    tpoly = min(gs, key=lambda g: g.distance(tc))
    xc, yc = (tpoly.bounds[0] + tpoly.bounds[2]) / 2, (tpoly.bounds[1] + tpoly.bounds[3]) / 2
    crop = bx((xc - 8, xc + 8), (yc - 8, yc + 8), (land - 3.0, land + 9.0))
    host = WING[name[1]] ^ crop if k == "W" else P1W ^ crop
    if k == "W" and P1W is not None: host = host + (P1W ^ crop)
    # socket roof over the tenon centre
    roof = None
    for z in np.round(np.arange(land + 0.5, land + 8.0, 0.005), 4):
        if section(host, z).buffer(1e-6).contains(Point(xc, yc)): roof = float(z); break
    leg, off = dep_leg(name, land - 3.0)
    leg = leg ^ crop
    info("%s tenon centre (%.3f, %.3f), CAD tenon %.3f x %.3f at Z %.2f; land %.3f; socket roof over the centre %s; host crop %d tris; deposit offset %s; deposit %d tris, top Z %.3f (%.0f s)"
         % (name, xc, yc, tpoly.bounds[2] - tpoly.bounds[0], tpoly.bounds[3] - tpoly.bounds[1], land + 1.0, land, roof, host.num_tri(), np.round(off, 4).tolist(), leg.num_tri(), np.array(leg.bounding_box())[5], time.time() - t0))
    rc = read(cl ^ crop, host, land, (xc, yc), name + " CAD", key=True, mirror_ok=(name != "N"))
    info("%s CAD (N15 run_a3 body leg, same reader): seat shift %+.4f; %s; %s; %s; %s" % (name, rc["seat_shift"], t_fit(rc), t_lead(rc), t_seat(rc, land), t_key(rc)))
    r = read(leg, host, land, (xc, yc), name, key=True, mirror_ok=(name != "N"))
    RES[name] = r
    gate("G-SOCKET-INSERT %s" % name, insert_ok(r), t_insert(r))
    gate("G-SOCKET-FIT %s" % name, fit_ok(r), t_fit(r))
    gate("G-SOCKET-LEAD %s" % name, lead_ok(r), t_lead(r))
    gate("G-SOCKET-KEY %s" % name, key_ok(r), t_key(r))
    gate("G-SOCKET-SEAT %s" % name, seat_ok(r, land), t_seat(r, land))
    info("%s done (%.0f s)" % (name, time.time() - t0))
    if A.no_controls or name not in ("WR", "BR"): continue
    # ---------------- controls
    sp_ring = section(host, land + 0.012).buffer(0.0)
    hole = tpoly.buffer(0.08, join_style=2)
    spacer = (bx((xc - 6, xc), (yc - 6, yc + 6), (land - 0.10, land + 0.001)) - prism_xy(hole, land - 0.2, land + 0.2))
    rs = read(leg, host + spacer, land, (xc, yc), name + " spacer", key=False)
    ctl("G-SOCKET-SEAT %s 0.10 spacer on the X- half of the land" % name, seat_ok(rs, land), t_seat(rs, land) + "; " + t_lead(rs))
    if roof is not None:
        rf = prism_xy(tpoly.buffer(0.30, join_style=2), roof - 0.40, roof + 0.01)
        rr_ = read(leg, host + rf, land, (xc, yc), name + " roof", key=False)
        ctl("G-SOCKET-LEAD %s socket roof lowered 0.40 (tip first)" % name, lead_ok(rr_), t_lead(rr_))
    ry = read(leg.translate((0, 0.12, 0)), host, land, (xc, yc), name + " y012", key=False)
    ctl("G-SOCKET-INSERT %s leg moved +0.12 in Y" % name, insert_ok(ry), t_insert(ry))
    ctl("G-SOCKET-FIT %s leg moved +0.12 in Y" % name, fit_ok(ry), t_fit(ry))
    ctl("G-SOCKET-KEY %s the KEY reader on the correct tenon" % name, r["key_correct"][0] >= 0.30, "correct tenon collides %.3f before the seat (plan penetration %.3f) (>= 0.30 required of a wrong tenon)" % r["key_correct"])
    info("%s controls done (%.0f s)" % (name, time.time() - t0))

json.dump(RES, open((Path(A.log).parent if A.log else Path(".")) / "seat-mains.json", "w"), indent=1, default=str)
emit("SEAT-MAINS EXIT (%.0f s)" % (time.time() - t0))
