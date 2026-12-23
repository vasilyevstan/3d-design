# P6 stand at D5: N7 amendment A2 (run5)

**Result: one gate fails.** `n7_stand.py` exits with rc 1 because the deposited peg fit fails its 0.15–0.25 band at 10 of 1057 witnesses. Every other gear-independent G-STAND gate passes, and every negative control fails as it must.

- The gear rows on the u4 stand units pass: `n7_stand_gear.py` exits with rc 0.
- The A1 world angles at D5 are on target: WLG +14.00° and BLG +5.00°, both hands.
- The neck fallback was not needed. The loft starts at the ruled z 27.00, and the neck kept 0.979 of its section.

The peg-fit failure is a lead decision. The deposited D5 peg matches the shipped N6 s9 peg within 0.0115 mm at every witness, and N6 fails the same band at 4 witnesses (§5).

R = `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1`. The Python environment is `stand-env`. Every script was run from `R/src/scripts` through `memguard.py`.

| Step | Command (from `R/src/scripts`) | rc | Log |
|---|---|---|---|
| Build, gates, P6 slice | `N7_STAND_PITCH=5 N7_GEAR_UNITS=R/units/u4/parts $PY -u memguard.py -- $PY -u n7_stand.py R/stand/run5 25.47 3.6,7.59,27.64` | **1** (peg fit) | `R/stand/run5.log`, `run5/g-stand.json` |
| Gear rows, world angles, A1-world | `$PY -u memguard.py -- $PY -u n7_stand_gear.py R/units/u4/parts --stand R/stand/d5.json --out R/stand/gear-stand-d5.json` | 0 | `R/stand/gear-d5.log`, `gear-stand-d5.json` |
| Peg-fit diagnostic | `$PY -u memguard.py -- $PY -u n7_stand_pegdiag.py R/stand/run5/pegfit-diag.json` | 0 | `R/stand/pegfit-diag.log` |

The memguard peaks were 2.62 GB for the build, 0.17 GB for the gear script and 2.17 GB for the diagnostic.

D8 is still reproducible: run the same script with `N7_STAND_PITCH` unset (the default is 8). The script rebuilt `run4/stand.npz` and the run4 D8 matrix exactly (§2).

## 1. Script changes

The run4 copies are kept as `n7_stand_run4.py.orig` and `n7_stand_gear_run4.py.orig`.

**`n7_stand.py`**
- Pitch:
  - The `N7_STAND_PITCH` environment variable sets the pitch: 5 gives D5 and the default 8 gives D8.
  - The head rotation is pitch − 15, so D5 turns the head −10.00° about +Y through the shoulder centre.
- Tip mass model: `N7_GEAR_UNITS` swaps in the N7 stand units. They are the five `*-stand.npz` files from u4.
- A2 gates and controls added:
  - D8 reproducibility (matrix and mesh);
  - the D5 composition check;
  - D5 pitch, with D15 and D8 as controls;
  - the A2 shoulder rule, with a control;
  - the 90 % neck-kept rule, with the ruled fallback (loft start z 24.00) applied automatically and announced if the rule fails.
- Tip: a gear-mass sensitivity gate was added.
- Outputs:
  - `run5/d5.json` (copied to `R/stand/d5.json`);
  - `run5/g-stand.json`.

**`n7_stand_gear.py`**
- Inputs: it reads `units.json` (axles, P, trim) and the D5 json.
- Gates:
  - static and sweep, per unit;
  - WORLD front-low per unit, from the transformed axle centres;
  - the A1-world gate.
- Controls:
  - (a) the neck pushed 0.10 into the nearest BLG unit;
  - (c) a 0.03 obstruction in the sweep on that unit;
  - the A1-world controls: the D8 and D15 matrices, common trim 14.5, trim sign reversed, and the table set on the D5 stand.

**`n7_stand_pegdiag.py`** (new, read-only diagnostic): lists every out-of-band peg-fit witness for N6 s9, D8 run4 and D5 run5.

**Control (a) fix (deviation).** The first gear run reported **CONTROL MISSED** for control (a).
- Cause: the control pushed the neck once, by gap + 0.10, along the nearest vertex-to-vertex direction. At a 3.97 mm gap that direction was off, and the gap only fell to 0.949.
- Fix: the push is now re-aimed from the moved neck until the neck is 0.10 inside the unit, which took 3 steps.
- The gate itself is unchanged.

## 2. The D5 display matrix (`R/stand/d5.json`)

