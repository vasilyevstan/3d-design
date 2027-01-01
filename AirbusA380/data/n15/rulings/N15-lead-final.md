# N15 — lead FINAL RULING (PROCESS step 5, binding build spec)

Started 2026-12-31 02:33 EET; complete 02:54 EET. Binding unless the owner overrides it.
Inputs: my ruling `rulings/N15-lead-ruling.md` (R1–R14), votes `reviews/N15-shape-critic-vote.md` (S: 11 AGREE, AMEND
R2/R3/R14), `reviews/N15-challenger-vote.md` (C: 2 AGREE, 11 AMEND, REJECT R9), `reviews/N15-defender-vote.md`
(D: 4 AGREE, 10 AMEND), and one new measurement of mine (R9, `reviews/lead-work/probe_nearbed_anchor.py`).
**This file is the build spec.** It replaces the ruling wherever they differ; the builder implements this file only.
Base `main` f5f7142. Named alternative N12 = commit **f0f3782**, kit `e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0`.
Build output folder: **`n15/build/`** (fresh). New code only in `AirbusA380/scripts/n15/`; nothing in `Boeing747/` or the
older `AirbusA380/scripts/n1x/` is edited. Caps unchanged (R13).

## Settlement of every AMEND and REJECT

| Item | Votes | Decision | Number and reason |
|---|---|---|---|
| R1 | C, D amend | **ADOPT, merged** | Centred-gap gates apply in the centred unloaded reference; designed bearing, thrust and stop contacts are solved and reported, not failed (C, D agree). My strap control was wrong: b 1.00 at h 0.72, M 1.08 gives 12.50 MPa, so it fails *breadth*, not stress; the stress control is C's 1.10 × capacity = 16.50 MPa (D's M 2.00 → 19.955 MPa duplicates it, not adopted). Fallback 2 is the 0.16 *process* only, on the A380 geometry, both G1 and PJ-A15, ≥ 4 courses (σ 13.64 MPa at b 1.16, h 0.64, M 1.08; capacity 1.188 N·mm). OD = bore + 1.24 at every bore step (C). Wall ≥ 0.45 through both free-face bands, because 747 C32 A2 sliced 0.456 centre but 0.381 at its edge (C). |
| R2 | S, C, D amend | **ADOPT S and D; fallback drop: D (1.92) over C (1.95)** | G-DAYLIGHT ≥ +1.20 at A6 is a gate (S, C). G-DROP is measured in the solved table pose (S, C). 40.80 was a screen, not a bound: 42.97 − (1.80 + g_top)·0.9852 − g_bottom = 40.80 at 0.20/0.20, 40.67 at 0.263/0.263, 40.40 at the CAD 0.40/0.40 (fails) (D, C), so the deposited solve decides. +2.00 fails G-NACELLE (5.01 + 2.00 = 7.01 ≥ 7.00), so disclosure cannot waive it (C, D). 1.92 + 0.03 → 6.96 keeps 0.04 margin; C's 1.95 + 0.03 → 6.99 leaves 0.01, too thin. Gland moves −0.60…+0.60 (D: B compensation +g_top would push B chrome 3.73 + 0.26 = 3.99 > 3.90), B gland Z_body ≤ 8.55 (S: ≥ 2.18 white barrel). |
| R3 | S, C, D amend | **ADOPT** | Per-hand compensation threshold 0.0046 = 26.32 · tan 0.01° (C, D); my 0.04 gave 0.087° roll, 9 × the gate. Reactions: N, BL, BR airframe > 0; W airframe = 0 (floats); W ground = its own truck weight (C, D). N share ≥ 2.0 % at CG X 161.797, > 0 at 166.775 (C). |
| R4 | C, D amend | **ADOPT C; OVERRULE D's −2.50° stop** | −1.5° over-travel vs "≥ 2° off" was my contradiction. C keeps the geometry and fixes the gate (table ≥ 1.35° from over-travel, ≥ 2.00° from hang stop); D's −2.50° would widen the swing the eye must clear to −3° for no visible gain. Controls become contact-targeted (C, D): my "shift 0.15" moves only 1.65–2.45°, so it need not fail. |
| R5 | C, D amend | **ADOPT** | My receiver arithmetic had the sign reversed: the old mouth is at 24.70 + 9.32·tan 8.5° = 26.09, aft (D). The probe runs along the actual receiver axis (C). Fallback receiver opening 2.250 × 3.000, because the N14 receiver is 2.660 × 3.660 (0.305/0.430 per side) (C). N12 24.70 is the inclusive station bound, so it is the rake/chrome control; the station control is X 25.20 (C, D). |
| R6 | C, D amend | **ADOPT** | Contact is not intrusion: C5's B ≈ 1.00 / N 4.47 mm² are projected opposing faces, and D's rays sit 0.00032–0.00038 from the host. My +0.60 track control equals the authorised B fallback, so it is replaced by +0.30 beyond the hand target (C). Fore-aft centres frozen at X 167.875 / 184.255 (C: the strut X 184.875 would move the pivot 0.620 aft). |
| R7 | C, D amend | **ADOPT** | G-COLOUR on deposited volume (C). Fallback order: split first, then white trucks (D: white trucks plus alloy hubs put 3 tools in the 0–7 band). Identical source STLs for G1 and PJ-A15 (D). All 22 rims gated one by one (C). Rim defined as the alloy/charcoal boundary (D: 23″/22″ bead seats are 2.921/2.794). |
| R8 | C, D amend | **ADOPT** | plate Z = body Z − 8.2752075 (D: my 8.37 was 0.095 off). Separate sacrificial mask down to Z 17.00 (D: slot floor 17.128). Support-only blocker mask (C: the 18.046 mm² is outside the mouth crops by 0.763). Four fit metrics named, each ±0.020 against its own N12 baseline (C, D). Bridge exemption spelled out; N12 has 4 wall failures to clear and 1 exempt bridge, 7.682 free / 0.127 bow (C, D). |
| R9 | C reject; S, D agree | **MODIFY: new rule** | C's measurement is adopted: the nine roads are 1.98–4.41 from any prior deposition, so my "two-bead lip ≤ 0.80" premise was false. C's replacement is overruled because it cannot pass without planing the belly, an airframe edit R12 forbids. The new rule rests on my anchoring measurement (F9; 0 islands, all 18 runs reaching > 1.20 anchored at both ends, worst free tail 0.810 reach / 0.697 long). |
| R10 | C agree (with notes); D amend | **ADOPT** | All keys in 2 + N dirty groups, plus per-object overrides and slot map (C: `resolve_four` covers 4 keys). Witness on P1F (C). A10 cannot be ACCEPT without the witness (D). 0.16 exception carried if R1 fallback 2 is taken (D). |
| R11 | C, D amend | **ADOPT; D's course-1 mask moot** | The n12 manifest is valid at **f0f3782 (400/400)**, not 880e5d8 (397/400) (C, git blob SHA-256). Spindle checked every ≤ 0.12 with continuity (C). The upper-leg freeze covers the tenon, key and shoulder only (D). The R9 course-1 extension is dropped, so no exception mask is needed. |
| R12 | C, D agree | **AGREE** | Adds C's clarification: an engraving needs both dimensions ≥ 0.30. |
| R13 | C amend; D agree | **ADOPT** | 53:31:31 is a floor (G1 low, PJ-A15 and P1F at 0), not a forecast. Per-plate limits are enforced separately (C). |
| R14 | S, C amend; D agree | **ADOPT** | Table front view and matched N12/N15 gear close-ups (S). A13 packed delivery (C). The unchanged stand's assembled gates are rerun because the gear changed (C MISSING 1). Physical fields stay NOT PASS (C, D). |

Conventions for every gate below: **deposited** = read from the packed G-code roads (capsules of the real bead width),
never from CAD; each gate runs on both hands and, for gear, on both streams (G1 colour and PJ-A15 white); every gate has
its negative control in the same log, printed `NEGATIVE CONTROL OK` only when that control fails the gate's own predicate.
Physical items stay **NOT PASS** until the owner prints them.

## F1. Five one-piece upright units; captive main joint (was R1)

**Change.** Replace the 19-piece N12 gear (G1W + G1A, glued forks, pins, caps) by 5 units: four captive mains WR/WL/BR/BL
(leg with a closed eye + truck with an integral pin, separated by modelled stock) and one fixed nose (F5). New script
`AirbusA380/scripts/n15/upright_a380.py`: `main_unit(hand)`, `eye()`, `truck()`, `stock()`, `nose_unit()`, porting the
patterns of `Boeing747/scripts/upright.py::captive`/`standup` and `c32gear.py::pedestal`. The tenon, key and conformal
shoulder come verbatim from `AirbusA380/scripts/n14/gear/n10_g1_geom.py::upper_leg` (that freeze does not cover the lower
strut, which F11.1 trims).

| Number (print frame: tyres on bed, truck level; u fore-aft from the pin, v transverse) | W (WR, WL) | B (BR, BL) |
|---|---|---|
| Pin, integral to the truck, spans both cheeks | Ø1.48, ends at \|v\| 1.55 (0.51 embed each end) | same |
| Bore in the leg eye | Ø2.24 | Ø2.28 |
| Eye breadth / outer diameter | 1.28 (\|v\| ≤ 0.64) / **OD = bore + 1.24** (3.48) | 1.28 / 3.52 |
| Pin centre | Z 3.50 ± 0.05 | same |
| Strap under the bore | 6 × 0.12 = 0.72, one connected block ≥ 1.30 (u) × ≥ 1.16 (v) on every course | same |
| Stock (bed-origin, below the strap) | top separation 0.24 (2 courses); one reachable block per unit | same |
| Cheeks | inner \|v\| 1.04 (axial gap 0.40), outer 1.82 (0.78 thick); air to tyre 0.23 | same; air 0.68 |
| Open central slot | \|v\| ≤ 0.95 for \|u\| ≤ 2.40: no through-axle (W rear and B middle tyres on stub axles from the cheeks); only the designed pivot and the F4 lands may enter | same |
| Pivot | 2.10 aft of the bogie centre (fore-aft centres in F6) | same |

**Gates.**
- **G-EYE** (centred, unloaded reference): radial gap ≥ 0.20 all round and axial gap ≥ 0.20 each side; eye wall ≥ 0.45 on
  every course **including both free-face bands**. Designed pin/bore bearing, thrust faces at a play limit and stops may
  touch (0.00); they are solved and reported in F3/F4, not failed here.
- **G-RETAIN**: at each axial and radial play limit the pin cannot leave the eye (closed eye on every course).
- **G-STRAP**: 6 contiguous connected courses (no summed islands), block ≥ 1.30 × 1.16; σ = 6M/(b h²) < 15 MPa with
  M = the largest A380 moment of four computed cases: stand hang, loaded table bearing, first tyre set-down, stock
  withdrawal (report the force path of each).
- **G-PIN**: each pin end bites ≥ 0.030 into the cheek course **immediately** below, contiguous ≥ 0.40 (nominal 0.51).
  The first eye, nose-yoke and axle courses are backed or are intentional bridges by the F8 bridge rule.
- **G-SWING** ≥ 0.25 over −2°…+22° body, for non-bearing, non-stop pairs only.
- **G-STOCK**: ≥ 0.170 deposited clearance along the whole prescribed pull; ≥ 0.120 deposited air outside the intended
  break faces.
- **G-FIRST**: distinct bed flats ≥ 0.450 wide on the first real course (brim does not count): W 4/4, B 6/6, N 2/2.
- **G-COMP**: each main unit is 2 connected functional components + 1 stock before removal and 2 captive components after;
  the nose is 1.

**Controls.**
- Fill the eye (G-EYE fails).
- Open a 0.10 slit in the eye (G-RETAIN fails).
- Strap breadth 1.00 (breadth fails; σ 12.50 MPa).
- Delete one strap course (5 courses, count fails; σ 15.52 MPa at b 1.16).
- Stress at M = 1.10 × capacity (16.50 MPa fails).
- Clip one pin foot (bite fails).
- Backing only two courses old (G-PIN fails).
- Full Ø1.20 through-axle at u +2.15 W / −2.10 B (G-SWING fails).
- A stock obstruction at mid-pull (G-STOCK fails).
- One tyre lifted 0.24 with the brim kept (G-FIRST fails).
- Sever a pin root (G-COMP fails).

**Fallbacks, in order.**
1. Bore +0.04 steps to Ø2.36 max (OD 3.60) if the deposited gap is < 0.20.
2. 0.16 *process* on G1 **and** PJ-A15 only, with this A380 geometry and every gate unchanged: strap ≥ 4 connected 0.16
   courses (0.64); σ at b 1.16, h 0.64, M 1.08 is 13.64 MPa, so recompute with the real M; the F10 loader expects 0.16
   there.
3. DISPUTE.

Never glued forks or wire pins.

## F2. Leg length: one common fixed drop of +1.80 mm (was R2)

**Change.** On the table, every gear's settled body datum sits **1.80 ± 0.03** further from the airframe than N12, along
its strut (N, W, B alike), so pitch is unchanged by construction. CAD lengths: N = N12 + 1.80; W = N12 + 1.80, pin centred
(floats); B = N12 + 1.80 + g_top (F3). Chrome is set by geometry: alloy from the gland to the eye neck, eye crown ≤ 2.50
above the pin. `upright_a380.py::leg_length()`, `DROP = 1.80`. Screens before the solve: W chrome 3.47, B 3.73 (D, with
N12 gland heights), S 3.51/3.77/4.02. These are screens, not passes.

**Gates.**
- **G-DROP**: 1.80 ± 0.03 in the solved table pose. The stand hang (B ≈ 1.80 + g_top + g_bottom) is reported separately,
  not gated here.
- **G-CHROME** (side ortho and owner camera A6, gland step to the top of the alloy eye neck, geometry not paint): W 3.45–3.85,
  B 3.55–3.90, N 3.70–4.25.
- **G-DAYLIGHT**: B rear-tyre daylight at owner camera A6 ≥ +1.20, projected with a locked airframe-only registration; the
  registration residual and the 3D value are reported beside it.
- **G-STAND**: lowest swept tyre ≥ 40.50 on the unchanged STAND, from seated shoulders and the solved hang at both play
  extremes. Screens: 42.97 − (1.80 + g_top)·0.9852 − g_bottom = 40.80 at 0.20/0.20, 40.67 at 0.263/0.263, 40.40 at the
  CAD 0.40/0.40.
- **G-NACELLE**: in the table pose the inboard nacelle Z is below the tyre top (7.00); screen 6.81.

**Controls.**
- N12 lengths fail G-CHROME and G-DAYLIGHT (−0.35).
- +3.10 fails G-STAND (39.52) and G-NACELLE (8.11).
- +2.00 fails G-NACELLE (7.01).
- The hang screened with the CAD gaps 0.40/0.40 fails G-STAND (40.40).
- W-only +1.80 fails G-STANCE (F3).

**Fallbacks, in order.**
1. Move the gland step −0.60…+0.60, as geometry, to land G-CHROME. The B gland stays at Z_body ≤ 8.55, keeping ≥ 2.18 of
   white barrel below the 10.73 local skin.
2. If G-STAND < 40.50: step the B bore down 0.04 at a time, but not below the G-EYE 0.20 floor.
3. If chrome is still short: drop ≤ 1.92 nominal, only if every F2 gate still passes (nacelle screen at 1.95 is 6.96).
4. DISPUTE. No stand thaw.

**Named alternative (image only).** +3.10 with a +1.0 stand column is rendered at A6 and table side beside +1.80. It is
not sliced.

**Detail lost (disclose in README and REVIEW).**
- Table stance is 1.80 high.
- Stand legs are 0.84–1.51 short of the airborne photo median.
- B daylight is 3.14 in 3D against 4.34 in the photos.

## F3. Table stance with captive play (was R3)

**Change.** On the table the B eye rests on its pin (bore top on pin top). B CAD length = N12 + 1.80 + g_top, where g_top
is measured on the deposited B eye, registered to the layer phase. N has no play. B and N are rounded to the grid together,
loaded height error ≤ 0.080 before the pose solve. Compensate **per hand** whenever the settled B L/R support heights
differ by > 0.0046 (26.32 · tan 0.01°). W floats: its pin touches neither bore top nor bottom.
`upright_a380.py::stance_solve()`; assembly in `scripts/n15/assembly_a380.py`.

**Gates (G-STANCE, deposited, settled).**
- 22 tyres within ≤ 0.020 of one plane.
- |pitch| ≤ 0.05°, |roll| ≤ 0.01°.
- W pin top and bottom gaps ≥ 0.050.
- Airframe reactions N, BL, BR > 0; W airframe reaction = 0; W ground reaction = its own truck weight.
- N share ≥ 2.0 % at CG X 161.797 (shipping) and > 0 at X 166.775 (stress). The plain lever screen gives 14.09 % / 10.96 %;
  it is a sign check only.
- First set-down: non-negative reactions and a path to the settled pose. Both Bs need not react at the first touch.

**Controls.**
- A 0.020 B-hand mismatch (roll 0.0435° fails).
- Omit g_top (pitch 0.0719° fails).
- Close one W bore gap to zero (float fails).

**Fallback.** DISPUTE; never a separate shim.

## F4. Truck stops and gravity return (was R4)

**Change.** On the 9.86° stand, W hangs at +8.5° world (18.4° body), window +5…+12; B hangs at +2.1° world (12.0° body),
window +0.5…+3.0. Integral hidden lands, inside |v| ≤ 0.90, ≥ 0.45 deposited, between the tyres: one hang stop and one
over-travel stop at **−1.50 ± 0.10° body** (geometry unchanged). `upright_a380.py::stops()`.

**Gates.**
- First-contact sweep on deposited contours (≥ 64 cap segments, 0.004 strips) in ≤ 0.25° steps, at both play extremes and
  both hands, re-solving bearing contact at each step; bracket the first stop to ≤ 0.005°.
- The hang angle lies in its window, and the active pair is the designed land (report the stop and bearing IDs).
- In the table pose: ≥ 1.35° from the over-travel stop and ≥ 2.00° from the hang stop, with no contact before the tyres
  level.
- Gravity torque ≥ 3 μ N r over the whole free range, continuously, not only at the endpoints. With μ 0.40 and r 0.74 the
  minimum lever is 0.888, from the deposited moving mass only.

**Controls.**
- A planted stop at W +12.50° / B +3.50° world (window fails).
- A planted table contact at 0.00° (table clearance fails).
- Delete the designed land (the land-specific predicate fails).
- Balance the truck about the pin (return fails).

**Physical (NOT PASS until printed).** 10 untapped returns per play end per hand on PJ-A15.

**Fallback.** Move the land along u in 0.10 steps; no external tab.

## F5. Nose: straight, fixed, one piece, at X 24.85 (was R5)

**Change.** One fixed nose unit: no pin, no slide, no cap. `upright_a380.py::nose_unit()`, from
`scripts/n14/air/n14_nlg.py::build` with the mechanism replaced by one union.
- Exposed strut straight, rake ≤ 1.0°; axle at X 24.85 ± 0.15; length N12 + 1.80.
- Tyres Ø6.35 × 2.275 at 5.25 centres; integral Ø1.20 axle.
- Alloy slider below the gland (chrome 3.70–4.25), white upper barrel.
- Taxi-light relief 1.85 × 0.70 × 0.30 with a 45° lower bevel.

**Receiver: one probe of the real N12 socket mesh along its actual 8.5° key path.** The probe result is an input, recorded
in the report; my earlier 0.14–0.51 miss estimate is withdrawn (sign error: the old mouth is near X 26.09, aft).
- **Option 1, P1F nose untouched.** Use it if a hidden raked key, with an integral transition to the straight exposed leg,
  passes the full insertion: ≥ 0.100 per side at the mouth, no visible step at the skin, and the insertion gates below.
- **Option 2, otherwise.** A local fixed receiver on the **N12** P1F, inside X 21.5–30.5, |Y| ≤ 4.6, Z 12.0–28.6, inserted
  along 0°. Opening 2.250 × 3.000 for the 2.050 × 2.800 tenon (0.10 per side), roof gap ≥ 0.25, no crush ribs, old raked
  cavity filled. Adapt it from `scripts/n14/air/n14_p1f_nose.py::receiver` but resize it: as is, that receiver is
  2.660 × 3.660 (0.305/0.430 per side). New function `scripts/n15/p1f_patch.py::nose_receiver()`.

**Gates.**
- **G-STATION**: X 24.85 ± 0.15 in the solved table pose; exposed rake ≤ 1.0°.
- **Insertion**, swept along the actual receiver axis over the whole leg, yoke and doors: ≥ 0.020 running air at non-contact
  surfaces, shoulder first with lead ≥ 0.025, tip gap ≥ 0.250.
- **Identity**: P1F mesh difference from N12 is zero outside the nose box and the F8 masks.
- Nose tyres: 2/2 flats ≥ 0.45.
- Taxi light: deposited width and depth ≥ 0.30.

**Controls.**
- The N12 raked leg fails rake (8.5°) and G-CHROME. N12's 24.70 is the inclusive station bound, so it is not a station
  control.
- A planted axle at X 25.20 fails G-STATION.
- The key turned 180° fails insertion.
- The new receiver with the old cavity left open fails the fill check (N14 witness 0.131).
- An N14 body pocket pasted outside the box fails identity.

**Fallback.** If the weld fails a P1F wall ≥ 0.45, enlarge the weld inside the box only; anything outside the box needs a
DISPUTE.

## F6. Main sockets, seats and tracks (was R6)

**Change.** Keep the N12 main tenons, conformal shoulders and 1.20 key chamfers. P2 stays byte-identical (`bf56fa76…`);
P1F body sockets are untouched.
- Trucks are centred under their struts: lateral offset 0.00 ± 0.05 per hand, giving tracks **62.28 ± 0.10 W /
  26.32 ± 0.10 B**.
- Fore-aft is frozen at the N12 bogie midpoints X 167.875 W / 184.255 B ± 0.05, with the pivot 2.10 aft of that centre.

**Gates (deposited, every hand, sweep step ≤ 0.020).**
- Intrusion, i.e. overlap deeper than the ±0.025 contact band, is 0.000 mm² along the full sweep and seated.
- Approach air ≥ 0.020 at non-contact faces; side fit 0.07–0.13 per side, centred.
- Shoulder lead ≥ 0.025; tip gap ≥ 0.250.
- Wrong hand and 180° collide ≥ 0.30 early.
- Seated: the designed opposing contact exists on N and B (area reported, not limited) and there is no rock (F3).
- **G-TRACK**: the Y distance between the left and right truck centrelines (the midpoint of each truck's two tyre rows) is
  62.28 ± 0.10 W and 26.32 ± 0.10 B in the solved table pose; bogie centres and strut axes are reported beside it (front
  view and table).

**Controls.**
- A 0.10 unilateral spacer on one land (seat and rock fail).
- A socket roof lowered 0.40 (tip-first fails).
- Track +0.30 beyond the hand target, so it cannot pass as the authorised fallback (G-TRACK fails).
- Pivot taken from the B strut X 184.875, i.e. 0.620 aft (station fails).

**Fallbacks.**
1. If centring cuts any full-swing clearance below 0.25, that hand alone takes exactly the N12 offset (+0.50 W / +0.60 B
   ± 0.05), disclosed, with the actual tracks published.
2. If the conformal seat fails the solve: DISPUTE. Never cut a host or change a tenon.

## F7. Colours, wheels, plates and proof (was R7)

**Change.**
- **G1**, one new gear plate (0.20 first course, 0.12 HQ after), with the 5 units and their stock.
  - Slot 1 white: legs above the gland, nose upper barrel.
  - Slot 3 alloy: slider, eye, pin, trucks, hubs.
  - Slot 2 charcoal: tyres.
  - Slot 4 empty, no red.
  - Limits ≤ 3:30:00, ≤ 32.00 g, ≤ 90 changes, counted as adjacent real tool selections, including start and purge.
  - `scripts/n15/layout_a380.py::gear_plate()`.
- **Wheels**, on all 22 outward faces. The rim is the alloy/charcoal boundary on the outer face: Ø2.90 ± 0.05 main /
  2.75 ± 0.05 nose (bead seats 23″ = 2.921, 22″ = 2.794). The dish is 0.30–0.35 deep, a closed annulus ≥ 0.45 wide around
  a Ø1.05 hub. `upright_a380.py::wheel()`.
- **PJ-A15** replaces P0: the **same 5 STL files** (SHA-256 identical), one white tool, 0 changes, no prime tower,
  ≤ 0:45:00, ≤ 6.00 g.
- C1, G1W, G1A and P0 are dropped. P1A, P2, P3 and STAND stay unchanged byte for byte.

**Gates.**
- **G-COLOUR**: in each intended zone, ≥ 99 % of the deposited bead volume is in its tool, outside declared seam masks;
  0 gear deposition in slot 4; PJ-A15 uses one tool.
- **G-IDENT**: per unit, G1 and PJ-A15 roads correspond within ≤ 0.050 Hausdorff and ≤ 0.002 mm filament per matched road.
  F1 gates run on both slices.
- **G-RIM**: 22/22 rims, each one on its own (a missing local dish fails even if the diameters pass).
- Budgets per F13.

**Controls.**
- Mono-white production (G-COLOUR fails).
- One hub on the wrong tool (G-COLOUR fails).
- The N12 flush Ø3.25 rim (G-RIM fails).
- One wheel without a dish (G-RIM fails).
- PJ-A15 built from an STL shifted 0.049 (hash fails).

**Fallbacks, if G1 exceeds 3:30:00, 32.00 g or 90 changes.**
1. Split W from B + N onto two plates, only if the measured combined total improves and meets 3:30:00 / 32.00 / 90
   including both starts.
2. White trucks and cheeks with an alloy slider and hubs, only if its measured total improves and passes.
3. DISPUTE.

Never mono-white production.

## F8. P1F forward spar mouths (was R8)

**Frame.** plate Z = body Z − 8.2752075 (P1F Z 12.44 = body 20.7152). `scripts/n15/p1f_patch.py::mouths()`; slice
settings in `scripts/n15/slice_a380.py`.

**Masks (both sides, body frame).**
- (m1) Permanent-edit crop: body X 119.2–127.8, |Y| 16.3–18.7, Z 19.8–20.8.
- (m2) Sacrificial pad/rail object mask: same X/Y, Z 17.00–20.80. It is a separate object, not a host edit; the slot floor
  is at Z 17.128.
- (m3) Support-only blocker mask: X 119.60–126.84, |Y| 19.40–21.75, Z 20.10–20.25.

**Change, in order (the first that passes every gate wins).**
1. A bounded enforcer, one trial, in m1: top Z distance 0.24, `support_on_build_plate_only = 1` kept. If it is
   suppressed, go to 2.
2. A modelled removable pad per mouth (747 C34 pattern) in m2: side gaps 0.10–0.16, roof air 0.18–0.30, two 0.45 breakaway
   rails on the floor, flush with the mouth face, pulled along ±Y, P1F changes ≤ +6.
3. Sacrificial webs: two 0.45 per mouth in the outer 1.40, spans ≤ 2.65, cut flush.
4. P2 relief, only by a DISPUTE ruling.

My gable and a dry-fit note alone stay rejected.

**Existing support conflict.** C measured 18.046 mm² in two islands at X 119.647–126.790, |Y| 19.463–21.672,
Z 20.115–20.235, with 0.000 inside the mouth crops.
- Default: a verified straight removal path ≤ 6.00 from a mouth.
- A blocker only inside m3, with zero new permanent-road change outside the masks.
- Otherwise stop for a ruling; never widen a mask.

**Gates.**
- **G-MOUTH**, 0 non-exempt sag runs in both crops.
  - Bridge exemption: an actual Bridge, free span ≤ 12.60, bow ≤ 0.15, and a connected foot ≥ 0.40 with ≥ 0.030 bite on
    the immediately prior course at each end.
  - N12 has 4 wall failures to clear and 1 exempt bridge (7.682 free, 0.127 bow).
  - The bed backs course 1 only.
  - Both permanent roofs are continuous and ≥ 0.450 thick over ≥ 95 % of the fixed N12 witness footprint.
  - No new P1F flag elsewhere versus N12.
- **G-SPAR-CLEAR**.
  - After the breakaway cuts, the pad, web or support leaves along its declared direction as a swept solid without
    collision.
  - Then (residue) ∩ (forward and aft spar envelopes, straight ±Y insertion from ±51) = 0.000 mm², with no rounding;
    stubs ≤ 0.050; running air ≥ 0.200 along the insertion.
  - Seated fit within ±0.020 of N12, each metric under its own reader and registration: tag-capsule 0.327, E-width XY
    0.3348, bead-prism 0.2460, roof Z 0.300.

**Controls.**
- Delete only the L backing, then only the R backing (that side's wall failures return).
- Clip one bridge foot (the exemption fails).
- Backing with 0.015 air, and backing two courses old (neither counts).
- A planted 0.60 × 2.00 through-strip in a roof (continuity fails).
- A 0.15 remnant at the roof (the 0.200 reserve fails).
- The N12 P1F stream (18.05 mm² overlap fails).

## F9. Near-bed courses: G-NEARBED, anchored bed-catch rule (was R9; C's REJECT settled)

**Evidence.**
- C09: the nine witness roads are 1.98–4.41 (nearest edge) from any prior road, brim and support included. My ≤ 0.80 lip
  premise was false, and the ≤ 0.40 course-1 fallback cannot reach them. Both are withdrawn.
- My probe (`reviews/lead-work/probe_nearbed_anchor.py`, N12 `plate_1.gcode`, every chain at Z 0.32 and 0.44; runs at
  0.05 sampling, free tails at 0.025) measured backing as a centreline within 0.25 of a prior-course road of any kind; the
  bed does not count.

| Course | Chains | With unbacked samples | Islands | Unbacked runs reaching > 1.20 | Of those anchored at both ends | Free-end tails |
|---|---|---|---|---|---|---|
| Z 0.32 | 353 | 250 | 0 | 6, in chains 463/464/468/472 (reach 3.46–4.85, length 6.6–15.2) | 6 | 16, reach ≤ 0.81, length ≤ 0.70 |
| Z 0.44 | 360 | 29 | 0 | 12, in chains 823/824/825/831/833 (reach 1.25–3.67, length 3.1–27.6) | 12 | 0 |

The nine witnesses sit in chains 463, 464, 468 and 472 (Z 0.32) and 823, 824 and 825 (Z 0.44). Each of those chains is
52.5–86.6 % backed. Run list: `reviews/lead-work/nearbed_runs_N12.md`.
- **What these roads are.** Shallow overhangs (1.6–3.5° from horizontal) at the ends of the keel flat, body X 133.8–195.0,
  anchored in-course at both ends.
- **What can go wrong.** A road can fall only as far as the bed: 0.20 at Z 0.32 and 0.32 at Z 0.44. The remaining risks
  are a free strand being dragged, which anchoring prevents, and a ≤ 0.32 local deviation on the keel underside.
- **Why the 12.60 bridge limit does not apply.** That limit protects roofs over open air, where the sag is unbounded; here
  the bed bounds it.
- **Why C's ≤ 0.80 replacement is overruled.** Meeting it needs the belly planed ≥ 0.24, which is an airframe edit that
  R12/F12 forbid.

**Rule (`scripts/n15/paths_a380.py::nearbed()`, P1F only).**
- **Scope.** Courses Z 0.32 and Z 0.44 only. From Z 0.56 the ordinary G-MOUTH rules apply with no exemption.
- **Reader.** Same as the probe, with 0.025 sampling. A chain is a continuous extrusion with no travel and no retraction.
- **(1)** 0 islands: every chain has backed samples.
- **(2)** Every unbacked run reaching > 1.20 is anchored by backed samples at **both** ends.
- **(3)** A run anchored at one end only (a free tail) reaches ≤ 1.20 and is ≤ 2.00 long.
- **Identity.** The near-bed roads lie outside every patch mask, so F11.3 drift (≤ 0.050) holds them to N12; no separate
  check is added.
- **Report.** List each unbacked run reaching > 0.80 with chain, line, X/Y, reach, length and anchored ends (N12: 22 runs,
  8 at Z 0.32 and 14 at Z 0.44).

**Controls.**
- Insert a 2.0 road at Z 0.32, 3.0 from any prior road ((1) fails).
- Insert a travel mid-way along chain 824's 25.15-long unbacked run: two free tails, the larger reaching ≈ 3.5, both
  longer than 2.00 ((2) and (3) fail).
- The same planted run at Z 0.56 is not eligible (G-MOUTH fails).

**Physical (NOT PASS until printed).** On the P1F first 0.6 mm, the keel-end roads lie down without lifting or dragging.

**Fallback.** If N15's P1F fails (1)–(3), the cause can only be settings or placement drift, because the belly is
unchanged. Restore N12's P1F settings and placement and re-slice; then DISPUTE. No course-1 extension, no belly edit, no new
trial.

**Detail lost (disclosed).** Up to 0.32 of possible roughness on the keel underside at the two keel-flat ends, hidden on
both displays (64 mm real at 1:200).

## F10. Editable projects (was R10)

**Change.** `scripts/n15/editable_a380.py::write_project()` regenerates `different_settings_to_system` in Studio's
serialized form for **all** intended keys, in 2 + N dirty groups: process, printer, and one per filament (5 groups for 3
filaments, 6 for 4). It also writes every per-object override (P1F tree(auto), build-plate-only, top gap 0.24, brim 5,
elephant-foot inset 0.05) and the material-slot map. This covers every shipped editable project, including G1, PJ-A15 and
P1F. If F1 fallback 2 is taken, G1 and PJ-A15 carry 0.16 and the provenance names that exception; every other project
stays 0.12.

**Gates.**
- **G-OPEN**, a modelled load-resolution replay following `PresetBundle::load_config_model`.
  - Parity first: it must reproduce classic/2/30/0 on the 7 N12 projects.
  - Then it must give the intended recipe on every N15 project.
- A forced CLI re-slice is INFO only, because it also keeps the recipe of the old files.
- **Witness**: one Open-as-Project → export settings → Save As → reopen, on an isolated Studio 02.09.01.70 (separate data
  directory or macOS user), on P1F.
  - Never the owner's open Studio, and an isolated CLI run is not the witness.
  - If isolation is impossible, A10 is **NOT ACCEPTED** (an open digital item) and no document may say "editable retention
    verified".

**Controls.**
- The N12 projects fail G-OPEN.
- A dropped P1F 0.24 override fails.
- A wrong filament dirty list fails.
- A wrong material slot fails.
- An older cached G-code member fails provenance.

## F11. W lower strut, docs, drift, stock (was R11)

1. **W lower strut.**
   - Below the high door, the visible strut section is ≤ 2.10 fore-aft and ≤ 2.10 across, checked every ≤ 0.12 from the
     gland to the eye neck, with one connected section at every station. N12 measured 3.620 × 2.525 at Z 7.75 and
     3.818 × 2.400 at 8.50.
   - A collar ≤ 2.60 over ≤ 0.60 height is reported separately. The eye and root are excluded (OD ≥ 3.48).
   - Door-root walls ≥ 0.45, ramps ≤ 45°. `upright_a380.py::main_unit('W')`.
   - Controls: the N12 slab fails; a 0.32 ligament fails the 0.45 wall; a deleted spindle station fails continuity.
2. **Docs.**
   - Add `data/n15/publish-manifest.sha256`, with a documented command, run from `AirbusA380/`, that exits 0.
   - Label the n12 manifest "valid at commit f0f3782 only (400/400)".
   - Point the 10 broken REVIEW links at the same-hash blobs at their commits (no old files restored).
   - Gate: link check reports 0 missing in README and REVIEW.
   - Controls: an injected stale relative link fails; the command on a tampered file exits 1.
3. **Drift.**
   - P1A `39acff1c…`, P2 `bf56fa76…`, P3 `6f5341ca…` and STAND `c9802683…` members stay byte-identical.
   - P1F roads outside the nose box and the F8 masks m1, m2 and m3 stay within ≤ 0.050 Hausdorff and ≤ 0.002 mm filament
     per matched road of N12.
   - Equal raft counts on tower plates; gap fill counted from roads.
   - Controls: a 0.10 translation of an unchanged object fails; one flipped byte in a frozen member fails.
4. **Stock and proof sheet.** README gives the pull direction and order: stock out, free swing, dry fit, glue. The physical
   list is in F14.

## F12. What not to do (was R12, agreed)

- No sliding oleos, springs or telescopic chambers.
- No wire pins, rolling wheels, separate caps, doors, torque links or brake lines.
- No functional feature < 0.45 in the print orientation, and no engraving with either dimension < 0.30.
- No cheek thicker than 0.78, no colour islands on hidden faces, no fifth colour.
- No 747 hang angles, no 15° stand, and no change to STAND, P1A, P2 or P3.
- No N13/N14 body pockets and no N14 tube workaround (its BL wall is 0.342).
- No airframe, belly, engine or livery edits; the −0.93 aft-belly bias stays deferred.
- No owner-facing catalogue of control parts.

## F13. Cost against the caps (no cap change)

| Item | Time | Grams | Changes |
|---|---|---|---|
| N12 kit (packed headers) | 54:47:32 | 686.42 | 686 |
| − G1W, G1A, P0, C1 | −3:46:01 | −40.05 | −74 |
| Residual | 51:01:31 | 646.37 | 612 |
| + G1 (plate limit; low estimate 2:30 / 25 / 66) | ≤ +3:30:00 | ≤ +32.00 | ≤ +90 |
| + PJ-A15 | ≤ +0:45:00 | ≤ +6.00 | 0 |
| + P1F delta | ≤ +0:18:00 | ≤ +2.00 | ≤ +6 |
| **N15 maximum** | **55:34:31** | **686.37** | **708** |
| Floor (G1 low; PJ-A15 and P1F delta not charged; not a forecast) | 53:31:31 | 671.37 | 678 |
| Caps (owner) | ≤ 68:00:00 | ≤ 920.00 | ≤ 800, 4 slots |

**Per-plate limits, each enforced on its own.**
- G1 ≤ 3:30:00 / 32.00 g / 90 (the combined total if split).
- PJ-A15 ≤ 0:45:00 / 6.00 g / 0.
- P1F ≤ 21:58:18 / 242.66 g / 197.
- STAND ≤ 30.00 g (21.35 packed, unchanged).

Headroom at the maximum is 12:25:29 / 233.63 g / 92. A plate over its limit goes to its own fallback; if that fails,
DISPUTE, never a cap change.

**Controls.**
- +1 s, +0.01 g and +1 transition over each limit fail.
- A fifth slot fails.

## F14. Pipeline, presentation, acceptance (was R14)

**Pipeline.** Everything goes into a fresh `n15/build/`; nothing is written to the repo before publish.
1. **Build.** `scripts/n15/upright_a380.py` builds the five units, stock, wheels and stops (F1–F7). `scripts/n15/p1f_patch.py`
   builds the nose receiver (F5 option 2 only) and the mouth pad or webs (F8).
2. **Assembly.** `scripts/n15/assembly_a380.py` runs the table-pose solve, the stand pose and every sweep.
3. **Slice.** Re-slice only G1, PJ-A15 and P1F, with Studio 02.09.01.70 and the F10 recipes. P1A, P2, P3 and STAND members
   are copied byte for byte from kit `e62fb58e…`.
4. **Paths.** `scripts/n15/paths_a380.py` runs every deposited gate: F1–F9, F11.1 and F11.3, and F13 from the packed headers.
5. **Present.** `scripts/n15/present_a380.py` renders, all with a locked airframe-only registration:
   - owner camera A6 on the stand;
   - table side ortho and **table front ortho**;
   - matched N12/N15 close-ups of N, W and B, each side-on and oblique;
   - the +3.10 image-only alternative at A6 and table side.
6. **Figures and log.** One gate log `n15/build/gates.log` (every gate line followed by its control lines), and
   `n15/build/REPORT.md` with:
   - the acceptance-to-evidence map (A-number → gate lines, control lines, figures, SHA-256);
   - every deviation and fallback taken;
   - slice totals per plate and per kit;
   - the F5 probe result and option, the F9 run list, and the F8 option that won.
7. **Pack.** `scripts/n15/kit/pack_n15.sh`, adapted from `scripts/n14/kit/pack_n14.sh` and `stage_publish_n14.sh`, packs
   G-code only. Editable projects come from F10.

**Acceptance list (validation checks each line with its own evidence).**

| A | Item | Passes when | Controls that must fail |
|---|---|---|---|
| A1 | F1 joint | G-EYE, G-RETAIN, G-STRAP, G-PIN, G-SWING, G-STOCK, G-FIRST and G-COMP pass on G1 and PJ-A15, per hand, at colour seams and after stock removal | the 11 F1 controls |
| A2 | F2 length and stand | G-DROP 1.80 ± 0.03; G-CHROME; G-DAYLIGHT ≥ +1.20; G-STAND ≥ 40.50; G-NACELLE < 7.00. **G-STAND-SET**, the unchanged stand's gates rerun with N15 gear: pitch 9.70–10.25°, belly 54.50–56.50, S-STAND ≥ 0.50 static / ≥ 0.15 swept (N12 4.575 / 4.410), G-LIFT ≥ 0.10 peg / ≥ 0.30 others (N12 0.181 / 0.430), G-TAILSTRIKE ≥ +2.00 (N12 +2.377), tip ≥ 18° (N12 22.52°), flex ≤ 0.25° (N12 0.1405°), stress ≤ 8 MPa (N12 0.863) | the 5 F2 controls; the existing stand controls (N11 scene −5.468, K-NECK −0.266) rerun |
| A3 | F3 stance | G-STANCE: 22 tyres ≤ 0.020 of one plane, pitch ≤ 0.05°, roll ≤ 0.01°, reactions as specified | 0.020 B mismatch; omitted g_top; closed W gap |
| A4 | F4 stops | Hang windows W +5…+12°, B +0.5…+3.0° world, at the designed land; table clearances ≥ 1.35° / ≥ 2.00°; return lever ≥ 0.888 everywhere | the 4 F4 controls |
| A5 | F5 nose | G-STATION 24.85 ± 0.15; rake ≤ 1.0°; insertion; identity outside the box; 2/2 flats; taxi light ≥ 0.30 × 0.30 | N12 leg; X 25.20; 180° key; open cavity; pocket outside the box |
| A6 | F6 seats and tracks | 0.000 mm² intrusion; air ≥ 0.020; side 0.07–0.13; lead ≥ 0.025; tip ≥ 0.250; wrong hand and 180° ≥ 0.30; seated contact on N and B; G-TRACK 62.28 / 26.32 ± 0.10 | 0.10 spacer; roof −0.40; track +0.30; pivot from X 184.875 |
| A7 | F7 colours, wheels, plates | G-COLOUR ≥ 99 %, 0 in slot 4; G-IDENT ≤ 0.050 / 0.002; G-RIM 22/22; G1 and PJ-A15 budgets | mono-white; wrong-tool hub; flush Ø3.25 rim; dishless wheel; shifted STL |
| A8 | F8 spar mouths | G-MOUTH 0 non-exempt runs, roofs ≥ 0.450 over ≥ 95 %; G-SPAR-CLEAR 0.000 mm², stubs ≤ 0.050, air ≥ 0.200, 4 fits ± 0.020; removal path ≤ 6.00 or blocker inside m3 only | the 8 F8 controls |
| A9 | F9 near-bed | G-NEARBED (1)–(3) at Z 0.32 and 0.44; run list in the report | planted 2.0 road; split chain 824; same road at Z 0.56 |
| A10 | F10 projects | G-OPEN parity on 7 N12 projects, then the intended recipe on every N15 project; isolated GUI witness on P1F. Without the witness A10 is NOT ACCEPTED | the 5 F10 controls |
| A11 | F11 strut, docs, drift | W spindle ≤ 2.10 × 2.10 at every ≤ 0.12 station; manifest command exits 0; 0 missing links; frozen members byte-identical; P1F drift ≤ 0.050 / 0.002 outside masks | N12 slab; 0.32 ligament; deleted station; stale link; tampered file; 0.10 translation; flipped byte |
| A12 | F12 and F13 | F12 audit clean (features ≥ 0.45, engravings ≥ 0.30 both ways, 4 slots); per-plate limits; kit ≤ 55:34:31 / 686.37 g / 708 | +1 s; +0.01 g; +1 transition; fifth slot |
| A13 | Packed delivery | 7 G-code members (8 only if G1 is split); plate-role inventory; each member's MD5 matches the SHA-256 of the toolpath that passed; `.model` has 0 objects, 0 meshes, 0 build items; all gates re-read from the exact packed file | PJ-A15 omitted; object injected; old P1F with a valid MD5 but the wrong SHA; one flipped byte |

**Physical list (NOT PASS until the owner prints).**
- Stock comes out with the strap intact, and the truck swings freely (F1).
- 10 untapped returns per play end per hand (F4).
- 22 tyre contacts on the table with no rock (F3, F6).
- P1F pad or support comes off cleanly, and the spars fit by hand in both directions (F8).
- P1F first 0.6 mm: the keel-end roads lie down without lifting (F9).
- The model lifts off the stand without scuff or catch (F2).

The GUI witness is a digital item under A10, not a physical one.

**Stop rules for the builder.**
- If a gate blocks the specified shape, stop and report the measured blocker. Never weaken a gate, mask or threshold.
- Fallbacks are taken in the order written, each disclosed in REPORT.md.
- A DISPUTE goes to the lead as one question with the numbers.

## Amendment 1 (DISPUTE, 2026-12-31 05:36 EET): PJ-A15 time limit

**Question.** PJ-A15 sliced at 0:55:11 total (0:48:09 model, 215 layers), 4.17 g, 0 changes, against the F7 limit of
0:45:00. F7 had no fallback for the proof plate. G1 sliced at 2:33:17 / 29.31 g / 56 changes. P1F sliced at
21:41:37 / 240.82 g.

**Ruling: move budget from G1 to PJ-A15. Content is unchanged; no owner cap changes.**
- **PJ-A15 limit:** ≤ 1:00:00 total (header "total estimated time"), ≤ 6.00 g, 0 changes. Content stays the same 5 STLs
  (SHA-256 identical to G1), one white tool, no tower, same process as G1. Measured margin: 0:04:49 and 1.83 g.
- **G1 limit:** ≤ 3:15:00 (was 3:30:00), ≤ 32.00 g, ≤ 90 changes. This limit is also the F7 fallback trigger and the
  combined limit if G1 is split. Measured margin: 0:41:43, 2.69 g and 34 changes.
- **F13 N15 maximum is unchanged:** 51:01:31 + 3:15:00 + 1:00:00 + 0:18:00 = 55:34:31, with 686.37 g and 708 changes.
  Headroom to the owner caps stays 12:25:29, 233.63 g and 92 changes.
- **Measured kit now:**
  - time: 51:01:31 + 2:33:17 + 0:55:11 + 0:01:19 (P1F against N12's 21:40:18) = **54:31:18**;
  - mass: 646.37 + 29.31 + 4.17 + 0.16 = **680.01 g**;
  - changes: 612 + 56 + 0 + the P1F delta (≤ 6) ≤ **674**.
- This supersedes the PJ-A15 and G1 time numbers in F7, F13, A7 and A12. Everything else stands.

**Reason.**
1. 0:45:00 was my unsliced estimate, not an owner cap. The precedent I should have used was N12's P0 proof at 0:54 /
   10.36 g. PJ-A15 takes 1 min more than P0 and uses 6.19 g less.
2. Cutting content cannot reach 0:45:00 without losing proof.
   - Method: per-object move-time shares, parsed from the PJ-A15 G-code and scaled to the slicer's 48:09.
   - The start overhead of 0:07:02 is fixed, so 0:45:00 needs the model time down to 0:37:58, a cut of 10:11 (21 %).
   - Dropping the nose saves about 7 min, leaving about 0:48 total, still over the limit. The nose is 12.8 % of move time
     and 94.9 of 1375.55 mm of filament, and it is the only object in the top 21 of 215 layers (Z > 23.36).
   - Reaching 0:45:00 also needs one main hand dropped (20.1–23.4 % each). That loses that hand's physical proof (F1 stock
     extraction and swing, F4 returns per hand).
3. A faster or coarser PJ-A15 process would break G-IDENT, because the proof must deposit the same roads as G1. So it is
   rejected.

**Gate and controls.** F13's budget gate reads the packed headers against the new numbers. These must fail:
- a PJ-A15 header at 1:00:01;
- a G1 header at 3:15:01;
- a PJ-A15 at 6.01 g;
- one PJ-A15 tool change.

**Fallbacks** (only if a later re-slice for an F1 fallback breaks a limit):
1. PJ-A15 over 1:00:00: drop the nose unit only. It is not part of any physical proof, and F1 gates for N run on G1.
   Disclose it.
2. G1 over 3:15:00: the F7 fallbacks in order.
3. DISPUTE.

No detail is lost by this amendment.

---

## Amendment 2: DISPUTE 2 (builder, 2026-12-31 06:21 EET; ruled 06:33 EET)

**Evidence read.**
- `n15/build/PROGRESS.md`: the weld diagnosis at 06:17 and 06:20.
- `n15/build/gear/paths-gear.log`: the G1 and PJ-A15 unit lines quoted below.
- `Boeing747/scripts/roads_c26.py` lines 4 and 66. The reader's bead is already the rounded-rectangle E-width, w = A/h + h(1 − π/4) (the mid-height width). So the strap and eye slivers are modelled inter-road air, not a bead-width datum error.

**Supersedes:**
- F4: the over-travel angle and the G-SWING range;
- F1: the G-STRAP and G-EYE-wall readers;
- F7: the G-RIM reader, the hub tolerance and the G-IDENT comparison.

A1 and the F4 acceptance line gain G-STOP-AIR. Caps are unchanged: the stop move and the wheel change cost < 0.01 g and seconds of print time. No visible detail is lost.

### A2.1 WELD: move the over-travel stop (adopt option b, sized by a gate); new G-STOP-AIR

**Cause (mine).** F4 fixed the over-travel stop at −1.50° body, and G-SWING excluded stop pairs. So the stop pair's gap in the print pose was never gated:
- the gap is r × sin 1.50°, with r 3.17 W / 3.09 B, giving 0.083 / 0.081 CAD;
- that is below the slicer's closing span (2 × 0.049 = 0.098), so the G1 roads at z 6.80 / 6.92 bridge it.

D's −2.50° (R4, overruled) pointed the right way but gives 0.138 / 0.135 CAD, which is also too small.

**Change.** In `upright_a380.py::stops()`, place the over-travel stop at the smallest angle that passes G-STOP-AIR on G1 and PJ-A15, both hands:
- search in 0.50° steps from −4.0° body;
- the ceiling is −8.0° body.

CAD gap by angle (W / B):

| Angle (body) | −4.0° | −4.5° | −5.0° | −5.5° | −6.0° | −6.5° | −7.0° | −7.5° | −8.0° |
|---|---|---|---|---|---|---|---|---|---|
| CAD gap | 0.221 / 0.216 | 0.249 / 0.243 | 0.276 / 0.270 | 0.304 / 0.297 | 0.331 / 0.323 | 0.359 / 0.350 | 0.386 / 0.377 | 0.414 / 0.404 | 0.441 / 0.431 |

This build's measured XY losses are 0.06–0.08 on the eye's radial gap and 0.13–0.16 on its axial gap. So the expected result is −5.0° to −7.0°.

What stays the same:
- the land stays hidden: |v| ≤ 0.90, ≥ 0.45 deposited, between the tyres, at the same u;
- the hang stops are unchanged.

What follows from the move:
- the G-SWING range becomes (θ_ot − 0.50°) to +22° body;
- the table clearance from the over-travel stop becomes |θ_ot| ≥ 4.0°, against the ≥ 1.35° required.

**New gate G-STOP-AIR (F4).**
- Deposited air ≥ 0.20 (the G-EYE standard) between the two members of every stop pair (over-travel and hang).
- Measured in the print pose, on every course, both hands, G1 and PJ-A15, on the merged-tool deposit.
- G-COMP, G-RETAIN and the G-EYE gaps must pass on the **unedited** deposit. `diag/unweld.py` is diagnosis, never acceptance.

**Rerun:**
- the F4 first-contact sweep;
- the hang windows;
- the table clearance;
- gravity return over the widened range;
- G-SWING.

**Controls (must fail):**
- The current −1.50° land: G-STOP-AIR fails (CAD 0.083 → welded) and G-COMP fails.
- The step before the chosen one (θ_ot + 0.50°) fails G-STOP-AIR. That is what makes it the smallest angle. At −4.0°, the −1.50° control stands in.

**Rejected: option (a), contact at r ≥ 6 above the pin.**
- 6 × sin 1.50° = 0.157 CAD. After the measured 0.06–0.16 loss, that leaves 0.00–0.10 deposited, still inside the weld span.
- A tab 6 mm above the pin stands outside the slot beside the leg, which is visible. F4 allows no external tab.

**Fallback.**
- If −8.0° fails G-STOP-AIR, or G-SWING fails in the widened range: DISPUTE, with the air table for each step.
- Never a tab, a shim or another print pose. The tyres must stay on the bed for G-FIRST.

**Lost.** Nothing visible. Handled off the stand, the truck can tilt 4–8° past level instead of 1.5°. On the table the tyres set the pose; on the stand the hang stop does.

### A2.2 G-STRAP and G-EYE wall: read the net section (a datum fix; thresholds and strength unchanged)

**Facts.**
- The deposited strap outline is within 0.004 of CAD on all 6 courses.
- Modelled slivers at v ±0.224 cover 0.023–0.027 mm² over the 1.30 length, a mean width of about 0.02, on z 1.76–2.00.
- The full-coverage reader therefore throws whole courses away (2 counted on W, 1 on B). The slivers must be charged at their real size.

**G-STRAP reader, per course:**
- The deposit in the strap zone (the CAD block 1.30 × 1.16, dilated by 0.05) is **one connected region**, with the block inside its outer boundary.
- Enclosed voids are allowed only if each is enclosed (not open to a surface) and has a maximum inscribed diameter ≤ 0.10. That is 24 % of a bead, about the slicer's own 0.098 closing span.
- Net breadth b_net(u) = the deposited chord across v minus the enclosed-void chords, sampled every 0.02 in u over the 1.30 span.
- b_net,min ≥ 1.16 on **6 contiguous** courses.

**Stress.** σ = 6M / (b_net,min × h²) < 15 MPa, with h = 0.12 × the number of contiguous passing courses:
- W: M 0.720, so 7.18 MPa at b 1.16;
- B: M 1.366, so 13.63 MPa at b 1.16;
- B fails at b_net < 1.054, or at 5 courses (19.6 MPa).

**G-EYE wall reader, per course:**
- Along rays every 2° from the pin axis, the net material between the bore surface and the eye's outer surface, minus enclosed-void chords, is ≥ 0.45 (CAD 0.62).
- The same void rule applies.
- Each course has one closed ring of material around the bore that no void crosses (this is what G-RETAIN relies on).

**Controls (must fail):**
- Delete one strap loop on one course (b_net ≈ 0.85).
- An enclosed slot 0.12 wide along u in the strap (void rule).
- Strap breadth 1.00.
- 5 courses (count; B at 19.6 MPa).
- Delete the outer eye loop on one course (net wall < 0.45).
- All the existing F1 controls.

**Fallbacks, if the net reading fails on the real deposit:**
1. Strap breadth +0.06 steps to 1.28 at most (the eye width, so the axial gap to the cheeks stays 0.40 CAD). Eye OD +0.06 steps to +0.18 at most, with G-SWING ≥ 0.25.
2. F1 fallback 2 (the 0.16 process).
3. DISPUTE.

### A2.3 G-RIM: keep the targets; read the merged deposit; compensate the CAD only if still out

**Facts.**
- G1 main wheel: rim 2.887 (passes), dish 0.395 (band 0.30–0.35), hub 0.985.
- G1 nose wheel: rim 2.722, dish 0.405, hub 1.005 / 0.997.
- PJ-A15 reads dish 0.325 from the **same STLs**, so about 0.070 of the excess on G1 comes with the colour split. This ties to A2.5.

**Reader.**
- Rim Ø: read per tool, on the alloy/charcoal boundary at the outer face (the rim is a colour edge).
- Dish depth and hub Ø: read on the merged-tool deposit, which is the surface you see.
- Hub tolerance: Ø1.05 ± 0.05, the same tolerance as the rims.

**If merged G1 still fails.** Compensate `upright_a380.py::wheel()` by the measured offset to the centre of the band:
- dish depth −(d − 0.325): main −0.070, nose −0.080 at today's readings;
- hub Ø +(1.050 − h): main +0.065, nose +0.050.

Then re-slice G1 and PJ-A15 from the same new STLs.

**Scope.** G-RIM applies to G1 only, 22/22. PJ-A15's wheels are covered by G-IDENT.

**Controls (must fail):**
- the N12 flush Ø3.25 rim;
- one wheel without a dish;
- a hub at Ø0.99.

**Fallback.** If the compensation moves a rim outside 2.90 ± 0.05 (main) or 2.75 ± 0.05 (nose): DISPUTE.

### A2.4 G-PIN and G-SWING: reader fixes confirmed; thresholds unchanged

**G-PIN.**
- The course to evaluate comes from the CAD, not the deposit: the lowest course whose pin chord at its slice plane (course top − 0.06) is ≥ 0.42.
  - The pin bottom is at Z 2.76 (centre 3.50, r 0.74), so this is the course topped at Z 2.96 (chord 0.87 at Z 2.90).
  - The course topped at 2.84 (chord 0.34 at Z 2.78) is checked only if it deposits.
- Every course from there up to Z 3.50 must bite ≥ 0.030 over ≥ 0.40 at each end into the cheek course immediately below.
- A road that turns into the cheek counts as foot.
- If the true first course still has 1 crossing road with a 0.015 foot after A2.1, that is a real defect: apply the F8 bridge rule, then DISPUTE.
- Control: delete the crossing roads of the true first pin course. The reader must fail, not skip ahead.

**G-SWING.**
- Exclude only the designed stop pair's deposited roads, inside the CAD land dilated by ≤ 0.25.
- Control: a planted contact 0.30 outside the land must fail.
- The deposited hang stops are 17.5° W / 11.25° B body, which is +7.6° / +1.35° world. Both are inside the F4 windows (+5…+12 / +0.5…+3.0) and are accepted. Report them as the hang angles.

### A2.5 G-IDENT: compare like with like

**Outline.**
- Per course, the outline is the boundary of the union of **all tools'** deposited capsules (G1 merged).
- Apply the same morphological closing, radius 0.05, to both slices. It removes inter-road slivers < 0.10 (the A2.2 void scale). Every designed gap is ≥ 0.20 deposited, so each one survives.

**Shape.**
- Two-sided Hausdorff ≤ 0.050.
- Exclude points within 0.25 of any colour interface of the CAD colour bodies, whether a surface trace or an internal boundary.
- The joint zone (eye, pin, bore, strap, stock, cheeks, lands, slot) is all alloy, so its mask area must be **0**. The gate checks this.

**Flow.**
- On wall roads in the joint zone, sample every 0.10 mm along the G1 roads and match each sample to the nearest PJ wall road within 0.050.
- |Δ(E/mm)| ≤ 0.0004, which is 2 % of 0.0197 for a 0.42 × 0.12 bead.
- This replaces "0.002 per matched road", because G1 roads split at the seams.

**Report.** The 3 worst points before and after, each with its zone and tool.

**Controls (must fail):**
- Shift one PJ unit by 0.06.
- +3 % flow on one PJ unit's joint walls (0.00059).
- Any mask inside the joint zone.

**Fallback.** If the merged Hausdorff is > 0.050 inside the joint zone, PJ-A15 does not prove G1's joint: DISPUTE, with the locations.

## Amendment 3: DISPUTE-3, DISPUTE-4, DISPUTE-5 (builder 18:5x–19:1x; ruled 2026-12-31 19:2x EET, successor lead)

Every gate threshold and the A2.2 void rule (enclosed, inscribed ≤ 0.10) are unchanged. Two reader datums are fixed
(A3.4 stock catch, A3.6 bearing exclusion), each with a control that must fail. Caps unchanged.

### Evidence I re-measured (light readers in `build/gear/diag3/`, n13 venv, G1 of the named layouts)

| # | Item | Value | Source |
|---|---|---|---|
| E1 | Strap, box 1.22 (B122), z 1.76 | half 1.231 W / 1.230 B; end voids at \|u\| 0.678–0.819, insc 0.062; b_net 1.269 W / 1.272 B; 1.88–2.36 no voids | `strap_rows.py lay_e0.12rB122` |
| E2 | **New W void caused by the 1.22 hull** | WR z 2.48: two enclosed voids u ±0.712…±1.096, v ±0.224, area 0.172 each, XY insc **0.384**; absent with box 0.90 (piece 1.144) | `eye_voids.py lay_e0.12rB122 WR` vs `lay_e0.12r` |
| E3 | W crown void | z 4.52, u −1.526…−0.992, v ±0.224, area 0.239, XY insc 0.448; in every variant | `eye_voids.py` |
| E4 | Bore-split piece length L (u) vs core void, slab 1.274 (v) | good ≤ 1.181 (1.114, 1.136, 1.143, 1.144, 1.181: void ≤ 0.065); **bad 1.216, 1.252, 1.319, 1.365** (insc 0.38–0.45); untested 1.37–1.61; good ≥ 1.615 (1.615, 1.638, 1.678, 1.694, 1.733, 1.834: void ≤ 0.065) | CAD chords × deposit, 7 variants |
| E5 | W neck radius sweep, −u piece at planes 4.34/4.46/4.58 | r 1.00: 1.114/1.365/1.733; r 1.10: 1.173/**1.419**/1.782; r 0.60: 0.852/1.127/**1.518** | CAD |
| E6 | Pin centre sweep 3.45…3.55 (neck r 1.0) | at 3.55: W 4.52 piece 1.253 (bad band), **B 4.64 piece 1.343 (bad band; B passes today)** | CAD |
| E7 | Process at z 4.52 | Arachne, 3 walls, sparse 15 % gyroid, `minimum_sparse_infill_area` 15; the void course has **no infill road**, only Outer wall | `lay_e0.12rB122/G1/process.json`, deposit |
| E8 | Nose yoke first course | N z 2.24: island u ±0.332, v ±1.197, area 1.562; z 2.12 has nothing at \|v\| < 1.49 (tyres start at 1.49) → 2.04 of air to the bed | G1 `lay_e0.12r`, unit N |
| E9 | Yoke CAD | yoke = r 1.05 circle about the axle (print Z 3.175) → bottom Z 2.125; axle r 0.60 bottom 2.575; yoke \|Y\| ≤ 1.20, tyre inner face 1.4875 | `upright_a380.py::nose_unit` |

Mechanism (E1–E4): across the 1.274 slab Arachne lays an outer loop (v ±0.43, w 0.41) plus a centre bead. A bore-split
piece that is near-square (L 1.2–1.4 × 1.274) loses the centre bead, which leaves a core void of insc ≈ 0.4. The strap
end voids sit 0.41–0.55 inside the section end, so they fall outside the 1.30 block once the section half is ≥ 1.20.

### A3.1 DISPUTE-3 (a), strap: AMEND (strap foot, not a wider eye hull)

The builder's eye box u 1.22 cures G-STRAP (E1), but it is **rejected as written**. The wider hull lengthens the W side
pieces above the bore bottom into the bad band (z 2.48: 1.144 → 1.216), which creates a new W G-EYE failure (E2, insc
0.384).

**Change.** `upright_a380.py::leg2d`. Keep `eye = hull(circle(od/2), box(±0.90, 1.66, ZP))`, and union a plain strap
foot `box(−STRAP_FOOT_U, BEAM_Z[0], +STRAP_FOOT_U, Z_FOOT)`:
- `STRAP_FOOT_U = 1.22`.
- `Z_FOOT` is computed per kind as the lowest z at which the 0.90 hull's half-width reaches 1.22. At e0.12 that is
  W 2.110 and B 2.150, so the foot corner lies on the hull line with no step.
- Effect: the strap planes 1.70/1.82/1.94/2.06 get half 1.22–1.23. Planes ≥ 2.18 keep today's profile (half ≥ 1.22 by
  construction), so W 2.48 stays at 1.144.
- Retire the `--eye-box-u` argument to a control-only flag. Keep e0.12 and the A2.3 rim compensation. Report Z_FOOT in
  `build.json`.

**Gates (unchanged).** G-STRAP (6 contiguous, b_net ≥ 1.16, σ < 15, void ≤ 0.10), G-EYE, G-SWING and G-STOP-AIR on all
4 mains, G1 and PJ-A15.

**Controls (must fail).**
- `--ctl box122`: the B122 hull must fail G-EYE on W at z 2.48 (insc ≥ 0.30).
- `--ctl nofoot`: the e0.12r strap must fail G-STRAP (3 contiguous).
- All A2.2 controls.

**Fallbacks.**
1. `STRAP_FOOT_U` 1.28.
2. `STRAP_FOOT_U` 1.34. Stop if any foot face comes within 0.25 of the slot ends (|u| 2.40) or the stock pull face.
3. DISPUTE with the per-course table.

**Visible.** None. The foot is inside the slot between the cheeks, below the beam top. Mass +0.001 g.

### A3.2 DISPUTE-3 (b), W crown: REJECT both proposals; rule a hidden local narrowing

- **Neck r 1.10: REJECT.** Its 4.46 piece is 1.419, 0.054 above the failing 1.365, and its 4.34 piece is 1.173, at
  the 1.181 edge (E5). Any neck radius only moves which course lands in the band: at r 0.60 the 4.58 piece is 1.518,
  untested. It also changes the visible neck flank by 0.06–0.21.
- **W-eye modifier (wall_loops 4, infill 100 %): REJECT.** The void course has no infill region (E7), so neither
  parameter acts. It also adds a per-object process split that G1 and PJ would have to mirror.
- **Pin centre 3.55 (DISPUTE-4 alternative): REJECT for the crown.** It moves B's 4.64 piece into the bad band (1.343;
  E6).

**Change (W hands only).** `upright_a380.py::main_unit`, the leg core for kind W: subtract the two v-slabs
`0.45 < |v| ≤ EYE_V + 0.01` over the (u, z) box u [−3.00, −0.25] × z [4.40, 4.64]. This affects exactly the −u bore-split
pieces at planes 4.46 and 4.58.
- They become 0.90 wide: two beads of 0.45, so no centre bead is needed and the core is closed whatever L is.
- The +u pieces (good) and every course outside 4.40–4.64 are unchanged.
- The cheeks end at 4.30, so no thrust face is touched. The u-z profile is unchanged, so lands, sweeps and G-SWING are
  unchanged (removal only adds air). The ring stays closed (G-RETAIN).
- Name `W_CROWN_V = 0.45` and `W_CROWN_Z = (4.40, 4.64)`; the z band must stay on course boundaries.
- The G-EYE wall reader (`eye_net`, rays at v 0, ±0.30, ±0.58) must register to the CAD breadth. At |v| 0.58 inside the
  band it reads the remaining CAD material, not 0. Use the CAD section at each v, as A2.5 registers to the corrected
  skin. Thresholds unchanged.

**Gate.** G-EYE (net wall ≥ 0.45, enclosed void insc ≤ 0.10, closed ring) on WR/WL, G1 and PJ-A15. Also a ledge check:
the 4.76 course over the narrowed band has 0 unanchored runs under the A3.5 rule.

**Controls (must fail).**
- e0.12r without the narrowing: W void 0.119.
- The narrowing with `W_CROWN_V` 0.64 (a no-op): the same void.
- A planted enclosed 0.12 slot in the narrowed band (void rule).

**Ladder** (one candidate at a time: build, G1 slice, light `eye_voids` and `eye_wall_light` on WR/WL, then the full
deposited set on the winner).
1. `W_CROWN_V` 0.45.
2. `W_CROWN_V` 0.42 (two 0.42 outer beads).
3. **Stop.** DISPUTE with the L, breadth and void table per course. No neck, OD, pin or process trial without a ruling.

**Visible.** In side view, 0.000: the profile is identical. The recess is 0.19 per side, 0.24 tall, on the forward-lower
crown only. From the front it sits behind the over-travel land's full-width block (u ≤ −1.20) and in the 0.15–0.25 sweep
gap. From the rear it is behind the +u half of the eye. At 1:200 it is 4 cm real, in shadow. The feature rule holds
(0.90 ≥ 0.45).

### A3.3 DISPUTE-4 (1), pin sliver z 2.84: geometry; a flat on the pin bottom

The sliver is a real F8 failure: one Outer-wall road with a 0.13 foot.
- **Pin centre 3.55: REJECTED** (E6, and it needs a leg re-solve).
- **Change.** `upright_a380.py::main_unit`: `pin = cyl_v(0, ZP, pin_r, −PIN_V, PIN_V).trim_by_plane((0, 0, 1), PIN_FLAT_Z)`
  with `PIN_FLAT_Z = 2.82`.
  - That is a 0.06 sagitta, a 0.58 flat and −1.4 % section area, on the pin's underside inside the bore. It is invisible.
  - The 2.78 plane then holds no pin, so the 2.84 course is empty.
  - The A2.4 first pin course stays at 2.96 (chord 0.866) and already passes (n 2, foot ≥ 2.27).
  - The flat rotates with the truck inside a 0.34–0.38 radial gap, so it only adds air.
- **Gate.** G-PIN (A2.4) with no deposited truck road in the slot gap on the 2.84 course.
- **Control.** The unflatted pin (e0.12r) must fail: the 2.84 road has a 0.13 foot.
- **Fallback.** `PIN_FLAT_Z` 2.84 (sagitta 0.08, −2.1 %). Then DISPUTE.

### A3.4 DISPUTE-4 (2), first strap/beam course over the stock: the stock is the designed backing (datum fix)

F1 designs a 0.24 separation, so "backed" for the course on BEAM_Z means caught by the deposited stock at that
separation. This is the support-top-gap case, and F9's bed-catch physics applies: the sag is bounded by the catch, and
0.24 lies between F9's accepted 0.20 and 0.32. Anchoring cannot apply, because the whole course is over the catch.

**Reader (`gear_a2`, new `stock_catch()`).** The course topped at 1.76 only, for the main units. Every unbacked sample of
that course must lie within 0.25 xy (the F9 backing distance) of a deposited **stock** road on the stock's top course
(top 1.40). The catch gap must be (course bottom − stock top) ≤ 0.245.

**Gate.**
- 100 % of the course's unbacked samples are caught. Any sample that is not caught goes to the ordinary A3.5 rule.
- G-STOCK is unchanged (air 0.234–0.239; pull ≥ 0.170).

**Controls (must fail).**
- The stock shortened 1.00 at the beam's aft end: the uncaught samples fail.
- STOCK_TOP 1.30, a three-course gap 0.36: the catch-gap check fails.
- F1's "backing only two courses old" control stays on the pin courses.

**Disclosed.** Up to 0.24 of roughness on the beam and strap underside. It faces the ground and is hidden on the stand.
**Physical:** NOT PASS until the PJ-A15 print shows the stock pulled cleanly.

### A3.5 DISPUTE-4 scope: the unit-wide AND is replaced by two rules

1. **F1 first-course set (G-PIN report).** This covers:
   - the pin courses (A2.4, now 2.96–3.44);
   - the stock-caught course 1.76 (A3.4);
   - the first axle courses;
   - the first nose-yoke course.

   Every unbacked run there is either caught (1.76 only), or anchored at both ends with a foot ≥ 0.40 biting ≥ 0.030 on
   the immediately prior course and a free span ≤ 12.60 (the A2.4 rule, whatever the road label), or an exempt F8
   Bridge.
2. **Unit-wide G-SAG** (the F9 rule; stock interior excluded as sacrificial):
   - (1) 0 islands;
   - (2) every unbacked run reaching > 1.20 is anchored at both ends;
   - (3) free tails reach ≤ 1.20 and are ≤ 2.00 long.

   Report every run reaching > 0.80. This replaces "every unbacked run fails", which flagged 0.06 stubs anchored at both
   ends. It is not a weakening: it adds island detection, which found E8.

**Nose yoke (E8/E9): a real defect, ruled now.** The first yoke course is an island 2.04 above the bed, with 4 floating
courses (2.24–2.60) before the axle joins at 2.72.
- **Change.** `nose_unit()`: `yk = hull(circ(NX, zax, q["axle_r"]), box(NX ± 0.85, zax + 0.25, ytop))`.
  - The yoke bottom becomes the axle bottom (Z 2.575 print), and the flanks are about 31° from vertical.
  - The first course is the axle, from tyre to tyre (span 2.975), with feet ≥ 1.5 in the tyres, which are backed by the
    tyre below.
- **Gate.** Rule 1 and G-SAG on N (0 islands).
- **Control.** The r 1.05 yoke must fail: island at 2.24, area 1.56.
- **Fallback.** Merge the yoke to |Y| 1.49 (into the tyre faces). Then DISPUTE.
- **Visible.** The yoke underside rises 0.45 between the wheels. It is hidden in side views by the Ø6.35 tyres, and from
  the front the axle becomes the lowest part, as on the real NLG.

**Seam-gap closure reader fix: ACCEPTED** (≤ 0.10, chains > 1.0, both ends of the same chain).
- Control: a 0.20 break reads open and the foot fails.
- Second control: a 0.10 gap between two different chains is not closed.

### A3.6 DISPUTE-5, G-SWING B: bearing exclusion by the deposited pin, with a guard; flat first

**Fact.** The 0.219 pair is the pin's bottom against the bore's bottom, at z 2.50–2.75. The deposited pin reaches r 0.805
and z 2.719. That bottom is the 2.84 sliver course, which A3.3 removes. F1 limits G-SWING to non-bearing pairs, and the
pin/bore is the bearing pair.

**Ruling.**
- Exclude from G-SWING the truck's deposited roads inside the CAD pin dilated by **0.12** (the measured excess is
  0.065 in u plus 0.04 in z; 0.12 is one course), only for |v| ≤ 1.04, and only against the leg's eye.
- In that zone the only truck feature by F1 is the pin; the slot is open.
- The bearing pair stays governed by G-EYE radial ≥ 0.20 on the deposit (B 0.280, W 0.323).

**Report** both readings (r + 0.002 and r + 0.12) after A3.3.

**Controls (must fail).**
- A planted 0.30 contact outside r + 0.12 fails G-SWING.
- **A real contact on the bearing pair still fails:** plant a 0.15 bump on the pin underside (r 0.74 → 0.89). G-EYE
  radial must then read < 0.20.
- The A2.4 land-plant control.

**Fallback.** If G-EYE radial on B fails after the flat, B bore +0.04 (F1 fallback 1, OD with it). Then DISPUTE.

### Cost against F13 (unchanged caps)

Measured G1: 2:33:22 / 29.32 g / 55 changes. PJ-A15: 0:50:11 / 4.13 g / 0.

| Change | Mass | Time |
|---|---|---|
| Foot | +0.001 g | — |
| W narrowing | −0.002 g | — |
| Pin flat | −0.000 g | — |
| Yoke | −0.01 g | about −10 s |

There are no new colour changes. Caps G1 ≤ 3:15:00 / 32.00 g / 90 and PJ ≤ 1:00:00 / 6.00 g / 0 hold by > 40 min.

### Build order

1. In one build:
   - A3.1 foot;
   - A3.3 pin flat;
   - A3.2 W_CROWN_V 0.45;
   - A3.5 yoke.

   Then G1 + PJ slice.
2. Light readers: `strap_rows`, `eye_voids`, `eye_wall_light` (WR, WL, BR, BL), the pin 2.84 course, N islands.
3. The full deposited `paths_gear` (one reader at a time; pause if disk < 15 GiB).
4. The controls.
5. A3.2 step 2 only if step 1 fails.

## Amendment 4: DISPUTE-6 (builder 19:57; ruled 2026-12-31 20:2x EET)

The mains pass every gate on G1 and PJ-A15 (`gear/run5/lay_a3/paths-gear.log`). This amendment rules the three
remaining blockers.
- Thresholds are unchanged: G-SAG 1.20 / 2.00, Rule 1 foot ≥ 0.40, G-IDENT H ≤ 0.050, flow 0.0004.
- What changes is the datum each gate reads, each change tied to the gate's intent and with controls that must fail.
- No new geometry. The A3 candidate stands. Caps unchanged (G1 2:33:00 / 29.31 g / 55; PJ 0:49:54 / 4.13 g / 0).

### Spot-checks (`gear/run5/n_d6.log`, `ident_ext.log`, `core_probe.log`)

| Item | Measured |
|---|---|
| PJ N z 0.20 | 10 Outer-wall roads, w 0.491, area 2.014, one bare hole 0.393 mm² at u ±0.29 × v 2.267–2.981. WR z 0.20 has 14 roads and no hole. |
| PJ N z 0.32 | The patch holes close to 0.028–0.054 mm²; z 0.44 holes ≤ 0.004 |
| PJ N z 2.72 | Axle bead: chain 30679–30695, Outer wall, w 0.600, L 3.026, v −1.500 → +1.526. The +v tyre loop 30713 starts at (0, 1.526), after the bead. |
| Slider core void, WR | z 6.56: G1 void insc 0.607 with 10 Outer-wall roads and no Inner wall; PJ has 5 Inner-wall roads and no void. z 6.68: both slices void 0.609–0.610. CAD alloy section 1.40–1.46 (the Ø1.50 slider at us −2.10). |
| Outside-zone residue after seam fill | WR 0.101 (G1) / 0.099 (PJ), BL 0.098 / 0.098, at the outer wheel face on courses 3.08 and 4.04 only. N 0.054 / 0.053 at z 2.72 (v 3.49, the dish floor). |

**Cause of the residue: the hub's tangent sliver courses.**
- Main hub: CAD Ø1.108 (A2.3), bottom Z 2.946, top 4.054. At the slice planes 3.02 and 3.98 the chord is 0.553.
- Nose hub: Ø1.098, bottom Z 2.626. At the slice plane 2.66 the chord is 0.38.
- These are the same CAD-tangent slivers as the pin sliver (A3.3), sitting on the dish floor, 0.9 from any colour edge.

### A4.1 (A) N G-SAG z 0.32 tyre-patch dabs: AMEND the reader (enclosed-hole catch). Geometry and process options rejected.

- **(b) geometry rejected.** A wider nose tyre is +0.25 in front view. A deeper flat lowers the nose and re-opens
  F2/G-STAND-SET.
- **(c) process rejected.** A per-object gap-fill split would make G1 and PJ processes differ, which A1 forbids.
- **Why the reader change is justified.** The F9 island rule exists against a chain that can be dragged. These dabs are:
  - 0.205 long, which is 10 % of F9's own free-tail allowance (2.00);
  - their unbacked part lies over a 0.393 mm² hole that a backed course-1 loop encloses, so the bed bounds the fall
    (0.20) and the loop bounds lateral drag (≤ 0.72);
  - they are fused in-course to the patch's backed roads.

**Rule (`gear_a2` G-SAG, z 0.32 only).** A chain counts as a hole-caught dab, reported as INFO and not as an island,
only if **all** of these hold:
1. Length ≤ 0.30.
2. Every unbacked sample lies over an enclosed course-1 hole of the same contact patch, with hole area ≤ 0.50 mm² and a
   closed course-1 loop around it.
3. The dab is within 0.50 (centre to centre) of a backed road on the same course.

Every other chain keeps F9 (1)–(3). Report each dab with its length, hole area and backed fraction.

**Controls (must fail).**
- The same dab planted at z 0.56 (not eligible).
- A 2.0 road planted in the hole at z 0.32 (length).
- A 0.20 dab planted at z 0.32, 1.0 outside any patch (not over an enclosed hole).
- F9's existing three controls.

**Fallback.** If any dab is longer than 0.30 or a hole is larger than 0.50 mm²: DISPUTE. No tyre, flat or process change
without a ruling.

**Visible.** None; it is the tyre contact face.

### A4.2 (B) PJ N Rule 1, axle feet 0.28: G1 binds Rule 1 for the nose; PJ N is held to G-SAG. Builder's hub boss rejected.

- **Hub boss rejected.** A boss concentric with the axle is present on both the 2.60 and the 2.72 course. In one-tool PJ
  the bead ends at the merged region's perimeter, so the perimeter moves inboard with the boss. The foot stays the 0.25
  backing distance plus bite (≈ 0.28) at any boss size, so the predicted 0.43 cannot occur.
- **Why the reader cannot be fixed.** Any geometry that raises the PJ foot needs a non-concentric ledge under the axle,
  present at 2.60 and absent at 2.72. That would be a toy-like nub between the wheels, and I do not rule it.
- **Scope ruling.**
  - F1's first-course rule exists so that the **delivered** part prints. The delivered nose is G1, and there Rule 1
    passes: the alloy chain is 8.374 long with feet 2.964.
  - The nose has no joint-zone points, so PJ-A15 proves nothing about it that G1 does not, and one-tool slicing cannot
    reproduce G1's alloy chain topology. The C5 seam voids show the same.
  - So Rule 1 for **N** binds on G1. On PJ, N is held to G-SAG (F9 (2)): a run reaching > 1.20 must be anchored by backed
    samples at both ends. The PJ bead has backed ends of 0.28 at both ends and is fused in-course to both tyre loops:
    PASS.
  - For the mains, Rule 1 still binds on both G1 and PJ, because they carry the joint.

**Controls (must fail).**
- G1 N: clip the alloy chain at both tyre perimeters (feet → 0.28); Rule 1 fails.
- PJ N: remove the prior-course backing under the bead's +v end; G-SAG (2) fails (one-end run reaching 3.0).
- The A3.5 yoke-1.05 control (island).

**Disclosed.** The PJ nose axle underside may sag ≤ 0.20 between the wheels. PJ is a proof plate, not shown.

**Fallback.** If the PJ bead loses a backed end: DISPUTE. Do not drop N from PJ; A1 fixes its content.

### A4.3 (C) G-IDENT: keep the intent (PJ proves G1's joint); fix four datums; nothing is waived inside the joint zone

**C1 knife-edge → compare voids as a continuous metric, not through a threshold step.**
1. Outline H. In both slices, before the 0.05 closing, fill every enclosed air piece that does not touch CAD designed air
   dilated by 0.10. Designed air is the bore/pin gap, axial gaps, slot, stock separation and land sweep clearances, all
   ≥ 0.234 deposited. Designed air is never filled, so every designed gap survives with ≥ 0.13 margin.
2. New **void match** in the joint zone. Every enclosed piece with insc ≥ 0.05 that lies within 0.30 of designed air, a
   bearing face, a stop face or the strap block must match a piece in the other slice:
   - centroid ≤ 0.15 apart, same course ± 1;
   - |Δinsc| ≤ 0.05.

   Unmatched pieces are allowed only with insc ≤ 0.10, the A2.2 void scale. The A2.2 void rule still applies on each slice.
   Today: WR 2.96 0.082 / 0.108, BL 2.60 0.109 / 0.082, BL 2.96 0.070 / 0.100, BL 7.04 0.100 / 0.099, so Δ ≤ 0.03.

**C2 WR slider core void z 6.56 (G1 only) → a deep-void wall rule, not an identity item.**
- A void deeper than 0.30 from every designed air, bearing or stop surface cannot change a clearance or contact of the
  joint, so it is not part of PJ's proof.
- Instead, on **both** slices, the deposited wall from such a void to every surface must be ≥ 0.40, with insc and course
  reported. WR z 6.56 / 6.68: the void sits 0.44 inside a 1.40–1.46 section → INFO.
- Disclosed: G1 has the slider core void on 2 courses and PJ on 1. It is hidden, and the stop-face air is 0.234 on both
  (G-STOP-AIR).

**C3 W mask 0.0137 → the zone boundary.**
- The mask is the 0.25 dilation of the stub-axle/tyre seam at |v| 2.05, reaching |v| 1.80. The cheek outer face is at
  1.82 (F1 "air to tyre 0.23").
- Set the joint zone to **|v| ≤ 1.60**: the pin roots end at 1.55, plus 0.05. The cheek band 1.60–1.82 moves to the
  outside zone with the normal mask.
- The JZ mask must still be 0, now by geometry. The A2.5 control "any mask inside the joint zone" stays and must fail.

**C4 flow → a statistic that the +3 % control still fails.** Over joint-zone wall samples matched within 0.050:
- p99 |ΔE/mm| ≤ 0.0004;
- mean E/mm ratio PJ/G1 within 1.000 ± 0.010;
- no matched G1 wall road ≥ 0.30 long with a mean |ΔE/mm| > 0.0004.

Report the max with its location. Roads < 0.30 at the cheek corners, where Arachne widths differ (0.399/0.473), are
INFO. Today the p99 is 0.00008 W / 0.00004 B and the ratio 0.9999 / 1.0000.

**C5 outside the zone → compare like with like.**
- Outside the joint zone, fill G1 enclosed voids whose boundary touches the CAD colour interface dilated by 0.25. A
  one-tool slice cannot have a tool seam. Report each one's insc; the largest are N 0.580 and W/B 0.305.
- Mask within 0.25 of the hub boss edge on that hub's tangent sliver courses only (CAD chord at the plane < 0.60): main
  3.08 / 4.04, nose 2.72 and its top twin.
- H ≤ 0.050 otherwise, unchanged.

**Controls (must fail; run after the reader change, both slices).**
- A2.5: shift one PJ unit 0.06; +3 % flow on one PJ unit's joint walls (p99 0.00059 and ratio 1.03); any mask inside
  |v| ≤ 1.60.
- New: a 0.20 enclosed void planted in PJ only, 0.10 from the bore (void match).
- New: a deep void planted with a 0.30 wall (wall rule).
- New: +10 % flow on the eye ring roads only (road rule).
- New: a 0.12 outer-surface bump planted on a PJ wheel face outside the masks (outside H).

**Fallbacks and stop rule.**
1. If the joint-zone H or the void match still fails, list the points. A real G1/PJ difference at a bearing, stop or
   strap surface is a failure of the proof: DISPUTE with the locations, as A2.5 says.
2. If the outside H fails anywhere other than the two masked classes, explain the cause before any further mask.
3. No further reader change for G-IDENT after this ruling. A third datum failure means PJ-A15 does not prove G1, and the
   owner decides between a physical G1 proof and a new PJ composition.

### Build and read order

1. The reader changes only (A4.1, A4.2 scope, A4.3) in `gear_a2` / `paths_gear`, with the new controls in
   `controls_gear.py`.
2. A full `paths_gear` re-read of `lay_a3`; no re-slice is needed.
3. The controls, one reader at a time.
4. Then M2/F14 presentation.

## Amendment 5: DISPUTE-7, final G-IDENT disposition (builder 20:41; ruled 2026-12-31 21:0x EET)

### Spot-checks

Sources:
- `gear/run5/lay_a3/paths-gear.log`, lines 4–107;
- my own runs of `gear/diag4/ident_loc.py` on `run_a3` / `lay_a3`.

| Item | Measured |
|---|---|
| WR z 3.56, C4 road | G1 #51811 (2.506, −1.226)→(2.150, −1.250): L 0.357, w 0.412, E/mm 0.01928. PJ #50894 (2.518, −1.231)→(2.150, −1.250): L 0.368, w 0.432, E/mm 0.02024 (+5.0 %). In JZ; designed air 0.198 from the road centre; colour interface 0.906. Outline in r 0.50: sym diff 0.0021 mm², 0 boundary points > 0.03. Inner edge −1.032 (G1) / −1.024 (PJ), a difference of 0.008. |
| BL z 3.32, JZ H | Slot-end corner, **on** the designed-air boundary (distance 0.0); colour interface 1.49. G1 has 5 boundary points > 0.03 (max 0.054 at (−2.350, −0.980)); PJ has 11 (max 0.055 at (−2.383, −1.024)). Sym diff 0.0061 mm²; the G1 corner holds 0.0045 mm² more material. |
| BR/BL z 4.04, outside H | 0.054 at G1 (−1.744, −1.902) / PJ (−1.690, −1.923), from log lines 44 and 58. Not re-run by me. |
| Joint function, G1 vs PJ | See below; the maximum difference is 0.002. |

Joint-function readings, G1 / PJ:

| Gate | WR | BR | BL |
|---|---|---|---|
| G-EYE radial | 0.267 / 0.267 | 0.239 / 0.239 | 0.239 / 0.239 |
| G-EYE axial | 0.282 / 0.281 | 0.249 / 0.248 | 0.249 / 0.248 |
| G-SWING | 0.384 / 0.382 | 0.383 / 0.383 | 0.383 / 0.383 |
| G-STOP-AIR | 0.235 / 0.234 | 0.235 / 0.235 | 0.234 / 0.234 |

### A5.1 Classification: a real deposit difference, not a datum error. G-IDENT FAIL is final for `lay_a3`.

No existing A4.3 clause covers any of the three residuals:
- **C4 INFO** covers roads < 0.30. These are 0.355–0.357 (PJ 0.368), and they form the cheek axial face of the slot, a
  designed-air face. A4.3 fallback 1 therefore applies to them.
- **C5 masks** cover the colour interface + 0.25 and the hub boss edge + 0.25. The stub root is 0.588 from the interface,
  and its boss edge is at |v| 5.15.
- **The BL point** lies inside the joint zone, where nothing is masked.

All three are Arachne transition placements that follow from region topology: 3-tool regions in G1, a 1-tool union in PJ.
That is exactly the difference G-IDENT exists to detect.

**Ruling.**
- G-IDENT is FAIL on WR, WL, BR and BL, by A4.3 stop rule 3.
- No reader change, no mask, no threshold change.
- The ≤ 0.002 functional agreement is recorded as INFO only. It is **not** used to pass G-IDENT.

### A5.2 Answer: PJ-A15 does not prove G1's joint (A2.5 fallback; A4.3 stop rule 3)

My default, which binds unless the owner overrides:

- **(a) Physical proof on G1 itself: ADOPTED.**
  - G1 is the delivered part, so its own gates are direct evidence and nothing has to transfer.
  - No geometry, process or reader change.
  - The G-IDENT threshold is not relaxed. The plate whose claim it tested is withdrawn, so no acceptance item rests on it.
- **(b) New PJ composition: REJECTED as dominated; kept as the owner's alternative.**
  - The candidate is G1's 3-tool G-code with white in slots 1–3. It is identical by construction, but it costs what G1
    costs: 2:33:00, 55 changes and about 29 g including purge.
  - It breaks the A1 PJ limit (1:00:00, 0 changes, no tower).
  - It proves nothing that printing G1 does not.
- **(c) Geometry: REJECTED.** Mirror-identical CAD gives different residuals, so the residuals are not set by local
  geometry:
  - the BL stub strip gives sym diff 0.0000 on +v but 0.054 on −v;
  - the slot corner gives H 0.024 on BR but 0.055 on BL;
  - the WR road split is 3 roads (G1) against 4 (PJ).

  This would be a third trial on the same failure class. Per my DISPUTE rule I change the approach, not the threshold.

### A5.3 Consequences for A1, A7, A12 and A13

**A1 (F1 joint).**
- A1 now binds on **G1 only**. All F1 gates pass on G1 for all five units (`lay_a3/paths-gear.log`).
- The PJ-A15 F1 lines are archived as INFO.
- The physical F1/F4 items are checked on the printed **G1** units: stock out with the strap intact, free swing, and 10
  untapped returns per play end per hand. They stay NOT PASS until the owner prints.
- A3.5 and A4.2 Rule 1 bind on G1 for all units; the PJ parts of those rulings lapse.

**A7 (F7 colours, wheels, plates).**
- G-IDENT and the PJ-A15 budget leave the acceptance line.
- REPORT.md and REVIEW.md state verbatim: "G-IDENT FAIL (lay_a3): WR/WL flow 0.00096 on a 0.357 cheek-face road; BL JZ H
  0.055 at the slot corner; BR/BL outside H 0.054 at the stub root. PJ-A15 withdrawn; G1 is the physical proof."
- G-COLOUR drops "PJ-A15 uses one tool".
- G-PJ-SOURCE becomes **G-SOURCE**: the SHA-256 of each G1 3MF object must equal the published `stl/` file.
- A7 controls (must fail): mono-white, wrong-tool hub, flush Ø3.25 rim, dishless wheel, and **an STL shifted 0.049 in G1**
  (G-SOURCE).

**A12 / F13 (cost).**
- The PJ allotment is removed. The N15 maximum becomes 54:34:31 / 680.37 g / 708 (was 55:34:31 / 686.37 g / 708).
- G1's per-plate limit stays 3:15:00 / 32.00 g / 90. The owner caps are unchanged, and the headroom grows by
  1:00:00 / 6.00 g.
- The measured kit is the A3 kit minus 0:49:54 / 4.13 g / 0 changes.

**A13 (packed delivery).**
- 6 G-code members (7 only if G1 is split).
- New controls (must fail): a PJ-A15 member included (inventory); G1 omitted.
- The object-injected, wrong-SHA and flipped-byte controls stay.

**README print order.** Print G1 first, before P1A, P1F, P2, P3 and STAND. G1 is now the joint proof, and at 2:33:00 it
is the cheapest gear check.

**Controls queue.**
- Retire: C-IDENT-*, since G-IDENT is no longer an acceptance gate (saves reader time), and the PJ-N G-SAG control.
- Run on G1: C-DAB-* (A4.1), the A4.2 G1 N Rule-1 clip control, the A3.5 yoke control, A13 inventory and G-SOURCE.

**Archive.** The PJ-A15 G-code (sha 69053a4a…) stays in `gear/run5/lay_a3` as the named alternative "PJ-A15 white
rehearsal (not a proof)". It is not packed.

### Cost and loss

- **Visible:** none; the geometry is unchanged.
- **Lost:** a 0:49:54 / 4.13 g pre-check.
- **Risk:** if the G1 joint fails physically, the cost is one G1 reprint: 2:33:00 / 29.31 g / 55 changes. Measured G1
  margins:

  | Gate | G1 | Limit |
  |---|---|---|
  | Swing | 0.383 | 0.25 |
  | Eye radial | 0.239 | 0.20 |
  | Eye axial | 0.249 | 0.20 |
  | Stop air | 0.234 | 0.20 |
  | Eye net | 0.504 | 0.45 |

### Fallbacks and stop rule

1. **The G1 joint fails physically** (the stock will not release, the truck binds, or a return fails). Record the unit,
   the hand and a photo, then DISPUTE. No reprint and no geometry change without a ruling.
2. **The owner overrides to (b).** That is a cap change, ruled then: PJ-3W at ≤ 3:15:00 / 32.00 g / 90 with a tower. G-IDENT
   reruns with the A4.3 reader unchanged.
3. **No further G-IDENT work** on this candidate.

### Order

1. Docs, pack and README per A5.3. No geometry change and no re-slice.
2. The controls queue, one reader at a time.
3. M2/F14 presentation.
4. Validation.

## Amendment 6: DISPUTE-8, G-DRIFT (F11.3) on P1F (builder 22:03; ruled 2026-12-31 22:3x EET)

### Spot-checks

Sources:
- `kit/paths-a380-drift-A5.log`, lines 30–41;
- my own numpy read of `kit/drift-A5-fails.json` (741 rows) and `kit/drift-A5-fails-support.npy` (265,564 × 7).

| Item | N15 | N12 side |
|---|---|---|
| Permanent roads failing | 393: 353 on H, 40 dE-only | 348: 302 / 46 |
| Failing roles | FVS 184, Sparse 154, Bridge 52, Internal solid 3 | FVS 71, Sparse 212, Bridge 52, Internal solid 13 |
| H of the failing roads, p50 / p90 / p99 / max | 0.184 / 0.432 / 0.676 / 0.730 | 0.256 / 0.547 / 0.664 / 0.765 |
| Bridges | 52: L 0.13–5.90 (median 0.42), H ≤ 0.216, X 16.4–25.3, Z 18.38–19.94, 0.09–5.08 from the box | 52: L 0.09–5.84, H ≤ 0.215, same place |
| dE-only roads | \|dE\| ≤ 0.0181 on L 1.0–153.8; \|dE\|/L ≤ 0.00648 | ≤ 0.0181 on L 0.7–153.5; ≤ 0.00694 |
| Failing roads > 7.1 from a mask | 60: 35 FVS (dE only), 25 Sparse (H) | 71: 42 / 29 |
| Skin roles (Outer, Inner and Overhang wall, Top and Bottom surface, Gap infill, Brim) | **0 of 826,018 fail, max H 0.0404** | — |
| Support roads > 0.050 | 132,972; interface 3,169, of which 668 have H > 0.5 and 14 have H > 1 | 132,592; 2,908, of which 656 > 0.5 and 36 > 1 |
| Support distribution | The H histogram and the 20 mm X-bin counts are near-equal on both sides (e.g. X 120–140: 23,261 / 23,528) | |
| Support flow | \|dE\| max 0.00014 | |
| Structure | Raft 0 / 0; tower courses 317 / 317; 376 course heights equal | |
| G-LOCAL-N | 0 triangles removed or added outside the nose box | |
| C-DRIFT-T0.10 | Fails as required: skin roles go from 0 to 709,619 of 825,902 failing (max 0.1226) | |
| S-DRIFT-SELF | Pending | |

What the evidence shows:
- **Bridges were re-phased, not created:** the count is the same (52 / 52), the span range is the same and the shift is
  ≤ 0.216.
- **The dE-only rows look like a reference tie:** the value is the same in both directions. A real per-mm change of
  0.0065, about 30 % of a 0.12-course E/mm, with an equal process is implausible.
- The builder's 21:37 "≤ 0.030" was a 40-course sample, has been retracted, and is not used.

### A6.1 The reader change stands (datum fix, thresholds unchanged)

- Endpoint matching counted a re-split road as a changed road. 5,438 Outer-wall and 3,412 Inner-wall "unmatched" roads lie
  within 0.0404 / 0.0303 of N12 under point sampling.
- The point-sampled two-way Hausdorff (every ≤ 0.05, ends included, same course) measures the deposit, which is what
  F11.3 limits. The limits stay ≤ 0.050 and ≤ 0.002.
- **dE is read per sample, not per road.** Sample each road every 0.10 and match each sample to the nearest same-course
  road of the same role class within 0.050. Read |ΔE/mm| on the matched samples, then sum it over each road's matched
  length: ≤ 0.002 per road, as in F11.3. This removes the crossing-road tie, which is the likely cause of the 40 dE-only
  rows.

**Controls.**
- Must fail:
  - C-DRIFT-T0.10 (done, fails);
  - **C-SKIN-0.06**: one Outer-wall road outside the masks moved 0.06 (H);
  - **C-DE-3**: +3 % E/mm on one 14.2 FVS road at (244.27, −7.81, 50.78), giving dE 0.012 against 0.002.
- Must read 0: **S-DRIFT-SELF** (N12 against itself).
- Must pass: **C-SPLIT**, every N15 Outer-wall road split at its midpoint (H unchanged). This shows the reader is
  split-invariant.

### A6.2 Support roads: judged by function (G-SUP), not by road identity

- **Ruling.** Support roads are removed after printing, so they are not part of the frozen airframe. The F8 wording
  ("permanent-road change") is the binding reading of F11.3.
- **Why identity cannot be the test.** tree(auto) plans its branches over the whole stack, and Studio 02.09.01.70 has no
  freeze. Every re-slice of a changed P1F re-routes it: H up to 2.17 plate-wide, at near-equal statistics on both sides.
- **What matters, and is tested:** the same settings, the same supported overhangs, no new scars on visible faces, and the
  same material.
- The all-roads Hausdorff stays in REPORT.md as INFO: "support 132,972 roads > 0.050, max 2.173".

**G-SUP (P1F, outside the F11.3 masks, against N12; new in `paths_a380` drift):**
1. **Settings.** Every support key in the P1F process is equal to N12:
   - type, threshold angle;
   - top and bottom z distance;
   - interface layers, pattern and spacing;
   - on-build-plate-only;
   - tree branch diameter and angle.

   The diff must be empty.
2. **Coverage.**
   - A model sample is supported when it lies on course k, is not over the model on course k−1, and is within 0.30 (XY)
     of a support-interface road on the top-z-gap course below.
   - Sample model roads every 0.10.
   - Per 20 mm body-X bin, the N15 supported length must be ≥ 0.98 × N12.
   - Every N12-supported contiguous run ≥ 2.0 long must be ≥ 90 % supported in N15.
3. **No new scars.**
   - A support foot is a support road whose course-below at its XY is model.
   - No N15 foot may lie on a model Top-surface or Outer-wall road unless an N12 foot lies within 2.0.
   - Total N15 foot area per X bin must be ≤ 1.05 × N12.
4. **Material.**
   - Total support E within ±2 % of N12.
   - Per X bin within ±10 % or ±0.02 g, whichever is larger.
   - Support |ΔE/mm| on matched samples ≤ 0.0004 (today 0.00014).

**Controls (must fail):**
- delete the interface under one N12-supported run ≥ 2.0 (coverage);
- plant a support foot on a Top-surface road at X 150 (scar);
- +10 % support E in bin X 140–160 (material);
- top z distance 0.20 → 0.24 in a copy of the process (settings).

### A6.3 The 393 permanent roads: no fix; a measured disposition under the split gate

**G-DRIFT binds on permanent roads in two classes.**

**(a) G-DRIFT-SKIN**
- Roles: Outer, Inner and Overhang wall, Top and Bottom surface, Gap infill, Brim.
- Limit: ≤ 0.050 / ≤ 0.002 everywhere outside the masks, with no influence band and no new mask.
- Today: 0 of 826,018 fail, max 0.0404. **PASS.**
- This is the visible airframe and its shell. It is frozen exactly as F11.3 intends.

**(b) G-DRIFT-INT**
- Roles: Sparse infill, Internal solid infill, Floating vertical shell, Bridge.
- The identity read stays and is listed in full in REPORT.md (today 393).
- It is accepted only if all of the following hold:
  1. **Bridges.**
     - Equal bridge count per course.
     - Each N15 bridge has an N12 bridge within 0.25, with span within ±0.10. Today the count is 52 / 52 and the shift
       is ≤ 0.216.
     - Every N15 bridge is anchored at both ends: ≥ 0.40 on backed roads (the F8 rule).
  2. **Density far from the change.** Internal-role E per 20 mm body-X bin within ±1 % of N12, in every bin that lies
     wholly > 7.5 from the nose box and the m-boxes. Nearer bins (X < 38.0 and X 112–135) are reported only.
  3. **Flow.** Matched-sample |ΔE/mm| ≤ 0.0004 on every internal road ≥ 1.0 long, with the A6.1 per-road sum ≤ 0.002.
     The 40 dE-only rows must resolve under this. If they do not, the flow change is real and G-DRIFT-INT FAILs.
  4. **Containment.** Every failing internal road lies inside the inner-wall loop of its course. The role guarantees
     this, and it is checked by a point-in-loop test.

**Disposition, if (a) and (b) pass.**
- **Visible change: none.** Every skin road is within 0.0404 of N12.
- **Print risk: none added.**
  - The re-phased bridges are matched one to one and anchored.
  - The sparse, internal solid and FVS re-plans keep the same process and the same density.
  - 333 of the 393 roads lie within 7.1 of the nose box, where F5 changed the cavity. The other 60 are 25 sparse roads
    (H ≤ 0.495) and 35 dE-only FVS.
- **Cause:** slicer non-locality. G-LOCAL-N is 0 / 0, and the N12 side shows the same classes at 348 roads.
- **Rejected fix:** a geometry or setting change outside the box would break F5 ("anything outside the box needs a
  DISPUTE") and would itself re-route every road. A wider mask is rejected too: the near-box bins are reported, not
  masked.

**Controls (must fail):**
- +2 % sparse flow in bin X 140–160 (density);
- delete the anchor road under one end of the 5.90 bridge (anchoring);
- shift one bridge 0.30 (match);
- move one Sparse road outside its inner-wall loop (containment);
- C-SKIN-0.06 and C-DE-3 from A6.1.

### A6.4 A11 line (replaces the F11.3 drift cell)

The P1A, P2, P3 and STAND members are byte-identical, and P1F must pass:
- **G-DRIFT-SKIN** ≤ 0.050 / 0.002 outside the masks;
- **G-DRIFT-INT** per A6.3 (b);
- **G-SUP** per A6.2;
- raft 0 / 0, towers 317 / 317, gap fill counted.

The all-roads numbers are reported as INFO.

Controls: the F11.3 pair (T0.10, flipped byte), plus every control in A6.1–A6.3.

### Fallbacks and stop rule

1. **Skin fails anywhere outside the masks:** FAIL. DISPUTE with the locations. No mask and no band.
2. **G-DRIFT-INT (1)–(4) fails:** DISPUTE with the road list. No geometry change outside the box (F5) and no process change.
3. **G-SUP fails with equal settings:** DISPUTE with the bins. The support type and settings stay as N12's; a change would
   need a ruling, because it re-routes everything.
4. **No further drift reader change** after this ruling.

### Cost and loss

Readers only: P1F is not re-sliced, the caps are unchanged and no visible detail is lost.

### Order

1. The A6.1 reader (per-sample dE), G-SUP, and the G-DRIFT-SKIN/INT split in the drift reader.
2. One full P1F drift read; pause if disk < 15 GiB.
3. S-DRIFT-SELF and the A6 controls, one reader at a time.
4. Then the A5.3 docs and pack, and validation.

## Amendment 7: DISPUTE-9, G-DRIFT-INT anchoring datum and the closed P1F drift disposition

Ruled 31 Dec 2026 by the successor lead on `build/DISPUTE-9.md`, `build/kit/drift-a6.log` / `drift-a6.json` (reader
`drift_a6.py` sha `cdf96c35…`), `drift-a6-ctl-branchor.log` (fixed control sha `683384be…`) and my own reads of the
packed kit `build/kit/kit-n15.gcode.3mf` plate 1 against the N12 kit plate 1 (`mouth_lib.roads`, same course heights),
plus the N12 fore-body STLs (`n10/air/a2/b15/f139c/fore-body-1..3.stl`; identical to N15 outside the masks, G-LOCAL-N 0 / 0).

**Decisions.**
- The absolute anchoring condition in A6.3 (1) is **unsound** and is replaced by a twin-relative datum (A7.1). This is the
  only reader change, and it is the last one.
- Everything else that fails stays FAIL as written. It is accepted only through the closed list D1–D6 (A7.2), and each
  item has a measured condition.
- There is no enforcer, no setting change and no re-slice.

### A7.0 Spot-checks (mine)

| # | Item | Measurement | Source |
|---|---|---|---|
| S1 | Twins | 41 of the 42 "unanchored" N15 bridges have an N12 twin (same course, midpoint ≤ 0.25, span ±0.10) with **identical feet** (max \|Δfoot\| 0.000). N12 flags exactly those 41. The one without a twin is z 11.00 (23.49, +4.89) L 2.543, feet [6.222, 0.0]. | `drift-a6.json` `banch` / `banch12` |
| S2 | Wall fusion missed | 19 of the 42 (z 0.56–3.68 and z 12.44) have their zero-foot end **0.154–0.247** from an Overhang-wall road printed earlier on the same course. That is fused, but the chain-foot rule ("a chain end is no foot") cannot see a different chain. | kit-n15 plate 1, same-course roads printed before the bridge |
| S3 | Hatch segments | 21 of the 42 are at z 5.36, body X 92.9–99.7, \|Y\| ≤ 0.3: hatch segments 0.014–1.552 long (18 of them ≤ 0.55) across a narrow centreline slot. A ≥ 0.40 foot at both ends cannot apply to a 0.48 segment. | same |
| S4 | D2 bridge | z 11.00 (23.49, +4.89) L 2.543: 76 % of its length is within 0.25 of a z 10.88 model road. Its start is backed over 1.95. Its only unbacked run is a **0.598 free tail** at the end, and that free end is 0.398 from the neighbouring bridge. The same class exists in N12 on the neighbouring bridges: (23.77, +4.49) L 3.491 has a 0.449 free tail and (23.77, −4.47) has 0.302. N15's own neighbours have 0.448 and 0.249. | kit-n15 / N12 z 10.88–11.00, 0.05 sampling |
| S5 | Run slopes | CAD surface slope from horizontal within 1.2 of each run start: run 1 13.0–16.9°; run 2 6.1–13.3°; run 3 5.1–9.9°; run 4 20.0° (one face); run 5 6.6–15.8°. All are at or below the 20° threshold, so they are genuine support zones in both kits. | fore-body STLs, trimesh |
| S6 | Reader reproduced | Runs 1–5 N15 supported fraction, using the reader's datum (gap course z − 0.36, Support interface ≤ 0.30, prior model ≤ 0.25): 0.000 / 0.833 / 0.458 / 0.438 / 0.731. The reader gives 0.000 / 0.807 / 0.440 / 0.439 / 0.757 (sample phase). | kit pair |
| S7 | Runs, local | Longest unbacked-and-unsupported stretch on the run's chain within ±5 mm, N15 vs N12, every stretch anchored at both ends: run 1 **23.30 vs 20.23**; run 2 7.80 vs 10.95; run 3 2.18 vs 2.18; run 4 2.20 vs 5.67; run 5 3.06 vs 3.16. | kit pair |
| S8 | Run 1 cause | The z 2.36 belly loop is 272.5 long. Interface islands: N12 has 9 (15.3 mm), N15 has 7 (14.3 mm, 0.935×). On the Overhang-wall section X 205.0–226.2, N12's tips of 2.2 at (206.2, 10.2) and 0.6 at (212.2, 8.8) are gone in N15. N15 instead has a 2.5 tip at (202.6, 10.9). The longest Overhang-wall-only unsupported stretch there is **23.3** in N15 and 15.2 in N12. | kit pair |
| S9 | Envelope | Unsupported Overhang-wall stretches ≥ 10 mm on courses z 0.30–6.00 with an interface below: N12 has **79** (max **79.4** at z 1.16; max 50.8 within z 1.64–3.08). N15 has 81 (max 79.4). | kit pair |
| S10 | Support flow | A 0.42 × 0.12 road carries 0.0197 mm filament per mm. The 0.002143 maximum is 10.9 %, which is ≤ 0.013 of road height, 5.4 % of the 0.24 top gap. | arithmetic |
| S11 | INT flow | The example FVS pair swaps E: 0.26481 / 0.28195 against 0.28297 / 0.26492. The pair sums are 0.54676 against 0.54789 (−0.21 %). | DISPUTE-9 rows, re-read |

### A7.1 Anchoring datum (replaces the "anchored both ends" bullet of A6.3 (1) only)

**Why this is a datum fix and not a loosening.**
- A drift gate that fails N12 against itself has no discrimination (S-DRIFT-SELF, S1).
- As a physical test, the absolute rule is wrong twice:
  - it misses same-course wall fusion (S2);
  - it demands a 0.40 foot from segments shorter than the foot (S3).
- The design anchoring of the mouth bridges stays where it belongs, in the F8 G-MOUTH gate inside the boxes. That gate is
  unchanged.

**Rule (`scripts/n15/drift_a6.py::analyze`, bridge block; record the new sha).**
- **N15 bridge with an N12 twin** (same course, segment Hausdorff ≤ 0.25, span ±0.10). Both conditions apply:
  - min foot ≥ min(0.40, twin min foot) − 0.03;
  - max foot ≥ min(0.40, twin max foot) − 0.03.
- **N15 bridge without a twin:** the A6 absolute rule, unchanged (both feet ≥ 0.40).

Count and match, density, flow and containment are untouched.

**Expected result:** 41 pass. One fails: z 11.00 (23.49, +4.89), which goes to D2.

### A7.2 Closed disposition list (G-DRIFT-INT and G-SUP)

**How the list works.**
- G-DRIFT-INT and G-SUP keep their A6 text.
- The A11 report reads: "FAIL as written (A6); every failing row dispositioned by A7.2 D1–D6".
- Each failing row must map to exactly one item by course z and body location (±0.25), and must meet that item's
  condition, measured in a light record read (`build/kit/a7-dispo.log` / `.json`).
- A row that maps to no item, or that misses its condition, is **FAIL → DISPUTE**.

| Item | Rows | Condition (measured) | Visible / print risk |
|---|---|---|---|
| **D1** Bridge re-phase near the box | Count and match on z 10.16 (47 / 45), z 11.00 (Y-mirror layout) and z 11.72 (33 / 34); 36 unmatched per side, body X 16.4–25.3 | Every unmatched bridge is on those three courses at body X < 38.0 (the A6.3 near-box zone). Each passes A7.1 or is D2. The longest per course is ≤ N12's longest + 0.25 (today 5.472 vs 5.355, +0.117; 3.925 vs 3.914). | None. Internal; SKIN PASS ≤ 0.0404. Cause: the F5 cavity in the nose box. |
| **D2** z 11.00 (23.49, +4.89) L 2.543 | A7.1 untwinned anchoring | Per F9 (3), at 0.05 sampling against z 10.88 model roads: exactly one unbacked run, a free tail reaching ≤ 1.20 and ≤ 2.00 long, with backed fraction ≥ 0.70. Today: 0.598 tail, 76 % backed (S4). | None. Internal (containment PASS); N12 has 0.449 / 0.302 tails of the same class. |
| **D3** INT flow | 94 N15 roads (17 Bridge at X 0–40, 4 FVS near the box, 71 FVS at z 41.60–42.56) | For each road: the E sum of the internal roads of the same course within a 1.00 XY disc of the road midpoint is within ±2 % of N12's (S11: −0.21 %). Far density bins stay ≤ ±1 % (PASS, ≤ 0.001 %). | None. Neighbour E swaps of ≤ 6.4 % on internal roads; the skin above is identical. |
| **D4** G-SUP (2) bin X 160–180 | 2.30 / 2.43 mm (0.9449) | Valid only while N12's bin is < 5.0 mm and Δ ≤ 0.20 mm (2 samples). One sample is 4.1 % of this bin, so the 2 % rule is below resolution. The plate stays within −0.02 % (1710.14 / 1710.51), and no run in this bin is in the run list. | None. |
| **D5** G-SUP (2) runs | The 5 listed runs (z 2.36 / 3.08 / 3.20 / 3.80 / 3.92 at the body starts in DISPUTE-9), each on the low belly at Z 10.6–12.1 and 5–17° from horizontal | On the run's chain, with the A6 datum (S6): **(i)** every unsupported stretch within ±5 mm is anchored at both ends; **(ii)** the longest is ≤ N12's in the same window + 0.30, **or** ≤ N12's plate envelope of unsupported Overhang-wall stretches on courses within ±0.72 of the run (record the value; 50.8 for run 1); **(iii)** chain supported length ≥ 0.90 × N12. Today runs 2–5 pass (ii) locally. Run 1 passes (ii) by envelope (23.3 ≤ 50.8) and (iii) at 0.935. | Run 1 only: tree tips moved 3.7 aft on one 0.12 course; up to 23.3 of lower-belly overhang wall at body X 205–226, Y 2–10, Z 10.6 has no tip. Seen only from below. N12 prints 79 stretches like it, up to 79.4. Droop is not measured; it is bounded by N12 practice. |
| **D6** G-SUP (4) per-sample flow | 240 support roads, max 0.002143 | Every flagged road is a Support or Support-interface role. Max ≤ 0.0025. Support E within the plate ±2 % (today +0.044 %) and every bin passes. Log role, z and body location for each road. | None. Support is removed; the interface height change is ≤ 0.013 inside the 0.24 gap (S10). |

**Rejected fixes.**
- **A support enforcer or blocker on run 1** (A6 fallback 3 stands). It re-routes the whole tree, the same non-locality
  that produced D4–D6. S9 shows run 1 lies inside N12's own envelope, so the cost buys no measurable margin.
- **A wider mask:** the same reason as in A6.
- **Re-slicing N12 for a noise floor:** optional INFO only. It does not change a verdict.

**Not resolved (INFO).** The cause of the FVS re-plan at z 41.6–42.56, far from any change. The mesh is identical there,
so this is slicer non-locality. It does not affect a verdict.

### Controls

Run them in the full read. A control that finds no site is **BROKEN**, not passed; this is what happened with C-SUP-COV
in the partial control run.

| Control | Planted change | Required |
|---|---|---|
| **S-DRIFT-SELF** | N12 against N12 | Must read 0 on every INT and SUP condition after A7.1 (every bridge is its own twin). |
| **C-BR-ANCHOR** | The fixed construction `683384be…`: (4.176, 3.88) → (0.0, 1.758) against its twin | Must FAIL (0.0 < 0.37). |
| **C-BR-TWIN-MAX** (new) | Delete the z 2.36 prior-course roads under the 12.667 end of the z 2.48 (100.12, 0.63) bridge. Its twin's min foot is 0.0, so this tests the max-foot leg. | Must FAIL (max foot < 0.37). |
| **C-A7-OFFLIST** | The C-SUP-COV deletion at z 0.68 (197.91, −1.5) | Must FAIL as "off-list", even though (ii)'s envelope would admit it. The list is closed by location. |
| **C-D2** | Delete the z 10.88 model roads within 0.25 of the first 1.00 of the D2 bridge | Free tail > 1.20 → D2 must FAIL. |
| **C-D5** | Insert a travel at the midpoint of run 1's 23.3 stretch (two free tails of ≈ 11.6) | (i) must FAIL. |
| **C-D3** | +5 % E on one flagged z 42.56 FVS road, uncompensated | Disc test must FAIL. |
| **Unchanged** | T0.10, the flipped byte, C-SKIN-0.06, C-DE-3, C-INT-DENS, C-INT-OUT, C-SUP-COV, SCAR, MAT, SET, C-BR-SHIFT | As in A6. |

### A11 drift cell (replaces A6.4's G-DRIFT-INT and G-SUP lines)

- **Byte-identical:** P1A, P2, P3 and STAND.
- **G-DRIFT-SKIN:** PASS at ≤ 0.050 / 0.002 with no band.
- **G-DRIFT-INT and G-SUP:** FAIL as written, accepted by the A7.2 closed list with every row mapped. Anchoring uses
  A7.1.
- **Towers and raft:** raft 0 / 0, towers 317 / 317.
- **Controls:** all of the above.

### Fallbacks and stop rule

1. **A D-item misses its condition, or a row is off-list:** that row FAILs. DISPUTE with the row and its numbers. No
   reader change, mask, enforcer or setting change without a ruling.
2. **S-DRIFT-SELF is not 0 after A7.1:** A7.1 is implemented wrongly. Revert to sha `cdf96c35…` and record the 41 twins as
   item D0 ("identical to N12, Δfoot 0.000, S1"). The anchoring row then stays FAIL as written, with D0 on the list.
3. **Stop rule 5:** A7.1 is the last drift reader change. Any later drift failure goes straight to DISPUTE with the
   measured rows.

### Cost and loss

- **Cost:**
  - readers only;
  - P1F is not re-sliced;
  - kit and caps unchanged (54:34:31 / 680.37 g / 708);
  - one full P1F read with the controls; pause if the disk falls below 15 GiB.
- **Visible loss:** none, except D5 run 1. That is a possible one-course droop over ≤ 23.3 of the lower-belly overhang,
  seen from below only, and within N12's own practice (S9).

### Order

1. A7.1 in `drift_a6.py`; record the sha.
2. The A7.2 record read (D1–D6 conditions), one light reader.
3. One full P1F read with S-DRIFT-SELF and every control, one reader at a time.
4. A11 line. Then the A5.3 docs and pack, and validation.

DISPUTE-10 (G1 G-CATCH at z 1.76) is independent of this amendment and still blocks G1 acceptance.

## Amendment 8: DISPUTE-10, G1 G-CATCH beam-end pocket (A3.4 / A3.5 datum) and the C-NB-Z0.56 control

Ruled 1 Jan 2027 by the successor lead. Sources:
- `build/DISPUTE-10.md`;
- `gear/run5/lay_a3/catch-A5.log`;
- `gear/run5/diag_catch_a6/diag.out`;
- my own read of `gear/run5/lay_a3/G1/G1.gcode.3mf`, through `paths_gear.load_stream` and `gear_a2.stock_set`,
  `_chains`, `_chain_pts` and `_bite_ok`, unchanged.

**Decision on the three options:**
- **(a) as written: REJECT.** It is a course-wide loosening.
- **(b): REJECT as the primary fix.** It is the fallback.
- **(c): REJECT.** The measured print risk does not justify holding G1.
- **AMEND** with a narrow pocket datum inside A3.5 rule 1. The 0.25 catch rule itself is unchanged.

### A8.0 Spot-checks (mine, G1 lay_a3, course 1.76, unit frame)

| # | Measurement | WR | BR / BL |
|---|---|---|---|
| P1 | Uncaught run (Overhang wall, closed loop) | 0.180 (36 samples), (2.862, −1.187) → (2.838, −1.360) | 0.380 (76 samples), (7.090, −0.980) → (7.090, −1.355) |
| P2 | Caught or backed stretch on each side along the loop | 25.980 / 25.980 | 42.785 / 42.785 |
| P3 | Bite on the stock top-course bead, (w + w_stock)/2 − centreline | 0.124–0.168 (w 0.426 / 0.412) | 0.112–0.160 (w 0.412 / 0.412) |
| P4 | Share of the bead width over the stock top-course footprint (z 1.40) | 33–66 % | 27–62 % |
| P5 | Samples with both bead edges on stock top beads, so the bead spans the pocket | 36 / 36 | 29 / 76 (the rest have the outer edge on the stock outer-wall bead) |
| P6 | Pocket width under the bead | 0.129–0.285 | 0.159–0.300 |
| P7 | Pocket floor: bead centre over the stock course z 1.28 footprint (Outer and Inner wall, Internal solid infill) | 36 / 36 | 76 / 76 |
| P8 | Bead width covered by stock top + z 1.28 | 87–100 % | 89–100 % |
| P9 | Catch gap (course bottom 1.64 − stock top 1.40) | 0.24 | 0.24 |

**What the site is.** The stock's top course has an outer-wall road at x 3.140 / 7.390 and 45° Top-surface hatch ends at
2.923 / 7.173. Between them, near the y −1.61 wall, is a triangular hatch-corner **pocket**, ≤ 0.30 wide and one course
(0.12) deep, with a floor (P7). The beam's aft-end wall (x 2.84–2.86 / 7.09) passes over that pocket for 0.18 / 0.38 of a
loop that is otherwise 99.75 % caught.

**Physical reading.**
- The bead is a 0.18 / 0.38 span between caught stretches of 26 / 43 (P2), so it is anchored at both ends along its
  axis.
- Across its width, it rests on stock beads at one or both edges (P3, P5).
- The worst local drop is the floor of the pocket: 0.24 + 0.12 = 0.36, over ≤ 0.30 × 0.38 mm (0.11 mm²) on the
  ground-facing underside of the beam's aft corner. A span that short does not sag measurably.
- The A3.4 premise "anchoring cannot apply, because the whole course is over the catch" is false here: 99.75 % of the
  course is caught, and that is the anchor. Rule 1's closed branch looks for feet on z 1.64, which for the beam is air.
  So it measures the wrong datum and reports (0, 0) for a run that is anchored by 26–43 mm of catch.

**Why (a) as written is rejected.** "Bite ≥ 0.030" means a centreline ≤ 0.389 (BR widths), against today's 0.25, on every
sample of the course with no length limit. It would accept a beam wall that runs off the stock's edge for its whole length
with a 0.03 sliver of overlap, for example a stock shortened so that the beam overhangs it by 0.30. That shape of
weakening is forbidden.

**Why (b) is the fallback and not the fix.**
- It moves the stock wall to 0.218–0.242 from the run, a 0.008–0.032 margin under 0.25. That is a knife-edge.
- The hatch-corner pocket moves with the stock and does not go away.
- It costs a G1 re-slice. The re-slice re-opens every G1 gate this candidate has closed: the Arachne strap void rule
  (6 / 6 courses), eye net ≥ 0.504, swing 0.383–0.384, stop air, rims, G-STOCK, G-SAG, rule 1, the A5 G1 locator, and
  the G-SOURCE control. All of that is for a sacrificial part.

**Why (c) is rejected.** The physical risk is bounded by the numbers above, and the site is hidden.

### A8.1 Pocket datum (course 1.76, main units only)

**Where:** `scripts/n15/gear_a2.py`, in the rule-1 path used for uncaught samples (A3.5 (1)). Call the new branch
`stock_pocket()`. Record the sha; `catch_a5.py` reports it.

An uncaught run on the stock-caught course 1.76 passes only if **all** of the following hold:

1. **Anchored.** The run is bounded on both sides along its chain by caught or backed stretches of ≥ 0.40 each (the
   A3.5 foot length; the A3.4 catch is this course's backing). Today 25.98 / 42.785.
2. **Short.** Run length ≤ 0.60. That is the largest hatch-corner pocket a 0.412 hatch at 45° can leave along a wall
   (0.412 / sin 45° = 0.58). Today 0.180 / 0.380.
3. **Edge on the catch.** Every sample bites the deposited stock top-course bead by ≥ 0.030, the F8 measure. Today
   ≥ 0.112.
4. **Floor present.** Every sample's centre lies inside the deposited stock footprint of the top course or of the course
   immediately below it, so the floor is at most 0.12 deeper than the catch. Today 100 %.
5. **Gap.** Catch gap ≤ 0.245, unchanged.

**Unchanged:**
- CATCH_D 0.25 and CATCH_GAP 0.245;
- the 100 %-caught requirement for every sample outside a qualifying pocket run;
- G-STOCK, G-SAG and the rest of rule 1.

A run that fails any of 1–5 is an ordinary rule-1 FAIL.

**Report:** each pocket run with its unit, coordinates, length, feet, minimum bite, floor share and pocket width (P6).

**Expected:** WR, BR and BL pass by pocket, and WL stays fully caught. G-CATCH reads "100 % caught, or pocket per A8.1,
3 runs".

### A8.2 Controls (must fail unless noted; reader-level G-code or layout edits on G1 lay_a3)

| Control | Plant | Required result |
|---|---|---|
| **C-stock_short** (A3.4, unchanged) | Stock 1.00 short | Uncaught 7.065 / 6.620: condition 2 must FAIL |
| **C-stock130** (A3.4, unchanged) | STOCK_TOP 1.30 | Gap 0.36: condition 5 must FAIL |
| **C-POCKET-FLOOR** (new) | Delete the WR stock z 1.28 roads within 0.40 of the run | Condition 4 must FAIL |
| **C-POCKET-LONG** (new) | Delete the WR stock top-course Top-surface roads 16246 and 16247 (the hatch ends next to the pocket) | The uncaught run grows past 0.60: condition 2 must FAIL |
| **C-POCKET-FOOT** (new) | Insert a travel in the WR loop 0.30 after the run's end | Foot 0.30 < 0.40: condition 1 must FAIL |
| **C-POCKET-BITE** (new) | Move the WR stock top outer-wall road 16242 by +0.20 x | Bite < 0.030 on the run: condition 3 must FAIL |
| **C-POCKET-OFF** (new) | Stock 0.60 short at the aft end, so the beam end overhangs the stock end | Run > 0.60 with no floor: conditions 2 and 4 must FAIL. This is the shape (a) would have accepted. |

The positive control is the unmodified G1: WR, BR and BL pass by pocket, and WL is caught.

### A8.3 C-NB-Z0.56 (F9 control): the 6.0 plant is accepted, with a drift twin

The control was mis-specified, not the gate. The frozen N12 G-MOUTH sag reader examines runs ≥ 4.0 only, so a 2.0 plant
is below its resolution. F8's reader is not changed.

- **C-NB-Z0.56-L6:** the 6.0 Outer-wall road at Z 0.56, plate (23.50, 38.87). It must FAIL G-MOUTH. Today it does:
  1 FAIL row (0.56, [26.5, 38.873], Outer, 6.0), 10 in total (`kit/paths-a380-z056.log`).
- **C-NB-Z0.56-L2-DRIFT (new):** the original 2.0 plant at plate (27.50, 38.87). It must FAIL G-DRIFT-SKIN, as an
  unmatched road with H > 0.050. Run `drift_a6.py … --zmax 0.68`.

  This closes the 2.0–3.99 range at Z ≥ 0.56. No N15 change exists at plate z 0.56: the nose box starts at plate
  z 3.73 and the m-boxes at 8.73. So drift is the gate that sees a new short unbacked road there.

### Fallbacks and stop rule

1. **Any G1 uncaught run fails A8.1 (1)–(5), or a new control is broken:** apply (b) once.
   - The change is `STOCK` aft end −0.06 (W 3.35 → 3.29, B 7.60 → 7.54) in `upright_a380.py::main_unit`.
   - Re-slice G1 and re-run every G1 gate and control (A1–A5 and A8.1) into a fresh `gear/run6/`.
   - Disclose the re-opened gates line by line.
2. **(b) fails any G1 gate:** (c). The FAIL stands, G1 is not accepted, and the owner decides. Do not try a third
   geometry.
3. **Stop rule 6:**
   - A8.1 is the only change to G-CATCH and rule 1.
   - There is no further catch or rule-1 reader change.
   - There is no change to CATCH_D or CATCH_GAP.
   - There is no course-wide bite datum.

### Physical (added to the G1 physical list; F14)

- **Pull:** after printing, the four stocks pull by hand along the prescribed direction.
- **Beam aft-end underside, each main unit:** no tag over 0.20 and no stock fragment welded on.
- **If either check fails:** apply (b) on the next print, and record it in REVIEW.

### Cost and loss

- **Cost:** readers only. G1 is not re-sliced, and the caps are unchanged (G1 2:33:00 / 29.31 g / 55 changes; kit
  54:34:31 / 680.37 g / 708).
- **Visible loss:** none. The worst case is a ≤ 0.36-deep, 0.30 × 0.38 rough spot on the ground-facing underside of
  three beam aft corners, hidden on the stand. This is the same class as A3.4's disclosed 0.24 underside roughness.

### Still open (not ruled here)

The **F12 audit (A12) on the G1 STLs reads FAIL** (THIN 44, ENGRAVE 415, CHEEK 1.560). It is under classification. If any
item is real (watch the W over-travel land at 0.29–0.45 in u against the owner's 0.45 feature minimum), it goes to
DISPUTE-11 and blocks validation. DISPUTE-10 is therefore **not** the last blocker until A12 reads PASS or is
dispositioned.

### Order

1. A8.1 `stock_pocket()` in `gear_a2.py`; record the sha.
2. The G1 catch read: `catch_a5.py` on lay_a3.
3. The A8.2 controls, one reader at a time.
4. C-NB-Z0.56-L6, and the L2 drift twin with `--zmax 0.68`.
5. The A12 classification, and DISPUTE-11 if needed.
6. A7's order: docs, pack, validation.

## Amendment 9: DISPUTE-11 (A12/F12 audit), the A8 fallback (b) outcome, and one combined G1 re-slice (run6/run_c)

Successor lead, 1 Jan 2027. Append-only. This amendment rules three things:
- DISPUTE-11, the F12 audit on the G1 STLs;
- the conductor's addition, `gear/run6/A8-FALLBACK-B.md` (C-POCKET-BITE is broken again on lay_b, and the builder read
  stop rule 2 as (c));
- the base for one combined G1 re-slice.

Evidence is in `rulings/a9/spot_a9.py`, run with the n13 venv on `gear/run5/lay_a3` STLs (unit frame) and on the kit-n12
upper STLs placed in the print frame.

### A9.0 Lead spot-check (own measurements)

| # | Item | Measured | Source |
|---|---|---|---|
| S1 | W over-travel land aft wall (WR), material from u −3.60 forward, at v −1.7/−0.9/0/0.9/1.7 | z 5.42 0.422, 5.54 0.410, 5.66 0.380, 5.78 0.326, 5.90 0.313, 6.02 0.303, **6.14 0.292**, 6.26 0.330, 6.38 0.435; ≥ 0.495 elsewhere in z 4.34–6.86. Uniform across v. **No material aft of u −3.605 at any course z 4.34–6.86** (0.0000 mm²), so the cavity never reaches the box's aft face | spot R1 |
| S2 | Side visibility of u −3.80..−3.60 (rays along +v, charcoal) | The aft tyre covers u −3.60 below z 5.67 (ray at 5.67 misses) and u −3.80 to z 5.67–5.90 (computed 5.897). Nothing is covered at z ≥ 5.90 | spot R1 |
| S3 | N lamp, print frame (u = x − NX) | Collar r 1.00 on courses 8.42–8.90. Lamp courses 9.38 (front −0.858), 9.50 (−1.038), 9.62–9.86 (−1.15). The bevel advances 0.18 per 0.12 course, **56° from vertical at v 0: the existing lamp bevel is already a > 45° overhang**. At \|v\| 0.70 the lamp spans u −1.15..−0.70, then air to the strut at −0.482 (a 0.218 wedge). Ears at \|v\| 0.85–0.925 | spot R2 |
| S4 | N doors against the strut (r 0.85) | At v 0.79 the strut runs to u 0.313; at v 0.81 the door runs to u 2.40 (z ≥ 15.74). The door inner face (\|v\| 0.80) meets the strut at u ±0.287, a **19.8° re-entrant air cusp** over z 13.58–19.94. The door root at v 0.81 starts at z 13.58 (u 0.58) and grows +0.12 per course | spot R3 |
| S5 | WL ENGRAVE at z 5.66 (u 0.875–1.026, \|v\| ≤ 1.04, area 0.0108) | The residue is the **two 90° bottom corners of the 2.08-wide beam slot** (u 1.026, v ±1.04; each ≈ 0.0048, (1 − π/4)·0.15²), joined by a 0.00078-mm² strip along u 1.025–1.026. The strip comes from a 0.001–0.002 stair in the slot back wall (boundary vertices u 1.021/1.024/1.025/1.026). Without the corner discs (r 0.16): 0.00078. WR at 5.66: no residue ≥ 0.005. WL and WR at 5.54/5.78: 0.0051–0.0060, each below 0.01. **This is not a groove: the real slot is 2.08 wide** | spot WL566 |
| S6 | W z 12.74 (body 10.94) | One component to 12.74. At 12.86 the side-stay rod (v −1.15..−2.58) separates from the strut (\|v\| ≤ 1.05): air 0.10. Then 0.21 (12.98), then rising 0.111 per course: **air < 0.45 between two islands for courses 12.86–13.22**, invisible to per-component ENGRAVE. The rod's inner edge reaches the strut at body h = 1.90 above za 9.053 (lean 42.9°, ellipse semi-axis 0.717), i.e. body 10.953 / print 12.753 ✓. **N15-new** (below the 13.30 cut) | spot W1274 |
| S7 | N12 parity, W upper (kit-n12 WR upper, translate (−169.975, −31.14, +1.80)) | Courses ≥ 15.22: THIN 5/5 and ENGRAVE 53/53 matched. The 15.14 pair (area 0.015, bounds identical) is present in the twin at 15.02/15.14/15.26. **N12-frozen confirmed** | spot PAR |
| S8 | N12 parity, B upper (kit-n12 BR upper, +2.10, above zc + 0.12 = 10.55) | THIN 2/2 and ENGRAVE 9/9 matched. N12's own 7 THIN become 2: the bore fill removed 5. The builder's "bore-fill top" items (11.18/11.30, u −0.176..0.059, \|v\| 0.198–0.543, symmetric pairs) are **matched, so N12-frozen**. They are the crotch corners where an island (u −0.066..1.457, \|v\| ≤ 0.45) separates at 11.42. They are **not** at the fill (u −1.48, top 13.40) | spot PAR, B11 |
| S9 | F12-CHEEK 1.560 | At (1.8, ±1, 3.02) W and (−2.3, ±1, 3.02) B the line runs into the stub axle: \|u − 2.15\| = 0.35 and \|u + 2.10\| = 0.20, both < AXLE_R 0.60, and z 3.02 is inside the axle band. C-F12-CHEEK0.80 "fails" at the same 1.560 axle site, so **today's control proves nothing** | f12-audit.log l. 9, 31 |
| S10 | lay_b catch (`gear/run6/lay_b/catch-A8.log`, stream df61db69…, gear_a2 9f774673…) | WR/BR/BL 100 % caught. WL one pocket of 0.060, 12 samples, feet 14.922/14.922, bite 0.154, floor 100 %, gap 0.24, (1)–(5) PASS. **C-POCKET-BITE** moved Outer wall 16017, which bites only **0.032**. The 0.154 bite comes from Top-surface **16022** (0.163), so the plant missed the biting road. **INFO BITE-ALL** (16022 and 16017 moved 0.20): bite −0.046 and condition 3 FAILS, but condition 2 also FAILS (run 0.678), so that plant does not isolate condition 3 | catch-A8.log l. 3, 19–21 |

### A9.1 The A8 fallback (b): a control-plant defect. (c) is withdrawn and lay_b is the G1 base

**Ruling.** The broken C-POCKET-BITE is a defect in **my** A8.2 plant, not an A8.1 gate failure.
- A8.2 named a road id (16242, and on the port, the "nearest Outer wall") on the assumption that the outer wall carries the
  bite. On both streams the bite comes from a Top-surface hatch end (lay_a3: 16246, 0.104; lay_b: 16022, 0.163).
- When the biting roads are removed, condition 3 reads bite −0.046 → FAIL (S10). The reader discriminates.
- The same failure on two trials is a control-construction error. Under DISPUTE practice that changes the construction,
  not a threshold or a reader. A8.1, CATCH_D 0.25, CATCH_GAP 0.245 and the sha of `gear_a2.py` 9f774673… are unchanged.
  Stop rule 6 holds: no catch-reader change.
- A8 stop rule 2 triggers (c) only if "(b) fails any G1 gate". On lay_b every G1 gate passes, except G-IDENT, which A5
  made final for lay_a3 too. A broken control is not a gate failure. The builder's (c) reading was conservative and
  correctly reported, but it is **withdrawn**, subject to the corrected control below.

**Base.** Accept **(b) (stock aft −0.06, W 3.29 / B 7.54) as the G1 base**:
- uncaught 0.060 on one unit, against lay_a3's 0.94 on three;
- same cost: 2:33:00 / 29.30 g / 55;
- no visible change (the stock is the pulled print stock).

Named alternatives (not packed, kept for the owner):
- **G1-lay_a3**: stream e8a0f591…, in kit 5ba2efa8….
- **G1-lay_b**: stream df61db69…, PJ 8becd6c8….

**C-POCKET-BITE-W (replaces C-POCKET-BITE; plant by rule, never by road id).**
- **Plant:** at each qualifying pocket run of the stream under test, re-scale E so that the deposited width of **every**
  stock top-course road (any feature type) whose centreline lies within 1.0 of any run sample is 0.05. Centrelines, the
  z 1.28 course, travel and order are unchanged.
- **Required:** condition 3 FAILS (min bite < 0.030; expected ≈ 0.154 − (w₁₆₀₂₂ − 0.05)/2 ≤ −0.03). Conditions **1, 2,
  4 and 5 PASS** (isolation: caught is centreline-based, the floor comes from z 1.28 per C-POCKET-FLOOR, and the gap is
  unchanged). G-CATCH FAILS.
- **Report:** the reader must print the min-bite sample's source road id and feature type (P6 addition, report-only).
- **INFO BITE-ALL** stays as a second, non-isolating proof.

**Stop rule A9.1 (replaces A8 stop rules 1–2 from here on).**
1. Run C-POCKET-BITE-W now on lay_b WL (reader-level, minutes).
   - NEGATIVE CONTROL OK → lay_b is the accepted catch base, and run_c (A9.3) proceeds.
   - BROKEN (condition 3 PASSES with every nearby width at 0.05) → condition 3 is defective. (c) stands, the owner
     decides between G1-lay_a3 and G1-lay_b, and there is no reader change.
2. On the final stream (lay_c), any uncaught run that fails A8.1 (1)–(5) → (c). There is no third stock geometry: A9's
   items are all above print z 4.25 and cannot change the z 1.76 shape.
3. The ported plants (by rule at the pocket that exists) are accepted. The `catch_a5.py` sha change e641a3c3 → ecf071a3
   is a control-driver change, proven by `catch-A8-port.log` reproducing lay_a3.
4. Positive control on any stream = "the unmodified stream reads PASS, with every pocket listed and qualifying". The
   A8.2 per-unit expectation (written for lay_a3) is superseded.

### A9.2 DISPUTE-11 rulings (F12, features ≥ 0.45)

**R1 — W over-travel land aft wall 0.292. AMEND the builder's −3.76 to −3.80.**
- **Change:** `upright_a380.py::main_unit`, the second `fbox = box(-3.60, BEAM_Z[1] - 0.05, -1.20, 6.90)` (the line before
  the lands loop) → `box(-3.80, …)`. Add `--fbox-aft` (default −3.60) so the control can rebuild the old geometry.
- **Reason:** −3.76 gives 0.452 against the 0.45 opening, a 0.002 knife-edge on a sloped face. −3.80 gives min 0.492
  (z 6.14) and 0.513–0.635 on courses 5.42–6.38. S1 shows nothing aft of −3.605, so the slab adds 0.20 cleanly. The
  sweeps are subtracted after the box, so every swing clearance holds by construction.
- **Gate:** F12-THIN has no item in u −3.85..−3.10, z 4.25–6.90 on WR/WL. Re-gate G-RETURN (lever 2.066 ≥ 0.888),
  G-STOP-AIR (0.234–0.245 ≥ 0.20), G-SWING, the F4 sweep and G-HANG.
- **Fallback:** −3.90 (min 0.592). Then stop: A12 FAIL on R1, owner.
- **Visible:** the land's aft face moves 0.20 aft over z 5.90–6.90, seen from the side between the tyres (S2). It is
  0.20 × 1.0 on a 7.0 tyre pair. **Accepted.**

**R2 — N lamp ears 0.27–0.45 and a 0.065 wedge. REJECT the builder's hull to the strut axis (≈ 15° underside) and
AMEND it to a convex lamp housing.**
- **Change:** `upright_a380.py::nose_unit`, replace `wh += prism_uz(Polygon(lamp_pts), -lx / 2, lx / 2)` with:
  ```
  face = prism_uz(Polygon([(xf - lt, zl + lt), (xf - lt + 0.001, zl + lt), (xf - lt + 0.001, zl + lz), (xf - lt, zl + lz)]), -lx / 2, lx / 2)
  wh += md.Manifold.batch_hull([face, cyl_z(NX, 0, q["strut_r"], zl - 0.35, zl + lz)])
  ```
- **Geometry:**
  - Every section is convex, so there are no ears and no wedge.
  - The front lens face is unchanged: u −1.15, 1.85 × 0.40, print z 9.575–9.975.
  - The housing sides run from the lens corners almost straight aft (−3.6°) to the strut at \|v\| 0.849, u ≈ 0.
  - The underside runs from the lens bottom edge (9.575) to the strut circle at 8.925, starting inside the collar
    (r 1.00, top 8.975). Its slope is **24.8° from vertical at v 0 and 43.9° at the corners** (0.626/0.65). The old
    bevel was 56° (S3), so R2 also removes a > 45° overhang.
- **Gates:**
  - G-OVH-LAMP (new, CAD): every lamp-housing facet with n_z < 0 has n_z ≥ −0.7071 (≤ 45° from vertical). Report the
    max angle.
  - F12 has no N item in print z 8.9–10.1.
  - The A5 taxi-light gate stays (≥ 0.30 × 0.30 deposited on the lens).
- **Fallbacks:**
  1. `lx` 1.85 → 1.60 (corners 40.3°).
  2. `lx` 1.40 (37.4°).
  3. Stop: A12 FAIL on R2, owner.
- **Visible:** from the side, the 0.20-tall bevel becomes a 0.61-tall underside fairing (collar top to lens). From the
  front, the lens is unchanged. It reads as a lamp bracket, as on the real nose-leg lights. **Accepted.**

**R3 — N door/strut cusp 0.047–0.075. ACCEPT the fill, in this exact form.**
- **Change:** `upright_a380.py::nose_unit`, after the doors loop:
  ```
  wh += prism_uz(Polygon([(NX, 10.85), (NX + 0.85, 11.70), (NX + 0.85, 18.45), (NX, 18.45)]), -0.81, 0.81)
  ```
  This is a white aft fill between the door inner faces: 0.01 overlap into each door, 45° self-supporting bottom, top
  at the door top 18.45 (inside the flare).
- **Geometry:**
  - The 19.8° cusp (S4) becomes two 90° corners at (0.85, ±0.80).
  - The door-root slivers at print 13.58–13.82 (\|v\| 0.80–1.12, u 0.27–0.82) attach along their inner edge.
  - The side silhouette is unchanged, because the fill (u ≤ 0.85) is inside the strut's side outline.
- **Gates:**
  - F12 has no N item in print z 12.6–20.3, u −0.3..2.5.
  - Re-gate F5 insertion, G-STATION and G-COLOUR N.
- **Fallback:** fill aft face to u 1.10, with bottom (NX, 10.85) → (NX + 1.10, 11.95). Then stop: owner.
- **Visible:** from directly aft, a flat white panel 1.60 wide between the doors replaces the strut's round back.
  **Accepted** (seen only from behind the nose leg).

**R4 (new) — W side-stay crotch, print z 12.74. N15-NEW, misclassified as N12-frozen. Fix with a hull web.**
- **Findings:** THIN 0.052–0.058 at 12.74, and ENGRAVE 0.017 × 2 at u −2.021..−1.70 / −2.499..−2.179, \|v\|
  0.971–1.211. There is also inter-island air of 0.10–0.43 on courses 12.86–13.22, which fuses into a blob (S6).
- **Change:** `upright_a380.py::w_upper_body`, before `m = …`:
  ```
  zw0, zw1 = 10.34, 11.60
  web = md.Manifold.batch_hull([cyl_z(Xs, Ys, p["rc"], zw0, zw1), rod.trim_by_plane((0, 0, 1), zw0).trim_by_plane((0, 0, -1), -zw1)])
  ```
  and add `+ web` to `m`.
- **Geometry:**
  - The web is a convex fillet from print 12.14 (where the rod's inner edge is 0.57 inside the strut) to 13.40.
  - The next course has air 0.66 between the rod and the strut, so ≥ 0.45.
  - Side slopes are ≤ the rod lean of 42.9°.
- **Gates:**
  - F12 has no W item at print z 12.0–13.6.
  - The exposed down-facing area of the web's bottom face is ≤ 0.05 mm² per side. Report it.
  - Re-gate F5 insertion and G-SOURCE.
- **Fallback:** `zw0` 10.14, which makes the bottom slivers smaller. Then stop: owner.
- **Visible:** a 0.66-tall fillet in the stay/strut V under the wing, seen as the stay's attachment lug. **Accepted.**

**R5 (new) — the WL z 5.66 item. A reader datum error, fixed in the datum with controls. No geometry change.**
- S5 proves the residue is two 90° slot-corner fillets of a 2.08-wide slot. Each is below the 0.01 area floor. They are
  joined by a strip 0.0004 thick on average, from a 0.001 mesh stair. A 0.001 stair is below the slicer's 0.0125
  resolution and is not a groove.
- **Datum fix:** `f12_audit.py::audit`, ENGRAVE branch. Before the per-component area test, open the residue at r 0.005:
  `N = opening(N, 0.005)`. This removes only parts of a residue thinner than 0.010; then split and test as before.
- **Justification:** 0.010 is 1/45 of the 0.45 feature floor, and below the 0.0125 slicer resolution. Grooves of
  0.010–0.30 are still read in full.
- **Disclose:** list every ENGRAVE item that disappears versus the unopened reader, with its max thickness. Each must be
  ≤ 0.010 outside 0.20 of a concave vertex, or the change is void.

**R6 — F12-CHEEK axle datum (from the summary in A8, now ruled).**
- **Change:** `f12_audit.py::cheek`. Skip stations with \|u − u_stub\| ≤ AXLE_R + 0.10 (0.70) on courses with \|z −
  z_axle\| ≤ 0.70:
  - W: u_stub 2.15, z_axle 3.50 (print);
  - B: u_stub −2.10, z_axle from the build meta.
- **At the skipped stations:** no material at \|v\| 1.84–2.03 outside the axle circle (u − u_stub)² + (z − z_axle)² ≤
  0.62². Fail it as F12-CHEEK-AXLE.
- **The gate stays at ≤ 0.785.**

**Table B classification (DISPUTE-11): confirmed or corrected.**
1. **Ruled air** (closed list, coordinates frozen in `a9-air.json`):
   - cheek-to-tyre air 0.16–0.221 (F1 table 0.23);
   - N yoke-to-tyre air 0.179–0.239 (A3.5).
2. **N12-frozen:** a finding is N12-frozen only with a parity twin: same course (±0.005), each bound ±0.03, area ±5 %, in
   the kit-n12 STL placed in the print frame (W: −Xpin, −Ys, +1.80 from body 13.30 up; B: +2.10 above zc + 0.12). S7
   and S8 confirm W ≥ 15.14 and B ≥ 10.55, including the B 11.18/11.30 pairs.
3. **Rejected:**
   - the builder's "bore-fill top" label for the B 11.18/11.30 pairs;
   - its offer to fill to the bore top (the fill cannot reach u −0.18..0.06).
4. **N15-new:** R1, R2, R3, R4. R5 is a datum item; it carries no geometry.
5. **F12 PASS** = no finding outside the parity-matched set and the closed air list. THIN, ENGRAVE and PLATE thresholds
   are unchanged; the only reader changes are R5 and R6.

### A9.3 One combined build: run6/run_c on the (b) base

- **Build:** `gear/run6/run_c` = run_b's args (drop 1.8, e_b 0.3, gland_b −0.4, over −4.0, **stock_aft −0.06**, eye_od
  0.12) + R1 + R2 + R3 + R4. B STLs and stocks are sha-identical to run_b; prove it.
- **Slice once:** G1 and PJ-A15 into `gear/run6/lay_c`. PJ-A15 must carry SHA-identical STLs to G1.
- **Gate once:** G1 and PJ, on lay_c.
- **lay_b's role:** the catch base proof (A9.1). Its `controls_gear` A1–A5 run is advisory and may be stopped. The A7
  P1F drift read in `queue_e` is independent of G1: let it finish, and send any confirmed D3/C-D3/D5 miss as DISPUTE-12.
- **Re-gate list on run_c / lay_c:**
  - CAD: G-SOURCE, F5 insertion, G-STATION, G-RETURN, the F4 sweep, G-STOP-AIR, G-SWING, G-HANG, G-STANCE, G-COMP,
    G-OVH-LAMP, the A5 taxi-light gate, `seat_mains` (retire the SIGSTOPped run5 instance), and F12 with the A9 reader.
  - Paths: `paths_gear` on lay_c (one reader). This covers every A1–A5 gate and control, the A7 G1/PJ budgets, and the
    G-IDENT record per A5.
  - Catch: A8.1 G-CATCH on lay_c, plus C-stock_short and C-stock130 on lay_c. C-POCKET-FLOOR, -LONG, -FOOT, -BITE-W and
    -OFF are planted by rule at lay_c's pockets. If lay_c is 100 % caught on all four mains, run them on lay_b's WL
    pocket as reader proofs; the reader sha is unchanged.

### A9.4 Controls (must FAIL)

| Control | Plant | Required |
|---|---|---|
| C-A9-BEFORE | The A9 reader on the **run_b** STLs | F12 FAILS, listing **exactly** R1 (WR/WL z 5.54–6.38), R2, R3 and R4 as N15-new, and nothing else |
| C-F12-CHEEK0.80 (re-planted) | Cheek outer face +0.02 to \|v\| 1.84 over the slot | FAILS with 0.80 ± 0.005, **reported at a non-axle station** |
| C-F12-CHEEK-AXLE (new) | Ring r 0.62–0.90 round the W stub, \|v\| 1.84–2.03 | F12-CHEEK-AXLE FAILS |
| C-F12-ENG0.02 (new) | A 0.02-wide, 0.60-long groove cut into the WR leg face at print z 9 | ENGRAVE FAILS (it survives the r 0.005 opening) |
| C-PARITY (new) | A 0.30 × 0.60 × 0.36 fin on the W upper at print z 16.5, in the G1 STL only | Unmatched → F12 FAILS |
| C-F12-OFFLIST (new) | A 0.20 × 0.60 groove 0.50 from a ruled-air item | F12 FAILS (the list is closed by coordinates) |
| C-OVH-LAMP (new) | The old lamp (`lamp_pts` prism) | G-OVH-LAMP FAILS (56°) |
| Existing | C-F12-FIN0.40, -PLATE0.36, -GROOVE0.20, -LIST | Unchanged; must FAIL |
| C-POCKET-BITE-W | A9.1 | Condition 3 only FAILS |

### A9.5 Stop rule 7

- One geometry ladder per item (R1: −3.80, −3.90; R2: 1.85, 1.60, 1.40; R3: u 0.85, 1.10; R4: zw0 10.34, 10.14).
- An exhausted ladder puts that item to the owner as **A12 FAIL**, with the item's run_b form as the alternative.
- There is no F12 threshold change, and no reader change beyond R5 and R6.
- A G-CATCH failure on lay_c goes to (c) per A9.1(2).
- Any other lay_c gate failure caused by an A9 item goes down that item's ladder, not to (c).

### A9.6 Cost against the caps (F13)

- **Added volume:**
  - R1: 2 × 0.20 × 2.65 × 3.64 ≈ 3.9 mm³;
  - R3: ≈ 1.6 mm³ net;
  - R2 and R4: ≈ 1.3 mm³.

  Total ≈ 7 mm³ ≈ **0.01 g**, and seconds of print time.
- **No change** to slots, colour transitions, stand or plates.
- **G1:** 2:33:00 / 29.30 g / 55 against ≤ 3:15:00 / 32.00 g / 90.
- **PJ-A15:** ≤ 1:00:00 / 6.00 g / 0.
- **Kit:** F13-KIT 53:35:50 / 675.84 g / 667 against 54:34:31 / 680.37 g / 708.
- **Caps unchanged.**

### A9.7 Visible losses (owner rules: like the real aircraft, no visible tabs, simple, features ≥ 0.45)

- R1: the land is 0.20 longer aft at z 5.9–6.9 (side view).
- R2: a 0.61-tall underside fairing on the lamp; the lens is unchanged.
- R3: a flat panel 1.60 wide behind the nose strut (aft view only).
- R4: a 0.66 fillet in the stay crotch.

There are no tabs, no new parts and no new colour. Each item removes a sub-0.45 feature that would otherwise print as a
blob or a void.

### Order

1. C-POCKET-BITE-W on lay_b WL (A9.1). Let the A7 P1F drift read in `queue_e` finish; stop lay_b's `controls_gear`
   (advisory).
2. Build run_c (R1–R4) and prove that B and the stocks are sha-identical to run_b.
3. CAD gates, then F12 with the A9 reader and A9.4.
4. Slice G1 and PJ-A15 → lay_c, and check the caps.
5. `paths_gear` on lay_c, with the A1–A5 controls.
6. G-CATCH A8.1 on lay_c, with the controls per A9.3.
7. DISPUTE-12, if any.
8. Pack the kit with G1-lay_c, F13-KIT, the A5.3 docs, and validation.

## Amendment 10: DISPUTE-13, R4 stay-crotch web. Final rung zw0 9.94; no owner decision needed

Successor lead, 1 Jan 2027, 01:05. Append-only. The G1 slice is held for this ruling.

### A10.0 Evidence (lead check: `rulings/a10/crescent.py`, the same construction as `w_upper_body`)

The crescents are the two parts of the hull's bottom face (one fore of the rod, one aft) that lie outside both the
strut disc (r 1.05) and the rod's cut ellipse (0.525 × 0.717, lean 42.92°, za 9.053).

| zw0 body (print) | Area per crescent (lead model) | Builder mesh | Max depth of crescent | Equivalent step angle (depth / 0.12 course) |
|---|---|---|---|---|
| 10.34 (12.14) | 0.0902 | 0.0903 | 0.182 | 56.6° |
| 10.14 (11.94) | 0.0560 | 0.0560 / 0.0559 | 0.137 | 48.8° |
| 10.04 (11.84) | 0.0427 | (model 0.0428) | 0.116 | 44.0° |
| **9.94 (11.74)** | **0.0316** | (model 0.0317) | **0.098** | **39.2°** |
| 9.84 (11.64) | 0.0224 | – | 0.077 | 32.7° |

- The model reproduces both mesh reads to ≤ 0.0001, so the untried rungs are well predicted.
- The run_b web-free form has a 0.052–0.058 neck at 12.74, plus 0.10–0.43 of inter-island air on 12.86–13.22 that fuses
  into a blob (A9 S6).
- Every web rung is better than run_b in both print quality and likeness. So the choice between the web and no web is
  not a genuine owner question.

### A10.1 Ruling

1. **"Per side" means per crescent.** Each of the two bottom crescents (fore and aft of the rod) on each W unit is read
   separately against ≤ 0.05 mm². This was A9's intent: "side" means the side of the rod, not the unit total. The
   builder read both rungs correctly as FAIL (0.0903 and 0.0560).
2. **A third rung is allowed, by this amendment.**
   - **Reason:** A9.5's ladder was set without the crescent model. The measured trend is monotonic and model-verified,
     and the rung continues the same parameter. The G-WEB-R4 threshold is unchanged.
   - **Rejected: 10.04.** It is a knife-edge (0.0427 against 0.05, a 15 % margin; depth 0.116 against one course of 0.12).
   - **Final form: `w_upper_body` `zw0 = 9.94` (print 11.74), `zw1 = 11.60` unchanged** (`--stay-web-z0 9.94`, run
     `gear/run6/run_c994`). Predicted 0.0316 per crescent (a 37 % margin) and depth 0.098.
3. **G-WEB-R4 is tightened.** Two limits, both per crescent, on WR and WL:
   - area ≤ 0.05 mm²;
   - **max depth ≤ 0.12** (new: at most one course, i.e. a ≤ 45° step; this matches the R2 and lamp overhang rule).

   Report area, depth and bounds for each crescent.
4. **F12 effect:** none expected. The web is convex in every section, and lowering zw0 removes the waist corners above
   it; it adds none. Gate: F12 has no W item in print z 11.6–13.6.
5. **Visible cost:** none measurable. The bottom 0.40 of the web (body 9.94–10.34) adds fore and aft fillets ≤ 0.098
   deep, white on white, inside the strut/stay junction under the wing.
6. **Cost:** < 0.001 g. Caps unchanged.

### A10.2 Controls (must FAIL)

| Control | Plant | Required |
|---|---|---|
| C-WEB-R4 (existing) | run_b WR white + a 0.30 × 0.30 flat-bottomed pad, 1.50 from the strut axis | Reads 0.09 → FAIL (today NEGATIVE CONTROL OK) |
| **C-WEB-R4-1014** (new) | The already-built `run_c1014` W white (zw0 10.14) read by the run_c994 reader | 0.0560 > 0.05 and depth 0.137 > 0.12 → FAIL. This proves the per-crescent reading at the real site |
| **C-WEB-R4-DEPTH** (new) | run_c994 WR white + a flat-bottomed strip, 0.20 along the hull edge × 0.08 outward, centred on the fore crescent's max-depth point at print z 11.74 | Combined area 0.048 ≤ 0.05 but depth 0.178 > 0.12 → FAIL on depth alone |

### A10.3 Re-proof scope and stop rule

- **Identity:** run_c994 differs from run_c1014 **only** in `print/W{R,L}__white.stl`. Prove it by sha (an A9-IDENT
  extension). R1 (truck alloy), R2/R3 (N), B and the stocks must be sha-identical.
- **Re-read on W white only:** G-WEB-R4, F12 (W), F5 insertion (W), G-SOURCE (W). Every other A9 CAD line carries over
  from run_c1014 by identity.
- **Then:** slice G1 + PJ-A15 → lay_c from run_c994, and continue A9 Order steps 4–8.
- **Stop rule 8:**
  1. If the run_c994 mesh fails G-WEB-R4 (area or depth), or creates any F12 item, build **9.84 once** (model 0.0224 /
     0.077).
  2. If 9.84 also fails, the model is wrong at the site. R4 goes to the owner as A12 FAIL, with **run_c1014 (zw0 10.14,
     0.056 per crescent) as the recommended form** and run_b as the alternative.

  There is no threshold change and no reader change beyond the depth limit added here.

## Amendment 11: DISPUTE-12 (full A7 P1F read): D3 and D5 conditions restated, C-D3 replaced (lead, 1 Jan 2027)

**Scope.** This amendment changes only the A7.2 rows D3 and D5 and the control C-D3.
- `drift_a6.py` (sha `85979653…`) and its verdicts are unchanged. G-DRIFT-INT and G-SUP stay FAIL as written: 520 rows,
  all mapped, off-list 0.
- Stop rule 5 holds: there is no drift reader change.
- The restated conditions live in the disposition reader `build/scripts/n15/a7_dispo.py` (sha `7c27dac3…`, new sha to be
  recorded). They are part of the closed list's own datum, under the same authority that wrote A7.2.
- Nothing is re-sliced. P1F is the file already read.

### A11.0 Lead spot-checks (`rulings/a11/`)

All values are N15 against N12, using the A7 frames (`to_body`, NOSEBOX x 21.5–30.5, body Z = z + 8.2752 − 0.06).

| # | Site | Measured | Source |
|---|---|---|---|
| S1 | z 12.08 FVS (21.49, 0.29), the worst row (+166.5 %), 0.01 outside the nose box | r 1 disc reads +166.5 % with the reader's whole-road drop at the mask and **+21.3 %** with a geometric clip at the box. The clipped disc reads +9.3 / +4.1 / +1.90 / **+0.876 %** at r 1.5 / 2 / 3 / 5. ΔE stays 0.013–0.017 mm of filament from r 1 to r 5: a fixed local excess of ≤ 0.041 mm³, about 0.8 mm of one 0.42 × 0.12 road. Cause: N15 lays 74.24 mm of FVS on this course against 70.60 mm (F5 cavity at the box edge). The +166 % is mainly the dropped-road artefact. | `spot_a11.json`, `d3r_a11.json` |
| S2 | Near-box bridges, z 10.16 / 11.00 / 11.72 | The slicer holds bridge E per area at **0.0489** mm filament/mm² (98 % of a 0.12 layer) and re-fits the spacing to the field. At z 10.16, N15 has spacing 0.429–0.435 at E/mm 0.0210–0.0213; N12 has 0.396 at 0.01935. The flagged E/mm rise of about 9 % is this re-fit. Field EPA (datum in A11.2) on all 36 D3 bridge rows is within **0.102 %** of the other kit's course median. The worst row, z 10.16 (17.83, 3.35), reads r 1 +19.6 % and EPA +0.01 %. | `bridges_a11.py`, `field_a11.json` |
| S3 | Far FVS rows, z 41.60–42.56 (159 rows) | r 1 reads up to 5.99 % (N12 (50.98, −5.01)). The clipped r 5 disc reads at most **0.932 %** (N12 z 42.56 (54.10, −5.80), ΔE 0.0067 mm filament = 0.016 mm³). ΔE is constant from r 1 to r 5, so r 5 does not dilute an excess; it measures the same fixed excess against a 10 mm field. Per-road E per area on FVS swaps ±3–15 % with alternating sign between neighbours (outliers −46 % / +29.9 %), so per-road EPA is unusable for FVS. This corrects A7 D3's "≤ 6.4 %" note. | `d3r_a11.json`, `epa_a11.json` |
| S4 | Near-zone INT sum (body X < 38, geometric clip outside the active masks) | z 10.16 +0.291 %, z 11.00 −0.158 %, z 11.72 +0.393 %, z 12.08 +0.048 % | `seg_a11.json` |
| S5 | Resolution at the C-D3 site, z 42.56 (244.27, −7.81) (FVS road L 14.225, E 0.26481) | r 5 base −0.125 %. +5 % on that road alone: +1.321 % (cannot fail; the old C-D3 failed for this reason at r 1, +1.9 %). +5 % on every INT road in the disc: **+4.869 %**. Duplicate the whole road: +28.785 %. Duplicate a 2.00 / 1.00 / 0.50 piece at the midpoint: +5.657 / **+2.766** / +1.321 %. So the r 5 test resolves a concentrated excess of ≥ 0.013 mm filament (≈ 0.7 mm of road). | `d3r_a11.json`, `seg_a11.json` |
| S6 | D5 run 3, z 3.20, Overhang wall chain 409.02 (backed 388.28 on both sides) | N12's support island of 2.449, (235.47, 1.01)→(235.44, −1.05), becomes islands of 0.392 and 0.811 plus a new free stretch of **1.343**, (235.66, 0.79)→(235.88, −0.38), anchored at both ends. Window stretches: N15 2.229 / 1.890 / 1.343; N12 2.229 / 1.988. Lost (free where N12 supported) 1.343; gained 0.098. Chain supported 7.021 / 8.266 = 0.849. One island is 30 % of the chain's support, so the 0.90 ratio is below resolution here. | `spot_a11.json` |
| S7 | D5 run 5, z 3.92, chain 436.22 | N12 island 2.605 becomes 1.162 + 0.820 with a new stretch of 0.623, (31.78, −1.66)→(31.32, −1.38). N12 islands 0.600 + 1.264 at X 37–39 become 0.500 + 0.583 with a new stretch of 1.272, (38.71, −3.67)→(37.56, −3.45). The 1.319 stretch grows to 1.416. Lost 1.597; gained 0.292. Supported 8.243 / 9.549 = 0.863. Longest stretch 3.152 on both sides; all stretches anchored. | `spot_a11.json` |

### A11.1 Decisions on the builder's proposals

| Proposal | Ruling | Reason |
|---|---|---|
| Judge the 19 near-box D3 rows under D1 | **REJECT** | D1 tests count, match and length only. It has no flow condition, so 19 flow rows would go untested. They go to D3-B (15 Bridge rows) and D3-F (4 FVS rows at z 12.08). |
| Hold the 19 far rows to \|Δ\| ≤ 6.4 % | **REJECT** | Threshold fitting. The 6.4 % in A7 was a per-road swap note, not a disc bound, and it is wrong (S3). The far rows go to D3-F (r 5, ±2 %, today ≤ 0.932 %). |
| C-D3 plant: +5 % on every INT road in the disc | **AMEND** | Becomes C-D3-F-AREA at r 5 (+4.869 %). |
| C-D3 plant: +10 % on the one road | **REJECT** | Chosen after the resolution was seen. Replaced by a concentrated plant at the stated resolution (C-D3-F-SEG, +2.766 %). |
| Accept D5 (iii) for the two named runs | **AMEND** | A named waiver has no control. It becomes a general (iii) leg with numbers and two controls (A11.3). |
| Lower (iii) to 0.85 | **REJECT** | Fitting, and run 3 reads 0.849 < 0.85, so it would not even pass. |
| (b) The FAIL stands, disclosed | **Not the primary outcome** | The 38 D3 misses are artefacts of the r 1 datum: the mask drop (S1), the single-road share (S5) and the bridge spacing re-fit (S2). The two D5 misses are below the ratio's resolution, with a bounded, anchored loss (S6, S7). (b) remains the stop-rule outcome (A11.5). |

### A11.2 D3 restated (replaces the A7.2 D3 condition; rows and risk column as amended here)

A D3 row passes if it meets **D3-B** (Bridge rows) or **D3-F** (every other INT role), **and** its course meets **D3-Z**
(rows at body X < 38) or the far density bins (all other rows). Every threshold is the A7 value or tighter.

**D3-B, Bridge rows** (today 36 rows, z 10.16 / 11.00 / 11.72, body X < 38.0)
- **Field.** The Bridge roads of the same course that are parallel to the row within ±3° and overlap its projection by
  ≥ 0.20, after merging pieces whose perpendicular offsets lie within 0.02. Their offsets are chained outward from the
  row by consecutive gaps of 0.15–0.60.
  - The field needs ≥ 3 roads. A row with fewer FAILs; there is no fallback to the disc.
  - There is no E/mm filter. A filter lets a planted road drop out of its own field; the lead's first form did exactly
    that and read "no field" on its own plant.
- **Datum.** EPA = row E/mm ÷ the median consecutive gap of the field.
- **Reference.** The median EPA of every Bridge road ≥ 1.00 long at body X < 38 on the same course in the *other* kit.
  This covers untwinned rows.
- **Condition.** |EPA / ref − 1| ≤ **2.0 %**.
- **Today.** 36 / 36 pass, max 0.102 %. Course medians are 0.04892 / 0.04891 / 0.04890 (N15) and 0.04889 / 0.04889 /
  0.04890 (N12).

**D3-F, FVS and other INT rows** (today 163 rows: 4 near at z 12.08, 159 far)
- **Disc.** Radius **5.00** about the road midpoint, in the body frame.
- **What is summed.** The INT roads of the same course (Sparse infill, Internal solid infill, FVS, Bridge), each clipped
  geometrically to the disc minus every mask box active at the course's body Z. Each road's E is weighted by its clipped
  length fraction. This replaces the whole-road drop for this condition only.
- **Condition.** Within ±**2.0 %** of N12's same disc (threshold unchanged).
- **Why r 5.00.**
  - At r 1.00 one road carries 26–39 % of the disc, so the disc measures single-road swaps. The old C-D3 showed it cannot
    resolve its own plant.
  - ΔE is constant from r 1 to r 5 (S1, S3), so r 5 hides no excess.
  - Its resolution is stated and controlled: about 0.7 mm of one road (S5).
  - r 3.00 is rejected: z 12.08 reads +1.90 % there, a 0.10 knife-edge.
- **Today.** 163 / 163 pass, max 0.932 % (far), 0.876 % (near).

**D3-Z, near zone** (new; every course carrying a D3 row at body X < 38)
- **Measure.** The E sum of INT roads at body X < 38, clipped outside the active masks.
- **Condition.** Within ±**1.0 %** of N12, the same tolerance as the far density bins.
- **Today.** +0.291 / −0.158 / +0.393 / +0.048 %.

**Far density bins:** ±1 % as in A7 (PASS ≤ 0.001 %).

**Risk column (corrects A7).** None. The roads are internal.
- Bridge material per area is identical within ≤ 0.10 %.
- The worst net FVS excess is ≤ 0.017 mm of filament (0.041 mm³) per site.
- Per-road FVS swaps of ±3–15 % net to ≤ 0.93 % at r 5.
- The skin above is identical (SKIN PASS ≤ 0.0404).

### A11.3 D5 (iii) restated (i and ii unchanged)

(iii) passes if chain supported length ≥ 0.90 × N12 (unchanged), **or** all three of:

**(a) Applicability.** N12's chain supported length is < **20.0**. Below that, 0.10 × N12 < 2.00 and one island is
≥ 7 % of the support. This is the D4 precedent: the ratio is below resolution, so the leg holds only in that range.

**(b) Lost support ≤ 2.00.** Lost support is the summed length (0.05 sampling, A6 datum S6, whole chain) of N15
unsupported samples where N12 is supported. 2.00 is F9 (3)'s length cap for an unbacked run anchored at *one* end; lost
support that also meets (c) is strictly less exposed.

**(c) Stretches.** Every N15 unsupported stretch that contains lost samples is anchored at both ends and is ≤ N12's
longest unsupported stretch in the same ±5 window + 0.30. This is A7 (ii)'s local leg; the envelope alternative does not
apply here.

**Today.**
- **Run 3: PASS.** S12 8.266. Lost 1.343. Stretch 1.343, anchored, ≤ 2.229 + 0.30 = 2.529.
- **Run 5: PASS.** S12 9.549. Lost 1.597. Stretches 1.272 / 1.416 / 0.623, anchored, ≤ 3.152 + 0.30 = 3.452.
- **Runs 1, 2 and 4:** pass the ratio leg as before (run 1 0.935).

### A11.4 Controls (in the A11 disposition read; a control that finds no site is BROKEN)

| Control | Planted change | Required |
|---|---|---|
| **C-D3-B** (new) | +5 % E on the N15 z 10.16 (17.83, 3.35) Bridge road, uncompensated | EPA 0.04890 → 0.05134, +5.01 % against the N12 median → D3-B **FAIL** (lead measured, `field_a11.json`) |
| **C-D3-F-AREA** (replaces C-D3) | +5 % E on every INT road that intersects the r 5 disc of the z 42.56 (244.27, −7.81) FVS road | +4.869 % → D3-F **FAIL** |
| **C-D3-F-SEG** (new) | Duplicate a 1.00 piece of that road, centred on its midpoint (E 0.01862) | +2.766 % → D3-F **FAIL**. The 0.50 piece (+1.321 %) is recorded as the resolution (INFO, not a control). |
| **C-D3-Z** (new) | +2 % E on every N15 INT road at body X < 38 outside the masks on z 11.72 | Zone sum ≈ +2.40 % → D3-Z **FAIL** |
| **C-D5-III-B** (new) | Delete the support interface (the support course the S6 datum reads for z 3.20) under run 3's 1.537 island, (44.58, −1.25)→(43.23, −0.75) | Lost 1.343 + 1.537 = 2.880 > 2.00 and ratio 5.484 / 8.266 = 0.663 → D5 **FAIL** on (iii). (i) still passes (neighbouring islands 0.699 / 0.651). |
| **C-D5-III-C** (new) | Delete the support under run 3's 0.392 island, (235.40, 1.08)→(235.60, 0.86) | Merged stretch 1.890 + 0.392 + 1.343 = 3.625, anchored. (i) passes, (ii) passes by envelope (≤ 50.8), (b) passes (1.735 ≤ 2.00), ratio 0.802. (c) 3.625 > 2.529 → D5 **FAIL**, on (c) alone. |
| **S-D3-SELF** (new) | N12 against N12 | 0.000 on all 199 D3 rows, on D3-Z and on (iii) |
| **R-D3-LEAD** (reproduction, must PASS) | None | The implementation reproduces the lead's numbers: z 12.08 (21.49, 0.29) r 5 +0.876 ± 0.02 %; z 10.16 (17.83, 3.35) EPA +0.01 ± 0.05 %; D3-F max 0.932 ± 0.02 %; run 3 lost 1.343 ± 0.05. |
| **Retired** | C-D3 (+5 % on one road at r 1) | BROKEN: below resolution, +1.9 %. Not counted. |
| **Unchanged** | Every other A6 / A7 control, including C-D5 (run 1 travel → (i) FAIL) | As written |

### A11.5 Implementation, order, fallbacks and stop rule 9

**File.** `build/scripts/n15/a7_dispo.py`.
- Replace `d3_disc` with `d3_bridge_epa()`, `d3_disc_geo()` and `d3_zone()`.
- Add `d5_iii_alt()` in `Dispo.d5_row`.
- `classify` applies A11.2 and A11.3.
- Constants: `D3_R` 5.00, `D3_TOL` 0.02, `D3Z_TOL` 0.01, `D3B_PAR_DEG` 3.0, `D3B_GAP` (0.15, 0.60), `D3B_OV` 0.20,
  `D3B_MINF` 3, `D5_LOST_MAX` 2.00, `D5_ALT_S12` 20.0, `D5_PAD` 0.30.
- The lead's reference code is `rulings/a11/field_a11.py` (D3-B), `d3r_a11.py` (D3-F), `seg_a11.py` (D3-Z and the SEG
  plant) and `spot_a11.py` (D5). Port it rather than re-derive it.

**Order.**
1. Implement and record the new `a7_dispo.py` sha.
2. Re-run the disposition read on the existing P1F (no re-slice) into `build/kit/a11-dispo.log/.json`, together with every
   control above.
3. Acceptance drift cell: G-DRIFT-INT and G-SUP FAIL as written, accepted by A7.2 as amended here, with every row mapped
   and every condition met.
4. Pack (acceptance A13; P1F's member must be the exact G-code read here), then validation.

A10's order (run_c994 → lay_c, G1 only) runs in parallel. A9 and A10 touch only G1 and PJ-A15, so P1F is unaffected.

**Fallbacks.**
1. **A row misses D3-B, D3-F, D3-Z or restated D5:** the FAIL stands for that row. It is disclosed to the owner in the
   validation pack with site, value and risk.
2. **A control reads OK when it must fail, or is BROKEN:**
   - If the plant was not applied literally (road, site, E, as written above), correct the plant once.
   - Otherwise the D-item it guards is unproven, and its rows stand as a disclosed FAIL.
3. **R-D3-LEAD misses its tolerance:** this is an implementation error. Port the lead's function verbatim; this is not a
   ruling change.

**Stop rule 9.** A11 is the last change to any drift D-condition. After it, any drift miss goes to the owner as a
disclosed FAIL with measured rows, not to another DISPUTE. Fallback (b), the FAIL stands, is that outcome.

### A11.6 Cost and visible loss

**Cost.** Disposition reader only: no re-slice, no geometry and no setting change. All caps are unchanged.
- Kit F13 is 53:35:50 / 675.84 g / 667, against 54:34:31 / 680.37 g / 708 (headroom 0:58:41 / 4.53 g / 41).
- G1 and PJ-A15 follow A10.

**Visible loss.**
- **D3:** none. The roads are internal, and the skin is identical (≤ 0.0404).
- **D5, run 3:** 1.343 of aft lower-belly overhang wall loses the tree tips N12 had, at body (235.66–235.95, −0.38…0.79),
  Z 11.4.
- **D5, run 5:** 1.597 in total loses the same on the forward lower belly, at body X 31.3–38.7, Y −1.4…−3.7, Z 12.1. The
  loss lies inside the new stretches of 1.272 and 0.623 and the 1.416 stretch (grown by 0.097).
- **Bounds on both.** Each stretch is anchored at both ends and is no longer than N12's own stretches on the same chain
  (2.229 / 3.152). They are seen only from below. Droop is not measured; it is bounded by N12 practice, as for A7 D5
  run 1.

## Amendment 12: DISPUTE-14, G-WSTRUT (F11.1) and the R4 stay-crotch web. Datum fix with a pinned envelope; run_c994 stands

Lead, 1 Jan 2027, about 02:40. Append-only.

### A12.0 Lead evidence (`rulings/a12/wstrut_a12.py` → `.json`, `a12_wstrut_views.png`)

The check uses the same geometry as `gates_cad.py::wstrut_gate` (sha `a16c2d71…`): the body leg, white plus alloy, minus
the stay rod at r 0.53; stations every 0.10 from z 4.25 to `ramp_z0` 11.43. It reproduces the builder's numbers exactly.

| Build, unit | As written | With the pinned R4 envelope removed (A12.1) | Envelope fill in the model |
|---|---|---|---|
| run_b WR / WL | PASS, band 0.50 / 2.400 (5 stations) | PASS, 0.50 / 2.400 | 0.572 (rod and strut only) |
| **run_c994 WR / WL** | **FAIL, band 3.90 / 3.598 (20 stations)** | **PASS, 0.50 / 2.400. One section at every station; strut 2.100 × 2.100** | **1.000** |

**What the gate saw.** In a horizontal section the hull web adds two cheeks, one fore and one aft of the rod. Each runs
from the strut disc to the rod's tangent points, so the section's across dimension follows the rod lean: it grows by
0.093 per 0.10 (tan 42.9°) up to 3.598. These cheeks wrap the *rod root*.
- The strut inside r 1.05 stays 2.100 × 2.100.
- The outboard edge (y 32.19) and the fore-aft width (2.100) do not move.

**What the eye sees** (silhouettes with the rod present, body z 8.6–12.6, WR):
- **Side view (looking across):** identical, 9.4462 mm² for both run_b and run_c994.
- **Front view (looking fore-aft):** +0.201 mm² (11.961 → 12.162, +1.7 %). All of it is a triangle about 0.6 wide × 0.65
  tall at the apex of the stay/strut V (y 29.5–30.09, z 10.95–11.60). The cheeks are hidden behind the rod.

**Verdict on likeness.** The web does not thicken the strut in any view. It is a fillet at the rod root, the stay's
attachment lug that R4 accepted, and it stays inside the strut's 2.10 fore-aft width. F11.1's target was N12's symmetric
strut slab (3.620 × 2.525 at Z 7.75). That shape is still caught (A12.2, K1–K3).

### A12.1 Ruling: datum fix in `gates_cad.py::wstrut_gate` (thresholds unchanged)

1. **The question.** As written, the gate's stay-rod removal (r 0.53) does *not* cover the web. This ruling extends the
   exclusion to the web. Like the rod, the stay joint is not strut section. The gate's failure comes from the datum, not
   from the shape.
2. **The exclusion is pinned to the ruled numbers, not read from the build.** The builder's what-if takes `zw0`/`zw1`
   from `build.json`, so the gate would follow whatever web was built. That form is **rejected**. Use these constants in
   `gates_cad.py`:
   ```
   ZW0, ZW1, RC_W, RROD_W = 9.94, 11.60, 1.05, 0.525            # A10 final R4 form
   env = batch_hull([cyl_z(167.875, Ys, RC_W, ZW0, ZW1),
                     Manifold.cylinder(L, RROD_W, RROD_W, SEG).rotate((ang, 0, 0)).translate(a)
                       .trim_by_plane((0, 0, 1), ZW0).trim_by_plane((0, 0, -1), -ZW1)])
   leg_ns = leg - rod - (env - cyl_z(167.875, Ys, RC_W, ZW0 - 0.01, ZW1 + 0.01))
   ```
   Here `a`, `L` and `ang` are the stay axis the gate already uses.
3. **Assertion in the gate.** `build.json` must satisfy:
   - `upper.stay_web == {zw0: 9.94, zw1: 11.60}`;
   - `upper.stay.a` equals (167.875, ±31.14, 9.0527) within 0.001;
   - `upper.stay.b` equals (167.875, ±26.911, 13.60) within 0.001.

   Otherwise G-WSTRUT FAILs with "R4 web/stay not as ruled".
4. **Why this is sound.**
   - The envelope is 100 % solid in run_c994 (fill 1.000), so it can exclude only the ruled web.
   - Material outside it is read in full (K1–K6).
   - The fore-aft width is untouched.
   - Thresholds (2.10; 2.60 / 0.60), the station step, continuity and the door-root check are unchanged.
5. **F11.1 text reads:** "…the eye and root are excluded (OD ≥ 3.48); the side-stay rod (r 0.53) and the R4
   stay-crotch envelope outside the strut disc (A12.1) are excluded."
6. **The report line adds** "R4 envelope excluded (pinned 9.94–11.60)" and the as-written band (3.90 / 3.598) as INFO, so
   the exclusion's effect is visible.

### A12.2 Controls (run_c994 WR, read with the A12.1 gate; each must FAIL; lead-measured)

| Control | Plant | Lead reading |
|---|---|---|
| **K1 collar** (the builder's) | Ring r 1.20, z 10.20–11.00 | Band 3.50 / 2.400 (it merges with the gland band) → FAIL |
| **K2 outboard pad** | Box x ±0.50, y Ys + 0.90…+1.25 (0.20 proud), z 10.40–10.60 | Across 2.193, band 3.10 → FAIL |
| **K3 fore pad on the web** | Box x Xs + 0.95…+1.25, y Ys − 1.60…−0.60, z 10.40–10.90 | Fore-aft 2.30 / across 2.65, 2 sections → FAIL |
| **K4 web built low** | Web hull with zw0 9.54 | 3.90 / 3.788, 3 sections → FAIL |
| **K5 fat lug** | Web hull with the rod at r 0.725 | 3.90 / 4.177 → FAIL |
| **K6 one rung down** | Web hull with zw0 9.84 | 3.90 / 3.638, 3 sections → FAIL (the envelope does not stretch) |
| **K7 meta** | `build.json` `stay_web.zw0` 9.84, geometry unchanged | "not as ruled" → FAIL |
| **Unchanged** | N12 slab; 0.32 ligament; deleted spindle station | FAIL, as in F11.1 |
| **Positive** | run_b and run_c994 | Both read 0.50 / 2.400, WR = WL |

### A12.3 R4 disposition, G-CHROME fix, order, stop rule 10, cost and loss

**R4.** run_c994 (zw0 9.94) stands as the final form. A10 stop rule 8 does not fire, because G-WEB-R4 passes. run_b
(web-free) is not used.

**G-CHROME parse fix: accepted as a reader defect fix**, not a gate change. `gates_cad.json` is written with
`default=str`, so numpy bools arrive as the strings "True"/"False". `f2_gates.py` (`6540fb17…` → `49f0fb32…`) now reads
`ok in (True, "True")`.
- **Lead audit:** `f2_gates.py` is the only reader of `ok` from `gates_cad.json`. `assembly_a380.py` reads only `stops`.
- **Required:** re-run f2 on lay_c with `49f0fb32`, and list every verdict that differs from `6540fb17`. Only
  C-N12-LENGTHS may change (BROKEN → NEGATIVE CONTROL OK). Any change on the real build → DISPUTE.

**Order.**
1. Edit `wstrut_gate` as in A12.1 and record the new `gates_cad.py` sha.
2. Re-read G-WSTRUT, plus K1–K7 and the three F11.1 controls, on run_c994 (CAD only).
3. Update gates.log and REPORT.md.
4. Nothing is rebuilt or re-sliced: lay_c and kit/c994 stay as packed. PJ-A15 carries the same W STLs, so the same read
   covers it.
5. Go to REPORT.md and validation.

**Stop rule 10.** If the A12.1 read on run_c994 is not 0.50 / 2.400 with one section at every station on both WR and
WL, or any control K1–K7 reads PASS:
- G-WSTRUT W FAIL stands, and R4 goes to the owner.
- Recommended: run_c994, because the web is not visible as strut thickening (A12.0).
- Alternative: run_b, which carries the R4 F12 neck of 0.052–0.058 and the blob.
- No further G-WSTRUT reader change.

**Cost.** Reader only: no geometry, slice or setting change. All caps are unchanged from the lay_c record.

**Visible loss.** None. The web stays: +0.201 mm² in the front view at the V apex; the side view is identical.

## Amendment 13: owner input "check again with the boeing session" (747 C35 lesson). P1F belly finish: a modelled removable belly cradle, G-FINISH and G-CRADLE, and the PB-N15 proof (lead, 1 Jan 2027 03:13 EET)

**Input.** The owner wrote "check again with the boeing session, there were some new learnings". This is
`aircraft-experts/LESSONS.md:185-189` (747 C35):
- digital support gates are not finish tests;
- C34 printed ribbed, unfused wing undersides and a ridged belly after a proximity sag screen had passed it.

This input is newer than F9, F11.3, F13 and stop rules 5 and 9. It binds over them only where this amendment says so.

### A13.0 Evidence and spot-checks

**The audit.**
- File: `n15/finish/audit-a380.txt` (challenger, read-only).
- Packed kit c994: sha 0f59a6b4…. P1F member: a691d6bc….
- Calibrated on two physical 747 prints: C34 failed wing, 70.39 mm whole-bead air; P5 good nose, 0 whole-width and A45 0.088.

**My independent reader.** `rulings/a13/finish_a13.py` → `finish_a13.json`.
- Arcs are chorded at 0.10.
- Whole-bead air: the bead disk has no backing road whose top lies 0.00–0.25 below the bead bottom. The bed does not count.

| Witness (c994 P1F) | Lines | Role, width | Road length | Whole-bead air (mine) | Support-backed | Audit | Agreement |
|---|---|---|---|---|---|---|---|
| Keel ring Z 0.56 | 62310–62397 | Overhang wall, 0.42 | 141.83 | **141.83** (100 %) | 0 % | 141.83 | exact |
| Keel bridge Z 0.32 | 27121–27127 | Bridge, 0.434 | 42.40 | **40.75** | 0 % | 41.03 | −0.7 % |
| Fore barrel Z 3.08 | 385393–385406 | Overhang wall, 0.42 | 48.60 | **48.27** | 0.6 % | 46.40 | +4 % (chord and buffer) |
| Rear belly Z 2.24 | 293694–293710 | Overhang wall, 0.42 | 22.49 | **21.60** | 3.8 % | 21.17 | +2 % |

Witness locations (body frame):
- Keel ring: X 129.4–198.2, |Y| ≤ 5.37. It starts and ends at (167.69, +5.89).
- Fore barrel: (51.08, 2.41) → (99.05, 4.88).
- Rear belly: (224.61, −2.65) → (204.60, −10.07).

**Mechanism.** From my reader and `rulings/a13/cradle_a13.py` → `cradle_a13.json`:
- The model footprint in the keel window grows 93.3 → 329.8 → 478.1 → 628.9 → 763.4 mm² at Z 0.20 / 0.32 / 0.44 / 0.56 / 0.68. Each 0.12 course steps out 0.4–4 mm.
- Tree support in that window is 743 / 218 / 140 / 67 / 43 mm of road at the same Z, with none under the witness rings.
- Interface hit is I 4.8–6.9 % at pitch 0.894 (audit).
- The fore barrel is a cylinder bottom lying parallel to the bed at print Z ≈ 2.5. One course (Z 2.60) adds a 130.9 mm² shelf.

**Shallow-shelf plan.** This is the cradle domain Ω (A13.1): slope ≤ 25°, S ≥ 0.44, |Y| ≤ 19, receivers excluded.

| Region | Body X | Plan mm² | Envelope bed → S − 0.24, mm³ |
|---|---|---|---|
| Chin | 45–53 | 89.7 | 610.8 |
| Fore barrel | 53–115 | 517.2 | 1233.9 |
| Keel | 115–205 | 925.5 | 910.2 |
| Rear | 205–232 | 370.1 | 680.0 |
| **Ω total** | 45–232 | **1902.5** | **3434.9** (4.33 g if solid) |
| Aft (not in Ω) | 232–257.3 | 132.9 | 574.9; A45-like 12.0 only |

Two keel shelves cannot be reached at a 0.24 gap: Z 0.32 (199.71 mm²) and Z 0.44 (123.31 mm²), 323.0 mm² in total.

**Verdict on the audit.** Confirmed: the P1F belly is HIGH. G-SAG (1.20 / 2.00), F9 and A6.2 G-SUP all passed or were
dispositioned on this same stream, so they measure proximity, not fusion. The lesson is accepted.

### A13.1 The P1F change: a modelled removable belly cradle

**Decision.** Back the shallow belly with a modelled, removable, white cradle under the skin, at a fixed 0.24 air gap.
There is no slicer-setting change and no aircraft geometry change.

**File and function.**
- New: `scripts/n15/p1f_cradle.py::belly_cradle(src, dst)`. It runs on the output of `p1f_mouths.py::mouths()` and
  writes the parts through `p1f_mouths.add_parts()`, as the F8 pad parts do.
- Slice through `scripts/n15/slice_a380.py` with the per-part overrides below.
- Placement is unchanged (`FORE` place, ROT, OFF).

**Geometry.** Print frame; print Z = body Z − 8.2752075.
1. **S(x, y)** is the lowest Z of the MERIDIAN380-fore mesh as packed in c994 (source `build/p1f/m-padp/fore.3mf`, the mesh
   G-LOCAL-N protects), ray-cast on a 0.05 grid.
2. **Ω (plan)** is body X 45.0–232.0 with |body Y| ≤ 19.0, 0.44 ≤ S ≤ 8.00 and |∇S| ≤ 0.4663 (25°), minus:
   - (a) every skin opening ⊕ 0.50. An opening is where the first ray hit is not the outer skin, or where S jumps by more
     than 0.50 within 0.20. This includes the stand socket (X 166.9–180.2, |Y| ≤ 2.6) and the B receivers (X 180.7–189.5,
     |Y| 10.77–14.93).
   - (b) every plan point within 1.00 of skin that is T1 or T2 at heights ≤ S + 0.50. The cradle backs only white skin,
     which keeps it off the livery edges.
   - (c) F8 m1–m3 and the nose box, each ⊕ 1.00. No overlap is expected; this is stated for completeness. J1
     (X ≥ 258.3) is excluded by the X bound.

   Then open Ω by 0.60 (erode, then dilate) and drop components smaller than 4.0 mm².
3. **Solid** = {(x, y, z): (x, y) ∈ Ω, 0 ≤ z ≤ S(x, y) − 0.24}. Offset vertically, not along the normal.
   - On the 0.12 mid-layer grid this always leaves exactly two empty courses. If S = m_j + δ with 0 ≤ δ < 0.12, the
     aircraft starts at course j + 1 and the cradle ends at course j − 2.
   - S ≥ 0.44 keeps the cradle top ≥ 0.20 (at least one course). Checked on the real grid: course 1 runs 0–0.20,
     mid 0.10. For 0.44 ≤ S < 0.50 the cradle is course 1 alone (top 0.20) and the aircraft starts at course 4
     (bottom 0.44), so the gap is 0.24.
   - **Lateral air.** The contours S = z and S = z + 0.24 are 0.24 / |∇S| apart, which is ≥ 0.515 at 25°. That leaves
     margin over G-CRADLE (2).
4. **Parts.** One normal part of the object MERIDIAN380-fore per connected component, named `Belly-cradle-<n>` in body-X
   order.
5. **Per-part settings.**
   - Filament slot 1 (T0 white).
   - wall_loops 1; sparse_infill_density 10 % (the plate's pattern).
   - top_shell_layers 3, top_shell_thickness 0; bottom_shell_layers 1; ironing off.

   Nothing else changes. The process and the object overrides stay byte-identical: tree(auto), top_z 0.24,
   on_build_plate_only 1, threshold 20, interface spacing 0.5, brim outer 5, elephant foot 0.05.

**Why a part, not an object.** The tree solver treats a part as the object's own obstacle, and on_build_plate_only 1 then
removes every branch that would land on it. No support can enter the gap or collide with the cradle. A separate object is
invisible to the fore object's solver.

**Removal.** Lift the fuselage straight up out of the cradle, then peel the cradle and brim off the plate. No cradle point
lies above any aircraft point (G-CRADLE (3)).

**Rejected, with numbers.**
- **A 0.10 band.**
  - A 0.10 course shrinks each step by only 17 % against 0.12. On the keel's 0.4–4 mm steps, whole-bead air persists.
  - The 747 C35 0.10 band, with dense interface, still read 102.64 mm of whole-width air.
  - It re-deposits every permanent road in its Z range, so G-DRIFT-SKIN identity is lost.
  - It costs +11–23 min (audit) against 16:41 of P1F headroom, missing by up to 6:19, and adds 0–4 changes above Z 3.80.
- **Support-setting changes** (interface spacing 0, 3 top layers, threshold, enforcers). They re-route the tree across the
  whole object (A6: 265564 re-routed roads), and C35 shows the result is still unfused. Tree(auto) places I 4.8–6.9 %
  under thin shelves.
- **Reorientation.** 263.58 tall, 7.58 over the P2S Z, with a proxy of ≥ 2044 colour changes.
- **Belly planing or any skin edit.** F12, and likeness: the real belly is round.
- **Audit C05 lanes as the primary fix.** They cover about 430–634 mm² of a 1902.5 mm² shallow plan, so sparse holes could
  pass by moving one witness. They are kept as cost fallback (d3).

### A13.2 New gates

**G-FINISH (P1F, binding).**

*Reader.* The audit pipeline copied into `build/finish/`: `n15/finish/a380.py` (sha 3bade372…), `verify.py` (27b75e20…),
`exact.py` and `measure.py`. Only these edits are allowed:
- (i) kit path, SHA and SOURCES become CLI inputs;
- (ii) cradle roads (A13.3) join the existing "separately classified removable backing" class, as the P1F mouth pads do;
- (iii) rows are split at Z < 0.56 / ≥ 0.56.

No metric, grid or window changes. Record both shas.

*Calibration.* On c994 P1F the reader must reproduce the audit rows within ±0.01; otherwise it is an implementation error:
- whole-bead air: keel 141.83, fore 46.40, rear 21.17, chin 9.86;
- A45 CAD-open at .095: keel 599.19 (196.04 / 100.47 / 86.34 at Z 0.32 / 0.44 / 0.56), fore 152.54, rear 132.46;
- C34 70.39 and P5 0.

*Scope.* P1F audit regions chin, fore barrel, keel, rear, fairing cheeks and sides/livery, at print Z ≥ 0.56. "Exposed"
means outside the audit masks and open-down by verify.py's 9-probe test. Z 0.32 and 0.44 are reported as INFO and stay
under F9.

*Passes when:*
1. **Length.** The longest continuous whole-bead air on any exposed permanent road is ≤ 10.0 mm in every region.
   c994 reads 141.83 keel, 46.40 fore, 21.17 rear, 9.86 chin and 2.76 cheeks.
2. **A45.** A45 CAD-open (.095, --surface) at Z ≥ 0.56 is ≤ max(0.10 × the c994 value at Z ≥ 0.56, 15.0 mm²) in each of
   chin, fore, keel and rear:
   - keel ≤ 30.27 (c994 302.68);
   - fore ≤ 15.25 (152.54);
   - rear ≤ 15.00 (132.46);
   - chin ≤ 15.00.

   Cheeks and sides are INFO: they are outside Ω and MED.
3. **N45.** N45 at Z ≥ 0.56 is ≤ max(floor(0.10 × the c994 value at Z ≥ 0.56), 5) in each of chin, fore, keel and rear.
   The builder records the c994 Z ≥ 0.56 baselines from the calibrated reader before reading the A13 slice.
4. **Footprint (anti-deletion).** Per region and course, the permanent first-deposition footprint F is within ±0.5 % of
   c994's.
5. **Input identity.** The P1F read is the A13 packed member, with its SHA and source project. The reader refuses c994
   (a691d6bc…) and N12 (669ed9a8…).

*Kit-wide (INFO, one read of the packed A13 kit).* Rule (1) on every other plate must stay ≤ 10.0. c994 reads P1A 8.03,
tailcone 5.80, APU 3.94, P2 3.91, G1 2.38, P3 visible fan 0.58 and STAND 0. Those members are byte-identical, so any
change is a pack error.

**G-CRADLE (P1F, binding).** Cradle roads are classified as in A13.3.
1. **Gap.** Take every 0.10 sample of a permanent road at Z ≥ 0.56 whose bead overlaps a cradle road in plan by ≥ 0.5 w.
   The highest cradle road below it has top = bead bottom − 0.24 ± 0.005, and no cradle-road top lies in
   (bead bottom − 0.235, bead bottom].
2. **Lateral.** On every course, the edge-to-edge air between cradle and permanent capsules is ≥ 0.30. A road that lies
   only partly inside the cradle section ⊕ 0.25 fails.
3. **Trap.** No permanent road lies on a lower course than a cradle road that it overlaps in plan.
4. **Colour and changes.** Every cradle road is T0, and P1F changes stay at 191 (as c994).
5. **Shape.** Every cradle section on every course survives a 0.60 inward offset (width ≥ 1.20), and no component is
   smaller than 4.0 mm².

**Controls.** Each must FAIL the named check. A control that finds no site is BROKEN. If the plant was not applied
literally, correct it once; otherwise the check it guards stands as a disclosed FAIL.

| Control | Plant | Must fail |
|---|---|---|
| C-FIN-BASE | c994 P1F, no cradle | G-FINISH (1): keel 141.83 (also the calibration) |
| C-FIN-STALE | c994 (a691d6bc…) or N12 (669ed9a8…) P1F, labelled as A13 | G-FINISH (5) |
| C-FIN-SHIFT | A13 stream: translate the cradle roads of the +Y half of the keel cradle by +0.60 body Y | G-FINISH (1) or (2) on the keel |
| C-FIN-HOLE | delete the cradle roads within 1.0 (plan) of the c994 keel Z 0.56 witness ring | G-FINISH (1) |
| C-FIN-SPARSE | replace each cradle top course with 0.42 lines at 0.894 pitch, parallel to body X, at the same tops | G-FINISH (1) or (2) |
| C-FIN-GAP36 | remove the top course of every cradle part (gap 0.36) | G-FINISH (1) and G-CRADLE (1) |
| C-FIN-GAP12 | copy every cradle top course 0.12 higher (gap 0.12) | G-CRADLE (1) |
| C-FIN-CLIP | delete the middle 26.0 mm of the keel Z 0.56 ring in the A13 stream | G-FINISH (4) |
| C-CRADLE-LAT | move one 5 mm cradle road 0.40 towards the aircraft on its course | G-CRADLE (2) |
| C-CRADLE-TRAP | plant a 5 mm permanent-role road 0.12 below a cradle top road | G-CRADLE (3) |
| C-CRADLE-T1 | set the tool of one cradle road to T1 in the parsed road table | G-CRADLE (4) |

### A13.3 G-SUP, G-DRIFT and the N12 comparisons

1. **Classification.** This is an input, not a metric change.
   - A road is a cradle road if and only if every 0.05 sample lies within the Belly-cradle section at the course
     mid-height ⊕ 0.25. The builder exports the part meshes with the project and records their sha.
   - Every reader treats cradle roads as class **SUP-R** (removable support). The top course of each cradle column (the
     course directly under the 0.24 gap) counts as Support interface; the rest count as Support.
   - No aircraft road can be reclassified, because G-CRADLE (2) fails any road that straddles the section.
   - Brim samples within 6.0 (plan) of a cradle first-course road, and farther than 2.0 from every permanent first-course
     road, are SUP-R in both streams (N15 and N12). The cradle islands clip the object brim there by design. Every other
     brim sample stays SKIN, including the keel brim within 2.0 that F9 relies on.
2. **G-DRIFT-SKIN** is unchanged: 0.050 / 0.002. The metric code in `drift_a6.py` stays frozen at sha 85979653; only the
   classification input is added. It must PASS on the whole plate, because the mesh is unchanged.
3. **G-DRIFT-INT** is unchanged. Rows map to D1–D3 as amended by A11.
4. **G-SUP.**
   - (1) Settings must PASS. Part region keys are not support keys; list them as INFO.
   - (2)–(4): rows whose road midpoint lies in Ω ⊕ 3.0 (plan) at print Z ≤ 8.50 map to the new item **D7**. All other rows
     map to D4–D6 as amended by A11.
5. **D7, the A13 cradle zone.**
   - Condition: G-FINISH (1)–(5) and G-CRADLE (1)–(5) PASS, and the support E total outside Ω ⊕ 3.0 is within ±2 % of
     N12's total outside the same zone.
   - Risk: none added. The cradle replaces the tree there, and G-FINISH proves the backing. That is a stricter test than
     G-SUP (2): whole-bead air against proximity within 0.30.
6. **N12 comparisons** read permanent roads only. N12 has no cradle.
7. **Stop rules 5 and 9.** A13 admits exactly two changes, the classification input (item 1) and D7, because the owner's
   request came later. D1–D6 conditions and every metric are unchanged. Stop rules 5 and 9 stay in force for D1–D7 after
   A13. A row outside the zone that misses its D-condition is a disclosed FAIL to the owner (stop rule 9), not a new
   DISPUTE.

**Controls (must fail).**
- **C-D7-OUT.** Remove the support-interface roads under D5 run 5 (body X 31.3–38.7, Y −1.4…−3.7, print Z 3.92, outside
  Ω ⊕ 3.0). The row must not map to D7: it maps to D5 and misses, or it is off-list.
- **C-D7-FUNC.** The C-FIN-SHIFT stream must fail D7's condition.
- **C-CLASS-SKIN.** Move one permanent Outer-wall road within 1.0 of a cradle part by 0.06 along its normal. G-DRIFT-SKIN
  must FAIL: the classification must not swallow it.
- **C-CLASS-BRIM.** Move one keel brim road within 2.0 of the keel first course by 0.06. G-DRIFT-SKIN must FAIL.

Every existing drift and G-SUP control runs again.

### A13.4 PB-N15 proof coupon: a proof plate, printed before P1F

**What.** Cut segments of the A13 P1F project (aircraft and cradle) with the same recipe: process, object overrides, the
0.20 + 0.12 grid, tree(auto), T0 only (any T1/T2 volume in a cut prints in T0), no prime tower, 0 changes.

| Segment | Cut (body frame, print Z ≤ 6.00) | Cradle | Bed placement |
|---|---|---|---|
| K1 | X 152.0–182.0, \|Y\| ≤ 9.0 | gap 0.24 (production) | exact P1F XY and rotation |
| K0 | same as K1 | none (baseline) | translated |
| K2 | same as K1 | gap 0.12: top S − 0.12 on Ω with S ≥ 0.28 and \|∇S\| ≤ 0.40 (21.8°, so lateral air ≥ 0.30). A first-course strip also backs the Z 0.44 keel course. | translated |
| F1 | X 66.0–96.0, \|Y\| ≤ 9.0 | gap 0.24 | exact P1F XY and rotation |

Built by `p1f_cradle.py::proof_coupon()`; plate by the new `layout_a380.py::proof_plate()`.

**Gates.**
- **G-PB-IDENT.**
  - Skin roads (Outer and Overhang wall, Bridge, Bottom surface) at print Z ≤ 6.00 and ≥ 3.00 from every cut plane:
    point-sampled H ≤ 0.050 against P1F. The reference is c994 for K0 and A13 for K1, K2 and F1, after removing the
    K0/K2 translation.
  - Cradle roads on K1 and F1: H ≤ 0.050 against the A13 P1F cradle.
- **G-FINISH (1)** reads ≤ 10.0 on K1 and F1. K0 must FAIL (1); this is the built-in baseline control.
- **G-CRADLE (1)** reads 0.12 ± 0.005 on K2.
- **Control.** A K1 cut from a mesh shifted 0.10 must fail G-PB-IDENT.

**Limits.** ≤ 1:30:00 / 15.00 g / 0 changes. If PB-N15 is over, drop K2 first and disclose it; fallback (c) then needs its
own coupon.

**Packing.**
- Plate 7, "PB-N15: print before P1F", in the same `.gcode.3mf`.
- Capped separately and outside the F13 kit totals (747 PB-C35 precedent).
- A5.3's "6 G-code members" becomes 6 kit members + 1 proof member.

**Physical gate.**
1. Print G1 first (A5), then PB-N15.
2. Remove the cradles by hand.
3. Photograph each segment's underside under raking light, from the same angle: K0, K1, K2, F1.

P1F stays physically NOT PASS, and the owner does not start it, until the photos show, on K1 and F1:
- (i) adjacent roads fused, with no open line or rib on the shelves at Z ≥ 0.56;
- (ii) a visible improvement over K0;
- (iii) the cradle came off by hand, without tools and without tearing, leaving no strand ≥ 0.5 mm on the skin.

P1A, P2, P3 and STAND may print in the meantime.

**Disclosed scope.** PB-N15 proves the keel (X 152–182) and the fore barrel (X 66–96) only. The chin (X 45–53) and rear
(X 205–232) cradles use the same recipe but are not proven by a print.

### A13.5 MED items: no change, inspection only

| Item | c994 | Disposition |
|---|---|---|
| Chin, X 45–53 | 9.86 @3.32; A45 62.25 | Inside Ω: backed by the cradle; G-FINISH (1)–(3) bind |
| Fairing cheeks | 2.76 whole @3.68; A45 25.91 | T2 and \|Y\| ≥ 18, so outside Ω. G-FINISH (1) binds (≤ 10); A45 is INFO. Inspect on the P1F print |
| P1A aft lower side | 8.03 @23.84 (311.8, −7.3) | No change: the member is frozen and the issue is local and < 10. Inspect |
| P1A tailcone / APU | 5.80 @21.20 / 3.94 @23.72 | No change. Inspect |
| P2 wings and stabilizers | ≤ 2.75 wing, 3.91 stab; already root-down | No change. Inspect Z 53.36 and the tips at 176.60 |
| P3 fans | occluded; visible whole-width ≤ 0.58 | No change. Inspect one inlet with the starter removed |
| G1 N yoke/axle | 2.38 @2.72 | No change (G1 lay_c frozen). Inspect after stock removal |
| STAND | 0 | None |

These inspections join the physical list. None of them blocks P1F.

### A13.6 Cost and caps

| Item | Time | Grams | Changes |
|---|---|---|---|
| P1F c994 | 21:41:37 | 240.82 | 191 |
| + cradle (top ≈ 0.69 cm³, one wall ≈ 0.35, 10 % sparse ≈ 0.24, so ≈ 1.60 g) + brim ≤ 0.40 g − trees removed under Ω | +0:06 to +0:12 | +1.2 to +2.0 | 0 |
| P1F estimate | 21:48–21:54 | 242.0–242.8 | 191 |
| **P1F limit (ruled)** | 21:58:18 (unchanged) | **244.66** (was 242.66) | 197 (unchanged) |
| Kit estimate | 53:42–53:48 | 677.1–677.9 | 667 |
| Kit limit | 54:34:31 (unchanged) | 680.37 (unchanged) | 708 (unchanged) |
| PB-N15 (separate, outside F13) | ≤ 1:30:00 | ≤ 15.00 | 0 |
| Owner caps | 68:00:00 | 920 | 800 (unchanged) |

**Explicit cap change.** The P1F grams limit rises by 2.00 g, to 244.66 g.
- Reason: the owner's later finish input needs removable backing that F13 did not foresee. The cradle is removable
  material, not model.
- The kit limit of 680.37 g absorbs it: c994's 675.85 + ≤ 3.84 = ≤ 679.69.
- F13's "never a cap change" is superseded for this one line only.
- The F13 controls run again at the new limit: +1 s, +0.01 g or +1 transition over any limit fails.

### A13.7 Fallbacks, stop rule 11 and order

**Fallbacks.** Take them in this order, one slice each, each disclosed.
- **(a) Construction.** Applies if BBS merges the parts with the aircraft, drops the per-part settings (including in the
  GUI witness), or lets support enter the cradle.
  - Make the cradle a separate object `Belly-cradle` (F8 m2 precedent), plus one support-blocker modifier on
    MERIDIAN380-fore = Ω ⊕ 0.50 × print Z 0–8.50.
  - G-CRADLE gains (6): support ∩ cradle, with air ≥ 0.30 on every course.
- **(b) Digital residue.** Applies if G-FINISH (1)–(3) fails only at the edges of Ω. Raise the slope bound from 25° to
  30° and cut the opening from 0.60 to 0.45 (width ≥ 0.90). One try. G-CRADLE (5) follows the construction and reads
  ≥ 0.90; that is still above the owner's 0.45 feature floor. Lateral air at 30° is 0.24 / 0.577 = 0.416 ≥ 0.30, so
  G-CRADLE (2) is unchanged.
- **(c) Physical.** Applies if PB-N15 K1 or F1 fails and K2 passes.
  - Use gap 0.12 for the whole cradle, on the K2 domain: top S − 0.12, S ≥ 0.28, |∇S| ≤ 0.40. The G-CRADLE (1) target
    becomes 0.12 ± 0.005. G-CRADLE (2) stays at 0.30, and the G-FINISH window is unchanged.
  - If K1/F1 and K2 all fail, apply stop rule 11.
- **(d) Cost.** Applies if P1F goes over 21:58:18 or 244.66 g. G-FINISH must still pass after each step.
  - (d1) Cradle sparse from 10 % to 5 %.
  - (d2) Top shells from 3 to 2.
  - (d3) Trim Ω to ⊕ 2.0 of the c994 whole-bead-air and A45 capsules at Z ≥ 0.56 (the audit C05 lanes).
- **(e) DISPUTE.** One question, with the numbers.

**Stop rule 11.**
- A13 allows at most three P1F slices (the primary and two fallbacks) and one PB-N15 print.
- Stop if G-FINISH or G-CRADLE still fails, or if K1, F1 and K2 all fail physically. The owner then chooses between:
  - (i) P1F as c994, with the belly finish disclosed (keel 141.83, fore 46.40, rear 21.17);
  - (ii) a new design approach, ruled then (for example a split belly).
- No G-FINISH threshold, window or reader change is allowed.

**Order.** The builder finishes A12 and the queue first. Validation stays held.
1. Run `belly_cradle()` and export the cradle meshes. G-LOCAL-N must read 0/0 (the aircraft mesh is unchanged).
2. Re-slice P1F only (Studio 02.09.01.70, the F10 recipe plus the part overrides). Every other member is copied byte for
   byte.
3. Run the P1F gates:
   - F5 / G-LOCAL-N;
   - F8 G-MOUTH and G-SPAR-CLEAR;
   - F9 G-NEARBED;
   - G-SAG;
   - G-CRADLE;
   - G-FINISH, with the calibration and every control;
   - F11.3 drift (SKIN, INT, SUP), the A11 disposition and D7, with their controls;
   - F13.
4. F10: build the P1F editable project with the cradle parts, and redo the isolated GUI witness on it. The part overrides
   must survive a GUI open.
5. PB-N15: build, slice, then G-PB-IDENT, G-FINISH on the segments, and the limits.
6. Pack 6 + 1 (the A13 inventory) and re-read every gate from the packed file. README print order: G1 → PB-N15 → photos
   → P1F.
7. Validation.

### Acceptance and physical-list changes

- **New line A14, belly finish (A13).** G-FINISH (1)–(5), G-CRADLE (1)–(5), D7 and G-PB-IDENT. Controls: the 11 in A13.2,
  plus C-D7-OUT, C-D7-FUNC, C-CLASS-SKIN and C-CLASS-BRIM.
- **A11 line.** The text is unchanged. Cradle roads and the cradle-clipped brim are SUP-R.
- **A12 line.** The P1F limit is 244.66 g.
- **A13 line (packed delivery).** 6 kit members + PB-N15. New control that must fail: PB-N15 omitted. Including PJ-A15
  still fails.
- **Physical list additions.**
  - The PB-N15 photos pass; this gates P1F.
  - The P1F cradle lifts off by hand.
  - P1F belly photos after removal: keel, fore, rear and chin.
  - The A13.5 inspection points.

### Visible loss

- **Aircraft:** none. There is no permanent geometry change, and the skin roads are identical under G-DRIFT-SKIN
  (0.050 / 0.002).
- **Remaining and disclosed:** the keel courses at Z 0.32 and 0.44 cannot be backed at a 0.24 gap.
  - They cover 323.0 mm² of shelf.
  - Whole-bead witnesses: 62.13 @0.32 and 128.22 / 125.53 @0.44.
  - The bed bounds their droop (≤ 0.20 / 0.32), and they are seen only from directly below.
  - K2 tests backing Z 0.44 at 0.12.
- **Owner effort:** one proof print of about 1 h before P1F, and one extra removal step: lifting the fuselage out of the
  cradle.

## Amendment 14: DISPUTE-15. The G-CRADLE (5) datum, the G-CRADLE (1) reading, the Ω deviation and the slice count (lead, 1 Jan 2027 04:30 EET)

Inputs:
- `build/DISPUTE-15.md` (84 lines);
- `p1f/a13-cradle/cradle.json` (sha 2ac77f0e…; p1f_cradle.py 9756d6aa…);
- slice 1 `p1f/a13-slice/fore.gcode.3mf` (plate_1 G-code 4d9b2909…);
- `finish/a13-s1/gate.log`, `finish/diag/where-a13.txt` and `where-c994.txt` (DIAGDONE);
- `kit/a13pre/pack.log`.

Lead evidence is in `rulings/a14/`: `cradle_tip_a14.py/.json`, `tipprint_a14.py/.json`, `contour_a14.py/.json`,
`contour_sites_a14.py`, `intrude_a14.py/.json` and `intrude_sites_a14.py/.json`.

### A14.0 Evidence and spot-checks

**1. Builder's CAD numbers: reproduced.** Ω 3458.18 mm², solid 6180.9 mm³, 41 courses (print Z 0–5.00), CAD lateral
minimum 0.539.

**2. Nesting (lead, cradle_tip_a14.json).**
- area(sec_k − sec_{k−1}) ≤ 0.0031 mm² on every course; the maximum is at k 29.
- No cradle course overhangs the one below, so the stack is self-supporting.

**3. Where the (5) failures come from: the 25° wedge.**
- The solid's top follows the skin; its outer face is vertical at Ω's 25° edge.
- Its top 1.20 × tan 25° = 0.56 mm (5 courses) is therefore narrower than 1.20 by construction.
- Per course, the dead part (the area lost to the 0.60 opening, with the footprint's raster residue of dead(sec_1) ⊕ 0.025
  removed) lies within open_0.60(sec_{k−J}) ⊕ 0.025 with J ≤ 5 on all 41 courses:

  | k | 2–7 | 8 | 9–10 | 11 | 12–16 | 17 | 18 | 19 | 20–40 | 41 |
  |---|---|---|---|---|---|---|---|---|---|---|
  | J | 1 | 2 | 3 | 2 | 1 | 2 | 3 | 4 | 5 | 1 |

- J = 5 on k 20–40 equals the wedge prediction ceil(1.20 × 0.4663 / 0.12) = ceil(4.66) = 5.
- Every thin tip is at most 5 courses (0.60) tall and stands on a course at least 1.20 wide.

**4. Fin control (lead, the same reader).**
- Plant: carve the cradle at body X 70–76, +Y, from course 11 up, leaving a 0.60 rim wall.
- Result: J 1…5 on k 11–15, then 6 (k 16), 7 (k 17), and no supporting course for k ≥ 18.
- The real failure, a free-standing thin wall, is caught.

**5. Deposition on slice 1 (tipprint_a14.json).**
- Cradle roads of the same course cover the dead bands:
  - k 17–38: 0.907–0.998;
  - k 39: 0.838 of 2.26 mm²;
  - k 40: 0.767 of 0.72 mm²;
  - k 41: 0.006 mm², dropped.
- Roles: Outer wall, Gap infill, Internal solid.
- The tips print and are neither lost nor floating.

**6. Aircraft bead over cradle, one and two courses below (intrude_a14.json, intrude_sites_a14.json).**
- Intrusion = w/2 − (centreline distance to the cradle-capsule union).
- Against cradle course j−1 (top = bead bottom): 0 intrusions on every course.
- Against cradle course j−2 (top = bead bottom − 0.12), 3553 samples:

  | Statistic | Value |
  |---|---|
  | p50 / p95 / p99 | 0.0086 / 0.055 / 0.119 |
  | max | 0.1657 (k 37, line 447705, rear X 222.7–223.6) |
  | > 0.05 | 185 |
  | > 0.10 | 96 |
  | ≥ 0.209 (half a bead) | 0 |
  | bead centrelines over the j−2 cradle | 0 |

- Sites over 0.05 lie at |Y| ≥ 5.64, on the Ω rim.
- By region (> 0.10 / max): chin 5 / 0.126, fore 42 / 0.152, keel 28 / 0.124, rear 21 / 0.166.
- Inside the PB-N15 cuts:
  - K1: 87 sites, max 0.0196;
  - F1: 74 sites, 4 over 0.10, max 0.117.
- Cause: the bead at course j and the cradle at course j−2 are bounded by the same contour S = m_j. Their edges abut, and
  only raster and mid-plane residue (≤ 0.166) overlaps. Under the overhanging part of the bead, the highest cradle is
  course j−3, which gives exactly 0.24.

**7. Cost on slice 1 (G-code header, pack.log line 8).**
- P1F: 21:34:09 / 242.38 g (210.03 + 16.36 + 15.99) / 191 changes, against c994's 21:41:37 / 240.82 / 191.
  - That is −0:07:28 (the trees under Ω are gone) and +1.56 g.
- Pre-pack kit 84140ee4: 53.48 h / 677.41 g / 667.

**8. Slice-1 G-FINISH (gate.log 04:06) and the builder's diagnosis (where-*.txt, DIAGDONE).**
- FAIL:
  - (1) keel 18.07 @Z 0.56;
  - (2) chin 48.40 / 15, rear 31.59 / 15;
  - (3) chin 110 / 15, keel 43 / 40, rear 76 / 34;
  - (4) 10 cells, worst 0.1536 against 0.16 mm² at Z 23.48.
- Inside Ω the cradle works (c994 → A13):

  | Region | A45 .095 mm² | N45 runs |
  |---|---|---|
  | keel | 285.9 → 8.4 | 392 → 24 |
  | fore | 147.98 → 0.88 | 185 → 8 |
  | rear | 103.79 → 2.13 | 291 → 14 |
  | chin | 15.88 → 0.08 | 42 → 0 |

- The residue is in classes the A13.1 construction never covered, and it is unchanged from c994 (A45 mm², N45 runs):

  | Class | c994 A45 | A13 A45 | A13 N45 runs |
  |---|---|---|---|
  | chin, outside X 45–232 | 45.2 | 48.32 | 110 |
  | rear, outside X 45–232 | 28.67 | 29.46 | 62 |
  | keel, S band 0.34–0.44 | 16.54 | 16.54 | 16 |

- The slope/opening class, which fallback (b) addresses, holds only 0.18 (keel) + 4.27 (fore) mm².

### A14.1 Decisions

**(A), in substance. The A13.1 solid binds unchanged: no geometry change and no re-slice.**
- G-CRADLE (5) as written in A13.2 is not FAIL-dispositioned. It was a lead specification error.
  - Its per-course datum (every section survives 0.60 on its own) contradicts A13.1 step 3. A vertical offset of a ≤ 25°
    skin, bounded by a vertical face at Ω's edge, must taper over its top 0.56.
  - The same holds for any skin-following cradle, and for BBS's own support on slopes.
- The gate's intent stays:
  - the cradle prints: every course stands on the one below, and every thin part stands on a printable base;
  - no isolated speck sits on the bed.
- A14.2 restates (5) with the correct datum, which is the stack, not the isolated course.
- The A14.0.4 fin still fails, so the gate still catches the failure it was written for.

**(B) REJECT.**
- It removes the 0.24 backing from 338.0 mm² (n ≥ 1), 226.8 (n ≥ 2), 128.2 (n ≥ 3), 47.2 (n ≥ 4) and 2.8 (n ≥ 5).
- Those are exactly the 20–25° rim bands, where aircraft courses step 0.26–0.33 and 61–79 % of each perimeter bead
  overhangs.
- It needs a G-CRADLE (1) exemption, which is a gate weakening, and it costs a re-slice.

**(C) None.**
- A flat-topped or 1.20-wide-tip rim must sit ≥ 0.56 below the skin-following top at the rim, which is (B) with another
  name.
- Widening Ω past 25° to thicken the tips is fallback (b) territory: lateral air 0.24 / |∇S| < 0.515. It is not needed,
  because (5) passes on the stack datum.

**The Ω deviation: the builder is right.**
- The written A13.1 definition (|∇S| ≤ 0.4663 on the 0.05 grid) binds.
- My `rulings/a13/cradle_a13.py` summed only each course's shelf beyond the 25° step. That gave 1902.5 mm² / 3434.9 mm³
  against the true 3458.18 / 6180.9. The error was in my estimate, not in the build.
- The cost is measured, not estimated (A14.0.7): +1.56 g and −0:07:28, within every limit.
- The A13.1 line "C05 lanes cover 430–634 mm² of a 1902.5 mm² shallow plan" now reads "of 3458.18 mm²". The rejection
  stands, and is stronger.

### A14.2 G-CRADLE (5), restated: replaces A13.2 (5) in full

Reader: `build/finish/cradle_shape.py` (new, or a function in `cradle_class.py`).
- It reads the 41 section WKTs in cradle.json, sha-checked against the Belly-cradle STL sections, as `cradle_class.py`
  already does.
- Parameters:
  - 2r: opening width. 1.20 primary; 0.90 under fallback (b).
  - θ: slope bound. 25° primary; 30° under (b); atan 0.40 = 21.8° under (c).
  - Course height 0.12.
- J_max = floor(2r · tan θ / 0.12) + 1:
  - primary floor(4.663) + 1 = 5;
  - (b) floor(4.330) + 1 = 5;
  - (c) floor(4.000) + 1 = 5.
- This replaces A13.7 (b)'s "G-CRADLE (5) … reads ≥ 0.90".

*Passes when:*
- **(5a) Footprint.** The course-1 section survives the r opening component-wise: A13.2 (5) as written, on course 1 only.
  - Every component is ≥ 4.0 mm².
  - The builder's read: k 1 PASS.
- **(5b) Nesting.** area(sec_k − sec_{k−1}) ≤ 0.01 mm² on every course k ≥ 2. Lead read: max 0.0031.
- **(5c) Tip depth.**
  - Let D_k = (sec_k − open_r(sec_k)) − (dead(sec_1) ⊕ 0.025).
  - For every k ≥ 2, D_k ⊆ open_r(sec_{k−J}) ⊕ 0.025 for some J ≤ J_max.
  - Report J per course. Lead read: J ≤ 5 on all 41.
- **(5d) INFO.** Slice deposition coverage of D_k by cradle capsules of the same course. Lead read as in A14.0.5.

*New controls.* Each must fail the named check. The A13.2 control rule (BROKEN, correct the plant once, disclosed FAIL)
applies.

| Control | Plant (on a copy of the cradle.json sections) | Must fail |
|---|---|---|
| C-CRADLE-FIN | From course 11 up, remove every section point at body X 70–76, Y > 0, more than 0.60 from Ω's outer edge (a 0.60 rim wall stays). Lead: J 6 at k 16, 7 at k 17, none from k 18. | (5c) |
| C-CRADLE-SPECK | Add a 1.5 × 1.5 square to course 1 only, centred 1.0 outside the keel cradle edge at body X 170, +Y (2.25 mm²). | (5a) |
| C-CRADLE-OVH | Translate the whole course-25 section by +0.50 body Y. | (5b) |

### A14.3 G-CRADLE (1): the reading, pre-ruled (no change)

- "Below it" in A13.2 (1) means below the sample point, the 0.10 centreline sample. The population and both clauses are
  read at that point:
  - the highest cradle top = bead bottom − 0.24 ± 0.005;
  - no cradle top in (bead bottom − 0.235, bead bottom].
- This is the written text, not a new tolerance.
- Measured on slice 1: 0 centrelines over a j−1 or j−2 cradle capsule, so clause 2 reads clean.
- The contour abutment in A14.0.6 (the bead's outer ≤ 0.166 over the j−2 cradle corner, 0.12 below) is INFO. The builder
  reports n, p50, p95, p99, max and the counts > 0.05, > 0.10 and ≥ w/2. Any centreline over a j−1 or j−2 cradle fails
  (1) in any case.
- It is physically judged by PB-N15:
  - F1 prints 74 of these sites, 4 of them over 0.10, max 0.117; K1 prints 87, max 0.020.
  - Physical criterion (iii) already fails a cradle that tears or leaves a strand ≥ 0.5 mm along the rim line.
  - Add to the photo list: the F1 rim line at |Y| 5.6–9.0, under raking light.
- The rear maximum, 0.166, is outside the proof cuts. It is disclosed under A13.4 "Disclosed scope".

*New control.* C-FIN-GAP12 still fails (1) through clause 1.

| Control | Plant | Must fail |
|---|---|---|
| C-CRADLE-UNDER | On course 25, move every cradle road with any point within 3.0 of body (114.6, −11.2) by 0.30 towards Y = 0. This is the course-27 site, line 336675, intrusion 0.126: the centreline comes to lie 0.22 inside the capsule. | (1) clause 2. (2) may fail as well; (1) must. |

### A14.4 Cost and caps

No change.
- P1F: 21:34:09 / 242.38 g / 191 changes against the limits 21:58:18 / 244.66 / 197, leaving 0:24:09 / 2.28 g / 6.
- Kit: 53.48 h / 677.41 g / 667 against 54:34:31 / 680.37 / 708.
- Owner caps: 68 h / 920 g / 800.

### A14.5 Slice count (stop rule 11) and the slice-1 G-FINISH result

1. **Slice 1 is the A13 primary, slice 1 of 3, and it stands.** This amendment changes no geometry, setting or reader input
   of it. The (5a)–(5c) re-read is on the existing CAD (cradle.json 2ac77f0e…) and consumes no slice.
2. **General rule (also answers the (B)/(C) question).** A re-slice made only to correct a lead specification
   inconsistency does not count toward stop rule 11. Such an inconsistency is a written A13 bound or definition that makes
   a binding gate unattainable by the written construction.
   - The builder names it with numbers, and the lead confirms it in the amendment that corrects it.
   - Fallback slices (a)–(d) count as written.
3. **The slice-1 G-FINISH FAIL is not in DISPUTE-15 and is not ruled here.** The builder files it as DISPUTE-16 under
   fallback (e), with the diag tables.
   - Do not take fallback (b) for it. Its slope/opening class holds 4.45 mm² of A45, against 48.32 (chin outside X),
     29.46 (rear outside X) and 16.54 (keel S band) in classes (b) cannot reach, so it would burn a slice without effect.
   - DISPUTE-16 must include, per failing row:
     - the A45, N45 and longest whole-bead air in each class;
     - for the keel (1) 18.07 run, its S values along the run and its course;
     - the (4) cells with their absolute areas.
   - Lead's preliminary read (not binding until A15): the A13.1 floor S ≥ 0.44 is one quantisation band conservative. For
     0.38 < S < 0.44, the aircraft starts at course 4 (slice plane 0.38, bottom 0.44), and the course-1 cradle (plane 0.10,
     top 0.20) gives exactly 0.24. The Ω X bounds 45–232 against the G-FINISH chin and rear regions will be ruled there
     with numbers.

### A14.6 Fallbacks and stop rule

1. If (5a)–(5c) fails on the A13 CAD, it is a construction error against A13.1. Fix `p1f_cradle.py::belly_cradle()` to the
   A13.1 text. The re-slice is an A13.7 fallback slice and counts.
2. If a control is BROKEN, correct the plant once (A13.2 rule). If it is still BROKEN, (5) stands as a disclosed FAIL and
   goes to the owner under stop rule 11.
3. **Stop rule 12.** A14 is the last change to the G-CRADLE datum or reading. G-CRADLE (1)–(4) and (5a)–(5c) are final.
   No threshold, opening width (other than fallback (b)'s 0.90) or J_max change is allowed. Stop rule 11 is otherwise
   unchanged.

### Acceptance-list changes

- **Line A14 (belly finish).** G-CRADLE (1)–(4) and (5a)–(5c), with (5d) and the A14.3 abutment statistics as INFO.
  Controls: the 11 in A13.2, plus C-CRADLE-FIN, C-CRADLE-SPECK, C-CRADLE-OVH and C-CRADLE-UNDER (15), plus C-D7-OUT,
  C-D7-FUNC, C-CLASS-SKIN and C-CLASS-BRIM.
- **Physical list.** Add the F1 rim-line photo (A14.3).

### Visible loss

None.
- The aircraft is unchanged, and so is the cradle CAD; no re-slice.
- (B)'s loss of 0.24 backing on 338.0 mm² of the rim is avoided.

## Amendment 15: DISPUTE-16, the slice-2 change for the belly cradle (lead, 1 Jan 2027 05:10 EET)

Scope: `build/DISPUTE-16.md` (A)–(D). Slice 2 carries one combined change. Rulings:
- (A) AMEND: Ω floor S ≥ 0.385, with a new check G-FLOOR.
- (B) AMEND: Ω X bounds 12.0–257.3. The chin (2)/(3) rows exclude the nose-gear well W_N.
- (C) AMEND: the G-FINISH (4) pixel floor.
- (D) No construction converges. G-CRADLE (1) clause 1 is FAIL-dispositioned against measured bounds.

### A15.0 Evidence and my measurements

Files:
- Read: DISPUTE-16; `finish/diag/d16_tables.txt`; `where-a13.txt` and `where-c994.txt`; `finish/cradle/a14/verify_c1.json`.
- Run by me, read-only: the builder's `finish/diag/omega_whatif.py` (51 s).
- My scripts in `rulings/a15/`: `omega_a15.py` (+ `.json`), `omega_a15b.py`, `floor_a15.py`, `cost_a15.py`, `strip_a15.py`
  (+ `.json`), `rimcheck_a15.py`, `cutclass_a15.py` (+ `.json`).
- Python: n13/gear/venv. The ray-cast, masks and opening are the builder's `p1f_cradle.omega()`, unmodified.

**Residue outside each Ω variant.** Slice-1 G-FINISH cells: A45 at 0.095 and N45 at 0.080, Z ≥ 0.56.

| Ω variant | Ω mm² | Keel A45 / N45 | Rear | Chin | Fore |
|---|---|---|---|---|---|
| V0 ruled (X 45–232, S ≥ 0.44) | 3458.18 | 16.78 / 19 | 29.46 / 62 | 48.32 / 110 | 4.27 / 4 |
| V1: S ≥ 0.385 | 3525.29 | 0.18 / 3 | 29.46 / 62 | 48.32 / 110 | 4.27 / 4 |
| V2: S ≥ 0.385, X 12.0–257.3 | 4047.05 | 0.18 / 3 | 4.06 / 3 | 21.89 / 35 | 4.27 / 4 |
| V2 with S ≥ 0.40 | 4028.71 | 0.70 / 3 | 4.06 / 3 | 21.89 / 35 | 4.27 / 4 |
| V2 with S ≤ 9.5 or ≤ 12 | 4047.05 | same as V2 | | | |

**The keel (1) 18.07 run** (course 4, S 0.407–0.420, slope 6.9–8.0°) and its mirror.
- Ω covers 91.2 % of the run at S ≥ 0.385, but only 29.3 % at S ≥ 0.40.
- The slope along the floor contour is p50 6.9°, p95 8.1°, max 12.4°.

**The chin residue left by V2 is the nose-gear well** (`omega_a15b.py`, S ≤ 12).
- A45 by reason:
  - nose box ⊕ 1.0: 13.03;
  - S jump ⊕ 0.5: 5.01;
  - 0.60 opening: 2.52;
  - slope > 25°: 1.29;
  - X < 12: 0.05 (at X 11.9).
- Every cell except the 0.05 lies at X 16.9–31.5, |Y| ≤ 5.0.
- S there reads 8.97, 11.60 and 16.08 on flats. These are the well ceilings above the skin line, which sits at S 3.9–6.0.
- Raising the S ceiling adds 0 mm².

**Chin split on the box W_N = body X 16.5–31.5, |Y| ≤ 5.6** (`cost_a15.py`, on the builder's diag JSON):

| Read | In W_N: A45 / N45 | Outside W_N: A45 / N45 |
|---|---|---|
| c994 | 21.26 / 34 | 39.82 / 116 |
| A13 slice 1 | 21.89 / 35 | 26.51 / 75 |

**Cost of the extension** E = V2 − V0 (`cost_a15.py`):
- Size: 588.9 mm² of plan; cradle volume 2310.9 mm³ (chin 733.8, rear 1564.1, S band 13.0).
- Cradle material: +1.50 g (chin 0.51, rear 0.88, band 0.12).
  - Method: the slice-1 cradle intensity by role, calibrated to the plate's grams per road volume.
  - That calibration includes flush, so the estimate is high.
- Tree support inside E ⊕ 0.5 on slice 1: 1.33 g. The part obstacle removes it.
- Net about +0.17 g; worst case +1.50 g.

**The clause-1 off samples, physically.** `strip_a15.py` on the 2588 builder samples, with support roles excluded:
- Columns:
  - u_c is the unsupported span through the bead centre on a cross-section of width w;
  - sup is the fraction of the cross-section carried by the aircraft's own course j−1 plus cradle j−3.
- `cutclass_a15.py` splits the samples by d_cut, the distance to an Ω cut edge. A cut edge is a cell that passes
  the S and slope bounds but is excluded by the X/Y bounds, openings, T1/T2, masks, the 0.60 opening or the 4 mm² rule.

| Class | n | u_c p50 / max | sup min | Note |
|---|---|---|---|---|
| Rim: slope ≥ 20°, d_cut > 1.0 | 1387 | 0.255 / 0.270 | 0.358 | see below |
| Interior: slope < 20°, d_cut > 1.0 | 559 | 0.014 / 0.3195 | — | u_c > 0.28 only in 3 chains: 1.76 mm at (81.2–82.9, −0.27) Z 2.72 Internal solid infill; 0.40 mm at (211.1–211.4, −1.6) Z 1.52 Bridge; 1 sample at (57.5, −0.1) Z 2.84 |
| Cut edge: d_cut ≤ 1.0 | 642 | — | — | X 232 end 64, X 45 end 15, B receivers 31 with u_c > 0.20 |

The rim class explains clause 1:
- `rimcheck_a15.py` shows six rim sites. At every one, cradle j−3 has no deposited road within 0.45–1.0 of the
  centreline. Its CAD band between S = m_{j−1} and Ω's 25° edge is narrower than one bead.
- Cradle j−4 is deposited 0.14–0.18 away, as a 0.366-wide wall, at gap 0.36.
- The bead rests on its own course j−1 over 0.36–0.39 of its width. The cantilever is 0.257, equal to 0.12 / tan 25°.
- That is exactly the self-supported overhang that A13 accepted, without backing, at Ω's 25° edge. Here a catch at 0.36
  sits under it as well.
- The simulated GAP36 control does not move u_c at the rim (p50 0.2554 against 0.2537), because j−3 is absent there
  anyway.

### A15.1 (A) Ω floor: S ≥ 0.385 (AMEND; 0.40 rejected)

**Change.** `scripts/n15/p1f_cradle.py::omega()` and `belly_cradle()`: `smin` goes from 0.44 to 0.385. The A13.1 (3) text
becomes:
- S ≥ 0.385 keeps the cradle top ≥ 0.145, so course 1 (plane 0.10) is always in the solid.
- For 0.385 ≤ S < 0.50, the aircraft starts at course 4 (plane 0.50, bottom 0.44) over course-1 cradle (top 0.20), so
  the gap is 0.24.

**Why 0.385.**
- It is the lowest floor that keeps the aircraft off course 3, whose plane is 0.38.
- The margin is 0.005 in S, which is 0.04 mm of plan at 7°. That is the same contour abutment that every cradle course
  j−2 has with aircraft course j (both sit on S = m_j).
- S ≥ 0.40 leaves the 18.07 run 70.7 % unbacked.

**A13 inconsistency corrected.**
- The written floor 0.44 left a band of 73.2 mm² between S 0.385 and 0.44. It holds the keel (1) run of 18.07 against
  the 10.0 limit.
- So G-FINISH (1) on the keel was unattainable by the written construction.

**New check G-FLOOR (binding).**
- Scope: permanent roads on courses 2 and 3 (print Z tops 0.32 and 0.44) against course-1 cradle roads.
- Passes when both hold:
  - no 0.10 centreline sample of such a road lies over a course-1 cradle capsule;
  - no such bead overlaps a course-1 cradle capsule in plan by ≥ 0.5 w.
- Target: 0 sites.
- Reason: G-CRADLE (1) reads only Z ≥ 0.56, and the new floor puts an abutment at Z 0.32–0.44.
- G-CRADLE is not changed (stop rule 12 holds).

**Control C-FLOOR.** Translate the course-1 cradle roads within 3.0 mm of body (152.2, +4.8), the 18.07-run midpoint,
by 0.40 towards Y = 0.
- The aircraft course-3 outer wall lies about 0.46 inboard of the cradle course-1 wall there. After the move it is 0.06
  away, so the beads overlap by about 0.36.
- G-FLOOR must FAIL.

### A15.2 (B) Ω X bounds 12.0–257.3, and the nose-gear well

**Change.** In `p1f_cradle.py`:
- `OMX` goes from (45.0, 232.0) to (12.0, 257.3). 257.3 is J1 (258.3) minus 1.0, which keeps the cradle off the joint.
- `GX` goes from (42.0, 235.0) to (11.0, 258.3), to keep ≥ 1.0 beyond Ω for the dilations.
- `REGIONS` changes for reporting only: chin 12–53, rear 205–257.3.
- Everything else in A13.1 is unchanged:
  - |Y| ≤ 19, S ≤ 8.00 and the 25° slope bound;
  - openings ⊕ 0.50 and T1/T2 ⊕ 1.00, which keep the cradle off livery edges;
  - m1–m3 and the nose box ⊕ 1.00, which keep it off the F8 pads and receivers;
  - the 0.60 opening and the < 4.0 mm² rule.
- The per-part settings are unchanged. The new components are named `Belly-cradle-<n>`, in body-X order.

**A13 inconsistency corrected.**
- G-FINISH reads the audit regions (chin X 11.9–53, rear X 205–263.5). A13.1's Ω stopped at X 45 and X 232, and
  A13.5 called the chin "X 45–53".
- On c994, the residue outside that X range alone was chin 45.2 and rear 28.67 A45, against the 15.00 limits. Those
  rows were unattainable by the written construction.

**The chin rows exclude W_N = body X 16.5–31.5, |Y| ≤ 5.6.** This is the nose box ⊕ 1.0 in Y, extended forward to the
well rim at X 16.9 − 0.4.
- W_N is the nose-gear receiver well. A13.1 (c) and the A13 brief ("keep it off receivers") bar the cradle there.
- In c994, W_N alone reads 21.26 / 34, above 15 / 15, so the written rows were unattainable there as well.
- In W_N:
  - G-FINISH (1) still binds (≤ 10.0);
  - (2) and (3) are INFO, reported as their own row;
  - the well is occluded by the fitted nose gear.
- Outside W_N, the written formula gives:
  - chin (2) ≤ max(0.10 × 39.82, 15.0) = 15.00;
  - chin (3) ≤ max(floor(0.10 × 116), 5) = 11. This is stricter than the old 15.
- Rear and all other rows are unchanged: rear ≤ 15.00 / 34, keel ≤ 30.27 / 40, fore ≤ 15.25 / 18.

**Calibration.** On c994, the reader must reproduce the W_N split: 21.26 / 34 inside and 39.82 / 116 outside, A45
within ±0.01 and N45 exact.

**Control C-WELL-OUT.** Delete every cradle road at body X < 45.0 in the A15 stream.
- Chin (2) or (3) outside W_N must FAIL. The A13 reading without those roads is 26.51 / 75.
- This proves the W_N mask does not hide the chin skin.

**Predicted slice-2 reads** (slice-1 values minus the residue V2 now covers):

| Row | Predicted | Limit |
|---|---|---|
| Keel (2) / (3) | 8.6 / 27 | 30.27 / 40 |
| Rear (2) / (3) | 6.2 / 17 | 15.00 / 34 |
| Chin outside W_N (2) / (3) | 0.13 / 0 | 15.00 / 11 |
| Fore (2) / (3) | 5.14 / 12 | 15.25 / 18 |

For (1), the three failing runs (keel 18.07, rear 9.91 at X 232.2–237.5, chin 7.34 at X 35.8–43.0) all lie inside V2.

### A15.3 (C) G-FINISH (4): pixel floor

**Change.** `build/finish` (4) reader. Per region and course cell:
- |F − F_c994| ≤ max(0.005 × F_c994, 0.0128 mm²).
- 0.0128 mm² is 2 pixels of the 0.080 raster.
- Nothing else changes.

**A13 inconsistency corrected.**
- One pixel is 0.0064 mm². ±0.5 % is below one pixel on every cell under 1.28 mm²; 160 of the 770 cells are under 1 mm².
- All 10 slice-1 misses are ±1 pixel:
  - on cells of 0.154–0.736 mm²;
  - at Z 23.24–24.08, about 18 mm above the highest cradle top (Z 5.00);
  - caused by a seam shift (slicer non-locality, A6).
- The anti-deletion intent stays binding.

**Controls.**
- C-FIN-CLIP stays, and must FAIL (4).
- New **C-FIN-PIX**: in the 0.154 mm² cell (fore, Z 23.48), delete the last 0.10 mm of one first-deposition road. That is
  about 0.042 mm², 6.6 pixels, and (4) must FAIL.

**Drift note.** The seam shift (Hausdorff 0.0608 at Z 23.48) is read by G-DRIFT-SKIN and D7 as A13 specifies. It is not
ruled here.

### A15.4 (D) G-CRADLE (1) clause 1: no construction change; measured disposition

**Why no construction change.** Growing the sections by g would need both:
- margin(θ) + g ≥ 0.164, the maximum slicer inset;
- lateral(θ) − g ≥ 0.30.

Together these need 0.36 / tan θ ≥ 0.801, so θ ≤ 24.2°. At 25° it is short by 0.029, and the builder's +0.10 leaves
(2) at about 0.29. Lowering the slope bound would remove backing from the 22–25° rim, where the overhang is worst. The
rim residue is inherent: wherever the cradle ends at a slope edge, the last aircraft bead lies over a j−3 band thinner
than one bead. G-CRADLE (1)–(4) and (5a)–(5c) stay final (stop rule 12), and clause 1 reads FAIL.

**Disposition.** On slice 2, clause 1 is FAIL-dispositioned only if every condition below holds.
- **D(0)** G-CRADLE (1) clause 2 reads 0 sites, and G-FLOOR reads 0.
  - So every off sample reads gap ≥ 0.36, and no cradle bonds to skin.
- **D(i) Rim** (slope ≥ 20°, d_cut > 1.0): every sample has sup ≥ 0.35 and u_c ≤ 0.28.
  - Slice 1: 1387 samples, min 0.358, max 0.270.
  - Basis: the A13 25° self-support geometry, 0.388 of the bead on its own course and a 0.257 cantilever.
- **D(ii) Interior** (slope < 20°, d_cut > 1.0): every sample has u_c ≤ 0.33.
  - Samples with u_c > 0.28 form chains (same course, links ≤ 0.15) each ≤ 2.0 mm long.
  - Slice 1: 559 samples, max 0.3195, longest chain 1.76.
- **D(iii) Cut edge** (d_cut ≤ 1.0): reported (count, sites, u_c). There the cradle ends by design, and G-FINISH (1)–(3)
  bind.
- The total count is INFO. On slice 1 it was 2588, of which 1387 rim, 559 interior and 642 cut edge.

**Reader.**
- Port `rulings/a15/strip_a15.py` and `cutclass_a15.py` unchanged into `build/finish/cradle/c1dispo.py`:
  - parameters: the slice, `cradle.json` and the A15 `omega()` (d_cut on the A15 Ω);
  - support roles are excluded;
  - input: the clause-1 off samples of the A14 reader;
  - record both shas.
- Calibration: on slice 1 with the V0 Ω, it must reproduce the class counts exactly (1387 / 559 / 642), rim u_c max
  0.270 and sup min 0.358, and interior max 0.3195 and chain 1.76, all within ±0.002.

**Controls (must fail the disposition).**
- **C-D-GAP36.** The A13 C-FIN-GAP36 stream. Interior flats lose the 0.24 cradle, so u_c reaches w and D(ii) FAILs.
  It must also fail G-FINISH (1), as A13 requires.
- **C-D-RIM.** At the rim site with the most off samples, delete the permanent course j−1 roads within 3.0 mm.
  D(i) must FAIL (sup < 0.35).
- **C-D-INT.** At the interior chain with the highest u_c (slice 1: (81.2–82.9, −0.27), Z 2.72), translate the
  permanent course j−1 roads within 2.0 mm by 0.20, away from the chain, perpendicular to the road. D(ii) must FAIL.

**D7.** The A13 D7 condition reads "G-CRADLE (1) PASS, or FAIL-dispositioned under A15.4".
- The D7 zone is the A15 Ω ⊕ 3.0.
- C-D7-OUT's A13 site (X 31.3–38.7, Z 3.92) now lies inside the new zone, so that plant would be BROKEN. Before
  reading, the builder names the D4–D6 row with the largest support E outside the A15 Ω ⊕ 3.0, and plants there.

### A15.5 Slice count, order and cost

**Slice count.** Slice 2 is a correction slice, "1R", under A14.5 (2).
- (A) and (B) correct written A13 bounds that made G-FINISH (1)–(3) unattainable (numbers in A15.1 and A15.2).
- (C) is a reader correction and needs no slice.
- 1R does not count. Two fallback slices remain under stop rule 11.

**Order.**
1. Run `belly_cradle()` with the A15 parameters and record the sha of `cradle.json` and `omega.npz`. Then check:
   - G-LOCAL-N reads 0/0;
   - the CAD lateral is ≥ 0.515;
   - (5a)–(5c) pass on the CAD;
   - the W_N calibration passes on c994;
   - the c1dispo calibration passes on slice 1.
2. Rebuild the PB-N15 segments from the A15 cradle (K1 gains the S band). G-PB-IDENT must pass.
3. Slice P1F 1R with the F10 recipe and the per-part overrides. Every other member stays byte-identical.
4. Read:
   - G-FINISH (1)–(5), with the A15 scope and the (4) floor;
   - G-CRADLE (1)–(4) and (5a)–(5c);
   - G-FLOOR;
   - the A15.4 disposition;
   - every control: A13's 11, A14's 4, the D7/CLASS 4 and the 6 new ones (C-FLOOR, C-WELL-OUT, C-FIN-PIX, C-D-GAP36,
     C-D-RIM, C-D-INT);
   - cost.
5. Run D7, G-DRIFT and G-SUP against the A15 Ω. Then print PB-N15, pack 6 + 1, and validate.

**Cost.**

| Item | Time | Grams | Changes |
|---|---|---|---|
| Slice 1 | 21:34:09 | 242.38 | 191 |
| 1R expected | about 21:34 to 21:42 | 242.55 (242.38 + 0.17) | 191 |
| 1R worst case | ≤ 21:42:09 (+1.50 g at 5.3 min/g) | 243.88 | 191 |
| P1F limit | 21:58:18 | 244.66 | 197 |
| Kit limit | 54:34:31 | 680.37 | 708 |

- No cap changes.
- If 1R exceeds a limit, apply fallback (d1), then (d2). Each is a counted slice, and G-FINISH must still pass.

**PB-N15 scope** is unchanged: it proves the keel and the fore barrel. The chin (X 12–53) and rear (X 205–257.3)
cradles use the same recipe but are not proven by a print, and this is disclosed.

### A15.6 Fallbacks and stop rule 13

1. If the A15 CAD fails (5a)–(5c), the CAD lateral or G-LOCAL-N before slicing, it is a construction error against this
   text. Fix it; no slice is consumed.
2. If 1R fails G-FINISH, G-FLOOR or D(0)–D(ii) at a site that breaks the A15 construction text, fix the construction and
   re-slice. That slice counts (fallback 2 of 3).
3. If 1R fails at a site that follows the text: file one DISPUTE with the site numbers. Only a measured disposition
   may be ruled.
4. **Stop rule 13.**
   - A15 is the last change to Ω, the G-FINISH scope and G-FINISH (4).
   - Stop rules 11 and 12 otherwise stand. No threshold, window, reader or G-CRADLE change is allowed.
   - If slice 3 is spent or item 3 cannot be dispositioned, the owner chooses under stop rule 11: (i) P1F as c994, or
     (ii) a new approach, with every number disclosed.

### Acceptance-list changes

- **Line A14 (belly finish).** Now reads:
  - G-FINISH (1)–(5), with the A15 chin/W_N scope and the (4) floor;
  - G-CRADLE (1)–(4) and (5a)–(5c), where (1) clause 1 is FAIL-dispositioned under A15.4;
  - G-FLOOR, D7 and G-PB-IDENT.
- **Controls.** 25 in total: the earlier 19, plus C-FLOOR, C-WELL-OUT, C-FIN-PIX, C-D-GAP36, C-D-RIM and C-D-INT.
  C-D7-OUT is re-sited.
- **Physical list.**
  - Add: on the P1F print, photograph the chin (X 12–53) and rear (X 232–257) undersides after removing the cradle.
  - Check the cradle lifts off the chin without touching the nose-gear well.
- **Disclosure.** Clause 1 FAIL-dispositioned, with the class table and the slice-2 numbers.

### Visible loss

None on the aircraft: its mesh is unchanged, and G-LOCAL-N reads 0/0.
- The removable cradle grows by 588.9 mm² of plan, under the chin (X 12–45) and the aft belly (X 232–257.3).
- The nose-gear well (W_N) stays unbacked, as in c994, and it is occluded by the fitted gear.

## Amendment 16: DISPUTE-17, the 1R dispositions and the PB-N15 proof (lead, 1 Jan 2027, 06:35 EET)

This is the single DISPUTE that A15.6 (3) allows. It contains dispositions only. No gate threshold, gate reading or
construction changes. No slice is consumed. 1R is `p1f/a15-slice/fore.gcode.3mf` (3mf 9685f1c32a7b, plate member
74b0f8b84380). It costs 21:30:21 / 242.77 g / 191 changes, inside the P1F cap of 21:58:18 / 244.66 g / 197.

### A16.0 Lead evidence (`rulings/a16/`)

| Script (sha-256/12) | What it measures | Result |
|---|---|---|
| `keel_a16.py` 0e9463de0abb → `keel_a16.json` | Each of the 26 new keel N45 runs is sampled every 0.10. At each sample, the cross-section of width w is tested against the backing: 1R Z 0.20 cradle roads ∪ aircraft Z 0.32/0.44 roads | All 26 are Overhang wall, w 0.42. sup min 0.276, largest unbacked span 0.304 (< w), total 20.29 mm, longest run 1.86. Rule A16.1 reads PASS |
| `keel_a16.py "144.4:146.5:-5.6:-4.2"` → `keel_a16_plant.json` | C-KEEL-N45: deletes the Z 0.20/0.32 backing under the worst run (11 + 6 roads) | That run reads sup 0.000, u 0.420. Rule A16.1 reads FAIL. **NEGATIVE CONTROL OK** |
| `build/finish/cradle/a15r/c1dispo-1R.json` (builder) | Rim rows: implied w = u_c / (1 − sup) | 2098 rim rows all give w 0.420 (p1 = p99). So **sup ≡ 1 − u_c/0.42** |
| `pbcover_a16.py` 333eb210e8e9 | Wall positions, coupon vs 1R (K1, K2, F1) and vs c994 (K0): every wall role, both directions, same course | H K1 ≤ 0.0302, K0 ≤ 0.0301, F1 ≤ 0.0175. Aircraft wall footprint dA ≤ 0.9 %, XOR ≤ 0.64 mm² |
| `pbback_a16.py` fd50fcd0b64b → `pbback_a16_pb.json` | Exposed open-down footprint per course (z ≤ 3.00), inside the A13.4 region. A course bead counts as exposed where it lies over **no** lower aircraft course and over no cradle course at gap 0.24/0.36. "Wide" = opened by r 0.10, i.e. ≥ 0.20 across (half a bead) | See A16.3. Max W_xor per course: K1 1.886 (Z 0.56), K0 1.330 (Z 0.32), F1 0.000 |
| `pbback_a16.py … ctlback "K1:166:172:0.2"` | C-PB-BACK: deletes 32 coupon cradle roads at Z 0.20 in X 166–172 | K1 Z 0.56 W_xor 9.111 (coupon-side 7.22 at X 166.1–171.8, \|Y\| 5.2–6.0). **NEGATIVE CONTROL OK** against the A16.3 (B) bound of 2.00 |

### A16.1 (a) G-FINISH (3), keel N45 43 against 40: FAIL-DISPOSITIONED (accepted, measured)

**Fact.** There are 26 new runs at Z 0.56, X 136.2–193.0, |Y| 3.0–5.96, 20.29 mm in total. They appear because the
S 0.385 floor moved the course-1 cradle outline. None of them is whole-bead air: each bead keeps ≥ 0.116 mm on backing
(sup ≥ 0.276 × 0.42). The worst runs are:
- (144.56–146.14, −4.9), L 1.59: sup 0.288, u 0.299–0.304;
- (187.6–188.5, ±5.3): sup 0.323, u 0.284.

G-FINISH (1) does not count them. The keel's longest whole-bead air is 6.80, down from 141.83 on c994.

**Risk class.** This is the D(ii) interior class that A15.4 already accepts (u_c ≤ 0.33, chains ≤ 2.0). The rim
cantilever is 0.28, so the keel runs sit 0.024 above the rim bound and 0.026 below the interior bound. The 747
calibration separates **whole-bead** air: C34 failed with 70.39 mm, and P5 was good with 0 whole-width. These runs are
not in that class.

**Visibility.** The worst outcome is a ≤ 0.30 mm droop along the free edge of one bead. It affects 20.29 mm of the keel
flanks, on the underside, at |Y| 3–6. The belly faces the stand, so the runs cannot be seen from the 30° owner view and
show only when the model is lifted.

**Disposition.** Keel (3) 43/40 on 1R (member 74b0f8b84380) is accepted only if all of these hold. The builder's "≥ 0.55
inside the section" condition is replaced, because it measures position and not backing. My measured bounds win.
1. Every keel N45 run beyond the c994 set is a Z 0.56 bead with L ≤ 2.0, sup ≥ 0.25 and unbacked span ≤ 0.33 (< w).
   The reader is `keel_a16.py`, at its frozen sha.
2. Keel (1) ≤ 10.0 (reads 6.80) and keel (2) ≤ 30.27 (reads 6.85).
3. Control C-KEEL-N45 (above) reads FAIL.

N45 (3) stays a binding gate on every other ROI and on any future slice.

### A16.2 (b) D(i) rim, 18 of 2099 rear samples: FAIL-DISPOSITIONED (accepted, measured)

The two A15.4 D(i) bounds are one measure. sup ≡ 1 − u_c/w with w 0.42 on every rim row, so sup ≥ 0.35 means
u_c ≤ 0.273. That is 0.007 stricter than u_c ≤ 0.28, the cantilever the rim acceptance was measured on. This was my
specification inconsistency, not a slicer miss.

The 18 samples read u_c 0.2735–0.2779 (≤ 0.28) and sup 0.338–0.349. They are all outer walls of the rear cradle at
X 236.3–249.2, |Y| 5.9–6.4, slope 23.4–24.8°. Their extra cantilever over the accepted front and mid rim (0.270) is
≤ 0.008 mm. That is below any visible or printable difference. The 25° step is 0.12/tan 24.8° = 0.26 of plan per
course.

**Disposition.** I adopt the builder's bound as written. It is stricter than mine (sup ≥ 0.335 against 0.333 = 1 − 0.28/0.42):
- every rim sample with sup < 0.35 lies at X > 232, slope ≥ 23°, sup ≥ 0.335 and u_c ≤ 0.28;
- D(0) and D(ii) pass.

**Control.** Re-run C-D-RIM with its plant at u_c ≥ 0.30 on one X > 232 rim sample. It must read FAIL.

### A16.3 (c) G-PB-IDENT: FAIL STANDS AS RECORDED. PB-N15 proves the finish through G-PB-BACK

**Finding.** Road identity cannot hold across a cut plane: the slicer re-plans bridge, bottom-surface and solid fill per
region, and phases sparse infill per object. My reads agree with the builder on the locations:
- K1 Z 0.32 bridge 2.13° against −2.07°;
- K1 cradle Z 0.20 spacing 0.467 against 0.458;
- F1 Z 2.60 bridge phase;
- F1 cradle sparse infill phase.

What the photo judges is where the aircraft bead sits over air. That is exactly what the cradle must reproduce.

**G-PB-BACK binds in place of road identity.** PB-N15 (72fefff4b557) is accepted as the proof only if all of these hold.

(W) Walls. Every Outer, Overhang and Inner wall sample, aircraft and cradle, in the A13.4 region (X ≥ 3.00 from each cut,
|Y| ≤ 6.00, top ≤ 3.00) is ≤ 0.050 by position from a wall of the same course on the reference plate:
- references: 1R for K1, K2 and F1; c994 for K0;
- both directions; role relabels are INFO.
- Measured: ≤ 0.0302.

The builder's 0.030 is not adopted. My bidirectional, any-role reading gives 0.0302 on K1, a knife-edge. 0.050 is the
A13.4 identity number itself. C-PB-SHIFT reads 0.1102, 2.2 × the bound.

(B) Backing. For every segment and every course z ≤ 3.00, the wide exposed open-down XOR, coupon against reference, is
≤ 2.00 mm². The reader is `pbback_a16.py`, frozen sha. Measured:

| Segment | Result |
|---|---|
| K1 | Z 0.20: 0.000. Z 0.32: 1.330 (mirror-image bridge-angle swap at X 164–166.6, \|Y\| 2.7–3.0, 0.52 each side). Z 0.44: 0.944. Z 0.56: 1.886. Z ≥ 0.68: 0 |
| K0 | same as K1 at Z 0.32/0.44. Z 0.56: 0.000 |
| F1 | 0 at every course (fully backed) |

(C) Controls, both of which must FAIL:
- C-PB-SHIFT on (W);
- C-PB-BACK on (B).

(D) The A13.4 photo gate (i)–(iii) and the A13.4 PB G-FINISH clause are unchanged and bind: (1) ≤ 10.0 on K1 and F1,
and K0 must fail. This is still in the builder's queue.

**Disclosure.** The 1.886 at K1 Z 0.56 is all on the reference side, at X 160.66–164.71, |Y| 5.63–5.94. These are 9 of
the new keel runs (u 0.214–0.266). The coupon backs them, so the K1 photo does **not** show the A16.1 class. K1 shows
the Z 0.20–0.44 keel shelves (identical within 1.33 mm²) and the u ≤ 0.165 runs at X 165.6–169.4.

The A16.1 class is therefore proven only by measurement plus the P1F release photo in A16.5. The rear rim of A16.2 has
no coupon either.

### A16.4 (d) Reader fixes: CONFIRMED as coverage and parse bug fixes, not reader changes

No metric or threshold moves in any of them. Each must reproduce its pre-fix result on the region the old reader did
cover, where the builder must show it is identical.

| Fix | sha | Proof |
|---|---|---|
| `cradle_gate.py` canvas LO/HI (40, −20)/(237, 20) → (5, −25)/(265, 25) | cd1aeb5c → 77b43d8f | A15 set Ω to X 12.0–257.3, so the old canvas was blind where the ruling applies. Clause 1/2 counts restricted to X 40–237 must equal the pre-fix counts |
| `cradle_gate --baseline` for C-FIN-GAP36 | b8b91fc4 | Compares the control against the 1R count (3494) instead of c994. C-FIN-GAP36 must read FAIL |
| `c1dispo.py` parse ceiling Z ≤ 5.45 → max(5.45, max sample z + 0.01), plus a COVERAGE FAIL line | 8d8225ff → 382cdcf34b1e | It silently dropped 623 of 3646 samples (Z 5.48–8.00). Control: truncating the input at Z 5.45 must print COVERAGE FAIL |
| `g_pb_ident.py` single-object plate parse | 84b68765 → f7e62745 | C-PB-SHIFT reads NEGATIVE CONTROL OK (0.4129) |

### A16.5 Stop rule 13 closed, cost, order

1. **Closed.** This closes stop rule 13 for 1R. If a remaining read fails on 1R (PB G-FINISH K1/F1, G-CRADLE (1) K2,
   D7, G-DRIFT, G-SUP, the G-PB-BACK controls, or the physical checks below), no further DISPUTE follows. It goes to
   the owner under stop rule 11 with the measured values and three choices:
   - (i) P1F = 1R with the A16 dispositions;
   - (ii) P1F = c994;
   - (iii) a new approach.
   Stop rule 11: slice 1 counted and 1R is free (A15), so 2 slices remain, and only the owner may spend them.
2. **P1F release photos**, on the printed P1F and with the same A13.4 criteria (i)–(iii):
   - the keel underside at X 136–193, |Y| ≤ 6 (A16.1);
   - the rear underside at X 232–257 (A16.2).
   If either fails, it is an owner item under 1. It does not trigger a re-slice inside this process.
3. **Cost.** +0 slices; P1F stays 21:30:21 / 242.77 g / 191, and the kit caps are unchanged. The lead scripts cost
   < 10 s to read.
4. **Order.**
   1. Finish `ctl_a15.sh`, plus C-D-RIM (u_c ≥ 0.30), C-KEEL-N45 and C-PB-BACK.
   2. PB G-FINISH on K1/F1 and G-CRADLE (1) on K2.
   3. D7, G-DRIFT and G-SUP on 1R.
   4. G-PB-BACK (W)/(B).
   5. Print PB-N15 (≤ 1:30:00 / 15.00 g / 0 changes) and photograph it.
   6. Pack 6 + 1.
   7. Validation.

### Visible loss

None on the aircraft: the mesh is unchanged and G-LOCAL-N reads 0/0. The residual risk is a ≤ 0.30 mm partial-bead
droop. It covers 20.29 mm of the keel flanks and fifteen points on the rear cradle rim (u_c ≤ 0.278). It is all on the
underside, faces the stand, and is not visible from the owner's 30° view.

## Amendment 17: A16-phase findings (lead, 1 Jan 2027, 07:50 EET)

This amendment covers PROGRESS 06:44–07:37, items 1–5, and is append-only. It changes no gate threshold. Items 2–5 are
ruled directly. Item 1 is a lead specification inconsistency, corrected under A14.5 (2).

### A17.0 Lead evidence

All files are in `n15/rulings/a17/`. They ran on the n13 venv python, from `n15/` or `n15/build`, and were read-only on
the model.

| Script (sha) → output (sha) | What it reads |
|---|---|
| `nearbed_f9_a17.py` (9094bea0cd7c) → `nearbed_f9_a17.json` (329dd68935c1) | The official F9 reader, `paths_a380.py::nearbed` + `nearbed_verdict`, imported unchanged, on 1R, c994 and N12 |
| `brimgap_a17.py` (9d2c571bd96d) → `brimgap_a17.json` (8164d2fe0cc8) | Deposited keel↔brim edge gap and keel perimeter coverage, course 1 |
| `brimband_a17.py` (d86341fafb2d) → `brimband_a17.json` (43e147488e24) | Deposited Brim area in the 2.0 band round the keel footprint |
| `nearbed_a17.py` (e3ce2bde0f0e) → `nearbed_a17.json` (a163d046bebf) | What backs the Z 0.32 aircraft samples (immediate prior course only; brim-only counts are exact, islands are not F9) |
| `bed_a17.py` (9c6598854d0f) + `bed_a17_lib.py` (9a1eb7864b50) → `bed_a17.json` (008bc2ca6e64) | Course-1 areas; sliced aircraft-only CG per height (PLA 1.24 g/cm³) |

**F9 G-NEARBED as implemented:**

| Stream | Verdict | Islands | Runs reaching > 1.20, not anchored at both ends | One-end runs over 1.20 / 2.00 |
|---|---|---|---|---|
| 1R | **FAIL** | 3 (chains 128.26, 125.57, 1.17 mm) | 8: seven at Z 0.32 (reach 2.20–3.55, length 4.8–88.8) and one at Z 0.44 (reach 1.52) | 13 |
| c994 | PASS | 0 | 0 | 0 |
| N12 | PASS | 0 | 0 | 0 |

**Course-1 keel and brim.** The keel footprint is 93.36 mm² in 2 components (59.41 + 33.94, X 149.1–187.2, |Y| ≤ 2.9)
and is identical in all three streams; its perimeter is 67.43.

| Course-1 measure | 1R | c994 = N12 |
|---|---|---|
| Brim length | 4070.9 mm (X 7.6–261.6, round the cradle) | 840.8 mm (X 144.6–191.7) |
| Keel↔brim deposited edge gap | 0.126 | 0.078 |
| Keel perimeter within 0.15 of a brim road | 0.86 mm (0.013) | 61.86 mm (0.917) |
| Brim in the 2.0 band round the keel (band 162.6 mm²) | 1.91 mm² (0.012) | 137.92 mm² (0.848) |
| Z 0.32 aircraft samples backed only by the keel brim | 0 of the same 9535 (9505 now unbacked) | 9535 of 16866 (56.5 %) |

**Cause.**
- `Belly-cradle-1/-2` are parts of object 1000 (`MERIDIAN380-fore`). That object has `brim_type` outer_only, width 5, and
  `brim_object_gap` 0.1 (`build/p1f/a15-slice/fore.3mf`).
- The cradle's course 1 (cradle.json) has one hole: 557.7 mm², X 133.4–195.3, |Y| ≤ 5.6. The keel sits inside it with a
  2.714 edge gap.
- So the keel is an island in a hole of its own object, and an outer-only brim does not fill holes. The only brim left
  near the keel is 5 roads at X 177.7–179.0 (`brim-diag.json`).
- This is inferred from the sliced result, not from slicer source.

### A17.1 Item 1: the P1F keel brim

**Finding.** This is a lead specification inconsistency under A14.5 (2), which I confirm here:
- A13.3 binds "the keel brim within 2.0 that F9 relies on" and classifies it.
- The A13.1 construction, with the cradle as parts of object 1000 and the brim left outer_only, deletes that brim.
- The builder followed the text. The binding gate F9 is therefore unattainable by the written construction: it FAILs on
  1R. G-DRIFT-SKIN also fails at Z 0.20 on the N12 keel-brim roads (H ≤ 2.015).
- F9 is not among the 1R reads listed in A16.5 (1) and had not been read on 1R. The owner is not asked to choose between
  two lead texts. A16.5 (1) still governs every other 1R read.

**Stability (the conductor's question, measured).**
- **CG.** The fuselage has never stood on its keel in any stream. The aircraft-only CG leaves the keel hull between
  ztop 5.0 (margin +0.73) and ztop 10.04 (−12.88). It ends 27.38 ahead of the hull: X 121.76 against 149.1, Y 0.003.
- **Pitching moment.** The peak is 1.307 N × 29.45 = 38.5 N·mm, at ztop 40.04.
- **Load path.** It is the same in kind in all three streams: bearing through a 0.24 gap, on trees in c994 and N12 and
  on the cradle in 1R. No support or cradle road touches the keel at course 1 in any stream.
- **Peel with no bearing.** The rear keel component (33.94 mm², arm 33.5 from X 149.1) takes 1.15 N, which is 0.034 MPa.
  That is about 9× below 0.3 MPa. The 0.3 MPa figure is an assumed low end for PLA on textured PEI; it was not measured
  here.
- **Bonds.** The cradle is bonded by 3957.8 mm² plus 1888.7 mm² of brim. The keel's fused brim was 137.92 mm² in the
  band (N12/c994) and is now 1.91 mm².
- **Verdict.** Adhesion and tip-over stay adequate (about 9×). The bond margin is lower than c994's, and the F9 backing
  is lost. 1R is not accepted as is, because F9 binds and the fix is cheap. LESSONS C35 applies: a brim in the preview
  proves nothing, so the proof below is road-level (F9 and deposited gaps) plus the A16.5 (2) keel photo.

**Fix (FB1): slice 1Rb.**
- **Project.** `build/p1f/a15-slice/fore.3mf`, object 1000 metadata, as written by `p1f_cradle.py::belly_cradle`
  (PM.add_parts).
- **The one change.** `brim_type` outer_only → **outer_and_inner**.
- **Unchanged.** `brim_width` 5, `brim_object_gap` 0.1, and every mesh, part, modifier, blocker and other key.
- **Slice.** `slice_a380.py::slice_project` to `build/p1f/a17-slice/`.
- **Expected.** The brim fills the ring between the cradle hole and the keel: ≤ 525.6 mm², ≤ 1051 mm at 0.5 width, ≤ 0.13
  g, and ≤ 1 min at the 50 mm/s first-layer speed.

**Gates on 1Rb (thresholds as written):**
1. **G-LOCAL-1Rb (carry-over).** Compare 1Rb with 1R, both directions, at H ≤ 0.050 and dE ≤ 0.002:
   - every permanent and cradle road, on every course;
   - every Support road at Z ≥ 0.32.

   Support roads at Z 0.20 may re-route round the new brim; they go to G-SUP.
   - PASS: every A15/A16 result on 1R, including the running D7 read, carries to 1Rb except reads 2–5 below.
   - FAIL: the full P1F gate set is re-read on 1Rb, and nothing carries.
2. **F9 G-NEARBED** as written (`paths_a380.py --nearbed-only`) must PASS:
   - 0 islands;
   - every run reaching > 1.20 is anchored at both ends;
   - every one-end run has reach ≤ 1.20 and length ≤ 2.00.
3. **G-BRIM-KEEL (new).** The reader is `brimgap_a17.py` + `brimband_a17.py`, which the builder may port. It reads
   course 1 against the stream's own keel footprint:
   - (a) keel perimeter within 0.15 of a deposited Brim road ≥ 0.75 (N12 0.917, 1R 0.013);
   - (b) deposited Brim in the 2.0 band ≥ 0.75 of the band area (N12 0.848, 1R 0.012);
   - (c) keel↔brim deposited edge gap ≤ 0.15 (N12 0.078).

   Why 0.75 and not 0.90: the inner brim may be laid from the cradle hole inward, not from the keel outward. F9 (2) is
   the functional bound; (a)–(c) are the bond bound. 1R fails all three by ≥ 57×.
4. **Keel ROI re-read on 1Rb:** G-FINISH (1)–(5), G-FLOOR, and the A16 keel disposition (sup ≥ 0.25, span ≤ 0.33,
   runs ≤ 2.0). Backing is only added, so these may only improve. Any worsening is reported with numbers.
5. **Cradle roads.** They are covered by 1. Brim roads are never cradle roads (A13.3 role). The builder reports how
   many Brim roads `cradle_class.classify` flags as cradle. It must be 0; otherwise it is a reader bug, reported.
6. **Caps.** 1Rb ≤ 21:58:18 / 244.66 g / 197. 1R is 21:30:21 / 242.77 / 191; the expected change is ≤ +0:01:00,
   ≤ +0.15 g and +0 changes.

**Controls (each must FAIL):**
- **C-NB-1R.** F9 on 1R. The lead measured FAIL 3 / 8 / 13; the builder logs it with its own run.
- **C-BRIM-KEEL.** On 1Rb, delete every Brim road with a sample in the 2.0 band at body X 155–165, both sides.
  - F9 must FAIL: an island, or an unanchored run, at Z 0.32 in X 155–165.
  - G-BRIM-KEEL (a) and (b) must FAIL.
  - A plant that alters 0 roads is BROKEN.
- **C-LOCAL-1Rb.** 1R against 1R with one Z 0.32 keel-flank Outer wall road shifted 0.10 in Y. G-LOCAL must FAIL.
- **C-D-BRIM.** On 1Rb, shift one Z 0.20 keel (permanent) Outer wall road by 0.10. G-DRIFT-SKIN must FAIL.
- **C-CLASS-BRIM** as written in A13.3 (L ≥ 1.0), on a 1Rb keel-brim road ≤ 2.0 from the keel. The builder's L 0.20
  candidate is rejected: it was needed only because 1R has no keel brim.

**Brim roles restated (binding from 1Rb):**
- **Keel brim** = Brim samples ≤ 2.0 from a permanent first-course road.
  - Role: F9 backing and keel bond, gated by F9 and G-BRIM-KEEL. It is not skin.
  - **D-BRIM** disposition: in G-DRIFT-SKIN, D-BRIM covers Brim samples in both streams (after the A13.3 split) at Z 0.20,
    body X 140–196, |Y| ≤ 8, and only while F9 and G-BRIM-KEEL PASS on 1Rb.
  - The keel's own course-1 roads stay at 0.050 / 0.002 (C-D-BRIM).
  - D-BRIM is a named disposition, not a reader change; stop rule 5 holds.
- **Cradle brim** = Brim samples > 2.0 from every permanent first-course road and ≤ 6.0 from a cradle first-course road.
  - SUP-R as in A13.3; it bonds the cradle.
  - G-SUP reads it under the existing D rows. Any new G-SUP row it makes at Z 0.20 in the keel box is D-BRIM.
- **Any other Brim sample** is reported. None is expected.

**Fallbacks and counting:**
- **FB1** as above.
- **FB2**, only if FB1 fails 2 or 3:
  - Move `Belly-cradle-1/-2` into a separate object 1001: extruder 1, `enable_support` 0, `brim_type` outer_only,
    identical parts and placement. Object 1000 keeps outer_only.
  - Gate 1 must still PASS for the aircraft and cradle roads. Support that re-routes goes to G-SUP under the A11 D rows.
- **Counting.** FB1 and FB2 are lead-inconsistency re-slices and are free under A14.5 (2). Stop rule 11 still has 2
  slices left.
- **If neither passes gates 2 and 3,** the owner decides under stop rule 11:
  - (i) 1R as is: F9 FAIL with 3 islands (128.26 / 125.57 / 1.17 mm) and 8 runs reaching ≤ 3.55 at Z 0.32 on the keel
    flank, underside and facing the stand; keel bond 93.36 mm², about 9× margin;
  - (ii) c994;
  - (iii) a new approach.

  The lead recommends (i) with the A16.5 (2) keel photo.

### A17.2 Item 2: the PB-N15 K0 baseline

**Measured.**
- K0 reads 2.29 @ Z 0.68 PASS (`pbfin-K0.log`), so the control is BROKEN.
- Cause: the coupon's tree(auto) support in X 152–182 lays 607.6 / 168.2 / 127.1 / 96.0 mm at Z 0.20 / 0.32 / 0.44 / 0.56.
  c994 lays 179.9 / 13.8 / 13.5 / 13.2 there, so the coupon has 12× c994's support at Z 0.32.
- With support roads dropped, K0 reads 30.44 @ Z 0.56 FAIL (`pbfin-K0-nosup.log`).
- c994 lays only 13.2–13.8 mm of support per course there, so support-off is the nearer baseline.

**Ruling.**
- `layout_a380.py::proof_plate`: on object `PB-N15-K0` (1001), `enable_support` 1 → 0. K0 keeps its outer-only brim; it
  has no cradle, as in c994.
- K1, K2 and F1 take the final 1Rb brim form: outer_and_inner after FB1; after FB2, the cradle parts become a separate
  object per segment. K1 must mirror 1Rb, or it would prove a brim-less keel that P1F no longer has.
- Re-slice PB-N15 as **PB-b**. It does not count: stop rule 11 counts the one PB print. Cap ≤ 1:30:00 / 15.00 g /
  0 changes.

**Gates and controls.**
- **K0 baseline.** K0 PB G-FINISH (1) must FAIL at ≥ 10.0 (the diagnostic read 30.44).
  - If K0 still passes: add a `support_blocker` on K0 over X 152–182, |Y| ≤ 9, Z ≤ 1.0.
  - If it passes even then: K0 is dropped, the proof's negative control is the c994 calibration alone (A13.4), and
    that is disclosed. Stop.
- **K1, F1 and K2 identity.** Roads at Z ≥ 0.32 must match the current coupon at H ≤ 0.050 and dE ≤ 0.002. If they do
  not, re-read PB G-FINISH, G-PB-BACK (W)/(B) and K2 G-CRADLE (1).
- **Course 1.** G-PB-BACK (B) is re-read against 1Rb in every case, because the brim changes course-1 backing.
- **Photo.** K0's photo is the negative control of the photo gate: K0's underside must show open lines or ribs at
  Z 0.56 where K1 shows none. If K0 prints closed, the photo comparison proves nothing. That is disclosed, and the
  A16.5 (2) P1F release photo becomes the proof.

### A17.3 Item 3: K2 G-CRADLE (1) — ACCEPT in the A13.4 region

**Measured** (`k2-cradle1.log`):
- Z ≥ 0.56: 5867 samples. Clause 1: 30 off, all at 0.24. Clause 2: 0.
- The Z < 0.56 strip: 1112 samples, all at 0.12.

**Where the 30 are** (the builder's sites, spot-checked):
- 11 lie within 0.62 of the cut planes X 152 and 182.
- 19 lie on the Z 0.80 inner wall at |Y| 6.87–7.11, X 169.2–178.8, at the K2 section edge (62.52 mm² at Z 0.80).
- None lie inside the A13.4 region (|Y| ≤ 6 and ≥ 3 from the cuts).

**Ruling.**
- K2 G-CRADLE (1) is read in the A13.4 region, where it PASSes with 0 off.
- Reason: K2 only proves fallback (c), the 0.12 gap, and its proof region is A13.4. The 30 off-region samples sit at
  the 0.24 production gap, the K1 construction, so they do not misstate what K2 proves.
- C-K2-GAP24 (OK) stands, and nothing is added. The acceptance holds only while PB-b keeps K2 road-identical at
  Z ≥ 0.32.

### A17.4 Item 4: C-FIN-PIX restated

**The A15.3 premise was wrong (lead error).**
- A15.3 took the last 0.10 of one road as about 0.042 mm², 6.6 px.
- In fact the best of 6070 candidates removes 0.00041 mm² of first-deposition area (`plant.json`), because neighbouring
  roads cover the capsule.
- So the plant broke the control; the gate did not fail.

**The restated plant.**
- Same cell: fore, Z 23.48, F 0.1536 (24 px). c994 is 0.1600; the band is 0.0128.
- Delete whole roads that deposit first in the cell, in descending order of their first-deposition area there. Re-read
  F after each deletion.
- Stop deleting once |ΔF| ≥ 0.0256 mm² (4 px, twice the band). (4) must FAIL. Record the roads deleted.

**Fallbacks.**
- If deleting every first-deposition road in the cell cannot reach 4 px, use the largest-F fore cell at Z 23.24–24.08,
  the A15.3 seam band.
- If that fails too, C-FIN-PIX is BROKEN and the A15.3 2-px band is unproven. (4) is then read at the A13 ±0.5 %, and
  the ±1-px cells go to the owner with their numbers.
- C-FIN-CLIP stays.

### A17.5 Item 5: C-D7-OUT re-sited

**The old site.** The c994-named site (D5 run 4, z 3.80, body (123.52, 18.56)) has no N15 interface on 1R: frac 0.0,
so the plant is a no-op. The builder correctly reported it BROKEN.

**The adopted rule.** C-D7-OUT is the builder's rule, fixed before the full read (PROGRESS 07:37, `d7_drift.py`
8a425accf035, C-D7-OUT-RUN):
- take an N12-supported run ≥ 2.0 outside Ω ⊕ 3.0 that is N15-supported ≥ 0.90;
- delete the largest N15 interface road within 0.40 of it on its gap course.

It is sited on 1R rows, or on 1Rb rows if G-LOCAL-1Rb fails.

**Pass condition, fallbacks and stop.**
- The plant must alter ≥ 1 road, and that D row must FAIL.
- On NO SITE, take the next-largest qualifying run, up to 5.
- If none of the 5 works, the control is BROKEN. The D4–D6 rows outside Ω ⊕ 3.0 are then not dispositioned and go to
  the owner under A16.5 (1).
- The named z 0.20 D6 site is on course 1, with nothing under it. It is correctly NO SITE and is not used.

### A17.6 Stop rule 14, cost and order

**Stop rule 14.**
- This amendment allows the FB1 and FB2 P1F re-slices (free under A14.5 (2)) and one PB-b re-slice, plus its one
  blocker variant. Nothing else.
- Any miss after that goes to the owner under A16.5 (1) and stop rule 11. No DISPUTE on the brim form.

**Cost.**

| Item | Estimate | Cap |
|---|---|---|
| 1Rb (P1F) | ≤ 21:31:21 / 242.92 g / 191 | 21:58:18 / 244.66 / 197 |
| PB-b | ≤ 1:30:00 / 15.00 g / 0; K0 support-off lowers it | same |
| Kit | unchanged | 54:34:31 / 680.37 / 708 |

The stand is unchanged.

**Order.**
1. 1Rb: slice, then G-LOCAL-1Rb, F9, G-BRIM-KEEL, C-NB-1R, C-BRIM-KEEL and C-LOCAL-1Rb. Let the running D7 read on 1R
   finish; it carries over if G-LOCAL passes.
2. On 1Rb: the keel-ROI G-FINISH and A16 keel disposition; G-DRIFT-SKIN at Z 0.20 with D-BRIM and C-D-BRIM;
   C-CLASS-BRIM (L ≥ 1.0).
3. PB-b: K0 FAIL, the K1/F1/K2 identity, and G-PB-BACK against 1Rb.
4. C-FIN-PIX (restated) and C-D7-OUT (its rule).
5. Print PB-N15 and take the photos.
6. Pack 6 + 1 with 1Rb.
7. Validation.

### Visible loss

None. The mesh is unchanged. The keel brim returns to its c994 / N12 state. Its removal mark is on the keel contact
(X 149–187, |Y| ≤ 2.9), which faces the stand. K0 support-off changes only the proof coupon.

## Amendment 18: P1F closed (lead, 1 Jan 2027, 08:45 EET)

This is the final P1F ruling. It answers the conductor's four items on `finish/a17/OWNER-14.md` and PROGRESS 07:57–08:16.
Stop rule 15 (A18.5) ends P1F rulings.

### A18.0 Lead evidence (files in `n15/rulings/a18/`)

- **1R → 1Rb differences, per course (plate G-code, M73 / layer-number lines ignored).**
  - 9 of 376 courses differ: Z 0.20 (the brim) and Floating-vertical-shell (FVS) re-plans at Z 1.88, 41.48, 41.60, 42.08,
    42.56, 42.68 and 44.36. Z 42.80 differs only in order.
  - Only FVS roads differ on the 8 courses above Z 0.20.
  - `local_a18.py` (624fb5f85362 → `local_a18.json` 675ab732bdc9) reads each FVS road present in only one stream against
    the other stream, point-sampled at 0.025, in both directions. Over 0.050: **0 roads on every course**. Maximum H is
    0.0290 (Z 1.88).
  - So 1Rb is 1R plus the brim plus an internal FVS re-phase of ≤ 0.029. Nothing visible changes.
- **Off-list z 5.36 bridges (bun / bcount), X 92.9–99.8, |Y| ≤ 0.52** (`spot_a18.py` f9b674bc25cc → `spot_a18.json`
  f7455d029259).
  - All 11 sampled bridge roads have aircraft roads below them at the same XY: 5–17 courses, from Z 2.36–2.60 up to Z
    2.96–5.24.
  - They span an internal cavity (the ballast-pocket region), not the belly skin.
- **Off-list z 12.32 support runs at body (138.65, ±20.7)** (wing root, body Z 20.54).
  - The nearest aircraft roads are Inner wall and Overhang wall. Aircraft material lies below them at the same XY, up to
    Z 9.08–12.20 (37–63 courses).
  - The overhang is closed from below (a ≤ 3.24 enclosed gap), not the exposed underside. G-FINISH (1) on 1R lists no
    exposed road there.
- **Slice evidence taken from the builder as reported:** F9 on 1Rb reads 0 / 0 / 1; G-BRIM-KEEL reads 0.917 / 0.768 /
  0.079; FB2 is −101 and the diagnostic is 245.92 g. The F9 rule text (lines 344–392) was re-read.

### A18.1 The P1F slice is 1Rb

**RULED: P1F = 1Rb** (`p1f/a17-slice/fore.gcode.3mf`, file 8b3f2e9664cf, plate G-code b186e416af92).

| Read | 1R | 1Rb | FB2 |
|---|---|---|---|
| F9 islands / (2) / (3) | 3 / 8 / 13 | 0 / 0 / 1 (a cradle road, A18.2) | 3 / 7 / 10 (diagnostic) |
| G-BRIM-KEEL (a) / (b) / (c) | 0.013 / 0.012 / 0.126 FAIL | 0.917 / 0.768 / 0.079 PASS | 0.013 / 0.012 FAIL |
| Cost | 21:30:21 / 242.77 g / 191 | 21:30:55 / 242.86 g / 191 | no slice (−101); diagnostic 245.92 g > 244.66 |

- There is no measured reason against 1Rb:
  - it is 1R plus the keel brim (A18.0);
  - it restores the c994 / N12 keel bond (the A17.0 stability read was taken without that brim);
  - its one F9 row is a removable cradle road that 1R also has.
- My A17 line "recommend (i) 1R" predates 1Rb and is **withdrawn**.
- **OWNER-14 is closed with no owner choice.** The builder followed A17's stop rule 14 correctly. A18 settles the miss as
  a specification gap (A18.2), not as a trade-off. REPORT records OWNER-14 as "superseded by A18, not asked".
- **FB2 is rejected.** It cannot be sliced, it is over the gram cap, and it fails F9 and G-BRIM-KEEL.

### A18.2 F9's scope for cradle roads

**RULED.** F9 (`paths_a380.py::nearbed()`) judges **aircraft roads only**. Its subjects are chains whose roads are
neither a non-aircraft role (Support, Support interface, Brim, Skirt, Prime tower, Wipe, Custom) nor cradle-classified.
"Cradle-classified" means `cradle_class.classify`, the A13.3 definition: every 0.05 sample lies within the Belly-cradle
section ⊕ 0.25.
- **Backing is unchanged.** A sample is backed by any prior-course road of any kind, cradle roads included. The 0.25
  radius, the 0.025 sampling, 1.20 / 2.00, the Z 0.32 / 0.44 courses and the chain definition are all unchanged.
- **Why.** F9's written subject is the keel-flat shallow overhangs of the aircraft (body X 133.8–195.0, "What these roads
  are"). A13.3 already makes every cradle road SUP-R (removable support) in every reader. F9 was written before the cradle
  existed. This is a definition gap. No threshold moves.
- **Sanity (binding).** 0 excluded roads may have a midpoint inside the aircraft P1F mesh section at that course. This is
  the same section G-BRIM-KEEL uses. Report the count of excluded roads per course.
- **Residual (disclosed).** On 1Rb, chain 607 is a Z 0.32 cradle Sparse-infill tail at body (141.10, −12.03):
  - reach 0.342, length 2.234 (0.234 over the aircraft limit), anchored at the start, 31 roads;
  - inside Ω, about 9 from the keel.
  - Worst case, a 0.12 lift of removable cradle infill under a 0.24 gap. G-CRADLE (2)–(5) still bind on the cradle top.
    Visible loss: none.

**Controls (each must print NEGATIVE CONTROL OK):**
- **C-F9-SCOPE-AIR.** On 1Rb, insert a travel in the longest unbacked aircraft run at Z 0.32 in X 133.8–195.0 (F8's
  chain 824, or its renumbered successor), so that it leaves a free tail > 2.00. Scoped F9 must FAIL (2) or (3). This
  proves aircraft roads beside the cradle are still subjects.
- **C-F9-SCOPE-ALL.** The same 1Rb read with the scope switched off (`--f9-scope all`) must reproduce 0 / 0 / 1, the
  chain-607 row, length 2.234 ± 0.01. This proves the PASS comes from the scope, not from a lost road.
- **C-NB-1R** and **C-BRIM-KEEL** stay as written in A17.

### A18.3 What the 1Rb reads must show

**Run once, frozen.**
1. G-LOCAL-1Rb and C-LOCAL-1Rb as written in A17.1. The lead's read predicts PASS with H ≤ 0.029; record dE.
2. One full frozen D7 / drift / A11 read on 1Rb: `d7_drift.py` 8a425accf035, `drift_a6.py` 85979653ffa7, about 30 min.
   It supersedes the 1R read in `finish/a16/d7/`.
3. If G-LOCAL-1Rb PASSes, every other A15 / A16 result on 1R carries over, as A17.1 states. If it FAILs, re-read the
   binding set below on 1Rb.

**Brim roles.** The A17.1 roles stand as written:
- Keel brim: ≤ 2.0 from a permanent first-course road, gated by F9 and G-BRIM-KEEL, with D-BRIM in G-DRIFT-SKIN.
- Cradle brim: > 2.0 from that and ≤ 6.0 from a cradle first-course road, classed SUP-R.

D-BRIM's "while F9 PASSes" means F9 as scoped in A18.2. The cradle changes the brim by design. The outer brim around the
cradle (raw 4070.9 mm) is cradle brim and is read only by G-SUP. A brim sample in neither class is reported, and none is
expected.

**Binding on 1Rb (PASS required).** These bound print risk and finish:
- G-DRIFT-SKIN at 0.050 / 0.002 on the whole plate, with only D-BRIM and the A13.3 SUP-R classes. C-D-BRIM and
  C-CLASS-BRIM must print OK.
- F9 as scoped, G-BRIM-KEEL, and the A18.2 sanity count 0.
- G-FINISH (1)–(5), with the A16.1 keel-N45 disposition. G-CRADLE (1)–(5), with the A15.4 / A16.2 dispositions.
- G-SUP (1) settings and G-SUP (3) no new scars. G-DRIFT-INT (2) density and (4) containment.
- **The z 0.32 keel-flank banch rows** (15 on 1R, X 146–183, |Y| 1.7–3.2, one foot 0.0). These are caused by the lost
  brim and must read 0 on 1Rb. If any remain, they are F9 subjects and F9 must still PASS.

**Disclosed FAIL-as-written (no re-rule; record the 1Rb numbers in REPORT and REVIEW).** 1R values are shown; 1Rb is
expected within ±5 % because only internal FVS changed:
- G-DRIFT-INT (1) bridges and (3) flow, 247 roads on 1R.
- G-SUP (2) coverage and (4) material: 9.118 g against N12's 7.342 g. The P1F total of 242.86 g stays within the cap.
- D7 condition: support E outside Ω ⊕ 3.0 is +5.695 % (1223.389 against 1157.469 mm, +0.20 g), in bins 60 / 100 / 260.
  This is plate-wide support re-routing (the A6 finding) with no new scar (G-SUP (3)).
- D5, z 3.80, body (123.52, 18.56):
  - anchored; the longest unsupported stretch is 5.896, within the 5.998 cap;
  - lost supported length 4.953 against the 2.00 cap;
  - on the fairing underside, inside G-FINISH (1)'s ≤ 10.0 bound.
- D6: 81 sflow rows (Support flow). Support only, not visible.
- Off-list rows:

  | Rows | Where | What they are |
  |---|---|---|
  | 1 bcount, 32 bun, 2 banch | z 5.36 | Internal cavity (A18.0) |
  | 80 flow | — | Internal solid infill |
  | 6 run | z 12.32 | Support under a closed wing-root overhang (A18.0), 0.59–0.70 supported on 5.8–5.9 runs |
  | 1 mat | — | Material |

- **Rows tied to a BROKEN control** are **not accepted** under their D-disposition and stay disclosed FAIL:
  - C-D3-F-AREA and C-D3-F-SEG: no site at z 42.56. This covers the D3-F far FVS rows, which are internal.
  - C-D5-III-C and C-D5: no site. This covers the D5 rows.

  No re-siting. An unproven disposition is reported as unproven.
- **R-D3-LEAD FAIL.** The builder's reader numbers stand: D3-F maximum 1.083, run 3 lost 0.752. My A11 spot values
  (0.932 / 1.343) are withdrawn as superseded.

**If a binding read FAILs on 1Rb.** The builder writes one owner note: 1Rb as disclosed, or the c994 P1F. It gives
the failing numbers and the lead's recommendation: 1Rb unless the failure lies on an exposed aircraft surface. No DISPUTE,
no re-slice.

### A18.4 PB-N15

Proceed as A17.2 with the brim form of 1Rb:
- K0 is support-off.
- K1, K2 and F1 use outer_and_inner.
- One PB-b re-slice plus its one blocker variant (stop rule 14).

G-PB-BACK is read against 1Rb. A17.3 stands for K2.

### A18.5 Stop rule 15, cost and order

**Stop rule 15 (final).** After A18 there is no DISPUTE, amendment or P1F re-slice. The only route to the owner is the
one A18.3 owner note. Anything left goes into REPORT / REVIEW as disclosed, with numbers and the 1Rb sha.

**Cost.** Against the P1F cap of 21:58:18 / 244.66 g / 197, 1Rb reads 21:30:55 / 242.86 g / 191. The margin is 0:27:23,
1.80 g and 6 changes. The kit changes by +0:00:34 / +0.09 g / +0 against 1R and stays within 54:34:31 / 680.37 / 708. The
stand is unchanged.

**Visible loss.** None. The mesh is unchanged. The keel brim returns to its c994 / N12 state, and its removal mark faces
the stand. The C35 finish fix (the cradle) is kept in full.

**Order.**
1. 1Rb: G-LOCAL-1Rb and C-LOCAL-1Rb; scoped F9 with its sanity count, C-F9-SCOPE-AIR and C-F9-SCOPE-ALL.
2. The full frozen D7 / drift / A11 read on 1Rb, with C-D-BRIM and C-CLASS-BRIM.
3. The keel-ROI G-FINISH on 1Rb, if G-LOCAL fails.
4. PB-b, then print PB-N15 and take the photos.
5. Pack 6 + 1 with 1Rb, updating REPORT and REVIEW (the A18.3 disclosures and OWNER-14 superseded).
6. Four-model validation.

## Amendment 19: validation fix V01 (G1 stop lands), D01, D02 (lead, 1 Jan 2027, 13:00 EET)

This is a validation ruling on the shape critic's V01 (B2) and the defender's D01 and D02.
- Evidence: `rulings/a19/spot_v01.py` (sha 466e29697e3d, n13 venv, run_c994 print-frame STLs, x = u, y = v).
- Renders: `gear/run6/present/close-{W,B}-{side,oblique}-{n12,n15}.png`.

### A19.0 Scope of stop rule 15
- A18.5 ends DISPUTEs and P1F re-slices. Line 3659 says: "Stop rule 15 (A18.5) ends P1F rulings." It does not remove the
  PROCESS step validation → fixes, and G1 is not P1F.
- V01 is a non-conformance to binding text found in validation. F4 (line 165) and A2.1 (line 623) require the lands to be
  "inside |v| ≤ 0.90" and "hidden". V01 is not a design dispute, so it may be corrected here.
- A19 has its own stop (A19.4). P1F stays frozen, and no DISPUTE may follow from A19.
- **Lead miss, recorded.** A3.2 (line 851, "the over-travel land's full-width block") and A9.2 R1 (the 0.20 aft face seen
  between the tyres) described the full-width land but did not flag the F4 breach.

### A19.1 Lead measurements on c994

| # | Item | Measured |
|---|---|---|
| L1 | Land extents (plan sections at z 4.35–6.95) | **Fore (over-travel) land:** W u −3.80..−3.07, B −3.60..−2.50, \|v\| ≤ **1.82**, z 4.25–**6.90**. **Aft (hang) land:** W u −0.43..1.70, B −0.13..1.70. It is cheek posts at \|v\| 1.04–1.82 up to z ≈ 5.50, then full width \|v\| ≤ **1.82** up to **7.00**, which is the tyre crown. The critic's numbers are confirmed |
| L2 | Leg span the lands must stop | Eye \|v\| ≤ 0.64. Neck and slider \|v\| ≤ **0.75** W / **0.80** B (sections z 6.2–6.85). No leg material lies at \|v\| > 0.80 in z 4.25–7.00, so the land band at \|v\| 0.90–1.82 never bears |
| L3 | Contact locus: leg section at v = 0, rotated about the pin (0, 3.50) to the gated angles | **W over-travel −4.004:** the fore land's top corner, u −3.09, **z 6.90**, distance 0.000. **W hang +18.402:** u −0.39, **z 6.60**. **B hang +12.004:** u −0.09, **z 6.34**. **B over-travel:** nearest at z 6.90 (CAD 0.376; the play re-solve in G-OVER closes it). So the fore land's top at 6.90 is functional, and the hang land above 6.60 (W) / 6.34 (B) is not |
| L4 | Side-visible land (outline minus tyre discs; axles W −6.35/2.15 and B −10.60/−2.10/6.40, r 3.50) | W 1.277 fore + 0.899 aft = **2.18 mm²**; B 0.071 + 3.03 = **3.10 mm²**. All of it is the cheek-plane face at \|v\| 1.82, which is **0.23** (W) / **0.68** (B) behind the tyre's inner face |
| L5 | Renders | close-W-side-n15 shows two grey blocks at tyre-crown height either side of the piston. close-W-oblique-n15 shows boxes filling the space between the tyres. N12 has neither. **V01 is visible** |

I **reject** the critic's "fbox top 6.90 → 6.45". L3 shows the W over-travel contact is at the top corner, z 6.90, so
cutting to 6.45 removes the bearing face and moves the stop.

### A19.2 Decision: (b), a removal-only G1 change with the stops unchanged by construction

**File and function.** `build/scripts/n15/upright_a380.py::main_unit`, after the cheek-humps loop and before
`# axles and wheels`. Add the constants and their CLI flags:
- `LAND_V = 0.90` (`--land-v`);
- `LAND_BASE_Z = 4.58` (`--land-base-z`);
- `HANG_JOINT_Z = 6.02` (`--hang-joint-z`);
- `HANG_TOP = {"W": 6.86, "B": 6.62}` (`--hang-top-w`, `--hang-top-b`).

```
# A19 (F4 conformance): the lands bear only at |v| <= 0.80; trim everything outside |v| <= LAND_V above the base/joint,
# and lower the hang land to its contact + 0.26/0.28
ub_f, ub_h = lands["over"].bounds, lands["hang"].bounds
VO = CHEEK[1] + 0.10
for s in (1, -1):
    v0, v1 = sorted([s * LAND_V, s * VO])
    truck -= prism_uz(box(ub_f[0] - 0.01, LAND_BASE_Z, ub_f[2] + 0.01, 7.20), v0, v1)
    truck -= prism_uz(box(ub_h[0] - 0.01, HANG_JOINT_Z, ub_h[2] + 0.01, 7.20), v0, v1)
truck -= prism_uz(box(ub_h[0] - 0.01, HANG_TOP[kind], ub_h[2] + 0.01, 7.20), -VO, VO)
```

**Geometry.** Nothing else in the truck lies in these boxes: the cheeks end at 4.30, the pin is below 4.58, and the stub
axles are at |v| ≥ 3.90. The leg is a separate manifold.
- **Fore land:** full width only from z 4.25 to 4.58, a 0.33 base. Above that it is a fin at |v| ≤ 0.90 (1.80 wide). Its u
  thickness is unchanged (W minimum 0.492, A9 R1).
- **Hang land:** the posts and the full-width lintel end at 6.02, giving a 0.52 joint over 5.50–6.02. Above that, a core
  at |v| ≤ 0.90 runs up to **6.86 W / 6.62 B**. That is contact + 0.26 / 0.28, and 0.14 / 0.38 below the tyre crown.
- The leg's contact span (|v| ≤ 0.80) stays inside the 0.90 core, so F4's angles are unchanged by construction.

**Visible result** (spot_v01, A19 trims applied to the c994 sections):

| View | W | B |
|---|---|---|
| Front / oblique, land width | 3.64 → **1.80** (−51 %) | same |
| Air each side between land and tyre | 0.23 → **1.15** | 0.68 → **1.60** |
| Side, cheek-plane face visible | 2.18 → **0.19 mm²** (−91 %) | 3.10 → **1.33** (−57 %) |
| Side outline, orthographic | 2.18 → **1.80** (−17 %) | 3.10 → **2.40** (−23 %) |

- Residual: the W fore fin, 1.28 mm² between the tyres (z 5.90–6.90, A9 S2), is the over-travel bearing face (L3). It
  stays and is disclosed. It now sits 1.15 behind the tyre face instead of 0.23.
- Nothing is lost: the change is removal only.
- F12 (≥ 0.45): fin 1.80 × ≥ 0.49, joint 0.52, posts 0.78.

**Cost.** About 10 mm³ less per unit, so G1 is about −0.05 g and under 1 min shorter, with 55 colour changes
(unchanged). The kit stays at 53:25:30 / 677.89 g / 667 against the F13 maxima 54:34:31 / 680.37 / 708.

### A19.3 Gates and controls

No existing threshold changes.

**New gates**
- **G-LAND-V (CAD).** On the WR, WL, BR and BL truck alloy in the land zones:
  - max |v| ≤ **0.905** for z ≥ 4.60 (fore, u < −2.0);
  - max |v| ≤ **0.905** for z ≥ 6.04 (aft, u ≥ ub_h[0] − 0.05);
  - max z in the aft zone ≤ HANG_TOP + 0.005.
- **G-LAND-V-DEP (G1 G-code).** Alloy roads in the same zones (courses ≥ 4.70 fore / ≥ 6.14 aft): max(|v_c| + w/2)
  ≤ **0.95**, and no alloy road above HANG_TOP + 0.06 in the aft zone.
- **G-TRANSFER** (the stand chain is not restarted):
  - (i) Every G1 STL except the 4 main-unit alloy STLs is SHA-identical to run_c994. For each alloy STL,
    vol(new − c994) ≤ **0.001 mm³** and vol(c994 − new) ≤ **15 mm³**, with all of the removal inside the A19 boxes.
  - (ii) The F4 angles match c994 to **±0.004°** (G-HANG 18.402 / 12.004; G-OVER −4.004; table 17.246 / 10.965), with
    the same active land IDs.
  - (iii) Total Δmass ≤ 0.10 g, |ΔCoM of the truck| ≤ 0.05 mm, and G-RETURN ≥ 0.888 (c994 2.070 / 2.075).
  - **Why this is enough:** with the pose unchanged, a subset of the gear can only be farther from any stand part. So
    S-STAND, G-LIFT CAD, world, tail-strike and seat_mains carry over from run_c994.
- **G-G1-LOCAL.** Every G1 road outside the land zones (dilated 0.50 in u and v, z ≥ 4.25) matches lay_c with
  H ≤ **0.002** (the A6 reader), and 0 are over.
  - PASS: every deposited G1 gate outside the zones carries over from lay_c, including G-LIFT dep's deposited gear. That
    covers G-STRAP, G-EYE, G-PIN, G-CATCH with its 11 controls, G-OVH-LAMP, G-WSTRUT, G-WEB-R4 and the A9-IDENT rows.
  - FAIL: rerun that whole deposited set on the new slice, with the reader unchanged.

**Reruns in the zone**
- The F4 CAD and deposited sweep: G-HANG, G-OVER, G-TABLE-CLEAR, G-RETURN, G-SWING. The readers must sample
  |v| ≤ 0.80. Report the set of v values; no other reader change.
- G-STOP-AIR ≥ 0.20.
- F12 THIN/ENGRAVE in u −3.85..1.75, z 4.25–7.00: 0 new items.
- G-COMP and G-RETAIN.
- G-IDENT and A9-IDENT, with differences only in the zones.
- G-SOURCE.
- F13 on G1: changes = 55, grams ≤ 29.32, time ≤ 2:33:22 + 0:00:30.

**Kit and evidence**
- Re-pack all 7 plates.
- BYTE-ID on P1A, P2, P3, P1F, STAND and PB-N15.
- K-MEMBERS, K-ROLES, K-PASSED, K-NOMODEL, F13 ×5 and G-KIT-SHA.
- Renders: close-{W,B}-{side,oblique}-n15 with the same `present-cams.json`, plus a V01 figure (c994 | A19) at those
  4 cameras.

**Negative controls (each must FAIL)**
- **C-LAND-C994:** G-LAND-V and G-LAND-V-DEP on run_c994 / lay_c. Expected: |v| 1.82, top 7.00.
- **C-LAND-110:** a `--land-v 1.10` build.
- **C-HANG-TOP:** `--hang-top-w 7.00 --hang-top-b 7.00`; the top clause must fail.
- **C-TRANSFER-BUMP:** add a 0.10 cube on the W beam underside, outside the c994 truck; G-TRANSFER (i) must fail.
- **C-G1-LOCAL:** on lay_c, move one outer-wall road at z 2.00 by 0.010 in u.
- **F4's three controls** (planted stop, table contact, no_hang_land), rebuilt with the A19 trims, must each fail as
  before.

### A19.4 Fallbacks and stop
1. Build once into a fresh `gear/run7/run_v01` with the A19.2 values.
2. If any F4 angle moves by more than 0.004°, the active pair changes, or G-STOP-AIR falls below 0.20, rebuild **once**
   with `--hang-top-w 7.00 --hang-top-b 7.00`. This keeps the narrowing only, so the cheek-plane face reductions
   (−91 % / −57 %) still hold.
3. If that build fails F4, F12 or G-LAND-V, or if G-TRANSFER fails so the stand chain would have to restart, ship the c994
   G1 with V01 disclosed. The text: "V01 DISCLOSED-FAIL (F4): the stop lands span |v| ≤ 1.82 (ruled ≤ 0.90), 3.64 wide,
   with tops at z 6.90 / 7.00, level with the tyre crown. Side-visible 2.18 mm² (W) / 3.10 mm² (B) per truck side. They
   read as grey blocks between the tyres beside the piston." It goes in REPORT §7, REVIEW and README "detail lost".
   - No third build, no DISPUTE and no owner question.
- The G1 jobs run in the second slot under the existing monitor (memory free ≥ 30 %, swap < 14 GB). The stand chain
  keeps priority.

### A19.5 D01, D02, V02–V05

**D01: publish proceeds with A10 NOT ACCEPTED** (0 native witnesses), disclosed.
- Reason: the delivered file is the G-code-only 3MF (0 objects, 7 plates of stored G-code; A13 PASS), so printing never
  re-slices. A10 governs only the editable re-slice path.
- Add this owner step to the README: "Before re-slicing any editable project in Bambu Studio 02.09.01.70, open it and check
  P1F: layer 0.12, Arachne, 3 walls, prime tower 45, preheat 10, and the two cradle parts as their own objects with their
  overrides. If any differ, do not re-slice; print `<Model>.gcode.3mf`."
- Do not script the owner's running application. Do not wait for an owner witness.

**D02: refit the camera; do not relabel.**
- Fit the G-DAYLIGHT camera on **airframe landmarks only**: at least 8 of the nose tip, tail-cone tip, fin tip, wingtips,
  stabiliser tips, nacelle lips and wing–body fairing points visible in the owner image. Use 0 gear points and hold out
  at least 2 airframe points.
- Accept the fit if the held-out residual is ≤ **3.0 px**. The daylight margin is 0.838 mm = 3.056 px (defender D02), so
  a smaller registration error cannot flip the verdict.
- Re-render the same-hash meshes and re-read G-DAYLIGHT at the unchanged ≥ +1.20. A19 does not enter the daylight path:
  the lands sit inside the truck, below the tyre crown.
- Controls: **C-FIT-GEAR** (the N14 12-point fit with 6 hubs, fed to the provenance check, must FAIL); the 5 F2 controls
  rerun.
- If the held-out residual is > 3.0 px or daylight is < +1.20, record the registration component as DISCLOSED-FAIL. The
  +2.333 fixed-camera gain and the 3D clearance 3.455 are stated as evidence. No geometry change.
- This is light work and runs now, in parallel.

**V02–V05**
- **V02** (BLG shoulder +0.828; drag brace 0.16–0.28 below the skin): from N12. Disclosed with these numbers; not in A19.
- **V03** (+1.80 dual display): ruled in F2; disclosed.
- **V04** (plain inner tyre faces): disclosed, no change. They face the cheeks across 2.05 / 2.50, in shadow.
- **V05** (frozen OML): A18.5; disclosed.

### A19.6 Order and validation delta
1. Stand chain: **do not stop it.** G-TRANSFER carries its results over.
2. Builder, in this order:
   1. the A19.2 build;
   2. CAD zone gates and controls;
   3. G1 re-slice;
   4. G-G1-LOCAL;
   5. deposited zone gates and G-LAND-V-DEP;
   6. re-pack and K/BYTE-ID;
   7. 4 renders and the V01 figure;
   8. REPORT, REVIEW and README (the V01 residual line, the D01 step, the D02 result).
3. D02 refit in parallel.
4. Validation delta on the new kit SHA: the lead and the shape critic check **V01 only** (G-LAND-V lines and the 4 matched
   crops). The challenger and defender are called only if G-G1-LOCAL FAILs.
5. Estimate: about 2.5–3 h of builder time in the second slot.

### A19.7 Validation note (lead, 14:40, kit/a19 SHA 8646d0d4…20d0, verified): V01 re-check

This note records the V01 result and closes three handling questions. It changes no geometry and no threshold.

**My measurement.** `rulings/a19/spot_v01_recheck.py` (sha 6be07dc45232) compares the run_c994 and run7/run_v01
print alloy STLs:

| Unit | max \|v\| fore / aft | aft top | F4 contact (locus) | side outline | cheek-plane face |
|---|---|---|---|---|---|
| WR c994 | 1.820 / 1.820 | 6.98 | −4.004 @u −3.09 z 6.90; +18.402 @u −0.39 z 6.60 | 2.176 | 2.176 |
| WR v01 | **0.900 / 0.900** | **6.86** | identical | **1.797** (fore 1.277 + aft 0.520) | **0.188** |
| BR c994 | 1.820 / 1.820 | 6.98 | +12.004 @u −0.09 z 6.34 | 3.101 | 3.101 |
| BR v01 | **0.900 / 0.900** | **6.58** | identical | **2.402** | **1.328** |

- Every number matches the A19.2 table within 0.01 mm²: 1.80 / 2.40 and 0.19 / 1.33.
- The builder's G-LAND-V (0.900, 6.860 / 6.620) and G-LAND-V-DEP (0.899–0.903 ≤ 0.95; aft tops 6.92 / 6.56) agree with my
  read. The W deposited top of 6.92 equals the HANG_TOP + 0.06 limit and is not above it, so it passes as written.
- The V01 figure (`gear/run7/present/V01-figure.png`) shows the oblique crops narrower, with the diff confined to the
  lands. The side crops still show the fore fin; that is the A19.2 residual.

**V01: CLOSED-WITH-DISCLOSURE.**
- The F4 |v| ≤ 0.90 conformance is met in CAD and in the deposit.
- The remaining side outline is the disclosed residual: the W fore fin (1.28 mm², z 5.90–6.90, the over-travel bearing
  face) and the B aft core (2.33 mm²). Both sit 1.15 / 1.60 behind the tyre face, and are 1.80 wide instead of 3.64.
- REPORT §7, REVIEW and README state this residual with these numbers.
- Condition: every lay_v01 control (17 plants and the 3 G-CATCH re-slice controls) reads NEGATIVE CONTROL OK. If one
  reads BROKEN where it was OK on lay_c:
  1. Re-site its plant once to the road the gate actually reads.
  2. If it is still BROKEN, G1 reverts to lay_c / c994 under A19.4(3), with the DISCLOSED-FAIL text.
  - There is no DISPUTE.

**Identity handling: confirmed.**
- A9-IDENT and A10-IDENT stay "FAIL as written (pre-A19 bases run_b / run_c1014)". A19 makes them fail by construction.
- A19-IDENT (a19_ident.py 2aba1dc87755) is the ruled re-based identity. It reads PASS: exactly 8 truck-alloy STLs differ
  from c994 (4 print-frame + 4 body-frame, as ruled), and 30 are SHA-identical. Its control C-A19-IDENT is OK: run_c1014
  differs on the white legs.
- A19-GIDENT-ZONES is FAIL-AS-WRITTEN: 7 sites outside the zones. This is the same seam shift that failed G-G1-LOCAL
  (max H 0.0304, walls only, all 4 main units; N, infill and tower identical). The A19.3 FAIL branch was applied: the full
  deposited set was rerun, 108 PASS / 4 G-IDENT FAIL, the same verdicts as lay_c. That rerun is the remedy, so this
  check adds no blocker.
- The new BR clause-5 deep-void wall is 0.395 against 0.40 (lay_c 0.403), at z 5.84, u 0.814, v −1.354.
  - It is below HANG_JOINT_Z 6.02, where the CAD is unchanged, and its mirror at v +1.352 stays 0.403. So it is a 0.008
    seam shift, inside the G-IDENT[G1] BR verdict that already stands per A5.
  - It is disclosed in REPORT §8(f). It is not a blocker.

**C-TRANSFER-BUMP: my control defect.** A 0.10 cube adds exactly 0.001000 mm³, which equals the ≤ 0.001 limit. The
control is restated as a **0.12 cube** (0.001728 mm³). The builder's companion run of it FAILs as required, so
G-TRANSFER (i) is proven. The gate is unchanged. Disclose this in §8(f).

**A19.6(4): triggered, and it stands, scoped to G1.** G-G1-LOCAL FAILed, so the written condition holds. I do not waive
it: the G1 deposited evidence is new, not carried over.
- **Challenger (one read, lay_v01 only), after controls_gear finishes:**
  - the paths_gear 108/4 log;
  - G-STOP-AIR, G-LAND-V-DEP, G-CATCH and the 3 re-slice controls;
  - the 17 plant results;
  - the BR 0.395 site;
  - the 0.12 C-TRANSFER-BUMP.
- **Defender (one read):** the V01 figure and the 4 close crops (c994 against A19), as a regression guard for lost
  resemblance. It reads no G-code.
- Both run in parallel, with light reads only (memory free ≥ 30 %, swap < 14 GB). Each returns ACCEPT, or a numbered
  blocker against an A19 line.
- There is no panel restart, no DISPUTE and no P1F work; stop rule 15 stands. A blocker from either read is settled by
  A19.4(3): ship lay_c with the V01 DISCLOSED-FAIL text. There is no further build.

## Amendment 20: DISPUTE A6 (F6 fallback 2), main-leg seats on WR, WL, BR, BL (lead, 1 Jan 2027, 20:10 EET)

**Decision: FIX, on G1 only.** Relieve each main shoulder conformally to its host below the land, and centre the W tenon
by 0.059. P2 and P1F are not touched (no host cut). Stop rule 15 freezes P1F only (A19.0), so a G1 fix is in scope, as
in A19. N passes and is not touched.

### A20.1 Measured cause (lead spot checks, `rulings/a20/`, CAD, same hosts as `seat_mains.py`)
- **The legs are N12 geometry.** The run_v01 WR body leg is identical to the N12 WR leg-upper in the crop: the same bbox
  [162.418, 24.446, 14.875 … 170.600, 32.999, 21.575], the same seat shift −0.4922 and the same overlap 0.01497 mm³
  (`spot_seat_w.py` 768c3265). The N12 kit was never printed (REVIEW.md:249), so no print evidence speaks for it.
- **The host slopes through the land.** 0.25 grid maps (`spot_seat_map.py` 46f4d040, `spot_seat_b.py` ec03b5c0):
  - **W:** the wing underside rises about 0.33 per mm outboard. At dX −2.0 it reads −0.95 at dY −2.50 and +0.45 at
    dY +1.75.
  - **B:** the P1F belly is at the land only for dY ≤ −0.75, on the inboard side. On the X sides it is +0.09 to +0.49
    above the land at dY −0.50 to +0.50, and more than +0.50 from dY +0.75 outboard.
  - **Shoulders:** the N12 shoulders are conformal with 0.09–0.10 air where they were offset (W −0.60 under host −0.51;
    B −0.43 under −0.34). Their flat tread at the land, however, continues past the line where the skin crosses the land.
- **The stop is real.** On W, the tread runs 0.037 (horizontal) into the inboard skin at z 17.71, y 29.649. Vertical
  penetration reaches 0.488 at (167.9, 29.66). 81 of 6153 grid points are deeper than the ±0.025 F6 band
  (`spot_seat_w3.py` ea9cf46c). The builder's `diag_mains_cad.log` agrees:
  - W: touch at dY −1.55, 0.01497 mm³;
  - B: touch at dY −1.80, 0.0076 mm³, seat −0.3447 / −0.3448;
  - deposited: W −0.346, B −0.368.
- **No rigid move clears it** (`spot_seat_w.py`, `spot_seat_w2.py` e69bea5d):
  - whole leg: dy −0.10 gives −0.520, −0.059 gives −0.498, +0.03 gives −0.482;
  - the part below the land alone: +0.10 gives −0.416;
  - tenon alone: +0.300 free; the part below the land alone: −0.4922.

  The tenon does not set the seat height; the shoulder does.
- **The LEAD and SEAT reads follow from the early stop; they are not reader artefacts.** The reader's bands are fixed in
  world Z: shoulder land −0.30…+0.02, rest below land −0.30, plane scan down to land −0.30. With the leg 0.35–0.49 low:
  - the real shoulder sits in the "rest" band, which gives "other faces 0.000";
  - the shoulder band holds only tenon, which gives "shoulder 1.0000";
  - the plane scan ends above the lowered tread, which gives SEAT "none";
  - INSERT air 0.002–0.005 is the stop itself (B at Z 9.97 = land −0.35).

  The same reader reads N correctly: shoulder 0, tip 0.280, patch 3.632. The reader stays at sha 51a7c7ab.
- **Why not disclose.** With N seated and B 0.36 low, pitch ≈ atan(0.36 / 160.0) = **0.129°** against F3's |pitch| ≤
  0.05°. This is an estimate, not a solve. Disclosure would also leave a 0.35–0.49 gap at all four main leg tops. The fix
  costs one G1 re-slice.
- **The W tenon is off-centre.** The P2 socket centre is (167.875, 31.140), 2.25 × 3.00. The N12 W tenon is at
  (167.875, 31.199), 2.05 × 2.80. That gives fit 0.159 / 0.041 in CAD and 0.163 / 0.045 deposited, against F6's
  "0.07–0.13, centred". With the tenons centred by hand, the track would read 62.28 − 2 × 0.059 = **62.162**, outside
  G-TRACK ± 0.10.

### A20.2 Change (file and function)
`scripts/n15/upright_a380.py` (builder's copy under `build/scripts/n15/`).
1. **New `seat_relief(m, host, land, xc, yc, v=0.10, c=0.12, half=2.25)`.** Removal only:
   - For each 0.02 slab z ∈ [land − 1.00, land), take
     `section(host, min(z + 0.01 + v, land − 0.01))`, offset it by c with a mitre join, and clip it to
     |x − xc|, |y − yc| ≤ half.
   - Extrude it as `prism_xy(…, z, z + 0.02)`, union all slabs and subtract the union from the leg.
   - Host material at the land plane is never relieved, so the seating tread under the land ring and everything above
     the land stay N12.
2. **`w_upper_body()`**:
   - Move the N12 part at and above the land (Z ≥ 17.875: the tenon and its key chamfer) by **(0, −0.059, 0)**, so the
     tenon centre goes to Y 31.140. The leg body, strut, stay and track do not move.
   - Then apply `seat_relief` with host = KIT12 `Wing-R.stl` ∪ P1F white (the seat_mains host), land 17.875,
     centre (167.875, 31.140).
3. **`b_upper_body()`**: apply `seat_relief` with host = P1F white (seat_mains `p1f_white()`), land 10.320, centre
   (184.875, 13.160). The B tenon is unchanged.
4. **L hands** come from the existing mirror. Add `--seat-relief-v`, `--seat-relief-c` and `--w-tenon-dy`
   (defaults 0.10 / 0.12 / −0.059).
5. **Output:** a fresh `gear/run8/run_v02` and `gear/run8/lay_v02`.

**F6 is amended to read:** "Keep the N12 main tenons (W tenon centred on its P2 socket, |Y| 31.140), the conformal
shoulders (relieved per A20.2), and the 1.20 key chamfers. Never cut a host."

**Lead trial of exactly this change** (`spot_seat_final.py`; measures at d181093f, vertical air at df2c1231):

| Unit | Removed | Seat shift | Plane | Patch X− / X+ / Y− / Y+ | Tip | Fit ×4 | Air | Vertical air | F12 sliver old → new |
|---|---|---|---|---|---|---|---|---|---|
| WR (dy −0.059) | 0.2907 mm³ | 0.0000 | 17.875 | 0.0127 / 0.0096 / 0.0101 / 0.0123 | 0.300 | 0.100 | 0.120 | 0.100 | 0.0612 → 0.0617 |
| BR | 0.2895 mm³ | +0.0004 | 10.320 | 0.2291 / 0.2355 / 0.4645 / **0.000** | 0.295 | 0.100 | 0.120 | 0.113 | 0.2018 → 0.1212 |

- Vertical air is measured from every leg top at or below land − 0.005.
- **Why v is needed:** with c only (v 0), the vertical air is 0.047 W / 0.020 B. That is less than half a 0.12 layer
  step, so it is rejected.
- `spot_seat_w4.py` (3847f98a) gives seat 0.000 at c 0.05 / 0.10 / 0.15 with air 0.020 / 0.070 / 0.120.

### A20.3 SEAT datum on B and W (F6 text, no threshold change)
- The acceptance is A6 "seated contact on N and B". F6 says "the designed opposing contact exists on N and B … and
  there is no rock (F3)". The four-side quadrant test is the reader's stand-in for this, and on B the frozen host
  cannot meet it:
  - the B land exists only inboard (A20.1);
  - Y+ reads 0.000 after the fix;
  - P1F is frozen, and F6 forbids cutting a host;
  - a leg riser on the 18–21° belly slope (0.33–0.39 per mm, map above) prints with 0.12-layer cusps of up to 0.06, beyond the ±0.025 band. It would
    then set the seat height instead of the land.
- **B (binding):**
  - |z_c − land| ≤ 0.025;
  - seated overlap 0;
  - patch > 1e-3 mm² on X− **and** X+ (the opposing pair, fore and aft of the tenon) **and** on the inboard Y side
    (BR Y−, BL Y+);
  - the outboard Y side is reported.
- **N:** the four-side test is unchanged.
- **W:** SEAT is reported, not binding. F6 binds seated contact on N and B only, and F3 has W floating with its
  airframe reaction = 0. W's height binds through G-SEAT-HEIGHT (A20.4).
- **Rock stays with F3 G-STANCE, unchanged.** Glue sets squareness: "square by eye" in the README.

### A20.4 Gates (all thresholds unchanged unless new)
- **G-SEAT-RELIEF (CAD, new; each of WR, WL, BR, BL against its own host):**
  1. Removal only. vol(new − v01) ≤ 0.001 mm³ outside the W tenon, and every removal lies inside the box
     (|dX|, |dY| ≤ 2.25, z land − 1.00 … land).
  2. Removal per leg is 0.20–0.60 mm³ (lead: 0.29).
  3. The W tenon equals the v01 tenon translated (0, ∓0.059, 0), with symmetric difference ≤ 0.001 mm³. The B tenon is
     unchanged, also ≤ 0.001 mm³.
  4. At the table pose, the CAD overlap of leg and host over the ±8 crop is ≤ 1e-6 mm³, and the vertical air from any
     leg top at or below land − 0.005 is ≥ 0.090.
  5. The F12 sliver (0.225 opening in the box) grows by ≤ +0.005 mm³ per leg.
- **G-SEAT-HEIGHT (new; CAD and deposited, all 5 units):** |seat shift vs the CAD table pose| ≤ 0.025. This is the
  reader's existing `seat_shift` with a new predicate.
- **G-SOCKET-\*** (`seat_mains.py` 51a7c7ab, deposited on lay_v02 plus its CAD lines):
  - INSERT, FIT, LEAD and KEY bind on all 5 units;
  - SEAT binds per A20.3.
- **G-TRANSFER-A20:**
  1. Every run_v02 STL except the 8 main-leg white STLs (4 print, 4 body) is SHA-identical to run_v01. For those 8,
     the (i) and (iii) rules of G-SEAT-RELIEF hold.
  2. The F4 angles match v01 within ±0.004°.
  3. Δmass ≤ 0.01 g.

  **Why this is enough:** the stand chain (S-STAND, G-LIFT CAD and dep, world, tail-strike) and the assembly gates
  (G-TRACK, G-STANCE) carry over, because the removal lies inside socket zones that are ≥ 4.41 from any stand part,
  and the tyres, pins, bores and stops are untouched. The fix also makes the CAD table pose, which those gates
  assume, the pose the print actually reaches.
- **G-G1-LOCAL** against lay_v01, outside the 4 boxes and the W tenons (dilated 0.50), H ≤ 0.002.
  - PASS: the deposited G1 set carries over.
  - FAIL: rerun the A19.3 full deposited G1 set, reader unchanged. A20-IDENT is A19-IDENT re-based on lay_v01, with
    those zones declared.
- **F13 on G1:** changes = 55; grams ≤ 29.29; time ≤ 2:33:01 + 0:00:30.
- **Kit:** re-pack to `kit/a20`; BYTE-ID on P1A, P2, P3, P1F, STAND and PB-N15 against a19; K-\*; G-KIT-SHA.
- **Renders:** no re-render. The removal lies within 0.12 horizontally and 0.10 vertically of the host skin at the
  CAD pose, under the wing and belly. The W tenon is inside its socket.

### A20.5 Negative controls (each must FAIL)
- **C-SEAT-V01:** the run_v01 legs fail G-SEAT-HEIGHT (CAD −0.4922 / −0.3447; deposited −0.346 / −0.368).
- **C-LIP** (a planted real contact): on the new WR and BR legs, add a 0.30 × 0.30 block at the minimum-air point of
  G-SEAT-RELIEF (4), with its top 0.05 into the host underside. G-SEAT-HEIGHT must fail (expected about −0.05).
- **C-TENON-N12:** the WR leg with the relief and dy 0 fails FIT (lead: 0.159 / 0.041).
- **C-SEAT-XP-OFF:** the new BR leg with its tread lowered 0.10 on x > xc fails SEAT (X+ = 0) under the A20.3 datum.
- **The existing four:** the 0.10 spacer on X− (SEAT), roof −0.40 (LEAD), the leg +0.12 in Y (INSERT, FIT) and KEY on
  the correct tenon. These now discriminate, because the positives pass.
- **C-TRANSFER-BUMP-A20:** a 0.12 cube on the WR leg outside the box fails G-TRANSFER-A20 (1).
- **C-G1-LOCAL:** as in A19.3.

### A20.6 Fallbacks and stop rule 16
1. Build once with the A20.2 values.
2. **If** G-SEAT-HEIGHT or INSERT (air < 0.020, or intrusion > 0) fails on any deposited main with the first contact
   outside the land ring, **then** rebuild once, on all 4 mains and in the same boxes, with **v 0.15, c 0.18**
   (removal about 0.45–0.60 mm³ per leg).
3. **If** the W tenon shift fails KEY (< 0.30) or a G1 gate at the tenon, **then** set dy to 0 on W, keep the relief,
   and disclose W FIT (0.163 / 0.045 deposited, positive clearance).
4. **If** B SEAT fails A20.3 on a side patch while the plane is on the land and G-SEAT-HEIGHT passes, **then** disclose
   it with the patch map. F3 rests on the height.
5. **Stop rule 16:** after step 2, there is no further build, amendment or DISPUTE on A6. Ship whichever of lay_v02
   and lay_v01 has the smaller deposited max |seat shift|, with the A6 DISCLOSED-FAIL text. That text gives:
   - the seat shift per hand;
   - the F3 pitch estimate (0.129° at 0.36);
   - the stand effect: the legs 0.35–0.49 longer, the nearest stand-to-gear gap ≥ 3.92 (4.41 − 0.49), and
     G-DAYLIGHT ≈ +1.67 estimated (+2.038 − 0.37), still ≥ 1.20.

### A20.7 Cost, visible effect, order
- **Cost:** G1 2:33:01 / 29.28 g / 55 changes, less about 0.0014 g (1.16 mm³). The F13 core stays
  53:25:09 / 677.85 g / 667 within ±0:00:30 / ±0.01 g. No cap changes.
- **Visible effect:** every main leg now seats at its land. The shoulder gap drops from the 0.35–0.49 stop to 0.
- **Lost:** a ≤ 0.12 / 0.10 shadow along the inboard shoulder edge, under the skin, and 0.059 of hidden tenon travel.
  The pre-existing B outboard half-ring (belly 0.09–0.49 above the tread) and the W line seat (W floats) are disclosed
  in REVIEW and REPORT, not changed.
- **Order:**
  1. Code and build run_v02.
  2. G-SEAT-RELIEF, G-TRANSFER-A20 and their controls (CAD).
  3. Slice lay_v02.
  4. G-G1-LOCAL, then the full deposited set if it fails.
  5. `seat_mains` deposited, about 2.5 min, with the A20.5 controls.
  6. F13, re-pack kit/a20, BYTE-ID/K/G-KIT-SHA.
  7. Fill the REPORT A6 row and the REVIEW/README disclosures.
  8. Validation delta: the lead reads A6, G-SEAT-RELIEF and G-TRANSFER-A20 from the logs; in parallel, one light,
     scoped challenger read of the A6 log and the A20.5 controls. No defender or shape-critic read: nothing visible
     changes.

### A20.8 Disposition of the A20 build, reader changes, challenger C08–C14 (lead, 1 Jan 2027, ~21:05 EET)

**Outcome.** Ship **lay_v02b / run_v02b** (the A20.6(2) step-2 build, v 0.15 / c 0.18, W dy −0.059) with **A6
DISCLOSED-FAIL** on two measured items (A20.8.2). No third build: stop rule 16 stands. The four readers C11–C14 are
fixed and run with the G1 set. Those are gate fixes only; the geometry does not change.

**Evidence read.**
- `gear/run8/` logs: `a20-cad.log`, `v02b/cad_r2/a20-cad.log`, `v02b/a20-dep.log`, `seat_b/{a,b}/seat-mains.{log,json}`
  on G1 `8cd07839ce2c`.
- PROGRESS 20:18–20:44.
- Challenger `reviews/N15-V-challenger.md` §"A20 G1 / A6 re-check" (C08–C14).
- My spot checks in `rulings/a20/`:
  - `spot_a208_debris.py` (71c3fcc1d7df);
  - `spot_a208_rock.py` (03a924cf75d8), log `spot_a208_rock.log`;
  - `spot_a208_recipe.py` (3fb6a42e6a2b).

#### A20.8.1 Builder's G-SEAT-RELIEF(1) reader change: ACCEPTED, with two additions
- **The triggering FAIL was boolean debris, not a cut.**
  - The old reader's raw boolean bbox for WR v02b reached Z 15.975, below the 16.875 box floor.
  - I compared the v01 and v02b legs below the floor independently (trimesh sections every 0.01 and 0.0025, no
    boolean). The section symmetric difference is ≤ 2.41e-6 mm²; integrated it is **1.2e-6 mm³**, at most
    **3.8e-6 mm** wide. That is one quarter of the float32 spacing at X 168 (1.53e-5).
  - Below the floor, 3 strut-face triangles became 2 coplanar ones (0.1170 mm² in both meshes), plus one degenerate
    triangle of 1.9e-9 mm².
  - B legs: below the floor the triangles and sections are identical (0 / 0).
  - Both meshes are watertight and single-body.
  - This is a retriangulation, not a removal.
- **The new clause is stricter on real material, not weaker.**
  - It requires removed volume outside the box ≤ **1e-6 mm³** (was ≤ 0.001).
  - It takes the bbox from sections with area > 1e-6 mm² instead of from raw components.
  - C10 agrees: a 0.001 mm³ deletion fails, and a 6.4e-7 mm³ sliver (0.04 × 0.04 × 0.0004) passes. That sliver is
    below print scale, so passing it is correct.
  - Not a weakened gate.
- **Addition 1 (C10): print only the effective limit.** The log must show "outside ≤ 1e-6 mm³", with the redundant
  "≤ 0.001" text removed.
  - New control **C-RELIEF-OUT-S**: remove a 0.03 cube (2.7e-5 mm³) whose top is 0.10 below the WR box floor, at the
    box centre. (1) must FAIL. This shows the cap acts below the old 0.001.
- **Addition 2 (C10): recipe identity, new clause G-SEAT-RELIEF (6).**
  - Confinement does not prove the recipe: C10's unrelated 0.36 × 0.36 × 0.40 in-box cut (0.05184 mm³) passes (1)–(3).
  - Clause (6): recompute the shipped leg as `seat_relief(v01 leg, logged v, c, dy)` and compare it with the shipped
    body white. Symmetric difference must be ≤ 0.001 mm³ on all four mains.
  - My independent implementation of the A20.2 text (not `upright_a380.py`) reproduces the shipped v02b legs
    exactly:
    - WR: removal 0.5346 / 0.5346, symmetric difference **0.000000 mm³**;
    - BR: removal 0.5529 / 0.5529, symmetric difference **0.000000 mm³** (`spot_a208_recipe.py`).
  - Control **C-RELIEF-RECIPE**: C10's 0.05184 mm³ in-box cut on the WR body white. (6) must FAIL.

#### A20.8.2 The two A6 disclosures (measured), and F3 / G-TRANSFER
1. **W G-SEAT-HEIGHT[dep] FAIL: +0.0347 WR / +0.0348 WL (limit ±0.025). Cause: the layer grid.**
   - The deposited tread's top course is 17.8405 against the land at 17.875 (C08, Z 19.64 print course). The leg
     rises 0.035 until the land ring touches.
   - The next opposing surface is +0.1117 away (C08), so the contact is on the land, not on the slope.
   - The same +0.0345 / +0.0348 reads on v02 (c 0.12), so the value does not depend on the relief size.
   - **Effect:** the W leg sits 0.035 deeper. W floats (F3), so the W pin moves 0.035 in its bore. From G-STANCE-CAD
     W pin gaps of 0.380 (REPORT A3, run_c994), the gaps become 0.345 / 0.415, against ≥ 0.050 required. The W float
     and the stance hold.
   - Nothing visible: the shoulder gap drops from 0.35–0.49 (v01) to 0.
   - Future fix, not taken: raise the W tread by 0.035, or phase it to the G1 layer grid.
2. **B G-SOCKET-SEAT-A20 FAIL: fore (X−) patch 0.**
   - Deposited patch: BR X+ 0.1057 / Y− 0.1057 mm²; BL X+ 0.1079 / Y+ 0.1079 mm². C08 reproduces this, and it
     survives a +0.00025 pose change.
   - CAD v02b has X− 0.055 mm², which is lost when the tread is deposited.
   - The height passes: −0.0201 / −0.0202. INSERT passes: air 0.103.
   - **Rock, measured (`spot_a208_rock.py`):** I rotated the seated deposited leg about the patch edge and checked
     overlap with the P1F host, socket walls included.
     - The first leg/host overlap is at **1.44°** both for fore-rising (pitch lean) and outboard-rising (roll lean),
       on both hands.
     - The contact is the tenon top in its socket (z 14.44–14.50). This matches the fit bound:
       atan(0.104 / 4.2) = 1.42°.
     - The outboard direction already had this 1.44° freedom under the A20.3 datum (Y-outboard 0 in CAD). The X−
       loss adds the same bound in pitch, nothing larger.
   - **Worst-case effect on F3, settled.** The B eye rests on its pin (F3), so the bogie swing keeps its tyres on the
     table.
     - At 1.44° the pin moves ≤ 0.955 · sin 1.44° + 12.12 · (1 − cos 1.44°) = **0.028**. Inputs: pivot at
       (185.21, 10.32), G-FOREAFT B 184.255, tyre bottom at −1.80.
     - Both B legs leaning: pitch ≤ atan((0.0201 + 0.028) / 160.0) = **0.017°** (≤ 0.05° PASS).
     - One B leg leaning: roll ≤ atan(0.028 / 26.32) = **0.061°**, against the F3 design limit of 0.01°. That is a
       0.42 mm wingtip height difference across the 398.75 mm span (398.75 · tan 0.061°), which is not visible.
     - Bogie moves fore-aft ≤ 12.12 · sin 1.44° = **0.30**.
     - The glued pose, not the seat, sets this: the README already says "square by eye".
   - **Deposited height alone (no lean):**
     - pitch atan((0.0201 − 0.0005) / 160.0) = **0.0070°**;
     - roll atan(|0.0201 − 0.0202| / 26.32) = **0.0001°**;
     - both within F3. The BR/BL mismatch is 0.0001, against the 0.0046 compensation trigger.
3. **G-TRANSFER-A20 still holds.**
   - cad_r2 on v02b: (1) 30/30 SHA-identical; (2) F4 angles equal to v01 (W 18.402 / −4.004 / 17.246; B unchanged);
     (3) Δmass −0.0027 g.
   - The stand chain and G-TRACK / G-STANCE carry over. Worst deposited effects against the stand margins:
     - gear-to-stand gap 4.41 − 0.30 (lean) − 0.035 ≥ **4.07**;
     - G-DAYLIGHT 2.038 − 0.020 − 0.028 ≥ **1.99** (≥ 1.20).
   - The C14 pair guard (A20.8.3) must PASS before the carry-over is final. The challenger measured 0 symmetric
     difference on 4/4 pairs.
4. **The choice under stop rule 16 is confirmed: lay_v02b.** Max |shift| is 0.0348 on v02b, the same on v02, and 0.3680
   on v01. Of the tied pair, v02 fails INSERT with air 0.0066 / 0.0057, off the land ring at BR dX −1.03 / dY −1.57
   (`diag/insert_air.log`). v02b passes INSERT at 0.103.
   - A leg that may scrape or jam 0.27 before its seat is worse than a seat that must be held square while the glue
     sets. So v02b, not v02.
5. **Corrections to A20 text (append-only, superseding).**
   - A20.7 "every main leg now seats at its land" is replaced by the measured shifts: W +0.035, B −0.020, N −0.0005.
   - B contacts at the aft-inboard corner only.
   - The A20.1 / A20.6(5) v01 numbers (pitch 0.129°, stand gap 3.92, G-DAYLIGHT +1.67) describe the v01 case not
     shipped. They are **not** copied into the docs (the challenger's A20 cost and release note).

#### A20.8.3 Challenger C08–C14: rulings
- **C08 (independent replay): ADOPTED as the A6 evidence of record**, together with seat_mains.
- **C09: ADOPTED as a standing rule.** Any future change to `seat_mains.py` needs a raw old/new corpus: all 5 units,
  one tied-minimum plane, one touching polygon, and one KEY point on the boundary. None is needed now: the reader does
  not change.
- **C10: ADOPTED** as A20.8.1 (effective-limit print, C-RELIEF-OUT-S, clause (6) with C-RELIEF-RECIPE).
- **C11: ADOPTED.** G-SEAT-HEIGHT bisects a non-monotone overlap. The fix goes in `a20_seat.py`; `seat_mains.py` stays
  at 51a7c7ab.
  - New clause G-SEAT-HEIGHT (b): scan the leg pose from −0.60 to +0.60 in **0.002** steps and take the first step with
    overlap > 1e-7 mm³. Bisect only inside that bracket, 20 iterations.
  - PASS needs both |swept| ≤ 0.025 and |swept − reader| ≤ 0.001, on all 5 units, CAD and deposited. W deposited is
    expected to read swept ≈ +0.035: that is the disclosed FAIL of A20.8.2(1), and it is not a new blocker. The
    blocker would be |swept − reader| > 0.001.
  - Control **C-LIP-TRANSIENT**: the challenger's plant, a lug crossing a host lip over shifts (−0.500, −0.460) with
    0.0018 mm³ overlap at −0.480, zero at −0.300 and a late land at +0.050 (0.05 mm³), run through the production
    `first_contact`/height predicate. It must FAIL: swept ≈ −0.50. The old reader passes it at
    0.0000.
- **C12: ADOPTED.** G-SOCKET-SEAT-A20 now reads actual contact, not the z_c ± 0.012 projection.
  - Method: cast vertical rays on a 0.02 grid in the 4.5 × 4.5 box (tenon buffer 0.05 excluded). A cell is in contact
    when its host underside minus the seated leg top is within **0 … 0.005**.
  - Per-quadrant area = cells × 0.0004 mm²; binding > 1e-3 mm² (≥ 3 cells) as in A20.3. Report W and N with the same
    reader (N binding four sides as before).
  - Controls, each at the same plane and seat shift:
    - **C-PAD-AIR**: the challenger's toy, a fore pad with 0.018 vertical air. It must FAIL (X− 0).
    - **C-PAD-DEL-FORE**: delete the fore pad only. It must FAIL.
    - **C-PAD-DEL-AFT**: delete the aft pad only. It must FAIL.
  - The B disclosure numbers and the builder's `patch_map.py` figure come from this reader.
- **C13: ADOPTED.** `a20_seat.py dep` computes all 5 rows from the G1 bytes, or refuses.
  - The seat JSON must carry, and match:
    - the SHA-256 of the G1 `plate_1.gcode` member that the reader parsed (computed at read time, not copied);
    - the SHA-256 of `layout.json`, `build.json` and the host 3MF (N12 P2 and N15 P1F);
    - the reader sha 51a7c7ab;
    - the v / c / dy recipe.
  - All 5 units must be present, and the recomputed seat shift must equal the JSON within 1e-4 on every unit (not INFO
    on two). A mismatch means REFUSE before any gate line.
  - Controls:
    - **C-STALE-JSON**: W shifts set to 0 and B X− to 0.002 in a copy. Must REFUSE/FAIL.
    - **C-JSON-ROW**: BL row dropped. Must FAIL.
    - **C-JSON-G1**: the lay_v02 JSON against the lay_v02b G1. Must FAIL.
- **C14: ADOPTED.** G-TRANSFER-A20 clause (1a) is a per-pair guard.
  - Each `print/XX__white.stl`, mapped to the body frame by the layout transform, must match
    `body/XX-leg__white.stl` with symmetric difference ≤ 0.001 mm³, on all 4 mains.
  - (2) is bound to its inputs: `gates_cad.json` carries the SHA-256 of every STL it read. A mismatch with the run
    files means FAIL.
  - Controls:
    - **C-PRINT-ONLY-CUT**: the 0.05184 mm³ cut in `print/WR__white.stl` only. Must FAIL (1a).
    - **C-STALE-ANGLE**: the v02b angle JSON with the v01 STL digests. Must FAIL (2).
  - If (1a) FAILs on the real pairs, that is a pack defect, not A6. Re-export print from body with no geometry
    change, then re-slice G1 once. This is not a build under stop rule 16.
- **If a fixed reader FAILs on v02b (C11 / C12 / C13):** report it with numbers and add it to the A6 DISCLOSED-FAIL
  text. No build (stop rule 16). A C13 refusal is cured by re-running seat_mains on the bytes, about 2.5 min.

#### A20.8.4 What remains before my final accept (each item PASS, or PENDING with a log)
1. **Full deposited G1 set on lay_v02b** (running, ETA 22:05–23:00):
   - paths_gear: 108 PASS; the same 4 G-IDENT FAIL as lay_c / lay_v01, with the same classes;
   - land-v-dep, stop-air-p, catch, taxi, a9_cad, f12, plants / reslice / wstrut controls;
   - g_source --stage publish-a20;
   - A20-IDENT rebased on lay_v01 with the 4 boxes and W tenons declared.

   Any new FAIL class is a blocker to me.
2. **The C10–C14 fixed readers and their 11 controls** on v02b:
   - C-RELIEF-OUT-S, C-RELIEF-RECIPE, C-LIP-TRANSIENT, C-PAD-AIR, C-PAD-DEL-FORE, C-PAD-DEL-AFT, C-STALE-JSON,
     C-JSON-ROW, C-JSON-G1, C-PRINT-ONLY-CUT, C-STALE-ANGLE;
   - all NEGATIVE CONTROL OK, with the positives as in A20.8.2.
3. **B patch map** (`diag/patch_map.py` on the C12 reader): figure plus per-quadrant numbers, for the disclosure.
4. **F13, measured on lay_v02b:** G1 ≤ 2:33:31 / ≤ 29.29 g / 55. The challenger reads 2:33:06 / 29.28 / 55.
   - Re-pack `kit/a20` with BYTE-ID on P1A, P2, P3, P1F, STAND and PB-N15 against a19, plus K-\* and G-KIT-SHA.
   - Core is measured at the pack; projected 53:25:14 / 677.85 / 667.
5. **Blend run3** (`q/blend3.sh`):
   - the saved WR / BR leg whites must equal run_v02b's SHA-256 (positive);
   - C-SET-V01LEG must FAIL;
   - no re-render: the relief is hidden under the skin at ≤ 0.18 / 0.15, and the A19 renders stand.
6. **Docs:**
   - REPORT A6 row = DISCLOSED-FAIL with the numbers of A20.8.2 (1)(2): shifts per hand, the B patch map, the 1.44°
     tenon lean bound and its F3 effects;
   - REVIEW and README carry the same text, plus A20.8.2(5);
   - one README assembly line: "B main legs touch their seat only at the aft-inboard corner: press home and hold the
     leg square, fore-aft and sideways, until the CA grabs (the tenon allows up to 1.4° of lean)."
7. **Validation delta, light and in parallel:**
   - I read items 1–6 from the logs;
   - the challenger re-runs its C11–C14 plants against the fixed readers;
   - no defender or shape-critic read: nothing visible changes.

   Then FINAL: ACCEPT WITH the A6 disclosure, or a blocker from item 1 or 2.

### A20.9 F12 on lay_v02b, A20-IDENT, final accept (lead, 1 Jan 2027, ~21:55 EET)

**Outcome.** Keep **lay_v02b**. F12 on lay_v02b is **DISCLOSED-FAIL**. The gate, the reader f12_a9.py e7bd0389 and the
closed air list a9-air.json 177a7780 (164 items) are unchanged, and no entries are added. Reverting to lay_v01 is
**REJECTED**. Stop rule 16 stands: no build.

**Evidence.**
- Builder: `gear/run8/a208/F12-A20-NOTE.md`; `gear/run8/lay_v02b/f12-A20.log` (10/10 F12 controls OK);
  `gear/run8/a208/f12-v02.log`.
- Lead: `rulings/a20/spot_a209_f12.py` (sha 949cda9ee187), log `spot_a209_f12.log`. For each right-hand item I took
  the STL section of the print-frame white leg at the F12 course (v02b and v01) and the G1 G-code of lay_v02b on the
  layer whose top is course + 0.06. The left-hand items are mirrors, at the same areas.

#### A20.9.1 What the 10 items are (measured)
| Item | Course (layer top) | Piece area | Max width | To the leg's outer wall | G1 roads in box + 0.30 | Bead cover of the piece |
|---|---|---|---|---|---|---|
| WR thin | 19.46 (19.52) | 0.0635 | 0.112 | 0 (on the wall line 0.60 below) | 2 Outer wall, 0.42 | **0.00** |
| WR groove | 19.46 (19.52) | 0.0277 | 0.131 | 0.068 inside it | 2 Outer wall, 0.42 | **0.00** |
| BR thin | 12.26 (12.32) | 0.0447 | 0.103 | 0 | 0 | **0.00** |
| BR thin | 12.38 (12.44) | 0.0771 | 0.105 | 0 | 2 Outer wall, 0.42 | **0.00** |
| BR groove | 12.14 (12.20) | 0.0299 | 0.136 | 0.034 inside it | 2 Outer wall, 0.42 | **0.00** |

- **What they are.** Each is a 0.10–0.14-wide residue of the relief cut where it meets the leg's outer wall:
  - W at body Z 17.66, 0.215 below the 17.875 land, on the penultimate course;
  - B at body Z 10.04–10.28, 0.04–0.28 below the 10.32 land.
  - The relief removed the material beside them: box material at B fell from 0.30 / 0.44 (v01) to 0.04 / 0.14.
    The W fin box holds 0.0623 in both v01 and v02b; only its neighbour was cut.
- **Print effect: none deposited.**
  - The slicer lays **no bead** on any of the pieces. The outer-wall road runs inboard of the fins and bridges the
    notches. No whisker or loose strand can form and fall into a socket.
  - The A6 deposited reads are computed from these same G1 roads: INSERT 0.103, W +0.0347 / +0.0348, B −0.0201 / −0.0202,
    B contact 0.1012 / 0.0956 aft-inboard, fore gap 0.0588. So they already include the effect.
  - The items sit fore and fore-outboard; the B patch is aft-inboard. The numbers are unchanged.
- **Visibility: none at display distance.**
  - The deposited outer face is at most 0.112 in from the CAD face, along ≤ 0.62 mm, for 1–2 courses (0.12–0.24 tall).
  - It lies directly under the wing or belly skin, inside the 0.10 / 0.15 relief shadow line.
  - At 1:200 that is ≤ 22 mm full scale, in a joint shadow, on a leg top hidden by the nacelles and gear bay.
  - lay_v01 instead showed a 0.35–0.49 open gap along the whole shoulder. No render changes.
- **Owner rule "features ≥ 0.45".** F12 exists so that no intended detail is too small to print. These are not
  intended details: they are cut residue that the slicer drops. The disclosure is honest, and the gate stays as
  written.

#### A20.9.2 Decision
- **lay_v02b ships.** F12 on lay_v02b = DISCLOSED-FAIL, with the numbers of A20.9.1.
- **lay_v01 is rejected.** Its A6 numbers are worse on likeness and fit:
  - seat shift 0.368;
  - INSERT air 0.002;
  - a visible 0.35–0.49 shoulder gap;
  - table pitch 0.129°.

  Ten unprinted residues hidden under the skin are the smaller harm.
- **Next-candidate fix (not now):** `seat_relief` adds, per course inside its box, the residue
  `C − opening(C, 0.225)` and the grooves `closing(C, 0.15) − C` to the removal. It then runs the F12 reader on the CAD
  legs before slicing. This is a lesson for LESSONS: a removal that meets an outer wall leaves fins under 0.45 unless
  the F12 reader runs on the CAD.

#### A20.9.3 A20-IDENT and two builder deviations
- **A20-IDENT.** The builder's deposited site diff (`a20_gident_diff.py` 2bcf6c9762f4, `gear/run8/g-ident-diff-a20.log`)
  reads FAIL-AS-WRITTEN. Its per-unit G-IDENT verdicts are identical to lay_v01 (WR, WL, BR, BL FAIL; N PASS).
  - 12 differing sites are in the zones (0 of them in the A20 zones), and 7 are outside.
  - I read the 7 outside sites. Each is worst-site list noise from the re-slice:
    - BL clause 7: v −12.337 against −12.338;
    - BR clause 6 and WL clause 6: mirror-twin swap, u ±0.394;
    - BR clause 0: a new third-worst site, 0.018 → 0.022 against ≤ 0.050. Every clause value stays within its
      threshold, and no verdict changes.
  - The ruled A20-IDENT (A20.6 text: A19-IDENT, an STL identity, re-based on lay_v01) **PASSES** through three gates:
    - G-TRANSFER-A20 (1): 30/30 SHA-identical;
    - (1a): 4/4 print/body pairs at 0.0000;
    - G-SEAT-RELIEF (6): recipe identity.

    The site diff stays tagged FAIL-AS-WRITTEN (A20.9) and is not binding.
- **G-TRANSFER-A20 (2) bind (reader e43ca155 + C-BIND-OMIT): ACCEPTED.** It binds the STL digests that gates_cad
  actually reads (the 4 print whites). (1a) ties those to the body whites, and C-BIND-OMIT proves an omission fails.
  This is what A20.8.3 C14 meant.
- **gate_n15_blend.py format-precedence fix:** message text only, with no check changed. Accepted.

#### A20.9.4 Final: what remains (docs and staging only; no lead re-read needed)
1. REPORT, REVIEW and README replace "F12 … held for the lead" with the A20.9 disclosure:
   - 10 items of 0.028–0.072 mm² (reader areas; my sections read up to 0.077) and 0.10–0.14 wide;
   - 0.04–0.28 below the lands, under the skin;
   - no bead deposited;
   - no effect on A6 or appearance.

   Also add the A20-IDENT line of A20.9.3.
2. gates.log: re-collate with F12-THIN, F12-ENGRAVE and F12 tagged `[FAIL AS WRITTEN (A20.9, disclosed)]`, and the
   A20-IDENT site diff tagged the same. Binding FAIL must read **0**. The gate lines stay at 669 (plus the new tags
   only), controls 389 OK. The 3 not OK must stay the A18.3 disclosed C-D5 rows.
3. `stage --final` must show:
   - G-KIT-SHA **33d74b7b478b3ac6…** unchanged (the staged `AirbusA380.gcode.3mf` reads 33d74b7b, verified);
   - G-BLEND-STAGE **6fa05f27…** (verified);
   - G-MANIFEST and G-LINKS PASS;
   - their stale and tamper controls OK.

**VERDICT: ACCEPT** (with the disclosures of A18.3, A19.7, A20.8.2 and A20.9). It takes effect when items 1–3 read as
stated, which the conductor verifies. Any change to the kit or blend SHA voids it and returns the item to me.
