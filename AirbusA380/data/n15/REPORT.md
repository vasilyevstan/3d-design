# N15 REPORT — MERIDIAN 380 (A380, 1:200): swing gear, straight nose, spar mouths

Binding spec: `n15/rulings/N15-lead-final.md` (F1–F14, Amendments 1–20; Amendment 18 is final for P1F, stop rule 15;
Amendment 19 is the validation fix: V01 G1 stop lands, D01, D02; Amendment 20 with A20.8 is the A6 main-gear seat fix,
stop rule 16; A20.9 is the final accept). Build root: `n15/build/`.
The gate log is `n15/build/gates.log`, where every gate line is followed by its control lines.
Nothing was committed; the repo `AirbusA380/` was read only. Publish material is staged under `publish/`.

> The 747 C35 finish audit on `kit/c994` (LESSONS.md, "Digital support gates are not finish tests"; `n15/finish/`) was
> ruled as Amendments 13–18: a removable belly cradle, P1F = slice 1Rb, the PB-N15 proof coupon as plate 7, and
> photo gates before and after P1F.

> Validation (4 models) on kit `a8dc1db8` returned ACCEPT WITH FIXES; Amendment 19 ruled the V01 G1 stop-land trim, D01
> (publish with A10 NOT ACCEPTED plus an owner open-and-check step) and D02 (owner-camera refit). The delivered kit is now
> `kit/a19` with G1 = `gear/run7/lay_v01`; every other plate is byte-identical to `kit/a18` (§4b).

> The A6 seat read on lay_v01 FAILed on all four main sockets (the leg shoulders met the host 0.35–0.49 below the land).
> Amendment 20 relieves the main shoulders below the land (G1 only; P1F and P2 untouched); stop rule 16 and A20.8
> chose `gear/run8/lay_v02b` (v 0.15 / c 0.18, W tenon dy −0.059) with A6 DISCLOSED-FAIL. The delivered kit is now
> `kit/a20` with G1 = lay_v02b; every other plate is byte-identical to `kit/a19` (§4d).

## 1. Verdict

**VERDICT: ACCEPT** (lead, A20.9, 1 Jan 2027 ~21:55 EET), with the disclosures of A18.3, A19.7, A20.8.2 and A20.9.
It takes effect when the A20.9.4 items 1–3 read as stated: these docs, `gates.log` with 0 binding FAIL, and
`stage --final` with kit `33d74b7b…` and blend `6fa05f27…` unchanged (the conductor checks them). A10 stays NOT ACCEPTED
(D01), and every physical item stays NOT PASS until the owner prints.

- **A18.3** (P1F = 1Rb): the FAIL-as-written drift and support rows are disclosed; every binding 1Rb read passes (§4a).
- **A19.7** (V01): CLOSED-WITH-DISCLOSURE, with the residual side-on land profile and D02 DISCLOSED-FAIL (§4b). The
  seam-placement void wall that A19.7 disclosed as BR 0.395 on lay_v01 reads WL 0.399 (< 0.40) on lay_v02b (BR 0.403).
- **A20.8.2** (A6): DISCLOSED-FAIL. W seat height +0.0347 / +0.0348 (the layer grid); B contact only at the
  aft-inboard corner (fore and outboard 0); N PASS (§4d).
