"""G-W2s / G-W3 slice rows (round 18 c5, ruling-c5-final W2/W3, D2 R1): the shell wheel as the P2S actually prints it.

  python3 wheel_slice_probe.py --blend <blend> --out <new dir> [--coupon studs|full] [--drop REGEX] [--recolour REGEX=colour]
                              [--slit ANGLE,ARC] [--peninsula ANGLE,WIDTH] [--synth] [--reuse]

Exports the `L front` shell wheel objects (tyre, well, lip, face, lug floors, nuts and, when built, the brake disc and its
hat) from the blend in world pose (axis horizontal along y, tyre on z 0), one STL per object named
<group>--<colour>--<volume>.stl (colour from the material through compare.palette_category), and slices them as ONE
multipart object with the shipped Bambu Studio P2S profile (slice.py's prepare / studio / patch: 0.4 nozzle, 0.12 layers,
four PLA slots, the vehicle's volume order green, black, red, silver, so silver wins any overlap). The G-code is read
back per layer, per filament slot and per feature (inspect_slice.py's model features); every extrusion segment is kept in
segments.npz, in world mm (the bed shift removed).

Rows, --coupon studs (D2 R1, the stud coupon sliced before the full coupon):
  S1  per stud (5): the black lug floor is deposited (slot 2, a segment midpoint inside the floor's own section at that
      layer, grown 0.05) in >= 3 layers;
  S2  per stud (5): the silver nut is deposited (slot 3, inside the nut's own section) in >= 3 layers;
  (diagnostic S1b: per stud, whether black is deposited in the nut's own layers; the ring's 0.29 sides are under a bead
      there, so they print as an open slot unless 0.40 of black stands behind the nut)
  S3  0 support moves within r <= 7.2 of the hub.
The stud sections come from the built `L front lug floors` / `L front wheel nuts` objects (one island per stud).
Controls: --drop 'wheel nuts$' must FAIL S2; --recolour 'lug floors$=silver' must FAIL S1.
Both coupons slice with AUTO supports (build plate only) so that S3 can see an overhang; the vehicle itself ships with
manual supports. stud_preview.png: the frontmost deposited slot per layer at each stud (front view), layers named.

Rows, --coupon full (G-W2s): the L front wheel group plus every object whose bbox meets the ruled front arch box
(x -62.5..-46.0, z 0..22.5, |y| >= 16; shadows and not-for-print collections left out), sliced as one object.
  F1  silver in front of y -25.5 (the lip and face; the silver brake disc starts at -25.44), as per-layer x intervals in
      the face's XZ plane (layer z at mid-layer): covers >= 99 % of the r 6.40-7.05 annulus, and no missing arc >= 0.60
      at r 6.725. Each sample stands for its 0.12 layer by 0.01 of x and is spread over the angles it spans, so the
      0.05-deg arc bins are never empty (a bin is missing when < 50 % of its weight is covered).
  F2  per layer, the lip intervals in that annulus: 2 at mid-height, 1 at the tangent layers (layers within 0.08 of the
      r 6.40 / 7.05 tangents skipped).
  F3  no isolated feature thinner than one bead: per layer, the wheel's deposit (each line grown by its own width, kept
      within 0.3 of the wheel objects' model section, holes it encloses inside the model section counted as solid) and
      the wheel's model section (nonzero winding of the exported meshes at mid-layer) are opened by a 0.45 disk; a
      residue blob standing >= 0.45 clear is a tip of a thicker feature when the opened set of a layer within +-2
      covers >= 50 % of it (the tangent layers of a round nut, tyre or well), otherwise it fails. A 0.42 perimeter
      fused to fill survives the opening. The model side catches what the slicer drops (classic walls, no thin-wall
      detection: a 0.30 feature is not printed at all).
  F4  each window's upper edge is a bridge <= 4.60 landed >= 0.45 at both ends: the windows are the gaps of the F1
      face reconstruction in r 2.5-6.2 (>= 0.5 mm2; 5 expected); per layer, the silver deposit in front of y -25.5 that
      is not over the prior layer's wheel deposit (U0) and stands > 0.225 beyond it somewhere (a half bead: a 62 deg
      step is an overhang, not a bridge). Span = its x extent; landing at each end = the run of deposit over prior
      deposit beyond it along x, median over its rows. The closing component of each window (the layer after the
      window's top) must be a bridge; any one-ended component over a window with span > 0.45 fails as a strand.
  F4u (ruling-c5-d12b) the two upper windows (top above z 13.50 = hub + 4.05, under the 0.08 layer band) carry no
      one-ended component over 0.30. Controls: the coupon at 0.12 everywhere (d9: 0.46) and the band misplaced to
      z 10-13 (--bands 10.0,13.0,0.08: 0.44, which F4 alone passes) must both FAIL it.
  B1  (ruling-c5-d12) the 3MF carries slice.LAYER_BANDS on every model object (ids 1..N) and prints it; with --car the
      car 3MF carries the identical band and layer tops over it.
  S3  0 support moves inside the wheel: r <= 7.2 about the axle and y within the wheel objects' extent.
  F6  (D6) 0 support columns topping on the gutter landing within |x - hub| < 12.0 d.
  F7  (D7) 0 support columns topping on the roll extension (beyond 138.75 deg about the arch centre) that pass within
      r 7.2 of the hub; the columns under the extension and under the rest of the roll are reported for the c4 compare.
  A support column is one 0.2 XY cell (build-plate-only supports have one top per cell); it holds up the lowest mesh
  hit within 0.6 above its top, straight up or across the slicer's 0.35 XY gap (rays at 0, 0.25, 0.45).
Controls (each must FAIL its row): --slit 20,1.00 (a 1.00 arc slit through the lip and face: F1, F2); --peninsula 90,0.30
(a 0.30 x 1.05 silver peninsula on the lip's front: F3); --synth runs three G-code controls on the same slice: a 0.60
deposited sector deleted at 20 deg (F1), the shortest window-bridge landing trimmed 0.60 (F4), a 2.0 one-ended strand
into a window at mid-height (F4). --reuse re-reads the rows from an existing --out without slicing again.
Exit 0 PASS, 1 FAIL, 2 usage.
"""
import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SCRIPTS = HERE.parent.parent / "scripts"
WHEEL = r"^L front (tyre|wheel well|rim lip|perforated wheel face|lug floors|wheel nuts|brake disc|disc hat)$"
SLOT = {"green": 1, "black": 2, "red": 4, "silver": 3}


