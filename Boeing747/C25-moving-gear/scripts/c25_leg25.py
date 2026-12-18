"""§25 G3 / G6 / G7(leg) audit on the as-sliced P4 legs (deposited roads).

usage: c25_leg25.py P4DIR [--control-only]
Frames: bed frame of P4; per leg the eye/pedestal axis is vertical through
layout offset (x,y); pivot at bed z = offset z (2.155); eye u -.275..+.275.
"""
from pathlib import Path
import sys, json, math, collections, hashlib
import numpy as np
import shapely as sh, trimesh as tm
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import polylabel
from scipy import ndimage
HERE = Path(__file__).resolve()
SRC = HERE.with_name("paths.py").read_text().split("def to_bed")[0].replace("sweep)*r/.25", "sweep)*r/.005")
D = Path(sys.argv[1]).resolve()
sys.argv = [sys.argv[0], str(D)] + sys.argv[2:]
exec(SRC)
geo = json.loads((D / "geometry.json").read_text())


LINE_OBJ = {}   # G-code line -> printing object (§25.13: <leg>~E / <leg>)
WELD = None     # §25.13: {"Rc":..} when the plate is a two-object weld (G7 parity on L outside Rc+.10)


def load_roads(d):
    raw = [""] + (d / "slice/Metadata/plate_1.gcode").read_text().splitlines()
    h = {}; height = None
    for i, l in enumerate(raw):
        if l.startswith("; LAYER_HEIGHT:"): height = float(l.split(":")[1])
        if height is not None: h[i] = height
    roads = collections.defaultdict(list)
    for k, f, t, z, w, x, y, X, Y, e in paths(d):
        if x == X and y == Y: continue
        n = paths.line
        if Path(d).resolve() == D: LINE_OBJ[n] = k   # only the audited plate (C21 line numbers collide)
        k = k.split("~")[0]   # §25.13 weld: the eye object <leg>~E and the leg object <leg> are audited as one leg
        roads[k, round(z, 4), f.startswith("Support")].append((n, f, w, x, y, X, Y, h[n]))
    return raw, roads


def footprint(r):
    if not r: return Polygon()
    lines = sh.linestrings(np.array([s[3:7] for s in r]).reshape(-1, 2, 2))
    return sh.union_all(sh.buffer(lines, np.array([s[2] for s in r]) / 2, quad_segs=64))


def spread(poly):
    from scipy.spatial.distance import pdist
    v = np.asarray(poly.convex_hull.exterior.coords)
    e = np.diff(v, axis=0); n = e[:, ::-1] * [-1, 1] / np.linalg.norm(e, axis=1)[:, None]
    return float(max(pdist(v)) - min(np.ptp(v @ n.T, axis=0)))


def disk(p):
    q = polylabel(p, tolerance=.0001); return 2 * q.distance(p.boundary)


def holes(m, c):
    res = []
    for piece in sh.get_parts(m):
        for ring in piece.interiors:
            p = Polygon(ring).difference(m)
            for v in sh.get_parts(p.intersection(c)):
                if v.area > .0019 and not v.buffer(-.025).is_empty: res.append(disk(v))
    return res


def contact(r, base):
    a, b = np.array(r[3:5]), np.array(r[5:7]); d = b - a
    v = d[::-1] * [1, -1] * r[2] / (2 * np.linalg.norm(d))
    return LineString([a - v, a + v]).intersection(base).length


def section(mesh, z):
    seg = tm.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z])
    if not len(seg): return Polygon()
    return sh.build_area(sh.node(sh.multilinestrings(seg[:, :, :2].round(7))))


def bed_mesh(d, k, lay):
    m = tm.load(d / "stl" / geo["parts"][k][0]["stl"], process=False)
    m = tm.Trimesh(np.einsum("ij,nj->ni", lay[k]["rot"], m.vertices) + lay[k]["offset"], m.faces, process=False)
    return m


# ---------------- G3 bore metrics on one object's roads ----------------
def bore(rr, pt, pivot, r0=.39, fill_below=None, ot=0.):
    """rr: {z: (roads, h)}. Returns courses, floor_top, open_top. §25.11: courses below the seated tip (mid < pivot-.275)
    are measured against the over-travel hole R_ot - .010 (xy_hole_compensation) when the geometry has one."""
    R0 = r0
    zs = sorted(rr); courses = []; cover = {}
    for z in zs:
        r, h = rr[z]
        m = footprint(r)
        if fill_below is not None and z - h / 2 < fill_below:
            m = m.union(pt.buffer(.5, 64))  # control: bore floor raised to the peg tip
        cover[z] = m.covers(pt)
        hole = [(p, Polygon(ring)) for p in sh.get_parts(m) for ring in p.interiors if Polygon(ring).covers(pt)]
        r0 = ot - .010 if ot and z - h / 2 < pivot - .275 else R0
        if len(hole) == 1:
            p, b = hole[0]
            ringpts = sh.get_coordinates(b.exterior) - [pt.x, pt.y]
            rad = np.linalg.norm(ringpts, axis=1)
            face = max(abs(pt.distance(b.exterior) - r0), abs(rad.max() - r0))
            courses.append(dict(z=z, mid=round(z - h / 2, 4), wall=float(p.exterior.distance(b.exterior)),
                                ovality=spread(b), face=float(face), rmin=float(pt.distance(b.exterior)), rmax=float(rad.max()), r0=r0))
    if not courses: return courses, None, None, cover
    lo = min(c["z"] for c in courses); hi = max(c["z"] for c in courses)
    floor = max((z for z in zs if z < lo and cover[z]), default=None)
    return courses, floor, hi, cover


def g3(rr, pt, pivot, fill_below=None, ot=0.):
    """25.10c: face/ovality/wall on the O.80 courses only (mid >= bore floor u -.355); the relief below is CAD.
    Depth = open top - top of the highest course below the O.80 courses that covers the floor annulus R.26-.40 (>=99%)."""
    courses, _, top, cover = bore(rr, pt, pivot, fill_below=fill_below, ot=ot)
    courses = [c for c in courses if c["mid"] >= pivot - .355 - 1e-6]
    if not courses: return dict(ok=False, why="no bore")
    lo = min(c["z"] for c in courses)
    ann = pt.buffer(.40, 256).difference(pt.buffer(.26, 256))
    def covers(z):
        m = footprint(rr[z][0])
        if fill_below is not None and z - rr[z][1] / 2 < fill_below: m = m.union(pt.buffer(.5, 64))
        return m.intersection(ann).area >= .99 * ann.area
    floor = max((z for z in rr if z < lo - 1e-9 and covers(z)), default=None)
    eye = [c for c in courses if c["mid"] >= pivot - .275]
    depth = top - floor if floor is not None else 0
    past = top - .55 - floor if floor is not None else -1
    closed_above = [z for z in rr if z > top and cover[z]]
    r = dict(courses=courses, eye_courses=len(eye), floor_top=floor, open_top=top, depth=round(depth, 4), past_tip=round(past, 4),
             wall=min(c["wall"] for c in eye), ovality=max(c["ovality"] for c in courses), face=max(c["face"] for c in courses),
             first_above_floor=courses[0], closed_above=closed_above,
             overtravel=[dict(z=c["z"], rmin=round(c["rmin"], 4), r0=c["r0"], ovality=round(c["ovality"], 4), face=round(c["face"], 4)) for c in courses if c["mid"] < pivot - .275])
    r["ok"] = bool(r["wall"] >= .45 and r["ovality"] <= .038 and r["face"] <= .03 and depth >= .630 - 1e-9 and past >= .080 - 1e-9
                   and not closed_above and len(eye) >= 4)
    return r


