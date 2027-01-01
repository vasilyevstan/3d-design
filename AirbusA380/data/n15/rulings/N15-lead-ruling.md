# N15 — lead RULING (PROCESS step 3, binding)

Started 2026-12-31 01:59 EET; R1–R4 written 02:10, R5–R14 02:22; **complete**. Inputs: lead L1–L12, challenger C1–C10,
defender D01–D10, shape critic S01–S10, brief Q1–Q10, my closing measurements in `reviews/lead-work/`.
Base `main` f5f7142, N12 kit `e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0` (named alternative,
commit 880e5d8). **Build output folder: `n15/build/`** (fresh; nothing written into the repo until publish).
New code lives in `AirbusA380/scripts/n15/`; nothing in `Boeing747/` or in older `AirbusA380/scripts/n1x/` is edited.

## Disputes settled (whose number wins, and why)

| # | Dispute | Ruling | Evidence |
|---|---|---|---|
| 1 | Leg length: lead loaded / defender extended 3.72 / C2 +3.05–3.10 / S02 +1.80 | **S02 wins: one common fixed axle drop of +1.80 mm on N, W and B**, chrome bought by the trimmer captive eye, not by more drop. My "loaded" (L5) is withdrawn. See R2. | Owner on N12 stand: "the gear is still not in correct position" (brief l.14) is the latest owner statement on the gear; loaded repeats it (S02: B owner-cam gap −0.35, chrome 0.20). +3.10 breaks the stand (42.97 − 3.10·cos 9.86° − 0.40 hang = 39.52 < 40.5) and lifts the table nacelle to 8.11 > 7.00 tyre top. +1.80 gives 40.80 ≥ 40.5 with STAND byte-identical and nacelle 6.81 < 7.00. |
| 2 | Spar mouths: my gable/webs vs C7 enforcer → pad → P2 relief | **My gable is withdrawn on my own measurement**; order is C7/D07: bounded enforcer (one trial) → modelled pad → my webs → P2 relief. (d) dry-fit note alone rejected. See R8. | Ray scan of `stl/Fuselage-fore-1.stl` (plate frame, `lead-work/` this session): outer skin above the slot roof (12.344; 12.127 at u 169) at v 17.5 is 14.221 / 14.685 / 15.013 (u 162 / 165.5 / 169), at v 18.0 12.784 / 13.333 / 13.688. The 45° gable ridge (plate Z 15.26 over u 164–167) lies 0.58 (v 17.5) and 1.93 (v 18.0) **above** the outer skin at u 165.5: it would cut through the fairing. |
| 3 | 9 first-layer belly flags (Z 0.32 ×4, 0.44 ×5) | **Separate gate G-NEARBED with a reasoned tolerance**; the sag screen's bed-as-backing datum is corrected to course 1 only. See R9. | C7 l.84: 13 flags/3 courses when only the bed course is exempt. The brief's screen counted the bed as backing for courses 2–3 (its blind spot). |
| 4 | Editable-project gate | **C8 wins**: modelled Studio load-resolution replay is the gate; one GUI witness on an isolated Studio only; never the owner's window. CLI re-slice is INFO, not the negative control. See R10. | C8: bare CLI keeps arachne/3/45/10 on the *old* file, so it cannot fail; the loader replay gives classic/2/30/0 for 7/7. |
| 5 | C9: W lower fairing, docs, drift, stock | All four adopted with numbers in R11. | C9 sections measured: W slab 3.620 × 2.525 at body Z 7.75; manifest exit 1 (397 OK / 3 bad); 10/56 dead REVIEW links. |
| 6 | Body bore-gap stance (my L6) and W cheek cut (my L2) | **Both kept, re-dimensioned to the C1 joint**: B leg length compensated by the measured deposited bore-top gap; W floats; cheeks 0.78 thick with inner face at |v| 1.04. See R1 and R3. | 0.20/159.405 rad = 0.072° > 0.05° uncompensated; W tyre inner face |v| 2.05 leaves 0.23 air (≥ 0.20). |
| — | Gear layer height: my 0.16 (C32 recipe) vs C1/S01 0.12 HQ | **0.12 HQ wins**; 0.16 C32 recipe is fallback 2 in R1. | Kit and editable recipe are 0.12 HQ everywhere (one recipe in R10); C1/S01 sized the A380 joint at 0.12 (strap 6 × 0.12 = 0.72, σ 9.77 MPa at b 1.28, 10.78 at b 1.16, M 1.08 N·mm). |
| — | Pin/bore: defender Ø2.16 (747) vs C1 Ø2.24 W / Ø2.28 B | **C1 wins** as the start; Ø2.16 is not transferred because the 747 margin was 0.002902 mm at a 0.16 phase (747 README l.141). | Gate is the deposited gap, not the CAD number. |

