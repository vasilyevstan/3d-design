"""C36 L7: cut the two C35 stabilizers, retaining their installed facets.

Run once with the geometry Python: c36tail.py OUT. The ordered key fallbacks
are evaluated only on a rejected key. Never slice a rejected inventory.
Coordinates are installed mm, not table or print coordinates.
"""
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import sys

import manifold3d as mf
import numpy as np
import shapely as sh
import trimesh

from c35wing import BASE, HANDS, M, X, box, load, local, mesh, sha, union, world

STL = BASE / "stl"
AFT = "Fuselage_Aft"
SHELL = AFT + "_1_Alloy.stl"
PRIMARY = (.19, .25, 95.6822)
LONG = ((384., 396.),)
KEYS = (("rib", (380., 400.), .70), ("short", (382., 398.), .70),
        ("small", (382., 398.), .55))
B = .15
STATUS = []


def gate(label, ok, negatives, msg):
    assert len(negatives) and not any(negatives), (label, "CONTROL BROKEN", negatives)
    line = f"GATE {label} {'PASS' if ok else 'FAIL'} / NEGATIVE CONTROL OK: {msg}"
    STATUS.append(line)
    print(line, flush=True)
    return bool(ok)


def solid(t):
    v = np.ascontiguousarray(t.vertices, dtype=np.float64)
    f = np.ascontiguousarray(t.faces, dtype=np.uint64)
    m = M(mf.Mesh64(v, f))
    assert m.status() == mf.Error.NoError
    return m


def bevel(ring):
    """Diamond sweep in the local root plane, with circular corner mitres."""
    points = np.asarray(ring.simplify(1e-6).exterior.coords)
    tools = []
    for p, q in zip(points, points[1:]):
        dx, dy = q - p
        w = B * np.array([-dy, dx, 0.]) / np.hypot(dx, dy)
        diamond = np.array([w, [0, 0, B], -w, [0, 0, -B]])
        tools.append(M.hull_points(np.vstack((diamond + [*p, 0.], diamond + [*q, 0.]))))
    half = M.cylinder(B, B, 0., 32)
    cone = half + half.mirror((0., 0., 1.))
    return union(tools + [cone.translate((*p, 0.)) for p in points[:-1]])


@dataclass
class Cut:
    side: str
    plane: tuple
    original: object
    origin: np.ndarray
    basis: np.ndarray
    rim: object
    plate: object
    collar: object

    def center(self, x):
        u = (x - self.origin[0]) / self.basis[0, 0]
        cross = self.rim.intersection(sh.LineString([(u, -7), (u, 7)]))
        assert cross.geom_type == "LineString" and cross.length > 0
        return self.origin + np.r_[cross.centroid.coords[0], 0.] @ self.basis

    def part(self, m):
        return local(m, self.origin, self.basis)


def cut_tailplanes(parts, plane=PRIMARY, cached=()):
    """Separate only components 0 and 3; u increases with X, t with Z."""
    a, b, c = plane
    cuts = {}
    for side, h in HANDS.items():
        original = parts[3 if side == "R" else 0]
        assert np.min(h * original.vertices[:, 1]) > 2.4 and original.bounds[0, 0] > 370
        m = solid(original)
        n = np.array([a, h, b])
        n /= np.linalg.norm(n)
        t = np.array([0, -h*b, 1.]) / np.hypot(1, b)
        basis = np.array([h*np.cross(n, t), t, n])
        origin = np.array([390., h*(c-a*390.-b*47.), 47.])
        pose = local(m, origin, basis)
        ring, = pose.slice(0.).to_polygons()
        rim = sh.Polygon(ring)
        plate, collar = m.split_by_plane(n, n @ origin)
        if side not in cached:
            tool = world(bevel(rim), origin, basis)
            plate, collar = plate-tool, collar-tool
        cuts[side] = Cut(side, plane, original, origin, basis, rim, plate, collar)
    return cuts


