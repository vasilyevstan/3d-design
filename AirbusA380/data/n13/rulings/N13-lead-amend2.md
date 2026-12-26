# N13 lead amendment 2: B receiver height and B yaw

Lead, 26 Dec 01:00. Inputs: N13-gear-s1.md (the B screen ran against R1 before amend1 reached the builder), N13-lead-amend1.md. This
amendment covers exactly the two blockers. Everything else in R1–R11 and amend1 stands. Units are mm at 1:200 in the body frame.

**F3 is NOT confirmed.** F3 fired because the receiver broke the locality box I drew (Z 7–16), not because of any mechanism gate or wall
gate. The screen passes every mechanism gate at L 4.60, and N12 fails each one with all 13 controls OK. The receiver walls pass on both
hands: 0.483 to the skin and 4.90 to the roof.

The box is a scope that proves nothing changes outside the item; it is not a quality threshold. Re-drawing it around a measured,
walled, hidden pocket fixes the datum the gate measures. The 0.45 walls, G-REROUTE, K-BUMP2 and the in-box hole control all stay.

## B1. Yaw: the free yaw is what the stand shows, so it must be bounded mechanically

1. **Why it matters (lead, new).**
   - The G-EXTEND worst case puts the moving CG off the leg axis at e_xy = (−0.694, +0.589).
   - At 10° nose-up, gravity in the body frame has a +X component of g·sin 10°.
   - Its yaw moment about the leg axis, m·g·sin10°·e_y = 0.988e-3 × 9.81 × 0.174 × 0.589 ≈ **0.99 mN·mm**, drives the bogie toward
     one yaw stop. It does not hold it centred.
   - So the free yaw is what the stand displays, the bogie cannot simply be set straight by hand, and a "hand-set yaw" fallback is
     rejected.
2. **Limit.** Amend1 A1.4 stands: the outermost tyre centre may move ≤ 0.80 (≈ 4 px at the owner camera).
   - θ_max = asin(0.80 / r_end), where r_end is the largest horizontal distance from the leg axis to a B tyre centre at the
     hang pose. The builder prints r_end; the estimate is 10.6, giving θ_max ≈ 4.33°.
   - The budget is θ_free + θ_install ≤ θ_max.
3. **Install yaw.** This is the tube-in-pocket yaw at glue time, with 0.10 per side clearance.
   - The tube's **inboard long flat is the datum face**. Assembly: press the tube inboard against the pocket's inboard flat while the
     glue sets (README, assembly card).
   - θ_install is the deposited flatness of the two flats over the contact length, read on both slices. Budget **≤ 0.60°**.
   - Without the datum, 0.10 over a ≈ 3.0 lever gives ≈ 1.9°.
4. **Head: a long rounded rectangle along body X** (replaces the double-D, whose arc corners give a lever of only 1.025).
   - Width across Y is 1.60 (flats), corner radius r_c ≤ 0.20, height ≥ 0.60.
   - The capture stays across X: (2a − 1.75)/2 − e ≥ 0.20.
   - Size the half-length a so that, at the maximum deposited gap **0.18**:
     **(a − r_c)·sin θ_free + (0.80 − r_c)·cos θ_free + r_c ≤ 0.80 + 0.18**, with θ_free = θ_max − θ_install.
   - Use the same exact convex-fit reader as s1.
   - Estimate (r_end 10.6): θ_free ≤ 3.73°, so a ≥ 2.97. The head is **≈ 5.94 × 1.60**.
   - The rest follows:

     | Section | Size |
     |---|---|
     | Chamber | (2a + 0.30) × 1.90 |
     | Tube long section (walls 0.52) | (2a + 1.34) × 2.94 |
     | Pocket | (2a + 1.54) × 3.14, i.e. ≈ 7.48 × 3.14, half-length ≈ 3.74 in X |

5. **Gates.** G-YAW now uses the A1.4 law and adds install yaw. The controls must FAIL:
   - the s1 double-D 2.60 × 1.60 head (±10.9°);
   - a round head;
   - the long head with its datum flat removed (tube-in-pocket yaw added at full 0.10 clearance).

   G-RETAIN, G-EXTEND, G-SEAT-SEQ and G-SEAT-LOAD are re-run with the new head's mass and land. A symmetric head adds no e_y; print
   the new CG.

## B2. Receiver height and locality box (replaces the R4 box and amend1 A2's ±3.6)

