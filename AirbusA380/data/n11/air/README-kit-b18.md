# MERIDIAN 380 N11 kit-b18: parts and disclosures

Kit `AirbusA380.gcode.3mf` sha256 a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73; 9 plates, 53.90 h, 675.78 g, 667 colour changes (caps 68 h / 920 g / 800).
The text below is the disclosure record verbatim from `stl/README.txt` (a3/stl-b18/README.txt). Gate evidence: `data/` (index: `data/n11-air-gate-lines.txt`). Rulings: `data/rulings/`.

```text
MERIDIAN 380 N11 printable parts, extracted byte-exact from the meshes inside the sliced plate projects packed in
kit-b18 (AirbusA380.gcode.3mf sha256 a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73). Plate frame (each STL sits where it sits on its plate). Suffix -N = AMS slot
(1 white #F3F1E9, 2 charcoal #383C42, 3 alloy #A9ADB2, 4 red #CF263B); one part per colour body, so print parts of one name
together as a multi-colour object. parts.tsv maps every file to its kit plate and that plate's G-code sha256.
Not included (not printable parts): fore-plate modifiers and blockers (Blocker-*, NSOCK-solid-collar, NCG ballast inset).
P0-* = pre-print fit proof plate; C1-CTL-* = calibration coupons (cost:false).
N11 changes vs N10: Fuselage-aft-1 and Fuselage-aft-tail-4 (P1A: T3 hinge groove, T1 upper rudder hinge, T7, M5 starboard APU intake), Stabilizer-L-3 and Stabilizer-R-3 (P2 graft B: T5 elevator hinge, T6 split lines), P0 bogies (p0d9), Stand-1 (s3c), gear G1W/G1A/C1 (d9). Unchanged files keep their N10 bytes (header 'N10'); changed files carry an 'N11' header.

N11 tail disclosures (C05-WSKIN-11 final): shipped T1 (upper rudder hinge, law A, Z>=92.09), T3, T7, M5 stbd on P1A; T5 elevator hinge + T6 split lines (graft B, Fix B: T5 ends |Y| 48.3, T6-71.5 withdrawn) on P2. Withdrawn: T2 (G-VIS 1.788 groove-only; critic: scratch), T4 (G-VIS), M5-port. INSIDE-P v3 (skin vs N10 +0.02 and own CAD 0.08). evvis v3 = INFO only (K-OUT2' broken). G-REROUTE with WSKIN-10 R1-loc and WSKIN-11 R3 scope (removed volume within D_item+0.10 of item faces; T3oT1 e0 excludes 192, max 1.018 vs D 1.517). K-MISS re-sized to 0.80 (0.40 below R3 resolution); missing wall assigned to G-WALL (K-RUN/K-BOTH/K-GAP/K-RUN-RIM). K-MISS-RIM-80 hole runs 0.80 away from the T3 cut from a rim sample 0.10-0.45 out (a centred 0.80 cannot fit the layer crossing). K-RIM-M5 +0.05: FAIL as required (+0.0922). G-P0-ID FAIL -> P0 rebuilt as gear p0d9. Carried: GW_MIDFIX, 2c near-vacuous (50/1065) and K-MERGE margin 0.087 [SUPERSEDED by WSKIN-11a shipped-scope counts: P2 0/689 -> 2c/K-MERGE N/A; P1A 6/247 -> K-MERGE FAIL OK, margin 0.079], GPOS_FIXB, K-SPREAD 168/200.

== Challenger-final (C05/C11/C01) disclosure addendum, C05-WSKIN-11a (no geometry or slice change; kit-b18 sha a60e8fa5 unchanged) ==
Withdrawn items, G-VIS six-camera changed projected area (mm2; cameras tail / tail-stbd / rear / plan / stand-side / side; gate >= 2.0 at the best camera):
  T2 with notch (run9 variant, t1/vis/gvis-items.txt) ........ 3.024 / 2.995 / 1.390 / 0.000 / 0.645 / 0.776  (passed G-VIS; withdrawn: notch reader/blemish chain, WSKIN-6/7)
  T2 groove-only (C1/BnoT1 variant, r-T2w4n, re-read today) .. 1.788 / 1.743 / 0.834 / 0.000 / 0.161 / 0.537  FAIL (best 1.788); critic: reads as a scratch -> withdrawn
  T2 w4 notch variant (r-T2w4, re-read today, for completeness) 2.315 / 2.300 / 1.321 / 0.000 / 0.806 / 1.194
  T4 (gvis-items.txt) ........................................ 0.012 / 0.024 / 0.834 / 1.783 / 0.000 / 1.492  FAIL (best plan 1.783) -> withdrawn
  M5-port as first built (item M5 rows, gvis-items.txt) ....... 1.966 / 2.472 / 3.197 / 4.208 / 0.000 / 0.000  (port read at tail-ams 1.966 < 2.0)
  M5-port fallback 3.0x1.6 (M5-fb1) .......................... 2.409 / 2.472 / 3.267 / 4.636 / 0.000 / 0.000  -> M5 port withdrawn later; M5 starboard ships
  Note: today's re-read of the T2 with-notch renders gives identical pixel counts (511/506/20/0/8/13) but a different perspective depth basis
  (3.791 mm2 at tail); the table keeps the originally gated depth-205.1 figures for T2/T4/M5 and today's figures for the two w4 variants.
T6: the T6 43.5 NOTCH was withdrawn (the engraved 43.5 split line is retained and ships); separately the T6 71.5 LINE is withdrawn (not in graft B).
T1 (upper rudder hinge, law A) ships; Z 116.533 is the cropped G-POS sample maximum (G-POS z_end); nominal station end Z 117.491.
G-WALL on the SHIPPED scope (WSKIN-11a, g_wall.py now parses --t5end/--drop; logs t1/ws/gw/P2-w4B-ship*.log, P1A-T3oT1-ship*.log; GW_MIDFIX=1, any-role caches):
  P2 graft B (T5 ends |Y| 48.333 per w4/B-P2/P2.3mf.graft.json, T6-71.5 dropped): PASS, 313 layers/side, 2c excluded intervals 689, with N10 any-role stock 0
    -> on P2, 2c and K-MERGE are N/A (not waived); missing wall is gated by clauses 1/2a/2b'. Controls FAIL in domain: K-RUN 0.503 (bed z 2.00, X 329.83-330.18),
    K-BOTH 0.302 (z 2.00), K-GAP 0.419 (z 36.92, X 343.90-344.30, inside T5 scope |Y| 47.8); N10-as-candidate PASS.
    The old K-MERGE (X 359.35-359.75, z 58.28, |Y|~69.2) and old K-GAP (z 58.52, X 354.48-354.88) lie outboard of the shipped T5 end: out-of-scope witnesses only.
  P1A T3oT1: PASS, T1 219 / T3 7 / M5 20 layers; 2c excluded intervals 247, with N10 any-role stock 6 (T1, z 101.24-101.84, 3-4 samples within 0.13 of the
    interval start at X ~360.9-361.3; the challenger's count read 0/247). In-scope stock exists -> K-MERGE planted there (z 101.24, every role deleted X 360.905-361.305):
    2c 1.022 > 0.943 -> FAIL OK (margin 0.079) while unplanted 2c passes (0 fails). K-RUN 0.395 (T1 z 88.76), K-BOTH 0.319, K-GAP 0.455, K-RUN-RIM 0.399 all FAIL OK; N10-as-cand PASS.
K-MISS-RIM-80 fired at e2 (bed z 39.92, body [317.683, -1.674, 56.011], run 0.500), not e0.
Splice: subclauses not independently certified on b18 (evidence carried: aft 11 layers max XOR 0.0069; stab L clearance 0.265, stab R 0.253).
Gear deviations: G2 taper is symmetric (not aft-only); float32 tolerance in the G2 comparison; M2 four aft discs absent (0.03 vs 0.25).
P0: gear p0d9 plate, inner plate G-code sha d3ce202f63b2..., 0.899 h, 10.37 g, 18 colour changes.
Mass convention: 675.78 g = plate accounting (sum of plate totals); 675.76 g = packed per-slot sum (challenger); time 53.90 h vs 53.8989 h (194,036 s).
G-LIFT (C01): exact endpoint t = clear + 2.0 = 14.1428 now included (b10/s3c/glift5/glift5-d9.log): PEG non-rib 284 steps min 0.180 PASS; RIBS PASS; OTHER 4 poses x 3 swings x 284 steps incl. t 14.1428: exact min 0.456, conservative 0.351 >= 0.30 PASS (unchanged from 14.10); L1 FAIL OK; L2/K-BUMP rerun in the same log.
```

## G-LIFT controls (C01, at publish 22:30)

- glift5 (exact endpoint t 14.1428, `data/glift/glift5-d9.log`): G-LIFT v3 PASS (peg min 0.180, other conservative 0.351); CONTROL G-LIFT-L1 FAIL OK (-0.868); CONTROL G-LIFT-L2 FAIL OK (conservative 0.200).
- **L2/K-BUMP re-run at exact endpoint pending:** the glift5 K-BUMP line had not been logged at publish (pid 35488 left running).
- K-BUMP control evidence on unchanged inputs (glift4, `data/glift/glift4-d9.log`, accepted by the challenger): CONTROL G-LIFT-K-BUMP conservative 0.197 -> FAIL -> NEGATIVE CONTROL OK. The glift4 L2 line is 0.200 FAIL OK.