def key_tool(cut, interval, pocket, length=1.50):
    """X-station loft on the *local* mean camber, half-width perpendicular
    to d. Advance along d from the camber point at each X, not from a
    single reference point (which would lose .19 mm in Y per mm of X).
    No aperture flare. Only the male tip receives the .15 x 45 chamfer.
    """
    h = HANDS[cut.side]
    d = np.array([0., h, 1.]) / np.sqrt(2.)
    e = np.array([0., -h, 1.]) / np.sqrt(2.)
    lo, hi = interval
    if pocket:
        lo, hi = lo-.15, hi+.15
    w = .85 if pocket else .70
    depth = length + (.50 if pocket else 0.)
    # The midline is piecewise linear, with breaks at the projected skin vertices.
    xs = cut.origin[0] + np.asarray(cut.rim.exterior.coords)[:, 0] * cut.basis[0, 0]
    knots = [lo, hi] if pocket else [lo, lo+B, hi-B, hi]
    xs = np.unique(np.r_[knots, xs[(xs > lo) & (xs < hi)]])

    def station(x):
        p = cut.center(x)
        bottom = [p + i*w*e - 1.2*d for i in (-1, 1)]
        if pocket:
            return bottom + [p + i*w*e + depth*d for i in (-1, 1)]
        step = min(B, x-lo, hi-x)
        return (bottom + [p + i*w*e + (depth-B)*d for i in (-1, 1)]
                + [p + i*(w-step)*e + (depth-B+step)*d for i in (-1, 1)])

    rings = [station(x) for x in xs]
    tool = union([M.hull_points(np.array(a+b)) for a, b in zip(rings, rings[1:])])
    # A .01 buried strip guarantees a Boolean union. Never extend a shank
    # out of the narrow collar into an adjacent livery volume.
    n = cut.basis[2]
    return tool.trim_by_plane(n, n @ cut.origin - .01)


def vtool(cut, span, height, rect=False):
    """Stations are X on the face, with square ends normal to the chord.
    Extend the flanks .02 into the collar, not out into the mating part.
    """
    lo, hi = span
    u, e, n = cut.basis
    breaks = cut.origin[0] + np.asarray(cut.rim.exterior.coords)[:, 0]*u[0]
    xs = np.unique(np.r_[lo, breaks[(lo < breaks) & (breaks < hi)], hi])
    if rect:
        profile = [[0., j*HANDS[cut.side], i*.7] for i in (-1, 1) for j in (-.02, .70)]
    else:
        profile = [i*(height+.02)*e-.02*n for i in (-1, 1)] + [height*n]
    rings = [cut.center(x)+np.array(profile) for x in xs]
    return union([M.hull_points(np.vstack([p,q])) for p,q in zip(rings,rings[1:])])


def add_tail_key(side, cuts, span, height):
    cut = cuts[side]
    rib = vtool(cut, span, height)
    groove = vtool(cut, (span[0]-.15,span[1]+.15), height+.212)
    collar, tail = cut.collar + rib, cut.plate - groove
    assert len(collar.decompose()) == len(tail.decompose()) == 1
    return collar, tail, rib, groove


def face(m, z):
    rings = sorted((sh.Polygon(p) for p in m.slice(z).to_polygons()), key=lambda p: -p.area)
    return rings[0], rings[1:]


def collar_widths(cut, plane):
    """Bound horizontal projection on the actual skin/body crease.
    Distance varies linearly on each edge. Clip at the S3 chord limits.
    """
    a, b, c = plane
    m, h = cut.original, HANDS[cut.side]
    f = m.face_adjacency
    q = m.face_normals
    y = q[f, 1]*h
    skin = f[np.arange(len(f)), y.argmax(axis=1)]
    v = m.vertices[m.face_adjacency_edges]
    crease = (abs(v[:, :, 1]).max(axis=1) < 13) & (y.min(axis=1) < -.4) & (y.max(axis=1) > -.25)
    widths = []
    for sign in (-1, 1):
        points = []
        for p, t in v[crease & (q[skin, 2]*sign > .5)]:
            points.extend(x for x in (p, t) if 373 <= x[0] <= 423)
            for x in (373., 423.):
                if min(p[0], t[0]) < x < max(p[0], t[0]):
                    points.append(p + (t-p)*(x-p[0])/(t[0]-p[0]))
        pts = np.asarray(points)
        assert pts[:, 0].min() < 374 and pts[:, 0].max() > 422
        widths.append(float(max(c - pts @ [a, h, b])))
    return widths


