# N13 lead amendment 1 (FINAL RULING on the plan challenge)

Lead, 26 Dec 00:35. Inputs: N13-vote-challenger.md (REJECT R1/R4 as dimensioned), N13-vote-critic.md (AMEND), N13-vote-defender.md
(AMEND), N13-lead-ruling.md, and `n10_g1_geom.py` (`LEG`, `SPIG`, `NOSE`, `NTL`, `paddle_outline` L192–202, `lower_leg` L308–353,
`mouth_outline` with `DEP_FORE`/`DEP_WING` in the n11 d9 copy). Units are mm at 1:200 in the body frame. This file amends the ruling;
anything not named here stands. Nothing in it lowers a ruled threshold after a trial: every change is set before any N13 part exists.

## A0. What the votes proved, and one more defect the lead found

1. **All three are right on the envelope (challenger C01 wins).** For a captured head, on every capture axis:
   `D_outer ≥ D_throat + 2(0.20 + e) + 2g + 2t`, with e = worst radial head-to-throat offset, g = running gap and t = wall.
   - At CAD values (g = e = 0.15, t = 0.52) this gives **3.84 W / 3.79 B**.
   - At deposited floors (g 0.12, t 0.45, e = 0) it gives **3.34 / 3.29**.
   - R1's "OD 2.85/2.80 over the chamber" is withdrawn. Those values now apply only to the **visible** bore section (R1.2 bore wall
     (2.85 − 1.80)/2 = 0.525 still passes).
2. **The ruling's assembly is impossible (lead, new).** It says "drop the lower's head into the tube from the top". The N12 lower is
   one part (`paddle_outline`):
   - the tail is up to 6.2 long;
   - the boss carries the eye;
   - the bar is 1.60 wide;
   - it also carries the V-links, the BTA and, on B, the drag strap.

   None of that passes a Ø1.80 throat, and a head larger than the throat cannot enter from below. **The rod must be a separate
   part** (A1.1).
3. **The W socket is in the wing (P2; `DEP_WING`). P1F hosts only the N, BR and BL sockets.** A hidden W chamber would reopen P2.
   After the N11 slicer-coupling history (C05-WSKIN-3…11), P2 stays byte-identical. So the W chamber is a visible top block (A1.3).
4. **The ±3.0° yaw was not tied to anything visible (challenger C03).** A round or short head in a ≤ 2.85 tube yaws 8.05° W / 8.29° B.
   The limit is restated as a visible displacement (A1.4).

## A1. Mechanism, re-dimensioned (replaces R1.1–R1.4)

### A1.1 Two-piece lower, with the rod printed upright

- **Oleo rod (alloy, new part, one per main).**
  - The round piston is **Ø1.50 W / Ø1.45 B** over its whole exposed-plus-stroke length.
  - The integral head is at the top, and the rod is **printed head-down**:
    - the head's top face (the compression land) is the first layer, which makes it flat and gives it the datum;
    - the rod grows upward with no overhang.
  - Foot spigot: Ø1.00 with a 0.30 D-flat (it keys yaw to the paddle), 1.20 long, and a 0.30 glue-relief groove.
  - This removes challenger C01 counterexample 2 (the bed-clipped horizontal rod, aspect 1.30/1.23). `z_ax` is no longer used for
    the piston.
- **Paddle lower (alloy, the N12 part minus the rod).**
  - It keeps the eye, boss, tail and stop pads (r8, `MG_PAD_D* = 0`), and the print orientation (`lower_leg` bed rule), so G-FREE
    and G-R carry.
  - Bar top: a keyed Ø1.00 + 0.10 socket with a D-flat, matched to the spigot.
  - The glue joint is at the foot (Z 5.40). That is **2.27 W / 2.13 B** below the lowest running bore face at full compression,
    which satisfies G-GLUE-SEP (≥ 0.50).
- **V torque links (W, B): removed** from the lowers (disclosed). They cannot stay attached to the cylinder over a 2.4–2.7 stroke. The
  critic and the defender both prefer clean chrome to a link that ends in air.
