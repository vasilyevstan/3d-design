"""N7 views (u11b copy of n7_views_u11_marker.py, itself the u10 checker plus p4 rows; code unchanged): check a units-final.ok marker against the files before they are used.
usage: python3 n7_views_u11_marker.py MARKER [UNITS_DIR]
Two marker formats: u9 ('UNITS <dir>', '<rel> sha256 <hex>') and u10 ('units_dir <dir>', 'seats_json <file>',
'sha256 <hex> <name>' with <name> a parts npz, units.json or seats.json). Every hash is re-computed. Prints the seats.json the
marker names ('seats_json' line, else the first token ending in seats*.json; relative paths resolve against R = the marker's
grandparent). Exit 1 on a missing file, a mismatch, no hash rows or no seats.json."""
import hashlib
import re
import sys
from pathlib import Path

mk = Path(sys.argv[1]).resolve()
txt = mk.read_text()
R = mk.parent.parent
m = re.search(r"^(?:UNITS|units_dir)\s+(\S+)", txt, re.M)
UD = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(m.group(1)) if m else None
sm = re.search(r"^seats_json\s+(\S+)", txt, re.M)
seats = None
if sm:
    seats = Path(sm.group(1))
else:
    for tok in re.findall(r"(\S*seats[\w.-]*\.json)", txt):
        tok = tok.strip("(),:;'\"")
        seats = Path(tok) if tok.startswith("/") else R/tok
        break
rows = [(rel, h) for rel, h in re.findall(r"^(\S+)\s+sha256\s+([0-9a-f]{64})", txt, re.M)]
rows += [(p, h) for p, h in re.findall(r"^\w+\s+(/\S+)\s+sha256\s+([0-9a-f]{64})", txt, re.M)]  # u11: 'p4 <abs path> sha256 <hex>'
for h, name in re.findall(r"^sha256\s+([0-9a-f]{64})\s+(\S+)\s*$", txt, re.M):
    if name == "seats.json" and seats is not None:
        rows.append((str(seats), h))
    elif (UD/"parts"/name).exists() or name.endswith(".npz"):
        rows.append(("parts/"+name, h))
    else:
        rows.append((name, h))
bad = []
for rel, h in rows:
    p = Path(rel) if rel.startswith("/") else UD/rel
    got = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
    if got != h:
        bad.append((rel, h[:12], got[:12] if got else "missing"))
print("MARKER %s: units %s, %d sha256 rows checked, %d bad %s" % (mk, UD, len(rows), len(bad), bad[:5]))
print("SEATS %s (exists %s)" % (seats, seats.exists() if seats else None))
sys.exit(0 if rows and not bad and seats and seats.exists() else 1)
