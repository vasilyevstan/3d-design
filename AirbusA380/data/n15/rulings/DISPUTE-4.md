# DISPUTE-4: A2.4 / F1 G-PIN fails on first courses that the F1 geometry forces (builder, N15 run4)

## The question

G-PIN now passes on every true pin course: z 2.96–3.44, 2 crossing roads, foot ≥ 2.27, both hands, G1 and PJ-A15. It
still fails on two courses that the F1 geometry creates. **How do you rule each one?**
- **(1) The pin sliver course, top z 2.84.** It deposits, so A2.4 checks it, and it fails the F8 bridge rule.
- **(2) The first strap/beam course, top z 1.76.** It prints over F1's own 0.24 stock separation, so the course
  "immediately below" is air by design.

The implemented gate also ANDs every unbacked run in the unit (tyre course z 0.32, etc.). That is wider than F1's scope,
"the first eye, nose-yoke and axle courses". **Please confirm F1's scope for that AND.** I have not changed it.

## Evidence (e0.12 + A2.3 rim compensation, `gear/run4/lay_e0.12r/paths-gear.log`; light breakdown `gear/diag3/unbacked_light.py`)

### (1) z 2.84 sliver

- **Geometry.** The pin bottom is at Z 2.76 (centre 3.50, r 0.74). At the slice plane, Z 2.78, the chord is 0.34. That is
  below the 0.42 first-course rule, but Arachne still deposits there.
- **What deposits.** One Outer-wall road crosses the slot cheek to cheek over the bore air.

| Unit | Reach | Anchored both ends | Foot (≥ 0.030 bite) |
|---|---|---|---|
| W | 1.798 | yes | 0.135 |
| B | 1.793 | yes | 0.130 |

  - PJ-A15 is the same.
- **F8 exemption.** It needs an actual Bridge with feet ≥ 0.40. This road is an Outer wall with a 0.13 foot, so it fails.
  A2.4 says "apply the F8 bridge rule, then DISPUTE".
- **Smallest geometric cure, not tested.** Raise the pin centre to Z 3.55, the top of F1's ± 0.05 band.
  - The pin bottom moves to 2.81, above the 2.78 plane, so the 2.84 course is empty.
  - The 2.96 course chord becomes 0.71, so it stays the true first course.
  - Today the pin and the axles share `ZP`. The pin centre would need its own constant, the eye and bore would move with
    it, and the leg would be re-solved so G-DROP stays 1.80 ± 0.03.
  - The strap keeps its 6 courses: the bore bottom goes 2.38 → 2.43.
  - G-FIRST is unchanged, because the axles stay at 3.50.

### (2) z 1.76 first strap/beam course over the stock

- **Geometry.** F1 sets the stock top at Z 1.42 (STOCK_TOP) with a top separation of 0.24, two courses. The beam bottom
  is BEAM_Z 1.66. So the first beam/strap course (top 1.76) has air directly below and the stock two courses below.
  F1's own control "backing only two courses old (G-PIN fails)" describes exactly this case.
- **G-STOCK passes on the same deposit:** air at rest 0.234–0.239 and pull clearance 0.234–0.239.
- **Non-conforming runs at z 1.76:**

| Unit | Bridge runs | Overhang-wall runs |
|---|---|---|
| W | 1 run of 7.41, not anchored | 6 runs, up to 26.12, not anchored |
| B | 2 runs, up to 20.16, not anchored | 8 runs, up to 43.14, not anchored |

  - The xy positions sit along the whole beam underside, |v| 0.42–1.24.
- **Options as I see them:**
  - (a) Treat the stock as the designed backing for that one course, the way a support top-gap is treated. The 0.24 air
    is gated by G-STOCK instead.
  - (b) Reduce the separation to 0.12. G-STOCK's pull clearance (≥ 0.170) would then fail, so I do not propose it.
  - (c) DISPUTE F1's stock design.

### Scope of the implemented unit-wide AND (for your confirmation)

The z 1.76 course is covered above. The other non-conforming runs are:

| Course | Unit | Feature | Runs | Reach | Anchored |
|---|---|---|---|---|---|
| z 0.32 (tyre shoulders) | W | Outer wall | 8 | ≤ 1.71 | both ends |
| z 0.32 (tyre shoulders) | B | Outer wall | 12 | ≤ 1.71 | mixed |
| z 0.92 | B | Floating vertical shell (stock top) | 13 | ≤ 4.55 | mixed |
| z 3.08, 4.64–6.08 | W/B | Outer and Inner wall stubs | — | 0.12–1.83 | all both ends |
| z 9.80, z 15.20 | W/B | Outer wall | — | ≤ 0.72 | both ends |
| N z 0.32 | N | Outer, Inner and Overhang wall | — | ≤ 1.41 | — |
| N z 2.24 | N | Overhang wall (probably the yoke; not yet located) | — | 4.69 | not anchored |
| N z 9.44, 13.76 | N | Outer wall | — | ≤ 0.25 | — |

- W lists 28 unbacked runs, 28 non-conforming. B lists 63 runs, 61 non-conforming. N lists 15 runs, 15 non-conforming.
- The reader counts every unbacked run that is not an exempt Bridge, even a 0.06 run anchored at both ends. F8's own
  sag rule (2) only requires runs reaching > 1.20 to be anchored at both ends.
- If z 2.24 is the first nose-yoke course (one Overhang wall run of 4.69, not anchored), it is in F1's scope and fails as
  well. I have not located it yet.

## Reader changes in this run (disclosed, with controls to be added)

- **`gear_a2._chain_pts`.** A chain whose ends meet within the seam gap (≤ 0.10) and that is longer than 1.0 is now read
  as a closed loop. Before, only ≤ 0.01 counted.
  - Measured case: a 0.059 seam gap on PJ BR z 3.08, which had read foot 0.175.
  - Control to add: a 0.20 break must read open and fail.
- With this change, the true pin courses read n 2 and foot ≥ 2.27 on all 8 unit/plate pairs.
