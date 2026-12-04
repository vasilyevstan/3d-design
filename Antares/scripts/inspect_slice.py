#!/usr/bin/env python3
"""Re-check a local sliced Antares archive against the current assembled STL set."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

sys.dont_write_bytecode = True
from slice import FILAMENT, MACHINE, PROCESS, ROOT, digest, evidence, layout, output, palette, require, support, translated, union


def meta(node):
    return {m.get("key"): m.get("value") for m in node.findall("metadata") if m.get("key")}


def settings(actual, expected, label):
    for k, v in expected.items():
        require(actual.get(k) == v, f"{label}: {k}={actual.get(k)!r}; expected {v!r}")


def offset(node):
    values = list(map(float, node.attrib["transform"].split()))
    require(len(values) == 12 and values[:9] == [1, 0, 0, 0, 1, 0, 0, 0, 1], "Unexpected rotation/scale in 3MF")
    return values[9:]


def geometry(z, groups, target):
    model = ET.fromstring(z.read("3D/3dmodel.model"))
    require(model.get("unit") == "millimeter", "3MF not in mm")
    cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
    by_name = {g["group"]: g for g in groups}
    items = {i.attrib["objectid"]: i for i in model.findall("{*}build/{*}item")}
    objs = cfg.findall("object")
    require(len(items) == len(objs) == len(groups) and {meta(o)["name"] for o in objs} == set(by_name),
            "3MF group inventory changed")
    plates = {meta(i)["object_id"]: int(meta(p)["plater_id"])
              for p in cfg.findall("plate") for i in p.findall("model_instance")}
    require(len(cfg.findall("plate")) == 1, "The assembled vehicle/coupon must stay on a single plate")
    placed, faces, max_error = [], 0, 0
    for obj in objs:
        oid, cfgmeta = obj.attrib["id"], meta(obj)
        name = cfgmeta["name"]
        g = by_name[name]
        settings(cfgmeta, dict(extruder=str(g["slot"]), **support(target, g)), name)
        require(plates[oid] == g["plate"] and items[oid].get("printable") == "1", f"Plate mismatch: {name}")
        shift = offset(items[oid])
        base = model.find(f"{{*}}resources/{{*}}object[@id='{oid}']/{{*}}components")
        parts = {p.attrib["id"]: p for p in obj.findall("part")}
        expected = {Path(p["file"]).name: p for p in g["parts"]}
        expected.update({n: dict(bounds=b, faces=12, subtype="support_enforcer")
                         for n, b in g.get("support_enforcers", {}).items()})
        require(base is not None and len(base) == len(parts) == len(expected), f"Missing volumes: {name}")
        meshfile, meshes = None, None
        for component in base:
            pid = component.attrib["objectid"]
            part = parts[pid]
            pmeta = meta(part)
            source = pmeta["source_file"]
            p = expected.pop(source)
            kind = p.get("subtype", "normal_part")
            require(part.get("subtype") == kind, f"Volume type mismatch: {source}")
            if kind == "normal_part":
                effective_slot = int(pmeta.get("extruder", 0)) or int(cfgmeta["extruder"])
                require(effective_slot == p["slot"], f"Volume AMS mismatch: {source}")
            path = component.attrib["{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path"].lstrip("/")
            if path != meshfile:
                meshfile = path
                with z.open(path) as f:
                    meshes = ET.parse(f).getroot()
                require(meshes.get("unit") == "millimeter", f"Mesh not in mm: {source}")
            mesh = meshes.find(f"{{*}}resources/{{*}}object[@id='{pid}']/{{*}}mesh")
            require(mesh is not None, f"Missing mesh: {source}")
            tri = mesh.find("{*}triangles")
            count = p["faces"] - p.get("repeated_vertex_facets", 0)
            require(tri is not None and len(tri) == count,
                    f"Triangle inventory changed: {source}: archive {len(tri) if tri is not None else 0}, expected {count}")
            vertices = mesh.find("{*}vertices")
            require(vertices is not None and len(vertices) >= 4, f"Empty mesh: {source}")
            xyz = [[float(v.attrib[k]) for v in vertices] for k in "xyz"]
            lohi = [f(axis) for f in (min, max) for axis in xyz]
            off = [a+b for a, b in zip(offset(component), shift)]
            actual, want = translated(lohi, off), translated(p["bounds"], g["offset"])
            error = max(abs(a-b) for a, b in zip(actual, want))
            require(error < 0.002,
                    f"Registration changed: {source}: archive {actual}, expected {want}")
            if kind == "normal_part":
                placed.append(actual)
                faces += len(tri)
            max_error = max(max_error, error)
    parts = [p for g in groups for p in g["parts"]]
    return {"volumes": len(placed), "triangles": faces, "source_groups": sorted({p["source_group"] for p in parts}),
            "assembled_xyz_mm": [round(v, 5) for v in union([p["bounds"] for p in parts])],
            "archive_plate_xyz_mm": [round(v, 5) for v in union(placed)], "max_registration_error_mm": round(max_error, 7)}


def include(box, x0, y0, x1, y1, z):
    box[0] = min(box[0], x0, x1)
    box[1] = min(box[1], y0, y1)
    box[2] = min(box[2], z)
    box[3] = max(box[3], x0, x1)
    box[4] = max(box[4], y0, y1)
    box[5] = max(box[5], z)


EMPTY = [math.inf]*3 + [-math.inf]*3
AXIS = re.compile(rb"([XYE])(-?(?:\d+(?:\.\d*)?|\.\d+))")
TOOL = re.compile(rb"T(\d+)")
MODEL_FEATURES = {b"Outer wall", b"Inner wall", b"Overhang wall", b"Sparse infill", b"Internal solid infill",
                  b"Top surface", b"Bottom surface", b"Bridge", b"Internal Bridge", b"Gap infill",
                  b"Floating vertical shell", b"Ironing"}


def clipped(x0, y0, x1, y1, box, margin):
    a, b = 0., 1.
    for j, (p, q) in enumerate(((x0, x1), (y0, y1))):
        lo, hi, delta = box[j]-margin, box[j+3]+margin, q-p
        if not delta:
            if not lo <= p <= hi:
                return None
            continue
        u, v = (lo-p)/delta, (hi-p)/delta
        a, b = max(a, min(u, v)), min(b, max(u, v))
        if a > b:
            return None
    return a, b


class SupportAudit:
    """Keep actual G1 bead paths separate from prime, purge and travel."""
    def __init__(self, group):
        from bore_probe import BearingWitness
        self.bores = BearingWitness(group)
        self.off = group["offset"]
        self.regions = group["protected_world_mm"]
        self.hits = {k: {"moves": 0} for k in self.regions}
        self.bridges = {}
        self.cells = set()
        self.low = [math.inf] * (512*512)
        self.down = 0
        self.down_example = None
        self.samples = {"roof": [-9.2, -21, 40.5, 26.6, 21, 46],
                        "bonnet_skin": [-70.8, -20.5, 17.5, -25.5, 20.5, 27.5],
                        "boot_skin": [44.5, -20.5, 21.5, 70.8, 20.5, 29.5]}
        for side, s in (("L", -1), ("R", 1)):
            # The tapered lid edge and hinge cover, the A-pillar's first layers and the door header underside.
            for name, (x0, x1, a, b, z0, z1) in {"boot_taper": (54.8, 67, 18.5, 21.3, 29.5, 32.4),
                                                  "a_pillar_foot": (-32.6, -28.0, 19.17, 24.4, 30.9, 31.8),
                                                  "front_header": (-13.94, 3.5, 20.25, 22.75, 41.1, 43.2),
                                                  "rear_header": (5.2, 33.0, 20.25, 22.75, 40.2, 43.0)}.items():
                self.samples[f"{side}_{name}"] = [x0, min(s*a, s*b), z0, x1, max(s*a, s*b), z1]
        for name, b in self.regions.items():
            if name.endswith("_wheel"):
                x, y, z = [(a+c)/2 for a, c in zip(b[:3], b[3:])]
                side = 1 if y > 0 else -1
                y0, y1 = sorted([y+side*1.35, y+side*2.65])
                self.samples[name+"_head_core"] = [x-1.6, y0, z-2.51, x+1.6, y1, z-1.7]
                y0, y1 = sorted([y+side*3.48, y+side*6.22])
                self.samples[name+"_stem_foot"] = [x-2.10, y0, 0, x+2.10, y1, .30]
            elif name.endswith("_door") or "_shaft_" in name:
                self.samples[name+"_hardware"] = b
        self.backing = {k: {} for k in self.samples}
        self.runs, self.run_end = {}, None
        self.rows, self.older, self.backed_rows, self.row_z = [0]*512, [], [0]*512, None
        self.model_rows, self.model_layers, self.sideways = [0]*512, [], {}

    def next_layer(self, z):
        if self.row_z is not None:
            self.model_layers.append((self.row_z, self.model_rows))
            # One half-mm cell of lateral allowance in all directions. Keep a
            # generous two-layer vertical band, including prior support beads.
            rows = [v | v << 1 | v >> 1 for v in self.rows]
            cover = [rows[max(i-1, 0)] | row | rows[min(i+1, 511)] for i, row in enumerate(rows)]
            self.older.append((self.row_z, cover))
        self.older = [(h, r) for h, r in self.older if z-h <= .30]
        self.backed_rows = [0]*512
        for _, r in self.older:
            self.backed_rows = [a|b for a, b in zip(self.backed_rows, r)]
        self.rows, self.model_rows, self.row_z = [0]*512, [0]*512, z

    def sample(self, x0, y0, x1, y1, z, feature, width):
        self.bores.sample(x0,y0,x1,y1,z,width)
        support = feature.startswith(b"Support")
        if self.row_z != z:
            self.next_layer(z)
        ox, oy, oz = self.off
        near = [(name, box) for name, box in self.samples.items()
                if not support and box[2] <= z-oz <= box[5] and
                min(x0, x1)-ox <= box[3] and max(x0, x1)-ox >= box[0] and
                min(y0, y1)-oy <= box[4] and max(y0, y1)-oy >= box[1]]
        n = max(1, math.ceil(max(abs(x1-x0), abs(y1-y0))/.3))
        first_block = None
        # An open run continues into the next model G1 that starts where this one ended on the same layer.
        if support or (x0, y0, z) != self.run_end:
            self.runs = {}
        unbacked = {name: (0, length, xyz) for name, (length, xyz) in self.runs.items()}
        ends = {}
        step = math.hypot(x1-x0, y1-y0)/n
        for i in range(n+1):
            x, y = x0+(x1-x0)*i/n, y0+(y1-y0)*i/n
            ix, iy = int(x*2), int(y*2)
            if not (2 <= ix < 510 and 2 <= iy < 510):
                continue
            cell = iy*512+ix
            bit = 1 << ix
            self.rows[iy] |= bit
            if not support:
                self.model_rows[iy] |= bit
            for name, box in near:
                if not (box[0] <= x-ox <= box[3] and box[1] <= y-oy <= box[4]):
                    continue
                r = self.backing[name]
                r.setdefault("first_model_z", round(z-oz, 3))
                if self.backed_rows[iy] & bit:
                    unbacked.pop(name, None)
                    continue
                start, before, xyz = unbacked.setdefault(name, (i, 0.0, [round(x-ox, 2), round(y-oy, 2), round(z-oz, 2)]))
                length = before+(i-start)*step
                if i == n:
                    ends[name] = (length, xyz)
                if length > r.get("longest_mm", 0):
                    r.update(longest_mm=round(length, 3), feature=feature.decode(), start_xyz=xyz,
                             end_xyz=[round(x-ox, 2), round(y-oy, 2), round(z-oz, 2)])
            if support:
                if first_block is None and self.low[cell] < z-.02:
                    first_block = [round(x-self.off[0], 2), round(y-self.off[1], 2), round(z-self.off[2], 2)]
            elif cell not in self.cells:
                self.cells.add(cell)
                for dy in (-1024, -512, 0, 512, 1024):
                    for dx in (-2, -1, 0, 1, 2):
                        k = cell+dy+dx
                        if self.low[k] > z:
                            self.low[k] = z
        self.runs, self.run_end = ends, (None if support else (x1, y1, z))
        if first_block:
            self.down += 1
            self.sideways.setdefault(z, []).append((x0, y0, x1, y1))
            if self.down_example is None:
                self.down_example = first_block
        if not support and feature not in (b"Bridge", b"Internal Bridge", b"Floating vertical shell"):
            return
        x0, x1, y0, y1, z = x0-self.off[0], x1-self.off[0], y0-self.off[1], y1-self.off[1], z-self.off[2]
        for key, box in self.regions.items():
            if not box[2] <= z <= box[5]+.20:
                continue
            cut = clipped(x0, y0, x1, y1, box, max(.3, width/2) if support else 0)
            if not cut:
                continue
            a, b = cut
            if support:
                record = self.hits[key]
                record["moves"] += 1
                if "first_xyz" not in record:
                    record["first_xyz"] = [round(x0+(x1-x0)*a, 2), round(y0+(y1-y0)*a, 2), round(z, 2)]
                record["last_z"] = round(z, 2)
            else:
                length = (b-a)*math.hypot(x1-x0, y1-y0)
                if length > self.bridges.get(key, {}).get("mm", 0):
                    self.bridges[key] = {"mm": round(length, 3), "feature": feature.decode(),
                                         "from": [round(x0+(x1-x0)*a, 2), round(y0+(y1-y0)*a, 2), round(z, 2)],
                                         "to": [round(x0+(x1-x0)*b, 2), round(y0+(y1-y0)*b, 2), round(z, 2)]}

    def lateral_screen(self):
        layers = self.model_layers + [(self.row_z, self.model_rows)]
        unclear, examples = 0, []
        for z, moves in self.sideways.items():
            rows = [0]*512
            for h, layer in layers:
                if h is not None and abs(h-z) <= .21:
                    rows = [a|b for a, b in zip(rows, layer)]
            rows = [v|v<<1|v<<2|v>>1|v>>2 for v in rows]
            solid = [rows[max(i-2,0)] | rows[max(i-1,0)] | v | rows[min(i+1,511)] | rows[min(i+2,511)]
                     for i, v in enumerate(rows)]
            low, high = [513]*512, [-1]*512
            for indices, side in ((range(512), low), (range(511,-1,-1), high)):
                seen = 0
                for iy in indices:
                    fresh = solid[iy] & ~seen
                    seen |= fresh
                    while fresh:
                        bit = fresh & -fresh
                        ix = bit.bit_length()-1
                        if ix < 512:
                            side[ix] = iy
                        fresh ^= bit
            for x0,y0,x1,y1 in moves:
                mask = 15
                n = max(1, math.ceil(max(abs(x1-x0), abs(y1-y0))/.3))
                for i in range(n+1):
                    ix, iy = int(2*(x0+(x1-x0)*i/n)), int(2*(y0+(y1-y0)*i/n))
                    row = solid[iy]
                    mask &= ((not row & ((1 << (ix+1))-1)) | ((not row >> ix) << 1)
                             | ((iy < low[ix]) << 2) | ((iy > high[ix]) << 3))
                    if not mask:
                        unclear += 1
                        if len(examples) < 3:
                            examples.append([round(x0-self.off[0],2),round(y0-self.off[1],2),round(z-self.off[2],2)])
                        break
        return {"same_direction_lateral_clear": self.down-unclear, "no_axis_clearance_proof": unclear,
                "example_world_xyz": examples,
                "method": "For each downward-flagged G1, test one common cardinal XY escape direction for ALL its samples "
                          "against model deposition within +/-0.21 mm Z, dilated two 0.50 mm cells. "
                          "Individual lines are not whole connected supports; this does not certify physical extraction."}

    def report(self):
        return {"bearing_core_witnesses": self.bores.report(),
                "frame": "assembled STL mm; support segment vs protected AABB, XY padded by max(0.30, bead width/2), "
                         "downward bead thickness 0.20 mm; overlapping regions counted independently",
                "protected_region_hits": self.hits, "longest_single_bridge_or_floating_moves": self.bridges,
                "lateral_screen_of_downward_flags": self.lateral_screen(),
                "backing_screen": {"method": "Longest run along consecutive same-layer model G1 moves (each starting where "
                                   "the last ended) with no lower model OR support path "
                                   "sampled within the preceding 0.30 mm, 0.50 mm XY grid dilated one cell; "
                                   "not a load or sag simulation. First model Z is within each named window.",
                                   "windows_world_mm": self.samples, "observed": self.backing},
                "straight_down_screen": {"moves_near_lower_model": self.down, "first_world_xyz": self.down_example,
                    "method": "0.30 mm max XY sampling; 0.50 mm grid, model centrelines dilated two cells. "
                              "A hit lacks a clear straight-down path; alternative extraction is not proven. "
                              "Zero is not a physical breakaway or strength test."}}


def gcode(z, number, ids, colours, project, group):
    filename = f"Metadata/plate_{number}.gcode"
    checksum = hashlib.md5()
    by_slot, boxes, headers, config = {}, {}, {}, {}
    support_moves, support_box = 0, EMPTY.copy()
    layer_z, layers, slot, x, y, start, feature, obj = None, [], None, None, None, False, None, None
    audit = SupportAudit(group) if "protected_world_mm" in group else None
    width = .45
    with z.open(filename) as lines:
        for raw in lines:
            checksum.update(raw)
            line = raw.strip()
            if not start:
                if line.startswith(b"; ") and b" = " in line:
                    k, v = line[2:].split(b" = ", 1)
                    if k in (b"filament_colour", b"layer_height", b"printer_settings_id", b"print_settings_id",
                             b"curr_bed_type", b"nozzle_diameter", b"enable_support", b"support_type", b"support_on_build_plate_only"):
                        config[k.decode()] = v.decode()
                elif line.startswith(b"; ") and b":" in line:
                    k, v = line[2:].split(b":", 1)
                    if k in (b"total layer number", b"model printing time", b"max_z_height", b"filament"):
                        headers[k.decode()] = v.strip().decode()
            if line == b"; CHANGE_LAYER":
                start, feature = True, None
            elif line.startswith(b"; Z_HEIGHT:"):
                layer_z = float(line.split(b":", 1)[1])
                layers.append(layer_z)
            elif line.startswith(b"; FEATURE:"):
                feature = line.split(b":", 1)[1].strip()
            elif line.startswith(b"; LINE_WIDTH:"):
                width = float(line.split(b":", 1)[1])
            elif line.startswith(b"; start printing object, unique label id:"):
                obj = ids[line.rsplit(b":", 1)[1].strip().decode()]
            elif line.startswith(b"; stop printing object"):
                obj, feature = None, None
            elif line.startswith(b"T"):
                t = TOOL.fullmatch(line.partition(b";")[0].strip())
                if t and int(t[1]) < 16:
                    slot = int(t[1])+1
            elif start and line.startswith((b"G0 ", b"G1 ", b"G2 ", b"G3 ")):
                cmd = line.partition(b";")[0]
                if b"X" not in cmd and b"Y" not in cmd:
                    continue
                axes = {k: float(v) for k, v in AXIS.findall(cmd)}
                x0, y0 = x, y
                x, y = axes.get(b"X", x), axes.get(b"Y", y)
                if not feature or axes.get(b"E", 0) <= 0 or layer_z is None:
                    continue
                is_support = feature.startswith(b"Support")
                if not is_support and feature not in MODEL_FEATURES:
                    continue   # Machine setup, purge, wipe tower, skirt and brim are not the model.
                require(None not in (x0, y0, x, y) and cmd.startswith(b"G1 "),
                        f"Unexpected model/support motion on plate {number}")
                if audit:
                    audit.sample(x0, y0, x, y, layer_z, feature, width)
                if is_support:
                    support_moves += 1
                    include(support_box, x0, y0, x, y, layer_z)
                else:
                    name = obj if obj is not None else (next(iter(ids.values())) if len(ids) == 1 else None)
                    require(name is not None and slot is not None, f"Unattributed model extrusion on plate {number}")
                    include(by_slot.setdefault(name, {}).setdefault(slot, EMPTY.copy()), x0, y0, x, y, layer_z)
                    include(boxes.setdefault(name, EMPTY.copy()), x0, y0, x, y, layer_z)
    require(checksum.hexdigest().upper() == z.read(filename+".md5").decode().strip().upper(),
            f"G-code digest mismatch: plate {number}")
    settings(config, dict(printer_settings_id=MACHINE, print_settings_id=PROCESS, nozzle_diameter="0.4",
             curr_bed_type="Textured PEI Plate", layer_height="0.12", filament_colour=";".join(colours),
             enable_support="1", support_type=project["support_type"], support_on_build_plate_only="1"), f"plate {number} G-code")
    require(len(layers) == int(headers["total layer number"]) and all(b > a for a, b in zip([0]+layers, layers))
            and abs(layers[-1]-float(headers["max_z_height"])) < 0.005, f"G-code layer mismatch: plate {number}")
    require(abs(layers[0]-float(project["initial_layer_print_height"])) < 0.005, "Unexpected first-layer height")
    require(set(boxes) == set(ids.values()), f"Missing printed object(s): {set(ids.values())-set(boxes)}")
    return {"layers": len(layers), "first_layer_mm": layers[0], "top_layer_mm": layers[-1],
            "time_header": headers["model printing time"], "header_slots": list(map(int, headers["filament"].split(","))),
            "objects": {n: dict(model_slots=sorted(by_slot[n]), deposited_xyz_mm=[round(v, 3) for v in b],
                                deposited_xyz_by_slot={s: [round(v, 3) for v in bounds] for s, bounds in by_slot[n].items()})
                        for n, b in boxes.items()}, "support_moves": support_moves,
            "support_xyz_mm": [round(v, 3) for v in support_box] if support_moves else None,
            **({"support_audit": audit.report()} if audit else {})}


def inspect(path, target, groups):
    colours = list(palette(target).values())
    with zipfile.ZipFile(path) as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        want = dict(printer_settings_id=MACHINE, print_settings_id=PROCESS, nozzle_diameter=["0.4"], layer_height="0.12",
                    curr_bed_type="Textured PEI Plate", filament_colour=colours, filament_settings_id=[FILAMENT]*len(colours),
                    enable_prime_tower=str(int(target == "vehicle")), **support(target, groups[0]))
        settings(cfg, want, "reloaded project")
        checked = geometry(z, groups, target)
        si = ET.fromstring(z.read("Metadata/slice_info.config"))
        plates = si.findall("plate")
        require({int(meta(p)["index"]) for p in plates} == {g["plate"] for g in groups}, "Missing sliced plate")
        require(len([s for s in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", s)]) == len(plates),
                "Unexpected G-code file count")
        results = []
        for plate in plates:
            m = meta(plate)
            n = int(m["index"])
            require(float(m["prediction"]) > 0 and m["outside"] == "false", f"Missing time or off-bed plate {n}")
            ids = {o.attrib["identify_id"]: o.attrib["name"] for o in plate.findall("object") if o.get("skipped") == "false"}
            groupmap = {g["group"]: g for g in groups if g["plate"] == n}
            require(set(ids.values()) == set(groupmap), f"Skipped or missing objects on plate {n}")
            report = gcode(z, n, ids, colours, cfg, next(iter(groupmap.values())))
            require(target != "coupon" or not report["support_moves"], "Generated support would invalidate the joint coupon")
            model_time, separator, total_time = report["time_header"].partition("; total estimated time: ")
            seconds = sum(int(t)*{"d": 86400, "h": 3600, "m": 60, "s": 1}[unit]
                          for t, unit in re.findall(r"(\d+)([dhms])", total_time))
            require(separator and model_time and abs(seconds-int(m["prediction"])) <= 1, "G-code time differs from slice metadata")
            printed = {}
            for f in plate.findall("filament"):
                slot = int(f.attrib["id"])
                require(1 <= slot <= len(colours) and colours[slot-1] == f.attrib["color"] and f.get("type") == "PLA",
                        f"Unexpected AMS filament: plate {n}")
                printed[slot] = float(f.attrib["used_g"])
            require(set(printed) == set(report["header_slots"]), f"G-code filament inventory mismatch: plate {n}")
            for name, result in report["objects"].items():
                g = groupmap[name]
                require(set(result["model_slots"]) == {p["slot"] for p in g["parts"]},
                        f"Missing/wrong physical colour extrusion in {name}: {result['model_slots']}")
                expected = translated(union([p["bounds"] for p in g["parts"]]), g["offset"])
                require(all(abs(a-b) <= 1.2 for a, b in zip(result["deposited_xyz_mm"], expected)),
                        f"Printed extent differs from mesh in {name}: {result['deposited_xyz_mm']} vs {expected}")
                for slot, measured in result["deposited_xyz_by_slot"].items():
                    planned = translated(union([p["bounds"] for p in g["parts"] if p["slot"] == slot]), g["offset"])
                    require(all(a >= b-1.2 for a, b in zip(measured[:3], planned[:3])) and
                            all(a <= b+1.2 for a, b in zip(measured[3:], planned[3:])),
                            f"Slot {slot} extrusion outside its source volumes: {measured} vs {planned}")
            results.append(dict(plate=n, estimated_seconds=int(m["prediction"]), spool_grams_by_slot=printed, **report))
        findings = []
        if target == "vehicle":
            audit = results[0].get("support_audit")
            if not audit:
                findings.append("No registered shaft/cavity audit for these inputs.")
            else:
                hits = [n for n, r in audit["protected_region_hits"].items() if r["moves"]]
                feet = [n.removesuffix("_stem_foot") for n, r in audit["backing_screen"]["observed"].items()
                        if n.endswith("_stem_foot") and not r]
                if hits:
                    findings.append("Support intersects protected envelopes: " + ", ".join(hits))
                if feet:
                    findings.append("No model bead on the bed at the coupon-derived outboard head support feet: " + ", ".join(feet))
                bore_failures = [k for k,r in audit["bearing_core_witnesses"]["counts"].items()
                                 if r["gap_hit"] or r["both_sides_present"] != r["locations"]]
                if bore_failures:
                    findings.append("Sliced bearing core lacks two separated material witnesses: " + ", ".join(bore_failures))
        return dict(target=target, archive_sha256=digest(path), studio_version=si.find(
            "header/header_item[@key='X-BBL-Client-Version']").attrib["value"], settings=want,
            bounds_order="xmin,ymin,zmin,xmax,ymax,zmax; deposited extents are model extrusion centreline endpoints",
            geometry=checked, groups=groups, plates=results, geometry_release_blockers=findings,
            limits="Digital slice only; no physical fit, joint clearance, "
            "support removability, AMS loading or printer test is implied.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("target", choices=("coupon", "vehicle"))
    cli.add_argument("--root", type=Path, default=ROOT)
    cli.add_argument("--review", action="store_true", help="inspect unapproved candidate instead of final")
    args = cli.parse_args()
    try:
        path = output(args.root, args.target)
        if args.review:
            path = path.with_suffix(".review.3mf")
        report = inspect(path, args.target, layout(args.root, args.target))
        saved = json.loads(evidence(path).read_text())
        require(report["archive_sha256"] == saved["archive_sha256"] and report["groups"] == saved["groups"],
                "Archive or current STL inputs no longer match their saved slice evidence.")
        report["support_review"] = saved["support_review"]
        print(json.dumps(report, indent=2))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, ET.ParseError) as e:
        sys.exit(f"Inspection failed: {e}")