1. **Hidden flares.**
   - Below the skin the tube stays exactly as in s1: OD 2.80, bore 1.75, gland Z 7.527, collar 3.40 × 0.35.
   - Every transition to the long section is hidden. It starts at **≥ skin + 0.30** (skin Z 10.62 on the axis, so Z ≥ 10.92).
   - It rises at **≥ 45° in P1F print coordinates**, judged in the print frame and not the body frame (challenger C04).
   - The pocket mouth in the skin therefore stays the s1 Ø3.00, and the shoulder flange covers it as in amend1 A1.3.
2. **The chamber floor rises to where the full long section exists.**
   - The 45° flare from r 1.50 to ≈ 3.74 needs ≈ 2.24, so the pocket reaches full length at Z ≈ 13.16 and the chamber floor sits at
     **≈ 13.2–13.8** (it was 12.427).
   - L grows to **≈ 5.4–6.0**, measured between land centres; the s1 depth law s + L + 0.90 is accepted. That helps G-TILT
     (2 × 0.18 / 5.4 → 3.8°) and G-EXTEND.
   - Compression land ≈ 16.2–16.8; eaves ≈ 17.8–18.4; gable ridge ≈ 19.4–19.9.
3. **Spare length for G-TILT.** The pocket is sized for **L_max = L + 0.40**. Then, if the deposited running gap reads above 0.18,
   the gear builder can lengthen the tube for G-TILT without a second P1F slice. The tip gap is ≥ 0.15 at L_max, so it is ≥ 0.55 at
   nominal.
4. **Axial datum of the tube.** The datum is the tube flare seated on the pocket flare (pushed home) or a named flat step, with its
   deposited position read on the P1F and G1 slices. The table datum, pivot Z 3.500 ± 0.020, is computed from that seat.
5. **New locality box, per B hand.**
   - Centred on the leg axis (X 184.875, Y ±13.160).
   - **X ± 4.5** (pocket half-length + ≥ 0.60), **Y ± 2.5**, **Z 7.0–20.5** (ridge + ≥ 0.6).
   - No other box. The nose stays F2.
6. **Binding limits inside the box.**
   - Walls ≥ 0.45 **deposited** to every neighbour on both hands, including the belly skin (s1 CAD 0.483 has only 0.033 margin, so
     read it on the slice), the wing/spar sockets, the bay walls and the stand socket.
   - No support in the running chamber.
   - Bridges overlap ≥ 0.03 at each end.
   - Controls that must FAIL:
     - K-BUMP2 outside the box;
     - a 0.50 × 0.50 through-hole in the skin inside the box but outside the swept pocket;
     - the pocket offset 0.10 toward its nearest neighbour (wall gate);
     - the s1 pocket for the new head (fit).
   - N12-P1F must PASS locality.
7. **Order.**
   1. The gear builder re-runs s1 on B1 and B2, with one bounded try. The box is 01:45, and the file is
      `R13/gear/s1/handoff-B.json` (r_end, a, θ_free, θ_install, chamber floor, L, L_max, datum, pocket solid, box).
   2. The airframe builder slices P1F once.

## B3. Ordered fallbacks for these two items (one try each; no further box edits)

- **Y2 (walls limit a).** The largest a whose pocket passes the deposited walls, with the long axis turned to the direction with the
  most wall (body X ± up to 30°).
  - If θ_free + θ_install ≤ θ_max: proceed.
  - Otherwise: **no-go for B**. The owner gets a board (N12 against W-only, and the B yaw at its stop rendered at the owner camera)
    and chooses. It is never reported as complete.
- **Z2 (the ridge needs to go above 20.5 or the roof wall falls below 0.45).** Use a flat-roofed bridged pocket judged in P1F print
  coordinates (overlap ≥ 0.03, ≤ 3.14 span), which lowers the top by ≈ 1.57. If that still fails: F3 with the floor at 2.25 (amend1 A3).
- Amend1 F1, F2, F4 and F5 are unchanged.

## B4. Cost and caps

- P1F stays ≤ 21:55 / 244 g / 195. The new pocket is hidden void inside solid stock, so mass falls slightly.
- G1 tube and rod mass rises by ≈ 0.02–0.04 g per B, which is inside the 4:15 / 48 g / 95 gear-plate cap.

---

## B5. A7 display set: ruling after the two bounded tries (01:15; input N13-display.md)

**Ruling: (b), conditional on one evaluation step. (c) is rejected; (a) is the fallback.**

1. **Why (b).**
   - The R10/A6 stop rule allows no third geometry try.
   - A7 already names the +0.02 offset with clip_start ≥ 1 mm, disclosed, as the fallback. This is that fallback.
   - The evidence on run6:
     - derivation PASS (Stand 0 / Table 0), with both derivation controls caught;
     - print collection identical (58/57);
     - z-fight faces 529,666 → 247 (Stand) and 245 (Table), down 99.95 %;
     - critic % 59–74 → 0.0–0.1.

   **G-NO-ZFIGHT stays as written** and is reported as **FAIL 247/245, disclosed**. It is not relabelled PASS.