# ------------------------------------------------------------------------------------------------------- Blender side
def worker(job_path):
    import bmesh
    import bpy
    import compare as C
    job = json.loads(Path(job_path).read_text())
    out = Path(job["out"]); (out / "stl").mkdir(parents=True, exist_ok=True)
    dg = bpy.context.evaluated_depsgraph_get()
    rx, drop = re.compile(job["select"]), re.compile(job["drop"]) if job.get("drop") else None
    recol = [(re.compile(k), v) for k, v in job.get("recolour", [])]
    res = {"objects": [], "islands": {}}
    from mathutils import Vector as _V
    def inbox(o):
        if not job.get("box"):
            return False
        b = [o.matrix_world @ _V(c) for c in o.bound_box]; x0, x1, z0, z1, ay = job["box"]
        return max(p.x for p in b) >= x0 and min(p.x for p in b) <= x1 and min(p.z for p in b) <= z1 and min(p.y for p in b) <= -ay \
            and "shadow" not in o.name.lower() and not any("not for print" in c.name.lower() for c in o.users_collection)
    for k, (kind, a) in enumerate(job.get("mutate", [])):   # controls: a slit through the lip / face, a thin peninsula
        lipo = bpy.data.objects["L front rim lip"]; w_ = [lipo.matrix_world @ _V(c) for c in lipo.bound_box]
        hx, hz = (min(p.x for p in w_) + max(p.x for p in w_)) / 2, (min(p.z for p in w_) + max(p.z for p in w_)) / 2
        u = _V((math.cos(math.radians(a[0])), 0, math.sin(math.radians(a[0])))); v = _V((-u.z, 0, u.x))
        if kind == "slit":   # a[0] angle, a[1] arc width at r 6.7: cut through the lip, face and tyre bead core
            c0 = _V((hx, -26.0, hz)); vs = [c0 + u * r + v * t * a[1] / 2 + _V((0, q * 2.0, 0)) for r in (6.0, 7.3) for t in (-1, 1) for q in (-1, 1)]
        else:                # a peninsula: a[1] wide (tangential) x 1.0 long, standing out of the lip's front at r 6.7
            c0 = _V((hx, -(26.99 + .5), hz)); vs = [c0 + u * r + v * t * a[1] / 2 + _V((0, q * .55, 0)) for r in (6.4, 7.0) for t in (-1, 1) for q in (-1, 1)]
        me = bpy.data.meshes.new(f"ctl {kind}"); me.from_pydata([tuple(p) for p in vs], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        import bmesh as _bm
        bm_ = _bm.new(); bm_.from_mesh(me); _bm.ops.recalc_face_normals(bm_, faces=bm_.faces); bm_.to_mesh(me); bm_.free()   # outward
        ob = bpy.data.objects.new(f"L front ctl {kind}", me); bpy.context.scene.collection.objects.link(ob)
        if kind == "slit":
            for t in ("L front rim lip", "L front perforated wheel face"):
                bo = bpy.data.objects[t].modifiers.new("ctl slit", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.solver = "EXACT"; bo.object = ob
            ob.hide_set(True); ob.name = "ctl slit cutter"
        else:
            ob.data.materials.append(lipo.material_slots[0].material)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    extra = {}
    for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if o.type != "MESH" or o.name == "ctl slit cutter" or not (rx.search(o.name) or inbox(o)) or (drop and drop.search(o.name)):
            continue
        if o.name in ("L bonnet gutter landing", "L front rolled arch lip"):
            ev_ = o.evaluated_get(dg); me_ = ev_.to_mesh(); mw = o.matrix_world
            extra[o.name] = [[list(mw @ me_.vertices[i].co) for i in p.vertices] for p in me_.polygons]; ev_.to_mesh_clear()
        m = o.material_slots[0].material if o.material_slots else None
        colour = C.palette_category(m.name if m else "") or "green"
        for k, v in recol:
            if k.search(o.name):
                colour = v
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); bmesh.ops.triangulate(bm, faces=bm.faces)
        vol = re.sub(r"[^A-Za-z0-9]+", "-", o.name).strip("-")
        path = out / "stl" / f"wheel--{colour}--{vol}.stl"
        tris = [[tuple(v.co) for v in f.verts] for f in bm.faces]
        with path.open("wb") as f:
            import struct
            f.write(bytes(80) + struct.pack("<I", len(tris)))
            for t in tris:
                f.write(struct.pack("<12fH", 0, 0, 0, *t[0], *t[1], *t[2], 0))
        isl = []
        if re.search(r"(lug floors|wheel nuts)$", o.name):
            seen = set()
            for v0 in bm.verts:
                if v0.index in seen:
                    continue
                stack, comp = [v0], []
                seen.add(v0.index)
                while stack:
                    v = stack.pop(); comp.append(v.co.copy())
                    for e in v.link_edges:
                        w = e.other_vert(v)
                        if w.index not in seen:
                            seen.add(w.index); stack.append(w)
                lo = [min(c[i] for c in comp) for i in range(3)]; hi = [max(c[i] for c in comp) for i in range(3)]
                isl.append({"lo": lo, "hi": hi})
            res["islands"][o.name] = sorted(isl, key=lambda b: np.arctan2((b["lo"][2] + b["hi"][2]) / 2, (b["lo"][0] + b["hi"][0]) / 2))
        res["objects"].append({"name": o.name, "colour": colour, "file": str(path.relative_to(out)), "faces": len(tris)})
        bm.free(); ev.to_mesh_clear()
    lip = bpy.data.objects["L front rim lip"]
    from mathutils import Vector
    w = [lip.matrix_world @ Vector(c) for c in lip.bound_box]
    res["hub"] = [(min(p[i] for p in w) + max(p[i] for p in w)) / 2 for i in range(3)]
    res["extra"] = extra
    Path(job["result"]).write_text(json.dumps(res))


def export(blend, out, select, drop, recolour, box=None, mutate=None):
    import compare as C
    job = {"out": str(out), "select": select, "drop": drop, "recolour": recolour, "result": str(out / "export.json"), "box": box,
           "mutate": mutate or []}
    jp = out / "export_job.json"; jp.write_text(json.dumps(job))
    p = subprocess.run([C.BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", str(Path(__file__).resolve()),
                        "--", "_export", str(jp)], capture_output=True, text=True)
    (out / "export_blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0:
        raise SystemExit(f"wheel_slice_probe: export failed ({p.returncode}); see {out / 'export_blender.log'}")
    return json.loads((out / "export.json").read_text())


# -------------------------------------------------------------------------------------------------------- slicing
def slice_coupon(out, exp, auto=False, bands=None):
    import tempfile
    sys.path.insert(0, str(SCRIPTS))
    import slice as SL
    parts = []
    for ob in exp["objects"]:
        p = out / ob["file"]; box, faces, _ = SL.bounds(p)
        parts.append(dict(source_group="wheel", file=ob["file"], slot=SLOT[ob["colour"]], bounds=box, faces=faces, sha256=SL.digest(p)))
    parts.sort(key=lambda q: (SL.PRIORITY.index(next(c for c, s in SLOT.items() if s == q["slot"])), q["file"]))
    whole = SL.union([q["bounds"] for q in parts])
    shift = [128 - (whole[0] + whole[3]) / 2, 128 - (whole[1] + whole[4]) / 2, -whole[2]]
    for q in parts:
        dup = sum(SL.collapsed(SL.placed(f, shift)) for f in SL.facets(out / q["file"]))
        if dup:
            q["repeated_vertex_facets"] = dup
    groups = [dict(group="Antares wheel coupon", parts=parts, plate=1, slot=1, offset=shift, diagnostic_auto=auto)]
    with tempfile.TemporaryDirectory(prefix=".p2s-", dir=out) as folder:
        work = Path(folder)
        fil = SL.prepare(work, out, "vehicle", groups)
        SL.studio(work, "Assemble", ["--load-settings", "machine.json;process.json", "--load-filaments", fil,
                                     "--load-assemble-list", "plates.json", "--export-3mf", str(work / "assembled.3mf")])
        SL.patch(work, groups, "vehicle", bands)
        dest = out / "coupon.3mf"
        SL.studio(work, "Reload and slice", ["--slice", "0", "--export-3mf", str(dest), str(work / "project.3mf")])
        for lg in work.glob("*.log"):
            (out / lg.name).write_text(lg.read_text(errors="replace"))
    return dest, shift, groups


def layer_tops(path, dz=0.0):
    """Every G-code layer's top (; Z_HEIGHT) in assembled z (bed z - dz)."""
    import zipfile
    with zipfile.ZipFile(path) as zf:
        name = next(n for n in zf.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n))
        tops = [float(l.split(b":", 1)[1]) - dz for l in zf.open(name) if l.startswith(b"; Z_HEIGHT:")]
    return np.array(sorted(set(round(t, 4) for t in tops)))


def ranges_of(path, dz=0.0):
    """Metadata/layer_config_ranges.xml of a 3MF: [(object id, [(min_z - dz, max_z - dz, layer_height)])] in assembled z,
    one entry per <object> record in file order (a repeated id stays visible: a dict would silently drop it)."""
    import zipfile
    import xml.etree.ElementTree as ET
    with zipfile.ZipFile(path) as zf:
        if "Metadata/layer_config_ranges.xml" not in zf.namelist():
            return []
        root = ET.fromstring(zf.read("Metadata/layer_config_ranges.xml"))
    return [(o.get("id"), [(round(float(r.get("min_z")) - dz, 4), round(float(r.get("max_z")) - dz, 4),
                            float(next(op.text for op in r.findall("option") if op.get("opt_key") == "layer_height")))
                           for r in o.findall("range")]) for o in root.findall("object")]


def model_order(path):
    """(model object resource ids in 3D/3dmodel.model order, object ids in Metadata/model_settings.config order)."""
    import zipfile
    import xml.etree.ElementTree as ET
    with zipfile.ZipFile(path) as zf:
        mdl = re.findall(rb'<object id="(\d+)"[^>]*type="model"', zf.read("3D/3dmodel.model"))
        cfg = ET.fromstring(zf.read("Metadata/model_settings.config"))
    return [i.decode() for i in mdl], [o.get("id") for o in cfg.findall("object")]


def band_check(path, dz, want):
    """(ok, text, ranges) for one 3MF: exactly one range record per model ordinal 1..N, the model and settings objects in the
    same parsed order, every record equal to `want`."""
    rg = ranges_of(path, dz); ids = [i for i, _ in rg]; mo, so = model_order(path); n = len(mo)
    w = [(round(lo, 4), round(hi, 4), round(h, 4)) for lo, hi, h in want]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    ok = (not dup and sorted(ids, key=lambda x: int(x)) == [str(k) for k in range(1, n + 1)] and mo == so
          and all([(lo, hi, round(h, 4)) for lo, hi, h in v] == w for _, v in rg))
    txt = (f"ranges {sorted({tuple(x) for _, v in rg for x in v})} on ids {ids} (want {w} once on each of ids 1..{n});"
           f" duplicate ids {dup}; model order {mo} {'==' if mo == so else '!='} settings order {so}")
    return ok, txt, rg


def band_row(path, dz, bands, car=None):
    """B1 (ruling-c5-d12; d12 challenger C02): the coupon carries the ruled layer band once on every model object and prints
    it: every layer wholly inside a band is that band's height, every other layer but the first 0.12 (each within 0.005).
    With --car: the car is a vehicle slice receipt (car_of: target vehicle, archive sha256 = the 3MF's, parts = the frozen
    STL set), it carries the identical band the same way, and its layer tops over the band +- 0.5 equal the coupon's."""
    want = [tuple(b) for b in bands]
    same, txt0, rg = band_check(path, dz, want)
    t = layer_tops(path, dz); h = np.diff(np.r_[0.0, t]); bad, nin = [], 0
    for i in range(1, len(t)):
        lo_, hi_ = t[i] - h[i], t[i]
        inb = [b for b in want if lo_ >= b[0] - 1e-3 and hi_ <= b[1] + 1e-3]
        near = any(lo_ < b[1] + .2 and hi_ > b[0] - .2 for b in want)
        if inb:
            nin += 1
            if abs(h[i] - inb[0][2]) > .005:
                bad.append((round(hi_, 3), round(h[i], 3)))
        elif not near and abs(h[i] - .12) > .005:
            bad.append((round(hi_, 3), round(h[i], 3)))
    ok, txt = same and nin > 0 and not bad, f"{txt0}; {nin} layers inside the band, wrong heights {bad[:6]}"
    if car:
        cp, cdz, why = car
        cs, ctxt, _ = band_check(cp, cdz, want); ct = layer_tops(cp, cdz)
        win = lambda a: [round(x, 3) for x in a if any(b[0] - .5 <= x <= b[1] + .5 for b in want)]
        ce = win(t) == win(ct)
        ok &= cs and ce and not why
        txt += (f"; car 3MF {Path(cp).name} ({len(ct)} layers): receipt {'bound' if not why else 'REJECTED ' + '; '.join(why)};"
                f" band {'identical' if cs else 'DIFFERENT'} ({ctxt}); layer tops over the band {'identical' if ce else 'DIFFERENT'} ({len(win(ct))})")
    return ("B1 layer band", ok, txt)


def b1_controls(dest, dz, bands, car, work):
    """B1 negative controls (d12 challenger C02, C02b), each must FAIL B1: the coupon passed as the car with the real car
    receipt beside it; the car with its range record duplicated (receipt re-bound to the mutated archive, so only the
    duplicate differs); the coupon with its range record duplicated; the coupon as the car with the receipt re-bound to
    it (only the archive geometry can catch it); the real car with one part record repeated in its receipt."""
    import shutil
    import zipfile
    def dup_ranges(src, dst):
        with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
            for it in zi.infolist():
                b = zi.read(it)
                if it.filename == "Metadata/layer_config_ranges.xml":
                    o = re.search(rb"<object .*?</object>", b, re.S).group(0); b = b.replace(o, o + b"\n" + o, 1)
                zo.writestr(it, b)
    def receipt(cp, sha=None):
        ev = Path(car).parent / "data" / Path(car).with_suffix(".slice.json").name; d = json.loads(ev.read_text())
        if sha:
            d["archive_sha256"] = sha
        (Path(cp).parent / "data").mkdir(parents=True, exist_ok=True)
        (Path(cp).parent / "data" / Path(cp).with_suffix(".slice.json").name).write_text(json.dumps(d))
    out = []
    w1 = work / "b1_wrongcar"; w1.mkdir(parents=True, exist_ok=True); c1 = w1 / Path(car).name; shutil.copy(dest, c1); receipt(c1)
    out.append(("coupon passed as the car", band_row(dest, dz, bands, car_of(c1))))
    w2 = work / "b1_dupcar"; w2.mkdir(parents=True, exist_ok=True); c2 = w2 / Path(car).name; dup_ranges(car, c2)
    receipt(c2, hashlib.sha256(c2.read_bytes()).hexdigest())
    out.append(("car range record duplicated", band_row(dest, dz, bands, car_of(c2))))
    w3 = work / "b1_dupcoupon"; w3.mkdir(parents=True, exist_ok=True); c3 = w3 / "coupon_dup.3mf"; dup_ranges(dest, c3)
    out.append(("coupon range record duplicated", band_row(c3, dz, bands, car_of(car))))
    w4 = work / "b1_reboundcar"; w4.mkdir(parents=True, exist_ok=True); c4 = w4 / Path(car).name; shutil.copy(dest, c4)
    receipt(c4, hashlib.sha256(c4.read_bytes()).hexdigest())
    out.append(("coupon as the car, receipt re-bound to it", band_row(dest, dz, bands, car_of(c4))))
    w5 = work / "b1_dupmanifest"; w5.mkdir(parents=True, exist_ok=True); c5 = w5 / Path(car).name; shutil.copy(car, c5); receipt(c5)
    ev5 = w5 / "data" / Path(c5).with_suffix(".slice.json").name; d5 = json.loads(ev5.read_text())
    d5["groups"][0]["parts"].append(dict(d5["groups"][0]["parts"][0])); ev5.write_text(json.dumps(d5))
    out.append(("car receipt with a part record repeated", band_row(dest, dz, bands, car_of(c5))))
    return [(n, "B1 layer band", not r[1], r[2]) for n, r in out]


F4U_Z, F4U_SPAN = 13.50, 0.30   # ruling-c5-d12b: hub 9.45 + 4.05 (the lowest upper-window ceiling); strand limit on those windows
FEATS = sorted(["Outer wall", "Inner wall", "Overhang wall", "Sparse infill", "Internal solid infill", "Top surface",
                "Bottom surface", "Bridge", "Internal Bridge", "Gap infill", "Floating vertical shell", "Ironing"])


def read_gcode(path, shift, want_features=False):
    import zipfile
    sys.path.insert(0, str(SCRIPTS))
    from inspect_slice import AXIS, MODEL_FEATURES, TOOL
    assert {f.encode() for f in FEATS} == MODEL_FEATURES, "inspect_slice.MODEL_FEATURES changed"
    seg, sup, feat = [], [], []
    z = x = y = slot = feature = None; start = False; width = .45
    with zipfile.ZipFile(path) as zf:
        name = next(n for n in zf.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n))
        with zf.open(name) as f:
            for raw in f:
                line = raw.strip()
                if line == b"; CHANGE_LAYER":
                    start, feature = True, None
                elif line.startswith(b"; Z_HEIGHT:"):
                    z = float(line.split(b":", 1)[1])
                elif line.startswith(b"; FEATURE:"):
                    feature = line.split(b":", 1)[1].strip()
                elif line.startswith(b"; LINE_WIDTH:"):
                    width = float(line.split(b":", 1)[1])
                elif line.startswith(b"T"):
                    t = TOOL.fullmatch(line.partition(b";")[0].strip())
                    if t and int(t[1]) < 16:
                        slot = int(t[1]) + 1
                elif start and line.startswith((b"G0 ", b"G1 ", b"G2 ", b"G3 ")):
                    cmd = line.partition(b";")[0]
                    if b"X" not in cmd and b"Y" not in cmd:
                        continue
                    ax = {k: float(v) for k, v in AXIS.findall(cmd)}
                    x0, y0 = x, y
                    x, y = ax.get(b"X", x), ax.get(b"Y", y)
                    if not feature or ax.get(b"E", 0) <= 0 or z is None or x0 is None:
                        continue
                    row = (z - shift[2], x0 - shift[0], y0 - shift[1], x - shift[0], y - shift[1], width, slot or 0)
                    if feature.startswith(b"Support"):
                        sup.append(row)
                    elif feature in MODEL_FEATURES:
                        seg.append(row); feat.append(FEATS.index(feature.decode()))
    if want_features:
        return np.array(seg, float).reshape(-1, 7), np.array(sup, float).reshape(-1, 7), np.array(feat, int)
    return np.array(seg, float).reshape(-1, 7), np.array(sup, float).reshape(-1, 7)



