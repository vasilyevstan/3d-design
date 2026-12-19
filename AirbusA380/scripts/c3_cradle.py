"""Bottom-loaded nose gear trial. All coordinates are aircraft millimetres."""
from pathlib import Path
import sys

import manifold3d as md
import numpy as np
from scipy.interpolate import PchipInterpolator

from c2_geometry import array_mesh, read, ref, save_mesh, write
from c3_audit import topo, weld
from c3_detail import align, arr, box, mm, shared_float32, union
from c3_h2_partition import make
from c3_interfaces import sweep
from n66_registered_drawer import law, turn
from n104_lip_root import fore_law


def envelope(gap, solid_lip=False):
    # Follow a falling waterline through the cheek rather than a straight
    # plan taper, which leaves isolated low points on both sides of the rim.
    stations = [2.07, 3.575, 4.575, 5.575, 6.575, 7.575, 8.575, 9.575,
                10.575, 11.075, 15., 20., 24.4]
    widths = [3.80, 4.15, 4.688, 5.109, 5.413, 5.619, 5.753, 5.839,
              5.882, 5.89, 5.89, 5.76, 5.60]
    x = np.linspace(stations[0], stations[-1], 91)
    side = np.c_[x, PchipInterpolator(stations, widths)(x)]
    a = np.linspace(0, np.pi/2, 25)[1:]
    side = np.vstack((side, np.c_[24.4 + 2.3*np.sin(a), 3.3 + 2.3*np.cos(a)]))
    skirt = md.CrossSection([np.vstack((side * [1, -1], side[::-1]))])
    if gap:
        skirt = skirt.offset(-gap, md.JoinType.Miter)
    roof = union([box((1.,-7.,-2.), (10.,7.,14.2)),
                  box((1.,-1.61+gap,-2.), (9.,1.61-gap,16.58)),
                  box((8.30+gap,-7.,-2.), (28.,7.,16.95))])
    opening = skirt.extrude(19.).translate((0,0,-2.)) ^ roof
    if solid_lip:
        # Leave the centre of the chin on the shell. The insert would
        # otherwise end in an isolated 0.089 mm strip ahead of the shutter.
        opening -= box((1., -1.35-gap, -3.), (3.15+gap, 1.35+gap, 19.))
    return opening


def conditioned(part, blades=False, simplify=.00004):
    v, f = arr(part)
    if blades:
        # The old pawl bank contains sub-10 nm duplicate seams. Rebuild the
        # source graph before simplification, never weld the exported part.
        v, index = np.unique(v.round(5), axis=0, return_inverse=True)
        f = index[f]
        f = f[np.all(f != np.roll(f, 1, axis=1), axis=1)]
    v, f = arr(mm(v, f).simplify(simplify))
    _, out, _ = make([v], [f], [np.zeros(len(f), bool)], np.zeros(3), 1, cap=.0001)
    v, f, _ = out[1]
    [packed], _ = shared_float32([(v, f)])
    result = mm(packed, f)
    if result.status() != md.Error.NoError or len(result.decompose()) != len(part.decompose()):
        raise ValueError("changed nose component count")
    for _ in range(3):
        for row in (topo(packed, f), topo(*weld(packed, f))):
            if any(row[k] for k in ("open", "three", "four", "higher", "duplicates",
                                    "zero", "bowties", "crossings")):
                raise ValueError(("nose part topology", row))
        packed = packed - (packed.max(0) + packed.min(0))/2
    return result


