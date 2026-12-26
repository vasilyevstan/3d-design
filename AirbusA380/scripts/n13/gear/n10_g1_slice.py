#!/usr/bin/env python3
"""N10 G1: slice the gear plates (Bambu CLI, P2S profile of n6/t1) and read the deposits per plate, part and tool.
usage: n10_g1_slice.py ROUND_DIR [--plates G1W,G1A,C1] [--noslice]"""
import argparse
import hashlib
import os
import json
import math
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import LineString

HERE = Path(__file__).resolve().parent
RR = HERE.parents[1] / "n10" / "gear"          # n13: copied from n10/gear/g1/r9/e/srcp
sys.path.insert(0, str(RR / "src"))
import n10_g0_screen as S                   # noqa: E402
from l2_probe import arc                    # noqa: E402

PROFILE = Path(os.environ.get("G1_PROFILE", "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/gear/e1/prod"))   # n13: the N12 e1 profile copies


def fix_extruders(out):
    """The CLI assemble drops "filaments" for single-part objects (object extruder stays 1, so an alloy-only part
    prints white). Set each single-part object's extruder to its plates.json filament; check multi-part objects."""
    want = {}
    for pl in json.loads((out / "plates.json").read_text())["plates"]:
        for o in pl["objects"]:
            want[Path(o["path"]).name] = o["filaments"][0]
    src = out / "assembled.3mf"
    with zipfile.ZipFile(src) as z:
        items = [(i, z.read(i.filename)) for i in z.infolist()]
    log, fixed = [], 0
    for k, (info, data) in enumerate(items):
        if info.filename != "Metadata/model_settings.config":
            continue
        txt = data.decode()

        def obj(m):
            nonlocal fixed
            body = m.group(0)
            parts = re.findall(r"<part .*?</part>", body, re.S)
            fil = []
            for p in parts:
                sf = re.search(r'key="source_file" value="([^"]+)"', p).group(1)
                pe = re.search(r'key="extruder" value="(\d+)"', p)
                fil.append((sf, want[Path(sf).name], int(pe.group(1)) if pe else None))
            if len(parts) == 1:
                w = fil[0][1]
                if fil[0][2] not in (None, w):
                    raise RuntimeError("part %s extruder %s, wanted %d" % (fil[0][0], fil[0][2], w))
                head = body.split("<part ", 1)[0]
                if 'key="extruder"' in head:
                    head2 = re.sub(r'(<metadata key="extruder" value=")\d+("/>)', r"\g<1>%d\g<2>" % w, head, count=1)
                else:
                    head2 = re.sub(r'(<metadata key="name" value="[^"]*"/>)',
                                   r'\g<1>\n    <metadata key="extruder" value="%d"/>' % w, head, count=1)
                body = head2 + body[len(head):]
                fixed += 1
                log.append("object %s: single part %s -> object extruder %d" % (m.group(1), fil[0][0], w))
            else:
                for sf, w, pe in fil:
                    if pe != w:
                        raise RuntimeError("part %s extruder %s, wanted %d" % (sf, pe, w))
            return body
        txt = re.sub(r'<object id="(\d+)">.*?</object>', obj, txt, flags=re.S)
        items[k] = (info, txt.encode())
    tmp = out / "assembled.fix.3mf"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in items:
            z.writestr(info, data)
    tmp.replace(src)
    (out / "extruder-fix.log").write_text("\n".join(log) + "\nfixed %d\n" % fixed)
    print("  extruder fix: %d single-part objects" % fixed, flush=True)


def slice_round(out, tag="sliced"):
    for n in ("machine.json", "process.json", "f1.json", "f2.json", "f3.json"):
        shutil.copy(PROFILE / n, out / n)
    pids = []
    t0 = time.time()
    for label, cmd in [
        ("assemble", ["--load-settings", "machine.json;process.json", "--load-filaments", "f1.json;f2.json;f3.json",
                      "--load-assemble-list", "plates.json", "--arrange", "0", "--orient", "0",
                      "--export-3mf", str(out / "assembled.3mf")]),
        ("slice", ["--slice", "0", "--export-3mf", str(out / f"{tag}.3mf"), str(out / "assembled.3mf")])]:
        if label == "slice":
            fix_extruders(out)
        with open(out / f"{label}.log", "wb") as lf:
            pr = subprocess.Popen([S.BS, *cmd], cwd=out, stdout=lf, stderr=subprocess.STDOUT)
            pids.append(pr.pid)
            rc = pr.wait()
        print("  %s rc %d (%.0fs)" % (label, rc, time.time() - t0), flush=True)
        if rc:
            raise RuntimeError(f"{label} rc {rc}: " + (out / f"{label}.log").read_text(errors="replace")[-1500:])
    (out / "slicer_pids.json").write_text(json.dumps(pids))
    S.clean_tmp(pids, out)
    return pids


