"""C28 P4 (owner proof plate = kit gear plate; was the C27 Phase-1 proof plate (R3 + A1 + A2.5): the five fixed gear units (the kit STLs, identical) and the white Gear_Gauge,
one colour (slot 1, white), plate-1 process, no prime tower, sliced on the Bambu Studio CLI.
usage: python3 proof.py OUT [--axle-mod=1|2|3|0]  (D-1(a) axle-root modifier variant; 1 = selected, 0 = none)
Writes OUT/proof/: Boeing747-C27-gear-proof.3mf (editable, sliced project), Boeing747-C27-gear-proof.gcode.3mf (object-less,
G-code restored on open, as C25 sliced25.py), layout.json, Metadata/ (plate G-code), proof.json (caps + controls).
A gear-only slice (the five units alone) gives the A2.5 sub-check (<=30 min, <=1.5 g)."""
import json, os, re, subprocess, sys, zipfile, hashlib
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "Margaret/scripts"
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
sys.argv += [] if len(sys.argv) > 1 else ["."]
out = Path(sys.argv[1]).resolve()
geo = json.loads((out / "geometry.json").read_text())
kit = out / "slice"
dtype = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
GEAR = ["Gear_Nose", "Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing"]
# Bed positions (centre x, y): gear row in front, the gauge (83 x 37 mm) behind.
PLACE = {"Gear_Nose": (60, 60), "Gear_L_Body": (90, 60), "Gear_R_Body": (120, 60), "Gear_L_Wing": (150, 60),
         "Gear_R_Wing": (180, 60), "Gear_Gauge": (128, 150)}
# D-1(a): slicer-only axle-root fix. A modifier cylinder (r 0.75 about the axle axis, over the 3 face slab layers of each
# registered transverse axle-root feature) on every gear unit. Variants in ruled order; the first with void <= 0.10 wins.
AXLE_MOD = {1: dict(wall_loops="3", inner_wall_line_width="0.42"),
            2: dict(wall_loops="3", inner_wall_line_width="0.42", top_surface_pattern="concentric",
                    bottom_surface_pattern="concentric", min_bead_width="85%"),
            3: dict(wall_loops="3", inner_wall_line_width="0.42", top_surface_pattern="concentric",
                    bottom_surface_pattern="concentric", min_bead_width="85%", wall_generator="classic")}
# C27 D-3 fallback (1): whole gear-object Arachne fix, applied IDENTICALLY by slice.py (kit) and proof.py (proof v2).
GEAR_FIX = {0: {},
            1: dict(wall_generator="arachne", wall_loops="6", min_bead_width="25%", min_feature_size="5%",
                    wall_transition_length="50%"),
            2: dict(wall_generator="arachne", wall_loops="8", min_bead_width="15%", min_feature_size="5%",
                    wall_transition_length="50%"),
            3: dict(wall_generator="arachne", wall_loops="10", min_bead_width="15%", min_feature_size="5%",
                    wall_transition_length="50%")}
GEAR_FIX_N = next((int(a.split("=")[1]) for a in sys.argv[2:] if a.startswith("--gear-fix=")), 0)
AXLE_VARIANT = next((int(a.split("=")[1]) for a in sys.argv[2:] if a.startswith("--axle-mod=")), 1)