def build(body, dest, solid_lip=False):
    record = read(body/"one-piece.json")
    nose = record["nose"]
    source = Path(ref(*nose["source"])[0])
    fit = read(source)

    def asset(key):
        p, h = fit["assets"][key]
        return array_mesh(ref(source.parent/p, h)[0])

    cut = envelope(0., solid_lip)
    stock = array_mesh(ref(*record["slots"]["1"]["native64"])[0])
    host = stock ^ box((0, -7, -1), (29, 7, 18))
    for slot in ("2", "3", "4"):
        if (cut ^ array_mesh(ref(*record["slots"][slot]["native64"])[0])).volume() > 1e-7:
            raise ValueError("carrier cuts an exterior marking")
    shell = host-cut
    seat = host ^ envelope(.15, solid_lip)
    fixed = {k: asset(k) for k in ("port", "star", "railL", "railR", "spring_root")}
    roots = {k: [(p ^ seat).volume() for p in m.decompose()] for k, m in fixed.items()}
    if min(min(v) for v in roots.values()) <= 0:
        raise ValueError(("unsupported bearing", roots))
    carrier = union([seat, *fixed.values()])
    if len(carrier.decompose()) != 1 or len(shell.decompose()) != 1:
        raise ValueError("disconnected receiver or insert")
    controls = {k: sweep(m, host, [0, 0, -19])["full_swept_intersection_mm3"]
                for k, m in (("leg", asset("leg")), ("key", array_mesh(ref(*nose["key"])[0])))}
    if min(controls.values()) < .01:
        raise ValueError("unmodified nose did not block insertion")
    commands = read(ref(*fit["source"]["commands"])[0])
    with np.load(ref(*fit["source"]["table"])[0]) as table:
        j = list(table["owner_names"]).index("pawlF")
        ids = table["active_material_id"][:, j]
    blades = {}
    for key, item in nose["pawl"]["states"].items():
        part = array_mesh(ref(*item["blades"])[0])
        new = conditioned(part, blades=True)
        if (len(new.decompose()) != 3 or abs(new.volume()-part.volume()) > .0001
                or min((blade ^ carrier).volume() for blade in new.decompose()) <= 0):
            raise ValueError(("changed pawl or missing root", key))
        blades[int(key)] = new
    # Insert in flight position so the covers register with their skin edges.
    leg = asset("leg")
    aft = asset("A")
    fore = array_mesh(ref(*nose["forward_cover"])[0])
    key = array_mesh(ref(*nose["key"])[0])
    spring = asset("spring0")
    pivot = np.asarray(fit["datum"]["J"])
    asset_airborne = asset("wheelC")
    flight = commands[0]["command"]
    if flight["phase"] != "flight" or float(flight["Afraction"]) or float(flight["Ffraction"]):
        raise ValueError("incorrect insertion pose")
    retracted = turn(pivot, float(flight["phi"]))
    if (key ^ spring).volume() <= 0 or (carrier ^ spring).volume() <= 0:
        raise ValueError("unattached key return")
    parts = dict(carrier=carrier, leg=align(leg, retracted), wheels=align(asset_airborne, retracted),
                 key=key, spring=spring, forward=fore, aft=aft, blades=blades[int(ids[0])])
    bonds = {("carrier", "spring"), ("carrier", "blades"), ("key", "spring")}
    for i, (k, a) in enumerate(parts.items()):
        for name, b in list(parts.items())[i+1:]:
            overlap = (a ^ b).volume()
            if (overlap > 1e-7) != ((k, name) in bonds):
                raise ValueError(("unexpected assembly contact", k, name, overlap))
    travel = {k: sweep(part, shell, [0, 0, -19]) for k, part in parts.items()}
    approach = carrier.translate((0,0,-.2)).min_gap(shell,.6)
    if approach < .15-1e-6:
        raise ValueError(("carrier approach", approach))
    if max(v["full_swept_intersection_mm3"] for v in travel.values()) > 1e-7:
        raise ValueError(("cradle cannot seat", travel))
    print("Installed from below, 19 mm travel; blocked controls mm3", controls,
          "fixed root volumes", roots, flush=True)
    exports = {}
    for name, part in parts.items():
        # The front shutter's almost collinear corner crosses on the second
        # recenter unless simplified before packing.
        ready = part if name == "blades" else conditioned(part, simplify=.00012 if name=="forward" else .00004)
        exports[name] = ready
        print(name, ready.num_tri(), "triangles, volume change", ready.volume()-part.volume(), flush=True)
    sweeps = {}
    for name, field, pose in (
            ("leg", "phi", lambda a: align(leg, turn(pivot, a))),
            ("wheels", "phi", lambda a: align(asset_airborne, turn(pivot, a))),
            ("forward", "Ffraction", lambda a: align(fore, fore_law(a))),
            ("aft", "Afraction", lambda a: align(aft, law(fit["law"], a))),
            ("key", "O1stroke", lambda a: key.translate((0, -a, 0)))):
        values = sorted({float(row["command"][field]) for row in commands})
        worst = max(((pose(a) ^ exports["carrier"]).volume(), a) for a in values)
        sweeps[name] = dict(samples=len(values), max_mm3=worst[0], witness=worst[1])
        print(name, sweeps[name], flush=True)
        if worst[0] > 1e-7:
            raise ValueError(("installed interference", name, worst))
    dest.mkdir(exist_ok=False)
    files = {k: save_mesh(dest/(k+".npz"), part) for k, part in exports.items()}
    write(dest/"cradle.json", dict(body=ref(body/"one-piece.json"), parts=files,
          aperture=save_mesh(dest/"opening.npz", cut), seated=travel, controls=controls,
          fixed_roots_mm3=roots, approach_mm=approach, states=len(blades), carrier_sweeps=sweeps,
          scope="Bench module insertion and nominal carrier clearance only; not print qualification."))


