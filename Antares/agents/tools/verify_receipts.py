"""Check a reviewer's RECEIPTS line against the packet key.

usage: python3 verify_receipts.py <packet_key.json>   (reads the RECEIPTS line from stdin: "file=code, file=code, ...")
Prints missing files, wrong codes and unknown files, then OK or FAIL. The key stays with the orchestrator.
"""
import json
import re
import sys

key = json.load(open(sys.argv[1]))
want = {name.rsplit(".", 1)[0]: v["code"] for name, v in key.items()}
text = sys.stdin.read()
got = {}
for m in re.finditer(r"([A-Za-z0-9_]+?)(?:\.png)?\s*[=:]\s*`?([A-Z0-9]{4})`?", text):
    got[m.group(1)] = m.group(2)

def resolve(claimed):   # reviewers may give a short name (pair_1, real_a, open_all): accept a unique prefix
    if claimed in want:
        return claimed
    hits = [n for n in want if n.startswith(claimed + "_")]
    return hits[0] if len(hits) == 1 else None


full, unknown = {}, []
for claimed, code in got.items():
    n = resolve(claimed)
    if n is None:
        unknown.append(claimed)
    else:
        full[n] = code
got = full
missing = [n for n in want if n not in got]
wrong = [(n, got[n], want[n]) for n in want if n in got and got[n] != want[n]]
print(f"packet files {len(want)}, receipts read {len(got)}")
print("missing:", missing or "none")
print("wrong:", [f"{n} said {g} want {w}" for n, g, w in wrong] or "none")
print("unknown:", unknown or "none")
print("OK" if not (missing or wrong) else "FAIL")
sys.exit(0 if not (missing or wrong) else 1)
