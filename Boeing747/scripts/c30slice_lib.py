"""C30 slicing helpers shared by proof_c30.py and slice.py: installed P2S presets, binary STL writer, assemble -> name ->
(optional layer profile) -> slice with the Bambu Studio CLI, TMPDIR kept off the internal disk, exited-PID bamboo_model
folders removed after every CLI run (Z0)."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "Margaret/scripts"
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PROFILES = Path("/Applications/BambuStudio.app/Contents/Resources/profiles/BBL")
TMP = Path(os.environ.get("TMPDIR") or __import__("tempfile").gettempdir())   # C31b: no scratch default
DT = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
TIMEOUT = 900
PROCESS_NAME = "0.12mm High Quality @BBL P2S"
COLORS = ["F3F1E9", "267156", "A6ACB0", "243542"]          # C29 AMS slots (unchanged)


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


def write_presets(work, process_over, colors=COLORS):
    machine = preset("machine", "Bambu Lab P2S 0.4 nozzle")
    machine["printer_settings_id"] = machine["name"]
    process = preset("process", PROCESS_NAME)
    process.update(print_settings_id=process["name"], curr_bed_type="Textured PEI Plate", wall_generator="arachne",
                   wall_loops="3", sparse_infill_density="15%", enable_support="0", brim_type="no_brim")
    process.update(process_over)
    (work / "machine.json").write_text(json.dumps(machine, indent=1))
    (work / "process.json").write_text(json.dumps(process, indent=1))
    fl = []
    for i, col in enumerate(colors, 1):
        f = preset("filament", "Bambu PLA Basic @BBL P2S")
        f.update(filament_colour=["#" + col], default_filament_colour=["#" + col], filament_settings_id=[f["name"]])
        (work / f"f{i}.json").write_text(json.dumps(f, indent=1))
        fl.append(f"f{i}.json")
    return ";".join(fl)


def write_stl(path, v, f=None):
    """v: (n,3) vertices + f (m,3) faces, or v: (m,3,3) triangles."""
    tri = np.asarray(v, np.float32)[np.asarray(f)] if f is not None else np.asarray(v, np.float32)
    a = np.zeros(len(tri), DT)
    a["v"] = tri
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    a["n"] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    with open(path, "wb") as fh:
        fh.write(bytes(80) + len(a).to_bytes(4, "little"))
        a.tofile(fh)
    return path


def read_stl(path):
    with open(path, "rb") as fh:
        fh.seek(84)
        return np.fromfile(fh, DT)


def clean_tmp(pid):
    for r in (TMP / "bamboo_model",):
        if not r.exists():
            continue
        for p in r.glob(f"*/[0-9]*#{pid}#[0-9]*"):
            if p.is_dir() and not p.is_symlink() and re.fullmatch(rf"[\d_-]+#{pid}#\d+", p.name):
                shutil.rmtree(p, ignore_errors=True)


def run(work, name, cmd):
    env = os.environ.copy()
    env.update(TMPDIR=str(TMP) + "/", TMP=str(TMP), TEMP=str(TMP))
    TMP.mkdir(parents=True, exist_ok=True)
    lg = work / (name + ".log")
    with lg.open("w") as fh:
        p = subprocess.Popen(cmd, cwd=work, stdout=fh, stderr=subprocess.STDOUT, env=env)
        try:
            code = p.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            p.kill(); p.wait(); code = "timeout"
    if cmd[0] == BS:
        clean_tmp(p.pid)
    if code:
        raise RuntimeError(f"{name} exited {code}:\n" + lg.read_text(errors="replace")[-3500:])


def build_project(work, plates, spec, process_over, project, layer_profiles=None, ranges=None, colors=COLORS):
    """plates: [{plate_name, objects:[{path, filaments, assemble_index, subtype?}]}]; spec: patch3mf objects.json.
    layer_profiles: {object_id: [(z, h), ...]}; ranges: {object_id: [(z0, z1, {opt: val})]}."""
    work.mkdir(parents=True, exist_ok=True)
    fl = write_presets(work, process_over, colors)
    (work / "plates.json").write_text(json.dumps(dict(plates=plates), indent=1))
    (work / "objects.json").write_text(json.dumps(spec, indent=1))
    run(work, "assemble", [BS, "--load-settings", "machine.json;process.json", "--load-filaments", fl,
                           "--load-assemble-list", "plates.json", "--arrange", "0", "--orient", "0",
                           "--export-3mf", str(work / "assembled.3mf")])
    run(work, "name", [sys.executable, str(TOOLS / "patch3mf.py"), "assembled.3mf", "named.3mf", "objects.json"])
    named = work / "named.3mf"
    # C30 kit G5: a modifier part assembled with filaments=[1] carries extruder 1 and REPAINTS the colour volumes it overlaps
    # (Evergreen / Blue slabs inside the J1 sleeve became Porcelain islands with their own perimeters floating on sparse infill).
    # Modifiers get extruder 0 (= keep the volume's own filament); settings-only.
    tmpm = work / "named_mod0.3mf"
    with zipfile.ZipFile(named) as zi, zipfile.ZipFile(tmpm, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            data = zi.read(it.filename)
            if it.filename == "Metadata/model_settings.config":
                txt, nmod = re.subn(r'(<part id="\d+" subtype="modifier_part">(?:\n\s*<metadata key="(?!extruder")[^"]+" value="[^"]*"/>)*'
                                    r'\n\s*<metadata key="extruder" value=")\d+("/>)', r"\g<1>0\g<2>", data.decode())
                data = txt.encode()
                (work / "modifier_extruder0.txt").write_text(f"{nmod} modifier parts set to extruder 0\n")
            zo.writestr(it, data)
    tmpm.replace(named)
    if layer_profiles or ranges:
        tmp = work / "named_prof.3mf"
        with zipfile.ZipFile(named) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
            for it in zi.infolist():
                zo.writestr(it, zi.read(it.filename))
            if layer_profiles:
                zo.writestr("Metadata/layer_heights_profile.txt", "".join(
                    f"object_id={oid}|" + ";".join("%f" % v for zh in prof for v in zh) + "\n"
                    for oid, prof in layer_profiles.items()))
            if ranges:
                xml = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n'
                for oid, rr in ranges.items():
                    xml += ' <object id="%d">\n' % oid
                    for z0, z1, opts in rr:
                        xml += f'  <range min_z="{z0:.4f}" max_z="{z1:.4f}">\n' + "".join(
                            f'   <option opt_key="{k}">{v}</option>\n' for k, v in opts.items()) + "  </range>\n"
                    xml += " </object>\n"
                zo.writestr("Metadata/layer_config_ranges.xml", xml + "</objects>\n")
        tmp.replace(named)
    run(work, "slice", [BS, "--slice", "0", "--export-3mf", str(project), str(named)])
    with zipfile.ZipFile(project) as z:
        assert z.testzip() is None
        paths = sorted(s for s in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", s))
        assert len(paths) == len(plates), paths
        for p in paths + ["Metadata/slice_info.config", "Metadata/model_settings.config"]:
            z.extract(p, work)
    return paths


M620_LOAD = re.compile(r"(?m)^\s*M620 S([0-3])A")


def colour_changes(g):
    """FINAL-J J-7 canonical colour-change count: lines matching ^\s*M620 S([0-3])A strictly between
    "; MACHINE_START_GCODE_END" and the end G-code ("; MACHINE_END_GCODE_START"), each counted only when its slot differs from
    the loaded slot; the loaded slot starts as the LAST start-G-code load.  Returns (changes, raw_m620 whole file, unloads)."""
    s = g.find("; MACHINE_START_GCODE_END")
    if s < 0:
        raise ValueError("no '; MACHINE_START_GCODE_END' marker")
    e = g.find("; MACHINE_END_GCODE_START", s)
    e = len(g) if e < 0 else e
    start = M620_LOAD.findall(g[:s])
    cur, n = (int(start[-1]) if start else None), 0
    for m in M620_LOAD.finditer(g, s, e):
        k = int(m.group(1))
        n += k != cur
        cur = k
    return n, len(M620_LOAD.findall(g)), len(re.findall(r"(?m)^\s*M620 S65535", g))


def header(g):
    head = g.split("; HEADER_BLOCK_END")[0]
    sec = sum(int(a) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[b]
              for a, b in re.findall(r"(\d+)([dhms])", re.search(r"total estimated time: ([^\n;]+)", head)[1]))
    grams = [float(v) for v in re.search(r"total filament weight \[g\] *: *([\d.,]+)", head)[1].split(",")]
    tools = re.findall(r"(?m)^T([0-3])\s*$", g)
    changes, raw_m620, unload = colour_changes(g)        # J-7 canonical (the old T-sequence count is INFO t_seq_changes)
    return dict(seconds=sec, hms=f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}", grams=round(sum(grams), 2),
                slots=grams, changes=changes, raw_m620=raw_m620, unload=unload,
                t_seq_changes=sum(a != b for a, b in zip(tools, tools[1:])),
                layers=int(re.search(r"total layer number: (\d+)", head)[1]),
                max_z=float(re.search(r"max_z_height: ([\d.]+)", head)[1]),
                sha256=hashlib.sha256(g.encode()).hexdigest())


def plate_costs(project):
    out = {}
    with zipfile.ZipFile(project) as z:
        for p in sorted(s for s in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", s)):
            k = int(re.search(r"plate_(\d+)", p)[1])
            out[k] = header(z.read(p).decode())
    return out


def hms(sec):
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"
