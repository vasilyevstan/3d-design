# N14 lead amend2: gear try 2 (joint fit, WL wall, reader repairs). BINDING, final try

**Sources:**
- R14/gear/N14-gear.md;
- s3/run1/gate-lines-s4.txt, lines 38–42.

**Authority:** the conductor decision for the absent owner (C16 precedent).

**Scope.** Only P1–P5 below change.
- Everything else stays byte-identical to s3/run1: plates, chrome, stroke, pads, stand, nose.
- Limits stay as they are: clearance ≥ 0.02, walls ≥ 0.45, G-JOINT-VIS ≤ 0.10 mm / 0.5 px.
- **Any try-2 deposited failure is the final no-go**, plus the owner board. N12 stays published.

## P1. Pin and socket (deposited, from run1)

**Measured on run1.**
- The sideways socket prints 6 open layers: 0.720 in the bed-normal (Y) direction.
- The upright pin Ø0.62 deposits at 0.712 × 0.692. Inflation is +0.092 / +0.072.

**Fix: keep the socket and every wall unchanged; shrink only the pin.**
- **Pin Ø0.62 → Ø0.54 CAD** (length 0.80, unchanged).
- Deposit-model screen, using the run1 inflation: about 0.632 × 0.612.
  - Y clearance: (0.720 − 0.632)/2 = **0.044**.
  - The X clearance comes from the run1 socket in-layer width, which the builder reads from the s3 deposit before re-slicing (the
    socket is unchanged).
- **Pre-slice pass:** both axes ≥ 0.02 + 0.006, the tilt take-up at α 0.448° over 0.80. So the screen needs ≥ 0.026 in both axes.

**Ordered pre-slice selection** (inside this try; the first that screens wins):
1. Pin Ø0.54.
2. Pin Ø0.50: about 0.592 deposited, Y clearance 0.064. It must still deposit as a closed loop of ≥ 0.50 on the run1 slicer
   profile; the profile is not changed.
3. **No pin.** Location then comes from the fixture: foot X-ends flush to the boss within 0.05, and foot Y centred on the paddle
   within 0.05. The socket stays as a glue well. G-JOINT-SEAT then reads face contact only.

Glue stays on the pin (or in the well), and the face is assembled dry.

## P2. WL wall (the chamber wall reads 0.449 < 0.45; running gap 0.160 / 0.159)

- **Shrink the W chamber bore by 0.02 per side**, on both W hands (one code path in `n14_w_t3.py`; WR stays in spec).
- Screen:
  - wall about 0.469;
  - running gap about 0.140, still ≥ 0.12 (G-WALL-S);
  - yaw θfree gets smaller (safe side);
  - re-read G-EXTEND on the deposit.
- The exterior, throat, flare and floor are unchanged.
- Controls kept: wall thinned 0.15, and head grown 0.10 per side.

## P3. Replacement bed-shift control (G-JOINT-SEAT)

- The 0.10 shift was below the 0.12 layer quantum and read 0.460, so it did not discriminate.
- **Replace it with a 2-layer shift: the socket moves 0.24 toward the bed.** CAD wall 0.28; deposit-model about 0.32.
- It must read **≤ 0.40**, i.e. fail by ≥ 0.05, on the same deposited reader.

## P4. G-CLOCK reader (W reported "no layers")

- **Foot axis:** the rod's last printed layer in its own print frame (head-down, so the foot face is the top layer). Take the path
  polygon and its principal axis.
- **Land line:** the line through the X-end centroids of the two deposited land perimeters on the fork, from its sideways layers in
  the land band.
- **Clocking:** the yaw between the foot axis and the land line, with the fixture flush tolerance of 0.05 at both ends added in the
  worst case. The limit stays **≤ 1.00°**.
- Run on all four hands.
- Control: the foot rotated 2.0° must FAIL.

## P5. B roll 2.79° (seat roll, INFO in run1)

- **It must pass in try 2, on the glued, table-set assembly, not on the free seat.**
- Glue each fork with all its bogie tyres on the table (the stance fixture). Roll is then set by the table; the seat sets pitch only
  (D4 α_pitch).
- **Gates:**
  - G-JOINT-VIS: axle lateral offset ≤ **0.10 mm** / 0.5 px, from the deposited, table-set axle vector;
  - T-STANCE: 22 tyres within 0.0185.
- Free-seat roll stays INFO.
- Control: the fork glued at its free-seat roll of 2.79° must FAIL both gates.

## Order and time (one try, about 3.5 h)

1. Builder steps:
   - P1 screen and select;
   - P2;
   - P3 and P4 readers, re-frozen once (new FREEZE hash);
   - re-slice G1W, G1A and P0A only.
2. Run the full S4: every deposited gate including those not reached in run1 (pivot12, G-STOP-SECTOR, G-ATT, T-STANCE, the stand
   sweep, G-LIFT v4d).
3. Then S5.

The caps stay unchanged. Any failure ends the run at F4 / F5 with the board.

## P4a. G-CLOCK, settled (answers the gear builder's 03:04 question; this replaces P4's "fixture tolerance" clause)

**Ruling defect.** A 0.05 flush tolerance over a 2.48 foot cannot fit inside 1.00° (one-sided 1.15°). The round pin does not set yaw
either. Yaw is therefore split into two terms. Each term gets its own reader and its own source.

1. **G-CLOCK (part term, gate).**
   - Reader: the deposited yaw between the foot's principal axis (its top layer in its own print frame) and the land line through the
     X-end centroids. This is the builder's reader, frozen as is.
   - Limit: **≤ 1.00°** (amend4 G-YAW allowance).
   - Pre-read: WR 0.549, WL 0.395, BR 0.213, BL 0.471.
   - Control: foot rotated 2.0° → must FAIL.
2. **Assembly term (visual gate).**
   - Datum: the foot is centred by eye on the boss, with equal 0.06 X overhang. The worst case is one-sided, **1.15°**.
   - Total worst yaw = part term + 1.15°, per hand.
   - Judge it by its visible result: G-JOINT-VIS (C15) at **≤ 0.5 px**. Read it on the owner camera and on all 5 photo cameras, with
     the deposited table-set assembly rotated by the total yaw about the rod axis. The worst camera counts.
   - The 0.10 mm limit applies only to in-view-plane offset. Lateral Y offset along the view depth counts only through its projected
     px.
   - Control: total yaw 3.0° → must FAIL ≥ 0.5 px on at least one camera.
3. **No new datum part, no D-pin.** The README assembly step says: centre the foot on the boss X-ends, then glue on the table.
4. Any failure of 1 or 2 is F4 and the final no-go (amend2 stop rule).
