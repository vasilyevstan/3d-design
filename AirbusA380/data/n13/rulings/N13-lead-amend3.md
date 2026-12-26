# N13 lead amendment 3: W (wing gear) chamber, after the A9.4 screen try 1 of 2

Lead (successor session), 26 Dec 14:40. Binding inputs: N13-lead-ruling.md, amend1 and amend2 (they stand except where this file names
an item). Screen input: `R13/gear/w/` (handoff-W.json, gate-lines.txt, W-block-dims.md, n13_w_screen.py, 4 STLs). Units: mm at 1:200,
body frame, WR (WL = Y mirror). This file covers **W only**, in the same way amend2 covered B. It changes no B, N, P1F or display item.

## W0. What the screen proves (re-measured by the lead)

The lead re-ran the screen laws independently: shapely reader, Wing-R rays and the gear venv.

| Item | Screen | Lead | Verdict |
|---|---|---|---|
| r_end, θ_max | 5.758, 7.986° | hypot(4.25, 3.885) = 5.758, asin(0.80/5.758) = 7.986° | confirmed |
| T1 free yaw at 0.173 | 9.08° (tyre 0.909) | 9.08° | FAIL confirmed |
| T2 free yaw at 0.183 | 7.98° (tyre 0.799) | 7.98° | PASS by 0.001, no room for any install yaw |
| T1 / T2 tilt | 2.978° / 4.507° | atan(0.346/6.650) = 2.978°, atan(0.366/4.643) = 4.507° | confirmed |
| Skin under the block | Z = 17.865 + 0.0606·dX + 0.3201·dY | rays: 17.16 at (−2.6, −1.7) … 18.59 at (2.6, 1.7); land 17.875 | confirmed |
| Wing upper skin over the W axis | – | 22.47–24.16 over ±2.6 × ±1.7; min 22.61 over ±2.44 × ±1.58 | new |
| v4 socket hole | – | about 2.2 X × ≥ 3.0 Y; roof Z 21.875 (4.00 deep from the land 17.875) | new |
| T1 WL STL | "not watertight, volume −98.65" | `is_watertight` False, volume −98.65 (mirrored without a winding flip) | hand-off defect |

**Root cause: a datum error in amend1 A1.3, not a threshold.**

- A1.3 keeps the whole W chamber and its cap **below the wing skin**, because amend1 A0.3 required P2 to stay byte-identical. That makes the
  stack infeasible for every footprint.
- Even with a zero footprint at the axis, the stack needs
  13.3 + flare + 3.30 (track) + 0.90 (spigot) + 0.52 (slab) = 18.02 + flare, so **≥ 19.04**.
- The skin at the axis is 17.865. The shortfall is ≥ 1.17 at the axis, and 1.98 over T1's footprint.

**BOGIE-DIR(cocked) adds a second, independent no-go below the skin.**

- At the d9 maximum gap of 0.183 per side, the [+5.0°, +12.0°] window allows a cock of 2.448°. That needs **L ≥ 8.56**.
- The base band is 7.448 to 8.406°: seat at pitch 10.25, prod at pitch 9.70.
- L ≥ 8.56 puts the chamber floor at Z ≥ 16.23 and the compression land at Z ≥ 19.53, which is inside the wing.

So the head track must go up into the wing. This is the amend1 F5 "P2-receiver ruling", issued now, before the second try. The design
uses amend2 B1 (long bar head, capture across X, inboard datum flat). amend2 B2's fully hidden flare does not fit:

- the wing is only 4.6–5.4 thick here (lower 17.2–18.6, upper 22.5–24.2);
- a hidden flare plus the stack needs 0.30 + 1.07 + 3.30 + 0.90 + 0.52 + 0.15 = 6.24 above the skin.

The flare therefore stays visible, but short, just under the wing, where it reads as the main fitting / trunnion yoke.

## W1. Geometry (binding; gear builder, `n13_w_screen.py` → `n13_w_t3.py`, then G1W part functions)

### W1.1 Rod, head and chamber