- **BTA:** the root is re-homed from the rod (gland − 0.95) to the paddle bar at ≤ foot + 0.40. The tip is unchanged.
- **B drag strap:** one bounded re-home try onto the B tube (root at Z ≥ gland + 0.40; belly end at `skin.plane` − 0.20, as now).
  - It must print support-free in the tube's print frame (no unsupported down-facing surface steeper than 50° from vertical) and
    pass ≥ 0.45 walls.
  - If it fails, delete the strap (disclosed).
  - It may **never** stay on a moving part: an extended strap would end 2.60 below the belly.
- **Assembly order** (README, assembly card):
  1. Rod down through the tube from the top.
  2. Glue the foot spigot into the paddle.
  3. Glue the cap.
  4. Glue the bogie halves around the eye as in N12.

  There are no loose parts in operation. Disclose 4 rods and 4 caps as new glued parts.

### A1.2 Head and chamber

Formula from A0.1, with g_CAD = e = 0.15 and t_CAD = 0.52:

| | Throat | Head across the capture axis | Chamber inner | Chamber outer (CAD) |
|---|---|---|---|---|
| W | 1.80 | **2.50** | 2.80 | **≥ 3.84** |
| B | 1.75 | **2.45** | 2.75 | **≥ 3.79** |

- The head's long dimension is set by A1.4: head half-length b ≥ g_max / tan θ_max.
- The extension stop is the head underside on a flat throat ledge. The ledge is the tube's internal floor, printed up-facing, so it
  needs no support.
- Head thickness ≥ 0.60.

### A1.3 Where the chamber goes

- **B: hidden in the P1F receiver.**
  - The visible tube runs from the gland (**Z 7.527**) to the belly skin (Z ≈ 10.32) at **OD ≤ 2.80** and bore 1.75.
  - Above skin + 0.30 the tube steps out to the chamber section, which is inside P1F.
  - L_B ≥ 3.95 (or larger if G-EXTEND or G-TILT needs it). Head bottom at extension is at about Z 11.5; compressed head top
    (= cap underside) at about 14.5; cap spigot engagement 0.80; tip gap 0.15. **Pocket roof ≤ Z 15.6.**
  - A shoulder flange at the skin covers the enlarged mouth, as N12's shoulder hull did (`SHOULDER_M` 0.30, `SKIN_GAP` 0.10). The
    flange is white on white.
- **W: a visible main-fitting block** at the top of the W leg, just under the wing (the wing host stays untouched; A0.3).
  - Lower part: from the gland **Z 7.674** up to **Z ≥ 13.3** (≥ 5.6 of the 10.20 visible), at **OD ≤ 2.85**, round.
  - Upper block: from Z 13.3 to the land (17.875), **≤ 3.90 across body Y and ≤ 4.10 along body X** (round or a rounded rectangle),
    with a 45° up-facing transition. That transition prints support-free with the gland on the bed.
  - With the head track inside this block, L_W comes out at about **6.0** (≥ 3.85 required). This closes critic R1.2 and
    challenger C03 tilt for W, since 2g/L ≈ 2.9°.
  - **The block needs the critic's likeness call.** Before the G1W slice, the critic judges the W block at the owner camera and a
    beam-side crop, against the real main fitting (APP2_EKSFO, TO3_A6EDC). If the critic rules it a toy cue, go to F5 (A6).

### A1.4 Yaw, restated as visible displacement (replaces R3 "≤ ±3.0°")

- The rule: free yaw at the maximum deposited gap, with eccentric play at every stroke band, moves the outermost tyre centre of the
  bogie by **≤ 0.80** (≈ 4 px at the owner camera).
- So θ_max = asin(0.80 / r_end), where r_end is the maximum horizontal distance from the leg axis to any tyre centre in the CAD. The
  builder prints r_end; expect about 10.6 B (θ ≈ 4.3°) and about 7.1 W (θ ≈ 6.4°).
