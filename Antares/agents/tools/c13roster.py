"""c13 roster check: objects that differ between two c13hash JSONs must lie in the write sets.
  python3 c13roster.py <base.json> <new.json> [allowed-set: none|n1|n2|n1n2]"""
import json, sys
N1 = ["Front lower bumper", "Front spoiler lip", "Front intake slot", "L fog lamp", "R fog lamp", "L fog lamp frame", "R fog lamp frame"]
N2 = [f"{s} {n}" for s in "LR" for n in ("indicator", "indicator top landing", "lamp surround", "lamp chin", "wing front top")]
A = json.load(open(sys.argv[1]))["hashes"]; B = json.load(open(sys.argv[2]))["hashes"]
mode = sys.argv[3] if len(sys.argv) > 3 else "none"
allow = set((N1 if "n1" in mode else []) + (N2 if "n2" in mode else []))
ch = sorted(n for n in set(A) | set(B) if A.get(n) != B.get(n))
bad = [n for n in ch if n not in allow]
print("ROSTER changed %d: %s" % (len(ch), ch))
print("ROSTER outside the %s write set: %s" % (mode, bad))
print("ROSTERRESULT %s %s" % (mode, "PASS" if not bad else "FAIL"))