def plate_stats(raw):
    txt = raw.decode(errors="replace")
    st = {}
    for k, pat in (("time", r"; (?:model printing time|total estimated time): ([^;\n]+)"),
                   ("grams", r"; total filament weight \[g\] : ([^\n]+)"),
                   ("filament_used_g", r"; filament used \[g\] = ([^\n]+)"),
                   ("changes", r"; (?:total filament change|filament change times)\s*[:=]\s*(\d+)")):
        mm = re.search(pat, txt)
        st[k] = mm.group(1).strip() if mm else None
    st["tool_changes_counted"] = len(re.findall(r"^M620 S\d+A", txt, flags=re.M))
    return st


def read_plate(raw, boxes):
    """deposited capsule layers + volume/moment per part and per tool (0-based) for one plate's G-code"""
    caps, mass = {}, {}
    z = h = w = 0.0; E = 0.0; rel = True; xy = np.zeros(2); role = ""; tool = 0
    for line in raw.decode().splitlines():
        if line.startswith("; Z_HEIGHT:"): z = float(line.split(":")[1]); continue
        if line.startswith("; LAYER_HEIGHT:"): h = float(line.split(":")[1]); continue
        if line.startswith("; LINE_WIDTH:"): w = float(line.split(":")[1]); continue
        if line.startswith("; FEATURE:"): role = line.split(":", 1)[1].strip().lower(); continue
        mt = re.match(r"^\s*T(\d+)\s*$", line)      # the start G-code selects the first tool on an indented line
        if mt and int(mt.group(1)) < 16:
            tool = int(mt.group(1)); continue
        line = line.split(";", 1)[0].strip()
        if not line: continue
        cmd = line.split()[0]
        if cmd in ("M82", "M83"): rel = cmd == "M83"; continue
        if cmd not in ("G0", "G1", "G2", "G3", "G92"): continue
        vals = {k: float(v) for k, v in re.findall(r"([XYIJE])\s*(-?\d*\.?\d+)", line)}
        if cmd == "G92":
            if "E" in vals: E = vals["E"]
            continue
        end = np.array([vals.get(k, xy[i]) for i, k in enumerate("XY")])
        e = vals.get("E", 0.) if rel else vals.get("E", E) - E
        if "E" in vals and not rel: E = vals["E"]
        if e > 0 and w > 0 and z > 0 and role and not any(k in role for k in ("prime", "skirt", "brim", "support", "wipe")):
            if cmd in ("G2", "G3") and ("I" in vals or "J" in vals):
                path = arc(xy, end, vals, 1 if cmd == "G3" else -1)
            else:
                path = np.array([xy, end])
            sl = np.linalg.norm(np.diff(path, axis=0), axis=1)
            if sl.sum() <= 1e-6:
                xy = end
                continue
            mid = ((path[:-1] + path[1:]) / 2 * sl[:, None]).sum(0) / sl.sum()
            for n, (lo, hi) in boxes.items():
                if np.all(mid >= lo) and np.all(mid <= hi):
                    caps.setdefault(n, {}).setdefault((round(z, 3), round(h, 3)), []).append(
                        sh.buffer(LineString(path), w / 2, quad_segs=16))
                    v = e * S.FIL_AREA
                    mm = mass.setdefault(n, {}).setdefault(tool, [0.0, np.zeros(3)])
                    mm[0] += v
                    mm[1] += v * np.array([mid[0], mid[1], z - h / 2])
                    break
        xy = end
    layers = {n: {k: sh.union_all(v) for k, v in sorted(d.items())} for n, d in caps.items()}
    return layers, mass


def read_round(out, tag="sliced"):
    P = json.loads((out / "parts.json").read_text())["parts"]
    names = [pl["plate_name"] for pl in json.loads((out / "plates.json").read_text())["plates"]]
    res = {}
    with zipfile.ZipFile(out / f"{tag}.3mf") as f:
        for i, plate in enumerate(names, 1):
            raw = f.read(f"Metadata/plate_{i}.gcode")
            boxes = {r["name"]: (np.array(r["bbox"][0][:2]) - 0.8, np.array(r["bbox"][1][:2]) + 0.8)
                     for r in P if r["plate"] == plate}
            layers, mass = read_plate(raw, boxes)
            res[plate] = dict(sha=hashlib.sha256(raw).hexdigest(), stats=plate_stats(raw), layers=layers, mass=mass)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    had = subprocess.run(["defaults", "read", "com.bambulab.bambu-studio", "ApplePersistenceIgnoreState"],
                         capture_output=True).returncode == 0
    subprocess.run(["defaults", "write", "com.bambulab.bambu-studio", "ApplePersistenceIgnoreState", "-bool", "YES"])
    try:
        slice_round(out)
    finally:
        if not had:
            subprocess.run(["defaults", "delete", "com.bambulab.bambu-studio", "ApplePersistenceIgnoreState"])
        print("pref restored (had=%s)" % had)
    with zipfile.ZipFile(out / "sliced.3mf") as f:
        for nm in sorted(n for n in f.namelist() if n.endswith(".gcode")):
            raw = f.read(nm)
            print(nm, plate_stats(raw), hashlib.sha256(raw).hexdigest()[:16])