`world = M @ [x, y, z, 1]`, where the body frame is scaled by K (K = 1.45460). The same file holds D15, the D8 control matrix, Q, the pivot, the socket axis and the shoulder z values.

```
D5 = [[ 0.996195, 0, 0.087156, -0.281795],
      [ 0,        1, 0,         0       ],
      [-0.087156, 0, 0.996195, 49.814741],
      [ 0,        0, 0,         1       ]]
Q  = rot(-10.00 deg about +Y through pivot (138.83734, 0.03543, 43.05616))
     = [[0.984808, 0, -0.173648, 9.585875], [0, 1, 0, 0], [0.173648, 0, 0.984808, -23.45473], [0, 0, 0, 1]]
socket axis (world) = (-0.17365, 0, 0.98481), 10.0 deg from vertical; the stand prints upright
```

- GATE G-STAND N6 rebuild: the D15 rebuild equals the shipped s7/stand.npz, (1634, 3) vertices → **PASS**
- GATE G-STAND D8 matrix reproducible: D15 then −7.00° about +Y through [138.83734, 0.03543, 43.05616], against run4/d8.json: max |dM| 0.00e+00 (≤ 1e-9) → **PASS**
- GATE G-STAND D5 composition: D15 then −10.00°, against D8 then −3.00° about the same centre: max |dM| 1.42e-14 (≤ 1e-9) → **PASS**
- GATE G-STAND D8 stand reproducible: the same code at pitch 8 (rotation −7.00°, loft z 27.00) rebuilds run4/stand.npz, (1465, 3) vertices → **PASS**
- GATE G-STAND D5 pitch: fuselage datum 5.0000° nose-up in the posed world (5.00 ± 0.05) → **PASS**
  - CONTROL (D15 matrix): 15.0000° → **NEGATIVE CONTROL OK**
  - CONTROL (D8 matrix): 8.0000° → **NEGATIVE CONTROL OK**. This is the D8 stand failing A1, as A2 §3 requires.

## 3. A2 rules on P6

- The loft has 393 rulings. Its section area is 33.861 mm² at z 27.00 and 33.460 mm² at the rotated shoulder.
- GATE G-STAND A2 shoulder above the loft start: the rotated shoulder section spans world z 42.334..43.805. Its lowest point is 15.334 above the z 27.00 loft start (≥ 1.00) → **PASS**
  - CONTROL (loft start raised to z 41.344, 0.99 under the lowest shoulder point): 0.990 < 1.00 → **NEGATIVE CONTROL OK**
- INFO: the neck kept 0.9790 at z 42.30 with the loft starting at the ruled z 27.00, which is ≥ 0.90. **No fallback**; the z 24.00 fallback was not used.
- GATE G-STAND neck kept: min neck section 0.9790 of N6 at z 42.30, over z 0.05..42.30 (361 sections; ≥ 0.90) → **PASS**
  - INFO: in the shoulder transition band (z 42.33..43.06) the ratio runs 0.917..1.083, because the sections there include the peg.
  - CONTROL (0.50 of the neck width cut at z 34.65): min ratio 0.6380 → **NEGATIVE CONTROL OK**
- GATE G-STAND one body: Error.NoError, 1 body, no topology flags, volume 38938.92 mm³ (N6 38836.82) → **PASS**
- GATE G-STAND base and neck below z 27.00 unchanged: symmetric difference −1.78e-15 mm³ → **PASS**

## 4. Gear-independent G-STAND rows at D5 (`run5.log`)

- GATE G-STAND airframe D5 → **PASS**
  - Static: worst Fuselage-1 1.058 (≥ 0.50). The fuselage seat zone (1.0 below the shoulder) is excluded; its gap is 0.191.
  - Insertion sweep along the socket axis: worst 0.165 at the seated end (≥ 0.15), hull bound 0.162, swept 0.
  - 13 airframe parts in the ROI. These are the g9s `air` parts; the gear units are gated separately in §6. N6 D15 had 11 parts in its ROI.
  - CONTROL (0.03 obstruction in the insertion path, on Fuselage-1): swept 7.50e-03 mm³, min 0.000 → **NEGATIVE CONTROL OK**
  - CONTROL (neck grown 0.10 into the nearest airframe witness, Fuselage-1): overlap 0.0032 mm³, gap 0.000 → **NEGATIVE CONTROL OK**
  - BASELINE N6 D15: static 1.199, sweep 0.165, hull bound 0.121, 11 parts.
