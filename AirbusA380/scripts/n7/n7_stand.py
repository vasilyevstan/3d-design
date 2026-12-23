"""N7 R1: P6 stand head re-posed to 8.00 deg nose-up (binding ruling N7 section R1; G-STAND gear-independent rows).

D8 = D15 followed by a -7.00 deg rotation about +Y through the socket-shoulder centre c = centroid of the P1 socket
section at the shoulder plane z = 29.60 K in the old (D15) display frame. The P1 socket is a prism along the old
display Z, so this centroid equals that of socket.slice(34 K) named in the ruling (checked below).
Carried rigidly with the aircraft (Q = the -7 deg rotation): the peg, its key (offset -0.174, flats 0.38/0.40), the
N5 forward-face / lip relief re-tunes and the shoulder-to-roof stop (peg top = roof - 0.40).
Unchanged: base and neck below world z 27.00 (roof-stand-05 x K). Between z 27.00 and the rotated shoulder plane: a
ruled loft from the old neck section at z 27.00 to the rotated shoulder section (the N6 neck section at the shoulder
plane, carried by Q). One body, white, 0 colour changes.

The shipped P6 code is n5_stand.py (the ruling names c3_stand.py); its helpers are imported read-only from
R/n6/src/scripts. P6 is re-made as n5_c01.py made s9: Stand-1.stl + the s9 N-doors-1.stl (doors-t2, offset
[32.17931, 128.0, -8.0]) with the s9 object settings, sliced once.

usage: [N7_STAND_PITCH=5] [N7_GEAR_UNITS=DIR] n7_stand.py OUT [GEAR_GRAMS [ALT1,ALT2,..]]
       N7_STAND_PITCH=5 n7_stand.py --a9-sweep RUN OUT (A9 5.6: G-STAND airframe static/sweep + hull-bound guard + controls on RUN/stand.npz)
       N7_STAND_PITCH=5 n7_stand.py --a5-peg RUN OUT   (G-STAND PEG re-run on an existing deposited run, no re-slice: A4 section 2
                                                        rows with the A5 section 9 K1/K2 criterion; --a4-peg is an alias; writes OUT/peg-a5.*)
  (GEAR_GRAMS = hook for the N7 units; default N6 P4 3.23 + P5 0.37 g; ALT = tip gear-mass sensitivity)
  A2: N7_STAND_PITCH=5 -> D5 = D15 then -10.00 deg about +Y through the same centre (= D8 then -3.00 deg); A2 shoulder rule
  (rotated shoulder lowest z >= 27.00 + 1.00) and the ruled kept fallback (loft start z 24.00) are applied here.
"""
import sys, os, io, json, math, zipfile, hashlib, shutil, re, time
from pathlib import Path
import numpy as np

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
SRC6 = R/"n6/src/scripts"
sys.path[:0] = [str(SRC6)]
import manifold3d as md, shapely as sh
from scipy.spatial import ConvexHull, cKDTree
import n5_stand as S
from c3_detail import arr, box, union, align
from c3_audit import topo, weld
from c3_interfaces import sweep
from coupon_paths import parse_gcode
from stand_seated import T

K = S.K
S7, S9 = R/"n5/stand/s7", R/"n5/stand/s9"
P1 = R/"n5/kit/k13/post-p1"
BODY, GEAR = R/"n5/body/fb14", R/"n5/gear/g9s"
AIR = GEAR/"air"
GEAR_PARTS = sorted((GEAR/"parts").glob("*.npz"))               # hook: n7_stand_gear.py swaps in the N7 stand units
if os.environ.get("N7_GEAR_UNITS"):                             # A2: N7 stand units (x K body frame) for the tip mass model
    GEAR_PARTS = sorted(Path(os.environ["N7_GEAR_UNITS"]).glob(os.environ.get("N7_GEAR_GLOB", "*-stand.npz")))
# A2: N7_STAND_PITCH=5 builds D5 = D15 then -10.00 deg about +Y through the shoulder centre; default 8 reproduces D8 (R1)
PITCH, PTOL = float(os.environ.get("N7_STAND_PITCH", "8.0")), 0.05
DTH = PITCH-15.0
TAG = "D%g" % PITCH
Z0 = Z0_RULED = 27.0
Z0_FALLBACK = 24.0                                              # A2: loft start if the 90 % kept rule fails at z 27.00
SHOULDER_RISE = 1.00                                            # A2: rotated shoulder lowest z >= 27.00 + 1.00
CGS = (133.42, 140.52)
N6_GRAMS = dict(body=230.73, surfaces=43.76, engines=83.95)     # N6 G13 sliced P1 / P2 / P3
N6_GEAR_G = 3.23+0.37                                           # N6 P4 (both bogie sets + N wheels) + P5 legs
SEAT = 1.0          # designed shoulder-to-belly seat zone below the shoulder plane (head frame), rigid from N6
STATIC, SWEEP = .50, .15
FUS_ROI = box(np.r_[65, -14, 0]*K, np.r_[125, 14, 21]*K)        # n5/c3 host ROI (old frame) x K, aircraft frame
log, FAILS = [], []


def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)


def gate(name, ok, text):
    say("GATE %s %s -> %s" % (name, text, "PASS" if ok else "FAIL"))
    if not ok:
        FAILS.append(name)
    return ok


def control(name, failed, text):
    say("CONTROL %s %s -> %s" % (name, text, "NEGATIVE CONTROL OK" if failed else "CONTROL MISSED"))
    if not failed:
        FAILS.append("control "+name)
    return failed


def sha(b):
    return hashlib.sha256(b).hexdigest()


def progress(msg):
    with open(R/"n7/r1/progress.log", "a") as h:
        h.write("p6 %s %s %s\n" % (time.strftime("%H:%M"), TAG, msg))


def pitch(M):
    f = np.asarray(M)[:3, :3]@np.r_[-1., 0, 0]
    return math.degrees(math.asin(f[2]/np.linalg.norm(f)))


def rot_y(deg, c):
    t = math.radians(deg)
    Ry = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
    Q = np.eye(4); Q[:3, :3] = Ry; Q[:3, 3] = np.asarray(c)-Ry@np.asarray(c)
    return Q


# ---------------------------------------------------------------- ruled loft
def ccw_ring(cs):
    ps = cs.to_polygons()
    if len(ps) != 1:
        raise ValueError(("section polygons", len(ps)))
    p = sh.geometry.polygon.orient(sh.Polygon(ps[0]), 1.0)
    return np.asarray(p.exterior.coords)[:-1], p


def start_on_ray(pts, c):
    n = len(pts); best = None
    for i in range(n):
        a, b = pts[i], pts[(i+1) % n]
        if (a[1]-c[1])*(b[1]-c[1]) <= 0 and a[1] != b[1]:
            t = (c[1]-a[1])/(b[1]-a[1]); x = a[0]+t*(b[0]-a[0])
            if x > c[0] and (best is None or x > best[0]):
                best = (x, i)
    x, i = best
    out = np.vstack([[x, c[1]], pts[i+1:], pts[:i+1]])
    out = out[np.r_[True, np.linalg.norm(np.diff(out, axis=0), axis=1) > 1e-9]]
    if np.linalg.norm(out[-1]-out[0]) < 1e-9:
        out = out[:-1]
    return out


def arcparam(pts):
    cl = np.vstack([pts, pts[:1]]); seg = np.linalg.norm(np.diff(cl, axis=0), axis=1)
    return np.r_[0, np.cumsum(seg)]/seg.sum(), cl


def resample(pts, u):
    cum, cl = arcparam(pts)
    return np.c_[np.interp(u, cum, cl[:, 0]), np.interp(u, cum, cl[:, 1])]


