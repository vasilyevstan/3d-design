import math, sys
SRC = "/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/data/n11/ASSEMBLY-gear.md"
OUT = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/publish/conductor/ASSEMBLY-gear.md"
t = open(SRC).read()
P = 9.859
seat = dict(WR=17.70, WL=17.71, BR=11.97, BL=12.00)
base = dict(WR=8.5, WL=8.5, BR=17.0, BL=17.0)
row = {k: (seat[k] - P, base[k] * math.sin(math.radians(seat[k] - P))) for k in seat}

R = [
("# A380 1:200 gear: assembly and use (N11, gear d9)", "# A380 1:200 gear: assembly and use (N12, gear e1)"),
("These are the owner steps for the gear **as shipped**: kit `kit-b18` (sha `a60e8fa5…`), with gear d9 and stand s3c (pitch 14.88°). The airframe is the kit-b18 airframe, unchanged from the published blend.",
 "These are the owner steps for the gear **as shipped**: kit `kit-n12` (sha `e62fb58e…`), with gear e1 and stand s4a (pitch 9.86°). The airframe plates are byte-identical to kit-b18.\n"
 "- **N12 changes only the bogie stop pads and the stand.** Gear e1 is gear d9 with the r8 stop pads (the B14 pad stock removed), so the bogies hang **front-low** on the 10° stand. G1W is byte-identical to N11; G1A, P0 and the C1 coupons are re-sliced with the new pads. Every other step and number is the N11 (d9) one; the data paths below (`data/…`) are the N11 gear data in `data/n11/gear/`, and the N12 gate lines are in `data/n12/gear/`."),
("**Plate totals** (kit-b18 counts, from `data/n11-gear-totals.json`):", "**Plate totals** (kit-n12 counts):"),
("- G1A: 1.147 h, 12.13 g, 18 changes.", "- G1A: 1.142 h, 12.11 g, 18 changes."),
("- P0: 0.899 h, 10.37 g, 18 changes.", "- P0: 0.897 h, 10.36 g, 18 changes."),
("- C1: 0.376 h, 1.79 g, 0 changes (not costed).", "- C1: 0.373 h, 1.78 g, 0 changes (not costed)."),
("     - The sliced seat is 3.58° (WR) and 3.73° (BR); it is 4.0° in CAD, and the band is 3.0–5.0°.\n     - That is about **0.5 mm** lower at the WR front axle (8.50 between axles) and **1.1 mm** at the BR front axle (17.00 front to rear).",
 "     - The sliced seat is 17.70° (WR) and 11.97° (BR); it is 16.88° / 11.90° in CAD, and the bands are 17.5–19.5° (wing) and 11.0–13.0° (body).\n     - That is about **%.1f mm** lower at the WR front axle (8.50 between axles) and **%.1f mm** at the BR front axle (17.00 front to rear)."
 % (8.5 * math.sin(math.radians(17.70)), 17.0 * math.sin(math.radians(11.97)))),
("   - Tilt the rod top **back**, towards the rear wheels, by about 15°.\n   - The rear wheels hang low by about 11°. The rear tyre bottom sits **1.67 mm** lower than the front on WR and **3.29 mm** lower on BR.",
 "   - Tilt the rod top **back**, towards the rear wheels, by about 10°.\n   - The front wheels stay low: by about 8° on WR and 2° on BR. The front tyre bottom sits **%.2f mm** lower than the rear on WR and **%.2f mm** lower on BR."
 % (row["WR"][1], row["BR"][1])),
("and the tail is clear of its stop: 3.46° (WR) and 3.73° (BR) off it in the stance solve, against ≥ 2.0° ruled.",
 "and the bogie is clear of its front-down stop by about its full stop angle (about 18° on WR, 12° on BR)."),
("   - The pivot sits 2.10 aft of the bogie's mid-wheelbase, as ruled. This offset makes the bogie hang rear-low on the stand.",
 "   - The pivot sits 2.10 aft of the bogie's mid-wheelbase, as ruled. This offset makes the bogie's front drop onto its stop, so it hangs front-low on the stand."),
("   - Tilt the leg top back 15°: the rear wheels go low.", "   - Tilt the leg top back 10°: the front wheels stay low."),
("- Lower the aircraft onto the stand peg. Stand **s3c** holds it at **14.88°** nose-up.",
 "- Lower the aircraft onto the stand peg. Stand **s4a** holds it at **9.86°** nose-up (9.86–9.97° over the seat and both centre-of-gravity estimates)."),
("- Heights above the stand's printed base top (s3c world gates): the belly at M sits **55.27 mm** up (band 54.5–56.5), and the lowest main tyre (`BL-bogie-A`) **41.46 mm** up.",
 "- Heights above the stand's printed base top (s4a world gates): the belly at M sits **55.27 mm** up (band 54.5–56.5), and the lowest main tyre over its whole swing (`BL-bogie-A`) **42.97 mm** up (≥ 40.5)."),
("- The four main bogies fall to their stops by themselves and hang **rear-wheels-low, about −11°** in the world frame.",
 "- The four main bogies fall to their stops by themselves and hang **front-wheels-low**: about **+8°** on the wing gears and **+2°** on the body gears in the world frame, as in the solved photographs of real A380s at lift-off."),
("θ_w = sliced stop seat − 14.88° pitch, gate band −12° to −9° (re-read on d9: unchanged from N10):",
 "θ_w = sliced stop seat − 9.859° pitch, gate bands +7.0° to +10.0° (wing) and +0.5° to +3.0° (body), G-BOGIE-DIR, read on the deposited parts and in the blend:"),
("| Bogie | θ_w on the stand | Rear-tyre drop | Stop seat (body, sliced) |", "| Bogie | θ_w on the stand | Front-tyre drop | Stop seat (body, sliced) |"),
("| WR | −11.30° | 1.666 | 3.58° |\n| WL | −11.28° | 1.663 | 3.60° |\n| BR | −11.15° | 3.287 | 3.73° |\n| BL | −11.24° | 3.314 | 3.64° |",
 "\n".join("| %s | +%.2f° | %.3f | %.2f° |" % (k, row[k][0], row[k][1], seat[k]) for k in ("WR", "WL", "BR", "BL"))),
("  - each bogie stays 3.46–3.73° off its stop (≥ 2.0 ruled).", "  - each bogie lies level, about 12–18° off its front-down stop."),
("1. **Rear-low against the photo.**\n   - On the stand the bogies hang at **−11.15° to −11.30°** (θ_w above) at 14.88° pitch.",
 "1. **Front-low, against the photographs (N12).**\n   - On the stand the bogies hang at **+7.84° / +7.85°** (wing) and **+2.11° / +2.14°** (body) (θ_w above) at 9.859° pitch.\n"
 "   - Camera-solved lift-off photographs: D-AIMA wing +11.8 / +10.8°, body +0.6 / −2.4°; A6-EOC wing +6.2 / +4.7°, body −1.3 / −2.4°. Not every real body bogie is front-low; the model's body bogies are kept nearly level.\n"
 "   - N10 and N11 hung them rear-low at −11.2° (the owner's B14 choice, made on photographs that turned out to be a rolling aircraft and a blurred frame). The rear-low alternative N12-RL is packed and available on request.\n"
 "   - On the table the bogies swing level.\n"
 "   - *(N11 text, superseded:)*"),
("- stand pitch 14.88° with the bogies rear-low at −11° (first ruling +10°; owner B14);",
 "- stand pitch 9.86° with the bogies front-low at +7.8° (wing) / +2.1° (body) (N12; N10/N11 shipped 14.88° rear-low by the owner's B14 choice);"),
("- stop seat sliced 3.58–3.73° against 4.00° in CAD (inside the 3.0–5.0 band);",
 "- stop seat sliced W 17.70 / 17.71°, B 11.97 / 12.00° against 16.88° / 11.90° in CAD (inside the 17.5–19.5 and 11.0–13.0 bands);"),
("The shipped gear plates are kit-b18 plates 5, 6, 8 and 9 (`data/n11-gear-totals.json` re-hashes every one from its source 3MF):",
 "The shipped gear plates are kit-n12 plates 5, 6, 8 and 9 (KIT-PLATES re-hashes every one from its source 3MF, `data/n12/gear/`):"),
("| kit-b18 | `n11/air/a3/kit-b18.gcode.3mf` | `a60e8fa5…` |", "| kit-n12 | `n12/conductor-pack/kit-n12.gcode.3mf` | `e62fb58e…` |"),
("| d9 prod 3MF (G1W, G1A, C1) | `n11/gear/d9/prod/sliced.3mf` | `060455a7…` |", "| e1 prod 3MF (G1W, G1A, C1) | `n12/gear/e1/prod/sliced.3mf` | `80272513…` |"),
("| P5 G1W (`plate_1.gcode`) | d9 prod | `a6b8766a…` |", "| P5 G1W (`plate_1.gcode`) | e1 prod (= d9 bytes) | `a6b8766a…` |"),
("| P6 G1A (`plate_2.gcode`) | d9 prod | `db943c6e…` |", "| P6 G1A (`plate_2.gcode`) | e1 prod | `a422e370…` |"),
("| P8 C1 (`plate_3.gcode`) | d9 prod | `44a9b87e…` |", "| P8 C1 (`plate_3.gcode`) | e1 prod | `34a4aae2…` |"),
("| P9 P0 3MF | `n11/gear/p0id/p0d9/sliced.3mf` | `6b9c4fad…` |", "| P9 P0 3MF | `n12/gear/p0/p0n12/sliced.3mf` | `d432e9c8…` |"),
("| P9 P0 (`plate_1.gcode`) | p0d9 | `d3ce202f…` |", "| P9 P0 (`plate_1.gcode`) | p0n12 | `bdb49cff…` |"),
("| P7 stand s3c (`plate_1.gcode`) | `n11/air/b10/s3c/sliced.3mf` | `58756169…` |", "| P7 stand s4a (`plate_1.gcode`) | `n12/air/s4/s4a/sliced.3mf` (`1ed67ef2…`) | `c9802683…` |"),
("The full shas are in `data/n11-gear-totals.json` and `data/p0id/p0d9.txt`.", "The full shas are in `data/n12/kit/kit-n12-totals.json` and `data/n12/gear/`."),
]
bad = []
for a, b in R:
    n = t.count(a)
    if n != 1:
        bad.append((n, a[:80]))
        continue
    t = t.replace(a, b)
if bad:
    for n, a in bad:
        print("MISS", n, a)
    sys.exit(1)
open(OUT, "w").write(t)
for k in ("WR", "WL", "BR", "BL"):
    print(k, "%.2f %.3f" % row[k])
print("OK", len(R), "replacements ->", OUT)
