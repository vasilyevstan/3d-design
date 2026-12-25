# N12 lead amendment 1 (binding): P3 cap, ASM-SWING reader, C1 coupons

Lead, 25 Dec, 15:2x. Evidence:
- `R/n12/air/progress.log` 14:11–15:08;
- `R/n12/air/p3/` (dep-*.log, pix/);
- `R/n12/gear/e1/asm_swing_v2.log`, `asm_swing.v1.log`, `cost_vs_d9.txt`;
- README L94 / L102 (C1 = nine fit and pivot test coupons, optional, 0 changes).

Everything not named here stays as in `N12-lead-ruling.md`.

## A1.1 R4 P3 charcoal starter: ship the full charcoal starter; the P3 plate cap is raised with a reason

**Decision.**
- Ship the candidate P3 (`p3/c/P3.gcode.3mf`): 9:19:33 / 127.13 g / 233 changes.
- The **P3 plate cap** I set in R7 (9:00 / 120 g / 220) is raised to **9:25 / 128.0 g / 235 changes**.
- The kit caps of **68 h / 920 g / 800 changes / 4 colours** are unchanged.
- The N11 white starter is **not** the default. It falls back to the conditions in A1.1 / fallback below.

**Reason.**
1. The white stem is the one visible toy cue the critic flagged at the N11 final, and its measured penalty is large:
   - N11 shows 1155 white px at engine-ams;
   - the candidate shows 0;
   - all four controls behave correctly.
2. The cost is small against the kit caps:
   - +31:50 is 0.98 % of the kit time;
   - +8.94 g is 1.3 % of the mass;
   - +19 changes is 2.8 %.
   - Kit totals become about **54.43 h / 684.7 g / 686 changes** against 68 / 920 / 800. Headroom stays 13.6 h / 235 g / 114.
3. The "top k layers" option is rejected:
   - The starter prints tip-down, so the visible end is the Z 0 disc. A partial band would be charcoal tip + white band +
     charcoal spinner. That adds a white ring on the stem side at oblique cameras and gives more changes per layer, not fewer.
   - At about 0.43 g per two-colour layer, the plate cap would also limit it to about 4 layers.
   - It needs a new split, render and slice, all for a worse look.
4. The plate cap existed to bound the re-slice, not to protect the owner's print limits. Raising it by 25 min / 8 g / 15 changes
   is a ruled cost change, not a silent one.

**Gates (unchanged from R4, already run).**
- **G-START-DEP:** land 1.3470 ≥ 1.30; overlap 0.7661 ≥ 0.70; continuity 1.1981.
- **G-START-PIX:** 0 white px at engine-ams and the starboard mirror.
- **Controls that must FAIL:**
  - N11 (1155 px);
  - revert-InL (576 px);
  - bare-trim plants (DEP 0 / 0).

**Disclosure.** The pixel clause is vacuous for OutL, which is occluded at both cameras. That is acceptable because OutL is
identical to the other three starters (same part, same colour assignment). The builder states this line in the report.

**Added check (one look, no gate loop).** One lit matched crop at engine-ams, N11 vs candidate, goes to the critic (defender D08):
- if the critic calls it a dowel rather than a spinner tip, the disclosure in R4 applies (optional flush snip);
- either way it ships.

**CAPS gate.**
- P3 ≤ 9:25 / 128.0 g / 235.
- Kit ≤ 68 h / 920 g / 800 / 4.
- Control: a planted P3 at 128.5 g must FAIL the plate cap.

**Fallback.** Pack the N11 P3 bytes (`f92c1c5f…`) with the white stem disclosed, plus the snip note, only if:
- the packed kit fails a kit cap; or
- the candidate P3 fails a re-read in the pack.

## A1.2 R2.3 swing: ASM-SWING v2 is the official reader; v1 is withdrawn

**Decision.** ASM-SWING **v1 is withdrawn.** A gate that fails the accepted N11 d9 deposits (1.78e-5 … 3.1e-6 mm²) on the same
physics is broken.

v1 applies one fixed seat throw (the stop-seat value) at every angle. Where the deposited bore is closer, that drives the pin
into the bore wall:
- BL: 0.1077 applied against 0.0950 available at +1.9°;
- maximum overlap 1.31e-3 mm², at the bearing only.