def relief_gate(rr, pt, pivot, mesh, gl=None):
    """25.10c/25.11b: every course whose mid lies between the relief apex and the seated tip (u -.275; relief courses and the
    over-travel course) is ONE ring about the axis (one footprint piece within R_ped+.03) with deposited width R_ped - r_in >= .40
    (r_in = farthest hole boundary, 0 if solid). Frustum from the leg's geometry.json (top, column, u_cone, relief_ring)."""
    gl = {**dict(top=.80, column=.30, u_cone=-.775, relief_ring=.46), **(gl or {})}
    col, uc = gl["column"], gl["u_cone"]; apex = uc + gl["relief_ring"] - col
    res = []
    for z in sorted(rr):
        mid = z - rr[z][1] / 2; u = mid - pivot
        if not (apex < u < -.275): continue
        R_ped = col + (u - uc)
        m = footprint(rr[z][0]).intersection(pt.buffer(R_ped + .03, 256))
        pieces = [g for g in sh.get_parts(m) if g.area > 1e-4]
        inner = [Polygon(r_) for g in pieces for r_ in g.interiors if Polygon(r_).covers(pt)]
        r_in = max((pt.hausdorff_distance(i.exterior) for i in inner), default=0.)
        r_out = min((pt.distance(LineString(g.exterior.coords)) for g in pieces), default=0.)
        res.append(dict(z=z, mid=round(mid, 4), R_ped=round(R_ped, 4), pieces=len(pieces), r_in=round(r_in, 4), r_out=round(r_out, 4),
                        width=round(min(R_ped, r_out) - r_in, 4), axis_covered=bool(m.covers(pt))))
    ok = bool(res) and all(c["pieces"] == 1 and c["width"] >= .40 - 1e-9 for c in res)
    return dict(ok=ok, courses=res)


def column_bridge(q, chain, zb_fp, pt):
    """25.10d (13.8): a column start passes only as a bridge over the course below: the uncovered run that holds the start is
    straight, <= .50 long, has >= .200 covered landings on both sides along the continuous extrusion (closed loops cyclic), and
    every uncovered hole under it has D <= .20 and is enclosed by that course (an interior of the course-below footprint)."""
    pts = []; ws = []
    for c in chain:
        a, b = np.array(c[3:5]), np.array(c[5:7]); L = np.linalg.norm(b - a)
        for t in np.arange(0, L, .005): pts.append((a + (b - a) * t / L, (b - a) / L, c[2]))
    if not pts: return dict(ok=False, why="empty")
    closed = np.linalg.norm(np.array(chain[0][3:5]) - np.array(chain[-1][5:7])) < 1e-3
    cov = []
    for P, d, w in pts:
        v = d[::-1] * [1, -1] * w / 2
        cov.append(LineString([P - v, P + v]).intersection(zb_fp).length >= .03)
    cov = np.array(cov); n = len(cov)
    if cov[0]: return dict(ok=True, why="backed")
    i0 = 0
    if closed:
        while i0 > -n and not cov[i0 - 1]: i0 -= 1
    i1 = 0
    while i1 < n - 1 and not cov[i1 + 1]: i1 += 1
    span = (i1 - i0 + 1) * .005
    def land(start, step):
        k = 0; i = start
        while abs(k) < n and (cov[i % n] if closed else (0 <= i < n and cov[i])): k += 1; i += step
        return k * .005
    before = land(i0 - 1, -1) if (closed or i0 > 0) else 0.
    after = land(i1 + 1, 1)
    run = [pts[i % n] for i in range(i0, i1 + 1)]
    dirs = np.array([r_[1] for r_ in run]); straight = bool(np.min(dirs @ dirs[0]) >= math.cos(math.radians(2)))
    seg = LineString([run[0][0], run[-1][0]]) if len(run) > 1 else Point(run[0][0])
    under = seg.buffer(max(r_[2] for r_ in run) / 2, cap_style="flat") if len(run) > 1 else Point(run[0][0]).buffer(.2)
    gaps = [g for g in sh.get_parts(under.difference(zb_fp)) if g.area > 1e-6]
    holes_ = [Polygon(r_) for p_ in sh.get_parts(zb_fp) for r_ in p_.interiors]
    Ds = []; enclosed = True
    for g in gaps:
        h = [hh for hh in holes_ if hh.buffer(1e-4).covers(g.buffer(-1e-5))]
        if not h: enclosed = False; Ds.append(9.); continue
        Ds.append(disk(h[0]))
    ok = bool(span <= .50 + 1e-9 and straight and before >= .200 - 1e-9 and after >= .200 - 1e-9 and enclosed and max(Ds, default=0) <= .20 + 1e-9)
    return dict(ok=ok, span=round(span, 3), straight=straight, land=(round(before, 3), round(after, 3)), enclosed=enclosed,
                D=round(max(Ds, default=0), 4), closed=bool(closed))


PARTS_E = ["Oleo2", "Gland3", "Keyedoleo0", "Seatingshoulder1", "Dragbrace4", "Sidebrace5", "Sidebracerod6", "Link"]


def core_e(fps, zh, k, lay, Dd=None, xf=None):
    """25.10e cosmetic upper-leg core gate per run262 part and course: holes in the deposit inside the part section (holes() method,
    CAD section of the whole leg so CAD openings are not voids) D <= .15; deposit covers >= 90% of the part's CAD section;
    every wall >= .45 = deposit thickness between any such void and the leg's outer deposit boundary. Courses whose part section is
    < .05 mm^2 are reported but not gated (layer-edge slivers)."""
    fam = "Wing" if "Wing" in k else "Body"; hand = k.split("_")[1]
    mir = np.diag([1, -1 if hand == "R" else 1, 1])
    if xf is None:
        M3, t3, legm = np.array(lay[k]["rot"]) @ mir, np.array(lay[k]["offset"]), bed_mesh(Dd or D, k, lay)
    else:
        M3, t3, legm = xf
    out_ = {}
    for nm in PARTS_E:
        f = Path("c25-run262") / f"L_{fam}" / f"leg-{nm}.stl"
        if not f.exists(): continue
        m = tm.load(f, process=False)
        m = tm.Trimesh(np.einsum("ij,nj->ni", M3, m.vertices) + t3, m.faces, process=False)
        zlo, zhi = m.bounds[:, 2]
        rows = []
        for z, h in zh.items():
            mid = z - h / 2
            if not (zlo < mid < zhi): continue
            sec = section(m, mid)
            if sec.is_empty: continue
            strad = False
            if WELD:   # §25.13d: G7 parity on L outside Rc+.10 (kit and C21 identically); elements straddling the cut get +.05 on D
                ex_ = Point(t3[0], t3[1]).buffer(WELD["Rc"] + .10, 256)
                strad = sec.intersects(ex_) and not sec.within(ex_)
                sec = sec.difference(ex_)
                if sec.is_empty or sec.area < 1e-6: continue
            leg = section(legm, mid)
            dep = fps[z]
            cov = dep.intersection(sec).area / sec.area
            vs = holes(dep, sec.intersection(leg))
            walls = []
            for piece in sh.get_parts(dep):
                for ring in piece.interiors:
                    hp = Polygon(ring)
                    if hp.area > .0019 and not hp.buffer(-.025).is_empty and hp.intersects(sec) and not hp.difference(leg.buffer(-.01)).area > .5 * hp.area:
                        walls.append(round(LineString(piece.exterior.coords).distance(hp), 4))
            rows.append(dict(z=z, area=round(sec.area, 4), cover=round(cov, 4), D=round(max(vs, default=0), 4), wall=min(walls, default=9.), straddle=strad))
        g = [r_ for r_ in rows if r_["area"] >= .05]
        w = dict(cover=min(g, key=lambda r_: r_["cover"]) if g else None, D=max(g, key=lambda r_: r_["D"]) if g else None,
                 wall=min(g, key=lambda r_: r_["wall"]) if g else None, courses=len(rows), gated=len(g))
        w["ok"] = bool(g) and w["cover"]["cover"] >= .90 - 1e-9 and w["D"]["D"] <= .15 + 1e-9 and w["wall"]["wall"] >= .45 - 1e-9
        out_[nm] = w
    return dict(ok=all(v["ok"] for v in out_.values()), parts=out_)


