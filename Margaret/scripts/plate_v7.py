"""Lay Margaret v7 out on the Bambu P2S plates (run in Blender -b --factory-startup -P plate_v7.py).

Reads the assembled per-colour STLs from MARGARET_OUT, applies print orientations, places every
component on its 256 x 256 plate and writes per-colour STLs that keep their relative offsets
(plate.json uses assemble_index so Bambu Studio merges colours into one object and does not re-arrange).
Rev 17: one project, four plates (1 upper hull; 2 lower hull + keel + rudder; 3 spars + wheels; 4 display stand +
display sail), support blockers over both mast-bore halves (the slicer otherwise fills the blind socket with a support
column that stops the mast 5.8 mm high), and objects.json for patch3mf.py (real names, object filament, per-object
settings).
"""
import bpy, bmesh, json, math, os, struct
from mathutils import Matrix, Vector

OUT = os.environ["MARGARET_OUT"]
PLATE = os.path.join(OUT, "plate"); os.makedirs(PLATE, exist_ok=True)
BED = 256.0
WHITE, BLUE, INK, TEAK = 1, 2, 3, 4
BLACK = INK   # rev 27: 4 filaments max - navy replaced by black, one black spool in slot 3
R = lambda deg, ax: Matrix.Rotation(math.radians(deg), 4, ax)
# component: ([(part, filament)], print orientation, plate centre (x, y)); "bed" = STL already in print orientation
PLATES = [("Margaret 1 - upper hull, seam ring", ["Hull_upper", "Seam_ring"]),
          ("Margaret 2 - lower hull, keel, rudder", ["Hull_lower", "Fin_cap", "Ballast_cup", "Rudder"]),
          ("Margaret 3 - mast, furler, boom, wheels", ["Mast", "Furler", "Boom", "Wheel_Port", "Wheel_Starboard"]),
          ("Margaret 4 - display stand and display sail", ["Stand", "Display_sail"])]
PROP_PARTS = ["Prop_strut", "Propeller", "Propeller_spare", "Prop_cap", "Prop_cap_spare"]
UNIT_PARTS = ["Prop_strut", "Prop_unit", "Prop_unit_spare", "Propeller_kit", "Prop_cap_kit"]
WINDEX_PARTS = ["Windex", "Windex_spare", "Windex_spare2"] if os.path.exists(os.path.join(OUT, "Windex.stl")) else []
STRUT_ON_HULL = os.path.exists(os.path.join(OUT, "Lower_blue_strut.stl"))   # rev 25: strut printed with the lower hull
if STRUT_ON_HULL:
    UNIT_PARTS.remove("Prop_strut")
if os.path.exists(os.path.join(OUT, "Prop_unit-bed.stl")):      # rev 22: one-piece prop units + one 3-part kit as fallback
    PLATES.append(("Margaret 5 - one-piece propeller%s, fallback kit, Windex (black, one spool)" % ("" if STRUT_ON_HULL else ", strut"),
                   UNIT_PARTS+WINDEX_PARTS))
elif os.path.exists(os.path.join(OUT, "Prop_strut-bed.stl")):   # rev 21: prop_v7.py was run on this build
    PLATES.append(("Margaret 5 - propeller, strut, spinner (black, one spool)", PROP_PARTS))
MAIN = {"Hull_upper": WHITE, "Hull_lower": BLUE, "Fin_cap": BLUE, "Ballast_cup": BLUE, "Rudder": BLUE, "Mast": WHITE,
        "Furler": WHITE, "Boom": WHITE, "Wheel_Port": INK, "Wheel_Starboard": INK, "Stand": WHITE, "Display_sail": WHITE,
        "Prop_strut": BLACK, "Propeller": BLACK, "Propeller_spare": BLACK, "Prop_cap": BLACK, "Prop_cap_spare": BLACK,
        "Prop_unit": BLACK, "Prop_unit_spare": BLACK, "Propeller_kit": BLACK, "Prop_cap_kit": BLACK,
        "Seam_ring": WHITE, "Windex": BLACK, "Windex_spare": BLACK, "Windex_spare2": BLACK}
SETTINGS = {"Stand": {"enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "0",
                      "wall_loops": "3", "sparse_infill_density": "15%"},
            "Display_sail": {"enable_support": "0", "wall_loops": "3", "sparse_infill_density": "15%"}}
for _n in PROP_PARTS+UNIT_PARTS+WINDEX_PARTS:                     # small solid parts, no supports
    SETTINGS[_n] = {"enable_support": "0", "wall_loops": "3"}
