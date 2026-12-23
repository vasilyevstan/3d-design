"""u11b: create R/u11b/kit21 from the kit-20 tooling (R/u10/kit20/scripts), renamed kit21_*, P4 source = R/u11b/p4/sliced.3mf.
B0 text fixed per A12 s2.4 / A13 s2: P4 cited as the reopened u11b/p4 SHA; P6 = run5 50516a36 with the run5-vs-N6 peg proof."""
from pathlib import Path
import re, shutil
R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1")
SRC, DST = R/"u10/kit20/scripts", R/"u11b/kit21/scripts"
DST.mkdir(parents=True, exist_ok=True)
SUBS = [("u10/kit20", "u11b/kit21"), ("kit20", "kit21"), ("kit-20", "kit-21"), ("K20", "K21"),
        ('R/"n7/r1/u10/p4/sliced.3mf"', 'R/"n7/r1/u11b/p4/sliced.3mf"'), ("n7/r1/u10/p4", "n7/r1/u11b/p4"),
        ('N7/"r1/u9/p4/sliced.3mf"', 'N7/"r1/u11b/p4/sliced.3mf"'),
        ("N7 u10 final u10/p4", "N7 u11b final u11b/p4"), ("u9/p4", "u11b/p4"), ("N7 u9 final", "N7 u11b final"),
        ("u9 final", "u11b final")]
for f in sorted(SRC.glob("*.py")):
    s = f.read_text()
    for a, b in SUBS:
        s = s.replace(a, b)
    if f.name == "kit20_check.py":
        s = s.replace("P6 = run5 50516a36: {", "P6 = run5 50516a36 (peg proof = the A4/A5 run5-vs-N6 evidence on the same byte pair, not 'equal to N6 P6'): {")
        s = s.replace("P6 = run5 sha 50516a36.", "P6 = run5 sha 50516a36 (peg proof: A4/A5 run5-vs-N6 evidence on the same byte pair).")
    (DST/f.name.replace("kit20", "kit21")).write_text(s)
left = [(p.name, i+1, l) for p in DST.glob("*.py") for i, l in enumerate(p.read_text().splitlines()) if re.search(r"kit20|u10/p4|u9/p4|K20", l)]
print("written", sorted(p.name for p in DST.glob("*.py")))
print("leftover refs", left)
