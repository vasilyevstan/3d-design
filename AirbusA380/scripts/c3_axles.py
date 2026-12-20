"""Full-size A380 paired rotors. Bed +Z is the installed axle direction."""
import io
import sys
import zipfile
from pathlib import Path

import manifold3d as md
import numpy as np
import shapely as sh
from scipy.spatial.transform import Rotation

from airframe_plates import assemble_plates, run
from c2_geometry import array_mesh, read, ref, solid, write
from c2_issue import plate_costs
from c2r_crown import encode
from c3_bays import stations
from c3_detail import arr, box, union
from c3_slice import groups, meta
from coupon_paths import parse_gcode
from coupon_slice import BS
from coupon_wheels import ref as reference, scale


def axles():
    for kind, name in (("N", "nose"), ("W", "wing"), ("B", "body")):
        data = reference["loaded_footprint"][name]
        diameter, width = np.array(data["nominal_tyre_od_width"]) * scale
        pitches = (data["wheel_centre_spacing_front_middle_rear"] if kind == "B" else
                   [data["wheel_centre_spacing"]] * (1 if kind == "N" else 2))
        for hand in (("",) if kind == "N" else ("L", "R")):
            for index, pitch in enumerate(pitches, 1):
                # Allow end travel without enlarging the visible wells.
                inset = .20 if kind == "N" else .125
                yield kind + hand + str(index), dict(radius=diameter/2, width=width,
                    pitch=pitch*scale-2*inset, shaft=.50 if kind == "N" else .60)


def rotor(radius, width, pitch, shaft):
    # Turn both inner shoulders into shallow cones. The second tyre grows
    # out from the shaft, with no sacrificial ring trapped between the tyres.
    length = pitch + width
    dish = .77 if shaft == .50 else .83
    roll = .20
    half = [(0., .32), (dish-.18, .32), (dish, .14), (dish, 0.)]
    half += [(radius-roll+roll*np.sin(t), roll-roll*np.cos(t))
             for t in np.linspace(0, np.pi/2, 13)]
    half += [(radius, width-.68*(radius-shaft)-.03),
             (radius-.05, width-.68*(radius-shaft)+.034), (shaft, width)]
    profile = half + [(x, length-z) for x, z in reversed(half)]
    if shaft == .50:
        # Only the two end-layer shoulders approach the nose carrier.
        # Leave the tread, hub, and inside faces at their original stations.
        last = .20 + .12 * round((length-.20)/.12)
        def relief(z):
            return .08 * np.clip(max((.20-z)/.10, (z-last+.12)/.06), 0., 1.)
        profile = [(x-relief(z) if x > dish else x, z) for x, z in profile]
    pair = md.CrossSection([profile]).revolve(128)
    if pair.status() != md.Error.NoError or len(pair.decompose()) != 1:
        raise ValueError("disconnected wheelset")
    return pair