# rev 27: the 0.84 x 3.0 mm seam ring, 150 mm long - a brim keeps the thin loop flat and on the bed
SETTINGS["Seam_ring"] = {"enable_support": "0", "brim_type": "outer_and_inner", "brim_width": "4"}
COMPONENTS = {
    "Hull_lower": ([("Lower_blue", BLUE), ("Lower_white", WHITE), ("Lower_ink", INK)], R(180, "X"), (107.0, 30.9)),
    "Hull_upper": ([("Upper_white", WHITE), ("Upper_ink", INK), ("Window_ink", INK), ("Upper_teak", TEAK)],
                   Matrix.Identity(4), (107.0, 92.8)),
    # rev 12: the rev 11 printed railings were removed
    # display furler (stays ashore when sailing): flat face y=-0.6 down, turned along the free band
    "Furler": ([("Furler", WHITE), ("Furler_ink", INK)], ("scanZ", R(90, "X"), 95.0, 118.0), (128.0, 150.0)),  # rev16: thicker furler, re-centred in the free band
    # rev 27: seam ring (glued into the lower half, locates the upper), printed upside down: square top on the bed
    "Seam_ring": ([("Seam_ring", WHITE)], R(180, "X"), (107.0, 178.0)),
    "Fin_cap": ([("Fin_cap", BLUE)], Matrix.Identity(4), (31.0, 171.4)),
    "Ballast_cup": ([("Ballast_cup", BLUE)], Matrix.Identity(4), (95.0, 172.3)),
    "Rudder": ([("Rudder", BLUE), ("Rudder_ink", INK)], R(90, "Z") @ R(90, "X"), (163.0, 170.3)),
    "Wheel_Port": ([("Wheel_Port", INK), ("WheelSpokes_Port", WHITE)], R(-90, "Y"), (194.0, 171.1)),
    "Wheel_Starboard": ([("Wheel_Starboard", INK), ("WheelSpokes_Starboard", WHITE)], R(-90, "Y"), (212.0, 171.1)),
    "Boom": ([("Boom", WHITE)], Matrix.Identity(4), (40.0, 184.1)),
    # mast prints on its flat aft face; the black shroud frame (now spread to the outboard chainplates) lies on the
    # bed in that same plane along the top edge
    "Mast": ([("Mast", WHITE), ("Shrouds", INK)], R(-90, "Y"), (128.0, 227.0)),
    # plate 4: the stand and display sail come already in print orientation from stand_neck.py / display_sail.py
    "Stand": ([("stand/Stand-bed", WHITE)], "bed", (152.0, 150.0)),
    "Display_sail": ([("dsail/Display_sail-bed", WHITE), ("dsail/Display_sail_ink-bed", INK)], "bed", (50.0, 128.0)),
    # plate 5 (rev 21): prop_v7.py writes these in print orientation; a spare prop and spinner print alongside
    "Prop_strut": ([("Prop_strut-bed", BLACK)], "bed", (128.0, 128.0)),
    "Propeller": ([("Propeller-bed", BLACK)], "bed", (114.0, 146.0)),
    "Propeller_spare": ([("Propeller-bed", BLACK)], "bed", (142.0, 146.0)),
    "Prop_cap": ([("Prop_cap-bed", BLACK)], "bed", (114.0, 112.0)),
    "Prop_cap_spare": ([("Prop_cap-bed", BLACK)], "bed", (142.0, 112.0)),
    # plate 5 (rev 22): two print-in-place units (rotor + captive pin) and one rev 21 kit (prop + spinner) as fallback
    "Prop_unit": ([("Prop_unit-bed", BLACK)], "bed", (114.0, 146.0)),
    "Prop_unit_spare": ([("Prop_unit-bed", BLACK)], "bed", (142.0, 146.0)),
    "Propeller_kit": ([("Propeller-bed", BLACK)], "bed", (114.0, 112.0)),
    "Prop_cap_kit": ([("Prop_cap-bed", BLACK)], "bed", (142.0, 112.0)),
    # rev 27: Windex, printed upside down (roof, arrow and vane flush on the bed), two spares - it is 12 mm long
    "Windex": ([("Windex", BLACK)], R(180, "X"), (100.0, 129.0)),
    "Windex_spare": ([("Windex", BLACK)], R(180, "X"), (128.0, 129.0)),
    "Windex_spare2": ([("Windex", BLACK)], R(180, "X"), (156.0, 129.0)),
}
if STRUT_ON_HULL:
    COMPONENTS["Hull_lower"] = ([("Lower_blue_strut", BLUE)]+COMPONENTS["Hull_lower"][0][1:],)+COMPONENTS["Hull_lower"][1:]
