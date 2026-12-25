import json, csv
B = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012"
O = B + "/n12/publish/conductor"
T = json.load(open(B + "/n12/conductor-pack/kit-n12-totals.json"))
rows = list(csv.DictReader(open(B + "/n12/gear/printset/kit-n12-e62fb58e/parts.tsv"), delimiter="\t"))
objs = {}
for r in rows:
    objs.setdefault(r["plate"], set()).add(r["file"].rsplit("-", 1)[0])
BT = chr(96)
L = ["# MERIDIAN 380 N12 — AMS slot and plate map (kit-n12, sha256 %s)" % T["out_sha256"], "", "## AMS slots", "",
     "| Slot | Colour |", "|---|---|", "| 1 | white #F3F1E9 |", "| 2 | charcoal #383C42 |", "| 3 | alloy #A9ADB2 |",
     "| 4 | red #CF263B (aft tail only) |", "", "## Plates", "",
     "| # | Plate | Objects | Time h | Grams | Colour changes | Plate G-code sha256 |", "|---|---|---|---|---|---|---|"]
th = tg = tc = 0
for p in T["plates"]:
    L.append("| %d | %s — %s | %s | %.2f | %.2f | %d | %s%s%s |" % (p["n"], p["slot"], p["title"], ", ".join(sorted(objs.get(p["slot"], []))),
             p["time_h"], p["grams"], p["changes"], BT, p["gcode_sha256"][:16], BT))
    if p["slot"] != "C1":
        th += p["time_h"]; tg += p["grams"]; tc += p["changes"]
L += ["", "Kit totals (C1 coupons excluded, cost:false): %.2f h / %.2f g / %d colour changes; caps 68 h / 920 g / 800." % (th, tg, tc),
      "Changed vs N11 (kit-b18): P3 (charcoal spinner-tip starters), G1A and P0 (front-low r8 stop pads), C1 (N12 coupons), STAND (s4a, 10 deg). "
      "P1F, P1A, P2 and G1W are byte-identical.",
      "Part suffix -N in stl/ = AMS slot N. The stand prints in white only; P2 in alloy only (0 changes). "
      "The P3 starters are part of the charcoal GP7270-<E>-2 files."]
open(O + "/SLOT-PLATE-MAP.md", "w").write("\n".join(L) + "\n")
print("\n".join(L[15:]))