def loft(secA, zA, secB, zB, Q, base=None):
    """Ruled loft: secA at world z zA -> secB (old shoulder plane z zB) carried by Q, stitched into `base` (the stand
    trimmed at zA): the base's own top-cap boundary vertices are ring A (no new points on the seam), ring B is the
    shoulder section's own vertices; the two rings are zipped by arc length from the +X ray through each centroid."""
    v, f = arr(base); onp = np.abs(v[:, 2]-zA) < 1e-9; cap = onp[f].all(1)
    de = {(int(a), int(b)) for t in f[cap] for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
    nxt = {a: b for a, b in de if (b, a) not in de}
    s0 = next(iter(nxt)); ring = [s0]
    while nxt[ring[-1]] != s0:
        ring.append(nxt[ring[-1]])
    if len(ring) != len(nxt):
        raise ValueError(("seam loops", len(ring), len(nxt)))
    pa = sh.Polygon(v[ring, :2])
    if not sh.LinearRing(v[ring, :2]).is_ccw:
        raise ValueError("seam ring not CCW")
    ca2 = np.asarray(pa.centroid.coords[0])
    ang = np.abs(np.arctan2(v[ring, 1]-ca2[1], v[ring, 0]-ca2[0])); k0 = int(ang.argmin()); ring = ring[k0:]+ring[:k0]
    B, pb = ccw_ring(secB); cb2 = np.asarray(pb.centroid.coords[0]); B = start_on_vertex(B, cb2)
    d = B-cb2; cr = d[:, 0]*np.roll(d[:, 1], -1)-d[:, 1]*np.roll(d[:, 0], -1)
    if cr.min() <= 0:
        raise ValueError("shoulder section not star-shaped about its centroid")
    A2 = v[ring, :2]; n = len(ring)
    tA = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([A2, A2[:1]]), axis=0), axis=1))]; tA /= tA[-1]
    tB0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([B, B[:1]]), axis=0), axis=1))]; tB0 /= tB0[-1]
    # ring B (free top cap, not a seam) also gets ring A's arc-length stations, so every ruling is a true A->B line
    tB = np.unique(np.r_[tB0[:-1], tA[:-1]]); tB = tB[np.r_[True, np.diff(tB) > 1e-6]]
    Bc = np.vstack([B, B[:1]]); B = np.c_[np.interp(tB, tB0, Bc[:, 0]), np.interp(tB, tB0, Bc[:, 1])]; m = len(B)
    tB = np.r_[tB, 1.]
    b3 = (np.c_[B, np.full(m, zB), np.ones(m)]@Q.T)[:, :3]; cb = (Q@np.r_[cb2, zB, 1])[:3]
    iB = len(v); iCb = iB+m; V = np.vstack([v, b3, cb]); F = [t for t in f[~cap]]
    i = j = 0
    while i < n or j < m:
        if j == m or (i < n and tA[i+1] <= tB[j+1]):
            F.append((ring[i], ring[(i+1) % n], iB+j % m)); i += 1
        else:
            F.append((ring[i % n], iB+(j+1) % m, iB+j)); j += 1
    F += [(iCb, iB+q, iB+(q+1) % m) for q in range(m)]
    mm_ = md.Manifold(md.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(np.array(F), "u8")))
    if mm_.status() != md.Error.NoError or mm_.volume() <= 0:
        raise ValueError(("loft", mm_.status(), mm_.volume()))
    return mm_, dict(n=n+m, A_area=pa.area, B_area=pb.area, ring_A=n, ring_B=m)


def start_on_vertex(P, c):
    k = int(np.abs(np.arctan2(P[:, 1]-c[1], P[:, 0]-c[0])).argmin())
    return np.vstack([P[k:], P[:k]])


def loft_resampled(secA, zA, secB, zB, Q):
    """run1 loft (superseded: its resampled seam ring left f32 slivers in the union)."""
    A, pa = ccw_ring(secA); B, pb = ccw_ring(secB)
    ca2, cb2 = np.asarray(pa.centroid.coords[0]), np.asarray(pb.centroid.coords[0])
    A = start_on_ray(A, ca2); B = start_on_ray(B, cb2)
    u = np.unique(np.r_[arcparam(A)[0][:-1], arcparam(B)[0][:-1], np.linspace(0, 1, 361)[:-1]])
    u = u[np.r_[True, np.diff(u) > 1e-7]]
    a2, b2 = resample(A, u), resample(B, u)
    for P, c in ((a2, ca2), (b2, cb2)):     # fan caps need star-shaped sections about the centroid
        d = P-c; cr = d[:, 0]*np.roll(d[:, 1], -1)-d[:, 1]*np.roll(d[:, 0], -1)
        if cr.min() <= 0:
            raise ValueError("section not star-shaped about its centroid")
    n = len(u)
    a3 = np.c_[a2, np.full(n, zA)]
    b3 = (np.c_[b2, np.full(n, zB), np.ones(n)]@Q.T)[:, :3]
    ca = np.r_[ca2, zA]; cb = (Q@np.r_[cb2, zB, 1])[:3]
    V = np.vstack([a3, b3, ca, cb]); iA, iB, iCa, iCb = 0, n, 2*n, 2*n+1
    F = []
    for i in range(n):
        j = (i+1) % n
        F += [(iA+i, iA+j, iB+j), (iA+i, iB+j, iB+i), (iCa, iA+j, iA+i), (iCb, iB+i, iB+j)]
    m = md.Manifold(md.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(np.array(F), "u8")))
    if m.status() != md.Error.NoError or m.volume() <= 0:
        raise ValueError(("loft", m.status(), m.volume()))
    return m, dict(n=n, A_area=pa.area, B_area=pb.area)


# ---------------------------------------------------------------- geometry
def build(g=None, dth=None, z0=None, quiet=False):
    g = g or S.build_geometry(BODY, GEAR)
    dth = DTH if dth is None else dth; z0 = Z0 if z0 is None else z0
    D, Dn = g["D"], g["Dn"]
    sec = sh.Polygon(g["socket"].slice(g["shoulder"]).to_polygons()[0])
    s34 = sh.Polygon(g["socket"].slice(34.*K).to_polygons()[0])
    c = np.r_[sec.centroid.x, sec.centroid.y, g["shoulder"]]
    cands = {s: rot_y(s*abs(dth), c) for s in (1, -1)}
    sgn = min(cands, key=lambda s: abs(pitch(cands[s]@Dn)-(15.0+dth)))
    Q = cands[sgn]; D8 = Q@Dn
    base = g["original"].trim_by_plane((0, 0, -1), -z0)
    lf, linfo = loft(g["original"].slice(z0), z0, g["original"].slice(g["shoulder"]), g["shoulder"], Q, base=base)
    head = align(g["peg"], Q)
    st8 = union([lf, head]).simplify(.000025)
    if not quiet:
        say("%s pivot (socket-shoulder centre, old display frame) %s; socket.slice(34K) centroid %s (prism: same XY); "
            "rotation %+.2f deg about +Y; loft %d rulings, A %.3f mm2 at z %.2f -> rotated shoulder %.3f mm2"
            % ("D%g" % (15.0+dth), np.round(c, 5).tolist(), np.round(s34.centroid.coords[0], 5).tolist(), sgn*abs(dth), linfo["n"], linfo["A_area"], z0, linfo["B_area"]))
    return g, dict(c=c, Q=Q, D8=D8, sign=sgn, base=base, loft=lf, head=head, stand=st8, loft_info=linfo, z0=z0)


def shoulder_low(g, Q):
    """world z of the rotated shoulder section (the N6 neck section at the shoulder plane carried by Q): min, max"""
    p = np.asarray(g["original"].slice(g["shoulder"]).to_polygons()[0])
    z = (np.c_[p, np.full(len(p), g["shoulder"]), np.ones(len(p))]@Q.T)[:, 2]
    return float(z.min()), float(z.max())


def kept_scan(st8, st6, zbmin, z0):
    zs = np.r_[np.arange(.05, z0, .5), np.arange(z0, zbmin-.02, .05)]
    r = np.array([st8.slice(z).area()/st6.slice(z).area() for z in zs])
    return float(r.min()), float(zs[int(r.argmin())])


def head_part(st, Q, shoulder, below=0.):
    """stand at or below the (rotated) shoulder plane minus `below` (head frame z <= shoulder - below), world frame."""
    h = align(st, np.linalg.inv(Q)).trim_by_plane((0, 0, -1), -(shoulder-below))
    return align(h, Q)


def solid_checks(st8, st6):
    ok = st8.status() == md.Error.NoError and len(st8.decompose()) == 1
    v, f = arr(st8); bad = []
    for row in (topo(v.astype("f4"), f), topo(*weld(v.astype("f4"), f))):
        bad += [k for k in ("open", "three", "four", "higher", "duplicates", "zero", "bowties", "crossings") if row[k]]
    gate("G-STAND one body", ok and not bad, "status %s, bodies %d, topology flags %s, volume %.2f mm3 (N6 %.2f)"
         % (st8.status(), len(st8.decompose()), bad or "none", st8.volume(), st6.volume()))
    a = st8.trim_by_plane((0, 0, -1), -(Z0-.01)); b = st6.trim_by_plane((0, 0, -1), -(Z0-.01))
    xor = (a-b).volume()+(b-a).volume()
    gate("G-STAND base+neck below z %.2f unchanged" % Z0, xor < 1e-6, "symmetric difference %.2e mm3 (vol %.4f vs N6 %.4f)" % (xor, a.volume(), b.volume()))


