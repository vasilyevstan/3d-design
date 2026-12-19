"""Stand for the continuous hull. Coordinates are display millimetres."""
import io
from pathlib import Path
import sys
import zipfile

import manifold3d as md
import numpy as np
import shapely as sh
from shapely.affinity import affine_transform

from airframe_plates import assemble_plates, run
from c2_geometry import array_mesh, read, ref, save_mesh, solid, write
from c2_issue import plate_costs
from c2r_crown import encode
from c3_audit import topo, weld
from c3_detail import align, arr, box, standcut, union
from c3_interfaces import sweep
from coupon_paths import parse_gcode
from coupon_slice import BS
from stand_seated import Stock, T


def build(root, body, dst, relief=None):
    frozen = read(ref(*read(root/"inputs.json")["frozen"])[0])
    g = read(body/"one-piece.json")
    seat = Path(ref(*frozen["stand_seat"])[0])
    file, digest = read(seat)["stand"]
    original = solid(Path(ref(seat.parent/file, digest)[0]))
    cut, source = standcut(frozen)
    if source != g["socket"]:
        raise ValueError("stand socket changed")
    display = np.array(read(source[0])["display_matrix"])
    roi = box((65, -14, 0), (125, 14, 21))
    host = align(union([array_mesh(ref(*part["native64"])[0]) ^ roi
                        for part in g["slots"].values()]), display)
    socket = align(cut, display)
    roof = socket.bounding_box()[5]
    shoulder = 29.60
    section = socket.slice(34.)
    # The 45-degree key face also sets the X clearance at the aft corner.
    # Leave 0.01 more stock at each end for the layer steps in the tilted socket.
    x, y, X, Y = section.bounds()
    flats = md.CrossSection.square((X-x-.38, Y-y-.40)).translate((x+.19, y+.20))
    key = (section.offset(-.174, md.JoinType.Miter) ^ flats).simplify(.00001)
    # The old offset pilot ran 2.2 mm through this roof. Seat on the full
    # keyed section instead, preserving the curved neck and bed footprint.
    neck = original.trim_by_plane((0, 0, -1), -shoulder)
    # A nominal 37.00 mm peg ends at 37.04 in the slice. The first tilted
    # roof step begins at 36.94. Stop one print layer earlier.
    peg = key.extrude(roof-shoulder).translate((0, 0, shoulder-.12))
    stand = (neck + peg).simplify(.000025)
    kept = None
    if relief is not None:
        # Lead ruling R3: clear the hanging inboard doors over peg play; peg and seat untouched.
        cut = align(array_mesh(relief), display)
        z0, z1 = cut.bounding_box()[2], cut.bounding_box()[5]
        zs = np.linspace(max(z0, 0.)+.05, min(z1, shoulder)-.05, 25)
        before = [stand.slice(z).area() for z in zs]
        if (peg ^ cut).volume() > 0:
            raise ValueError("relief reaches the peg")
        stand = (stand - cut).simplify(.000025)
        kept = min(stand.slice(z).area()/a for z, a in zip(zs, before) if a > 0)
        if kept < .90:
            raise ValueError(("neck section below 90 %", kept))
    if stand.status() != md.Error.NoError or len(stand.decompose()) != 1:
        raise ValueError("disconnected stand")
    v, f = arr(stand)
    for row in (topo(v.astype("f4"), f), topo(*weld(v.astype("f4"), f))):
        if any(row[k] for k in ("open", "three", "four", "higher", "duplicates", "zero", "bowties", "crossings")):
            raise ValueError(("stand topology", row))
    travel = sweep(stand, host, [0, 0, -18])
    gap = stand.trim_by_plane((0, 0, -1), -(roof-.30)).min_gap(host, 1.)
    backwards = stand.rotate((0, 0, 180)).translate((2*read(source[0])["site"][0], 0, 0))
    controls = [(part ^ host).volume() for part in (original, backwards)]
    if (max(travel[k] for k in ("full_swept_intersection_mm3", "max_seated_mm3", "end_mm3")) > 1e-7
            or not .15 <= gap <= .25 or min(controls) < .01):
        raise ValueError(("stand seating", travel, gap, controls))
    dst.mkdir(exist_ok=False)
    offset = np.r_[128. - (v[:, :2].max(0) + v[:, :2].min(0))/2, -v[:, 2].min()]
    stl = encode(dst/"Stand-1.stl", v+offset, f)
    write(dst/"stand.json", dict(body=ref(body/"one-piece.json"), mesh=save_mesh(dst/"stand.npz", stand),
          offset=offset, stl=stl, socket=source, display=display, insertion=travel, gap_mm=gap,
          contact_mm2=key.area(), original_reversed_mm3=controls,
          **({"relief": ref(Path(relief)), "neck_section_kept": kept} if relief is not None else {})))
    write(dst/"objects.json", {"1": dict(name="Stand", extruder=1, settings={"wall_loops":"3"})})
    obj = dict(path=stl[0], count=1, filaments=[1], assemble_index=[1])
    write(dst/"plates.json", dict(plates=[dict(plate_name="A380 support", need_arrange=False, objects=[obj])]))
    assemble_plates(dst)
    previous = dst/"trial.3mf"
    passes = []
    for label in ("sliced", "reopened"):
        target = dst/(label+".3mf")
        run(dst, label, [BS, "--slice", "1", "--export-3mf", target, previous])
        rows, parts = plate_costs(target)
        cost, = rows
        result, = read(dst/"result.json")["sliced_plates"]
        if (set(parts) != {"Stand-1.stl"} or cost["transitions"] or set(cost["spool_map"]) != {"1"}
                or cost["grams"] > 18 or result["warning_message"]):
            raise ValueError(("stand slice", cost, parts, result["warning_message"]))
        passes.append(dict(project=ref(target), cost=cost))
        previous = target
    write(dst/"slices.json", dict(stand=ref(dst/"stand.json"), passes=passes))
    print("Stand", cost["time"], cost["grams"], "g, CAD gap", gap, "control overlaps", controls,
          *(("neck section kept", round(kept, 4)) if kept is not None else ()))