2. **Why not (c).**
   - It is a third try with a new method (manifold3d on display shells whose manifold state is unknown).
   - The split's root cause, a corner-index mismatch, is not found.
   - (c) is recorded as the next-cycle candidate, with A7's exact-split gates unchanged.
3. **The one missing evaluation is not a new try.**
   - The run6 renders used clip_start 0.010/0.012 mm. That is not the fallback's clip_start ≥ 1 mm, so they cannot judge it: run6 9193 px against N12 9096 px is depth-precision noise.
   - Re-render N12 and run6 at the owner camera with the A7 masks: title, fin, "380", both visible cowls and aft-charcoal. Use both
     depth-jitter modes (**clip_start 1.0 vs 1.2 mm**), with the saved viewports and camera set to clip_start 1.0 mm.
   - **Gate G-ZF-MASK:** run6 shows **0 differing pixels inside the masks** in both modes.
   - **Negative control:** N12 (cee0dadf) at the same settings must show **> 0** inside the masks. If N12 reads 0, the gate is blind,
     and the result is (a).
   - Also print the residual 247 faces by pair and area (nacelle −1 white/−3 alloy, N-wheel alloy/charcoal, MD_FLOOR edges), with
     their pixels inside and outside the masks.
4. **Result.**
   - **G-ZF-MASK PASS** with the control failing: ship the run6 offset display set in the N13 blend.
   - Re-run kit-match on the actual N13 packed manifest (A7).
   - Disclose in README/REVIEW: "display copies offset +0.02/+0.04 mm outward; 247/245 coincident residual faces (listed), not in
     the owner-camera colour regions; print meshes unchanged."
   - **Otherwise: (a).** Keep the N12 display set and disclose the viewport streaks for the next cycle. Never retune the offset or the
     masks.
5. **Box.** Display builder, 20 min (until 01:35). It must not touch the print collection.

---

## B6. Viewport clip as the fix for the owner's streaks (01:20; input N13-display.md, n13/display/clipm/)

**Ruling: YES, amended.**

- B5 resolved to (a). The N12 display geometry stays, and G-NO-ZFIGHT on the shipped geometry stays **FAIL 529,666, disclosed**.
  The split and the manifold3d boolean (c) are next-cycle items.
- The measured cause of the owner's torn streaks is depth precision. Every 3D view in all 9 saved screens has clip_start 0.01 mm
  (the Blender default 0.01 BU in a 1 BU = 1 mm file).
- With the N12 geometry inside the owner-camera masks, the flicker reader reads:
  - **8,013 px** at 0.01 vs 0.012;
  - **30 px** at 1.0 vs 1.2, about 270× less.

  The crops reproduce the streaks at 0.01 and are clean at 1.0.
- This is a view setting: geometry, prints and other gates are untouched, so it is **not an A7 try**.

1. **Setting (gear builder, final blend).**
   - Every SpaceView3D in every screen: **clip_start 1.0 mm, clip_end 2000 mm**, stated in BU with the file's unit scale.
   - Every camera object: clip_start **1.0**, clip_end 2000, with both clips ≥ 5 mm clear of the nearest and farthest geometry in its
     view.
2. **Gate G-CLIP** on the saved final blend, reopened in a fresh Blender with Load UI on:
   - (i) every view and camera reads back the values above;
   - (ii) every view keeps the whole aircraft and stand inside its clip range;
   - (iii) the flicker reader at the saved clip vs 1.2× it shows **≤ 40 px inside the A7 masks**, about 0.5 % of the as-saved control.
     The pixels are printed per mask, along with the largest connected blob.
3. **Controls.** The pixel threshold is not tuned to the candidate.
   - N12 as saved (cee0dadf), 8,013 px, must FAIL (i) and (iii).
   - A copy of the final blend with one view left at 0.01 must FAIL (i).
   - A reader repeat at the same clip must give **0 px**; otherwise the reader is noise and the gate is void.
4. **Disclosure (README/REVIEW).**
   - "Viewport flicker on the coincident colour patches is suppressed by clip_start 1 mm; the coincident display faces remain (next
     cycle)."
   - Add this owner line: **"If you open with Load UI off or open a new 3D view, set View ▸ Clip Start to 1 mm."**
   - No pass is claimed for G-NO-ZFIGHT.
5. **Fallback.** If (iii) fails, ship the setting anyway: it is never worse than the as-saved 0.01. Report G-CLIP (iii) FAIL with its
   per-mask numbers, and do not retune the threshold.