def kept_rule(st8, st6, zbmin, shoulder):
    zs = np.r_[np.arange(.05, Z0, .5), np.arange(Z0, zbmin-.02, .05)]
    r = np.array([st8.slice(z).area()/st6.slice(z).area() for z in zs]); i = int(r.argmin())
    ok = gate("G-STAND neck kept", r.min() >= .90, "min neck section %.4f of N6 at z %.2f over z 0.05..%.2f (%d sections; >= 0.90)"
              % (r.min(), zs[i], zs[-1], len(zs)))
    band = np.arange(zbmin, shoulder-.13, .05)
    rb = [st8.slice(z).area()/st6.slice(z).area() for z in band]
    say("INFO shoulder transition band z %.2f..%.2f (rotated shoulder plane crosses; sections include the peg): ratio %.3f..%.3f"
        % (zbmin, shoulder, min(rb) if rb else -1, max(rb) if rb else -1))
    # control: the D8 neck with 0.50 of its width cut away over +-0.30 about the mid-loft z must fail the same scan
    zc = float(zs[np.abs(zs-(Z0+zbmin)/2).argmin()]); x0, y0, x1, y1 = (float(q) for q in st8.slice(zc).bounds())
    cutter = md.Manifold.cube((x1-x0+10., .50*(y1-y0)+5., .60)).translate((x0-5., y1-.50*(y1-y0), zc-.30))
    cut = st8-cutter
    rc = np.array([cut.slice(float(z)).area()/st6.slice(float(z)).area() for z in zs])
    control("G-STAND neck kept (0.50 of the neck width cut at z %.2f, %.2f mm3 removed)" % (zc, st8.volume()-cut.volume()), rc.min() < .90,
            "min ratio %.4f at z %.2f" % (rc.min(), zs[int(rc.argmin())]))
    return dict(min=float(r.min()), z=float(zs[i]), n=len(zs), band=[float(min(rb)), float(max(rb))] if rb else None, control=float(rc.min()))


# ---------------------------------------------------------------- airframe clearance
def sweep_gap(m, h, d, cap=.6):
    """Exact minimum clearance of m swept along d to h (capped): the swept volume is m, m+d and the prisms of m's faces
    facing d; branch and bound on convex hulls of face groups (a hull bounds its members) down to single faces, whose
    prism is exactly the triangle's hull with its translate. c3_interfaces.sweep reports only a hull lower bound."""
    d = np.asarray(d, float); v, f = arr(m); t = v[f]; n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    bb = np.asarray(h.bounding_box()); b0, b1 = bb[:3], bb[3:]
    t = t[(n@d > 1e-12) & ((np.maximum(t, t+d).max(1)+cap) >= b0).all(1) & ((np.minimum(t, t+d).min(1)-cap) <= b1).all(1)]
    best = min(m.min_gap(h, cap), m.translate(tuple(d)).min_gap(h, cap)); where = None; stack = [t]; nodes = 0
    while stack:
        ts = stack.pop(); nodes += 1
        if not len(ts):
            continue
        pts = ts.reshape(-1, 3); p = md.Manifold.hull_points(np.vstack([pts, pts+d]))
        if p.is_empty():
            if len(ts) == 1:
                continue
            g_ = -1.
        else:
            g_ = p.min_gap(h, cap)
        if g_ >= best:
            continue
        if len(ts) == 1:
            best, where = g_, ts[0].mean(0); continue
        a = ts.mean(1); j = a[:, np.ptp(a, axis=0).argmax()].argsort(); k = len(j)//2
        stack += [ts[j[:k]], ts[j[k:]]]
    return best, where, nodes


def airframe(st, Q, D, shoulder, label, controls=False):
    axis = Q[:3, :3]@np.r_[0, 0, 1.]; d = -18*K*axis
    neck = head_part(st, Q, shoulder); neck_ns = head_part(st, Q, shoulder, SEAT)
    b = np.asarray(st.bounding_box()); lo = np.minimum(b[:3], b[:3]+d)-3; hi = np.maximum(b[3:], b[3:]+d)+3
    roi = box(lo, hi); rows = {}; meshes = {}
    for p in sorted(AIR.glob("*.npz")):
        m0 = S.load(p)
        fus = p.stem.startswith("Fuselage")
        m = align(m0 ^ FUS_ROI, D) if fus else align(m0, D) ^ roi
        if m.is_empty():
            continue
        meshes[p.stem] = m
        nk = neck_ns if fus else neck
        gs = nk.min_gap(m, 3.)
        tr = sweep(st, m, d)
        sw = max(tr[k] for k in ("full_swept_intersection_mm3", "max_seated_mm3", "end_mm3"))
        mg, wh, _ = sweep_gap(st, m, d)
        wz = None if wh is None else float((np.linalg.inv(Q)@np.r_[wh, 1])[2]-shoulder)
        rows[p.stem] = dict(static=gs, sweep_min=mg, sweep_hull_bound=tr["min_clearance_lower_capped_at_060"], sweep_at_head_dz=wz,
                            swept_mm3=sw, **({"seat_zone_gap": neck.min_gap(m, 3.)} if fus else {}))
    ws = min(rows.items(), key=lambda kv: kv[1]["static"]); ww = min(rows.items(), key=lambda kv: kv[1]["sweep_min"])
    seat = min(r["seat_zone_gap"] for r in rows.values() if "seat_zone_gap" in r)
    swept = max(r["swept_mm3"] for r in rows.values())
    res = dict(rows=rows, worst_static=(ws[0], ws[1]["static"]), worst_sweep=(ww[0], ww[1]["sweep_min"]), swept=swept, seat=seat, axis=axis.tolist())
    text = ("%s: airframe to neck/base static worst %s %.3f (>= %.2f; fuselage seat zone %.1f below the shoulder excluded: %.3f), "
            "insertion sweep along the socket axis %s worst %s %.3f at %s (head frame; c3_interfaces hull bound %.3f) (>= %.2f), swept %.2e mm3, %d parts in ROI"
            % (label, ws[0], ws[1]["static"], STATIC, SEAT, seat, np.round(axis, 5).tolist(), ww[0], ww[1]["sweep_min"],
               "the seated end (static)" if ww[1]["sweep_at_head_dz"] is None else "%+.2f mm from the shoulder plane" % ww[1]["sweep_at_head_dz"], ww[1]["sweep_hull_bound"], SWEEP, swept, len(rows)))
    # A9 5.6 (C01): no method change; the c3_interfaces hull lower bound of the worst-sweep part is a redundant guard (>= SWEEP)
    hb = ww[1]["sweep_hull_bound"]; hbmin = min(r["sweep_hull_bound"] for r in rows.values())
    ok = ws[1]["static"] >= STATIC and ww[1]["sweep_min"] >= SWEEP and swept <= 1e-7 and hb >= SWEEP
    text += "; redundant guard: hull bound %.4f (>= %.2f) on %s (INFO min hull bound over parts %.4f)" % (hb, SWEEP, ww[0], hbmin)
    res.update(hull_guard=dict(part=ww[0], hull_bound=hb, min_over_parts=hbmin, ok=hb >= SWEEP))
    if not controls:
        say("BASELINE " + text)
        return ok, res
    lat = -.025*(Q[:3, :3]@np.r_[1., 0., 0.])
    ml = sweep_gap(st.translate(tuple(lat)), meshes[ww[0]], d)[0]
    res.update(lateral=dict(offset_head_x=-.025, part=ww[0], sweep_min=ml))
    text += ("; PUBLISH: sweep >= %.2f on the registered centreline (%.3f); %.3f at -0.025 lateral (head-local X, INFO, %s)"
             % (SWEEP, ww[1]["sweep_min"], ml, ww[0]))
    gate("G-STAND airframe", ok, text)
    # control 1: a 0.03 obstruction in the sweep (statically clear; on the aircraft under the shoulder overhang)
    Qi = np.linalg.inv(Q); sth = align(st, Qi); ztop = shoulder-2.0
    xenv = min(sh.Polygon(sth.slice(z).to_polygons()[0]).intersection(sh.box(-1e3, -.25, 1e3, .25)).bounds[0]
               for z in np.arange(ztop+.05, shoulder+5, .05) if len(sth.slice(z).to_polygons()))
    ob = align(box((xenv-.47, -.25, ztop-.5), (xenv+.03, .25, ztop)), Q)
    fn = min((k for k in meshes if k.startswith("Fuselage")), key=lambda k: st.min_gap(meshes[k], 3.))
    host = meshes[fn]+ob
    sgap = st.min_gap(ob, 3.)
    tr = sweep(st, host, d); sw = max(tr[k] for k in ("full_swept_intersection_mm3", "max_seated_mm3", "end_mm3"))
    mg = sweep_gap(st, host, d)[0]
    control("G-STAND sweep (0.03 obstruction in the insertion path)", sw > 1e-7 or mg < SWEEP,
            "box 0.50 x 0.50 x 0.50 on %s, 0.03 inside the swept envelope (x_env %.3f head frame), static gap %.3f: swept %.2e mm3, min %.3f"
            % (fn, xenv, sgap, sw, mg))
    # control 2: neck/base grown (pushed) 0.10 into its nearest airframe witness (outside the seat zone)
    wname = ws[0]; wm = meshes[wname]; nk = neck_ns if wname.startswith("Fuselage") else neck
    wg = nk.min_gap(wm, 5.)
    vv, _ = arr(wm); nv, _ = arr(nk)
    dd, ii = cKDTree(vv).query(nv, k=1); j = int(dd.argmin()); dirv = vv[ii[j]]-nv[j]; dirv /= np.linalg.norm(dirv)
    pushed = nk.translate(tuple(dirv*(wg+.10)))
    pv = (pushed ^ wm).volume(); pg = pushed.min_gap(wm, 1.)
    control("G-STAND static (neck grown 0.10 into nearest airframe witness)", pv > 1e-6 or pg < STATIC,
            "witness %s gap %.3f -> pushed %.3f+0.10: overlap %.4f mm3, gap %.3f" % (wname, wg, wg, pv, pg))
    res.update(obstruction=dict(x_env=xenv, static=sgap, swept=sw, min=mg), pushed=dict(witness=wname, gap=wg, overlap=pv, after=pg))
    # A9 5.6 guard control: the same stand displaced -0.05 along head-local X (C01 0.115 case); the hull-bound guard must FAIL
    st2 = st.translate(tuple(-.05*(Q[:3, :3]@np.r_[1., 0., 0.])))
    hb2 = sweep(st2, meshes[ww[0]], d)["min_clearance_lower_capped_at_060"]; m2 = sweep_gap(st2, meshes[ww[0]], d)[0]
    control("G-STAND hull-bound guard (stand displaced -0.05 head-local X)", not (hb2 >= SWEEP),
            "%s hull bound %.4f (exact sweep %.4f) vs >= %.2f" % (ww[0], hb2, m2, SWEEP))
    res.update(guard_control=dict(part=ww[0], offset_head_x=-.05, hull_bound=hb2, sweep_min=m2))
    return ok, res


