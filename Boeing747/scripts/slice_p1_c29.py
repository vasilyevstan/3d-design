"""C29 B1: slice the REAL plate 1 = the one-piece Fuselage (fin + tailplanes integral), upright keel-down at identity.

usage: slice_p1_c29.py OUT SRC [flush=0|1]
  OUT  fresh run folder (gets slice/, P1.3mf, times.json, mass.json, slice_log.json)
  SRC  build folder (geometry.json, stl/)
Ruling c29-ruling.txt B1/B10: 2-layer raft, contact gap 0.12 (C02); tree supports only below aircraft z 8.0 and under the
tailplanes (blockers elsewhere); socket blockers with a 0.30 apron and 0.50 below each mouth; 0.12 layers below the first
grid layer >= aircraft z 27.72, 0.24 above (one shared grid); flush into objects' infill OFF (flush=1 is the F1-cost rerun).
Ported from C26 slice_c26.py (S4 blockers, layer-profile writer, presets).
"""
import json
import math
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "Margaret/scripts"
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PROFILES = Path("/Applications/BambuStudio.app/Contents/Resources/profiles/BBL")
out, src = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
opt = dict(a.split("=", 1) for a in sys.argv[3:])
FLUSH = opt.get("flush", "0") == "1"
# FINAL-H H2: fin-zone wall_loops 6 (range = height-range modifier, the ruled fix; volume = fallback (2) per-volume
# wall_loops 6 on the fin colour volumes; range50 = fallback (3) range + min_bead_width 50 %; off = B1 settings).
WL = opt.get("wl", "range")
WL_FROM = 27.74                                     # aircraft z (bed z 23.06)
FIN_ZONE_Z, SUPPORT_ZMAX = 27.72, 8.0
RAFT_LAYERS, RAFT_GAP, H_LO = 2, 0.12, 0.12
H_HI = float(opt.get("fin_h", "0.24"))               # FINAL-H H4 fallback: 0.28 fin layers if P1 > 480 changes
KIT = os.environ.get("C29_KIT_WORK")                 # B12: imported by slice.py -> build the P1 objects into the kit folder
if KIT:
    work = Path(KIT)
else:
    out.mkdir(parents=True, exist_ok=False)
    work = out / "slice"
    work.mkdir()
geo = json.loads((src / "geometry.json").read_text())
dtype = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
log = dict(argv=sys.argv[1:], src=str(src), flush=FLUSH, wl=WL, fin_h=H_HI, iface=opt.get("iface"))


def preset(kind, name):
    p = json.loads((PROFILES / kind / (name + ".json")).read_text())
    d = preset(kind, p["inherits"]) if "inherits" in p else {}
    for template in p.get("include", []):
        d.update({k: v for k, v in preset(kind, template).items() if k not in
                  ("type", "instantiation", "name", "from", "setting_id", "description")})
    d.update(p)
    d.pop("include", None)
    d.pop("inherits", None)
    return d


def save(name, d):
    (work / name).write_text(json.dumps(d, indent=1) + "\n")


def run(name, cmd):
    lg = work / (name + ".log")
    with lg.open("w") as f:
        r = subprocess.run(cmd, cwd=work, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        raise RuntimeError(f"{name} exited {r.returncode}:\n" + lg.read_text(errors="replace")[-3500:])


machine = preset("machine", "Bambu Lab P2S 0.4 nozzle")
machine["printer_settings_id"] = machine["name"]
process = preset("process", "0.12mm High Quality @BBL P2S")
process.update(print_settings_id=process["name"], curr_bed_type="Textured PEI Plate",
               wall_generator="arachne", wall_loops="3", sparse_infill_density="15%",
               enable_support="0", brim_type="no_brim", enable_prime_tower="1",
               prime_tower_width="32", wipe_tower_x=["158", "209", "200", "200"], wipe_tower_y=["14", "114", "200", "200"])
save("machine.json", machine)
save("process.json", process)
for i, col in enumerate(geo["colors"], 1):
    f = preset("filament", "Bambu PLA Basic @BBL P2S")
    f.update(filament_colour=["#" + col], default_filament_colour=["#" + col], filament_settings_id=[f["name"]])
    save(f"f{i}.json", f)
log["machine_max_layer_height"] = machine.get("max_layer_height")


def box_tris(c):
    f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6),
         (3, 0, 4), (3, 4, 7)]
    c = np.asarray(c, float)
    return np.array([[c[a], c[b], c[d]] for a, b, d in f])


