# N12 lead amendment 2 (binding): swing fallback, C1-MATCH restated, tail-strike reader of record

Lead, 25 Dec 17:3x.

- Evidence: `N12-chal-val.md` C01–C06; `R/n12/conductor-pack/README.txt`; `AirbusA380/scripts/n10/gear/g1/r9/e/srcp/n10_g1_build.py:115–126`.
- Kit of record: `kit-n12.gcode.3mf` `e62fb58e474175e6…` (the conductor re-pack per amend1). Builder pack `23d8e7c3` is superseded and void, because it packed white P3 and d9 C1 against A1.1 and A1.3.
- Everything not named here stays as in the ruling and amend1.

## A2.1 (C04) Swing: the centred-only fallback is confirmed; solved v2 is not evidence

**Decision.** The A1.2 box expired without the bearing-first certificate or K-BUMP-SWING. Per A1.2, the swing gate is therefore
**centred mode only**.

**Evidence of record:**
- Centred residual is **0.00 mm² on WR / WL / BR / BL** across the full swing (−11.25° … stop + 0.5°).
- Controls fail as required:
  - (a) 0.30 aft: 0.327–0.334 mm²;
  - (c) Y ±0.30: 12.6–12.8 mm².
- The stop is seated by the independent deposited reads (C03): G-SEAT throws 0.10946 / 0.10909 / 0.10315 / 0.10769, and hang angles at pitch 10° of W +7.70 / +7.71 and B +1.97 / +2.00 front-low.

**Not claimed:**
- Solved-seat v2 is reported only as an **unverified diagnostic**.
- Its 9.87e-7 … 1.00e-6 figures are not cited as a PASS in README, REVIEW or the ledger.
- v1 stays withdrawn. Its BL 1.31e-3 mm² is a bearing false failure, reproduced by the challenger at radius 1.3437 (bore).
- **No stock is clipped.**

**Disclosed in README / REVIEW (one line each):**
- Off-bearing clearance under the loaded throw (≤ 0.11 mm) is not certified by a reader. The challenger's bounded search found 0
  feasible ≥ 0.50-off-bearing 0.10 mm BL cheek placements that shorten the throw. This is supporting evidence, not a gate.
- Physical proof is the optional C1 free-swing coupons plus P0. The kit is not physically printed.

No further swing readers this round.

## A2.2 (C05) C1-MATCH: restated; the challenger runs it read-only

My A1.3 pad clause was wrong as written. CTL-stop-W/B are built with `pad_extra=0.30`, and CTL-free-W/B with `closed=True`
(`n10_g1_build.py:115–126`), so by design they never equal the production pad. Restated gate:

**C1-MATCH v2.** For each of the 9 C1 coupons, compute the expected mesh from the **production generator** in the e1 source
tree:
- calls `K.params(...)` / `K.half(...)` / `K.lower_leg(...)` / `K.upper_leg(...)`;
- same `stop_trim` (trimW / trimB) and the same env as production G1A (`MG_PAD_DW=0`, `MG_PAD_DB=0`, the r8 path);
- applies **only the one declared modifier** from `parts.json`: `pad_extra 0.30`, `closed True`, `eye_d 2.50`, `eye_cut 1.0`,
  `bta_ext 0.40`, or `tenon_plus 0.10` / the cube cut;
- registers the result with the coupon's own `table` / `fixed` transform.

**Clauses:**
1. **Match.** Packed-source coupon mesh vs expected: two-sided Hausdorff **≤ 1e-4 mm**, sampled on vertices plus triangle and
   edge centres. The region of interest includes the edited pad and stop faces; no region is excluded.
2. **Generator = production.** For W and B, `K.half(K.params(gear, stop_trim))` with no modifier vs the registered production
   G1A bogie half (both material STLs): **≤ 1e-4 mm**, both ways. This ties the coupons to the shipped pad.

