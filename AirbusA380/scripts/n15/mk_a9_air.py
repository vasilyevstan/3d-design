#!/usr/bin/env python3
"""Freeze the A9 Table B closed air list (A9.2 'Ruled air') by coordinates from the lay_a3 F12 findings
(gear/run5/diag_f12/f12-findings.json, the DISPUTE-11 Table B source):
  W cheek-to-tyre air  : WR/WL ENGRAVE, print z 3.02-3.98, every bound |v| in [1.82, 2.107] (F1 table: outer 1.82, air 0.23)
  N yoke-to-tyre air   : N ENGRAVE, print z 3.26-3.74, every bound |v| in [1.20, 1.49] (A3.5 yoke |Y| <= 1.20)
B has no cheek-to-tyre finding (B air 0.68 > 0.30), so none is listed. Nothing else is listed.
A finding is on the list only if it matches one entry: same unit and kind, |dz| <= 0.005, every bound within 0.03,
area within 5 % (the A9 parity-twin tolerances).
v2 (A9 R5 datum): the coordinates are frozen from the same lay_a3 STLs read with the A9 reader (f12_a9.audit9, residue
opened at r 0.005), because R5 applies before the per-component test. v1 froze the unopened findings; the opening trims
the 0.05 tapered tips, so v1 bounds no longer match the ruled reader (C-A9-BEFORE on lay_b: 164 unattributed = the
164 air items). Same selection rule, same source layout; CHECK AIR-V2 proves each v2 item lies inside exactly one v1
item (same unit, z; bounds inside; area <=) 1:1, and the count is unchanged.
usage: mk_a9_air.py  (writes scripts/n15/a9-air.json; v1 kept as a9-air.v1-unopened.json)"""
import json, hashlib
from pathlib import Path

B = Path(__file__).resolve().parents[2]
SRC = B / "gear/run5/diag_f12/f12-findings.json"
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import f12_a9 as A9  # noqa: E402
LAY = B / "gear/run5/lay_a3"
fj = {}
for unit in ("WR", "WL", "N"):
    ms, zs, S = A9.load(LAY, unit)
    fd, _ = A9.audit9(S, zs)
    fj[unit] = dict(eng=[dict(z=x["z"], area=x["area"], long=x["long"], bounds=x["bounds"]) for x in fd["eng"]])
v1 = json.loads((Path(__file__).resolve().parent / "a9-air.v1-unopened.json").read_text())["items"]
items = []
for unit in ("WR", "WL"):
    for x in fj[unit]["eng"]:
        b = x["bounds"]
        if 3.02 - 1e-6 <= x["z"] <= 3.98 + 1e-6 and min(abs(b[1]), abs(b[3])) >= 1.82 - 1e-6 and max(abs(b[1]), abs(b[3])) <= 2.107 + 1e-6 and b[1] * b[3] > 0:
            items.append(dict(unit=unit, kind="eng", cls="W cheek-to-tyre air", **x))
for x in fj["N"]["eng"]:
    b = x["bounds"]
    if 3.26 - 1e-6 <= x["z"] <= 3.74 + 1e-6 and min(abs(b[1]), abs(b[3])) >= 1.20 - 1e-6 and max(abs(b[1]), abs(b[3])) <= 1.49 + 1e-6 and b[1] * b[3] > 0:
        items.append(dict(unit="N", kind="eng", cls="N yoke-to-tyre air", **x))
for i in items:
    for k in ("z", "area", "long"): i[k] = float(i[k])
    i["bounds"] = [float(b) for b in i["bounds"]]
pair, bad = [], []
for i in items:
    c = [j for j, v in enumerate(v1) if v["unit"] == i["unit"] and abs(v["z"] - i["z"]) <= 1e-6 and v["bounds"][0] - 1e-6 <= i["bounds"][0]
         and v["bounds"][1] - 1e-6 <= i["bounds"][1] and i["bounds"][2] <= v["bounds"][2] + 1e-6 and i["bounds"][3] <= v["bounds"][3] + 1e-6
         and i["area"] <= v["area"] + 1e-6]
    if len(c) != 1: bad.append((i["unit"], i["z"], i["bounds"], len(c)))
    else: pair.append(c[0])
okp = not bad and len(set(pair)) == len(v1) == len(items)
dmax = max(max(abs(a - b) for a, b in zip(i["bounds"], v1[j]["bounds"])) for i, j in zip(items, pair)) if pair else 0
amax = max((v1[j]["area"] - i["area"]) / v1[j]["area"] for i, j in zip(items, pair)) if pair else 0
print("CHECK AIR-V2 %s: v2 (R5-opened) %d items, v1 (unopened) %d; 1:1 inside-pairs %d; max bound move %.3f, max area loss %.1f %%; unpaired %s" % (
    "PASS" if okp else "FAIL", len(items), len(v1), len(set(pair)), dmax, 100 * amax, bad[:4]))
out = dict(source="gear/run5/lay_a3/stl (f12_a9.audit9, R5-opened ENGRAVE)", source_v1=str(SRC.relative_to(B)), source_v1_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),
           ruling="N15-lead-final.md A9.2 Table B item 1 (closed list, coordinates frozen)",
           tol=dict(z=0.005, bound=0.03, area_rel=0.05), items=items)
p = Path(__file__).resolve().parent / "a9-air.json"
p.write_text(json.dumps(out, indent=1))
cnt = {}
for i in items: cnt[(i["unit"], i["cls"])] = cnt.get((i["unit"], i["cls"]), 0) + 1
print("a9-air.json: %d items %s sha256 %s" % (len(items), cnt, hashlib.sha256(p.read_bytes()).hexdigest()))