def measure(layers, layout):
    rows = {}
    for name, spec in layout.items():
        if "mesh" in spec:   # N2 nose pair: horizontal axle, gated in its nose run
            continue
        centre = np.array(spec["xy"])
        start = sh.Point(*centre)
        bed = None
        previous = None
        treads = [[], []]
        spans = []
        unsupported, launches = [], []
        shaft = []
        for i, layer in enumerate(layers, 1):
            bs = [q for q in layer.beads if not q.auxiliary and
                  np.max(np.abs(centre-q.mid)) < 3]
            if not bs:
                continue
            if any(b.tool != 1 for b in bs):
                raise ValueError(("not charcoal", name))
            inner = sh.union_all(sh.buffer([b.path for b in bs],
                                           [b.radius-b.error for b in bs], quad_segs=16))
            outer = sh.union_all(sh.buffer([b.path for b in bs],
                       [(b.radius+b.error)/np.cos(np.pi/64) for b in bs], quad_segs=16))
            if i == 1:
                bed = inner.area
                if name == "N1":
                    walls = 0
                    first = 0
                    for k, b in enumerate(bs):
                        if k+1 < len(bs) and bs[k+1].feature == b.feature and np.linalg.norm(
                                np.subtract(b.path.coords[-1], bs[k+1].path.coords[0])) < .025:
                            continue
                        path = bs[first:k+1]
                        first = k+1
                        if "wall" in b.feature.lower():
                            band = sh.union_all(sh.buffer([v.path for v in path],
                                                [v.radius-v.error for v in path], quad_segs=16))
                            if band.geom_type == "Polygon" and any(
                                    sh.Polygon(h).contains(start) for h in band.interiors):
                                walls += 1
                    if walls < 2:
                        raise ValueError(("incomplete nose hub walls", walls))
            else:
                for p in sh.get_parts(inner):
                    if previous is None or p.intersection(previous).area == 0:
                        unsupported.append([i, p.area])
                for j, b in enumerate(bs):
                    if j and np.linalg.norm(np.subtract(b.path.coords[0], bs[j-1].path.coords[-1])) < .025:
                        continue
                    tip = sh.Point(b.path.coords[0]).buffer(b.radius-b.error)
                    if previous is None or tip.intersection(previous).area == 0:
                        launches.append([i, b.line])
            previous = inner
            z = layer.z - layer.h/2
            r = np.linalg.norm(sh.get_coordinates(outer)-centre, axis=1).max()
            spans.append((i, layer.z-layer.h, layer.z, r))
            if spec["width"]+.12 <= z <= spec["pitch"]-.12:
                shaft.append(r)
            if r > spec["radius"]-.12:
                treads[int(z > spec["pitch"]/2)].append(inner)
        if (not shaft or not all(treads) or bed is None or
                [row[0] for row in spans] != list(range(1, len(spans)+1))):
            raise ValueError(("missing wheelset material", name))
        # A projected inner tread guarantees at least this radius in every
        # rolling direction, while the outer envelope bounds all high spots.
        radii = []
        for tread in treads:
            ring = sh.union_all(tread)
            if ring.geom_type != "Polygon" or not sh.Polygon(ring.exterior).contains(start):
                raise ValueError(("broken tread", name))
            radii.append(ring.exterior.distance(start))
        high = max(row[-1] for row in spans)
        rows[name] = dict(bed_mm2=bed, unsupported=unsupported, tread_min_mm=radii,
                          tread_max_mm=high, roll_range_bound_mm=high-min(radii),
                          shaft_max_mm=max(shaft), layers=len(spans), launches=launches,
                          outer_by_layer=spans)
        if name == "N1":
            rows[name]["first_layer_walls"] = walls
    return rows


def envelopes(plate):
    record = read(plate/"axles.json")
    with zipfile.ZipFile(ref(*record["passes"][-1]["project"])[0]) as archive:
        with archive.open("Metadata/plate_1.gcode") as stream:
            layers, _ = parse_gcode(io.TextIOWrapper(stream))
    rows = measure(layers, record["layout"])
    if set(rows) != {k for k, _ in axles()}:
        raise ValueError("missing wheelsets")
    solids = {}
    for name, row in rows.items():
        spec = record["layout"][name]
        centre = (spec["pitch"] + spec["width"])/2
        # The radius already includes measured runout. Circumscribe each
        # printed slab and sweep its complete +/-0.20 mm axial travel.
        slabs = []
        for _, lo, hi, radius in row["outer_by_layer"]:
            r = radius/np.cos(np.pi/96)
            slabs.append(md.Manifold.cylinder(hi-lo+.40, r, r, 96)
                         .translate((0, 0, lo-.20-centre)))
        solids[name] = union(slabs).rotate((-90, 0, 0))
        if solids[name].status() != md.Error.NoError or len(solids[name].decompose()) != 1:
            raise ValueError(("invalid swept rotor", name))
    return solids, rows