def split(body, plate, dest):
    """Bench assembly in the flight pose; split stationary lands, not moving guides."""
    from c3_axles import envelopes, fold
    from n66_registered_drawer import TH, arc
    from n83_conjugate_path import bound_gap

    record = read(body/"one-piece.json")
    nose = record["nose"]
    source = Path(ref(*nose["source"])[0])
    fit = read(source)
    cradle = read(ref(*nose["cradle"])[0])
    parts = {k: array_mesh(ref(*v)[0]) for k, v in cradle["parts"].items()}
    pivot = np.array(fit["datum"]["J"])
    axis = np.array([0., 1., 0.])
    flight = turn(pivot, 119.15)
    path, digest = fit["assets"]["runner"]
    runner = array_mesh(ref(source.parent/path, digest)[0])
    original = parts["carrier"]
    control = runner.min_gap(original, .6)
    # The 2.1 degree end webs are only 0.037 mm wide at the runner root.
    # Remove them between the two continuous rails. The port flag, not
    # these webs, provides the positive stops at both ends of travel.
    ends = [(-TH/2-20.1, -TH/2-17.8), (TH/2+17.8, TH/2+20.1)]
    webs = union([arc(pivot, lo, hi, y, Y, a, b) for a, b in ends
                  for lo, hi, y, Y in ((.7749, 3.6901, 1.975, 3.355),
                                       (1.5199, 2.9651, 1.13, 1.975))])
    # The strut also passes the forward face of the starboard track.
    # Recess that face by 0.17, leaving 0.675 mm behind it.
    cheek = arc(pivot, 2.95, 4.60, 1.10, 1.30, -TH/2-20.1, -15.)
    carrier = original-(webs+cheek)
    course = fold(runner, carrier, pivot, axis, 119.4)
    shutter = bound_gap(parts["aft"], align(runner, flight), fit["law"], .003)
    if control >= .15 or min(course["lower_mm"], shutter["lower_mm"]) < .15:
        raise ValueError(("runner path", control, course, shutter))
    # Front rail radii 1.52 and 2.965 overlap the head on both edges.
    lips = [1.52-1.02, 3.44-2.965]
    capture = min((align(runner, turn(pivot, t)).translate((0, dy, 0)) ^ carrier).volume()
                  for t in np.linspace(0., 119.4, 181) for dy in (-.48, .48))
    if capture <= 0 or min(lips) < .20:
        raise ValueError("runner escapes")

    # All keeper parting faces are parallel to the bottom-loading direction.
    # The port stop and left drawer guide cross in plan but not in space.
    port = carrier ^ box((14.8, -4.2, 9.5), (16.45, -1.50, 11.1))
    stop, = [p for p in port.decompose() if p.bounding_box()[1] < -3.]
    keepers = {"up_stop": stop}
    fixed = carrier-stop
    # Leave the starboard pawl's heel on the frame.
    foot = union([box((9.65, -4.2, 5.), (23.8, 0., 9.5)), box((13.55, 0., 5.), (23.8, 3.5, 9.5)),
                  box((13.55, 3.45, 5.), (17.53, 4.02, 9.5))])
    keepers["base"], fixed = fixed.split(foot)
    for name, low, high in (
            ("down_stop", (9.9, -4.2, 9.5), (11.75, -1.5, 11.1)),
            ("race", (13.55, 1., 9.5), (17.45, 4.02, 10.96)),
            ("sleeve", (12.55, -2.8, 12.95), (14., -1.70, 14.12)),
            ("railL", (16.55, -2.09, 9.5), (19., -1., 11.50)),
            ("railR", (17.46, 1., 9.5), (20., 2.1, 12.35))):
        keepers[name], fixed = fixed.split(box(low, high))
    for name, part in dict(fixed=fixed, **keepers).items():
        if part.status() != md.Error.NoError or len(part.decompose()) != 1 or part.volume() <= 0:
            raise ValueError(("disconnected keeper", name, part.status(), part.volume()))
    restored = fixed + union(list(keepers.values()))
    if abs((carrier-restored).volume()) + abs((restored-carrier).volume()) > 1e-7:
        raise ValueError("keeper lost material")

    # The fixed end of the spring seats flush on its original root plane.
    key = parts["key"] + parts["spring"].trim_by_plane((-1, 0, 0), -23.075)
    raw = align(parts["leg"], turn(pivot, -119.15))
    centre = np.array(fit["datum"]["C"])
    loaded = np.array(fit["datum"]["L"])
    mid = (centre+loaded)/2
    rotor = envelopes(plate)[0]["N1"]
    wheels = rotor.translate(centre)
    fork_control = (raw ^ wheels).volume()
    # A split circular saddle allows radial insertion of the intact axle.
    # Its side faces span three 0.12 layers after the first 0.20 layer.
    def ring(r, width):
        return md.Manifold.cylinder(width, r, r, 128, center=True).rotate((-90, 0, 0)).translate(mid)
    saddle = ring(1.62, .56) - ring(.73, 1.)
    top, bottom = saddle.split_by_plane((0, 0, 1), mid[2])
    leg = raw.trim_by_plane((0, 0, 1), 2.92) + top
    if len(leg.decompose()) != 1 or fork_control <= 0:
        raise ValueError(("unattached axle seat or inactive fork control", fork_control))
    shaft = wheels.translate(mid-centre)
    entry = sweep(shaft, leg, (0, 0, -5))
    close = sweep(bottom, shaft+leg, (0, 0, -5))
    if max(entry["full_swept_intersection_mm3"], close["full_swept_intersection_mm3"]) > 1e-7:
        raise ValueError(("axle entry", entry, close))
    fork = leg+bottom
    neutral = shaft.min_gap(fork, .6)
    travel = sweep(wheels, fork, loaded-centre)
    if neutral < .15 or travel["full_swept_intersection_mm3"] > 1e-7:
        raise ValueError(("axle neutral gap or loaded travel", neutral, travel))
    print("Runner", course, "old", control, "capture", capture, "neutral shaft", neutral, flush=True)

    # The front pawls clear the shutter during the normal release plunge.
    # Load in that pose, not by driving the locked shutter through its teeth.
    fore = align(parts["forward"], fore_law(.2))
    stages = [("key", key), ("sleeve", keepers["sleeve"]),
              ("undercarriage", align(fork+wheels, flight)),
              ("down_stop", keepers["down_stop"]), ("up_stop", stop),
              ("race", keepers["race"]), ("aft", parts["aft"]),
              ("railL", keepers["railL"]), ("railR", keepers["railR"]),
              ("base", keepers["base"]), ("forward", fore)]
    # Extend the stationary heel through the three layers the slicer
    # omitted. The entire captured region must be invariant, not just its volume.
    heel = box((11.40, 2.76, 8.82), (12.18, 3.55, 9.53))
    roots = [heel ^ array_mesh(ref(*state["blades"])[0]) for state in nose["pawl"]["states"].values()]
    if (len(roots) != 12 or roots[0].volume() < .10 or (heel ^ fixed).volume() <= 0
            or any((b-roots[0]).volume()+(roots[0]-b).volume() > 1e-7 for b in roots[1:])):
        raise ValueError("pawl anchor detached or changes during operation")
    heel_gap = bound_gap(parts["aft"], heel, fit["law"], .003)
    if heel_gap["lower_mm"] < .15:
        raise ValueError(("drawer interferes with pawl heel", heel_gap))
    frame = fixed + heel + parts["blades"]
    if len(frame.decompose()) != 1:
        raise ValueError("unrooted pawl")
    frame_gap = fold(fork, frame, pivot, axis, 119.4)
    if frame_gap["lower_mm"] < .15:
        raise ValueError(("strut hits stationary frame", frame_gap))
    installed = frame
    results = {}
    for name, item in stages:
        result = sweep(item, installed, (0, 0, -19))
        results[name] = result
        print("Bench", name, result["full_swept_intersection_mm3"], flush=True)
        if result["full_swept_intersection_mm3"] > 1e-7:
            raise ValueError(("blocked loading step", name, result))
        installed += item
    blocked = sweep(parts["leg"], original, (0, 0, -19))["full_swept_intersection_mm3"]
    if blocked <= 0:
        raise ValueError("closed guide control passed")
    print("NEGATIVE CONTROL OK closed guide", blocked, "old fork", fork_control, flush=True)
    dest.mkdir(exist_ok=False)
    solids = dict(frame=frame, leg=leg, cap=bottom, key=key, forward=parts["forward"],
                  aft=parts["aft"], **keepers)
    files = {k: save_mesh(dest/(k+".npz"), part) for k, part in solids.items()}
    write(dest/"split.json", dict(body=ref(body/"one-piece.json"), axles=ref(plate/"axles.json"),
          parts=files, commands=results, runner=course, frame_gap=frame_gap, heel_gap=heel_gap,
          shutter=shutter, runner_lips_mm=lips,
          axial_capture_mm3=capture, closed_guide_mm3=blocked, original_race_mm=control,
          old_fork_mm3=fork_control, neutral_mm=neutral, axle_entry=entry, close=close, travel=travel,
          scope="Nominal bench entry only. Bearing seats, keeper retention, motion and print not qualified."))