| Item | Value |
|---|---|
| Rod | Ø1.49, printed head-down (amend1 A1.1), foot as amend1 |
| Throat | Ø1.81 (g_CAD 0.16 → printed 0.124 / 0.1555 / 0.183, d9) |
| **Head (bar)** | 3.40 along body X × 1.60 across Y × 0.60, corner r 0.20, 0.12 top relief |
| Chamber | 3.72 × 1.92, corner r 0.36 |
| **Tube outer (block)** | 4.76 X × 2.96 Y, corner r 0.88; walls 0.52 |

- **Capture across X:** (3.40 − 1.81)/2 − 0.183 = **0.612** per side, which is ≥ 0.20.
- **Y is not a capture axis.** The head is 1.60 wide against a 1.81 throat; this is the amend2 B1 precedent.

### W1.2 Yaw (A1.4 law with amend2 B1.2/B1.3)

- θ_free + θ_install ≤ 7.986°.
- θ_free, from the lead's reader at 0.183: 7.189° for the 3.40 head, which moves the tyre 0.721.
- θ_install is the tube-in-pocket yaw.
  - The **inboard long flat is the datum**: the −Y face on WR, the +Y face on WL. Press it against the pocket's inboard flat while the
    glue sets (README assembly card).
  - Read the deposited flatness of both flats over the 3.00 straight length.
  - Budget **≤ 0.60°**.
- Total 7.789° → tyre move **0.780 ≤ 0.80**.
- The foot D-flat clocking is disclosed glue-jig alignment, as for B in amend2 and for N12. It is not a free-yaw term.

### W1.3 Tube in its print frame (gland on the bed, upright; every flare ≥ 45° in this frame)

| Section | Z from | Z to | Notes |
|---|---|---|---|
| Round tube, OD 2.85, bore Ø1.81 | gland 7.674 | flare start **15.684** | 8.01 of the 10.20 visible (A1.3 asked ≥ 5.6) |
| 45° hull to the block | 15.684 | 16.755 | height 1.071 = 2.496 (max outer corner radius) − 1.425 |
| **Chamber floor = flat throat ledge = extension stop** | 16.755 | – | up-facing |
| Head bottom at compression | 19.455 | – | |
| **Compression land (cap underside)** | 20.055 | – | |
| Cap land | – | 20.255 | |
| Groove | 20.255 | 20.555 | |
| Glue band | 20.555 | **20.955** | tube rim |
| Cap slab, 0.52, section = block outer | 20.955 | **21.475** | **cap top = axial datum** |

- **L = 16.755 + 0.24 − 7.914 = 9.081** (land centres).
- Tilt = atan(0.366/9.081) = **2.308°**.
- Cocked band 5.14 … 10.71° world, inside [5.0, 12.0].
- The L margin covers a deposited gap up to **0.194** per side.

### W1.4 P2 W pocket (new; one per wing; airframe builder)

- **Section:** 5.16 X × 3.16 Y, rounded rectangle, corner r 0.98.
  - It is 0.10 per side in Y over the block.
  - It is **0.20 per end in X**, pre-sized for a head up to 3.60 (fallback W-Y), so no second P2 slice is ever needed.
  - It runs from the lower skin up to the **datum step at Z 21.475**.
- **Above the step:** the existing v4 hole (≈ 2.2 × 3.0) stays **unchanged** to its roof at 21.875.
  - The step is therefore two flat pads at the X ends, from |dX| 1.10 to 2.58.
  - Cap contact is **≥ 0.80 per end**; the expected value is 1.28.
  - The pads are bridged, with ≥ 0.03 overlap. **No support may land on a pad**: use a support blocker.
- **Mouth in the lower skin:** the pocket section itself.
  - Visible gap: 0.10 per side in Y and 0.20 per end in X, about 0.5 / 1.0 px at the owner camera (disclosed).
  - The old land ring at 17.875 is removed inside the mouth.