**Controls that must FAIL:**
- kit-b18 C1 (`44a9b87e`, B14 pad) on clause 1 for CTL-stop-W/B and CTL-free-W/B;
- any one rest coupon shifted 0.05 mm in body X on clause 1;
- the expected variant generated with the B14 pad deltas on clause 2.

The separate deposited G-STOP / G-FREE outcomes are kept.

**Runner.** I accept the **challenger** running C1-MATCH v2 read-only. It has already registered both mesh sets, and the gear
builder is blocked. Conditions:
- the script and log are saved under `R/n12/chal/c1match/`;
- expected meshes come only from calling the production generator, never hand edits;
- the log prints per-coupon two-way maxima, the modifier used, and the three control results.

**Fallback.** If clause 1 or 2 fails on a coupon whose difference is not explained by its declared modifier, C1 is **dropped
from the kit**. That is allowed because C1 is optional and outside the caps; disclose it. Do not ship b18 C1.

## A2.3 (C06) G-TAILSTRIKE: reader of record

**Decision.**
- The air reader `air/ts/g_tailstrike.py` is **withdrawn** as the gate reader. Its defects:
  - fixed cut 196.255;
  - N11 clouds;
  - no loaded seat offsets;
  - P1F / P1A scope only.
- Its +2.2689 / +2.3290 are recorded as superseded, not as the gate result. No air-reader rework.

**Deposit reader of record.** The challenger's independent packed replay on `e62fb58e`:
- loaded seat offsets applied (BL dx +0.01952 / dz −0.10591);
- the rear tread cut is recomputed for every state (range 196.120–196.141), from the outer tread bead extent;
- 111 pitches × 3 hang offsets.

| State | Δ (mm) | Result |
|---|---|---|
| Worst, 10.25° / −0.5° hang (P1F bed Z 4.52, body X 245.299 / Z 12.675) | **+2.37659** | PASS |
| 11.25° control | +0.67037 | FAIL as required |
| N11 control | −5.468 | FAIL as required |
| +10 mm Z invariance | Δ unchanged | holds |

Scope bound for the other pieces:
- P2 is byte-identical to b18. Its nearest exterior (stabiliser-R-3) sits **≥ 8.806 mm** above the lowest fuselage point at both
  pitch ends, far beyond any CAD-to-deposit deviation (< 0.3 mm).
- P3 has no geometry aft of X 196.0.

These bounds are accepted as the cover for P2 and P3.

**Final-blend reader (required before acceptance).** The gear builder runs `g_tailstrike_n12` on the **FINAL** blend, by sha.
It must:
- read the actual Stand scene objects (posed bogies as placed, all exterior objects of P1F / P1A / P2 / P3);
- recompute the rear outer-tread cut per state;
- cover pitch 9.70–10.25 × hang −0.5 / 0 / +0.5.

Pass:
- **Δ ≥ +2.00** on that reader;
- **|blend − deposit-replay| ≤ 0.20 mm** at the worst state (expected about +0.06, bead extent). A larger gap means one reader
  is wrong: stop and report.

Controls that must FAIL:
- the actual N11 scene (−5.47);
- the final blend reposed at 11.25°.

+10 mm Z invariance must hold to ≤ 1e-3.

Gate result = **min(deposit replay, final blend) ≥ +2.00**, with the witness printed.

## A2.4 Remaining before acceptance (unchanged scope, listed so nothing is lost)

1. A2.2 C1-MATCH v2 PASS, with its 3 controls FAIL OK.
2. A2.3 final-blend tail-strike read with its 2 controls.
3. Pending addendum:
   - G-LIFT v4b with K-NECK;
   - deposited S-STAND over the full swing;
   - the final blend with the **charcoal P3 assigned on its own hash** (four starters, two cameras; challenger C02);
   - renders;
   - the owner board.
4. Documentation fix: `kit-inputs-n12.json` `note` must say "C1 = e1 (34a4aae2), P3 = N12 charcoal (6f5341ca)", or the note is
   dropped (challenger C01).

No change to caps, plates, pitch, stops or legs.