# rev 29: one-piece hull (build with MARGARET_ONEPIECE=solid): printed deck-up on plate 1; the closed cavity is three
# colour-band modifier volumes (no walls or shells, lightning infill) so the slicer carries the deck; keel, bulb and rudder
# move to plate 2 on their own
ONE_PIECE = json.load(open(os.path.join(OUT, "stats.json"))).get("one_piece", "")
MODIFIERS = {}
if ONE_PIECE:
    PLATES[0] = ("Margaret 1 - hull (one piece)", ["Hull"])
    PLATES[1] = ("Margaret 2 - keel, bulb, rudder", ["Fin_cap", "Ballast_cup", "Rudder"])
    COMPONENTS["Hull"] = ([("Lower_blue_strut" if STRUT_ON_HULL else "Lower_blue", BLUE), ("Lower_white", WHITE),
                           ("Lower_ink", INK), ("Upper_white", WHITE), ("Upper_ink", INK), ("Window_ink", INK),
                           ("Upper_teak", TEAK)], Matrix.Identity(4), (128.0, 150.0))
    MAIN["Hull"] = WHITE
    # r1 review: 3 interface layers at 0.25 mm (the blue bottom now prints on supports), 3 mm brim round the keel flat
    # and the strut boss, the only two bed contacts
    SETTINGS["Hull"] = {"enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
                        "support_interface_top_layers": "3", "support_interface_spacing": "0.25",
                        "support_interface_pattern": "rectilinear", "brim_type": "outer_only", "brim_width": "3",
                        "bridge_flow": "0.85"}
    # lightning only holds up the ceilings (deck, soles, benches); 0.30 mm lines and 0.85 bridge flow take 2.3 g out of
    # the hull above the waterline (sliced 46.47 -> 44.14 g, same bridge spans), which goes back in as lead
    CAVITY_SETTINGS = {"wall_loops": "0", "top_shell_layers": "0", "bottom_shell_layers": "0", "top_shell_thickness": "0",
                       "bottom_shell_thickness": "0", "sparse_infill_pattern": "lightning", "sparse_infill_density": "10%",
                       "sparse_infill_line_width": "0.3"}
    MODIFIERS["Hull"] = [("_Cavity_%d" % f, f) for f in (BLUE, WHITE, INK)]
COMPONENTS.update(json.loads(os.environ.get("PLATE_OVERRIDE", "{}")))
SEAM = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hull_params_v7.json")))["seam"]


def heel_box():
    """Mast heel footprint (assembled export coordinates) below the deck, from Mast.stl."""
    pts = [p for t in tris_of("Mast") for p in t if p.z < 0.0]
    return [min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)]


