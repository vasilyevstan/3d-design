# N14 lead amend3: real items folded into the single integration slice (BINDING, LAST slice)

**Sources**
- Challenger try-2 findings: S14/N14-vote-try2-chal.md (C01, C06, C07, stand notes).
- My classification: N14-lead-try2-verdict.md.

**Authority.** The conductor's decision for the absent owner: G1W and G1A are re-sliced once for the nose swap, and the real items
below go into that slice. After it, any real failure is the **final no-go** plus the owner board.
- No limit changes.
- Every reader below runs on the **current try-2/N14 deposits and pose**. N12 proxies are INFO only.

## Q1. WL wall at the bore/flare transition (C01: continuous 0.434 vs ≥ 0.45)

**Cause (measured).** On one layer (bed layer top 7.880, body Z 15.494), two things coincide:
- the bore bulges outward at the WL seam: r 0.971 against 0.845–0.865;
- the outer surface dips to r 1.502 against 1.530 on the neighbouring layers.

WR prints the mirrored geometry and reads 0.547 there, so the seam is the cause.

**Fix (both on WL and WR, so one code path).**
1. **Seam:** paint the tube seam on the side opposite the witness ray, at least 90° away from it. Mirror the WR deposited seam
   azimuth for WL.
2. **Outer dip:** set the outer radius to **≥ 1.530** over body Z **15.30–15.70**. This fills the one-layer dip up to the neighbour
   radius, so the maximum envelope and the P2 fit are unchanged. Check G-INSTALL by the max-r unchanged hash rule.
3. **Bore unchanged.** The running gap stays at 0.144 / 0.139 (≥ 0.12).

**Reader (frozen now).** Per layer, the exact polygon-to-polygon minimum distance between the deposited bore boundary and the outer
boundary.
- No resampling.
- All tube layers.
- Limit **≥ 0.45**.

**Controls (must FAIL).**
- The run2 WL deposit must read 0.434.
- A planted local bore bulge must read ≤ 0.42: push the bore polygon 0.08 outward over a 0.50 arc on one layer of the new deposit.

## Q2. T-STANCE rebuilt on the real stack (C06)

**Assembly to solve:** the registered try-2 deposits plus the integration-slice nose. It includes:
- the cap land and rod head datum (W +0.020 per chal; B 0);
- the D4 foot/boss contact;
- the deposited pivot eye and pin seat offsets per hand;
- the run2 G1A deposited tyres;
- the N14 nose tube, rod, collar and wheels from the new slice.

**Fixture glue state:**
- each fork is glued with its tyres on the table (P5);
- the nose collar is glued with both nose wheels on the table.

**Solve:** at both CGs.

**Pass conditions:**
- all **22 gaps ≤ 0.0185**. Compare at the solver resolution of 1e-4, stated once; report raw values to 1e-6;
- **every gear group carries a reaction > 0** (W showed 0% in the legacy solve);
- nose share **0.32–0.41 N**.

**Controls (must FAIL).**
- **Wrong height:** a W cap spacer of +0.10 → W gaps > 0.0185, or W reaction 0.
- **Roll:** B glued at 2.79° → 0.37 gap.

## Q3. Tailstrike on the intact current pose (C07)

**Pose:**
- the current blend airframe;
- the stand +0.70 deposit;
- the N14 deposited gear at the read try-2 stop angles and travel;
- the integration nose.

**Gates:**
- extended, stand-settled at hang 10.25 + 0.5°: **≥ 2.00**;
- compressed on the table: ≥ 2.00.

**Control.** θ0 is the angle at which the extended clearance is 0 on this reader. **θ0 + 0.5°** must FAIL. The challenger's 13.5°
proxy gives about 0.43 and is INFO only.

**Same pose for S-STAND and K-NECK.** The full sweep and K-NECK also run on this pose, not on N12 gear; they block as before.

## Q4. Stand lip overlap (Z 60.68)

**Reader.** A direct overlap gate on the existing stand deposit (251b56c5), over the whole lip band Z 60.0–61.5.
- Every extrusion centreline point on layer n lies inside the deposited outline of layer n−1, i.e. unsupported reach ≤ half bead
  width (0.183).
- Expected: worst 0.167 (chal), a margin of 0.016.
- The 45° proxy (46.26°) becomes INFO.

**Control.** Plant a 0.50 × 0.50 tab 0.30 outward at Z 60.68 → reach 0.30 > 0.183, must FAIL.

**No stand re-slice if it passes.** If it fails, chamfer the lip to 45° and do one stand re-slice inside this integration. Re-read
TIP and S-HEIGHT after it.

## Order (one integration)

1. Freeze the Q1–Q4 readers and controls.
2. Apply the Q1 geometry and seam, and swap the nose in (verdict §3).
3. Make one slice of G1W and G1A.
4. Run the per-object path-identity check, then read Q1, the nose gates, Q2, Q3, Q4, S-STAND and K-NECK.
5. Pack, update the blend, build the board.

**Stop rule:** any real failure → final no-go and the board. N12 stays published.