# ------------------------------------------------------------------------------------------------- the full coupon
ARCH_BOX = (-62.5, -46.0, 0.0, 22.5, 16.0)   # the ruled front arch box (x0, x1, z0, z1, |y| >=)
WY = (-27.1, -25.5)    # silver in front of y -25.5: the lip and the face (the silver brake disc starts at -25.44, behind)
F_D = 1.02002          # design units to finished mm
RES = .02


def _disk(rad, res=RES):
    k = int(round(rad / res)); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    return xx ** 2 + yy ** 2 <= (rad / res) ** 2


def _raster(rows, x0, y0, nx, ny, res=RES):
    """Deposited area of one layer's segments (x0, y0, x1, y1, w) on a grid: centre lines grown by half their width."""
    from scipy import ndimage as nd
    img = np.zeros((nx, ny), bool)
    if not len(rows):
        return img
    for w in np.unique(np.round(rows[:, 4], 2)):   # each line grown by its own width
        cen = np.zeros((nx, ny), bool)
        for a, b, c, d, _w in rows[np.round(rows[:, 4], 2) == w]:
            n = max(2, int(math.hypot(c - a, d - b) / (res / 2)) + 2)
            ix = np.round((np.linspace(a, c, n) - x0) / res).astype(int); iy = np.round((np.linspace(b, d, n) - y0) / res).astype(int)
            ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny); cen[ix[ok], iy[ok]] = True
        img |= nd.distance_transform_edt(~cen) * res <= w / 2
    return img