def unbacked_starts(rr, sr, fps=None):
    """G7-support starts (25.10g): extrusion starts whose contact with (model course below U support top below) < .03."""
    zs = sorted(rr); fps = fps or {z: footprint(rr[z][0]) for z in zs}; szs = sorted(sr); spf = {}; out_ = []
    for i, z in enumerate(zs):
        if i == 0: continue
        zb = zs[i - 1]
        sup = [w for w in szs if zb - 1e-6 <= w < z - 1e-6]
        if sup and sup[-1] not in spf: spf[sup[-1]] = footprint(sr[sup[-1]][0])
        base = fps[zb].union(spf[sup[-1]]) if sup else fps[zb]
        prev = None
        for q in rr[z][0]:
            if (prev is None or prev[5:7] != q[3:5]) and contact(q, base) < .03: out_.append((z, q[0], tuple(np.round(q[3:5], 3))))
            prev = q
    return out_


C21 = Path("/Users/stanvasilyev/projects/pet/3d_design/Boeing747")
C21GEO = json.loads((C21 / "data/geometry.json").read_text())
TT = {"Wing": (90.05, -15.567, 1.155), "Body": (98.75, -5.435, 1.155)}


def features(fam):
    """C21 P1 features present on the kit leg (aircraft frame of Gear_L_<fam>) + strut and key axes."""
    T = TT[fam]; out_ = []
    for f in C21GEO["gear_features"]:
        if f["group"] != "Gear_L_" + fam or f["feature"] == "Tilt positioner": continue
        rows = json.loads(f["axis"]) if isinstance(f["axis"], str) else f["axis"]
        out_.append(dict(feature=f["feature"], kind=f["kind"], y0=f["y0"], rows=rows))
    ys = np.round(np.arange(-.95, .9501, .02), 3)
    out_.append(dict(feature="Strut (oleo)", kind="round", y0=T[1], rows=[[float(y + T[1]), T[0], 2.4 + T[2], T[0], 8.7 + T[2]] for y in ys if abs(y) <= .64]))
    out_.append(dict(feature="Key", kind="prismatic", y0=None, rows=[[float(y + T[1]), T[0], 9.15 + T[2], T[0], 10.55 + T[2]] for y in ys]))
    return out_


def chord_report(fps, zh, fam, hand, ox, oy, shift=(0, 0)):
    """C21 P1 chord on deposited footprints fps {z: polygon} (bed frame of the kit leg)."""
    T = TT[fam]; sgn = 1 if hand == "L" else -1
    res = []
    for f in features(fam):
        recs = []
        rows = f["rows"]; ry = np.array([r[0] for r in rows])
        for z, h in zh.items():
            plane = z - h / 2; ay = plane - 2.155 + T[1]
            j = int(np.abs(ry - ay).argmin())
            if abs(ry[j] - ay) > .0101: continue
            core = abs(plane - (f["y0"] - T[1] + 2.155)) <= .13 if f["kind"] == "round" else True
            if not core: continue
            _, x0, z0, x1, z1 = rows[j]
            A = np.array([x0 - T[0] + ox, sgn * -(z0 - T[2]) + oy]) + shift; B = np.array([x1 - T[0] + ox, sgn * -(z1 - T[2]) + oy]) + shift
            d = B - A; L = np.linalg.norm(d)
            if L < 1e-6: continue
            d /= L; nv = np.array([-d[1], d[0]])
            m = fps.get(z)
            if m is None or m.is_empty: continue
            m = m.buffer(.005, quad_segs=4).buffer(-.005, quad_segs=4)
            for t in np.arange(.2 * L, .8 * L + 1e-9, .01):
                P = A + t * d
                line = LineString([P - 1.5 * nv, P + 1.5 * nv])
                cut = line.intersection(m)
                pc = Point(P); v = 0.
                for g in sh.get_parts(cut):
                    if g.distance(pc) < 1e-7: v = g.length
                recs.append((v, z, tuple(np.round(P, 3))))
        w = min(recs) if recs else (0, None, None)
        res.append(dict(feature=f["feature"], kind=f["kind"], samples=len(recs), layers=sorted({r[1] for r in recs}), min=round(w[0], 4), at=w[1:],
                        median=round(float(np.median([r[0] for r in recs])), 3) if recs else 0))
    return res


def leg_rr(roads, k, support=False):
    return {z: (r, r[0][-1]) for (j, z, s), r in roads.items() if j == k and s == support}



# ---------------- §25.11c G7 = C21 parity (identical method on the kit leg and the C21 gear unit) ----------------
PARTS_STOCK = {"Wing": ["Keyedoleo0", "Seatingshoulder1", "Oleo2", "Gland3", "Piston", "Link", "Eye", "Dragbrace4", "Sidebrace5", "Sidebracerod6", "Boss", "Door12", "Doorweb7", "Doorweb8"],
               "Body": ["Keyedoleo0", "Seatingshoulder1", "Oleo2", "Gland3", "Piston", "Link", "Eye", "Dragbrace4", "Sidebrace5", "Sidebracerod6", "Boss", "Door13", "Doorweb7", "Doorweb8", "Steeringcollar9"]}
_STOCK = {}


def stock_mesh(fam):
    """run262 leg stock (manifold union of the leg parts), local frame."""
    if fam not in _STOCK:
        import manifold3d as mf
        ms = [tm.load(Path("c25-run262") / f"L_{fam}" / f"leg-{q}.stl") for q in PARTS_STOCK[fam]]
        U = mf.Manifold.batch_boolean([mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32))) for m in ms], mf.OpType.Add).to_mesh()
        _STOCK[fam] = tm.Trimesh(np.asarray(U.vert_properties)[:, :3], np.asarray(U.tri_verts), process=False)
    return _STOCK[fam]


def float_peel(rr, sr, fps, pt=None):
    """§25.13: with a two-object weld each object's support is its own stream (E's supports print at independent .26 layers,
    L's on the .12 grid); a piece is floating only against its own object's support below (and the model below)."""
    objs = sorted({LINE_OBJ.get(q[0]) for z in sr for q in sr[z][0]} - {None}, key=str)
    if WELD and len(objs) > 1:
        # support roads printed outside object labels: the stream that has labelled support on the same course; if both, the one
        # whose labelled support footprint at that course is nearest (logged count)
        own = {}
        for z in sr:
            lab = {o: [q for q in sr[z][0] if LINE_OBJ.get(q[0]) == o] for o in objs}
            lab = {o: v for o, v in lab.items() if v}
            for q in sr[z][0]:
                if LINE_OBJ.get(q[0]) is not None: own[q[0]] = LINE_OBJ[q[0]]; continue
                if len(lab) == 1: own[q[0]] = next(iter(lab))
                elif lab:
                    P = LineString([q[3:5], q[5:7]])
                    own[q[0]] = min(lab, key=lambda o: footprint(lab[o]).distance(P))
                else: own[q[0]] = objs[-1]
        fl, pe, wo = [], [], 0.
        for o in objs:
            so = {z: ([q for q in sr[z][0] if own.get(q[0]) == o], sr[z][1]) for z in sr}
            so = {z: v for z, v in so.items() if v[0]}
            a, b, c = _float_peel(rr, so, fps, pt); pe += b; wo = max(wo, c)
        return float_phys(rr, sr, pt), pe, wo
    a, b, c = _float_peel(rr, sr, fps, pt)
    return float_phys(rr, sr, pt), b, c


