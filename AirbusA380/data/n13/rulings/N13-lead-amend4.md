# N13 lead amendment 4: B running gap, B yaw margin, and the μ 0.60 control

Lead, 26 Dec 14:50. Input: the b-a2 re-screen (N13-gear-s1.md, "amend2 re-screen"; `R13/gear/s1/handoff-B.json` a147a177…). Amend2 and
amend3 stand except for what is named here. This file covers **B only**. Units are mm at 1:200 in the body frame (BR; BL is the mirror).
The yaw values were re-measured by the lead with the shapely exact-fit reader in the gear venv. The lead's value for the a2 head is
4.034° at 0.18, against the builder's 4.028°.

## B7. Running gap: CAD 0.16 per side (item 1)

- **Ruling.** The ruled 0.15 gives a d9 minimum of 0.114, which is below the 0.12 floor. The gate stands, so the gap changes.
  - **CAD running gap 0.16 per side** everywhere the B slider runs: throat, chamber X and chamber Y.
  - d9 gives 0.124 / 0.1555 / **0.183** (min / nominal / max). This is the same value as W in amend3.
  - 0.156 is rejected because its d9 minimum is exactly 0.120, which leaves no margin.
- **Throat wall must stay at 0.525.** The rod becomes **Ø1.43**, so the throat stays **Ø1.75** and the 2.80 tube's throat wall stays 0.525.
  - Ø1.45 would give throat 1.77 and a wall of 0.515, which is below 0.52 and FAILS.
  - The −0.02 on the rod is 0.1 px at the owner camera.
  - G-OLEO-ROUND B band: Ø1.43 within 1.35–1.65, ratio ≤ 1.05.
- **Yaw is now judged at the d9 maximum of 0.183**, not at the ruled 0.18. On the a2 head that gives **4.102° + 0.60 = 4.702 > 4.640: FAIL**.
  So the head must grow (B8).

## B8. Head, chamber and pocket resize: bought yaw margin, Y unchanged (item 1 consequence, and the 0.012° margin)

| Item | a2 | **amend4** |
|---|---|---|
| Head (bar, r_c 0.20, h 0.60, 0.12 relief) | 5.56 × 1.60 | **6.20 × 1.58** |
| Chamber (r 0.36) | 5.86 × 1.90 | **6.52 × 1.90** |
| Tube long section (walls 0.52, r 0.88) | 6.90 × 2.94 | **7.56 × 2.94** |
| Pocket (r 0.98) | 7.10 × 3.14 | **7.76 × 3.14**, half 3.88 (box X ±4.5 leaves 0.62 ≥ 0.60) |
| θ_free at 0.183 (lead reader) | 4.102° | **3.644°** (all-layer 0.218: 4.345°, INFO) |
| Install budget θ_max − θ_free | 0.538° | **0.996°** |
| Combined flatness allowed over the straight flat | 0.049 over 5.18 | **0.101 over 5.82** |

- **Y does not change** (1.58 + 0.32 = 1.90). So the belly-skin lip of 0.494, the flare minimum of 0.534 and every Y wall keep their a2 values.
- **X grows 0.33 per end.**
- **Capture across X:** (6.20 − 1.75)/2 − 0.183 = 2.04.
- **Flare and floor.** The 45° pocket cone is unchanged: Ø3.00 to Z 11.86, then r = 1.50 + (z − 11.86). The longer section therefore
  reaches full section about 0.33 higher.
  - The head bottom at extension rises by Δ, which the builder reads; it is about 0.33.
  - L = 6.430 + Δ, about 6.76.
  - Tilt at 0.183 + 0.183 is about 3.10°, against the 4.5° limit (it holds up to a deposited gap of 0.266).
- **The spare is consumed so the top does not move.** Eaves stay ≤ 18.307 and the **ridge ≤ 19.90** (box Z 20.5 − 0.6). So L_max =
  L + (0.40 − Δ), and the spare falls to about 0.07.
  - This is allowed because the reason for the spare (a tilt shortfall above 0.18) is gone: tilt has 1.4° of margin at 0.183.
  - The box is not edited (amend2 B3).
- **θ_install is a read, not a budget (closes the 0.012° flag).**
  - On the G1 and P1F G-code, take per layer the angle of the inboard long-flat perimeter segment against CAD, over its 5.82 straight
    length, for the tube and for the pocket.
  - θ_install = max over layers of |tube angle − pocket angle|. Datum pressed, as in amend2 B1.3.
  - Gate: **θ_free(0.183) + θ_install ≤ 4.640**.
  - The d9 full-range offset (0.059 per flat) is a translation of the whole flat between layers, not a rotation within a layer. Use it
    only as the worst bound if the per-layer read is impossible. At 6.20 that bound gives 1.16°: FAIL, then go to B10.
