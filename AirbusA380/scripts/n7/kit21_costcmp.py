"""N7 kit-21 K-RESLICE cost rule only (N6 c3_kit rule: time and grams within 0.2 %, same colour changes) for every plate of an
editable project vs its Bambu CLI re-slice, plus a negative control (carried plate 1 vs re-sliced plate 2 must FAIL).
usage: kit21_costcmp.py PROJECT.3mf RESLICED.3mf LABEL"""
import sys
sys.path[:0] = ["/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/src/scripts"]
from c3_kit import plate_costs

proj, res, label = sys.argv[1:4]
ra, rb = plate_costs(proj)[0], plate_costs(res)[0]
rule = lambda a, b: abs(a["seconds"] - b["seconds"]) <= .002 * a["seconds"] and abs(a["grams"] - b["grams"]) <= .002 * a["grams"] \
    and a["transitions"] == b["transitions"]
ok = len(ra) == len(rb)
print(f"{label}: project {len(ra)} plates, re-slice {len(rb)} plates")
for k, (a, b) in enumerate(zip(ra, rb), 1):
    p = rule(a, b)
    ok &= p
    print(f"K-RESLICE {label} plate {k} cost: carried {a['time']} {a['grams']:.2f} g {a['transitions']} ch | re-slice {b['time']} "
          f"{b['grams']:.2f} g {b['transitions']} ch (d {b['seconds'] - a['seconds']:+.0f} s, {b['grams'] - a['grams']:+.2f} g) -> "
          f"{'PASS' if p else 'FAIL'} (cost rule only)")
c = rule(ra[0], rb[1])
print(f"NEGATIVE CONTROL {'OK' if not c else 'FAILED'} K-RESLICE {label} cost: carried plate 1 vs re-sliced plate 2 -> {'PASS' if c else 'FAIL'}")
ok &= not c
print(f"K-RESLICE {label} cost", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