# C27 D-5: gear layer heights. The repaired G-R4 needs >= 0.03 lateral bead overlap on any road crossing a closing gap; a
# 0.12 layer gives h(1 - pi/4) = 0.026, a 0.16 layer 0.034. Gear objects print at 0.16 above a 0.12 base (bed hub floors as
# v1); base tops chosen so the key top-side wall lands on the v1 layer top (mains Z 3.08, nose Z 2.84).
# C27 D-5 proof v2 slicer settings (fixed; C27_PROOF_V2=0 reproduces the v1 slice). Every one is a disclosed deviation in the
# build log / README: 0.12 base layers to the range top then 0.16; gear elephant-foot compensation 0; no narrow-internal-solid
# concentric fill; shoulder modifier (single 0.70 centre bead over the seat web); R_Wing concentric bottom surface and a local
# 30% infill/wall overlap box at the door/strut slot; nose F2 painted key support (normal, build plate only, top Z 0.20,
# 2 rectilinear interface layers, solid interface, no expansion).
V2 = os.environ.get("C27_PROOF_V2", "1") == "1"
# C28 A1 G1: one shared grid for every P4 object INCLUDING the gauge (prime tower): first layer 0.20; 0.12 to 0.68; 0.16 to
# 2.60; 0.24 -> 2.84; 0.24 -> 3.08; then 0.16. Process layer 0.16, height-range modifiers on every object. Fallback grids
# (A1 G1, only on a G-R4 fail at 2.60-3.08) via C28_GRID: "a" 0.12/0.12/0.24, "b" 0.24/0.12/0.12, "c" 0.12 x4.
GRIDS = {"g1": [(0.20, 0.68, 0.12), (2.60, 3.08, 0.24)],
         "a": [(0.20, 0.68, 0.12), (2.60, 2.84, 0.12), (2.84, 3.08, 0.24)],
         "b": [(0.20, 0.68, 0.12), (2.60, 2.84, 0.24), (2.84, 3.08, 0.12)],
         "c": [(0.20, 0.68, 0.12), (2.60, 3.08, 0.12)]}
GRID = os.environ.get("C28_GRID", "g1")
GEAR_LH = ""
GEAR_LH_RANGES = GRIDS[GRID]
GEAR_EFC = os.environ.get("C27_GEAR_EFC", "0" if V2 else None)
GEAR_EXTRA = json.loads(os.environ.get("C27_GEAR_EXTRA", '{"detect_narrow_internal_solid_infill": "0"}' if V2 else "{}"))
GEAR_EXTRA_OBJ = {"R_Wing": {"bottom_surface_pattern": "concentric"}} if V2 else {}


def add_layer_ranges(path, ranges):
    # Height-range modifiers (Metadata/layer_config_ranges.xml): layer height 0.12 from the bed to the unit's base top.
    z = zipfile.ZipFile(path)
    items = {n_: z.read(n_) for n_ in z.namelist()}
    z.close()
    ms = items["Metadata/model_settings.config"].decode()
    objs = re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]+)"/>', ms)
    xml = ['<?xml version="1.0" encoding="utf-8"?>', "<objects>"]
    names = dict(objs)
    order = re.findall(r'<item objectid="(\d+)"', items["3D/3dmodel.model"].decode())
    for oid, mid in enumerate(order, 1):                # Bambu keys ranges by 1-based build-item index
        name = names[mid]
        xml.append(f' <object id="{oid}">')
        for z0_, z1_, h_ in ranges:
            xml += [f'  <range min_z="{z0_}" max_z="{z1_}">',
                    '   <option opt_key="extruder">0</option>', f'   <option opt_key="layer_height">{h_}</option>', "  </range>"]
        xml.append(" </object>")
    xml.append("</objects>")
    items["Metadata/layer_config_ranges.xml"] = ("\n".join(xml) + "\n").encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zo:
        for n_, b_ in items.items():
            zo.writestr(n_, b_)


# C27 D-5: shoulder first-course modifier (mains). The ruled 0.20/0.215 shoulder strip above the seat web (D-5.1(a), r <= 0.30)
# prints as one 0.352 Arachne loop (3 loops requested on a 0.67 island), its centre seat - 0.176 over air at the x-end corner;
# one wall loop gives the 0.46 outer bead centred seat - 0.213, over the web. Box: |y - yc| 0.96..1.22, x +-1.75, z seat-0.80..seat+0.05.
SHOULDER_MOD = dict(json.loads(os.environ.get("C27_SHOULDER_SET", "{\"outer_wall_line_width\": \"0.70\", \"inner_wall_line_width\": \"0.70\", \"wall_loops\": \"2\"}"))) if os.environ.get("C27_SHOULDER_MOD", "1" if V2 else "0") == "1" else {}
SHOULDER_UNITS = ("Gear_L_Wing", "Gear_R_Wing", "Gear_L_Body", "Gear_R_Body")


