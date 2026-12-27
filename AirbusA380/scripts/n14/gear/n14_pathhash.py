#!/usr/bin/env python3
"""per-object extrusion-path hash: for each part in parts.json, the ordered extruding moves (layer Z, X, Y, E to 1e-3; G2/G3 incl. I/J)
whose start and end lie in the part's print bbox +-0.8 (same window as read_round), sha256. usage: n14_pathhash.py RUN_A RUN_B"""
import hashlib, json, re, sys, zipfile
from pathlib import Path
import numpy as np


def hashes(run):
    run = Path(run)
    P = json.loads((run / "parts.json").read_text())["parts"]
    names = [pl["plate_name"] for pl in json.loads((run / "plates.json").read_text())["plates"]]
    out = {}
    with zipfile.ZipFile(run / "sliced.3mf") as f:
        for i, plate in enumerate(names, 1):
            raw = f.read("Metadata/plate_%d.gcode" % i).decode(errors="ignore")
            boxes = {q["name"]: (np.array(q["bbox"][0][:2]) - 0.8, np.array(q["bbox"][1][:2]) + 0.8) for q in P if q["plate"] == plate}
            H = {k: hashlib.sha256() for k in boxes}; N = {k: 0 for k in boxes}
            z = 0.0; xy = np.zeros(2)
            for l in raw.splitlines():
                if l.startswith("; Z_HEIGHT:"):
                    z = float(l.split(":")[1]); continue
                if not l.startswith(("G1 ", "G2 ", "G3 ")):
                    continue
                c = l.split(";")[0]
                v = dict(re.findall(r"([XYEIJ])([-\d.]+)", c))
                n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
                if "E" in v and float(v["E"]) > 0:
                    for k, (lo, hi) in boxes.items():
                        if np.all(xy >= lo) and np.all(xy <= hi) and np.all(n >= lo) and np.all(n <= hi):
                            H[k].update(("%.3f %s\n" % (z, c.strip())).encode()); N[k] += 1
                xy = n
            for k in boxes:
                out[(plate, k)] = (H[k].hexdigest(), N[k])
    return out


if __name__ == "__main__":
    a, b = hashes(sys.argv[1]), hashes(sys.argv[2])
    for k in sorted(set(a) | set(b)):
        ha, hb = a.get(k), b.get(k)
        st = "IDENTICAL" if ha and hb and ha[0] == hb[0] else ("NEW" if not ha else ("GONE" if not hb else "DIFFERS"))
        print("PATHHASH %s %-16s %-9s A %s (%s) B %s (%s)" % (k[0], k[1], st, ha[0][:12] if ha else "-", ha[1] if ha else 0,
                                                             hb[0][:12] if hb else "-", hb[1] if hb else 0))