- GATE G-STAND P6 slice: 1h 39m 39s, 28.98 g, 0 colour changes, no warnings → **PASS**
- GATE G-STAND peg fit (deposited D5 peg against the frozen k13 P1 socket, 0.15–0.25) → **FAIL**
  - 1057/1125 witnesses, 8 tight, 2 loose; min lower 0.095, max upper 0.269.
  - BASELINE N6 s9: 2 tight, 2 loose; min lower 0.095, max upper 0.257.
  - Run4 D8: 0 tight, 0 loose; min 0.150, max 0.243 → PASS.
  - CONTROL (peg offset 0.30): lower gap −0.205 → **NEGATIVE CONTROL OK**
- GATE G-STAND roof stop → **PASS**
  - Deposited peg top 53.479, lowest printed roof 53.574, gap 0.095.
  - N6 s9: 53.480 / 53.574 / 0.094.
- GATE G-STAND tip, gear 25.47 g, 5 u4 stand units in the mass model, aircraft 383.91 g, stand 28.98 g → **PASS** for both CGs:
  - CG 133.42: min tip 46.31° (≥ 10);
  - CG 140.52: min tip 46.49°.
  - The inventory is complete and |CG y| ≤ 0.10.
- GATE G-STAND tip gear-mass sensitivity → **PASS**
  - Min tip per gear mass: 45.89° at 3.60 g, 45.97° at 7.59 g, 46.35° at 27.64 g.
  - Worst 45.89° (≥ 10 at every mass).
  - CONTROL (d: CG 1.0 outside the base): −1.03° → **NEGATIVE CONTROL OK**
  - CONTROL (e: Wing-L omitted from the mass): body CG y 5.609 → **NEGATIVE CONTROL OK**
- Gear-independent rows overall: **FAIL** on the peg fit only.

**Gear mass.** `R/plates/coupon-r6/cost.json` is present, so its 25.47 g is the primary mass, as instructed. That file covers only the WR-stand and BR-stand coupon, and 19.55 g of it is flush. The sensitivity gate therefore also covers:
- the N6 set, 3.60 g;
- the p4-r1 stand-set deposit, 7.59 g;
- the 27.64 g stand set.

## 5. The peg-fit failure (`pegfit-diag.log`, `run5/pegfit-diag.json`)

Each cell gives the witness's lower / upper gap, in mm. The band is 0.15–0.25.

| witness | z (head frame) | ray | N6 s9 (shipped) | D8 run4 | D5 run5 |
|---|---|---|---|---|---|
| 40, 41 | shoulder +1.29 | ±y at x 139.642 | 0.256 / 0.257 (loose) | 0.212 | **0.268 / 0.269** (loose) |
| 83 | shoulder +1.65 | −y at x 137.460 | 0.104 / 0.105 (tight) | 0.164 | **0.104 / 0.105** (tight) |
| 84 | shoulder +1.65 | +y at x 137.460 | 0.095 / 0.096 (tight) | 0.155 | **0.095** (tight) |
| 450, 452, 454 | shoulder +4.65 | −x at y −1.018 / 0.436 / 1.018 | 0.157 | 0.154 | **0.149 / 0.150** (tight by < 0.001) |
| 465, 467, 469 | shoulder +4.77 | −x at the same y | 0.157 / 0.158 | 0.154 | **0.150** (tight by < 0.001) |

- Across all 1057 witnesses, D5 − N6 is lower mean +0.0003 (−0.0104..+0.0115) and upper mean +0.0003 (−0.0104..+0.0114).
- The deposited D5 peg therefore reproduces the shipped N6 peg, including N6's own 4 out-of-band witnesses.
- The 6 new witnesses miss 0.15 by less than 0.001 mm.
- D8 passed only because its layers fell differently at the witnesses (|d| up to 0.060 from N6).

This pattern is consistent with 0.12 mm layer quantisation. At x 137.46 the 10° lean moves the layers by 1.377·sin 10° = 0.239 mm, which is about 2 layers, so D5 lands on N6's layer phase. The 7° lean of D8 gives 0.168 mm, which does not.

I did not alter the peg geometry, its placement on the plate or the gate. The ruling says "Peg fit 0.15–0.25 unchanged", and the lead must rule on one of two readings:
- the per-witness absolute band, which D5 fails, as the shipped N6 peg does;
- "unchanged against N6", which D5 meets within 0.0115.

## 6. Gear rows on the u4 stand units (`gear-d5.log`)