def stock(plate, bed):
    record = read(plate/"slices.json")
    with zipfile.ZipFile(ref(*record["passes"][-1]["project"])[0]) as archive:
        with archive.open("Metadata/plate_1.gcode") as stream:
            layers, _ = parse_gcode(io.TextIOWrapper(stream))
    rows = []
    for layer in layers:
        for b in layer.beads:
            if b.auxiliary:
                continue
            xy = np.asarray(b.path.coords)
            rows.extend([(*a, *p, 2*b.radius, b.error, layer.z, b.height, b.line)
                         for a,p in zip(xy, xy[1:])])
    a = np.array(rows)
    return Stock(a[:, :2], a[:, 2:4], *(a[:, k] for k in range(4, 9)), bed), layers


def roof_clearance(key_layers, body_layers, stand, offset):
    def footprints(beads):
        return sh.union_all(sh.buffer([b.path for b in beads],
                            [(b.radius+b.error)/np.cos(np.pi/64) for b in beads], quad_segs=16))

    ox, oy, oz = stand["offset"]
    display = np.asarray(stand["display"])
    c, s = display[0, 0], display[0, 2]
    dx, dy, dz = offset
    top = key_layers[-1].z-oz
    key = footprints([b for layer in key_layers if layer.z-oz > 29.6
                      for b in layer.beads if not b.auxiliary])
    key = affine_transform(key, [1, 0, 0, 1, -ox, -oy])
    if key.is_empty or not np.isclose(c, np.cos(np.deg2rad(15))):
        raise ValueError("missing stand or unexpected display transform")
    minima = []
    for i, layer in enumerate(body_layers, 1):
        z = layer.z-layer.h-dz
        if z > 14:
            break
        beads = [q for q in layer.beads if not q.auxiliary and
                 q.bbox[0] < dx+103 and q.bbox[2] > dx+86]
        projected = affine_transform(footprints(beads),
                                     [c, 0, 0, 1, -dx*c+s*z+display[0, 3], -dy])
        # Enclose the full layer thickness, then bound the lowest display
        # height over the key by the furthest possible aft intersection.
        overlap = projected.buffer(s*layer.h).intersection(key)
        if not overlap.is_empty:
            X = overlap.bounds[2]
            minima.append((z/c-s/c*(X-display[0, 3])+display[2, 3], i))
    low, layer = min(minima)
    return dict(peg_top_mm=top, roof_lower_mm=low, layer=layer,
                lower_gap_mm=low-top, previous_layer_taller_mm=low-(top+.12))


def fit(body, dst, plate_name="body-plate"):
    stand = read(ref(*read(dst/"slices.json")["stand"])[0])
    plate = body/plate_name
    rec = read(plate/"slices.json")
    if ref(body/"one-piece.json") != rec["body"] or read(ref(*rec["body"])[0])["socket"] != stand["socket"]:
        raise ValueError("wrong socket")
    peg, key_layers = stock(dst, T(t=stand["offset"]))
    hull, body_layers = stock(plate, T(t=rec["offset"]) @ np.linalg.inv(stand["display"]))
    from stand_seated import radial_gaps
    result = radial_gaps([hull], peg)
    roof = roof_clearance(key_layers, body_layers, stand, rec["offset"])
    output = (body if plate_name == "body-plate" else plate)/(dst.name+"-peg-paths.json")
    write(output, dict(body=rec["passes"][-1]["project"],
          stand=read(dst/"slices.json")["passes"][-1]["project"], roof=roof, **result))
    print("Peg witnesses", result["complete"], "/", result["requested"],
          "tight", result["too_tight"], "loose", result["too_loose"])
    if result["too_tight"] or result["too_loose"]:
        raise ValueError("sliced stand outside the 0.15-0.25 mm fit range")
    print("Roof after support removal", roof)
    if roof["lower_gap_mm"] <= 0:
        raise ValueError("key top interferes with the printed roof envelope")


if __name__ == "__main__":
    mode, root, body, dst, *args = sys.argv[1:]
    root = Path(root).resolve()
    if mode == "build" and len(args) <= 1:
        build(root, root/body, root/dst, *(Path(a).resolve() for a in args))
    elif mode == "fit":
        fit(root/body, root/dst, *args)
    else:
        raise SystemExit("expected build or fit, ROOT BODY STAND")