def _section(tris, z, x0, y0, nx, ny, res=RES):
    """Model section of closed triangle meshes at height z on a grid, by the nonzero winding rule (overlapping islands
    stay solid). Crossing sign from the triangle normal's x component (outward meshes)."""
    if not len(tris):
        return np.zeros((nx, ny), bool)
    zz = tris[:, :, 2]; m = (zz.min(1) < z) & (zz.max(1) > z); T = tris[m]
    if not len(T):
        return np.zeros((nx, ny), bool)
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 0]
    pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = T[:, i], T[:, j]; c = (a[:, 2] - z) * (b[:, 2] - z) < 0
        t = np.where(c, (z - a[:, 2]) / np.where(c, b[:, 2] - a[:, 2], 1), np.nan)
        pts.append(a[:, :2] + t[:, None] * (b[:, :2] - a[:, :2]))
    P = np.stack(pts, 1); ok = ~np.isnan(P[:, :, 0]); keep = ok.sum(1) == 2
    P, ok, nrm = P[keep], ok[keep], nrm[keep]
    A = np.array([p[o][0] for p, o in zip(P, ok)]); B = np.array([p[o][1] for p, o in zip(P, ok)])
    sgn = -np.sign(nrm)
    wind = np.zeros((ny, nx + 1), np.int32)
    gy = y0 + res * (np.arange(ny) + .5)
    lo, hi = np.minimum(A[:, 1], B[:, 1]), np.maximum(A[:, 1], B[:, 1])
    j0 = np.clip(np.ceil((lo - y0) / res - .5).astype(int), 0, ny); j1 = np.clip(np.floor((hi - y0) / res - .5).astype(int) + 1, 0, ny)
    for k in np.nonzero(j1 > j0)[0]:
        jj = np.arange(j0[k], j1[k]); yv = gy[jj]
        xv = A[k, 0] + (yv - A[k, 1]) / (B[k, 1] - A[k, 1]) * (B[k, 0] - A[k, 0])
        ii = np.clip(np.ceil((xv - x0) / res - .5).astype(int), 0, nx)
        np.add.at(wind, (jj, ii), int(sgn[k]))
    return (np.cumsum(wind, 1)[:, :nx] > 0).T


def _thin(img, stand=.45):
    """Opening by a 0.45 disk; the residue blobs that stand >= `stand` clear of the opened set (thinner than one bead and
    not within a bead of thick material). A 0.42 perimeter fused to fill survives the opening: the disk overlaps the fill.
    Returns the opened set and [(cells, stand)]."""
    from scipy import ndimage as nd
    op = nd.binary_opening(img, structure=_disk(.225)); resid = img & ~op; out = []
    if resid.any():
        dist = nd.distance_transform_edt(~op) * RES; lab, n = nd.label(resid)
        for q, d in enumerate(nd.maximum(dist, lab, index=np.arange(1, n + 1)), 1):
            if d >= stand:
                out.append((np.nonzero(lab == q), float(d)))
    return op, out


def _support_tops(sup, tris, cell=.2, reach=.6):
    """Each support column (build plate only, so one top per XY cell): its top and the surface it holds up, the lowest
    mesh hit above the top within `reach`, straight up or across the slicer's 0.35 support XY gap (rays at 0, 0.25 and
    0.45 around the column). A column with no surface within reach is reported as None."""
    if not len(sup):
        return []
    smx, smy = (sup[:, 1] + sup[:, 3]) / 2, (sup[:, 2] + sup[:, 4]) / 2
    key = np.round(smx / cell).astype(int) * 100000 + np.round(smy / cell).astype(int)
    tops = {}
    for k, x, y, z in zip(key, smx, smy, sup[:, 0]):
        if k not in tops or z > tops[k][2]:
            tops[k] = (x, y, z)
    bb = {n: (t[:, :, 0].min(1), t[:, :, 0].max(1), t[:, :, 1].min(1), t[:, :, 1].max(1)) for n, t in tris.items()}
    offs = [(0.0, 0.0)] + [(r * math.cos(k * math.pi / 4), r * math.sin(k * math.pi / 4)) for r in (.25, .45) for k in range(8)]
    res = []
    for x, y, z in tops.values():
        best = (1e9, None)
        for n, t in tris.items():
            a0, a1, b0, b1 = bb[n]; m = (a0 <= x + .45) & (a1 >= x - .45) & (b0 <= y + .45) & (b1 >= y - .45)
            if not m.any():
                continue
            T = t[m]; A, B, C = T[:, 0], T[:, 1], T[:, 2]
            v0, v1 = B[:, :2] - A[:, :2], C[:, :2] - A[:, :2]; den = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
            den = np.where(np.abs(den) < 1e-12, np.nan, den)
            for ox, oy in offs:
                px, py = x + ox - A[:, 0], y + oy - A[:, 1]
                u = (px * v1[:, 1] - py * v1[:, 0]) / den; v = (v0[:, 0] * py - v0[:, 1] * px) / den
                hit = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
                zz = A[:, 2] + u * (B[:, 2] - A[:, 2]) + v * (C[:, 2] - A[:, 2]); zz = np.where(hit & (zz >= z - .05), zz, np.inf)
                if np.isfinite(zz).any() and zz.min() < best[0]:
                    best = (float(zz.min()), n)
        res.append((x, y, z, best[0], best[1] if best[0] - z <= reach else None))
    return res