The insertion axis is (−0.17365, 0, 0.98481).

| unit | static (≥ 0.50) | sweep min (≥ 0.15) | swept | result |
|---|---|---|---|---|
| BL-stand | 3.970 | ≥ 0.60 (cap) | 0 | **PASS** |
| BR-stand | 3.973 | ≥ 0.60 (cap) | 0 | **PASS** |
| N-stand | ≥ 10 (cap) | ≥ 0.60 (cap) | 0 | **PASS** |
| WL-stand | ≥ 10 (cap) | ≥ 0.60 (cap) | 0 | **PASS** |
| WR-stand | ≥ 10 (cap) | ≥ 0.60 (cap) | 0 | **PASS** |

- CONTROL (a: neck grown 0.10 into the nearest BLG unit, BL-stand): gap 3.970. The neck moved 5.391 in 3 re-aimed steps (the last step = remaining gap + 0.10): overlap 0.0115 mm³, gap 0.000 → **NEGATIVE CONTROL OK**
- CONTROL (c: 0.03 obstruction in the insertion path, on BL-stand): swept 7.50e-03 mm³, min 0.000 → **NEGATIVE CONTROL OK**
- GATE G-STAND gear rows → **PASS** (rc 0)

## 7. World bogie angles at D5

Front-low is measured from the transformed `units.json` axle centres; + means the front axle is lower.

| unit | body trim | world front-low at D5 | expected (A2) |
|---|---|---|---|
| WL-stand | 19.00 | **+14.00°** | +14.0 ± 0.5 |
| WR-stand | 19.00 | **+14.00°** | +14.0 ± 0.5 |
| BL-stand | 10.00 | **+5.00°** | +5.0 ± 0.5 |
| BR-stand | 10.00 | **+5.00°** | +5.0 ± 0.5 |
| N-stand | n/a | n/a (single axle) | n/a |

- GATE G-STAND A1-world (D5, stand mains, from transformed axle centres): BL +5.00, BR +5.00, WL +14.00, WR +14.00 → **PASS**. The body trims, 19.00 and 10.00, are inside ±0.3.
- Controls, each of which must fail (all **NEGATIVE CONTROL OK**):
  - (e) D8 matrix: WLG +11.00, BLG +2.00. This is the D8 stand failing A1.
  - (e) D15 matrix: WLG +4.00, BLG −5.00.
  - (b) common trim 14.5 on both mains: +9.50 everywhere.
  - (c) trim sign reversed: WLG −24.00, BLG −15.00.
  - G-STAND (b): the table set on the D5 stand gives −5.00 everywhere.

A1 controls (a) N6 scene and (d) static NLG in the stand set are scene-level checks for the builder's A1 gate. They were not run here.

## 8. P6 slice totals (`R/stand/run5`)

| | D5 run5 | D8 run4 | N6 s9 |
|---|---|---|---|
| time | **1h 39m 39s** | 1h 39m 39s | 1h 38m 25s |
| grams | **28.98 g** (one white body, flush 0) | 28.98 g | 28.85 g |
| colour changes | **0** | 0 | — |
| plate G-code sha256 | `50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a` | `cba74be1…` | `00caaf77cc317527ca1d06e588dc9127fbcda2edfb89825a976096bc0c7ab857` |

- sliced.3mf sha256: `81801c92fcd1599bcd2ae7e504527b2ae39e0e64eb1b4ec7c1ab3041b9d77e2f`
- Stand-1.stl sha256: `60f8046c7c4748aec0d1029ffed4854b1dfb358398f4f54181f9be616f7212bd`
- The plate offset is [−9.4597, 128, 0], the same as s7.
- The script removed 2 of its own Bambu temp folders. One remaining folder belongs to live PID 92586, which is not ours, so it was left in place.

## 9. Deviations and open items for the lead

1. **Peg fit FAIL** (§5): the lead must choose between the absolute band and "unchanged against N6".
2. **Fuselage seat zone (0.191) excluded** from the static gate. This is inherited from run4 and is still open.
3. Other inherited items:
   - the loft is stitched, not unioned;
   - the code base is `n5_stand.py` / `n7_stand.py`, not `c3_stand.py`;
   - the s9 door-gate control failure comes from N6.
4. **Control (a) was re-implemented** after it missed on the first gear run (§1). The gate is unchanged.
5. **Gear mass:** the 25.47 g in `cost.json` includes flush waste. The sensitivity gate covers 3.60–27.64 g with a 45.89° worst case.