def shape(cut, collar, tail, body, untouched):
    h, side = HANDS[cut.side], cut.side
    a, b, c = cut.plane
    n = cut.basis[2]
    tag = f"G1 {side} "
    root = cut.part(tail)
    base, holes = face(root, 1e-7)
    mate, _ = face(cut.part(collar), -1e-7)
    # The actual planar facet vertices, not an intersection with the target plane.
    def residual(m, normal):
        s = mesh(m)
        # The vertical control's far tip is also vertical, with opposite normal.
        # Yaw-only: the tip chamfer on the stub has a 2.56 mm² facet
        # parallel to the 144 mm² collar. Select the actual mating facet
        # by area and orientation, never by its residual to the target.
        candidates = [f for f in s.facets if (s.face_normals[f] @ normal > 1-1.e-10).all()]
        mating = max(candidates, key=lambda f: s.area_faces[f].sum())
        assert s.area_faces[mating].sum() > 100.
        faces = s.triangles[mating]
        assert len(faces) > 20
        return np.abs((faces.reshape(-1, 3)-cut.origin) @ n).max()
    straight = np.array([0., h, 0.])
    before = solid(cut.original)
    planar = max(residual(collar, n), residual(tail, -n))
    wrong = residual(before.trim_by_plane(straight, 12.80), -straight)
    gate(tag+"TP-PLANE", planar <= .010, [wrong <= .010],
         f"residual {planar:.9f}; vertical {wrong:.5f}; root {base.area-sum(p.area for p in holes):.4f} mm²")
    # Fin and APU are outside the finite root footprint. An infinite plane
    # through the fin is not the body-to-cut clearance.
    def gaps(k):
        m = before.trim_by_plane(n, k / np.linalg.norm([a, 1., b]))
        return [m.min_gap(part, 4.) for part in body]
    gap, bad = gaps(c), gaps(95.36 if cut.plane == PRIMARY else c-.3222)
    gate(tag+"TP-BODY", untouched and min(gap) >= .15, [min(bad) >= .15],
         f"unchanged={untouched}, finite cut to Aft 6–9 {np.round(gap,6)}, shifted {np.round(bad,6)}")
    widths = collar_widths(cut, cut.plane)
    neg = collar_widths(cut, (0., 0., 12.80))
    limits = (1.50, 2.75) if cut.plane == PRIMARY else (1., 3.90)
    def within(w):
        return all(v <= cap for v, cap in zip(w, limits))
    gate(tag+"TP-STUB", within(widths), [within(neg)],
         f"lower/upper {np.round(widths,6)}, limit {limits}; vertical {np.round(neg,6)}")
    u = (422.5-cut.origin[0])/cut.basis[0, 0]
    section = sh.LineString([(u, -7), (u, 7)])
    raw = cut.rim.intersection(section).length
    land = min(ring.intersection(section).length for ring in (base, mate))
    width = raw-land
    def beveled(g, t):
        return abs(g-.30) <= .03 and t >= 1.10
    gate(tag+"TP-BEVEL", beveled(width, land), [beveled(raw-raw, raw)],
         f"V {width:.6f}, TE {land:.6f}; unbevelled 0/{raw:.6f}")
    v = cut.original.vertices
    groove = v[(v[:, 0] > 408.6) & (v[:, 0] < 409.5) & (abs(v[:, 1]) > 11.7) & (abs(v[:, 1]) < 12.3)]
    assert len(groove) >= 40
    elv = min((groove-cut.origin) @ n)
    bad = min(groove @ straight)-12.8
    gate(tag+"TP-ELV", elv >= 4., [bad >= 4.],
         f"actual inboard returns {elv:.5f}; vertical {bad:.5f}")


