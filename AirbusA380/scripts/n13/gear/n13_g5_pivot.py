#!/usr/bin/env python3
"""N13 g5: set up OUT/pivot for the N12 srcp pivot gates (read-only code of record, amend5 C5.6): N12 e1 parts.json entries
(bboxes from OUT/parts.json, fork -> leg-lower), deposits G1A + C1 from OUT/deposits.pkl (fork layers renamed), config with
round = OUT/pivot. usage: n13_g5_pivot.py OUT [SRC_DEPOSITS]  (SRC_DEPOSITS: a different run's deposits.pkl, for controls)"""
import json, pickle, sys
from pathlib import Path
OUT = Path(sys.argv[1]).resolve()
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT / "deposits.pkl"
PV = OUT / "pivot"; PV.mkdir(exist_ok=True)
REF = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13/gear/g4/run2/pivot")
tmpl = json.loads((REF / "parts.json").read_text())
mine = {(q["plate"], q["name"]): q for q in json.loads((OUT / "parts.json").read_text())["parts"]}
for q in tmpl["parts"]:
    k = (q["plate"], q["name"].replace("-leg-lower", "-fork"))
    q["bbox"] = mine[k]["bbox"]
(PV / "parts.json").write_text(json.dumps(tmpl, indent=1))
D = pickle.loads(SRC.read_bytes())
dep = {}
for pl in ("G1A", "C1"):
    d = dict(D[pl])
    d["layers"] = {k.replace("-fork", "-leg-lower"): v for k, v in D[pl]["layers"].items()}
    if "mass" in d and isinstance(d["mass"], dict):
        d["mass"] = {k.replace("-fork", "-leg-lower"): v for k, v in d["mass"].items()}
    dep[pl] = d
pickle.dump(dep, open(PV / "deposits.pkl", "wb"))
cfg = json.loads((REF / "config.json").read_text()); cfg["round"] = str(PV)
(PV / "config.json").write_text(json.dumps(cfg, indent=1))
print("pivot ready", PV)
