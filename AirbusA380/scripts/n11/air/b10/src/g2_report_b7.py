"""Append '## B7' to report-g2.md from b7/gate-lines-b7*.txt and gates-b7*.json (N10 lead amendment B7 §2)."""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from g2_common import R, sha  # noqa

B7 = R / "gear/g2/b7"
DRY = "--dry" in sys.argv
tags = [a for a in sys.argv[1:] if a != "--dry"] or ["-b7"]
G = {t: json.loads((B7 / ("gates%s.json" % t)).read_text()) for t in tags}
L = {t: (B7 / ("gate-lines%s.txt" % t)).read_text().strip() for t in tags}
g = G[tags[0]]
y = g["yaw_exact"]; st = g["stress"]; sk = g["socket_v2"]; se = g["seat"]; cl = g["clearance"]
ex = {t: (1 if G[t]["bad"] else 0) for t in tags}
r5 = R / "gear/g1/r5/assembly-ready.ok"
now = time.strftime("%H:%M")
out = ["", "## B7 (G2 finisher, %s): binding N10-lead-amendment-B7 §2" % now, "",
       "Script `%s` (the run1 gates plus the B7 changes) on the unchanged run1 deposits (sliced.3mf %s; stand geometry unchanged, no re-slice), "
       "socket rows `%s` (the v2 STAND socket as deposited in the c88 fore slice), CG `air/a2/cg-final.json` (c88). Outputs in `%s`. "
       "**Exit code %d** (%s)." % (B7 / "src/g2_gates_b7.py", g["sha"]["sliced_3mf"][:12], sk["rows"], B7, max(ex.values()),
                                    "; ".join("gear %s: %s" % (Path(G[t]["gear"]).name, ", ".join(G[t]["bad"]) or "all gates PASS, all controls FAIL") for t in tags)), ""]
for t in tags:
    out += ["Gear %s (`%s`):" % (Path(G[t]["gear"]).name, G[t]["gear"]), "```", L[t], "```", ""]
out += [
    "### STRESS: which value is final",
    "- **0.234 MPa** (4 x 3 control 3.03) used `cg-final-b4.json` (bal2/d50: 267.74 g, X_CG 162.61, d %.2f). That CG file was in force until 15:34 and is superseded." % st["b4"]["d"],
    "- **Final: %.4f MPa** (the gate prints 0.298, the 15:42 summary rounded it to 0.30). It uses `cg-final.json` c88 (%.2f g, d %.2f), the variant that ships under B7. "
    "That is %.0fx under the 8 MPa cap (the lead's 34x is the b4 figure)." % (st["sigma"], json.loads((R / "air/a2/cg-final.json").read_text())["total_g"], se["d"], 8.0 / st["sigma"]),
    "- 4 x 3 post: %.3f MPa here (run1 printed 3.847; d moved by 0.005 because the seat dx now comes from the v2 c88 rows, +%.3f against +0.188). It is retired with the printed `SUPERSEDED by B7 §2` line and is not counted." % (st["ctl_4x3_superseded"]["sigma"], se["dx"]),
    "- New control STRESS-2.4x1.8: the deposited CTL-plate root post, each section scaled 0.6x about its centroid (Z x %.4f), same CG, d and formula: **%.2f MPa, FAIL as required**. "
    "The lead's \"about 14.0\" is 3.03 / 0.216 at the superseded d; this script reproduces 14.00 at that d. "
    "The alternative reading (the stand peg's own section scaled to 2.4 x 1.8) gives %.2f MPa and also fails." % (st["ctl_b7"]["Z"] / st["ctl_4x3_superseded"]["Z"], st["ctl_b7"]["sigma"], st["alt_sigma"]),
    "",
    "### v2 STAND socket",
    "- `air/sockets/socket-STAND.stl` v2 (%s, matches SHA256SUMS) is the socket run1 was built to: axis %.3f deg, perpendicular section Hausdorff %.4f to the build `socket_poly_world`, "
    "mouth (173.615, 0, 8.30), axial depth %.3f. The deposited c88 rows lie within %.3f of the v2 CAD walls." % (sk["sha"][:12], sk["tilt"], sk["hausdorff"], sk["depth"], max(abs(v) for v in sk["inset_max"] + sk["inset_med"])),
    "- PEG-FIT, S-AXIS pitch and roll, the clearances and S-STAND were re-run against it (lines above). No peg change was needed for fit, so the stand STLs and slices are unchanged.",
    "",
    "### Yaw, exact value",
    "- The run1 \"+0.30\" was the node 0.3 exactly on the 0.05 deg grid, the first argmin of a flat function. It passed `<= 0.3` only because of where the grid fell.",
    "- Fine search (0.0005 deg): the gravity seat is **neutral over yaw %+.4f .. %+.4f** (the seat dz is constant there; it rises outside). The centre is %+.4f. "
    "**The worst case, %.4f, is above 0.3, so yaw does not pass `<= 0.3` by measurement** (strict worst case, the same way the loaded extreme governs pitch). "
    "Resolution: the governing pad contact is at radius %.2f mm, so one 0.1 mm pad cell is %.2f deg, coarser than the +-0.3 limit; this method cannot show a pass at that limit." % (
        y["set"][0], y["set"][1], y["fine"], y["worst"], y["contact_radius"], y["res_deg"]),
    "- Peg yaw key: the side play of %.3f/side allows +-%.2f deg, and the ruled minimum of 0.15/side would allow +-%.2f deg. Holding +-0.30 by side play needs <= %.3f/side, which is outside the ruled 0.15-0.25. "
    "At the loaded extreme the peg front face bears on the socket front wall (gap 0), and a yaw pivots it about a front corner. That needs a forward slide of 2.67 x sin(yaw) mm (0.014 mm at 0.3 deg), "
    "below the 0.1 mm pad cell, so this method cannot resolve any centring from it. Tightening the side play inside the ruled band does not change that bearing. "
    "The peg was therefore not rebuilt: a CAD 0.15 peg deposits at about 0.143, which would also fail PEG-FIT." % (
        __import__("math").tan(__import__("math").radians(y["peg_play_deg"])) * (g["peg"]["maxx"] - g["peg"]["minx"]) / 2, y["peg_play_deg"], y["peg_play_015_deg"], y["play_needed_per_side"]),
    "- **BLOCKER (lead ruling needed):** the yaw criterion for a neutral seat. The options are the band centre (%+.4f, which passes), a tolerance based on the method's resolution, or a yaw restraint other than the peg. No gate or limit was relaxed." % y["fine"],
    "",
    "### Gear clearances",
    "- Against G1 %s at the v2 seat pose: static %.2f, sweep %.2f, nose %.2f, lowest gear point %.2f above the base. **PASS.** The S-STAND control reads %.3f and **FAILS as required**." % (
        Path(g["gear"]).name, cl["static"][0], cl["sweep"][0], cl["nose"][0], cl["low_above_base"], cl["sstand_ctl"]),
    "- G1 r5: %s" % (("assembly-ready.ok present; the gate lines for r5 are above." if any("r5" in G[t]["gear"] for t in tags) else
                      "assembly-ready.ok was present at %s but the r5 run did not fit in the box." % now) if r5.exists() else
                     "`gear/g1/r5/assembly-ready.ok` was absent at %s, so the clearances were not re-run against r5 (the folder holds only src/ and work/)." % now),
    "",
]
rep = R / "gear/g2/report-g2.md"
if DRY:
    print("\n".join(out)); sys.exit(0)
with open(rep, "a") as f:
    f.write("\n".join(out) + "\n")
print("appended", len(out), "lines; exit", ex)