## R1. Five one-piece upright units; captive main joint numbers (Q1; L1, C1, D01, S01)

**Change.** Replace the 19-piece N12 gear (G1W + G1A plates, glued forks, pins, caps) by **5 units**: four captive main
units WR/WL/BR/BL (leg with a closed eye + truck with an integral pin, separated by modelled stock) and one fixed nose (R5).
New script `AirbusA380/scripts/n15/upright_a380.py`, functions `main_unit(hand)`, `eye()`, `truck()`, `stock()`, `nose_unit()`,
porting `Boeing747/scripts/upright.py::captive`/`standup` and `c32gear.py::pedestal` patterns; the upper leg, conformal
shoulder, tenon and key come unchanged from `AirbusA380/scripts/n14/gear/n10_g1_geom.py::upper_leg` (R6).

| Number (print frame: tyres on bed, truck level, u fore-aft from pin, v transverse) | W (WR, WL) | B (BR, BL) |
|---|---|---|
| Pin (integral to truck, spans both cheeks) | Ø1.48, ends at |v| 1.55 (3.10 total, 0.51 embed each end) | same |
| Bore in the leg eye | **Ø2.24** (CAD radial 0.38) | **Ø2.28** (CAD radial 0.40) |
| Eye breadth / outer diameter | 1.28 (|v| ≤ 0.64) / ≥ 3.48 (wall ≥ 0.62 CAD) | 1.28 / ≥ 3.52 |
| Pin centre height | Z 3.50 ± 0.05 (axle height) | Z 3.50 ± 0.05 |
| Bottom strap under the bore | 0.72 = 6 × 0.12 courses, deposited breadth ≥ 1.16 | same |
| Stock (bed-origin, below the strap) | top separation 0.24 (2 courses), withdrawal clearance ≥ 0.17 deposited, pull path per `c32gear.py::pedestal` | same |
| Cheek inner face / outer face | |v| 1.04 (axial gap 0.40) / |v| 1.82 (0.78 thick) | 1.04 / 1.82 |
| Air cheek → tyre inner face | 2.05 − 1.82 = **0.23** (≥ 0.20) | 2.50 − 1.82 = 0.68 |
| Central slot kept open | |v| ≤ 0.95 for |u| ≤ 2.40: **no through-axle there**; the W rear and B middle tyres hang on stub axles from the cheeks (S01: a full Ø1.20 axle at u +2.15 / −2.10 hits the eye by 0.17–0.22) | same |
| Pivot offset | 2.10 aft of the bogie centre (N12, gravity bias) | same |