# C27 D-5.1(c) slicer-only local modifiers (model frame): box = x0, x1, offset0, offset1 (|y - yc| toward the bed), z0, z1.
LOCAL_MODS = json.loads(os.environ.get("C27_LOCAL_MODS", json.dumps(
    [{"g": "R_Wing", "box": [89.3, 90.1, 1.45, 1.80, 5.3, 6.5], "set": {"infill_wall_overlap": "30%"}}] if V2 else [])))


ENFORCERS = json.loads(os.environ.get("C27_ENFORCERS", json.dumps(
    [{"g": "Nose", "box": [20.905, 22.965, 0.92, 1.95, 7.70, 10.37]},
     {"g": "Nose", "box": [20.4, 23.0, 0.55, 1.87, 2.70, 5.80]}] if V2 else [])))   # D-3 N-2 enforcer (bed-side strut faces)   # C28 A1 S: key x +-1.03, offset >= 0.96 (print Z <= 0.91)
# C28 D-1 (1) fallback 1: Bambu support blockers (model frame boxes like ENFORCERS) on the nose below the seat.
BLOCKERS = json.loads(os.environ.get("C28_BLOCKERS", "[]"))
F2_SUPPORT = dict(enable_support="1", support_type=os.environ.get("C28_SUP_TYPE", "normal(manual)"), support_on_build_plate_only="1",
                  support_top_z_distance=os.environ.get("C28_SUP_TOPZ", "0.20"), support_interface_top_layers="2", support_interface_pattern="rectilinear",
                  support_expansion="0", support_interface_spacing="0")


def box_mod(g, x0, x1, f0, f1, z0, z1):
    y = geo["gear"][g]["y"]
    o = 1 if y >= 0 else -1          # bed side: +o (mains sign(y); nose +y)
    y0, y1 = sorted((y + o * f0, y + o * f1))
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    F_ = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    a = np.zeros(len(F_), dtype)
    a["v"] = np.array([[V[i] for i in f] for f in F_], np.float32)
    return a


def shoulder_mod(g):
    gl = geo["gear"][g]
    x, y, seat = gl["x"], gl["y"], geo["key_support"][g]["seat"]
    o = 1 if y > 0 else -1
    y0, y1 = sorted((y + o * .96, y + o * 1.22))
    x0, x1, z0, z1 = x - 1.75, x + 1.75, seat - .80, seat + .05
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    F_ = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    a = np.zeros(len(F_), dtype)
    a["v"] = np.array([[V[i] for i in f] for f in F_], np.float32)
    return a


def axle_mods(g):
    # Cylinders in the aircraft frame: axis along aircraft y (the print-bed normal), r 0.75, centred on the axle (x, z).
    out_ = []
    for f in geo["gear_features"]:
        if f["group"] != g or f.get("member") != "transverse":
            continue
        ys = [r[0] for r in f["rows"]]
        y0, y1 = min(ys) - .06, max(ys) + .06
        cx, cz = f["c"]
        n = 40
        ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
        ring = [(cx + AXLE_R * np.cos(a), cz + AXLE_R * np.sin(a)) for a in ang]
        P = lambda i, y: (ring[i % n][0], y, ring[i % n][1])
        tris = []
        for i in range(n):
            a0, a1, b0, b1 = P(i, y0), P(i + 1, y0), P(i, y1), P(i + 1, y1)
            tris += [(a0, b0, a1), (a1, b0, b1), ((cx, y0, cz), a0, a1), ((cx, y1, cz), b1, b0)]
        a = np.zeros(len(tris), dtype)
        a["v"] = np.array(tris, np.float32)
        out_.append((f["feature"], a))
    return out_