def full_rows(seg, sup, feat, hub, tris, wheel_names, synth=None):
    from scipy import ndimage as nd
    rows, diag = [], []
    hx, hz = hub[0], hub[2]
    SP = FEATS.index("Sparse infill")
    mx, my = (seg[:, 1] + seg[:, 3]) / 2, (seg[:, 2] + seg[:, 4]) / 2
    zr = np.round(seg[:, 0], 3)
    # ---- F1 / F2: the lip band reconstructed in the face's XZ plane (layer z sampled at mid-layer)
    front = (seg[:, 6] == 3) & (my >= WY[0]) & (my <= WY[1]) & (np.abs(mx - hx) <= 7.4)
    zs = np.unique(zr[front]); xg = hx - 7.4 + .01 * np.arange(1481); cov = np.zeros((len(zs), len(xg)), bool)
    zi = {z: i for i, z in enumerate(zs)}
    for z, a, _b, c, _d, w, _s in seg[front]:
        i = zi[round(z, 3)]; lo, hi = min(a, c) - w / 2, max(a, c) + w / 2
        cov[i, np.searchsorted(xg, lo):np.searchsorted(xg, hi)] = True
    allz = np.unique(np.round(seg[:, 0], 3)); hz_ = dict(zip(allz, np.diff(np.r_[0.0, allz])))
    lh = np.array([hz_.get(round(float(z), 3), .12) for z in zs])   # each layer's own height (the 0.08 band, ruling-c5-d12)
    zc = zs - lh / 2; DX, DZ = xg[None, :] - hx, zc[:, None] - hz
    R = np.hypot(DX, DZ); TH = np.degrees(np.arctan2(DZ, DX)); ann = (R >= 6.40) & (R <= 7.05)
    if synth == "sector":    # a 0.60 deposited sector deleted at 20 deg (every segment clipped there)
        cov &= ~((np.abs(TH - 20.0) <= math.degrees(.30 / 6.725)) & (R >= 6.2))
    frac = float(cov[ann].mean())
    # each annulus sample stands for its layer (its own height) by 0.01 of x: spread it over the angles it spans
    th, rr, cv = TH[ann], R[ann], cov[ann]; hl = np.broadcast_to(lh[:, None] / 2, ann.shape)[ann]
    hw = np.degrees((hl * np.abs(np.cos(np.radians(th))) + .005 * np.abs(np.sin(np.radians(th)))) / rr)
    BW = .05; NB = int(360 / BW); b0 = np.floor((th - hw + 180) / BW).astype(int); b1 = np.floor((th + hw + 180) / BW).astype(int)
    tot = np.zeros(NB); cw = np.zeros(NB)
    for k in range(int((b1 - b0).max()) + 1):
        ok = b0 + k <= b1; idx = (b0[ok] + k) % NB
        np.add.at(tot, idx, 1); np.add.at(cw, idx, cv[ok])
    miss = (tot > 0) & (cw < .5 * tot); empty = int((tot == 0).sum())
    run = best = 0
    for v in np.r_[miss, miss]:
        run = run + 1 if v else 0; best = max(best, run)
    arc = min(best, NB) * math.radians(BW) * 6.725
    rows.append(("F1 lip band coverage", frac >= .99 and arc < .60 and empty == 0,
                 f"silver covers {frac:.4f} of the r 6.40-7.05 annulus (>= 0.99); longest missing arc {arc:.3f} at r 6.725 (< 0.60);"
                 f" {empty} empty 0.05-deg bins"))
    bad = []
    for i, z in enumerate(zc):
        dz = abs(z - hz)
        if abs(dz - 6.40) < .08 or abs(dz - 7.05) < .08 or dz > 7.05:
            continue
        want = 2 if dz < 6.40 else 1; c = cov[i] & ann[i]
        got = int(np.sum(np.diff(np.r_[0, c.astype(int), 0]) == 1))
        if got != want:
            bad.append((round(float(z), 2), got, want))
    rows.append(("F2 lip intervals per layer", not bad, f"layers whose lip intervals differ from 2 (mid-height) / 1 (tangent): {len(bad)} {bad[:4]}"))
    # ---- F3: per layer, the wheel's deposit and its model section. Deposit: every line grown by its own width, kept within
    # 0.3 of the wheel objects' section (so the tub and the box edge stay out), with the holes it encloses inside the model
    # section counted as solid (sparse infill, or the classic generator's gap between perimeters). A thin blob is the tip of
    # a thicker feature (the tangent layer of a round nut, tyre or well) when the opened set of a layer within +-2 covers
    # >= 50 % of it; otherwise it is an isolated feature thinner than one bead and fails.
    x0, y0, nx, ny = hx - 9.9, -28.2, int(19.8 / RES), int(7.2 / RES)
    wheel = np.isin(seg[:, 6], (2, 3)) & (np.abs(mx - hx) <= 9.8) & (my >= -28.1) & (my <= -21.0)
    wt = np.concatenate([tris[n] for n in wheel_names]) if wheel_names else np.zeros((0, 3, 3))
    imgs, opened, blobs = {}, {}, []
    zl = [float(z) for z in np.unique(zr[wheel])]
    for z in zl:
        m = wheel & (zr == z)
        model = _section(wt, z - .06, x0, y0, nx, ny)
        dep = _raster(seg[m][:, 1:6], x0, y0, nx, ny) & nd.binary_dilation(model, structure=_disk(.3))
        reg = dep | (nd.binary_fill_holes(dep) & ~dep & model)
        imgs[z] = (_raster(seg[m & (seg[:, 6] == 3) & (my <= WY[1])][:, 1:6], x0, y0, nx, ny), dep)
        for src, img in (("deposit", reg), ("model", model)):
            op, bl = _thin(img); opened[(src, z)] = op
            blobs += [(src, z, c, d) for c, d in bl]
    thin, tips = [], 0
    for src, z, c, d in blobs:
        i = zl.index(z)
        cover = max([opened[(src, zl[j])][c].mean() for j in range(max(0, i - 2), min(len(zl), i + 3)) if j != i] or [0])
        if cover >= .5:
            tips += 1
        else:
            thin.append((src, round(z, 2), round(d, 2), round(x0 + c[0][0] * RES - hx, 2), round(y0 + c[1][0] * RES, 2), len(c[0])))
    rows.append(("F3 no isolated feature < 0.45", not thin, f"{len(blobs)} thin blobs (0.45-disk opening, standing >= 0.45 clear), {tips} of them"
                 f" tips of a thicker feature within +-2 layers; isolated: {len(thin)} {thin[:4]} (source, z, stand, x - hub, y, cells)"))
    # ---- F4: each window's upper edge is a bridge <= 4.60 landed >= 0.45 at both ends; no one-ended strand > 0.45
    Xc = x0 + RES * np.arange(nx); Ym = y0 + RES * np.arange(ny) <= WY[1]
    face = cov & (R <= 6.2) & (R >= 2.5); lab, n = nd.label(~face & (R <= 6.2) & (R >= 2.5))
    wins = [q for q in range(1, n + 1) if float(((lab == q) * lh[:, None]).sum()) * .01 >= .5]
    win_rows = {q: {int(i) for i in np.nonzero((lab == q).any(1))[0]} for q in wins}
    allow = _disk(.225)
    found, strands, bridges, ends = {q: [] for q in wins}, [], [], {}
    for li in range(1, len(zs)):
        z, zp = zs[li], zs[li - 1]
        if z not in imgs or zp not in imgs:
            continue
        cur = imgs[z][0].copy(); prev = imgs[zp][1].copy()
        for q in wins:
            if li - 1 not in win_rows[q]:
                continue
            gx = np.nonzero(lab[li - 1] == q)[0]; ga, gb = xg[gx.min()], xg[gx.max()]
            if synth == "strand" and q == wins[0] and li - 1 == sorted(win_rows[q])[len(win_rows[q]) // 2]:
                L = min(2.0, gb - ga - .5); j = int((-26.48 - y0) / RES)
                ia = int((ga - .1 - x0) / RES); cur[ia:ia + int(L / RES), j - 10:j + 11] = True
            sel = (Xc >= ga - .3) & (Xc <= gb + .3)
            U0 = cur & ~prev; U0[~sel] = False; U0[:, ~Ym] = False
            U = U0 & ~nd.binary_dilation(prev, structure=allow)
            cl, cn = nd.label(U0)
            for c_ in range(1, cn + 1):
                comp = cl == c_
                if not (comp & U).any():
                    continue
                ii = np.nonzero(comp.any(1))[0]; span = (ii.max() - ii.min() + 1) * RES
                tr = getattr(full_rows, "_trim", None)
                if synth == "anchor" and tr and tr[:2] == (round(float(z), 2), q) and li - 1 == max(win_rows[q]):
                    rows_ = comp.any(0)[None, :]
                    if tr[2] == 0:
                        a_ = ii.min(); prev[max(0, a_ - int(.60 / RES)):a_, :] &= ~rows_
                    else:
                        b_ = ii.max(); prev[b_ + 1:b_ + 1 + int(.60 / RES), :] &= ~rows_
                    U0b = cur & ~prev; U0b[~sel] = False; U0b[:, ~Ym] = False; cl2, _ = nd.label(U0b)
                    comp = cl2 == cl2[tuple(np.argwhere(comp)[0])]; ii = np.nonzero(comp.any(1))[0]; span = (ii.max() - ii.min() + 1) * RES
                land = []
                for j in np.nonzero(comp.any(0))[0]:
                    col = np.nonzero(comp[:, j])[0]; a_, b_ = col[0], col[-1]; s = t = 0
                    while a_ - 1 - s >= 0 and cur[a_ - 1 - s, j] and prev[a_ - 1 - s, j]: s += 1
                    while b_ + 1 + t < nx and cur[b_ + 1 + t, j] and prev[b_ + 1 + t, j]: t += 1
                    land.append((s * RES, t * RES))
                land = np.array(land); la, lb = float(np.median(land[:, 0])), float(np.median(land[:, 1]))
                rec = (q, round(float(z), 2), round(Xc[ii.min()] - hx, 2), round(Xc[ii.max()] - hx, 2), round(span, 2), round(la, 2), round(lb, 2))
                if la >= .45 and lb >= .45:
                    bridges.append(rec)
                    if li - 1 == max(win_rows[q]):
                        found[q].append(rec)
                else:
                    if span > ends.get(q, (0, 0, 0, 0, 0))[4]:
                        ends[q] = rec
                    if span > .45:
                        strands.append(rec)
    full_rows._closing = [closed_ for closed_ in ((found[q] or [None])[0] for q in wins) if closed_]
    full_rows._ends = [ends.get(q) for q in wins]   # diagnostic: each window's longest one-ended component, any span
    # F4u (ruling-c5-d12b): the upper windows (top above hub + 4.05 = z 13.50, the band's windows 4 and 5) carry no
    # one-ended component over 0.30: the band removes the ceiling strand, a misplaced band only shortens it (0.44)
    upper = [q for q in wins if float(zs[max(win_rows[q]) + 1]) > F4U_Z]
    worst = {q: ends[q] for q in upper if q in ends and ends[q][4] > F4U_SPAN}
    rows_f4u = ("F4u upper-window ceilings", len(upper) == 2 and not worst,
                f"windows {upper} top above z {F4U_Z} (2); one-ended components > {F4U_SPAN}: {list(worst.values())};"
                f" longest any span: {[ends.get(q) for q in upper]}")
    over = [b for b in bridges if b[4] > 4.60]
    closed = {q: (found[q] or [None])[0] for q in wins}
    ok4 = len(wins) == 5 and not over and not strands and all(closed.values())
    rows.append(("F4 window bridges", ok4, f"{len(wins)} windows (5); each closing bridge (window, z, x from, x to, span, landing fore, landing aft):"
                 f" {[closed[q] for q in wins]}; bridges > 4.60: {over}; one-ended strands > 0.45: {strands[:3]}"))
    rows.append(rows_f4u)
    # ---- supports (auto, build plate only: a diagnostic slice, the vehicle itself ships with manual supports)
    from collections import Counter
    tops = _support_tops(sup, tris)
    real = [n for n in wheel_names if re.search(WHEEL, n)]   # the band is the real wheel's, not a control object's
    yw = [min(tris[n][:, :, 1].min() for n in real), max(tris[n][:, :, 1].max() for n in real)] if real else [0, 0]
    smx, smy, sz = (sup[:, 1] + sup[:, 3]) / 2, (sup[:, 2] + sup[:, 4]) / 2, sup[:, 0]
    rr_ = np.hypot(smx - hx, sz - hz) if len(sup) else np.zeros(0)
    inwheel = int(((rr_ <= 7.2) & (smy >= yw[0]) & (smy <= yw[1])).sum()) if len(sup) else 0
    onwheel = [t for t in tops if t[4] in wheel_names]
    rows.append(("S3 support within r <= 7.2 of the hub", inwheel == 0,
                 f"{inwheel} support moves inside the wheel (r <= 7.2 about the axle, y {yw[0]:.2f}..{yw[1]:.2f}, the wheel objects' extent)"))
    diag.append(f"support columns holding up wheel objects (all outside r 7.2): {dict(Counter(t[4] for t in onwheel))}")
    cyl = Counter(t[4] for t in tops if math.hypot(t[0] - hx, min(t[2], hz) - hz) <= 7.2 and t[4] not in wheel_names)
    diag.append(f"support columns passing r <= 7.2 of the hub outside the wheel's y band, by the object they hold up: {dict(cyl)}")
    land = [t for t in tops if t[4] == "L bonnet gutter landing" and abs(t[0] - hx) < 12.0 * F_D]
    rows.append(("F6 no support under the landing in the arch span", not land, f"{len(land)} support columns topping on the landing within"
                 f" |x - hub| < 12.0 d {[(round(t[0], 2), round(t[1], 2), round(t[3], 2)) for t in land[:3]]}"))
    cz = 9.35 * F_D; roll = [(t, math.degrees(math.atan2(t[3] - cz, t[0] - hx))) for t in tops if t[4] == "L front rolled arch lip"]
    ext = [t for t, a in roll if a >= 138.75]; rest = [t for t, a in roll if a < 138.75]
    inr = [t for t in ext if abs(t[0] - hx) <= 7.2 and t[2] >= hz - math.sqrt(7.2 ** 2 - (t[0] - hx) ** 2)]
    rows.append(("F7 roll extension: no support within r 7.2 of the hub", not inr, f"{len(inr)} of the {len(ext)} support columns topping on the"
                 f" roll beyond 138.75 deg pass within r 7.2 of the hub (D7: report the rest against c4)"))
    length = float(np.hypot(sup[:, 3] - sup[:, 1], sup[:, 4] - sup[:, 2]).sum()) if len(sup) else 0.0
    diag.append(f"support columns topping on the roll extension (beyond 138.75 deg): {len(ext)}, x {min([t[0] - hx for t in ext] or [0]):.2f}.."
                f"{max([t[0] - hx for t in ext] or [0]):.2f} from the hub; on the rest of the roll: {len(rest)}; total support {len(sup)} moves, {length:.1f} mm of line,"
                f" {len(tops)} columns; by object held up: {dict(Counter(t[4] for t in tops))}")
    return rows, diag


# ---------------------------------------------------------------------------------------------------------- rows
def section_hits(seg, slot, box, grow=.05):
    """Layers whose `slot` segment midpoints fall in the island's section at that layer (a y-axis cylinder in x/z)."""
    lo, hi = box["lo"], box["hi"]
    cx, cz, r = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, (hi[0] - lo[0]) / 2
    zl = seg[:, 0]; mx = (seg[:, 1] + seg[:, 3]) / 2; my = (seg[:, 2] + seg[:, 4]) / 2
    half = np.sqrt(np.clip(r * r - (zl - cz) ** 2, 0, None))
    ok = (seg[:, 6] == slot) & (np.abs(zl - cz) < r) & (np.abs(mx - cx) <= half + grow) & (my >= lo[1] - grow) & (my <= hi[1] + grow)
    return sorted(set(np.round(zl[ok], 3)))


def stud_preview(seg, floors, nuts, objects, png):
    """Front view (from outboard, -y) of the deposit at each stud: per 0.12 layer and 0.01 of x, the slot of the frontmost
    deposited material in the stud's y band (face, black ring floor, silver nut), with the layers named."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colour = {1: "#1f4d2e", 2: "#151515", 3: "#c8c8c8", 4: "#b02020"}
    fig, axs = plt.subplots(1, len(nuts), figsize=(4.2 * len(nuts), 3.4))
    for k, (ax, nb) in enumerate(zip(np.atleast_1d(axs), nuts)):
        fb = floors[k]; cx, cz = (fb["lo"][0] + fb["hi"][0]) / 2, (fb["lo"][2] + fb["hi"][2]) / 2; rf = (fb["hi"][0] - fb["lo"][0]) / 2
        rn = (nb["hi"][0] - nb["lo"][0]) / 2; ncx, ncz = (nb["lo"][0] + nb["hi"][0]) / 2, (nb["lo"][2] + nb["hi"][2]) / 2
        ylo, yhi = nb["lo"][1] - .2, fb["hi"][1] + .05; half = rf + .35
        zl = sorted(z for z in set(np.round(seg[:, 0], 3)) if abs(z - .06 - cz) <= half)
        xs = cx - half + .01 * np.arange(int(2 * half / .01)); names = []
        img = np.tile(np.array(matplotlib.colors.to_rgb("#9cc3ff")), (len(zl), len(xs), 1)); fronts = np.full((len(zl), len(xs)), np.inf); slots = np.zeros((len(zl), len(xs)), int)
        for i, z in enumerate(zl):
            m = (np.round(seg[:, 0], 3) == z) & (np.minimum(seg[:, 2], seg[:, 4]) <= yhi) & (np.maximum(seg[:, 2], seg[:, 4]) >= ylo)
            front = np.full(len(xs), np.inf); slot = np.zeros(len(xs), int)
            for _z, a0, b0, a1, b1, w, sl in seg[m]:
                n = max(2, int(math.hypot(a1 - a0, b1 - b0) / .005) + 2); px = np.linspace(a0, a1, n); py = np.linspace(b0, b1, n)
                ok = (py >= ylo) & (py <= yhi)
                for x_, y_ in zip(px[ok], py[ok]):
                    j0, j1 = np.searchsorted(xs, x_ - w / 2), np.searchsorted(xs, x_ + w / 2)
                    sel = slice(j0, j1); better = (y_ - w / 2) < front[sel]
                    front[sel] = np.where(better, y_ - w / 2, front[sel]); slot[sel] = np.where(better, int(sl), slot[sel])
            fronts[i], slots[i] = front, slot
            inn = abs(z - .06 - ncz) <= rn; ring = abs(z - .06 - cz) <= rf
            names.append(f"z {z:.2f}" + (" nut" if inn else "") + (" ring" if ring and not inn else ""))
        for (i, j), sl in np.ndenumerate(slots):
            if sl:   # silver inside the nut's model outline is the nut: drawn darker than the face's silver
                inside = math.hypot(xs[j] - ncx, zl[i] - .06 - ncz) <= rn
                img[i, j] = matplotlib.colors.to_rgb("#7a7a7a" if sl == 3 and inside else colour.get(sl, "#ff00ff"))
        ax.imshow(img, extent=(xs[0] - cx, xs[-1] - cx, zl[0] - .12 - cz, zl[-1] - cz), origin="lower", aspect="equal", interpolation="nearest")
        t = np.linspace(0, 2 * math.pi, 200)
        ax.plot(rf * np.cos(t), rf * np.sin(t), color="#e0a000", lw=.8, label="ring floor (model)")
        ax.plot(ncx - cx + rn * np.cos(t), ncz - cz + rn * np.sin(t), color="#3070ff", lw=.8, label="nut (model)")
        for i, (z, nm) in enumerate(zip(zl, names)):
            ax.axhline(z - cz, color="#888", lw=.3)
            ax.text(half + .03, z - .06 - cz, nm, fontsize=6, va="center")
        ax.set_xlim(-half, half + .9); ax.set_title(f"stud {k + 1} (front view, deposit)", fontsize=9); ax.set_xlabel("x - stud centre"); ax.set_ylabel("z - stud centre")
        if k == 0:
            from matplotlib.patches import Patch
            ax.legend(handles=ax.get_legend_handles_labels()[0] + [Patch(color="#c8c8c8", label="silver (face)"),
                      Patch(color="#7a7a7a", label="silver inside the nut outline"), Patch(color="#151515", label="black (ring floor)"),
                      Patch(color="#9cc3ff", label="open: nothing within the recess depth")], fontsize=5, loc="lower left")
    fig.suptitle("Stud coupon: frontmost deposited slot per layer (green body, black, silver); model outlines", fontsize=10)
    fig.savefig(png, dpi=140, bbox_inches="tight"); plt.close(fig)


def car_of(p):
    """(car 3MF, its z offset, receipt problems) from its vehicle slice receipt (slice.py evidence(): data/<name>.slice.json
    beside it), or None. The receipt must be target vehicle, name this archive's sha256 and list exactly the frozen STL set
    (Antares/stl/*.stl, by name and sha256, no record repeated); and the archive must pass inspect_slice.geometry against
    slice.layout of those frozen inputs (group inventory, volumes, triangle counts, registration < 0.002)."""
    if not p:
        return None
    ev = Path(p).parent / "data" / Path(p).with_suffix(".slice.json").name
    if not ev.is_file():
        return (p, 0.0, [f"no vehicle slice receipt {ev.name} beside it"])
    e = json.loads(ev.read_text()); g = e["groups"]; why = []
    dz = {round(float(x["offset"][2]), 6) for x in g}; assert len(dz) == 1, f"car groups differ in z offset: {dz}"
    if e.get("target") != "vehicle":
        why.append(f"receipt target {e.get('target')!r}, not 'vehicle'")
    sha = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    if e.get("archive_sha256") != sha:
        why.append(f"receipt archive {str(e.get('archive_sha256'))[:12]} != this 3MF {sha[:12]}")
    frozen = sorted((f.name, hashlib.sha256(f.read_bytes()).hexdigest()) for f in (SCRIPTS.parent / "stl").glob("*.stl"))
    parts = sorted((Path(q["file"]).name, q["sha256"]) for x in g for q in x.get("parts", []))   # a list: duplicates stay visible
    if parts != frozen:
        why.append(f"receipt parts differ from the frozen STL set ({len(parts)} records vs {len(frozen)} files; "
                   f"{len(set(parts) ^ set(frozen))} name/sha mismatches, {len(parts) - len(set(parts))} repeated)")
    import zipfile   # d12 challenger C02b: the archive itself must be the frozen vehicle, whatever its receipt says
    sys.path.insert(0, str(SCRIPTS))
    import slice as SL
    from inspect_slice import geometry
    try:
        with zipfile.ZipFile(p) as z:
            geo = geometry(z, SL.layout(SCRIPTS.parent, "vehicle"), "vehicle")
        if geo["volumes"] != len(frozen):
            why.append(f"vehicle geometry: {geo['volumes']} volumes, want {len(frozen)}")
    except Exception as ex:   # slice.require raises on any inventory, triangle or registration change
        why.append(f"vehicle geometry: {ex}")
    return (p, dz.pop(), why)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--blend", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--coupon", default="studs", choices=("studs", "full"))
    ap.add_argument("--slit", help="control (full): ANGLE,ARC a slit through the lip and face")
    ap.add_argument("--peninsula", help="control (full): ANGLE,WIDTH a thin silver peninsula on the lip's front")
    ap.add_argument("--synth", action="store_true", help="full: also run the synthetic G-code controls (sector, anchor, strand)")
    ap.add_argument("--reuse", action="store_true", help="full: re-read the rows from an existing --out (its export and coupon.3mf)")
    ap.add_argument("--drop", help="regex of objects left out (control)")
    ap.add_argument("--recolour", action="append", default=[], help="REGEX=colour (control)")
    ap.add_argument("--bands", help="control: LO,HI,H the layer band instead of slice.LAYER_BANDS (e.g. 10.0,13.0,0.08 misplaced)")
    ap.add_argument("--b1-controls", action="store_true", help="full: with --car, the B1 controls (wrong car, duplicated range records)")
    ap.add_argument("--car", help="B1: the car 3MF (its slice evidence JSON beside it gives the z offset) to compare the band with")
    a = ap.parse_args()
    bands = (tuple(float(v) for v in a.bands.split(",")),) if a.bands else None
    out = Path(a.out)
    if a.reuse:
        sys.path.insert(0, str(SCRIPTS)); exp = json.loads((out / "export.json").read_text()); dest = out / "coupon.3mf"; mut = exp.get("mutations", [])
        import slice as SL
        whole = SL.union([SL.bounds(out / o["file"])[0] for o in exp["objects"]])
        shift = [128 - (whole[0] + whole[3]) / 2, 128 - (whole[1] + whole[4]) / 2, -whole[2]]
    elif out.exists() and any(out.iterdir()):
        print(f"wheel_slice_probe: {out} is not empty; use a new folder"); return 2
    if not a.reuse:
        out.mkdir(parents=True, exist_ok=True)
        mut = ([("slit", [float(v) for v in a.slit.split(",")])] if a.slit else []) + ([("peninsula", [float(v) for v in a.peninsula.split(",")])] if a.peninsula else [])
        exp = export(a.blend, out, WHEEL, a.drop, [r.split("=", 1) for r in a.recolour], ARCH_BOX if a.coupon == "full" else None, mut)
        exp["mutations"] = mut; (out / "export.json").write_text(json.dumps(exp))
        dest, shift, groups = slice_coupon(out, exp, auto=True, bands=bands)   # auto supports: S3 must be able to see an overhang
    if a.coupon == "full":
        seg, sup, feat = read_gcode(dest, shift, True)
        np.savez_compressed(out / "segments.npz", seg=seg, sup=sup, feat=feat)
        import slice as SL
        tris = {o["name"]: np.array([f[3:12] for f in SL.facets(out / o["file"])], float).reshape(-1, 3, 3) for o in exp["objects"]}
        wheel_names = [n for n in tris if re.search(WHEEL, n) or n.startswith("L front ctl")]
        rows, diag = full_rows(seg, sup, feat, exp["hub"], tris, wheel_names)
        diag.append(f"F4 each window's longest one-ended component, any span (window, z, x from, x to, span, landings): {full_rows._ends}")
        rows.append(band_row(dest, -shift[2], bands or SL.LAYER_BANDS, car_of(a.car)))
        ctl = []
        if a.b1_controls:
            if not a.car:
                print("wheel_slice_probe: --b1-controls needs --car"); return 2
            ctl += b1_controls(dest, -shift[2], bands or SL.LAYER_BANDS, a.car, out / "b1_controls")
        if a.synth:
            br = list(full_rows._closing)
            if br:   # the window bridge with the shortest landing: trim 0.60 off that anchor
                w_ = min(br, key=lambda b: min(b[5], b[6])); full_rows._trim = (round(w_[1], 3), w_[0], 0 if w_[5] <= w_[6] else 1)
                diag.append(f"anchor control: bridge {w_} trimmed 0.60 on its {'fore' if w_[5] <= w_[6] else 'aft'} landing")
            for name, must in (("sector", "F1 lip band coverage"), ("anchor", "F4 window bridges"), ("strand", "F4 window bridges")):
                r_, _ = full_rows(seg, sup, feat, exp["hub"], tris, wheel_names, name); d = {x[0]: x for x in r_}
                ctl.append((name, must, not d[must][1], d[must][2]))
        ok = all(r[1] for r in rows) and all(c[2] for c in ctl)
        h = hashlib.sha256(Path(a.blend).read_bytes()).hexdigest(); g = hashlib.sha256(dest.read_bytes()).hexdigest()
        lines = [f"# wheel_slice_probe full: {'PASS' if ok else 'FAIL'}", "", f"blend {a.blend} sha {h[:12]}; coupon 3MF sha {g[:12]}"
                 + (f"; mutations {mut}" if mut else ""), f"{len(set(np.round(seg[:, 0], 3)))} layers, {len(seg)} model segments, {len(sup)} support moves;"
                 " objects: " + ", ".join(o["name"] for o in exp["objects"]), "", "| Row | Result | Detail |", "|---|---|---|"]
        lines += [f"| {r[0]} | {'PASS' if r[1] else 'FAIL'} | {r[2]} |" for r in rows]
        if ctl:
            lines += ["", "| Synthetic control | Must fail | Result | Detail |", "|---|---|---|---|"] + \
                     [f"| {n} | {m} | {'FAILS as required' if f else 'DID NOT FAIL'} | {d} |" for n, m, f, d in ctl]
        lines += ["", "Diagnostics:"] + [f"- {d}" for d in diag]
        (out / "report.md").write_text("\n".join(lines) + "\n")
        (out / "report.json").write_text(json.dumps({"blend": a.blend, "sha256": h, "coupon_sha256": g, "mutations": mut,
                                                    "rows": [{"row": r[0], "pass": bool(r[1]), "detail": r[2]} for r in rows],
                                                    "controls": [{"name": n, "must_fail": m, "failed": bool(f), "detail": d} for n, m, f, d in ctl]}, indent=1))
        print("\n".join(lines)); return 0 if ok else 1
    seg, sup = read_gcode(dest, shift)
    np.savez_compressed(out / "segments.npz", seg=seg, sup=sup)
    rows, diag = [], []
    hub = exp["hub"]
    floors = exp["islands"].get("L front lug floors", []); nuts = exp["islands"].get("L front wheel nuts", [])
    for k in range(5):
        fl = section_hits(seg, 2, floors[k]) if k < len(floors) else []
        rows.append((f"S1 stud {k + 1} black floor", len(fl) >= 3, f"{len(fl)} layers" + (f" (z {fl[0]:.2f}-{fl[-1]:.2f})" if fl else "")))
    for k in range(5):
        nl = section_hits(seg, 3, nuts[k]) if k < len(nuts) else []
        rows.append((f"S2 stud {k + 1} silver nut", len(nl) >= 3, f"{len(nl)} layers" + (f" (z {nl[0]:.2f}-{nl[-1]:.2f})" if nl else "")
                     + ("" if k < len(nuts) else " (no nut object)")))
        if k < len(floors) and nl:
            fl = set(section_hits(seg, 2, floors[k])); miss = [z for z in nl if z not in fl]
            diag.append(f"stud {k + 1}: " + ("black floor in every nut layer" if not miss else
                        f"no black floor in nut layer(s) z {', '.join(f'{z:.2f}' for z in miss)} (the ring's sides print as an open slot there)"))
    near = 0
    if len(sup):
        mx = (sup[:, 1] + sup[:, 3]) / 2; mz = sup[:, 0]
        near = int((np.hypot(mx - hub[0], mz - hub[2]) <= 7.2).sum())
    rows.append(("S3 support moves r <= 7.2", near == 0, f"{near} of {len(sup)} support moves"))
    sys.path.insert(0, str(SCRIPTS)); import slice as SL
    rows.append(band_row(dest, -shift[2], bands or SL.LAYER_BANDS, car_of(a.car)))
    ok = all(r[1] for r in rows)
    if floors and nuts:
        stud_preview(seg, floors, nuts, exp["objects"], out / "stud_preview.png")
    rep = {"blend": str(Path(a.blend).resolve()), "coupon": a.coupon, "drop": a.drop, "recolour": a.recolour, "shift": shift,
           "objects": exp["objects"], "segments": int(len(seg)), "layers": int(len(set(np.round(seg[:, 0], 3)))) if len(seg) else 0,
           "rows": [{"row": r[0], "pass": bool(r[1]), "detail": r[2]} for r in rows], "verdict": "PASS" if ok else "FAIL"}
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    lines = [f"# wheel_slice_probe {a.coupon}: {rep['verdict']}", "", f"{rep['layers']} layers, {rep['segments']} model segments; "
             f"objects: " + ", ".join(f"{o['name']} ({o['colour']})" for o in exp["objects"]), "",
             "| Row | Result | Detail |", "|---|---|---|"] + [f"| {r[0]} | {'PASS' if r[1] else 'FAIL'} | {r[2]} |" for r in rows]
    lines += ["", "Diagnostic (S1b, black at the nut's own layers): " + "; ".join(diag)] if diag else []
    rep["diagnostic_S1b"] = diag; (out / "report.json").write_text(json.dumps(rep, indent=1))
    (out / "report.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1:][:1] == ["_export"]:
        worker(sys.argv[sys.argv.index("--") + 2])
    else:
        sys.exit(main())