**Gates (all on the deposited G-code of the production plate and of the white proof, both hands):**
G-EYE deposited radial gap ≥ 0.20 all round and axial gap ≥ 0.20 each side; ligament/eye wall ≥ 0.45; G-STRAP 6 connected
courses, breadth ≥ 1.16, σ = 6M/(b h²) < 15 MPa with M = the A380 moment computed from R3 loads (not 747's 1.08);
G-PIN both bridge ends anchored (bite ≥ 0.03 into each cheek course); G-SWING eye-to-truck clearance ≥ 0.25 over −2°…+22°;
G-STOCK withdrawal ≥ 0.17 and separation ≥ 0.12 deposited; G-FIRST every tyre has a bed flat ≥ 0.45 wide.
**Negative controls (each must fail its own gate):** fill the eye; pin Ø +0.50; delete two strap courses; strap breadth 1.00
(15.8 MPa); full-width Ø1.20 axle at u +2.15 (W) / −2.10 (B); block the stock pull path; delete one pin anchor.
**Fallbacks, in order:** (1) bore +0.04 steps to max Ø2.36 if the deposited gap is < 0.20, eye OD grows to keep wall ≥ 0.45;
(2) 0.16 C32 GEAR recipe verbatim (Ø2.16 bore, strap 4 × 0.16 = 0.64, σ 12.4 MPa) on the gear plate only;
(3) stop and ask for a DISPUTE ruling. Never return to glued forks or wire pins.

## R2. Leg length: one common fixed drop of +1.80 mm (Q2; dispute 1)

**Change.** Every axle moves **1.80 mm further from the airframe than N12**, along each strut axis (N, W, B identical),
so table pitch is unchanged by construction. Chrome is set by geometry, not by more drop: alloy from the gland to the eye
neck, eye crown ≤ 2.50 above the pin (S01) instead of N12's 4.72 fork. Function `upright_a380.py::leg_length()`,
constant `DROP = 1.80`.

| Measure (S02 table, my arithmetic) | Loaded (N12) | **+1.80 (ruled)** | +3.10 (C2/D02) |
|---|---|---|---|
| Stand lowest tyre (bound ≥ 40.5; N12 42.97; cos 9.86° = 0.9852; B hang 0.40) | 42.97 (42.57 with captive hang) | **40.80** | 39.52 → needs +1.0 column |
| STAND plate | unchanged | **unchanged (byte-identical `c9802683…`)** | thaw; belly 56.27 vs ≤ 56.5 |
| Table inboard nacelle Z (AC 5.00; tyre top 7.00) | 5.01 | **6.81 (below tyre top: cue kept)** | 8.11 (above tyre top: stilts) |
| Table belly Z (AC 8.25) / fin tip (AC 120.86) | 8.28 / 120.86 | **10.08 / 122.66 (+1.5 %)** | 11.38 / 123.96 |
| Stand B rear-tyre daylight, 3D (photos 4.34) / owner-cam | 1.34 / −0.35 | **3.14 / +1.45** | 4.44 / +2.75 |
| Stand exposed skin→axle W / B / N vs photo median 17.67 / 9.87 / 12.43 | 14.36 / 7.23 / 9.32 | **16.16 / 9.03 / 11.12 (−1.51 / −0.84 / −1.31)** | 17.46 / 10.33 / 12.42 |

**Detail lost to the conflict (disclosed in README/REVIEW):** table stance 1.80 high (7.5 × the 0.241 AC residual);
stand legs 0.84–1.51 short of the airborne median; B daylight 3.14 vs 4.34 photo. **Chrome claim check:** S02's
3.47 / 3.73 / 3.72 is not N14 arithmetic (N14: 3.72 chrome at ≈ 3.0 travel, i.e. chrome ≈ travel + 0.72 with N14's fork);
it holds only if the new eye neck sits ≥ 1.47 (W) / 1.73 (B) lower than N12's fork crown, which S01's 2.22–2.32 trim
allows. It is a gate, not a given.
**Gates:** G-CHROME (side ortho and owner camera A6, gland to top of the alloy eye neck) W 3.45–3.85, B 3.55–3.90, N 3.70–4.25
(C2 photo bands); G-DROP every axle 1.80 ± 0.03 below its N12 position along the strut; G-STAND lowest tyre ≥ 40.5 over the
deposited hang set (R3/R4 extremes); G-NACELLE table inboard nacelle < tyre top. **Controls:** N12 lengths fail G-CHROME
and the owner-cam daylight (≥ +1.20); +3.10 fails G-STAND and G-NACELLE; W-only +1.80 fails G-STANCE (R3).
**Fallbacks:** (1) chrome short → raise the gland/alloy boundary ≤ 0.60 (colour and gland step only); (2) then drop up to
+2.00 (stand 40.60, nacelle 7.01 — the cue is lost, disclose); (3) the +3.10 / +1.0 column variant is a **named alternative**:
the builder renders it (owner camera A6 and table side, image only, no slicing) beside +1.80 so the owner can choose.

## R3. Table stance with captive play: B bore-gap compensation, W float (Q2/Q3; my L6, dispute 6)

**Change.** On the table the B leg eye rests on its pin (bore top on pin top), so the airframe sits lower by the deposited
top gap g. Uncompensated g = 0.20 gives 0.20/159.405 rad = 0.072° pitch (> 0.05°); Ø2.28 may give more. **B CAD length =
N12 + 1.80 + g_top(measured on the deposited B eye)**; the nose has no play and stays N12 + 1.80; round the B and nose
stack to the 0.12 grid together so their difference is ≤ 0.08 (≤ 0.029°). **W floats**: its pin must touch neither bore top
nor bottom in the table pose (W carries ≈ 0, README l.415), so W tyres find the table by the truck's own weight.
Function `upright_a380.py::stance_solve()`; assembly in `scripts/n15/assembly_a380.py`.
**Gates:** G-STANCE on deposited geometry: 22 tyres within ≤ 0.020 of one plane, |pitch| ≤ 0.05°, |roll| ≤ 0.01°, positive
group reactions, CG X 161.797–166.775 (C2 envelope); W pin top and bottom gaps ≥ 0.05 in the table pose.
**Controls:** omit g_top (pitch ≥ 0.072° fails); shorten one leg 0.10 (fails); make W bear (W gap 0, B unloaded) — fails reactions.
**Fallback:** if g_top differs L/R by > 0.04, compensate per hand; never shim with a separate part.

## R4. Truck stops and gravity return (Q3; C3, D03, S03)

**Change.** Keep N12's distinction: on the 9.86° stand, W hangs front-low **+8.5° world (18.4° body)**, window +5…+12;
B **+2.1° world (12.0° body)**, window +0.5…+3.0. Stops are integral lands inside |v| ≤ 0.90, ≥ 0.45 deposited, hidden
between tyres (S03), one hang stop and one over-travel stop at −1.5° body. Function `upright_a380.py::stops()`.
**Gates:** first-contact sweep on deposited contours (≥ 64 cap segments, 0.004 strips; C32 rule) at both play extremes and
both hands lands in the windows; on the table every stop is ≥ 2° off contact when the tyres are flat; gravity torque ≥ 3 ×
pin friction at μ 0.40 (r_pin 0.74) at 0° and at the hang angle, from deposited moving mass only (no stock, support, purge).
**Controls:** delete a stop (over-rotation > +25° fails); shift a stop 0.15 (outside window fails); balance the truck about
the pin (return fails). **Physical:** 10 untapped returns per main unit at each play end on the white proof — NOT PASS until
the owner prints it. **Fallback:** move the land along u in 0.10 steps; never add an external stop tab.

## R5. Nose: straight, fixed, one piece, at X 24.85 (Q4; L4, C4, D04, S04)

**Change.** One fixed nose unit (no pin, no slide, no cap): straight strut, rake **≤ 1.0°**, axle **X 24.85 ± 0.15** (N12 24.70),
tyres Ø6.35 × 2.275 with centres 5.25 apart (inner gap 2.975, unchanged), integral Ø1.20 axle, length N12 + 1.80 (R2),
alloy slider below the gland (chrome 3.70–4.25), white upper barrel, taxi-light relief 1.85 × 0.70 × 0.30 with a 45° lower
bevel. Function `upright_a380.py::nose_unit()` built from `scripts/n14/air/n14_nlg.py::build` with the mechanism replaced by
one union. **Receiver:** C4's option 1 (keep the old 8.5° socket) is not expected to fit: the old socket axis meets the skin
≈ 9.32 × tan 8.5° = 1.39 forward of 24.70, i.e. ≈ 23.31, 1.54 forward of a straight leg at 24.85; with a mouth half-length
of 1.03 or 1.40 (tenon 2.050 × 2.800, orientation to be read) the straight leg misses it by ≈ 0.14–0.51. The builder confirms this with one probe of the real socket mesh; if the
straight-leg section fits the old mouth with ≥ 0.10 per side, use option 1 and leave the P1F nose untouched. Otherwise
(expected) port **only** `scripts/n14/air/n14_p1f_nose.py::receiver` onto the **N12** P1F (not the N13/N14 forebody with
body-gear pockets) inside the box X 21.5–30.5, |Y| ≤ 4.6, Z 12.0–28.6; weld the old raked cavity; fixed keyed tenon
2.050 × 2.800 with 0.10 per side dry clearance and roof gap ≥ 0.25; no crush ribs, no sliding chamber or cap.
New function `scripts/n15/p1f_patch.py::nose_receiver()`.
**Gates:** G-STATION 24.85 ± 0.15 in the solved table pose; rake ≤ 1.0°; straight insertion, shoulder first, tip gap ≥ 0.25;
P1F mesh difference vs N12 is zero outside the nose box and the R8 crops; nose tyres flat ≥ 0.45 on the bed.
**Controls:** N12 raked leg (8.5°, 24.70) fails rake and station; receiver offset +0.30 fails station; key turned 180° fails
insertion; an N14 body-pocket volume pasted into P1F fails the outside-box difference. **Fallback:** if the receiver weld
fails a P1F wall ≥ 0.45 check, enlarge the weld inside the box only; anything outside the box needs a DISPUTE ruling.

## R6. Main sockets, seats and tracks (Q5; C5, D05, S05)

**Change.** Keep the N12 main tenons, conformal shoulders and 1.20 key chamfers verbatim from
`n10_g1_geom.py::upper_leg`; **P2 G-code byte-identical (`bf56fa76…`)**; P1F body sockets untouched. Trucks are centred
under their struts (outboard offset 0.00 ± 0.05 instead of N12 +0.50 W / +0.60 B), giving bogie-centre tracks
**62.28 / 26.32** = AC; the slimmer eye removes the reason for the offset.
**Gates:** shoulder-first lead ≥ 0.025; tip gap ≥ 0.25; deposited side fit 0.07–0.13 per side; wrong hand and 180°
collision ≥ 0.30; deposited seat-face overlap ≤ 0.05 mm² (C5 warns B ≈ 1.00, N 4.47 in N12 CAD); G-TRACK tyre centres,
bogie centres and strut axes reported separately (front view + table). **Controls:** move a host landing face 0.10 (stance
fails, D05); lower a socket roof 0.40 (tip-first fails); +0.60 lateral offset on one truck (G-TRACK fails).
**Fallback:** if centring cuts any full-swing clearance below 0.25, keep N12's offset for that unit and disclose it.

## R7. Colours, wheels, plates and proof (Q6; L8, C6, D06, S06, S09)

**Change.**
- **G1 (new single gear plate, 0.12 HQ after 0.20 first):** the 5 units with their stock. Slot 1 white: legs above the gland,
  nose upper barrel. Slot 3 alloy: slider, eye, pin, trucks, hubs. Slot 2 charcoal: tyres. No red. Plate budget
  ≤ 3:30:00, ≤ 32 g, ≤ 90 changes. Function `scripts/n15/layout_a380.py::gear_plate()`.
- **Wheels (S09, zero cost, adopted):** rim Ø2.90 main / Ø2.75 nose (AC 23″ / 22″; N12 Ø3.25 / 3.10), 0.30–0.35 dish
  around a Ø1.05 hub, dish annulus ≥ 0.45 wide. Function `upright_a380.py::wheel()`.
- **PJ-A15 (replaces P0):** the same 5 production STLs in white, 0 changes, no prime tower, ≤ 0:45:00, ≤ 6 g.
- **C1 dropped**; G1W and G1A replaced by G1. Plates P1A, P2, P3, STAND unchanged byte for byte.
**Gates:** per-plate and kit totals from the sliced headers (R13); G1 ≤ 90 changes; PJ-A15 0 changes; PJ-A15 geometry =
G1 geometry (Hausdorff ≤ 0.050, ΔE ≤ 0.002); rim Ø ± 0.05, dish ≥ 0.30. **Controls:** inject 68.01 h, 920.01 g, 801 changes
(each fails its cap); omit PJ-A15 from the accounting (inventory fails); mono-white production (G-CHROME contrast fails);
N12 flush Ø3.25 rim (rim gate fails). **Fallbacks (only if G1 > 90 changes or > 3:30):** (1) trucks/cheeks white, slider
and hubs stay alloy; (2) split W and B+N onto two plates if the measured total changes fall; (3) DISPUTE. Never mono-white production.

## R8. P1F forward spar mouths (Q7; L9, C7, D07, S07; dispute 2)

**Change, in this order (first that passes all gates wins):** crop per C7, both sides: body X 119.2–127.8, |Y| 16.3–18.7,
body Z 19.8–20.8 (plate Z ≈ body Z − 8.37). Function `scripts/n15/p1f_patch.py::mouths()`; P1F slice settings in
`scripts/n15/slice_a380.py`.
1. **(a) Bounded enforcer, one trial:** support enforcers limited to the two crops, top Z distance 0.24, the existing P1F
   recipe otherwise. If `support_on_build_plate_only = 1` suppresses them (no support roads in the crops), do **not**
   switch it off for the object; go to 2.
2. **(c) Modelled removable pad per mouth** (747 C34 G-EXCL-P3′ pattern): fills the slot in the crop with side gaps
   0.10–0.16 and roof air 0.18–0.30, stands on two 0.45-wide breakaway rails on the slot floor, ends flush with the mouth
   face (no protrusion past the fairing skin), printed in the slot already active in those courses (P1F change delta ≤ +6);
   pulled outward along Y with tweezers.
3. **(e) Sacrificial webs (my L9 option 2):** two 0.45 webs per mouth in the outer 1.40 of the slot, spans ≤ 2.65, cut flush.
4. **(b) P2 relief** only by a later DISPUTE ruling (it thaws P2).
- **Rejected:** my 45° gable (breaches the skin, table above); (d) a dry-fit note alone (C7, D07).
- **The 18.05 mm² support already inside the forward spar envelope at plate Z 11.96 (C7):** the builder locates it
  (X, |Y|, Z, island ID). Preferred: a support blocker over it if the roof there still passes as exempt bridges; otherwise
  prove a straight removal path ≤ 6 mm from a mouth.
**Gates:** G-MOUTH zero non-exempt sag runs in both crops (C34 bridge rules, 0.025 sampling, bed backing for course 1 only);
roof retained ≥ 0.45 thick over ≥ 95 % of its footprint; no new flags elsewhere on P1F vs N12. G-SPAR-CLEAR: after the
specified removal, (support + pad + web stubs) ∩ (forward and aft spar insertion envelopes, straight ±Y from ±51 mm) =
0.00 mm²; stubs ≤ 0.05; deposited insertion clearance ≥ 0.20; seated forward-spar clearance within 0.02 of N12
(0.327 tags / 0.335 E / roof 0.300; D07 bead-prism 0.246). Owner-camera masked profile unchanged outside the crops.
**Controls:** delete only the L backing (L witnesses return), only the R backing (R witnesses return); plant a 0.30 pad
remnant (G-SPAR-CLEAR fails); the N12 P1F stream (18.05 mm² fails).

## R9. Near-bed courses: separate gate G-NEARBED (dispute 3)

**Change.** The sag reader uses the bed as backing **only for course 1 (Z 0.20)**. Courses Z 0.32 and 0.44 go to a separate
gate. A flagged near-bed road passes only if all three hold: (i) its unbacked width beyond the course-below footprint
(object + brim) is ≤ 0.80 (two beads; with the bed ≤ 0.44 below, the droop is bounded by the bed or brim); (ii) it lies on
the P1F belly underside; (iii) it exists in N12 at the same place within 0.10 (N15 adds none). Count ≤ 9; the build report
lists each with X/Y/Z, width and length. Function `scripts/n15/paths_a380.py::nearbed()`.
**Controls:** pull a local course-1 footprint 0.50 inward (new flag fails (i)/(iii)); a planted flag at Z 0.56 is not
eligible and fails. **Fallback:** for a flag that fails (i), extend course 1 locally ≤ 0.40 under it on the flat belly face.

## R10. Editable projects (Q8; L10, C8, D08, S08; dispute 4)

**Change.** Regenerate `different_settings_to_system` in Studio's serialized form (process, each filament, printer groups,
as `PresetBundle::load_config_model` reads them), protecting every intended difference (0.12 / 0.20 first, Arachne, 3 walls,
prime 45, preheat 10, AMS map, supports, raft, brims) and keeping every per-object override (P1F tree(auto),
build-plate-only, top gap 0.24, brim 5, elephant inset 0.05). Applies to all shipped editable projects, including the new
G1, PJ-A15 and P1F. Function `scripts/n15/editable_a380.py::write_project()`.
**Gates:** G-OPEN = modelled load-resolution replay (C8's `controls.py` logic, parity-tested on the 7 N12 projects: must
reproduce classic/2/30/0) gives the intended recipe for every project; then a forced CLI re-slice of the resolved project
(no cached plate) diffs process and object settings and roads against the shipped plate (INFO only, because the CLI also
keeps the recipe of the old files). **One GUI witness** on an isolated Studio 02.09.01.70 (separate data directory or
macOS user): Open as Project → export settings → Save As → reopen. **Never the owner's open Studio window**; if isolation
is not possible, the witness is listed NOT PASS on the proof sheet. **Controls:** the N12 projects fail; a dropped P1F 0.24
override fails; a wrong filament dirty list fails; an older cached G-code member fails provenance.

## R11. C9 items: W lower strut, docs, drift, stock (dispute 5)

1. **W lower strut (C9):** below the high door the visible W strut section is **≤ 2.10 fore-aft and ≤ 2.10 across**
   (photos Ø1.8–2.1; N12 3.620 × 2.525 at body Z 7.75, 3.818 × 2.400 at 8.50); a local collar ≤ 2.60 over ≤ 0.60 height is
   allowed and reported separately; door-root walls ≥ 0.45 with a ≤ 45° ramp; conformal shoulder and eye roots untouched.
   `upright_a380.py::main_unit('W')`. Controls: the N12 3.62 slab fails; a 0.32 ligament fails the 0.45 wall gate.
2. **Docs:** add a current manifest `data/n15/publish-manifest.sha256` whose documented command, run from `AirbusA380/`,
   exits 0; label the n12 manifest "valid at commit 880e5d8 only" (it exits 1 today: 397 OK, 3 mismatches). Replace the
   10 dead REVIEW links (lines 602–03, 655–56, 738–39, 819–20, 901–02) with commit-pinned links; do not restore old files.
   Gate: link check 0 missing in README and REVIEW. Controls: one injected stale relative link fails; the command on a
   tampered file exits 1.
3. **Re-slice drift:** P1A `39acff1c…`, P2 `bf56fa76…`, P3 `6f5341ca…`, STAND `c9802683…` G-code members byte-identical.
   Re-sliced P1F: roads outside the nose box and the R8 crops within ≤ 0.050 (Hausdorff) and ≤ 0.002 ΔE of N12, and the
   full P1F gate set rerun. Equal raft counts on tower plates (CLI exit 205 otherwise); gap-fill counted from roads, not
   from JSON. Controls: a 0.10 translation of an unchanged object fails; a mismatched plate hash fails.
4. **Stock and proof sheet:** R1 G-STOCK on deposited paths; README gives pull direction and order (stock out, free swing,
   dry fit, glue); every physical step (release force, 10 returns, set-down without rock) is NOT PASS until printed.

## R12. What not to do

No sliding oleos, springs or telescopic chambers; no wire pins, rolling wheels, separate caps, doors, torque links or brake
lines; no functional feature < 0.45 and no engraving < 0.30; no exposed cheek bricks (cheeks ≤ 0.78 thick, R1); no colour
islands on hidden faces; no fifth colour; no 747 hang angles and no 15° stand; no stand change at +1.80; no change to P1A,
P2, P3 or STAND; no N13/N14 body pockets; no airframe, engine or livery edits (the −0.93 aft-belly bias stays deferred);
no owner-facing catalogue of control parts.

## R13. Cost against the caps (no cap change)

| Item | Time | Grams | Changes |
|---|---|---|---|
| N12 kit | 54:47:32 | 686.42 | 686 |
| − G1W, G1A, P0, C1 | −3:46:01 | −40.05 | −74 |
| + G1 (estimate; plate budget) | +2:30 … 3:30 | +25 … 32 | +66 … 90 |
| + PJ-A15 | ≤ +0:45 | ≤ +6 | 0 |
| + P1F delta (nose weld, pad or support) | ≤ +0:18 | ≤ +2 | ≤ +6 |
| **N15 estimate** | **53:31 … 55:34** | **671.4 … 686.4** | **678 … 708** |
| Caps (owner) | ≤ 68:00:00 | ≤ 920 | ≤ 800, 4 colours |

Stand mass and STAND plate unchanged. Any plate above its budget goes to the R7 fallbacks, not to a cap change.

## R14. Builder pipeline and acceptance list (for VALIDATION)

Pipeline into `n15/build/`: build (`upright_a380.py`, `p1f_patch.py`) → assembly (`assembly_a380.py`: table and stand) →
slice G1, PJ-A15, P1F only (others copied byte for byte) → paths (`paths_a380.py`) → present (owner camera A6, table side,
both +1.80 and the image-only +3.10 alternative) → figures → gate log with every control line. Report deviations in numbers.

| # | Acceptance item | Gate |
|---|---|---|
| A1 | 5 units, 4 captive joints, deposited | R1 G-EYE, G-STRAP, G-PIN, G-SWING, G-STOCK, G-FIRST |
| A2 | Leg length and chrome | R2 G-DROP, G-CHROME, G-STAND, G-NACELLE |
| A3 | Table stance | R3 G-STANCE |
| A4 | Stops and return | R4 sweep and torque |
| A5 | Nose | R5 G-STATION, rake, insertion |
| A6 | Sockets and tracks | R6 |
| A7 | Plates, colours, wheels, proof | R7 |
| A8 | Spar mouths | R8 G-MOUTH, G-SPAR-CLEAR |
| A9 | Near-bed courses | R9 G-NEARBED |
| A10 | Editable projects | R10 G-OPEN + witness |
| A11 | W strut, docs, drift, stock | R11 |
| A12 | Caps | R13 |

Every gate needs its negative control failing in the same log. Physical items stay NOT PASS until the owner prints PJ-A15.