def bearing(layers, layout, record):
    """Bound the printed bore against every N1 slab during travel and axial float."""
    import shapely as sh
    from scipy.spatial.transform import Rotation
    from c3_axles import envelopes

    body = read(ref(*record["body"])[0])
    datum = read(ref(*body["nose"]["source"])[0])["datum"]
    travel = np.array([datum["C"], datum["L"]])
    plate = Path(ref(*record["axles"])[0]).parent
    axle = read(plate/"axles.json")["layout"]["N1"]
    half = (axle["pitch"]+axle["width"])/2
    slabs = envelopes(plate)[1]["N1"]["outer_by_layer"]
    results = {}
    for name in ("leg", "cap"):
        row = layout[name]
        rot = Rotation.from_euler("xyz", row["rotation"], degrees=True)
        centres = rot.apply(travel)+row["offset"]
        axis = rot.apply([0, 1, 0])
        if abs(axis[2]) < 1-1e-9:
            raise ValueError("saddle axis not vertical")
        course = sh.LineString(centres[:, :2])
        centre = sh.Point(centres.mean(0)[:2])
        gaps = []
        for i, layer in enumerate(layers, 1):
            lo, hi = sorted(axis[2]*(np.array([layer.z-layer.h, layer.z])-centres[0, 2]))
            if lo > .4 or hi < -.4:
                continue
            bs = [b for b in layer.beads if not b.auxiliary and b.path.distance(centre) < 2.25]
            if not bs:
                continue
            stock = sh.union_all(sh.buffer([b.path for b in bs],
                       [(b.radius+b.error)/np.cos(np.pi/64) for b in bs], quad_segs=16))
            radial = stock.distance(course)
            neutral = stock.distance(centre)
            for j, low, high, radius in slabs:
                dy = max(0., lo-(high-half+.20), low-half-.20-hi)
                def gap(d):
                    return np.hypot(dy, max(0., d-radius)) if dy else d-radius
                gaps.append((gap(radial), gap(neutral), i, j))
        if not gaps:
            raise ValueError(("missing saddle", name))
        lower, _, i, j = min(gaps)
        results[name] = dict(travel_mm=lower, neutral_mm=min(g[1] for g in gaps),
                             layer=i, axle_layer=j)
    return results