- **Walls ≥ 0.52 CAD / ≥ 0.45 deposited** to every neighbour, on both hands:
  - the upper skin over the pads (expected ≥ 1.0 at a minimum upper skin of 22.47);
  - the v4 roof (unchanged at 0.60–0.73);
  - the spar and any other socket;
  - the lower skin around the mouth.
- **Locality box per W hand.**
  - Centred on the leg axis: X 167.875 ± 3.2, Y ±31.14 ± 2.2, **Z 16.8–22.3**.
  - The upper skin stays outside the box.
  - P2 outside both boxes must be path-identical to kit-b18 P2, layer by layer, with the same G-REROUTE reader as P1F.

### W1.5 Axial datum and stance

- **Datum:** the cap top, pushed home on the two step pads. Use the deposited mean pad Z on the P2 slice.
  - Pad-to-pad spread must be **≤ 0.04**.
  - If the mean is off CAD, move the cap-top CAD by the reading. This is a datum correction, not a try. Re-run the stack and T-STANCE.
- **Table datum:** pivot Z 3.500 ± 0.020, computed from that seat.

### W1.6 Envelope and visibility (amends the W row of amend1 A1.3 and the G-VIS-OWNER "visible OD" clause)

- **Round section:** OD ≤ 2.85 from the gland to **Z ≥ 15.40**, which is stricter than 13.3.
- **Below the skin**, the fitting is ≤ **4.80 X × 3.00 Y**, against A1.3's 4.10 × 3.90.
  - The visible flare-plus-block height is **≤ 2.75** at the lowest skin corner. It was 3.77 for T1's block.
- **What this loses (quantified):** the fitting is 0.66 longer fore-aft than A1.3 allowed, about 3.4 px at 5.11 px/mm. It is 0.94 narrower
  across.
- **Named alternatives:** the A1.3 variant (T1) and T2 stay as named alternatives in `R13/gear/w/` (sha in handoff-W.json).
- **Critic's call:** the critic's likeness call (amend1 A1.3) is still required **before** the G1W slice. It is made at the owner camera and
  a beam-side crop, against APP2_EKSFO and TO3_A6EDC.

## W2. Gates and controls that change (no threshold is lowered; every control must FAIL)

1. **A1.3-STACK → W-STACK.** The stack in W1.3 must close with the cap top at or below the deposited step, and **flare start ≥ 15.40**.
   - The skin-cut clause is replaced by the W1.4 P2 walls, because the datum moved.
   - Controls:
     - rim 0.10 higher at fixed Z_s (slab 0.42);
     - flare 0.10 taller at a fixed start;
     - flare start 15.30;
     - T1 as handed off (the stack exceeds the skin).
2. **G-YAW.** The W1.2 law. Print θ_free, θ_install, tyre move and the all-layer value (INFO; 0.218 → 8.62°).
   - Controls:
     - the T1 head 2.76 × 2.50;
     - a round Ø1.60 head;
     - the bar shortened by 0.40;
     - **the datum flat removed**: the full 0.10 per side tube-in-pocket yaw of about 2.4° is added, giving about 9.6°.
3. **G-RETAIN.** Capture ≥ 0.20 per side on X at worst e **and** at θ_free + tilt, with the shapely reader.
   - Controls: both ledges removed; the cap disconnected; a head 2.20 long (capture 0.012).
4. **G-TILT / BOGIE-DIR(cocked) / G-STOP.** Unchanged laws, re-run at L 9.081. The half-L and over-wide guide controls are unchanged.
5. **G-SEAT-SEQ: fix the broken control. Do not relax it.**
   - **Why it passed.** The control called `seq_min()` with the force at the front tyre (e 3.88) and tested only the self-lock ratio,
     1.423. It never evaluated the gate's **sequence clause** (f_level < f_compress). So it passed on the wrong thing. A legitimate
     ratio above 1 with a seized bogie is a real, robust property, not a defect.
   - **Fix.** Write one function, `gate_seat_seq(design, bogie_state)`, that returns both clauses and their AND. The gate and every
     control call that same function. With `bogie_state = locked` the pivot cannot rotate, so f_level = ∞, the sequence clause fails,
     and the gate FAILS.
   - **Add a second control** for the ratio clause: T3 with L = 1.00, which must FAIL with ratio ≤ 1.
   - Keep the +0.08 cap-spacer T-STANCE control, re-run on the pad datum.
   - Print both clause values on every line.