def float_phys(rr, sr, pt=None):
    """§25.14a floating (kit and C21 identically): a support piece occupying [z-h, z] is floating unless a deposit of any stream
    (support of either object, or model) occupies its bottom plane z-h (a layer [z'-h', z'] with z'-h' < z-h+1e-6 <= z'+1e-6),
    overlapping it by >= .03 x .03 mm. First plate layer pieces rest on the bed."""
    lay_ = [(z, h, footprint(r)) for z, (r, h) in list(sr.items()) + list(rr.items())]
    z0 = min(z - h for z, h, _ in lay_); out_ = []
    for z, (r, h) in sorted(sr.items()):
        bot = z - h
        if bot <= z0 + 1e-6: continue
        below = sh.union_all([f for z_, h_, f in lay_ if z_ - h_ < bot - 1e-6 and bot <= z_ + 1e-6 and not f.is_empty])
        so_ = {}
        for q in r: so_.setdefault("E" if str(LINE_OBJ.get(q[0])).endswith("~E") else ("L" if LINE_OBJ.get(q[0]) else "?"), []).append(q)
        so_ = {o: footprint(v) for o, v in so_.items()}
        for piece in sh.get_parts(footprint(r)):
            if piece.area < 1e-6: continue
            if piece.intersection(below).area < .03 * .03:
                tag = max(so_, key=lambda o: so_[o].intersection(piece).area) if WELD else ""
                out_.append((z, round(piece.area, 4)) + ((round(float(piece.distance(pt)), 3),) if pt is not None else ()) + ((tag,) if WELD else ()))
    return out_


def _float_peel(rr, sr, fps, pt=None):
    """floating support pieces and support-bead release (peel) against the model below (the G7 method)."""
    zs_model = sorted(rr); allz = sorted(set(zs_model) | set(sr))
    model_below = Polygon(); sup_prev = Polygon(); floating = []; peel = []; worst = 0.
    for i, z in enumerate(allz):
        sup = footprint(sr[z][0]) if z in sr else Polygon()
        for piece in sh.get_parts(sup):
            if piece.area < 1e-6: continue
            if z > allz[0] + 1e-9 and piece.intersection(sup_prev).area < .03 * .03 and piece.intersection(model_below).area < 1e-6:
                floating.append((z, round(piece.area, 4)) + ((round(float(piece.distance(pt)), 3),) if pt is not None else ()))
        if z in sr and not model_below.is_empty:
            for q in sr[z][0]:
                cap = LineString([q[3:5], q[5:7]]).buffer(q[2] / 2, quad_segs=8)
                if cap.intersection(model_below).area <= 1e-6: continue
                found = None; live = set(range(24))
                for t in np.arange(.015, .3601, .015):
                    for th in sorted(live):
                        dx, dy = t * math.cos(math.radians(15 * th)), t * math.sin(math.radians(15 * th))
                        moved = sh.affinity.translate(cap, dx, dy)
                        if z in fps and moved.intersection(fps[z]).area > 1e-6: live.discard(th)
                        elif moved.intersection(model_below).area <= 1e-6:
                            found = round(float(t), 3); break
                    if found or not live: break
                peel.append((found, z, q[0]))
                if found: worst = max(worst, found)
        if not sup.is_empty: sup_prev = sup
        if z in fps: model_below = model_below.union(fps[z])
    return floating, peel, worst


def layer_grid(raw):
    """every printed layer of the plate {top z: height} from the G-code (a course missing from one object still counts)."""
    out_ = {}; zc = None
    for l in raw:
        if l.startswith("; Z_HEIGHT:"): zc = round(float(l.split(":")[1]), 4)
        elif l.startswith("; LAYER_HEIGHT:") and zc is not None: out_[zc] = float(l.split(":")[1]); zc = None
    return out_


def g7_measure(rr, sr, k, pt, pivot, M3, t3, legm, fam, hand, grid=None):
    """§25.11c: one unit (kit leg or C21 gear unit), identical zones: run262 leg parts (core_e sections, coverage + void D),
    G7-class support starts (outside the G6 eye/frustum r<=.95 and piston zones, inside the run262 leg stock section +.05,
    contact with model-below U support-below < .03), floating support pieces, support release."""
    zs = sorted(rr); fps = {z: footprint(rr[z][0]) for z in zs}; zh = {z: rr[z][1] for z in zs}
    if grid:   # coverage on every plate course (a deleted/missing course is coverage 0, not skipped)
        lo_, hi_ = min(zs), max(zs)
        zg = {z: h for z, h in grid.items() if lo_ - 1e-6 <= z <= hi_ + 1e-6}
        ce = core_e({z: fps.get(z, Polygon()) for z in zg}, zg, k, None, xf=(M3, t3, legm))
    else:
        ce = core_e(fps, zh, k, None, xf=(M3, t3, legm))
    st = stock_mesh(fam); stb = tm.Trimesh(np.einsum("ij,nj->ni", M3, st.vertices) + t3, st.faces, process=False)
    ox, oy = pt.x, pt.y; zone = box(ox - 1, oy - 1, ox + 1, oy + 1); zmax = pivot + .275 + .13
    szs = sorted(sr); spf = {}; starts = []
    for i, z in enumerate(zs):
        if i == 0: continue
        zb = zs[i - 1]
        sup = [w for w in szs if zb - 1e-6 <= w < z - 1e-6]
        if sup and sup[-1] not in spf: spf[sup[-1]] = footprint(sr[sup[-1]][0])
        base = fps[zb].union(spf[sup[-1]]) if sup else fps[zb]
        ssec = None; prev = None
        for q in rr[z][0]:
            if prev is not None and prev[5:7] == q[3:5]: prev = q; continue
            prev = q
            P = Point(q[3:5]); rho = P.distance(pt); lz = (oy - q[4]) if hand == "L" else (q[4] - oy)
            if (rho <= .95 and z <= zmax) or (z <= zmax and zone.contains(P) and lz <= 1.0): continue
            if WELD and rho <= WELD["Rc"] + .10: continue   # §25.13d: G7 on L outside Rc+.10 (C21 measured identically)
            if contact(q, base) >= .03: continue
            if ssec is None: ssec = section(stb, z - rr[z][1] / 2).buffer(.05)
            if ssec.contains(P): starts.append((z, q[0], tuple(np.round(q[3:5], 3))))
    sfp = {z: fps.get(z, Polygon()) for z in sr}
    floating, peel, worst = float_peel(rr, sr, fps, pt)
    if not k.startswith("Leg_"): floating = [f_[:3] for f_ in floating]   # C21 units: one stream, every piece counts
    floating_E = [f_ for f_ in floating if len(f_) > 3 and f_[3] == "E"]   # §25.14a: E frozen at 11j (approved); parity on L
    floating = [f_ for f_ in floating if not (len(f_) > 3 and f_[3] == "E")]
    parts = {n: dict(cover=v["cover"]["cover"] if v["cover"] else None, D=v["D"]["D"] if v["D"] else None,
                     straddle=bool(v["D"] and v["D"].get("straddle")),
                     cover_at=v["cover"]["z"] if v["cover"] else None, D_at=v["D"]["z"] if v["D"] else None) for n, v in ce["parts"].items()}
    return dict(parts=parts, starts=len(starts), start_list=starts[:20], floating=len(floating), floating_list=floating[:10],
                floating_near=[f_ for f_ in floating if f_[2] <= 1.2], floating_E=floating_E, release_max=worst, unreleased=len([q for q in peel if q[0] is None]), peel=len(peel), core_e_ok=ce["ok"])


