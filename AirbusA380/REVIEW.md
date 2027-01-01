# MERIDIAN 380 — design review log

Four independent reviewers judge each candidate on the same artifacts:
- the **lead** (binding ruler);
- the **challenger** (deposited paths, supports, fits, costs and gate logic);
- the **shape critic** (contours and likeness at matched scale);
- the **defender** (likeness gained against print cost).

A builder implements each binding correction with a gate and a negative control. The process is described in [aircraft-experts/PROCESS.md](../aircraft-experts/PROCESS.md). Newest candidate first.

## Release candidate N15 / kit-n15: swing main gear, straight nose leg, spar mouths, removable belly cradle

| On the stand (N15) | On the table (N15) |
| --- | --- |
| ![N15 on the stand at the 9.86° take-off pitch, bogies hanging on their stops](views/n15/A6-stand-n15.png) | ![N15 on the table, all 22 tyres down](views/n15/table-side-n15.png) |

**Verdict: ACCEPT** — lead final (A20.9, 1 Jan 2027) on kit `33d74b7b…` / blend `6fa05f27…`, built to the binding ruling (F1–F14, Amendments 1–20), with the disclosures of A18.3 (P1F = 1Rb FAIL-as-written rows), A19.7 (V01 residual land profile; D02 DISCLOSED-FAIL), A20.8.2 (A6 main-gear seats DISCLOSED-FAIL) and A20.9 (F12 on the relieved G1 DISCLOSED-FAIL). A10 is NOT
ACCEPTED, and every physical item stays NOT PASS until the owner prints. The evidence is
[data/n15/REPORT.md](data/n15/REPORT.md), and [data/n15/gates.log](data/n15/gates.log) lists every gate followed by its
controls.

**Kit.** kit-n15 `33d74b7b478b3ac6a39891870c95b5c1caa0e9dad4bb1e7986c596575fe09df0` (`AirbusA380.gcode.3mf`) has 6 G-code members plus the PB-N15 proof coupon as plate 7. Plate 7 is outside the kit
caps and is printed before P1F. The 6 kit members total 53:25:14 / 677.85 g / 667 colour changes on 4 AMS slots
(N15 maximum 54:34:31 / 680.37 g / 708; owner caps 68:00:00 / 920 g / 800).
- P1F is slice 1Rb: 21:30:55 / 242.86 g / 191 changes, plate G-code `b186e416af92`, cap 21:58:18 / 244.66 g / 197.
- G1 is `gear/run8/lay_v02b` (Amendment 20, the main-leg seat relief on top of the A19 V01 stop-land trim): 2:33:06 /
  29.28 g / 55 changes (A19 lay_v01 2:33:01 / 29.28 / 55; A18 lay_c 2:33:22 / 29.32 / 55).
- P1A, P2, P3 and STAND are the kit-n12 bytes (BYTE-ID). P1F, PB-N15, P1A, P2, P3 and STAND are byte-identical to
  the A19 kit `8646d0d4…` (and the A18 kit `a8dc1db8…`).
- PB-N15 is slice PB-b: 0:46:18 / 8.56 g / 0 changes, cap 1:30:00 / 15 g / 0.

**What N15 changes against N12.**
- **Main gear (F1–F4).** The bogies swing on a printed pin joint with stops: a −4.0° body stop, hang windows, and the
  Amendment 8–10 stock pocket, lamp hull, wedge fill and stay-crotch web. Amendment 19 (V01) trims the four main-truck
  stop lands to |v| ≤ 0.90 above z 4.58 (fore) / 6.02 (hang), with hang-land tops 6.86 W / 6.62 B: land width 3.64 →
  1.80, side face W 2.18 → 0.19 mm², B 3.10 → 1.33 mm². G-LAND-V passes in CAD (|v| 0.900) and in the G-code (≤ 0.903;
  tops 6.92 W / 6.56 B). G-TRANSFER passes (removal only; F4 angles within ±0.004°), so the stand chain results carry
  over from c994.
- **Nose (F5).** A straight nose leg at X 24.85 sits in a fixed receiver in P1F.
- **Spar mouths (F8).** Each mouth has a removable pad.
- **Belly (Amendments 13–18).** The fore fuselage now prints on a removable white belly cradle with a 0.24 gap, after the
  747 C35 lesson that digital support gates are not finish tests. The fore-fuselage brim changed from outer_only (c994) to
  outer_and_inner (1Rb, Amendment 17.1), which brims the keel islands. Against 1R only `brim_type` changed in the
  project; in the G-code the brim changed, plus the seven internal FVS re-plan courses (Z 1.88, 41.48, 41.60, 42.08,
  42.56, 42.68, 44.36) and a Z 42.80 order-only change (A18.0). Against c994 the cradle was also added.

**Print order.**
1. Print G1 first (the gear joint proof).
2. Print PB-N15 (plate 7). Remove its cradles by hand and photograph the K0, K1, K2 and F1 undersides under raking light
   from the same angle, including the F1 rim line at |Y| 5.6–9.0. P1F is not started until K1 and F1 meet all three:
   - (i) adjacent roads fused, with no open line or rib on the shelves at Z ≥ 0.56;
   - (ii) a visible improvement over K0;
   - (iii) the cradle came off by hand, without tools and without tearing, leaving no strand ≥ 0.5 mm on the skin.
   K0 (support off) is the photo's negative control: it must show open lines or ribs at Z 0.56 where K1 shows none. If
   K0 prints closed, the comparison proves nothing; that is disclosed and the P1F release photos become the proof.
3. Print P1F. Remove the belly cradle by hand and photograph, with criteria (i)–(iii): the keel underside at X 136–193,
   |Y| ≤ 6; the rear underside at X 232–257; the chin at X 12–53 (the cradle lifts off without touching the nose-gear
   well); and the keel's first 0.6 mm, including the Z 0.44 keel trace over the brim (below).

No P1F start without these PB-N15 photos or the ruled K0 exception. P1A, P2, P3 and STAND may print meanwhile, once the
kit SHA-256 is verified. PB-N15 proves the keel (X 152–182) and fore barrel (X 66–96) only; the chin and rear cradles
are proven only by the P1F release photos, and K1 backs the 9 keel runs at X 160.66–164.71, so its photo does not prove
that class.

**G-IDENT stays FAIL (Amendment 5, verbatim; on lay_v01 and lay_v02b the same three residuals at the same sites).**
> G-IDENT FAIL (lay_c): WR/WL flow 0.00096 on a 0.357 cheek-face road (z 3.56); BL JZ H 0.055 at the slot corner
> (z 3.32); BR/BL outside H 0.054 at the stub root (z 4.04). N PASS. PJ-A15 withdrawn; G1 is the physical proof.

A19 requires G-IDENT differences only in the zones. The lay_v01 lines are not byte-identical to lay_c:
`CHECK A19-GIDENT-ZONES FAIL-AS-WRITTEN`. The verdicts are the same; 19 differing sites lie in the zones and 7 outside.
All 7 outside shifts stay within their clauses. One new failing sub-clause is in the zone: the BR deep-void wall min is
0.395 (≥ 0.40) at z 5.84 (lay_c 0.403). It lies below the trim height z 6.02, where the CAD is unchanged, and its mirror
at v +1.352 stays 0.403: a 0.008 seam shift, not a blocker (A19.7). BR already FAILed G-IDENT on H.
On lay_v02b, **A20-IDENT passes as ruled (A20.9.3)**: G-TRANSFER-A20 (1) 30/30 STLs SHA-identical, (1a) 4/4 print/body pairs at 0.0000, G-SEAT-RELIEF (6) recipe identity. The deposited site diff (rebased on lay_v01 with the 4 relief boxes and the W tenons declared) stays FAIL-as-written and is not binding: the verdicts are the same, 12 sites in zone (0 in the A20 zones) and 7 outside, each re-slice worst-site noise within its threshold. BR returns to 0.403, and the deep-void wall sub-clause now reads **WL 0.399 (< 0.40) in zone at z 5.96**: the same seam-placement class, disclosed in place of BR 0.395.

**A10 is NOT ACCEPTED (D01, Amendment 19.5: publish proceeds).** G-OPEN-PARITY passes 7/7 and G-OPEN passes 6/6
headless on `m4/run7` (P1F = 1Rb, G1 = lay_v02b). The isolated GUI witness on P1F and the A13 cradle GUI witness were not
made, because macOS UI scripting is disabled on the build host (0 native witnesses). No workaround was attempted. The
delivered file holds stored G-code only, so printing never re-slices. The README's owner step: before re-slicing any
editable project in Bambu Studio 02.09.01.70, open it and check P1F (layer 0.12, Arachne, 3 walls, prime tower 45,
preheat 10, the two cradle parts as their own objects with their overrides); if any differ, print
`AirbusA380.gcode.3mf` instead.

**Binding reads on 1Rb (Amendment 18.3), all PASS:**
- G-DRIFT-SKIN at 0.050 / 0.002 with only D-BRIM. The 38 / 43 failing rows are all Brim at z 0.20 inside the keel box.
- F9 as scoped: 0 / 0 / 0, sanity count 0.
- G-BRIM-KEEL: 0.917 / 0.768.
- G-FINISH (1)–(5) with the A16.1 keel disposition: keel N45 43/40.
- G-CRADLE (1)–(5) with the A15.4 / A16.2 dispositions: rim sup minimum 0.338.
- G-FLOOR 0.
- G-SUP (1) and (3).
- G-DRIFT-INT (2) and (4).
- z 0.32 keel-flank banch rows: 0 (12 on 1R).

**Disclosed FAIL-as-written (A18.3; no re-rule).** A18.3 expected the 1Rb values within ±5 % of 1R, because only the
internal FVS changed. Four rows exceed that.

| Row | 1R | 1Rb | Change | Within ±5 %? | Origin |
|---|---|---|---|---|---|
| G-DRIFT-INT (3) flow | 247 roads | 481 roads | +95 % | No | FVS re-plan courses (A18.0) |
| Off-list rows outside the zone (D7 read) | 137 | 230 | +68 % | No | FVS re-plan courses (A18.0) |
| Off-list rows plate-wide (A11 read) | 230 | 323 | +40 % | No | FVS re-plan courses plus the D7 zone scope |
| D7 rows outside the zone | 260 | 335 | +29 % | No | FVS re-plan courses plus the D7 zone scope |
| G-DRIFT-INT (1) bridges, unmatched N15 / N12 | 44 / 60 | 44 / 60 (z 5.36: 11 / 27; 10.16: 47 / 45; 11.72: 33 / 34) | 0 | Yes | unchanged from 1R |
| G-SUP (2) coverage: N12-supported runs ≥ 2.0 below 90 % | 103 of 168 | 103 of 168 (sample runs all inside the cradle zone) | 0 | Yes | unchanged from 1R |
| D7 support E outside Ω ⊕ 3.0 | +5.695 % (1223.389 mm, +0.20 g) | +5.905 % (1225.815 / 1157.469 mm, +0.21 g) | +0.2 % | Yes | Cradle brim (SUP-R) |
| G-SUP (4) material | 9.118 g | 9.1794 g against N12 7.3423 g (+25.021 %) | +0.7 % | Yes | Cradle brim (SUP-R) |

