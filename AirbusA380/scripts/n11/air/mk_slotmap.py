import json, csv, sys
B = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012"
O = B + "/n11/publish/air"
T = json.load(open(B + "/n11/air/a3/kit-b18-totals.json"))
rows = list(csv.DictReader(open(O + "/stl/parts.tsv"), delimiter="\t"))
objs = {}
for r in rows:
    objs.setdefault(r["plate"], set()).add(r["file"].rsplit("-", 1)[0])
BT = chr(96)
L = ["# MERIDIAN 380 N11 — AMS slot and plate map (kit-b18, sha256 %s)" % T["out_sha256"], "", "## AMS slots", "",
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
      "Mass convention: %.2f g is plate accounting (sum of plate totals); the packed per-slot sum reads 675.76 g (rounding; see README-kit-b18.md)." % tg,
      "Changed vs N10 (kit-b15G): P1A (T3oT1 tail details), P2 (graft B stabiliser hinge/split lines), G1W/G1A/C1 (gear d9), STAND (s3c), P0 (p0d9). P1F and P3 are byte-identical.",
      "Part suffix -N in stl/ = AMS slot N. The stand prints in white only; P2 in alloy only (0 changes)."]
open(O + "/SLOT-PLATE-MAP.md", "w").write("\n".join(L) + "\n")
print("\n".join(L[15:]))