def parity(kit, ref):
    """§25.11c fail only if worse than C21 by: void D +.05, coverage -5 points, starts +1/unit (each released <= .36), floating 0."""
    why = []
    for n, v in kit["parts"].items():
        r = ref["parts"].get(n)
        if r is None or r["cover"] is None or v["cover"] is None: continue
        mD = .05 + (.05 if v.get("straddle") else 0.)   # §25.13d straddling element: +.05 on D
        if v["D"] > r["D"] + mD + 1e-9: why.append(f"{n} D {v['D']}@{v['D_at']} > C21 {r['D']}+{mD:.2f}")
        if v["cover"] < r["cover"] - .05 - 1e-9: why.append(f"{n} cover {v['cover']}@{v['cover_at']} < C21 {r['cover']}-.05")
    if kit["starts"] > ref["starts"] + 1: why.append(f"support starts {kit['starts']} > C21 {ref['starts']}+1")
    rel = list(why)
    # §25.12b: floating supports at parity per unit with C21 (same method), none within R1.2 of the pivot axis, each released <= .36
    if kit["floating"] > ref["floating"]: why.append(f"floating {kit['floating']} > C21 {ref['floating']} {kit['floating_list'][:3]}")
    if kit.get("floating_near"): why.append(f"floating within R1.2 of the pivot {kit['floating_near'][:3]}")
    if kit["unreleased"] or kit["release_max"] > .36 + 1e-9: why.append(f"release unreleased {kit['unreleased']} max {kit['release_max']}")
    return dict(ok=not why, why=why, relative_ok=not rel, absolute=[w for w in why if w not in rel])


C21DIR = Path("/Volumes/BigMac_Ext/copilot_tmp/antares_tmp/c25-kit/c21g")


def c21_parity(r21, C21LAY, grid=None):
    """C21 gear units measured by g7_measure; cached in c21g/c21parity.json."""
    f = C21DIR / ("c21parity_v14.json" if not WELD else f"c21parity_v14_weld{WELD['Rc']:.2f}.json")
    if f.exists(): return json.loads(f.read_text())
    out_ = {}
    for g in ("Gear_L_Wing", "Gear_L_Body", "Gear_R_Wing", "Gear_R_Body"):
        fam = g.split("_")[2]; hand = g.split("_")[1]
        R21 = np.array(C21LAY[g]["rot"]); off = np.array(C21LAY[g]["offset"])
        T = np.array(TT[fam]) * [1, 1 if hand == "L" else -1, 1]
        mir = np.diag([1, -1 if hand == "R" else 1, 1])
        M3 = R21 @ mir; t3 = R21 @ T + off; pv = t3
        st = stock_mesh(fam); legm = tm.Trimesh(np.einsum("ij,nj->ni", M3, st.vertices) + t3, st.faces, process=False)
        rm = {z: (r, r[0][-1]) for (j, z, s_), r in r21.items() if j == g and not s_}
        rs = {z: (r, r[0][-1]) for (j, z, s_), r in r21.items() if j == g and s_}
        out_[g] = g7_measure(rm, rs, g, Point(pv[0], pv[1]), pv[2], M3, t3, legm, fam, hand, grid)
        out_[g]["pivot_bed"] = pv.tolist()
        print("C21 parity", g, json.dumps({a: out_[g][a] for a in ("parts", "starts", "floating", "release_max", "unreleased")}, default=float), flush=True)
    f.write_text(json.dumps(out_, default=float, indent=1))
    return out_