# C28-6b: P4 caps (gear + gauge, whole plate, two colours with a prime tower). Controls 65:01, 18.01 g, 25 changes fail.
CAP = dict(minutes=65, grams=18.0, changes=24)
AXLE_R = .70                     # C28-5a: AXLE_MOD forced-white radius = HUB_R


def run(work, name, cmd):
    log = work / (name + ".log")
    with log.open("w") as f:
        r = subprocess.run(cmd, cwd=work, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        raise RuntimeError(f"{name} exited {r.returncode}:\n" + log.read_text(errors="replace")[-3000:])


def rot_stl(path, r):
    with path.open("rb") as f:
        f.seek(84)
        a = np.fromfile(f, dtype)
    a["v"] = np.einsum("...i,ji->...j", a["v"], r)
    a["n"] = np.einsum("...i,ji->...j", a["n"], r)
    return a


def build(work, names, project):
    work.mkdir(parents=True, exist_ok=True)
    for f in ("machine.json", "process.json", "f1.json", "f2.json", "f3.json", "f4.json"):
        d = json.loads((kit / f).read_text())
        if f == "process.json":
            # C28: two colours (white slot 1, black slot 4) with a prime tower; shared 0.16 grid (A1 G1 ranges below)
            d.update(enable_prime_tower="1", layer_height="0.16", initial_layer_print_height="0.20",
                     prime_tower_width=os.environ.get("C28_TOWER_W", "32"), wipe_tower_x=["205"], wipe_tower_y=["120"])
            d.update(json.loads(os.environ.get("C27_PROC_EXTRA", "{}")))
        (work / f).write_text(json.dumps(d, indent=1) + "\n")
    plates = [{"plate_name": "C28 P4 - five airborne gear units (black tyres) and socket gauge", "need_arrange": False, "objects": []}]
    spec, layout = {}, {}
    for idx, g in enumerate(names, 1):
        if g == "Gear_Gauge":
            r = np.array(geo["gauge"]["rotation"])[:3, :3]
            parts = [dict(stl=geo["gauge"]["stl"], slot=1)]
        else:
            r = np.array(geo["rotations"][g])[:3, :3]
            parts = geo["parts"][g]
        arrs = [rot_stl(out / "stl" / p["stl"], r) for p in parts]
        pts = np.concatenate([a["v"].reshape(-1, 3) for a in arrs])
        lo, hi = pts.min(0), pts.max(0)
        cx, cy = PLACE[g]
        off = np.array([cx - (lo[0] + hi[0]) / 2, cy - (lo[1] + hi[1]) / 2, -lo[2]])
        layout[g] = dict(plate=1, bounds=[float(lo[0] + off[0]), float(lo[1] + off[1]), float(hi[0] + off[0]), float(hi[1] + off[1])],
                         rot=r.tolist(), offset=off.tolist())
        for k, (a, prt) in enumerate(zip(arrs, parts), 1):
            a["v"] += off
            p = work / f"{g}-{k}.stl"
            with p.open("wb") as f:
                f.write(bytes(80) + len(a).to_bytes(4, "little"))
                a.tofile(f)
            plates[0]["objects"].append(dict(path=str(p), count=1, filaments=[prt["slot"]], assemble_index=[idx]))
        if g.startswith("Gear_") and g != "Gear_Gauge" and AXLE_VARIANT:
            parts_cfg = {}
            for k, (fname, a) in enumerate(axle_mods(g), 1):
                a["v"] = np.einsum("...i,ji->...j", a["v"], r) + off
                p = work / f"{g}-axlemod{k}.stl"
                with p.open("wb") as f:
                    f.write(bytes(80) + len(a).to_bytes(4, "little"))
                    a.tofile(f)
                plates[0]["objects"].append(dict(path=str(p), count=1, filaments=[1], assemble_index=[idx],
                                                 subtype="modifier_part"))
                parts_cfg[p.name] = dict(AXLE_MOD[AXLE_VARIANT], extruder="1")
        else:
            parts_cfg = {}
        if g.startswith("Gear_") and g in SHOULDER_UNITS and SHOULDER_MOD:
            a = shoulder_mod(g)
            a["v"] = np.einsum("...i,ji->...j", a["v"], r) + off
            p = work / f"{g}-shouldermod.stl"
            with p.open("wb") as f:
                f.write(bytes(80) + len(a).to_bytes(4, "little"))
                a.tofile(f)
            plates[0]["objects"].append(dict(path=str(p), count=1, filaments=[1], assemble_index=[idx], subtype="modifier_part"))
            parts_cfg[p.name] = dict(SHOULDER_MOD, extruder="1")
        for k_, mdef in enumerate(m_ for m_ in LOCAL_MODS if "Gear_" + m_["g"] == g):
            a = box_mod(g, *mdef["box"])
            a["v"] = np.einsum("...i,ji->...j", a["v"], r) + off
            p = work / f"{g}-localmod{k_}.stl"
            with p.open("wb") as f:
                f.write(bytes(80) + len(a).to_bytes(4, "little"))
                a.tofile(f)
            plates[0]["objects"].append(dict(path=str(p), count=1, filaments=[1], assemble_index=[idx], subtype="modifier_part"))
            parts_cfg[p.name] = dict(mdef["set"], extruder="1")
        for k_, mdef in enumerate(m_ for m_ in ENFORCERS if "Gear_" + m_["g"] == g):
            a = box_mod(g, *mdef["box"])
            a["v"] = np.einsum("...i,ji->...j", a["v"], r) + off
            p = work / f"{g}-enforcer{k_}.stl"
            with p.open("wb") as f:
                f.write(bytes(80) + len(a).to_bytes(4, "little"))
                a.tofile(f)
            plates[0]["objects"].append(dict(path=str(p), count=1, filaments=[1], assemble_index=[idx], subtype="support_enforcer"))
        for k_, mdef in enumerate(m_ for m_ in BLOCKERS if "Gear_" + m_["g"] == g):
            a = box_mod(g, *mdef["box"])
            a["v"] = np.einsum("...i,ji->...j", a["v"], r) + off
            p = work / f"{g}-blocker{k_}.stl"
            with p.open("wb") as f:
                f.write(bytes(80) + len(a).to_bytes(4, "little"))
                a.tofile(f)
            plates[0]["objects"].append(dict(path=str(p), count=1, filaments=[1], assemble_index=[idx], subtype="support_blocker"))
        st = {"wall_loops": "3"}
        if g.startswith("Gear_") and g != "Gear_Gauge":
            st.update(enable_support="0", sparse_infill_density="100%", detect_overhang_wall="0", outer_wall_line_width="0.46",
                      min_bead_width="50%", min_feature_size="10%")
            st.update(GEAR_FIX[GEAR_FIX_N])
            if GEAR_EFC is not None:   # D-5: per-object elephant-foot compensation
                st["elefant_foot_compensation"] = GEAR_EFC
            if GEAR_LH:
                st["layer_height"] = GEAR_LH
            st.update(GEAR_EXTRA)
            st.update(GEAR_EXTRA_OBJ.get(g[5:], {}))
            st.update(json.loads(os.environ.get("C27_GEAR_EXTRA_" + g[5:], "{}")))
            if any("Gear_" + m_["g"] == g for m_ in ENFORCERS):   # D-5 F2: painted support under the v1 key bed face only
                st.update(F2_SUPPORT)
        else:
            st.update(enable_support="0")
        spec[str(idx)] = dict(name=g, extruder=1, settings=st, **({"parts": parts_cfg} if parts_cfg else {}))
    for a, b in [(a, b) for a in layout for b in layout if a < b]:
        A, B = layout[a]["bounds"], layout[b]["bounds"]
        if A[0] < B[2] + 4 and A[2] > B[0] - 4 and A[1] < B[3] + 4 and A[3] > B[1] - 4:
            raise ValueError(f"proof plate overlap {a} {b}")
    (work / "plates.json").write_text(json.dumps(dict(plates=plates), indent=1))
    (work / "objects.json").write_text(json.dumps(spec, indent=1))
    (work / "layout.json").write_text(json.dumps(layout, indent=1))
    run(work, "assemble", [BS, "--load-settings", "machine.json;process.json", "--load-filaments", "f1.json;f2.json;f3.json;f4.json",
                           "--load-assemble-list", "plates.json", "--arrange", "0", "--orient", "0", "--export-3mf",
                           str(work / "assembled.3mf")])
    run(work, "name", [sys.executable, str(TOOLS / "patch3mf.py"), "assembled.3mf", "named.3mf", "objects.json"])
    if GEAR_LH_RANGES:
        add_layer_ranges(work / "named.3mf", GEAR_LH_RANGES)
    run(work, "slice", [BS, "--slice", "0", "--export-3mf", str(project), str(work / "named.3mf")])
    with zipfile.ZipFile(project) as z:
        assert not z.testzip()
        for p in ("Metadata/plate_1.gcode", "Metadata/slice_info.config", "Metadata/model_settings.config"):
            z.extract(p, work)
    g = (work / "Metadata/plate_1.gcode").read_text()
    sec = lambda s: sum(int(v) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u] for v, u in re.findall(r"(\d+)([dhms])", s))
    t = sec(re.search(r"total estimated time: ([^;\n]+)", g).group(1))
    grams = sum(float(v) for v in re.search(r"total filament weight \[g\] : ([\d.,]+)", g).group(1).split(","))
    mass = json.loads(subprocess.run([sys.executable, str(TOOLS / "gcode_mass.py"), str(work)], capture_output=True,
                                     text=True, check=True).stdout)
    return g, t, grams, mass