# ---------------------------------------------------------------- P6 slice
def slice_p6(dst, st8):
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from coupon_slice import BS
    v, f = arr(st8)
    offset = np.r_[128.-(v[:, :2].max(0)+v[:, :2].min(0))/2, -v[:, 2].min()]
    encode(dst/"Stand-1.stl", v+offset, f)
    shutil.copy2(S9/"N-doors-1.stl", dst/"N-doors-1.stl")
    shutil.copy2(S9/"objects.json", dst/"objects.json")
    pl = json.loads((S9/"plates.json").read_text())
    for o in pl["plates"][0]["objects"]:
        o["path"] = str(dst/Path(o["path"]).name)
    (dst/"plates.json").write_text(json.dumps(pl, indent=2))
    assemble_plates(dst)
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", dst/"sliced.3mf", dst/"trial.3mf"])
    (cost,), parts = plate_costs(dst/"sliced.3mf")
    res, = json.loads((dst/"result.json").read_text())["sliced_plates"]
    return offset, cost, res


def clean_bambu():
    base = Path(os.environ.get("TMPDIR", "/tmp"))/"bamboo_model"; gone = []
    for d in base.glob("*/*#*#*"):
        try:
            pid = int(d.name.split("#")[1])
            os.kill(pid, 0)
        except ProcessLookupError:
            shutil.rmtree(d, ignore_errors=True); gone.append(d.name)
        except (ValueError, PermissionError, IndexError):
            pass
    return gone


def plate_layers(path, zmax=None):
    with zipfile.ZipFile(path) as z:
        txt = io.TextIOWrapper(z.open("Metadata/plate_1.gcode"))
        if zmax is None:
            return parse_gcode(txt)[0]

        def lim():
            for line in txt:
                if line.startswith("; Z_HEIGHT:") and float(line.split(":")[1]) > zmax:
                    break
                yield line
        return parse_gcode(lim())[0]