def abox(x0, x1, y0, y1, z0, z1):
    return box_tris([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                     (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])


def obox(o, ex, ey, ez, a, b, c):
    o, ex, ey, ez = (np.asarray(v, float) for v in (o, ex, ey, ez))
    P = lambda u, v, w: o + ex * u + ey * v + ez * w
    return box_tris([P(-a, -b, c[0]), P(a, -b, c[0]), P(a, b, c[0]), P(-a, b, c[0]),
                     P(-a, -b, c[1]), P(a, -b, c[1]), P(a, b, c[1]), P(-a, b, c[1])])


def load(group):
    arrs = {}
    for p in geo["parts"][group]:
        with (src / "stl" / p["stl"]).open("rb") as fh:
            fh.seek(84)
            arrs.setdefault(p["slot"], []).append(np.fromfile(fh, dtype))
    return {k: np.concatenate(v) for k, v in arrs.items()}


def ray_up(tris, x, y):
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    d = lambda p, q: (q[:, 0] - p[:, 0]) * (y - p[:, 1]) - (q[:, 1] - p[:, 1]) * (x - p[:, 0])
    s1, s2, s3 = d(a, b), d(b, c), d(c, a)
    m = ((s1 >= 0) & (s2 >= 0) & (s3 >= 0)) | ((s1 <= 0) & (s2 <= 0) & (s3 <= 0))
    zs = []
    for t in tris[m]:
        n = np.cross(t[1] - t[0], t[2] - t[0])
        if abs(n[2]) > 1e-12:
            zs.append(t[0][2] - (n[0] * (x - t[0][0]) + n[1] * (y - t[0][1])) / n[2])
    return sorted(zs)


bodies = load("Fuselage")
assert len(geo["parts"]) and "Fuselage_L" not in geo["parts"], "C29 P1 needs the one-piece Fuselage"
fus_tris = np.concatenate([a["v"] for a in bodies.values()]).astype(float)
allv = fus_tris.reshape(-1, 3)
blk, blk_log = [], {}
# B10 / C03: gear cavities (shoulder seat x +-1.80, y +-1.44; socket x +-1.25, y +-1.18 to seat + D) + 0.30 apron,
# from 0.50 below the mouth to 0.05 over the roof.
gear_d = {j["part"]: j for j in geo["joints"] if j["part"].startswith("Gear_")}
for (x, y, seat), (g, j) in zip(geo["gear_wells"], gear_d.items()):
    assert abs(j["center"][0] - x) < 1e-3 and abs(j["center"][1] - y) < 1e-3, (g, x, y)
    mouth = min(min(ray_up(fus_tris, x + sx * 2.1, y + sy * 1.74) or [seat]) for sx in (-1, 1) for sy in (-1, 1))
    z0 = min(mouth, seat - .05) - .65   # FINAL-K K4 (run33 0.50)
    blk += [abox(x - 2.10, x + 2.10, y - 1.74, y + 1.74, z0, seat + .05),
            abox(x - 1.55, x + 1.55, y - 1.48, y + 1.48, seat - .05, seat + j["depth"] + .05)]
    blk_log[g] = dict(mouth=round(mouth, 3), z0=round(z0, 3), seat=round(seat, 3), top=round(seat + j["depth"] + .05, 3))
# Stand socket: the 15 deg peg sweep (half sizes 1.6 x 1.2, qz 0-7) + 0.30, from 0.30 below the mouth.
st = next(j for j in geo["joints"] if j["part"] == "Stand")
pr = np.array(st["probes"]).reshape(3, 8, 3)
axis_pts = (pr[:, 0] + pr[:, 1]) / 2
ez = (axis_pts[2] - axis_pts[0]) / 4.0
ex = (pr[0, 0] - pr[0, 1]) / (2 * 1.76)
ey = (pr[0, 2] - pr[0, 3]) / (2 * 1.36)
q0 = axis_pts[0] - ez * 1.5
assert abs(np.linalg.norm(ez) - 1) < 1e-3 and abs(np.linalg.norm(ex) - 1) < 1e-3 and abs(np.linalg.norm(ey) - 1) < 1e-3
blk.append(obox(q0, ex, ey, ez, 1.6 + .3, 1.2 + .3, (-.65, 7.30)))   # FINAL-K K4 (run33 -0.50)
blk_log["Stand socket"] = dict(origin=q0.round(3).tolist(), up=ez.round(4).tolist())
# Wing mortises 8.94 x 2.24 x 4.55 (x 73.38-82.32, |y| 13.45-18.5, z 10.98-13.22) + 0.30.
for s in (-1, 1):
    y0, y1 = sorted((s * 13.15, s * 18.80))
    blk.append(abox(73.08, 82.62, y0, y1, 10.68, 13.52))
# APU bore and radome.
blk.append(abox(192.95, 195.80, -.725, .725, geo["apu_z"] - .725, geo["apu_z"] + .725))
blk.append(abox(-1.0, 10.0, -15, 15, 0.0, 40.0))
# B1: tree supports only below aircraft z 8.0 and under the tailplanes. Above z 8.0 block every x-strip except the
# tailplane plan (LE(y) <= x <= TE(y), C28 tail_data) outboard of the tail-cone half-breadth (+0.30).
TAIL = [(0, 160.0, 192.0), (5.5, 169.4, 193.2), (16.0, 178.9, 196.2), (25.0, 187.1, 198.9), (29.9, 190.5, 199.9),
        (31.3745, 192.1, 200.0)]
ztop = float(allv[:, 2].max()) + 1
xlo, xhi = float(allv[:, 0].min()) - 1, float(allv[:, 0].max()) + 1
ymax = float(np.abs(allv[:, 1]).max()) + 1
x_tail0 = 158.0
blk.append(abox(xlo, x_tail0, -ymax, ymax, SUPPORT_ZMAX, ztop))
ys = np.linspace(0, TAIL[-1][0], 400)
le = np.interp(ys, [r[0] for r in TAIL], [r[1] for r in TAIL])
te = np.interp(ys, [r[0] for r in TAIL], [r[2] for r in TAIL])
strips = []
for x0 in np.arange(x_tail0, xhi, 1.0):
    x1 = min(x0 + 1.0, xhi)
    cover = ys[(le <= x0) & (te >= x1)]          # tailplane covers the whole strip
    sel = (allv[:, 0] >= x0 - .5) & (allv[:, 0] <= x1 + .5) & (allv[:, 2] < 20.5)
    yb = float(np.abs(allv[sel, 1]).max()) + .30 if sel.any() else 0.0
    if len(cover):
        ya, yo = max(yb, float(cover.min())), float(cover.max())
        if ya < yo:
            blk.append(abox(x0, x1, -ya, ya, SUPPORT_ZMAX, ztop))
            for s in (-1, 1):
                blk.append(abox(x0, x1, *sorted((s * yo, s * ymax)), SUPPORT_ZMAX, ztop))
            strips.append([round(float(x0), 1), round(ya, 3), round(yo, 3)])
            continue
    blk.append(abox(x0, x1, -ymax, ymax, SUPPORT_ZMAX, ztop))
blk_log["tail_window_strips"] = strips
blk_log["count"] = len(blk)

# Layout: one object at identity, centred like C26 (128, 150).
R = np.eye(3)
pts = allv
lo, hi = pts.min(axis=0), pts.max(axis=0)
cx, cy = 128, 150
offset = np.array([cx - (lo[0] + hi[0]) / 2, cy - (lo[1] + hi[1]) / 2, -lo[2]])
bounds = [float(lo[0] + offset[0]), float(lo[1] + offset[1]), float(hi[0] + offset[0]), float(hi[1] + offset[1])]
assert min(bounds) >= 4 and max(bounds) <= 252, bounds
plates = [{"plate_name": "Classic 747 - one-piece fuselage, fin and tailplanes", "need_arrange": False, "objects": []}]
for slot, arr in sorted(bodies.items()):
    arr["v"] += offset
    path = work / f"Fuselage-{slot}.stl"
    with path.open("wb") as f:
        f.write(bytes(80) + len(arr).to_bytes(4, "little"))
        arr.tofile(f)
    plates[0]["objects"].append(dict(path=str(path), count=1, filaments=[slot], assemble_index=[1]))
for k, t in enumerate(blk):
    t = t + offset
    t[..., 2] = np.maximum(t[..., 2], 0.02)
    arr = np.zeros(len(t), dtype)
    arr["v"] = t
    nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    arr["n"] = nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
    path = work / f"Fuselage-blk{k}.stl"
    with path.open("wb") as f:
        f.write(bytes(80) + len(arr).to_bytes(4, "little"))
        arr.tofile(f)
    plates[0]["objects"].append(dict(path=str(path), count=1, filaments=[1], assemble_index=[1], subtype="support_blocker"))
top = float(hi[2] + offset[2])
settings = {"wall_loops": "3", "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
            "support_threshold_angle": "30", "support_filament": "1", "support_interface_filament": "1",
            "support_top_z_distance": "0.12", "support_interface_top_layers": "2", "support_interface_spacing": "0.5",
            "support_object_xy_distance": "0.35", "raft_layers": str(RAFT_LAYERS),
            "raft_contact_distance": str(RAFT_GAP), "brim_type": "no_brim", "elefant_foot_compensation": "0",
            "flush_into_objects": "0", "flush_into_infill": "1" if FLUSH else "0", "flush_into_support": "1"}
if "iface" in opt:                                   # G-RAFT trial: raft/support interface line spacing (default preset 0.5)
    settings["support_interface_spacing"] = opt["iface"]
spec = {"1": dict(name="Fuselage", extruder=1, settings=settings)}
layout = dict(Fuselage=dict(plate=1, bounds=bounds, top=top, rot=R.tolist(), offset=offset.tolist(), blockers=len(blk)))
log["layout"] = layout
log["blockers"] = blk_log


def patch_named(named, tmp, object_id=1):
    """Layer schedule + FINAL-H H2 fin-zone range on object `object_id` (shared by the P1 pilot and the kit slice)."""
    lo_z = float(lo[2])
    zg = FIN_ZONE_Z - lo_z
    n = math.ceil(round(zg / H_LO, 6))
    zsw = n * H_LO
    prof = [(0, H_LO), (zsw - .02, H_LO), (zsw - .01, H_HI), (top, H_HI)]
    log["profile"] = dict(lo_z=round(lo_z, 4), switch_object_z=round(zsw, 4), switch_aircraft_z=round(zsw + lo_z, 4), pts=prof)
    with zipfile.ZipFile(named) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            zo.writestr(it, zi.read(it.filename))
        zo.writestr("Metadata/layer_heights_profile.txt",
                    f"object_id={object_id}|" + ";".join("%f" % v for zh in prof for v in zh) + "\n")
        if WL in ("range", "range50"):
            zr0 = WL_FROM - lo_z
            opts = [("layer_height", "%.2f" % H_HI), ("wall_loops", "6")] + ([("min_bead_width", "50%")] if WL == "range50" else [])
            zo.writestr("Metadata/layer_config_ranges.xml",
                        '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n <object id="%d">\n' % object_id
                        + f'  <range min_z="{zr0:.4f}" max_z="{top + 1:.4f}">\n'
                        + "".join(f'   <option opt_key="{k}">{v}</option>\n' for k, v in opts)
                        + '  </range>\n </object>\n</objects>\n')
            log["wall_loops_range"] = dict(object_z=[round(zr0, 4), round(top + 1, 4)], aircraft_z_from=WL_FROM, opts=opts)
    tmp.replace(named)


if not KIT:                                      # kit mode (slice.py runpy): stop with plates/spec/patch_named ready
    save("plates.json", dict(plates=plates))
    save("objects.json", spec)
    run("assemble", [BS, "--load-settings", "machine.json;process.json", "--load-filaments", "f1.json;f2.json;f3.json;f4.json",
                     "--load-assemble-list", "plates.json", "--arrange", "0", "--orient", "0",
                     "--export-3mf", str(work / "assembled.3mf")])
    run("name", [sys.executable, str(TOOLS / "patch3mf.py"), "assembled.3mf", "named.3mf", "objects.json"])

    named = work / "named.3mf"
    patch_named(named, work / "named_prof.3mf")
    project = out / "P1.3mf"
    run("slice", [BS, "--slice", "0", "--export-3mf", str(project), str(named)])
    with zipfile.ZipFile(project) as z:
        assert not z.testzip()
        for p in ["Metadata/plate_1.gcode", "Metadata/slice_info.config", "Metadata/model_settings.config"]:
            z.extract(p, work)
    for script, filename in (("plate_times.py", "times.json"), ("gcode_mass.py", "mass.json")):
        with (out / filename).open("w") as f:
            subprocess.run([sys.executable, str(TOOLS / script), str(work)], check=True, stdout=f)
    (out / "slice_log.json").write_text(json.dumps(log, indent=1, default=float))
    print("SLICED", project, (out / "times.json").read_text())