def wall(cut, tail, spans):
    """C35 L2 complement method: full pocket surface including the lip and
    closed end against the bevelled exterior, then separate mouth/.20 checks.
    """
    root = cut.part(tail)
    edge = max(12., max(abs(x-390.) for span in spans for x in span)+2.5)
    region = box([-edge, -7., 1.e-8], [edge, 7., 6.])
    voids = (region-root).decompose()
    holes, outside = [], []
    for v in voids:
        lo, hi = np.array(v.bounding_box()).reshape(2, 3)
        if lo[0] > -edge+.5 and hi[0] < edge-.5 and lo[1] > -6 and hi[1] < 6:
            holes.append(v)
        else:
            outside.append(v)
    samples = []
    for z in (1.e-6, .10, .20):
        rim, apertures = face(root, z)
        samples.append(min((p.distance(rim.exterior) for p in apertures), default=0.))
    if len(holes) != len(spans) or len(outside) not in (1,2):
        return (0., 0.), samples, len(holes)
    outside.sort(key=lambda v: v.bounding_box()[1])
    walls = tuple(min(v.min_gap(o, 3.) for v in holes) for o in outside)
    # Extended control reaches the leading edge where upper and lower
    # exterior merge. In this case report the common minimum, not zero.
    return (walls if len(walls)==2 else walls*2), samples, len(holes)


def station_witness(cut, span, depth):
    """Independent upper-wall bound at the aft corner of the tool. A single
    violating point is sufficient to disprove the minimum wall criterion.
    """
    h = HANDS[cut.side]
    x = span[1]+.15
    p = cut.center(x)
    q = p + np.array([0., h*(depth-.85), depth+.85])/np.sqrt(2.)
    segments = trimesh.intersections.mesh_plane(cut.original, X, [x, 0., 0.])
    upper = sh.MultiLineString(list(segments[:, :, 1:]))
    point = sh.Point(q[1:])
    roof = upper.intersection(sh.LineString([[q[1], p[2]], [q[1], 58.]]))
    assert not roof.is_empty
    signed = upper.distance(point) * np.sign(roof.bounds[3]-q[2])
    return dict(axis=p.tolist(), corner=q.tolist(), wall=float(signed))


def index(cut, other, rim, b):
    # Register the mid-chord and LE/TE direction. At X390 a hand swap
    # requires 180° roll about X to point outboard, hence reverses the
    # face slope just as a Z flip does. Measure the two planes on the
    # actual common, solid land (not the groove or a spanwise tip).
    a = cut.plane[0]
    p = cut.center(390.)
    q = other.center(390.)
    line = sh.LineString([(0., -7.), (0., 7.)])
    zs = [pt[1]*cut.basis[1,2]+cut.origin[2]-p[2]
          for pt in rim.intersection(line).coords]
    zs2 = [pt[1]*other.basis[1,2]+other.origin[2]-q[2]
           for pt in other.rim.intersection(line).coords]
    dz = min(max(zs), -min(zs2)-B)-.10
    assert dz > 1.1
    return 2*b*dz/np.linalg.norm([a, 1., b])


def underside(cut, tool):
    n = cut.basis[2]
    t = mesh(tool)
    # Exclude the square chordwise ends and the buried base. Each
    # surviving triangle must be on the lower exposed flank.
    mask = ((t.face_normals @ cut.basis[1] < -.3) & (t.face_normals[:,2] < 0.)
            & (t.area_faces > 1.e-10))
    assert t.area_faces[mask].sum() > 10.
    return float(np.degrees(np.arccos(np.clip(-t.face_normals[mask,2],0,1))).min())


