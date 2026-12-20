# Boeing 747-121 N473EV: C28 — EXPERIMENTAL GEAR PROOF (proof-pending), opt-in

**EXPERIMENTAL GEAR PROOF ONLY — opt-in, not print-validated. C21 remains the default. This plate may fail; print it only if you accept that risk.**
The default kit stays C21 (`Boeing747/Boeing747-P2S.3mf`). C27 (0134ba8) stays the static-ground alternative.
C25 moving gear: physically FAILED on your print (2026-12-19); superseded.

**Authorised file.** The lead's authorisation covers exactly one plate: the raw plate G-code with SHA-256
`0bf04937803a3b108ebf4b4b1979780db945d7da1b263f688b90795f6facd3dc`. This is the hash of the **plate G-code** inside the files
(`Metadata/plate_1.gcode` in `proof/Boeing747-C28-P4-gear.gcode.3mf`, = `Metadata/plate_4.gcode` in the all-plates file), **not** the
hash of the `.gcode.3mf` file (that file's own SHA-256 is listed in `SHA256SUMS`). Any re-slice voids the authorisation.
The release check `release28.py` (run by `stage28.py`) proves kit P4 = proof P4 = this hash, P1–P3 = C27, and the residuals below = E1–E4 exactly; see `gates28.log`.

## Print and test — in this order
1. **C1 — print ONLY plate 4 first:** `proof/Boeing747-C28-P4-gear.gcode.3mf`, about 58 min / 13.6 g. Do not re-slice or print plates 1–3 for C28 yet; report this file's SHA-256 from SHA256SUMS.
2. **C2 — inspect both wing units before any fit.** After cooling and removing support, photograph both wing lower-strut/beam edges and pad-to-tyre joints. Look for drooping or loose roads, gaps and cracks; do not sand defects away. Clean the nose strut/key bed face with a fingernail, never the shoulder lands.
   Where exactly: with a macro lens or loupe, on **both wing units**, the **face that lay on the plate**, on the lower strut **where the chrome piston enters it, 0.5–0.7 mm above that face** (this is where the residual runs sit). Pass = no loose or drooping strand, no gap, no notch. Also check the pad-to-top-tyre joint. Photograph both units.
3. **C3 — fit, then pose.** T1: shoulder-flush hand fit and 3 reseats without loosening. T2: hold the gauge with tyres clear of everything and inspect the fixed flight pose (wing trucks about 53° nose-up, body 7°, nose 0°).
4. **C4 — load (T3).** With each unit seated in the gauge: hang **100 g** on a thread loop from **each of the 9 axles for 10 s**; then push about **1 N fore-aft and sideways at each wing axle**. Pass: no crack, whitening or permanent bend.
   (Defender wording: T3: approximately 1 N fore-aft and lateral at each of 9 axles, with no crack, whitening or permanent bend.)
5. **C5 — colour (T4).** T4: check black tyres/light hubs and structure, allowing only the disclosed tiny nose-edge colour exception.

**Decision rule.** If any print defect or T1–T4 failure appears, stop testing that unit, send side/front close-ups and the file hash, and keep C21; do not proceed to the full C28 kit.
Even if all four tests pass, send the results for review before C28 is promoted. This release authorises an experiment, not a claim that the residual gates have passed.

## Gates that FAILED (still failed; not passes)
- **G-R4 (load runs) — FAILED.** Known unresolved G-R4 failures: left wing 7/right wing 5 load-side runs, maximum overhang 0.459 mm and length 0.68 mm; right body 1 other-class run, 0.285/0.28 mm. These are not accepted cosmetic runs.
  Reported next-course coverage is about 96–100%; that does NOT guarantee that the first unsupported road prints cleanly or that the joint is strong.
- **H4-U (unique white on treads) — FAILED.** The nose has no residual G-R4 runs, but H4-U still fails: 0.00243 mm² white spill versus the 0.0015 mm² limit beside the nose inner chamfer. Tread road centrelines remain black; this tiny edge exception is disclosed, not a gate pass.

## Authorised exceptions (lead FINAL; bound to plate G-code 0bf04937…d3dc only)
- **E1 wing G-R4 S/M:** L wing ≤ 7, R wing ≤ 5; overhang ≤ 0.46, length ≤ 0.70, only inside aircraft x 90.20–90.60 at print Z 1.32 / 1.48 / 1.64, plus the tyre–pad nicks at Z 3.24 (≤ 0.075 / 0.050). Nose, L body, R body: 0 S/M.
  Disclosed: the 7 / 5 counts also include one Z 1.32 inner-wall nick per wing at x 89.753 (0.075 / 0.065 mm, G-code lines 26194 L / 25713 R) that the E1 location text does not name; the release check authorises only these two exact lines.
- **E2:** R body one other-class run 0.285 / 0.28 (line 26546).
- **E3:** H4-U nose speck ≤ 0.0025 mm² at one location only (nose bed tyre, Z 1.00, pillar edge); white tread roads stay 0.
- **E4:** body bed bar G-AB4f 1.382 mm² (≤ 2.0) and G-BY reach 2.150 (> 1.25) disclosed; nose pillar tab 0.34 mm².

![C27 vs C28 from your angle on the stand](views/before-after.png)

| On the stand | Gear from ahead | Nose gear |
|---|---|---|
| ![](views/owner.png) | ![](views/front-gear.png) | ![](views/nose-gear.png) |

C28 changes only the gear plate (P4). Plates 1–3 are the C27 plates, byte for byte (plate G-code SHA-256 a85daa50… / 8774ba4e… / 93ffd251…).
- **Flight pose, for the stand only.** Wing trucks 53° nose-up, body trucks 7°, nose 0°; oleo extension 1.10 mm on both main gears (wing and body), 0.60 mm on the nose. The tyres are no longer coplanar: display it on the takeoff stand only.
- **Black tyres with white hubs.** Tyres print in slot 4 (Blue-black); Ø1.40 white hubs. Mains: bed face flush, top face recessed 0.24 mm in CAD (0.32 as sliced). Nose: both faces flush.
- **Front-view pad fill.** Each wing unit has a white pad between the forward tyres and the column (bonds both tyres). Hidden in side view (0.00 mm²).

## Plates (Bambu P2S, 0.4 mm nozzle, textured PEI)
| Plate | Content | AMS | Time | Filament | Colour changes |
|---|---|---|---|---|---|
| 1 | Fuselage L/R + tail (C27 bytes) | 1 Porcelain, 2 Evergreen, 3 Alloy, 4 Blue-black | 10h50m54s | 147.22 g | 248 (cap 281) |
| 2 | Wings and engines (C27 bytes) | 1, 3, 4 | 4h18m06s | 57.97 g | 113 (cap 141) |
| 3 | Takeoff stand (C27 bytes) | 1 | 58m15s | 13.28 g | 0 |
| 4 | Five airborne gear units + white socket gauge (P4 = proof plate) | 1 white, 4 black | 57m40s (cap 65 min) | 13.57 g (cap 18 g) | 19 (cap 24) |
| **Kit** | | | **17h04m55s** (cap 17h45m) | **232.04 g** (cap 251.05 g) | |

**Print:** plate 4 only, first (C1 above). The full kit `Boeing747-C28-all-plates.gcode.3mf` (object-less, opens in Preview already sliced) is for after the lead promotes C28; do not re-slice or arrange.
`proof/Boeing747-C28-P4-gear.gcode.3mf` holds the same plate-4 G-code as the kit (plate G-code SHA-256 0bf04937…d3dc).
Editable projects: `C28-P1-P3-airframe-stand.3mf` (the C27 project, unchanged) and `proof/Boeing747-C28-P4-gear.3mf`.

**Nose support (owner card).** Snap off the one snap-off nose support; clean the starboard strut face and the key bed face with a fingernail;
do not scrape the shoulder lands. The support is one island (G-NS1i = 1). It touches the key bed face (353 contact samples) and the
nose strut bed-side face (267); it touches no seat shoulder land and no key side/top (map `views/ns1c-contact-map.png`). Mains and gauge print with zero supports.

## Gear-plate status (G-R4, D-3 class rule), per unit — G-R4 FAILED; residuals authorised as E1–E2 above
S = load witness, M = load-member perimeter (must pass G-R4; never waived). C = other; G-R4c cosmetic (≤0.20 × ≤1.50, ≤10/unit)
and G-R4c-lip (C only, OH ≤0.25, L ≤0.20, ≤3/unit, inside the 10) are listed apart. Classifier: S = run on a registered load
station; M = ≥50 % of the run's centreline inside a registered vertical/horizontal member region (EDT ≤0.05); else C.
| Unit | S/M left (OH / L mm) | C left | G-R4c | G-R4c-lip |
|---|---|---|---|---|
| Nose | 0 | 0 | 5 | 0 |
| L wing | 7: S .417/.65, M .451/.46, .399/.41, .235/.205, S .142/.07, .075/.065, .075/.05 | 0 | 1 | 1 |
| L body | 0 | 0 | 0 | 0 |
| R wing | 5: S .438/.68, M .459/.50, S .196/.14, .075/.065, .075/.04 | 0 | 5 | 1 |
| R body | 0 | 1: .285/.28 (beam edge Z1.32) | 1 | 0 |
Before D-3 (run21): 28 S/M/C runs plus 11 cosmetic. G-R2v not used; the beam is accepted under D-2 2(3) at 1.178/1.176 ≥ 1.10, owner T3 is the arbiter.

## Accepted exceptions and disclosures, with numbers
- **Nose (D-3a S1):** strips, torque strip and join box deleted (G-NY max y +0.950, strut L/R asymmetry 0.130). Fallbacks used in order: N-2 enforcer, threshold 40 / snug / tree (no gain, normal(manual) kept), hidden 45° keels, then ONE bed-side pillar x ±0.30, y 0.88–1.87, z 2.70–3.05 under the piston block, clipped to the bed tyre (contact). Nose G-AB4f 0.618 (≤1.00). The junction pillar (z 5.25–5.60) is not added: no junction run left, and it would float at y ≥ 0.95. The pillar's inner end reaches y 0.88 (not 0.95) so the unit stays one body.
- **Body bed bar (D-3a S2(4)):** [1.0, 2.46] and the 0.55 body web both failed G-R4 (11 S runs, OH ~1.0); the bar is restored to [1.0, 3.65]: G-AB4f 1.382 (≤2.0, D-1 last step), G-BY reach 2.150 > 1.25 disclosed.
- **Wing column web (D-3 W-1/W-3):** x ±0.55 with the landing extended to r ≤1.55 (W-2 0.70 was worse). Hidden in side view (0.00 mm²); control widened to 1.60 shows 1.44 mm². G-AB4f 0.853 (Δ 0.000).
- **Item 4 (tyre–pad corner):** not applied: the top tyre's inner corner is already a 0.405×45° cone; the Z3.24 S run (.075/.05) sits at the pad window edge.
- **Item 5 (lip chamfer):** not applied; the brace/door-web lips pass as G-R4c-lip (.242/.14, 1 per wing unit).
- **Wing strut band (D-2 1):** print Z 2.12, 1 layer (≤8), 2 roads; section 2.042/2.046 mm² (≥1.75), chord 0.890/0.895 (≥0.85).
- **Nose support top Z 0.20 (not 0.25):** at 0.24–0.26 Bambu drops all support under the nose key.
- **Tread colour:** 0 white road centrelines on the treads; H4-U unique white per tyre per course: mains 0.000, nose 0.00243 mm² at the bed tyre's inner-chamfer course Z1.00 beside the pillar (FAILS ≤0.0015; without the pillar it is 0.000).
- **Scale:** struts about 1.5× scale diameter for strength; taxi light, steering lugs, tilt positioner and brace rod left off.
- **Deferred (S4):** the WLG aft column/seat web slab (G-AB4x 4.35 mm²), next round.

## Rebuild
See `gates28.log` for every gate and control line. Scripts: `Boeing747/scripts/` (build.py, assembly.py, gear27_mesh.py --proof-v2, proof.py, gear27_gcode.py proof, sliced28.py, paths.py, present.py, render27.py, figures.py, stage28.py).