- **Where the flow and off-list growth comes from.** It all lies on the FVS re-plan courses that A18.0 lists (Z 1.88,
  41.48–44.36), which are internal.
  - Flow-flagged interior rows on those courses rise from 89 to 269. Elsewhere they stay at 94.
  - The D7 off-list change is +105 FVS flow rows at z 41.48 / 42.68; off-list banch rows go 17 → 5 (the 12 z 0.32
    keel-flank rows vanish with the brim; the ruling's text predicted 15).
  - The G-LOCAL read of these roads gives H ≤ 0.029. Nothing visible changes.
- **Where the D7 and G-SUP (4) growth comes from.** It is the cradle brim that the outer_and_inner setting adds, classed
  SUP-R (removable): brim SUP-R grows from 4067.57 to 4611.59 mm.
- **Also disclosed:**
  - D5 at z 3.80, body (123.52, 18.56). It is the same as on 1R: anchored, stretch 5.896 against the 5.998 cap, lost
    4.953 against the 2.00 cap, on the fairing underside within G-FINISH (1).
  - D6: 81 sflow rows.
  - Rows tied to a BROKEN control (C-D5-III-C, C-D5) stay unproven FAILs. On 1Rb, C-D3-F-AREA and C-D3-F-SEG find
    their site and read NEGATIVE CONTROL OK.
  - R-D3-LEAD FAIL: D3-F maximum 0.932 on 1Rb (1.083 on 1R), run 3 lost 0.752.
  - C-D7-OUT: the named A15.4 site finds no plant and is BROKEN (kept, superseded by A17.5); the A17.5 run rule deletes
    3 interface roads at (124.9, −18.56), supported 1.0 → 0.0 on a 3.151 run: NEGATIVE CONTROL OK.
  - The Z 0.44 keel trace: 128.218 mm at Z 0.44 (plate lines 28881–28967) lies wholly over the Z 0.20 brim with 0 mm of
    Z 0.32 overlap, a nominal 0.12 mm vertical gap, not previous-course fusion. F9 reads 0 because it is projected over
    brim. 1Rb backs the three long c994 runs above Z 0.56 (141.8 / 46.4 / 21.2 mm), not all early-course air.
  - G-FINISH (4) compares footprint areas per cell; an equal-area relocation inside a cell would pass it, so separation
    is carried by the location tests (skin drift, F9, G-BRIM-KEEL, G-FINISH (1)–(3)).
  - G1 nose yoke: plate line 70354 in the lay_v02b G1 (70246 in lay_v01, 70227 in lay_c; the nose is unchanged) at Z 2.72 is 2.380 mm of whole-width air on an anchored chain (G1 N A45 1.47 mm²
    against P5's 0.0882); it is in the owner's gear inspection.
  - G-LOCAL-1Rb FAILs as written: 153 internal FVS roads fail dE (maximum 0.028), with H ≤ 0.029.
  - F9 cradle tail: chain 607, a Z 0.32 cradle Sparse-infill tail at (141.10, −12.03), length 2.234, reach 0.342. It is
    removable and not an F9 subject.
  - G-PB-IDENT FAIL. G-PB-BACK binds in its place and PASSes.
  - K1 backs the 9 keel runs at X 160.66–164.71, so its photo does not prove that class.
  - C-NB-Z0.56 as written stays BROKEN. The L6.0 plant and the 2.0 drift twin are the ruled controls, both OK.
  - C-SPLIT reads as coded.

**Amendment 19 (V01, D01, D02): disclosed.**
- **V01 CLOSED-WITH-DISCLOSURE (A19.7).** The residual side-on land profile stays: the wing-gear fore fin, 1.28 mm²
  between the tyres (z 5.90–6.90, the over-travel bearing face), and the body-gear aft core, 2.33 mm². They sit 1.15 / 1.60
  behind the tyre face (W fin c994 0.23) and are 1.80 wide instead of 3.64. Side-visible land outline W 2.18 → 1.80 mm²,
  B 3.10 → 2.40 mm² (lead, tyres only). The shape critic's re-check (CLOSED-WITH-DISCLOSURE) reads above the z 4.30 beam,
  with the tyres and the chrome piston subtracted:
  - the recessed fins stay side-visible, W 1.61 mm² and B 1.09 mm²; the fore top stays 6.90 (the bearing face);
  - the B aft carrier shelf (posts and lintel, z 4.30–6.02 at |v| 1.82, +1.72 above the beam) stays, 1.36 mm²;
  - side profile total W 2.00 → 1.61 mm², B 3.16 → 2.45 mm².
  The closure was conditional on every lay_v01 control reading NEGATIVE CONTROL OK, and it is met: the 17 plants give 18
  control lines OK, the re-slice gives 35 / 35 OK (including the 3 G-CATCH stock controls on WR and BR), and the G-WSTRUT
  controls on run_v01 give 10 / 10 OK. This is the same control set as on lay_c, so no plant was re-sited.
- **G-G1-LOCAL FAIL as written:**
  > GATE G-G1-LOCAL FAIL: two-way point-sampled H outside the zones: max 0.0304 (<= 0.002), roads over 3877
  Bambu re-planned the outer-wall seams of the four changed main-unit objects (54/54 course-tool loops below z 4.25; the
  unchanged nose 0/53). So the whole deposited G1 set was rerun on lay_v01 with the readers unchanged, and every binding
  verdict equals lay_c's: G-EYE wall 0.511 / 0.511 / 0.502 / 0.503, G-STRAP, G-PIN, G-RETAIN, G-COMP, G-SWING ≥ 0.383,
  G-STOCK ≥ 0.238, G-STOP-AIR ≥ 0.233, G-SAG, G-FIRST, G-RIM 22/22, G-COLOUR, G-CATCH with 10 controls, G-TAXI, G-SOURCE,
  F12 (10 controls), A9 CAD. C-G1-LOCAL (0.010 plant on lay_c) fails as required.
- **G-STOP-AIR-P (a disclosed strengthening, challenger C07).** G-STOP-AIR as coded could pass a deleted stop top on
  clearance. The strengthened read first requires deposit on both the leg and the truck side on every stop-window course.
  On lay_v01 it passes on all four mains, presence 124 / 124, with the same clearances (over ≥ 0.233, hang ≥ 0.556).
  C-STOP-TOP-DEL deletes the WR truck-side stop top at z 6.92 (1.23 → 0 mm²): the old rule still passes, the new one fails
  as required.
- **C-TRANSFER-BUMP restated (A19.7).** The 0.10 cube as first ruled did not fail (verbatim):
  > CONTROL C-TRANSFER-BUMP PASSES -> CONTROL BROKEN: ... WR add 0.001000 (<=0.001)
  It adds exactly the 0.001 mm³ limit. A19.7 rules this a control defect and restates the control as a 0.12 cube
  (0.001728 mm³), which fails as required. The gate is unchanged.
- **A9-IDENT / A10-IDENT FAIL as written** (their bases predate A19). They are dispositioned by A19-IDENT PASS: exactly the 8
  truck-alloy STLs differ from c994; the change is removal only, inside the A19 boxes. C-A19-IDENT fails as required.
- **F12-SLOTS / F12-LIST reader input:** the A19 F12 run read a stale top-level pre-a18 kit log. They were re-read on the A19
  kit with the same clauses: PASS, and 3 controls fail as required.
- **G-LIFT dep** is read in CAD on the c994 gear in its deposited position, so it carries over through G-TRANSFER.
- **D02 DISCLOSED-FAIL.** The airframe-only owner-camera refit misses the 3.0 px held-out limit on both declared protocols
  (held-out 11.87 px with 7 fit points; 10.62 px with 6). C-FIT-GEAR fails as required. G-DAYLIGHT stays on the N14 camera,
  +2.038 dep / +2.149 CAD (≥ +1.20). The evidence is the fixed-camera gain +2.333 over N12 and the 3D tyre→airframe
  clearance 3.455. There is no geometry change.
- **V02–V05** (not in A19):
  - V02: the BLG shoulder +0.828, and the drag brace 0.16–0.28 below the skin (from N12);
  - V03: the +1.80 dual display (F2);
  - V04: plain inner tyre faces, in shadow across 2.05 / 2.50;
  - V05: the frozen OML (A18.5).

- **Display blend.** `AirbusA380.blend` is new in N15 (`6fa05f27…`, run3 with the A20 main legs; replacing N12/N13
  `b2879afd…`): it opens in scene Stand at 9.86° with the A19/A20 main trucks on their hang stops (wing 8.54°, body 2.14° front-low to the ground) and the
  1Rb fore body without the cradle; scene Table stands on all 22 tyres. Nine gates on the reopened file pass and their
  13 controls fail as required (data/n15/blend/gate-blend.log); the saved main-leg whites equal the A20 leg files
  (G-BLEND-LEGW, whose A19-leg control fails). A first build (run1) was rejected because the repo's
  table camera stored a stale matrix; gate G-CAM-FRAME now catches that.

**A6 main-gear seats: DISCLOSED-FAIL (Amendment 20, A20.8).** On the A19 G1 (lay_v01) the flat main-leg shoulder met the host on its inboard edge 0.49 below the land (W, wing underside) and 0.35 below it (B, belly), so no main tenon seated. Amendment 20 relieves each main shoulder below the land (G1 only; `seat_relief` v 0.15 / c 0.18 inside the 4.5 × 4.5 × 1.0 box, 0.5346 mm³ W / 0.5529 mm³ B removed, hidden under the skin) and moves the W tenon −0.059 to centre it; P1F and P2 are untouched. Stop rule 16 allowed one fallback build; A20.8 ships lay_v02b (v02, c 0.12, ties on seat height but fails INSERT at 0.0066 air).
- Measured on the sliced G1 (lay_v02b), every seat row recomputed from the G1 bytes: INSERT passes on all 5 (air 0.103 mains, 0.104 N), FIT 0.104 on every side, LEAD and KEY pass.
- **W seat height FAIL: WR +0.0347, WL +0.0348** (limit ±0.025). Cause: the layer grid. The top printed tread course is 17.8405 against the land at 17.875, so the leg rises 0.035 until the land ring touches. W floats on its pin (F3): the pin gaps become 0.345 / 0.415 (≥ 0.050). Nothing visible.
- **B seat contact FAIL:** BR 0.1012 mm² and BL 0.0956 mm², at the aft-inboard corner only; fore 0 (gap 0.059), outboard 0 (gap 0.295) (contact-ray reader, patch map in data/n15/REPORT.md §4d). B seat height passes: −0.0201 / −0.0202. N passes (−0.0005; contact 3.6544 mm² on all four sides).
- The tenon bounds any B lean to 1.44° (atan(0.104 / 4.2) = 1.42°). At that lean: pitch ≤ 0.017° (both B legs), roll ≤ 0.061° (one leg; 0.42 mm wingtip difference), bogie fore-aft ≤ 0.30. Without lean: pitch 0.0070°, roll 0.0001°. Gear-to-stand gap ≥ 4.07; G-DAYLIGHT ≥ 1.99 (≥ 1.20).
- A20.8.2(5): A20.7's "every main leg now seats at its land" is replaced by the measured shifts W +0.035, B −0.020, N −0.0005, with the B contact at the aft-inboard corner only.
- The README assembly line: "B main legs touch their seat only at the aft-inboard corner: press home and hold the leg square, fore-aft and sideways, until the CA grabs (the tenon allows up to 1.4° of lean)."
- The fixed readers C11–C14 (swept seat height, contact rays, bound seat JSON, print↔body pair guard) and their 11 controls: each control fails as required (data/n15/gates.log, A6 and A20).
- **F12 on the relieved G1: DISCLOSED-FAIL (A20.9).** F12-THIN 6 and F12-ENGRAVE 4: 10 items of 0.028–0.072 mm² (reader areas; the lead's sections read up to 0.077) and 0.10–0.14 wide, the residue of the relief cut where it meets the leg's outer wall, 0.04–0.28 below the lands, under the wing or belly skin; lay_v01 had none. The slicer lays no bead on any of them (the outer-wall road runs inboard and bridges the notches), so they have no effect on A6 (read from the same G1 roads) or on appearance. The gate, reader and air list are unchanged; lay_v01 is rejected (seat shift 0.368, INSERT air 0.002, a visible 0.35–0.49 shoulder gap) and no further build is made (stop rule 16). Next candidate: add the residue `C − opening(C, 0.225)` and grooves `closing(C, 0.15) − C` to the relief and run the F12 reader on the CAD legs before slicing.

**OWNER-14** (FB1 1Rb against FB2) was superseded by Amendment 18 and not asked. Stop rule 15 is final: no further
DISPUTE, amendment or P1F re-slice.

**Detail lost (F2, disclosed).**
- Table stance is 1.80 high.
- Stand legs are 0.84–1.51 short of the airborne photo median.
- B daylight is 3.14 in 3D (ruled; as built 3.455 tyre→airframe, G-DAYLIGHT dep +2.038 at A6, ≥ 1.99 with the A20
  seat shifts and the worst tenon lean) against 4.34 in the photos.

**Physical items, NOT PASS until printed:**
- G1 stock out with the strap intact and free swing (F1).
- 10 untapped returns per play end per hand (F4).
- 22 tyre contacts with no rock (F3, F6); each B leg held square until the CA grabs (A20.8).
- The P1F pad comes off cleanly and the spars fit both ways (F8).
- The P1F first 0.6 mm lies down at the keel end, and the keel brim comes off (F9); photograph the keel's first 0.6 mm,
  including the Z 0.44 trace over the brim.
- The PB-N15 photo gate (K0, K1, K2, F1 and the F1 rim line), and the P1F keel, rear and chin release photos (A13.4,
  A14.3, A15, A16.5).
- The G1 nose yoke at Z 2.72 is intact.
- The trimmed G1 stop lands (V01) still stop each truck at both play ends (covered by the 10 returns).
- Lift-off without scuff or catch (F2).

## Candidate N14: lift-off gear with all three legs extended (measured NO-GO, not shipped)

Owner's words after N12/N13: "the gear is still not in correct position - check with references and real sources" (screenshot of the
N12 blend on the stand, full port side from slightly below).

**Verdict: final NO-GO under the stop rule; N12 stays the print kit (`e62fb58e…`, blend `b2879afd…`).**
- **One blocker.** The left body-gear (BL) tube has a 0.342 mm deposited wall on one layer, against the 0.45 mm floor.
  - **The lead** classes it as an EDGE: hidden, unloaded, continuous ([final verdict](data/n14/rulings/N14-lead-final-verdict.md)).
  - **The challenger** votes NO-GO: a real one-layer end-path notch, 24 % under the spec ([final vote](data/n14/rulings/N14-vote-final-chal.md)).
  - The lead's acceptance required the challenger's agreement. Two bounded fixes failed: amend4 by the lead, and amend5 by the
    conductor acting as owner proxy.
- **Ready to ship on request.** kit-n14 (`0f4f5405…`) and the N14 blend (`547486b4…`) are packed and staged outside the repo for the
  owner's choice.
- **Records.** Rulings, votes and both builder reports are in [data/n14/rulings/](data/n14/rulings/).

**What the sources say** ([research](data/n14/rulings/N14-gear-research.md)):
- **Gear stations and tracks.** These come from the Airbus Aircraft Characteristics (§2-2-0, §7-2-0). N12 already matches them.
- **Bogie attitude.** Five photographs agree with N12's attitudes: wing bogies front-low, body bogies near level. The photographs are
  A6-EOC at LAX, D-AIMA at Stuttgart, A6-EDC at ZRH, A6-EDA at FCO and an Emirates A380 at SFO.
- **Oleo strokes.** Airbus does not publish them, and the pit depths are not strokes.
- **What the photographs show instead.** The polished slider shows for 0.43–0.56 of a main-tyre diameter, 3.0–3.9 mm at 1:200; N12
  shows 0.20 mm. The nose oleo also hangs extended in flight.
- **Conclusion.** The visible error is leg length, not gear station or bogie attitude.

**What N14 built** ([lead ruling](data/n14/rulings/N14-lead-ruling.md), [final ruling A1–A10](data/n14/rulings/N14-lead-final.md),
amendments 1–4):
- **Main oleos.** Free-sliding on all four mains. Deposited travel is W 3.001 / B 3.120 mm, with chrome 3.722 / 3.721 mm (bands W
  3.45–3.85, B 3.55–3.90).
- **Fork joint.**
  - **Old joint.** N13's sideways glued socket tilted 0.79–0.94°.
  - **Replacement.** Two lands 1.95 apart and a 45° flared rod foot as the visible yoke. A Ø0.54 pin seats in a Ø0.76 socket, with
    X-only glue slots.
  - **Track.** Re-centred on the AC values.
- **Nose.**
  - **Oleo.** A new vertical sliding oleo at X 24.85: travel 3.340, chrome 3.940, collar yoke, taxi light.
  - **P1F receiver.** P1F s1 `a9c76846…`: 21:42:02 / 241.00 g / 192 changes.
- **Stand.** The column is +0.70 mm (`251b56c5…`, 1:22:36 / 21.39 g); TIP 22.35° against ≥ 18°.
- **Gear plates** (integration slice run3): G1W `70072fe6`, G1A `1b218bb8`, P0W `3c344fdf`, P0A `b7ada2b5`. 2:16:11 model time
  (2:44:18 total) / 25.16 g / 42 changes.
- **kit-n14** `0f4f5405…`: 9 plates, 53.794 h / 671.93 g / 652 changes / 4 colours.
  - **Passing.** KIT-CHAIN, KIT-ID (the three stale N13 members fail as required), BYTE-ID, CAPS, AMS, OBJ, OBJ-SINGLE and
    RESLICE-COLOURS.
  - **Disclosed fail.** KIT-MATCH-SRC STAND fails on facet count only. Area, volume and inertia agree to 1e-7, and the published N12 stand
    reads the same way.

**Passing gates (as built):**

| Gate | Value | Limit |
| --- | --- | --- |
| Main chrome at the stand (W / B) | 3.722 / 3.721 mm | W 3.45–3.85, B 3.55–3.90 |
| Wing-bogie world attitude G-ATT (WR / WL) | +5.161…+11.889° / +5.472…+11.518° | +5…+12° |
| BOGIE-DIR, G-ROBUST | 1.675 / 1.622; 2.957 / 2.958 | as N12 |
| G-FREE, G-R | pass; 3.32–3.91 | |
| Joint visibility at the owner camera (A6, RMS 10.66 px) | 0.20–0.25 px | ≤ 0.5 px / 0.10 mm |
| Nose drop / chrome / running gap | 3.340 / 3.940 / 0.134 mm | |
| Tail strike at 10° (extended / compressed) | +5.34 / +2.29 mm | ≥ +2.00 each; the θ0 + 0.5° (13.755°) control fails |
| T-STANCE, W free to slide (B1) | 22 tyres within 0.0079 mm, pitch 0.038°, roll 0.004° | 0.020 / 0.05° / 0.01° |
| WL wall after the integration fix | 0.497 mm (run2 0.434) | ≥ 0.45 |
| Stand on the N14 pose (world-int) | S-FLEX, S-AXIS, STRESS 0.857 MPa, TIP 22.35°, S-HEIGHT 55.95, G-STAND-PROP, S-STAND | all PASS, controls fail |
| G-LIFT v3 on the N14 pose | peg 0.181, ribs, other 0.619 | PASS; the full v4d sweep was still running at publication |

**Failing or disclosed (with the lead's class):**

| Item | Value | Class |
| --- | --- | --- |
| BL tube wall, G1W bed 4.280 / body 13.662 | 0.342 vs ≥ 0.45 | real one-layer end-path notch; lead EDGE, challenger NO-GO (the blocker) |
| BR / W bore-side solid run (R5/R6) | 0.417 at body 13.062 / 0.42 at body 16.094 | EDGE (backed gap, boundary wall 0.514 / 0.497) |
| G-FIT radial (WR / WL / BR) | 0.077 / 0.076 / 0.061 vs 0.08 | EDGE (G-FREE and G-R pass) |
| BR stop-sector centre | 12.050 vs 12.00 ± 0.05 | EDGE |
| Nose rake | 2.209° reader / 1.988° contact-checked vs ±2.0° | reader defect |
| JOINT-VIS at the TO3 photo camera | 1.37–1.89 px (camera RMS 27 px) | ruling defect (the owner camera passes) |
| Q3 hub no-regression | 6 of 12 cells at 1 px (camera RMS 10.7–27 px) | ruling defect |

**The BL tries.**
- **amend4** ([lead](data/n14/rulings/N14-lead-amend4.md)): a seam move (run4) and a +0.08 corner fillet (run5). Both read 0.34208.
  - At bed 4.28, Arachne splits the outer wall into open polylines with a 0.49 corner gap, where the chamber's self-supporting roof
    chamfer pulls in.
  - The fillet cannot reach that layer, and the G-code was unchanged.
- **amend5** ([conductor, owner proxy](data/n14/rulings/N14-conductor-amend5.md)): slicer-side only, the BL object alone. The lead froze
  G-WALL-SOLID (R5) and classed the BR/W backed gaps (R6) first.
  - **run6, Classic walls.** Boundary 0.508 PASS. But the contiguous solid run is 0.420, and Classic opens floor voids (0.15 mm²), so
    G-STROKE/DROP read 5.52 (FAIL) and G-RETAIN moves 0.021.
  - **run7, Arachne retune.** Solid run 0.375 FAIL.
  - **run8.** The settings had no effect.
  - **O2 (plate yaw).** Not run: the box ran out, and the floor-band voids occur with every generator, run3 included.
  - **Outcome.** The stop rule gives the final no-go.

**At the owner's camera** (A6 refit, RMS 10.66 px on 12 airframe points;
[board](views/n14/owner-board-N14-final.png), [crop](views/n14/owner-gear-crop-N12-N14.png)):
- N14's mains hang on visibly extended chrome oleos, lower than N12's short legs.
- The nose leg is straight and extended, where N12's is short, raked and kinked.
- On the table all 22 tyres are down and the aircraft is level.

**Owner choices:**
1. Ship N14 as built, with the BL notch disclosed. The kit and blend are staged by `scripts/n14/kit/stage_publish_n14.sh`; G-LIFT v4d
   must finish first.
2. A geometry fix of the BL chamber end, then one G1W re-slice and repack.
3. Keep N12 (in force).

The conductor recommends option 1.

**Panel record.**
- **Roles.** Lead (binding ruler), challenger, defender, shape critic, two builders (gear; nose/airframe/kit), a research agent and
  the conductor with a 10-minute watchdog.
- **Plan challenge.** Three ACCEPT-WITH-CHANGES votes.
- **Try 1.** It failed on pin/socket clearance, about 0: a sideways Ø0.76 socket deposits 0.720, and an upright Ø0.62 pin deposits
  0.712.
- **Try 2.** Authorised by the conductor as owner proxy: pin Ø0.54, W chamber −0.02 per side.
- **Integration slice (amend3).** Fixed the WL wall and put the nose on the gear plates.
- **Thresholds and limits.** No gate threshold was lowered. Two limit labels were corrected to their sources: T-STANCE 0.020, not the
  observed 0.0185; TIP ≥ 18°, not the observed 22.5.

## Candidate N13: extended take-off gear (measured NO-GO, not shipped) and the viewport clip fix (shipped in the blend)

Owner's words after N12: "I do not see any changes in the new model" (screenshot of the gear, aft body and tail at a low port camera, showing torn streaks on the livery).

**Verdict: NO-GO for the extended gear under the lead's stop rule (C15.5, then C16); N12 stays the print kit (`e62fb58e…`). The blend is re-saved with the B6 viewport clip fix only (`b2879afd…`, N12 geometry unchanged).** Rulings and reports: [data/n13/rulings/](data/n13/rulings/) (brief, round-1 reviews by lead, challenger, defender and critic, votes, ruling R0–R11, amendments 1–5, closing ruling with C16).

**What N13 tried (ruling R1–R10).** Each main gear became a captive, free-sliding oleo:
- **Parts:** a white gland tube, a round alloy piston with a keyed head, and a white tenon cap.
- **Stroke:** W 2.70 mm and B 2.40 mm.
- **Stand and table:** gravity extends the oleos on the stand; on the table the aircraft's weight compresses them to N12's static height, with all 22 tyres down.
- **Unchanged:** pitch stays 10°, the nose stays N12 (static), and there are no springs, detents or swaps.

**What was built and passed:**
- **Body gear (B), hand-off v6-final `2cd22d12…`:**
  - The B gear needed a deeper receiver in P1F: a full-section 7.76 × 3.14 mm pocket up to a flat bridged roof at Z 18.08, with the tube flush in the skin.
  - The head is 6.20 × 1.58 mm, with a running gap of 0.16 mm per side.
  - Gates: G-YAW free 3.64° (limit 4.64° with install yaw), G-TILT 2.90°, G-EXTEND 2.99, G-SEAT-SEQ 1.86, BOGIE-DIR 1.769, G-ROBUST 2.98, INSERT 0.100, G-FLUSH 0.000.
  - G-LIP 63.9°, with the mouth wall read along the skin normal (B19/B20).
- **Wing gear (W), hand-off `c3759b60…` (amend3):** the head track moved into a pocket in each wing on P2 (5.16 × 3.16 mm). L 9.08, tilt 2.31°, yaw 0.78 mm tyre move against a 0.80 limit; 33 controls fail as required.
- **P1F** `ee27a449…`: 21:41:50 / 240.92 g / 192 changes.
- **P2** `090c19f0…`: 8:48:09 / 106.58 g / 0 changes.
- **Deposited checks on P1F and P2:**
  - skin G-REROUTE PASS, with K-BUMP2 and K-HOLE failing;
  - walls 0.521 mm against ≥ 0.45;
  - lip 58.7°;
  - roof spread 0.000 mm, with no support in the pockets;
  - W install yaw 0.000° / 0.012°;
  - P1A and P3 byte-identical to kit-n12.
- **Gear plates** (G1W, G1A, plus P0 split into P0W white and P0A alloy): 3:20 h / 40.5 g / 81 changes against a 4:15 / 48 / 95 cap. Per-hand fork bores are BR +0, BL +0.020 and W +0. Every pivot gate passes on all four hands.
- **kit-n13** `e58bb7d5…` (not shipped): 10 plates, 54.85 h / 687.16 g / 690 changes / 4 colours.
  - KIT-CHAIN, BYTE-ID, caps, OBJ-SINGLE and KIT-MATCH (sources) pass.
  - A Bambu CLI re-slice of G1A keeps the colours per object.

**Why it does not ship:**
- **The fork joint.** The rod is pressed and glued into a socket in the fork, and the fork prints on its side. The socket deposits with unevenly tapered walls, so the fork sits tilted by **0.79–0.94°** (g7).
- **What the tilt costs visibly.** The lead replaced the unsourced G-COAX limit with what that tilt costs: an axle move of ≤ 0.084 mm (≤ 0.37 px at the owner's camera) passes.
- **Where it fails.**
  - After one bounded stop-pad try (C16: WR pads +0.40°, BL −0.45°, BL seat flat 5.50), G-STOP and G-ROBUST pass.
  - The wing-bogie world band +5…+12° then reads **WR 4.585…12.029°** and **WL 4.663…11.191°**.
  - The WR spread of 7.44° is wider than the 7° window, so no pad angle fits it; only a smaller socket tilt would.
  - The stop rule gives a final no-go.

**At the owner's camera** (N12 → N13 as built; [board](views/n13/owner-board-N13-g8b.png)):

| Measure | WR / WL | BR / BL |
| --- | --- | --- |
| Hub drop | 2.68 / 2.66 mm | 2.36 / 2.34 mm |
| Bare piston | 0.20 → 2.90 mm | 0.20 → 2.60 mm |
| Body-gear rear tyre to the belly | — | 1.32 → 3.66 / 3.72 mm |

**Shipped in this cycle: the viewport clip (ruling B6).**
- **Cause of the streaks.** Every 3D view in all 9 screens of the N12 blend was saved at clip start 0.01 mm. Masked flicker at the owner camera reads **8,013 px** (fin 4,383, titles and windows 1,641, nacelles 1,989), against **30 px** at 1 mm.
- **Fix.** `apply_clip.py` sets every view and camera to 1.0 / 2000 mm.
- **G-CLIP results.**
  - (i) 10 views and 5 cameras PASS after a reopen with Load UI on;
  - (ii) PASS;
  - (iii) 30 px ≤ 40.
- **Controls.** N12 as saved fails (i) and (iii); one view left at 0.01 mm fails (i); a same-clip repeat reads 0 px.
- **No geometry change.** KIT-MATCH 115/115, and 0 of 115 mesh digests differ. The conductor's own check finds all 120 objects in both scenes identical, except two ortho cameras moved along their own line of sight. The blend still opens in the Stand scene.
- **Not fixed.** The two display z-fight tries (a face split, and a +0.02 mm offset) failed and were not shipped; G-NO-ZFIGHT stays FAIL and is disclosed.

**Owner choices** (board, bottom):
1. Ship N12 unchanged, the default now in force, with the clip fix in the blend.
2. Override, and accept N13 as built with the wing-bogie margin (up to 0.42° flatter than the window) disclosed. Kit-n13 is packed and ready.
3. Ask for a W fork fix: a socket printed so that it does not tilt, then one G1A re-slice. This needs a tilt fix, not a pad re-angle.

**Panel record.** The conductor session restarted at 01:20 and every agent was lost. The work resumed with fresh agents (lead, gear-B, gear-W, airframe, display builders), reusing all files on disk. Of the lead's rulings, amend3 moved W into the wing, amend4 has B7–B20, amend5 has C1–C15, and the closing ruling adds C16. No gate threshold was lowered. Retired items:
- **Controls:** the μ 0.60 probe and the offset and grown-pocket wall controls, as non-discriminating.
- **G-COAX:** replaced by its visible and functional consequences, because its 0.5° / 0.05 mm limit had no source.

## Release candidate N12 / kit-n12: 10° stand without a tail strike, front-low bogies

Owner's words after N11: "I am not sure that rear gear in the correct configuration, also it does not seem that proportions are correct … at landing and takeoff the plane will hit the ground with the tail." The N10 must-haves stay bound: the take-off pose on the stand with the main bogies swinging free, and the same model level on a table with all 22 tyres down.

**Verdict: ACCEPT** — lead final on kit e62fb58e… / blend cee0dadf…: 10° stand clears the tail by +2.38 mm (record, ≥ +2.00; N11 −5.47), bogies front-low as photographed, 22 tyres flat on the table, 54.42 h / 684.65 g / 686 changes.
- Lead: **ACCEPT WITH FIXES (text only, applied)**. Own checks 11/11 PASS on the exact pair (hashes, 213/213 sums, tail strike +2.37659 deposit / +2.43220 blend with N11 and 11.25° controls failing, W +7.8° / B +2.1° world front-low, G-R 3.32 / 3.91, caps, C1-MATCH v2, S-STAND 4.410, K-NECK −0.266 fails as required, charcoal starters 752/752). Swing is certified centred-only (disclosed); the largest remaining differences are static legs, aft belly −0.93 mm and the spinner-tip stem.
- Challenger: **ACCEPT on substance, REJECT on gate definitions** (C04 swing bearing-first check and BL-bump control missing; C05 C1-MATCH as written could not pass; C06 the airframe tail-strike reader's defects). Closed by amendments 1 and 2; the challenger's own deposit replay (+2.37659 mm) is the tail-strike record, and C1-MATCH v2 PASS (worst 8.36 × 10⁻⁶ mm, controls 3/3 fail). Final-bytes addendum (N12-add-chal.md): **ACCEPT** on kit e62fb58e… and blend cee0dadf… — publish set 213/213 hashes match; all 752 starter faces charcoal, 0 white px (N11 833/831 white fails); tail strike +2.432197 blend / +2.376587 packed replay (N11 −5.468, 11.25° +0.73 to +0.92 fail); independent S-STAND bound 4.410 mm; G-LIFT nominal PASS, and the deposited K-NECK control fails at −0.266 mm < 0.300 (BR-bogie-B +9.00°, lift 6.05). The endpoints-only K-NECK FAIL is informational, not proof of intermediate-angle discrimination.
- Shape critic: **ACCEPT, 0 geometry blockers.** Owner persuasion YES, decisive: 49 of 57 Table meshes bit-identical to N11, 22/22 tyres at Z 0, the front-low bogies match the solved photographs. Final-bytes addendum: **ACCEPT**, 0 regressions (99 of 115 meshes bit-identical; only the 16 nacelle halves change, at the starters). The charcoal starter removes the white peg (978 px at the engine camera) but still reads as a dowel in close-up: shipped charcoal with the optional-snip disclosure.
- Defender: **configuration ACCEPT** (front-low at about 10° over the rear-low N12-RL). Final-bytes addendum: **ACCEPT WITH FIXES**; B1 CLOSED on blend cee0dadf… (independent ray check: all four starters charcoal in both scenes; independent tail sweep +2.4367 mm, 0.004 mm from the recorded reader); B2 CLOSED: completed deposited/predicted K-NECK full-angle control −0.266 mm fails as required; B3 required text fixes F01–F11 (N12-add-def.md), applied by the conductor before the lead's final review. Final (N12-add-def.md, ## Final): **ACCEPT WITH FIXES**, B1 and B2 CLOSED, B3 four remaining text corrections (K-NECK endpoint wording, two LESSONS wordings, final hashes), all applied in this text; release recommendation **ACCEPT** on this exact pair after them. No geometry change or N12-RL substitution requested.

**What the owner was right about:**
- **Tail strike.** In N11's 14.88° pose the aft body lay 5.47 mm below a horizontal runway plane tangent to the lowest main tyre. This is the model's wheel-contact rotation test (strike at 11.7°), not a certified operating limit; published A380 figures (FCOM DSC-20-20-50, as quoted in training summaries) put the tail-strike attitude at 11.5° with the main gear compressed and 13.5° fully extended.
- **Rear-gear configuration.** N10/N11 hung the bogies rear-low at −11.2°, from the N10 panel's B14 reading of two photographs that do not hold up (HL7622 was still rolling; the first-flight frame is blurred). The critic camera-solved real lift-off photographs: D-AIMA (TO4) wing +11.8 / +10.8°, body +0.6 / −2.4°; A6-EOC (TO2) wing +6.2 / +4.7°, body −1.3 / −2.4° (projected image-plane angles, not world-frame hang angles; converted, the wing reads about +11.1 / +10.4° and +7.3 / +5.9°). The photographs support front-low wing bogies and near-level body bogies, not one attitude for every phase. N11 at 10° would read −6.4° world on all four.
- **Proportions:** checked, and mostly right. Length 363.65 and span 398.75 mm are exact at 1:200, fin, tyres and axles exact; the table heights match the Airbus AC MRW column within 0.25 mm (largest about 0.241 mm). The legs are at loaded static length (airborne oleos an estimated 2.3–2.9 mm longer, from photographs and AC pit allowances, not an Airbus stroke figure), and the aft belly is 0.43–0.93 mm low at X 200–290 (next cycle, item 1).

**What changed from N11:**
- **Stand s4a at 10°** on the existing fore-body socket: seat pitch 9.859–9.967° at both CG estimates, flex 0.14°, belly 55.27 mm and lowest hung tyre 42.97 mm above the base (deposited stand-gate estimates; the displayed blend reads 55.08 / 44.17 mm), tip-over 22.5°, stress 0.86 MPa, 1:29:12 total estimated time (1:22:10 printing) / 21.35 g, no supports (worst overhang 44.52°).
- **Front-low stop pads (G1A, P0):** the B14 pad stock is removed (r8 pads). Deposited hang W 17.70 / 17.71°, B 11.97 / 12.00° body frame, world on the stand **W +7.84 / +7.85°, B +2.11 / +2.14°**.
- **Charcoal engine starters (P3):** the Ø1.455 × 2.600 mm print-support stem at each spinner tip prints charcoal (N11 white). P3 9:19:33 / 127.13 g / 233 changes; its plate cap was raised to 9:25 / 128 g / 235 (amendment 1).
- **C1 coupons** carry the N12 pads (`34a4aae2…`).
- **Unchanged:** P1F, P1A, P2 byte-identical to kit-b18; G1W too. Livery, 4 AMS colours, P2S, 0.4 mm nozzle, 0.12 mm layers.

**Path to release:**
- **Lead ruling** (R1–R9): stand 10°, front-low pads, charcoal starter, static legs disclosed (telescoping oleos rejected: 0.20–0.33 mm walls), aft belly deferred, new gates G-TAILSTRIKE and G-BOGIE-DIR, every gate run on N11 first (G-TAILSTRIKE −5.468 FAIL, G-BOGIE-DIR FAIL).
- **Amendment 1:** P3 ships charcoal with the raised P3 cap; ASM-SWING v2 official, with a bearing-first check and a BL-bump control, or the centred-only fallback; C1 ships the N12 coupons.
- **The first kit was packed with N11's white P3 and N11's coupons**, against amendment 1. The airframe builder missed two deadlines to re-pack, so the conductor re-packed from the builders' checked plates: kit chain 6/6, BYTE-ID PASS, caps PASS, a stale-stand control fails.
- **Amendment 2:** the swing gate of record is centred-only (0.00 × 4, disclosed); solved-seat v2 is an unverified diagnostic. C1-MATCH v2 compares each coupon with production plus its declared modifier (CTL-stop-W/B +0.30 mm pad, CTL-free-W/B closed). The airframe tail-strike reader is withdrawn; the record is min(challenger deposit replay, final-blend reader) with the two within 0.20 mm.
- **Final run** on kit-n12 and the charcoal P3: KIT-PLATES 9/9, kit-mode print set, blend built from exactly the shipped parts, starter gate, renders and boards.

**Gates on the final bytes.** Every negative control fails on its own predicate.

| Gate | Result | Limit | Controls that fail |
| --- | --- | --- | --- |
| G-TAILSTRIKE (record) | min(+2.377 deposit replay, 2.432 final blend) over pitch 9.70–10.25°, hang ±0.5° | ≥ +2.00, readers within 0.20 | N11 scene −5.468; 11.25° +0.73 to +0.92 |
| G-BOGIE-DIR | deposited W 17.70 / 17.71, B 11.97 / 12.00 body; blend world W +7.84 / +7.85, B +2.11 / +2.14 | W 17.5–19.5, B 11.0–13.0; world W +7…+10, B +0.5…+3.0 | N11 pads; level hang |
| G-STOP, G-R, G-FREE | PASS; G-R W 3.33, B 3.93 | G-R ≥ 3.00 at μ 0.40 | +0.30 pad stock; CoM 1.40 aft; `ctl_free` |
| ASM-SWING (record) | centred-only 0.00 × 4 (loaded off-bearing play up to about 0.11 mm not certified; solved v2 a diagnostic, not a PASS) | no contact | aft 0.30 mm and Y ±0.30 mm planted |
| T-STANCE / N-SHARE | 22 tyres within 0.0185 mm; pitch 0.038°, roll 0.004°; nose 15.19 / 12.11 % | 0.020; 0.05; 0.01 | existing |
| S-AXIS | 9.859–9.967° | 9.70–10.25 | N11 stand 14.88° |
| S-HEIGHT / G-STAND-PROP | belly 55.27, lowest tyre 42.97 | 54.5–56.5; ≥ 40.5 | N10 height, ±3–5 mm shifts |
| S-STAND (deposited hangs) | static 4.575, sweep 4.410 | ≥ 0.50 / ≥ 0.15 | neck widened to ±9.5 |
| G-LIFT | peg min 0.181; every other part exact 0.535, conservative 0.430, over 4 poses × the full bogie swing | peg ≥ 0.10; others ≥ 0.30 | L1 5° off-axis −0.675; L2 stand shift 0.200; K-BUMP 0.246; K-NECK −0.266 |
| K-NECK (control) | neck plant r 0.6 mm at [2.695, 4.2, 55.28] toward BR-bogie-B: conservative −0.266 at stop +9.00°, lift 6.05 (deposited and predicted gear, `s4a-glift-d-dep.log`) | G-LIFT others ≥ 0.30 | this control fails as required |
| S-FLEX, STRESS, TIP, S-PRINT | 0.14°, 0.86 MPa, 22.5°, 0 supports and 44.52° | ≤ 0.25°, ≤ 8 MPa, ≥ 18°, ≤ 45° | sections ×0.5 / ×0.4, base cut, 55° shear |
| G-START | four starters charcoal; 0 / 0 white pixels, charcoal 832 / 828 px at engine-ams and its mirror; deposited: landing 1.347 mm², overlap 0.766 mm², 0 white bead area | landing ≥ 1.30, overlap ≥ 0.70, 0 white starter pixels | N11 P3, one starter reverted, bare-trim (no starter) |
| C1-MATCH v2 | 9/9 coupons, worst 8.36 × 10⁻⁶ mm | | b18 coupons, 0.05 mm shift, B14 pads |
| BYTE-ID | P1F, P1A, P2 = kit-b18 | identical | one flipped byte |
| KIT-MATCH | 115/115 objects | | 11 controls |
| CAPS | 54.42 h / 684.64 g / 686 / 4 colours (C1 optional, 0.37 h / 1.78 g) | 68 h / 920 g / 800 / 4 | — |

**Decision record:** the lead's review, ruling, amendments 1–2 and final ruling, each reviewer's review, validation and final-bytes addendum are in [`data/n12/rulings/`](data/n12/rulings/); the gate logs are in `data/n12/air/` and `data/n12/gear/`.

**Shipped bytes:** `AirbusA380.gcode.3mf` `e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0` (kit-n12); `AirbusA380.blend` `cee0dadfc28e0498c941d5cde2d855df689c7bac106b25c9e106ded67cc94806`. Plates: P1F `669ed9a8…`, P1A `39acff1c…`, P2 `bf56fa76…`, P3 `6f5341ca…`, G1W `a6b8766a…`, G1A `a422e370…`, STAND `c9802683…`, C1 `34a4aae2…`, P0 `bdb49cff…`. Alternative kit **N12-RL** (rear-low, N11 gear plates on the N12 stand) `ff714b42…`, packed and unpublished.

**Not added (defender, do-not-add):** telescoping oleos, brake hoses and scissor links, an extra airborne leg set, a new bearing bump, a thinner separate spinner cone, raised rivets or an extra colour, a steeper body-bogie angle.

Static-height legs remain for the 22-tyre table stance. Centred swing alone is reader-checked; loaded off-bearing clearance up to approximately 0.11 mm is not certified. ASM-SWING solved v2 is an unverified diagnostic, not a PASS; C1-MATCH v2 is separately reported PASS. **The N12 kit has not been physically printed.**

**Next cycle:** the aft-belly contour (0.43–0.93 mm at X 200–290), after a matched-camera proof.

## Release candidate N11 / kit-b18: higher stand, tail detail, gear detail

Owner's requests after N10: "I think the stand should be a bit higher, like you had in your first iteration, the tail of a plane requires additional detail" and "the gear also needs detail". The N10 must-haves stay bound: plane on the stand in the take-off position with the rear gear swinging, and the model can be put on a table with all wheels down.

**Verdict: ACCEPTED for publish (lead final ruling, 2026-12-24).**
- Lead: **ACCEPT on kit-b18** `a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73` and blend `0f02364e9447be4920328bed9474809ddb00cb0ba198a304413f1d619238a551`. The lead recomputed both hashes and read every plate header. Kit totals 53.90 h / 675.78 g / 667 colour changes / 4 colours without the optional C1 coupons (54.27 h / 677.57 g with them), against caps of 68 h / 920 g / 800 / 4. Any byte change to the kit or the blend voids the accept.
- Challenger: **ACCEPT** on the re-check of the same bytes, after a final **REJECT** on evidence and documentation (below).
- Shape critic: **ACCEPT** on all three asks and the standing rules (stand height, tail, gear; take-off pose, rear-low swinging bogies, table stance), after a **REJECT** of kit-b16's tail.
- Defender: not convened this round. The critic's catalogue and the lead's rulings weighed each item's likeness against its print risk; withdrawals were checked by the critic for likeness before acceptance.

**What changed from N10:**
- **Stand s3c: 7.08 mm higher.** Belly 48.19 → 55.27 mm above the base, lowest tyre 34.37 → 41.46 mm; pitch 14.75–14.93°, tip-over 22.4°, flex 0.13°, 21.39 g, 1.49 h. The side silhouette overlap with the first stand version (`626d075`) rises from 101,710 to 116,811 px. The bogies still hang rear-low at −11.30 / −11.28 / −11.15 / −11.24°.
- **Tail (P1A, P2):**
  - T1: the upper rudder hinge line runs to the fin top, from body Z 92.09 (nominal end Z 117.491);
  - T3: the lower rudder root gap at Z 55.5;
  - T5: the elevator hinge lines at 71 % chord, to |Y| 48.333;
  - T6: the elevator splits at |Y| 12.2 and 43.5;
  - T7: an alloy APU nozzle with a Ø 2.10 mm bore;
  - M5: the starboard APU intake (3.0 × 1.6 × 0.5 mm).

  Visible change at the owner cameras: T1 10.98, T3 5.06, T5/T6 27.36 mm² at the tail camera and 44.22 mm² from above.
- **Gear d9 (G1W, G1A, C1):** dished wheels with a hubcap on all 22 wheels (G1v2), a thin tapered wing-gear door (G2, 0.65 mm wall) and 16 alloy brake discs on the inner wheel faces (M2). Visible change 20.35 / 47.16 mm² (gear side / table side), 22.23 and 23.09 mm².
- **Proof plate P0** rebuilt from the d9 parts (`d3ce202f…`), with its pivot gates re-read.
- **Blend** built from the printed parts and matched object by object to the kit (115/115). It now shows the outer pylon tops 3.44 mm taller and the nacelle intake plug, both as printed.
- **Unchanged:** P1F and P3 are byte-identical to N10; the livery, 4 AMS colours, P2S, 0.4 mm nozzle and 0.12 mm layers.

**Path to release:**
- **Stand s3a → s3c.** s3a raised the N10 swan-neck's height dimensions by 7.08 mm with the same shape, peg, pad and 42° saddle. s3c reshaped the saddle-cone root (C08) so that every three-layer step is at most 45°; deposited, the worst is 44.45°.
- **Gear d1 → d9.** G1v2, G2 and M2 passed their visibility and print gates. G3–G6, M1 and M3 failed visibility (under 2.0 mm²), unsupported-area or overhang gates and were dropped (README, Disclosures).
- **Tail: the W-SKIN saga (rulings C05-WSKIN-3 to 11a).** Each groove cut into the thin tail skins changes how the slicer routes the beads around it, so the wall, fidelity and re-route gates were rewritten in ten rulings, each with its reason and planted controls. Late clauses were also run with N10 as the candidate; R1 in its absolute form failed N10 itself and was made local.
  - WSKIN-5: one T1 try failed the old inside-skin gate and was removed.
  - WSKIN-6/7: the deeper T2 notch failed G-WALL; T3 alone passed; graft B (T5, T6) failed INSIDE-P v2 at the left root by 0.0014 mm.
  - **kit-b16** packed T3, T7 and M5 starboard only. **The critic rejected it:** it kept 24.9 % of the visible tail upgrade, with no stabilizer or upper-rudder detail.
  - WSKIN-8 reopened the stop rules: INSIDE-P v3 reads the skin against N10's skin, graft B and T1 were re-read, and the T3+T1 fallback was sliced.
  - WSKIN-9 made the summed visibility (evvis) INFO only and added G-REROUTE. **kit-b17** (`5499d805…`, T3 only, P2 as N10) was packed while its controls were resized.
  - WSKIN-10/11 fixed the R1/R3 scopes (R1 read locally; R3 skips samples inside each item's removed volume) and resized the missing-run control to 0.80 mm. Graft B and T3+T1 then passed with every control failing: **kit-b18**.
- **Challenger final on kit-b18: REJECT (evidence and documents, no geometry fault).**
  1. C05: the official P2 G-WALL run used the A-P2 station list, including the withdrawn T6-71.5 line, so its 2c clause and merged-stock control were read 20.86 mm outboard of the shipped groove.
  2. C01: the stand lift sweep ended 0.04 mm short of its endpoint.
  3. C11: the six-camera withdrawal table and several disclosures were missing.
- **Fixes (C05-WSKIN-11a and builder):** 2c is N/A where the shipped scope has no N10 merged stock: P2 0/689; P1A 6/247, where a planted deletion fails 1.022 > 0.943. The lift sweep was rerun to the exact endpoint t = 14.1428 (0.351 mm conservative clearance). The disclosure table was added. **Re-check: ACCEPT** on the unchanged bytes.
- **Critic final: ACCEPT.** It flagged the nacelle intake plug, a pre-existing white Ø 1.71 mm stem through each spinner. N10's renders used display nacelles and hid it. The lead ruled it ships disclosed as the next cycle's first item; the four nacelle files are byte-identical to N10.

**Gates on the final bytes.** Every negative control fails on its own predicate.

| Gate | Result | Limit |
| --- | --- | --- |
| G-VIS (tail, at the best owner camera) | T1 10.98, T3 5.06, T5/T6 27.36 (plan 44.22) mm² | ≥ 2.0 |
| G-WALL 1/2a/2b′ (P1A, P2) | PASS; controls P2 K-RUN 0.503, K-BOTH 0.302, K-GAP 0.419; P1A 0.395 / 0.319 / 0.455, K-RUN-RIM 0.399 | controls > 0.300 |
| G-WALL 2c | P2 N/A (0/689); P1A 6/247, 0 failures; K-MERGE 1.022 | > 0.943 fails |
| INSIDE-P v3 | all events PASS on P1A and P2; K-RIM-M5 0.0922 | > 0.0735 fails |
| G-REROUTE R1-local / R2 / R3 | PASS; R1 control 0.1131, K-MISS-80 fails at e0 (P1A) and e2 (P2) | R1 > 0.0800 fails |
| G-BYTE v3 | 28 objects, piece 1.55 × 10⁻⁶, total 1.54 × 10⁻⁴ mm³; rotated-wing control fails | total ≤ 1.19 × 10⁻³ |
| Tail engravings (deposited) | T1 0.306–0.308 deep × 0.426; T3 0.331–0.338 × 0.480; T5 0.254–0.271 × 0.433; T6 0.254–0.268 × 0.480 | per ruling |
| T7 nozzle / M5 intake | station wall 0.435, end cap 0.367; M5 open share 0.793, roof 0 | ≥ 0.40 / ≥ 0.34 |
| G1v2 / G2 / M2 | rims 22/22, flanks ≤ 42°; door 0.627 (member 0.475); discs 16/16 ≥ 5 layers | ≥ 0.55 (0.45) |
| G-P0-ID / pivots | P0 meshes = d9 within 7.2 × 10⁻⁷ mm; WR/BR radial 0.100–0.153, captures 14/14, 17/17 | — |
| S-STAND | pitch 14.74–14.92°, tip 22.43°, flex 0.134°, belly 55.27, lowest tyre 41.46, peg 0.186 / 0.195 | ±0.5°, ≥ 12°, —, 54.5–56.5, ≥ 40.5, 0.15–0.25 |
| G-LIFT (stand) | 0.351 conservative to t = 14.1428; controls L1 −0.868, L2 0.200, K-BUMP 0.197 | ≥ 0.30 |
| S-PRINT (stand) | 0 supports, lean 37.22°, three-layer step 44.45° | ≤ 40°, ≤ 45° |
| G-REARLOW | −11.302 / −11.277 / −11.154 / −11.243° | −12 to −9° |
| T-STANCE (table) | 22 tyres ≤ 0.0185; pitch 0.038°, roll 0.004°; bogies ≥ 3.46° off stops; nose 15.2 % / 12.1 % | ≤ 0.05; ≥ 2.0°; ≥ 2 % |
| Kit-match (blend) | 115/115 objects, controls 8/8 | — |
| P-COST | 53.90 h / 675.78 g / 667 / 4 colours | 68 / 920 / 800 / 4 |

**Ratified dispositions:**
- **Withdrawn for likeness or print:** T2 (with notch and groove-only), T4, M5 port (a likeness gain: the real A380 has one, starboard, intake), the T6 43.5 notch and, separately, the T6 71.5 line. The six-camera table is in the README.
- **evvis is INFO** because it counted slicer re-routing below one bead width; K-OUT2 was retired.
- **Evidence limits:** K-SPREAD planted 168/200 tiles; K-MISS-RIM-80 fired at e2, not e0; the body-joint splice sub-clauses were not re-certified on the changed plates; the R3 mask is anchored to clusters of changed faces, not to named cutter volumes.
- **Mass convention:** 675.78 g is the plate accounting; the packed per-slot values sum to 675.76 g.

**The three largest remaining differences:** the white intake plug in all four engines (N12 item 1: trim it at least 3 mm behind the lip or print it charcoal, gated by zero white pixels inside the intake); the rudder split, hinge bridge, fin-tip seam, outer elevator split and stabilizer pivot fairing still missing; the gear's struts, collars, steering, brace knees and beam relief as in N10.

**Not verified:** a physical print, the pivots' free swing, every fit, the stand's balance, and how the new tail lines, wheel dishes and brake discs look in plastic. Print P0 first.

## Release candidate N10 / kit-b15G: 1:200, take-off stand with swinging main bogies, table stance

Owner's request, repeated at least five times: "plane on the stand, takeoff position, rear gear is flex and moving. also I should be able to put the model off the stand on a table". Then: "your first attempt was correct with a longer stand and rear gear lowered down - the rear wheel of a rear gear was lower". N5–N9 had replaced the moving bogies with two glued gear sets and moved the stand to a 5° landing flare. The brief declared that substitution void; the owner's must-haves were bound with no fallback below them.

**Verdict: ACCEPTED for publish (lead final ruling, 2026-12-24).**
- Lead: **ACCEPT on kit-b15G** `3a9b9d6b8b80532d617771a3b51d34fecda71a5126f4448251025b614e058861`. The lead recomputed the hash and passed all 14 acceptance items on its own evidence first. Kit totals 53.99 h / 676.74 g / 673 colour changes / 4 colours (53.62 h / 674.95 g without the optional C1 coupons), against caps of 68 h / 920 g / 800 / 4.
- Challenger: **ACCEPT** (final2 ACCEPT WITH FIXES, then the fix confirmation on the same sha). Two earlier final REJECTs are listed below.
- Shape critic: **ACCEPT** on b15F. The visible difference b15F → b15G at the owner cameras is 0.0000 / 0.0000 / 0.0625 mm² (limit 0.50; a +0.5 mm bump control fails), so the verdict carries.
  - The swan-neck stand meets the critic's spec.
  - The blend has no ghost meshes.
  - The rear-low hang matches 626d075.
  - The table pose has 22 tyres flat.
- Defender: argued in the panel rulings (pivot type, no loose pins, what not to add).

**What changed from N9:**
- **Scale 1:200** (N9 ×1.25): 363.65 mm long, 398.75 mm span. A 1:250 body already needed 207 mm diagonally on the bed; at 1:200 it no longer fits, hence the split.
- **Two-part fuselage.**
  - Split at X 263.584, 0.70 mm from the windows and 1.885 mm ahead of the fin.
  - A one-way gable key (18.0 wide, 12.0 engagement, a 3 × 45° chamfer at the lower starboard edge only) on the aft part, in a receiver in the fore part with no support inside.
  - As printed: seam gap 0.060, step 0.069, axis 0.004°.
- **One gear set, glued once; only the four main bogies move.**
  - Each bogie is two halves glued once around a closed Ø 2.76 eye in the leg, on an integral Ø 2.50 axle.
  - The pin sits 2.10 mm aft of mid-wheelbase, so gravity holds the bogie on a single stop.
  - The stop is at +4° in the body frame, which on the 15° stand hangs the bogies rear-low at about −11.2° in the world.
  - On the table the wheels push the bogies flat.
  - The nose gear is fixed and extended. It is fitted along its 8.5° raked axis.
- **Stand:** a tall white swan-neck (C² S-curve, 9.8 mm neck, 42° saddle cone, 156 × 64 mm oval base, 20.91 g) at **15°** take-off rotation. It replaces N7's 5° landing stand.
- **Ballast:** a 100 % infill zone in the fore body at X 6–100 puts the centre of gravity at X 161.8. The nose wheels then carry 15.2 % on the table, and at least 2 % for any main-gear load split.
- **Proof plate P0:** a wing and a body bogie with their leg ends, to print and check before the 21.7 h fore body.
- **Kept from N9:** the tail cone and APU nozzle, the livery, 4 AMS colours, P2S with a 0.4 mm nozzle and 0.12 mm layers.

**Path to release:**
- **The owner's override (B14) of the first N10 stance.**
  - The first N10 rulings hung the bogies front-low (world +8.5° / +2.0°) on a short wedge stand at 10°.
  - The owner pointed back to the first stand version (commit 626d075): a tall stand with the rear wheels lowest.
  - B14 set pitch 15°, stops at +4° body (−11° world, rear-low), the same single-stop mechanism, and a tall swan-neck with the belly at least 45 mm and the tyres at least 25 mm above the base.
  - A real lift-off photo shows the bogies about level, and Airbus wing bogies are trimmed tail-down, so the rear-low direction is right. The extra 5–7° is the owner's choice and is disclosed.
- **Gear r9 → r9d → r9e.**
  - r9 put the pads at 14.28 / 8.14. r9/c cleared nine carried FAILs, including a stale G-JOINT reader and a real torque-link cap collision.
  - r9/d:
    - gland and strut-rod ridge trims (G-GLAND-DEP 0.0004–0.0009);
    - a connected allow-list predicate;
    - a pin/bore seat solve (stops +3.58 to +3.73°, world about −11.2°);
    - G-JOINT bound once per plate hash.
  - r9e sheared the nose-leg tenon above Z 19.935 to the 8.5° stroke (B14h).
- **Fore body f132 → f136j → f139c.**
  - The nose-socket land seat went through B14a–g: a self-supporting 45° fill; the flange corner chamfered on the gear; mouth-ring reach ≤ 0.85 with an explicit two-hop rule; the bond as maximum centre spacing ≤ 0.445; and the control direction checked.
  - Then the nose-leg fitting fixes:
    - B14h leaned the socket bore to the 8.5° stroke;
    - B14i trimmed the bay key tongue along the swept leg;
    - B14j widened the bore's X+ wall by 0.040 to put the fit inside the 0.07–0.13 band (0.086).
  - f139c does the tongue trim in one pass, because a re-import had re-triangulated the body and moved the skin by 0.006.
- **Stand b10 s1 → s2 → s2c.** s1 was a straight strut with a kink. s2 is a smooth swan S to the critic's spec. In s2c the saddle cone went 44° → 42° after the challenger found a 90° pad face; deposited, it is 44.09°.
- **Challenger final on kit-b15F (`321445b4…`): REJECT.**
  1. The complete printed nose leg, moved along its ruled 8.5° fitting stroke, hit the socket land: 1.30 mm² at 4.32 mm, witness (26.068, 0.027, 19.892). A vertical push hit the lower wall. Two readers that each checked half the leg had both passed.
  2. `kit_chain.py` never read the packed plate records: a mutated packed filament map (1111 → 4444) still passed.
- **Fixes:**
  - B14h, B14i and B14j as above.
  - A new gate, **G-INSTALL**, moves the complete deposited leg along one straight 8.5° path against all packed fore-body stock. It must pass with 0 overlaps and at least 0.02 mm of gap. Its four controls (the b15F kit on 8.5° and on vertical, a 5° tenon, the new tenon in the old bore) all fail.
  - `kit_chain` v2 separates the source digest from the packed records and asserts the plate index, filament maps, objects and filament records. All six mutation controls fail.
- **Challenger final2 on kit-b15G: ACCEPT WITH FIXES, gate evidence only.**
  1. W-SKIN's inherited bay mask hid an exposed starboard skin patch: a planted 0.17 mm thinning read 0.0000 and passed. The fixed reader never masks an exterior-facing edge; the thinning now fails at 0.0850 (port 0.0951), and b15G passes at 0.0250.
  2. The production land-seat (d) run had an empty scope (step 0.000). The release run is now bound with the fill: 0.159 mm, 0 isolated starts, 45.02°.

  The fix confirmation is **ACCEPT** on the same sha.

**Gates on the final bytes.** Every negative control fails on its own predicate.

| Gate | Result | Limit |
| --- | --- | --- |
| G-INSTALL (nose leg, full path) | 0 overlaps, min gap 0.02765 (lower bound 0.02627), seated 0.0327 | ≥ 0.02 |
| G-FIT-N | X+ 0.0861, ±Y 0.100, X− 0.154 | 0.07–0.13 (X− ≤ 0.16) |
| G-JOINT-KEY | wrong hand 0.402, 180° 0.339 | ≥ 0.30 |
| Mouth ring | reach 0.840, spacing 0.4418, b-sym 0.0032 | ≤ 0.85, ≤ 0.445 |
| Land-seat (d) | 0.159, 0 isolated, CAD 45.02° | ≤ 0.21, ≤ 45.5° |
| NBAY CLR / SUP | 0.304 / 0 mm³ | ≥ 0.30 / 0 |
| W-SKIN v6 | 0.0250 | single-layer cap |
| N-STOCK | 1.329 (challenger 1.362) | ≥ 1.20 |
| G-REARLOW (stand) | −11.30 / −11.28 / −11.15 / −11.24° | −12 to −9° |
| T-STANCE (table) | 22 tyres ≤ 0.0092; nose 15.2 % / 12.1 %; bogies ≥ 2° off stops | ≤ 0.05; ≥ 2 % |
| S-STAND | pitch 14.78–14.95°, tip 24.2°, belly 48.19, lowest tyre 34.37, gear gap 4.41, peg 0.186 / 0.195 | ±0.5°, ≥ 12°, ≥ 45, ≥ 25, ≥ 0.50, 0.15–0.25 |
| J-SEAM | gap 0.060, step 0.069, axis 0.0036° | ≤ 0.10, ≤ 0.08, ≤ 0.10° |
| P-COST | 53.99 h / 676.74 g / 673 / 4 colours, plate margin ≥ 4.65 | 68 / 920 / 800 / 4, ≥ 3.0 |
| Gear r9e | 220 gates, 0 FAIL; 147 controls FAIL | — |

**Ratified dispositions:**
- **LAND-ID is INFO.** The packed P1F differs from f137 by 9 moves (11 against f138c), all on layer Z 19.8752 at X 21.0–25.7, none on the ring loops. The full land, ring and bay set was re-measured on the shipped G-code.
- **f139 → f139c** is a one-pass implementation of the same ruled geometry.

**The three largest remaining differences:** the bogies hang 5–7° steeper than at a real lift-off (the owner's choice); the nose-gear door slab is about 2.5 mm over scale; the main gear reads heavy (Ø 5.50 pivot drums, track +0.50 / +0.60 per side).

**Not verified:** a physical print, the pivots' free swing, every fit, and the stand's balance. Print P0 first.

## Release candidate N9 / kit-23c: tail cone and APU nozzle (P1 only)

Owner's request: "I think the end of a plane lacks detail too". The tail cone in N6 and N7 ended in a flat white plug with a dot.

**Verdict: ACCEPTED for publish (lead final ruling N9-final2, 2026-12-23).**
- Tail critic (shape): **ACCEPT V1b.** 0 of 4 cues (notch or shelf, rings or creases, alloy outside the tip, wedge under the nozzle) at the owner camera, r07, r05, r02, r01 and the rear-3/4 and under macros, AMS and grey. The colour step at X 281.00 is 0.0001 mm. It reads more like the photos than the 0.60 mm nozzle (R1-F1): 1.05 proud, inside the real 0.80–1.20.
- Challenger: **ACCEPT kit-23b** (`75e00185…`) on independent runs of every final gate, after one REJECT (below).
- Print file: `AirbusA380.gcode.3mf` SHA-256 `5842bf226f8984a9bc812bf2fa8819b432d35dcf6767da78a359673857c15454` (kit-23c). P1 G-code is `c4ae8e63…`.
  - Kit-23c is kit-23b with only the P1 plate name corrected; the earlier name read "published N6 P1". Only one line of `model_settings.config` differs, and a one-byte flip in plate 2 is caught (NEGATIVE CONTROL OK).
  - P2–P7 G-code, md5, JSON, thumbnails and plate records are byte-equal to N7 kit-21.
- **Named alternative:** V2, the same tip with a 0.80 mm nozzle, already sliced. Under the corrected rule its nozzle gates pass (wall 0.500, reach 282.20, exit gap Ø 0.109); its kit and fit gates were not re-run. N7 (commit `7edf4d4`, kit-21 `eee1ed38…`) remains in history.

**What changed (P1 only):**
- **Zone at X 269.50:** the earlier tail work (t1r2d: stabilizer root fairing, strake, rub plate, fin and rudder hinge groove) forward of it. t1r2d equals N6 there within 0.0000.
- **Cone:** N6 aft of the zone boundary, to its native ring at X 278.9985.
- **Dome:** one quadratic per meridian onto the nozzle (r 1.30 at X 281.40), smoothed around the circumference (σ 3 meridians), with rings every 0.05.
- **APU nozzle:** OD 2.60 / ID 1.60, X 281.40–282.45 (1.05 proud). The blind bore floor is at X 280.20. All material at X ≥ 281.00 is alloy, giving a 0.40 collar plus the tube.
- **Side port:** Ø 0.85.
- **Support blocker:** `P1-Blocker-APU` keeps tree support off the nozzle.

**Candidates:**
- **N8 R1 / R1-F1: STOP (N8 §5).** Four gates failed:
  - K3: 29 edges at an X 266.50 step where K1 and G-ZONE contradicted each other, plus 103 at the dome end from noisy N6 slopes.
  - P-NOZ: alloy dropped in the middle layers at 0.60.
  - P-ISO: the tube's bottom-lip island.
  - L2: 0.52 mm², later shown to be an endpoint-filter artefact.

  The tail critic still passed R1-F1 on likeness and asked for a protruding nozzle.
- **N9 V1b → V4: HOLD.**
  - CAD gates all passed.
  - P-NOZ failed on every rung at 0.297–0.316. The challenger's forensics show this is the rounded bead end at the exit face, while the barrel is ≥ 0.420.
  - The ring gap is a sealed one-layer void at Z 31.96.
  - P-COST was +5.65 g / +16 against the lead's estimate of +5.50 / +14.
  - Re-slicing identical P1 bytes changes 88 % of the G-code lines (Bambu is not deterministic).
- **N9 final (kit-23): challenger REJECT.**
  - P-NOZ-G: four exit-face gaps of Ø 0.108–0.109 against 0.100, which the builder's window had clipped.
  - P-NOZ-E: it false-passed on detached flecks.
  - L2′(c′): its NLG control could not be run.
  - Six plate names were renamed.
  - V2 shows the same exit gaps.
- **N9 final2 (kit-23b → kit-23c): PASS.**
  - The lead ruled the exit gaps to be bead-cap corners of a 0.66 bead (geometry Ø 0.113, about 0.8 px at 1:250). The new limit is Ø ≤ 0.12 within 0.35 of the exit, with a missing-bead control; 0.10 holds elsewhere.
  - The challenger's same-component E rule and the seated-gap L2′(c′) metric with its BR control were bound.
  - The P2–P7 plate records were restored.

**Gates on the final bytes.** Every negative control fails on its own predicate.

CAD (V1b):
- Z0 −0.0000.
- K1 −0.0000 (≤ 0.02).
- K2 −0.0002 (≤ 0.02).
- K3: 0 edges over 5°, max 3.52°.
- K4: 0.0000 mm².
- G-ZONE: 0.00000.

Deposited (P1 `c4ae8e63`):
- P-COL″: 0 alloy segments forward of X 280.90; the forward-most is at 281.067.
- P-BORE: 0 layers.
- P-SUP: −1.24 mm² against N6, and 0 contacts at the nozzle.
- P-ISO′: 0 new.
- P-PORT: span 0.60 (≥ 0.59).
- P-NOZ-W: 0.419989 (≥ 0.40). Control: 0.300005.
- P-NOZ-E: 36/36, min 282.4496 (≥ 282.40). Controls: detached tip, fleck fixture and empty side.
- P-NOZ-G:
  - exit band max 0.1092 (≤ 0.12);
  - barrel max 0.0913 (≤ 0.10);
  - one enclosed void (Ø 0.6078, enclosure rules i–iv).

  Controls: a cut outer bead gives Ø 0.2000 with W and E still passing; opening the void to the skin fails.
- L2′(a)(b) pass. L2′(c′): 0 candidate-only lateral rays. Controls:
  - BR +X fails by 0.030;
  - the BR −X metric check fails by 0.117.

Kit:
- K-BYTES/B0: P2–P7 G-code and all plate records equal kit-21. Controls: kit-23's renamed plates and a one-byte flip on each plate.
- P-COST: 31:32:37 / 422.95 g / 4 slots, P1 295 changes. Controls: 296 changes and 450.01 g.

**Disclosed:** plan taper (N6 kept, 0.35–0.54 per side fuller than AC p.35), lower-lip overhang, metal tip from X 281.00, 0.50 rim, dome-end smoothing, exit rim (rounded bead caps), sealed internal void, P1 cost +0:26:36 / +5.65 g / +16, slicer drift, P1 plate name, and no physical print. See the README's Disclosures, item 1.

**Process notes:**
- Two consecutive STOP/HOLD rulings came from gates that could not be satisfied by any geometry: the P-ISO island under a protruding tube with blocked support, and a ring gap read at the bead caps.
- Each was resolved only by forensics on the deposited stock.
- See `aircraft-experts/LESSONS.md`.

## Release candidate N7 / kit-21: 5° landing stand with a plug-in stand gear set (P4, P6)

Owner's requests: "that is not correct alignment of the gear for landing or takeoff and gear lacks detail" and "I think the end of a plane lacks detail too". N6 stood at 15° nose-up (lift-off) on glued take-off bogie sets.

**Verdict: ACCEPTED for publish (lead final ruling, 2026-12-23 08:35).**
- Shape critic: **ACCEPT** (u11b).
- Challenger: **REJECT under the literal A14 wording** (R3-S v3: BR 16 filtered spans per phase wider than 0.020, max 0.0215; the ruled C3 pins lie outside the A14 domain). Its measurements are accepted unchanged. The REJECT is **overruled by the lead final §1–2**: the BR ribbon lies inside the socket mouth and pairs to a P1 socket-wall step, so on the skin datum it reads 0.402 / 0.206 (cap 0.60); C3 is replaced by the in-domain C3′, which fails as required.
- Print file: `AirbusA380.gcode.3mf` SHA-256 `eee1ed3838b8cad8e969ad8cb7109ed5d66ef618ce6062be9f5858eabb910af7` (P4 `f0eaf62e…`). K-BYTES and B0 pass on the committed file.
- **Named alternative: N6**, commit `4f7a196`, `AirbusA380.gcode.3mf` SHA-256 `c50f00abb43f641a4c9ec27e091e0240faa8a7b10b5c775ef53916909fc8c32c` (15° stand, glued take-off bogie sets).

**The owner's tail request is NOT delivered in N7.** P1 is the N6 P1 (TF5 fallback, byte-equal). The t1 tail work (APU nozzle and band, re-lofted taper, ports, THS fairing) is held to N8.

**What changed:**
- **P6 stand (D5):** the aircraft now sits **5° nose-up, the landing attitude** (the flare before touchdown), on a level base. At 5° the gear stands under the aircraft and is visible from the owner's camera; 15° is a lift-off attitude.
- **P4 stand gear set (new):** five one-piece stand units (N, WR, WL, BR, BL). Each is a leg with its bogie and wheels, and they plug into the belly sockets.
  - In the posed blend the wing bogies are at +14.000° and the body bogies at +5.000° in the world frame.
  - The D15, D8 and sign controls fail, as required.
- **Kept from N6:** the table set (P5 bogies, P7 legs), body P1, P2 and P3. The tail is not changed: the t1r2d tail failed its gates, and the tail work is held to N8.

**Candidates** (details in [data/n7-report.md](data/n7-report.md)):
- **u10 (A10): STOP.** R3-P-D coverage was BR 63.3 % and BL 63.7 % (rule ≥ 90 %). The slicer drops the thin outer band of the 0.22–0.30 lip. Kit-20 `c4d0b855` was not published.
- **u11 (A12): STOP.**
  - G-WIDTH: the B drag brace measured 0.407 / 0.408, below 0.45, from the 0.25 brace end.
  - T-CLIP (c): the tenon underside was exposed, 0.759 mm².
  - The diagnostic sweep found that B gap 0.23 passes both gates.
- **u11b (A13): PASS on the builder side.**
  - B aft brace gap 0.23 (measured 0.2312), tenon slot filled, flat clip plane at Z 8.97, cylinder extension trimmed at |Y| ≥ 10.000.
  - The N, WR and WL units are byte-identical to u10.
- **u11b R3-S v3 (A14, evidence only): challenger REJECT under the literal wording, lead final ACCEPT.** BR fails the 0.020 width clause (16 spans per phase, max 0.0215); BL passes. The lead final §1 dispositions the BR in-mouth ribbon as a datum mis-pair and §2 replaces C3 in-domain. Builder and challenger runs are byte-identical (`638cac4a…`).

**Gates on the final bytes.** Every negative control fails on its own predicate.

T-CLIP and lip identity:
- T-CLIP (a) 0.000000 mm³; (b) 98.1 %; (c) 0.0000 mm².
- LIP-ID: byte-identical to u10.

End gaps and CAD:
- A10-S2 end gaps: B 0.2312, W stay 0.2012, W forward brace 0.2502.
- CAD gates: PASS with 5 disclosed fallbacks.

Print and joint gates:
- G-WIDTH, G-COLOUR, G-JOINT 5/5 (B engagement 2.50) and G-V4-D pass on the gate P4 and the kit P4. The thinnest member is the body-gear drag brace upper, 0.452 / 0.455 mm against 0.45 (challenger, 237 stations).

Seating and insertion:
- SEAT-D and SEAT-MAP pass.
- G-INSERT-D (fixed datum, ZC 0.004) passes with the seat patch first on 17/17 poses. Min clearances (≥ 0.03) are BR +0.1418, BL +0.0640, N +0.1200, WR +0.0645 and WL +0.0805.
- The B cap 0.2392 and W cap +0.302 / +0.31 controls FAIL, as required.

R3-S:
- A13 run: counted_over_cap 0. 45 single-column points, 0.0005 wide, are filtered, and none is continuous with the cylinder.
- The broad-lip control (seats lowered 0.40) counts 17843 and fails, as required.
- **A14 v3, BR in-mouth ribbon dispositioned per lead final §1; C3 replaced in-domain.**
  - BR: 16 filtered spans per phase over 0.020 (max 0.0215), raw max 2.08 (lip to a P1 socket-wall step at Z 9.940). The whole over-cap component lies inside the 1.605 socket mouth (witness r 1.226–1.246); on the skin datum it reads 0.402 / 0.206, under the 0.60 cap.
  - BL: PASS, raw max 0.861, no filtered span over 0.020.
  - Both hands: 0 erosion-stable discs (largest sampled about 0.022 mm against the 0.050 disc), 0 crossings, 0 host misses outside the mouth.
  - Controls fail as required: C1 0.80 stable, C2 1.20 stable, C3′ (in-domain 0.10 × 0.10 patch at (147.09, ±9.85), flange lowered 0.45) FAIL on both hands with 40 stable centres and max 0.839, C4 0.700 with 23 centres, C5 exit 2.
  - Builder and challenger JSONs are byte-identical (`638cac4a…`, 0.000 delta against 0.005). Evidence: `data/n7-r3s-v3-*`.

Stand and kit:
- A1/A2, G-STAND, K-BYTES, B0, G-SLOTS, G-COST, K-PROJ and K-RESLICE pass.

**Gate-method changes in N7** (justified in [data/n7-report.md](data/n7-report.md) §H and the stage sections):
1. **R3-P-D → R3-S.** The lip step is now measured on the deposited G-code stock (the challenger's `r3_stock.py`), not CAD rays paired to deposits.
   - Erosion-stable 0.025 mm witnesses are used.
   - A single-column width filter (≤ 0.02) removes 0.0005 mm slicer spikes. A broad over-cap lip still counts, as the control shows.
   - A14 (v3) runs the challenger's `--full` mode: 3D member attribution of each deposited interval, the clipped inboard lip plus 0.30, a 1.00 window, a 0.050 erosion disc and the 1.605 mouth exception for missing hosts. The lead final §1 fixes the skin datum for in-mouth, lip-attributed columns whose host is a socket-wall step above the land (cap 0.60, width 0.020 and disc 0.050 unchanged).
2. **G-INSERT-D fixed datum.** Every pose, including the yaw poses, is measured as `clear_abs` against the frozen seat datum (`absolute_offset`), with no re-seat per pose.
   - The Z scan is 0.004 coarse plus 4 bisections.
   - The B cap control is also run cap-only, with the cylinder kept out of the sweep.
3. **The W cap negative control is recalibrated** to e = +0.302 / +0.31. The A11 +0.22 control was mis-sized and could not fail.
4. **A10-S2 end gaps** replace the A9 s3 band rows (8 superseded rows, replacements 8/8 met).
5. **T-CLIP (a/b/c) and LIP-ID** are new for the A12/A13 seat geometry, each with a u10 or twin negative control.
6. **G-WIDTH thresholds are unchanged** (WMIN 0.45). Its M-CHAIN and M-f method notes are kept from N6.

**Disclosures** (lead final §3; the same ten as the README):
1. Brace-end gaps to the airframe: W stay and B 0.20 (CAD), B aft 0.23, W forward 0.25; CAD 0.20 deposits as about 0.03–0.04.
2. N-stand brace 1.60 inside the doors (NBRACE = 0); WLG forward brace not added (WBRACE = 0).
3. BLG seat: the Ø 2.05 cylinder stops 0.24 below the belly; the tenon is clipped below Z 8.97 and the slot is filled; the seat lip is inboard only (|Y| ≤ 10.00).
4. R3 on deposited stock (A14 v3): BR has an in-mouth ribbon 0.0215 wide that pairs to a P1 socket-wall step; it reads 0.402 / 0.206 on the skin datum, dispositioned per lead final §1; C3 replaced in-domain (§2).
5. BTA Ø 0.75, aft at 15° / 30°. N CAD R3-P 0.475 against the 0.45 design check (INFO; the deposited gate passes).
6. NLG axle −0.75. Table set N6 fb4 (layer-quantised W seat 0.015 / 0.135). P6 is run5 `50516a36`, with the A4/A5 run5-vs-N6 peg proof.
7. P4 is supplied pre-sliced: **do not re-slice P4** (the gates are on the shipped G-code).
8. No physical print or fit test; all fits are proven on deposited G-code only.
9. **The owner's tail request is NOT delivered in N7.** P1 is the N6 P1 (TF5 fallback, byte-equal); the t1 tail work (APU nozzle and band, re-lofted taper, ports, THS fairing) is held to N8.
10. Kit totals 31:05:45, 417.30 g, 500 changes and 4 slots, against caps of 36:00:00 / 450 g / 4.

**Totals:**
- kit-21: **31:05:45, 417.30 g, 500 colour changes, 4 slots** (caps 36:00:00 / 450 g / 4).
- P4: **2:10:16, 26.28 g, 53 changes** (caps 2:35 / 31.0 g / 64).

**Views:**
- [owner camera](views/n7/owner-cam-ams.png), [stand BLG](views/n7/stand-blg-ams.png), [BLG side](views/n7/stand-blg-side-ams.png), [BLG strip u9→u10→u11b](views/n7/strip-u9-u10-u11b-blg-top-ams.png) and [diff u10→u11b](views/n7/diff-u10-u11b-blg-ams.png).
- The top-level `stand`, `stand-side`, `liftoff` and `gear-nose/body/wing` views are re-rendered from the N7 blend with the published cameras and look (`scripts/n7/n7_views_top.py`). The published N6 `gear-body` image was blocked (the camera saw only a flat dark surface); the N7 image shows the body gear.
- `views/n6/` is kept as the N6 record.

**Artifacts:**
- [AirbusA380.gcode.3mf](AirbusA380.gcode.3mf) `eee1ed3838b8cad8e969ad8cb7109ed5d66ef618ce6062be9f5858eabb910af7`
- [AirbusA380-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/7edf4d426957701c96088e6216edfa37f161a732/AirbusA380/editable-3mf/AirbusA380-P2S.3mf) `f83b3266d7c6b4993cffc8ab430d07a4ce229c98f9cad811809e9030afa8d3dd`
- [AirbusA380-gear-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/7edf4d426957701c96088e6216edfa37f161a732/AirbusA380/editable-3mf/AirbusA380-gear-P2S.3mf) `dcf03247e561220ca4c34244a49f5f98245ee7fd8a48afe770d4bdaece5520fb`
- [AirbusA380.blend](AirbusA380.blend) `0887f36411be20042d64820f945a638dfa83518c1272eaecd879385cf6e7f6c8`
- Named alternative: N6, commit `4f7a196`, `AirbusA380.gcode.3mf` `c50f00abb43f641a4c9ec27e091e0240faa8a7b10b5c775ef53916909fc8c32c`.
- A14 R3-S v3 evidence: [challenger RESULTS](data/n7-r3s-v3-challenger-RESULTS.md), [builder run](data/n7-r3s-v3-builder-report.md), result JSON `data/n7-r3s-v3-kit21.json.gz` (`638cac4a…` uncompressed).
- Scripts are in [scripts/n7/](scripts/n7/README.md); the challenger's `br_strip.py` and README are in `scripts/n7/challenger-r3/`.

**Panel:** builder PASS (u11b). Shape critic ACCEPT (u11b). Challenger REJECT under the literal A14 wording (R3-S v3), measurements accepted; overruled by the lead final §1–2. Lead final: **ACCEPT kit-21 for publish** (`eee1ed38…` / P4 `f0eaf62e…`).

## N6 inspection-file fix: the blend opens in the stand attitude (no print change)

Owner's remark: "I do not see the plane in the takeoff stand and gear in the proper position, befoer you moved the gear straight, the angle was correct".

**Finding:** the `43f095d` blend kept the aircraft level in its body frame and tilted the stand −15° under it (object `Stand` rotated −15° about Y). The published renders hid this by rolling the camera. Opened in Blender, the file showed a level aircraft on a tilted stand, with the take-off bogies 18° toe-down under a level fuselage, which does not look like a take-off.

**Bogie angle checked in the world frame:**
- On the 15° stand, the take-off set (body frame 18.0° / 13.5° front axle low) is within 3° of level relative to the ground, measured in the posed blend: the wing bogies are 3.0° front-axle-low and the body bogies 1.5° front-axle-high. This matches the matched-length comparison with a climbing Qantas A380, VH-OQD ([photo](https://commons.wikimedia.org/wiki/File:Qantas_Airbus_A380_VH-OQD_(17046875649).jpg), CC BY 2.0): [views/n6/stand-vs-climb-photo.png](views/n6/stand-vs-climb-photo.png).
- N5's level-glued bogies followed the fuselage and pointed 15° toe-up relative to the ground on the stand, which real climb photos do not show.

**Fix:** [scripts/n6/n6_blend_pose.py](scripts/n6/n6_blend_pose.py) saves two scenes:
- **Stand (take-off):** a rig turns the aircraft, legs, take-off set, stand and cameras together, so the stand base is level at z 0 and the aircraft sits 15° nose-up. The nose tip is at z 91.0 mm and the tail-cone tip at 35.6 mm. Renders from the existing cameras are unchanged.
- **Table (level set):** the aircraft rests on the level set and the table plane.

The file opens through the camera in the print-colour look (`paint.sl`, cavity, no shadows).

**Checked by render from a level side camera** (not the rolled presentation camera): [stand scene](views/n6/blend-stand-scene-ams.png), [table scene](views/n6/blend-table-scene-ams.png).

**Artifacts:**
- [AirbusA380.blend](AirbusA380.blend) `fb744ce705a1c0d07bd19969aaf659e6ddbbe46453ca2e3614744667f219936d`.
- `AirbusA380.gcode.3mf` is unchanged (`c50f00ab…`), as are the editable projects and the STLs.

The manifest [data/n6-publish-manifest.sha256](data/n6-publish-manifest.sha256) is regenerated with 210 entries, all OK. It drops six untracked `__pycache__` files that the `43f095d` manifest had listed by mistake.

**Panel:** no geometry, slice or gate changed, so no panel round was run. The conductor made the comparison and recorded it here.

## Release candidate N6 / kit-16: take-off bogie sets (P4 only)

Owner's request: "the gear is still not in a takeoff position?" The earlier requests still apply: the take-off/landing state on the stand, a normal look on the table, and a simple mechanism.

The owner did not answer the option question, so the conductor chose the path:
1. one bounded gravity-pivot retry, designed from the deposited A1 evidence;
2. if it failed, the announced fallback of a level set and a take-off set of main bogies.

Only P4 could change. P1/P2/P3/P5/P6 had to stay byte-equal to N5 `193ca60`.

**Outcome: ACCEPTED.**
- P4 prints a level set for the table and a take-off set (`-T`) for the stand: wing gear 18°, body gear 13.5°, front axle low, hanging 0.2 mm lower.
- The owner glues one set once, or uses removable putty to swap; putty is not gated.
- The automatic tilt was not delivered.

| Artifact | SHA-256 |
| --- | --- |
| [AirbusA380.gcode.3mf](AirbusA380.gcode.3mf): six checked plates, only plate 4 changed (`c8bb753c`) | `c50f00abb43f641a4c9ec27e091e0240faa8a7b10b5c775ef53916909fc8c32c` |
| [AirbusA380-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/193ca6067c2a5ec8ff96abcf4e58eb277d2a2459/AirbusA380/editable-3mf/AirbusA380-P2S.3mf) (unchanged) | `12f5de88bc218db737bbb2aae25c65a99065dc4245ab8f5f21fcedbccb0af7ae` |
| [AirbusA380-gear-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/43f095d79918fc317e9e58f7bece6c92d1930fde/AirbusA380/editable-3mf/AirbusA380-gear-P2S.3mf): P4 two bogie sets and nose wheels, P5 legs | `e57f9a2fae546f6bfd178bfa662104d70260525af9a6ae0a1de97ad14f25d4d4` |
| [AirbusA380.blend](AirbusA380.blend) | `85fc01767d32d4ee3368bb27e828601bacf94c411254f1b3f5f8c8583e24bda8` |

**Totals:** 28:54:15, 390.89 g, 447 colour changes. P4 is 0:44:24 / 3.23 g / 0 changes.

**B0:** plates 1, 2, 3, 5 and 6 are byte-equal to `193ca60` (flip controls fail). C07, sliced_check and G13 pass with controls.

**Path to release** (each step time-boxed; fallbacks announced before each try):

1. **Lead amendment A3:** a pivot retry with Ø1.75 and Ø1.80 journals, narrowed throats, G8 clearance fixes and no bearing support.
   - The challenger tightened five gates: G8 over the connected path, peak capture along insertion, a free-hinge table solve, release-and-settle on the stand, and signed levelling torque. All were adopted.
   - **The test plate failed G4 on both journals:** WR-V1 minimum play 0.050, WR-V2 maximum 0.237, BR-V2 maximum 0.231 (band 0.06–0.20). The ruled fallback followed.
2. **k15, friction-fit sets:**
   - The shape critic **ACCEPTED** the tilt against A380 photographs (A6-EDA, A6-EDC, A6-EOC, D-AIMA).
   - The challenger **REJECTED** it:
     - the fit gate had been weakened to "≥ 50 % positive";
     - the packed BR-T came within 0.437 mm of the belly, under the 0.50 minimum;
     - the stand gate had not been checked on the as-printed seats.
   - The lead **REJECTED** k15 and ruled a snap-lug fit, a 0.20 mm drop for the take-off set, seated-stock gates and nonzero exit codes.
3. **Snap lug:** failed GX-SL after its one allowed correction (bead rounding at the lug corners; 0.12 mm staircases on the tilted notch). Fallback 2 followed: glue-notch sets.
4. **Fallback 2, fb3:**
   - The builder's G7-S used a blanket 0.073 mm allowance instead of the ruled contact solve. The conductor sent it back.
   - Measured as ruled, BR/BL-T entered the printed fork cheeks: 142 / 139 samples, up to 0.063 mm deep. No sideways position cleared them.
   - **Lead amendment A4:** a single correction, thinning the BR/BL-T lug from 1.40 to 1.10 mm above the bar.
5. **fb4:**
   - The builder's seat solve sampled the floor only to dx ±0.3 under a ±0.70 bar. It missed the aft floor edge, and the check failed by 0.0005 mm (0.0205 deep against the 0.02 limit).
   - The conductor extended the seat to the full bar width. The challenger **ACCEPTED WITH FIXES**: the change corrects the datum rather than relaxing the gate. The required fixes:
     - seat on the full printed floor footprint, re-seated at each sideways position, with floor contact required;
     - sample the whole printed bogie;
     - replace the obsolete centred control with a fixed +0.10 mm sideways error;
     - add the nine-ray seat, an off-ray floor bump and a lowered pose as controls.
   - The final `n6fb2_g7s2e.py` **PASSES** with all 8 controls failing as required (exit 0). Its values match the challenger's independent measurements.
6. **Lead final: ACCEPT** k16 `c50f00ab`.

**Gates on the shipped P4:**

| Gate | Result |
| --- | --- |
| G4F glue clearance | 0.113 (level), 0.107 (WR/WL-T), 0.092 (BR/BL-T) mm; floor tilt ≤ 0.009°; 0 isolated starts |
| G7-S stand seat | 18.009° / 13.504° (differential 4.505°); leg ≥ 0.174, belly ≥ 0.658 mm; 0 samples inside the leg; floor contact 0.000 |
| G7-T table stance (level set) | all 22 treads within 0.0168 mm; pitch 0.071°; nose 15.5 % / 10.2 % at CG 133.42 / 140.52 |
| Stand P6 clearance | ≥ 3.405 mm (challenger's independent box bound; not wired into the script) |

**Panel verdicts:**

| Reviewer | Verdict |
| --- | --- |
| Shape critic | ACCEPT (direction and magnitude of the tilt) |
| Challenger | ACCEPT WITH FIXES on the A4 seat change; all fixes applied and passed |
| Lead | ACCEPT |

The defender was not consulted on this P4-only change; the likeness was unchanged except for the tilt.

**Three largest remaining differences:**
1. the tilt is a one-time glued choice, not a moving gear;
2. no physical print, fit, swap or retention test;
3. the stand clearance comes from the challenger's check, not the build script.

## Release candidate N5 / kit-14: 1:250 rescale, one-piece body, gear fixed down; take-off bogie tilt not delivered

The N5 artifacts below are in git history at commit `193ca60`. N6 replaced only plate 4 and the gear project.

Owner's requests:
- "maybe we need to make our model bigger - then the parts will be bigger including the gears and easier to make them moving? then we can aldo consider printing from two parts but ensure that they can be firmly and sharply attached to eachother";
- "you can choose the optimal size considering the printer dimensions and what would make the [gear work] as we intended. the gear should be in a takeoff/landing state when the nose is lifted up and I can put the model on the table and the model would look normal on the table".

**Conductor's decisions** (the owner delegated the size):
- **Scale:** 1:250 (×1.45460 over kit-11), giving 290.9 mm long and 319.0 mm span.
- **Body:** ONE piece, diagonal on the P2S bed, with a 10.7 mm minimum margin to the prime tower.
- **Gear:** fixed down; no retraction.
- **Bogies:** gravity bogies that hang at the take-off tilt on the stand and level on the table.

**Outcome:** the larger model, the one-piece body and the fixed-down gear are delivered. The gear has corrected Airbus sizes and a rebuilt nose gear, and the table stance passes on the as-printed seats.

**The bogie tilt is not delivered:**
- The pivot screen failed G4 (deposited play and capture) and G6.
- The one bounded retry (amendment A1: a single-blade leg with an in-plane journal Ø1.60/1.65) failed G4 on all four variants (play 0.00–0.04 mm against the 0.06 minimum) and partial G8.
- The ruled floor ships: **bogies glued level** (never fixed at the take-off tilt, which could not stand normally on a table).

| Artifact | SHA-256 |
| --- | --- |
| [AirbusA380.gcode.3mf](AirbusA380.gcode.3mf): six checked plates, byte for byte, no model objects | `512102a697097ab319508c9ee671f2e05874d96785eb8dc59132dad84f12d1f0` |
| [AirbusA380-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/193ca6067c2a5ec8ff96abcf4e58eb277d2a2459/AirbusA380/editable-3mf/AirbusA380-P2S.3mf): P1 body, P2 flying surfaces, P3 powerplants, P6 stand and nose aft doors | `12f5de88bc218db737bbb2aae25c65a99065dc4245ab8f5f21fcedbccb0af7ae` |
| [AirbusA380-gear-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/193ca6067c2a5ec8ff96abcf4e58eb277d2a2459/AirbusA380/editable-3mf/AirbusA380-gear-P2S.3mf): P4 bogies and nose wheels, P5 legs | `8426080d4d1b84f781d5860deec94c52a451cb1481123f387e3f1f788b2b5f46` |
| [AirbusA380.blend](AirbusA380.blend), the inspection scene | `e7aa278f807b5668c3080437ea9dc06669e8edb0052b1e5d7d5821dacfd9fb71` |

**Totals:** 28:36:05 and 389.32 g, with 447 colour changes and 4 colours. The caps are 36 h and 450 g.
- P1 is 16:28:46 / 230.73 g with 279 colour changes.
- P1–P4 and P6 are byte-equal to kit-13. Only P5 (the legs) changed in kit-14.
- C07 passes: 6 plates, 0 objects, and a flipped byte fails.

### Path to release
1. **Phase 0:** the kit-11 airframe ×K, sliced. The body fits the bed diagonally.
2. **Panel reviews and lead ruling:**
   - challenger, defender and shape critic AMEND;
   - binding lead ruling with gates G1–G15;
   - fallback for the bogies: fixed level.
3. **Pivot:** the screen failed, the A1 retry failed, and the floor was applied.
4. **Body:** the re-tuned windows and grooves produced 186k needle triangles that would not pack (b5–b8), and one run reached 355 GB of memory before the conductor stopped it.
   - The fallback was the kit-11 body ×K with box fills for the bays, the three sockets and the open aft nose bay.
   - The window and groove re-tune (G11) was dropped and is disclosed.
   - Six crossing faces remain, and are disclosed.
5. **Gear:**
   - all five legs and the four bogies;
   - nose wheel spacing 4.20;
   - steering collar, torque link and drag brace;
   - BR strut moved to X 147.90 and the WLG strut made round;
   - amendment A2 settled the leg yaw: 1.5° with the leg pressed aft.
6. **Stand:** the roof-stand ×K with a re-tuned peg.
7. **Validation, first pass:**
   - **Challenger: REJECT.**
     - C01: the nose-door connector started in mid-air.
     - C02: support inside the body sockets, and the wing sockets were not gated.
     - C03: the stance was checked on CAD, not on the printed seats.
     - C04/C05: gate holes.
   - **Defender: ACCEPT WITH FIXES.** F1: disclosures. F2: the main-gear views had a camera below the table.
   - **Shape critic: ACCEPT WITH FIXES.** The nose aft doors were splayed 19.8° and must hang 0–3° from vertical; the gear views; three disclosures.
8. **Fixes:**
   - C01 plus the door tuck: PASS, with 0.586 mm² of backing at each end.
   - C02 support blockers: PASS, with 0.003–0.004 mm³ left in each socket.
   - C03 stance on the printed seats: PASS after the BR/BL land moved 0.14 mm.
   - C04/C05 gates rewritten, with their raw results disclosed.
   - F2 views re-rendered with the table hidden.
9. **Challenger re-check of kit-13:**
   - C01 CLOSED; C02 body sockets CLOSED.
   - OPEN: the wing tenon tips met the socket roof first.
   - OPEN: at the packed-mass CG (X 140.52) the nose floated 0.139 mm.
   - OPEN: gate-code holes.
10. **Lead final: ACCEPT WITH FIXES.**
    - **F-A:** wing tenon tips shortened 0.15 mm. G9-W2 PASS; the k13 legs and a roof-only obstruction fail as they should.
    - **F-B:** nose leg 0.14 mm longer. G7-L PASS at both CG estimates: the largest tyre gap is 0.017 mm, pitch 0.071°, nose share 10–16 %. The early-stop, grazing, short-nose and k13-leg controls all fail as they should.
    - The C04/C05 gate-code fixes are a recorded follow-up. The shipped bytes are unaffected, and the challenger replayed them independently.

### Panel verdicts (final)

| Reviewer | Verdict | Report |
| --- | --- | --- |
| Lead | ACCEPT WITH FIXES (F-A, F-B applied in kit-14; 13 disclosures) | `review-N5/N5-lead-final.md` |
| Challenger | REJECT; then on kit-13: C01/C02 CLOSED, F-A/F-B ruled by the lead | `review-N5/N5-final-challenger.md` |
| Defender | ACCEPT WITH FIXES (F1 disclosures, F2 views: both done) | `review-N5/N5-final-defender.md` |
| Shape critic | ACCEPT WITH FIXES (door tuck, views, disclosures: all done) | `review-N5/N5-final-shape-critic.md` |

The reports are kept in the conductor's session files. The disclosures are listed in full in [README.md](README.md#disclosures).

**Recorded follow-ups for the next round:**
- **C04:** scope the integrated G12 slot/freshness selector to P1 with normalized names, and add an old-mesh/current-payload control.
- **C05:** bind the G14 waivers to witness identity, not to gap value alone.
- Re-tune the windows and grooves at 1:250.
- Remove the six new P2 fairing starts.
- A bogie pivot with deposited play of at least 0.06 mm.

## Release candidate N4 / kit-11: cockpit glazing and nose-leg link; take-off bogies still not delivered

Owner's requests:
- "we talked about rear gear being in the takeoff configuration and moving when I put the model on the table";
- "also the cockpit windows does not seem to be correct and the front landing gear";
- "just to check and repeat myself - goal is to print the plane body as a single piece, the landing gear - check proportions, the mechanism to move them does not have to be complicayed, validate sizes and proportions".

**An interim release, not a completed request.** Kit-11 improves cockpit glazing and makes a small nose-leg change. All four main bogies remain fixed level. The requested take-off pitch and movement that levels the bogies when placed on the table are not delivered. The body is still one piece. The gear sizes were validated against the Airbus data, and the size table is in the README.

| Artifact | SHA-256 |
| --- | --- |
| [AirbusA380.gcode.3mf](AirbusA380.gcode.3mf): the seven checked plates, byte for byte, no model objects | `1145c5dfd531978848e39fe6e93612bb53f989ca2f0052afc6ee5d4a192027a6` |
| [AirbusA380-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/93d92b5e5ad91f652a0f8262b5c9ab5e5b14648a/AirbusA380/editable-3mf/AirbusA380-P2S.3mf): P1 body, P2 flying surfaces, P3 powerplants, P6 rotors, P7 stand | `8a7e65acd91e7cd39375fd577d1ccade1aa6a869709e4ba69fb6acd929826c8e` |
| [AirbusA380-gear-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/93d92b5e5ad91f652a0f8262b5c9ab5e5b14648a/AirbusA380/editable-3mf/AirbusA380-gear-P2S.3mf): P4 white gear and doors, P5 gear legs | `79f34bbb97072b56942215024d350cda7a47ab634bd25ba01f13c20eb60f7362` |
| [AirbusA380.blend](AirbusA380.blend), the inspection scene | `920a2d2eb5fed1e434a6699ff39d8acd754a81062adc9446ce0a79e89a97040f` |

Totals: 17:01:27 and 221.97 g including purge (caps 20:45 and 271 g). P1 is 9:40:41 / 137.94 g with 193 colour changes, the verified slice: with A5 off it passes the strict deposit comparison against the gated slice (worst layer 0.0181 mm², shift 0.0213 mm). The P1 FIXPOINT re-slice check fails by 0.0047 mm, and that is disclosed (F2).

### What changed

| | Before (kit-10c) | Now (kit-11) | Evidence |
| --- | --- | --- | --- |
| Flight deck (C) | Separate charcoal patches. The windscreen sill sat 0.50 mm above the side windows' sill (18.89 against 18.39 mm), and the pillar between panes 1 and 2 was 1.28 mm wide. | Six panes on one sill (Z 18.77) and one brow (Z 20.37), with 0.50 mm posts. The pane walls are cut normal to the skin, so the posts deposit as one bead pair. The outer skin is bit-identical; only the colour volumes change. | C-G1 (CAD): sill step 0.01 mm, brow 20.36–20.37, posts 0.479–0.514 mm. C-G2 (packed P1 G-code, 13 layers, edge allowance 0.010 mm, width = the contiguous exposed-white run): posts C 0.507–0.526, L12 0.469–0.631, L23 0.517–0.567, R12 0.465–0.631, R23 0.516–0.571 mm; 6 panes on 13/13 layers; 0 bridges; 9 of 9 controls fail. Grey before/after: no pixel changes by more than 24 of 255. |
| Nose leg (N) | Piston 1.197 mm wide; the torque link vanished in the sliced leg. | Piston 1.000 × 0.540 mm; an open aft torque link prints as 23 courses (minimum section 0.524 mm, opening up to 0.454 mm). | N-G1/N-G2/N-G3 PASS, with the fold 0.180 mm after play. Controls: the published leg (window 0.336), a 0.30 mm link (11/23 courses break), the missing link and the v3 slice that dropped layer 86 all fail. |
| Cost | 17:07:18 / 223.87 g | 17:01:27 / 221.97 g | P1 9:40:41 / 137.94 g / 193 colour changes (was 9:46:36 / 139.84 g / 197); P5 +4 s. |

49 of the 52 printed parts are byte-identical to kit-10c; only `Fuselage-1`, `Fuselage-2` and `N-leg-3` changed. Every pose-13 stance, stand and fold gate line equals pose-12c.

### What was not delivered

- **R, take-off bogies that level on the table: 0 of 4.** The lead ruled a free pivot aft of the body bogie's centre of gravity with one take-off stop, so that gravity holds 13.5° and the table levels the bogie. Gravity does hold the beam on the stop from −35.5° of fold, with a holding ratio of 4.4–6.6 on the stand. But each variant failed the fold through the bay:
  - A1 (inboard-door relief 0.10 mm, rear-down limit 3°): R-G2 passed, but R-G1 gave 0.104 mm at +2°, only 0.047 mm after play.
  - A2 (beam resting on its limit): fails at the deepest seat, −12.4°.
  - A3 (finger limit at lever 6.60): the printed pin's play into the bay mouth is up to 0.294 mm, and the truck reaches P1 at −64.66° of fold (0.004 mm, −0.123 mm after play). No seat angle from −10° to −1° passes; the best is 0.150 mm at −2° (0.023 mm after play).
  - The wing bogies stay level by ruling: their stow bound is 0.102 mm against 0.15 mm.
  - Smallest next step: a lower-play pitch bearing, or a body-bay relief with a new P1. This is a new round.
- **N, nose-gear likeness: partial.**
  - Wheel spacing stays 2.06 mm against 2.887 mm (2.50 mm: −0.064 mm against the open forward door; 2.887 mm: outside the hinge line when stowed).
  - The steering bar was reverted (its pocket needs 0.655 mm against a 0.50 mm cap), and the brace was omitted (it needs a 1.07 mm relief).
  - The axle boss was reverted, because the slicer drops layer 86.
  - A deeper aft door was not attempted, because its outline is the P1 bay cut.
  - At the published nose camera only 894 pixels change.
- **Gear sizes:** the body-gear strut is 1.68 mm forward of its AC station, and the wing-gear strut is a 1.90 × 0.81 mm blade. These two and the nose spacing are the scope of the next gear round.

### Final validation

| Reviewer | Verdict | Basis |
| --- | --- | --- |
| Challenger | ACCEPT WITH FIXES | Replayed the packed P1 cockpit layers independently. The C-G2 0.030 mm seam allowance falsely passes a 0.020 mm strip and a 0.014 mm slot, so it must be 0.010 mm, measuring the white run itself. Under that rule the candidate passes (posts 0.465–0.631 mm), and all seven controls fail. Found that the published BR2/BR3 rotors cut the open outboard door during the fold (peak 0.2945 mm³ at −29.5°). This is inherited from kit-10c: the N3 fold gate left the doors out. Confirmed the nose link in packed P5, the totals and the file hash. The editable P1 re-slice fails FIXPOINT at layer 50 (0.0247 > 0.020); the packed P1 passes strict. |
| Shape critic | REJECT for N4 completion; C acceptable as an interim release | C is a major likeness gain at display distance. N still reads toy-like: the link apex hides inside the tyre outline, and no visible fix exists without changing P1. R is 0 % delivered. Disclose the pane-1 sill (\|Y\| 3.71 against 2.85, Post 1–2 bowing 0.284 mm). Found the body-gear strut 1.68 mm forward of its AC station. |
| Defender | ACCEPT WITH FIXES | Measured C independently: 6 cockpit bodies, Z 18.77–20.37. N is subtle (894 pixels). R is 0 of 4: every main-gear STL is unchanged. Confirmed the door intersections independently (BR2 at −45°, BR3 at −25°). Totals −5:51 / −1.90 g. Required the delivery wording, the door disclosure and the lead's explicit FIXPOINT exception. Do not add clicks, cams, keepers, ballast, hubs or braces. |
| Lead | **ACCEPT WITH FIXES** (binding), interim | Kit-11 strictly dominates kit-10c: 49 of 52 STLs identical, cheaper, and the largest likeness gain since N2. N4 is not complete: R and N are open and named first in the README. It withdrew its earlier "main gear exact" claim and issued the final all-gear size table. F1: C-G2 at 0.010 mm. F2: the reproducibility row. F3: one try at the door clash (an inner door relief or a door stop up to 99°; trimming the rotors is denied). F4: README and REVIEW. |

**Fixes:**
- **F1 (C-G2 at 0.010 mm):** PASS on the packed P1 of `1145c5df…`. Posts are 0.465–0.631 mm, with 6 panes on 13/13 layers and 0 bridges. All nine controls fail:
  - deleted, buried, clipped and widened posts;
  - a 0.060 mm edge void, a 0.020 mm interior void and a 0.020 mm edge void;
  - a 0.020 mm strip and a 0.014 mm slot at the R12 edge, Z 19.571.

  The 0.030 mm rule is kept only as `cg2-v030-withdrawn`.
- **F2:** the README reproducibility row. Packed P1 passes strict: worst XOR 0.0181 mm², shift 0.0213 mm, 515 layers. The editable re-slice FIXPOINT fails at L50 (0.0247 > 0.020) and stays recorded.
- **F3 (outboard door in the fold): FALLBACK; kit-11 ships unchanged, with the lead's warning in the README.**
  - **Step 0:** the rotors reach depth d = 0.489 mm into a door of thickness t = 1.248 mm, so option 1 qualified by the ruled formula (0.639 ≤ 0.798).
  - **Relief r020e** (the door minus the grown rotor sweep, margin 0.20 mm) passed the clearance part of F3-G on both hands:
    - 0.000 mm³ intersection at every 0.5° sample;
    - minimum 0.152 mm at ∓29.0°;
    - hull 0.209 mm, inboard door 0.184 mm;
    - outer skin unchanged.
  - **It failed the wall condition:** 0.466 mm to the outer skin, but only 0.194 mm to the stop-lug edge face (0.45 mm required). The rotor passes about 0.5 mm from that face, so 0.15 mm of clearance and a 0.45 mm wall cannot both fit. A notch through the lug split the door into 8 bodies.
  - **Option 2 is impossible:** the lug already touches the hull at 90°, and the door overlaps it from 91°.
  - **Controls all fail:**
    - the published door, 0.2945 mm³ at −29.5°;
    - the right-only relief, tested on the left, 0.2945;
    - a relief 0.10 mm shallower, 0.067 mm at −32.9°.
  - The re-sliced gear project was kept only as evidence; it passed its P4 GATE and FIXPOINT, but it is not shipped.
  - **Next step (lead ruling needed):** reshape or move the door's stop lug out of the rear rotors' path.
- **F4:** README and REVIEW.

**Rulings during N4 (lead):**
- **A1:** a 0.10 mm inner relief on the inboard door, plus a rear-down limit at 3°, with play measured per direction.
- **A2:** the fold band is the beam resting on its limit.
- **A3:** a C-finger limit at lever ≥ 6.5.
- **A4:** a steering-bar roof pocket up to 0.50 mm. It failed, needing 0.655 mm.
- **Withdrawn:** the 0.030 mm C-G2 seam allowance (replaced by F1), and the lead's earlier "main gear exact" claim (replaced by the final size table).

## Release candidate N3 / kit-10c: wing detail; take-off bogies not delivered

Owner's request: "can we have more detail on the wings? can we have the rear gear in the take off position and also the rear gear moving so that I can place the model on the table".

**Delivered: one of three requests.** The wing detail shipped. The rear gear in the take-off position and the bogies moving between take-off and level for the table did not: all four bogies are fixed level and nothing clicks.

| Artifact | SHA-256 |
| --- | --- |
| [AirbusA380.gcode.3mf](AirbusA380.gcode.3mf): the seven checked plates, byte for byte, no model objects | `309fc5764c5bee310a50dffb69985f2f8baed721649192fef81f2ee648790348` |
| [AirbusA380-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/323d25d49ec6f63ab8c09771cc3eed58d62030f8/AirbusA380/editable-3mf/AirbusA380-P2S.3mf): P1 body, P2 flying surfaces, P3 powerplants, P6 rotors, P7 stand | `1e4b527acaeb2600a199c4dd6d89e72d1a69cc9450ba19c802351f8546afd099` |
| [AirbusA380-gear-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/323d25d49ec6f63ab8c09771cc3eed58d62030f8/AirbusA380/editable-3mf/AirbusA380-gear-P2S.3mf): P4 white gear and doors, P5 gear legs (unchanged from N2) | `1f9e34738e10607a65cbd291f6a9dd027f18a72b6a6b298595fe80ff7878f411` |
| [AirbusA380.blend](AirbusA380.blend), the inspection scene | `245dbb17c7e287361180a1c298e6240f362cd587dafbff34a6aad7673ae9c32b` |

Totals: 17:07:18 and 223.87 g including purge (caps 20:45 and 271 g). P2 is 1:56:13 / 16.76 g (+10:58 / +0.75 g), and P3 is 3:55:38 / 53.58 g (−3:09 / −0.69 g). 48 of the 52 printed parts are byte-identical to N2; only Wing-R/L-3 and GP7270-OutR/L-3 changed. The P1 body plate is the verified slice; with A5 off, it passes the strict deposit comparison at 0.0017 mm².

### What changed

| | Before (kit-09) | Now (kit-10c) | Evidence |
| --- | --- | --- | --- |
| Dihedral (W01) | The wing sagged 1.1 mm (−2.1°) between Y55 and Y85, and the tip drooped. | Re-lofted outboard of Y20 to the Airbus front view; it rises steadily to the tip. Y ≤ 20 is byte-identical. | Lower-surface dihedral 3.87–7.48°, mid-plane 2.73–6.24°; upper surface never descends (≥ 0.008 per 0.5 mm). Control: the kit-09 wing gives −11.93…6.79°. |
| Tip fence (W02) | 4.2 mm low and inverted (2.91 up / 3.36 down). | 3.80 mm above the chord and 2.50 mm below (1.52:1), LE at X 130.30. | Five deposited layers, 0 isolated starts, first-layer reach 3.53 mm (limit 3.87). Control: a 5.50 mm blade fails. |
| Trailing edge (W06) | A knife edge, 0.002–0.003 mm in CAD; no deposited path within 1.77 mm of it. | 0.484–0.486 mm thick. | 99.5 % of 419 layers deposit within 0.10 mm of the edge (≥ 95 %). Controls: kit-09 0 %, a 0.20 mm edge 0 %. |
| Flap-track canoes (W04) | Uniform needles. | They taper from 1.80 to 1.15 mm wide, with 1.50 → 0.95 mm drops and rounded tips. | Tips deposit 0.56–0.62 × 0.48–0.60 mm, 0 isolated starts. Control: a canoe with no ramp starts isolated. |
| Engraved lines (W03) | None. | Seven upper-skin lines, 0.40 × 0.35 mm: the slat seam, the flap/aileron hinge line and chordwise breaks at Y32.5, 53.5, 71.5, 80.5 and 88.8. The hinge has a local 0.45 mm-deep trough at \|Y\| 93.6–95.1. | Gated on both wings in the packed P2 G-code: 100 % of every route, ≥ 0.30 mm clear and ≥ 0.25 mm deep. In the repaired band, the left hinge is ≥ 0.404 / 0.390 mm and the right ≥ 0.399 / 0.449 mm. Only the true crossings are exempt from the 0.50 mm cap. Controls: a filled hinge, a 0.70 mm trench, a trench on the non-branch flank, and the kit-10b left wing (0.210 mm) all fail. |
| Outer pylons (P3) | Ended 1.8 mm below the new wing. | Necks lengthened 1.89 mm with a straight 18.1° leading edge and a 46.7° upper trailing edge. The cowl is unchanged and the wing sockets are re-cut. | Engagement in the wing 0.228–0.885 mm. Socket clearance 0.180–0.415 mm, skin over the pylon ≥ 0.542 mm. Max leading-edge kink 0.02°. Control: the kit-10b gooseneck (13.5° kink, 80.6° trailing edge) fails. |
| Print file | Projects only; Bambu re-slices them on open. | Also `AirbusA380.gcode.3mf` (`scripts/c3_sliced.py`). | The seven plates' G-code is byte-identical to the checked plates. Control: a flipped byte in plate 1 is detected. The file rebuilds byte-identically and has 0 model objects. |

### What was not delivered: take-off bogies

All four main bogies ship fixed level, as in N2, so the table stance (11 pairs, largest gap 0.004 mm) and the gear folds are unchanged. No bogie takes the just-after-lift-off attitude, and nothing clicks between level and take-off.

- **Body bogies (BR/BL).**
  - The two-click beam v3 met the lead's floors on the sliced parts:
    - take-off rest 12.76° (13.5 ± 1.0);
    - take-off window 1.50°, retention 137–362×;
    - table residual 0.023 mm;
    - play envelope ±1.81° (shipping limit ±2.0).
  - In the gear-down pose its pivot head overlaps the fuselage by 1.75 mm³, coming within 0.114 mm of the outer skin. Of that overlap, 1.105 mm³ lies within 0.45 mm of the skin.
  - Fixes tried, all failed:
    - trimming the head (v3b, v3c) broke the click on the sliced parts;
    - a pocket in the bay that kept a 0.45 mm wall left 1.313 mm³;
    - re-routing the link alone left 1.443 mm³ on the head.
- **Wing bogies (WR/WL).**
  - A one-sided stop can sit at most 4.3–4.5 mm from the pivot inside the tyre outline. With 0.15–0.20 mm of printed pivot play, that gives at least ±1.9–2.6°, against ±1.5°.
  - The stowed bay allows only about 0.009 mm of upward shift.
- **Smallest next step:** a new body-gear bay cut and body print, or a two-sided stop (a hook under the front of the beam plus a pad over the rear). Either is a new design round.

### Final validation

| Reviewer | Verdict | Basis |
| --- | --- | --- |
| Shape critic | ACCEPT WITH FIXES → **CLOSED** on kit-10c | W01/W02/W03/W04/W06 done: the lower surface matches the Airbus front view to 0.000 mm in CAD, the fence is 1.52:1, the canoes are stepped and the trailing edge is 0.485 mm. The groove crossings are only the true T-junctions. The kit-10b outer-pylon gooseneck (blocking) is fixed and closed. The C01 trough is invisible (≤ 4/255). Still open and disclosed: take-off bogies (B01), inboard thickness (W07). |
| Challenger | REJECT kit-10b → ACCEPT WITH FIXES on kit-10c | C01: the packed left hinge was 0.207 mm at 8 layers; fixed and closed. C06: P1 re-slicing is not repeatable; disclosed, and the verified plate ships in the sliced file. C07: the A5 waiver was too broad; the release P1 passes strict with A5 off. C08: wing-gear fold 0.149 mm (the docs said 0.158 mm); corrected. C02/C07 gate-code fixes, from the re-check: the chord side of a crossing is now limited to its own branch (the 1.680 mm strip control fails), and the prime exemption is point-only (a 0.00095 mm³ line moved 10 mm fails, as do all 7 controls). The shipped P1 still passes strict at 0.0017 mm². |
| Defender | ACCEPT WITH FIXES (documentation) | The visible wing gain is worth +10:40 / +0.76 g (kit-10b). 48/52 parts are unchanged, and N2, the body, the stand and the table are protected. It required explicit disclosure of 0/4 take-off bogies, the 0.129 → 0.149 mm wing-gear figure and the re-slice variability; all are now in README. |
| Lead | **ACCEPT WITH FIXES** (binding); F1–F5 done | N3 releases as the wing-detail candidate on these SHAs. One of three requests is delivered; the take-off bogies are disclosed as not delivered. The wing-gear fold, 0.149 mm sampled with a 0.129 mm lower bound, is accepted as an inherited non-regression exception. F1–F5: README fold line, delivery wording, `c3_kit.py` point-only prime exemption, W03 crossing gate, A380-only commit. None of them changes the printed files. |

**Rulings during N3 (lead):**
- **A1–A3:** the bogie mechanism and gates.
- **A4:** for a level click on the gravity side, the table check under load replaces the capture window; a disclosed v3 is allowed.
- **A5:** the prime-tower break waiver. It was later narrowed to on-tower features and is not used by the shipped P1.
- **A6:** a local bay pocket. It failed, so the all-level fallback applies.

## Release candidate N2 / kit-09: nose, nose gear, and the gear moving on the stand

Owner's request: "the nose and the front gear are not what they should be, also the model is not on the stand, it should be on a stand with rear gear moving."

| Artifact | SHA-256 |
| --- | --- |
| [AirbusA380-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/ef5dcc0/AirbusA380/AirbusA380-P2S.3mf): P1 body, P2 flying surfaces, P3 powerplants, P6 rotors, P7 stand | `3d498d6cea60256b9aac84c2b6558a71f18ee7c99d529d020be2a54b489cfa3b` |
| [AirbusA380-gear-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/ef5dcc0/AirbusA380/AirbusA380-gear-P2S.3mf): P4 white gear and doors, P5 gear legs | `1f9e34738e10607a65cbd291f6a9dd027f18a72b6a6b298595fe80ff7878f411` |
| [AirbusA380.blend](AirbusA380.blend), the inspection scene | `885100092ff340b83398b3aaf6d70525d3bb77a8201b77bc959afd88ecdb072b` |

Totals: 16:59:30 and 223.81 g including purge (caps 20:45 and 271 g). Airframe and stand take 16:16:56 / 222.40 g; gear and rotors 0:42:34 / 1.41 g. Kit-09 re-sliced both projects. Body P1: 9:46:37, 139.84 g, 197 colour changes, 0 isolated starts.

### What changed

| | Before (kit-07) | Now (kit-09) | Evidence |
| --- | --- | --- | --- |
| Nose skin | A separate nose host cut the radome and cheeks, leaving cheek scars, black socket cavities and wide belly seams (critic N02); 19,034 skin samples were more than 0.10 mm off. | The bay is cut from the belly only, at X 2.94–14.60 mm and \|Y\| ≤ 3.11 mm. The host part is gone; the leg's pivot pins snap into sockets in the body. | 58,342 samples within 0.076 mm. The export has 0 crossings, bowties and zero-area faces in all four colour volumes. |
| Nose leg and wheels | A flat rectangular slab leg (critic N03), and 0.438 mm treads on 45° cones with solid hubs (N04). | Leg try1w: 1.8° rake, round main fitting, steering collar, stepped piston, open torque links, a twin-wheel rotor with 3.49 mm tyres. The block is 2.50 mm long and trimmed to R ≤ 1.60 mm. | Block R 1.511 mm, 0.235 mm inside the tyre. Tyre-to-leg clearance over 360° of roll: 0.160 mm, ≥ 0.222 mm at the piston step with ±0.15 mm float, 0 penetrations. |
| Nose doors | Two large clamshell doors hung open like mandibles with the gear down (critic N01). | Two forward doors (open 62° for the fold, closed with the gear down) and two aft doors (open 69.2° beside the leg). | Open doors clear the whole gear sweep by 0.302 / 0.304 mm (0.152 / 0.154 mm after 0.15 mm hinge play). Closed doors clear the stowed gear by 1.637 / 0.817 mm. With the gear down, the aft doors clear it by 0.460 mm. Control: doors open only 45° fail (−0.252 mm). |
| On the stand | No evidence that the rear gear could move with the aircraft on the stand. | The body gear folds and unfolds by hand with the aircraft on the stand ([GIF](https://github.com/vasilyevstan/3d-design/blob/93d92b5/AirbusA380/views/stand-gear-motion.gif)). | Over the whole arc, with ±0.174 mm peg play and the inboard doors at −85…−95°: ≥ 0.153 mm to the stand. Control: roof-stand-04 gives 0.000 mm. |
| Table stance | The nose rotor's 0.10 mm print flat faced down, so the nose pair floated 0.104 mm. | Rotors are posed tread-down; the flat-down case is disclosed. | 11 pairs within 0.05 mm, tread-down digital pose (largest gap 0.004 mm); centre of gravity 13.61 mm inside the contact polygon. |
| Kit gate | Reference plates were compared by move count. | Deposits are always compared per feature and tool (length, volume, width); move count is only a diagnostic. | Controls fail on every plate: deleted bead, half-width bead, wrong-tool bead, layer-41 walls shifted 0.03 mm, support moved 0.2 mm (N/A where a plate has no supports). |

### Final validation

| Reviewer | Verdict | Basis |
| --- | --- | --- |
| Shape critic | ACCEPT N02, N03, N04 | N03 on try1w: block R 1.511 mm, crisp 0.484 mm piston, open torque-link triangle, clean stowed fold 1.430 mm above the belly line. N02 and N04 accepted (pair width 3.260 mm). N01 (chin seam) and the aft-door hang are disclosed (E1, E2). |
| Challenger | Doors, stance and stand PASS; body and kit gate FAIL, resolved | The body findings (rim drops, pins starting on supports) were ruled by the lead as exceptions E3 and E4. Its kit-gate finding (a count-preserving deletion could pass; half-width and wrong-tool beads were missed) is fixed in `c3_kit.py` with the controls above. |
| Defender | ACCEPT after documentation fix | The geometry earns release: rounded tyres, recessed hubs, a stepped, raked leg and no clamshell doors; the cheeks within 0.076 mm against 19,034 samples over 0.10 mm before; 13:34 faster than kit-07 for +0.59 g. Its only objection was documentation (E1 0.42 mm², E3 1.12 mm printed seam, E4 wording), now fixed. |
| Lead | **ACCEPT** (binding), with exceptions E1–E6 | All three release conditions hold on the SHAs above: kit.json records the fair-08n body, the c3a/c3h doors and the try1w leg, and every gate passes on them; the challenger's fix is in place with its controls failing; README discloses E1–E5 below. |

**Exceptions accepted by the lead and disclosed in [README.md](README.md):**
- **E1:** with the forward doors closed, a chin gap 0.54 mm tall at X 2.90–3.60 mm (0.18–0.42 mm² of side daylight, depending on the sight-line band; 0.42 mm² is the larger) and a 0.56 mm slit at X 9.60 mm.
- **E2:** aft doors open to \|Y\| 2.288 mm exposed / 2.365 mm overall against 2.25 mm; they hang 0.55–0.71 mm against the real 1.9–2.1 mm.
- **E3:** the slicer drops 0.20 mm of the hinge rim at X 4.90 mm (layer 45) and 0.38 mm at X 4.43 mm (layer 48); the rim is 0.064 mm. The printed hinge seam therefore reaches up to 1.12 mm (0.739 + 0.38) locally, on one layer over a 0.2 mm band. Pins, webs and bores keep walls ≥ 0.448 mm over ≥ 274° (body pin/web and the door-side bore, c3h CAD).
- **E4:** support-anchored sacrificial pins; physical snip access unverified. Five Ø0.8 mm pins in the nose bay start on the tree supports across the normal 0.24 mm support interface, at (6.89, ±2.07), (7.44, ±1.21) and (2.71, 0); 0 isolated starts, and each connects to the body above. Four deposit 0.458 mm², the fifth 0.128 mm² at layer 42.
- **E5:** the leg block is 2.50 mm long against the ruled 2.10 mm, because at 2.10 mm the slicer drops the fork walls.
- **E6:** the reproducibility path tolerance is 0.025 mm when length, volume and width all match. Bambu re-plans one charcoal outer-wall seam on P1 layer 41 by 0.0213 mm on each slice; a 0.03 mm wall shift still fails.

Other disclosures: hinge seams 0.739 / 0.733 mm; nose tyre pair 3.260 mm wide against 4.139 mm, with a 0.860 mm gap against 1.488 mm; piston 1.20 × 0.54 mm; charcoal hubs. N05 (crown and brow dents) and N06 (window 1–2 pillar) are deferred. The lead's next candidates: the chin seam (E1), then the aft-door hang, the tyre-pair width, and N05/N06.

## Release candidate C3-SG01 / kit-07

| Artifact | SHA-256 |
| --- | --- |
| [AirbusA380-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/626d075/AirbusA380/AirbusA380-P2S.3mf): P1 body, P2 flying surfaces, P3 powerplants, P6 rotors, P7 stand | `574417193a2c027513245a464bf475baff71642dd449fc8ea47a5a1463e58d57` |
| [AirbusA380-gear-P2S.3mf](https://github.com/vasilyevstan/3d-design/blob/626d075/AirbusA380/AirbusA380-gear-P2S.3mf): P4 white gear and doors, P5 gear legs | `a4a288e0f51b8e7f896535cf667fdf072e8f5660a5d0329b6ee5cbc16151d588` |
| [AirbusA380.blend](AirbusA380.blend), the inspection scene | `9319e70e8cce1ea28b1b09f87e3f8cc09495f0accb09af8cab3ead4470b483b6` |

Totals: 17:13:04 and 223.22 g including purge. Airframe and stand take 16:18:41 / 220.17 g; gear and rotors 0:54:23 / 3.05 g. The caps are 20:45 and 271 g. Kit-07 re-sliced only the gear project: the airframe project's inputs (every part file, slot and setting) were byte-identical to kit-06, so its 3MF and gates were carried forward unchanged.

### Final validation

All four reviewers accept the kit-07 SHAs above. The lead's ACCEPT is binding.

| Reviewer | Verdict | Basis |
| --- | --- | --- |
| Shape critic | ACCEPT | Kit-06: 0/34 views mismatched, S03, S04 and the spinner closed. Nose-door change: the strut-slot hole is gone in the gear-up belly; the open span grows 0.35 mm; the inner-face relief is a close-up detail. |
| Defender | ACCEPT | D02 and D04 closed; D03 (door pose) disclosed. |
| Challenger | Confirmed after ruling R5e-T | An independent survey of all five wells, gear up, confirms every seam and opening below. P4 G-code: 0 isolated starts, one body per nose part. Open door span \|Y\| 8.7735 mm. Its two rejections were nanometre ties at designed clearances (Ø0.15000590 at the nose host joint, Ø0.25000191 at the body-gear junction); both pass under R5e-T. |
| Lead | **ACCEPT** (binding) | On airframe `57441719…` and gear `a4a288e0…`, with the disclosures in [README.md](README.md). |

**Closing the stowed belly (challenger finding C07).** On kit-06 the challenger looked up through every well with the gear stowed. It found openings at the wing-gear doors (0.28–0.35 mm), a 1.93 mm hole at the aft end of the nose bay, and 0.55–0.77 mm nose seams. The lead's rulings:
- **C07:** designed seams between moving parts and the skin up to 0.25 mm are panel lines; anything else must be ≤ 0.15 mm.
- **R5e:** the nose doors are extended over the strut's fold slot. Covering the slot forces the open span to 17.55 mm (cap 8.78 mm a side). Nose door seams up to 0.65 mm are disclosed, because the hand-swung doors need 0.45 mm play.
- **R5e-F:** door-to-host fold clearance ≥ 0.130 mm and an aft seam ≤ 0.70 mm are accepted and disclosed.
- **R5e-G and R5e-H:** islands removed from the fill must not leave slivers. The one 0.06 mm knife edge left is judged on the print: the slicer drops it except for one attached 0.14 mm wall end.
- **R5e-T:** closure caps compare at 0.001 mm.

### Review round on kit-05

| Reviewer | Verdict | Main findings |
| --- | --- | --- |
| Challenger | REJECT for release | C01: 14 engine starts in mid-air (spinner tips, core cowl at L72). C02: with the gear down, the stand neck sat 0.073 mm from the body-gear inboard doors, less than the 0.174 mm peg play. C03: a wing trailing-edge start at L492. C04: reproducibility not shown. C05/C06: documentation. C07: an internal nose roof relief. |
| Shape critic | ACCEPT WITH FIXES | S01: the nose doors read as "mandibles" with the gear down (17.2 mm span, ears to Z 13.49). S02: boxy bogies and the wing-strut kink. S03: the body-door hinge rod 0.259 mm proud. S04: the wing leg proud when stowed. S05: windshield-brow dents. S06: the nacelle 1.49 mm long. |
| Defender | ACCEPT WITH FIXES | Back the floating starts, give the neck clearance and pose the nose doors properly. Do not redesign the trucks: the risk to the journals and snaps is high for a gain seen only in close-ups. |
| Lead | ACCEPT WITH FIXES (binding) | Corrections R1–R6 below. S02 and S05 were rejected for this round, and S06 was deferred; all three are recorded as remaining differences. |

### Binding corrections and results

| | Correction | Result | Gate (delivered G-code or posed parts) | Negative control (fails as required) |
| --- | --- | --- | --- | --- |
| R1 | Nose doors: confine them to the belly aperture and hang them flat | **Fallback B: doors kept, disclosed** | The 2.40 mm hinge cap was infeasible, because the nose wheel envelope needs the hinge at y ≥ 2.97. The lead's amended R1-b variant (hinge at y 3.00) failed three ways: the door swing cut 2.03 mm³ of fixed skin, the R0.45 sockets broke the skin by 0.18–0.19 mm, and the open door reached X 2.205 mm against a 2.50 mm limit. The ruled fallback B applies. | The doors6 door at 90° fails the tighter bounds (X 1.548, \|Y\| 8.601). |
| R2 | Back the engine starts | PASS | P3 has 0 isolated starts and one body per engine. Each spinner is flattened to Ø0.6 at Z 1.43 and carried by a Ø0.8 white pin from the bed. A white tube (r 2.686, wall 0.5, Z 3.69–9.0) carries the core cowl down to the fan, in the white slot already printing on those layers. Cost: 3:58:47 / 54.27 g / 114 changes (was 4:00:10 / 55.14 g / 116). | Unbacked inlet: 0.408 mm² at L12, and 1.00 mm² at L72. |
| R3 | Gear-down stand clearance | PASS | Neck relieved by the swept inboard doors + 0.45 mm. At nine peg-play offsets × door angles −85/−90/−95°, the minimum gap is 0.170 mm (≥ 0.15). The neck section keeps 92.3 %, and the stand weighs 12.28 g. | Unrelieved stand: 0.000 mm. |
| R4 | Wing trailing-edge start | PASS | A 0.30 mm ramp (0.18 mm³) under the outboard canoe. P2 has 0 starts. | Run 7 wing: 0.218 mm² at L492. |
| R5a | Wing leg proud when stowed | PASS | The leg sits 0.065 mm inside the wing outer skin, with section 0.830 mm (≥ 0.8). | Run 7 leg: −0.003 mm. |
| R5b | Body-door hinge rod proud | Fallback | Raising the hinge recessed the keel edge by up to 0.90 mm. Instead the rod's underside is flattened flush: 0.000 mm proud and 0.000 mm³ outside the skin on 28,528 rays. The section is 0.498 mm and the bearing arc 208°. | Run 9c door: 0.296 mm proud. |
| R5c | Wing-gear door seams (C07) | PASS | The door's end faces are cut flat to a 0.20 mm gap, and the hinge relief is kept off the end walls. Every wing-door seam is 0.200 mm. The 0.18 mm strips along the leg slot equal the fold clearance and are ruled a designed seam. The blind fold recess (Ø2.09 mm, about 2.6 mm deep) is disclosed. Only the door part changed. | Run 8 door: 0.350 / 0.303 / 0.280 mm. |
| R5d/R5e | Nose bay open from below when stowed (C07) | PASS with disclosures | The doors are extended aft to X 14.75 mm over the strut slot, and the host bay is filled. The x 15.97 hole is filled and fill islands are removed by cutting columns from the fill. Openings that are not seams: 0.150 mm. Seams: aft 0.673, side 0.645, front 0.485, hinge 0.438 and centre 0.200 mm. Fold clearance after play: door to host 0.229 / 0.198 / 0.229 mm; gear to fill 0.174 mm; stowed gear to closed door 0.146 mm (disclosed). Flush 0.000 mm. Insertion passes. P4 has 0 isolated starts. | doors6 (Ø1.93), doors trimmed to the old span (Ø1.92), doors ending at X 14.25 (Ø0.57), fill deleted (Ø0.60), the try3e islands (2 at L45). |
| R6 | Documentation | Done | [README.md](README.md) gives the kit-07 totals and SHA-256s, the status "digitally validated; not physically printed", the compromises and the checks not performed. P1's "−2.495 mm" is a move statistic: both plates place the body at Y 120. | — |

**Reproducibility (lead ruling with addendum Repro-b).** Every plate gate runs on the G-code packed in the delivered project. Each project is then reopened and re-sliced; the result must meet three conditions:
- identical time and grams;
- deposits that match layer by layer: a footprint symmetric difference ≤ 0.01 mm², or paths within 0.02 mm of each other (two-way per-feature Hausdorff) with path breaks on the original lines;
- per-feature lengths within 0.01 mm.

Where the moves differ, the strict gates are re-run. Kit-06 passes on all 7 plates, with P1 at 0.0054 mm² and P4 at 0.0001 mm²; kit-07's re-sliced gear project passes with P4 at 0.0010 mm². Deleting a bead, or moving a support bead by 0.2 mm, fails as required. On plates without support beads (P2, P3, P6, P7) the moved-support control does not apply and is recorded as N/A. In the kit-06a pre-run, one P1 layer differed by 0.25 mm², but its paths moved by only 0.011 mm; that case is why Repro-b was ruled.

### Remaining differences (ranked by visibility)

1. **Nose doors.** Gear down: a 17.55 mm span, ends on the radome cheeks to Z 13.47 mm, 0.72 mm ahead of the bay; the nose bay is open. Gear up: seams up to 0.673 mm. There is a faceted relief about 0.3 mm deep on the doors' inner face, and the stowed gear clears the closed doors by 0.146 mm after play. A 0.06 mm fill knife edge inside the bay prints as one 0.14 mm wall end.
2. **Gear shape.** The trucks read boxy and the wing strut has a 1.24 mm kink. The inboard body-gear doors hang below the belly with the gear down. The bogies have no airborne tilt.
3. **Nacelles and tail.** The GP7270 nacelles are 1.49 mm long, and the tail cone has a 16.5° crease.
4. **Surface.** Windshield-brow dents, visible in the grey close-ups only.
5. **Wing-gear recess.** A blind recess (Ø2.09 mm, about 2.6 mm deep) beside each stowed wing leg.

## Development history (summary)

- **Candidates 1–2: split body and complex gear.** A two-half fuselage with captive sliding covers, cartridges and multi-part nose locks. The deposited-path checks rejected one mechanism after another: starts in mid-air, supports trapped in journals, covers that lost their guides, a 13-part nose unit. The owner ruled them overcomplicated.
- **Candidate 3: one-piece body.** One continuous 200 mm four-colour body on tree supports replaced the halves.
  - The faired skins (fair-01 to fair-07b) removed the wavy bands, the transverse trough at the wing root and the forehead peak; the trough's peak turn fell from 34.4° to 11.1°.
  - The C11 nose fixed the windshield, the cheeks and the lower-nose seam.
- **SG01 simple gear.** Each unit was cut to one fixed host, one leg with integral pins and a flexure detent, snap-in twin-wheel rotors and at most two doors. Each unit was built and gated by its own builder, with fold sweeps, insertion, detent strain and a strict slice.
- **Stand.** A roof-keyed swan-neck stand, sliced to a 0.15–0.25 mm peg fit and relieved locally for the gear-down doors.

The working records (briefs, every review and ruling, rejected runs and diagnostics) are kept outside the repository. Only the accepted kit and its evidence are published.