- **A20.9: F12 on lay_v02b is DISCLOSED-FAIL.** THIN 6 and ENGRAVE 4 are 10 items of 0.028–0.072 mm² (reader areas;
  the lead's sections read up to 0.077) and 0.10–0.14 wide. They are what the seat-relief cut leaves where it meets
  the leg's outer wall, 0.04–0.28 below the lands, under the skin.
  - No bead is deposited on them: the outer-wall road runs inboard and bridges the notches.
  - They have no effect on A6, whose reads come from the same G1 roads, or on appearance.
  - Unchanged: the gate, reader `f12_a9.py` `e7bd0389` and air list `a9-air.json` `177a7780`.
  - lay_v01 is rejected, and no build is made (stop rule 16).
  - Evidence: `gear/run8/a208/F12-A20-NOTE.md`; lead `rulings/a20/spot_a209_f12.log`.
- **A20-IDENT passes as ruled (A20.9.3)** through G-TRANSFER-A20 (1) 30/30 SHA-identical, (1a) 4/4 print/body pairs at
  0.0000 and G-SEAT-RELIEF (6) recipe identity. The deposited per-site comparison stays FAIL-AS-WRITTEN and is not binding:
  the per-unit verdicts equal lay_v01's, with 12 differing sites in the zones (0 in the A20 zones) and 7 outside, all
  re-slice noise within every threshold.
- A9-IDENT / A10-IDENT are FAIL-as-written as before (the relieved leg whites differ by design).
- Accepted builder deviations (A20.9.3): the stricter G-TRANSFER-A20 (2) bind (reader `e43ca155` with C-BIND-OMIT),
  and the `gate_n15_blend.py` message-format fix.
- `gates.log` now tags F12-THIN, F12-ENGRAVE, F12 and the A20-IDENT site diff `[FAIL AS WRITTEN (A20.9, disclosed)]`:
  0 binding FAIL.
- The A1–A20 rows in §3 record the measured state on lay_v02b. The 19:51 pre-A20 stage is parked in
  `publish/held-pre-A20/`, not for publish.

## 2. Kit and slice totals (Amendment 5: 6 G-code members; Amendments 13–18: PB-N15 as plate 7; Amendment 20: G1 = lay_v02b)

Kit `kit/a20/kit-n15.gcode.3mf`, SHA-256 `33d74b7b478b3ac6a39891870c95b5c1caa0e9dad4bb1e7986c596575fe09df0`
(staged as `AirbusA380.gcode.3mf`). It was built from kit/a19 with `scripts/n15/kit/pack_a20.sh` (`7e2cd989`; the A19
pack chain with G1 = `gear/run8/lay_v02b`). It supersedes `kit/a19` (`8646d0d4…`, G1 = lay_v01, whose main legs did not
seat), against which P1F, PB-N15, P1A, P2, P3 and STAND are byte-identical (BYTE-ID `kit/a20/byteid-a19.log`).
`kit/a19` superseded `kit/a18` (`a8dc1db8…`, G1 = lay_c), which superseded `kit/c994` (`0f59a6b4…`, P1F = c994
`a691d6bc…`, no plate 7), kept as the c994 alternative named in Amendment 18 stop rule 15; the A5 kit `kit/kit-n15.gcode.3mf`
(`5ba2efa8…`, G1 = lay_a3) stays the A9 alternative.

| Plate | Source | Time | g | Colour changes | Plate G-code SHA-256 |
|---|---|---|---|---|---|
| 1 P1F | slice 1Rb, `p1f/a17-slice/fore.gcode.3mf` (file `8b3f2e9664cf…`; F5 option 2 receiver, F8 option 2 pad, A15 belly cradle, A17.1 brim outer_and_inner) | 21:30:55 | 242.86 | 191 | `b186e416af92…` |
| 2 P1A | kit-n12 bytes | 9:44:00 | 150.68 | 188 | `39acff1c96c2…` (BYTE-ID ==) |
| 3 P2 | kit-n12 bytes | 8:48:28 | 106.55 | 0 | `bf56fa763c4a…` (BYTE-ID ==) |
| 4 P3 | kit-n12 bytes | 9:19:33 | 127.13 | 233 | `6f5341ca1eea…` (BYTE-ID ==) |
| 5 G1 | A20 re-slice, `gear/run8/lay_v02b/G1` (run_v02b = run_v01 + the A20 seat relief v 0.15 / c 0.18 and W tenon dy −0.059; 5 units + stock; 3MF `8cd07839…`); A19 G1 was lay_v01 2:33:01 / 29.28 / 55, `21d2571597a2…` | 2:33:06 | 29.28 | 55 | `10aee9978c88…` |
| 6 STAND | kit-n12 bytes | 1:29:12 | 21.35 | 0 | `c98026832589…` (BYTE-ID ==) |
| **Kit** | 6 members, 4 AMS slots | **53:25:14** | **677.85** | **667** | |
| 7 PB-N15 | proof coupon, slice PB-b `p1f/pb-b/slice/pb-b.gcode.3mf` (file `dfb16d611f40…`; K0 support off, K1/K2/F1 brim as 1Rb); outside the kit totals, print before P1F | 0:46:18 | 8.56 | 0 | `f231d5c02c72…` |

**Limits.**
- N15 maximum (Amendment 5): 54:34:31 / 680.37 g / 708.
- Owner caps: 68:00:00 / 920.00 g / 800 / 4 slots.
- Per plate (F13 / Amendments 1 and 13):
  - P1F ≤ 21:58:18 / 244.66 / 197;
  - G1 ≤ 3:15:00 / 32.00 / 90; A20.8.4(4): changes = 55, ≤ 29.29 g, ≤ 2:33:31 (F13-G1[A20]); core 53:25:09 ± 30 s
    (F13-CORE[A20]);
  - STAND ≤ 30.00 g;
  - PB-N15 ≤ 1:30:00 / 15.00 g / 0, outside the kit totals.

All pass: F13-P1F, F13-G1, F13-STAND, F13-PB-N15 and F13-KIT, with 15 controls NEGATIVE CONTROL OK, including
C-F13-PB-COSTED (PB counted inside the kit totals → 54:11:32 / 686.41 g, FAIL as required) (`kit/a20/budget-n15.log`);
F13-G1[A20] 2:33:06 / 29.28 / 55 and F13-CORE[A20] 53:25:14 / 677.85 / 667 pass with C-F13-A20-time / -grams /
-changes+1 / -changes-1 and C-F13-CORE-A20 OK (`kit/a20/f13-a20.log`).
All seven plates printed: 54:11:32 / 686.41 g (A19: 54:11:27 / 686.41 g).
K-MEMBERS (7 members), K-ROLES, K-PASSED and K-NOMODEL pass with 6 controls OK, including C-KIT-PB-OMITTED and
C-KIT-OLD-P1F (`kit/a20/kit-gates-n15.log`). K-PASSED ties P1F to the G-MOUTH 1Rb log (`padp-1Rb.out` writes
`8b3f2e9664cf` ==), G1 to `gear/run8/lay_v02b/paths-gear.log` (3MF `8cd07839` ==) and PB-N15 to `pbfin-K0.log` (plate
G-code `f231d5c02c72` ==). BYTE-ID passes for P1A, P2, P3 and STAND against kit-n12 (`kit/a20/byteid-n15.log`) and
against `kit/a19` for P1A, P2, P3, P1F, STAND and PB-N15 (`kit/a20/byteid-a19.log`), each with BYTE-ID-flip OK.
F12-SLOTS and F12-LIST on kit/a20 pass (`gear/run8/lay_v02b/f12-slots-a20.log`; C-F12-SLOTS-TOOL4, C-F12-SLOTS-KIT5,
C-F12-LIST-A19 OK).

**PJ-A15 (Amendment 5).** It is withdrawn and archived as "white rehearsal, not a proof". Two copies exist, neither packed:
- A5 copy `gear/run5/lay_a3/PJ-A15`: 3MF `69053a4afbcdd1ab…`, plate G-code `8e52fd348657229a…`; 0:50:11 / 4.13 g / 0;
- lay_c copy `gear/run6/lay_c/PJ-A15` (sliced with G1 once, A9 order 3 / A10): 3MF `73cacc54…`, plate G-code
  `ba805dbe…`; 0:50:08 / 4.14 g / 0 (`gear/run6/lay_c/budget-g1pj.log`);
- lay_v01 copy `gear/run7/lay_v01/PJ-A15` (A19, sliced with G1 once): 3MF `7a580723…`, plate G-code `aaf8a5ba…`;
  0:49:55 / 4.10 g / 0 (`gear/run7/lay_v01/budget-g1pj.log`);
- lay_v02b copy `gear/run8/lay_v02b/PJ-A15` (A20, sliced with G1 once): 3MF `815002b4…`, plate G-code `757fdc02…`;
  0:50:06 / 4.10 g / 0 (`gear/run8/lay_v02b/budget-g1pj.log`).
- K-ROLES proves no PJ plate and no archived PJ G-code in the kit, and C-KIT-PJ-INCLUDED is NEGATIVE CONTROL OK.

## 3. Acceptance → evidence map (A1–A13)

The gate and control lines are quoted in full in `gates.log` under the same A-number.

Counts per item (GATE / binding FAIL / controls OK / not OK) are in the gates.log EVIDENCE MAP at the end of the file.
Every control of a binding gate must read NEGATIVE CONTROL OK; the exceptions are listed as DISCLOSED BROKEN in §4a.

| A | Item | Verdict | Key readings (binding) | Evidence (under `n15/build/`) |
|---|---|---|---|---|
| A1 | F1 joint (binds on G1 only; A5) | PASS | On G1 = lay_v02b (run_v02b, A20; the whole deposited set rerun because G-G1-LOCAL[A20] FAILs, §4d), per hand WR / WL / BR / BL: G-EYE radial 0.267 / 0.267 / 0.239 / 0.239, wall net 0.511 / 0.511 / 0.503 / 0.502 (lay_v01 0.502 / 0.503 on B). G-STRAP 6 / 6 courses, b_net ≥ 1.268, σ ≤ 12.73 MPa. G-PIN, G-RETAIN 5/5, G-COMP 2 + 3. G-SWING min 0.383. G-STOCK min 0.234 (WR; lay_v01 0.238). G-FIRST 4 / 6 flats. G-STOP-AIR over-travel ≥ 0.233 at −4.00 body; G-STOP-AIR-P presence 24/24 on every main with C-STOP-TOP-DEL OK. G-CATCH 100 % caught or an A8.1 pocket (WL 1 run). G-SAG 0 failing. CAD twins all PASS. Every verdict equals lay_v01's (paths_gear 108 PASS + the same 4 G-IDENT FAIL). | `gear/run8/lay_v02b/paths-gear.log`, `gear/run8/run_v02b/gates_cad.log`, `gear/run8/lay_v02b/{catch-A20,stop-air-p,g-taxi}.log`, `gear/run8/v02b/g1-local-a20.log`, `gear/run8/land-v-dep.log`, `gear/run8/lay_v02b/controls-gear-plants-*.log` (18 OK), `gear/run8/lay_v02b/controls-gear-reslice.log` (35 OK) (lay_v01: `gear/run7/lay_v01/`) |
| A2 | F2 length and stand (G-STAND-SET) | PASS (G-STAND-SET 0 FAIL; D02 DISCLOSED-FAIL, §4b) | G-DROP 1.800 on all 5. G-CHROME W 3.524, B 3.697, N 4.000. G-DAYLIGHT +2.038 dep / +2.149 CAD. G-NACELLE 6.809. G-STAND-PROP belly 55.27, lowest tyre 40.60. Pitch 9.859–9.967. S-STAND static 4.510. G-LIFT peg 0.181, others 0.630 (dep). Tip 22.52°, flex 0.1405°, stress 0.863 MPa. G-STAND-SET on the unchanged stand with the N15 gear (run_c994 / lay_c, carried to lay_v01 by G-TRANSFER, §4b), dep / CAD: pitch 9.859–9.967 (9.70–10.25); belly 55.27 (54.50–56.50); lowest tyre 40.60 / 40.52 (≥ 40.50); S-STAND static 4.510 / 4.510 (BR-bogie-A at its 12.00 hang), swept 3.812 / 3.814 (≥ 0.50 / 0.15; N12 4.575 / 4.410); G-LIFT peg 0.181 / 0.181 (≥ 0.10), others exact 0.630 / 0.630, conservative 0.455 / 0.455 (≥ 0.30), G-LIFT-RIBS PASS; G-TAILSTRIKE +4.696 / +4.775 (≥ +2.00; N12 +2.377); tip 22.52° (≥ 18); flex 0.1405° (≤ 0.25); stress 0.863 MPa (≤ 8); stand 21.35 g slicer / 21.01 g deposited (cap 30.00 g, read in glift-{dep,cad} and F13; the world-{dep,cad} MASS lines print that reader's default 80 g cap, disclosed); S-PRINT lean 37.22 (≤ 40), overhang 44.52, S-PRINT-CAD 44.397° (0 faces steeper than 45). Controls NEGATIVE CONTROL OK on dep and CAD: S-STAND-INPUT-empty, S-FLEX-sectionx0.5, S-AXIS-N11-s3c, STRESS-neckx0.4, TIP-front-cut, S-HEIGHT-b9 / -M36, G-STAND-PROP(ab) c1 / c2 / c3 / F2-alt310 (tyre 39.32) / F2-hang040 (40.40), S-STAND-neck9.5, S-PRINT-55deg / -tab, S-PRINT-CAD-tab, G-LIFT-L1 / L2 / K-BUMP / K-NECK (−0.266), G-TAILSTRIKE-P14.88 and G-TAILSTRIKE-N11 (−5.468). The owner-camera refit D02 is DISCLOSED-FAIL (§4b); G-DAYLIGHT is read at the N14 camera as ruled. | `gear/run6/f2-gates.log`, `gear/run6/stand/{world-dep,world-cad,glift-dep,glift-cad,ts}/` |
| A3 | F3 stance | PASS | G-STANCE-CAD: 22 tyres, spread 0.0000, pitch 0.0000°, roll 0.0000°, W pin gaps 0.380. G-REACT: N 15.21 % / 12.12 %, B 42.40 % each. G-FOREAFT W 167.875, B 184.255. | `gear/run6/run_c994/assembly.log` |
| A4 | F4 stops | PASS | On run_v02b, G-TRANSFER-A20 (2) (bound inputs, C14): every F4 angle equals run_v01 within ±0.004°: G-HANG W 18.402 body (world 8.542), B 12.004 (world 2.144). G-TABLE-CLEAR over-travel −4.004, hang 17.246 / 10.965. G-RETURN lever min 2.094 (≥ 0.888). G-STOP-AIR [G1] PASS on all mains (W 0.233 / 0.243, B 0.235 / 0.234). | `gear/run8/run_v02b/gates_cad.log`, `gear/run8/a208/a20-cad.log`, `gear/run8/lay_v02b/paths-gear.log` (A19: `gear/run7/a19-cad.log`) |
| A5 | F5 nose | PASS | G-STATION 24.850, rake 0.007°. G-LOCAL-N 0 / 0. G-INTENT-N −1.29e−6 mm³. G-FILL-N 1.500. G-PWALL-N 9.900. G-INSERT-N intrusion 0.00000 mm², running air 0.100. G-ONE-BODY. G-FIRST N 2/2. G-TAXI 1.660 wide, depth 0.992. | `p1f/nose1-c994/nose-gates.log`, `gear/run6/lay_c/g-taxi.log` |
| A6 | F6 seats and tracks | **DISCLOSED-FAIL** (A20.8: W seat height, B seat contact); N PASS; G-TRACK PASS | G-TRACK W 62.280, B 26.320 (carried over by G-TRANSFER-A20). On the shipped G1 (lay_v02b / run_v02b, deposited; seat_mains 51a7c7ab on the bound seat JSON, C13): G-SOCKET-INSERT PASS ×5 (intrusion 0.00000, air 0.103 mains / 0.104 N); FIT PASS ×5 (0.104 on every side); LEAD PASS (tip 0.280 W / 0.300 B, lead 0.079 W / 0.111 B); KEY PASS (4.020 W / 4.413 B / 4.200 N). **G-SEAT-HEIGHT[dep]** (C11 swept = reader within 0.0000): WR +0.0347 / WL +0.0348 **FAIL** (limit ±0.025; the top printed course lies 0.035 under the land on the 0.12 grid, A20.8.2(1)); BR −0.0201 / BL −0.0202 PASS; N −0.0005 PASS. **G-SOCKET-SEAT-A20** (C12 contact rays): BR 0.1012 mm² (X+ 0.1012, Y− inboard 0.1012, X− 0, Y+ 0) and BL 0.0956 mm² (X+ 0.0956, Y+ inboard 0.0956) **FAIL** (fore X− 0: min vertical gap +0.0588; outboard 0, min gap 0.295); N PASS 3.6544 mm² (X− 1.9292, X+ 1.7132, Y− 1.9180, Y+ 1.7244, z_c 19.879); W report-only 0.0012 / 0.0016 mm². B patch map: contact at the aft-inboard corner only. Tenon lean bound 1.44° (atan(0.104 / 4.2) = 1.42°): pitch ≤ 0.017° both B leaning, roll ≤ 0.061° one leaning (0.42 mm wingtip), bogie fore-aft ≤ 0.30; no lean: pitch 0.0070°, roll 0.0001°. W pin gaps 0.345 / 0.415 (≥ 0.050). Stand gap ≥ 4.07; G-DAYLIGHT ≥ 1.99 (≥ 1.20). Controls NEGATIVE CONTROL OK: C-SEAT-V01[dep] ×4, C-LIP[dep] WR / BR, C-SEAT-XP-OFF, C-SPACER-A20, C-PAD-AIR, C-PAD-DEL-FORE, C-PAD-DEL-AFT, C-STALE-JSON, C-JSON-ROW, C-JSON-G1, the seat_mains +0.12 Y INSERT controls; CAD controls in §4d. | `gear/run8/a208/a20-dep.log`, `gear/run8/a208/seat/seat-mains.log`, `gear/run8/a208/patch/b-patch-map.{png,json,log}`, `gear/run8/a208/a20-cad.log` (the lay_v01 FAIL: `gear/run7/seat/`) |
| A7 | F7 colours, wheels, plates (A5 drops G-IDENT and the PJ budget) | PASS; G-IDENT FAIL disclosed (§4, §4d) | On lay_v02b: G-COLOUR[G1] 1.0000 per tool on every unit, slot-4 roads 0. G-RIM[G1] 22/22 (rim 2.890–2.891, dish 0.343, hub 1.070; N 2.727 / 1.036). G-SOURCE PASS + 2 controls (staged `gear/run8/publish-a20/stl`). G1 budget in §2. | `gear/run8/lay_v02b/paths-gear.log`, `gear/run8/lay_v02b/g-source.log`, `kit/a20/budget-n15.log` |
| A8 | F8 spar mouths (P1F = 1Rb) | PASS | On 1Rb (file `8b3f2e9664cf`): G-MOUTH crop non-exempt runs R 0 L 0, exempt bridges 0, new flags vs N12 0 (N12 13); roof ≥ 0.450 over R 1.0000 L 1.0000, largest through-hole 0.0000 mm². G-SPAR-CLEAR: support tower removed first R/L, pad swept 6.00 ±Y over 54 slab-sides collision 0.000000 mm², clear 0.129; residue (+0.050 rail stubs) model and support overlap 0.000000 mm²; running air 0.2460; fits tag 0.3269, E 0.3348, bead-prism 0.2460, roof Z 0.3000 (each ± 0.020). CONTROLS 9/9 NEGATIVE CONTROL OK (the 8 F8 controls plus C-support-exit-blocked). | `finish/a18/p1f/mouth/mouth-gates.log`, `finish/a18/p1f/mouth/padp-1Rb.out` |
| A9 | F9 near-bed (P1F = 1Rb; aircraft roads only, A18.2) | PASS | Scoped G-NEARBED[N15] (1) islands 0, (2) 0, (3) 0 at Z 0.32 and 0.44; N12 twin 0/0/0. G-BRIM-KEEL (a) perimeter cover 0.917, (b) band cover 0.768 (≥ 0.75), (c) edge gap 0.079 (≤ 0.15). The A18.2 sanity count (aircraft roads in the excluded set) is 0. Cradle tail 2.234 disclosed (§4a). | `finish/a18/f9-1Rb.log`, `finish/a18/paths-a380-nearbed-1Rb.log`, `finish/a18/c-f9-scope-{air,all}.log`, `finish/a17/brimkeel.log` |
| A10 | F10 projects | **NOT ACCEPTED** (§5; A19.5 D01: publish proceeds, disclosed) | G-OPEN-PARITY 7/7; G-OPEN 6/6 with P1F = 1Rb and G1 = lay_v02b (m4/run7; the other five member-identical to m4/run6). The isolated GUI witness is blocked because macOS UI scripting is disabled. README carries the D01 owner open-and-check step. | `m4/run7/editable.log` |
| A11 | F11 strut, docs, drift | PASS with disclosures (§4a) | G-WSTRUT WR/WL 2.100 × 2.100, collar 0.50 / 2.400 (A12 pinned envelope). Manifest and G-LINKS: see §11 and `publish/stage-n15-final.log`. N15 display blend `6fa05f27…` (run3, run_v02b legs): 9 gates PASS on the reopened file, 13 controls OK + C-DEFAULT-SCENE, G-BLEND-LEGW PASS with C-LEGW-V01 OK, G-BLEND-STAGE PASS (§4c, §4d). Frozen members BYTE-ID ==. P1F drift on 1Rb: G-DRIFT-SKIN 0.050 / 0.002 with only D-BRIM (38 / 43 rows, all covered). INT, G-SUP and D7 are disclosed FAIL-as-written (§4a). | `gear/run6/run_c994/gates_cad.log`, `gear/run6/run_c994/a12-check.log`, `finish/a18/d7/`, `finish/a18/dbrim/`, `kit/a18/byteid-n15.log`, `publish/stage-n15-final.log` |
| A12 | F12 and F13 | **F12 DISCLOSED-FAIL (A20.9, §1)**; F13 PASS | On lay_v02b / run_v02b (f12_a9.py e7bd0389, unchanged): F12-THIN FAIL 6 (WR / WL z 19.46 0.0519 mm²; BR and BL z 12.26 0.0341 and z 12.38 0.0715) and F12-ENGRAVE FAIL 4 (W z 19.46 0.0276; B z 12.14 0.0298), all inside the A20 seat-relief boxes (the slivers and grooves of the relief on the last courses below the land); the other 11 F12 gates PASS, 10 controls OK. A20.9: cut residue 0.10–0.14 wide where the relief meets the leg's outer wall, 0.04–0.28 below the lands, under the skin; no bead deposited (bead cover 0.00), no effect on A6 or appearance; lay_v01 rejected, no build. lay_v01 had 0 (all 14 PASS); lay_v02 (c 0.12) reads THIN 12 / ENGRAVE 20. G-WEB-R4 0.0319 / 0.099. F13 per plate and kit: §2. | `gear/run8/lay_v02b/f12-A20.log`, `gear/run8/a208/F12-A20-NOTE.md`, `gear/run8/a208/f12-v02.log`, `n15/rulings/a20/spot_a209_f12.log` (lead), `gear/run8/run_v02b/a9-cad.log`, `kit/a20/budget-n15.log` |
| A13 | Packed delivery | PASS | `kit/a20/kit-n15.gcode.3mf` `33d74b7b478b…`: K-MEMBERS 7 G-code members (6 kit + PB-N15 plate 7; G1 not split); K-ROLES plate-role inventory (no PJ-A15 plate or archived PJ-A15 G-code); K-PASSED member MD5 == md5(G-code) and G-code SHA-256 == the toolpath that passed (P1F ← `padp-1Rb.out`, G1 ← `gear/run8/lay_v02b/paths-gear.log`, PB-N15 ← `pbfin-K0.log`, P1A/P2/P3/STAND ← kit-n12 BYTE-ID); K-NOMODEL 0 objects / 0 meshes / 0 build items. BYTE-ID against kit/a19 for P1A, P2, P3, P1F, STAND, PB-N15. Controls C-KIT-PJ-INCLUDED, C-KIT-G1-OMITTED, C-KIT-OBJECT-INJECTED, C-KIT-OLD-P1F, C-KIT-FLIP-BYTE, C-KIT-PB-OMITTED and BYTE-ID-flip (×2): NEGATIVE CONTROL OK. F13 on the packed members: §2. G-KIT-SHA on the staged file with C-KIT-STALE, C-KIT-A18 and C-KIT-A19: `publish/stage-n15-a20.log`. | `kit/a20/kit-gates-n15.log`, `kit/a20/byteid-n15.log`, `kit/a20/byteid-a19.log`, `kit/a20/budget-n15.log`, `kit/a20/f13-a20.log`, `kit/a20/pack-n15.log`, `kit/a20/kit-n15.sha256` |
| A14 | Belly finish (A13–A18, P1F = 1Rb) | PASS as ruled; FAIL-as-written rows disclosed (§4a) | G-FINISH (1) keel 6.80, (2) 6.85 / 30.27, (3) 43/40 A16.1-dispositioned, (4) 0 off, (5) identity. G-CRADLE (2) 0.388, (3) 0, (4) 191, (5a)–(5c) PASS, (1) clause 1 A15.4/A16.2-dispositioned. G-FLOOR 0. G-PB-BACK PASS; G-PB-IDENT FAIL disclosed. | `finish/a18/a14-gates.log` |
| A19 | V01 G1 stop lands; D01; D02 | V01 CLOSED-WITH-DISCLOSURE (A19.7; G-G1-LOCAL FAIL → set rerun PASS; C-TRANSFER-BUMP restated as the 0.12 cube, OK; residual land profile disclosed); D01 NOT ACCEPTED as ruled; D02 DISCLOSED-FAIL | G-LAND-V (CAD) max \|v\| 0.900 fore / aft on all four, aft tops 6.860 W / 6.620 B. G-LAND-V-DEP max(\|v_c\| + w/2) 0.897–0.903 (≤ 0.95), aft tops 6.92 W / 6.56 B (≤ 6.92 / 6.68). G-TRANSFER (i) add 0.000000, removed 7.447 W / 8.897 B mm³, all inside the boxes; (ii) ±0.004° met; (iii) Δmass −0.0405 g, ΔCoM ≤ 0.0447 → stand chain carries over. G-G1-LOCAL FAIL (H 0.0304 > 0.002, 3877 roads) → whole deposited set rerun on lay_v01: all verdicts equal lay_c. A19-IDENT PASS (only the 8 truck-alloy STLs differ). 4 renders at the present cameras (CAM-MATCH 0 px) + V01 figure. D02: held-out 11.87 / 10.62 px > 3.0 → DISCLOSED-FAIL; G-DAYLIGHT +2.038 (N14 camera). | `gear/run7/a19-cad.log`, `gear/run7/land-v-dep.log`, `gear/run7/g1-local.log`, `gear/run7/a19-ident.log`, `gear/run7/present/`, `d02/D02-RESULT.md`, `d02/d02-gates.log` |
| A20 | A6 seat fix (Amendment 20, A20.8; G1 only) | lay_v02b shipped under stop rule 16 with A6 DISCLOSED-FAIL; C10–C14 fixed readers run as ruled (their W height and B contact FAILs are the disclosed A6 items), the 11 A20.8 controls OK plus the builder's C-BIND-OMIT (accepted, A20.9.3); F12 DISCLOSED-FAIL (A20.9); A20-IDENT PASS as ruled (A20.9.3) | G-SEAT-RELIEF (1)–(6) PASS ×4 (removal 0.5346 W / 0.5529 B mm³, inside the 4.5 × 4.5 × 1.0 box; outside ≤ 1e-6 mm³; recipe symmetric difference ≤ 0.001 mm³). G-SEAT-HEIGHT[CAD] PASS ×5. G-TRANSFER-A20 (1) 30/30 STLs SHA-identical, (1a) 4/4 print↔body pairs, (2) angles = run_v01 with bound inputs, (3) Δmass −0.0027 g → stand chain, G-TRACK and G-STANCE carry over. G-G1-LOCAL[A20] FAIL (H 0.3812, 6002 roads) → full deposited G1 set rerun: 108 PASS + the same 4 G-IDENT FAIL; A20-IDENT PASS as ruled (A20.9.3: G-TRANSFER-A20 (1), (1a), G-SEAT-RELIEF (6)); the deposited site diff stays FAIL-as-written, not binding (same verdicts; WL deep-void wall 0.399 in zone, BR back to 0.403). Deposited seat and controls: A6 row. Blend run3 `6fa05f27`. | §4d; `gear/run8/a208/`, `gear/run8/v02b/g1-local-a20.log`, `gear/run8/g-ident-diff-a20.log`, `gear/run8/land-v-dep.log`, `blend/run3/` |

## 4. G-IDENT (Amendment 5, verbatim)

> G-IDENT FAIL (lay_c): WR/WL flow 0.00096 on a 0.357 cheek-face road (z 3.56); BL JZ H 0.055 at the slot corner
> (z 3.32); BR/BL outside H 0.054 at the stub root (z 4.04). N PASS. PJ-A15 withdrawn; G1 is the physical proof.

The lay_a3 reading (Amendment 5) had the same three residuals at the same sites: the lay_c G1 changes (A8 (b), A9 R1–R4,
A10) did not move them. Source: `gear/run6/lay_c/paths-gear.log` (108 gate lines PASS, 4 FAIL, all G-IDENT[G1] W/B).

**A19 (G1 = lay_v01).** `gear/run7/lay_v01/paths-gear.log` again reads 108 PASS / 4 FAIL, the 4 being G-IDENT[G1] WR, WL, BR,
BL (N PASS), with the same three residuals at the same sites. The lines are not byte-identical to lay_c. The clause-by-clause
diff (`scripts/n15/a19_gident_diff.py`, `gear/run7/g-ident-diff.log`) reads:

> CHECK A19-GIDENT-ZONES FAIL-AS-WRITTEN: G-IDENT[G1] verdicts lay_c / lay_v01 the same; differing sites in the zones 19,
> outside 7; clauses differing only in unit-wide counts 6 (A19.3 'G-IDENT with differences only in the zones'; zones as
> G-G1-LOCAL)

- In the zones: the deep-void wall lists at z 5.84–6.08 on all four mains, and the WR C1.1 void list at z 8.12/8.24. One
  sub-clause newly fails inside the BR hang zone: **deep-void wall min 0.395 (≥ 0.40) at z 5.84, (u 0.814, v −1.354)**
  (lay_c 0.403). It is below the trim height z 6.02 (CAD unchanged there) and its mirror at v +1.352 stays 0.403: a
  0.008 seam shift, disclosed, not a blocker (A19.7). BR already FAILed G-IDENT on H outside 0.054.
- Outside the zones (all within their clauses, verdicts unchanged): BR flow max 0.00054 → 0.00227 at z 3.08 (p99 0.00003,
  clause ≤ 0.0004); WL joint-zone top-3 list reordered (the in-zone z 4.64 entry left it, a z 3.32 entry 0.015 entered);
  BL C1.1 void at z 9.44 moved 0.001 in v; WR `worst before (raw)` third entry z 3.44 → 3.68 (both 1.033).
- This is the A19.3 FAIL branch: G-G1-LOCAL FAILs (outside-zone roads move by up to 0.0304), so the slice itself differs
  outside the zones and the whole deposited set was rerun on lay_v01 (§4b). G-IDENT stays non-binding (A5) and FAIL.
- Self-check lay_c vs lay_c reads 0 / 0 / 0; control C-GIDENT-ZONE-PLANT (the BR wall-min site moved to z 3.20) reads
  NEGATIVE CONTROL OK.

**Why it stays FAIL.**
- PJ-A15 does not prove G1's joint. The three residuals are bead-placement differences between the 3-tool G1 regions and
  the 1-tool PJ-A15 union (DISPUTE-7).
- Amendment 5 therefore binds A1 on G1 only and drops G-IDENT and the PJ budget from A7. The G-IDENT lines stay in
  `gates.log` as FAIL (not binding).
- The shifted-STL control now runs against G1 under G-SOURCE.
- The G-IDENT and PJ-nose controls are retired. The C-IDENT run was stopped at Amendment 5 after SHIFT0.06 and FLOW+3 %
  had both read NEGATIVE CONTROL OK.

## 4a. Amendment 18.3 on P1F = 1Rb: binding reads and disclosed FAIL-as-written

Source: the one frozen D7 / drift / A11 read on 1Rb, `finish/a18/d7/` (`d7_drift.py` `8a425accf035`, `drift_a6.py`
`85979653ffa7`, `a7_dispo.py` `dc1728fdafe2`; 1740 s; `p1f/a17-slice/fore.gcode.3mf` plate G-code `b186e416af92`). It
supersedes the 1R read in `finish/a16/d7/`. The collated lines are in `finish/a18/a14-gates.log` and in `gates.log`
item A14.

**Binding on 1Rb (PASS required), all PASS:**

| Read | 1Rb result | Source |
|---|---|---|
| G-DRIFT-SKIN 0.050 / 0.002 with only D-BRIM + SUP-R | `GATE G-DRIFT-SKIN-DBRIM[1Rb] PASS`: failing rows N15 38 / N12 43, all Brim z 0.20 with every carrying sample in X 140–196, \|Y\| ≤ 8 (81 covered, 0 not); the partial-read counts equal the full read's | `finish/a18/dbrim/main/dbrim.log` |
| C-D-BRIM, C-CLASS-BRIM | NEGATIVE CONTROL OK (planted Outer wall L 7.289 at (160.03, 1.67) not covered; C-CLASS-BRIM L 7.290 ≥ 1.0) | `finish/a18/dbrim/C-D-BRIM/dbrim.log`, `finish/a18/d7/d7.log` |
| F9 scoped (A18.2), sanity | `GATE F9 G-NEARBED[1Rb] PASS` 0 / 0 / 0; excluded aircraft roads 0; C-F9-SCOPE-AIR / -ALL, C-NB-1R OK | `finish/a18/f9-1Rb.log` |
| G-BRIM-KEEL | PASS 0.917 / 0.768; C-BRIM-KEEL OK | `finish/a17/brimkeel.log` |
| G-FINISH (1)–(5) with A16.1 | (1) 6.80 keel max, (2) PASS, (3) keel N45 43/40 → A16.1 FAIL-dispositioned (26 runs, sup min 0.276, unbacked 0.304, L max 1.82), (4) PASS, (5) identity PASS | `finish/a18/fin/`, `finish/a18/a14-gates.log` |
| G-CRADLE (1)–(5) with A15.4 / A16.2 | (2)–(4), (5a)–(5c) PASS; (1) clause 1 3646 off → D(0) PASS, D(i) A16.2 rim PASS (sup min 0.338 ≥ 0.335, u_c ≤ 0.2779), D(ii) PASS (0.3195, chain 1.76), clause 2 = 0 | `finish/a18/cradle/` |
| G-FLOOR | 0 overlaps on courses 2–3; C-FLOOR OK | `finish/a18/g_floor*.log` |
| G-SUP (1) settings, (3) no new scars | PASS, PASS (`GATE G-SUP-BINDING[1Rb] PASS`) | `finish/a18/d7/drift.log` |
| G-DRIFT-INT (2) density, (4) containment | PASS, PASS (`GATE G-DRIFT-INT-BINDING[1Rb] PASS`) | `finish/a18/d7/drift.log` |
| z 0.32 keel-flank banch rows | `GATE A18.3-KEEL-BANCH[1Rb] PASS`: 0 in X 140–196, \|Y\| ≤ 8 (1R frozen record: 12; the ruling's text says 15) | `finish/a18/d7/drift.json` |

No binding read failed, so no A18.3 owner note was written.

**Disclosed FAIL-as-written (no re-rule).** A18.3 expected the 1Rb values within ±5 % of 1R, because only the internal
FVS changed. **Three rows exceed that expectation:** G-DRIFT-INT (3) flow, the D7 off-list count and the A11 plate-wide
off-list count (with the D7 outside-zone row count).

| Row | 1R (`finish/a16/d7/`) | 1Rb (`finish/a18/d7/`) | Change | Within the A18 ±5 %? |
|---|---|---|---|---|
| G-DRIFT-INT (3) flow roads (N15 + N12, per-sample + dE-sum) | 247 (81 + 78 + 44 + 44) | **481** (172 + 168 + 67 + 74); N15 per-sample max 0.014167 at FVS z 41.48 (62.6, 8.44) | +95 % | **No** |
| Off-list rows outside Ω ⊕ 3.0 (D7 read) | 137 | **230** | +68 % | **No** |
| Off-list rows plate-wide (A11 read, `CHECK A7.2-DISPO-A11`) | 230 (`finish/a16/d7/a11.log`: rows 17345) | **323** (rows 17415) | +40 % | **No** |
| D7 rows outside the zone (`CHECK D7-DISPO`) | 260 (`finish/a16/d7/d7.log`) | **335** | +29 % | **No** |
| D7: support E outside Ω ⊕ 3.0 | +5.695 % (1223.389 / 1157.469 mm, +0.20 g) | **+5.905 %** (1225.815 / 1157.469 mm; 3.7150 / 3.5079 g, +0.21 g); bins 60 / 100 / 260 FAIL, unchanged | +3.7 % relative | Yes |
| G-SUP (4) material | 9.118 g vs N12 7.3423 g (+24.184 %) | **9.1794 g** vs 7.3423 g (+25.021 %) | +0.7 % | Yes |
| G-DRIFT-INT (1) bridges | FAIL: N15 unmatched 44 / N12 unmatched 60; per-course counts (z, N15, N12) 5.36: 11 / 27, 10.16: 47 / 45, 11.72: 33 / 34 | identical: N15 unmatched 44 / N12 60; 5.36: 11 / 27, 10.16: 47 / 45, 11.72: 33 / 34; 6 A7.1 rows (z 5.36 ×5, z 11.00 ×1) | 0 | Yes |
| G-SUP (2) coverage | FAIL: 103 of 168 N12-supported runs ≥ 2.0 are below 90 % in N15 | identical: 103 of 168; the listed sample runs are all inside the cradle zone (first: z 0.68 body (196.08, −3.28), L 2.881, 0.5649) | 0 | Yes |
| D5 z 3.80 body (123.52, 18.56) | misses (iii) | identical: ratio 0.8885; anchored; longest stretch 5.896 ≤ 5.998 cap; lost 4.953 vs 2.00 cap; fairing underside within G-FINISH (1) | 0 | Yes |
| D6 sflow | 81 | 81 | 0 | Yes |

- **Where the INT flow and off-list growth comes from.** All of it is on the Floating-vertical-shell re-plan courses
  that A18.0 lists for 1R → 1Rb (Z 1.88, 41.48, 41.60, 42.08, 42.56, 42.68, 44.36). These are internal roads, and the
  G-LOCAL read bounds them at H ≤ 0.029.
  - Flow-flagged INT rows on those courses: 1R 89 → 1Rb 269, all role FVS. On every other course: 94 → 94.
  - Off-list (D7 read): FVS flow rows z 41.48 (65) + z 42.68 (66) replace 1R's z 44.36 (26), so +105. Off-list banch
    rows go 17 → 5; the 12 z 0.32 keel-flank rows vanish with the brim. 137 + 105 − 12 = 230.
  - Off-list (A11 read, plate-wide) 230 → 323 (+93, +40 %) and D7 outside-zone rows 260 → 335 (+75): the same FVS
    origin, plus the D7 zone scope (the A11 read is plate-wide, the D7 read counts only rows outside Ω ⊕ 3.0).
  - 1Rb off-list by type: flow 185 (ISI z 2.72 ×5, z 5.12 ×40; Bridge z 5.36 ×9; FVS z 41.48 ×65, z 42.68 ×66); bun 32
    and bcount 1 (z 5.36, the internal cavity of A18.0); banch 5; run 6 (z 12.32, the closed wing-root overhang of A18.0);
    mat 1.
- **Where the D7 and G-SUP (4) growth comes from.** It is the cradle brim that the 1Rb `brim_type` outer_and_inner
  adds. That brim is classed SUP-R (removable) by A13.3: brim SUP-R N15 4067.57 → 4611.59 mm.
- **Rows tied to a BROKEN control** stay unproven FAILs and are not re-sited: C-D5-III-C and C-D5 (NO SITE). On 1Rb,
  C-D3-F-AREA (−0.125 % → +4.869 %) and C-D3-F-SEG (→ +2.766 %) find their z 42.56 site and read NEGATIVE CONTROL OK.
  The A18.3 "no site" text described 1R. The D3-F rows remain FAIL-as-written with the rest of A7.2-DISPO.
- **R-D3-LEAD FAIL:** on 1Rb, D3-F maximum 0.932 (1R 1.083) and run 3 lost 0.752.
- **`CHECK A7.2-DISPO-A11 FAIL`:** rows 17415, off-list 323 (1R 17345 / 230). **`CHECK D7-DISPO FAIL`:** D7 rows 17173,
  outside the zone 335, off-list 230 (1R 260 / 137). Its text still says "of the 1R read": a hard-coded label in
  `d7_drift.py` (INFO); the read's identity is carried by its source line (plate G-code `b186e416af92`).
- **C-D7-OUT, both histories kept.** (a) The named A15.4 re-site (a z 0.20 D6 row) finds no plant site and reads
  `PASSES -> CONTROL BROKEN` (kept in gates.log, tagged SUPERSEDED by A17.5). (b) The A17.5 run rule (try 1 of 5, on
  1Rb rows) is NEGATIVE CONTROL OK: site z 3.80 (gap 3.44), middle (124.9, −18.56), L 3.151; 3 interface roads deleted,
  supported 1.0 → 0.0, so it maps off-list.
- **The z 0.32 keel-flank comparator.** The ruling's A18.3 text predicts 15 rows removed; the frozen 1R comparator
  reads 12 removed (1R 12 → 1Rb 0).
- **C-SPLIT** reads as coded. **S-DRIFT-SELF** and **S-D3-SELF** PASS (0).

**Other A18 disclosures.**
- G-LOCAL-1Rb FAILs as written: 153 FVS roads on Z 1.88 / 41.48–44.36 fail dE (maximum 0.028), with H maximum
  0.0290 / 0.0228.
- The F9 cradle tail: chain 607, Z 0.32 cradle Sparse infill at (141.10, −12.03), reach 0.342, length 2.234, anchored
  at the start. It is not an F9 subject (A18.2). G-CRADLE (2)–(5) bind on it.
- G-PB-IDENT stays FAIL. G-PB-BACK W/B PASS on PB-b.
- K1 backs the 9 A16.1 keel runs at X 160.66–164.71.
- C-NB-Z0.56 as written stays BROKEN. The L6.0 plant and the 2.0 twin are OK (`C-NB-Z0.56-L2` through D-BRIM:
  NEGATIVE CONTROL OK).
- OWNER-14 is superseded by A18, not asked.
- **Z 0.44 keel trace (validation C03, INFO; F9 and G-FINISH unchanged).** 1Rb backs the three long c994 runs above
  Z 0.56 (keel Z 0.56 141.827 mm, fore Z 3.08 46.401 mm, rear Z 2.24 21.170 mm; all now projected backed), but not all
  early-course air: a 128.218 mm keel trace at Z 0.44 (plate lines 28881–28967, bed XY box [123.922, 123.922]–[167.905,
  167.921]) overlaps 0 mm of the Z 0.32 roads and lies wholly over the Z 0.20 brim, a nominal 0.12 mm vertical gap, not
  previous-course fusion. This is the `INFO G-FINISH (1) at Z 0.32/0.44 (F9 governs)` keel 128.22 row; CAD-open A45 at
  Z 0.32/0.44 is 296.53 mm² against c994 296.51 (no low-course improvement). F9 reads 0 because the trace is projected
  over brim, not because the air is removed. The first 0.6 mm of the keel is inspected and photographed (§6).
- **G-FINISH (4) limit (validation C05).** The per-cell footprint test compares areas per region × course; an equal-area
  relocation inside one cell keeps the totals by construction, so (4) alone does not certify separation. The location
  tests (G-DRIFT-SKIN, F9, G-BRIM-KEEL, G-FINISH (1)–(3)) carry that. No gate changes (stop rule 15).
- **G1 nose yoke (validation C06, INFO).** lay_c G1 nose line 70227 (T2, Z 2.72) is 2.380 mm whole-width air (the chain
  at lines 70188–70266 is anchored; 2.440 mm run at ≤ 0.004 sampling); G1 N A45 1.47 mm² against the physically good P5
  0.0882. It is in the owner's gear inspection (§6), not a geometry blocker. **A19:** the nose object is unchanged, and the
  same road is line 70246 in the lay_v01 G1 (+19 lines). **A20:** line **70354** in the delivered lay_v02b G1. The
  builder's yoke reader gives the same run on all three (2.576 mm road, 0.603 wide; `gear/run7/yoke/yoke-lay_{c,v01}.log`,
  `gear/run8/yoke/yoke-lay_v02b.log`).
- **F2 detail lost (disclosed as ruled).** Table stance 1.80 high (G-DROP 1.800 on all 5 units). Stand legs 0.84–1.51 short of
  the airborne photo median (the STAND is kit-n12 bytes, so the ruled numbers stand). B daylight 3.14 in 3D (ruled) against
  4.34 in the photos; the as-built read is G-DAYLIGHT dep +2.038 at A6 with 3D tyre→airframe 3.455 (CAD 3.533)
  (`gear/run6/f2-gates.log`).

## 4b. Amendment 19: V01 G1 stop lands, D01, D02 (validation fix)

**V01 build.** `upright_a380.py::main_unit` (sha `7d9d182f2c60`; A19.2 flags `--land-v 0.90 --land-base-z 4.58
--hang-joint-z 6.02 --hang-top-w 6.86 --hang-top-b 6.62` as defaults) built once into `gear/run7/run_v01` with the c994
args (`gear/run7/c994.args`). Only the 4 main-unit truck-alloy STLs changed (print and body frame). A19.4 fallback 2
(`--hang-top 7.00`) was not needed: no F4 angle moved, the active pairs are the same, and G-STOP-AIR ≥ 0.233.

**CAD gates** (`gear/run7/a19-cad.log`, `a19_v01.py`):
- G-LAND-V PASS ×4: fore (u < −2.0, z ≥ 4.60) and aft (u ≥ ub_h[0] − 0.05, z ≥ 6.04) max |v| 0.900 (≤ 0.905); aft max z
  6.860 W / 6.620 B (≤ HANG_TOP + 0.005); fore top 6.900.
- G-TRANSFER PASS → S-STAND, G-LIFT CAD, world and tail-strike **carry over** from run_c994 (seat_mains is read directly on the shipped
  G1, lay_v01 / run_v01, after the conductor's 16:04 queue fix; R8 `g_source lay_c --stage` was dropped):
  - (i) 15/15 non-alloy print STLs SHA-identical to run_c994; add 0.000000 mm³ (≤ 0.001), removed 7.447 W / 8.897 B mm³
    (≤ 15), outside the A19 boxes 0.000000.
  - (ii) F4 angles equal c994 within ±0.004° (G-HANG 18.402 / 12.004, G-OVER −4.004, table 17.246 / 10.965), same
    designed lands first, v set −0.80 / −0.40 / 0 / +0.40 / +0.80 (the A19.3 sampled reader).
  - (iii) Δmass −0.0405 g (≤ 0.10); |ΔCoM| W 0.0447 / B 0.0339 (≤ 0.05); G-RETURN 2.096 / 2.094 (≥ 0.888).
- F4 on run_v01 (`gear/run7/run_v01/gates_cad.log`): G-HANG, G-OVER, G-TABLE-CLEAR, G-RETURN, G-SWING (CAD WR 0.332),
  G-COMP, G-RETAIN, G-STRAP, G-EYE PASS. G-WSTRUT lines are byte-identical to run_c994 (W white STLs SHA-identical;
  `wstrut_gate` source identical to `gates_cad.py.pre-A19`). The 5 CAD G-RIM FAILs are the same 5 as in run_c994 (CAD twin;
  the binding G-RIM[G1] is 22/22 PASS).
- Controls: C-LAND-C994 (CAD; |v| 1.820, top 7.000), C-LAND-110 (|v| 1.100), C-HANG-TOP (top 7.000), C-TRANSFER-BUMP-0.12
  (add 0.001728): NEGATIVE CONTROL OK. F4's three controls rebuilt with the A19 trims (`gear/run7/run_v01_f4ctl`):
  C-planted_stop WR/BR, C-table_contact WR, C-no_hang_land BR: NEGATIVE CONTROL OK.
- **C-TRANSFER-BUMP: the 0.10 cube as first ruled did not fail, disclosed verbatim:**

  > CONTROL C-TRANSFER-BUMP PASSES -> CONTROL BROKEN: 0.10 cube at u -5.00..-4.90 v +-0.05 z 1.56-1.66 on the WR beam
  > underside (overlap with c994 WR alloy 0.000000 mm3) -> G-TRANSFER(i): ... WR add 0.001000 (<=0.001)

  The 0.10 cube adds exactly 0.001000 mm³, which equals the limit (≤ 0.001), so the gate passes it. A19.7 rules this a
  control defect and restates C-TRANSFER-BUMP as a **0.12 cube** (0.001728 mm³); the gate is unchanged. The 0.12 cube at
  the same site fails as required (`CONTROL C-TRANSFER-BUMP-0.12 … NEGATIVE CONTROL OK`), so G-TRANSFER (i) is proven.

**G1 re-slice** `gear/run7/lay_v01/G1` (3MF `76e8ec2d…`, plate G-code `21d2571597a2…`): F13-G1 2:33:01 / 29.28 g / 55
changes, tools [0, 1, 2] (A19.3: 55, ≤ 29.32 g, ≤ 2:33:52). PJ-A15 copy in §2.

**G-G1-LOCAL FAIL, verbatim** (`gear/run7/g1-local.log`):

> GATE G-G1-LOCAL FAIL: two-way point-sampled H outside the zones: max 0.0304 (<= 0.002), roads over 3877; roads read
> A->B 107361 / B->A 107386; in-zone roads 15833 / 16100; courses 215 / 215 (union 215)

- Zones (builder definition, disclosed): the c994 land footprints ub_f / ub_h, |v| ≤ 1.82, dilated 0.50 in u and v, courses
  with ztop > 4.25; a road touching a zone box is in the zone (the A6 mask convention).
- Cause read (INFO, `seam read` line): below z 4.25 the outer-wall loop starts (seams) moved on 54/54 course-tool loops of
  each changed object (assemble_1–4 = WR, WL, BR, BL in `model_settings.config`) and on 0/53 of the unchanged nose
  (assemble_5). Bambu re-planned the seams of the objects whose alloy part changed; the largest outside-zone distance is
  0.0304.
- C-G1-LOCAL (lay_c, one WR outer-wall road at z 2.00, line 45696, moved +0.010 in u → H 0.0100, 2 roads): NEGATIVE
  CONTROL OK.
- So the A19.3 FAIL branch applies: **the whole deposited set was rerun on lay_v01 with the readers unchanged**, and the
  challenger and defender join the validation delta (A19.6 (4)).

**Deposited set on lay_v01** (every binding verdict equals lay_c's):
- `paths-gear.log`: 108 PASS / 4 FAIL; the 4 are G-IDENT[G1] W/B, non-binding since A5 (§4, with the A19 zone diff).
  Per hand WR / WL / BR / BL: G-EYE wall net 0.511 / 0.511 / 0.502 / 0.503; G-STRAP 6 courses, b_net ≥ 1.268; G-PIN;
  G-RETAIN 5/5; G-COMP 2 + 3; G-SWING min 0.384 / 0.384 / 0.383 / 0.383; G-STOCK 0.238 / 0.238 / 0.239 / 0.239; G-STOP-AIR
  over-travel 0.233 / 0.243 / 0.235 / 0.234 at −4.00 body; G-SAG 0 failing; G-FIRST; G-RIM 22/22; G-COLOUR 1.0000.
- G-LAND-V-DEP PASS ×4 (`gear/run7/land-v-dep.log`): max(|v_c| + w/2) fore 0.899 / 0.899 / 0.900 / 0.900, aft 0.903 /
  0.900 / 0.900 / 0.897 (≤ 0.95); aft truck-alloy top course 6.92 W (≤ 6.92) / 6.56 B (≤ 6.68). C-LAND-C994 (dep; lay_c
  1.819 / 1.816, top 7.04): NEGATIVE CONTROL OK.
- G-CATCH (`gear/run7/lay_v01/catch-A19.log`): WR, BR, BL 100 % caught; WL one A8.1 pocket run. The same 10 controls as lay_c
  (stock_short, stock130, stock_short060 re-sliced on lay_v01; POCKET-FLOOR/LONG/FOOT/BITE-W/OFF): NEGATIVE CONTROL OK.
- G-TAXI PASS (width 1.660, d(v0) 0.309) + 2 controls; G-SOURCE PASS (19 parts, staged STLs `gear/run7/publish-a19/stl`)
  + 2 controls.
- A9 CAD (`gear/run7/run_v01/a9-cad.log`): G-OVH-LAMP 43.93°, G-WEB-R4 0.0319 / 0.099 PASS with their controls.
  A9-IDENT and A10-IDENT FAIL as written, because their bases (run_b, run_c1014) predate A19 and the truck alloy now
  differs. Dispositioned by **A19-IDENT PASS** (`gear/run7/a19-ident.log`, `a19_ident.py`): against run_c994, exactly the
  8 truck-alloy STLs differ (4 print, 4 body), same file set, all others SHA-identical; the change is removal-only inside
  the boxes (G-TRANSFER (i)). C-A19-IDENT (run_c1014 vs c994): NEGATIVE CONTROL OK.
- F12 (`gear/run7/lay_v01/f12-A19.log`): PASS, 0 new THIN/PLATE/ENGRAVE (0 in u −3.85..1.75, z 4.25–7.00), R1–R5, A10,
  CHEEK 0.780, CHEEK-AXLE; 10 controls OK. **Reader-input fix, disclosed:** that run's F12-SLOTS and F12-LIST read the
  top-level `kit/*.log` (a pre-a18 kit, 53:35:50 / 675.84 g). They were re-read on `kit/a19` with the same clauses
  (`scripts/n15/a19_slots.py`, `gear/run7/lay_v01/f12-slots-a19.log`): F12-SLOTS PASS (G1 tools [0, 1, 2]; kit 53:25:09 /
  677.85 g / 667, slots [1, 2, 3, 4]); F12-LIST PASS 16/16. Controls C-F12-SLOTS-TOOL4, C-F12-SLOTS-KIT5 and
  C-F12-LIST-A19: NEGATIVE CONTROL OK.
- controls_gear on lay_v01 (readers unchanged, controls_gear.py sha 35a042b5), all NEGATIVE CONTROL OK, the same
  control set as lay_c:
  - 17 plants (`--only`, no `ident`): 18 control lines OK; C-N-BEAD-UNBACK is RETIRED INFO, as on lay_c
    (`gear/run7/lay_v01/controls-gear-plants-strap_loop_…_n_unback.log`, sha b9477dd8);
  - re-slice (variants built from run_v01 and re-sliced): 35 / 35 OK, including the 3 G-CATCH controls C-stock_short,
    C-stock130 and C-stock_short060 on WR and BR (`gear/run7/lay_v01/controls-gear-reslice.log`, sha 9fc56427).
  - G-WSTRUT controls on run_v01: 10 / 10 OK (C-ligament032, C-spindle_gap, C-n12_slab, C-WSTRUT-K1…K7). The gate
    lines equal the A19 run (`gates_cad.log.pre-wstrutctl`); only the two A12.2 run_b positive INFO lines were added, the
    same as on c994 (`gear/run7/run_v01/gates_cad.log`, sha 596c0644).
  The A19.7 condition (every lay_v01 control reads NEGATIVE CONTROL OK) is met, so no plant was re-sited and G1 stays
  lay_v01.
- **G-STOP-AIR-P, a disclosed strengthening for the lead's final accept** (the A19 challenger re-check C07; conductor 15:29;
  stricter, no re-slice; `scripts/n15/stopair_a19.py`, `gear/run7/lay_v01/stop-air-p.log`). G-STOP-AIR as coded skipped a
  course whose leg or truck side had no deposit (the 9.9 sentinel), so a deleted stop top passed on clearance. The new read
  first requires CAD-overlapping deposit > 0.002 mm² (the gate's own weld threshold) on both the leg and the truck section
  on every stop-window course, then applies the G-STOP-AIR clearance unchanged (`gear_a2.py` unchanged, sha 9f774673).
  - lay_v01: PASS on all four mains, presence 124 / 124 courses (over 24 each; hang 4 / 4 / 10 / 10), the challenger's
    count. The clearance part equals `paths-gear.log` on every unit (INFO REGRESSION True ×4): over 0.233 / 0.243 / 0.235 /
    0.234, hang 0.647 / 0.647 / 0.556 / 0.556.
  - C-STOP-TOP-DEL (WR): the 5 of 98 roads at the top counted over-travel course z 6.92 that overlap the truck CAD section
    are deleted (truck-side deposit 1.2298 → 0 mm²; leg side 1.6594 unchanged). The old rule still reads PASS on it
    (INFO); G-STOP-AIR-P reads presence 23 / 24 with z 6.92 missing: NEGATIVE CONTROL OK.
- G-LIFT dep reads the run_c994 gear STLs in the deposited-gear position (CAD-based), so it is carried over by G-TRANSFER
  with the rest of the stand chain; it is not a G1 G-code read.

**Kit** `kit/a19` (§2): sha `8646d0d4…`; K-MEMBERS, K-ROLES, K-PASSED, K-NOMODEL PASS with 6 controls; BYTE-ID against
kit-n12 and kit/a18 PASS with flips; F13 ×5 PASS with 15 controls. Seven plates: 54:11:27 / 686.41 g.

**Renders** (`gear/run7/present/`, `present_a19.py`, `fig_v01.py`):
- `close-{W,B}-{side,oblique}-{c994,n15}.png` at the four present-cams.json cameras, plus `V01-figure.png` (c994 | A19).
- The cameras were rebuilt with present_a380's own construction, because present-cams.json stores identity matrices for
  the close-* cameras (recorded before the depsgraph update): union bbox of the N12 and c994 port units; side ortho
  ext × 1.25 from −Y; oblique lens 70. Type, ortho scale, lens, resolution and shift are checked against the json.
  CAM-MATCH: the c994 renders equal run6 `close-*-n15.png`, 0 px differ on all 4 cameras.
- Pixels changed (> 8): W-side 1147, W-oblique 4043, B-side 2913, B-oblique 3617 (`gear/run7/present/fig-v01.log`).

**V01 residual (disclosed, A19.2; V01 CLOSED-WITH-DISCLOSURE by A19.7).** The side-on land profile that stays:
- the wing-gear fore fin, 1.28 mm² between the tyres (z 5.90–6.90), the over-travel bearing face (L3);
- the body-gear aft core, 2.33 mm².
Both sit 1.15 / 1.60 behind the tyre face (W fin c994 0.23) and are 1.80 wide instead of 3.64. Side-visible land outline
W 2.18 → 1.80 mm² (fore 1.277 + aft 0.520), B 3.10 → 2.40 mm²; side cheek-plane face W 2.18 → 0.19 mm², B 3.10 → 1.33 mm²
(the lead's `rulings/a19/spot_v01_recheck.py` reads the same within 0.01 mm²).
The shape critic's V01 re-check (`reviews/N15-V-shape-critic.md` §6, CLOSED-WITH-DISCLOSURE; figure
`reviews/shape-work/fig_v01_a19_recheck.png`) measures above the z 4.30 beam, with the tyre discs and the chrome piston
subtracted:
- the recessed fins inside |v| ≤ 0.90 (1.80 wide) stay side-visible: W 1.61 mm² (fore top 6.90, unchanged as the L3
  bearing face; aft top 6.86), B 1.09 mm² (z > 6.02);
- the aft hang-land carrier (posts and bridged lintel, z 4.30–6.02, +1.72 above the beam) stays at |v| 1.82 (3.64 wide)
  to clear the swinging leg slot: 1.36 mm² on the B cheek plane (0.05 mm² on W);
- side-visible total above z 4.30: W 2.00 → 1.61 mm², B 3.16 → 2.45 mm².
A19.7 condition: every lay_v01 control
(17 plants and the G-CATCH re-slice controls) reads NEGATIVE CONTROL OK; otherwise re-site once, then G1 reverts to lay_c
under A19.4(3) with the DISCLOSED-FAIL text. It is met (controls list above: plants 18 / 18, re-slice 35 / 35, G-WSTRUT
10 / 10).

**D01** (A19.5): publish proceeds with A10 NOT ACCEPTED (0 native witnesses; §5). The README carries the owner
open-and-check step verbatim. The owner's running application was not scripted.

**D02 DISCLOSED-FAIL** (`d02/D02-RESULT.md`, `d02/d02-gates.log`):
- Airframe-only refits of the owner camera, 0 gear points:

  > GATE FAIL G-FIT-PROV owner_cam_d02.json: fit 7, held-out 3, gear 0, max held-out 11.873 px -> fit points 7 < 8;
  > held-out residual max 11.873 > 3.0 px
  > GATE FAIL G-FIT-PROV owner_cam_d02.json: fit 6, held-out 2, gear 0, max held-out 10.619 px -> fit points 6 < 8;
  > held-out residual max 10.619 > 3.0 px

  Both protocols were declared before fitting (`d02/DECLARATION.txt`, `DECLARATION-v2.txt`: no v3). Diagnostic, not a
  gate: the owner image does not match the published geometry everywhere. At the N14 camera the nose and windows agree
  within about 1–3 px, while both port nacelles sit 17–25 px (about 5–7 mm) forward. The N14 A6 refit also fails
  (held-out 5.490 px).
- C-FIT-GEAR (the N14 12-point fit with 6 hubs): NEGATIVE CONTROL OK. `f2_gates.py` rerun byte-identical to
  `gear/run6/f2-gates.log` (sha `06311c14`): C-N12-LENGTHS and G-CHROME NEGATIVE CONTROL OK. The other three F2 controls
  read no camera, and A19 is outside the daylight and stand paths (G-TRANSFER), so they are carried with their sources
  (builder interpretation, disclosed).
- Evidence as ruled: G-DAYLIGHT dep +2.038 / CAD +2.149 on the N14 camera, fixed-camera gain +2.333, 3D tyre → airframe
  clearance 3.455. No geometry change.

**V02–V05** (A19.5, disclosed, not in A19): V02 BLG shoulder +0.828 and drag brace 0.16–0.28 below the skin (from N12);
V03 the +1.80 dual display (F2); V04 plain inner tyre faces, facing the cheeks across 2.05 / 2.50, in shadow; V05 the
frozen OML (A18.5).

## 4c. N15 display blend (conductor publish gap, 1 Jan 2027; no ruling excludes it)

> A20: `blend/run3` (`6fa05f27…`, the run_v02b leg whites) supersedes run2 with the same build script and the same
> gate set (§4d). The text below describes run2; every run2 reading except the leg facets holds for run3.

`AirbusA380.blend` was staged as the N12/N13 file `b2879afd…` ("N15 publishes no new blend"); the owner opens it after
publish, so N15 now publishes its own. `scripts/n15/blend/build_n15_blend.py` edits the repo blend (zstd-saved, 73.4 MB):
in both scenes the 30 N12 gear objects are replaced by the 19 A19 gear parts (`gear/run7/run_v01/stl/body`, the G1 parts
without the print stock block) and the fore-white / fore-charcoal / fore-alloy meshes by the 1Rb P1F aircraft parts plus
the two mouth pads (`blend/p1f-1Rb/`, extracted from `p1f/a17-src/fore.3mf` by `p1f_body_1rb.py`; G-P1F-SRC PASS,
C-P1F-SRC-CRADLE OK; the belly cradle is not in the display). Airframe and stand keep the repo (kit-n12) facets and seat
matrices. **Stand** (default scene): pitch 9.859, the main trucks at the mk_gear15 CAD hang (W 18.402°, B 12.004° about the
pin after the table→hang shift), plus the A6 owner camera. **Table**: every object and the camera raised +1.80 so the 22
tyres stand on Z 0; a display table plate at Z 0.

Gates on the **reopened saved file** (`blend/run2/gate-blend.log`, fresh Blender process, both scenes evaluated first):
`SUMMARY gate: 9 gates, 12 controls, failing none`; C-DEFAULT-SCENE (`ctl-default-scene.log`, a copy with the windows on
Table reopened in a fresh process) NEGATIVE CONTROL OK.

| Gate | Reading | Control(s), all NEGATIVE CONTROL OK |
|---|---|---|
| G-BLEND-SET | sets exact (Stand 54, Table 50); 48 gear / P1F objects = their source STL facets, shas and AMS materials; 54 kept objects = repo facets and evaluated matrices (Table +1.80 Z); 1Rb project fe9ed089, P1F plate G-code b186e416 = kit/a19 | C-SET-C994 (WR truck alloy 653098521e83 vs run_c994 9d8e593a192b), C-SET-N12P1F, C-SET-LEFTOVER |
| G-STAND-POSE | pitch 9.8590 (9.859–9.967); rigid airframe; seat = repo; stand base 384 verts at Z 0.0000, tilt 0.0000° | C-STAND-PITCH (+0.2° → 10.059), C-STAND-LEVEL (0.5°) |
| G-BOGIE-WORLD | axle lines front-low WR/WL 8.5433°, BR/BL 2.1449° (= hang − pitch; ± 0.02) | C-BOGIE-ROT (+0.5° → 9.0433), C-BOGIE-TABLE (−9.859) |
| G-BOGIE-SRC | Stand truck charcoal vs the stand-chain CAD hang files (`gear/run6/stand/gear-cad`): max 0.000016 mm (≤ 0.001) | C-BOGIE-SRC-TABLE (2.4116 mm) |
| G-TABLE-22 | 22 tyre islands, min Z +0.00000..+0.00000 (≤ 0.02), plate Z 0 | C-TABLE-22 (WR +0.10) |
| G-DEFAULT-SCENE | window scene Stand, context Stand | C-DEFAULT-SCENE (Table copy) |
| G-LOOK | Workbench, MATERIAL, STUDIO, cavity BOTH, shadows OFF, AgX (both scenes) | C-LOOK (shadows on) |
| G-CLIP | 6 cameras and 10 3D views at clip 1 / 2000 | C-CLIP (0.01) |
| G-CAM-FRAME (new, run2) | A6 = `owner_n14_cam.json` (6.1e-06); table-side = repo evaluated matrix +1.80 (7.6e-07); aircraft sample vertices in frame 1.0000 / 1.0000 (≥ 0.98) | C-CAM-STALE (run1 pose: 0.0160 in frame) |

Staging: `GATE G-BLEND-STAGE PASS` (staged sha = gated sha = rendered sha `515b36dc…`, 2 views = `render.json`) and
`CONTROL C-BLEND-STALE … NEGATIVE CONTROL OK` (the repo `b2879afd…`), in `publish/stage-n15-a19.log` / `-final.log`.
Renders from the saved file (file sha unchanged after rendering): `blend/run2/views/A6-stand-n15.png` (owner camera,
1423 × 457) and `table-side-n15.png` (the repo table-side camera, 1600 × 1000), staged as `views/n15/`.

Deviation (disclosed): **run1 rejected.** The repo Table scene is never the window scene and stores a stale identity
matrix for its table camera (its location is 181.76, −1000, 60.43). run1 (`d5dc9382…`) raised that stale matrix, so
its table-side render looked up from Z 1.8; the first gate set read the repo digest without evaluation and passed it.
Fix: the build and the digest evaluate every view layer first, and G-CAM-FRAME with C-CAM-STALE was added. run1
under the run2 gate set: G-BLEND-SET FAIL and G-CAM-FRAME FAIL (0.0160 in frame), kept as `blend/run1/gate-blend-v2.log`
and tagged SUPERSEDED in gates.log. The evaluated repo digest differs from the raw one only in that camera.
Degenerate facets dropped on mesh import (zero area; the facet digests exclude them on both sides): WR-leg / WL-leg
alloy 4 each, fore-white 42.

## 4d. Amendment 20 and A20.8: the A6 main-gear seat (G1 only; stop rule 16)

**Why.** On the shipped lay_v01 the flat main-leg shoulder met the P1F host's inboard edge 0.49 (W) / 0.35 (B) below the
land, so no main tenon seated (A6 FAIL, §10). Amendment 20 relieves the shoulder below the land with
`seat_relief(v, c)` in `upright_a380.py::w_upper_body()` / `b_upper_body()` (sha `d1b4969c`; the pre-A20 file is
`scripts/n15/upright_a380.py.pre-A20`) and moves the W tenon dy −0.059 to centre it. P1F, P2 and every other plate are
untouched.

**Builds (stop rule 16).** `gear/run8/run_v02` (v 0.10 / c 0.12) and, as its one ruled fallback, `gear/run8/run_v02b`
(v 0.15 / c 0.18, `gear/run8/v02b.args`). Both were sliced (`lay_v02`, `lay_v02b`). A20.8 ships **lay_v02b**: the
max |seat shift| ties (0.0348 on both), and v02 fails G-SOCKET-INSERT (air 0.0066 / 0.0057 at BR dX −1.03 / dY −1.57,
`gear/run8/diag/insert_air.log`) while v02b passes (air 0.103). No third build.

**CAD gates on run_v02b** (`gear/run8/a208/a20-cad.log`, `a20_seat.py cad`, reader `e43ca155`; inputs bound in
`gear/run8/run_v02b/gates_cad-bound.json`, 26 STL digests; earlier reads `gear/run8/v02b/cad_r2/a20-cad.log` (reader
`3761432b`) and `gear/run8/a208/r15067ff4/a20-cad.log` (reader `15067ff4`, see Deviations): 14 GATE PASS, 0 FAIL,
19 controls OK):
- G-SEAT-RELIEF ×4 PASS: (1) removal confined to the 4.5 × 4.5 × 1.0 box below the land, outside ≤ 1e-6 mm³ (sections
  > 1e-6 mm², A20.8.1); (2)–(5) as A20.2; (6) recipe identity: `seat_relief(v01 leg, v 0.15, c 0.18, dy)` vs the shipped
  body white, symmetric difference ≤ 0.001 mm³. Removal 0.5346 mm³ W / 0.5529 mm³ B.
- G-SEAT-HEIGHT[CAD] PASS ×5 (C11 swept: scan −0.60..+0.60 in 0.002 steps, first overlap > 1e-7 mm³, bisect 20; swept
  = reader within 0.001): W +0.0000, B +0.0004 / +0.0003, N +0.0050.
- G-TRANSFER-A20 PASS: (1) 30/30 non-leg STLs SHA-identical to run_v01; (1a) each `print/XX__white.stl`, mapped to the body
  frame, equals `body/XX-leg__white.stl` (symmetric difference ≤ 0.001 mm³, 4/4 mains); (2) F4 angles = run_v01 within
  ±0.004° with `gates_cad.json` bound to the SHA-256 of every STL it read (`gates_cad-bound.json`, `bind_inputs.py`;
  0 of 26 differ, the 4 print whites present): W hang 18.402, over-travel −4.004, table hang 17.246; B 12.004 / −4.004 /
  10.965; (3) Δmass −0.0027 g. The stand chain, G-TRACK and
  G-STANCE carry over.
- Controls, NEGATIVE CONTROL OK: C-RELIEF-OUT (0.001 mm³ outside), **C-RELIEF-OUT-S** (0.03 cube 0.10 below the WR box
  floor), **C-RELIEF-RECIPE** (0.36 × 0.36 × 0.40 in-box cut, 0.05184 mm³), C-SEAT-RELIEF-V01 / -V0, C-SEAT-V01[CAD],
  C-LIP[CAD], **C-LIP-TRANSIENT** (the challenger's transient lip through the production first-contact predicate),
  C-TENON-N12 (ym 0.159 / yp 0.041), C-TRANSFER-BUMP-A20 (0.12 cube), **C-PRINT-ONLY-CUT** (the 0.05184 mm³ cut in
  `print/WR__white.stl` only → (1a) FAIL), **C-STALE-ANGLE** (the v02b angle JSON with the v01 STL digests → (2) FAIL:
  6 differ), C-BIND-OMIT (builder: the real digests without `print/BR__white.stl` → (2) FAIL: MISSING).

**G1 deposited set on lay_v02b** (G1 3MF `8cd07839…`, plate G-code `10aee997…`; 2:33:06 / 29.28 g / 55):
- G-G1-LOCAL[A20] FAIL (max H 0.3812, 6002 roads outside the zones; C-G1-LOCAL[A20] OK), so the full set was rerun:
  paths_gear 108 PASS plus the same 4 G-IDENT FAIL as lay_c / lay_v01; G-LAND-V-DEP PASS ×4 (C-LAND-C994 OK);
  G-STOP-AIR-P PASS ×4, presence 24/24 (C-STOP-TOP-DEL OK); G-CATCH PASS ×4; G-TAXI PASS; A9 CAD (G-OVH-LAMP,
  G-WEB-R4 PASS); gear controls (plants 18 OK, re-slice 35 OK, wstrut 12 OK (`run_v02b/gates_cad-A20ctl.out`: verdicts identical to run_v01)); G-SOURCE PASS → staged
  `gear/run8/publish-a20/stl`.
- A20-IDENT **PASS as ruled (A20.9.3)**: the A20.6 A19-IDENT STL identity, re-based on lay_v01, passes through
  G-TRANSFER-A20 (1) 30/30 SHA-identical, (1a) 4/4 print/body pairs at 0.0000 and G-SEAT-RELIEF (6) recipe identity.
  The deposited site diff (`a20_gident_diff.py`, rebased on lay_v01, the 4 relief boxes and the W tenons declared) stays
  FAIL-AS-WRITTEN (A20.9), not binding: per-unit verdicts equal lay_v01's; 12 differing sites in the zones (0 in the A20
  zones), 7 outside, each re-slice worst-site noise within its threshold (lead read: BL clause 7 v −12.337 / −12.338; BR
  and WL clause 6 mirror-twin swap u ±0.394; BR clause 0 a new third-worst site 0.018 → 0.022 ≤ 0.050); SELF-CHECK PASS;
  C-GIDENT-ZONE-PLANT-A20 OK. The deep-void wall sub-clause moves: BR 0.395 (A19) → 0.403, and
  **WL 0.399 (< 0.40) in zone at print z 5.96 (0.7, −1.334)** is now the disclosed item (`gear/run8/g-ident-diff-a20.log`).
  A9-IDENT / A10-IDENT FAIL-as-written as before (the leg whites differ by design).
- **F12 DISCLOSED-FAIL (A20.9).** THIN 6 and ENGRAVE 4, all inside the relief boxes (W body Z 17.66, fore edge; B body
  Z 10.04–10.28, fore-outboard band); 11 other gates PASS, 10 controls OK; lay_v01 0, lay_v02 THIN 12 / ENGRAVE 20
  (`gear/run8/a208/F12-A20-NOTE.md`). The lead's measurement (A20.9.1, `rulings/a20/spot_a209_f12.log`): 10 items of
  0.028–0.072 mm² (reader areas; sections up to 0.077) and 0.10–0.14 wide, the residue of the relief cut where it meets
  the leg's outer wall, 0.04–0.28 below the lands (W 0.215 below 17.875; B 0.04–0.28 below 10.32), under the wing or
  belly skin. The slicer lays no bead on any of them (bead cover 0.00; the outer-wall road runs inboard and bridges the
  notches), so no whisker or strand can form. A6 is read from the same G1 roads, so its numbers already include them;
  the B patch is aft-inboard, the items fore / fore-outboard. Nothing is visible at display distance. The gate, the reader
  `f12_a9.py` `e7bd0389` and the air list `a9-air.json` `177a7780` (164 items) are unchanged, with no entries added;
  lay_v01 is rejected (A20.9.2), no build (stop rule 16).
- Next candidate (A20.9.2, not now): `seat_relief` adds per course inside its box the residue `C − opening(C, 0.225)` and
  the grooves `closing(C, 0.15) − C` to the removal, and the F12 reader runs on the CAD legs before slicing (LESSONS line
  staged in `publish/LESSONS-n15-lines.md`).
- F12-SLOTS / F12-LIST on kit/a20 PASS with 3 controls.

**A6 on the shipped G1 (deposited; A20.8.2 disclosures).** `seat_mains.py` 51a7c7ab on lay_v02b wrote the seat JSON;
`bind_inputs.py seat` bound it (C13: G1 `plate_1.gcode` SHA-256 computed at read time, layout, build, host 3MFs N12 P2 /
N15 P1F, reader sha, v / c / dy); `a20_seat.py dep` recomputed all 5 rows from the G1 bytes (`gear/run8/a208/a20-dep.log`).
- **(1) W G-SEAT-HEIGHT[dep] FAIL: WR +0.0347, WL +0.0348** (limit ±0.025; swept = reader, |Δ| 0.0000). Cause: the layer
  grid. The top printed tread course lies at 17.8405 against the land at 17.875, so the leg rises 0.035 until the land
  ring touches. The W leg sits 0.035 deeper; W floats (F3), so the W pin gaps go from 0.380 to 0.345 / 0.415 (≥ 0.050).
  Nothing is visible. Future fix, not taken: raise the W tread 0.035 or phase it to the G1 layer grid.
- **(2) B G-SOCKET-SEAT-A20 FAIL** (C12 contact rays, 0.02 grid, host underside − leg top within 0 … 0.005, tenon buffer
  0.05): BR 0.1012 mm² (253 cells), BL 0.0956 mm² (239 cells), both at the **aft-inboard corner only** (BR X+ and Y−,
  BL X+ and Y+); fore (X−) 0 with min vertical gap +0.0588, outboard 0 with min gap 0.295 (patch map
  `gear/run8/a208/patch/b-patch-map.png`, `b-patch-map.json`, `patch_map.py` `c4276b22`, read with the C12 reader of
  `15067ff4`; `e43ca155` changes only `bound_inputs()` and `cad()` (AST diff), so the C12 functions are identical). The height passes: −0.0201 /
  −0.0202. INSERT passes (air 0.103). The two-plane numbers 0.1057 / 0.1079 of A20.8.2 are superseded by this reader.
- **Lean bound and F3 effect** (A20.8.2(2)): the first leg/host overlap is the tenon top in its socket at 1.44° (fit bound
  atan(0.104 / 4.2) = 1.42°). At 1.44° the B pin moves ≤ 0.028; both B legs leaning: pitch ≤ 0.017°; one leaning: roll
  ≤ 0.061° (0.42 mm wingtip difference over 398.75 mm); bogie fore-aft ≤ 0.30. No lean: pitch 0.0070°, roll 0.0001°.
  Stand margins: gear-to-stand gap ≥ 4.07, G-DAYLIGHT ≥ 1.99 (≥ 1.20). The README tells the owner to hold the B leg
  square until the CA grabs.
- PASS: G-SEAT-HEIGHT[dep] BR −0.0201, BL −0.0202, N −0.0005; G-SOCKET-SEAT-A20 N 3.6544 mm² (X− 1.9292, X+ 1.7132,
  Y− 1.9180, Y+ 1.7244); S-PAD-FLUSH; seat_mains INSERT ×5 (intrusion 0.00000, air 0.103 / 0.104), FIT ×5, LEAD ×5,
  KEY ×5. W contact is report-only: WR 0.0012, WL 0.0016 mm².
- Controls, NEGATIVE CONTROL OK: C-SEAT-V01[dep] ×4 (run_v01 legs −0.346 / −0.368), C-LIP[dep] WR / BR, C-SEAT-XP-OFF,
  C-SPACER-A20, **C-PAD-AIR**, **C-PAD-DEL-FORE**, **C-PAD-DEL-AFT** (toys at the flush twin's plane and shift),
  **C-STALE-JSON**, **C-JSON-ROW**, **C-JSON-G1** (the lay_v02 JSON against the lay_v02b G1).
- A20.7's "every main leg now seats at its land" is replaced by the measured shifts W +0.035, B −0.020, N −0.0005, and
  the B contact at the aft-inboard corner only (A20.8.2(5)). The lay_v01 pitch, stand-gap and daylight numbers
  describe the case not shipped and are dropped (A20.8.4(6)).

**Kit and blend.** `kit/a20` `33d74b7b…` (§2): BYTE-ID on P1A, P2, P3, P1F, STAND and PB-N15 against kit/a19; F13-G1[A20]
and F13-CORE[A20] PASS. Blend `blend/run3/AirbusA380.blend` `6fa05f27…` (run_v02b legs, same build script): on the
reopened file `SUMMARY gate: 9 gates, 13 controls, failing none`, C-DEFAULT-SCENE OK; **G-BLEND-LEGW PASS** (A20.8.4(5)
positive: the 8 saved main-leg whites, Stand and Table, equal the run_v02b body STL facets; WR `5289f035`, WL `f1e2aef6`,
BR `3f037710`, BL `8d7274af`) with C-LEGW-V01 OK (8/8 differ from run_v01) and C-SET-V01LEG OK.

**Deviations (A20).**
- Blend run3 was rendered (`views/A6-stand-n15.png` `eac21dc6…`, `table-side-n15.png` `bae5af13…`; the conductor asked)
  although A20.8.4(5) says the A19 renders stand. The file sha is unchanged by the renders.
- `gate_n15_blend.py`: two message strings raised a TypeError (operator precedence of `+` and `%`) after all checks had
  run; fixed with parentheses, no check changed; the failed run is `blend/run3/gate-blend.run1-typeerror.log`.
  Accepted (A20.9.3).
- C12 floor: the contact band starts at −eps (≈ 2.1–2.3e-5 mm on B, 3.9e-6 on N), the float noise of the seated pose.
- The C-LIP-TRANSIENT, C-PAD-* controls use the reader's toy fixtures that reproduce the challenger's plants (same
  geometry, same predicate), not the challenger's files.
- C13 / C14 binding is done by the wrapper `bind_inputs.py`; the bound files are separate (`gates_cad-bound.json`,
  `seat-mains-bound.json`). The P1F host is bound as the KIT12 Wing-R / Wing-L STLs (`b67f51d8` / `689573d8`) plus the
  P1F `fore.3mf` `7fd2e264`.
- C-SEAT-V01[dep] reads the run7 (unbound) seat JSONs of lay_v01, which predate C13.
- G-TRANSFER-A20 (2) reader fix. The first A20.8 CAD read (`15067ff4`, `gear/run8/a208/r15067ff4/a20-cad.log`) gave
  (2) FAIL with every angle equal to run_v01 and 0 of 26 digests differing: my presence clause also required
  `body/BR-`, `BL-leg__white.stl` among the gates_cad inputs, and `gates_cad.py` never reads them (its B F4 path reads
  `print/B?__white.stl`; body = print is clause (1a)). The clause now requires the 4 print whites (`e43ca155`), which is
  still stricter than C14 as ruled; new control C-BIND-OMIT proves the presence clause. C-STALE-ANGLE is unchanged and OK.
  The dep and selftest were rerun under `e43ca155`: identical lines, the rows JSON byte-identical. Accepted (A20.9.3:
  "what A20.8.3 C14 meant").
- C-LIP[dep] now plants at the run_v02b CAD lip points (`gear/run8/a208/a20-lips.json`: WR (168.325, 29.540), BR
  (184.325, 11.660) z 9.820); the `15067ff4` dep used `gear/run8/a20-lips.json` from run_v02 (WR (167.925, 29.390)).
  Both OK.
- G-BLEND-LEGW was added as the explicit A20.8.4(5) positive (its control C-LEGW-V01).

## 4e. Publish: the repo folder holds only the current model (conductor 22:15)

The staged tree is a delta; after publish the repo `AirbusA380/` must hold only N15's current files.
- **Retire list** `publish/retire-n15.txt`: 53 repo paths to `git rm` before the staged tree is copied over (HEAD `667de65`):
  31 superseded (the 30 N12 gear STLs of plates G1W/G1A that `G1-*.stl` replaces, and `editable-3mf/G1-gear-G1W-G1A-C1.3mf`,
  replaced by `G1-gear-swing.3mf`), 20 unshipped (the 10 `P0-*` proof-plate and 9 `C1-CTL-*` coupon STLs and
  `editable-3mf/P0-fit-proof.3mf`; neither plate is in the N15 kit), 2 stale (`stl/README.txt`, `editable-3mf/README.txt`, which
  describe N12). Computed by `publish/tools/post_publish_n15.py` as every tracked `editable-3mf/` and `stl/` file that the
  staged `stl/parts.tsv` and `editable-3mf/` do not list; each reason comes from the N12 `stl/parts.tsv` plate column.
- **P1F STLs.** The repo `Fuselage-fore-1/2/3.stl` are the N10 body, not the shipped 1Rb. `scripts/n15/printset_n15.py --make`
  extracts the 1Rb P1F from its kit source (`p1f/a17-slice/fore.gcode.3mf` plate 1, G-code `b186e416…` = kit) into
  `publish/stl-n15/`, one file per printed part: `Fuselage-fore-1/2/3.stl` (body), `Fuselage-fore-mouth-pad-R-1.stl` /
  `-L-1.stl` (the F8 removable spar-mouth pads) and `Fuselage-fore-cradle-A-1.stl` / `-B-1.stl` (the A15 removable belly cradle),
  plus the full six-plate `stl/parts.tsv` (51 rows) and `stl/SHA256SUMS`. The P1A, P2, P3 and STAND repo STLs are the kit's plate
  bytes and stay. The README Files bullets now list every `stl/` and `editable-3mf/` file by plate.
- **Post-publish simulation** (`git archive HEAD AirbusA380 aircraft-experts` − retire list + staged tree, 2112 files), log
  `publish/post-publish-n15.log` and `publish/printset-n15.log`: G-POST-TREE, G-LINKS-POST (143 links, 0 missing), G-FILES-LIST
  (stl/ 53 / 53, editable-3mf/ 7 / 7), G-SUMS-POST, G-MANIFEST-POST (the staged manifest verifies in the simulated folder) and G-PRINTSET-N15 (15 plate slots: each slot's non-zero-area triangles equal
  its source project's printed parts one for one) PASS, with C-POST-NO-RM, C-LINK-RETIRED, C-FILES-LEFTOVER, C-FILES-UNLISTED,
  C-SUMS-FLIP, C-MANIFEST-POST-STALE (stl/parts.tsv left as HEAD's), C-PRINTSET-N12-P1F, C-PRINTSET-DROP-CRADLE, C-PRINTSET-SHIFT and C-PRINTSET-LEFTOVER all failing as required.
  Zero-area triangles are dropped on both sides with one test (the G1 alloy STLs the plate loaded hold 4 that Bambu dropped).
- **N15 images first** (conductor 22:30): the README top image is now `views/n15/A6-stand-n15.png` (the N12-era
  `views/stand-ams.png` moves into the N12 section); a stand | table pair (`A6-stand-n15` | `table-side-n15`, all 22 tyres
  down) sits under the N15 summary and at the top of the N15 REVIEW entry. Older images stay in their own sections.
- Kit `33d74b7b…` and blend `6fa05f27…` are unchanged (G-KIT-SHA, G-BLEND-STAGE, G-POST-TREE).

## 5. A10 — NOT ACCEPTED (and the A13 GUI witness)

- A20: `m4/run7` regenerates the projects with G1 = lay_v02b (`G1.3mf`); G-OPEN-PARITY 7/7, G-OPEN 6/6 and CONTROLS 7/7
  NEGATIVE CONTROL OK (`m4/run7/editable.log`); P1F, P1A, P2, P3 and STAND are member-identical to m4/run6.
- A19: G-OPEN-PARITY passes 7/7 and G-OPEN passes 6/6 on the delivered inputs (`m4/run6`, editable_a380.py `4d1a37608585`
  = `72f7dbf6f310` plus the A19 `N15_G1` source override only; G1 = lay_v01 → `G1.3mf` `e222c13a239c`; P1F = 1Rb
  `p1f/a17-slice/fore.gcode.3mf` 8b3f2e9664cf → `P1F.3mf` `ca3c3b1a9980`, member-identical to the m4/run5 `91684783447a`
  (zip timestamps only), as are P1A, P2, P3 and STAND; object 1000 `brim_type` outer_and_inner is carried in its
  model_settings). CONTROLS 7/7 NEGATIVE CONTROL OK, including C-CRADLE-PART-OVERRIDE and C-CRADLE-PART-SLOT (A13).
- The isolated GUI witness on P1F was **not** made, because macOS UI scripting is disabled on this machine (System Events
  automation is refused). Per F14/A10, A10 is **NOT ACCEPTED** without the witness; the A13 GUI witness of the cradle
  project is NOT ACCEPTED for the same reason.
- No workaround was attempted.
- **A19.5 D01:** publish proceeds with A10 NOT ACCEPTED (0 native witnesses). The delivered file is the G-code-only 3MF
  (0 objects, 7 plates of stored G-code; A13 PASS), so printing never re-slices; A10 governs only the editable re-slice
  path. The README carries the ruled owner step: "Before re-slicing any editable project in Bambu Studio 02.09.01.70, open
  it and check P1F: layer 0.12, Arachne, 3 walls, prime tower 45, preheat 10, and the two cradle parts as their own objects
  with their overrides. If any differ, do not re-slice; print `AirbusA380.gcode.3mf`." The owner's running application was
  not scripted, and no owner witness was awaited.

## 6. Physical list — NOT PASS until the owner prints

**Print order (README, staged in `publish/AirbusA380/README.md`): G1, then PB-N15, then P1F.** P1A, P2, P3 and STAND
may print meanwhile.

- G1 first (A5): stock comes out with the strap intact, and the truck swings freely (F1); 10 untapped returns per play
  end per hand (F4).
- PB-N15 (plate 7, A13.4 / A17.2 / A18.4): remove the cradles by hand and photograph K0, K1, K2 and F1 undersides under
  raking light from the same angle. **P1F stays NOT PASS, and is not started, until the photos show on K1 and F1:**
  (i) adjacent roads fused, no open line or rib on the shelves at Z ≥ 0.56; (ii) a visible improvement over K0;
  (iii) the cradle came off by hand, without tools or tearing, leaving no strand ≥ 0.5 mm on the skin. K0 (support off)
  is the photo gate's negative control: it must show open lines or ribs at Z 0.56 where K1 shows none; if K0 prints
  closed, that is disclosed and the P1F release photos become the proof (A17.2). Also photograph the F1 rim line at
  |Y| 5.6–9.0 under raking light (A14.3).
- P1F release photos (A15, A16.5 (2)), same criteria (i)–(iii), after removing the belly cradle by hand: the keel
  underside at X 136–193, |Y| ≤ 6 (A16.1); the rear underside at X 232–257 (A16.2); the chin at X 12–53, with the cradle
  lifting off without touching the nose-gear well. A failure is an owner item; it does not trigger a re-slice here.
- PB-N15 proves the keel (X 152–182) and the fore barrel (X 66–96) only. The chin and rear cradles use the same recipe
  and are proven only by the P1F release photos. K1 backs the 9 A16.1 keel runs at X 160.66–164.71, so the K1 photo does
  not show that class; it is proven by measurement plus the keel release photo (A16.3).
- 22 tyre contacts on the table with no rock (F3, F6).
- The P1F spar-mouth pad or support comes off cleanly, and the spars fit by hand in both directions (F8).
- P1F first 0.6 mm: the keel-end roads lie down without lifting (F9); the keel brim (outer_and_inner, 1Rb) comes off,
  and its removal mark faces the stand. After the support comes off, inspect and photograph the keel first 0.6 mm,
  including the 128.2 mm Z 0.44 keel trace over the Z 0.20 brim (bed X/Y 123.9–167.9, plate lines 28881–28967; §4a):
  no lift, no open line.
- G1 gear inspection: the nose yoke at Z 2.72 (G1 plate line 70354 in the delivered lay_v02b G1; lay_v01 70246, lay_c 70227; 2.380 mm
  whole-width air) is intact and not sagged.
- The model lifts off the stand without scuff or catch (F2).
- G1 stop lands (A19, V01): the trimmed stop lands show as narrow (1.80) lands between the tyres, and each truck still
  stops on its land at both play ends (the 10 returns above).
- D01 owner step (A19.5, in the README under "Print it"): "Before re-slicing any editable project in Bambu Studio
  02.09.01.70, open it and check P1F: layer 0.12, Arachne, 3 walls, prime tower 45, preheat 10, and the two cradle parts
  as their own objects with their overrides. If any differ, do not re-slice; print `AirbusA380.gcode.3mf`."

## 7. Options that won, probe and run list

- **F5 probe.** The real N12 socket probed along its 8.5° key path. Option 1 (P1F untouched, hidden raked key) FAILs:
  the jog to the straight leg is 2.593, so no transition without a visible step.
  - **Option 2 won.** It is a local fixed receiver on the N12 P1F inside the nose box: opening 2.250 × 3.000 for the
    2.050 × 2.800 tenon, old raked cavity filled.
  - Nose gates (`p1f/nose1-a3/nose-gates.log`): G-LOCAL-N, G-INTENT-N, G-FILL-N, G-PWALL-N, G-INSERT-N and G-ONE-BODY
    PASS. The F5 fallback (weld enlargement) was not needed.
- **F8.**
  - Option 1, the m1 enforcer, was suppressed: the sag was unchanged on 5 runs.
  - **Option 2 won**: a modelled removable pad per mouth in m2, added as a normal_part of the P1F object. As a separate 3MF
    object, Bambu drops it to the bed and the paths conflict.
  - The existing support conflict (18.046 mm²) is resolved by the F8 default: the support tower is removed first along ±Y
    on a verified straight path ≤ 6.00.
  - G-MOUTH and G-SPAR-CLEAR (padp2) PASS, 9/9 controls.
- **F9 run list.** The INFO "N15 REPORT runs reaching > 0.80" line in `kit/paths-a380.log` gives 22 runs (Z 0.32: 8;
  Z 0.44: 14). Of those, 18 reach > 1.20 and all 18 are anchored at both ends; N12 has the same 22/18/18.
- **A2.1 stop.** −4.0° body, the first step of the search, passes G-STOP-AIR on all mains:
  - over-travel air 0.234–0.245, hang 0.556–0.647 (G1, `gear/run5/lay_a3/paths-gear.log`);
  - G-COMP passes on the unedited deposit.
  - −4.0 is the bottom of the search, so the −1.50° land stands in as the step before (A2.1). C-over-1.50 on WR and BR
    fails G-STOP-AIR (over-travel air 0.000) and G-COMP (functional 1), NEGATIVE CONTROL OK.
  - −5.0 and −6.0 were also built and sliced (`gear3_o5.0`, `gear3_o6.0`) but not chosen.
- **A8 / A9 / A10 / A12 (the A18 G1 = `gear/run6/lay_c`, built from `gear/run6/run_c994`; A19 replaces it, below).**
  - A8: options a, b and c were rejected as asked; A8.1 `stock_pocket()` was added to `gear_a2.py`. By the A8 stop
    rule, (b) was applied once in `gear/run6/` (§9). A9.1 found the control wrong, not the gate; (c) is withdrawn, and
    C-POCKET-BITE-W on the lay_b WL pocket reads NEGATIVE CONTROL OK (`gear/run6/lay_b/catch-A9.log`).
  - G-CATCH on lay_c (`gear/run6/lay_c/catch-A9c.log`, catch_a5.py `a3fa8ead`): WR, BR and BL are 100 % caught. WL has
    one A8.1 pocket, 12 samples / 0.060 mm long, that qualifies (PASS). 10 controls are OK, plus C-POCKET-BITE-W on lay_b.
  - A9 R1 fbox −3.80 (wall 0.492) passed first; the −3.90 fallback was not needed. R2 is the convex lamp housing with
    the lens hulled to the strut (G-OVH-LAMP 43.93°). R3 is the 45°-bottom wedge fill, u 0–0.85, |v| ≤ 0.81. R4 is the
    W z 12.74 stay-crotch hull web. R5 (WL z 5.66) is a reader datum change only (opening r 0.005). R6: the CHEEK reader
    skips axle stations and checks them separately; C-F12-CHEEK0.80 is re-planted. No B bore-fill was built.
  - A10 R4 per sliver: the final web is zw0 9.94 (print 11.74). G-WEB-R4 reads 0.0319 / depth 0.099 per crescent
    (≤ 0.05 / ≤ 0.12). By sha, only `W{R,L}__white.stl` differ from run_c1014. C-WEB-R4, C-WEB-R4-1014 and
    C-WEB-R4-DEPTH are NEGATIVE CONTROL OK (`gear/run6/run_c994/a9-cad.log`).
  - F12 with the A9 reader (`gear/run6/lay_c/f12-A9-cad.log`, f12_a9.py `e7bd0389`) passes every sub-gate, with
    9 controls OK. G-TAXI passes (width 1.660, d(v0) 0.309) with 2 controls OK.
  - A12 G-WSTRUT (`gear/run6/run_c994/gates_cad.log`, gates_cad.py `d3381489`): WR and WL PASS, band 0.50 high /
    2.400 wide, one section at every station, build.json R4 web/stay as ruled. The as-written rod-only band is INFO
    (3.90 / 3.598). K1–K7 and the three F11.1 controls are NEGATIVE CONTROL OK, 10/10. Every non-WSTRUT line is
    identical to `gates_cad.log.pre-A12`. `CHECK A12-STOP10 PASS` (`gear/run6/run_c994/a12-check.log`).
  - A9.7 visible losses, all disclosed:
    - R1: the land is 0.20 longer aft at z 5.9–6.9;
    - R2: a 0.61-tall underside fairing on the lamp;
    - R3: a flat panel 1.60 wide behind the nose strut;
    - R4: a 0.66 fillet in the stay crotch. A12 adds no visible loss: the front view gains +0.201 mm² at the V apex
      and the side view is identical.
  - Named alternatives, not packed: G1-lay_a3 (stream `e8a0f591`; kit `5ba2efa8`) and G1-lay_b (stream `df61db69`;
    PJ `8becd6c8`).
- **A19 (the delivered G1 = `gear/run7/lay_v01`, built from `gear/run7/run_v01`).** It is c994 plus the A19.2 stop-land
  trim: outside |v| ≤ 0.90 above z 4.58 (fore) / 6.02 (hang), with hang-land tops 6.86 W / 6.62 B. One build; neither
  fallback was taken. Gates, controls and the deposited-set rerun are in §4b. The visible result, on the renders
  `gear/run7/present/close-{W,B}-{side,oblique}-n15.png` and the figure `gear/run7/present/V01-figure.png`: land width 3.64 → 1.80; side face W 2.18 → 0.19, B 3.10 → 1.33.
  The residual side-on land profile is disclosed (A19.7): the W fore fin, 1.28 mm² at z 5.90–6.90 (the over-travel
  bearing face), and the B aft core, 2.33 mm², 1.15 / 1.60 behind the tyre face (W c994 0.23) and 1.80 wide instead of
  3.64; side-visible W 2.18 → 1.80 mm², B 3.10 → 2.40 mm² (lead, tyres only). The shape critic (§6) reads above z 4.30
  W 2.00 → 1.61 mm² and B 3.16 → 2.45 mm², of which the B carrier shelf (z 4.30–6.02 at |v| 1.82, +1.72 above the beam)
  is 1.36 mm² and the recessed fins are 1.61 W / 1.09 B; the fore top stays 6.90 (bearing face). V01 is
  CLOSED-WITH-DISCLOSURE (A19.7 and the shape critic's re-check), conditional on the lay_v01 controls. lay_c is now the named alternative (kit/a18 `a8dc1db8…`).

- **A13–A18 P1F belly finish (the delivered P1F = 1Rb, `p1f/a17-slice/fore.gcode.3mf`).**
  - The owner's 747 C35 lesson (digital support gates are not finish tests) led to Amendment 13: a removable white belly
    cradle, `scripts/n15/p1f_cradle.py::belly_cradle()` (sha `9075d3ab3734`), added as parts of the fore-fuselage object
    (0.24 gap; slicer settings unchanged; no 0.10 band), with G-FINISH, G-CRADLE, D7 and the PB-N15 proof coupon.
  - Cradle as delivered (A15, `p1f/a15-cradle`, cradle.json `8886fc078413`): Ω floor S ≥ 0.385, Ω X 12.0–257.3 with the
    nose-gear well W_N excluded from the chin (2)/(3) rows; Ω 4047.05 mm² (chin 283.88, fore 926.94, keel 1781.47,
    rear 1054.18), two parts Belly-cradle-1 / -2, solid 8493.8 mm³, CAD lateral min 0.532. G-LOCAL-N 0/0.
  - Slices (stop rule 11: at most 3 counted P1F slices): slice 1 (A13, counted, 21:34:09 / 242.38 g / 191); 1R (A15,
    not counted, 21:30:21 / 242.77 g / 191); **1Rb** (A17.1 FB1 / A18.1, not counted: 1R with object 1000
    `brim_type` outer_only → outer_and_inner, the only project change against 1R; in the G-code the brim plus the seven
    internal FVS re-plan courses Z 1.88, 41.48, 41.60, 42.08, 42.56, 42.68, 44.36 and a Z 42.80 order-only change
    (A18.0); against c994 the cradle was also added (A13/A15); 21:30:55 / 242.86 g / 191; file `8b3f2e9664cf`,
    plate G-code `b186e416af92`). FB2 (cradle as its own object) does not slice (Bambu −101 path conflict) and is rejected
    by A18.
  - PB-N15 (plate 7): PB-b, `p1f/pb-b/slice/pb-b.gcode.3mf` (file `dfb16d611f40`, plate `f231d5c02c72`), 0:46:18 /
    8.56 g / 0 changes (cap 1:30:00 / 15.00 g / 0): K0 baseline (support off), K1 keel 0.24, K2 keel 0.12, F1 fore 0.24;
    K1/K2/F1 brim outer_and_inner as 1Rb.

## 8. Deviations (every one disclosed; no threshold, mask or gate weakened)

**(a) Reader changes ruled by the lead (datum fixes, thresholds unchanged).**
- A2.2: G-STRAP and the G-EYE wall are read on the net section.
- A2.3: G-RIM is read on the merged deposit. Rim per tool at the alloy/charcoal edge.
- A2.4: G-PIN takes its first course from CAD (z 2.96). G-SWING excludes only the dilated stop land.
- A3.2: G-EYE and G-RETAIN band registration.
- A3.4: G-CATCH, the stock-caught course 1.76.
- A3.5: the unit-wide AND is split into Rule 1 (F1 first-course set) and G-SAG (F9 rule), plus the seam-gap chain closure
  (≤ 0.10, same chain) with its two controls.
- A3.6: G-SWING excludes the pin at CAD r + 0.12, |v| ≤ 1.04, eye only.
- A4.1: the N z 0.32 hole-caught dab rule (INFO).
- A4.2: nose Rule 1 binds on G1 only.
- A4.3: the G-IDENT datums (now not binding, see §4).
- A6/A7.1: the point-sampled drift reader, split into G-DRIFT-SKIN / G-DRIFT-INT / G-SUP; A7.1 twin-relative bridge
  rule (drift_a6.py `85979653`, the last drift reader change). A7.2 closed list D1–D6, restated by A11 for D3 and D5 (iii)
  (a7_dispo.py `dc1728fd`).
- A8.1: `gear_a2.py::stock_pocket()` (gear_a2.py `9f774673`); the 0.25 catch distance is unchanged.
- A9: R5 WL z 5.66 reader datum (opening r 0.005); R6 CHEEK reader skips axle stations and checks them separately.
- A10: G-WEB-R4 is read per sliver and tightened (area ≤ 0.05 and depth ≤ 0.12 per sliver).
- A12.1: G-WSTRUT excludes the pinned R4 envelope (zw0 9.94, zw1 11.60, r 1.05, rod 0.525) with the rod, and fails if
  build.json differs (gates_cad.py `a16c2d71` → `d3381489`; only `wstrut_gate` and the A12.2 harness change).
- A12.3: the f2_gates bool parse is accepted as a reader defect fix (f2_gates.py `6540fb17` → `49f0fb32`).
  `gates_cad.json` stores numpy booleans as the strings "True"/"False", and "False" is truthy, so C-N12-LENGTHS read
  G-CHROME PASS (BROKEN). `CHECK A12.3-F2-DIFF PASS` (`gear/run6/f2-verdict-diff.log`): only C-N12-LENGTHS G-CHROME
  changes (BROKEN → NEGATIVE CONTROL OK); G-DAYLIGHT dep +2.038 / CAD +2.149 PASS is unchanged.

**(b) Reader changes made by the builder (disclosed here; each has its own control).**
1. **G-SWING / PJ mono_split.** Connectivity split of the one-tool PJ deposit into leg and truck. Before it, the reader
   read 0.000 from one merged region. PJ is now archived, so this is not binding.
2. **G-EYE radial.** The bore ring is read against the deposited pin section inside it, not the CAD pin. This was needed
   so that the A3.6 pin-bump control reads at all. The CAD pin gap is reported alongside: W 0.323, B 0.280.
3. **G-PWALL-N.** A 0.01 closing removes a zero-width boolean slit on the old N12 fillet trace (0 holes; no thin piece
   after the closing). The planted-sheet control stays NEGATIVE CONTROL OK.
4. **G-CATCH / Rule 1 anchors (A5, `gear_a2.py::rule1`).** A stretch caught by the stock is backed but is no longer
   counted as a foot. Feet come only from bite on the immediately prior course, as A3.5 rule 1 is written.
   - The old reader let a caught stretch anchor an uncaught run. That is why C-stock_short (stock 1.00 short) read PASS
     and the control was BROKEN.
   - Result on lay_c (`gear/run6/lay_c/catch-A9c.log`): with the A8.1 pocket datum, G-CATCH passes on all four mains.
     C-stock_short and C-stock130 are NEGATIVE CONTROL OK; so are C-POCKET-FLOOR, -LONG, -FOOT, -BITE-W and -OFF. The
     A8.2 plants are ported by rule to lay_c's WL pocket; the lay_b reading is in `gear/run6/lay_b/catch-A9.log`.
5. **G-DRIFT (A5 → Amendment 6, `drift_a6.py`).** Endpoint matching was replaced by point sampling, with the F11.3
   skin thresholds unchanged (≤ 0.050 / ≤ 0.002, no new mask).
   - Reason: endpoint matching left N15 161,175 / N12 161,169 roads unmatched (`kit/paths-a380.log`, kept as SUPERSEDED).
     Most are roads the slicer splits differently along the same path.
   - Amendment 6 ruled that the point-sampled reader stands, split into G-DRIFT-SKIN, G-DRIFT-INT and the new G-SUP.
     Reader details, disclosed:
     - Classes: SKIN = Outer/Inner/Overhang wall, Top/Bottom surface, Gap infill, Brim (unknown roles → SKIN);
       INT = Sparse, Internal solid, Floating vertical shell, Bridge; SUP = Support*.
     - H is two-way, sampled every ≤ 0.05 including the ends, against any same-course road.
     - Flow (dE) is compared per sample, at the centres of ceil(L/0.10) sub-intervals. The road ends are excluded
       because an end ties at distance 0 with the next road of the chain.
     - Each sample is matched to the nearest same-course road of the same feature role within 0.05. Exact ties go to
       the most parallel road. "Role class" is read as the feature role; a class-level match would let a bridge sample
       borrow a sparse road's flow.
     - Per-road dE sum ≤ 0.002 (skin). Per-sample ≤ 0.0004/mm on INT roads ≥ 1.0 and on support.
     - Wall loops: pieces are stitched end-to-start at ≤ 0.10 and closed at ≤ 1.0. Containment is role-free: a sample
       is inside iff its loop crossing count ≡ wall_loops (3) mod 6.
     - Bridge anchoring is the F8 rule (foot ≥ 0.40 with bite ≥ 0.030 on the immediately prior course at each end),
       walked along the bridge's chain. A chain end is not a foot.
     - G-SUP coverage uses the interface gap course z_k − h − 0.24 (± 0.03).
   - The F11.3 controls still fail under the new reader:
     - C-DRIFT-T0.10 and C-SKIN-0.06 (`kit/drift-a6.log`);
     - BYTE-ID-flip is a byte-identity control and does not depend on the reader (`kit/byteid-n15.log`).
   - Support treatment (A6): support is out of G-DRIFT-SKIN and is held to G-SUP (settings, coverage, feet, material).
   - C-SUP-SET deviation: the ruling's planted change 0.20 → 0.24 cannot be applied, because the P1F object override
     is already top z 0.24. The control plants 0.24 → 0.20 in a copy, which is the same one-key difference.
   - C-DE-3 on the N15/N12 pair is not discriminating, because the chosen road's base already fails on the real FVS
     swap (DISPUTE-8). C-DE-3-SELF (N12 against itself +3 %) is the discriminating read; both are logged.
   - Result (`kit/drift-a6.log`, one full P1F read, drift_a6.py sha `cdf96c35…`):
     - **G-DRIFT-SKIN PASS**: 0 of 412,885 N15 / 413,133 N12 skin roads fail; max H 0.0404 / 0.0345; max dE 0.00023.
     - **G-DRIFT-INT FAIL**: (1) bridges and (3) flow fail; (2) density and (4) containment pass. The identity read is
       N15 392 / N12 349 roads.
     - **G-SUP FAIL**: (1) settings and (3) feet pass; (2) coverage and (4) material flow fail.
     - **G-DRIFT (A6.4) FAIL.** Raft 0/0, towers 317/317 and gap fill 126/122 are equal or counted.
     - Lists and the question are in DISPUTE-9.
   - Controls: all NEGATIVE CONTROL OK except the first C-BR-ANCHOR construction.
     - The first C-BR-ANCHOR deleted the roads under the first foot only. The chain walk then found the next backed
       stretch, so the feet went 4.176 → 3.554 (BROKEN).
     - Fixed construction: delete under each start-side foot the walk finds. Feet (4.176, 3.88) → (0.0, 1.758), NEGATIVE
       CONTROL OK. This is a window rerun at z 11.6–11.8 with sha `683384be…` (`kit/drift-a6-ctl-branchor.log`). The
       gate code is unchanged; the diff is the control block only.
   - S-DRIFT-SELF (N12 against itself) reads 0 on every difference metric: skin 0, INT rows 0, support 0, max H 0, max
     dE 0. Its line reads FAIL only because G-DRIFT-INT (1) anchoring is absolute: 41 N12 bridges are themselves
     unanchored under the F8 rule as read. It is kept as logged (DISPUTE-9).
   - **A7 result** (`kit/drift-a7.log`, one full P1F read with the A7.1 twin-relative bridge rule, drift_a6.py
     `85979653`):
     - G-DRIFT-SKIN PASS (N15 412,885 roads, max H 0.0404, max dE 0.00023);
     - G-DRIFT-INT FAIL ((1) bridges, (3) flow on 268 roads) and G-SUP FAIL ((2) coverage, (4) material); G-DRIFT FAIL;
     - all three are stated as "FAIL as written (A6); every failing row dispositioned by A7.2 D1–D6";
     - S-DRIFT-SELF now PASS (N12 against itself reads 0 and passes INT and G-SUP); C-SPLIT PASS.
     - `CHECK A7.2-DISPO` FAIL (40 rows missed D3 / D5 as first written, DISPUTE-12), superseded by Amendment 11:
       `CHECK A7.2-DISPO-A11 PASS` (520 rows, 0 off-list, 0 missing a condition; `kit/a11-dispo.log`, a7_dispo.py
       `dc1728fd`). S-D3-SELF and R-D3-LEAD PASS; C-D3-B, C-D3-F-AREA, C-D3-F-SEG, C-D3-Z, C-D5-III-B and C-D5-III-C
       are NEGATIVE CONTROL OK.
     - A11 deviations: the S-D3-SELF D3-B line reads the kit difference; the D5 clip is 0.30 + 0.01, corrected once
       after C-D5-III-C read BROKEN in run 1 (`kit/a11-dispo.run1-broken.log`); the D5 (iii) alternative samples every
       0.05, with N12 samples matched within 0.06 (INFO constants line in `kit/a11-dispo.log`). C-D2 and C-D5 (A7,
       unchanged) are also NEGATIVE CONTROL OK.
   - **Disclosure (A7).** One course may sag over ≤ 23.3 mm of lower-belly overhang (D5, run 1). It is visible only
     from below.
6. **G-SOURCE.** 4 zero-area facets that Bambu drops from the WL alloy part are reported INFO. Every other facet matches,
   facet for facet.

**(c) Control constructions fixed (the controls were built wrong, not loosened).**
- C-HUB-WRONG-TOOL now takes the whole first-wheel alloy (r ≤ 1.50). The first construction took only the 0.6 boss face
  inside the seam mask and read 0.9926, BROKEN. The fixed control reads 0.9766 < 0.99, NEGATIVE CONTROL OK.
- C-SAG-TAIL was built off-course, so it failed as an island, not as a tail. It is now planted on course z 5.60 and
  fails as a tail (reach 2.258, length 2.025).
- C-RULE1-FOOT0.20: the clip at v 1.24 left a foot of about 0.40, and the control read PASS (BROKEN). Clipping at
  v 1.06 fails it (foot 0.424 → 0.0), NEGATIVE CONTROL OK.
- C-NB-Z0.56 (F9): the 2.0 road planted as written is shorter than the G-MOUTH sag reader's 4.0 run floor, so it read
  PASSES (BROKEN, kept in `kit/paths-a380.log`; DISPUTE-10). By A8, the 6.0 plant (C-NB-Z0.56-L6.0, G-MOUTH 1 FAIL row on
  the planted road) is accepted, plus the 2.0 twin through the drift reader (`drift_a6.py --zmax 0.68`,
  C-NB-Z0.56-L2-DRIFT); both are NEGATIVE CONTROL OK (`kit/paths-a380-z056.log`, `kit/z056twin/C-NB-Z0.56.log`).

**(d) Geometry and process deviations.**
- F2 fallback 1 (B gland −0.40) and fallback 2 (B bore 2.28 → 2.16, e_b 0.30, g_hang_b 0.30) were taken. The assembly
  deposited B gap is 0.30 (`--g-dep-b 0.30`).
- A2.3 rim compensation: dish −0.053; hub +0.058 main / +0.048 nose. As a result CAD G-RIM reads FAIL by design (dish
  0.265, hub 1.108) and is INFO; the binding G-RIM is the deposited read, 22/22 PASS on G1.
- The F8 pad is a normal_part of the P1F object, not a separate object (see §7).
- The stand gates use the N12 aircraft mass. The N15 gear changes only the undercarriage mass, a few grams.
- A6 reads the deposited G1 tenons against the CAD sockets of the N12 wing and N15 P1F hosts. The host sockets are not
  re-sliced.
- F3 stance is solved on CAD with the deposited gaps.
- G-TAILSTRIKE (A2): the N12 blend-based reader was ported to trimesh. It uses the CAD airframe plus the N12 measured
  deposit gap 0.0556 and is calibrated against the N12 values (§3 A2).
  - The first calibration read FAIL (dh 0 +2.79527 vs +2.52937). The cause was the input, not the reader: the kit-n12
    `__hang__` meshes are the 4.0° stop pose (Kabsch residual 4e-6 about the pin), not the N12 blend's hang.
  - `--calib-blend` now poses the N12 kit tread at the blend-measured hangs and pivots (`blend-read-n12.json`: W 17.70°,
    B 11.97–12.00° about (170.33, 3.519) / (186.85, 3.538)), as the N12 reader did. The calibration CHECK then reads
    PASS with diff 0.00000 at both dh 0 and dh −0.5, and the band ends match N12 (+3.09389 / +3.19121 / +3.28822).
  - The N15 dep and CAD runs are unchanged by this: they use their own hung meshes (fit rms ≤ 0.0005).
- README and REVIEW lines are staged in `publish/`. The repo is read-only for this build.
- PJ-A15 is withdrawn (Amendment 5). The archive now also names the lay_c copy (§2).
- R1 (fbox −3.80) is applied to W only (`--fbox-aft` is W-only): DISPUTE-11 named the W over-travel land.
- The A8.2 plants are ported by rule to the real WL pocket of lay_b and lay_c; the lay_a3 regression reproduces the
  ruled ids.
- catch_a5.py sha history: `e641a3c3` (A8 base read) → `ecf071a3` (A8.2 plants) → `a3fa8ead` (A9.1 C-POCKET-BITE-W; reads
  lay_b and lay_c). The gate code, `gear_a2.py` `9f774673` (A8.1 stock_pocket), is the same in all three.
- A8 (c) is superseded by A9.1 and was never built into the kit.
- C-SPLIT reports the split road total (N15 573,145: every Outer-wall road counted as its two halves) against the
  unsplit 412,885; the verdict, failing counts and max H are compared.
- R4 history: zw0 10.34 (run_c) → 10.14 (run_c1014) → 9.94 (run_c994, A10). Only `W{R,L}__white.stl` differ between
  the last two rungs (sha).
- Body-copy identity: A9-IDENT shows the B units and the 4 stocks of run_c are sha-identical to run_b (18/18). CAD
  controls are reused from `run_a3_cadctl`, and the daylight read from run5 (B STLs sha-identical).
- The a9_cad read ran beside the A7 drift read (a CAD reader and a deposited reader at once). It is a mesh-only read.
- thick() bisects the inward offset (same max-inscribed diameter; `CHECK THICK-EQUIV PASS` 7.9e-06,
  `gear/run6/thick-equiv.log`); the F12 reader uses air v2; F12-A10 (W z 11.6–13.6) was added for the A10 web.
- G-TAXI was implemented late; its depth is read against the deposited strut front.
- The reader queue was reordered so only one deposited reader ran at a time. The plants run was stopped during the
  retired G-IDENT controls; the N plants were rerun with `--only`.
- f2_gates and C-N12-LENGTHS ran late (after the CAD re-gate), then again with the A12.3 parse fix.
- Editables were regenerated in `m4/run3` with G1 = lay_c.
- G-WSTRUT (A12): the pinned-envelope datum; the three F11.1 controls were rebuilt on the run_c994 args and re-read
  with `d3381489`; the run_a3 readings with `a16c2d71` are kept as SUPERSEDED. K3 reads band 3.40 high / 2.650 wide with
  2 sections at z 10.45–10.85. The lead's table lists fore-aft 2.30 / across 2.65; the 2.30 fore-aft station is inside
  the band read, so the line prints the band (FAIL on height, width and sections).
- The stand chain (mk_gear15, stand world, G-LIFT, G-TAILSTRIKE, the alt310 / g040 controls) and the F14 renders were
  rerun on run_c994 in `gear/run6/stand` and `gear/run6/present`.

**(e) A13–A18 belly finish: reader and process deviations (each disclosed; no threshold, mask or gate weakened).**
- A13 cradle first build followed the written Ω definition (3458.18 mm², the ruling's estimate was about 1902); it was
  superseded by the A15 cradle (4047.05 mm², the lead's V2 value).
- The C35 audit venv was deleted externally after the slice-1 reads; the finish readers moved to `n13/gear/venv` and the
  c994 calibration was re-run first (`finish/cal-c994-vp/calib.log`, every audit row within 0.01).
- cradle_gate canvas extended to X 5–265, |Y| ≤ 25 so G-CRADLE (1)–(3) cover the A15 Ω (it was blind at X < 41 and
  X > 236; `cd1aeb5c` → `77b43d8f` → `b8b91fc4`). A16.4(a) regression: clause-1 off old 2758 / new 2612, 146 old-only all
  at X 41–43 / 234–236 each inside a lower permanent road the old canvas excluded (0 unexplained;
  `finish/a16/reg/canvas_diff.json`).
- c1dispo parse ceiling = max(5.45, max sample z + 0.01) with a COVERAGE FAIL line if any sample is unread
  (`8d8225ff` → `382cdcf3`, coverage only).
- c1dispo performance fix (A18 queue, `382cdcf34b1e` → `0ac96ca0653b`, no metric change). The lead's strip port
  recomputed the three support unions (Pa∪C3∪C2, Pa∪C3, Pa∪C2) for every sample. On the 88 681 C-FIN-GAP36 samples
  (24× the 3 646 on 1Rb), the first C-D-GAP36 run spent 98 % of its time in GEOS unary union with the OverlayNG snapping
  fallback. It was still running after 37 min with nothing logged, and the estimate was over 5 h. It was progressing,
  not looping. It was killed, and the unions are now computed once per course j from the same inputs with the same
  operations. A `PROGRESS` line goes to stderr every 5 000 samples.
  - Identity proof: the 1Rb read was rerun with the fixed reader (`finish/a18/cradle/reg/c1dispo-1Rb-fix.json`). Every
    JSON key except `seconds` and `script_sha` is identical, including all 3 646 rows and every verdict line
    (843.7 s → 560.0 s).
  - The binding 1Rb read stays the `382cdcf3` one. C-D-GAP36, C-D-RIM, C-D-INT and C-TRUNC545 ran with `0ac96ca0`.
    C-D-GAP36 took 763 s; its D(ii) FAILs with u_c max 0.6531, 30 688 samples > 0.33 and a 41.60 chain.
    `finish/a16/c1dispo_a16.py` (C-D-RIM-A16) is unchanged.
- Sag screen invocation on 1Rb (INFO only; a proximity screen, not a finish test per C35 / A13). The queue first ran
  `../brief/sag.py` on 1Rb without `--top-gap 0.24`, so it used the header support gap 0.12 (window 0.34) instead of
  the P1F object's 0.24 (window 0.46) used for c994 and N12: 20 runs on 2 courses (`finish/a18/p1f/sag/1Rb.txt`).
  Rerun like-for-like with `--top-gap 0.24`: 0 failing runs (c994 0, N12 5), support-dropped control 8 runs on
  2 courses (`1Rb-tg024*.txt`). At the 0.34 window c994 reads 32 runs on 3 courses (`c994-tg012.txt`), so 1Rb is not
  worse in either window. No gate binds on this screen.
- g_pb_ident single-object label fix (`84b68765` → `f7e62745`; PB-N15 read unchanged). G-PB-IDENT stays FAIL and is
  disclosed (A16.3); G-PB-BACK binds in its place. pbwall/pbback are ported to 1Rb; K1/F1/K2 are carried by identity
  (G-PB-b-IDENT PASS, C-PB-b-IDENT OK).
- `layout_a380.py::proof_plate` seg_meta edit for PB-b (`2f63a3e47e36` → `756601e94155`): only model_settings differ
  (K0 enable_support 1 → 0; K1/K2/F1 brim_type outer_only → outer_and_inner; `p1f/pb-b/diff_pb.log`).
- `editable_a380.py` `72f7dbf6f310`: N15_P1F override plus two new controls (C-CRADLE-PART-OVERRIDE, C-CRADLE-PART-SLOT).
- The frozen D7 wrapper `finish/a16/d7_drift.py` (`8a425accf035`, drift_a6 `85979653ffa7`, a7_dispo `dc1728fdafe2`)
  hard-codes the label "1R"; the A18 stream it reads is 1Rb (`finish/a18/d7/`). Its C-D7-OUT named site (the A15.4
  re-site, a z 0.20 D6 row) is NO SITE and is not used; C-D7-OUT is the A17.5 adopted run rule (up to 5 tries).
- C-CLASS-BRIM: A17.1 requires the A13.3 control as written (L ≥ 1.0); the frozen d7 picks the longest keel-brim
  candidate, and the chosen L is checked by `CHECK C-CLASS-BRIM-L` in the A14 item.
- D-BRIM (A17.1): the frozen drift reader has no D-BRIM hook, so `finish/a18/dbrim/dbrim_dispo.py` records every failing
  SKIN road of the same frozen analysis (a patched `drift_a6.analyze` wrapper; the reader code and thresholds are
  unchanged, sha-asserted) and maps each to D-BRIM only if its role is Brim, z 0.20, and every carrying sample is in the
  keel box X 140–196, |Y| ≤ 8; the recorded counts must equal the full read's G-DRIFT-SKIN counts.
- F9 scope (A18.2): `paths_a380.py --f9-scope` judges aircraft roads only; cradle roads stay backing. The A18.2 sanity
  count (aircraft roads in the excluded set) reads 0. C-NB-1R on the scoped reader reads 3/8/12 (unscoped, as the lead
  read it, 3/8/13).
- G-LOCAL-1Rb FAILs as written (153 FVS roads on Z 1.88 / 41.48–44.36 fail dE, max 0.028; H max 0.0290 / 0.0228, all
  ≤ 0.050), so by A18.3 (3) nothing carries from 1R and the binding set is re-read on 1Rb.
- C-NB-Z0.56 as written (the 2.0 road) stays BROKEN (A8); C-NB-Z0.56-L6.0 and the 2.0 drift twin are the ruled controls.
- C-SPLIT reads as coded (DISCLOSED, see §8 (d)).
- The frozen `a7_dispo.py` (`dc1728fdafe2`, unchanged, stop rules 5 / 9 / 15) crashes in `a11_main` on a `--zmax`
  partial read whose bun / banch list is empty. Its `byz` lambda returns `[]` instead of a dict, at a7_dispo.py:770.
  - This hits only the partial twin reads: the C-D-BRIM twin, base032, the z056 twin and the D-BRIM records. It is
    after the main stage, whose skin, INT, G-SUP and control lines are complete. The full 1Rb read exits 0.
  - `dbrim_dispo.py` (now `76effc6b1268`) catches only that post-main exception, prints it as an INFO A11ERR line,
    and adds the skin road counts to the record line.
  - The base032 skin counts equal the full read's: 38 / 43.
- The A14 collator `finish/a18/a14_gates_a18.py` counted the "CALIBRATION PASS" summary as a 20th CALIB row, so it
  printed a false `CHECK G-FINISH-CALIBRATION FAIL 19/20`. It now counts only lines beginning "CALIB ". This changes the
  count only; the reader is untouched.
- `stage_n15_a18.py` inserts the N15 REVIEW block above the newest existing candidate (REVIEW.md is newest first),
  instead of appending it at the end.
- The ruling's A18.3 text names "15 keel-flank bridge rows at Z 0.32" for 1R. The frozen 1R record
  (`finish/a16/d7/drift.json`) holds 12 banch rows at z 0.32, X 146.5–182.7, in both its `banch` and `banchA6` lists.
  The range matches the ruling's. On 1Rb, `banch`, `banchA6` and `banch12` hold 0 at z 0.32.
- The A18.3 text says C-D3-F-AREA / C-D3-F-SEG find no site. That was true on 1R. On 1Rb both find the z 42.56 FVS site
  and read NEGATIVE CONTROL OK. The gates.log tag "DISCLOSED BROKEN" applies only to the 1R copies.

**(f) A19 (V01, D01, D02): deviations and builder interpretations (each disclosed; no threshold, mask or gate weakened).**
- C-TRANSFER-BUMP as first ruled (a 0.10 cube) adds exactly 0.001000 mm³, which equals the G-TRANSFER (i) limit
  (≤ 0.001). It passes, and its line is kept verbatim. A19.7 restates the control as a 0.12 cube (0.001728 mm³); that run
  at the same site fails as required. The limit is not changed.
- G-G1-LOCAL zones: A19.3 gives the dilation (0.50 in u and v) and z ≥ 4.25 but not the base box. The builder used the
  c994 land footprints from `run_c994/build.json` (fore and hang) at |v| ≤ 1.82. The gate FAILs (H 0.0304), so the
  FAIL branch (full set rerun) applies whatever the zone; the definition does not decide a verdict.
- G-IDENT[G1] on lay_v01: an earlier working note said the lines were byte-identical to lay_c; they are not. The zone diff
  (`a19_gident_diff.py`, `gear/run7/g-ident-diff.log`) is FAIL-as-written: 19 differing sites in the zones. One new
  failing sub-clause: BR deep-void wall min 0.395 (< 0.40; lay_c 0.403) at z 5.84, (u 0.814, v −1.354). It lies below
  the hang-land trim height z 6.02, where the CAD is unchanged, and its mirror at v +1.352 stays 0.403: a 0.008 seam
  shift (A19.7). BR already FAILed G-IDENT on H. G-IDENT is non-binding since A5, and the verdicts are unchanged; A19.7
  rules it not a blocker.
- F12-SLOTS / F12-LIST in `f12_a9.py` read hard-coded top-level `kit/*.log` files (a pre-a18 kit). They were re-read on
  kit/a19 with the same clauses and 3 new controls (`a19_slots.py`). `f12_a9.py` is unchanged.
- A9-IDENT and A10-IDENT compare against run_b / run_c1014, so they FAIL as written on any A19 alloy change.
  A19-IDENT (against run_c994, with control C-A19-IDENT) dispositions them; it adds no threshold.
- G-LIFT dep reads the run_c994 gear STLs in the deposited position (CAD-based, not G1 G-code). G-TRANSFER carries it
  over with the stand chain; it was not rerun on lay_v01.
- G-STOP-AIR-P is a builder-implemented strengthening requested by the conductor after the challenger's C07 (not yet
  ruled). It adds a presence predicate in front of G-STOP-AIR and moves no threshold; the presence floor is the gate's
  own 0.002 mm² weld-overlap threshold. It lives in its own script, so the A2 reader sha in the earlier evidence is
  unchanged. It binds only if the lead accepts it.
- `present-cams.json` stores identity matrices for the close-* cameras, so the A19 renders rebuild those cameras with
  present_a380's own construction. CAM-MATCH: the c994 renders equal run6 to 0 px on all 4 cameras.
- D02 registered in neither declared protocol (v1 and v2; no v3 by declaration). It is DISCLOSED-FAIL per A19.5, and
  G-DAYLIGHT stays on the N14 camera. Three F2 controls that read no camera are carried with their sources (builder
  interpretation).
- controls_gear plants on lay_v01 run with `--only` over every plant except `ident` (`gear/run7/queue_c.sh`). The
  G-IDENT plant controls were retired by Amendment 5, and the lay_c run was stopped during them, so lay_c has no
  result for them either. The first A19 plants job (27809) was SIGSTOPped at swap 24.7 GB before it wrote a line and
  then ended; it was rerun, not resumed.
- Resource guard (conductor 14:18): the q3 stand chain and the A19 controls run under the conductor line (resume at
  swap < 16 GB, mem free ≥ 50 %, disk ≥ 10 GiB; re-pause the newest job at swap > 16 GB or mem free < 30 %).
  `gear/run6/q3/monitor2.sh`, `trackA2.sh` and `trackB2.sh` replace monitor/trackA/trackB with the same commands and
  env. glift dep 59768 and world cad 75403 kept running across the swap, so their exit codes are not observable: each
  script's own last line (`EXIT` / `WORLD-DONE`) is recorded in `gear/run6/queue_g.log` instead.
- `seat_mains.py` `b9c67c76` → `51a7c7ab` is a speed fix only (conductor 19:30 / 19:45), with no gate, threshold, input or argument changed. Two changes:
  - The swept footprint fp(z), the union of the seated leg sections at or above z, was built as a running union. On the deposited WR leg it grew to about 4.7 M vertices through GEOS snap retries, and one read took 9760 s. The reader now keeps the section list: intrusion = area of the union of the per-section clips with the host plane, and air = the minimum section-to-host distance. These are the same quantities.
  - The KEY `contains` now uses a prepared polygon. It is the same predicate.
  - Identity regression: the new R9a WR lines 4–10 (tenon INFO, CAD INFO, the five G-SOCKET lines) are byte-identical to the original R9a after masking the two `(N s)` timing fields (sha 86b57a92 both; `gear/run7/seat/prof/wr-{ref,new}.4-10.txt`). A read now takes 6–15 s.
  - The original R9a (in the WR controls) and R9b (stopped in the BR CAD read) were killed; their logs are kept in `gear/run7/seat/{a,b}-orig/`, and the profile is in `gear/run7/seat/prof/`.
  - The seat phase ran under guard3 (conductor 18:38; `gear/run6/q3/monitor3.sh`, `g3start.sh`, `trackA5.sh`, `trackC6.sh`).
- `editable_a380.py` `72f7dbf6f310` → `4d1a37608585`: a `N15_G1` source override only (2 lines).
- Script changes, all ruled:
  - `upright_a380.py` → `7d9d182f2c60`: the A19.2 trim only (defaults).
  - `gates_cad.py` `d3381489242e` → `be039a5cfca5`: the A19.3 sampled F4 reader only (`V_SAMPLE` |v| ≤ 0.80, set reported
    in each G-HANG line). On run_c994 it reproduces the ruled c994 angles exactly (`INFO A19.3 … regression`,
    `gear/run7/a19-cad.log`). `wstrut_gate` and every other gate function are unchanged.
  - `f12_a9.py` is unchanged.

## 9. Fallbacks taken (in written order)

- F2: fallback 1 (B gland −0.40; CAD chrome B 4.157 → 3.757 at that step). Then fallback 2 (B bore 2.16, e_b 0.30, g_hang_b 0.30;
  the 2.20 step fails CAD 40.48). G-STAND dep 40.60 / CAD 40.52.
- F5: option 1 failed (jog 2.593), so option 2 (receiver) was taken. The weld fallback was not needed.
- F8: option 1 (enforcer) was suppressed, so option 2 (pad) was taken. The support conflict uses the default straight
  removal path.
- A2.1: −4.0° body (first step).
- A2.2:
  - fallback 1 (eye OD +0.06 / +0.18) and fallback 2 (0.16 process) were both exhausted → DISPUTE-3;
  - A3.1 strap foot ±1.22 up to z 2.110 W / 2.150 B was ruled and built: Z_FOOT 2.1105 / 2.1497.
- A2.3: rim compensation.
- A3.2: W crown |v| ≤ 0.45 at z 4.40–4.64 passed first, so the 0.84 fallback was not needed.
- A3.5 nose yoke: the hull passed G1 Rule 1. The yoke |Y| 1.49 fallback was built (`run_a3y149`) for the then-open N
  G-SAG; it gave no change and is not used (DISPUTE-6 → A4.1).
- A4.3 → A5: G-IDENT stop rule 3; PJ-A15 withdrawn.
- A8: on lay_a3, G-CATCH passed by A8.1 pockets but C-POCKET-BITE read BROKEN, so by the stop rule (b) was applied once
  in a fresh `gear/run6/` (run_b, `--stock-aft −0.06`; a rebuild with 0 reproduces run_a3, 38/38 STL sha). On lay_b
  C-POCKET-BITE was still BROKEN, so the FAIL stood for the owner. A9.1 then ruled the control wrong, not the gate:
  C-POCKET-BITE-W replaces it, (c) is withdrawn and lay_b is the G1 base.
- A9: R1 −3.80, R2 (lamp hull) and R3 (u 0–0.85) passed first; the R1 −3.90 fallback was not needed.
- A9 R4 / A10 web ladder: zw0 10.34 (0.0903 per crescent) → 10.14 (0.0560) → DISPUTE-13 → A10 9.94 (0.0319 / depth
  0.099). A10 stop rule 8 (9.84) was not needed.
- A12 stop rule 10 did not fire (`CHECK A12-STOP10 PASS`).
- A13: slice 1 G-FINISH FAIL → fallback (b) not taken (A14: it reaches only 4.45) → DISPUTE-16 → A15 cradle and slice 1R
  (not counted).
- A14.5 / A15: G-CRADLE (5) restated on the stacked courses (option A, no geometry change); (1) clause 1
  FAIL-dispositioned under A15.4 / A16.2.
- A17.1 FB1 (1Rb, keel brim outer_and_inner) taken; FB2 (cradle as its own object) does not slice. Stop rule 14 note
  OWNER-14 superseded by A18 (P1F = 1Rb).
- A17.2 / A18.4: PB-b (K0 support off; brim as 1Rb), the one PB re-slice; no blocker variant needed.
- Stop rule 15 (A18, final): no DISPUTE, amendment or P1F re-slice after A18.

## 10. DISPUTEs

| DISPUTE | Subject | Ruling |
|---|---|---|
| 3 | A2.2 strap centre-bead end voids; W eye crown void | Amendment 3 (A3.1 strap foot; A3.2 W crown narrowing). Eye box 1.22 rejected |
| 4 | G-PIN z 2.84 sliver; course 1.76 over the stock; unit-wide AND | Amendment 3 (A3.3 pin flat 2.82; A3.4 stock catch; A3.5 two rules + seam-gap fix) |
| 5 | G-SWING B pin/bore bearing | Amendment 3 (A3.6 exclusion at CAD r + 0.12 with controls) |
| 6 | N z 0.32 dabs; PJ N Rule 1; G-IDENT residuals | Amendment 4 (A4.1–A4.3) |
| 7 | G-IDENT after A4.3 | Amendment 5 (G-IDENT FAIL final; PJ-A15 withdrawn; A1 on G1 only) |
| 8 | G-DRIFT (F11.3): support re-route and near-nose permanent roads outside the masks with the mesh unchanged | Amendment 6 (point-sampled reader stands; G-DRIFT-SKIN / G-DRIFT-INT / G-SUP) |
| 9 | A6 G-DRIFT-INT (1) bridges, (3) flow; G-SUP (2) coverage, (4) support flow; N12's own 41 unanchored bridges | Amendment 7 (A7.1 twin-relative bridge rule; A7.2 closed list D1–D6; G-DRIFT-INT / G-SUP stay "FAIL as written") |
| 10 | G1 G-CATCH course 1.76 beam-end corner (WR 0.180 / BR, BL 0.380 uncaught); C-NB-Z0.56 as written | Amendment 8 (A8.1 stock_pocket; options a, b, c rejected as asked; C-NB-Z0.56 L6.0 plus the 2.0 drift twin) → (b) by its stop rule → Amendment 9 (A9.1: the control was wrong; C-POCKET-BITE-W; lay_b is the catch base) |
| 11 | A12 F12 FAIL as written: R1 W over-travel land wall 0.292, R2 N lamp ears / wedge, R3 N door/strut wedge | Amendment 9 (R1 fbox −3.80, R2 lamp hull, R3 wedge fill u 0–0.85, R4 stay-crotch web, R5 engrave datum, R6 cheek reader) |
| 12 | A7.2 D3 38 disc rows and D5 runs z 3.20 / 3.92 (iii) miss their condition; C-D3 BROKEN (+5 % on one road moves the disc +1.539 %) | Amendment 11 (D3 restated: bridge rows per area against the course median, other rows r 5.00 disc clipped at the box, near-zone course sum ±1 %; D5 (iii) short-chain alternative; C-D3 retired; stop rule 9). `CHECK A7.2-DISPO-A11 PASS` |
| 13 | R4 web ladder exhausted (10.34 → 0.0903, 10.14 → 0.0560 per crescent) | Amendment 10 (per crescent; final zw0 9.94; G-WEB-R4 adds depth ≤ 0.12; C-WEB-R4-1014, C-WEB-R4-DEPTH) |
| 14 | G-WSTRUT W FAIL on every R4 rung (band 3.90 high / 3.598 wide from the gland collar plus the R4 web stations 9.95–11.35) | Amendment 12 (pinned R4 envelope excluded with the rod; as-ruled build.json assertion; K1–K7; f2 parse fix accepted; stop rule 10). `CHECK A12-STOP10 PASS` |
| 15 | G-CRADLE (5) conflicts with the A13.1 cradle solid | Amendment 14 (option A: (5a)–(5c) on the stacked courses; (1) at the bead centreline; stop rule 12) |
| 16 | Slice-1 G-FINISH FAIL on classes A13.1 does not reach (chin, rear, keel S 0.34–0.44, (3) counts, (4) cell flips) and G-CRADLE (1) clause 1 | Amendment 15 (Ω floor S ≥ 0.385 with G-FLOOR; Ω X 12.0–257.3 and W_N; (4) 2-px floor; D disposition; slice 1R; stop rule 13) |
| 17 | 1R misses at sites that follow the A15 text (keel N45, rear rim D(i), G-PB-IDENT, reader fixes) | Amendment 16 (keel bounds; rim sup ≥ 0.335; G-PB-BACK; reader regressions; stop rule 13 closed; keel/rear release photos) |
| A6 (conductor 19:45) | G-SOCKET INSERT / LEAD / SEAT FAIL on WR, WL, BR and BL (FIT FAIL W): the flat shoulder top meets the host inboard edge 0.49 W / 0.35 B below the land, so the tenon does not seat. N passes. F6 fallback 2: never cut a host or change a tenon | Amendment 20 (G1 seat relief + W tenon dy −0.059; stop rule 16) and A20.8 (lay_v02b shipped, A6 DISCLOSED-FAIL; C10–C14 readers) |
| F12 on lay_v02b (A20.8, builder note `gear/run8/a208/F12-A20-NOTE.md`) | F12-THIN 6 / F12-ENGRAVE 4 inside the A20 relief boxes, a new FAIL class after stop rule 16 | A20.9: lay_v02b ships, F12 DISCLOSED-FAIL (unprinted cut residue, no bead, no A6 or appearance effect); lay_v01 rejected; A20-IDENT PASS as ruled; **final ACCEPT** |
| OWNER-14 | A17 keel brim: FB1 1Rb F9 FAIL on one cradle-infill tail (z 0.32, chain 607, len 2.234); FB2 does not slice (Bambu −101 path conflict) | Superseded by Amendment 18, not asked (`finish/a17/OWNER-14.md` kept): P1F = 1Rb; F9 judges aircraft roads only; one frozen D7 / drift / A11 read on 1Rb; stop rule 15 (final) |

## 11. Paths

All under `n15/build/` unless noted.

| What | Path |
|---|---|
| This report | `REPORT.md` (backups `gear/run8/REPORT.pre-A20.md`, `gear/run7/REPORT.pre-A19.md`, `REPORT.md.pre-A18`, `REPORT.md.pre-A12` and earlier) |
| Gate log (every gate followed by its controls; per-item map at the end) | `gates.log`, written by `scripts/n15/gates_log_a20.py` (A20 port of gates_log_a19.py; A20.9 tags on F12 and the A20-IDENT site diff; pre-A20.9 copies in `gear/run8/a209/docs/`) |
| Progress log | `PROGRESS.md` |
| Packed kit (A20; 6 + 1, P1F = 1Rb, G1 = lay_v02b) | `kit/a20/kit-n15.gcode.3mf` with `kit-n15.sha256` (`33d74b7b…`), `budget-n15.log`, `f13-a20.log`, `kit-gates-n15.log`, `byteid-n15.log`, `byteid-a19.log`, `pack-n15.log` (pack script `scripts/n15/kit/pack_a20.sh`) |
| Superseded A19 kit (G1 = lay_v01) | `kit/a19/kit-n15.gcode.3mf` with `kit-n15.sha256` (`8646d0d4…`), `budget-n15.log`, `kit-gates-n15.log`, `byteid-n15.log`, `byteid-a18.log`, `pack-n15.log` (pack script `gear/run7/stand/pack_a19.sh`) |
| Superseded kits | `kit/a18/` (`a8dc1db8…`, G1 = lay_c; pack script `scripts/n15/kit/pack_a18.sh`), `kit/c994/` (P1F = m-padp, pre-cradle), `kit/a18pre/` (pre-pack budget read) |
| Named alternative kit (G1 = lay_a3) | `kit/kit-n15.gcode.3mf` |
| Delivered G1 build and reads (A20: seat relief) | `gear/run8/run_v02b/` (`build.json`, `gates_cad.log`, `gates_cad-bound.json`, `a9-cad.log`), `gear/run8/lay_v02b/` (`G1/`, `paths-gear.log`, `catch-A20.log`, `stop-air-p.log`, `f12-A20.log`, `f12-slots-a20.log`, `g-taxi.log`, `g-source.log`, `controls-gear-*.log`, `PJ-A15/`), `gear/run8/v02b/g1-local-a20.log`, `gear/run8/{land-v-dep,g-ident-diff-a20}.log`; A20.8 readers and outputs `gear/run8/a208/` (`a20-cad.log`, `a20-dep.log`, `a20-selftest.log`, `seat/`, `seat_v02/`, `patch/`, `F12-A20-NOTE.md`, `f12-v02.log`, `blend3/`); the v02 comparison build `gear/run8/run_v02/`, `gear/run8/lay_v02/`; staged G1 STLs `gear/run8/publish-a20/stl/`; first A20 CAD reads `gear/run8/a20-cad.log`, `gear/run8/v02b/` |
| Superseded A19 G1 build (V01: CAD, gates_cad, A9 CAD, F4 controls) | `gear/run7/run_v01/` (`gates_cad.log`, `a9-cad.log`, `build.json`), `gear/run7/run_v01_f4ctl/`, `gear/run7/ctl/`; A19 CAD gates `gear/run7/a19-cad.log`; A19-IDENT `gear/run7/a19-ident.log` |
| Superseded A19 G1 slice and deposited reads | `gear/run7/lay_v01/` (`G1/`, `paths-gear.log`, `catch-A19.log`, `f12-A19.log`, `f12-slots-a19.log`, `g-taxi.log`, `g-source.log`, `controls-gear-*.log`, `PJ-A15/`); `gear/run7/g1-local.log`, `gear/run7/land-v-dep.log`, `gear/run7/g-ident-diff.log`, `gear/run7/yoke/`; staged G1 STLs `gear/run7/publish-a19/stl/` |
| A18 G1 (now the named alternative; stand chain base) | `gear/run6/run_c994/` (`gates_cad.log`, `a12-check.log`, `build.json`), `gear/run6/lay_c/` (`G1/`, `paths-gear.log`, `catch-A9c.log`, `controls-gear-*.log`, `g-source.log`, `budget-g1pj.log`) |
| Archived PJ-A15 ("white rehearsal, not a proof") | `gear/run5/lay_a3/PJ-A15/`, `gear/run6/lay_c/PJ-A15/` |
| Catch base and C-POCKET-BITE-W | `gear/run6/lay_b/catch-A9.log` |
| Stand, lift and tail-strike reads with the N15 gear | `gear/run6/stand/` (`world-{dep,cad}/world.log`, `glift-{dep,cad}/glift.log`, `ts/tailstrike-{dep,cad}.log`) |
| Seats and tracks (A20, shipped G1) | `gear/run8/a208/seat/seat-mains.log` (all 5 units on lay_v02b / run_v02b, seat_mains 51a7c7ab; bound JSON `seat-mains-bound.json`), the A20.8 seat readers `gear/run8/a208/a20-dep.log`, the B patch map `gear/run8/a208/patch/`; the lay_v02 JSON (C-JSON-G1) `gear/run8/a208/seat_v02/` |
| Seats and tracks (lay_v01, the A6 FAIL that led to Amendment 20) | `gear/run7/seat/a/seat-mains.log` (WR, WL, N) and `gear/run7/seat/b/seat-mains.log` (BR, BL): seat_mains on lay_v01 / run_v01, split by `--units` (a stopped serial start is kept in `gear/run7/seat/serial-stopped/`; the pre-perf-fix runs are in `gear/run7/seat/{a,b}-orig/`; the regression and profile are in `gear/run7/seat/prof/`; the cause diagnostic is in `gear/run7/seat/diag/diag_mains_cad.{py,log}`) |
| F14 renders (Workbench, shadows off) | `gear/run6/present/` (`A6-stand-{n15,alt310}.png`, `table-{side,front}-n15.png`, `table-side-alt310.png`, `close-{N,W,B}-{side,oblique}-{n12,n15}.png`, `present-cams.json`) |
| P1F re-slice, near-bed, mouth, nose, drift and support reads | `p1f/m-padp-slice/`, `kit/paths-a380.log`, `kit/paths-a380-z056.log`, `p1f/gmouth/padp2/mouth-gates.log`, `p1f/nose1-c994/nose-gates.log`, `kit/drift-a6.log`, `kit/drift-a7.log`, `kit/a7-dispo-full.log`, `kit/a11-dispo.log` (A5 reads `kit/paths-a380-drift-A5*.log` superseded) |
| A10 projects (G-OPEN, G-OPEN-PARITY; P1F = 1Rb, G1 = lay_v02b) | `m4/run7/` (`editable.log`); earlier `m4/run6/` (G1 = lay_v01), `m4/run5/` (G1 = lay_c) and `m4/run3/` (c994 P1F) superseded |
| F2 gates and the A12.3 parse-fix diff | `gear/run6/f2-gates.log`, `gear/run6/f2-verdict-diff.log` |
| A19 renders and the V01 figure | `gear/run7/present/` (`close-{W,B}-{side,oblique}-{c994,n15}.png`, `V01-figure.png`, `fig-v01.log`, `present-a19-cams.json`) |
| D02 owner-camera refit (A19.5) | `d02/` (`D02-RESULT.md`, `DECLARATION.txt`, `DECLARATION-v2.txt`, `d02-gates.log`, `f2-gates-d02.log`, `fit1/`, `fit2/`) |
| N15 display blend (§4c, §4d) | `blend/run3/` (`AirbusA380.blend` `6fa05f27…`, run_v02b legs; `gate-blend.log`, `ctl-default-scene.log`, `render.json`, `views/`; the TypeError first gate run `gate-blend.run1-typeerror.log`; G-BLEND-LEGW `gear/run8/a208/blend3/leg-whites.log`); A19 `blend/run2/` (`AirbusA380.blend` `515b36dc…`, `gate-blend.log`, `ctl-default-scene.log`, `render.json`, `views/`), `blend/p1f-1Rb/`, `blend/repo-digests-ev.json`; scripts `scripts/n15/blend/`; run1 rejected (`blend/run1/gate-blend-v2.log`) |
| Model-free publish pack (staged; repo untouched) | `publish/` (`AirbusA380/`, `retire-n15.txt`, `post-publish-n15.log`, `printset-n15.log`, `stl-n15/` (P1F 1Rb STLs, full parts.tsv; `scripts/n15/printset_n15.py`), checker `publish/tools/post_publish_n15.py`, `README-n15-lines.md`, `REVIEW-n15-lines.md`, `LESSONS-n15-lines.md`, `aircraft-experts/LESSONS.md`, `stage-n15-final.log`), staged by `publish/tools/stage_n15_a20.py` (A19: `stage_n15_a19.py`, A18: `stage_n15_a18.py`); G1 STLs come from `gear/run8/publish-a20/stl` (lay_v02b G-SOURCE; A19: `gear/run7/publish-a19/stl`); the pre-A19 lay_c set (`publish/stl`, 12:31) was moved to `gear/run6/lay_c/publish-stl-superseded` and is not published |
| Scripts | `scripts/n15/` (A20: upright_a380.py `d1b4969c` (seat_relief), a20_seat.py `e43ca155` (A20.8 readers; earlier versions archived `scripts/n15/archive/a20_seat-3761432b.py`, `a20_seat-15067ff4.py`), bind_inputs.py (C13/C14 binding), pack_a20.sh `7e2cd989`, gates_log_a20.py, `gear/run8/diag/patch_map.py` `c4276b22`; gear_a2.py `9f774673`, gates_cad.py `be039a5c` (A19; A12 `d3381489`), upright_a380.py `7d9d182f`, catch_a5.py `a3fa8ead`; A19: a19_v01.py `87f418bb`, a19_ident.py `2aba1dc8`, a19_gident_diff.py `de0e8582`, a19_slots.py `e0a29096`, present_a19.py `746da543`, fig_v01.py `3a37bf82`, editable_a380.py `4d1a3760`, d02_fit.py / d02_render.py) |
| DISPUTEs | `DISPUTE-3.md` … `DISPUTE-17.md`; A17 stop rule 14 note `finish/a17/OWNER-14.md`; rulings in `n15/rulings/N15-lead-final.md` |
| C35 finish audit (not this builder's; read-only challenger) | `n15/finish/` |
| P1F slice 1Rb (A17.1 FB1, A18.1) | `p1f/a17-slice/fore.gcode.3mf` (plate G-code `b186e416af92`), cradle `p1f/a15-cradle/` |
| PB-N15 coupon, PB-b re-slice (plate 7) | `p1f/pb-b/` (`pb-b.3mf`, `slice/`, `diff_pb.log`); PB-N15 `p1f/pb-n15/` |
| A18 reads on 1Rb | `finish/a18/` (`d7/` frozen D7 / drift / A11; `dbrim/` D-BRIM; `fin/` G-FINISH; `cradle/` G-CRADLE and D; `g_floor.log`; `f9-1Rb.log`; `glocal.log`; `ctl/` plants; `pb/`; `a14-gates.log`; `queue_a18.log`) |
| A13–A17 reads (1R and earlier) | `finish/a13/` … `finish/a17/` |