def pawl_sections(record, layout, layers):
    from coupon_paths import polygon

    body = read(ref(*record["body"])[0])
    cradle = read(ref(*body["nose"]["cradle"])[0])
    blades = array_mesh(ref(*cradle["parts"]["blades"])[0])
    pose = layout["frame"]
    parts = blades.rotate(pose["rotation"]).translate(pose["offset"]).decompose()
    if len(parts) != 3:
        raise ValueError("missing pawl")
    sections = {}
    for i, layer in enumerate(layers, 1):
        z = layer.z-layer.h/2
        for j, part in enumerate(parts):
            if part.bounding_box()[2] < z < part.bounding_box()[5]:
                piece = polygon(part.slice(z))
                if piece.area >= .05:
                    sections.setdefault(i, []).append((j, piece))
    if {j for items in sections.values() for j, _ in items} != {0, 1, 2}:
        raise ValueError("no sections for a pawl")
    return sections


def components(pieces):
    import shapely as sh
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    if not pieces:
        return 0
    levels, polygons = zip(*pieces)
    i, j = sh.STRtree(polygons).query(polygons, predicate="intersects")
    layer = np.array(levels)
    i, j = np.array([i, j])[:, layer[i]-layer[j] == 1]
    shapes = np.asarray(polygons)
    joined = sh.area(sh.intersection(shapes[i], shapes[j])) > 0
    graph = coo_matrix((np.ones(joined.sum()), (i[joined], j[joined])), shape=(len(layer), len(layer)))
    return connected_components(graph, directed=False, return_labels=False)