# ---------------------------------------------------------------- deposited peg fit and roof
def p1_bed(g):
    with zipfile.ZipFile(P1/"sliced.3mf") as z:
        item = re.search(r'<item [^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode())[1]
    t = np.array(item.split(), float)
    if not np.allclose(t[:9], np.eye(3).ravel()):
        raise ValueError("unexpected P1 item rotation")
    M = np.eye(4); M[:3, :3] = S.Rz; M[:3, 3] = t[9:]
    return M@np.linalg.inv(g["Dn"])                       # head (old display) frame -> P1 bed


def peg_fit(sl, offset, Q, g, host):
    peg = S.StockK(S.beads_rows(sl, g["shoulder"]-2.), T(t=offset)@Q)
    return S.radial_gaps_k(host, peg, g["shoulder"], g["roof"])


def roof(sl, offset, Q, g, bl, bed1):
    inv = np.linalg.inv(T(t=offset)@Q); tilt = math.sin(math.radians(abs(math.degrees(math.atan2(Q[0, 2], Q[0, 0])))))
    top = -1e9
    for ly in sl:
        if ly.z-offset[2] < g["shoulder"]:
            continue
        for b in ly.beads:
            if b.auxiliary:
                continue
            xy = np.asarray(b.path.coords)
            P = np.c_[xy, np.full(len(xy), ly.z), np.ones(len(xy))]@inv.T
            top = max(top, P[:, 2].max()+b.radius*tilt)
    keyfp = sh.Polygon(np.asarray(g["key"].to_polygons()[0])).buffer(.25)
    invb = np.linalg.inv(bed1); low = None
    for ly in bl:
        zb = ly.z-ly.h if hasattr(ly, "h") else ly.z-.12
        if zb > 30*K:
            break
        for b in ly.beads:
            if b.auxiliary:
                continue
            xy = np.asarray(b.path.coords)
            pts = np.c_[xy, np.full(len(xy), zb), np.ones(len(xy))]@invb.T
            sel = pts[:, 2] > g["shoulder"]+2
            if not sel.any():
                continue
            P = pts[sel]; ins = sh.contains_xy(keyfp, P[:, 0], P[:, 1])
            if ins.any():
                zz = (P[ins, 2]-b.radius).min(); low = zz if low is None else min(low, zz)
    return top, low, (low-top) if low is not None else None


def fit_summary(r):
    return ("%d/%d witnesses, tight %d loose %d, min lower %.3f max upper %.3f"
            % (r["complete"], r["requested"], r["too_tight"], r["too_loose"], r["min_lower"] or -1, r["max_upper"] or -1))


# ---------------------------------------------------------------- A4 section 2: G-STAND PEG (P-a / P-b / P-c / P-r, K1-K6)
PA_D, PB_MIN, PC_MIN, PC_D, BAND = .020, .090, .050, .020, (.15, .25)
K12_DW, K12_FRAC, K12_MED = .030, .95, .005     # A5 section 9: K1/K2 magnitude (unchanged), P-a exceeded at >= 95 % of witnesses, median band


def r3(x):
    return round(float(x), 3)


def _lu(r, i):
    io = r["rows"][i]["io"]
    return (io[1]["gap"], io[0]["gap"]) if len(io) == 2 else None


def peg_stock(rows, offset, Q, dw=0., extra=None, shift=None):
    """deposited peg as bead stock; dw = width change per side (K1/K2), extra = added bead rows (K3), shift = head-frame
    translation of the whole peg (K4). Real perturbations of the deposited beads; the radial witnesses are re-run.
    The stock matrix maps head -> bed, so moving the peg by +shift in the head frame composes T(-shift)."""
    a = rows.copy(); a[:, 4] += 2*dw
    if extra is not None:
        a = np.r_[a, extra]
    M = T(t=offset)@Q
    if shift is not None:
        M = M@T(t=-np.asarray(shift, float))
    return S.StockK(a, M)


PEG_EXPECTED = json.loads((Path(__file__).resolve().parent/"n7_peg_expected_1057.json").read_text())   # A9 5.4 (C06), checked in


def peg_judge(rX, rN, roofX, roofN, expected=None):
    """P-a per witness |X - N6| <= 0.020 lower and upper; P-b every lower >= 0.090; P-c roof >= 0.050 and |d| <= 0.020;
    P-r out-of-band count (report). All compared at 0.001.
    A9 5.4 (C06): P-a also requires the checked-in expected set of 1057 ray IDs (n7_peg_expected_1057.json) to be complete on
    BOTH sides and the ray count to match; any expected ray missing on either side is a FAIL (equal-but-shrunk sets no longer pass)."""
    E = PEG_EXPECTED if expected is None else expected
    exp = set(E["ids"])
    n = len(rX["rows"]); cX = {i for i in range(n) if _lu(rX, i)}; cN = {i for i in range(len(rN["rows"])) if _lu(rN, i)}
    missX, missN = sorted(exp-cX), sorted(exp-cN)
    exp_ok = not missX and not missN and n == E["n_rays"] and len(rN["rows"]) == E["n_rays"]
    d = {i: (_lu(rX, i)[0]-_lu(rN, i)[0], _lu(rX, i)[1]-_lu(rN, i)[1]) for i in sorted(cX & cN)}
    pa_f = {i for i, (a, b) in d.items() if r3(abs(a)) > PA_D+1e-9 or r3(abs(b)) > PA_D+1e-9}
    pb_f = {i for i in cX if r3(_lu(rX, i)[0]) < PB_MIN-1e-9}
    lows = {i: _lu(rX, i)[0] for i in cX}; ups = {i: _lu(rX, i)[1] for i in cX}
    imin = min(lows, key=lows.get) if lows else None
    dl = np.array([v[0] for v in d.values()]) if d else np.zeros(1); du = np.array([v[1] for v in d.values()]) if d else np.zeros(1)
    rg = None if roofX is None else roofX[2]; rgN = None if roofN is None else roofN[2]
    pc_ok = rg is not None and rgN is not None and r3(rg) >= PC_MIN-1e-9 and r3(abs(rg-rgN)) <= PC_D+1e-9
    tight = {i for i in cX if lows[i] < BAND[0]}; loose = {i for i in cX if ups[i] > BAND[1]}
    return dict(n=n, complete=len(cX), complete_N6=len(cN), sets_equal=cX == cN, paired=len(d),
                expected=len(exp), missing_X=missX, missing_N6=missN, expected_ok=exp_ok,
                pa_ok=cX == cN and exp_ok and not pa_f and bool(d), pa_fail=sorted(pa_f), d_lower=(float(dl.min()), float(np.median(dl)), float(dl.max())),
                d_upper=(float(du.min()), float(np.median(du)), float(du.max())), d_abs_max=float(max(np.abs(dl).max(), np.abs(du).max())),
                pb_ok=bool(cX) and not pb_f, pb_fail=sorted(pb_f), min_lower=lows.get(imin), min_lower_at=imin, max_upper=max(ups.values()) if ups else None,
                pc_ok=pc_ok, roof=rg, roof_N6=rgN, roof_d=None if rg is None or rgN is None else rg-rgN,
                out_band=len(tight | loose), tight=sorted(tight), loose=sorted(loose),
                tight_exc=max(0., BAND[0]-min(lows.values())) if lows else None, loose_exc=max(0., max(ups.values())-BAND[1]) if ups else None,
                per_witness={i: dict(lower=lows[i], upper=ups[i], d=d.get(i)) for i in sorted(cX)})


def peg_text(j):
    return ("P-a %s (|d| max %.4f, d lower %+.4f/%+.4f/%+.4f, d upper %+.4f/%+.4f/%+.4f min/median/max, on %d completed rays of %d, complete sets equal %s, "
            "expected %d ids missing X %s N6 %s, fails %d); "
            "P-b %s (min lower %.3f at witness %s, fails %d); P-c %s (roof gap %s, N6 %s, d %s)"
            % ("PASS" if j["pa_ok"] else "FAIL", j["d_abs_max"], *j["d_lower"], *j["d_upper"], j["paired"], j["n"], j["sets_equal"],
               j["expected"], j["missing_X"][:8], j["missing_N6"][:8], len(j["pa_fail"]),
               "PASS" if j["pb_ok"] else "FAIL", j["min_lower"], j["min_lower_at"], len(j["pb_fail"]), "PASS" if j["pc_ok"] else "FAIL",
               "n/a" if j["roof"] is None else "%.3f" % j["roof"], "n/a" if j["roof_N6"] is None else "%.3f" % j["roof_N6"],
               "n/a" if j["roof_d"] is None else "%+.3f" % j["roof_d"]))


def peg_gate_a4(sl, offset, Q, g, host, bl, bed1, sl9, s9off, runs_info=(), label=TAG):
    """A4 G-STAND PEG on the deposited peg; returns (ok, record)."""
    z0 = g["shoulder"]-2.
    rows5 = S.beads_rows(sl, z0); rows9 = S.beads_rows(sl9, z0); I4 = np.eye(4)

    def fit(peg):
        return S.radial_gaps_k(host, peg, g["shoulder"], g["roof"])

    rX = fit(peg_stock(rows5, offset, Q)); rN = fit(peg_stock(rows9, s9off, I4))
    roofX = roof(sl, offset, Q, g, bl, bed1); roofN = roof(sl9, s9off, I4, g, bl, bed1)
    jX = peg_judge(rX, rN, roofX, roofN); rec = dict(main=jX)
    say("INFO A4 peg witnesses: %s %d/%d complete, N6 s9 %d/%d; roof %s top %.3f low %.3f gap %.3f, N6 top %.3f low %.3f gap %.3f"
        % (label, jX["complete"], jX["n"], jX["complete_N6"], jX["n"], label, *roofX, *roofN))
    gate("G-STAND PEG P-a regression (|%s - N6 s9| <= 0.020 per witness, lower and upper, at 0.001)" % label, jX["pa_ok"],
         "|d| max %.4f (lower %+.4f..%+.4f, upper %+.4f..%+.4f) on %d completed rays (checked-in expected set %d ids: missing %s, N6 missing %s), "
         "complete sets equal %s, fails %s"
         % (jX["d_abs_max"], jX["d_lower"][0], jX["d_lower"][2], jX["d_upper"][0], jX["d_upper"][2], jX["paired"], jX["expected"], jX["missing_X"][:12],
            jX["missing_N6"][:12], jX["sets_equal"], jX["pa_fail"][:12]))
    gate("G-STAND PEG P-b no-bind floor (every witness lower gap >= 0.090, at 0.001)", jX["pb_ok"],
         "min lower %.3f at witness %s, fails %s" % (jX["min_lower"], jX["min_lower_at"], jX["pb_fail"][:12]))
    gate("G-STAND PEG P-c roof stop (gap >= 0.050 and |d vs N6| <= 0.020, at 0.001)", jX["pc_ok"],
         "peg top %.3f, roof %.3f, gap %.3f; N6 gap %.3f; d %+.3f" % (roofX[0], roofX[1], roofX[2], roofN[2], roofX[2]-roofN[2]))
    say("REPORT G-STAND PEG P-r (report only, 0.15-0.25): %s %d/%d outside (tight %d, max excursion %.3f; loose %d, max excursion %.3f; witnesses %s); N6 s9 %d"
        % (label, jX["out_band"], jX["n"], len(jX["tight"]), jX["tight_exc"], len(jX["loose"]), jX["loose_exc"], sorted(jX["tight"]+jX["loose"]),
           peg_judge(rN, rN, roofN, roofN)["out_band"]))
    for nm, (slr, offr, Qr) in runs_info:
        jr = peg_judge(fit(peg_stock(S.beads_rows(slr, z0), offr, Qr)), rN, roof(slr, offr, Qr, g, bl, bed1), roofN)
        say("REPORT G-STAND PEG P-r %s: %d/%d outside 0.15-0.25 (tight %d %.3f, loose %d %.3f); |d vs N6| max %.4f -> regression P-a %s "
            "(expected FAIL: different layer phase, not shipped)" % (nm, jX["n"] and jr["out_band"], jr["n"], len(jr["tight"]), jr["tight_exc"],
                                                                      len(jr["loose"]), jr["loose_exc"], jr["d_abs_max"], "PASS" if jr["pa_ok"] else "FAIL"))
        rec["report_"+nm] = {k: v for k, v in jr.items() if k != "per_witness"}
    ok = jX["pa_ok"] and jX["pb_ok"] and jX["pc_ok"]
    comp = sorted(i for i in range(jX["n"]) if _lu(rX, i))

    # K1 / K2: deposited peg grown / shrunk 0.030 per side. A5 section 9 criterion (replaces A4 "P-a fails at every witness"): the gate
    # fails, P-a is exceeded at >= 95 % of the complete witnesses, the median d is -+0.030 +- 0.005, and for K1 P-b also fails at 0.065
    for kn, dw, want in (("K1", +K12_DW, -K12_DW), ("K2", -K12_DW, +K12_DW)):
        j = peg_judge(fit(peg_stock(rows5, offset, Q, dw=dw)), rN, roofX, roofN)
        gate_fail = not (j["pa_ok"] and j["pb_ok"] and j["pc_ok"])
        nexc = len(set(j["pa_fail"]) & set(comp)); frac = nexc/len(comp) if comp else 0.
        frac_ok = not j["pa_ok"] and frac >= K12_FRAC-1e-12
        ds = np.array([v["d"][0] for v in j["per_witness"].values()]+[v["d"][1] for v in j["per_witness"].values()])
        near = int((np.abs(np.round(ds, 3)-want) <= K12_MED+1e-9).sum())
        med_ok = abs(r3(np.median(ds))-want) <= K12_MED+1e-9
        spec = gate_fail and frac_ok and med_ok
        pb_want = jX["min_lower"]-K12_DW
        if kn == "K1":
            spec = spec and not j["pb_ok"] and abs(r3(j["min_lower"])-pb_want) <= .005+1e-9
        miss = sorted(set(comp)-set(j["pa_fail"])); hz = [i for i in miss if abs(rX["rows"][i]["direction"][0]) < 1e-9]
        dm = [max(abs(j["per_witness"][i]["d"][0]), abs(j["per_witness"][i]["d"][1])) for i in miss]
        control("G-STAND PEG %s (deposited peg %s 0.030 per side, A5 s9: gate fails, P-a exceeded at >= 95 %% of witnesses, median d %+.3f +- 0.005%s)"
                % (kn, "grown" if dw > 0 else "shrunk", want, ", P-b fails at %.3f" % pb_want if kn == "K1" else ""), spec,
                "gate %s; P-a exceeded at %d/%d witnesses = %.1f %% (>= 95 %%: %s); d median %+.4f (want %+.3f +- 0.005: %s; %d/%d sides within); "
                "%sP-a not exceeded at %d witnesses (%d on +-y rays, horizontal in the bed frame; %d on +-x/diagonal rays, inclined by the D5 tilt; "
                "their |d| %.4f..%.4f; ids %s); %s"
                % ("FAIL" if gate_fail else "PASS", nexc, len(comp), 100.*frac, "yes" if frac_ok else "no", np.median(ds), want, "yes" if med_ok else "no",
                   near, len(ds), "P-b min lower %.3f at witness %s (want %.3f +- 0.005); " % (j["min_lower"], j["min_lower_at"], pb_want) if kn == "K1" else "",
                   len(miss), len(hz), len(miss)-len(hz), min(dm) if dm else 0., max(dm) if dm else 0., miss[:40], peg_text(j)))
        rec[kn] = {k: v for k, v in j.items() if k != "per_witness"}
        rec[kn].update(a5_criterion=dict(gate_fail=gate_fail, pa_exceeded=nexc, complete=len(comp), frac=frac, frac_min=K12_FRAC,
                                         median=float(np.median(ds)), want=want, median_ok=med_ok, ok=spec))

    # K3: local 0.030 bump on +y, one layer, at witness 84 (x 137.46, shoulder +1.65)
    wi = 84; w = rX["rows"][wi]; c = np.asarray(w["origin"]); dv = np.asarray(w["direction"])
    peg0 = peg_stock(rows5, offset, Q); ph = peg0.hit(c, dv, True, 0., 7.*K); p = max(ph, key=lambda t: t[1])
    M = T(t=offset)@Q; Pb = (M@np.r_[c+p[1]*dv, 1])[:3]; vb = M[:3, :3]@dv
    seg = rows5[(rows5[:, 8] == p[2]) & (rows5[:, 6]-rows5[:, 7] < Pb[2]+1e-8) & (rows5[:, 6] > Pb[2]-1e-8)]
    s_ = seg[0]
    # exact 0.030 bump: a 0.40 bead of the hit layer, 0.060 wider, laid across the witness ray so that its outer boundary on the ray is
    # the deposited surface point + 0.030 (centreline = hit point - the hit bead's outer radius along the ray)
    u = vb[:2]/np.linalg.norm(vb[:2]); tperp = np.array([-u[1], u[0]]); r0 = (s_[4]/2+s_[5])/math.cos(math.pi/64); qc = Pb[:2]-r0*u
    bump = np.array([[*(qc-.2*tperp), *(qc+.2*tperp), s_[4]+.06, s_[5], s_[6], s_[7], s_[8]]])
    j = peg_judge(fit(peg_stock(rows5, offset, Q, extra=bump)), rN, roofX, roofN)
    allowed = {i for i, r in enumerate(rX["rows"]) if np.allclose(r["origin"][:2], w["origin"][:2]) and np.allclose(r["direction"], w["direction"])
               and abs(r["origin"][2]-w["origin"][2]) <= .12+1e-6}
    d84 = j["per_witness"][wi]["lower"]-_lu(rX, wi)[0]
    k3 = (wi in j["pa_fail"] and wi in j["pb_fail"] and set(j["pa_fail"]) <= allowed and set(j["pb_fail"]) <= allowed and abs(r3(d84)+.03) <= .005+1e-9)
    control("G-STAND PEG K3 (local 0.030 one-layer bump on +y at witness 84, x %.2f, shoulder %+.2f: P-a and P-b fail at that witness +-1 layer only)"
            % (c[0], c[2]-g["shoulder"]), k3,
            "bump bead at bed %s layer z %.3f h %.3f (G-code line %d, width %.3f -> %.3f, length 0.40 across the ray, ray dir bed %s); witness 84 lower %.3f -> %.3f "
            "(d %+.3f, want -0.030 +- 0.005: the bump reads as 0.030 on the gauge); P-a fails %s, P-b fails %s, allowed %s"
            % (np.round(Pb, 3).tolist(), s_[6], s_[7], int(s_[8]), s_[4], s_[4]+.06, np.round(vb, 3).tolist(),
               _lu(rX, wi)[0], j["per_witness"][wi]["lower"], d84, j["pa_fail"], j["pb_fail"], sorted(allowed)))
    rec["K3"] = {k: v for k, v in j.items() if k != "per_witness"}

    # K4: the existing peg offset 0.30 (now real: whole peg moved 0.30 along the limiting witness ray)
    wl = jX["min_lower_at"]; d4 = np.asarray(rX["rows"][wl]["direction"])
    j = peg_judge(fit(peg_stock(rows5, offset, Q, shift=.30*d4)), rN, roofX, roofN)
    want4 = jX["min_lower"]-.30
    control("G-STAND PEG K4 (peg offset 0.30 along the limiting ray, witness %d: P-b fails at %.3f)" % (wl, want4),
            not j["pb_ok"] and abs(r3(j["min_lower"])-r3(want4)) <= .005+1e-9, "min lower %.3f at witness %s (want %.3f +- 0.005); %s" % (j["min_lower"], j["min_lower_at"], want4, peg_text(j)))
    rec["K4"] = {k: v for k, v in j.items() if k != "per_witness"}

    # K5: roof lowered 0.050 (P1 host moved -0.050 in head Z for the roof read)
    roof5 = roof(sl, offset, Q, g, bl, bed1@T(t=np.r_[0., 0., .05]))
    j = peg_judge(rX, rN, roof5, roofN)
    control("G-STAND PEG K5 (roof lowered 0.050: P-c fails at %.3f)" % (roofX[2]-.05), not j["pc_ok"] and abs(r3(roof5[2])-r3(roofX[2]-.05)) <= .005+1e-9,
            "roof %.3f -> %.3f, gap %.3f -> %.3f (d vs N6 %+.3f)" % (roofX[1], roof5[1], roofX[2], roof5[2], roof5[2]-roofN[2]))
    rec["K5"] = dict(roof=roof5, pc_ok=j["pc_ok"])

    # K7 (A9 5.4 / C06): the limiting ray removed from BOTH sides (equal complete sets, one expected id missing) must FAIL P-a
    wl7 = jX["min_lower_at"]
    def drop(r, i):
        rows = list(r["rows"]); rows[i] = dict(rows[i], io=[])
        return dict(r, rows=rows)
    j = peg_judge(drop(rX, wl7), drop(rN, wl7), roofX, roofN)
    control("G-STAND PEG K7 (limiting ray %d removed from both sides: complete sets stay equal, P-a must FAIL on the expected 1057-id set)" % wl7,
            not j["pa_ok"] and j["sets_equal"] and wl7 in j["missing_X"] and wl7 in j["missing_N6"],
            "complete %d/%d, sets equal %s, missing X %s N6 %s -> P-a %s" % (j["complete"], j["complete_N6"], j["sets_equal"], j["missing_X"],
                                                                         j["missing_N6"], "PASS" if j["pa_ok"] else "FAIL"))
    rec["K7"] = {k: v for k, v in j.items() if k != "per_witness"}

    # K6 (positive): N6 s9 deposit, re-parsed and re-run, against itself
    rN2 = fit(peg_stock(S.beads_rows(plate_layers(S9/"sliced.3mf"), z0), s9off, I4)); roofN2 = roof(plate_layers(S9/"sliced.3mf"), s9off, I4, g, bl, bed1)
    j = peg_judge(rN2, rN, roofN2, roofN)
    k6 = j["pa_ok"] and j["pb_ok"] and j["pc_ok"] and r3(j["d_abs_max"]) == 0. and r3(j["roof_d"]) == 0.
    say("CONTROL G-STAND PEG K6 (positive: N6 s9 deposit re-parsed vs itself must PASS with d 0.000) %s -> %s"
        % (peg_text(j), "POSITIVE CONTROL OK" if k6 else "POSITIVE CONTROL FAILED"))
    if not k6:
        FAILS.append("control K6")
    rec["K6"] = {k: v for k, v in j.items() if k != "per_witness"}
    rec["main"] = {k: v for k, v in jX.items() if k != "per_witness"}
    rec["main"]["per_witness"] = {str(i): v for i, v in jX["per_witness"].items()}
    return ok, rec


def a4_peg_main(run, out):
    """re-run the A4 G-STAND PEG on an existing deposited run (no re-slice): RUN/sliced.3mf, RUN/d5.json Q, RUN/g-stand.json offset."""
    out.mkdir(parents=True, exist_ok=True)
    gj = json.loads((run/"g-stand.json").read_text()); dj = json.loads((run/("%s.json" % TAG.lower())).read_text())
    with zipfile.ZipFile(run/"sliced.3mf") as z:
        gsha = sha(z.read("Metadata/plate_1.gcode"))
    gate("G-STAND PEG deposit unchanged (plate G-code sha256 = %s g-stand.json)" % run.name, gsha == gj["gcode_sha256"], "%s vs %s" % (gsha, gj["gcode_sha256"]))
    g = S.build_geometry(BODY, GEAR); Q = np.asarray(dj["Q"]); offset = np.asarray(gj["offset"])
    sl = plate_layers(run/"sliced.3mf"); sl9 = plate_layers(S9/"sliced.3mf"); s9off = np.asarray(json.loads((S7/"g14.json").read_text())["offset"])
    bed1 = p1_bed(g); bl = plate_layers(P1/"sliced.3mf", 30*K+1.); host = S.StockK(S.beads_rows(bl, -1, 25*K), bed1)
    infos = []
    r4 = R/"n7/r1/stand/run4"
    if r4.exists():
        infos.append(("D8 run4", (plate_layers(r4/"sliced.3mf"), np.asarray(json.loads((r4/"g-stand.json").read_text())["offset"]),
                                  np.asarray(json.loads((r4/"d8.json").read_text())["Q"]))))
    ok, rec = peg_gate_a4(sl, offset, Q, g, host, bl, bed1, sl9, s9off, infos)
    say("GATE G-STAND PEG (A4 rows P-a, P-b, P-c; K1/K2 by the A5 section 9 criterion, K3-K5 and K7 fail, K6 passes; P-a on the checked-in 1057 completed rays) %s" % ("PASS" if ok and not FAILS else "FAIL %s" % FAILS))
    (out/"peg-a5.json").write_text(json.dumps(dict(run=str(run), gcode_sha256=gsha, ok=ok and not FAILS, fails=FAILS, rec=rec, log=log), indent=1,
                                              default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    (out/"peg-a5.log").write_text("\n".join(log)+"\n")
    return 0 if ok and not FAILS else 1


# ---------------------------------------------------------------- tip
def centroid(m):
    return S.centroid(m)


def mass_model(gear_g, omit=()):
    groups = {"body": sorted(AIR.glob("Fuselage-*.npz")),
              "surfaces": [p for p in sorted(AIR.glob("*.npz")) if p.stem.split("-")[0] in ("Wing", "Stabilizer", "Forward", "Aft", "Tail")],
              "engines": sorted(AIR.glob("GP7270-*.npz")), "gear": list(GEAR_PARTS)}
    grams = dict(N6_GRAMS, gear=gear_g); mom = np.zeros(3); m = 0.; names = []
    for k, ps in groups.items():
        ps = [p for p in ps if p.stem not in omit]; names += [p.stem for p in ps]
        cs = [centroid(S.load(p)) for p in ps]; vt = sum(c[1] for c in cs); c = sum(c[0]*c[1] for c in cs)/vt
        mom += grams[k]*c; m += grams[k]
    return m, mom/m, names


def tip(sl, offset, st8, stand_g, D8, doors_box, gear_g, inventory, alt_g=()):
    pts = np.asarray([p for ly in sl[:1] for b in ly.beads if not b.auxiliary for p in np.asarray(b.path.coords)])
    db = doors_box
    pts = pts[~((pts[:, 0] >= db[0][0]-2) & (pts[:, 0] <= db[1][0]+2) & (pts[:, 1] >= db[0][1]-2) & (pts[:, 1] <= db[1][1]+2))]
    base = ConvexHull(pts-offset[:2])
    scg, _ = centroid(st8)

    def ang(p):
        marg = -(base.equations[:, :2]@p[:2]+base.equations[:, 2])-.20
        e = int(marg.argmin()); return math.degrees(math.atan2(marg[e], p[2])), e, float(marg[e])

    def run(omit=(), gear=gear_g):
        m, acg, names = mass_model(gear, omit)
        miss = sorted(set(inventory)-set(names))
        rows = []
        for cgx in CGS:
            cb = np.r_[cgx, acg[1], acg[2]]; cw = (D8@np.r_[cb, 1])[:3]
            cg = (m*cw+stand_g*scg)/(m+stand_g); a, e, mg = ang(cg)
            rows.append(dict(cgx=cgx, world=cw.tolist(), combined=cg.tolist(), tip=a, edge=e, margin=mg))
        ok = all(r["tip"] >= 10 for r in rows) and not miss and abs(acg[1]) <= .10
        return ok, dict(grams=m, cg_body=acg.tolist(), missing=miss, rows=rows)

    ok, r = run()
    for row in r["rows"]:
        gate("G-STAND tip CG %.2f" % row["cgx"], row["tip"] >= 10 and not r["missing"] and abs(r["cg_body"][1]) <= .10,
             "aircraft %.2f g (gear %.2f g, %d gear parts) body CG y %.3f z %.2f, world CG %s, stand %.2f g, combined %s, min tip %.2f deg at edge %d (>= 10; inventory complete %s, |CG y| <= 0.10)"
             % (r["grams"], gear_g, len(GEAR_PARTS), r["cg_body"][1], r["cg_body"][2], np.round(row["world"], 2).tolist(), stand_g,
                np.round(row["combined"], 2).tolist(), row["tip"], row["edge"], not r["missing"]))
    alts = []
    for ag in alt_g:
        oka, ra = run(gear=ag)
        alts.append(dict(gear_g=ag, ok=oka, tips=[q["tip"] for q in ra["rows"]], cg_body_z=ra["cg_body"][2]))
    if alts:
        mn = min(min(a["tips"]) for a in alts)
        gate("G-STAND tip gear-mass sensitivity", all(a["ok"] for a in alts),
             "gear grams %s -> min tip per mass %s deg (CG 133.42 / 140.52), worst %.2f (>= 10 at every mass)"
             % ([round(a["gear_g"], 2) for a in alts], [round(min(a["tips"]), 2) for a in alts], mn))
    worst = min(r["rows"], key=lambda q: q["tip"]); cg = np.asarray(worst["combined"])
    n = base.equations[worst["edge"], :2]; ab, _, _ = ang(cg+np.r_[n*(worst["margin"]+1.0), 0])
    control("G-STAND tip (CG 1.0 outside the base)", ab < 0, "%.2f deg (must be < 0)" % ab)
    ok2, r2 = run(omit=("Wing-L",))
    control("G-STAND tip (Wing-L omitted from the mass)", not ok2, "missing %s, body CG y %.3f, tips %s"
            % (r2["missing"], r2["cg_body"][1], [round(q["tip"], 2) for q in r2["rows"]]))
    r.update(base=base.points[base.vertices].tolist(), control_outside=ab, control_wing=r2, mass_sensitivity=alts)
    return ok, r


# ---------------------------------------------------------------- main
def main(out, gear_g=N6_GEAR_G, alt_g=()):
    global Z0
    out.mkdir(parents=True, exist_ok=False)
    progress("n7_stand.py start -> %s (%s, head rotation %+.2f deg, gear parts %d from %s)"
             % (out, TAG, DTH, len(GEAR_PARTS), GEAR_PARTS[0].parent if GEAR_PARTS else None))
    g, h = build()
    st6, st8, Q, D8, Dn = g["stand"], h["stand"], h["Q"], h["D8"], g["Dn"]
    v6, f6 = arr(st6); s7 = np.load(S7/"stand.npz")
    same = v6.shape == s7["v"].shape and np.allclose(v6, s7["v"], atol=1e-9) and np.array_equal(f6, s7["f"])
    gate("G-STAND N6 rebuild", same, "D15 rebuild equals shipped s7/stand.npz (%s / %s)" % (v6.shape, s7["v"].shape))
    c = h["c"]; D8m = rot_y(-7.0, c)@Dn
    run4 = json.loads((R/"n7/r1/stand/run4/d8.json").read_text())
    dr = float(np.abs(np.asarray(run4["D8"])-D8m).max())
    gate("G-STAND D8 matrix reproducible", dr <= 1e-9, "D15 then -7.00 deg about +Y through %s vs run4/d8.json D8: max |dM| %.2e (<= 1e-9)"
         % (np.round(c, 5).tolist(), dr))
    if PITCH != 8.0:
        Dalt = rot_y(PITCH-8.0, c)@D8m
        dm = float(np.abs(Dalt-D8).max())
        gate("G-STAND %s composition" % TAG, dm <= 1e-9, "%s = D15 then %+.2f deg about +Y through %s; D8 then %+.2f deg about the same centre: max |dM| %.2e (<= 1e-9)"
             % (TAG, h["sign"]*abs(DTH), np.round(c, 5).tolist(), PITCH-8.0, dm))
        _, h8 = build(g, -7.0, Z0_RULED, quiet=True)
        v8, f8 = arr(h8["stand"]); s8 = np.load(R/"n7/r1/stand/run4/stand.npz")
        same8 = v8.shape == s8["v"].shape and np.allclose(v8, s8["v"], atol=1e-9) and np.array_equal(f8, s8["f"])
        gate("G-STAND D8 stand reproducible", same8, "same code with pitch 8 (rotation -7.00, loft z 27.00) rebuilds run4/stand.npz (%s / %s)"
             % (v8.shape, s8["v"].shape))
    p8, p15, pd8 = pitch(D8), pitch(Dn), pitch(D8m)
    gate("G-STAND %s pitch" % TAG, abs(p8-PITCH) <= PTOL, "fuselage datum %.4f deg nose-up in the posed world (%.2f +- %.2f)" % (p8, PITCH, PTOL))
    control("G-STAND %s pitch (D15 matrix)" % TAG, abs(p15-PITCH) > PTOL, "D15 %.4f deg" % p15)
    if PITCH != 8.0:
        control("G-STAND %s pitch (D8 matrix)" % TAG, abs(pd8-PITCH) > PTOL, "D8 %.4f deg" % pd8)
    zlo, zhi = shoulder_low(g, Q)
    gate("G-STAND A2 shoulder above the loft start", zlo >= Z0_RULED+SHOULDER_RISE,
         "rotated shoulder section world z %.3f..%.3f: lowest %.3f, %.3f above the z %.2f loft start (>= %.2f)"
         % (zlo, zhi, zlo, zlo-Z0_RULED, Z0_RULED, SHOULDER_RISE))
    zbad = zlo-(SHOULDER_RISE-.01)
    control("G-STAND A2 shoulder (loft start raised to z %.3f, 0.99 under the lowest shoulder point)" % zbad, not (zlo >= zbad+SHOULDER_RISE),
            "lowest %.3f - start %.3f = %.3f (< %.2f)" % (zlo, zbad, zlo-zbad, SHOULDER_RISE))
    km, kz = kept_scan(st8, st6, zlo, Z0)
    fallback = km < .90
    if fallback:
        say("FALLBACK A2 neck kept %.4f < 0.90 at z %.2f with the loft starting at z %.2f -> ruled fallback: loft start z %.2f"
            % (km, kz, Z0, Z0_FALLBACK))
        progress("FALLBACK kept %.4f at z %.2f -> loft start z %.2f" % (km, kz, Z0_FALLBACK))
        Z0 = Z0_FALLBACK
        g, h = build(g)
        st8, Q, D8 = h["stand"], h["Q"], h["D8"]
    else:
        say("INFO A2 neck kept %.4f (z %.2f) >= 0.90 with the loft starting at the ruled z %.2f: no fallback" % (km, kz, Z0))
    solid_checks(st8, st6)
    kept = kept_rule(st8, st6, zlo, g["shoulder"])
    kept.update(fallback=fallback, loft_start=Z0, first_try=dict(z0=Z0_RULED, min=km, z=kz))
    np.savez(out/"stand.npz", v=arr(st8)[0], f=arr(st8)[1])
    axis = Q[:3, :3]@np.r_[0, 0, 1.]
    d8 = dict(convention="4x4 row-major M, world = M @ [x, y, z, 1]. Maps the new (x K = 1.45460, 1:250) aircraft body frame [mm] "
              "to the stand/display world frame [mm] of stand.npz (stand base on z = 0). Same convention as roof-stand-05/stand.json "
              "'display' with its translation already multiplied by K (display(Kp) = R Kp + K t). Plate/bed = world + stand_offset.",
              D=D8.tolist(), label=TAG, D15=Dn.tolist(), D15_label="N5/N6 shipped display x K, 15.00 deg",
              Q=Q.tolist(), Q_label="head rotation applied after D15: %+.2f deg about +Y through the pivot" % (h["sign"]*abs(DTH)), pivot=c.tolist(),
              rotation_deg_about_plus_Y=h["sign"]*abs(DTH), pitch_deg={TAG: p8, "D15": p15, "D8": pd8}, socket_axis_world=axis.tolist(),
              insertion="aircraft lifted along +socket_axis_world (stand swept by -18 K along it)", shoulder_z_head=g["shoulder"],
              roof_z_head=g["roof"], loft_start_z=Z0, loft_fallback=fallback, rotated_shoulder_world_z=[zlo, zhi], stand_npz=str(out/"stand.npz"))
    d8[TAG] = D8.tolist(); d8[TAG+"_label"] = "N7 %s display matrix, %.2f deg nose-up" % (TAG, PITCH)
    if PITCH != 8.0:
        d8.update(D8_control=D8m.tolist(), D8_control_label="N7 R1 D8 (8.00 deg), control only: must fail A1",
                  composition=dict(rule="%s = D15 then %+.2f deg about +Y through pivot = D8 then %+.2f deg about the same pivot" % (TAG, DTH, PITCH-8.0),
                                   max_abs_diff=dm))
    (out/("%s.json" % TAG.lower())).write_text(json.dumps(d8, indent=1))
    progress("%s built: pitch %.3f, one body, kept %.3f%s; airframe gates next" % (TAG, p8, kept["min"], " (fallback z 24)" if fallback else ""))
    okA, air8 = airframe(st8, Q, D8, g["shoulder"], TAG, controls=True)
    _, air6 = airframe(st6, np.eye(4), Dn, g["shoulder"], "N6 D15 baseline")
    progress("airframe gates done; slicing P6")
    offset, cost, res = slice_p6(out, st8)
    gone = clean_bambu()
    with zipfile.ZipFile(out/"sliced.3mf") as z:
        gsha = sha(z.read("Metadata/plate_1.gcode"))
    with zipfile.ZipFile(S9/"sliced.3mf") as z:
        g9sha = sha(z.read("Metadata/plate_1.gcode"))
    s9off = np.asarray(json.loads((S7/"g14.json").read_text())["offset"])
    gate("G-STAND P6 slice", cost["grams"] <= 35 and not cost["transitions"] and not res["warning_message"],
         "%s %.2f g, %d colour changes, warnings %r, plate G-code sha256 %s (s9 %s), offset %s (s7 %s); bambu temp removed %d"
         % (cost["time"], cost["grams"], cost["transitions"], res["warning_message"], gsha, g9sha, np.round(offset, 5).tolist(), s9off.tolist(), len(gone)))
    progress("P6 sliced %s %.2f g %d changes; deposited peg fit next" % (cost["time"], cost["grams"], cost["transitions"]))
    sl = plate_layers(out/"sliced.3mf"); sl9 = plate_layers(S9/"sliced.3mf")
    bed1 = p1_bed(g); bl = plate_layers(P1/"sliced.3mf", 30*K+1.)
    host = S.StockK(S.beads_rows(bl, -1, 25*K), bed1)
    okP, peg_rec = peg_gate_a4(sl, offset, Q, g, host, bl, bed1, sl9, s9off)    # A4 section 2 G-STAND PEG
    progress("peg fit done; tip next")
    import trimesh
    dv = trimesh.load(out/"N-doors-1.stl").vertices; dbox = [dv.min(0).tolist(), dv.max(0).tolist()]
    inventory = [p.stem for p in AIR.glob("*.npz")]+[p.stem for p in GEAR_PARTS]
    okT, tp = tip(sl, offset, st8, cost["grams"], D8, dbox, gear_g, inventory, alt_g)
    rec = dict(display=d8, kept=kept, airframe={TAG: air8, "N6": air6}, cost=cost, gcode_sha256=gsha, s9_gcode_sha256=g9sha,
               offset=offset.tolist(), peg_a4=peg_rec, tip=tp, gear_grams=gear_g, gear_parts=[str(q) for q in GEAR_PARTS],
               sliced_3mf_sha256=sha((out/"sliced.3mf").read_bytes()), stand_stl_sha256=sha((out/"Stand-1.stl").read_bytes()),
               fails=FAILS, log=log)
    (out/"g-stand.json").write_text(json.dumps(rec, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    say("GATE G-STAND (gear-independent rows) %s%s" % ("PASS" if not FAILS else "FAIL", "" if not FAILS else " " + str(FAILS)))
    progress("n7_stand.py done: %s" % ("PASS" if not FAILS else "FAIL %s" % FAILS))
    sys.exit(0 if not FAILS else 1)


def a9_sweep_main(run, out):
    """A9 5.6: re-run the G-STAND airframe gate (static, exact sweep, hull-bound guard, controls) on an existing run:
    RUN/stand.npz with Q, D and the shoulder from RUN/<tag>.json (no rebuild, no re-slice)."""
    out.mkdir(parents=True, exist_ok=True)
    dj = json.loads((run/("%s.json" % TAG.lower())).read_text())
    st = S.load(run/"stand.npz")
    ok, res = airframe(st, np.asarray(dj["Q"]), np.asarray(dj["D"]), dj["shoulder_z_head"], TAG, controls=True)
    say("GATE G-STAND airframe re-run on %s %s" % (run.name, "PASS" if ok and not FAILS else "FAIL %s" % FAILS))
    (out/"sweep-a9.json").write_text(json.dumps(dict(run=str(run), ok=ok and not FAILS, fails=FAILS, res=res, log=log), indent=1,
                                                default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    (out/"sweep-a9.log").write_text("\n".join(log)+"\n")
    return 0 if ok and not FAILS else 1


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "--a9-sweep":
    sys.exit(a9_sweep_main(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()))

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] in ("--a5-peg", "--a4-peg"):
    sys.exit(a4_peg_main(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()))
elif __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), *(float(a) for a in sys.argv[2:3]), *([[float(q) for q in sys.argv[3].split(",")]] if len(sys.argv) > 3 else []))