- The yaw comes from the head bar in the chamber; no external key is used.
- Control: a round head of the same width must FAIL yaw while keeping its stroke (challenger C03).
- README: "set a bogie straight by hand if it is knocked; friction holds it, and gravity has no yaw component".

### A1.5 Cocking (R3; critic R3 accepted)

- Tilt is atan((g₁ + g₂)/L) at the actual opposed land extrema and must be **≤ 4.5°**.
- **BOGIE-DIR and G-STOP are re-run at both cocked extremes**:
  - BLG ≥ +0.5° world (front-low or level);
  - WLG within **[+5.0°, +12.0°]** world.
- Controls: half-L, and an over-wide guide (+0.10 per side).

## A2. Body receivers in P1F (replaces R4's Ø3.00; challenger C04 accepted)

- **Pocket** = the accepted B tube chamber section offset **0.10 per side**, with **0.15** at the tip.
  - Expected size: about (head length + 0.30 + 1.04 + 0.20) × **3.99**, rounded rectangle, by ≤ 5.3 deep from the skin.
  - The builder hands off the exact section from the B screen.
- **Mounting key:** one asymmetric 0.60 × 0.60 key on the inboard-aft side. Wrong hand and 180° must each show **≥ 0.30**
  interference before seating (G-INSTALL).
- **Locality box (an explicit, measured exception):**
  - **socket axis ± 3.6** along the pocket's long axis and **± 2.5** across it, **Z 7.0–16.0**;
  - nose box withdrawn (A4).

  Controls:
  - K-BUMP2 outside the boxes must FAIL;
  - a 0.50 × 0.50 through-hole planted in the outer skin **inside** a box but outside the swept pocket void must FAIL. The interior
    mask is the swept void, not the box.
- **Walls ≥ 0.45 deposited** to every neighbour on both hands (wing and spar sockets, belly skin, bay walls, stand socket).
  - Roofs and bridges are judged in P1F print coordinates.
  - Bridges need ≥ 0.03 end overlap.
  - No support inside the running chamber.
- **Stop rule:** if the envelope does not fit the box or the walls, stop **before** slicing and go to F3. Do not trim the keeper.
- **Stand socket:** bind the installed stand-socket stock to N12 at packed P1F (challenger C06).
  - If the perimeter paths differ, re-run S-AXIS, PEG-FIT and G-LIFT on the new deposits.
  - Control: a 0.10 inward bead plant at the rear non-rib gap must FAIL.

## A3. Strokes and stand (amends R2 and R6; critic R2 option (b) and challenger C02 merged)

- **W 2.70 ± 0.15.**
- **B target 2.40, accepted deposited band 2.25–2.50** on unchanged s4a.
  - S-HEIGHT is computed over every reachable slide, pivot, tilt and yaw state, with both CGs, and must be ≥ 40.50.
  - A B deposit in 2.50–2.55 is eligible only with the R6 +0.50 column and its full re-run.
  - Control: B 2.55 on unchanged s4a must FAIL (axial-only 40.456).
- R2's text is corrected per defender R2. The B residual to the photos is **0.29–0.81** nominal (≈ 1.4–4.0 px), disclosed per hand
  from the final registered picks, not as a single "0.3–0.4".
- **F3 floor is 2.25** (all three votes): 2.10 → 10.27 px and gap 3.378, which fails G-VIS-OWNER.

## A4. Nose: F2 now (amends R5)

- **The nose stays N12 static** (the N12 nose assembly mesh is bound by hash). It is outside the owner crop (0 px), it would need a
  third receiver in the single P1F slice, and R5 misnamed the parts: `cyl` 1.70 is the white barrel, `pis` 1.12 the chrome, and
  NTL reaches s 4.28 > s_gland 3.41.