def slice_split(source, dst):
    import io
    import json
    import zipfile
    import shapely as sh
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from c3_slice import SET, groups, meta, putzip
    from coupon_paths import parse_gcode
    from coupon_slice import BS

    record = read(source/"split.json")
    dst.mkdir(exist_ok=False)
    # Stagger the two 3 mm-spaced skirt tips by one layer instead of
    # ending both thin wedges simultaneously.
    poses = dict(frame=(182.65,30,0), leg=(-90,0,0), cap=(90,0,0), key=(90,0,0),
                 forward=(0,90,0), aft=(-90,0,0), up_stop=(0,0,0), base=(90,0,0),
                 down_stop=(90,0,0), race=(180,0,0), sleeve=(0,0,0),
                 railL=(90,0,0), railR=(0,-90,0))
    supports = dict(support_type="normal(auto)", support_style="snug",
                    support_on_build_plate_only="0", support_remove_small_overhang="0",
                    support_threshold_angle="40", support_top_z_distance="0.24",
                    support_object_xy_distance="0.22", support_interface_spacing="0.2")
    objects, spec, layout = [], {}, {}
    for i, (name, part) in enumerate(record["parts"].items()):
        rot = poses[name]
        m = conditioned(array_mesh(ref(*part)[0]), simplify=.00012).rotate(rot)
        bounds = np.array(m.bounding_box()).reshape(2, 3)
        centre = np.array([75+34*(i % 4), 84+25*(i // 4)])
        off = np.r_[centre-bounds[:, :2].mean(0), -bounds[0, 2]]
        stl = encode(dst/(name+".stl"), *arr(m.translate(off)))
        layout[name] = dict(rotation=rot, offset=off, centre=centre, stl=stl)
        objects.append(dict(path=stl[0], count=1, filaments=[1], assemble_index=[i+1]))
        opts = dict(wall_loops="3", brim_type="outer_only", brim_width="2")
        if name not in ("cap", "up_stop", "sleeve", "railL"):
            opts.update(enable_support="1", **supports)
        if name in ("leg", "frame"):
            opts.update(support_object_xy_distance="0.34", support_line_width="0.35")
        if name == "frame":
            opts.update(support_top_z_distance="0.12", support_interface_spacing="0.1")
        spec[str(i+1)] = dict(name=name, extruder=1, settings=opts)
    write(dst/"plates.json", dict(plates=[dict(plate_name="A380 split nose study",
                                               need_arrange=False, objects=objects)]))
    write(dst/"objects.json", spec)
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    previous = dst/"registered.3mf"
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", elefant_foot_compensation="0.05", **supports)
        putzip(previous, z, {SET: json.dumps(process).encode()})

    def footprint(beads):
        return sh.union_all(sh.buffer([b.path for b in beads],
                            [b.radius-b.error for b in beads], quad_segs=16))

    passes = []
    for label in ("sliced", "reopened"):
        target = dst/(label+".3mf")
        run(dst, label, [BS, "--slice", "1", "--export-3mf", target, previous])
        cost, = plate_costs(target)[0]
        warning = read(dst/"result.json")["sliced_plates"][0]["warning_message"]
        with zipfile.ZipFile(target) as z:
            owners = groups(z)[2]
            if set(owners) != set(poses) or json.loads(z.read(SET))["independent_support_layer_height"] != "0":
                raise ValueError("changed nose parts or layer schedule")
            for item in spec.values():
                obj = owners[item["name"]][0]
                if meta(obj, "extruder") != "1" or any(meta(obj, k) != v for k, v in item["settings"].items()):
                    raise ValueError(("changed nose settings", item["name"]))
            with z.open("Metadata/plate_1.gcode") as stream:
                layers, _ = parse_gcode(io.TextIOWrapper(stream))
        last, supports, errors, beds = sh.Polygon(), [], [], {}
        contacts, missing = [], []
        sections = pawl_sections(record, layout, layers)
        pieces = {k: [] for k in layout}
        for i, layer in enumerate(layers, 1):
            obj = footprint([q for q in layer.beads if not q.auxiliary])
            support = footprint([q for q in layer.beads if "support" in q.feature.lower()])
            overlap = obj.intersection(support).area
            if overlap > 0:
                contacts.append((i, overlap))
            for blade, section in sections.get(i, []):
                if not obj.intersection(section).area:
                    missing.append((blade, i))
            for p in sh.get_parts(obj):
                centre = np.asarray(p.centroid.coords[0])
                name = min(layout, key=lambda n: np.linalg.norm(layout[n]["centre"]-centre))
                pieces[name].append((i, p))
                if i == 1:
                    beds[name] = beds.get(name, 0.) + p.area
                elif not p.intersection(last).area and not any(p.intersection(t).area for t in supports[-3:]):
                    errors.append([name, i, p.area, p.bounds])
            last = obj
            supports.append(support)
        gaps = bearing(layers, layout, record)
        breaks = {k: n for k, rows in pieces.items() if (n := components(rows)) != 1}
        print(label, cost["time"], cost["grams"], "g; bed", len(beds), "isolated", len(errors),
              [(n, k, round(a, 4)) for n, k, a, _ in errors[:12]], warning,
              "support overlaps", contacts[:5], "missing blade", missing, "breaks", breaks, "bearing", gaps, flush=True)
        passes.append(dict(project=ref(target), cost=cost, warning=warning, unanchored=errors, bed=beds,
                           support_overlap=contacts, missing_blade=missing, disconnected=breaks, bearing=gaps))
        previous = target
    write(dst/"starts.json", dict(passes=passes, source=ref(source/"split.json")))
    if any(p["warning"] or p["unanchored"] or set(p["bed"]) != set(poses) for p in passes):
        raise ValueError("unsupported split nose parts")
    if any(p["support_overlap"] or p["missing_blade"] for p in passes):
        raise ValueError("support intersects model or missing pawl sections")
    if any(p["disconnected"] for p in passes):
        raise ValueError("disconnected nose material after removing supports")
    if any(b["travel_mm"] <= 0 or b["neutral_mm"] < .15 for p in passes for b in p["bearing"].values()):
        raise ValueError("deposited axle interference")


if __name__ == "__main__":
    if sys.argv[1] == "split":
        split(*(Path(s).resolve() for s in sys.argv[2:]))
    elif sys.argv[1] == "slice":
        slice_split(*(Path(s).resolve() for s in sys.argv[2:]))
    elif sys.argv[1] == "solid-lip":
        build(*(Path(s).resolve() for s in sys.argv[2:]), solid_lip=True)
    else:
        build(*(Path(s).resolve() for s in sys.argv[1:]))