def fold(moving, fixed, pivot, axis, angle, search=.6):
    radius = np.linalg.norm(np.cross(arr(moving)[0]-pivot, axis), axis=1).max()
    steps = int(np.ceil(radius*abs(np.deg2rad(angle))/.04))
    delta = np.deg2rad(angle)/steps
    turns = Rotation.from_rotvec(np.arange(steps+1)[:, None]*delta*axis).as_matrix()
    base = moving.translate(-pivot)
    gap, index = min((base.transform(np.c_[t, pivot]).min_gap(fixed, search), i)
                     for i, t in enumerate(turns))
    # A point can travel at most this chord to its nearest sampled pose.
    return dict(sample_mm=gap, lower_mm=gap-2*radius*np.sin(abs(delta)/4),
                witness_deg=index*angle/steps, samples=steps+1)


def clearance(body, plate, reference_plate, previous):
    rec = read(body/"one-piece.json")
    frozen = read(ref(*read(body.parent/"inputs.json")["frozen"])[0])
    layout = read(ref(*frozen["layout"])[0])["groups"]
    nose = read(ref(*rec["nose"]["source"])[0])["datum"]
    insert = read(ref(*rec["nose"]["cradle"])[0])
    carrier = array_mesh(ref(*insert["parts"]["carrier"])[0])
    shell = [array_mesh(ref(*s["mesh"])[0]) for s in rec["slots"].values()]

    def region(lo, hi):
        roi = box(lo, hi)
        return union([part ^ roi for part in shell])

    rotors, rows = envelopes(plate)
    controls, _ = envelopes(reference_plate)
    old, _ = envelopes(previous)
    gaps, failed = {}, {}
    pivot = np.array(nose["J"])
    axis = np.array([0., 1., 0.])
    front = region((-1, -7, -1), (30, 7, 20))
    for label, obstacle in (("carrier", carrier), ("skin", front)):
        gaps[label] = fold(rotors["N1"].translate(nose["C"]), obstacle, pivot, axis, 119.4)
    for label, group in (("N1", controls), ("old_shoulder", old)):
        failed[label] = fold(group["N1"].translate(nose["C"]), carrier, pivot, axis, 119.4)
    print("Nose", gaps, "controls", failed, flush=True)
    hull = region((80, -13, -1), (122, 13, 24))
    for hand in "LR":
        name = "Wing-"+hand
        wing = solid(Path(ref(*frozen["bed"][name+"-3.stl"])[0]))
        wing = wing.translate(-np.asarray(layout[name]["offset"])).rotate(-np.asarray(layout[name]["rotation"]))
        fixed = (hull + wing) ^ box((80, -23, -1), (122, 23, 24))
        if hand == "L":
            fixed = fixed.mirror((0, 1, 0))
        # In the right-hand frame the body truck must fold first.
        trucks = {}
        for kind in "WB":
            centres, pivot, axis, _ = stations(kind)
            key = kind+hand
            def truck(group):
                return union([group[key+str(i)].translate(p) for i, p in enumerate(centres, 1)])
            moving = trucks[kind] = truck(rotors)
            if len(moving.decompose()) != len(centres):
                raise ValueError(("axles interfere", key))
            failed[key] = fold(truck(controls), fixed, pivot, axis, -90.)
        b, w = trucks["B"], trucks["W"]
        _, p, a, _ = stations("B")
        gaps["B"+hand] = fold(b, fixed+w, p, a, -90.)
        stowed = b.translate(-p).transform(np.c_[Rotation.from_rotvec(-np.pi/2*a).as_matrix(), p])
        _, p, a, _ = stations("W")
        gaps["W"+hand] = fold(w, fixed+stowed, p, a, -90.)
        failed["wing_first_"+hand] = fold(w, b, p, a, -90.)
        print(hand, gaps["B"+hand], gaps["W"+hand], "wrong order", failed["wing_first_"+hand], flush=True)
    write(plate/(body.name+"-fold.json"), dict(body=ref(body/"one-piece.json"),
          axles=ref(plate/"axles.json"), reference=ref(reference_plate/"axles.json"),
          previous=ref(previous/"axles.json"), gaps=gaps, controls=failed,
          first_layer_walls=rows["N1"]["first_layer_walls"],
          worst_roll_mm=max(r["roll_range_bound_mm"] for r in rows.values()),
          scope="Printed rotors at prescribed pivots versus exported shell, wings, carrier and same-side truck. No bearing, shutter, leg or lock claim."))
    if any(g["lower_mm"] < .15 for g in gaps.values()):
        raise ValueError(("insufficient wheel clearance", gaps))
    if any(g["sample_mm"] >= .15 for g in failed.values()):
        raise ValueError(("inactive wheel controls", failed))
    print("NEGATIVE CONTROL OK", {k: v["sample_mm"] for k, v in failed.items()})