- Disclose: "four main oleos extend; the nose leg remains N12 static (≈ 2.88 short of lift-off extension)".
- Nose-axis stroke and guide gates are **N/A**, not PASS.
- Next-cycle spec, recorded now so that it is not lost:
  - chrome Ø1.12–1.20;
  - visible barrel ≤ 2.50;
  - NTL s_max ≤ 3.30 or the upper arm omitted.

## A5. Gates (amends R7; every listed control must FAIL)

| Gate | Change |
|---|---|
| **G-VIS-OWNER** | • Locked camera and crop; datums fixed to the wing and belly.<br>• Hub drop W ≥ 12 px and 2.55–2.85; B ≥ 10.5 px and 2.25–2.50; BLG rear tyre to belly ≥ 3.50 (3D).<br>• **Bare 3D piston** from the gland plane to the paddle bar top: **W ≥ 4.10, B ≥ 3.70** (N12 1.67/1.93).<br>• **Rendered un-occluded alloy** above the near-tyre rim along the leg: **W ≥ 12 px, B ≥ 10 px**.<br>• **Visible OD** below the skin ≤ 2.85 W (block per A1.3) / ≤ 2.80 B.<br>• **G-OLEO-ROUND** (challenger C01) on the deposited exposed rod over ≥ 1.0 contiguous mm: extrema ratio ≤ 1.05, Ø 1.35–1.65.<br>Controls: N12; zero travel plus a camera change; a +1.70 W / +1.50 B stroke (must fail the bare-piston clause); a Ø3.50 B barrel; the N12 oval; a 1.60 × 1.20 oval rotated 45°. |
| **G-PHOTO-POS** | • Report all 8 signed residuals.<br>• **Mean absolute ≤ 0.80** and **mean-absolute improvement ≥ 2.0** against N12, with **no per-hand absolute regression**.<br>• Plus the APP2_EKSFO local-datum pivot drop below the belly CL: **7.49 W / 7.91 B ± 0.80** (critic).<br>• Unknown picks stay unknown.<br>Controls: N12; a +1.55 stroke; four +1.6 and four −1.6 (cancelling). |
| **G-EXTEND** | • ≥ 2.0 at μ 0.40, swept from table release to each stop (−1.0° to hang + 0.5°), all four hands, guide extrema, actual minimum land separation (challenger C07-1).<br>• Called a **digital screen**; no claim of measured breakaway.<br>Controls: 0.90 B guide; **CG shifted toward −body X**, sized so the control reads ≤ 1.8 (print the offset). |
| **G-SEAT-SEQ** | • Unilateral contact solve (challenger C07-2): a stuck axial state is allowed only with a positive bogie-levelling escape.<br>• Reject any terminal equilibrium with residual > 0.010 on **each** slider.<br>• T-STANCE: 22 tyres ≤ 0.0185, pitch ≤ 0.05°, roll ≤ 0.01°.<br>Controls: locked hang; +0.08 residual; +0.08 cap spacer; ± 0.020 opposed B pair (roll 0.083°). |
| **G-SEAT-LOAD** | Backed, normally opposed stock within 0.010 of the seated plane, ≥ 1.01 mm² per B.<br>Controls: 0.875 land; a 4.5°-canted cap of equal projected area. |
| **G-WALL-S / G-RETAIN / G-GLUE-SEP** | • ≥ 0.12 on the unloaded centred path over the full sweep; loaded sweep with only the named bearing contacts.<br>• Capture ≥ 0.20 per side at worst e; 0.10 N load path.<br>• Glue faces ≥ 0.50 from running faces.<br>Controls (challenger C07-3): 0.10 intrusion between reader stations; both ledges removed; a disconnected cap; 0.10 internal glue flash toward the guide. |
| **G-ATTACH** (new) | At full extension, no feature on a moving part ends within 0.30 of where it met a fixed part at compression.<br>Control: the N12 lower with its V-links and B strap (2.95 / 2.60 gaps) must FAIL. |
| **G-LIFT** | Reader is **v4d**, not v4b (challenger C07-5): endpoints ≥ 0.300 per hand over the full angle and slide; plus an intermediate-stroke control ≤ 0.250. |
| **G-TAILSTRIKE** | Unchanged; the 12.25° extended control at its exact value. If it does not fail, record a broken control and do not substitute. |
| **Baseline rule** (defender R7, challenger C07-4) | N12 is the **failing** baseline for travel, visibility, photo and z-fight gates, and the **passing** baseline for re-runs and locality. |