A free-swinging bogie rests on its pin at first bore contact along the load resultant. That is v2's per-angle G-SEAT solve.

**v2 is accepted** for G-FREE / asm swing on all four hands, with its thresholds (≤ 1e-6 mm²) and these controls, which all FAIL
correctly:
- (a) 0.30 aft: 0.33 mm²;
- (b) old fixed seat 0.146: 1.6–2.2e-2 mm²;
- (c) Y ±0.30: 12.7 mm².

The centred mode reads **0.00** on all hands.

**One condition, closing the solver-absorption hole.** The solved-seat maxima (9.87e-7 … 1.00e-6) sit at the solver's
contact tolerance. A first contact that is not on the bearing would be "solved away" instead of failing. So v2 must also:
- **(i)** report, at every angle, where the first contact of the throw solve is. Required: **on the pin/bore bearing,
  |r − r_bore| ≤ 0.05 from the pin axis, at 100 % of angles**. Any off-bearing first contact FAILs.
- **(ii)** pass control **K-BUMP-SWING**:
  - plant a 0.10 mm bump on the BL leg cheek in the swept path at ≥ 0.50 from the bearing (e.g. at the +1.9° witness radius
    + 0.5);
  - run v2 solved mode on BL only;
  - it must FAIL, by an off-bearing first contact or by overlap > 1e-6.

**Box:** one run of about 10 min, in parallel with the pack. If (ii) does not fail, the reader is not proven, and the
swing gate falls back to the **centred mode alone** (0.00 on all four hands, controls a / c FAIL OK). That is disclosed. No
further reader versions.

**BL 0.1077 throw: no action.** The per-angle throw range on BL is 0.0950–0.1079, a 0.013 mm variation. That is
deposited bore and pin faceting, not interference:
- it is below one 0.05 bead step;
- it is inside the pin/bore play;
- the hang seat equals G-SEAT (0.10769);
- 0 jammed angles.

The bogie rises at most 0.013 mm over the swing. That is not visible, and the gravity margin (G-R 3.93) is unaffected. Report the
number; do not change the part.

## A1.3 C1 coupons: carry the N12 pad coupons; BYTE-ID excludes C1

**Decision.** C1 ships the **N12 rebuild** (sha `34a4aae2afad…`, 0.373 h / 1.78 g / 0 changes). The kit-b18 C1 bytes are not
used.

C1 exists to let the owner test-print the fit and pivot features before the body. Coupons carrying the B14 pads would test a stop
that the kit no longer has. That is misleading evidence and a regression of the proof plate's purpose. The cost difference is
−0.003 h / −0.01 g.

**BYTE-ID scope.** **P1F, P1A and P2** must be byte-identical to kit-b18 (`669ed9a8…`, `39acff1c…`, `bf56fa76…`); the
control is one flipped byte. C1 joins G1W, G1A, P0, P3 and STAND in the rebuilt set.

**New gate C1-MATCH.**
- **Pad clause:** each of the 4 pad coupons' pad region equals the N12 G1W / G1A bogie pad mesh (one-sided Hausdorff
  ≤ 1e-4 mm, both directions).
- **Rest clause:** the other 5 coupons equal the kit-b18 C1 meshes (Hausdorff ≤ 1e-4).
- **Controls that must FAIL:**
  - the kit-b18 C1 on the pad clause (the B14 pad differs by mm-scale stock);
  - one coupon shifted 0.05 on the rest clause.

**Correction to R7.** R7's BYTE-ID row listed "P1F, P1A, P2, C1". It now reads **"P1F, P1A, P2"**, with C1 covered by C1-MATCH.

## A1.4 Pack go / no-go

The pack may proceed at about 15:45 with:
- P3 = candidate charcoal;
- C1 = N12;
- G1W, G1A, P0 from e1;
- STAND s4a.

**Acceptance still requires all of:**
- S-STAND (world, full swing);
- G-LIFT v4;
- A1.2 (i) / (ii);
- C1-MATCH;
- G-TAILSTRIKE on the packed deposit (≥ +2.00; the pre-pack minimum was +2.2689);
- the owner board.

If S-STAND or G-LIFT fails, apply the R8 stand fallbacks. The bogie and P3 decisions above do not reopen.