def joint(cuts, cut, variant, span, height, collar, tail, rib, groove):
    label = f"G2 {variant} {cut.side} "
    walls, lips, count = wall(cut, tail, [span])
    old = wall(cut, cut.plate-key_tool(cut, LONG[0], True), LONG)[0]
    wide = wall(cut, cut.plate-vtool(cut, (375.85,404.15),.912), [(376.,404.)])[0]
    checks = [gate(label+"wall", count == 1 and min(*walls,*lips) >= .90,
                   [min(old) >= .90, min(wide) >= .90],
                   f"lower/upper {np.round(walls,6)}, lip/.10/.20 {np.round(lips,6)}, "
                   f"mouths {count}; L7 {np.round(old,6)}, extended {np.round(wide,6)}")]
    root, holes = face(cut.part(tail), 1.e-7)
    mate, _ = face(cut.part(collar), -1.e-7)
    face_gap = root.hausdorff_distance(mate)
    clash = abs((collar ^ tail).volume())
    # Measure both sides and both ends from the emitted cavity. Test the
    # whole gap independently; bound normal offsets including camber slope.
    male = cut.part(collar)
    female = cut.part(tail)
    foot, _ = face(male, 1.e-7)
    mouth, = holes
    ends = [abs(foot.bounds[i]-mouth.bounds[i]) for i in (0,2)]
    slopes = np.diff(np.array(foot.exterior.coords),axis=0)
    slopes = slopes[abs(slopes[:,0])>1.e-6]
    slope = abs(slopes[:,1]/slopes[:,0]).max()
    clear = rib.min_gap(tail,.5)
    flank = [(height+.212-height)/np.sqrt(2.+slope*slope), .212/np.sqrt(2.)]
    # .912 is the ruled decimal, not .7+.15*sqrt(2). Subtracting
    # .15 normal per flank therefore creates a small, real interference.
    tight = vtool(cut,(span[0]-.15,span[1]+.15),height+.212-.15*np.sqrt(2.))
    bad_clash = abs((collar ^ (cut.plate-tight)).volume())
    assert bad_clash > 1.e-5
    def fits(g, c, ds):
        return g <= .05 and c < 1.e-7 and all(.12 <= d <= .18 for d in ds)
    distances = [clear, *flank, *ends]
    checks.append(gate(label+"fit", fits(face_gap,clash,distances),
                       [fits(face_gap,bad_clash,distances), fits(.10,0,distances),
                        fits(0,0,[.09,*ends]), fits(0,0,[*flank,.20])],
                       f"register {face_gap:.7f}, min {clear:.6f}, flank {np.round(flank,6)}, "
                       f"ends {np.round(ends,6)}, clash {clash:.9f}; tight {bad_clash:.7f} mm³"))
    wrong = [index(cut,other,root,cut.plane[1]) for other in cuts.values()]
    neg = [index(cut,other,root,0.) for other in cuts.values()]
    checks.append(gate(label+"index", min(wrong) >= .50, [g >= .50 for g in neg],
                       f"R/L rolled stand-off {np.round(wrong,6)}, yaw only {neg}"))
    exposed = collar.trim_by_plane(cut.basis[2],cut.basis[2] @ cut.origin+1.e-7)
    angle = underside(cut, exposed)
    bad = underside(cut, vtool(cut,span,height,rect=True))
    checks.append(gate(label+"print", angle >= 45., [bad >= 45.],
                       f"lower flank {angle:.5f}°, rectangular {bad:.5f}°, rib {exposed.volume():.5f} mm³"))
    return all(checks), dict(wall=walls, mouth=lips, clearance=clear, ends=ends, flank=flank,
                             face_register=face_gap, stand_off=wrong, angle=angle,
                             rib_volume=exposed.volume(), volume=tail.volume(), height=height)


def read_mesh(path):
    # Do not weld separate neighbouring bevel vertices at 1e-8: ASCII
    # round trips the original doubles, so identify identical triples only.
    raw = trimesh.load(path, process=False)
    v, idx = np.unique(raw.triangles.reshape(-1, 3), axis=0, return_inverse=True)
    back = trimesh.Trimesh(v, idx.reshape(-1, 3), process=False)
    assert back.is_volume and back.is_watertight
    return back


def write_mesh(path, t):
    assert t.is_volume and t.is_watertight
    path.write_text(trimesh.exchange.stl.export_stl_ascii(t))
    back = read_mesh(path)
    assert back.is_volume and back.is_watertight and abs(back.volume-t.volume) < 1.e-5
    return back