if __name__ == "__main__":
    _lay = json.loads((D / "slice/layout.json").read_text())
    _excl = next((float(a_.split("=")[1]) for a_ in sys.argv if a_.startswith("--excl=")), None)   # §25.14b: uncut leg measured like L
    if any("weld" in v_ for v_ in _lay.values()) or _excl:
        WELD = dict(Rc=_excl or float(next(v_ for v_ in _lay.values() if "weld" in v_)["weld"]["Rc"]))
        print("§25.13 weld plate: G7 parity on L outside R", WELD["Rc"] + .10, "; floating per object support stream")
    lay = {k_: v_ for k_, v_ in _lay.items() if "~" not in k_}
    raw, roads = load_roads(D)
    # support roads outside object labels -> nearest leg by bounds
    for (j, z, s), r in list(roads.items()):
        if j is None:
            for q in r:
                x = (q[3] + q[5]) / 2
                k = min(lay, key=lambda k: abs(x - (lay[k]["bounds"][0] + lay[k]["bounds"][2]) / 2))
                roads[k, z, True].append(q)
            del roads[j, z, s]
    report = {}; ok_all = True
    C21LAY = json.loads((C21 / "data/layout.json").read_text())
    raw21, r21 = load_roads(Path("/Volumes/BigMac_Ext/copilot_tmp/antares_tmp/c25-kit/c21g")); grid21 = layer_grid(raw21); GRID = layer_grid(raw)
    # §25.13 weld fix: the eye object's independent support layers (.26 steps) add support-only plate layers (e.g. 1.50 h .10, then 1.52
    # h .02). Coverage is gated on MODEL courses: the grid is every z where any leg object on the plate prints model roads, with the model
    # step as height (a course missing from one leg still counts as 0 because the other leg prints it).
    _mz = sorted({z for (j_, z, s_) in roads if not s_})
    GRID_ALL = GRID; GRID = {z: round(z - (_mz[i - 1] if i else 0.), 4) for i, z in enumerate(_mz)}
    print("grid: plate layers", len(GRID_ALL), "model courses", len(GRID), "support-only layers dropped", sorted(set(GRID_ALL) - set(GRID))[:12])
    for (j, z, s_), r in list(r21.items()):   # C21 support roads without an object label -> nearest gear unit by bounds (same as P4)
        if j is None and s_:
            for q in r:
                x, y = (q[3] + q[5]) / 2, (q[4] + q[6]) / 2
                kk = min((g for g in C21LAY if g.startswith("Gear_")), key=lambda g: (lambda b: max(b[0] - x, x - b[2], 0) + max(b[1] - y, y - b[3], 0))(C21LAY[g]["bounds"]))
                r21[kk, z, True].append(q)
            del r21[j, z, s_]
    C21STARTS = {}
    # C21 same-method chord minima (measured in the pilot-1 audit on the shipped C21 Gear_L_* deposit)
    C21REF = {"Wing": {'Torque link upper arm': 0.46, 'Torque link lower arm': 0.46, 'Side brace': 0.4325, 'Torque link pin boss': 0.5403,
                       'Piston': 0.46, 'Drag brace': 0.46, 'Strut (oleo)': 1.241, 'Key': 0.8641},
              "Body": {'Torque link upper arm': 0.46, 'Torque link lower arm': 0.46, 'Side brace': 0.3144, 'Torque link pin boss': 0.5445,
                       'Piston': 0.46, 'Drag brace': 1.8971, 'Steering collar': 0.7807, 'Strut (oleo)': 0.8616, 'Key': 0.0}}
    C21P = c21_parity(r21, C21LAY, grid21)
    if "--parity-controls" in sys.argv:   # §25.11c controls: C21 identity PASSES; this pilot with the z1.88 course deleted FAILS
        for g, v in C21P.items():
            pc = parity(v, v); assert pc["relative_ok"], pc
            print(f"PARITY CONTROL C21 identity {g}: relative clauses PASS (as required); absolute clauses {'PASS' if pc['ok'] else 'FAIL ' + str(pc['absolute'])}"
                  + ("" if pc["ok"] else " -> FINDING: C21 itself violates the absolute clause; kept absolute for the kit (not weakened)"))
        for k in lay:
            fam = "Wing" if "Wing" in k else "Body"; hand = k.split("_")[1]
            ox, oy, pivot = lay[k]["offset"]
            rr = leg_rr(roads, k); sr = leg_rr(roads, k, True)
            gone = [z for z in rr if abs(z - 1.88) < 1e-6]
            rr = {z: v for z, v in rr.items() if z not in gone}
            mir = np.diag([1, -1 if hand == "R" else 1, 1])
            m_ = g7_measure(rr, sr, k, Point(ox, oy), pivot, np.array(lay[k]["rot"]) @ mir, np.array(lay[k]["offset"]), bed_mesh(D, k, lay), fam, hand, GRID)
            pc = parity(m_, C21P[f"Gear_{hand}_{fam}"])
            assert not pc["ok"] and any("@1.88" in w for w in pc["why"]), (k, pc)   # the deleted course itself must be flagged
            print(f"NEGATIVE CONTROL OK G7 parity {k} with course z1.88 deleted ({len(gone)}): FAIL {pc['why'][:4]}")
        sys.exit(0)
    if "--core-only" in sys.argv:   # 25.10e controls on earlier pilots: core gate alone
        res = {}
        for k in lay:
            rr = leg_rr(roads, k); zs = sorted(rr)
            ce = core_e({z: footprint(rr[z][0]) for z in zs}, {z: rr[z][1] for z in zs}, k, lay)
            res[k] = ce
            print(f"{k}: G7-core(e) {'PASS' if ce['ok'] else 'FAIL'} " + "; ".join(f"{n} cov {v['cover']['cover'] if v['cover'] else None}@{v['cover']['z'] if v['cover'] else None} D {v['D']['D'] if v['D'] else None}@{v['D']['z'] if v['D'] else None} wall {v['wall']['wall'] if v['wall'] else None} {'ok' if v['ok'] else 'FAIL'}" for n, v in ce['parts'].items()))
        (D / "core_e.json").write_text(json.dumps(res, default=float, indent=1))
        print("CORE-E", "PASS" if all(v["ok"] for v in res.values()) else "FAIL")
        sys.exit(0)
    for k in lay:
        ox, oy, pivot = lay[k]["offset"]; pt = Point(ox, oy)
        mesh = bed_mesh(D, k, lay)
        rr = leg_rr(roads, k); sr = leg_rr(roads, k, True)
        zs = sorted(rr)
        # ---- G3 ----
        gl = geo.get("legs", {}).get(k, {}); OTR = gl.get("overtravel", 0.) or 0.
        G3 = g3(rr, pt, pivot, ot=OTR)
        # ---- G6 (zone: |x'|,|y'| <= 1.0 about the axis, bed z <= eye top + 1 layer) ----
        zone = box(ox - 1, oy - 1, ox + 1, oy + 1)
        zmax = pivot + .275 + .13
        fps = {z: footprint(rr[z][0]) for z in zs}
        starts = []; voids = []; steps = []; prof = {}; step_ctl = []
        otz_ = [z for z in zs if pivot - .355 < z - rr[z][1] / 2 < pivot - .275]
        ang = np.linspace(0, 2 * math.pi, 1440, endpoint=False)
        for i, z in enumerate(zs):
            if z > zmax: continue
            r, h = rr[z]; mid = z - h / 2
            c = section(mesh, mid).intersection(zone)
            m = fps[z]
            voids += [(v, z) for v in holes(m.intersection(zone), c)]
            # 25.10 run 5 finding: a course missing outright is not an interior hole. Uncovered CAD inside r .90 about the axis
            # (eye/frustum/pedestal, round faces) counts as a void too; inscribed D as in holes().
            for v in sh.get_parts(c.intersection(pt.buffer(.90, 256)).difference(m)):
                if v.area > .0019 and not v.buffer(-.025).is_empty: voids.append((disk(v), z, "uncovered"))
            prev = None
            # radial outer profile of the eye/pedestal (first solid run along each ray)
            def rays(poly):
                rad = np.full(len(ang), np.nan)
                near = poly.intersection(pt.buffer(1.05, 128))
                for a_i, a in enumerate(ang):
                    ray = LineString([(ox, oy), (ox + 1.05 * math.cos(a), oy + 1.05 * math.sin(a))])
                    seg = ray.intersection(near)
                    parts = sorted(sh.get_parts(seg), key=lambda s: Point(ox, oy).distance(s)) if not seg.is_empty else []
                    if parts:
                        end = max(Point(ox, oy).distance(Point(p)) for p in parts[0].coords)
                        rad[a_i] = end if end < .93 else np.nan
                return rad
            prof[z] = rays(m)
            # §25.11 run 7: the frustum step is measured only where the course's CAD outer radius is the eye/frustum (< .93);
            # where the CAD runs on past .93 (eye-piston junction, 247-293 deg) the deposit's first run ends at internal wall
            # boundaries and is not the frustum profile (that overhang is gated by the G6-piston start backing).
            cadp = rays(c); prof[z] = np.where(np.isfinite(cadp), prof[z], np.nan)
            if i and zs[i - 1] in prof:
                d = prof[z] - prof[zs[i - 1]]
                if np.isfinite(d).any():
                    j = int(np.nanargmax(d)); steps.append((float(d[j]), z, float(np.degrees(ang[j])), float(prof[z][j])))
                if zs[i - 1] in otz_ and not step_ctl:   # control: the over-travel course eroded .07 under the eye -> step must FAIL
                    dc = prof[z] - np.where(np.isfinite(prof[zs[i - 1]]), rays(fps[zs[i - 1]].buffer(-.07)), np.nan)
                    if np.isfinite(dc).any(): step_ctl.append((float(np.nanmax(dc)), z))
        # support touching the protected eye/pedestal/bore column
        prot_below = Polygon(); touch = []
        for z in zs:
            mid = z - rr[z][1] / 2
            sup = footprint(sr.get(z, ([], 0))[0]) if z in sr else Polygon()
            if not sup.is_empty and not prot_below.is_empty:
                a = sup.intersection(prot_below).area
                if a > 1e-6: touch.append((round(a, 5), z))
            if not sup.is_empty:
                lat = section(mesh, mid).intersection(pt.buffer(.90, 128))
                a = sup.intersection(lat.buffer(.02)).area if not lat.is_empty else 0
                if a > 1e-6: touch.append((round(a, 5), z, "lateral"))
            if mid <= pivot + .30:
                sec = section(mesh, mid).intersection(pt.buffer(.90, 128)).union(pt.buffer(.40, 64))
                prot_below = prot_below.union(sec)
        # §25.9c starts, whole leg: backing = model course below U support top below (13.8 / 842 union)
        szs = sorted(sr); spf = {}; bridges = []; bridge_ctl = []
        for i, z in enumerate(zs):
            if i == 0: continue
            zb = zs[i - 1]
            sup = [w for w in szs if zb - 1e-6 <= w < z - 1e-6]
            if sup and sup[-1] not in spf: spf[sup[-1]] = footprint(sr[sup[-1]][0])
            base = fps[zb].union(spf[sup[-1]]) if sup else fps[zb]
            chains = []
            for q in rr[z][0]:
                if chains and chains[-1][-1][5:7] == q[3:5]: chains[-1].append(q)
                else: chains.append([q])
            for ch in chains:
                q = ch[0]
                P = Point(q[3:5]); rho = P.distance(pt)
                lz = (oy - q[4]) if "_L_" in k else (q[4] - oy)
                cls = "G6-eye/bore/frustum" if rho <= .95 and z <= zmax else ("G6-piston" if z <= zmax and zone.contains(P) and lz <= 1.0 else "G7-support")
                cm = contact(q, base); cmod = contact(q, fps[zb])
                mid = z - rr[z][1] / 2
                if cm < .03 and cls.startswith("G6") and rho <= .30 and mid < pivot - .615:
                    br = column_bridge(q, ch, fps[zb], pt)
                    bridges.append(dict(z=z, line=q[0], at=tuple(np.round(q[3:5], 3)), **br))
                    if br["ok"]: cls += "-bridge13.8"
                    if not bridge_ctl:   # 25.10d control: same start over a D .30 void (pilot 3 size) cut into the course below
                        cut = fps[zb].difference(Point(q[3:5]).buffer(.15, 128))
                        bridge_ctl.append(column_bridge(q, ch, cut, pt))
                starts.append((round(cm, 4), z, q[0], tuple(np.round(q[3:5], 3)), cls, round(cmod, 4)))
        bad = [s_ for s_ in starts if s_[0] < .03 and not s_[4].endswith("bridge13.8")]
        G6_starts = [s_ for s_ in starts if s_[4].startswith("G6")]; G7_starts = [s_ for s_ in starts if s_[4].startswith("G7")]
        G6 = dict(starts=len(G6_starts), starts_unbacked=[s_ for s_ in G6_starts if s_[0] < .03 and not s_[4].endswith("bridge13.8")], bridges=bridges,
                  bridge_control=bridge_ctl, relief=relief_gate(rr, pt, pivot, mesh, gl or None), start_min=min(G6_starts)[:5] if G6_starts else None,
                  g7_starts=len(G7_starts), g7_unbacked=[s_ for s_ in G7_starts if s_[0] < .03],
                  starts_on_support=[s_ for s_ in starts if s_[0] >= .03 and s_[5] < .03][:50], void_max=max(voids, default=(0, None)),
                  step_max=max(steps, default=(0,)), support_touch=touch)
        # §25.11b: the over-travel course present (uncovered D <= .050) and the eye start at the first eye course backed >= .030
        otz = [z for z in zs if pivot - .355 < z - rr[z][1] / 2 < pivot - .275]
        eyez = min((z for z in zs if z - rr[z][1] / 2 > pivot - .275), default=None)
        G6["ot_course"] = dict(z=otz, D_uncovered=max((v_[0] for v_ in voids if len(v_) > 2 and v_[1] in otz), default=0.),
                               present=all(fps[z].intersection(pt.buffer(.80)).area > .2 for z in otz) and bool(otz))
        G6["eye_start"] = dict(z=eyez, min_contact=min((s_[0] for s_ in G6_starts if s_[1] == eyez), default=None))
        starts = G6_starts
        G6["ok"] = bool(G6["ot_course"]["present"] and not G6["starts_unbacked"] and G6["relief"]["ok"] and max(v_[0] for v_ in voids or [(0,)]) <= .05 and G6["step_max"][0] <= .135 and not touch)
        # ---- G7 leg: supports, cores, foot ----
        model_below = Polygon(); sup_prev = Polygon(); floating = []; peel = []; worst_shift = 0.
        allz = sorted(set(zs) | set(sr)); fps.update({z: footprint(rr[z][0]) for z in zs if z not in fps})
        zs_model = zs; zs = allz
        for i, z in enumerate(zs):
            sup = footprint(sr[z][0]) if z in sr else Polygon()
            for piece in sh.get_parts(sup):
                if piece.area < 1e-6: continue
                if z > zs[0] + 1e-9 and piece.intersection(sup_prev).area < .03 * .03 and piece.intersection(model_below).area < 1e-6:
                    floating.append((z, round(piece.area, 4)))
            if z in sr and not model_below.is_empty:
                for q in sr[z][0]:
                    cap = LineString([q[3:5], q[5:7]]).buffer(q[2] / 2, quad_segs=8)
                    if cap.intersection(model_below).area <= 1e-6: continue
                    found = None; live = set(range(24))
                    for t in np.arange(.015, .3601, .015):
                        for th in sorted(live):
                            dx, dy = t * math.cos(math.radians(15 * th)), t * math.sin(math.radians(15 * th))
                            moved = sh.affinity.translate(cap, dx, dy)
                            if z in fps and moved.intersection(fps[z]).area > 1e-6: live.discard(th)
                            elif moved.intersection(model_below).area <= 1e-6:
                                found = round(float(t), 3); break
                        if found or not live: break
                    peel.append((found, z, q[0]))
                    if found: worst_shift = max(worst_shift, found)
            if not sup.is_empty: sup_prev = sup
            if z in fps: model_below = model_below.union(fps[z])
        zs = zs_model
        fam = "Wing" if "Wing" in k else "Body"; hand = k.split("_")[1]
        zh = {z: rr[z][1] for z in zs}
        cores = chord_report(fps, zh, fam, hand, ox, oy)
        core_min = min(((c['min'], c['feature'], c['at']) for c in cores), default=(0,))
        zs = zs_model
        # foot: first layer covers the designed bed section and the column disc
        z0 = zs[0]; first = fps[z0]; des0 = section(mesh, rr[z0][1] / 2)
        col = pt.buffer(.30, 128)
        foot = dict(z=z0, cover_section=round(first.intersection(des0).area / des0.area, 4),
                    cover_column=round(first.intersection(col).area / col.area, 4), axis_on_bed=bool(first.covers(pt)))
        G7 = dict(floating=floating, peel_beads=len(peel), peel_unreleased=[p for p in peel if p[0] is None], peel_max=worst_shift,
                  core_min=core_min, cores=cores, foot=foot)
        # C21 reference (L hands): same chord on the shipped C21 Gear_L_<fam> deposit, same first-layer coverage
        if hand == "L":
            o21 = C21LAY["Gear_L_" + fam]["offset"]
            shift = (ox - TT[fam][0] - o21[0], oy + TT[fam][2] - o21[1])
            f21 = {z: sh.affinity.translate(footprint(r21[("Gear_L_" + fam, z, False)]), *shift) for z in zs if ("Gear_L_" + fam, z, False) in r21}
            G7["c21_chords"] = {c["feature"]: c["min"] for c in chord_report(f21, {z: zh[z] for z in f21}, fam, hand, ox, oy)}
            G7["c21_foot_cover"] = round(f21[zs[0]].intersection(des0.difference(pt.buffer(.35))).area / des0.difference(pt.buffer(.35)).area, 4)
            G7["foot"]["cover_section_ex_column"] = round(first.intersection(des0.difference(pt.buffer(.35))).area / des0.difference(pt.buffer(.35)).area, 4)
        G7["chords"] = {c["feature"]: (c["min"], c["samples"], c["median"]) for c in cores}
        ref = C21REF[fam]   # §25.9d: >= C21 - .05 on the same method (Wing strut 1.191, key .814); never below .4499 where C21 >= .4999
        G7["chord_gate"] = {c["feature"]: (c["min"], round(ref.get(c["feature"], .5) - .05, 4), c["min"] >= ref.get(c["feature"], .5) - .05 - 1e-9) for c in cores}
        G7["g7_unbacked_starts"] = G6["g7_unbacked"]
        # 25.10e core gate replaces the chord in ok (chord kept as information); 25.10g G7-support starts <= C21 per unit
        G7["core_e"] = core_e(fps, zh, k, lay)
        if fam not in C21STARTS:
            g = "Gear_L_" + fam
            r21m = {z: (r, r[0][-1]) for (j, z, s_), r in r21.items() if j == g and not s_}
            r21s = {z: (r, r[0][-1]) for (j, z, s_), r in r21.items() if j == g and s_}
            C21STARTS[fam] = len(unbacked_starts(r21m, r21s)) if r21s or r21m else None
        G7["g7_support_starts"] = dict(kit=len(G6["g7_unbacked"]), c21=C21STARTS[fam])
        # §25.11c: G7 = C21 parity (identical g7_measure on the kit leg and the C21 Gear_<hand>_<fam> unit); 25.10e info only
        mir = np.diag([1, -1 if hand == "R" else 1, 1])
        G7["kit_measure"] = g7_measure(rr, sr, k, pt, pivot, np.array(lay[k]["rot"]) @ mir, np.array(lay[k]["offset"]), mesh, fam, hand, GRID)
        G7["parity"] = parity(G7["kit_measure"], C21P[f"Gear_{hand}_{fam}"])
        G7["ok"] = bool(G7["parity"]["ok"] and foot["cover_column"] >= .97 and foot["axis_on_bed"])
        report[k] = dict(G3=G3, G6=G6, G7=G7)
        ok_all &= G3["ok"] and G6["ok"] and G7["ok"]
        print(f"{k}: G3 {'PASS' if G3['ok'] else 'FAIL'} wall {G3.get('wall',0):.4f} (>=.450) ovality {G3.get('ovality',9):.4f} (<=.038) "
              f"face {G3.get('face',9):.4f} (<=.030) depth {G3.get('depth')} (>=.630) floor past tip {G3.get('past_tip')} (>=.080) "
              f"floor_top {G3.get('floor_top')} open_top {G3.get('open_top')} first-course ovality {G3.get('first_above_floor',{}).get('ovality',9):.4f} "
              f"courses {len(G3.get('courses',[]))} eye {G3.get('eye_courses')}")
        print(f"  G6 {'PASS' if G6['ok'] else 'FAIL'} G6-class starts {G6['starts']} unbacked {G6['starts_unbacked'][:4]} min {G6['start_min']} (>=.030); G7-class starts {G6['g7_starts']} unbacked {len(G6['g7_unbacked'])} {G6['g7_unbacked'][:4]}; void {G6['void_max']} (<=.050) "
              f"step {G6['step_max']} (<=.135) support touching {len(touch)} {touch[:3]}")
        print(f"  G7 {'PASS' if G7['ok'] else 'FAIL'} floating {len(floating)} peel {G7['peel_beads']} beads, unreleased {len(G7['peel_unreleased'])}, "
              f"max shift {worst_shift:.3f} (<=.36); chord min {core_min} (>=.450); foot {foot}")
        print(f"     chord (information only, 25.10e) {G7['chord_gate']}")
        for sc in step_ctl:
            assert sc[0] > .135, sc
            print(f"  NEGATIVE CONTROL OK frustum step with the over-travel course eroded .07: step {sc[0]:.4f} at {sc[1]} (> .135) -> FAIL")
        print(f"  G6-relief {'PASS' if G6['relief']['ok'] else 'FAIL'} {[(c['z'], c['pieces'], c['r_in'], c['width']) for c in G6['relief']['courses']]} (one ring, width >= .40)")
        print(f"  G6-column bridges {[(b['z'], b['ok'], b['span'], b['land'], b['D'], b['enclosed']) for b in bridges]}")
        for b in bridge_ctl:
            assert not b["ok"], b
            print(f"  NEGATIVE CONTROL OK 25.10d column start over a D .30 void: D {b['D']} span {b['span']} land {b['land']} -> FAIL")
        print(f"  G7-core(e) {'PASS' if G7['core_e']['ok'] else 'FAIL'} " + "; ".join(f"{n} cov {v['cover']['cover'] if v['cover'] else None} D {v['D']['D'] if v['D'] else None} wall {v['wall']['wall'] if v['wall'] else None} {'ok' if v['ok'] else 'FAIL'}" for n, v in G7['core_e']['parts'].items()))
        km = G7["kit_measure"]; cm_ = C21P[f"Gear_{hand}_{fam}"]
        print(f"  G7-parity {'PASS' if G7['parity']['ok'] else 'FAIL'} starts {km['starts']} vs C21 {cm_['starts']} (+1), floating {km['floating']} (<= C21 {cm_['floating']}; within R1.2 {km.get('floating_near')}), release {km['release_max']} unreleased {km['unreleased']} (<=.36); "
              + "; ".join(f"{n} cov {v['cover']}/{cm_['parts'].get(n, {}).get('cover')} D {v['D']}/{cm_['parts'].get(n, {}).get('D')}" for n, v in km["parts"].items()) + f" why {G7['parity']['why']}")
        # §25.12b control: the same unit with C21's floating count kept but one piece moved inside R1.2 of the pivot must FAIL
        kc = dict(km); kc["floating"] = cm_["floating"]; kc["floating_near"] = [(pivot + .06, .5, .6)]
        assert not parity(kc, cm_)["ok"]
        print(f"  NEGATIVE CONTROL OK 12b floating piece at .6 from the pivot axis (count = C21 {cm_['floating']}) -> FAIL")
        print(f"  G6-overtravel course {G6['ot_course']} (present, D_uncovered <= .050); eye start {G6['eye_start']} (>= .030); G3 over-travel {G3.get('overtravel')}")
        if 'c21_chords' in G7: print(f"     C21 same-method chords {G7['c21_chords']} C21 first-layer cover {G7['c21_foot_cover']}")
        # ---- controls (each must FAIL) ----
        c_floor = g3(rr, pt, pivot, fill_below=pivot - .275)
        assert not c_floor["ok"], c_floor
        print(f"  NEGATIVE CONTROL OK G3 floor at -.275: depth {c_floor['depth']} past tip {c_floor['past_tip']} (fails .630/.080)")
        report[k]["controls"] = dict(floor=dict(depth=c_floor["depth"], past=c_floor["past_tip"]))
    (D / "leg25.json").write_text(json.dumps(report, default=float, indent=1))
    # G3 control: Run283 eye ovality with the same metric
    R283 = Path("c25-run283/coupon")
    sys.argv[1] = str(R283)
    lay283 = json.loads((R283 / "slice/layout.json").read_text())
    _, roads283 = load_roads(R283)
    worst = 0
    for k in lay283:
        if not k.endswith("_Eye"): continue
        x, y, h = lay283[k]["offset"]
        for (j, z, s), r in roads283.items():
            if j != k or s or not abs(z - .06 - h) < .275: continue
            m = footprint(r)
            hl = [Polygon(ring) for p in sh.get_parts(m) for ring in p.interiors if Polygon(ring).covers(Point(x, y))]
            if len(hl) == 1: worst = max(worst, spread(hl[0]))
    assert worst > .038, worst
    print(f"NEGATIVE CONTROL OK G3 Run283 eye ovality {worst:.6f} (> .038)")
    print("LEG GATES", "PASS" if ok_all else "FAIL")
