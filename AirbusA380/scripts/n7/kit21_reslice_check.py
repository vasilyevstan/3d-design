"""N7 kit-21 gate K-RESLICE: a Bambu CLI re-slice of an editable project (`--slice 0 --export-3mf`) gives the same print as the
G-code the project carries, plate by plate (N6 c3_kit rule: same cost within 0.2 %, same colour changes, order-insensitive
deposits via c3_kit.compare_deposits with the tower shift expected from the settings; bytes are not required).
usage: kit17_reslice_check.py PROJECT.3mf RESLICED.3mf LABEL [--plates A:B,...] (default: every plate k:k)"""
import sys, zipfile
from pathlib import Path
sys.path[:0] = ["/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/src/scripts"]
from c3_kit import compare_deposits, deposit_layers, plate_gcode, tower_xy, plate_costs

proj, res, label = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
ra, rb = plate_costs(proj)[0], plate_costs(res)[0]
PM = [tuple(int(v) for v in x.split(":")) for x in sys.argv[sys.argv.index("--plates") + 1].split(",")] if "--plates" in sys.argv else [(k, k) for k in range(1, len(ra) + 1)]
ok = "--plates" in sys.argv or len(ra) == len(rb)
print(f"{label}: project {len(ra)} plates, re-slice {len(rb)} plates, compared {PM}")
D = {}
for k, kb in PM:
    a, b = ra[k-1], rb[kb-1]
    cost = abs(a["seconds"] - b["seconds"]) <= .002 * a["seconds"] and abs(a["grams"] - b["grams"]) <= .002 * a["grams"] \
        and a["transitions"] == b["transitions"]
    da, db = deposit_layers(plate_gcode(proj, k)), deposit_layers(plate_gcode(res, kb))
    D[k] = (da, db)
    towered = any(q.feature == "Prime tower" for _, s in da for q in s)
    exp = (tower_xy(res, kb) - tower_xy(proj, k)).round(4).tolist()
    g = compare_deposits(da, db, align=True, tower_expected=exp if towered else None)
    p = cost and g["pass_"]
    ok &= p
    print(f"GATE K-RESLICE {label} plate {k}->{kb}: {'PASS' if p else 'FAIL'} carried {a['time']} {a['grams']:.2f} g {a['transitions']} ch | "
          f"re-slice {b['time']} {b['grams']:.2f} g {b['transitions']} ch | deposits pass={g['pass_']} failed layers "
          f"{g.get('failed_layers')} max symdiff {g.get('max_symdiff_mm2', 0):.5f} mm2")
ks = sorted(D)
if len(D) >= 2:
    g = compare_deposits(D[ks[0]][0], D[ks[1]][1], align=True)
    print(f"NEGATIVE CONTROL {'OK' if not g['pass_'] else 'FAILED'} K-RESLICE {label}: carried plate {ks[0]} vs re-sliced plate {ks[1]} -> {'FAIL' if not g['pass_'] else 'PASS'}")
    ok &= not g["pass_"]
k = ks[0]
da, db = D[k]
towered = any(q.feature == "Prime tower" for _, s in da for q in s)
if towered:
    exp = (tower_xy(res, dict(PM)[k]) - tower_xy(proj, k)).round(4)
    g = compare_deposits(da, db, align=True, tower_expected=(exp + [5.0, 0.0]).tolist())
    print(f"NEGATIVE CONTROL {'OK' if not g['pass_'] else 'FAILED'} K-RESLICE {label}: plate {k} with the tower expected 5 mm off -> {'FAIL' if not g['pass_'] else 'PASS'}")
    ok &= not g["pass_"]
print(f"K-RESLICE {label}", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