def changes(gcode):
    T = re.findall(r"(?m)^\s*T([0-3])\s*$", gcode)  # T65535 = end-of-print park, not a slot
    return sum(a != b for a, b in zip(T, T[1:]))


def caps_ok(minutes, grams, n):
    return minutes <= CAP["minutes"] and grams <= CAP["grams"] and n <= CAP["changes"]


pw = out / "proof"
NAME = "Boeing747-C28-P4-gear"
project = pw / f"{NAME}.3mf"
g, t, grams, mass = build(pw, GEAR + ["Gear_Gauge"], project)
n = changes(g)
res = dict(minutes=round(t / 60, 2), grams=round(grams, 3), changes=n, grid=GRID, objects=mass)
print(f"P4 plate (proof = kit gear plate): {res['minutes']} min (<=65:00), {res['grams']} g (<=18.0), colour changes {n} (<=24); "
      f"grid {GRID} {GEAR_LH_RANGES}")
if not caps_ok(t / 60, grams, n):
    raise ValueError(f"P4 caps exceeded (C08 SR-2 gauge fixes, then STOP): {res}")
# Controls (C28-6b): 65:01, 18.01 g and 25 changes each FAIL the same cap check.
ctl = dict(min_6501=caps_ok(65 + 1 / 60, grams, n), g_1801=caps_ok(t / 60, 18.01, n), ch_25=caps_ok(t / 60, grams, 25))
print(f"P4 cap controls: 65:01 -> pass {ctl['min_6501']}; 18.01 g -> pass {ctl['g_1801']}; 25 changes -> pass {ctl['ch_25']}")
if any(ctl.values()):
    raise ValueError(f"P4 cap control passes: {ctl}")