## A6. Fallbacks (replaces R10)

- **F0:** this amendment in full.
- **F1:** hand-set. Only G-EXTEND may miss, and every other gate must pass, including automatic table return.
  - Manual pull ≤ 0.05 N in the declared friction model, labelled on all four.
  - The captive keeper and both stops remain.
  - F1 is never reported as a G-EXTEND PASS.
- **F2:** the nose stays static. Already invoked (A4).
- **F3:** B gets the largest stroke that fits with L ≥ 3.40, **floor 2.25**. Below that: no-go, with a W-only before/after for the
  owner. Never reported as complete.
- **F4:** W fails. Measured no-go.
- **F5 (new, W block rejected by the critic):** one bounded try at a W block ≤ 3.60 × 3.80 with e reduced by a centring 45° ledge, keeping
  every A1.2 floor at deposit. If that fails, return to the lead for a P2-receiver ruling (byte-identity of P2 outside its boxes,
  same G-REROUTE). This is not an automatic step.

## A7. Blend z-fighting (replaces R8's delete rule; critic R8 and challenger C08)

- **Primary method:** split the white display triangles on the actual colour-overlap polygons and delete only the covered sub-faces.
  New vertices lie on the old triangles; no existing vertex moves.
- **Gate:**
  - exposed white union loss ≤ 1e-6 mm² per patch;
  - coincident area 0 for **either** normal sign;
  - Hausdorff(print, display union) = 0.000;
  - zero differing target pixels in both depth-jitter modes over the title, fin, "380", both visible cowls and aft-charcoal.
- **Controls:** a partial triangle (the R8 "nonzero overlap → delete" rule must fail coverage); a reversed-normal overlap; cee0dadf.
- **Fallback:** a +0.02 outward offset on the display colour shells plus clip_start ≥ 1 mm, with patch outlines compared. Disclosed.
- **Kit-match** counts the **actual N13 packed manifest** (N/N), not 115.

## A8. Caps (R9 stands; defender and challenger accounting accepted)

- Count from packed headers and slot maps, including purge and preparation.
- Report the kit both with and without C1.
- Name the 4 rods and 4 caps in the assembly and cost disclosure.
- G1W + G1A + P0 ≤ 4:15 / 48 g / 95.
- P1F ≤ 21:55 / 244 g / 195.
- Kit ≤ 68 h / 920 g / 800 / 4 colours.

## A9. Order (amends R11)

1. **Gear builder 5fe6dcd3, B screen (continuing; box to 01:15).**
   - Re-run it against A1–A3, not R1.
   - Hand-off file `R13/gear/s1/handoff-B.json` with:
     - head section, e, g, chamber and outer section;
     - L, tilt and yaw (with r_end);
     - the stop stack and the no-stall sequence;
     - **the pocket section, key, roof Z and box**.

   A Ø3.00 export or a single image is a negative hand-off.
2. **Fresh airframe builder** (after the hand-off; 90 min): one P1F slice (two B boxes only), A2 gates, the stand only under A3, then
   the kit pack from the final gated bytes.
3. **Display builder** (now): A7.
4. **Gear builder** (in parallel with step 2):
   - W screen and block;
   - critic's A1.3 call **before** the G1W slice;
   - rods, tubes, caps, paddles;
   - G1W, G1A, P0 and C1 slices;
   - deposited gates.
5. **Gear builder:** re-runs, final blend, owner board (N12 against N13, mm and px), R2.6-1 pairs.

Each builder delivers a first artefact or a blocker within 20 minutes. There is no second P1F slice and no third try at any item.