def main(out, resume=False):
    geo = json.loads((BASE/"data/geometry.json").read_text())
    pins = json.loads((BASE/"data/sha256.json").read_text())["installed"]
    assert len(pins) == 87 and all(sha(STL/k) == v for k, v in pins.items())
    assert sha(BASE/"Boeing747.gcode.3mf") == "2d65d3d2103c495b38821e2edadf0bbf7987e868c4cb6e478cc3d66eb6bb2319"
    parts = trimesh.load(STL/SHELL).split(only_watertight=False)
    assert len(parts) == 5 and all(p.is_volume for p in parts)
    fixed = [parts[k] for k in (1, 2, 4)]
    body_files = [next(STL.glob(f"{AFT}_{i}_*.stl")) for i in range(6, 10)]
    body = [load(p) for p in body_files]
    frozen = {k: v for k, v in pins.items() if k != SHELL}
    dest = out/"stl"
    dest.mkdir(exist_ok=resume)
    for name in frozen:
        (dest/name).parent.mkdir(exist_ok=True)
        if not resume:
            shutil.copyfile(STL/name, dest/name)
    live = {k: sha(dest/k) for k in frozen}
    gate("G7 frozen meshes", live == frozen, [{**live, body_files[0].name: "fault"} == frozen],
         f"{len(frozen)}/86 byte identical including keel, seam and livery; edited Aft_6")
    record, cuts = {}, None
    for variant, span, height in KEYS:
        folder = out/"checks"/variant
        folder.mkdir(parents=True, exist_ok=True)
        cached = {s for s in HANDS if resume and (folder/f"Tail_{s}.stl").exists()}
        if cuts is None:
            cuts = cut_tailplanes(parts)
        results = {}
        accepted = True
        for side, cut in cuts.items():
            if side in cached:
                collar = solid(read_mesh(folder/f"Collar_{side}.stl"))
                tail = solid(read_mesh(folder/f"Tail_{side}.stl"))
                rib = vtool(cut, span, height)
                groove = vtool(cut, (span[0]-.15,span[1]+.15), height+.212)
            else:
                collar, tail, rib, groove = add_tail_key(side, cuts, span, height)
                collar = solid(write_mesh(folder/f"Collar_{side}.stl", mesh(collar)))
                tail = solid(write_mesh(folder/f"Tail_{side}.stl", mesh(tail)))
            shape(cut, collar, tail, body, all(live[p.name] == pins[p.name] for p in body_files))
            ok, stats = joint(cuts, cut, variant, span, height, collar, tail, rib, groove)
            accepted &= ok
            results[side] = dict(**stats, origin=cut.origin.tolist(), basis=cut.basis.tolist(),
                                 raw_area=cut.rim.area, span=span, plane=PRIMARY)
        record[variant] = results
        (out/"tail-gates.json").write_text(json.dumps(dict(results=record, lines=STATUS), indent=1))
        if accepted:
            break
    if not accepted:
        raise SystemExit("L7a STOP: G2 after ordered CAD fallbacks; diagnostics only, no release inventory")
    if any(" FAIL " in s and "G2 " not in s for s in STATUS):
        raise SystemExit("L7 STOP: other CAD gate failure")
    aft = trimesh.util.concatenate(fixed+[read_mesh(folder/f"Collar_{s}.stl") for s in HANDS])
    write_mesh(dest/SHELL, aft)
    geo["parts"][AFT][0]["volume_mm3"] = aft.volume
    for s in HANDS:
        name = f"Tail_{s}_1_Alloy.stl"
        shutil.copyfile(folder/f"Tail_{s}.stl", dest/name)
        geo["parts"]["Tail_"+s] = [dict(stl=name, slot=3, feature="Stabilizer", volume_mm3=results[s]["volume"])]
    geo["c36"] = dict(variant=variant, hands=results)
    (out/"geometry.json").write_text(json.dumps(geo, indent=1))
    installed = {str(p.relative_to(dest)): sha(p) for p in dest.rglob("*.stl")}
    (out/"sha256.json").write_text(json.dumps(dict(installed=installed, frozen=frozen), indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), "--resume-checks" in sys.argv)