def box_tris(x0, x1, y0, y1, z0, z1):
    v = [Vector((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    q = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return [(v[a], v[b], v[c]) for a, b, c, d in q] + [(v[a], v[c], v[d]) for a, b, c, d in q]


def tris_of(name):
    bpy.ops.wm.stl_import(filepath=os.path.join(OUT, name+".stl"))
    ob = bpy.context.selected_objects[0]
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    if bad:
        raise RuntimeError("%s has %d non-manifold edges" % (name, bad))
    out = [tuple(v.co.copy() for v in f.verts) for f in bm.faces]
    bm.free(); bpy.data.objects.remove(ob, do_unlink=True)
    return out


def scan_z(tris, base, a0, a1):
    """Turn about Z (after base) to the angle with the smallest y-extent: long display parts lie along x."""
    pts = [base @ p for t in tris for p in t]
    best = None
    for k in range(int((a1-a0)*4)+1):
        a = a0+k*0.25
        m = R(a, "Z")
        ys = [(m @ p).y for p in pts]
        if best is None or max(ys)-min(ys) < best[0]:
            best = (max(ys)-min(ys), a)
    print("SCANZ angle", best[1], "y extent", round(best[0], 2))
    return R(best[1], "Z") @ base


hx0, hx1, hy0, hy1 = heel_box()
# support blockers over the mast bore (assembled coordinates): the blind lower socket (z SEAM-5.8 .. SEAM) through its
# overhanging floor, from below the bed; the upper through-bore from below the bed up past where it opens
BLOCKERS = {"Hull_lower": [(hx0-0.9, hx1+0.9, hy0-0.9, hy1+0.9, SEAM-7.0, SEAM+1.0)],
            "Hull_upper": [(hx0-0.9, hx1+0.9, hy0-0.9, hy1+0.9, SEAM-1.0, SEAM+27.0)]}
# rev 19: the rudder bore was filled with support (rev 27: the lug holes are gone - the seam ring replaced them)
_st = json.load(open(os.path.join(os.environ["MARGARET_OUT"], "stats.json")))
_rx = _st["rudder_x"]
BLOCKERS["Hull_lower"].append((_rx-2.0, _rx+2.0, -2.0, 2.0, SEAM-15.0, SEAM+1.0))
BLOCKERS["Hull_upper"].append((_rx-2.0, _rx+2.0, -2.0, 2.0, SEAM-1.0, SEAM+12.0))
if ONE_PIECE:   # the fin slot and the rudder bore open downwards onto the support field
    _fs = _st["fin_slot"]
    BLOCKERS["Hull"] = [(_fs["x"][0]-0.6, _fs["x"][1]+0.6, -_fs["hw"]-0.7, _fs["hw"]+0.7, -20.0, _fs["top_z"]+0.5),
                        (_rx-2.0, _rx+2.0, -2.0, 2.0, -20.0, 12.0)]
plates, layout, objects, idx = [], {}, {}, 0
for pname, comps in PLATES:
  recipe = []
  for comp in comps:
    members, rot, centre = COMPONENTS[comp]
    idx += 1
    objects[str(idx)] = {"name": comp, "extruder": MAIN[comp], "settings": SETTINGS.get(comp, {})}
    data = {}
    raw = [(fil, tris_of(part)) for part, fil in members]
    if rot == "bed":
        rot = Matrix.Identity(4)
    if isinstance(rot, tuple):
        rot = scan_z([t for _, ts in raw for t in ts], *rot[1:])
    for fil, ts in raw:
        data.setdefault(fil, []).extend(tuple(rot @ p for p in t) for t in ts)
    pts = [p for ts in data.values() for t in ts for p in t]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    off = Vector((centre[0]-(lo.x+hi.x)/2, centre[1]-(lo.y+hi.y)/2, -lo.z))
    box = [lo.x+off.x, lo.y+off.y, hi.x+off.x, hi.y+off.y, hi.z-lo.z]
    if box[0] < 2 or box[1] < 2 or box[2] > BED-2 or box[3] > BED-2:
        raise RuntimeError("%s off the bed: %s" % (comp, [round(v, 1) for v in box]))
    layout[comp] = {"plate": len(plates)+1, "box": [round(v, 2) for v in box], "rotation": [list(r) for r in rot],
                    "offset": list(off)}
    if box[2] > 212.0 and box[1] < 64.0:
        raise RuntimeError("%s on the prime tower: %s" % (comp, [round(v, 1) for v in box]))
    vols = sorted(data.items())
    for mname, mfil in MODIFIERS.get(comp, []):
        vols.append((("mod", mfil, mname), [tuple(rot @ p for p in t) for t in tris_of(mname)]))
    for k, b in enumerate(BLOCKERS.get(comp, [])):
        vols.append(("blk%d" % k, [tuple(rot @ p for p in t) for t in box_tris(*b)]))
    for fil, ts in vols:
        path = os.path.join(PLATE, "%s-%s.stl" % (comp, ("mod%d" % fil[1]) if isinstance(fil, tuple) else fil))
        with open(path, "wb") as f:
            f.write(bytes(80)+struct.pack("<I", len(ts)))
            for t in ts:
                a, b, c = [p+off for p in t]
                n = (b-a).cross(c-a)
                n = n.normalized() if n.length > 0 else n
                f.write(struct.pack("<12fH", *n, *a, *b, *c, 0))
        if isinstance(fil, tuple):
            recipe.append({"path": path, "count": 1, "filaments": [fil[1]], "assemble_index": [idx], "subtype": "modifier_part"})
            objects[str(idx)].setdefault("parts", {})[os.path.basename(path)] = dict(CAVITY_SETTINGS, extruder=str(fil[1]))
            print("MODIFIER", comp, os.path.basename(path), "filament", fil[1], len(ts), "tris")
        elif isinstance(fil, str):
            zs = [p.z+off.z for t in ts for p in t]
            print("BLOCKER", comp, "bed z %.2f .. %.2f" % (min(zs), max(zs)))
            recipe.append({"path": path, "count": 1, "filaments": [1], "assemble_index": [idx],
                           "subtype": "support_blocker"})
        else:
            recipe.append({"path": path, "count": 1, "filaments": [fil], "assemble_index": [idx]})
    print("PLACED", len(plates)+1, comp, [round(v, 1) for v in box])
  plates.append({"plate_name": pname, "need_arrange": False, "objects": recipe})

for i, (a, ba) in enumerate(layout.items()):
    for b, bb in list(layout.items())[i+1:]:
        if ba["plate"] == bb["plate"] and ba["box"][0] < bb["box"][2]+1.5 and bb["box"][0] < ba["box"][2]+1.5 and \
           ba["box"][1] < bb["box"][3]+1.5 and bb["box"][1] < ba["box"][3]+1.5:
            raise RuntimeError("overlap %s / %s" % (a, b))
json.dump({"plates": plates}, open(os.path.join(PLATE, "plate.json"), "w"), indent=1)
json.dump(objects, open(os.path.join(PLATE, "objects.json"), "w"), indent=1)
json.dump(layout, open(os.path.join(PLATE, "layout.json"), "w"), indent=1)
print("PLATE OK", len(plates), "plates", sum(len(p["objects"]) for p in plates), "volumes")