# Object-less sliced file (Bambu restores plate G-code only from a 3MF without objects; see C25 sliced25.py).
gz = pw / f"{NAME}.gcode.3mf"
z0 = zipfile.ZipFile(project)
m0 = z0.read("3D/3dmodel.model").decode()
model = m0.split("<resources>")[0] + "<resources>\n </resources>\n " + re.search(r"<build[^>]*>", m0).group(0) + "\n </build>\n</model>\n"
ms = z0.read("Metadata/model_settings.config").decode()
pm = re.findall(r"  <plate>.*?</plate>", ms, re.S)
assert len(pm) == 1
pm0 = re.sub(r"\s*<model_instance>.*?</model_instance>", "", pm[0], flags=re.S)
msx = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + pm0 + "\n</config>\n"
rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/Metadata/plate_1.gcode" Id="rel-1" Type="http://schemas.bambulab.com/package/2021/gcode"/>\n</Relationships>')
keep = [n_ for n_ in z0.namelist() if re.fullmatch(r"Metadata/(plate_1\.gcode(\.md5)?|plate_1(_small)?\.png|plate_no_light_1\.png|top_1\.png|pick_1\.png|plate_1\.json|slice_info\.config|project_settings\.config|filament_sequence\.json)", n_)]


class Zip(zipfile.ZipFile):                       # fixed timestamps: same inputs, same bytes
    def writestr(self, name, data, *a, **k):
        super().writestr(zipfile.ZipInfo(name, (2026, 12, 19, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)


with Zip(gz, "w", zipfile.ZIP_DEFLATED) as zo:
    zo.writestr("[Content_Types].xml", z0.read("[Content_Types].xml"))
    zo.writestr("_rels/.rels", z0.read("_rels/.rels"))
    zo.writestr("3D/3dmodel.model", model)
    for k in sorted(keep):
        zo.writestr(k, z0.read(k))
    zo.writestr("Metadata/model_settings.config", msx)
    zo.writestr("Metadata/_rels/model_settings.config.rels", rels)
zr = zipfile.ZipFile(gz)
gb = zr.read("Metadata/plate_1.gcode")
sha = hashlib.sha256(gb).hexdigest()
fresh = hashlib.sha256((pw / "Metadata/plate_1.gcode").read_bytes()).hexdigest()
md5ok = hashlib.md5(gb).hexdigest().upper() == zr.read("Metadata/plate_1.gcode.md5").decode().strip().upper() \
    if "Metadata/plate_1.gcode.md5" in zr.namelist() else None
objs = re.findall(r"<object ", zr.read("3D/3dmodel.model").decode())
# Stale-payload control: the C25 all-plates sliced file must not match the fresh proof G-code.
import io
c25 = zipfile.ZipFile(io.BytesIO(subprocess.run(["git", "-C", str(ROOT), "show",
    "31262d2:Boeing747/C25-moving-gear/Boeing747-C25-all-plates.gcode.3mf"], capture_output=True, check=True).stdout))
stale = [hashlib.sha256(c25.read(n_)).hexdigest() for n_ in c25.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n_)]
print(f"PROOF gcode.3mf: plate_1 sha {sha[:12]} {'MATCH' if sha == fresh else 'MISMATCH'} fresh slice, md5 {md5ok}, objects {len(objs)}; "
      f"control stale C25 payload ({len(stale)} plates) matches fresh: {fresh in stale}")
if sha != fresh or objs or md5ok is False:
    raise ValueError("PROOF gcode.3mf payload check failed")
if fresh in stale:
    raise ValueError("PROOF stale-payload control passes")
print("NEGATIVE CONTROL OK: P4 caps (65:01, 18.01 g, 25 changes) and stale C25 payload controls fail")
res.update(controls=ctl, gcode_sha256=sha, project=str(project), gcode3mf=str(gz),
           project_sha256=hashlib.sha256(project.read_bytes()).hexdigest(), gcode3mf_sha256=hashlib.sha256(gz.read_bytes()).hexdigest())
(pw / "proof.json").write_text(json.dumps(res, indent=1) + "\n")