6. **G-INSTALL-W (new).** θ_install ≤ 0.60° from deposited flatness. Control: a 0.05 bump on the datum flat must FAIL.
7. **P2-LOCAL-W (new; the mirror of amend2 B2.5–B2.6).** Path identity outside the boxes, and the W1.4 walls on the deposit.
   - Controls:
     - K-BUMP in P2 outside the boxes;
     - a 0.50 × 0.50 through-hole in the lower skin inside a box but outside the pocket;
     - the pocket offset 0.10 toward its nearest neighbour;
     - a support tip planted on a datum pad (pad spread > 0.04).
   - N12-P2 must PASS locality.
8. **G-MESH (hand-off).** Every W STL must be watertight with volume > 0 on both hands; WL is mirrored with the winding flipped.
   Control: the T1 WL STL as handed off (−98.65, not watertight) must FAIL.
9. **G-VIS-OWNER(3D).** Bare piston 4.974 ≥ 4.10 (unchanged), plus the W1.6 envelope. The px clauses are unchanged.

## W3. Order: one bounded try, try 2 of 2

1. **Gear builder, 30 min.**
   - Write `n13_w_t3.py`: W1 plus every W2 gate and control.
   - Hand off `R13/gear/w/handoff-W3.json`: section, stack, L, tilt, yaw terms, pocket solid per hand, box, datum pads, and masses/CG.
   - Hand off watertight STLs: tube, cap, rod, and the pocket void.
   - G-EXTEND, G-SEAT-SEQ and G-SEAT-LOAD are re-run with the new head mass. The symmetric head adds no e_y.
2. **Critic, 10 min:** the W1.6 likeness call on the T3 fitting.
3. **Airframe builder:** one P2 slice (the two W boxes only), after the P1F slice. Then W1.4/W2.7 on the deposit, and the deposited pad Z
   (W1.5).
4. **Gear builder:** G1W slice, deposited gates, and the gap/yaw/tilt re-read from G1W.

## W4. Ordered fallbacks (amend1 F1–F5 stand; no third geometry try)

- **W-Y.** G-YAW fails on the deposit (gap > 0.183 or θ_install > 0.60). Lengthen the head to ≤ 3.60, with the outer up to 4.96. This
  fits the pre-sized pocket, so there is no P2 change; it is recomputed, not a new try. Still failing: **F4**.
- **W-L.** G-TILT or BOGIE-DIR fails, which happens if the deposited gap is > 0.194 per side. There is no spare length: **F4**.
- **W-P.** P2 walls or locality fail. **F4**. The box is not widened, and the pocket is never trimmed below W1.1.
- **F5 (critic: toy cue).** Return to the lead. The A1.3 block is proven infeasible (W0), so F5's 3.60 × 3.80 block no longer applies.
- **F1.** Only G-EXTEND misses (expected 4.8–5.0 at L 9.08, so unlikely). Hand-set per amend1.
- **F4.** Measured no-go: W stays N12. The owner board (N12 against the W3 attempt, mm and px) is sent, it is never reported as complete,
  and no static refresh ships (R10).

## W5. Cost against caps (unchanged caps)

| Item | Change | Cap |
|---|---|---|
| G1W per W | about +0.10 g: tube 13.3 tall, cap, rod; G1 within 4:15 / 48 g / 95 | unchanged |
| P2 per wing | pocket minus old hole about −25 mm³, about −0.06 g; time ± < 2 min | unchanged |

- P2 support trees inside the pocket change locally.
- This is **one new P2 slice**. It is a measured exception to A0.3, justified because A0.3 itself made W infeasible.
- Kit ≤ 68 h / 920 g / 800 / 4 colours.