def build(dst, nose=None):
    """nose: N2 wheel pair (aircraft frame, axle along y through the origin, ground flat down). It replaces
    the parametric N1, prints standing on its treads and is gated by its own nose-run slice (G3-print)."""
    dst.mkdir(exist_ok=False)
    layout, objects, spec = {}, [], {}
    for i, (name, params) in enumerate(axles()):
        xy = [113 + 10*(i % 4), 118 + 10*(i // 4)]
        if name == "N1" and nose:
            m = array_mesh(nose)
            pair, params = m.translate((*xy, -m.bounding_box()[2])), dict(mesh=ref(nose))
        else:
            pair = rotor(**params).translate((*xy, 0))
        stl = encode(dst/(name+".stl"), *arr(pair))
        objects.append(dict(path=stl[0], count=1, filaments=[2], assemble_index=[i+1]))
        spec[str(i+1)] = dict(name=name, extruder=2, settings={"wall_loops": "3"})
        layout[name] = dict(**params, stl=stl, xy=xy)
    write(dst/"plates.json", dict(plates=[dict(plate_name="A380 paired axles",
                                               need_arrange=False, objects=objects)]))
    write(dst/"objects.json", spec)
    assemble_plates(dst)
    previous = dst/"trial.3mf"
    passes = []
    for label in ("sliced", "reopened"):
        target = dst/(label+".3mf")
        run(dst, label, [BS, "--slice", "1", "--export-3mf", target, previous])
        costs, _ = plate_costs(target)
        cost, = costs
        result, = read(dst/"result.json")["sliced_plates"]
        with zipfile.ZipFile(target) as archive:
            owners = groups(archive)[2]
            if len(owners) != 11 or set(owners) != set(layout):
                raise ValueError("missing paired axles")
            for name, (obj, _, _, parts) in owners.items():
                if (meta(obj, "extruder") != "2" or set(parts) != {name+".stl"} or
                        parts[name+".stl"]["slot"] != "2"):
                    raise ValueError(("changed axle or filament", name))
            with archive.open("Metadata/plate_1.gcode") as stream:
                layers, _ = parse_gcode(io.TextIOWrapper(stream))
        if any("support" in b.feature.lower() for layer in layers for b in layer.beads):
            raise ValueError("unexpected support inside wheelset")
        rows = measure(layers, layout)
        passes.append(dict(project=ref(target), cost=cost, rows=rows, warning=result["warning_message"]))
        print(label, cost["time"], cost["grams"], "g; unanchored",
              sum(len(r["unsupported"]) for r in rows.values()), "max roll bound",
              max(r["roll_range_bound_mm"] for r in rows.values()), result["warning_message"])
        previous = target
    write(dst/"axles.json", dict(layout=layout, passes=passes,
          scope="Separate paired rotors only; installed bearings and loads not qualified."))
    if any(p["warning"] or any(r["unsupported"] or r["launches"] or r["roll_range_bound_mm"] > .20
                               for r in p["rows"].values()) for p in passes):
        raise ValueError("unsupported or non-round paired wheels")


if __name__ == "__main__":
    if sys.argv[1] == "clearance":
        clearance(*(Path(p).resolve() for p in sys.argv[2:]))
    else:
        build(Path(sys.argv[1]).resolve(), *(Path(p).resolve() for p in sys.argv[2:3]))