- **Re-run in CAD before the slice** (the gear builder's one recompute; not a new try):
  - G-YAW, G-RETAIN, G-TILT, BOGIE-DIR(cocked) (BLG ≥ +0.5 world), G-EXTEND, G-SEAT-SEQ, G-SEAT-LOAD, G-WALL-S, G-GLUE-SEP and
    G-INSTALL (key unchanged, at the inboard-aft corner of the longer section);
  - P1F walls ≥ 0.52 CAD to every neighbour, including **fore and aft**, the new direction of growth;
  - LOCALITY, with all of the existing controls.
- **Insertion path (b-a2 deviation).** Screen it as a swept solid: the 7.56 tube passing the mouth into the pocket along the axis. The
  mouth is the pocket section through the skin per amend2 B2.1, with the Ø3.00 part only above the flare start. Report the minimum
  clearance, which must be **≥ 0.05**. Control: the a2 Ø3.00 full-height mouth FAILS.

## B9. The μ 0.60 control (item 2): obsolete as a control; nothing replaces it

- **Why.** μ 0.60 was a helper's sensitivity probe from s1b, not a ruled control. A negative control must be a **defective variant of the
  design**, not a friction value tuned to fail.
  - The design improved: the lock μ is 0.706 against a design μ of 0.40, with a ratio of 1.766. The probe stopped failing because the
    margin grew, not because the reader went blind.
  - Re-tuning it to μ 0.75 would tune a control to the candidate, which is not allowed.
- **G-SEAT-SEQ for B keeps two structural controls, one per clause.** Both use the single function `gate_seat_seq()` per amend3 W2.5.
  - **Ratio clause:** L/2, which must FAIL (0.887 now; re-run at the new L).
  - **Sequence clause:** bogie locked at the hang stop (f_level = ∞), which must FAIL. The ruled locked-hang residual 2.40 must also FAIL.
  - Keep the +0.08 residual and +0.08 cap-spacer T-STANCE controls; run them on the flare-seat datum.
- **μ_lock is printed as INFO** on the gate line (0.706 now, against 0.40). It is not a PASS criterion.

## B10. Fallbacks (ordered; no box edit and no third try)

1. **P1F fore-aft walls fail at 6.20.** Take the longest head from **6.20 → 6.00 → 5.80** whose pocket passes. Recompute the yaw budget:
   - 6.00 gives 0.864° and 0.085 over 5.62;
   - 5.80 gives 0.723° and 0.068 over 5.42.
2. **The θ_install read fails at the chosen head.** Use amend2 Y2: no-go for B, the owner board, never reported as complete.
3. **The ridge exceeds 19.90 after Δ.** Use amend2 Z2.

## B11. Order and cost

1. **Gear builder, 25 min.** Apply B7–B9 in CAD and hand off `handoff-B.json` v3 with the pocket solids (watertight, both hands
   positive volume).
2. **Airframe builder.** Slice P1F once from those solids, then run the B8 install read and the walls on the deposit.

| Item | Change | Cap |
|---|---|---|
| Mass | pocket +0.66 × 3.14 × about 5.9 hidden void, about −0.03 g P1F; rod and head Δ < 0.01 g | — |
| P1F | — | ≤ 21:55 / 244 g / 195 |
| G1 | — | ≤ 4:15 / 48 g / 95 |

---

## B12. W P2 locality box: upper-skin corner (ruling on the amend3 try 2 CHECK, 14:40; W only)

- **Ruling: tighten the box. Neither "accept as-is" nor widening is chosen.** The W box top goes from Z 22.3 to **Z 22.20** on both hands.
  - The box is a scope: everything inside it is exempt from path identity. The upper skin at 22.243 sits 0.057 inside the old box, so it
    would be exempt. Accepting that would exempt a never-to-change skin from the identity check, which is a weakening.
  - The highest changed W geometry is the datum step at Z 21.475; the v4 hole and its 21.875 roof are unchanged. Z 22.20 still contains
    the step with 0.725 to spare, and it leaves the skin **0.043 outside** the box. X ± 3.2 and Y ± 2.2 are unchanged.
  - Locality is judged on paths (G-REROUTE), not on changed triangles.
- **Gate and controls:**
  - P2-LOCAL-W is re-run with the 22.20 box top.
  - The other W2.7 controls stand.
  - **New control:** a 0.05 K-BUMP on the upper skin at the 22.243 corner must FAIL.
  - N12-P2 must PASS.
- **If any changed path reaches above Z 22.20:** stop. That is F4 (W-P); the box is not raised.
- **Next:** the airframe builder slices P2 together with P1F.

---

## B13. B insertion: full-section mouth, the tube's long section filling it flush; tube printed inverted (rules on b-a4 FAIL 1)

**Why.** The head is 6.20 long, so the 7.56 × 2.94 long section can never pass a Ø3.00 neck. Any pocket that narrows below the section
blocks insertion. A split tube or a separate slot cover adds parts and glue faces (owner: simple).

The simplest fix is to make the long section itself the plug: it runs down to the skin, so the slot is filled by white tube stock. What
shows is a 0.10 gap line around a 7.56 × 2.94 white panel, which reads as a panel/door outline. It is not an open slot. The upper leg is
white (N12 `B?-leg-upper__fixed__white`), so this is white on white.

1. **P1F pocket.** The full section **7.76 × 3.14** (r 0.98) runs straight from the belly skin up to a **flat roof at Z 18.082**: the cap
   top, pushed home.
   - The Ø3.00 neck and the 45° cone are deleted, and so is the gable.
   - The roof is bridged along Y (span 3.14, ≥ 0.03 end overlap; amend2 Z2 form) with **no support** (receiver blocker).
   - The key groove (+0.10) runs to the mouth. It shows a 0.70 × 0.70 notch at the inboard-aft corner of the outline (disclosed).
   - Spare length is 0. This is allowed: tilt is 2.896° against 4.5°.
2. **Tube.**
   - The long section 7.56 × 2.94 (r 0.88) runs down from the chamber floor 14.282 to the belly skin.
   - Its lower face is **cut to the skin surface** (flush 0.00, cut on the deposited-skin offset). Below it the round OD 2.80 with the
     Ø1.75 bore continues to the gland 7.527 with the collar as before.
   - Above, the chamber floor, head cone, L 6.755 and compression land 17.282 are all unchanged from b-a4.
3. **Print orientation: inverted** (rim on the bed; G1).
   - The rim and glue face are the first layer.
   - Long section → round tube is an inward step, so there is no overhang.
   - The visible flush face is a print-up top surface.
   - The chamber floor and head cone are ceilings: the 1.90 bridge along Y and the 45° cone, with no support in the chamber.
   - The gland collar's print-underside gets a 45° chamfer on its body-top side (0.30).
   - The extension-stop ledge is a bridge, so read its deposited Z (G-WALL-S / G-RETAIN on the deposit).
4. **Axial datum.** The cap top is on the flat roof: the deposited roof bottom is the commanded bridge Z minus the layer height. Spread
   along the bridge must be **≤ 0.04**, the same law as W (amend3 W1.5). T-STANCE is computed from it.
5. **Gates.**
   - **INSERT:** the swept tube clearance must be ≥ 0.05; expected 0.100. Control: the a2/a4 Ø3.00 neck mouth FAILS (−2.896).
   - **G-FLUSH (new):** the tube face is within ±0.05 of the belly skin over its outline, and the visible gap is ≤ 0.12 per side.
     Control: the face 0.20 proud FAILS.
   - **P1F walls ≥ 0.52 CAD / 0.45 deposited** to every neighbour on the new straight pocket, especially the roof and the fore/aft
     walls. The belly-lip item (0.494) disappears with the neck.
   - **LOCALITY:** the box is unchanged; the top is now 18.082. The through-hole and K-BUMP2 controls are unchanged.
   - **G-VIS-OWNER:** visible OD ≤ 2.80 below the skin; the flush panel is at the skin, not below it.
6. **Cost.** The B tube gains about +60 mm³ (≈ +0.07 g) of solid long section per B. The P1F void grows by the cone volume, about
   −0.05 g. Caps are unchanged.

## B14. BOGIE-DIR(cocked) for B: judge the cock states that can exist (rules on b-a4 FAIL 2)

**Measured.**

- The base BLG band is 1.719–2.571°.
- Free-play cock at 0.183 is 2.896°, so the −τ extreme gives −1.177°. The free-play law needs L ≥ 17.20, which is impossible in the
  ±4.5 × 20.5 box.
- A hang-stop re-angle cannot fix it either: the band width 0.85 plus 2 × 2.9 is 6.6° against the +0.5…+3.0 N12 BLG range.

**Datum fix, not a relaxation.** A1.5's "both cocked extremes" assumed that any cock inside the clearance can persist. The B head (6.20)
now hangs on its two 45° cone contacts, about 5.90 apart. On the 10° stand, gravity drives the moving set to **one** cock direction (the
W screen INFO: +τ, front-down). A cock in the other direction persists only if friction holds it.

So the gate is evaluated at **every statically admissible cock state**. A state that friction can hold is still judged.

1. **G-COCK-ADMIT (new, gear builder, in CAD).**
   - Model: a rigid moving set on its deposited mass and CG. Contacts are the lower land (throat edge) and the head cone/wall contacts,
     with Coulomb friction **μ 0.40** at every contact.
   - Sweep pitch 9.70–10.25, hang ±0.5, roll ±0.3 and τ ∈ [−τ_free, +τ_free] in 0.05° steps.
   - A state is **admissible** if a contact-force set exists with all normals ≥ 0 and the friction cone satisfied.
   - Print the admissible τ interval per case and the gravity-line offset at the seat against the seat half-span.
2. **BOGIE-DIR(cocked) for B:** BLG world ≥ +0.5 at **every admissible τ**, each case.
   - Seat-error cock: atan(seat Z difference / span), using the d9 worst bound 1.146° unless the per-layer read is smaller. It is added
     to the seated states.
   - Free-play τ outside the admissible interval is printed as INFO.
3. **Controls (must FAIL).**
   - CG moved onto the seat-centre line, so there is no gravity moment, every τ is admissible, and −1.177 FAILS.
   - μ 0.40 at the lands **and** the head shortened to 3.00, so the span is about 2.7.
   - Half-L, the existing control.
   - Seat error planted 0.15 at one end.
4. **G-TILT (≤ 4.5) stays as written** at 2.896°.
   - The **+0.10/side guide control is retired as a G-TILT control.** At this L it is a variant that genuinely meets 4.5° (4.473), not
     a defect: this is the B9 principle. It is not retuned.
   - It stays as a BOGIE-DIR(cocked) control, where it must FAIL in the zero-moment case above.
5. **Fallback if the −τ end is admissible.**
   - One re-angle of the B hang-stop pads by **Δ = 0.50 − (min admissible world) + 0.10**, rounded up to 0.05° (G1 paddle pads only),
     with G-STOP, G-FREE, G-R ≥ 3.0, G-LIFT and the critic's BLG tilt call against TO2/TO4 re-run.
   - If Δ > 1.80° or any of those fail: **B no-go** (amend2 Y2 board). The owner chooses; it is never reported as complete.

## B15. Order

1. **Gear builder, 25 min.** B13 tube and pocket solids (watertight, positive volume, both hands) and the B14 gates, then hand-off
   handoff-B.json v4.
2. **Airframe builder.** One slice of P1F + P2 together (B12 W box) from the v4 and W hand-offs, then the deposited B13.4 datum, θ_install
   reads, and walls.

---

## B16. P1F mouth-lip wall, 0.469 CAD < 0.52 (rules on b13 item 1)

**Measured** (the builder's B13 section). The minimum is 0.469 at [181.383, ±14.531, 11.72], at the fore-outboard corner of the mouth
(corner r 0.98). There the belly slopes about 25°, so the vertical pocket wall and the skin leave a wedge. The controls fail correctly,
so the reader is sound.

**Both limits bind: 0.52 CAD *and* 0.45 deposited.** The deposited reader is an additional check, not a replacement. Sending a CAD
failure to the slice would weaken the CAD clause, so that is rejected.

1. **Fix: move the B pocket and tube together inboard by 0.10 in Y** (both hands, world |Y| −0.10). Nothing else changes.
   - Expected wall: 0.469 + 0.10 × n_y, where n_y ≥ 0.71 at the corner normal. That gives **≥ 0.540**.
   - The track change is 0.10 mm (20 mm full scale), which is invisible. The locality half-Y moves from 1.990 to 2.09 inside the
     ±2.5 box, which is fixed in world (B3: no box edit).
   - The flush cut is recut on the shifted outline: G-FLUSH, with ±0.05 deviation and a gap ≤ 0.12.
2. **Re-run on v5:** walls ≥ 0.52 CAD on every face, including the new inboard minimum; locality; INSERT; G-FLUSH; and G-VIS-OWNER (BLG
   rear tyre to belly ≥ 3.50). The gear moves 0.10, so G-LIFT/K-NECK and S-STAND are re-run at slice, as already ordered.
   - Control: the v4 position (0.469) must FAIL.
3. **At slice** the deposited P1F reader must read ≥ 0.45 at the same lip.
4. **Fallback (one only).** If the 0.10 shift leaves CAD below 0.52 anywhere, the airframe builder adds a **local interior pad**: the
   P1F skin is thickened 0.10 inward inside the B box, outside the pocket and invisible. It is re-read in CAD.
   - If that also fails: B goes to no-go (Y2 board).
   - A chamfer on the visible lip is rejected because it breaks G-FLUSH.

## B17. BOGIE-DIR(cocked): the design passes; replace the non-discriminating controls (rules on b13 item 2)

**Physics, accepted.** The moving set's gravity line falls **2.974–3.110 fore** of the seat centre in every pitch, hang and roll case.
That is outside the 2.80 seat half-span (head flat 5.60).

- The head therefore always pivots on its fore seat edge.
- The only admissible cock is front-down, τ +0.05…+1.25.
- A seated or −τ state cannot exist, so the A1.5 lower extreme −1.177 is not reachable.

BLG min **+1.769 ≥ +0.5: PASS**. This is the B14 law, unchanged.

**Why the 5 controls do not discriminate.** Each of them leaves the deciding fact (CG outside the seat, fore) unchanged. They are
legitimate variants that really do hang front-down. Under the B9 principle they are **retired as non-discriminating**, recorded with
their values, and not retuned.

- The zero-moment control gives 0.512. A seated head can only cock by the seat error, so 1.719 − 1.207 = 0.512 is the true result
  for that variant.

**New controls.** These are defective variants that move the deciding physics. Each must FAIL (< +0.5), on both hands, through the same
`gate_bogie_dir_cocked()`:

- **K-B17a, stop-pad defect:** the B hang-stop pads are re-angled −1.30°. Expected 1.769 − 1.30 = **0.469**. This proves that the hang
  band is applied.
- **K-B17b, CG reversed:** the gravity line is mirrored to +3.04 aft of the seat centre. Admissible τ becomes −1.25…−0.05, so the
  expected result is 1.719 − 1.25 = **0.469**. This proves that the sign of the gravity line selects the cock.
- **K-B17c, seated with a seat defect:** the CG is moved 0.45 aft, so the gravity line is 2.52–2.66, inside 2.80 and the state is
  seated. The aft seat end is planted **0.25 high**, giving a cock of −atan(0.25 / 5.60) = −2.556°. Expected 1.719 − 2.556 = **−0.837**.
  This proves the seated admissibility and the seat-error path.

**Required INFO lines:**

- The gravity-line offset against the half-span, per case, with a margin of at least 0.174 (2.974 − 2.80).
- The maximum admissible world BLG. Expected 2.571 + 1.25 = 3.82. It is only INFO because A1.5 binds the lower bound only.
- **G-STOP at τ +1.25**: this is a re-run the ruling already requires (A1.5).

**G-ROBUST (new, so the pass is not knife-edge).** The fore-pivot state must survive:

- the moving-set CG at its deposited-mass uncertainty, ±0.10 in X;
- the seat edge at its deposited position, ±0.05.

Gravity offset ≥ 2.80 + 0.15 in every case. Control: a moving set with its CG 0.20 aft must FAIL this clause, since 2.974 − 0.20 =
2.774 < 2.95.

If G-ROBUST fails in the design, the seated state counts as admissible and BOGIE-DIR is judged with the d9 seat error, 1.719 − 1.207 =
**0.512 ≥ 0.5**. That is a PASS with a margin of 0.012, which must be confirmed by the per-layer seat read at slice. If that read gives
< 0.5, the B14.5 pad re-angle applies (+0.10 over the shortfall, ≤ 1.80°), else Y2.

## B18. Order

1. **Gear builder, one try:**
   - B16.1 shift, then handoff-B.json v5.
   - B17 controls K-B17a/b/c and G-ROBUST with its control.
   - Re-run INSERT, G-FLUSH, walls and locality.
2. **Airframe builder:** one P1F + P2 slice, with:
   - the deposited lip ≥ 0.45 (B16.3);
   - the roof datum ≤ 0.04;
   - θ_install;
   - seat per-layer reads if B17 falls back;
   - G-LIFT, K-NECK and S-STAND.

---

## B19. Wall measure at a through-skin mouth (rules on B v5 f3a62307…; supersedes B16.1/B16.4 as the fix)

**Finding, accepted and checked.** 0.52 × cos 25.4° = 0.470, which matches the 0.469 the reader gives. The point the reader takes is the
**edge of the mouth itself**. That point sits at skin + 0.52 measured vertically, so its distance to the sloped skin is less than 0.52.
That is the measurement's own exclusion band, not a thin wall. No pocket position can change it, so B16's 0.10 shift and the v4
control prove nothing.

The B16 Y shift may stay (it is harmless) or be reverted; the builder chooses and records which.

**Datum fix (the limits are unchanged).**

1. **Mouth band along the normal.**
   - At a through-skin mouth the exclusion band is **0.52 along the local outward skin normal** from the skin surface. On the vertical
     pocket wall that is 0.52 / cos(slope): 0.576 at 25.4°.
   - Outside the band, walls must be ≥ **0.52 CAD** to every other surface. This includes the same skin away from the lip, its inner
     surface, and every other void.
   - The deposited reader uses the same band, with ≥ **0.45 deposited**.
2. **G-LIP (new) for the lip itself.** The material wedge angle between the pocket wall and the outer skin must be **≥ 45°**. Measured
   expectation: 90 − 25.4 = **64.6°**.
3. **Controls (each must FAIL; both hands):**
   - **K-B19a, real thin wall:** a 0.40-wide groove void planted parallel to the outboard pocket wall, 0.40 away from it, inside the band
     region. Expected wall 0.40 < 0.52.
   - **K-B19b, thinned skin:** the P1F skin inner surface moved outward to leave 0.45 to the pocket corner. Expected 0.45 < 0.52.
   - **K-B19c, acute lip:** the pocket wall leaned 25° outboard, which makes the wedge 39.6° < 45°. G-LIP must FAIL.
   - The B16/v4 shift control is retired as non-discriminating (B9 principle).
4. **If any control passes, or the design reads < 0.52 outside the band:** B goes to no-go (Y2 board). There is no further try.
5. **At slice**, the deposited reader with the same normal band must read ≥ 0.45, and G-LIP must also hold on the deposit.

---

## B20. FINAL: option (a). The closed band is excluded; the slice binds. (rules on B v6 72b75e26…; closes the mouth-wall item, no further CAD try)

1. **CAD wall reader.**
   - It excludes the **closed** normal band: every point within or *at* 0.52 along the skin normal from the outer skin, measured to that
     same outer skin. The 0.52000 / 0.51995 reads are the band edge read back, which is a tautology. They are recorded as INFO and are
     not a wall.
   - The skin–pocket lip is judged only by **G-LIP ≥ 45°**. Design: 63.9° on both hands, PASS.
   - Every other pair still needs **≥ 0.52 CAD**: pocket to the skin inner surface, the stand socket, the keel, other gear voids, and
     the outer skin outside the band.
   - The builder prints the design's **minimum non-band wall and its neighbour**, per hand.
2. **Controls.** Each must read **≤ 0.50** (a real margin of ≥ 0.02 below the limit, not edge noise) and FAIL, on both hands:
   - **K-B20a:** a 0.40-wide groove void parallel to the outboard pocket wall, 0.40 from it. Expected 0.40.
   - **K-B20b:** the skin inner surface thinned to leave 0.45 to the pocket. Expected 0.45.
   - **K-B20c:** the pocket shifted toward its nearest non-skin neighbour by (design min − 0.45). Expected 0.45.
   - **K-B19c:** the acute lip, which must fail G-LIP (39.6°).
   - The offset and grown-pocket controls (0.519 / 0.518) are **retired as non-discriminating** (B9 principle), with their values
     recorded.
   - If any of K-B20a/b/c reads > 0.50 or passes, the reader is unsound: **B no-go (Y2 board)**.
3. **Binding at the P1F slice** (airframe builder, one slice of P1F + P2):
   - the deposited wall ≥ **0.45** under the same closed-normal-band rule, on every non-band pair;
   - **G-LIP ≥ 45°** on the deposited lip;
   - the roof datum ≤ 0.04;
   - θ_install;
   - G-LIFT, K-NECK and S-STAND.

   Any of these failing sends B to **no-go (Y2 board)**, with no re-slice. Running these controls on the existing v6 geometry is a
   reader check, not a CAD try; then hand off v6 as final.
