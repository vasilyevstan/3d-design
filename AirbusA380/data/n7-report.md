# N7 report (builder)

## A4 reruns (helper, 2026-12-23 00:19)

Binding amendment: `review-N7/N7-lead-amendment-A4.md`. No geometry changes; only gate and control code changed. Scripts: `src/scripts/n7_a1a2.py` (section 1) and `src/scripts/n7_stand.py` (section 2: `peg_gate_a4`, `--a4-peg` re-run mode, also wired into `main()` in place of the old peg-fit / 0.30 / roof rows). The pre-A4 copies are `*.pre-a4.py.bak`.

### A4 section 1: A1/A2 with calibrated bracketing controls (rules 1-8), units u5

- Command, from `src/scripts`: `$PY -u memguard.py -- $PY -u n7_a1a2.py R/units/u5/parts --out R/a1a2/a4-u5`.
- Outputs: `a1a2/a4-u5/run.log`, `report-a1a2.md` and `a1a2.json`.
- **RESULT A1/A2: PASS (gate fails 0, controls passed 0)**: exit code **0** (memguard rc 0).
- Every control perturbs the real geometry and re-runs A2 from the meshes:
  - (b) moves the BLG aft-axle tyre bodies;
  - (c) and (c-gross) move the WLG door hull.
- **Locality, as implemented.** Raising the whole aft axle necessarily moves the axle-mate tyre row and that unit's 3D report row. So the rows of the moved body may change, but they must pass. These are the moved tyres' or door's own rows and the unit-to-unit rows of that unit.
  - The failing set must equal exactly the targeted rows on both hands: the lowest aft-tyre row of BR and BL for (b), and the WR and WL own-door rows for (c).
  - Every row outside the moved body must change by 0.005 or less, compared at 0.001.
  - A missing or extra failing row fails the control.
- **u5 compared with u4** (the earlier report used u4). Every other A1/A2 gate row is identical. These rows changed:

| Row | u4 | u5 |
|---|---|---|
| A1 WL extension (piston stroke x cos rake) | 1.651 | 1.681 |
| A1 WR extension (piston stroke x cos rake) | 1.651 | 1.681 |
| A2 table WL tyres to own leg door | 2.103 | 2.077 |
| A2 table WR tyres to own leg door | 2.103 | 2.077 |

Control consequences of the u5 table door, 2.077 instead of 2.103:
- **(c-cal) table, first failing step:** 1.60, reading 0.993. On u4 it was 1.65, reading 0.984.
- **(c-cal) table, previous step:** 1.55, reading 1.020. On u4 it was 1.60, reading 1.011.
- **(c) 1.0 INFO, table:** 2.077 → 1.354. On u4 it was 2.103 → 1.376.
- **(c-gross) table move:** 1.377.

The following are unchanged from u4:
- the stand (c) values: 2.30 reads 0.994, 2.25 reads 1.019, and 1.0 gives 2.589 → 1.816;
- the (b) margins: stand 0.988, table 0.436.

```text
INFO D5 = Ry(-10.00) about the socket-shoulder centre [138.837, 0.035, 43.056] @ D15; pitch D15 15.0000, D8 8.0000, D5 5.0000; D8 rebuilt from D15 max|d| 0.00e+00
GATE D5 cross-check (R/stand/d5.json vs own D5) PASS: max|d| 0.00e+00 (<= 1e-6)
INFO axle centres from tyre-body centroids vs units.json axles: max|d| 0.012 mm (tread flat 0.10 bias)
GATE A1 pitch PASS: 5.000 (5.00 +- 0.05)
GATE A1 N pivot z (NLG axle z) PASS: 0.702 (0.69 +- 0.10)
GATE A1 N rake (shoulder centre -> pivot) PASS: -8.507 (-8.50 +- 0.50)
GATE A1 N extension (piston stroke x cos rake) PASS: 1.852 (1.85 +- 0.10)
GATE A1 WR world front-low PASS: 14.000 (14.00 +- 0.50)
GATE A1 WR body trim PASS: 19.000 (19.00 +- 0.30)
GATE A1 WR pivot z PASS: 1.161 (1.15 +- 0.10)
GATE A1 WR rake (shoulder centre -> pivot) PASS: 0.785 (1.00 +- 0.50)
GATE A1 WR extension (piston stroke x cos rake) PASS: 1.681 (1.65 +- 0.10)
GATE A1 WL world front-low PASS: 14.000 (14.00 +- 0.50)
GATE A1 WL body trim PASS: 19.000 (19.00 +- 0.30)
GATE A1 WL pivot z PASS: 1.161 (1.15 +- 0.10)
GATE A1 WL rake (shoulder centre -> pivot) PASS: 0.785 (1.00 +- 0.50)
GATE A1 WL extension (piston stroke x cos rake) PASS: 1.681 (1.65 +- 0.10)
GATE A1 BR world front-low PASS: 5.000 (5.00 +- 0.50)
GATE A1 BR body trim PASS: 10.000 (10.00 +- 0.30)
GATE A1 BR pivot z PASS: 0.611 (0.60 +- 0.10)
GATE A1 BR rake (shoulder centre -> pivot) PASS: 2.689 (2.70 +- 0.50)
GATE A1 BR extension (piston stroke x cos rake) PASS: 2.206 (2.20 +- 0.10)
GATE A1 BL world front-low PASS: 5.000 (5.00 +- 0.50)
GATE A1 BL body trim PASS: 10.000 (10.00 +- 0.30)
GATE A1 BL pivot z PASS: 0.611 (0.60 +- 0.10)
GATE A1 BL rake (shoulder centre -> pivot) PASS: 2.689 (2.70 +- 0.50)
GATE A1 BL extension (piston stroke x cos rake) PASS: 2.206 (2.20 +- 0.10)
GATE A1 stagger WR-BR pivot z PASS: 0.550 (0.55 +- 0.10)
GATE A1 stagger WL-BL pivot z PASS: 0.550 (0.55 +- 0.10)
GATE A1 ATTITUDE PASS: 26 rows, 0 fail, 0 n/a; world WLG 14.00/14.00 BLG 5.00/5.00
NEGATIVE CONTROL OK A1(a N6 k16 stand scene (fb4 tilted bogies, static nose) at D15): 16/26 rows fail: pitch 15.00; N pivot z (NLG axle z) 2.40; WR world front-low 3.00; WR body trim 18.00; WR pivot z 2.34; WL world front-low 3.00; WL body trim 18.00; WL pivot z 2.34; BR world front-low -1.50; BR body trim 13.50; BR pivot z 2.41; BL world front-low -1.50; BL body trim 13.50; BL pivot z 2.41; stagger WR-BR pivot z -0.07; stagger WL-BL pivot z -0.07
NEGATIVE CONTROL OK A1(b both mains at a common trim 14.5): 8/26 rows fail: WR world front-low 9.50; WR body trim 14.50; WL world front-low 9.50; WL body trim 14.50; BR world front-low 9.50; BR body trim 14.50; BL world front-low 9.50; BL body trim 14.50
NEGATIVE CONTROL OK A1(c trim sign reversed): 8/26 rows fail: WR world front-low -24.00; WR body trim -19.00; WL world front-low -24.00; WL body trim -19.00; BR world front-low -15.00; BR body trim -10.00; BL world front-low -15.00; BL body trim -10.00
NEGATIVE CONTROL OK A1(d static NLG (N-table) in the stand set): 3/26 rows fail: N pivot z (NLG axle z) 2.41; N rake (shoulder centre -> pivot) -1.80; N extension (piston stroke x cos rake) 0.00
NEGATIVE CONTROL OK A1(e1 stand set at the D15 matrix): 5/26 rows fail: pitch 15.00; WR world front-low 4.00; WL world front-low 4.00; BR world front-low -5.00; BL world front-low -5.00
NEGATIVE CONTROL OK A1(e2 stand set at the D8 matrix): 5/26 rows fail: pitch 8.00; WR world front-low 11.00; WL world front-low 11.00; BR world front-low 2.00; BL world front-low 2.00
NEGATIVE CONTROL OK A1(f table set posed on the stand (D5)): 25/26 rows fail: N pivot z (NLG axle z) 2.41; N rake (shoulder centre -> pivot) -1.80; N extension (piston stroke x cos rake) 0.00; WR world front-low -4.94; WR body trim 0.06; WR pivot z 2.84; WR rake (shoulder centre -> pivot) -0.00; WR extension (piston stroke x cos rake) 0.00; WL world front-low -4.94; WL body trim 0.06; WL pivot z 2.84; WL rake (shoulder centre -> pivot) -0.00; WL extension (piston stroke x c
GATE A2 stand N tyres to nose-bay doors PASS: 4.771 (>= 1.00)
GATE A2 stand WR tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 stand WR tyres to own leg door PASS: 2.589 (>= 1.00)
GATE A2 stand WL tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 stand WL tyres to own leg door PASS: 2.589 (>= 1.00)
GATE A2 stand BR tyre 0 top to skin above (Z) PASS: 5.123 (>= 2.00)
GATE A2 stand BR tyre 1 top to skin above (Z) PASS: 7.399 (>= 2.00)
GATE A2 stand BR tyre 2 top to skin above (Z) PASS: 3.971 (>= 2.00)
GATE A2 stand BR tyre 3 top to skin above (Z) PASS: 6.213 (>= 2.00)
GATE A2 stand BR tyre 4 top to skin above (Z) PASS: 2.988 (>= 2.00)
GATE A2 stand BR tyre 5 top to skin above (Z) PASS: 5.160 (>= 2.00)
GATE A2 stand BR tyres 3D min gap to airframe (no interference; report) PASS: 2.928 (>= 0.00)
GATE A2 stand BL tyre 0 top to skin above (Z) PASS: 7.399 (>= 2.00)
GATE A2 stand BL tyre 1 top to skin above (Z) PASS: 5.123 (>= 2.00)
GATE A2 stand BL tyre 2 top to skin above (Z) PASS: 6.213 (>= 2.00)
GATE A2 stand BL tyre 3 top to skin above (Z) PASS: 3.971 (>= 2.00)
GATE A2 stand BL tyre 4 top to skin above (Z) PASS: 5.160 (>= 2.00)
GATE A2 stand BL tyre 5 top to skin above (Z) PASS: 2.988 (>= 2.00)
GATE A2 stand BL tyres 3D min gap to airframe (no interference; report) PASS: 2.928 (>= 0.00)
GATE A2 stand unit N to unit WR PASS: 2.000 (>= 0.50)
GATE A2 stand unit N to unit WL PASS: 2.000 (>= 0.50)
GATE A2 stand unit N to unit BR PASS: 2.000 (>= 0.50)
GATE A2 stand unit N to unit BL PASS: 2.000 (>= 0.50)
GATE A2 stand unit WR to unit WL PASS: 2.000 (>= 0.50)
GATE A2 stand unit WR to unit BR PASS: 2.000 (>= 0.50)
GATE A2 stand unit WR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 stand unit WL to unit BR PASS: 2.000 (>= 0.50)
GATE A2 stand unit WL to unit BL PASS: 2.000 (>= 0.50)
GATE A2 stand unit BR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table N tyres to nose-bay doors PASS: 3.061 (>= 1.00)
GATE A2 table WR tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 table WR tyres to own leg door PASS: 2.077 (>= 1.00)
GATE A2 table WL tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 table WL tyres to own leg door PASS: 2.077 (>= 1.00)
GATE A2 table BR tyre 0 top to skin above (Z) PASS: 1.746 (>= 1.50)
GATE A2 table BR tyre 1 top to skin above (Z) PASS: 4.042 (>= 1.50)
GATE A2 table BR tyre 2 top to skin above (Z) PASS: 1.756 (>= 1.50)
GATE A2 table BR tyre 3 top to skin above (Z) PASS: 4.007 (>= 1.50)
GATE A2 table BR tyre 4 top to skin above (Z) PASS: 1.936 (>= 1.50)
GATE A2 table BR tyre 5 top to skin above (Z) PASS: 4.113 (>= 1.50)
GATE A2 table BR tyres 3D min gap to airframe (no interference; report) PASS: 1.707 (>= 0.00)
GATE A2 table BL tyre 0 top to skin above (Z) PASS: 4.042 (>= 1.50)
GATE A2 table BL tyre 1 top to skin above (Z) PASS: 1.746 (>= 1.50)
GATE A2 table BL tyre 2 top to skin above (Z) PASS: 4.007 (>= 1.50)
GATE A2 table BL tyre 3 top to skin above (Z) PASS: 1.756 (>= 1.50)
GATE A2 table BL tyre 4 top to skin above (Z) PASS: 4.113 (>= 1.50)
GATE A2 table BL tyre 5 top to skin above (Z) PASS: 1.936 (>= 1.50)
GATE A2 table BL tyres 3D min gap to airframe (no interference; report) PASS: 1.707 (>= 0.00)
GATE A2 table unit N to unit WR PASS: 2.000 (>= 0.50)
GATE A2 table unit N to unit WL PASS: 2.000 (>= 0.50)
GATE A2 table unit N to unit BR PASS: 2.000 (>= 0.50)
GATE A2 table unit N to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table unit WR to unit WL PASS: 2.000 (>= 0.50)
GATE A2 table unit WR to unit BR PASS: 2.000 (>= 0.50)
GATE A2 table unit WR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table unit WL to unit BR PASS: 2.000 (>= 0.50)
GATE A2 table unit WL to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table unit BR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 DAYLIGHT PASS: 58 rows, 0 fail; minima stand BLG 3D (report) 2.928, stand BLG skin 2.988, stand NLG doors 4.771, stand WLG air 3.000, stand WLG door 2.589, stand unit-unit 2.000, table BLG 3D (report) 1.707, table BLG skin 1.746, table NLG doors 3.061, table WLG air 3.000, table WLG door 2.077, table unit-unit 2.000
NEGATIVE CONTROL OK A2(a N6 0.20-extension BLG (fb4 tilted bogies) in the stand set): 2/21 rows fail: stand BR tyre 2 top to skin above (Z) 0.717; stand BL tyre 2 top to skin above (Z) 0.717
INFO A4 (b) stand magnitude: targeted row 'stand BR tyre 4 top to skin above (Z)' as-built 2.988, limit 2.00, margin 0.988 (own row, not the global minimum; aft-axle rows 4 2.988, 5 5.160)
INFO A4 (b) stand magnitude: targeted row 'stand BL tyre 5 top to skin above (Z)' as-built 2.988, limit 2.00, margin 0.988 (own row, not the global minimum; aft-axle rows 4 5.160, 5 2.988)
NEGATIVE CONTROL OK A2(b-cal stand: BLG aft axle raised margin+0.050, must fail reading limit-0.050): stand; raise BR 1.038 (margin 0.988 + 0.050, row 'stand BR tyre 4 top to skin above (Z)', limit 2.00), BL 1.038 (margin 0.988 + 0.050, row 'stand BL tyre 5 top to skin above (Z)', limit 2.00); reading BR 1.950, BL 1.950 (want 1.950 +- 0.005 at 0.001: ok); locality ok: failing ['stand BL tyre 5 top to skin above (Z)', 'stand BR tyre 4 top to skin above (Z)'] (expected ['stand BL tyre 5 top to skin above (Z)', 'stand BR tyre 4 top to skin above (Z)']); changed > 0.005: stand BL tyre 4 top to skin above (Z) -1.038; stand BL tyre 5 top to skin above (Z) -1.038; stand BL tyres 3D min gap to airframe (no interference; report) -1.018; stand BR tyre 4 top to skin above (Z) -1.038; stand BR tyre 5 top to skin above (Z) -1.038; stand BR tyres 3D min gap to airframe (no interference; report) -1.018; outside the moved body: none (<= 0.005)
GATE A2 resolution (b) stand: BLG aft axle raised margin-0.050 passes reading limit+0.050 PASS: stand; raise BR 0.938 (margin 0.988 - 0.050, row 'stand BR tyre 4 top to skin above (Z)', limit 2.00), BL 0.938 (margin 0.988 - 0.050, row 'stand BL tyre 5 top to skin above (Z)', limit 2.00); reading BR 2.050, BL 2.050 (want 2.050 +- 0.005 at 0.001: ok); locality ok: failing [] (expected []); changed > 0.005: stand BL tyre 4 top to skin above (Z) -0.938; stand BL tyre 5 top to skin above (Z) -0.938; stand BL tyres 3D min gap to airframe (no interference; report) -0.920; stand BR tyre 4 top to skin above (Z) -0.938; stand BR tyre 5 top to skin above (Z) -0.938; stand BR tyres 3D min gap to airframe (no interference; report) -0.920; outside the moved body: none (<= 0.005)
RESPONSE OK A2(b 0.40 stand): targeted rows drop BR 'stand BR tyre 4 top to skin above (Z)' 2.988 -> 2.588 (drop 0.400), BL 'stand BL tyre 5 top to skin above (Z)' 2.988 -> 2.588 (drop 0.400) (want 0.400 +- 0.005 at 0.001)
INFO A4 (c) stand magnitude: row 'stand WR tyres to own leg door' as-built 2.589, limit 1.00, margin 1.589; first failing 0.05 step 2.30
INFO A4 (c) stand magnitude: row 'stand WL tyres to own leg door' as-built 2.589, limit 1.00, margin 1.589; first failing 0.05 step 2.30
NEGATIVE CONTROL OK A2(c-cal stand: WLG door lowered to the first failing 0.05 step, must read in [0.950, 1.000)): WR lowered 2.30 (row 'stand WR tyres to own leg door', as-built 2.589, margin 1.589), WL lowered 2.30 (row 'stand WL tyres to own leg door', as-built 2.589, margin 1.589); reading WR 0.994, WL 0.994 (ok); locality ok: failing ['stand WL tyres to own leg door', 'stand WR tyres to own leg door'] (expected ['stand WL tyres to own leg door', 'stand WR tyres to own leg door']); changed > 0.005: stand WL tyres to own leg door -1.595; stand WR tyres to own leg door -1.595; outside the moved body: none (<= 0.005)
GATE A2 resolution (c) stand: previous step passes reading in [1.000, 1.050] PASS: WR lowered 2.25, WL lowered 2.25; reading WR 1.019, WL 1.019; locality ok: failing [] (expected []); changed > 0.005: stand WL tyres to own leg door -1.570; stand WR tyres to own leg door -1.570; outside the moved body: none (<= 0.005)
INFO A2(c 1.0 stand, nonlinear response): WR 'stand WR tyres to own leg door' 2.589 -> 1.816 (drop 0.773), WL 'stand WL tyres to own leg door' 2.589 -> 1.816 (drop 0.773)
INFO A4 (b) table magnitude: targeted row 'table BR tyre 4 top to skin above (Z)' as-built 1.936, limit 1.50, margin 0.436 (own row, not the global minimum; aft-axle rows 4 1.936, 5 4.113)
INFO A4 (b) table magnitude: targeted row 'table BL tyre 5 top to skin above (Z)' as-built 1.936, limit 1.50, margin 0.436 (own row, not the global minimum; aft-axle rows 4 4.113, 5 1.936)
NEGATIVE CONTROL OK A2(b-cal table: BLG aft axle raised margin+0.050, must fail reading limit-0.050): table; raise BR 0.486 (margin 0.436 + 0.050, row 'table BR tyre 4 top to skin above (Z)', limit 1.50), BL 0.486 (margin 0.436 + 0.050, row 'table BL tyre 5 top to skin above (Z)', limit 1.50); reading BR 1.450, BL 1.450 (want 1.450 +- 0.005 at 0.001: ok); locality ok: failing ['table BL tyre 5 top to skin above (Z)', 'table BR tyre 4 top to skin above (Z)'] (expected ['table BL tyre 5 top to skin above (Z)', 'table BR tyre 4 top to skin above (Z)']); changed > 0.005: table BL tyre 4 top to skin above (Z) -0.486; table BL tyre 5 top to skin above (Z) -0.486; table BL tyres 3D min gap to airframe (no interference; report) -0.287; table BR tyre 4 top to skin above (Z) -0.486; table BR tyre 5 top to skin above (Z) -0.486; table BR tyres 3D min gap to airframe (no interference; report) -0.287; outside the moved body: none (<= 0.005)
GATE A2 resolution (b) table: BLG aft axle raised margin-0.050 passes reading limit+0.050 PASS: table; raise BR 0.386 (margin 0.436 - 0.050, row 'table BR tyre 4 top to skin above (Z)', limit 1.50), BL 0.386 (margin 0.436 - 0.050, row 'table BL tyre 5 top to skin above (Z)', limit 1.50); reading BR 1.550, BL 1.550 (want 1.550 +- 0.005 at 0.001: ok); locality ok: failing [] (expected []); changed > 0.005: table BL tyre 4 top to skin above (Z) -0.386; table BL tyre 5 top to skin above (Z) -0.386; table BL tyres 3D min gap to airframe (no interference; report) -0.189; table BR tyre 4 top to skin above (Z) -0.386; table BR tyre 5 top to skin above (Z) -0.386; table BR tyres 3D min gap to airframe (no interference; report) -0.189; outside the moved body: none (<= 0.005)
RESPONSE OK A2(b 0.40 table): targeted rows drop BR 'table BR tyre 4 top to skin above (Z)' 1.936 -> 1.536 (drop 0.400), BL 'table BL tyre 5 top to skin above (Z)' 1.936 -> 1.536 (drop 0.400) (want 0.400 +- 0.005 at 0.001)
INFO A4 (c) table magnitude: row 'table WR tyres to own leg door' as-built 2.077, limit 1.00, margin 1.077; first failing 0.05 step 1.60
INFO A4 (c) table magnitude: row 'table WL tyres to own leg door' as-built 2.077, limit 1.00, margin 1.077; first failing 0.05 step 1.60
NEGATIVE CONTROL OK A2(c-cal table: WLG door lowered to the first failing 0.05 step, must read in [0.950, 1.000)): WR lowered 1.60 (row 'table WR tyres to own leg door', as-built 2.077, margin 1.077), WL lowered 1.60 (row 'table WL tyres to own leg door', as-built 2.077, margin 1.077); reading WR 0.993, WL 0.993 (ok); locality ok: failing ['table WL tyres to own leg door', 'table WR tyres to own leg door'] (expected ['table WL tyres to own leg door', 'table WR tyres to own leg door']); changed > 0.005: table WL tyres to own leg door -1.084; table WR tyres to own leg door -1.084; outside the moved body: none (<= 0.005)
GATE A2 resolution (c) table: previous step passes reading in [1.000, 1.050] PASS: WR lowered 1.55, WL lowered 1.55; reading WR 1.020, WL 1.020; locality ok: failing [] (expected []); changed > 0.005: table WL tyres to own leg door -1.057; table WR tyres to own leg door -1.057; outside the moved body: none (<= 0.005)
INFO A2(c 1.0 table, nonlinear response): WR 'table WR tyres to own leg door' 2.077 -> 1.354 (drop 0.723), WL 'table WL tyres to own leg door' 2.077 -> 1.354 (drop 0.723)
INFO A4 (c-gross) stand: row 'stand WR tyres to own leg door' gap 2.589 (closest-point pair 2.5888, tyre 3, door [134.9, 26.252, 6.7] -> tyre [136.24, 26.848, 4.567]), limit 1.00, move 1.889 = (2.589 - 1.00) + 0.30 along [0.5177, 0.2304, -0.8239]
INFO A4 (c-gross) stand: row 'stand WL tyres to own leg door' gap 2.589 (closest-point pair 2.5888, tyre 2, door [134.9, -26.252, 6.7] -> tyre [136.24, -26.848, 4.567]), limit 1.00, move 1.889 = (2.589 - 1.00) + 0.30 along [0.5177, -0.2304, -0.8239]
INFO A4 (c-gross) table: row 'table WR tyres to own leg door' gap 2.077 (closest-point pair 2.0769, tyre 3, door [134.9, 26.252, 6.7] -> tyre [136.06, 26.848, 5.084]), limit 1.00, move 1.377 = (2.077 - 1.00) + 0.30 along [0.5587, 0.2872, -0.778]
INFO A4 (c-gross) table: row 'table WL tyres to own leg door' gap 2.077 (closest-point pair 2.0769, tyre 2, door [134.9, -26.252, 6.7] -> tyre [136.06, -26.848, 5.084]), limit 1.00, move 1.377 = (2.077 - 1.00) + 0.30 along [0.5587, -0.2872, -0.778]
NEGATIVE CONTROL OK A2(c-gross both sets: door moved toward the nearest tyre by (gap-1.00)+0.30, must fail reading 0.70 +- 0.02): reading 'stand WR tyres to own leg door' 0.700, 'stand WL tyres to own leg door' 0.700, 'table WR tyres to own leg door' 0.700, 'table WL tyres to own leg door' 0.700 (ok); locality ok: failing ['stand WL tyres to own leg door', 'stand WR tyres to own leg door', 'table WL tyres to own leg door', 'table WR tyres to own leg door'] (expected ['stand WL tyres to own leg door', 'stand WR tyres to own leg door', 'table WL tyres to own leg door', 'table WR tyres to own leg door']); changed > 0.005: stand WL tyres to own leg door -1.889; stand WR tyres to own leg door -1.889; table WL tyres to own leg door -1.377; table WR tyres to own leg door -1.377; outside the moved body: none (<= 0.005)
RESULT A1/A2: PASS (gate fails 0, controls passed 0)
MEMGUARD done rc 0 peak RSS 1.24 GB
exit code 0
```

### A4 section 2: G-STAND PEG (P-a / P-b / P-c / P-r, K1-K6) on the existing D5 deposit

- Command, from `src/scripts`: `N7_STAND_PITCH=5 $PY -u memguard.py -- $PY -u n7_stand.py --a4-peg R/stand/run5 R/stand/a4-peg`.
- Outputs: `stand/a4-peg/run.log`, `peg-a4.log` and `peg-a4.json`.
- **No re-slice.** The run5 plate G-code sha256 was re-checked against `run5/g-stand.json` (`50516a36...`) and is unchanged.
- The deposited D5 peg and the N6 s9 peg are read as bead stock in the deposited frozen k13 P1 socket. There are 1125 radial witnesses (75 z-levels × 15 rays), compared at 0.001.
- The controls are real perturbations of the deposited beads or the host, and each re-runs the witnesses:
  - **K1 / K2:** every bead ±0.030 per side. Each needs P-a to fail at every witness with a median Δ within ±0.005 of ∓0.030. K1 also needs P-b to fail at 0.065 ± 0.005.
  - **K3:** one added bead on the layer hit by witness 84's +y ray. It is 0.40 long, 0.060 wider than the hit bead, and laid across the ray so that its outer boundary on the ray sits 0.030 beyond the deposited surface.
    - It must read Δ −0.030 ± 0.005 at witness 84.
    - P-a and P-b must fail at 84, and only at witnesses on the same ray within one layer (±0.12 z).
  - **K4:** the whole peg moved 0.30 toward the limiting witness, along its ray. It must read 0.095 − 0.30 = −0.205 ± 0.005.
  - **K5:** the P1 roof moved −0.050 for the roof read. It must read 0.045 ± 0.005.
  - **K6:** the N6 s9 3MF re-parsed and re-run against itself. It must pass with Δ 0.000.
- **Run history.** The first run is kept as `stand/a4-peg/run1-k4signbug.log` (exit 1). Two control constructions were wrong and were fixed before this run. The D5 rows were identical in both runs.
  - **K4 sign bug.** The stock matrix maps head to bed, so the peg moved 0.30 *away* from witness 84. It read −0.196 at witness 83, the opposite ray, and the control missed.
  - **K3 bump not 0.030.** The bump was extended along an oblique hit segment, so the gauge saw Δ −0.088 instead of 0.030.
- **GATE G-STAND PEG (A4: P-a, P-b, P-c; K1-K5 fail, K6 passes) FAIL ['control G-STAND PEG K1 (deposited peg grown 0.030 per side: P-a fails at every witness, d -0.030, P-b fails at 0.065)', 'control G-STAND PEG K2 (deposited peg shrunk 0.030 per side: P-a fails at every witness, d +0.030)']**: exit code **1**.

```text
GATE G-STAND PEG deposit unchanged (plate G-code sha256 = run5 g-stand.json) 50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a vs 50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a -> PASS
INFO A4 peg witnesses: D5 1057/1125 complete, N6 s9 1057/1125; roof D5 top 53.479 low 53.574 gap 0.095, N6 top 53.480 low 53.574 gap 0.094
GATE G-STAND PEG P-a regression (|D5 - N6 s9| <= 0.020 per witness, lower and upper, at 0.001) |d| max 0.0115 (lower -0.0104..+0.0115, upper -0.0104..+0.0114), 1057 paired witnesses, complete sets equal True, fails [] -> PASS
GATE G-STAND PEG P-b no-bind floor (every witness lower gap >= 0.090, at 0.001) min lower 0.095 at witness 84, fails [] -> PASS
GATE G-STAND PEG P-c roof stop (gap >= 0.050 and |d vs N6| <= 0.020, at 0.001) peg top 53.479, roof 53.574, gap 0.095; N6 gap 0.094; d +0.001 -> PASS
REPORT G-STAND PEG P-r (report only, 0.15-0.25): D5 10/1125 outside (tight 8, max excursion 0.055; loose 2, max excursion 0.019; witnesses [40, 41, 83, 84, 450, 452, 454, 465, 467, 469]); N6 s9 4
REPORT G-STAND PEG P-r D8 run4: 0/1125 outside 0.15-0.25 (tight 0 0.000, loose 0 0.000); |d vs N6| max 0.0599 -> regression P-a FAIL (expected FAIL: different layer phase, not shipped)
CONTROL G-STAND PEG K1 (deposited peg grown 0.030 per side: P-a fails at every witness, d -0.030, P-b fails at 0.065) P-a fails at 1023/1057 witnesses; d median -0.0300 (1604/2114 sides within -0.030 +- 0.005); P-a not failing at 34 witnesses (3 on +-y rays, horizontal in the bed frame; 31 on +-x/diagonal rays, inclined by the D5 tilt; their |d| 0.0186..0.0205; ids [40, 41, 93, 95, 108, 110, 123, 125, 138, 140, 555, 557, 559, 570, 572, 574, 585, 587, 589, 600, 602, 604, 615, 617, 619, 957, 1068, 1070, 1083, 1085, 1098, 1100, 1113, 1115]); P-a FAIL (|d| max 0.0429, d lower -0.0429/-0.0300/-0.0186, d upper -0.0429/-0.0300/-0.0186 min/median/max, 1057 paired of 1125, complete sets equal True, fails 1023); P-b FAIL (min lower 0.065 at witness 84, fails 2); P-c PASS (roof gap 0.095, N6 0.094, d +0.001) -> CONTROL MISSED
CONTROL G-STAND PEG K2 (deposited peg shrunk 0.030 per side: P-a fails at every witness, d +0.030) P-a fails at 1035/1057 witnesses; d median +0.0300 (1630/2114 sides within +0.030 +- 0.005); P-a not failing at 22 witnesses (1 on +-y rays, horizontal in the bed frame; 21 on +-x/diagonal rays, inclined by the D5 tilt; their |d| 0.0192..0.0204; ids [93, 95, 108, 110, 570, 572, 574, 585, 587, 589, 600, 602, 604, 942, 1068, 1070, 1083, 1085, 1098, 1100, 1113, 1115]); P-a FAIL (|d| max 0.0455, d lower +0.0192/+0.0300/+0.0455, d upper +0.0192/+0.0300/+0.0455 min/median/max, 1057 paired of 1125, complete sets equal True, fails 1035); P-b PASS (min lower 0.125 at witness 84, fails 0); P-c PASS (roof gap 0.095, N6 0.094, d +0.001) -> CONTROL MISSED
CONTROL G-STAND PEG K3 (local 0.030 one-layer bump on +y at witness 84, x 137.46, shoulder +1.65: P-a and P-b fail at that witness +-1 layer only) bump bead at bed [127.734, 130.095, 44.442] layer z 44.480 h 0.120 (G-code line 203995, width 0.414 -> 0.474, length 0.40 across the ray, ray dir bed [0.0, 1.0, 0.0]); witness 84 lower 0.095 -> 0.065 (d -0.030, want -0.030 +- 0.005: the bump reads as 0.030 on the gauge); P-a fails [84], P-b fails [84], allowed [69, 84, 99] -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K4 (peg offset 0.30 along the limiting ray, witness 84: P-b fails at -0.205) min lower -0.205 at witness 84 (want -0.205 +- 0.005); P-a FAIL (|d| max 0.3115, d lower -0.3029/+0.0057/+0.3115, d upper -0.3029/+0.0057/+0.3114 min/median/max, 1057 paired of 1125, complete sets equal True, fails 718); P-b FAIL (min lower -0.205 at witness 84, fails 284); P-c PASS (roof gap 0.095, N6 0.094, d +0.001) -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K5 (roof lowered 0.050: P-c fails at 0.045) roof 53.574 -> 53.524, gap 0.095 -> 0.045 (d vs N6 -0.049) -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K6 (positive: N6 s9 deposit re-parsed vs itself must PASS with d 0.000) P-a PASS (|d| max 0.0000, d lower +0.0000/+0.0000/+0.0000, d upper +0.0000/+0.0000/+0.0000 min/median/max, 1057 paired of 1125, complete sets equal True, fails 0); P-b PASS (min lower 0.095 at witness 84, fails 0); P-c PASS (roof gap 0.094, N6 0.094, d +0.000) -> POSITIVE CONTROL OK
GATE G-STAND PEG (A4: P-a, P-b, P-c; K1-K5 fail, K6 passes) FAIL ['control G-STAND PEG K1 (deposited peg grown 0.030 per side: P-a fails at every witness, d -0.030, P-b fails at 0.065)', 'control G-STAND PEG K2 (deposited peg shrunk 0.030 per side: P-a fails at every witness, d +0.030)']
MEMGUARD done rc 1 peak RSS 2.82 GB
exit code 1
```

**Verdict on the D5 peg.** The D5 peg itself passes every A4 row: P-a |Δ| max 0.0115, P-b min lower 0.095, P-c roof gap 0.095 (Δ +0.001). P-r reads D5 10/1125, N6 4 and D8 0 (D8 Δ 0.0599, an expected FAIL), all as ruled.

**K3, K4, K5 and K6 behave as ruled.**
- K3 reads 0.095 → 0.065 at witness 84 only.
- K4 reads −0.205 at witness 84.
- K5 reads 0.045.
- K6 passes with Δ 0.000.

**K1 and K2 did not behave as ruled.** The ruling expects "Δ ∓0.030 on every witness". The gauge does detect both at gate level:
- P-a FAIL: K1 at 1023/1057 witnesses, K2 at 1035/1057.
- median Δ −0.0300 / +0.0300.
- K1 P-b FAIL at 0.065 (witness 84), as ruled.

But the per-witness response to a real 0.030-per-side bead-width change is not uniform. It ranges 0.0186..0.0429 for K1 and 0.0192..0.0455 for K2.

So P-a (|Δ| > 0.020 at 0.001) does not fail at 34 witnesses for K1 and 22 for K2, all reading |Δ| 0.019..0.0205:
- **K1:** 31 of the 34 are on the ±x or diagonal rays. The D5 tilt inclines these rays about 10° in the bed frame, so the peg's last exit can be capped by a layer top or bottom face near a stair corner. The other 3 (witnesses 40, 41 and 957) are on ±y rays; their cause is not isolated.
- **K2:** 21 of the 22 are on the ±x or diagonal rays and 1 (942) is on a ±y ray.

The witness lists are in the K1/K2 lines above.

**The criteria were not relaxed.** The K1/K2 criteria ("P-a fails at every witness", median Δ within 0.005) were set before the first run, so G-STAND PEG (A4) reports FAIL with exit 1 on K1/K2 alone.

**Lead decision needed.** The lead must choose one of:
- accept gate-level detection, i.e. P-a FAIL, median Δ ∓0.030 ± 0.005, and K1 P-b at 0.065;
- enlarge the K1/K2 magnitude so the weakest-responding witness exceeds 0.020. At the measured minimum response ratio of 0.62 that is about 0.033 per side; this was not run.
- rule the 34/22 low-response witnesses a gauge property.

Controls that did not behave: CONTROL G-STAND PEG K1 -> CONTROL MISSED; CONTROL G-STAND PEG K2 -> CONTROL MISSED.


## A5 §9 peg rerun (helper, 2026-12-23 01:08)

Binding: `review-N7/N7-lead-amendment-A5.md` §9. No geometry change and no re-slice. Only the K1/K2 acceptance criterion changed. The K1/K2 magnitude stays 0.030 per side. P-a, P-b, P-c, P-r and K3–K6 are unchanged: apart from the K1/K2 lines, the final gate line and the MEMGUARD/rc lines, every line of this run is byte-identical to the A4 run (`stand/a4-peg/run.log`).

- **Script:** `src/scripts/n7_stand.py`, the K1/K2 block of `peg_gate_a4`.
  - Constants: `K12_DW` 0.030, `K12_FRAC` 0.95, `K12_MED` 0.005.
  - New mode `--a5-peg`, with `--a4-peg` kept as an alias. It writes `OUT/peg-a5.json` and `peg-a5.log`.
  - `main()` uses the same criterion for any new P6 slice.
  - The pre-A5 copy is `n7_stand.pre-a5.py.bak`.
- **K1/K2 criterion (A5 §9).** A control is OK only when all of these hold:
  - the gate (P-a, P-b and P-c on the perturbed deposit) FAILS;
  - P-a is exceeded at ≥ 95 % of the 1057 complete witnesses;
  - the median Δ is ∓0.030 ± 0.005;
  - for K1, P-b also fails, at 0.065 ± 0.005.
- **Command,** from `src/scripts`: `N7_STAND_PITCH=5 $PY -u memguard.py -- $PY -u n7_stand.py --a5-peg R/stand/run5 R/stand/a5-peg`.
- **Outputs:** `stand/a5-peg/run.log`, `peg-a5.log` and `peg-a5.json`. The json holds the per-control `a5_criterion` record.
- **The deposit is unchanged.** The run5 plate G-code sha256 is `50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a`. It was re-checked independently (`unzip -p run5/sliced.3mf Metadata/plate_1.gcode | shasum -a 256`) and by the first gate line below.
- **Result:**
  - K1: P-a is exceeded at 1023/1057 witnesses (96.8 %), the median Δ is −0.0300 and P-b FAILS at 0.065 → NEGATIVE CONTROL OK.
  - K2: P-a is exceeded at 1035/1057 witnesses (97.9 %) and the median Δ is +0.0300 → NEGATIVE CONTROL OK.
  - K3, K4 and K5 give NEGATIVE CONTROL OK, and K6 gives POSITIVE CONTROL OK. All are unchanged.
  - **GATE G-STAND PEG: PASS, exit code 0.**

P-a ±0.020 detects a uniform ≥0.030 peg change at ≥95 % of witnesses.

```text
GATE G-STAND PEG deposit unchanged (plate G-code sha256 = run5 g-stand.json) 50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a vs 50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a -> PASS
INFO A4 peg witnesses: D5 1057/1125 complete, N6 s9 1057/1125; roof D5 top 53.479 low 53.574 gap 0.095, N6 top 53.480 low 53.574 gap 0.094
GATE G-STAND PEG P-a regression (|D5 - N6 s9| <= 0.020 per witness, lower and upper, at 0.001) |d| max 0.0115 (lower -0.0104..+0.0115, upper -0.0104..+0.0114), 1057 paired witnesses, complete sets equal True, fails [] -> PASS
GATE G-STAND PEG P-b no-bind floor (every witness lower gap >= 0.090, at 0.001) min lower 0.095 at witness 84, fails [] -> PASS
GATE G-STAND PEG P-c roof stop (gap >= 0.050 and |d vs N6| <= 0.020, at 0.001) peg top 53.479, roof 53.574, gap 0.095; N6 gap 0.094; d +0.001 -> PASS
REPORT G-STAND PEG P-r (report only, 0.15-0.25): D5 10/1125 outside (tight 8, max excursion 0.055; loose 2, max excursion 0.019; witnesses [40, 41, 83, 84, 450, 452, 454, 465, 467, 469]); N6 s9 4
REPORT G-STAND PEG P-r D8 run4: 0/1125 outside 0.15-0.25 (tight 0 0.000, loose 0 0.000); |d vs N6| max 0.0599 -> regression P-a FAIL (expected FAIL: different layer phase, not shipped)
CONTROL G-STAND PEG K1 (deposited peg grown 0.030 per side, A5 s9: gate fails, P-a exceeded at >= 95 % of witnesses, median d -0.030 +- 0.005, P-b fails at 0.065) gate FAIL; P-a exceeded at 1023/1057 witnesses = 96.8 % (>= 95 %: yes); d median -0.0300 (want -0.030 +- 0.005: yes; 1604/2114 sides within); P-b min lower 0.065 at witness 84 (want 0.065 +- 0.005); P-a not exceeded at 34 witnesses (3 on +-y rays, horizontal in the bed frame; 31 on +-x/diagonal rays, inclined by the D5 tilt; their |d| 0.0186..0.0205; ids [40, 41, 93, 95, 108, 110, 123, 125, 138, 140, 555, 557, 559, 570, 572, 574, 585, 587, 589, 600, 602, 604, 615, 617, 619, 957, 1068, 1070, 1083, 1085, 1098, 1100, 1113, 1115]); P-a FAIL (|d| max 0.0429, d lower -0.0429/-0.0300/-0.0186, d upper -0.0429/-0.0300/-0.0186 min/median/max, 1057 paired of 1125, complete sets equal True, fails 1023); P-b FAIL (min lower 0.065 at witness 84, fails 2); P-c PASS (roof gap 0.095, N6 0.094, d +0.001) -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K2 (deposited peg shrunk 0.030 per side, A5 s9: gate fails, P-a exceeded at >= 95 % of witnesses, median d +0.030 +- 0.005) gate FAIL; P-a exceeded at 1035/1057 witnesses = 97.9 % (>= 95 %: yes); d median +0.0300 (want +0.030 +- 0.005: yes; 1630/2114 sides within); P-a not exceeded at 22 witnesses (1 on +-y rays, horizontal in the bed frame; 21 on +-x/diagonal rays, inclined by the D5 tilt; their |d| 0.0192..0.0204; ids [93, 95, 108, 110, 570, 572, 574, 585, 587, 589, 600, 602, 604, 942, 1068, 1070, 1083, 1085, 1098, 1100, 1113, 1115]); P-a FAIL (|d| max 0.0455, d lower +0.0192/+0.0300/+0.0455, d upper +0.0192/+0.0300/+0.0455 min/median/max, 1057 paired of 1125, complete sets equal True, fails 1035); P-b PASS (min lower 0.125 at witness 84, fails 0); P-c PASS (roof gap 0.095, N6 0.094, d +0.001) -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K3 (local 0.030 one-layer bump on +y at witness 84, x 137.46, shoulder +1.65: P-a and P-b fail at that witness +-1 layer only) bump bead at bed [127.734, 130.095, 44.442] layer z 44.480 h 0.120 (G-code line 203995, width 0.414 -> 0.474, length 0.40 across the ray, ray dir bed [0.0, 1.0, 0.0]); witness 84 lower 0.095 -> 0.065 (d -0.030, want -0.030 +- 0.005: the bump reads as 0.030 on the gauge); P-a fails [84], P-b fails [84], allowed [69, 84, 99] -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K4 (peg offset 0.30 along the limiting ray, witness 84: P-b fails at -0.205) min lower -0.205 at witness 84 (want -0.205 +- 0.005); P-a FAIL (|d| max 0.3115, d lower -0.3029/+0.0057/+0.3115, d upper -0.3029/+0.0057/+0.3114 min/median/max, 1057 paired of 1125, complete sets equal True, fails 718); P-b FAIL (min lower -0.205 at witness 84, fails 284); P-c PASS (roof gap 0.095, N6 0.094, d +0.001) -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K5 (roof lowered 0.050: P-c fails at 0.045) roof 53.574 -> 53.524, gap 0.095 -> 0.045 (d vs N6 -0.049) -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K6 (positive: N6 s9 deposit re-parsed vs itself must PASS with d 0.000) P-a PASS (|d| max 0.0000, d lower +0.0000/+0.0000/+0.0000, d upper +0.0000/+0.0000/+0.0000 min/median/max, 1057 paired of 1125, complete sets equal True, fails 0); P-b PASS (min lower 0.095 at witness 84, fails 0); P-c PASS (roof gap 0.094, N6 0.094, d +0.000) -> POSITIVE CONTROL OK
GATE G-STAND PEG (A4 rows P-a, P-b, P-c; K1/K2 by the A5 section 9 criterion, K3-K5 fail, K6 passes) PASS
MEMGUARD done rc 0 peak RSS 2.59 GB
exit code 0
```

### G-STAND gear rows on u7: command only (not run, because u7 does not exist yet)

`n7_stand_gear.py` takes the units **parts** folder as its positional argument, `UNITS_DIR`:
- It globs `*-stand.npz` there (`--glob`). The `*-table.npz` units in the same folder are posed only for the A1 control.
- It reads the axle centres from `UNITS_DIR/../units.json` (override with `--units-json`), so `R/units/u7/units.json` is used.
- It reads the display matrix from `--stand`. The default is `R/stand/d5.json`, which is identical to `stand/run5/d5.json`; its `stand_npz` is `run5/stand.npz`.
- It writes the JSON given by `--out`. No `--out` means no JSON.
- No environment variable is needed.

The D5 rows (`stand/gear-stand-d5.json`, `gear-d5.log`) were run on `R/units/u4/parts`. Exit 0 only if every gate passes and every control fails as it must.

```bash
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/src/scripts && PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python && $PY -u memguard.py -- $PY -u n7_stand_gear.py /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/units/u7/parts --stand /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/stand/d5.json --out /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/stand/gear-stand-u7.json > /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/stand/gear-u7.log 2>&1; echo "rc $?" >> /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/stand/gear-u7.log
```


---

# N7 FINAL (kit-18): stand gear u8-fb2, table set N6 fb4, P1 = N6 (tail fallback TF5)

Builder, 2026-12-23. Rulings applied: the N7 ruling and amendments A1–A6. R = `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1`. Nothing has been published and the repo is untouched.

## A. What ships (kit-18)

| Plate | Content | Time | g incl. purge | Colour changes |
|---|---|---|---|---|
| P1 | body: published N6 P1 (TF5 STLs byte-identical, P1-IDENTITY PASS) | 16:28:46 | 230.73 | 279 |
| P2 | flying surfaces (B0) | 3:44:38 | 43.76 | 0 |
| P3 | powerplants (B0) | 6:05:53 | 83.95 | 168 |
| P4 | **N7 stand gear u8-fb2**: 5 whole units (N, WR, WL, BR, BL) | 2:20:44 | 28.66 | 59 |
| P5 | table set: N6 fb4 bogies and nose wheels (unchanged) | 0:44:24 | 3.23 | 0 |
| P6 | stand at D5 (5.0°), run5 | 1:39:39 | 28.98 | 0 |
| P7 | table set: N6 fb4 legs (unchanged) | 0:12:09 | 0.37 | 0 |
| **Kit** | 4 slots | **31:16:13** / 36 h | **419.68** / 450 g | **506** |

Deliverables are in `kit18/out/`:

| File | SHA-256 |
|---|---|
| `AirbusA380.gcode.3mf` | `2679b45b27b690adfe7d0823ced70846e185622023d0dadea10bd2d36fdb10ca` |
| airframe project | `f83b3266d7c6b4993cffc8ab430d07a4ce229c98f9cad811809e9030afa8d3dd` |
| gear project | `4185221504af1a2a1a523441382a9a02948f31c1e62c6c50f468022816a04249` |

The full manifest is in §I.

Other artifacts:

| Artifact | SHA-256 |
|---|---|
| P4 gated slice `plates/p4-r8-fb2/sliced.3mf` | `835792be7780a6befcfde84de5e30c464250484718c7679317d5637e3949a2b3` |
| P6 `stand/run5/sliced.3mf` | `81801c92fcd1599bcd2ae7e504527b2ae39e0e64eb1b4ec7c1ab3041b9d77e2f` (G-code `50516a36…`) |
| posed blend `views-u8/AirbusA380-N7.blend` | `a130dd2436802ef4a43262b6aadace9d6ddc62c218cb42f7f6bbcd880bdd3de1` |

**Plate deviations:**
- **P5/P7 split:** the N6 table set is two plates (bogies, legs), so the kit has 7 plates. `--six` drops the legs.
- **P4 in the kit is the re-sliced project plate.** It differs from `p4-r8-fb2` in 46 layers (worst L78, 0.129 mm²) at the same time and grams. G-WIDTH and G-JOINT were re-run on the re-sliced bytes and PASS (`kit18/report-kit18.md`).
- **P1 deposit re-slice:** 2 layers differ, about 0.05 mm³. The published N6 project shows the same effect (3 layers), so it is inherited, not caused by N7.

## B. Gate summary (verbatim lines in §F)

| Gate | Result | Key numbers |
|---|---|---|
| A1 world angles (D5) | PASS | WLG +14.00, BLG +5.00. Controls D15, D8 and sign reversal fail. |
| A2 daylight (A4 calibrated) | PASS, exit 0 | 0 gate fails, 0 PASSED (BAD). (b-cal), (c-cal), (c-gross 0.700) OK. |
| A3 matched view | PASS | P1 BLG −1.78/2.00. P2 RBLG −1.13, LBLG −0.90, RWLG +1.64/2.17, LWLG +0.95/2.42. 6/6 controls OK. |
| G-WIDTH P4 | PASS, 0 fails | Controls a–f OK. (iii) chamfer-0 fails at L85. |
| G-JOINT-A6 (stand) | PASS, 0 PASSED (BAD) | See the residual table below. |
| R3 as-seated | PASS | B 0.615 (cap 0.62; the u7 control at 0.655 fails), W 0.412, N −3.753. |
| G-STAND gear rows | PASS | B static 3.97, sweep 0 mm³. |
| G-STAND peg (A4 + A5 §9) | PASS, exit 0 | P-a 0.0115, P-b 0.095, P-c 0.095 (Δ +0.001). K1 96.8 %, K2 97.9 %, medians ∓0.0300. |
| G-TABLE / TOL (u7) | **FAIL, §8 HARD STOP** | WLG hang 0.0125–0.0176 against 0.050 ± 0.005, pitch +0.102. TOL 30/486 nose 0 %. The N7 table set does not ship; N6 fb4 stays. |
| Kit gates K-BYTES, B0 (P1/P2/P3), G-COST, K-PROJ, P1-IDENTITY | PASS | Phantom controls at 450.01 g, 36:00:01 and a 5th slot all fail. |

**G-JOINT-A6 residuals:**

| Unit | Residual | Tip |
|---|---|---|
| N-stand | +0.000 | 0.120 |
| WR/WL-stand | −0.005 | 0.210 |
| BR/BL-stand | −0.023 | 0.240 |

- Yaw is ≤ 0.05° on every unit.
- The A6 (f) control at ±(0.050 + |r|) fails both ways on every unit.
- Deposited control B-d1, `gjoint-u7.log` (r −0.044), fails.
- Deposited control B-d2, `gjoint-u7-diagB0.075.log` (r +0.212), fails.

The SHAs of both deposited-control logs are in §G.

"P-a ±0.020 detects a uniform ≥0.030 peg change at ≥95 % of witnesses."

## C. Final stand units u8-fb2 (A6), with fallback choice

- **N-stand:** δ +0.025 (A6 §2). The unit is 0.025 longer, about 6 mm real. It also has the A5 §6 45° flange chamfer: without it, G-WIDTH fails at L144 with a 4.53 bridge (deviation recorded in `report-u8.md`).
- **WR/WL-stand:** δ_W print +0.1135, as u7.
- **BR/BL-stand:** the 45° chamfer (worst side in print), re-placed on the flange underside, with the rim land ≥ 0.24.
  - **Fallback 1 (δ 0) was not adopted.** Its (ii) 0.06 snap-off twin, read against its own CAD, reads r −0.024 and is PASSED (BAD). The 10° staircase seat follows the CAD move.
  - Per the A6 §1 order, **fallback 2 (δ print +0.0514, r −0.023) is the first that passes every gate and every control.**
- **DISCLOSURE: B (ii) control margin 0.002.**
  - On u8-fb2, the (ii) twin's own-datum residual is −0.032 against the ±0.03 band, so it fails by only 0.002. Log: `gjoint-u8-fb2-off06.log`.
  - Against the design seat the twin reads −0.093.
- **Open for the challenger: the R3 B reading.**
  - The as-seated gate removes the δ body (+0.0522) and reads **0.615**.
  - The INFO line that also applies the measured residual −0.023 reads **0.638**, above the 0.62 cap.
  - The builder implemented A6's "δ cannot change it physically" as the gate. The lead should confirm which reading is binding.
- **F3 (B leg vertical) was a diagnostic only and was not adopted** (A6 §0.5).

## D. Disclosures for the README (A5 §6.5 and A6 §6)

- **The table set is N6 fb4, unchanged.** N7 changes the stand set only. On the table the main bogies sit level, as in N6.
- **BLG stand seat residual** −0.023 (about 6 mm real); B collar read 0.615 against the cap 0.62; B (ii) control margin 0.002.
- **N-stand:** the unit is lengthened 0.025 (datum fix) and has a 45° flange chamfer.
- **B-stand:** a 45° flange-underside chamfer (in print).
- **Gland:** a 0.7–0.8 tapered collar (was a 0.30 ring).
- **Hub cones:** larger, r 1.25 → 0.80, with step wedges.
- **Tyres:** 0.10 tread flats.
- **Fillets:** door-tip and tenon-foot fillets.
- **Support:** threshold angle 20, per gear object.
- **N tenon:** N-table tenon notes are moot, since the N7 table set does not ship.

## E. Views (`views-u8/`, print colours `*-ams.png` and grey `*-grey.png`; before left, after right, same crop)

- **Owner camera:** `owner-cam-{ams,grey}.png`, plus a world-fixed variant `owner-cam-world-*`.
- **z04:** `z04-main-*`. The body-frame camera at D5 drops below the stand-base rim, so the world-fixed `z04-main-world-*` view is added.
- **r04:** `r04-full-*`.
- **Stand side:** `stand-side-*` and `stand-gear-side-ortho-*`.
- **Table side:** `table-side-*` and `table-gear-side-ortho-*`. The table set is unchanged: before and after differ only by the body-mesh rebuild.
- **Close-ups:** `stand-nlg-*`, `stand-wlg-*` and `stand-blg-*`, plus `*-side-*`.
- **World angles:** `angles.json` (WLG +14.000, BLG +5.000; controls fail).
- **Posed blend:** `AirbusA380-N7.blend` (stand base level, D5).
- **Registration tolerance:** 2 × the cams.json recovery error + 2 px, a method change from the u7 run, noted in `views-u8/README.md`.
- **Pose fix:** `n7_blend_pose.py` now undoes the +45° z layout of the TF5 STLs. The registered body is identical to the published one.

## Pending

- **t1-r2 tail:** when it lands in `n7/t1/handoff/t1r2/`, swap P1 (`--p1`), re-run the kit gates and report the new SHA.
- **Validation:** challenger and shape critic.

## F. Verbatim gate and control lines (final evidence)

### A1/A2 (A4 rules) on u8-fb2 stand seats
`a1a2/u8-fb2-seated.log` sha256 `522b66cccc27e349c5a65c17bc4ff21b964d26ba6d71584548d093a6dc1fb847`
```
GATE D5 cross-check (R/stand/d5.json vs own D5) PASS: max|d| 0.00e+00 (<= 1e-6)
GATE A1 pitch PASS: 5.000 (5.00 +- 0.05)
GATE A1 N pivot z (NLG axle z) PASS: 0.677 (0.69 +- 0.10)
GATE A1 N rake (shoulder centre -> pivot) PASS: -8.507 (-8.50 +- 0.50)
GATE A1 N extension (piston stroke x cos rake) PASS: 1.852 (1.85 +- 0.10)
GATE A1 WR world front-low PASS: 14.000 (14.00 +- 0.50)
GATE A1 WR body trim PASS: 19.000 (19.00 +- 0.30)
GATE A1 WR pivot z PASS: 1.156 (1.15 +- 0.10)
GATE A1 WR rake (shoulder centre -> pivot) PASS: 0.785 (1.00 +- 0.50)
GATE A1 WR extension (piston stroke x cos rake) PASS: 1.681 (1.65 +- 0.10)
GATE A1 WL world front-low PASS: 14.000 (14.00 +- 0.50)
GATE A1 WL body trim PASS: 19.000 (19.00 +- 0.30)
GATE A1 WL pivot z PASS: 1.156 (1.15 +- 0.10)
GATE A1 WL rake (shoulder centre -> pivot) PASS: 0.785 (1.00 +- 0.50)
GATE A1 WL extension (piston stroke x cos rake) PASS: 1.681 (1.65 +- 0.10)
GATE A1 BR world front-low PASS: 5.000 (5.00 +- 0.50)
GATE A1 BR body trim PASS: 10.000 (10.00 +- 0.30)
GATE A1 BR pivot z PASS: 0.536 (0.60 +- 0.10)
GATE A1 BR rake (shoulder centre -> pivot) PASS: 2.689 (2.70 +- 0.50)
GATE A1 BR extension (piston stroke x cos rake) PASS: 2.206 (2.20 +- 0.10)
GATE A1 BL world front-low PASS: 5.000 (5.00 +- 0.50)
GATE A1 BL body trim PASS: 10.000 (10.00 +- 0.30)
GATE A1 BL pivot z PASS: 0.536 (0.60 +- 0.10)
GATE A1 BL rake (shoulder centre -> pivot) PASS: 2.689 (2.70 +- 0.50)
GATE A1 BL extension (piston stroke x cos rake) PASS: 2.206 (2.20 +- 0.10)
GATE A1 stagger WR-BR pivot z PASS: 0.620 (0.55 +- 0.10)
GATE A1 stagger WL-BL pivot z PASS: 0.620 (0.55 +- 0.10)
GATE A1 ATTITUDE PASS: 26 rows, 0 fail, 0 n/a; world WLG 14.00/14.00 BLG 5.00/5.00
NEGATIVE CONTROL OK A1(a N6 k16 stand scene (fb4 tilted bogies, static nose) at D15): 16/26 rows fail: pitch 15.00; N pivot z (NLG axle z) 2.40; WR world front-low 3.00; WR body trim 18.00; WR pivot z 2.34; WL world front-low 3.00; WL body trim 18.00; WL pivot z 2.34; BR world front-low -1.50; BR body trim 13.50; BR pivot z 2.41; BL world front-low -1.50; BL body trim 13.50; BL pivot z 2.41; stagger WR-BR pivot z -0.07; stagger WL-BL pivot z -0.07
NEGATIVE CONTROL OK A1(b both mains at a common trim 14.5): 8/26 rows fail: WR world front-low 9.50; WR body trim 14.50; WL world front-low 9.50; WL body trim 14.50; BR world front-low 9.50; BR body trim 14.50; BL world front-low 9.50; BL body trim 14.50
NEGATIVE CONTROL OK A1(c trim sign reversed): 8/26 rows fail: WR world front-low -24.00; WR body trim -19.00; WL world front-low -24.00; WL body trim -19.00; BR world front-low -15.00; BR body trim -10.00; BL world front-low -15.00; BL body trim -10.00
NEGATIVE CONTROL OK A1(d static NLG (N-table) in the stand set): 3/26 rows fail: N pivot z (NLG axle z) 2.41; N rake (shoulder centre -> pivot) -1.80; N extension (piston stroke x cos rake) 0.00
NEGATIVE CONTROL OK A1(e1 stand set at the D15 matrix): 5/26 rows fail: pitch 15.00; WR world front-low 4.00; WL world front-low 4.00; BR world front-low -5.00; BL world front-low -5.00
NEGATIVE CONTROL OK A1(e2 stand set at the D8 matrix): 5/26 rows fail: pitch 8.00; WR world front-low 11.00; WL world front-low 11.00; BR world front-low 2.00; BL world front-low 2.00
NEGATIVE CONTROL OK A1(f table set posed on the stand (D5)): 25/26 rows fail: N pivot z (NLG axle z) 2.41; N rake (shoulder centre -> pivot) -1.80; N extension (piston stroke x cos rake) 0.00; WR world front-low -4.94; WR body trim 0.06; WR pivot z 2.84; WR rake (shoulder centre -> pivot) -0.00; WR extension (piston stroke x cos rake) 0.00; WL world front-low -4.94; WL body trim 0.06; WL pivot z 2.84; WL rake (shoulder centre -> pivot) -0.00; WL extension (piston stroke x c
GATE A2 stand N tyres to nose-bay doors PASS: 4.796 (>= 1.00)
GATE A2 stand WR tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 stand WR tyres to own leg door PASS: 2.589 (>= 1.00)
GATE A2 stand WL tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 stand WL tyres to own leg door PASS: 2.589 (>= 1.00)
GATE A2 stand BR tyre 0 top to skin above (Z) PASS: 5.198 (>= 2.00)
GATE A2 stand BR tyre 1 top to skin above (Z) PASS: 7.474 (>= 2.00)
GATE A2 stand BR tyre 2 top to skin above (Z) PASS: 4.046 (>= 2.00)
GATE A2 stand BR tyre 3 top to skin above (Z) PASS: 6.288 (>= 2.00)
GATE A2 stand BR tyre 4 top to skin above (Z) PASS: 3.063 (>= 2.00)
GATE A2 stand BR tyre 5 top to skin above (Z) PASS: 5.235 (>= 2.00)
GATE A2 stand BR tyres 3D min gap to airframe (no interference; report) PASS: 3.000 (>= 0.00)
GATE A2 stand BL tyre 0 top to skin above (Z) PASS: 7.474 (>= 2.00)
GATE A2 stand BL tyre 1 top to skin above (Z) PASS: 5.198 (>= 2.00)
GATE A2 stand BL tyre 2 top to skin above (Z) PASS: 6.288 (>= 2.00)
GATE A2 stand BL tyre 3 top to skin above (Z) PASS: 4.046 (>= 2.00)
GATE A2 stand BL tyre 4 top to skin above (Z) PASS: 5.235 (>= 2.00)
GATE A2 stand BL tyre 5 top to skin above (Z) PASS: 3.063 (>= 2.00)
GATE A2 stand BL tyres 3D min gap to airframe (no interference; report) PASS: 3.000 (>= 0.00)
GATE A2 stand unit N to unit WR PASS: 2.000 (>= 0.50)
GATE A2 stand unit N to unit WL PASS: 2.000 (>= 0.50)
GATE A2 stand unit N to unit BR PASS: 2.000 (>= 0.50)
GATE A2 stand unit N to unit BL PASS: 2.000 (>= 0.50)
GATE A2 stand unit WR to unit WL PASS: 2.000 (>= 0.50)
GATE A2 stand unit WR to unit BR PASS: 2.000 (>= 0.50)
GATE A2 stand unit WR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 stand unit WL to unit BR PASS: 2.000 (>= 0.50)
GATE A2 stand unit WL to unit BL PASS: 2.000 (>= 0.50)
GATE A2 stand unit BR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table N tyres to nose-bay doors PASS: 3.061 (>= 1.00)
GATE A2 table WR tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 table WR tyres to own leg door PASS: 2.077 (>= 1.00)
GATE A2 table WL tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 table WL tyres to own leg door PASS: 2.077 (>= 1.00)
GATE A2 table BR tyre 0 top to skin above (Z) PASS: 1.746 (>= 1.50)
GATE A2 table BR tyre 1 top to skin above (Z) PASS: 4.042 (>= 1.50)
GATE A2 table BR tyre 2 top to skin above (Z) PASS: 1.756 (>= 1.50)
GATE A2 table BR tyre 3 top to skin above (Z) PASS: 4.007 (>= 1.50)
GATE A2 table BR tyre 4 top to skin above (Z) PASS: 1.936 (>= 1.50)
GATE A2 table BR tyre 5 top to skin above (Z) PASS: 4.113 (>= 1.50)
GATE A2 table BR tyres 3D min gap to airframe (no interference; report) PASS: 1.707 (>= 0.00)
GATE A2 table BL tyre 0 top to skin above (Z) PASS: 4.042 (>= 1.50)
GATE A2 table BL tyre 1 top to skin above (Z) PASS: 1.746 (>= 1.50)
GATE A2 table BL tyre 2 top to skin above (Z) PASS: 4.007 (>= 1.50)
GATE A2 table BL tyre 3 top to skin above (Z) PASS: 1.756 (>= 1.50)
GATE A2 table BL tyre 4 top to skin above (Z) PASS: 4.113 (>= 1.50)
GATE A2 table BL tyre 5 top to skin above (Z) PASS: 1.936 (>= 1.50)
GATE A2 table BL tyres 3D min gap to airframe (no interference; report) PASS: 1.707 (>= 0.00)
GATE A2 table unit N to unit WR PASS: 2.000 (>= 0.50)
GATE A2 table unit N to unit WL PASS: 2.000 (>= 0.50)
GATE A2 table unit N to unit BR PASS: 2.000 (>= 0.50)
GATE A2 table unit N to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table unit WR to unit WL PASS: 2.000 (>= 0.50)
GATE A2 table unit WR to unit BR PASS: 2.000 (>= 0.50)
GATE A2 table unit WR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table unit WL to unit BR PASS: 2.000 (>= 0.50)
GATE A2 table unit WL to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table unit BR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 DAYLIGHT PASS: 58 rows, 0 fail; minima stand BLG 3D (report) 3.000, stand BLG skin 3.063, stand NLG doors 4.796, stand WLG air 3.000, stand WLG door 2.589, stand unit-unit 2.000, table BLG 3D (report) 1.707, table BLG skin 1.746, table NLG doors 3.061, table WLG air 3.000, table WLG door 2.077, table unit-unit 2.000
NEGATIVE CONTROL OK A2(a N6 0.20-extension BLG (fb4 tilted bogies) in the stand set): 2/21 rows fail: stand BR tyre 2 top to skin above (Z) 0.717; stand BL tyre 2 top to skin above (Z) 0.717
NEGATIVE CONTROL OK A2(b-cal stand: BLG aft axle raised margin+0.050, must fail reading limit-0.050): stand; raise BR 1.113 (margin 1.063 + 0.050, row 'stand BR tyre 4 top to skin above (Z)', limit 2.00), BL 1.113 (margin 1.063 + 0.050, row 'stand BL tyre 5 top to skin above (Z)', limit 2.00); reading BR 1.950, BL 1.950 (want 1.950 +- 0.005 at 0.001: ok); locality ok: failing ['stand BL tyre 5 top to skin above (Z)', 'stand BR tyre 4 top to skin above (Z)'] (expected ['stand BL tyre 5 top to skin above (Z)', 'stand BR tyre 4 top to skin above (Z)']); changed > 0.005: stand BL tyre 4 top to skin above (Z) -1.113; stand BL tyre 5 top to skin above (Z) -1.113; stand BL tyres 3D min gap to airframe (no interference; report) -1.090; stand BR tyre 4 top to skin above (Z) -1.113; stand BR tyre 5 top to skin above (Z) -1.113; stand BR tyres 3D min gap to airframe (no interference; report) -1.090; outside the moved body: none (<= 0.005)
GATE A2 resolution (b) stand: BLG aft axle raised margin-0.050 passes reading limit+0.050 PASS: stand; raise BR 1.013 (margin 1.063 - 0.050, row 'stand BR tyre 4 top to skin above (Z)', limit 2.00), BL 1.013 (margin 1.063 - 0.050, row 'stand BL tyre 5 top to skin above (Z)', limit 2.00); reading BR 2.050, BL 2.050 (want 2.050 +- 0.005 at 0.001: ok); locality ok: failing [] (expected []); changed > 0.005: stand BL tyre 4 top to skin above (Z) -1.013; stand BL tyre 5 top to skin above (Z) -1.013; stand BL tyres 3D min gap to airframe (no interference; report) -0.992; stand BR tyre 4 top to skin above (Z) -1.013; stand BR tyre 5 top to skin above (Z) -1.013; stand BR tyres 3D min gap to airframe (no interference; report) -0.992; outside the moved body: none (<= 0.005)
NEGATIVE CONTROL OK A2(c-cal stand: WLG door lowered to the first failing 0.05 step, must read in [0.950, 1.000)): WR lowered 2.30 (row 'stand WR tyres to own leg door', as-built 2.589, margin 1.589), WL lowered 2.30 (row 'stand WL tyres to own leg door', as-built 2.589, margin 1.589); reading WR 0.993, WL 0.993 (ok); locality ok: failing ['stand WL tyres to own leg door', 'stand WR tyres to own leg door'] (expected ['stand WL tyres to own leg door', 'stand WR tyres to own leg door']); changed > 0.005: stand WL tyres to own leg door -1.596; stand WR tyres to own leg door -1.596; outside the moved body: none (<= 0.005)
GATE A2 resolution (c) stand: previous step passes reading in [1.000, 1.050] PASS: WR lowered 2.25, WL lowered 2.25; reading WR 1.019, WL 1.019; locality ok: failing [] (expected []); changed > 0.005: stand WL tyres to own leg door -1.570; stand WR tyres to own leg door -1.570; outside the moved body: none (<= 0.005)
NEGATIVE CONTROL OK A2(b-cal table: BLG aft axle raised margin+0.050, must fail reading limit-0.050): table; raise BR 0.486 (margin 0.436 + 0.050, row 'table BR tyre 4 top to skin above (Z)', limit 1.50), BL 0.486 (margin 0.436 + 0.050, row 'table BL tyre 5 top to skin above (Z)', limit 1.50); reading BR 1.450, BL 1.450 (want 1.450 +- 0.005 at 0.001: ok); locality ok: failing ['table BL tyre 5 top to skin above (Z)', 'table BR tyre 4 top to skin above (Z)'] (expected ['table BL tyre 5 top to skin above (Z)', 'table BR tyre 4 top to skin above (Z)']); changed > 0.005: table BL tyre 4 top to skin above (Z) -0.486; table BL tyre 5 top to skin above (Z) -0.486; table BL tyres 3D min gap to airframe (no interference; report) -0.287; table BR tyre 4 top to skin above (Z) -0.486; table BR tyre 5 top to skin above (Z) -0.486; table BR tyres 3D min gap to airframe (no interference; report) -0.287; outside the moved body: none (<= 0.005)
GATE A2 resolution (b) table: BLG aft axle raised margin-0.050 passes reading limit+0.050 PASS: table; raise BR 0.386 (margin 0.436 - 0.050, row 'table BR tyre 4 top to skin above (Z)', limit 1.50), BL 0.386 (margin 0.436 - 0.050, row 'table BL tyre 5 top to skin above (Z)', limit 1.50); reading BR 1.550, BL 1.550 (want 1.550 +- 0.005 at 0.001: ok); locality ok: failing [] (expected []); changed > 0.005: table BL tyre 4 top to skin above (Z) -0.386; table BL tyre 5 top to skin above (Z) -0.386; table BL tyres 3D min gap to airframe (no interference; report) -0.189; table BR tyre 4 top to skin above (Z) -0.386; table BR tyre 5 top to skin above (Z) -0.386; table BR tyres 3D min gap to airframe (no interference; report) -0.189; outside the moved body: none (<= 0.005)
NEGATIVE CONTROL OK A2(c-cal table: WLG door lowered to the first failing 0.05 step, must read in [0.950, 1.000)): WR lowered 1.60 (row 'table WR tyres to own leg door', as-built 2.077, margin 1.077), WL lowered 1.60 (row 'table WL tyres to own leg door', as-built 2.077, margin 1.077); reading WR 0.993, WL 0.993 (ok); locality ok: failing ['table WL tyres to own leg door', 'table WR tyres to own leg door'] (expected ['table WL tyres to own leg door', 'table WR tyres to own leg door']); changed > 0.005: table WL tyres to own leg door -1.084; table WR tyres to own leg door -1.084; outside the moved body: none (<= 0.005)
GATE A2 resolution (c) table: previous step passes reading in [1.000, 1.050] PASS: WR lowered 1.55, WL lowered 1.55; reading WR 1.020, WL 1.020; locality ok: failing [] (expected []); changed > 0.005: table WL tyres to own leg door -1.057; table WR tyres to own leg door -1.057; outside the moved body: none (<= 0.005)
NEGATIVE CONTROL OK A2(c-gross both sets: door moved toward the nearest tyre by (gap-1.00)+0.30, must fail reading 0.70 +- 0.02): reading 'stand WR tyres to own leg door' 0.700, 'stand WL tyres to own leg door' 0.700, 'table WR tyres to own leg door' 0.700, 'table WL tyres to own leg door' 0.700 (ok); locality ok: failing ['stand WL tyres to own leg door', 'stand WR tyres to own leg door', 'table WL tyres to own leg door', 'table WR tyres to own leg door'] (expected ['stand WL tyres to own leg door', 'stand WR tyres to own leg door', 'table WL tyres to own leg door', 'table WR tyres to own leg door']); changed > 0.005: stand WL tyres to own leg door -1.889; stand WR tyres to own leg door -1.889; table WL tyres to own leg door -1.377; table WR tyres to own leg door -1.377; outside the moved body: none (<= 0.005)
RESULT A1/A2: PASS (gate fails 0, controls passed 0)
```

### A3 matched-view gate on u8-fb2 stand seats
`a3/u8-fb2-seated.log` sha256 `3fa64f992b40781e785b29eba27dc33d1544955d00bff571807a7939189e3c30`
```
GATE A3 MATCHED VIEW (A2 s4) PASS: P1.BLG -1.78/2.00, P2.RBLG -1.13/2.00, P2.LBLG -0.90/2.00, P2.RWLG +1.64/2.17, P2.LWLG +0.95/2.42; piston WLG 2.870 / BLG 3.600 mm
NEGATIVE CONTROL OK A3 (a) N6 pose (k16 fb4 T-posed bogies, D15) FAILS: body trims WLG 18.00 / BLG 13.50; P1.BLG +1.74/2.00, P2.RBLG +3.25/2.00, P2.LBLG +3.40/2.00, P2.RWLG +0.20/2.17, P2.LWLG -0.42/2.42; out: P2.RBLG, P2.LBLG
NEGATIVE CONTROL OK A3 (b) BLG 7.0 (-3) FAILS: body trims WLG 19.00 / BLG 7.00; P1.BLG -4.81/2.00, P2.RBLG -4.86/2.00, P2.LBLG -4.57/2.00, P2.RWLG +1.64/2.17, P2.LWLG +0.95/2.42; out: P1.BLG, P2.RBLG, P2.LBLG
NEGATIVE CONTROL OK A3 (c) BLG 13.0 (+3) FAILS: body trims WLG 19.00 / BLG 13.00; P1.BLG +1.26/2.00, P2.RBLG +2.72/2.00, P2.LBLG +2.88/2.00, P2.RWLG +1.64/2.17, P2.LWLG +0.95/2.42; out: P2.RBLG, P2.LBLG
NEGATIVE CONTROL OK A3 (d) BLG 14.0 (old ruling) FAILS: body trims WLG 19.00 / BLG 14.00; P1.BLG +2.28/2.00, P2.RBLG +4.03/2.00, P2.LBLG +4.17/2.00, P2.RWLG +1.64/2.17, P2.LWLG +0.95/2.42; out: P1.BLG, P2.RBLG, P2.LBLG
NEGATIVE CONTROL OK A3 (e) WLG/BLG trims swapped (WLG 10.0, BLG 19.0) FAILS: body trims WLG 10.00 / BLG 19.00; P1.BLG +7.39/2.00, P2.RBLG +10.75/2.00, P2.LBLG +10.76/2.00, P2.RWLG -10.25/2.17, P2.LWLG -10.44/2.42; out: P1.BLG, P2.RBLG, P2.LBLG, P2.RWLG, P2.LWLG
NEGATIVE CONTROL OK A3 (f) WLG 15.0 (-4) FAILS: body trims WLG 15.00 / BLG 10.00; P1.BLG -1.78/2.00, P2.RBLG -1.13/2.00, P2.LBLG -0.90/2.00, P2.RWLG -3.77/2.17, P2.LWLG -4.22/2.42; out: P2.RWLG, P2.LWLG
```

### G-WIDTH P4 p4-r8-fb2 (controls a-f)
`gwidth/p4-r8-fb2.log` sha256 `9de0b647b1857ebb2acf7141e7b5f9cf9f58a2007f5319e0327baeb6b092b24c`
```
GATE G-WIDTH p4-r8-fb2 PASS (0 fails)
  control (a delete a torque link) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.000 at t 0.09 layer 32 xyz [101.04, 110.0, 3.91], missing 40/44, connected False] -> NEGATIVE CONTROL OK
  control (b 0.40 spur over >= 2 layers (BTA)) on BR-stand: new fails 1 [BR-stand BTA: min 0.399 at t 0.46 layer 47 xyz [96.11, 110.0, 5.61], missing 0/179, connected True] -> NEGATIVE CONTROL OK
  control (c 0.06 root cut (lower link)) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.460 at t 0.16 layer 34 xyz [101.12, 110.0, 4.04], missing 0/44, connected False] -> NEGATIVE CONTROL OK
  control (d wrong-layer-only brace landing) on BR-stand: new fails 2 [BR-stand drag brace upper: min 0.000 at t 0.40 layer 84 xyz [98.32, 110.0, 10.06], missing 3/43, connected False; BR-stand: 2 bodies; BR-stand isolated start layer 85 z 10.28 area 0.5492 on_support False print xy [-1.84, -0.0]] -> NEGATIVE CONTROL OK
  control (e support inside the tenon) on BR-stand: new fails 1 [BR-stand support inside tenon: 0.0706 mm2 from layer (81, 9.8)] -> NEGATIVE CONTROL OK
  control (f first layer clipped 0.15) on BR-stand: new fails 6 [BR-stand first-layer tread BR-stand ax0 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax0 w- landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w- landing 0.000 < 0.45; ] -> NEGATIVE CONTROL OK
```

### G-WIDTH (iii) chamfer-0 control
`gwidth/c-u7-ch0-BR.log` sha256 `3c047843dbe945133725a210ef8d07d0a7ba115d02dc80f0732f7410bbd4b43a`
```
GATE G-WIDTH c-u7-ch0-BR FAIL (1 fails)
  control (a delete a torque link) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.000 at t 0.09 layer 32 xyz [101.04, 110.0, 3.91], missing 40/44, connected False] -> NEGATIVE CONTROL OK
  control (b 0.40 spur over >= 2 layers (BTA)) on BR-stand: new fails 1 [BR-stand BTA: min 0.399 at t 0.46 layer 47 xyz [96.11, 110.0, 5.61], missing 0/179, connected True] -> NEGATIVE CONTROL OK
  control (c 0.06 root cut (lower link)) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.460 at t 0.16 layer 34 xyz [101.12, 110.0, 4.04], missing 0/44, connected False] -> NEGATIVE CONTROL OK
  control (d wrong-layer-only brace landing) on BR-stand: new fails 2 [BR-stand drag brace upper: min 0.000 at t 0.40 layer 84 xyz [98.32, 110.0, 10.06], missing 3/43, connected False; BR-stand: 2 bodies; BR-stand isolated start layer 85 z 10.28 area 0.5491 on_support False print xy [-1.84, -0.0]] -> NEGATIVE CONTROL OK
  control (e support inside the tenon) on BR-stand: new fails 1 [BR-stand support inside tenon: 0.0706 mm2 from layer (81, 9.8)] -> NEGATIVE CONTROL OK
  control (f first layer clipped 0.15) on BR-stand: new fails 6 [BR-stand first-layer tread BR-stand ax0 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax0 w- landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w- landing 0.000 < 0.45; ] -> NEGATIVE CONTROL OK
```

### G-JOINT-A6 stand u8-fb2
`gjoint-u8-fb2.log` sha256 `f35000682861e05f5e43fbf30b1efab76e357b562eec2c24fae248ee49e71afd`
```
CONTROL G-JOINT N-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.75 + rock 0.00 = 3.75 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT N-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.66 + rock 0.00 = 3.66 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT N-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.05 + rock 5.22 = 5.26 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 5.10 = 5.14
CONTROL G-JOINT N-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, 0.0, 0.129, 0.257]: yaw 0.05 + rock 0.00 = 0.05 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT N-stand (a) key swollen 0.123/side: clearance X -0.021 Y -0.015 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': 0.003, 'X-': 0.045, 'Y+': 0.107, 'Y-': -0.02}, clearance X 0.024 Y 0.044 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.024 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (b) 180 deg at nominal pose: sides {'X+': 0.024, 'X-': 0.015, 'Y+': 0.107, 'Y-': 0.105}, clearance X 0.019 Y 0.106 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.019 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.065 (dev -0.040) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (19.40, -1.00): seat dz -0.135 (dev -0.110) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.480, blocked ['shoulder', 'tip']), Y offset 0.297, min side gap -0.190 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted low by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz -0.075 (dev -0.050, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted high by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz +0.025 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT N-stand  clearance X 0.102 Y 0.103 per side (0.06-0.12; sides X+ 0.002 X- 0.201 Y+ 0.103 Y- 0.104) | insertion free | seat dz -0.025 vs datum CAD placement -0.025 (residual +0.000, +-0.03; INFO land - CAD shoulder -0.100; shoulder stop -0.02 tip stop 0.1 pad stop None, start counts (0, 0, 0)) | tip 0.120 (>=0.10) | engagement 3.40 (>=2.0) | yaw biased 0.05 + rock 0.00 = 0.05 deg (<=1.5; hull contacts (y, g) [[-0.6429, 0.0027], [0.6429, 0.0017]], centre proud -0.002; INFO worst single level 0.24 at z 17.50, old L/R yaw 0.12, wall range 0.007) free 5.30 (report, cap 6) | station aft +0.002 Y 0.000 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WR-stand (y1+) 0.10 bump at the wall end rows [0.915]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.54 + 0.00 = 2.54
CONTROL G-JOINT WR-stand (y1-) 0.10 bump at the wall end rows [-0.915]: yaw 3.37 + rock 0.00 = 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.37 + 0.00 = 3.37
CONTROL G-JOINT WR-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT WR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 + rock 0.00 = 0.00 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.00 + 0.00 = 0.00
CONTROL G-JOINT WR-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, 26.22): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (e) Y shift 0.30: seat dz -0.035 (dev -0.035, blocked ['tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WR-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.111 Y- 0.066) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.41, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.915, -0.01], [0.7843, -0.01]], centre proud +0.000; INFO worst single level 1.16 at z 14.60, old L/R yaw 0.25, wall range 0.103) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WL-stand (y1+) 0.10 bump at the wall end rows [0.915]: yaw 3.37 + rock 0.00 = 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.37 + 0.00 = 3.37
CONTROL G-JOINT WL-stand (y1-) 0.10 bump at the wall end rows [-0.915]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.54 + 0.00 = 2.54
CONTROL G-JOINT WL-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT WL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 + rock 0.00 = 0.00 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.00 + 0.00 = 0.00
CONTROL G-JOINT WL-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.106, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.105, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, -26.19): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (e) Y shift 0.30: seat dz +0.305 (dev +0.305, blocked ['shoulder', 'tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WL-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.066 Y- 0.111) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.4, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.7843, -0.01], [0.915, -0.01]], centre proud +0.000; INFO worst single level 1.19 at z 14.60, old L/R yaw 0.24, wall range 0.102) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BR-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.13 + 0.00 = 3.13
CONTROL G-JOINT BR-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.23 + rock 0.00 = 3.23 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.23 + 0.00 = 3.23
CONTROL G-JOINT BR-stand (y2) 0.10 bump at the centre rows [-0.0]: yaw 0.05 + rock 5.22 = 5.26 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 5.19 = 5.24
CONTROL G-JOINT BR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.05 + rock 0.00 = 0.05 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT BR-stand (a) key swollen 0.115/side: clearance X -0.020 Y -0.045 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.003, 'X-': 0.042, 'Y+': 0.061, 'Y-': 0.042}, clearance X 0.020 Y 0.052 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': 0.041, 'Y+': 0.063, 'Y-': 0.042}, clearance X 0.016 Y 0.053 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.016 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.115 (dev -0.063) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (147.06, 9.59): seat dz -0.185 (dev -0.133) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (e) Y shift 0.30: seat dz -0.035 (dev +0.017, blocked ['tip']), Y offset 0.302, min side gap -0.230 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted low by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.148 (dev -0.096, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted high by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.002 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BR-stand clearance X 0.095 Y 0.077 per side (0.06-0.12; sides X+ -0.004 X- 0.195 Y+ 0.062 Y- 0.092) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.054; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw biased 0.05 + rock 0.00 = 0.05 deg (<=1.5; hull contacts (y, g) [[-0.9, -0.0044], [0.9, -0.0029]], centre proud -0.000; INFO worst single level 0.61 at z 8.66, old L/R yaw 0.20, wall range 0.101) free 4.00 (report, cap 6) | station aft -0.004 Y 0.015 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BL-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.40 + rock 0.00 = 3.40 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.40 + 0.00 = 3.40
CONTROL G-JOINT BL-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.18 + rock 0.00 = 3.18 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.96 + 0.00 = 2.96
CONTROL G-JOINT BL-stand (y2) 0.10 bump at the centre rows [-0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT BL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.31 + rock 0.00 = 0.31 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.31 + 0.00 = 0.31
CONTROL G-JOINT BL-stand (a) key swollen 0.105/side: clearance X -0.018 Y -0.030 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.003, 'X-': 0.042, 'Y+': 0.05, 'Y-': 0.064}, clearance X 0.020 Y 0.057 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BL-stand (b) 180 deg at nominal pose: sides {'X+': -0.002, 'X-': 0.042, 'Y+': 0.05, 'Y-': 0.066}, clearance X 0.020 Y 0.058 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.115 (dev -0.063) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (146.92, -11.42): seat dz -0.185 (dev -0.133) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.507, blocked ['shoulder', 'tip']), Y offset 0.300, min side gap -0.220 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted low by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.148 (dev -0.096, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted high by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.002 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BL-stand clearance X 0.085 Y 0.080 per side (0.06-0.12; sides X+ -0.010 X- 0.180 Y+ 0.096 Y- 0.064) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.054; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.2571, -0.01], [0.9, -0.01]], centre proud +0.000; INFO worst single level 0.66 at z 8.66, old L/R yaw 0.26, wall range 0.101) free 4.16 (report, cap 6) | station aft -0.010 Y 0.016 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
G-JOINT ALL PASS; controls ALL NEGATIVE CONTROL OK
```

### G-JOINT-A6 (ii) B snap-off twin u8-fb2-off06
`gjoint-u8-fb2-off06.log` sha256 `6e8bb14fb9b3f75513ffcd64441d4931dcaa2486f314f7b5954f36e96e1a7788`
```
CONTROL G-JOINT N-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.75 + rock 0.00 = 3.75 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT N-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.66 + rock 0.00 = 3.66 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT N-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.05 + rock 5.22 = 5.26 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 5.10 = 5.14
CONTROL G-JOINT N-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, 0.0, 0.129, 0.257]: yaw 0.05 + rock 0.00 = 0.05 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT N-stand (a) key swollen 0.123/side: clearance X -0.021 Y -0.015 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': 0.003, 'X-': 0.045, 'Y+': 0.107, 'Y-': -0.02}, clearance X 0.024 Y 0.044 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.024 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (b) 180 deg at nominal pose: sides {'X+': 0.024, 'X-': 0.015, 'Y+': 0.107, 'Y-': 0.105}, clearance X 0.019 Y 0.106 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.019 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.065 (dev -0.040) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (19.40, -1.00): seat dz -0.135 (dev -0.110) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.480, blocked ['shoulder', 'tip']), Y offset 0.297, min side gap -0.190 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted low by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz -0.075 (dev -0.050, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted high by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz +0.025 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT N-stand  clearance X 0.102 Y 0.103 per side (0.06-0.12; sides X+ 0.002 X- 0.201 Y+ 0.103 Y- 0.104) | insertion free | seat dz -0.025 vs datum CAD placement -0.025 (residual +0.000, +-0.03; INFO land - CAD shoulder -0.100; shoulder stop -0.02 tip stop 0.1 pad stop None, start counts (0, 0, 0)) | tip 0.120 (>=0.10) | engagement 3.40 (>=2.0) | yaw biased 0.05 + rock 0.00 = 0.05 deg (<=1.5; hull contacts (y, g) [[-0.6429, 0.0027], [0.6429, 0.0017]], centre proud -0.002; INFO worst single level 0.24 at z 17.50, old L/R yaw 0.12, wall range 0.007) free 5.30 (report, cap 6) | station aft +0.002 Y 0.000 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WR-stand (y1+) 0.10 bump at the wall end rows [0.915]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.54 + 0.00 = 2.54
CONTROL G-JOINT WR-stand (y1-) 0.10 bump at the wall end rows [-0.915]: yaw 3.37 + rock 0.00 = 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.37 + 0.00 = 3.37
CONTROL G-JOINT WR-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT WR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 + rock 0.00 = 0.00 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.00 + 0.00 = 0.00
CONTROL G-JOINT WR-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, 26.22): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (e) Y shift 0.30: seat dz -0.035 (dev -0.035, blocked ['tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WR-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.111 Y- 0.066) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.41, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.915, -0.01], [0.7843, -0.01]], centre proud +0.000; INFO worst single level 1.16 at z 14.60, old L/R yaw 0.25, wall range 0.103) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WL-stand (y1+) 0.10 bump at the wall end rows [0.915]: yaw 3.37 + rock 0.00 = 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.37 + 0.00 = 3.37
CONTROL G-JOINT WL-stand (y1-) 0.10 bump at the wall end rows [-0.915]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.54 + 0.00 = 2.54
CONTROL G-JOINT WL-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT WL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 + rock 0.00 = 0.00 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.00 + 0.00 = 0.00
CONTROL G-JOINT WL-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.106, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.105, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, -26.19): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (e) Y shift 0.30: seat dz +0.305 (dev +0.305, blocked ['shoulder', 'tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WL-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.066 Y- 0.111) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.4, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.7843, -0.01], [0.915, -0.01]], centre proud +0.000; INFO worst single level 1.19 at z 14.60, old L/R yaw 0.24, wall range 0.102) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BR-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.13 + 0.00 = 3.13
CONTROL G-JOINT BR-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.23 + rock 0.00 = 3.23 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.23 + 0.00 = 3.23
CONTROL G-JOINT BR-stand (y2) 0.10 bump at the centre rows [-0.0]: yaw 0.05 + rock 5.22 = 5.26 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 5.19 = 5.24
CONTROL G-JOINT BR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.05 + rock 0.00 = 0.05 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT BR-stand (a) key swollen 0.115/side: clearance X -0.020 Y -0.045 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.003, 'X-': 0.042, 'Y+': 0.061, 'Y-': 0.042}, clearance X 0.020 Y 0.052 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': 0.041, 'Y+': 0.063, 'Y-': 0.042}, clearance X 0.016 Y 0.053 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.016 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.185 (dev -0.072) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (146.94, 11.45): seat dz -0.255 (dev -0.142) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (e) Y shift 0.30: seat dz -0.035 (dev +0.078, blocked ['tip']), Y offset 0.302, min side gap -0.230 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted low by 0.082 (= 0.030 + |r| 0.032 + 0.020): seat dz -0.227 (dev -0.114, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted high by 0.082 (= 0.030 + |r| 0.032 + 0.020): seat dz -0.063 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BR-stand clearance X 0.095 Y 0.077 per side (0.06-0.12; sides X+ -0.004 X- 0.195 Y+ 0.062 Y- 0.092) | insertion free | seat dz -0.145 vs datum CAD placement -0.113 (residual -0.032, +-0.03; INFO land - CAD shoulder -0.115; shoulder stop -0.14 tip stop 0.11 pad stop None, start counts (0, 0, 0)) | tip 0.250 (>=0.10) | engagement 2.55 (>=2.0) | yaw biased 0.05 + rock 0.00 = 0.05 deg (<=1.5; hull contacts (y, g) [[-0.9, -0.0044], [0.9, -0.0029]], centre proud -0.000; INFO worst single level 0.63 at z 8.66, old L/R yaw 0.21, wall range 0.101) free 4.00 (report, cap 6) | station aft -0.004 Y 0.015 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> FAIL
CONTROL G-JOINT BL-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.41 + rock 0.00 = 3.41 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.41 + 0.00 = 3.41
CONTROL G-JOINT BL-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.18 + rock 0.00 = 3.18 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.95 + 0.00 = 2.95
CONTROL G-JOINT BL-stand (y2) 0.10 bump at the centre rows [-0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT BL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.32 + rock 0.00 = 0.32 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.32 + 0.00 = 0.32
CONTROL G-JOINT BL-stand (a) key swollen 0.114/side: clearance X -0.018 Y -0.030 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.003, 'X-': 0.042, 'Y+': 0.05, 'Y-': 0.064}, clearance X 0.020 Y 0.057 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BL-stand (b) 180 deg at nominal pose: sides {'X+': -0.001, 'X-': 0.042, 'Y+': 0.05, 'Y-': 0.066}, clearance X 0.020 Y 0.058 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.185 (dev -0.072) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (146.92, -11.42): seat dz -0.255 (dev -0.142) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.568, blocked ['shoulder', 'tip']), Y offset 0.300, min side gap -0.220 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted low by 0.082 (= 0.030 + |r| 0.032 + 0.020): seat dz -0.227 (dev -0.114, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted high by 0.082 (= 0.030 + |r| 0.032 + 0.020): seat dz -0.063 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BL-stand clearance X 0.094 Y 0.080 per side (0.06-0.12; sides X+ -0.010 X- 0.197 Y+ 0.096 Y- 0.064) | insertion free | seat dz -0.145 vs datum CAD placement -0.113 (residual -0.032, +-0.03; INFO land - CAD shoulder -0.115; shoulder stop -0.14 tip stop 0.11 pad stop None, start counts (0, 0, 0)) | tip 0.250 (>=0.10) | engagement 2.55 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.2571, -0.01], [0.9, -0.01]], centre proud +0.000; INFO worst single level 0.66 at z 8.66, old L/R yaw 0.26, wall range 0.101) free 4.16 (report, cap 6) | station aft -0.010 Y 0.016 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> FAIL
G-JOINT ALL FAIL; controls ALL NEGATIVE CONTROL OK
```

### G-JOINT-A6 control summary u8-fb2
`gjoint-a6-ctrl-u8-fb2.log` sha256 `535e585a6028680c950506a94101289a15072eed0668128c32022fbf8ccc83fa`
```
GATE G-JOINT-A6 N-stand seat dz -0.025 vs design seat -0.025 residual +0.000 (+-0.03) -> PASS
GATE G-JOINT-A6 WR-stand seat dz -0.005 vs design seat +0.000 residual -0.005 (+-0.03) -> PASS
GATE G-JOINT-A6 WL-stand seat dz -0.005 vs design seat +0.000 residual -0.005 (+-0.03) -> PASS
GATE G-JOINT-A6 BR-stand seat dz -0.075 vs design seat -0.052 residual -0.023 (+-0.03) -> PASS
GATE G-JOINT-A6 BL-stand seat dz -0.075 vs design seat -0.052 residual -0.023 (+-0.03) -> PASS
CONTROL G-JOINT-A6 in-script controls (corrected f, d, a, b, c, e, y): 60 lines, 0 PASSED (BAD) -> NEGATIVE CONTROL OK
CONTROL G-JOINT-A6 N-stand (ii) snap-off 0.06 (own CAD datum -0.025, as u7): seat dz -0.025 residual +0.000 -> gate PASS -> CONTROL PASSED (BAD) | INFO same deposit vs the u8 design seat -0.025: residual +0.000 -> PASS; deposit moved +0.000 vs u8 (CAD moved +0.000)
CONTROL G-JOINT-A6 BR-stand (ii) snap-off 0.06 (own CAD datum -0.113, as u7): seat dz -0.145 residual -0.032 -> gate FAIL -> NEGATIVE CONTROL OK | INFO same deposit vs the u8 design seat -0.052: residual -0.093 -> FAIL; deposit moved -0.070 vs u8 (CAD moved -0.061)
CONTROL G-JOINT-A6 BL-stand (ii) snap-off 0.06 (own CAD datum -0.113, as u7): seat dz -0.145 residual -0.032 -> gate FAIL -> NEGATIVE CONTROL OK | INFO same deposit vs the u8 design seat -0.052: residual -0.093 -> FAIL; deposit moved -0.070 vs u8 (CAD moved -0.061)
CONTROL G-JOINT-A6 B-d1 BR-stand u7 delta print -0.0386 (P4 p4-r7): deposited residual -0.044 (seat dz -0.005 vs datum +0.039) vs band +-0.03 -> NEGATIVE CONTROL OK; log gjoint-u7.log sha256 82f2725ff2db77a04ed1f86dbb78c8d13bdc074febbf463dd72c30f3044139ed
CONTROL G-JOINT-A6 B-d1 BL-stand u7 delta print -0.0386 (P4 p4-r7): deposited residual -0.044 (seat dz -0.005 vs datum +0.039) vs band +-0.03 -> NEGATIVE CONTROL OK; log gjoint-u7.log sha256 82f2725ff2db77a04ed1f86dbb78c8d13bdc074febbf463dd72c30f3044139ed
CONTROL G-JOINT-A6 B-d2 BR-stand diagB delta print +0.0364 (coupon c-u7-diagB0.075): deposited residual +0.212 (seat dz +0.175 vs datum -0.037) vs band +-0.03 -> NEGATIVE CONTROL OK; log gjoint-u7-diagB0.075.log sha256 3ce392c4221d93e43006684a5aa15098f07dace1835ea761e57f008e2721da31
INFO A6 record: u7 N-stand (delta -0.005, residual -0.030) was the case old (f) 0.05 could not see: 'CONTROL G-JOINT N-stand (f) unit seated 0.05 high: seat dz +0.025 (dev +0.020) -> CONTROL PASSED (BAD)' (gjoint-u7.log sha256 82f2725ff2db77a04ed1f86dbb78c8d13bdc074febbf463dd72c30f3044139ed)
```

### G-JOINT (ii) N-stand twin (u8)
`gjoint-u8-off06.log` sha256 `53275758e4bb1739bd85adad54a65735e4de7d58a9c1a1aed143a23bd73790d9`
```
CONTROL G-JOINT N-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.74 + rock 0.00 = 3.74 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.03 + 0.00 = 0.03
CONTROL G-JOINT N-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.68 + rock 0.00 = 3.68 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.03 + 0.00 = 0.03
CONTROL G-JOINT N-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.03 + rock 5.22 = 5.25 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.03 + 5.09 = 5.12
CONTROL G-JOINT N-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, 0.0, 0.129, 0.257]: yaw 0.03 + rock 0.00 = 0.03 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.03 + 0.00 = 0.03
CONTROL G-JOINT N-stand (a) key swollen 0.124/side: clearance X -0.022 Y -0.020 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': 0.005, 'X-': 0.043, 'Y+': 0.107, 'Y-': -0.02}, clearance X 0.024 Y 0.043 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.024 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (b) 180 deg at nominal pose: sides {'X+': 0.022, 'X-': 0.017, 'Y+': 0.107, 'Y-': 0.105}, clearance X 0.019 Y 0.106 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.019 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.185 (dev -0.100) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (19.40, -1.00): seat dz -0.255 (dev -0.170) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.540, blocked ['shoulder', 'tip']), Y offset 0.297, min side gap -0.190 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted low by 0.110 (= 0.030 + |r| 0.060 + 0.020): seat dz -0.255 (dev -0.170, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted high by 0.110 (= 0.030 + |r| 0.060 + 0.020): seat dz -0.035 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT N-stand  clearance X 0.102 Y 0.104 per side (0.06-0.12; sides X+ 0.004 X- 0.200 Y+ 0.103 Y- 0.104) | insertion free | seat dz -0.145 vs datum CAD placement -0.085 (residual -0.060, +-0.03; INFO land - CAD shoulder -0.160; shoulder stop -0.14 tip stop 0.1 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 3.25 (>=2.0) | yaw biased 0.03 + rock 0.00 = 0.03 deg (<=1.5; hull contacts (y, g) [[-0.6429, 0.0045], [0.6429, 0.0038]], centre proud -0.002; INFO worst single level 0.24 at z 17.50, old L/R yaw 0.12, wall range 0.007) free 5.31 (report, cap 6) | station aft +0.004 Y 0.001 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> FAIL
CONTROL G-JOINT WR-stand (y1+) 0.10 bump at the wall end rows [0.915]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.54 + 0.00 = 2.54
CONTROL G-JOINT WR-stand (y1-) 0.10 bump at the wall end rows [-0.915]: yaw 3.37 + rock 0.00 = 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.37 + 0.00 = 3.37
CONTROL G-JOINT WR-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT WR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 + rock 0.00 = 0.00 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.00 + 0.00 = 0.00
CONTROL G-JOINT WR-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, 26.22): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (e) Y shift 0.30: seat dz -0.035 (dev -0.035, blocked ['tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WR-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.111 Y- 0.066) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.41, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.915, -0.01], [0.7843, -0.01]], centre proud +0.000; INFO worst single level 1.16 at z 14.60, old L/R yaw 0.25, wall range 0.103) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WL-stand (y1+) 0.10 bump at the wall end rows [0.915]: yaw 3.37 + rock 0.00 = 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.37 + 0.00 = 3.37
CONTROL G-JOINT WL-stand (y1-) 0.10 bump at the wall end rows [-0.915]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.54 + 0.00 = 2.54
CONTROL G-JOINT WL-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT WL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 + rock 0.00 = 0.00 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.00 + 0.00 = 0.00
CONTROL G-JOINT WL-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.106, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.105, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, -26.19): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (e) Y shift 0.30: seat dz +0.305 (dev +0.305, blocked ['shoulder', 'tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WL-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.066 Y- 0.111) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.4, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.7843, -0.01], [0.915, -0.01]], centre proud +0.000; INFO worst single level 1.19 at z 14.60, old L/R yaw 0.24, wall range 0.102) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BR-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.13 + 0.00 = 3.13
CONTROL G-JOINT BR-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.23 + rock 0.00 = 3.23 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.23 + 0.00 = 3.23
CONTROL G-JOINT BR-stand (y2) 0.10 bump at the centre rows [-0.0]: yaw 0.05 + rock 5.22 = 5.26 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 5.19 = 5.24
CONTROL G-JOINT BR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.05 + rock 0.00 = 0.05 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT BR-stand (a) key swollen 0.115/side: clearance X -0.020 Y -0.045 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.003, 'X-': 0.042, 'Y+': 0.061, 'Y-': 0.042}, clearance X 0.020 Y 0.052 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': 0.041, 'Y+': 0.063, 'Y-': 0.042}, clearance X 0.016 Y 0.053 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.016 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.125 (dev -0.064) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (146.94, 11.47): seat dz -0.195 (dev -0.134) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (e) Y shift 0.30: seat dz -0.035 (dev +0.026, blocked ['tip']), Y offset 0.302, min side gap -0.230 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted low by 0.074 (= 0.030 + |r| 0.024 + 0.020): seat dz -0.159 (dev -0.098, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted high by 0.074 (= 0.030 + |r| 0.024 + 0.020): seat dz -0.011 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BR-stand clearance X 0.095 Y 0.077 per side (0.06-0.12; sides X+ -0.004 X- 0.195 Y+ 0.062 Y- 0.092) | insertion free | seat dz -0.085 vs datum CAD placement -0.061 (residual -0.024, +-0.03; INFO land - CAD shoulder -0.063; shoulder stop -0.08 tip stop 0.16 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw biased 0.05 + rock 0.00 = 0.05 deg (<=1.5; hull contacts (y, g) [[-0.9, -0.0044], [0.9, -0.0029]], centre proud -0.000; INFO worst single level 0.61 at z 8.66, old L/R yaw 0.20, wall range 0.101) free 4.00 (report, cap 6) | station aft -0.004 Y 0.015 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BL-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.40 + rock 0.00 = 3.40 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.40 + 0.00 = 3.40
CONTROL G-JOINT BL-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.18 + rock 0.00 = 3.18 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.96 + 0.00 = 2.96
CONTROL G-JOINT BL-stand (y2) 0.10 bump at the centre rows [-0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT BL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.31 + rock 0.00 = 0.31 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.31 + 0.00 = 0.31
CONTROL G-JOINT BL-stand (a) key swollen 0.114/side: clearance X -0.018 Y -0.030 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.003, 'X-': 0.042, 'Y+': 0.05, 'Y-': 0.064}, clearance X 0.020 Y 0.057 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BL-stand (b) 180 deg at nominal pose: sides {'X+': -0.002, 'X-': 0.042, 'Y+': 0.05, 'Y-': 0.066}, clearance X 0.020 Y 0.058 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.125 (dev -0.064) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (146.92, -11.45): seat dz -0.195 (dev -0.134) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.516, blocked ['shoulder', 'tip']), Y offset 0.300, min side gap -0.220 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted low by 0.074 (= 0.030 + |r| 0.024 + 0.020): seat dz -0.159 (dev -0.098, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted high by 0.074 (= 0.030 + |r| 0.024 + 0.020): seat dz -0.011 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BL-stand clearance X 0.094 Y 0.080 per side (0.06-0.12; sides X+ -0.010 X- 0.197 Y+ 0.096 Y- 0.064) | insertion free | seat dz -0.085 vs datum CAD placement -0.061 (residual -0.024, +-0.03; INFO land - CAD shoulder -0.063; shoulder stop -0.08 tip stop 0.16 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.2571, -0.01], [0.9, -0.01]], centre proud +0.000; INFO worst single level 0.66 at z 8.66, old L/R yaw 0.26, wall range 0.101) free 4.16 (report, cap 6) | station aft -0.010 Y 0.016 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
G-JOINT ALL FAIL; controls ALL NEGATIVE CONTROL OK
```

### R3 flange read as-seated u8-fb2
`r3-a6-u8-fb2.log` sha256 `b68e50ab3f0c665cd09055a245d2a1910d5de9ad0ae45a0541512ef9de4089d9`
```
GATE R3-A6 N-stand as-seated flange read: skin 11.672 - underside 15.425 (CAD 15.450, delta body +0.0250 removed) = -3.753 (cap 0.60) -> PASS | INFO CAD-frame read -3.778; with the measured residual +0.000 applied -3.753 (-938.2 mm real)
GATE R3-A6 WR-stand as-seated flange read: skin 14.312 - underside 13.900 (CAD 13.900, delta body +0.0000 removed) = +0.412 (cap 0.60) -> PASS | INFO CAD-frame read +0.412; with the measured residual -0.005 applied +0.417 (104.2 mm real)
GATE R3-A6 WL-stand as-seated flange read: skin 14.312 - underside 13.900 (CAD 13.900, delta body +0.0000 removed) = +0.412 (cap 0.60) -> PASS | INFO CAD-frame read +0.412; with the measured residual -0.005 applied +0.417 (104.2 mm real)
GATE R3-A6 BR-stand as-seated flange read: skin 8.511 - underside 7.896 (CAD 7.948, delta body +0.0522 removed) = +0.615 (cap 0.62) -> PASS | INFO CAD-frame read +0.563; with the measured residual -0.023 applied +0.638 (159.5 mm real)
GATE R3-A6 BL-stand as-seated flange read: skin 8.511 - underside 7.896 (CAD 7.948, delta body +0.0522 removed) = +0.615 (cap 0.62) -> PASS | INFO CAD-frame read +0.563; with the measured residual -0.023 applied +0.638 (159.5 mm real)
CONTROL R3-A6 u7 BR-stand read (CAD frame shifted by delta -0.0392): +0.655 vs B cap 0.62 -> NEGATIVE CONTROL OK
```

### G-STAND gear rows u8-fb2
`stand/gear-u8-fb2.log` sha256 `8520ac7af61a760a290eeaaff3692d557e413504c4ba482f94604697354277f2`
```
GATE G-STAND gear BL-stand to neck/base static 3.970 (>= 0.50), insertion sweep along [-0.17365, 0.0, 0.98481] min >= 0.60 (cap) (>= 0.15), swept 0.00e+00 mm3 -> PASS
GATE G-STAND gear BR-stand to neck/base static 3.973 (>= 0.50), insertion sweep along [-0.17365, 0.0, 0.98481] min >= 0.60 (cap) (>= 0.15), swept 0.00e+00 mm3 -> PASS
GATE G-STAND gear N-stand to neck/base static >= 10 (cap) (>= 0.50), insertion sweep along [-0.17365, 0.0, 0.98481] min >= 0.60 (cap) (>= 0.15), swept 0.00e+00 mm3 -> PASS
GATE G-STAND gear WL-stand to neck/base static >= 10 (cap) (>= 0.50), insertion sweep along [-0.17365, 0.0, 0.98481] min >= 0.60 (cap) (>= 0.15), swept 0.00e+00 mm3 -> PASS
GATE G-STAND gear WR-stand to neck/base static >= 10 (cap) (>= 0.50), insertion sweep along [-0.17365, 0.0, 0.98481] min >= 0.60 (cap) (>= 0.15), swept 0.00e+00 mm3 -> PASS
CONTROL G-STAND gear (neck grown 0.10 into the nearest BLG unit BL-stand) gap 3.970 -> neck moved 5.391 in 3 re-aimed step(s), last step = remaining gap + 0.10: overlap 0.0115 mm3, gap 0.000 -> NEGATIVE CONTROL OK
CONTROL G-STAND gear sweep (0.03 obstruction in the insertion path on BL-stand) box 0.50 x 0.50 x 0.50, 0.03 inside the swept envelope (x_env 134.570 head frame), static gap 0.395: swept 7.50e-03 mm3, min 0.000 -> NEGATIVE CONTROL OK
GATE G-STAND A1-world (D5, stand mains, from transformed axle centres) BL-stand +5.00 (exp +5.0 +- 0.5); BR-stand +5.00 (exp +5.0 +- 0.5); WL-stand +14.00 (exp +14.0 +- 0.5); WR-stand +14.00 (exp +14.0 +- 0.5) -> PASS
CONTROL G-STAND A1-world (e: D8 matrix) BL-stand +2.00; BR-stand +2.00; WL-stand +11.00; WR-stand +11.00 -> NEGATIVE CONTROL OK
CONTROL G-STAND A1-world (e: D15 matrix) BL-stand -5.00; BR-stand -5.00; WL-stand +4.00; WR-stand +4.00 -> NEGATIVE CONTROL OK
CONTROL G-STAND A1-world (b: common trim 14.5 on both mains) BL-stand +9.50; BR-stand +9.50; WL-stand +9.50; WR-stand +9.50 -> NEGATIVE CONTROL OK
CONTROL G-STAND A1-world (c: trim sign reversed) BL-stand -15.00; BR-stand -15.00; WL-stand -24.00; WR-stand -24.00 -> NEGATIVE CONTROL OK
CONTROL G-STAND A1-world (A1(b) / G-STAND (b): table set on the D5 stand) BL-table -5.00; BR-table -5.00; WL-table -4.94; WR-table -4.94 -> NEGATIVE CONTROL OK
GATE G-STAND gear rows PASS
```

### Peg A5 s9 (A4 P-a/P-b/P-c, K1-K6)
`stand/a5-peg/peg-a5.log` sha256 `a3fe9c7724403b5815a30a5daa8a9cd1998e36c77257e810f85addb75c689b6c`
```
GATE G-STAND PEG deposit unchanged (plate G-code sha256 = run5 g-stand.json) 50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a vs 50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a -> PASS
GATE G-STAND PEG P-a regression (|D5 - N6 s9| <= 0.020 per witness, lower and upper, at 0.001) |d| max 0.0115 (lower -0.0104..+0.0115, upper -0.0104..+0.0114), 1057 paired witnesses, complete sets equal True, fails [] -> PASS
GATE G-STAND PEG P-b no-bind floor (every witness lower gap >= 0.090, at 0.001) min lower 0.095 at witness 84, fails [] -> PASS
GATE G-STAND PEG P-c roof stop (gap >= 0.050 and |d vs N6| <= 0.020, at 0.001) peg top 53.479, roof 53.574, gap 0.095; N6 gap 0.094; d +0.001 -> PASS
CONTROL G-STAND PEG K1 (deposited peg grown 0.030 per side, A5 s9: gate fails, P-a exceeded at >= 95 % of witnesses, median d -0.030 +- 0.005, P-b fails at 0.065) gate FAIL; P-a exceeded at 1023/1057 witnesses = 96.8 % (>= 95 %: yes); d median -0.0300 (want -0.030 +- 0.005: yes; 1604/2114 sides within); P-b min lower 0.065 at witness 84 (want 0.065 +- 0.005); P-a not exceeded at 34 witnesses (3 on +-y rays, horizontal in the bed frame; 31 on +-x/diagonal rays, inclined by the D5 tilt; their |d| 0.0186..0.0205; ids [40, 41, 93, 95, 108, 110, 123, 125, 138, 140, 555, 557, 559, 570, 572, 574, 585, 587, 589, 600, 602, 604, 615, 617, 619, 957, 1068, 1070, 1083, 1085, 1098, 1100, 1113, 1115]); P-a FAIL (|d| max 0.0429, d lower -0.0429/-0.0300/-0.0186, d upper -0.0429/-0.0300/-0.0186 min/median/max, 1057 paired of 1125, complete sets equal True, fails 1023); P-b FAIL (min lower 0.065 at witness 84, fails 2); P-c PASS (roof gap 0.095, N6 0.094, d +0.001) -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K2 (deposited peg shrunk 0.030 per side, A5 s9: gate fails, P-a exceeded at >= 95 % of witnesses, median d +0.030 +- 0.005) gate FAIL; P-a exceeded at 1035/1057 witnesses = 97.9 % (>= 95 %: yes); d median +0.0300 (want +0.030 +- 0.005: yes; 1630/2114 sides within); P-a not exceeded at 22 witnesses (1 on +-y rays, horizontal in the bed frame; 21 on +-x/diagonal rays, inclined by the D5 tilt; their |d| 0.0192..0.0204; ids [93, 95, 108, 110, 570, 572, 574, 585, 587, 589, 600, 602, 604, 942, 1068, 1070, 1083, 1085, 1098, 1100, 1113, 1115]); P-a FAIL (|d| max 0.0455, d lower +0.0192/+0.0300/+0.0455, d upper +0.0192/+0.0300/+0.0455 min/median/max, 1057 paired of 1125, complete sets equal True, fails 1035); P-b PASS (min lower 0.125 at witness 84, fails 0); P-c PASS (roof gap 0.095, N6 0.094, d +0.001) -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K3 (local 0.030 one-layer bump on +y at witness 84, x 137.46, shoulder +1.65: P-a and P-b fail at that witness +-1 layer only) bump bead at bed [127.734, 130.095, 44.442] layer z 44.480 h 0.120 (G-code line 203995, width 0.414 -> 0.474, length 0.40 across the ray, ray dir bed [0.0, 1.0, 0.0]); witness 84 lower 0.095 -> 0.065 (d -0.030, want -0.030 +- 0.005: the bump reads as 0.030 on the gauge); P-a fails [84], P-b fails [84], allowed [69, 84, 99] -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K4 (peg offset 0.30 along the limiting ray, witness 84: P-b fails at -0.205) min lower -0.205 at witness 84 (want -0.205 +- 0.005); P-a FAIL (|d| max 0.3115, d lower -0.3029/+0.0057/+0.3115, d upper -0.3029/+0.0057/+0.3114 min/median/max, 1057 paired of 1125, complete sets equal True, fails 718); P-b FAIL (min lower -0.205 at witness 84, fails 284); P-c PASS (roof gap 0.095, N6 0.094, d +0.001) -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K5 (roof lowered 0.050: P-c fails at 0.045) roof 53.574 -> 53.524, gap 0.095 -> 0.045 (d vs N6 -0.049) -> NEGATIVE CONTROL OK
CONTROL G-STAND PEG K6 (positive: N6 s9 deposit re-parsed vs itself must PASS with d 0.000) P-a PASS (|d| max 0.0000, d lower +0.0000/+0.0000/+0.0000, d upper +0.0000/+0.0000/+0.0000 min/median/max, 1057 paired of 1125, complete sets equal True, fails 0); P-b PASS (min lower 0.095 at witness 84, fails 0); P-c PASS (roof gap 0.094, N6 0.094, d +0.000) -> POSITIVE CONTROL OK
GATE G-STAND PEG (A4 rows P-a, P-b, P-c; K1/K2 by the A5 section 9 criterion, K3-K5 fail, K6 passes) PASS
```

### World bogie angles (views-u8)
`views-u8/angles.log` sha256 `313480f315b8fcaefb35728462577c0caa98674e49930a97a1c44dcebaa4272e`
```
CONTROL D15 re-pose (N6 pitch 15.0)  {'WR': 4.0, 'WL': 4.0, 'BR': -5.0, 'BL': -5.0} -> NEGATIVE CONTROL OK
CONTROL D8 re-pose (N7 r1 pitch 8.0) {'WR': 11.0, 'WL': 11.0, 'BR': 2.0, 'BL': 2.0} -> NEGATIVE CONTROL OK
CONTROL sign reversed (aft-low)      {'WR': -14.0, 'WL': -14.0, 'BR': -5.0, 'BL': -5.0} -> NEGATIVE CONTROL OK
NLG axle world [17.8361, 0.0021, 48.946] pitch 5.0000 GATE ANGLES PASS
```

### G-TABLE / TOL u7 (s8 hard stop evidence)
`gtable-u7/gtable.log` sha256 `b55d805d78e4a65b99ac5c8d175d8b43c5cf9a77666461c177566122b66ed1ce`
```
GATE G-TABLE CG 133.42 treads 22 gap max 0.0243 (BR1i) N/BLG gap max 0.0243 WLG gaps 0.0125..0.0176 nose gap 0.0000 nose load 15.47 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 20.78 (loaded contacts 11.77) FAILS wlg_band,pitch -> FAIL
GATE G-TABLE CG 140.52 treads 22 gap max 0.0243 (BR1i) N/BLG gap max 0.0243 WLG gaps 0.0125..0.0176 nose gap 0.0000 nose load 10.19 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 13.68 (loaded contacts 12.37) FAILS wlg_band,pitch -> FAIL
GATE G-TABLE deposited treads on the bed: 22 / 22 -> PASS
GATE G-TABLE-TOL worst nose load 0.00 % (limit >= 2 %, > 0) at seat vector (N -0.030 WR -0.030 WL -0.030 BR +0.000 BL +0.000) CG 140.52; failing stances on this criterion 30
GATE G-TABLE-TOL worst CG inside 13.68 (limit >= 10) at seat vector (N -0.030 WR -0.030 WL -0.030 BR -0.030 BL -0.030) CG 140.52; failing stances on this criterion 0
GATE G-TABLE-TOL worst tyre gap 0.2648 (limit <= 0.10) at seat vector (N +0.015 WR -0.030 WL -0.030 BR +0.015 BL +0.015) CG 140.52 tread NR; failing stances on this criterion 12
GATE G-TABLE-TOL worst |pitch| 0.2153 deg (limit <= 0.20) at seat vector (N -0.030 WR -0.030 WL -0.030 BR +0.015 BL +0.015) CG 140.52; failing stances on this criterion 3
GATE G-TABLE-TOL worst |roll| 0.0971 deg (limit <= 0.20) at seat vector (N -0.030 WR +0.015 WL -0.030 BR +0.015 BL -0.030) CG 133.42; failing stances on this criterion 0
GATE G-TABLE-TOL box {-0.03, +0.00, +0.01} (3^5 = 243 seat vectors x 2 CGs = 486 stances): failing stances 30 / 486 (nose 30, inside 0, gap 12, pitch 3, roll 0) -> FAIL
GATE G-TABLE-TOL 486 stances in 9 s
CONTROL G-TABLE (a) stand unit N-stand on the table (CAD, seated as N-table): CG 133.42 treads 22 gap max 0.3099 (WL1o) N/BLG gap max 0.1949 WLG gaps 0.2194..0.3099 nose gap 0.0000 nose load 15.27 % pitch +0.8210 roll -0.0001 non-tyre 1.190 CG inside 20.78 (loaded contacts 5.99) FAILS gap_nose_blg,wlg_band,pitch; CG 140.52 treads 22 gap max 0.3099 (WL1o) N/BLG gap max 0.1949 WLG gaps 0.2194..0.3099 nose gap 0.0000 nose load 10.06 % pitch +0.8210 roll -0.0001 non-tyre 1.190 CG inside 13.68 (loaded contacts 6.49) FAILS gap_nose_blg,wlg_band,pitch -> NEGATIVE CONTROL OK
CONTROL G-TABLE (a) stand unit WR-stand on the table (CAD, seated as WR-table): CG 133.42 treads 22 gap max 6.6659 (NR) N/BLG gap max 6.6659 WLG gaps 0.0000..2.1986 nose gap 6.6659 nose load -100.00 % pitch +2.6010 roll +2.9904 non-tyre 1.354 CG inside 20.78 (loaded contacts -0.77) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch,roll; CG 140.52 treads 22 gap max 6.6659 (NR) N/BLG gap max 6.6659 WLG gaps 0.0000..2.1986 nose gap 6.6659 nose load 0.00 % pitch +2.6010 roll +2.9904 non-tyre 1.354 CG inside 13.68 (loaded contacts 4.23) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch,roll -> NEGATIVE CONTROL OK
CONTROL G-TABLE (a) stand unit WL-stand on the table (CAD, seated as WL-table): CG 133.42 treads 22 gap max 6.6658 (NL) N/BLG gap max 6.6658 WLG gaps -0.0000..2.1986 nose gap 6.6658 nose load -100.00 % pitch +2.6010 roll -2.9904 non-tyre 1.354 CG inside 20.78 (loaded contacts -0.77) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch,roll; CG 140.52 treads 22 gap max 6.6658 (NL) N/BLG gap max 6.6658 WLG gaps -0.0000..2.1986 nose gap 6.6658 nose load 0.00 % pitch +2.6010 roll -2.9904 non-tyre 1.354 CG inside 13.68 (loaded contacts 4.23) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch,roll -> NEGATIVE CONTROL OK
CONTROL G-TABLE (a) stand unit BR-stand on the table (CAD, seated as BR-table): CG 133.42 treads 22 gap max 5.2182 (WR2o) N/BLG gap max 3.1714 WLG gaps 0.0000..5.2182 nose gap 0.3864 nose load 4.84 % pitch -1.1051 roll +5.2797 non-tyre 1.114 CG inside 21.16 (loaded contacts 5.51) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch,roll; CG 140.52 treads 22 gap max 13.8084 (NR) N/BLG gap max 13.8084 WLG gaps 0.0000..6.5344 nose gap 13.8084 nose load -100.00 % pitch +5.3124 roll +6.1753 non-tyre 1.299 CG inside 14.06 (loaded contacts -0.10) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch,roll -> NEGATIVE CONTROL OK
CONTROL G-TABLE (a) stand unit BL-stand on the table (CAD, seated as BL-table): CG 133.42 treads 22 gap max 5.2180 (WL2o) N/BLG gap max 3.1714 WLG gaps -0.0000..5.2180 nose gap 0.3864 nose load 4.84 % pitch -1.1050 roll -5.2795 non-tyre 1.115 CG inside 21.16 (loaded contacts 5.51) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch,roll; CG 140.52 treads 22 gap max 13.8082 (NL) N/BLG gap max 13.8082 WLG gaps 0.0000..6.5341 nose gap 13.8082 nose load -100.00 % pitch +5.3124 roll -6.1753 non-tyre 1.299 CG inside 14.06 (loaded contacts -0.10) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch,roll -> NEGATIVE CONTROL OK
CONTROL G-TABLE (a) whole stand set on the table: CG 133.42 treads 22 gap max 2.7307 (WR2i) N/BLG gap max 2.5264 WLG gaps 0.4379..2.7307 nose gap 0.0000 nose load 6.48 % pitch -0.7056 roll -0.0000 non-tyre 1.190 CG inside 21.38 (loaded contacts 7.98) FAILS gap_nose_blg,wlg_band,pitch; CG 140.52 treads 22 gap max 22.9022 (NL) N/BLG gap max 22.9022 WLG gaps 2.2934..3.3571 nose gap 22.9022 nose load -100.00 % pitch +10.0000 roll -0.0000 non-tyre 1.350 CG inside 14.28 (loaded contacts -0.88) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch -> NEGATIVE CONTROL OK
CONTROL G-TABLE (b') single-tread blob WR1i -0.05 (that tread 0.05 lower): CG 133.42 treads 22 gap max 0.0549 (WR1o) N/BLG gap max 0.0497 WLG gaps 0.0000..0.0549 nose gap 0.0038 nose load 0.45 % pitch +0.0971 roll +0.0523 non-tyre 1.160 CG inside 20.78 (loaded contacts 0.51) FAILS wlg_band,nose; CG 140.52 treads 22 gap max 0.0549 (WR1o) N/BLG gap max 0.0488 WLG gaps 0.0000..0.0549 nose gap 0.0152 nose load 0.00 % pitch +0.1028 roll +0.0515 non-tyre 1.171 CG inside 13.68 (loaded contacts 4.06) FAILS wlg_band,nose,pitch -> NEGATIVE CONTROL OK
CONTROL G-TABLE (b') single-tread blob WL1i -0.05 (that tread 0.05 lower): CG 133.42 treads 22 gap max 0.0549 (WL1o) N/BLG gap max 0.0497 WLG gaps 0.0000..0.0549 nose gap 0.0038 nose load 0.45 % pitch +0.0971 roll -0.0523 non-tyre 1.160 CG inside 20.78 (loaded contacts 0.51) FAILS wlg_band,nose; CG 140.52 treads 22 gap max 0.0549 (WL1o) N/BLG gap max 0.0488 WLG gaps 0.0000..0.0549 nose gap 0.0152 nose load 0.00 % pitch +0.1028 roll -0.0515 non-tyre 1.171 CG inside 13.68 (loaded contacts 4.06) FAILS wlg_band,nose,pitch -> NEGATIVE CONTROL OK
CONTROL G-TABLE (c) BR axle 1 lifted 0.10: CG 133.42 treads 22 gap max 0.1243 (BR1i) N/BLG gap max 0.1243 WLG gaps 0.0125..0.0176 nose gap 0.0000 nose load 15.47 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 20.78 (loaded contacts 11.77) FAILS gap_nose_blg,wlg_band,pitch; CG 140.52 treads 22 gap max 0.1243 (BR1i) N/BLG gap max 0.1243 WLG gaps 0.0125..0.0176 nose gap 0.0000 nose load 10.19 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 13.68 (loaded contacts 12.37) FAILS gap_nose_blg,wlg_band,pitch -> NEGATIVE CONTROL OK
CONTROL G-TABLE (c) BR axle 2 lifted 0.10: CG 133.42 treads 22 gap max 0.1121 (BR2i) N/BLG gap max 0.1121 WLG gaps 0.0125..0.0176 nose gap 0.0000 nose load 15.47 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 20.78 (loaded contacts 11.77) FAILS gap_nose_blg,wlg_band,pitch; CG 140.52 treads 22 gap max 0.1121 (BR2i) N/BLG gap max 0.1121 WLG gaps 0.0125..0.0176 nose gap 0.0000 nose load 10.19 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 13.68 (loaded contacts 12.37) FAILS gap_nose_blg,wlg_band,pitch -> NEGATIVE CONTROL OK
CONTROL G-TABLE (c) BR axle 3 lifted 0.10: CG 133.42 treads 22 gap max 0.0945 (BR3i) N/BLG gap max 0.0945 WLG gaps 0.0000..0.0256 nose gap 0.0015 nose load 13.30 % pitch +0.1038 roll -0.0211 non-tyre 1.160 CG inside 20.78 (loaded contacts 5.97) FAILS gap_nose_blg,wlg_band,pitch; CG 140.52 treads 22 gap max 0.0945 (BR3i) N/BLG gap max 0.0945 WLG gaps 0.0000..0.0256 nose gap 0.0015 nose load 7.83 % pitch +0.1038 roll -0.0211 non-tyre 1.160 CG inside 13.68 (loaded contacts 6.48) FAILS gap_nose_blg,wlg_band,pitch -> NEGATIVE CONTROL OK
CONTROL G-TABLE (d) nose 0.15 short (N treads +0.15): CG 133.42 treads 22 gap max 0.0484 (NR) N/BLG gap max 0.0484 WLG gaps -0.0000..0.0000 nose gap 0.0484 nose load 0.00 % pitch +0.0590 roll +0.0000 non-tyre 1.058 CG inside 20.78 (loaded contacts 2.52) FAILS wlg_band,nose_gap,nose; CG 140.52 treads 22 gap max 0.0485 (NR) N/BLG gap max 0.0485 WLG gaps -0.0000..0.0000 nose gap 0.0485 nose load 0.00 % pitch +0.0590 roll -0.0000 non-tyre 1.058 CG inside 13.68 (loaded contacts 2.82) FAILS wlg_band,nose_gap,nose -> NEGATIVE CONTROL OK
CONTROL G-TABLE (e') N seated one layer (0.12) short (unit -0.12): CG 133.42 treads 22 gap max 0.0384 (WL1o) N/BLG gap max 0.0364 WLG gaps 0.0272..0.0384 nose gap 0.0000 nose load 15.47 % pitch +0.1535 roll -0.0000 non-tyre 1.160 CG inside 20.78 (loaded contacts 11.77) FAILS wlg_band,pitch; CG 140.52 treads 22 gap max 0.0384 (WL1o) N/BLG gap max 0.0364 WLG gaps 0.0272..0.0384 nose gap 0.0000 nose load 10.19 % pitch +0.1535 roll -0.0000 non-tyre 1.160 CG inside 13.68 (loaded contacts 12.37) FAILS wlg_band,pitch -> NEGATIVE CONTROL OK
CONTROL G-TABLE (e') WR seated one layer (0.12) short (unit -0.12): CG 133.42 treads 22 gap max 0.1123 (BR1o) N/BLG gap max 0.1123 WLG gaps -0.0000..0.0153 nose gap 0.0101 nose load 3.63 % pitch +0.0785 roll +0.1380 non-tyre 1.159 CG inside 20.78 (loaded contacts 4.28) FAILS gap_nose_blg,wlg_band,nose,roll; CG 140.52 treads 22 gap max 0.2112 (NR) N/BLG gap max 0.2112 WLG gaps 0.0000..0.0269 nose gap 0.2112 nose load 0.00 % pitch +0.1763 roll +0.1380 non-tyre 1.360 CG inside 13.68 (loaded contacts 2.82) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch,roll -> NEGATIVE CONTROL OK
CONTROL G-TABLE (e') WL seated one layer (0.12) short (unit -0.12): CG 133.42 treads 22 gap max 0.1123 (BL1o) N/BLG gap max 0.1123 WLG gaps -0.0000..0.0153 nose gap 0.0101 nose load 3.63 % pitch +0.0785 roll -0.1380 non-tyre 1.159 CG inside 20.78 (loaded contacts 4.28) FAILS gap_nose_blg,wlg_band,nose,roll; CG 140.52 treads 22 gap max 0.2112 (NL) N/BLG gap max 0.2112 WLG gaps 0.0000..0.0269 nose gap 0.2112 nose load 0.00 % pitch +0.1763 roll -0.1380 non-tyre 1.360 CG inside 13.68 (loaded contacts 2.82) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch,roll -> NEGATIVE CONTROL OK
CONTROL G-TABLE (e') BR seated one layer (0.12) short (unit -0.12): CG 133.42 treads 22 gap max 0.1925 (WR1o) N/BLG gap max 0.0836 WLG gaps -0.0000..0.1925 nose gap 0.0146 nose load 13.30 % pitch +0.0653 roll +0.1990 non-tyre 1.158 CG inside 20.78 (loaded contacts 5.97) FAILS gap_nose_blg,wlg_band,roll; CG 140.52 treads 22 gap max 0.1925 (WR1o) N/BLG gap max 0.0836 WLG gaps -0.0000..0.1925 nose gap 0.0146 nose load 7.83 % pitch +0.0653 roll +0.1990 non-tyre 1.158 CG inside 13.68 (loaded contacts 6.48) FAILS gap_nose_blg,wlg_band,roll -> NEGATIVE CONTROL OK
CONTROL G-TABLE (e') BL seated one layer (0.12) short (unit -0.12): CG 133.42 treads 22 gap max 0.1925 (WL1o) N/BLG gap max 0.0836 WLG gaps 0.0000..0.1925 nose gap 0.0146 nose load 13.30 % pitch +0.0653 roll -0.1990 non-tyre 1.158 CG inside 20.78 (loaded contacts 5.97) FAILS gap_nose_blg,wlg_band,roll; CG 140.52 treads 22 gap max 0.1925 (WL1o) N/BLG gap max 0.0836 WLG gaps 0.0000..0.1925 nose gap 0.0146 nose load 7.83 % pitch +0.0653 roll -0.1990 non-tyre 1.158 CG inside 13.68 (loaded contacts 6.48) FAILS gap_nose_blg,wlg_band,roll -> NEGATIVE CONTROL OK
CONTROL G-TABLE-TOL (+-0.12 box) worst nose load 0.00 % (limit >= 2 %, > 0) at seat vector (N -0.120 WR -0.120 WL -0.120 BR +0.000 BL +0.000) CG 140.52; failing stances on this criterion 118
CONTROL G-TABLE-TOL (+-0.12 box) worst CG inside 13.68 (limit >= 10) at seat vector (N -0.120 WR -0.120 WL -0.120 BR -0.120 BL -0.120) CG 140.52; failing stances on this criterion 0
CONTROL G-TABLE-TOL (+-0.12 box) worst tyre gap 1.8519 (limit <= 0.10) at seat vector (N +0.120 WR -0.120 WL -0.120 BR +0.120 BL +0.120) CG 140.52 tread NR; failing stances on this criterion 454
CONTROL G-TABLE-TOL (+-0.12 box) worst |pitch| 0.8923 deg (limit <= 0.20) at seat vector (N -0.120 WR -0.120 WL -0.120 BR +0.120 BL +0.120) CG 140.52; failing stances on this criterion 41
CONTROL G-TABLE-TOL (+-0.12 box) worst |roll| 0.4267 deg (limit <= 0.20) at seat vector (N -0.120 WR +0.120 WL -0.120 BR +0.120 BL -0.120) CG 133.42; failing stances on this criterion 144
CONTROL G-TABLE-TOL (+-0.12 box) box {-0.12, +0.00, +0.12} (3^5 = 243 seat vectors x 2 CGs = 486 stances): failing stances 462 / 486 (nose 118, inside 0, gap 454, pitch 41, roll 144) -> NEGATIVE CONTROL OK
CONTROL G-TABLE-TOL (zero box: 243 all-zero seat vectors x 2 CGs): 486 / 486 stances identical to the nominal gate (every field, exact float equality) -> POSITIVE CONTROL OK
CONTROL G-TABLE-TOL (t1) snapped units without dW (WR/WL at the pre-fix seats, unit dz {'WR': 0.12, 'WL': 0.12}); nose float (nose < 2 % or = 0) must be seen worst nose load 10.19 % (limit >= 2 %, > 0) at seat vector (N -0.030 WR -0.030 WL -0.030 BR -0.030 BL -0.030) CG 140.52; failing stances on this criterion 0
CONTROL G-TABLE-TOL (t1) snapped units without dW (WR/WL at the pre-fix seats, unit dz {'WR': 0.12, 'WL': 0.12}); nose float (nose < 2 % or = 0) must be seen worst CG inside 13.68 (limit >= 10) at seat vector (N -0.030 WR -0.030 WL -0.030 BR -0.030 BL -0.030) CG 140.52; failing stances on this criterion 0
CONTROL G-TABLE-TOL (t1) snapped units without dW (WR/WL at the pre-fix seats, unit dz {'WR': 0.12, 'WL': 0.12}); nose float (nose < 2 % or = 0) must be seen worst tyre gap 0.2292 (limit <= 0.10) at seat vector (N -0.030 WR -0.030 WL +0.015 BR +0.015 BL -0.030) CG 133.42 tread WL1o; failing stances on this criterion 482
CONTROL G-TABLE-TOL (t1) snapped units without dW (WR/WL at the pre-fix seats, unit dz {'WR': 0.12, 'WL': 0.12}); nose float (nose < 2 % or = 0) must be seen worst |pitch| 0.1215 deg (limit <= 0.20) at seat vector (N -0.030 WR -0.030 WL -0.030 BR +0.015 BL +0.015) CG 133.42; failing stances on this criterion 0
CONTROL G-TABLE-TOL (t1) snapped units without dW (WR/WL at the pre-fix seats, unit dz {'WR': 0.12, 'WL': 0.12}); nose float (nose < 2 % or = 0) must be seen worst |roll| 0.1225 deg (limit <= 0.20) at seat vector (N -0.030 WR -0.030 WL -0.030 BR +0.015 BL -0.030) CG 133.42; failing stances on this criterion 0
CONTROL G-TABLE-TOL (t1) snapped units without dW (WR/WL at the pre-fix seats, unit dz {'WR': 0.12, 'WL': 0.12}); nose float (nose < 2 % or = 0) must be seen box {-0.03, +0.00, +0.01} (3^5 = 243 seat vectors x 2 CGs = 486 stances): failing stances 482 / 486 (nose 0, inside 0, gap 482, pitch 0, roll 0) -> CONTROL PASSED (BAD)
CONTROL G-TABLE-TOL (t1) nominal of that geometry: CG 133.42 treads 22 gap max 0.1376 (WL1o) N/BLG gap max 0.0243 WLG gaps 0.1325..0.1376 nose gap 0.0000 nose load 15.47 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 20.78 (loaded contacts 11.77) FAILS wlg_band,pitch
CONTROL G-TABLE-TOL (t1) nominal of that geometry: CG 140.52 treads 22 gap max 0.1376 (WL1o) N/BLG gap max 0.0243 WLG gaps 0.1325..0.1376 nose gap 0.0000 nose load 10.19 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 13.68 (loaded contacts 12.37) FAILS wlg_band,pitch
CONTROL G-TABLE-TOL (t2) WLG overshoot: both WLG axles raised +0.060 from u1 (tread dz vs u7 {'WR1i': 0.0348, 'WR1o': 0.0348, 'WR2i': 0.0278, 'WR2o': 0.0278, 'WL1i': 0.0348, 'WL1o': 0.0348, 'WL2i': 0.0278, 'WL2o': 0.0278}); gap > 0.10 must be seen worst nose load 0.00 % (limit >= 2 %, > 0) at seat vector (N +0.000 WR -0.030 WL -0.030 BR +0.015 BL +0.015) CG 140.52; failing stances on this criterion 2
CONTROL G-TABLE-TOL (t2) WLG overshoot: both WLG axles raised +0.060 from u1 (tread dz vs u7 {'WR1i': 0.0348, 'WR1o': 0.0348, 'WR2i': 0.0278, 'WR2o': 0.0278, 'WL1i': 0.0348, 'WL1o': 0.0348, 'WL2i': 0.0278, 'WL2o': 0.0278}); gap > 0.10 must be seen worst CG inside 13.68 (limit >= 10) at seat vector (N -0.030 WR -0.030 WL -0.030 BR -0.030 BL -0.030) CG 140.52; failing stances on this criterion 0
CONTROL G-TABLE-TOL (t2) WLG overshoot: both WLG axles raised +0.060 from u1 (tread dz vs u7 {'WR1i': 0.0348, 'WR1o': 0.0348, 'WR2i': 0.0278, 'WR2o': 0.0278, 'WL1i': 0.0348, 'WL1o': 0.0348, 'WL2i': 0.0278, 'WL2o': 0.0278}); gap > 0.10 must be seen worst tyre gap 0.1440 (limit <= 0.10) at seat vector (N -0.030 WR +0.015 WL +0.015 BR +0.015 BL -0.030) CG 133.42 tread WL1o; failing stances on this criterion 136
CONTROL G-TABLE-TOL (t2) WLG overshoot: both WLG axles raised +0.060 from u1 (tread dz vs u7 {'WR1i': 0.0348, 'WR1o': 0.0348, 'WR2i': 0.0278, 'WR2o': 0.0278, 'WL1i': 0.0348, 'WL1o': 0.0348, 'WL2i': 0.0278, 'WL2o': 0.0278}); gap > 0.10 must be seen worst |pitch| 0.1215 deg (limit <= 0.20) at seat vector (N -0.030 WR -0.030 WL -0.030 BR +0.015 BL +0.015) CG 133.42; failing stances on this criterion 0
CONTROL G-TABLE-TOL (t2) WLG overshoot: both WLG axles raised +0.060 from u1 (tread dz vs u7 {'WR1i': 0.0348, 'WR1o': 0.0348, 'WR2i': 0.0278, 'WR2o': 0.0278, 'WL1i': 0.0348, 'WL1o': 0.0348, 'WL2i': 0.0278, 'WL2o': 0.0278}); gap > 0.10 must be seen worst |roll| 0.1225 deg (limit <= 0.20) at seat vector (N -0.030 WR +0.015 WL -0.030 BR +0.015 BL -0.030) CG 133.42; failing stances on this criterion 0
CONTROL G-TABLE-TOL (t2) WLG overshoot: both WLG axles raised +0.060 from u1 (tread dz vs u7 {'WR1i': 0.0348, 'WR1o': 0.0348, 'WR2i': 0.0278, 'WR2o': 0.0278, 'WL1i': 0.0348, 'WL1o': 0.0348, 'WL2i': 0.0278, 'WL2o': 0.0278}); gap > 0.10 must be seen box {-0.03, +0.00, +0.01} (3^5 = 243 seat vectors x 2 CGs = 486 stances): failing stances 138 / 486 (nose 2, inside 0, gap 136, pitch 0, roll 0) -> NEGATIVE CONTROL OK
CONTROL G-TABLE-TOL (t2) nominal of that geometry: CG 133.42 treads 22 gap max 0.0524 (WL1o) N/BLG gap max 0.0243 WLG gaps 0.0402..0.0524 nose gap 0.0000 nose load 15.47 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 20.78 (loaded contacts 11.77) FAILS wlg_band,pitch
CONTROL G-TABLE-TOL (t2) nominal of that geometry: CG 140.52 treads 22 gap max 0.0524 (WL1o) N/BLG gap max 0.0243 WLG gaps 0.0402..0.0524 nose gap 0.0000 nose load 10.19 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 13.68 (loaded contacts 12.37) FAILS wlg_band,pitch
CONTROL G-TABLE-TOL (t3) box widened to +-0.12 (kept) worst nose load 0.00 % (limit >= 2 %, > 0) at seat vector (N -0.120 WR -0.120 WL -0.120 BR +0.000 BL +0.000) CG 140.52; failing stances on this criterion 118
CONTROL G-TABLE-TOL (t3) box widened to +-0.12 (kept) worst CG inside 13.68 (limit >= 10) at seat vector (N -0.120 WR -0.120 WL -0.120 BR -0.120 BL -0.120) CG 140.52; failing stances on this criterion 0
CONTROL G-TABLE-TOL (t3) box widened to +-0.12 (kept) worst tyre gap 1.8519 (limit <= 0.10) at seat vector (N +0.120 WR -0.120 WL -0.120 BR +0.120 BL +0.120) CG 140.52 tread NR; failing stances on this criterion 454
CONTROL G-TABLE-TOL (t3) box widened to +-0.12 (kept) worst |pitch| 0.8923 deg (limit <= 0.20) at seat vector (N -0.120 WR -0.120 WL -0.120 BR +0.120 BL +0.120) CG 140.52; failing stances on this criterion 41
CONTROL G-TABLE-TOL (t3) box widened to +-0.12 (kept) worst |roll| 0.4267 deg (limit <= 0.20) at seat vector (N -0.120 WR +0.120 WL -0.120 BR +0.120 BL -0.120) CG 133.42; failing stances on this criterion 144
CONTROL G-TABLE-TOL (t3) box widened to +-0.12 (kept) box {-0.12, +0.00, +0.12} (3^5 = 243 seat vectors x 2 CGs = 486 stances): failing stances 462 / 486 (nose 118, inside 0, gap 454, pitch 41, roll 144) -> NEGATIVE CONTROL OK
CONTROL G-TABLE-TOL (t3) nominal of that geometry: CG 133.42 treads 22 gap max 0.0243 (BR1i) N/BLG gap max 0.0243 WLG gaps 0.0125..0.0176 nose gap 0.0000 nose load 15.47 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 20.78 (loaded contacts 11.77) FAILS wlg_band,pitch
CONTROL G-TABLE-TOL (t3) nominal of that geometry: CG 140.52 treads 22 gap max 0.0243 (BR1i) N/BLG gap max 0.0243 WLG gaps 0.0125..0.0176 nose gap 0.0000 nose load 10.19 % pitch +0.1023 roll -0.0000 non-tyre 1.160 CG inside 13.68 (loaded contacts 12.37) FAILS wlg_band,pitch
CONTROL G-TABLE-TOL (t4) both WLG units seated 0.05 long (unit dz -0.05 from the new nominal); nose unload (nose < 2 % or = 0) must be seen worst nose load 0.00 % (limit >= 2 %, > 0) at seat vector (N -0.030 WR -0.030 WL -0.030 BR -0.030 BL -0.030) CG 140.52; failing stances on this criterion 222
CONTROL G-TABLE-TOL (t4) both WLG units seated 0.05 long (unit dz -0.05 from the new nominal); nose unload (nose < 2 % or = 0) must be seen worst CG inside 13.68 (limit >= 10) at seat vector (N -0.030 WR -0.030 WL -0.030 BR -0.030 BL -0.030) CG 140.52; failing stances on this criterion 0
CONTROL G-TABLE-TOL (t4) both WLG units seated 0.05 long (unit dz -0.05 from the new nominal); nose unload (nose < 2 % or = 0) must be seen worst tyre gap 0.6718 (limit <= 0.10) at seat vector (N +0.015 WR -0.030 WL -0.030 BR +0.015 BL +0.015) CG 140.52 tread NR; failing stances on this criterion 221
CONTROL G-TABLE-TOL (t4) both WLG units seated 0.05 long (unit dz -0.05 from the new nominal); nose unload (nose < 2 % or = 0) must be seen worst |pitch| 0.3889 deg (limit <= 0.20) at seat vector (N -0.030 WR -0.030 WL -0.030 BR +0.015 BL +0.015) CG 140.52; failing stances on this criterion 114
CONTROL G-TABLE-TOL (t4) both WLG units seated 0.05 long (unit dz -0.05 from the new nominal); nose unload (nose < 2 % or = 0) must be seen worst |roll| 0.0518 deg (limit <= 0.20) at seat vector (N -0.030 WR +0.015 WL -0.030 BR +0.015 BL +0.000) CG 140.52; failing stances on this criterion 0
CONTROL G-TABLE-TOL (t4) both WLG units seated 0.05 long (unit dz -0.05 from the new nominal); nose unload (nose < 2 % or = 0) must be seen box {-0.03, +0.00, +0.01} (3^5 = 243 seat vectors x 2 CGs = 486 stances): failing stances 267 / 486 (nose 222, inside 0, gap 221, pitch 114, roll 0) -> NEGATIVE CONTROL OK
CONTROL G-TABLE-TOL (t4) nominal of that geometry: CG 133.42 treads 22 gap max 0.0627 (BR1i) N/BLG gap max 0.0627 WLG gaps -0.0000..0.0030 nose gap 0.0000 nose load 3.63 % pitch +0.0841 roll -0.0000 non-tyre 1.160 CG inside 20.78 (loaded contacts 4.28) FAILS gap_nose_blg,wlg_band,nose
CONTROL G-TABLE-TOL (t4) nominal of that geometry: CG 140.52 treads 22 gap max 0.3055 (NR) N/BLG gap max 0.3055 WLG gaps -0.0000..0.0206 nose gap 0.3055 nose load 0.00 % pitch +0.2326 roll -0.0000 non-tyre 1.399 CG inside 13.68 (loaded contacts 2.82) FAILS gap_nose_blg,wlg_band,nose_gap,nose,pitch
GATE G-TABLE-TOL FAIL: A3 1.2.8 allows no second adjustment; the N7 table set does not ship (N6 fb4 P5 stays). The A1 b6 axle-shift search is not run.
POSITIVE N6 fb4: 22 / 22 treads on the first layer; gate PASS -> POSITIVE CONTROL OK
GATE G-TABLE deposited P5 /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/plates/p5-r7/sliced.3mf -> FAIL | GATE G-TABLE-TOL -> FAIL | NEGATIVE CONTROL FAILED | POSITIVE CONTROL OK (N6 fb4, legacy all-tread 0.05 rule) | POSITIVE CONTROL OK (TOL identity) | SIGN CHECK OK
```

### Kit-18 K-BYTES / B0 / G-COST / K-PROJ / P1-IDENTITY
`kit18/report-kit18.md` sha256 `661a1a7d4ea9b8902cc7ade42bf514ffde9d0ae675fee0f063c87d8a2ea72219`
```
  `GATE G-COST kit 31:16:13 419.68 g 506 colour changes 4 slots [1, 2, 3, 4] (caps 36:00:00 / 450.00 g / 4 slots; margin 4:43:47 / 30.32 g) -> PASS`. KIT18 PASS.
  project plate (GATE K-PROJ PASS, 6 negative controls OK). Re-slice (K-RESLICE): gear PASS on all 3 plates (P4 0.0005 mm2);
- **P1** = tail fallback `n7/t1/handoff/N6-P1-TF5/`: its 4 STLs are byte-identical to the published N6 STLs (GATE P1-IDENTITY), so
| P1 | P1 body (published N6 P1 = tail fallback N6-P1-TF5) | published `AirbusA380.gcode.3mf` plate 1 (= N6-P1-TF5, GATE P1-IDENTITY) | db980900 (kept) | 16h 28m 46s | 230.73 | 279 | [1, 2, 3, 4] |
GATE P1-IDENTITY PASS: 4/4 N6-P1-TF5 STLs byte-identical to the published AirbusA380/stl STLs (working tree and git HEAD) and to t1/handoff/SHA256SUMS.txt -> kit P1 = published N6 P1 plate unchanged (B0 covers P1)
NEGATIVE CONTROL OK P1-IDENTITY: TF5 Fuselage-1 vs published Fuselage-2 -> FAIL
NEGATIVE CONTROL OK P1-IDENTITY: held t1r1 Fuselage-1 vs published Fuselage-1 -> FAIL (the held build is a different P1)
GATE K-BYTES AirbusA380.gcode.3mf: 7 plates byte-equal to their sources (SHA-256 + stored md5), release identity (N plates, 0 objects, 0 items, 0 external meshes): PASS | sha256 2679b45b27b690adfe7d0823ced70846e185622023d0dadea10bd2d36fdb10ca
NEGATIVE CONTROL OK K-BYTES: one byte flipped in P1 / P4 (zip CRC valid), held t1r1 P1 / published N6 P4 / pre-reopen p4-r8-fb2 P4 bytes swapped in with md5 recomputed -> FAIL on [((1,), [1]), ((4,), [4]), ('held t1r1 P1', [1]), ('p4-r8-fb2 pre-reopen P4', [4]), ('old P4', [4])]
GATE B0 P1 (= N6-P1-TF5)/P2/P3 byte-equal to published c50f00ab, P5/P7 = published N6 P4/P5 (N6 table set), P4/P6 new, P4 = reopened p4-r8-fb2 ae4f7089, P6 = run5 50516a36: PASS
NEGATIVE CONTROL OK B0: one byte flipped in each kept plate, published P4 or the pre-reopen p4-r8-fb2 in place of the new P4, P6 off by one byte, held t1r1 in place of P1 -> FAIL each: [(1, True), (2, True), (3, True), (5, True), (7, True), ('P4 = published N6 P4', True), ('P4 = pre-reopen p4-r8-fb2', True), ('P1 = held t1r1', True), ('P6 off by one byte', True)]
GATE G-COST kit 31:16:13 419.68 g 506 colour changes 4 slots [1, 2, 3, 4] (caps 36:00:00 / 450.00 g / 4 slots; margin 4:43:47 / 30.32 g) -> PASS
GATE G-COST P1 sub-cap (A5 2.3) vs published N6 P1 16h 28m 46s 230.73 g 279: +0:00:00 +0.00 g +0 changes (caps +0:30:00 / +5.50 g / +14) -> PASS
GATE G-COST P4 cap (A6 5.6): 28.66 g 59 changes (caps 28.76 g / 59) -> PASS
NEGATIVE CONTROL OK G-COST P4 cap: P4 with 60 colour changes -> FAIL; P4 at 28.77 g -> FAIL
NEGATIVE CONTROL OK G-COST: [('+10 g phantom plate', 'PASS', 'margin > 10 g: not discriminating'), ('phantom plate to 450.01 g (+30.33 g)', 'FAIL', 'must FAIL'), ('phantom plate to 36:00:01', 'FAIL', 'must FAIL'), ('a fifth slot', 'FAIL', 'must FAIL')]
NEGATIVE CONTROL OK G-COST P1 sub-cap: P1 + 5.51 g -> FAIL
GATE K-PROJ plates: PASS (7 print plates = airframe 4 + gear 3 project plates, byte-equal, md5 OK)
GATE K-PROJ objects: PASS (airframe 13 kept object files incl. N-doors, gear 14 object files byte-equal to published N6; replaced: airframe object_13 (P6 stand))
NEGATIVE CONTROL OK K-PROJ: P1 one byte flipped in the print file -> FAIL
NEGATIVE CONTROL OK K-PROJ: gear plate 1 (P4) one byte flipped in the project -> FAIL
NEGATIVE CONTROL OK K-PROJ: gear plates 2/3 swapped -> FAIL
NEGATIVE CONTROL OK K-PROJ: published N6 airframe project in place of the kit-18 one -> FAIL
NEGATIVE CONTROL OK K-PROJ: airframe plate 4 md5 member wrong -> FAIL
NEGATIVE CONTROL OK K-PROJ: N-doors object file with its last byte changed -> FAIL
GATE K-RESLICE p4-fb2-vs-reopened plate 1->1: FAIL carried 2h 20m 43s 28.66 g 59 ch | re-slice 2h 20m 44s 28.66 g 59 ch | deposits pass=False failed layers [8, 9, 10, 14, 16, 17, 24, 28, 29, 30, 33, 34, 38, 40, 42, 62, 65, 67, 68, 69] max symdiff 0.12853 mm2
NEGATIVE CONTROL OK K-RESLICE p4-fb2-vs-reopened: plate 1 with the tower expected 5 mm off -> FAIL
GATE K-RESLICE p4-reopened-vs-fixpoint plate 1->1: PASS carried 2h 20m 44s 28.66 g 59 ch | re-slice 2h 20m 44s 28.66 g 59 ch | deposits pass=True failed layers [] max symdiff 0.00120 mm2
NEGATIVE CONTROL OK K-RESLICE p4-reopened-vs-fixpoint: plate 1 with the tower expected 5 mm off -> FAIL
GATE G-WIDTH p4-r8-fb2-reopened PASS (0 fails)
  control (a delete a torque link) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.000 at t 0.09 layer 32 xyz [101.04, 110.0, 3.91], missing 40/44, connected False] -> NEGATIVE CONTROL OK
  control (b 0.40 spur over >= 2 layers (BTA)) on BR-stand: new fails 1 [BR-stand BTA: min 0.399 at t 0.46 layer 47 xyz [96.11, 110.0, 5.61], missing 0/179, connected True] -> NEGATIVE CONTROL OK
  control (c 0.06 root cut (lower link)) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.460 at t 0.16 layer 34 xyz [101.12, 110.0, 4.04], missing 0/44, connected False] -> NEGATIVE CONTROL OK
  control (d wrong-layer-only brace landing) on BR-stand: new fails 2 [BR-stand drag brace upper: min 0.000 at t 0.40 layer 84 xyz [98.32, 110.0, 10.06], missing 3/43, connected False; BR-stand: 2 bodies; BR-stand isolated start layer 85 z 10.28 area 0.5492 on_support False print xy [-1.84, -0.0]] -> NEGATIVE CONTROL OK
  control (e support inside the tenon) on BR-stand: new fails 1 [BR-stand support inside tenon: 0.0706 mm2 from layer (81, 9.8)] -> NEGATIVE CONTROL OK
  control (f first layer clipped 0.15) on BR-stand: new fails 6 [BR-stand first-layer tread BR-stand ax0 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax0 w- landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w- landing 0.000 < 0.45; ] -> NEGATIVE CONTROL OK
### G-JOINT on the reopened P4 (`p4gates/gjoint.log`, GATE / CONTROL lines)
CONTROL G-JOINT N-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.75 + rock 0.00 = 3.75 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT N-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.66 + rock 0.00 = 3.66 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT N-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.05 + rock 5.22 = 5.26 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 5.10 = 5.14
CONTROL G-JOINT N-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, 0.0, 0.129, 0.257]: yaw 0.05 + rock 0.00 = 0.05 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT N-stand (a) key swollen 0.123/side: clearance X -0.021 Y -0.015 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': 0.003, 'X-': 0.045, 'Y+': 0.107, 'Y-': -0.02}, clearance X 0.024 Y 0.044 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.024 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (b) 180 deg at nominal pose: sides {'X+': 0.024, 'X-': 0.015, 'Y+': 0.107, 'Y-': 0.105}, clearance X 0.019 Y 0.106 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.019 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.065 (dev -0.040) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (19.40, -1.00): seat dz -0.135 (dev -0.110) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.480, blocked ['shoulder', 'tip']), Y offset 0.297, min side gap -0.190 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted low by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz -0.075 (dev -0.050, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted high by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz +0.025 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT N-stand  clearance X 0.102 Y 0.103 per side (0.06-0.12; sides X+ 0.002 X- 0.201 Y+ 0.103 Y- 0.104) | insertion free | seat dz -0.025 vs datum CAD placement -0.025 (residual +0.000, +-0.03; INFO land - CAD shoulder -0.100; shoulder stop -0.02 tip stop 0.1 pad stop None, start counts (0, 0, 0)) | tip 0.120 (>=0.10) | engagement 3.40 (>=2.0) | yaw biased 0.05 + rock 0.00 = 0.05 deg (<=1.5; hull contacts (y, g) [[-0.6429, 0.0027], [0.6429, 0.0017]], centre proud -0.002; INFO worst single level 0.24 at z 17.50, old L/R yaw 0.12, wall range 0.007) free 5.30 (report, cap 6) | station aft +0.002 Y 0.000 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WR-stand (y1+) 0.10 bump at the wall end rows [0.915]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.54 + 0.00 = 2.54
CONTROL G-JOINT WR-stand (y1-) 0.10 bump at the wall end rows [-0.915]: yaw 3.37 + rock 0.00 = 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.37 + 0.00 = 3.37
CONTROL G-JOINT WR-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT WR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 + rock 0.00 = 0.00 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.00 + 0.00 = 0.00
CONTROL G-JOINT WR-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, 26.22): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (e) Y shift 0.30: seat dz -0.035 (dev -0.035, blocked ['tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WR-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.111 Y- 0.066) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.41, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.915, -0.01], [0.7843, -0.01]], centre proud +0.000; INFO worst single level 1.16 at z 14.60, old L/R yaw 0.25, wall range 0.103) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WL-stand (y1+) 0.10 bump at the wall end rows [0.915]: yaw 3.37 + rock 0.00 = 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.37 + 0.00 = 3.37
CONTROL G-JOINT WL-stand (y1-) 0.10 bump at the wall end rows [-0.915]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.54 + 0.00 = 2.54
CONTROL G-JOINT WL-stand (y2) 0.10 bump at the centre rows [0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT WL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 + rock 0.00 = 0.00 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.00 + 0.00 = 0.00
CONTROL G-JOINT WL-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.106, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.105, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, -26.19): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (e) Y shift 0.30: seat dz +0.305 (dev +0.305, blocked ['shoulder', 'tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WL-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.066 Y- 0.111) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.4, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.7843, -0.01], [0.915, -0.01]], centre proud +0.000; INFO worst single level 1.19 at z 14.60, old L/R yaw 0.24, wall range 0.102) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BR-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.13 + rock 0.00 = 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.13 + 0.00 = 3.13
CONTROL G-JOINT BR-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.23 + rock 0.00 = 3.23 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.23 + 0.00 = 3.23
CONTROL G-JOINT BR-stand (y2) 0.10 bump at the centre rows [-0.0]: yaw 0.05 + rock 5.22 = 5.26 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.05 + 5.19 = 5.24
CONTROL G-JOINT BR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.05 + rock 0.00 = 0.05 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.05 + 0.00 = 0.05
CONTROL G-JOINT BR-stand (a) key swollen 0.115/side: clearance X -0.020 Y -0.045 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.003, 'X-': 0.042, 'Y+': 0.061, 'Y-': 0.042}, clearance X 0.020 Y 0.052 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': 0.041, 'Y+': 0.063, 'Y-': 0.042}, clearance X 0.016 Y 0.053 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.016 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.115 (dev -0.063) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (147.06, 9.59): seat dz -0.185 (dev -0.133) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (e) Y shift 0.30: seat dz -0.035 (dev +0.017, blocked ['tip']), Y offset 0.302, min side gap -0.230 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted low by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.148 (dev -0.096, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted high by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.002 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BR-stand clearance X 0.095 Y 0.077 per side (0.06-0.12; sides X+ -0.004 X- 0.195 Y+ 0.062 Y- 0.092) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.054; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw biased 0.05 + rock 0.00 = 0.05 deg (<=1.5; hull contacts (y, g) [[-0.9, -0.0044], [0.9, -0.0029]], centre proud -0.000; INFO worst single level 0.61 at z 8.66, old L/R yaw 0.20, wall range 0.101) free 4.00 (report, cap 6) | station aft -0.004 Y 0.015 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BL-stand (y1+) 0.10 bump at the wall end rows [0.9]: yaw 3.40 + rock 0.00 = 3.40 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 3.40 + 0.00 = 3.40
CONTROL G-JOINT BL-stand (y1-) 0.10 bump at the wall end rows [-0.9]: yaw 3.18 + rock 0.00 = 3.18 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 2.96 + 0.00 = 2.96
CONTROL G-JOINT BL-stand (y2) 0.10 bump at the centre rows [-0.0]: yaw 0.00 + rock 5.22 = 5.22 deg (<=1.5) -> NEGATIVE CONTROL OK; INFO same bump on the local deposit: 0.00 + 5.22 = 5.22
CONTROL G-JOINT BL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.31 + rock 0.00 = 0.31 deg (<=1.5) -> POSITIVE CONTROL OK; INFO same recess on the local deposit: 0.31 + 0.00 = 0.31
CONTROL G-JOINT BL-stand (a) key swollen 0.105/side: clearance X -0.018 Y -0.030 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.003, 'X-': 0.042, 'Y+': 0.05, 'Y-': 0.064}, clearance X 0.020 Y 0.057 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BL-stand (b) 180 deg at nominal pose: sides {'X+': -0.002, 'X-': 0.042, 'Y+': 0.05, 'Y-': 0.066}, clearance X 0.020 Y 0.058 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.020 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.115 (dev -0.063) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (146.92, -11.42): seat dz -0.185 (dev -0.133) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.507, blocked ['shoulder', 'tip']), Y offset 0.300, min side gap -0.220 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted low by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.148 (dev -0.096, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted high by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.002 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BL-stand clearance X 0.085 Y 0.080 per side (0.06-0.12; sides X+ -0.010 X- 0.180 Y+ 0.096 Y- 0.064) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.054; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw biased 0.00 + rock 0.00 = 0.00 deg (<=1.5; hull contacts (y, g) [[-0.2571, -0.01], [0.9, -0.01]], centre proud +0.000; INFO worst single level 0.66 at z 8.66, old L/R yaw 0.26, wall range 0.101) free 4.16 (report, cap 6) | station aft -0.010 Y 0.016 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
G-JOINT ALL PASS; controls ALL NEGATIVE CONTROL OK
GATE K-RESLICE gear plate 1->1: PASS carried 2h 20m 44s 28.66 g 59 ch | re-slice 2h 20m 43s 28.66 g 59 ch | deposits pass=True failed layers [] max symdiff 0.00050 mm2
GATE K-RESLICE gear plate 2->2: PASS carried 44m 24s 3.23 g 0 ch | re-slice 44m 24s 3.23 g 0 ch | deposits pass=True failed layers [] max symdiff 0.00898 mm2
GATE K-RESLICE gear plate 3->3: PASS carried 12m 9s 0.37 g 0 ch | re-slice 12m 9s 0.37 g 0 ch | deposits pass=True failed layers [] max symdiff 0.00677 mm2
NEGATIVE CONTROL OK K-RESLICE gear: carried plate 1 vs re-sliced plate 2 -> FAIL
NEGATIVE CONTROL OK K-RESLICE gear: plate 1 with the tower expected 5 mm off -> FAIL
NEGATIVE CONTROL OK K-RESLICE airframe cost: carried plate 1 vs re-sliced plate 2 -> FAIL
GATE K-RESLICE airframe-P2P3P6 plate 4->4: PASS carried 1h 39m 39s 28.98 g 0 ch | re-slice 1h 39m 39s 28.98 g 0 ch | deposits pass=True failed layers [] max symdiff 0.80452 mm2
GATE K-RESLICE airframe-P2P3P6 plate 2->2: PASS carried 3h 44m 38s 43.76 g 0 ch | re-slice 3h 44m 38s 43.76 g 0 ch | deposits pass=True failed layers [] max symdiff 0.00000 mm2
GATE K-RESLICE airframe-P2P3P6 plate 3->3: PASS carried 6h 5m 53s 83.95 g 168 ch | re-slice 6h 5m 53s 83.95 g 168 ch | deposits pass=True failed layers [] max symdiff 0.00000 mm2
NEGATIVE CONTROL OK K-RESLICE airframe-P2P3P6: carried plate 2 vs re-sliced plate 3 -> FAIL
GATE K-RESLICE airframe-P1 plate 1->1: FAIL carried 16h 28m 46s 230.73 g 279 ch | re-slice 16h 28m 37s 230.73 g 279 ch | deposits pass=False failed layers [284, 289] max symdiff 0.90245 mm2
NEGATIVE CONTROL OK K-RESLICE airframe-P1: plate 1 with the tower expected 5 mm off -> FAIL
GATE K-RESLICE published-N6-airframe-P1 plate 1->1: FAIL carried 16h 28m 46s 230.73 g 279 ch | re-slice 16h 28m 32s 230.73 g 279 ch | deposits pass=False failed layers [283, 284, 289] max symdiff 1.30636 mm2
NEGATIVE CONTROL OK K-RESLICE published-N6-airframe-P1: plate 1 with the tower expected 5 mm off -> FAIL
```

## G. Deposited-control log SHAs (A6 s1)
- `gjoint-u7.log` `82f2725ff2db77a04ed1f86dbb78c8d13bdc074febbf463dd72c30f3044139ed`
- `gjoint-u7-diagB0.075.log` `3ce392c4221d93e43006684a5aa15098f07dace1835ea761e57f008e2721da31`
- `gjoint-u8-fb2.log` `f35000682861e05f5e43fbf30b1efab76e357b562eec2c24fae248ee49e71afd`
- `gjoint-u8-fb2-off06.log` `6e8bb14fb9b3f75513ffcd64441d4931dcaa2486f314f7b5954f36e96e1a7788`
- `a1a2/u8-fb2-seated.log` `522b66cccc27e349c5a65c17bc4ff21b964d26ba6d71584548d093a6dc1fb847`

## H. METHOD-CHANGES.md (G-WIDTH; verbatim)

# METHOD-CHANGES - G-WIDTH gate (n7_gwidth.py), for the challenger

Thresholds unchanged: deposited width >= 0.45, bridge landing >= 0.03 on the prior layer, no isolated starts, one body
per unit, no support in tenon / link web / bores / between twins / colour seams. Controls (a)-(f) must still fail.

## M-CHAIN (u4, pre-existing; listed here because this file did not exist)
- What: `bridges()` merges consecutive beads of one tool whose ends touch (< 0.005, no travel) into one path before
  measuring a span's landings (`CHAIN = True`, `chains()`).
- Why it mis-measured: the slicer splits one perimeter into 'Overhang wall' / 'Outer wall' runs exactly at the stock
  edge, so a per-run end never showed its landing (false air spans on supported perimeters).
- Controls: (a)-(f) NEGATIVE CONTROL OK with the change (p4-r6 / p5-r6 logs).

## M-f (u6) - control (f) "first layer clipped 0.15"
- Old method: the tread L1 footprint was buffered -0.15 in xy. The tread L1 contact width on stock is 1.36-1.48, so a
  0.15 xy shrink could never drop it below 0.45: the control could not fail (non-discriminating).
- New method (lead A3 §4, accepted provisionally): with clip > 0, every tread is clipped 0.15 off its contact in z
  (the tread starts at z = clip). The L1 slice height is z1/2 = 0.10 < 0.15, so the footprint is empty; for clips
  below 0.10 the footprint is the contact chord at the raised height. All treads must be on layer 1 with width >= 0.45.
- Stock (clip 0) is unchanged: the tread L1 width is measured on the real G-code deposit, min 1.36-1.48.
- Control result: "new fails 6 ... first-layer tread landing 0.000 < 0.45 -> NEGATIVE CONTROL OK" on both plates.
- Code: `first_layer()` in n7_gwidth.py (uses U.TYRE radius and the wheel-centre height).


## I. Kit-18 SHA256SUMS.txt (verbatim)
```
# kit-18 SHA-256 manifest (deliverables relative to n7/r1/kit18/, sources absolute; t1r1-sliced.3mf is held, not used)
2679b45b27b690adfe7d0823ced70846e185622023d0dadea10bd2d36fdb10ca  out/AirbusA380.gcode.3mf  (27215310 bytes)
f83b3266d7c6b4993cffc8ab430d07a4ce229c98f9cad811809e9030afa8d3dd  out/editable-3mf/AirbusA380-P2S.3mf  (56145938 bytes)
4185221504af1a2a1a523441382a9a02948f31c1e62c6c50f468022816a04249  out/editable-3mf/AirbusA380-gear-P2S.3mf  (4270521 bytes)
e5c1d3c3db5724092f36a670b612a075c48808e13df3b5b500fd2d6502d43c90  out/g-cost.md  (1077 bytes)
f47902bd9293f25b7f5bc9f7314d0520b7815a789b9c04e52ed2e5e5adeac724  out/kit18.json  (3045 bytes)
cc7f78f9cc28b7734a2e6260ee30875ca353c17726f25f58c3d5f72370796e5f  scripts/kit18_airframe.py  (6304 bytes)
0a19287ab74a420ee0b59dda713237f24fe00148a547062c60cde6db3eea1d8d  scripts/kit18_check.py  (12250 bytes)
783c7873b7df75f284b303994fb9f5b7df0188d46d4ae0c47a6fb2230f359088  scripts/kit18_costcmp.py  (1466 bytes)
f1478908b77e440d40e34e062b2fdb47c549f5504f1ee3eb73408086a1c9ed32  scripts/kit18_gear.py  (10153 bytes)
d09e14dc2d185a089c9c72d82eba91ed4feb8eb8322ce76fa33125dc7bea30b3  scripts/kit18_p4diff.py  (3340 bytes)
fa91cfd312358f1c33d15c44d36dfb041be85c77d6ecdecbb5bd18bbba2ffa8f  scripts/kit18_projcheck.py  (4559 bytes)
9f9b2287ff71c5218e4d770fff978647ef02be7e8fcbc200871b8f10e1e95c2c  scripts/kit18_report.py  (15731 bytes)
f0ad9ce69e10e8d3e940391aa2fc961a1c57f04ef783c2203345977d0dfae475  scripts/kit18_reslice_check.py  (2926 bytes)
1fc30abbd968bbc84d6f11beb60dee8f02b7f6354f258c4a80824c3acec3898e  scripts/kit18_slice.py  (1118 bytes)
52c54fea1e45dc6af399a4930eec9471d940e0d9f8d0b411f0066737c8ea5752  scripts/kit18_sliced.py  (5916 bytes)
375e945675c6334ffa7e4170abcf754ecf32817e2748d17365db0f233b8c7b30  scripts/kit18_spec.py  (2477 bytes)
f98e8807ab6825da0e4880c0cb7dfb5d8eb2a936c76ede2bbef92ebe64d551d9  scripts/kit18_tmpclean.py  (1436 bytes)
17f3112670add5efd398b52c57374fd29ea177d5397706068794e72e8e8d8be1  airframe.log  (375 bytes)
3f48670205f1b2f7feaa80c45a78d2efab642baadc4813db41e5fc7e96013ae6  check.log  (3305 bytes)
0295ef0b03950833ab6a8dcf1e5ef037444c203af5fb5d5df52c468448412ade  gear.log  (634 bytes)
8456798ac70c55d8f1011c8d129eb3b7df5a96cc01172bd0417411f788bad204  p1diff.log  (600 bytes)
b652243d60718910838e335571a3d28efed536a7139a503db74111dbdf000b4e  p4diff.log  (6138 bytes)
f2b5f9a3e7f7b6aa8390292a9de77040330c585c615f86553eb57e57e369b47c  projcheck.log  (746 bytes)
4c9fb45eaa523d9301fb951db73aeaa52304ec8cc717f524ec5b66f601f3f4ca  pub-p1diff.log  (639 bytes)
46806604b807e1f114edf1c5cce4363d6e0fcb0a6833685ac5941301e37b2484  reslice-air-234.log  (751 bytes)
a38641b0962c2272bcce5e26e583e423e7780fab41d6a725905e999462f10e8a  reslice-air-cost.log  (754 bytes)
e5be6701f9fd5da7f72953d92bd622ff5765c00175a56c71a9b5ec04bc2afbac  reslice-air-p1.log  (384 bytes)
58cd95412014cd69dbc496056e90681054de858ea780819194785c52acecef55  reslice-gear.log  (752 bytes)
ab33077ec2e7fed0314a0c839dfca5f94e8995d283fc0a90c2509aac7e7b9910  reslice-p4-fixpoint.log  (417 bytes)
b7d28222c60d2a06bd229e1e5a89d365992e80188c2b5caef9cc362ad44e44d8  reslice-p4-vs-fb2.log  (474 bytes)
7b29fbd4c93c7210c51a20a3f03b3e306d20a3de4127e9bcad2807302b4eee23  reslice-pub-air-p1.log  (441 bytes)
8df0e4e12d517a0d0f909a5c73f6de3ba2246561327cf9f4ca6d88e4fc823ebf  sliced.log  (1247 bytes)
6dfc7480a4e124f89c12e4d81341a8558c9d838b0a9c3c33ab4bc24be7406e43  p4gates/gjoint.log  (19279 bytes)
4fd102bb8508e41aaf62aca21cd882314e1cd2e7f0c6dbd33d805e21e7a1e780  p4gates/gwidth.log  (3332 bytes)
f42c9ba969ac474622c8fd0433467b4a402e9e8775554d734a327fe0a317a12d  reslice/p4-reopened.3mf  (2539506 bytes)
c3728e18d2581fc2172036746933e4209414f4af0203e7f5df6b6ebe844f390e  reslice/p4-fixpoint.3mf  (2539555 bytes)
151ddda52077772936ae1d22c71085ca522c59c652873560ae42b5221ac686f1  reslice/gear-resliced.3mf  (4175978 bytes)
5d8db6b3644457d119a05dc4329e87a68bdcf2b7ffb4ee2ae3a4ccf5c92666de  reslice/air-resliced.3mf  (55022942 bytes)
0a852d0dd6befdcbccf8478e71ee8e05c533193f758a78f2119ab677b50ca23f  reslice/pub-air-resliced.3mf  (55023984 bytes)
a7d1a7a91a41d8876893553366a5b3a4391a68002415097fd382daf903a08848  reslice/pids.txt  (138 bytes)
826350bce528ad33e6e7495e51846640117eb509b2749ac453c9fc70ecef294a  reslice/tmpclean-1.log  (413 bytes)
9ba441e954a2d48be6fa90ce8baf8c3739f581df1c7576a77d945c03c80aa1e4  reslice/tmpclean.log  (360 bytes)
# sources
1bfcb2bd7d3cbe805a6004d8d286911f36cfafcafd51819f5edb69155255adbb  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5/Fuselage-1.stl  (79352184 bytes)
105ac1755bcd499f74a8c8ab586ac1d199880b55ac121bfb926e452a7d12a704  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5/Fuselage-2.stl  (4694484 bytes)
4dabf1631b8cdd21abb3124a09e022aa5a0b6b1257a0556a4b8f210f08ef6557  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5/Fuselage-3.stl  (5927884 bytes)
0daebea3de8a56588daa130aa275e6fe8dadca6f1f82571526b9bf64b1efdac9  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5/Fuselage-4.stl  (995184 bytes)
d1e1e7c26a6c067b9ba7acf8f88c3f3788f97ded763e702535a5d51660fd9182  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/SHA256SUMS.txt  (905 bytes)
89e277f6642a4a781c72f0d565f93ff2cc93dc294b427f7d89ef429d3c673351  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/t1r1-held/t1r1-sliced.3mf  (41951288 bytes)
835792be7780a6befcfde84de5e30c464250484718c7679317d5637e3949a2b3  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/plates/p4-r8-fb2/sliced.3mf  (2539650 bytes)
81801c92fcd1599bcd2ae7e504527b2ae39e0e64eb1b4ec7c1ab3041b9d77e2f  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/stand/run5/sliced.3mf  (1344160 bytes)
1bfcb2bd7d3cbe805a6004d8d286911f36cfafcafd51819f5edb69155255adbb  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/stl/Fuselage-1.stl  (79352184 bytes)
105ac1755bcd499f74a8c8ab586ac1d199880b55ac121bfb926e452a7d12a704  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/stl/Fuselage-2.stl  (4694484 bytes)
4dabf1631b8cdd21abb3124a09e022aa5a0b6b1257a0556a4b8f210f08ef6557  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/stl/Fuselage-3.stl  (5927884 bytes)
0daebea3de8a56588daa130aa275e6fe8dadca6f1f82571526b9bf64b1efdac9  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/stl/Fuselage-4.stl  (995184 bytes)
c50f00abb43f641a4c9ec27e091e0240faa8a7b10b5c775ef53916909fc8c32c  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/AirbusA380.gcode.3mf  (26417395 bytes)
12f5de88bc218db737bbb2aae25c65a99065dc4245ab8f5f21fcedbccb0af7ae  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/editable-3mf/AirbusA380-P2S.3mf  (55024512 bytes)
e57f9a2fae546f6bfd178bfa662104d70260525af9a6ae0a1de97ad14f25d4d4  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/editable-3mf/AirbusA380-gear-P2S.3mf  (1678787 bytes)
```


## J. A6 note R3: re-run with the binding as-seated read (no geometry change)

The lead ruled that the as-seated read binds. It includes the measured G-JOINT seat residual on top of the removed δ. The B cap is corrected to 0.64; N and W stay at 0.60.

- **Script:** `src/scripts/n7_a6_r3b.py`, a copy of `n7_a6_r3.py` with the read changed to skin − (seated underside + measured residual) and the B cap set to 0.64.
- **Log:** `r3-a6b-u8-fb2.log`, sha256 `4686b8631a93e26c747d2d3bdb275f30ceee5484c53fd2d5c4639e3290fc6f21`, exit **0**.
- **Control:** u7 BR-stand, read the same way, gives 0.660. The ruling note quoted 0.659; the gap is rounding of the u7 δ (−0.0392) and residual (−0.0442). It FAILS the 0.64 cap, so NEGATIVE CONTROL OK.
- **Supersedes:** the R3 line in §B. B now reads **0.638 against the 0.64 cap: PASS**.
- **README disclosure, replacing "B collar read 0.615 against cap 0.62" in §D:** "BLG seat collar 0.64 mm (160 mm real) below the belly skin."

```
GATE R3-A6b N-stand as-seated flange read (A6 note R3): skin 11.672 - (underside 15.425 [CAD 15.450, delta body +0.0250 removed] +0.000 measured seat residual) = -3.753 (-938.2 mm real) (cap 0.60) -> PASS | INFO CAD-frame -3.778, delta-removed only -3.753
GATE R3-A6b WR-stand as-seated flange read (A6 note R3): skin 14.312 - (underside 13.900 [CAD 13.900, delta body +0.0000 removed] -0.005 measured seat residual) = +0.417 (104.2 mm real) (cap 0.60) -> PASS | INFO CAD-frame +0.412, delta-removed only +0.412
GATE R3-A6b WL-stand as-seated flange read (A6 note R3): skin 14.312 - (underside 13.900 [CAD 13.900, delta body +0.0000 removed] -0.005 measured seat residual) = +0.417 (104.2 mm real) (cap 0.60) -> PASS | INFO CAD-frame +0.412, delta-removed only +0.412
GATE R3-A6b BR-stand as-seated flange read (A6 note R3): skin 8.511 - (underside 7.896 [CAD 7.948, delta body +0.0522 removed] -0.023 measured seat residual) = +0.638 (159.5 mm real) (cap 0.64) -> PASS | INFO CAD-frame +0.563, delta-removed only +0.615
GATE R3-A6b BL-stand as-seated flange read (A6 note R3): skin 8.511 - (underside 7.896 [CAD 7.948, delta body +0.0522 removed] -0.023 measured seat residual) = +0.638 (159.5 mm real) (cap 0.64) -> PASS | INFO CAD-frame +0.563, delta-removed only +0.615
CONTROL R3-A6b u7 BR-stand as-seated read (delta body -0.0392 removed, measured residual -0.0442 applied): +0.660 vs B cap 0.64 -> NEGATIVE CONTROL OK
R3-A6b PASS
```


---

# N7 A9: u9 stand gear and kit-19. Supersedes kit-18 as the candidate

**Setup:**
- P1 is the N6 P1 fallback (TF5, identical to the published body). It is final for N7, because t1r2d failed A8.
- The table set is N6 fb4, unchanged.
- P2, P3 and P6 are frozen.

**Shipped from A9:**
- **V2:** the BLG seat flange hinged 22° outboard of |Y| 10.25. Deposited R3-P max is 0.5565 against the 0.60 cap.
- **V4:** the NLG steering collar (white ΔY 1.96) and the lamp bar (0.75 forward of the Ø1.50 cylinder).
- **All the §5 gate-method fixes.** Their reports are `u9/report-u9-methods.md` and `u9/methods/final/`.

**Reverted to u8-fb2 under A9 §7 and disclosed.** A member that is wrong but present is kept rather than traded for one that is missing.

| Member | Why it was reverted |
|---|---|
| V1 BR/BL BTA aft and WR/WL BTA | the Ø0.65 BTAs did not deposit in the P4 slice |
| V1 BR/BL drag brace aft | G-JOINT residual −0.063 against ±0.03 |
| V3 WR/WL drag brace | failed G-WIDTH even after the 0.125 end-gap fallback |
| V3 WR/WL side stay | its own-axis extension is 47.6° in print, over the 44° limit. The re-aim about the root is not ruled; that build is held in `u9/opt-stay-reaim` |
| V3 N-stand drag brace | the ruled extension passes 0.162 from the N doors, below the 0.30 minimum |

**Open finding for the lead (pre-existing, no gate covers it):** the u8-fb2 drag-brace end caps overlap the airframe CAD by about 0.18 mm into the wing and 0.12 mm into the belly, outside the G-JOINT window.

**Deposit gates on P4 (u9):** G-WIDTH (C04), G-COLOUR (shaft-normal), G-JOINT and yaw (seats.json with absolute_offset and deviation_from_design), deposited R3-P and the G-STAND sweep guard all PASS. All controls behave.

**P4:** 2h20m42s, 28.66 g, 59 changes, against the A9 caps of 2:35 / 31.0 g / 64.

**Kit-19:** 31:16:11, 419.68 g, 506 changes, 4 slots, against 36 h / 450 g / 4. KIT19 PASS, covering K-BYTES, B0, the fifth-slot mutant, K-PROJ and the reopened P4. The airframe project is byte-identical to kit-18's.

**Views (`views-u9/`):**
- 30 before/after boards (published N6 left, u9 right, same crop, print colours and grey) at the owner camera (`owner-cam*`, `owner-cam-world*`), z04 (`z04-main-world*`, canonical), r04 (`r04-full*`), stand side, and the BLG/WLG/NLG close-ups and side close-ups.
- The critic's u8-fb2 vs u9 diff boards are `diff-u8fb2-u9-{blg,nlg}-{ams,grey}.png`.
- `angles.json`: WLG +14.000, BLG +5.000; the controls fail.
- The stand units are placed by the u9 G-JOINT absolute_offset (N −0.025, W −0.005, B −0.075).

**Posed blend:** `views-u9/AirbusA380-N7.blend`, sha256 `ba0e67e12ee6fb724e803b88b189be1739d78b9584a0bc13412d55bf90680bd6`.

**Images:** diff-u8fb2-u9-blg-ams.png, diff-u8fb2-u9-blg-grey.png, diff-u8fb2-u9-nlg-ams.png, diff-u8fb2-u9-nlg-grey.png, owner-cam-ams.png, owner-cam-grey.png, owner-cam-world-ams.png, owner-cam-world-grey.png, r04-full-ams.png, r04-full-grey.png, stand-blg-ams.png, stand-blg-grey.png, stand-blg-side-ams.png, stand-blg-side-grey.png, stand-gear-side-ortho-ams.png, stand-gear-side-ortho-grey.png, stand-nlg-ams.png, stand-nlg-grey.png, stand-nlg-side-ams.png, stand-nlg-side-grey.png, stand-side-ams.png, stand-side-grey.png, stand-wlg-ams.png, stand-wlg-grey.png, stand-wlg-side-ams.png, stand-wlg-side-grey.png, table-gear-side-ortho-ams.png, table-gear-side-ortho-grey.png, table-side-ams.png, table-side-grey.png, z04-main-ams.png, z04-main-grey.png, z04-main-world-ams.png, z04-main-world-grey.png

## u9 builder report, verbatim (`u9/report-u9.md`)

# N7 u9 final report (u9 finisher, binding A9)

Written 2026-12-23 by the u9 finisher. Work folder `R = n7/r1`. The 3d_design repo was only read: no edit, no commit.
The appendix copies every GATE and NEGATIVE CONTROL line verbatim from the logs (`scratch/u9f_report_appendix.py`).

## 1. Verdict

- **Every fit and print gate passes on the final P4 deposit, and again on kit-19's reopened P4. No STOP.**
  - G-JOINT and yaw, G-WIDTH, G-COLOUR, deposited R3-P: PASS.
  - CAD gates: R3-P, G-V4, A1-world, A2 and G-STAND: PASS.
  - Every A9 §7 fallback taken is reported as **FALLBACK**, not as PASS (33 rows, none counted as a pass).
- **What ships from u9:** only **V2** (BLG hinged seat flange) and **V4** (NLG white collar, ΔY 1.96, and lamp bar 0.75 forward).
- **Reverted to u8-fb2 and disclosed:** every V1 member (all four BTAs, the BLG drag brace) and every V3 member (WLG side stay, WLG forward drag brace, NLG drag brace). Each failed its gate, or its fallback failed (§3).
- **P4** (`u9/p4`): 2h 20m 42s, 28.66 g, 59 colour changes. A9 §6 caps are 2:35 / 31.0 g / 64.
- **Kit-19** (`u9/kit19/out/AirbusA380.gcode.3mf`, sha256 `50318cf897d655e6cfae74a5d155b47297cec1343553353ebc74c890e4c1a768`):
  - 7 plates, **31:16:11, 419.68 g, 506 colour changes, 4 slots**;
  - KIT19 PASS.
- **Marker:** `u9/units-final.ok` written (units dir, env, units.json sha, 70 per-mesh SHAs, seats, gate list).
- **FINDING for the lead** (pre-existing in u8-fb2 and kit-18, not a u9 gate fail): the reverted u8-fb2 drag-brace end caps overlap the airframe CAD at the as-seated pose. No deposit gate covers these points (§6).

## 2. Final units (`u9/units`, replaced; = `u9/fb/C/units`, 81/81 files byte-identical)

- **Environment:** u8-fb2 base env (`scratch/build.sh`) plus
  `N7_U9=1 N7_U9_NBRACE=0 N7_U9_STAY=0 N7_U9_BTA=0 N7_U9_WBRACE=0 N7_U9_BBRACE=0`.
  Build log `logs/build-u9-final2.log`, rc 0.
- **units.json** sha256 `20728e08d21b91c24a1d33680a33b73af24067768d42b45082fb3b3cedc6c751`.
- **IDENT** (`logs/ident-u9f2.log`, PASS rc 0):
  - final = fb/C, byte for byte;
  - the table set and all WR/WL-stand meshes are identical to u8-fb2;
  - only the N- and B-stand meshes differ: N-stand-white 1.93 mm³ and N-stand-alloy 0.032 mm³ (V4); B-stand-white 0.84 mm³ (V2 flange);
  - both negative controls are detected: a 1e-6 nudge, and the pre-fallback Ø0.65 BTA at 3.66 mm³.
- **Held, not shipped:**
  - `u9/opt-stay-reaim` (+`-seated`): the re-aimed side stay;
  - `u9/opt-pre-fallback` (+`-seated`, `-off06`) with `u9/p4-pre-fallback*` and `u9/gates-pre-fallback`: the full u9 as ruled;
  - `u9/fb/A`, `u9/fb/B`: the fallback trials.

## 3. Fallback chain (A9 §7: each item on its own, then revert that member to u8-fb2)

| Member (A9 item) | Gate that failed | Measured | Fallback tried | Result | Ships |
|---|---|---|---|---|---|
| WR/WL side stay (V3) | G-V1 print angle on its own axis | 47.57° > 44.0° | re-aim about the root (not ruled) | held only (`opt-stay-reaim`) | **u8-fb2**, 0.814 short of the wing (centre; critic's 0.809) |
| N drag brace (V3) | G-V3 door clearance | 0.162 < 0.30 | none that also clears the doors | — | **u8-fb2** |
| BR/BL/WR/WL BTA Ø0.65 (V1) | **G-WIDTH** on the u9 P4 deposit (31 fails in total) | BTA min 0.000 on all four; 17–20 of 110–119 samples missing; not connected (`gates-pre-fallback/gwidth.log`) | member reverts (V1 has no separate fallback) | fb/A and fb/B: BTA 0.66–0.68 deposited and connected | **u8-fb2** |
| WR/WL forward drag brace, flat-cut end (V3) | **G-WIDTH** | WR min 0.000 at t 0.98 (L135), 3/128 missing, not connected; WL min 0.445; isolated start L136, area 0.144 | V3 fallback gap 0.125 (`fb/A`, `N7_U9_GAP_WBRACE=0.125`) | still FAIL: min 0.000 at t 0.98 (L134), 3/126 missing, not connected; isolated start L135, area 0.157 / 0.148 (6 fails) | **u8-fb2** (`fb/B`: G-WIDTH PASS) |
| BR/BL drag brace aft, flat end (V1) | **G-JOINT** BR/BL | seat dz −0.115 vs datum −0.052, residual **−0.063** (band ±0.03); the aft end meets the deposited P1 belly at x 149.38–149.66 | member reverts | `fb/C`: G-JOINT PASS, residual −0.023 | **u8-fb2** |
| BLG seat flange (V2) | R3-P | max 0.5565 ≤ 0.60 | — | PASS | **u9** |
| NLG collar and lamp (V4) | G-V4 | ΔY 1.96 ≥ 1.90; lamp 0.75 ≥ 0.40 | — | PASS | **u9** |

On G-WIDTH and G-JOINT: each failure was on a likeness member and was cleared by reverting that member (A9 §7). After the reverts, the gate passes on the shipped deposit. The fit and print gates themselves never failed after a fallback, so the STOP rule did not trigger.

P4 cost through the chain:

| Variant | Time | Grams | Changes |
|---|---|---|---|
| Full u9 (pre-fallback) | 2h10m12s | 26.28 g | 53 |
| fb/A | 2h20m39s | 28.66 g | 59 |
| fb/B | 2h20m40s | 28.66 g | 59 |
| fb/C | 2h20m42s | 28.66 g | 59 |
| **Final** | **2h20m42s** | **28.66 g** | **59** |

## 4. Gates on the final units and the final P4 (exit codes; full lines in the appendix)

| Gate | Log | rc | Result |
|---|---|---|---|
| CAD: G-V1, R3-P, G-V3, G-V4 (`n7_u9_gates.py`) | `logs/gates-u9f2.log`, `gates-u9f2.json` | 0 | SUMMARY rows 14 fail 0; controls 8 bad 0; fallbacks 33 disclosed → **PASS with fallback**. R3-P max: N 0.475, WR 0.4347, WL 0.4332, BR 0.5565, BL 0.5563 (≤ 0.60). Spread ≤ 0.0011. Sheared top 0.1369 / 0.1368. G-V4 1.96 / 0.75. Every G-V1/G-V3 row is FAIL → FALLBACK. |
| A1-world and G-STAND gear rows | `logs/gear-stand-u9f2.log` | 0 | A1-world: BLG +5.00, WLG +14.00 → PASS; 5 controls OK. Gear rows PASS (B static 3.970 / 3.973; sweep ≥ 0.60 cap); 2 controls OK. |
| A1 attitude and A2 daylight (as-seated) | `logs/a1a2-u9f2-seated.log` | 0 | A1 26 rows, 0 fail. A2 58 rows, 0 fail. RESULT A1/A2: PASS. |
| G-WIDTH (C04 version) | `gates/gwidth.log` | 0 | **PASS (0 fails)**; 10 controls OK. Shipped BTA min widths WR 0.68, WL 0.67, BR 0.66, BL 0.66, all connected; W forward brace 0.68; all units 1 body, 0 isolated. |
| G-COLOUR (shaft-normal probe) | `gates/gcolour.log` | 0 | **PASS (0 fails)**; 9 controls OK. |
| G-JOINT and yaw | `gates/gjoint.log` | 0 | **PASS ×5**; see the table below. |
| G-JOINT-A6 (A6 δ fallbacks unchanged) | `gates/gjctrl.log` | 0 | PASS ×5. In-script controls: 85 lines, 0 PASSED (BAD). (ii) snap-off 0.06 on N/BR/BL → NEGATIVE CONTROL OK. |
| off06 twin (control input) | `gates/gjoint-off06.log` | 1 | Expected FAIL: N residual −0.060 (band ±0.03); BR/BL clearance X −0.117 (band 0.06–0.12; residual −0.022 against own datum −0.113). |
| Deposited R3-P (seats = `gates/gjoint/seats.json`) | `gates/r3p-deposited.log` | 0 | Same values as CAD: N 0.475, WR 0.4347, WL 0.4332, BR 0.5565, BL 0.5563 ≤ 0.60 → **PASS**; 4 R3-P controls fail as required. |
| G-STAND sweep guard (run5, pitch 5) | `gates/sweep.log` | 0 | Centreline 0.165 ≥ 0.15; 0.140 at −0.025 lateral (INFO); hull guard 0.1622; static 1.058; 3 controls OK → **PASS**. |

**G-JOINT and yaw** (`seats.json` carries `absolute_offset` and `deviation_from_design`):

| Unit | Clearance X / Y | Tip | Engagement | Yaw | absolute_offset | deviation_from_design |
|---|---|---|---|---|---|---|
| N | 0.102 / 0.103 | 0.120 | 3.40 | 0.05° | −0.025 | 0.000 |
| WR | 0.090 / 0.089 | 0.210 | 2.55 | 0.00° | −0.005 | −0.005 |
| WL | 0.090 / 0.089 | 0.210 | 2.55 | 0.00° | −0.005 | −0.005 |
| BR | 0.095 / 0.077 | 0.240 | 2.50 | 0.01° | −0.075 | −0.023 |
| BL | 0.089 / 0.080 | 0.240 | 2.50 | 0.00° | −0.075 | −0.023 |

The B design datum is −0.0522.

**Final P4** (`u9/p4`, scripts `scratch/fgates.sh`):
- `sliced.3mf` sha256 `3c5ff0e576c7d60f5b76912133bbd445c1228f27d6bf68f3b29a9d7e2a80846d`, G-code sha `ff8653065989…`;
- **2h 20m 42s (8442 s), 28.66 g (white 5.97, charcoal 6.82, alloy 15.87), 59 changes**;
- caps ≤ 2:35 / ≤ 31.0 g / ≤ 64: PASS, also gated in the kit check.

## 5. Kit-19 (`u9/kit19`, `run_kit19.sh`, tooling = kit-18 scripts renamed kit19_*)

| Plate | Content | G-code sha | Time | Grams | Changes | Slots |
|---|---|---|---|---|---|---|
| P1 | N6 P1 fallback N6-P1-TF5 = published N6 P1 (P1-IDENTITY PASS, B0) | db980900 | 16h 28m 46s | 230.73 | 279 | [1,2,3,4] |
| P2 | flying surfaces (published, B0) | eb4d13c3 | 3h 44m 38s | 43.76 | 0 | [3] |
| P3 | powerplants (published, B0) | 106e8fd7 | 6h 5m 53s | 83.95 | 168 | [1,2,3] |
| P4 | u9 final stand set, reopened re-slice | 4da44efc (new) | 2h 20m 42s | 28.66 | 59 | [1,2,3] |
| P5 | table set N6 fb4: bogies and nose wheels (published N6 P4) | c8bb753c | 44m 24s | 3.23 | 0 | [2] |
| P6 | stand D5 and nose doors (run5) | 50516a36 | 1h 39m 39s | 28.98 | 0 | [1] |
| P7 | table set N6 fb4: legs (published N6 P5) | 5095ee85 | 12m 9s | 0.37 | 0 | [3] |
| **Kit** | 7 plates | `50318cf8…` | **31:16:11** | **419.68** | **506** | **4** |

**Kit gates** (`check.log` exit 0 → `KIT19 PASS`):
- The first `check.log` run exited 1 on an import error: `c2_issue` was not found because of the copied sys.path depth. That was not a gate result. Three reruns exited 0: after the path fix and after two control-label fixes, with the same gate results.
- K-BYTES PASS, with controls OK; the pre-reopen u9/p4 is among the swap controls.
- B0 PASS, with controls OK.
- G-SLOTS (A9 §5.7, metadata-based) PASS. The fifth-slot mutant (P6 with slot 5 in the packed metadata, then also in the G-code header) gives cap FAIL and G-SLOTS FAIL → NEGATIVE CONTROL OK.
- G-COST / G13:
  - kit 31:16:11, 419.68 g, 4 slots (caps 36 h / 450 g / 4) → PASS. The controls are 450.01 g, 36:00:01 and a fifth slot, each FAIL. The log also lists a +10 g phantom plate that PASSes; the log labels it not discriminating, because the margin is 30.32 g;
  - P1 sub-cap +0 → PASS;
  - **P4 cap (A9 §6) 2h20m42s, 28.66 g, 59 (caps 2:35:00 / 31.00 g / 64) → PASS.** Controls of 65 changes, 31.01 g and 2:35:01 all FAIL → NEGATIVE CONTROL OK.

**K-PROJ** (`projcheck.log` rc 0): plates and objects PASS; 6 controls OK.

**P4 reopen:**
- reopened vs fixpoint: K-RESLICE PASS (2h20m42s / 43s, 28.66 g, 59; max 0.00151 mm²), control OK;
- u9/p4 vs reopened: FAIL. This is the expected first-reopen finding: same cost, the deposit rule fails in the same layers as kit-18's fb2 reopen, max 0.126 mm² (`p4diff.log`).
- On the reopened bytes, G-WIDTH PASS, G-COLOUR PASS and G-JOINT PASS (all rc 0). The G-JOINT GATE lines are identical to u9/p4's. Two control lines differ only by the deposit probe position or value (≤ 0.005), and both are still NEGATIVE CONTROL OK.

**Projects:**
- Gear project `39db21dc…`: re-slice K-RESLICE PASS on all 3 plates (P4 max 0.00049 mm²), 2 controls OK.
- Airframe project `f83b3266…`: byte-identical to kit-18's, so it was not re-sliced again. Kit-18's airframe re-slice evidence applies.

**Manifest:** `u9/kit19/out/SHA256SUMS.txt` (56 lines). Kit report: `u9/kit19/report-kit19.md`.

Kit-19 costs the same as kit-18 apart from P4 −2 s: kit-18 was 31:16:13 / 419.68 g / 506.

## 6. FINDING for the lead: the u8-fb2 brace end caps overlap the airframe CAD

Probe `scratch/probe_brace_end.py` (`logs/probe-brace-end.log`): the shipped final meshes at the as-seated body dz, booleaned against the airframe CAD in a ±1.2 box about the brace end.

| Unit | Brace end | Seated dz | Intersection | Bbox | End-cap centre | Depth into skin |
|---|---|---|---|---|---|---|
| WR / WL | (130.4, ±24.912, 13.874) | −0.005 | **0.029324 mm³** each | z 13.956–14.244 | 0.197 below the wing skin (r 0.375) | ≈ 0.18 |
| BR / BL | (144.4, ±10.528, 8.278) | −0.075 | **0.012983 / 0.012994 mm³** | z 8.348–8.578 | 0.259 below the belly | ≈ 0.12 |

- No deposit gate checks these points. G-JOINT's window and seat-sweep columns sit about the tenon centre `TEN` (`n7_gjoint.py` l.37, l.366–393), and both brace ends lie outside the window:
  - W: TEN (134.40, ±24.912), host window x 132.0–136.8, columns x ≥ 132.4. The brace end is at x 130.08–130.71.
  - B: TEN (148.00, ±10.528), window x 145.6–150.4. The brace end is at x 144.14–144.69.
- G-V3 "no member may penetrate P1/P2" was written for the u9 members. These members were reverted by A9 §7, so the rule was not applied to them.
- The geometry is unchanged from u8-fb2, so it is already in kit-18. A9's "WR/WL drag brace (now 0.193 off)" is the end-cap centre metric. With r 0.375, the cap surface sits about 0.18 (W) and 0.12 (B) inside the skin in the CAD.
- Possible effect, not measured on a deposit: the Ø0.75 brace end touches the wing or belly before the tenon seats, so the brace flexes or the unit is held up.
- Smallest next action: a lead ruling. Options: accept it (the brace flexes), or rule a deposit-vs-deposit check at the brace end. Trimming the end cap is a geometry change that A9 does not rule.

## 7. Deviations (all disclosed; no gate weakened)

1. **Env hooks** added in `src/scripts/n7_units_u9.py` (backups `.pre-u9f.py.bak` and `.pre-u9f-fb.py.bak`). The default with each hook unset = the ruled u9.
   - `N7_U9_STAY=0`: side stay = u8-fb2.
   - `N7_U9_BTA=0`: BTAs = u8-fb2.
   - `N7_U9_WBRACE=0` and `N7_U9_GAP_WBRACE=x`: W forward brace = u8-fb2, or the V3 gap fallback.
   - `N7_U9_BBRACE=0`: B brace = u8-fb2 forward brace with its knee; records `info.u9_bbrace_reverted`.
2. **`src/scripts/n7_u9_gates.py`** (backups as above) reports fallbacks as FALLBACK, never PASS:
   - side-stay `centre` metric;
   - `brace_reverted()` measures each reverted W/B brace (centre, surface, intersection, sweep);
   - G-V1 rows for the reverted BTA and brace members carry "[shipped u8-fb2 member]";
   - L-side units mirror `brace_end`/`knee` from units.json, which stores them on the R side (fixes wrong L values; R unchanged).
3. **`src/scripts/n7_gjoint.py`**: the INFO-only `shoulder_cad` was made robust. It crashed on the u9 B-stand section and feeds no gate (backup `.pre-u9f.py.bak`).
4. **Kit-19 scripts:**
   - sys.path depth fixed in `kit19_check.py`;
   - the stale "p4-r8-fb2" control labels renamed to u9/p4 (`check.log` re-run, same result);
   - `kit19_report.py` rewritten for kit-19 (original kept as `.from-kit18.py.bak`).
5. **Slicer nondeterminism:** identical units sliced twice give different `.3mf`/G-code bytes (embedded metadata) but identical time, grams and changes. The final P4 is the `u9/p4` slice (`fb/C` is the same units).
6. **Bambu temp:** only my own exited slicer PIDs' leaf folders were removed (`logs/tmpclean-u9f.log`, `kit19/reslice/tmpclean.log`; 11 leaves). The day folder, PID 92586 (GUI, running) and the other PIDs' leaves were left untouched.

## 8. A9 §8 disclosures (measured)

- **BLG seat flange:** a hinged lip at most **0.557 mm** below the belly (R3-P max BR 0.5565, BL 0.5563, ≤ 0.60; deposited seats give the same).
- **NLG axle** X 18.127, **0.75 mm** (0.19 m real) forward of the P1 DLT photo estimate 18.88. The rake stays at −8.5° (A1 N rake −8.507, PASS).
- **"Brace ends 0.04–0.10 short of the skin, by design"** cannot be stated: no u9 brace end ships. Disclose instead:
  - "WR/WL side stay unchanged from u8-fb2, **0.814** short of the wing (end-cap centre; critic's 0.809; surface gap 0.390)";
  - "WR/WL and BR/BL drag braces and the NLG brace unchanged from u8-fb2" (W end-cap centre 0.197, B 0.259; see the §6 finding);
  - "BTAs unchanged from u8-fb2 (BLG BTA forward)".
- **Table set** is N6 fb4: unchanged gear, monochrome hubs (P5 c8bb753c + P7 5095ee85).
- **Stand sweep** ≥ 0.15 on the centreline only: 0.165 on the registered centreline; 0.140 at −0.025 lateral; hull guard 0.1622.
- **G-COLOUR** is the shaft-normal metric (§5.1): PASS, 9 controls OK.
- **Also:** NLG brace unchanged from u8-fb2 (V3 door clearance 0.162 < 0.30). V4 collar and lamp shipped (ΔY 1.96, lamp 0.75).

## 9. Open for the lead

1. The §6 brace-end CAD overlap: accept it, or rule a check or fix.
2. V1 and V3 are fully reverted, so the BLG drag brace and BTA stay forward (u8-fb2). Only V2 and V4 change the likeness.
3. Kit-19 P4 is the reopened re-slice (as kit-18); the P5/P7 table-set interpretation is kept.
4. Renders (A9 §7 step 4) are the views helper's job; it waits for `u9/units-final.ok`.

## Appendix A: GATE / NEGATIVE CONTROL lines, verbatim
Rule: every log line that starts with GATE, NEGATIVE CONTROL, CONTROL, SUMMARY, RESULT, KIT19, K-RESLICE, IDENT or PROBE, or contains NEGATIVE CONTROL, copied verbatim. Exit code from the log's MEMGUARD line, else the run ledger (`gates/times.txt`, `logs/cad-final.times`, `kit19/times.txt`). Paths are relative to `u9/`.

### A.1 CAD gates G-V1 / R3-P / G-V3 / G-V4 on the final units: `logs/gates-u9f2.log`, exit 0 (MEMGUARD), 56 lines
```
GATE G-V1  WR-stand BTA |beam_pos| <= 2.21 [shipped u8-fb2 member] -3.7                         FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  WR-stand BTA length <= 6.0 [shipped u8-fb2 member] 6.624                        FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  WR-stand BTA print angle <= 44.0 [shipped u8-fb2 member] 44.4                         FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  WR-stand forward drag brace (A9 s3 own-axis extension, flat end) reverted                     FAIL -> FALLBACK ruled flat-cut end not deposited (G-WIDTH: t 0.98 missing, isolated start L136) and the V3 fallback gap 0.125 also fails (t 0.98 missing, isolated L135; u9/fb/A/gwidth.log) -> A9 s7 revert, u8-fb2 brace shipped, disclosed
GATE G-V1  WR-stand stay (A9 s3 own-axis extension) print angle <= 44.0 47.57                        FAIL -> FALLBACK own axis fails 44 deg -> stay reverted to u8-fb2 (A9 s7 likeness fallback; re-aim about the root not ruled), disclosed
GATE G-V1  WL-stand BTA |beam_pos| <= 2.21 [shipped u8-fb2 member] -3.7                         FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  WL-stand BTA length <= 6.0 [shipped u8-fb2 member] 6.624                        FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  WL-stand BTA print angle <= 44.0 [shipped u8-fb2 member] 44.4                         FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  WL-stand forward drag brace (A9 s3 own-axis extension, flat end) reverted                     FAIL -> FALLBACK ruled flat-cut end not deposited (G-WIDTH: t 0.98 missing, isolated start L136) and the V3 fallback gap 0.125 also fails (t 0.98 missing, isolated L135; u9/fb/A/gwidth.log) -> A9 s7 revert, u8-fb2 brace shipped, disclosed
GATE G-V1  WL-stand stay (A9 s3 own-axis extension) print angle <= 44.0 47.57                        FAIL -> FALLBACK own axis fails 44 deg -> stay reverted to u8-fb2 (A9 s7 likeness fallback; re-aim about the root not ruled), disclosed
GATE G-V1  BR-stand BTA |beam_pos| <= 4.42 [shipped u8-fb2 member] -7.1                         FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  BR-stand BTA length <= 6.0 [shipped u8-fb2 member] 8.923                        FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  BR-stand BTA print angle <= 44.0 [shipped u8-fb2 member] 51.42                        FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  BR-stand BTA centroid X > leg axis X [shipped u8-fb2 member] 144.260 vs 148.245           FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  BR-stand brace centroid X > leg axis X [shipped u8-fb2 member] 146.246 vs 148.046           FAIL -> FALLBACK fails on the u8-fb2 member; ruled aft brace flat end meets the deposited P1 belly (G-JOINT BR/BL seat residual -0.063, first contact x 149.38-149.66 = brace end; u9/gates/gjoint-try.log) -> A9 s7 revert, u8-fb2 forward brace + knee shipped, disclosed
GATE G-V1  BR-stand brace print angle <= 44.0 [shipped u8-fb2 member] 51.82                        FAIL -> FALLBACK fails on the u8-fb2 member; ruled aft brace flat end meets the deposited P1 belly (G-JOINT BR/BL seat residual -0.063, first contact x 149.38-149.66 = brace end; u9/gates/gjoint-try.log) -> A9 s7 revert, u8-fb2 forward brace + knee shipped, disclosed
GATE G-V1  BR-stand brace end X <= 149.70 [shipped u8-fb2 member] 144.4                        FAIL -> FALLBACK passes on the u8-fb2 member; ruled aft brace flat end meets the deposited P1 belly (G-JOINT BR/BL seat residual -0.063, first contact x 149.38-149.66 = brace end; u9/gates/gjoint-try.log) -> A9 s7 revert, u8-fb2 forward brace + knee shipped, disclosed
GATE G-V1  BL-stand BTA |beam_pos| <= 4.42 [shipped u8-fb2 member] -7.1                         FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  BL-stand BTA length <= 6.0 [shipped u8-fb2 member] 8.923                        FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  BL-stand BTA print angle <= 44.0 [shipped u8-fb2 member] 51.42                        FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  BL-stand BTA centroid X > leg axis X [shipped u8-fb2 member] 144.260 vs 148.245           FAIL -> FALLBACK fails on the u8-fb2 member; ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed
GATE G-V1  BL-stand brace centroid X > leg axis X [shipped u8-fb2 member] 146.246 vs 148.046           FAIL -> FALLBACK fails on the u8-fb2 member; ruled aft brace flat end meets the deposited P1 belly (G-JOINT BR/BL seat residual -0.063, first contact x 149.38-149.66 = brace end; u9/gates/gjoint-try.log) -> A9 s7 revert, u8-fb2 forward brace + knee shipped, disclosed
GATE G-V1  BL-stand brace print angle <= 44.0 [shipped u8-fb2 member] 51.82                        FAIL -> FALLBACK fails on the u8-fb2 member; ruled aft brace flat end meets the deposited P1 belly (G-JOINT BR/BL seat residual -0.063, first contact x 149.38-149.66 = brace end; u9/gates/gjoint-try.log) -> A9 s7 revert, u8-fb2 forward brace + knee shipped, disclosed
GATE G-V1  BL-stand brace end X <= 149.70 [shipped u8-fb2 member] 144.4                        FAIL -> FALLBACK passes on the u8-fb2 member; ruled aft brace flat end meets the deposited P1 belly (G-JOINT BR/BL seat residual -0.063, first contact x 149.38-149.66 = brace end; u9/gates/gjoint-try.log) -> A9 s7 revert, u8-fb2 forward brace + knee shipped, disclosed
NEGATIVE CONTROL G-V1 u8-fb2 BR                               BR-stand BTA |beam_pos| <= 4.42 -7.1; BR-stand BTA length <= 6.0 8.923; BR-stand BTA print angle <= 44.0 51.42; BR-stand BTA centroid X > leg axis X 144.260 vs 148.245; BR-stand brace centroid X > leg axis X 146.246 vs 148.046; BR-stand brace print angle <= 44.0 51.82 -> OK (fails as required)
NEGATIVE CONTROL G-V1 brace end X 149.80                      BR-stand brace centroid X > leg axis X 149.000 vs 148.042; BR-stand brace print angle <= 44.0 44.43; BR-stand brace end X <= 149.70 149.8 -> OK (fails as required)
GATE R3-P  N-stand max(skin - underside) <= 0.60        0.475                        PASS
GATE R3-P  N-stand grid spread <= 0.010                 0.0                          PASS
GATE R3-P  WR-stand max(skin - underside) <= 0.60       0.4347                       PASS
GATE R3-P  WR-stand grid spread <= 0.010                0.0                          PASS
GATE R3-P  WL-stand max(skin - underside) <= 0.60       0.4332                       PASS
GATE R3-P  WL-stand grid spread <= 0.010                0.0                          PASS
GATE R3-P  BR-stand max(skin - underside) <= 0.60       0.5565                       PASS
GATE R3-P  BR-stand grid spread <= 0.010                0.0011                       PASS
GATE R3-P  BR-stand sheared top >= 0.03 below skin      0.1369                       PASS
GATE R3-P  BL-stand max(skin - underside) <= 0.60       0.5563                       PASS
GATE R3-P  BL-stand grid spread <= 0.010                0.0011                       PASS
GATE R3-P  BL-stand sheared top >= 0.03 below skin      0.1368                       PASS
NEGATIVE CONTROL R3-P u8-fb2 BR                               max 1.1940 (band) -> OK (fails as required)
NEGATIVE CONTROL R3-P u9 beta 0                               max 1.1940 (seat mesh) -> OK (fails as required)
NEGATIVE CONTROL R3-P u9 flange lowered -0.0635               max 0.6200 (seat mesh) -> OK (fails as required)
NEGATIVE CONTROL R3-P u7 as-seated BR                         max 1.2154 (band) -> OK (fails as required)
GATE G-V3  WR-stand drag brace (u8-fb2, reverted) end gap (as-seated) centre 0.1973 surface 0.0000 inter 0.029324 sweep 0.0000 FAIL -> FALLBACK disclosed 'drag brace unchanged from u8-fb2, 0.197 short of the wing' (end-cap centre; surface gap 0.000)
GATE G-V3  WR-stand stay (u8-fb2, reverted) end gap in [0.03,0.10] centre 0.8137 surface 0.3901 axial 0.4843 vertical 0.4329 FAIL -> FALLBACK not in the band: disclosed 'side stay unchanged from u8-fb2, 0.814 short of the wing' (end-cap centre to the nearest airframe, as-seated; surface gap 0.390)
GATE G-V3  WR-stand stay (u8-fb2) intersection / sweep (info) inter 0.000000 sweep 0.3901  FAIL -> FALLBACK shipped u8-fb2 member, reported only
GATE G-V3  WL-stand drag brace (u8-fb2, reverted) end gap (as-seated) centre 0.1973 surface 0.0000 inter 0.029324 sweep 0.0000 FAIL -> FALLBACK disclosed 'drag brace unchanged from u8-fb2, 0.197 short of the wing' (end-cap centre; surface gap 0.000)
GATE G-V3  WL-stand stay (u8-fb2, reverted) end gap in [0.03,0.10] centre 0.8137 surface 0.3901 axial 0.4843 vertical 0.4329 FAIL -> FALLBACK not in the band: disclosed 'side stay unchanged from u8-fb2, 0.814 short of the wing' (end-cap centre to the nearest airframe, as-seated; surface gap 0.390)
GATE G-V3  WL-stand stay (u8-fb2) intersection / sweep (info) inter 0.000000 sweep 0.3901  FAIL -> FALLBACK shipped u8-fb2 member, reported only
GATE G-V3  N-stand brace (A9 s3 own-axis extension)     N-stand brace gap to N doors >= 0.30 0.162 FAIL -> FALLBACK member reverted to u8-fb2 (likeness-item fallback), disclosed
GATE G-V1  BR-stand drag brace (u8-fb2, reverted) end gap (as-seated) centre 0.2589 surface 0.0000 inter 0.012983 sweep 0.0000 FAIL -> FALLBACK disclosed 'drag brace unchanged from u8-fb2, 0.259 short of the belly' (end-cap centre; surface gap 0.000)
GATE G-V1  BL-stand drag brace (u8-fb2, reverted) end gap (as-seated) centre 0.2588 surface 0.0000 inter 0.012994 sweep 0.0000 FAIL -> FALLBACK disclosed 'drag brace unchanged from u8-fb2, 0.259 short of the belly' (end-cap centre; surface gap 0.000)
NEGATIVE CONTROL G-V3 u8-fb2 WR stay end gap                  gap 0.3901 -> OK (fails as required)
GATE G-V4  N white dY at s 4.2-5.2 >= 1.90              1.96                         PASS
GATE G-V4  N lamp forward of D1.50 >= 0.40              0.75                         PASS
NEGATIVE CONTROL G-V4 u8-fb2 N                                dY 1.5000 lamp 0.0000 -> OK (fails as required)
SUMMARY rows 14 fail 0; controls 8 bad 0; fallbacks 33 (disclosed) -> PASS with fallback
```

### A.2 IDENT final vs fb/C and vs u8-fb2: `logs/ident-u9f2.log`, exit 0 (run ledger), 74 lines
```
IDENT final vs fb/C (gated candidate): 81/81 files byte-identical
IDENT parts/BL-stand-alloy.npz final vs u8-fb2: IDENTICAL
IDENT parts/BL-stand-charcoal.npz final vs u8-fb2: GEOMETRY IDENTICAL (sym-diff 1.09e-14)
IDENT parts/BL-stand-white.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 0.8366 mm3, bbox [146.5, -11.93, 6.38, 149.3, -9.43, 8.99])
IDENT parts/BL-stand.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 0.8363 mm3, bbox [140.32, -14.69, -1.93, 156.4, -6.37, 8.99])
IDENT parts/BL-table-alloy.npz final vs u8-fb2: IDENTICAL
IDENT parts/BL-table-charcoal.npz final vs u8-fb2: IDENTICAL
IDENT parts/BL-table-white.npz final vs u8-fb2: IDENTICAL
IDENT parts/BL-table.npz final vs u8-fb2: IDENTICAL
IDENT parts/BR-stand-alloy.npz final vs u8-fb2: IDENTICAL
IDENT parts/BR-stand-charcoal.npz final vs u8-fb2: GEOMETRY IDENTICAL (sym-diff 1.04e-14)
IDENT parts/BR-stand-white.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 0.8366 mm3, bbox [146.5, 9.43, 6.38, 149.3, 11.93, 8.99])
IDENT parts/BR-stand.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 0.8366 mm3, bbox [140.32, 6.37, -1.93, 156.4, 14.69, 8.99])
IDENT parts/BR-table-alloy.npz final vs u8-fb2: IDENTICAL
IDENT parts/BR-table-charcoal.npz final vs u8-fb2: IDENTICAL
IDENT parts/BR-table-white.npz final vs u8-fb2: IDENTICAL
IDENT parts/BR-table.npz final vs u8-fb2: IDENTICAL
IDENT parts/N-stand-alloy.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 0.0318 mm3, bbox [18.22, -0.52, 4.61, 19.75, 0.52, 4.86])
IDENT parts/N-stand-charcoal.npz final vs u8-fb2: GEOMETRY IDENTICAL (sym-diff -6.25e-17)
IDENT parts/N-stand-white.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 1.9337 mm3, bbox [17.38, -1.0, 4.41, 21.09, 1.0, 15.5])
IDENT parts/N-stand.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 1.9062 mm3, bbox [16.9, -2.73, -0.54, 21.1, 2.81, 15.5])
IDENT parts/N-table-alloy.npz final vs u8-fb2: IDENTICAL
IDENT parts/N-table-charcoal.npz final vs u8-fb2: IDENTICAL
IDENT parts/N-table-white.npz final vs u8-fb2: IDENTICAL
IDENT parts/N-table.npz final vs u8-fb2: IDENTICAL
IDENT parts/WL-stand-alloy.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT parts/WL-stand-charcoal.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT parts/WL-stand-white.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT parts/WL-stand.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT parts/WL-table-alloy.npz final vs u8-fb2: IDENTICAL
IDENT parts/WL-table-charcoal.npz final vs u8-fb2: IDENTICAL
IDENT parts/WL-table-white.npz final vs u8-fb2: IDENTICAL
IDENT parts/WL-table.npz final vs u8-fb2: IDENTICAL
IDENT parts/WR-stand-alloy.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT parts/WR-stand-charcoal.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT parts/WR-stand-white.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT parts/WR-stand.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT parts/WR-table-alloy.npz final vs u8-fb2: IDENTICAL
IDENT parts/WR-table-charcoal.npz final vs u8-fb2: IDENTICAL
IDENT parts/WR-table-white.npz final vs u8-fb2: IDENTICAL
IDENT parts/WR-table.npz final vs u8-fb2: IDENTICAL
IDENT print/BL-stand-alloy.npz final vs u8-fb2: IDENTICAL
IDENT print/BL-stand-charcoal.npz final vs u8-fb2: GEOMETRY IDENTICAL (sym-diff 4.25e-15)
IDENT print/BL-stand-white.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 0.8366 mm3, bbox [-0.54, -1.4, 8.35, 2.35, 1.1, 13.8])
IDENT print/BL-table-alloy.npz final vs u8-fb2: IDENTICAL
IDENT print/BL-table-charcoal.npz final vs u8-fb2: IDENTICAL
IDENT print/BL-table-white.npz final vs u8-fb2: IDENTICAL
IDENT print/BR-stand-alloy.npz final vs u8-fb2: IDENTICAL
IDENT print/BR-stand-charcoal.npz final vs u8-fb2: GEOMETRY IDENTICAL (sym-diff 4.33e-15)
IDENT print/BR-stand-white.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 0.8366 mm3, bbox [-0.54, -1.1, 8.35, 2.35, 1.4, 13.8])
IDENT print/BR-table-alloy.npz final vs u8-fb2: IDENTICAL
IDENT print/BR-table-charcoal.npz final vs u8-fb2: IDENTICAL
IDENT print/BR-table-white.npz final vs u8-fb2: IDENTICAL
IDENT print/N-stand-alloy.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 0.0318 mm3, bbox [-0.22, -0.52, 6.36, 1.31, 0.52, 6.61])
IDENT print/N-stand-charcoal.npz final vs u8-fb2: GEOMETRY IDENTICAL (sym-diff 8.37e-17)
IDENT print/N-stand-white.npz final vs u8-fb2: DIFFERENT (kept u9 V2/V4 change: sym-diff 1.9337 mm3, bbox [-1.07, -1.0, 6.16, 2.65, 1.0, 17.25])
IDENT print/N-table-alloy.npz final vs u8-fb2: IDENTICAL
IDENT print/N-table-charcoal.npz final vs u8-fb2: IDENTICAL
IDENT print/N-table-white.npz final vs u8-fb2: IDENTICAL
IDENT print/WL-stand-alloy.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT print/WL-stand-charcoal.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT print/WL-stand-white.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT print/WL-table-alloy.npz final vs u8-fb2: IDENTICAL
IDENT print/WL-table-charcoal.npz final vs u8-fb2: IDENTICAL
IDENT print/WL-table-white.npz final vs u8-fb2: IDENTICAL
IDENT print/WR-stand-alloy.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT print/WR-stand-charcoal.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT print/WR-stand-white.npz final vs u8-fb2: IDENTICAL (all W members reverted)
IDENT print/WR-table-alloy.npz final vs u8-fb2: IDENTICAL
IDENT print/WR-table-charcoal.npz final vs u8-fb2: IDENTICAL
IDENT print/WR-table-white.npz final vs u8-fb2: IDENTICAL
NEGATIVE CONTROL IDENT 1e-6 vertex nudge on N-stand-white -> OK (detected)
NEGATIVE CONTROL IDENT pre-fallback WR-stand-alloy (u9 Ø0.65 BTA) vs u8-fb2: sym-diff 3.6610 mm3 -> OK (detected)
IDENT PASS: final == fb/C byte-identical; table set and WR/WL-stand identical to u8-fb2; N/B stand differ (V4/V2 kept); marker /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/u9/scratch/units-final.ok.pending (70 meshes)
```

### A.3 G-STAND gear rows and A1-world: `logs/gear-stand-u9f2.log`, exit 0 (MEMGUARD), 14 lines
```
GATE G-STAND gear BL-stand to neck/base static 3.970 (>= 0.50), insertion sweep along [-0.17365, 0.0, 0.98481] min >= 0.60 (cap) (>= 0.15), swept 0.00e+00 mm3 -> PASS
GATE G-STAND gear BR-stand to neck/base static 3.973 (>= 0.50), insertion sweep along [-0.17365, 0.0, 0.98481] min >= 0.60 (cap) (>= 0.15), swept 0.00e+00 mm3 -> PASS
GATE G-STAND gear N-stand to neck/base static >= 10 (cap) (>= 0.50), insertion sweep along [-0.17365, 0.0, 0.98481] min >= 0.60 (cap) (>= 0.15), swept 0.00e+00 mm3 -> PASS
GATE G-STAND gear WL-stand to neck/base static >= 10 (cap) (>= 0.50), insertion sweep along [-0.17365, 0.0, 0.98481] min >= 0.60 (cap) (>= 0.15), swept 0.00e+00 mm3 -> PASS
GATE G-STAND gear WR-stand to neck/base static >= 10 (cap) (>= 0.50), insertion sweep along [-0.17365, 0.0, 0.98481] min >= 0.60 (cap) (>= 0.15), swept 0.00e+00 mm3 -> PASS
CONTROL G-STAND gear (neck grown 0.10 into the nearest BLG unit BL-stand) gap 3.970 -> neck moved 5.391 in 3 re-aimed step(s), last step = remaining gap + 0.10: overlap 0.0115 mm3, gap 0.000 -> NEGATIVE CONTROL OK
CONTROL G-STAND gear sweep (0.03 obstruction in the insertion path on BL-stand) box 0.50 x 0.50 x 0.50, 0.03 inside the swept envelope (x_env 134.570 head frame), static gap 0.395: swept 7.50e-03 mm3, min 0.000 -> NEGATIVE CONTROL OK
GATE G-STAND A1-world (D5, stand mains, from transformed axle centres) BL-stand +5.00 (exp +5.0 +- 0.5); BR-stand +5.00 (exp +5.0 +- 0.5); WL-stand +14.00 (exp +14.0 +- 0.5); WR-stand +14.00 (exp +14.0 +- 0.5) -> PASS
CONTROL G-STAND A1-world (e: D8 matrix) BL-stand +2.00; BR-stand +2.00; WL-stand +11.00; WR-stand +11.00 -> NEGATIVE CONTROL OK
CONTROL G-STAND A1-world (e: D15 matrix) BL-stand -5.00; BR-stand -5.00; WL-stand +4.00; WR-stand +4.00 -> NEGATIVE CONTROL OK
CONTROL G-STAND A1-world (b: common trim 14.5 on both mains) BL-stand +9.50; BR-stand +9.50; WL-stand +9.50; WR-stand +9.50 -> NEGATIVE CONTROL OK
CONTROL G-STAND A1-world (c: trim sign reversed) BL-stand -15.00; BR-stand -15.00; WL-stand -24.00; WR-stand -24.00 -> NEGATIVE CONTROL OK
CONTROL G-STAND A1-world (A1(b) / G-STAND (b): table set on the D5 stand) BL-table -5.00; BR-table -5.00; WL-table -4.94; WR-table -4.94 -> NEGATIVE CONTROL OK
GATE G-STAND gear rows PASS
```

### A.4 A1 attitude and A2 daylight, as-seated: `logs/a1a2-u9f2-seated.log`, exit 0 (MEMGUARD), 105 lines
```
GATE D5 cross-check (R/stand/d5.json vs own D5) PASS: max|d| 0.00e+00 (<= 1e-6)
GATE A1 pitch PASS: 5.000 (5.00 +- 0.05)
GATE A1 N pivot z (NLG axle z) PASS: 0.677 (0.69 +- 0.10)
GATE A1 N rake (shoulder centre -> pivot) PASS: -8.507 (-8.50 +- 0.50)
GATE A1 N extension (piston stroke x cos rake) PASS: 1.852 (1.85 +- 0.10)
GATE A1 WR world front-low PASS: 14.000 (14.00 +- 0.50)
GATE A1 WR body trim PASS: 19.000 (19.00 +- 0.30)
GATE A1 WR pivot z PASS: 1.156 (1.15 +- 0.10)
GATE A1 WR rake (shoulder centre -> pivot) PASS: 0.785 (1.00 +- 0.50)
GATE A1 WR extension (piston stroke x cos rake) PASS: 1.681 (1.65 +- 0.10)
GATE A1 WL world front-low PASS: 14.000 (14.00 +- 0.50)
GATE A1 WL body trim PASS: 19.000 (19.00 +- 0.30)
GATE A1 WL pivot z PASS: 1.156 (1.15 +- 0.10)
GATE A1 WL rake (shoulder centre -> pivot) PASS: 0.785 (1.00 +- 0.50)
GATE A1 WL extension (piston stroke x cos rake) PASS: 1.681 (1.65 +- 0.10)
GATE A1 BR world front-low PASS: 5.000 (5.00 +- 0.50)
GATE A1 BR body trim PASS: 10.000 (10.00 +- 0.30)
GATE A1 BR pivot z PASS: 0.536 (0.60 +- 0.10)
GATE A1 BR rake (shoulder centre -> pivot) PASS: 2.689 (2.70 +- 0.50)
GATE A1 BR extension (piston stroke x cos rake) PASS: 2.206 (2.20 +- 0.10)
GATE A1 BL world front-low PASS: 5.000 (5.00 +- 0.50)
GATE A1 BL body trim PASS: 10.000 (10.00 +- 0.30)
GATE A1 BL pivot z PASS: 0.536 (0.60 +- 0.10)
GATE A1 BL rake (shoulder centre -> pivot) PASS: 2.689 (2.70 +- 0.50)
GATE A1 BL extension (piston stroke x cos rake) PASS: 2.206 (2.20 +- 0.10)
GATE A1 stagger WR-BR pivot z PASS: 0.620 (0.55 +- 0.10)
GATE A1 stagger WL-BL pivot z PASS: 0.620 (0.55 +- 0.10)
GATE A1 ATTITUDE PASS: 26 rows, 0 fail, 0 n/a; world WLG 14.00/14.00 BLG 5.00/5.00
NEGATIVE CONTROL OK A1(a N6 k16 stand scene (fb4 tilted bogies, static nose) at D15): 16/26 rows fail: pitch 15.00; N pivot z (NLG axle z) 2.40; WR world front-low 3.00; WR body trim 18.00; WR pivot z 2.34; WL world front-low 3.00; WL body trim 18.00; WL pivot z 2.34; BR world front-low -1.50; BR body trim 13.50; BR pivot z 2.41; BL world front-low -1.50; BL body trim 13.50; BL pivot z 2.41; stagger WR-BR pivot z -0.07; stagger WL-BL pivot z -0.07
NEGATIVE CONTROL OK A1(b both mains at a common trim 14.5): 8/26 rows fail: WR world front-low 9.50; WR body trim 14.50; WL world front-low 9.50; WL body trim 14.50; BR world front-low 9.50; BR body trim 14.50; BL world front-low 9.50; BL body trim 14.50
NEGATIVE CONTROL OK A1(c trim sign reversed): 8/26 rows fail: WR world front-low -24.00; WR body trim -19.00; WL world front-low -24.00; WL body trim -19.00; BR world front-low -15.00; BR body trim -10.00; BL world front-low -15.00; BL body trim -10.00
NEGATIVE CONTROL OK A1(d static NLG (N-table) in the stand set): 3/26 rows fail: N pivot z (NLG axle z) 2.41; N rake (shoulder centre -> pivot) -1.80; N extension (piston stroke x cos rake) 0.00
NEGATIVE CONTROL OK A1(e1 stand set at the D15 matrix): 5/26 rows fail: pitch 15.00; WR world front-low 4.00; WL world front-low 4.00; BR world front-low -5.00; BL world front-low -5.00
NEGATIVE CONTROL OK A1(e2 stand set at the D8 matrix): 5/26 rows fail: pitch 8.00; WR world front-low 11.00; WL world front-low 11.00; BR world front-low 2.00; BL world front-low 2.00
NEGATIVE CONTROL OK A1(f table set posed on the stand (D5)): 25/26 rows fail: N pivot z (NLG axle z) 2.41; N rake (shoulder centre -> pivot) -1.80; N extension (piston stroke x cos rake) 0.00; WR world front-low -4.94; WR body trim 0.06; WR pivot z 2.84; WR rake (shoulder centre -> pivot) -0.00; WR extension (piston stroke x cos rake) 0.00; WL world front-low -4.94; WL body trim 0.06; WL pivot z 2.84; WL rake (shoulder centre -> pivot) -0.00; WL extension (piston stroke x c
GATE A2 stand N tyres to nose-bay doors PASS: 4.796 (>= 1.00)
GATE A2 stand WR tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 stand WR tyres to own leg door PASS: 2.589 (>= 1.00)
GATE A2 stand WL tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 stand WL tyres to own leg door PASS: 2.589 (>= 1.00)
GATE A2 stand BR tyre 0 top to skin above (Z) PASS: 5.198 (>= 2.00)
GATE A2 stand BR tyre 1 top to skin above (Z) PASS: 7.474 (>= 2.00)
GATE A2 stand BR tyre 2 top to skin above (Z) PASS: 4.046 (>= 2.00)
GATE A2 stand BR tyre 3 top to skin above (Z) PASS: 6.288 (>= 2.00)
GATE A2 stand BR tyre 4 top to skin above (Z) PASS: 3.063 (>= 2.00)
GATE A2 stand BR tyre 5 top to skin above (Z) PASS: 5.235 (>= 2.00)
GATE A2 stand BR tyres 3D min gap to airframe (no interference; report) PASS: 3.000 (>= 0.00)
GATE A2 stand BL tyre 0 top to skin above (Z) PASS: 7.474 (>= 2.00)
GATE A2 stand BL tyre 1 top to skin above (Z) PASS: 5.198 (>= 2.00)
GATE A2 stand BL tyre 2 top to skin above (Z) PASS: 6.288 (>= 2.00)
GATE A2 stand BL tyre 3 top to skin above (Z) PASS: 4.046 (>= 2.00)
GATE A2 stand BL tyre 4 top to skin above (Z) PASS: 5.235 (>= 2.00)
GATE A2 stand BL tyre 5 top to skin above (Z) PASS: 3.063 (>= 2.00)
GATE A2 stand BL tyres 3D min gap to airframe (no interference; report) PASS: 3.000 (>= 0.00)
GATE A2 stand unit N to unit WR PASS: 2.000 (>= 0.50)
GATE A2 stand unit N to unit WL PASS: 2.000 (>= 0.50)
GATE A2 stand unit N to unit BR PASS: 2.000 (>= 0.50)
GATE A2 stand unit N to unit BL PASS: 2.000 (>= 0.50)
GATE A2 stand unit WR to unit WL PASS: 2.000 (>= 0.50)
GATE A2 stand unit WR to unit BR PASS: 2.000 (>= 0.50)
GATE A2 stand unit WR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 stand unit WL to unit BR PASS: 2.000 (>= 0.50)
GATE A2 stand unit WL to unit BL PASS: 2.000 (>= 0.50)
GATE A2 stand unit BR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table N tyres to nose-bay doors PASS: 3.061 (>= 1.00)
GATE A2 table WR tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 table WR tyres to own leg door PASS: 2.077 (>= 1.00)
GATE A2 table WL tyres to wing/flap/fairing (none within 3.0: >= 3.0) PASS: 3.000 (>= 1.00)
GATE A2 table WL tyres to own leg door PASS: 2.077 (>= 1.00)
GATE A2 table BR tyre 0 top to skin above (Z) PASS: 1.746 (>= 1.50)
GATE A2 table BR tyre 1 top to skin above (Z) PASS: 4.042 (>= 1.50)
GATE A2 table BR tyre 2 top to skin above (Z) PASS: 1.756 (>= 1.50)
GATE A2 table BR tyre 3 top to skin above (Z) PASS: 4.007 (>= 1.50)
GATE A2 table BR tyre 4 top to skin above (Z) PASS: 1.936 (>= 1.50)
GATE A2 table BR tyre 5 top to skin above (Z) PASS: 4.113 (>= 1.50)
GATE A2 table BR tyres 3D min gap to airframe (no interference; report) PASS: 1.707 (>= 0.00)
GATE A2 table BL tyre 0 top to skin above (Z) PASS: 4.042 (>= 1.50)
GATE A2 table BL tyre 1 top to skin above (Z) PASS: 1.746 (>= 1.50)
GATE A2 table BL tyre 2 top to skin above (Z) PASS: 4.007 (>= 1.50)
GATE A2 table BL tyre 3 top to skin above (Z) PASS: 1.756 (>= 1.50)
GATE A2 table BL tyre 4 top to skin above (Z) PASS: 4.113 (>= 1.50)
GATE A2 table BL tyre 5 top to skin above (Z) PASS: 1.936 (>= 1.50)
GATE A2 table BL tyres 3D min gap to airframe (no interference; report) PASS: 1.707 (>= 0.00)
GATE A2 table unit N to unit WR PASS: 2.000 (>= 0.50)
GATE A2 table unit N to unit WL PASS: 2.000 (>= 0.50)
GATE A2 table unit N to unit BR PASS: 2.000 (>= 0.50)
GATE A2 table unit N to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table unit WR to unit WL PASS: 2.000 (>= 0.50)
GATE A2 table unit WR to unit BR PASS: 2.000 (>= 0.50)
GATE A2 table unit WR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table unit WL to unit BR PASS: 2.000 (>= 0.50)
GATE A2 table unit WL to unit BL PASS: 2.000 (>= 0.50)
GATE A2 table unit BR to unit BL PASS: 2.000 (>= 0.50)
GATE A2 DAYLIGHT PASS: 58 rows, 0 fail; minima stand BLG 3D (report) 3.000, stand BLG skin 3.063, stand NLG doors 4.796, stand WLG air 3.000, stand WLG door 2.589, stand unit-unit 2.000, table BLG 3D (report) 1.707, table BLG skin 1.746, table NLG doors 3.061, table WLG air 3.000, table WLG door 2.077, table unit-unit 2.000
NEGATIVE CONTROL OK A2(a N6 0.20-extension BLG (fb4 tilted bogies) in the stand set): 2/21 rows fail: stand BR tyre 2 top to skin above (Z) 0.717; stand BL tyre 2 top to skin above (Z) 0.717
NEGATIVE CONTROL OK A2(b-cal stand: BLG aft axle raised margin+0.050, must fail reading limit-0.050): stand; raise BR 1.113 (margin 1.063 + 0.050, row 'stand BR tyre 4 top to skin above (Z)', limit 2.00), BL 1.113 (margin 1.063 + 0.050, row 'stand BL tyre 5 top to skin above (Z)', limit 2.00); reading BR 1.950, BL 1.950 (want 1.950 +- 0.005 at 0.001: ok); locality ok: failing ['stand BL tyre 5 top to skin above (Z)', 'stand BR tyre 4 top to skin above (Z)'] (expected ['stand BL tyre 5 top to skin above (Z)', 'stand BR tyre 4 top to skin above (Z)']); changed > 0.005: stand BL tyre 4 top to skin above (Z) -1.113; stand BL tyre 5 top to skin above (Z) -1.113; stand BL tyres 3D min gap to airframe (no interference; report) -1.090; stand BR tyre 4 top to skin above (Z) -1.113; stand BR tyre 5 top to skin above (Z) -1.113; stand BR tyres 3D min gap to airframe (no interference; report) -1.090; outside the moved body: none (<= 0.005)
GATE A2 resolution (b) stand: BLG aft axle raised margin-0.050 passes reading limit+0.050 PASS: stand; raise BR 1.013 (margin 1.063 - 0.050, row 'stand BR tyre 4 top to skin above (Z)', limit 2.00), BL 1.013 (margin 1.063 - 0.050, row 'stand BL tyre 5 top to skin above (Z)', limit 2.00); reading BR 2.050, BL 2.050 (want 2.050 +- 0.005 at 0.001: ok); locality ok: failing [] (expected []); changed > 0.005: stand BL tyre 4 top to skin above (Z) -1.013; stand BL tyre 5 top to skin above (Z) -1.013; stand BL tyres 3D min gap to airframe (no interference; report) -0.992; stand BR tyre 4 top to skin above (Z) -1.013; stand BR tyre 5 top to skin above (Z) -1.013; stand BR tyres 3D min gap to airframe (no interference; report) -0.992; outside the moved body: none (<= 0.005)
NEGATIVE CONTROL OK A2(c-cal stand: WLG door lowered to the first failing 0.05 step, must read in [0.950, 1.000)): WR lowered 2.30 (row 'stand WR tyres to own leg door', as-built 2.589, margin 1.589), WL lowered 2.30 (row 'stand WL tyres to own leg door', as-built 2.589, margin 1.589); reading WR 0.993, WL 0.993 (ok); locality ok: failing ['stand WL tyres to own leg door', 'stand WR tyres to own leg door'] (expected ['stand WL tyres to own leg door', 'stand WR tyres to own leg door']); changed > 0.005: stand WL tyres to own leg door -1.596; stand WR tyres to own leg door -1.596; outside the moved body: none (<= 0.005)
GATE A2 resolution (c) stand: previous step passes reading in [1.000, 1.050] PASS: WR lowered 2.25, WL lowered 2.25; reading WR 1.019, WL 1.019; locality ok: failing [] (expected []); changed > 0.005: stand WL tyres to own leg door -1.570; stand WR tyres to own leg door -1.570; outside the moved body: none (<= 0.005)
NEGATIVE CONTROL OK A2(b-cal table: BLG aft axle raised margin+0.050, must fail reading limit-0.050): table; raise BR 0.486 (margin 0.436 + 0.050, row 'table BR tyre 4 top to skin above (Z)', limit 1.50), BL 0.486 (margin 0.436 + 0.050, row 'table BL tyre 5 top to skin above (Z)', limit 1.50); reading BR 1.450, BL 1.450 (want 1.450 +- 0.005 at 0.001: ok); locality ok: failing ['table BL tyre 5 top to skin above (Z)', 'table BR tyre 4 top to skin above (Z)'] (expected ['table BL tyre 5 top to skin above (Z)', 'table BR tyre 4 top to skin above (Z)']); changed > 0.005: table BL tyre 4 top to skin above (Z) -0.486; table BL tyre 5 top to skin above (Z) -0.486; table BL tyres 3D min gap to airframe (no interference; report) -0.287; table BR tyre 4 top to skin above (Z) -0.486; table BR tyre 5 top to skin above (Z) -0.486; table BR tyres 3D min gap to airframe (no interference; report) -0.287; outside the moved body: none (<= 0.005)
GATE A2 resolution (b) table: BLG aft axle raised margin-0.050 passes reading limit+0.050 PASS: table; raise BR 0.386 (margin 0.436 - 0.050, row 'table BR tyre 4 top to skin above (Z)', limit 1.50), BL 0.386 (margin 0.436 - 0.050, row 'table BL tyre 5 top to skin above (Z)', limit 1.50); reading BR 1.550, BL 1.550 (want 1.550 +- 0.005 at 0.001: ok); locality ok: failing [] (expected []); changed > 0.005: table BL tyre 4 top to skin above (Z) -0.386; table BL tyre 5 top to skin above (Z) -0.386; table BL tyres 3D min gap to airframe (no interference; report) -0.189; table BR tyre 4 top to skin above (Z) -0.386; table BR tyre 5 top to skin above (Z) -0.386; table BR tyres 3D min gap to airframe (no interference; report) -0.189; outside the moved body: none (<= 0.005)
NEGATIVE CONTROL OK A2(c-cal table: WLG door lowered to the first failing 0.05 step, must read in [0.950, 1.000)): WR lowered 1.60 (row 'table WR tyres to own leg door', as-built 2.077, margin 1.077), WL lowered 1.60 (row 'table WL tyres to own leg door', as-built 2.077, margin 1.077); reading WR 0.993, WL 0.993 (ok); locality ok: failing ['table WL tyres to own leg door', 'table WR tyres to own leg door'] (expected ['table WL tyres to own leg door', 'table WR tyres to own leg door']); changed > 0.005: table WL tyres to own leg door -1.084; table WR tyres to own leg door -1.084; outside the moved body: none (<= 0.005)
GATE A2 resolution (c) table: previous step passes reading in [1.000, 1.050] PASS: WR lowered 1.55, WL lowered 1.55; reading WR 1.020, WL 1.020; locality ok: failing [] (expected []); changed > 0.005: table WL tyres to own leg door -1.057; table WR tyres to own leg door -1.057; outside the moved body: none (<= 0.005)
NEGATIVE CONTROL OK A2(c-gross both sets: door moved toward the nearest tyre by (gap-1.00)+0.30, must fail reading 0.70 +- 0.02): reading 'stand WR tyres to own leg door' 0.700, 'stand WL tyres to own leg door' 0.700, 'table WR tyres to own leg door' 0.700, 'table WL tyres to own leg door' 0.700 (ok); locality ok: failing ['stand WL tyres to own leg door', 'stand WR tyres to own leg door', 'table WL tyres to own leg door', 'table WR tyres to own leg door'] (expected ['stand WL tyres to own leg door', 'stand WR tyres to own leg door', 'table WL tyres to own leg door', 'table WR tyres to own leg door']); changed > 0.005: stand WL tyres to own leg door -1.889; stand WR tyres to own leg door -1.889; table WL tyres to own leg door -1.377; table WR tyres to own leg door -1.377; outside the moved body: none (<= 0.005)
RESULT A1/A2: PASS (gate fails 0, controls passed 0)
```

### A.5 P4 deposit G-WIDTH (C04): `gates/gwidth.log`, exit 0 (MEMGUARD), 11 lines
```
GATE G-WIDTH p4 PASS (0 fails)
  control (a delete a torque link) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.000 at t 0.09 layer 32 xyz [101.04, 110.0, 3.91], missing 40/44, connected False] -> NEGATIVE CONTROL OK
  control (b 0.40 spur over >= 2 layers (BTA)) on BR-stand: new fails 1 [BR-stand BTA: min 0.399 at t 0.46 layer 47 xyz [96.11, 110.0, 5.61], missing 0/179, connected True] -> NEGATIVE CONTROL OK
  control (c 0.06 root cut (lower link)) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.460 at t 0.16 layer 34 xyz [101.12, 110.0, 4.04], missing 0/44, connected False] -> NEGATIVE CONTROL OK
  control (d wrong-layer-only brace landing) on BR-stand: new fails 2 [BR-stand drag brace upper: min 0.000 at t 0.40 layer 84 xyz [98.32, 110.0, 10.06], missing 3/43, connected False; BR-stand: 2 bodies; BR-stand isolated start layer 85 z 10.28 area 0.5492 on_support False print xy [-1.84, -0.0]] -> NEGATIVE CONTROL OK
  control (e support inside the tenon) on BR-stand: new fails 1 [BR-stand support inside tenon: 0.0706 mm2 from layer (81, 9.8)] -> NEGATIVE CONTROL OK
  control (f first layer clipped 0.15) on BR-stand: new fails 6 [BR-stand first-layer tread BR-stand ax0 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax0 w- landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w- landing 0.000 < 0.45; ] -> NEGATIVE CONTROL OK
  control (h1 pads as support on n-2 only (C04 fixture)) on BR-stand layer 69 at (104.84, 110.0): injected spans 1, injected bad 1 [{'span': 1.4, 'lands': [0.0, 0.0]}] -> NEGATIVE CONTROL OK
  control (h2 pads as object stock on n-2 only) on BR-stand layer 69 at (104.84, 110.0): injected spans 1, injected bad 1 [{'span': 1.4, 'lands': [0.0, 0.0]}] -> NEGATIVE CONTROL OK
  control (i1 travelled-return strand (run B restarts at run A's end after a travel)) on BR-stand layer 69 at (104.84, 110.0): injected spans 1, injected bad 1 [{'span': 0.5, 'lands': [0.01, 0.08]}] -> NEGATIVE CONTROL OK
  control (j M-f real clip: BR-stand ax0 w+ L1 island 3.752 mm2 [92.17, 112.07, 94.22, 114.05], its capsules removed: 14 beads) on BR-stand: tread 1.482 -> 0.000; new tread fails ['BR-stand ax0 w+']; other treads changed none -> NEGATIVE CONTROL OK (exactly one tread fails)
```

### A.6 P4 deposit G-COLOUR (shaft-normal): `gates/gcolour.log`, exit 0 (MEMGUARD), 10 lines
```
GATE G-COLOUR p4 PASS (0 fails)
  control (a one hub suppressed): BR-stand ax0 w+ f+: cov 58.8% centre 9.000 tread 100.0% ring alloy 0.0% -> NEGATIVE CONTROL OK
  control (b one hub on tool 2 (charcoal)): BR-stand ax0 w+ f+: cov 0.0% centre 9.000 tread 100.0% ring alloy 0.0% -> NEGATIVE CONTROL OK
  control (c a hub 0.30 off axis): BR-stand ax0 w+ f+: cov 86.0% centre 0.300 tread 100.0% ring alloy 0.0% -> NEGATIVE CONTROL OK
  control (d a tread band in alloy): BR-stand ax0 w+ f+: cov 99.7% centre 0.016 tread 0.0% ring alloy 31.6% -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on N-stand: 6 failing binding stations t 0.915..0.954; N-stand piston probe t 0.91538 (0.220 from gland, z 5.981): alloy 330/360 sampled = 91.7% < 95% (white 30 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on WR-stand: 7 failing binding stations t 0.910..0.951; WR-stand piston probe t 0.90972 (0.259 from gland, z 6.463): alloy 335/360 sampled = 93.1% < 95% (white 25 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on WL-stand: 7 failing binding stations t 0.910..0.951; WL-stand piston probe t 0.90972 (0.259 from gland, z 6.463): alloy 335/360 sampled = 93.1% < 95% (white 25 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on BR-stand: 11 failing binding stations t 0.911..0.967; BR-stand piston probe t 0.91111 (0.320 from gland, z 7.293): alloy 335/360 sampled = 93.1% < 95% (white 25 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on BL-stand: 11 failing binding stations t 0.911..0.967; BL-stand piston probe t 0.91111 (0.320 from gland, z 7.293): alloy 335/360 sampled = 93.1% < 95% (white 25 mixed 0 other 0) -> NEGATIVE CONTROL OK
```

### A.7 P4 deposit G-JOINT and yaw: `gates/gjoint.log`, exit 0 (MEMGUARD), 91 lines
```
CONTROL G-JOINT N-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1L+) literal 0.10 bead on the wall end (positive non-bearing case: deep recess, stays 0.454..0.454 above the support line) rows [0.9]: yaw 0.05 rock 0.00 worst 0.05 deg (<=1.5) -> POSITIVE NON-BEARING CASE (not counted; see yb*)
CONTROL G-JOINT N-stand (y1L-) literal 0.10 bead on the wall end (positive non-bearing case: deep recess, stays 0.454..0.454 above the support line) rows [-0.9]: yaw 0.05 rock 0.00 worst 0.05 deg (<=1.5) -> POSITIVE NON-BEARING CASE (not counted; see yb*)
CONTROL G-JOINT N-stand (yb0) real 0.10 bead on measured bearing contact y -0.643 rows [-0.771, -0.643, -0.514]: yaw 4.87 rock 0.00 worst 4.87 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (yb1) real 0.10 bead on measured bearing contact y +0.643 rows [0.514, 0.643, 0.771]: yaw 4.96 rock 0.00 worst 4.96 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 3.75 rock 0.00 worst 3.75 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 3.66 rock 0.00 worst 3.66 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 8.89 rock 17.68 worst 8.89 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, 0.0, 0.129, 0.257]: yaw 0.05 rock 0.00 worst 0.05 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT N-stand (a) key swollen 0.123/side: clearance X -0.021 Y -0.015 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': 0.003, 'X-': 0.045, 'Y+': 0.107, 'Y-': -0.02}, clearance X 0.024 Y 0.044 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.024 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (b) 180 deg at nominal pose: sides {'X+': 0.024, 'X-': 0.015, 'Y+': 0.107, 'Y-': 0.105}, clearance X 0.019 Y 0.106 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.019 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.065 (dev -0.040) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (19.40, -1.00): seat dz -0.135 (dev -0.110) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.480, blocked ['shoulder', 'tip']), Y offset 0.297, min side gap -0.190 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted low by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz -0.075 (dev -0.050, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted high by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz +0.025 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT N-stand  clearance X 0.102 Y 0.103 per side (0.06-0.12; sides X+ 0.002 X- 0.201 Y+ 0.103 Y- 0.104) | insertion free | seat dz -0.025 vs datum CAD placement -0.025 (residual +0.000, +-0.03; INFO land - CAD shoulder -0.100; shoulder stop -0.02 tip stop 0.1 pad stop None, start counts (0, 0, 0)) | tip 0.120 (>=0.10) | engagement 3.40 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.05, rock range 0.00, worst 0.05 deg (<=1.5; support contacts (y, g) [[-0.6429, 0.0027], [0.6429, 0.0017]], edge angles [-0.0453]; INFO old A3 outer hull + asin(proud/1.10) 0.05, centre proud +0.000; INFO worst single level 0.24 at z 17.50, old L/R yaw 0.12, wall range 0.007) free 5.30 (report, cap 6) | station aft +0.002 Y 0.000 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WR-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1L+) literal 0.10 bead on the wall end rows [0.915]: yaw 2.54 rock 0.00 worst 2.54 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1L-) literal 0.10 bead on the wall end rows [-0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (yb0) real 0.10 bead on measured bearing contact y -0.915 rows [-0.915, -0.784]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (yb1) real 0.10 bead on measured bearing contact y +0.784 rows [0.654, 0.784, 0.915]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.915]: yaw 3.13 rock 0.00 worst 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 7.27 rock 13.50 worst 7.27 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 rock 0.00 worst 0.00 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT WR-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, 26.22): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (e) Y shift 0.30: seat dz -0.035 (dev -0.035, blocked ['tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WR-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.111 Y- 0.066) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.41, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.915, -0.01], [0.7843, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.01 at z 14.90, old L/R yaw 0.25, wall range 0.103) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WL-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1L+) literal 0.10 bead on the wall end rows [0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1L-) literal 0.10 bead on the wall end rows [-0.915]: yaw 2.54 rock 0.00 worst 2.54 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (yb0) real 0.10 bead on measured bearing contact y -0.784 rows [-0.915, -0.784, -0.654]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (yb1) real 0.10 bead on measured bearing contact y +0.915 rows [0.784, 0.915]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.915]: yaw 3.13 rock 0.00 worst 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 7.27 rock 13.50 worst 7.27 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 rock 0.00 worst 0.00 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT WL-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.106, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.105, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, -26.19): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (e) Y shift 0.30: seat dz +0.305 (dev +0.305, blocked ['shoulder', 'tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WL-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.066 Y- 0.111) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.4, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.7843, -0.01], [0.915, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.00 at z 16.80, old L/R yaw 0.24, wall range 0.102) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BR-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1L+) literal 0.10 bead on the wall end rows [0.9]: yaw 3.13 rock 0.00 worst 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1L-) literal 0.10 bead on the wall end rows [-0.9]: yaw 3.23 rock 0.00 worst 3.23 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (yb0) real 0.10 bead on measured bearing contact y -0.900 rows [-0.9, -0.771]: yaw 3.47 rock 0.00 worst 3.47 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (yb1) real 0.10 bead on measured bearing contact y +0.386 rows [0.257, 0.386, 0.514]: yaw 4.86 rock 0.00 worst 4.86 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 3.17 rock 0.00 worst 3.17 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 3.23 rock 0.00 worst 3.23 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y2) bearing-line comparator 0.10 at the centre rows [-0.0]: yaw 6.42 rock 12.75 worst 6.42 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.01 rock 0.00 worst 0.01 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT BR-stand (a) key swollen 0.115/side: clearance X -0.020 Y -0.045 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.41, 'X-': -0.27, 'Y+': 0.061, 'Y-': -0.17}, clearance X -0.340 Y -0.054 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.340 (blocked)
CONTROL G-JOINT BR-stand (b) 180 deg at nominal pose: sides {'X+': -0.33, 'X-': -0.21, 'Y+': 0.063, 'Y-': -0.17}, clearance X -0.270 Y -0.053 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.270 (blocked)
CONTROL G-JOINT BR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.115 (dev -0.063) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (146.96, 9.71): seat dz -0.185 (dev -0.133) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (e) Y shift 0.30: seat dz -0.035 (dev +0.017, blocked ['tip']), Y offset 0.302, min side gap -0.230 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted low by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.148 (dev -0.096, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted high by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.002 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BR-stand clearance X 0.095 Y 0.077 per side (0.06-0.12; sides X+ -0.004 X- 0.195 Y+ 0.062 Y- 0.092) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.624; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.01, rock range 0.00, worst 0.01 deg (<=1.5; support contacts (y, g) [[-0.9, -0.0044], [0.3857, -0.0041]], edge angles [0.0104]; INFO old A3 outer hull + asin(proud/1.10) 0.01, centre proud +0.000; INFO worst single level 0.34 at z 8.66, old L/R yaw 11.07, wall range 0.101) free 4.00 (report, cap 6) | station aft -0.004 Y 0.015 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BL-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1L+) literal 0.10 bead on the wall end rows [0.9]: yaw 3.40 rock 0.00 worst 3.40 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1L-) literal 0.10 bead on the wall end rows [-0.9]: yaw 2.96 rock 0.00 worst 2.96 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (yb0) real 0.10 bead on measured bearing contact y -0.257 rows [-0.386, -0.257, -0.129]: yaw 5.55 rock 0.00 worst 5.55 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (yb1) real 0.10 bead on measured bearing contact y +0.900 rows [0.771, 0.9]: yaw 3.66 rock 0.00 worst 3.66 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 3.40 rock 0.00 worst 3.40 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 3.18 rock 0.00 worst 3.18 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y2) bearing-line comparator 0.10 at the centre rows [-0.0]: yaw 6.78 rock 13.12 worst 6.78 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.31 rock 0.00 worst 0.31 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT BL-stand (a) key swollen 0.109/side: clearance X -0.015 Y -0.030 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.42, 'X-': -0.3, 'Y+': -0.18, 'Y-': 0.064}, clearance X -0.360 Y -0.058 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.360 (blocked)
CONTROL G-JOINT BL-stand (b) 180 deg at nominal pose: sides {'X+': -0.49, 'X-': -0.22, 'Y+': -0.18, 'Y-': 0.066}, clearance X -0.355 Y -0.057 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.355 (blocked)
CONTROL G-JOINT BL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.115 (dev -0.063) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (146.96, -9.68): seat dz -0.185 (dev -0.133) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.507, blocked ['shoulder', 'tip']), Y offset 0.300, min side gap -0.290 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted low by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.148 (dev -0.096, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted high by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.002 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BL-stand clearance X 0.089 Y 0.080 per side (0.06-0.12; sides X+ -0.010 X- 0.188 Y+ 0.096 Y- 0.064) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.624; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.2571, -0.01], [0.9, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.32 at z 10.16, old L/R yaw 11.42, wall range 0.101) free 4.16 (report, cap 6) | station aft -0.010 Y 0.016 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
G-JOINT ALL PASS; controls ALL NEGATIVE CONTROL OK
```

### A.8 G-JOINT-A6 control pass: `gates/gjctrl.log`, exit 0 (run ledger), 12 lines
```
GATE G-JOINT-A6 N-stand seat dz -0.025 vs design seat -0.025 residual +0.000 (+-0.03) -> PASS
GATE G-JOINT-A6 WR-stand seat dz -0.005 vs design seat +0.000 residual -0.005 (+-0.03) -> PASS
GATE G-JOINT-A6 WL-stand seat dz -0.005 vs design seat +0.000 residual -0.005 (+-0.03) -> PASS
GATE G-JOINT-A6 BR-stand seat dz -0.075 vs design seat -0.052 residual -0.023 (+-0.03) -> PASS
GATE G-JOINT-A6 BL-stand seat dz -0.075 vs design seat -0.052 residual -0.023 (+-0.03) -> PASS
CONTROL G-JOINT-A6 in-script controls (corrected f, d, a, b, c, e, y): 85 lines, 0 PASSED (BAD) -> NEGATIVE CONTROL OK
CONTROL G-JOINT-A6 N-stand (ii) snap-off 0.06 (own CAD datum -0.085, as u7): seat dz -0.145 residual -0.060 -> gate FAIL -> NEGATIVE CONTROL OK | INFO same deposit vs the u8 design seat -0.025: residual -0.120 -> FAIL; deposit moved -0.120 vs u8 (CAD moved -0.060)
CONTROL G-JOINT-A6 BR-stand (ii) snap-off 0.06 (own CAD datum -0.113, as u7): seat dz -0.135 residual -0.022 -> gate FAIL -> NEGATIVE CONTROL OK | INFO same deposit vs the u8 design seat -0.052: residual -0.083 -> FAIL; deposit moved -0.060 vs u8 (CAD moved -0.061)
CONTROL G-JOINT-A6 BL-stand (ii) snap-off 0.06 (own CAD datum -0.113, as u7): seat dz -0.135 residual -0.022 -> gate FAIL -> NEGATIVE CONTROL OK | INFO same deposit vs the u8 design seat -0.052: residual -0.083 -> FAIL; deposit moved -0.060 vs u8 (CAD moved -0.061)
CONTROL G-JOINT-A6 B-d1 BR-stand u7 delta print -0.0386 (P4 p4-r7): real, insertion-free wrong deposit: deposited residual -0.044 (seat dz -0.005 vs datum +0.039) vs band +-0.03 -> NEGATIVE CONTROL OK; log gjoint-u7.log sha256 82f2725ff2db77a04ed1f86dbb78c8d13bdc074febbf463dd72c30f3044139ed
CONTROL G-JOINT-A6 B-d1 BL-stand u7 delta print -0.0386 (P4 p4-r7): real, insertion-free wrong deposit: deposited residual -0.044 (seat dz -0.005 vs datum +0.039) vs band +-0.03 -> NEGATIVE CONTROL OK; log gjoint-u7.log sha256 82f2725ff2db77a04ed1f86dbb78c8d13bdc074febbf463dd72c30f3044139ed
CONTROL G-JOINT-A6 B-d2 BR-stand diagB delta print +0.0364 (coupon c-u7-diagB0.075): real deposit, shoulder BLOCKED and tip 0 - the residual is NOT a free seated configuration; BR only: deposited residual +0.212 (seat dz +0.175 vs datum -0.037) vs band +-0.03 -> NEGATIVE CONTROL OK; log gjoint-u7-diagB0.075.log sha256 3ce392c4221d93e43006684a5aa15098f07dace1835ea761e57f008e2721da31
```

### A.9 off06 twin (control input, must FAIL): `gates/gjoint-off06.log`, exit 1 (MEMGUARD), 90 lines
```
CONTROL G-JOINT N-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1L+) literal 0.10 bead on the wall end (positive non-bearing case: deep recess, stays 0.452..0.452 above the support line) rows [0.9]: yaw 0.03 rock 0.00 worst 0.03 deg (<=1.5) -> POSITIVE NON-BEARING CASE (not counted; see yb*)
CONTROL G-JOINT N-stand (y1L-) literal 0.10 bead on the wall end (positive non-bearing case: deep recess, stays 0.422..0.422 above the support line) rows [-0.9]: yaw 0.03 rock 0.00 worst 0.03 deg (<=1.5) -> POSITIVE NON-BEARING CASE (not counted; see yb*)
CONTROL G-JOINT N-stand (yb0) real 0.10 bead on measured bearing contact y -0.643 rows [-0.771, -0.643, -0.514]: yaw 4.88 rock 0.00 worst 4.88 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (yb1) real 0.10 bead on measured bearing contact y +0.643 rows [0.514, 0.643, 0.771]: yaw 4.95 rock 0.00 worst 4.95 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 3.74 rock 0.00 worst 3.74 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 3.68 rock 0.00 worst 3.68 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 8.87 rock 17.68 worst 8.87 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, 0.0, 0.129, 0.257]: yaw 0.03 rock 0.00 worst 0.03 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT N-stand (a) key swollen 0.122/side: clearance X -0.016 Y -0.035 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': 0.005, 'X-': 0.043, 'Y+': 0.066, 'Y-': -0.02}, clearance X 0.024 Y 0.023 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.023 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (b) 180 deg at nominal pose: sides {'X+': 0.022, 'X-': 0.017, 'Y+': 0.066, 'Y-': 0.105}, clearance X 0.019 Y 0.085 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.019 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.185 (dev -0.100) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (19.36, 0.98): seat dz -0.255 (dev -0.170) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.540, blocked ['shoulder', 'tip']), Y offset 0.297, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted low by 0.110 (= 0.030 + |r| 0.060 + 0.020): seat dz -0.255 (dev -0.170, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted high by 0.110 (= 0.030 + |r| 0.060 + 0.020): seat dz -0.035 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT N-stand  clearance X 0.102 Y 0.084 per side (0.06-0.12; sides X+ 0.004 X- 0.200 Y+ 0.103 Y- 0.065) | insertion free | seat dz -0.145 vs datum CAD placement -0.085 (residual -0.060, +-0.03; INFO land - CAD shoulder -0.160; shoulder stop -0.14 tip stop 0.1 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 3.25 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.03, rock range 0.00, worst 0.03 deg (<=1.5; support contacts (y, g) [[-0.6429, 0.0045], [0.6429, 0.0038]], edge angles [-0.0313]; INFO old A3 outer hull + asin(proud/1.10) 0.03, centre proud +0.000; INFO worst single level 0.24 at z 17.50, old L/R yaw 0.12, wall range 0.007) free 4.39 (report, cap 6) | station aft +0.004 Y 0.019 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> FAIL
CONTROL G-JOINT WR-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1L+) literal 0.10 bead on the wall end rows [0.915]: yaw 2.54 rock 0.00 worst 2.54 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1L-) literal 0.10 bead on the wall end rows [-0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (yb0) real 0.10 bead on measured bearing contact y -0.915 rows [-0.915, -0.784]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (yb1) real 0.10 bead on measured bearing contact y +0.784 rows [0.654, 0.784, 0.915]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.915]: yaw 3.13 rock 0.00 worst 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 7.27 rock 13.50 worst 7.27 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 rock 0.00 worst 0.00 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT WR-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, 26.22): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (e) Y shift 0.30: seat dz -0.035 (dev -0.035, blocked ['tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WR-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.111 Y- 0.066) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.41, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.915, -0.01], [0.7843, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.01 at z 14.90, old L/R yaw 0.25, wall range 0.103) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WL-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1L+) literal 0.10 bead on the wall end rows [0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1L-) literal 0.10 bead on the wall end rows [-0.915]: yaw 2.54 rock 0.00 worst 2.54 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (yb0) real 0.10 bead on measured bearing contact y -0.784 rows [-0.915, -0.784, -0.654]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (yb1) real 0.10 bead on measured bearing contact y +0.915 rows [0.784, 0.915]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.915]: yaw 3.13 rock 0.00 worst 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 7.27 rock 13.50 worst 7.27 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 rock 0.00 worst 0.00 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT WL-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.106, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.105, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, -26.19): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (e) Y shift 0.30: seat dz +0.305 (dev +0.305, blocked ['shoulder', 'tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WL-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.066 Y- 0.111) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.4, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.7843, -0.01], [0.915, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.00 at z 16.80, old L/R yaw 0.24, wall range 0.102) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BR-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1L+) literal 0.10 bead on the wall end rows [0.9]: yaw 9.95 rock 0.00 worst 9.95 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1L-) literal 0.10 bead on the wall end rows [-0.9]: yaw 5.58 rock 0.00 worst 5.58 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (yb0) real 0.10 bead on measured bearing contact y -0.900 rows [-0.9, -0.771]: yaw 5.58 rock 0.00 worst 5.58 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (yb1) real 0.10 bead on measured bearing contact y +0.386 rows [0.257, 0.386, 0.514]: yaw 14.21 rock 0.00 worst 14.21 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 13.01 rock 0.00 worst 13.01 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 5.58 rock 0.00 worst 5.58 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y2) bearing-line comparator 0.10 at the centre rows [-0.0]: yaw 15.99 rock 20.78 worst 15.99 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 9.95 rock 0.00 worst 9.95 deg (<=1.5) -> POSITIVE CONTROL FAILED
CONTROL G-JOINT BR-stand (a) key swollen 0.097/side: clearance X -0.171 Y -0.025 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.45, 'X-': -0.39, 'Y+': 0.061, 'Y-': -0.17}, clearance X -0.420 Y -0.054 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.420 (blocked)
CONTROL G-JOINT BR-stand (b) 180 deg at nominal pose: sides {'X+': -0.59, 'X-': -0.25, 'Y+': 0.063, 'Y-': -0.17}, clearance X -0.420 Y -0.053 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.420 (blocked)
CONTROL G-JOINT BR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.175 (dev -0.062) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (147.00, 9.65): seat dz -0.245 (dev -0.132) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (e) Y shift 0.30: seat dz -0.035 (dev +0.078, blocked ['tip']), Y offset 0.302, min side gap -0.230 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted low by 0.072 (= 0.030 + |r| 0.022 + 0.020): seat dz -0.207 (dev -0.094, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted high by 0.072 (= 0.030 + |r| 0.022 + 0.020): seat dz -0.063 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BR-stand clearance X -0.117 Y 0.077 per side (0.06-0.12; sides X+ -0.230 X- -0.004 Y+ 0.061 Y- 0.092) | insertion free | seat dz -0.135 vs datum CAD placement -0.113 (residual -0.022, +-0.03; INFO land - CAD shoulder -0.685; shoulder stop -0.13 tip stop 0.11 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 9.95, rock range 0.00, worst 9.95 deg (<=1.5; support contacts (y, g) [[-0.9, -0.0044], [0.3857, -0.23]], edge angles [-9.9534]; INFO old A3 outer hull + asin(proud/1.10) 9.95, centre proud +0.000; INFO worst single level 10.26 at z 8.66, old L/R yaw 12.34, wall range 0.101) free 0.00 (report, cap 6) | station aft -0.230 Y 0.015 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> FAIL
CONTROL G-JOINT BL-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1L+) literal 0.10 bead on the wall end rows [0.9]: yaw 5.33 rock 0.00 worst 5.33 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1L-) literal 0.10 bead on the wall end rows [-0.9]: yaw 9.71 rock 0.00 worst 9.71 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (yb0) real 0.10 bead on measured bearing contact y -0.386 rows [-0.514, -0.386, -0.257]: yaw 13.98 rock 0.00 worst 13.98 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (yb1) real 0.10 bead on measured bearing contact y +0.900 rows [0.771, 0.9]: yaw 5.33 rock 0.00 worst 5.33 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 5.33 rock 0.00 worst 5.33 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 12.77 rock 0.00 worst 12.77 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y2) bearing-line comparator 0.10 at the centre rows [-0.0]: yaw 15.76 rock 20.80 worst 15.76 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 9.71 rock 0.00 worst 9.71 deg (<=1.5) -> POSITIVE CONTROL FAILED
CONTROL G-JOINT BL-stand (a) key swollen 0.100/side: clearance X -0.174 Y -0.019 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.45, 'X-': -0.38, 'Y+': -0.26, 'Y-': 0.064}, clearance X -0.415 Y -0.098 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.415 (blocked)
CONTROL G-JOINT BL-stand (b) 180 deg at nominal pose: sides {'X+': -0.58, 'X-': -0.25, 'Y+': -0.26, 'Y-': 0.066}, clearance X -0.415 Y -0.097 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.415 (blocked)
CONTROL G-JOINT BL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.175 (dev -0.062) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (147.02, -9.60): seat dz -0.245 (dev -0.132) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.568, blocked ['shoulder', 'tip']), Y offset 0.300, min side gap -0.450 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted low by 0.072 (= 0.030 + |r| 0.022 + 0.020): seat dz -0.207 (dev -0.094, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted high by 0.072 (= 0.030 + |r| 0.022 + 0.020): seat dz -0.063 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BL-stand clearance X -0.117 Y 0.080 per side (0.06-0.12; sides X+ -0.230 X- -0.004 Y+ 0.096 Y- 0.064) | insertion free | seat dz -0.135 vs datum CAD placement -0.113 (residual -0.022, +-0.03; INFO land - CAD shoulder -0.685; shoulder stop -0.13 tip stop 0.11 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 9.71, rock range 0.00, worst 9.71 deg (<=1.5; support contacts (y, g) [[-0.3857, -0.23], [0.9, -0.01]], edge angles [9.71]; INFO old A3 outer hull + asin(proud/1.10) 9.71, centre proud +0.000; INFO worst single level 10.34 at z 8.66, old L/R yaw 12.40, wall range 0.101) free 0.00 (report, cap 6) | station aft -0.230 Y 0.016 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> FAIL
```

### A.10 deposited R3-P (seats.json): `gates/r3p-deposited.log`, exit 0 (MEMGUARD), 56 lines
Extracted lines byte-identical to A.1 (same seats and units).

### A.11 G-STAND sweep guard (run5): `gates/sweep.log`, exit 0 (MEMGUARD), 5 lines
```
GATE G-STAND airframe D5: airframe to neck/base static worst Fuselage-1 1.058 (>= 0.50; fuselage seat zone 1.0 below the shoulder excluded: 0.191), insertion sweep along the socket axis [-0.17365, 0.0, 0.98481] worst Fuselage-1 0.165 at the seated end (static) (head frame; c3_interfaces hull bound 0.162) (>= 0.15), swept 0.00e+00 mm3, 13 parts in ROI; redundant guard: hull bound 0.1622 (>= 0.15) on Fuselage-1 (INFO min hull bound over parts 0.1622); PUBLISH: sweep >= 0.15 on the registered centreline (0.165); 0.140 at -0.025 lateral (head-local X, INFO, Fuselage-1) -> PASS
CONTROL G-STAND sweep (0.03 obstruction in the insertion path) box 0.50 x 0.50 x 0.50 on Fuselage-1, 0.03 inside the swept envelope (x_env 134.570 head frame), static gap 0.395: swept 7.50e-03 mm3, min 0.000 -> NEGATIVE CONTROL OK
CONTROL G-STAND static (neck grown 0.10 into nearest airframe witness) witness Fuselage-1 gap 1.058 -> pushed 1.058+0.10: overlap 0.0032 mm3, gap 0.000 -> NEGATIVE CONTROL OK
CONTROL G-STAND hull-bound guard (stand displaced -0.05 head-local X) Fuselage-1 hull bound 0.1150 (exact sweep 0.1150) vs >= 0.15 -> NEGATIVE CONTROL OK
GATE G-STAND airframe re-run on run5 PASS
```

### A.12 kit-19 K-RESLICE P4 reopened vs fixpoint: `kit19/reslice-p4-fixpoint.log`, exit 0 (run ledger), 3 lines
```
GATE K-RESLICE p4-reopened-vs-fixpoint plate 1->1: PASS carried 2h 20m 42s 28.66 g 59 ch | re-slice 2h 20m 43s 28.66 g 59 ch | deposits pass=True failed layers [] max symdiff 0.00151 mm2
NEGATIVE CONTROL OK K-RESLICE p4-reopened-vs-fixpoint: plate 1 with the tower expected 5 mm off -> FAIL
K-RESLICE p4-reopened-vs-fixpoint PASS
```

### A.13 kit-19 K-RESLICE u9/p4 vs reopened (expected first-reopen finding): `kit19/reslice-p4-vs-u9.log`, exit 1 (run ledger), 3 lines
```
GATE K-RESLICE p4-u9-vs-reopened plate 1->1: FAIL carried 2h 20m 42s 28.66 g 59 ch | re-slice 2h 20m 42s 28.66 g 59 ch | deposits pass=False failed layers [8, 9, 10, 14, 16, 17, 24, 28, 29, 30, 33, 34, 38, 40, 42, 62, 65, 67, 68, 69] max symdiff 0.12616 mm2
NEGATIVE CONTROL OK K-RESLICE p4-u9-vs-reopened: plate 1 with the tower expected 5 mm off -> FAIL
K-RESLICE p4-u9-vs-reopened FAIL
```

### A.14 kit-19 G-WIDTH on the reopened P4: `kit19/p4gates/gwidth.log`, exit 0 (MEMGUARD), 11 lines
```
GATE G-WIDTH p4-u9-reopened PASS (0 fails)
  control (a delete a torque link) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.000 at t 0.09 layer 32 xyz [101.04, 110.0, 3.91], missing 40/44, connected False] -> NEGATIVE CONTROL OK
  control (b 0.40 spur over >= 2 layers (BTA)) on BR-stand: new fails 1 [BR-stand BTA: min 0.399 at t 0.46 layer 47 xyz [96.11, 110.0, 5.61], missing 0/179, connected True] -> NEGATIVE CONTROL OK
  control (c 0.06 root cut (lower link)) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.460 at t 0.16 layer 34 xyz [101.12, 110.0, 4.04], missing 0/44, connected False] -> NEGATIVE CONTROL OK
  control (d wrong-layer-only brace landing) on BR-stand: new fails 2 [BR-stand drag brace upper: min 0.000 at t 0.40 layer 84 xyz [98.32, 110.0, 10.06], missing 3/43, connected False; BR-stand: 2 bodies; BR-stand isolated start layer 85 z 10.28 area 0.5492 on_support False print xy [-1.84, -0.0]] -> NEGATIVE CONTROL OK
  control (e support inside the tenon) on BR-stand: new fails 1 [BR-stand support inside tenon: 0.0706 mm2 from layer (81, 9.8)] -> NEGATIVE CONTROL OK
  control (f first layer clipped 0.15) on BR-stand: new fails 6 [BR-stand first-layer tread BR-stand ax0 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax0 w- landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w- landing 0.000 < 0.45; ] -> NEGATIVE CONTROL OK
  control (h1 pads as support on n-2 only (C04 fixture)) on BR-stand layer 69 at (104.84, 110.0): injected spans 1, injected bad 1 [{'span': 1.4, 'lands': [0.0, 0.0]}] -> NEGATIVE CONTROL OK
  control (h2 pads as object stock on n-2 only) on BR-stand layer 69 at (104.84, 110.0): injected spans 1, injected bad 1 [{'span': 1.4, 'lands': [0.0, 0.0]}] -> NEGATIVE CONTROL OK
  control (i1 travelled-return strand (run B restarts at run A's end after a travel)) on BR-stand layer 69 at (104.84, 110.0): injected spans 1, injected bad 1 [{'span': 0.5, 'lands': [0.01, 0.08]}] -> NEGATIVE CONTROL OK
  control (j M-f real clip: BR-stand ax0 w+ L1 island 3.752 mm2 [92.17, 112.07, 94.22, 114.05], its capsules removed: 14 beads) on BR-stand: tread 1.482 -> 0.000; new tread fails ['BR-stand ax0 w+']; other treads changed none -> NEGATIVE CONTROL OK (exactly one tread fails)
```

### A.15 kit-19 G-COLOUR on the reopened P4: `kit19/p4gates/gcolour.log`, exit 0 (MEMGUARD), 10 lines
```
GATE G-COLOUR p4-u9-reopened PASS (0 fails)
  control (a one hub suppressed): BR-stand ax0 w+ f+: cov 58.8% centre 9.000 tread 100.0% ring alloy 0.0% -> NEGATIVE CONTROL OK
  control (b one hub on tool 2 (charcoal)): BR-stand ax0 w+ f+: cov 0.0% centre 9.000 tread 100.0% ring alloy 0.0% -> NEGATIVE CONTROL OK
  control (c a hub 0.30 off axis): BR-stand ax0 w+ f+: cov 86.0% centre 0.300 tread 100.0% ring alloy 0.0% -> NEGATIVE CONTROL OK
  control (d a tread band in alloy): BR-stand ax0 w+ f+: cov 99.7% centre 0.016 tread 0.0% ring alloy 31.6% -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on N-stand: 6 failing binding stations t 0.915..0.954; N-stand piston probe t 0.91538 (0.220 from gland, z 5.981): alloy 330/360 sampled = 91.7% < 95% (white 30 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on WR-stand: 7 failing binding stations t 0.910..0.951; WR-stand piston probe t 0.90972 (0.259 from gland, z 6.463): alloy 335/360 sampled = 93.1% < 95% (white 25 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on WL-stand: 7 failing binding stations t 0.910..0.951; WL-stand piston probe t 0.90972 (0.259 from gland, z 6.463): alloy 335/360 sampled = 93.1% < 95% (white 25 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on BR-stand: 11 failing binding stations t 0.911..0.967; BR-stand piston probe t 0.91111 (0.320 from gland, z 7.293): alloy 335/360 sampled = 93.1% < 95% (white 25 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on BL-stand: 11 failing binding stations t 0.911..0.967; BL-stand piston probe t 0.91111 (0.320 from gland, z 7.293): alloy 335/360 sampled = 93.1% < 95% (white 25 mixed 0 other 0) -> NEGATIVE CONTROL OK
```

### A.16 kit-19 G-JOINT on the reopened P4: `kit19/p4gates/gjoint.log`, exit 0 (MEMGUARD), 91 lines
```
CONTROL G-JOINT N-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1L+) literal 0.10 bead on the wall end (positive non-bearing case: deep recess, stays 0.454..0.454 above the support line) rows [0.9]: yaw 0.05 rock 0.00 worst 0.05 deg (<=1.5) -> POSITIVE NON-BEARING CASE (not counted; see yb*)
CONTROL G-JOINT N-stand (y1L-) literal 0.10 bead on the wall end (positive non-bearing case: deep recess, stays 0.454..0.454 above the support line) rows [-0.9]: yaw 0.05 rock 0.00 worst 0.05 deg (<=1.5) -> POSITIVE NON-BEARING CASE (not counted; see yb*)
CONTROL G-JOINT N-stand (yb0) real 0.10 bead on measured bearing contact y -0.643 rows [-0.771, -0.643, -0.514]: yaw 4.87 rock 0.00 worst 4.87 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (yb1) real 0.10 bead on measured bearing contact y +0.643 rows [0.514, 0.643, 0.771]: yaw 4.96 rock 0.00 worst 4.96 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 3.75 rock 0.00 worst 3.75 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 3.66 rock 0.00 worst 3.66 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 8.89 rock 17.68 worst 8.89 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, 0.0, 0.129, 0.257]: yaw 0.05 rock 0.00 worst 0.05 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT N-stand (a) key swollen 0.123/side: clearance X -0.021 Y -0.015 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': 0.003, 'X-': 0.045, 'Y+': 0.107, 'Y-': -0.02}, clearance X 0.024 Y 0.044 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.024 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (b) 180 deg at nominal pose: sides {'X+': 0.024, 'X-': 0.015, 'Y+': 0.107, 'Y-': 0.105}, clearance X 0.019 Y 0.106 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.019 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.065 (dev -0.040) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (19.40, -1.00): seat dz -0.135 (dev -0.110) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.480, blocked ['shoulder', 'tip']), Y offset 0.297, min side gap -0.190 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted low by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz -0.075 (dev -0.050, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted high by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz +0.025 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT N-stand  clearance X 0.102 Y 0.103 per side (0.06-0.12; sides X+ 0.002 X- 0.201 Y+ 0.103 Y- 0.104) | insertion free | seat dz -0.025 vs datum CAD placement -0.025 (residual +0.000, +-0.03; INFO land - CAD shoulder -0.100; shoulder stop -0.02 tip stop 0.1 pad stop None, start counts (0, 0, 0)) | tip 0.120 (>=0.10) | engagement 3.40 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.05, rock range 0.00, worst 0.05 deg (<=1.5; support contacts (y, g) [[-0.6429, 0.0027], [0.6429, 0.0017]], edge angles [-0.0453]; INFO old A3 outer hull + asin(proud/1.10) 0.05, centre proud +0.000; INFO worst single level 0.24 at z 17.50, old L/R yaw 0.12, wall range 0.007) free 5.30 (report, cap 6) | station aft +0.002 Y 0.000 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WR-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1L+) literal 0.10 bead on the wall end rows [0.915]: yaw 2.54 rock 0.00 worst 2.54 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1L-) literal 0.10 bead on the wall end rows [-0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (yb0) real 0.10 bead on measured bearing contact y -0.915 rows [-0.915, -0.784]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (yb1) real 0.10 bead on measured bearing contact y +0.784 rows [0.654, 0.784, 0.915]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.915]: yaw 3.13 rock 0.00 worst 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 7.27 rock 13.50 worst 7.27 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 rock 0.00 worst 0.00 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT WR-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.105}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, 26.22): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (e) Y shift 0.30: seat dz -0.035 (dev -0.035, blocked ['tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WR-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.111 Y- 0.066) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.41, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.915, -0.01], [0.7843, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.01 at z 14.90, old L/R yaw 0.25, wall range 0.103) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WL-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1L+) literal 0.10 bead on the wall end rows [0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1L-) literal 0.10 bead on the wall end rows [-0.915]: yaw 2.54 rock 0.00 worst 2.54 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (yb0) real 0.10 bead on measured bearing contact y -0.784 rows [-0.915, -0.784, -0.654]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (yb1) real 0.10 bead on measured bearing contact y +0.915 rows [0.784, 0.915]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.915]: yaw 3.13 rock 0.00 worst 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 7.27 rock 13.50 worst 7.27 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 rock 0.00 worst 0.00 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT WL-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.106, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.105, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, -26.19): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (e) Y shift 0.30: seat dz +0.305 (dev +0.305, blocked ['shoulder', 'tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WL-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.066 Y- 0.111) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.4, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.7843, -0.01], [0.915, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.00 at z 16.80, old L/R yaw 0.24, wall range 0.102) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BR-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1L+) literal 0.10 bead on the wall end rows [0.9]: yaw 3.13 rock 0.00 worst 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1L-) literal 0.10 bead on the wall end rows [-0.9]: yaw 3.23 rock 0.00 worst 3.23 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (yb0) real 0.10 bead on measured bearing contact y -0.900 rows [-0.9, -0.771]: yaw 3.47 rock 0.00 worst 3.47 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (yb1) real 0.10 bead on measured bearing contact y +0.386 rows [0.257, 0.386, 0.514]: yaw 4.86 rock 0.00 worst 4.86 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 3.17 rock 0.00 worst 3.17 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 3.23 rock 0.00 worst 3.23 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y2) bearing-line comparator 0.10 at the centre rows [-0.0]: yaw 6.42 rock 12.75 worst 6.42 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.01 rock 0.00 worst 0.01 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT BR-stand (a) key swollen 0.115/side: clearance X -0.020 Y -0.045 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.41, 'X-': -0.28, 'Y+': 0.061, 'Y-': -0.17}, clearance X -0.345 Y -0.054 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.345 (blocked)
CONTROL G-JOINT BR-stand (b) 180 deg at nominal pose: sides {'X+': -0.33, 'X-': -0.21, 'Y+': 0.063, 'Y-': -0.17}, clearance X -0.270 Y -0.053 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.270 (blocked)
CONTROL G-JOINT BR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.115 (dev -0.063) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (146.96, 9.71): seat dz -0.185 (dev -0.133) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (e) Y shift 0.30: seat dz -0.035 (dev +0.017, blocked ['tip']), Y offset 0.302, min side gap -0.230 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted low by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.148 (dev -0.096, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted high by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.002 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BR-stand clearance X 0.095 Y 0.077 per side (0.06-0.12; sides X+ -0.004 X- 0.195 Y+ 0.062 Y- 0.092) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.624; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.01, rock range 0.00, worst 0.01 deg (<=1.5; support contacts (y, g) [[-0.9, -0.0044], [0.3857, -0.0041]], edge angles [0.0104]; INFO old A3 outer hull + asin(proud/1.10) 0.01, centre proud +0.000; INFO worst single level 0.34 at z 8.66, old L/R yaw 11.07, wall range 0.101) free 4.00 (report, cap 6) | station aft -0.004 Y 0.015 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BL-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1L+) literal 0.10 bead on the wall end rows [0.9]: yaw 3.40 rock 0.00 worst 3.40 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1L-) literal 0.10 bead on the wall end rows [-0.9]: yaw 2.96 rock 0.00 worst 2.96 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (yb0) real 0.10 bead on measured bearing contact y -0.257 rows [-0.386, -0.257, -0.129]: yaw 5.55 rock 0.00 worst 5.55 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (yb1) real 0.10 bead on measured bearing contact y +0.900 rows [0.771, 0.9]: yaw 3.66 rock 0.00 worst 3.66 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 3.40 rock 0.00 worst 3.40 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 3.18 rock 0.00 worst 3.18 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y2) bearing-line comparator 0.10 at the centre rows [-0.0]: yaw 6.78 rock 13.12 worst 6.78 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.31 rock 0.00 worst 0.31 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT BL-stand (a) key swollen 0.109/side: clearance X -0.015 Y -0.030 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.42, 'X-': -0.3, 'Y+': -0.18, 'Y-': 0.064}, clearance X -0.360 Y -0.058 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.360 (blocked)
CONTROL G-JOINT BL-stand (b) 180 deg at nominal pose: sides {'X+': -0.49, 'X-': -0.22, 'Y+': -0.18, 'Y-': 0.066}, clearance X -0.355 Y -0.057 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.355 (blocked)
CONTROL G-JOINT BL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.115 (dev -0.063) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (146.98, -9.64): seat dz -0.185 (dev -0.133) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.507, blocked ['shoulder', 'tip']), Y offset 0.300, min side gap -0.290 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted low by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.148 (dev -0.096, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted high by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.002 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BL-stand clearance X 0.089 Y 0.080 per side (0.06-0.12; sides X+ -0.010 X- 0.188 Y+ 0.096 Y- 0.064) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.624; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.2571, -0.01], [0.9, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.32 at z 10.16, old L/R yaw 11.42, wall range 0.101) free 4.16 (report, cap 6) | station aft -0.010 Y 0.016 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
G-JOINT ALL PASS; controls ALL NEGATIVE CONTROL OK
```

### A.17 kit-19 check (K-BYTES, B0, G-SLOTS, G-COST/G13, A9 s6 P4 cap): `kit19/check.log`, exit 1 then 0 then 0 then 0 (run ledger), 13 lines
```
GATE K-BYTES AirbusA380.gcode.3mf: 7 plates byte-equal to their sources (SHA-256 + stored md5), release identity (N plates, 0 objects, 0 items, 0 external meshes): PASS | sha256 50318cf897d655e6cfae74a5d155b47297cec1343553353ebc74c890e4c1a768
NEGATIVE CONTROL OK K-BYTES: one byte flipped in P1 / P4 (zip CRC valid), held t1r1 P1 / published N6 P4 / pre-reopen u9/p4 P4 bytes swapped in with md5 recomputed -> FAIL on [((1,), [1]), ((4,), [4]), ('held t1r1 P1', [1]), ('u9/p4 pre-reopen P4', [4]), ('old P4', [4])]
GATE B0 P1 (= N6-P1-TF5)/P2/P3 byte-equal to published c50f00ab, P5/P7 = published N6 P4/P5 (N6 table set), P4/P6 new, P4 = reopened u9/p4 4da44efc, P6 = run5 50516a36: PASS
NEGATIVE CONTROL OK B0: one byte flipped in each kept plate, published P4 or the pre-reopen u9/p4 in place of the new P4, P6 off by one byte, held t1r1 in place of P1 -> FAIL each: [(1, True), (2, True), (3, True), (5, True), (7, True), ('P4 = published N6 P4', True), ('P4 = pre-reopen u9/p4', True), ('P1 = held t1r1', True), ('P6 off by one byte', True)]
GATE G-SLOTS (A9 5.7) metadata-based active slots, consistent with G-code and project on 7 plates: PASS
GATE G-COST kit 31:16:11 419.68 g 506 colour changes 4 slots [1, 2, 3, 4] (caps 36:00:00 / 450.00 g / 4 slots; margin 4:43:49 / 30.32 g) -> PASS
GATE G-COST P1 sub-cap (A5 2.3) vs published N6 P1 16h 28m 46s 230.73 g 279: +0:00:00 +0.00 g +0 changes (caps +0:30:00 / +5.50 g / +14) -> PASS
GATE G-COST P4 cap (A9 s6): 2h 20m 42s 28.66 g 59 changes (caps 2:35:00 / 31.00 g / 64) -> PASS
NEGATIVE CONTROL OK G-COST P4 cap: P4 with 65 colour changes -> FAIL; P4 at 31.01 g -> FAIL; P4 at 2:35:01 -> FAIL
NEGATIVE CONTROL OK G-COST: [('+10 g phantom plate', 'PASS', 'margin > 10 g: not discriminating'), ('phantom plate to 450.01 g (+30.33 g)', 'FAIL', 'must FAIL'), ('phantom plate to 36:00:01', 'FAIL', 'must FAIL'), ('a fifth slot', 'FAIL', 'must FAIL')]
NEGATIVE CONTROL OK G-COST P1 sub-cap: P1 + 5.51 g -> FAIL
NEGATIVE CONTROL OK G-COST/G-SLOTS fifth-slot mutant (A9 5.7, actual packed metadata, four grams columns kept): [('P6 + slot 5 in packed metadata', [1, 2, 3, 4, 5], 'cap FAIL', 'G-SLOTS FAIL'), ('P6 + slot 5 in packed metadata and G-code header', [1, 2, 3, 4, 5], 'cap FAIL', 'G-SLOTS FAIL')]
KIT19 PASS
```

### A.18 kit-19 K-PROJ: `kit19/projcheck.log`, exit 0 (run ledger), 8 lines
```
GATE K-PROJ plates: PASS (7 print plates = airframe 4 + gear 3 project plates, byte-equal, md5 OK)
GATE K-PROJ objects: PASS (airframe 13 kept object files incl. N-doors, gear 14 object files byte-equal to published N6; replaced: airframe object_13 (P6 stand))
NEGATIVE CONTROL OK K-PROJ: P1 one byte flipped in the print file -> FAIL
NEGATIVE CONTROL OK K-PROJ: gear plate 1 (P4) one byte flipped in the project -> FAIL
NEGATIVE CONTROL OK K-PROJ: gear plates 2/3 swapped -> FAIL
NEGATIVE CONTROL OK K-PROJ: published N6 airframe project in place of the kit-19 one -> FAIL
NEGATIVE CONTROL OK K-PROJ: airframe plate 4 md5 member wrong -> FAIL
NEGATIVE CONTROL OK K-PROJ: N-doors object file with its last byte changed -> FAIL
```

### A.19 kit-19 K-RESLICE gear project: `kit19/reslice-gear.log`, exit 0 (run ledger), 6 lines
```
GATE K-RESLICE gear plate 1->1: PASS carried 2h 20m 42s 28.66 g 59 ch | re-slice 2h 20m 42s 28.66 g 59 ch | deposits pass=True failed layers [] max symdiff 0.00049 mm2
GATE K-RESLICE gear plate 2->2: PASS carried 44m 24s 3.23 g 0 ch | re-slice 44m 23s 3.23 g 0 ch | deposits pass=True failed layers [] max symdiff 0.00898 mm2
GATE K-RESLICE gear plate 3->3: PASS carried 12m 9s 0.37 g 0 ch | re-slice 12m 9s 0.37 g 0 ch | deposits pass=True failed layers [] max symdiff 0.00677 mm2
NEGATIVE CONTROL OK K-RESLICE gear: carried plate 1 vs re-sliced plate 2 -> FAIL
NEGATIVE CONTROL OK K-RESLICE gear: plate 1 with the tower expected 5 mm off -> FAIL
K-RESLICE gear PASS
```

### A.20 brace-end probe (finding, section 6): `logs/probe-brace-end.log`, exit 0 (MEMGUARD), 4 lines
```
PROBE WR-stand shipped mesh as-seated dz -0.005, box +-1.2 about the brace end [130.4, 24.912, 13.874]: intersection 0.029324 mm3 bbox [130.077, 24.548, 13.956, 130.709, 25.149, 14.244], min gap 0.0000
PROBE WL-stand shipped mesh as-seated dz -0.005, box +-1.2 about the brace end [130.4, -24.912, 13.874]: intersection 0.029324 mm3 bbox [130.077, -25.149, 13.956, 130.709, -24.548, 14.244], min gap 0.0000
PROBE BR-stand shipped mesh as-seated dz -0.075, box +-1.2 about the brace end [144.4, 10.528, 8.278]: intersection 0.012983 mm3 bbox [144.135, 10.186, 8.348, 144.69, 10.679, 8.578], min gap 0.0000
PROBE BL-stand shipped mesh as-seated dz -0.075, box +-1.2 about the brace end [144.4, -10.528, 8.278]: intersection 0.012994 mm3 bbox [144.135, -10.679, 8.348, 144.69, -10.185, 8.578], min gap 0.0000
```

## Appendix B: fallback-chain evidence (GATE, SUMMARY, RESULT and FAIL lines, verbatim)

### B.1 pre-fallback u9 P4 G-WIDTH (31 fails: Ø0.65 BTA, W brace tip): `gates-pre-fallback/gwidth.log`, exit 1 (MEMGUARD), 32 lines (10 NEGATIVE CONTROL lines in the log, not repeated)
```
  FAIL WR-stand forward drag brace: min 0.000 at t 0.98 layer 135 xyz [128.16, 175.54, 16.17], missing 3/128, connected False
  FAIL WR-stand BTA: min 0.000 at t 0.26 layer 33 xyz [126.9, 175.54, 3.92], missing 20/110, connected False
  FAIL WR-stand: 3 bodies
  FAIL WR-stand isolated start layer 20 z 2.48 area 0.1454 on_support False print xy [-1.79, 0.54]
  FAIL WR-stand isolated start layer 36 z 4.40 area 0.4324 on_support False print xy [-0.87, 0.54]
  FAIL WR-stand isolated start layer 136 z 16.40 area 0.1441 on_support False print xy [-0.08, 0.74]
  FAIL WR-stand bridge landing {'layer': 21, 'z': 2.6, 'span': 4.255, 'lands': [0.08, 0.0], 'feature': 'Overhang wall', 'tool': 2, 'xy': (128.6, 175.3)}
  FAIL WR-stand bridge landing {'layer': 21, 'z': 2.6, 'span': 0.59, 'lands': [0.0, 0.08], 'feature': 'Overhang wall', 'tool': 2, 'xy': (125.57, 175.3)}
  FAIL WR-stand bridge landing {'layer': 21, 'z': 2.6, 'span': 0.591, 'lands': [0.08, 0.0], 'feature': 'Overhang wall', 'tool': 2, 'xy': (125.57, 175.79)}
  FAIL WR-stand bridge landing {'layer': 21, 'z': 2.6, 'span': 4.255, 'lands': [0.0, 0.08], 'feature': 'Overhang wall', 'tool': 2, 'xy': (128.6, 175.79)}
  FAIL WR-stand bridge landing {'layer': 36, 'z': 4.4, 'span': 0.363, 'lands': [0.0, 0.0], 'feature': 'Outer wall', 'tool': 2, 'xy': (127.07, 175.57)}
  FAIL WL-stand forward drag brace: min 0.445 at t 0.98 layer 135 xyz [186.16, 174.46, 16.17], missing 0/128, connected True
  FAIL WL-stand BTA: min 0.000 at t 0.28 layer 34 xyz [184.97, 174.46, 4.05], missing 20/110, connected False
  FAIL WL-stand: 3 bodies
  FAIL WL-stand isolated start layer 20 z 2.48 area 0.1470 on_support False print xy [-1.79, -0.54]
  FAIL WL-stand isolated start layer 35 z 4.28 area 0.4265 on_support False print xy [-0.92, -0.55]
  FAIL WL-stand isolated start layer 40 z 4.88 area 0.4269 on_support False print xy [-0.61, -0.54]
  FAIL WL-stand bridge landing {'layer': 21, 'z': 2.6, 'span': 0.591, 'lands': [0.08, 0.0], 'feature': 'Overhang wall', 'tool': 2, 'xy': (183.57, 174.7)}
  FAIL WL-stand bridge landing {'layer': 21, 'z': 2.6, 'span': 4.25, 'lands': [0.0, 0.08], 'feature': 'Overhang wall', 'tool': 2, 'xy': (186.6, 174.7)}
  FAIL WL-stand bridge landing {'layer': 21, 'z': 2.6, 'span': 4.257, 'lands': [0.08, 0.0], 'feature': 'Overhang wall', 'tool': 2, 'xy': (186.6, 174.21)}
  FAIL WL-stand bridge landing {'layer': 21, 'z': 2.6, 'span': 0.59, 'lands': [0.0, 0.08], 'feature': 'Overhang wall', 'tool': 2, 'xy': (183.57, 174.21)}
  FAIL WL-stand bridge landing {'layer': 35, 'z': 4.28, 'span': 0.356, 'lands': [0.0, 0.0], 'feature': 'Outer wall', 'tool': 2, 'xy': (185.02, 174.49)}
  FAIL WL-stand bridge landing {'layer': 40, 'z': 4.88, 'span': 0.358, 'lands': [0.0, 0.0], 'feature': 'Outer wall', 'tool': 2, 'xy': (185.33, 174.49)}
  FAIL WL-stand bridge landing {'layer': 58, 'z': 7.04, 'span': 0.315, 'lands': [0.0, 0.0], 'feature': 'Outer wall', 'tool': 2, 'xy': (186.51, 174.48)}
  FAIL BR-stand BTA: min 0.000 at t 0.18 layer 31 xyz [102.53, 110.0, 3.72], missing 17/119, connected False
  FAIL BR-stand isolated start layer 38 z 4.64 area 0.4399 on_support False print xy [2.3, -0.0]
  FAIL BR-stand bridge landing {'layer': 38, 'z': 4.64, 'span': 0.36, 'lands': [0.0, 0.0], 'feature': 'Outer wall', 'tool': 2, 'xy': (102.25, 110.03)}
  FAIL BL-stand BTA: min 0.000 at t 0.14 layer 29 xyz [162.59, 110.0, 3.48], missing 20/119, connected False
  FAIL BL-stand: 2 bodies
  FAIL BL-stand isolated start layer 32 z 3.92 area 0.4436 on_support False print xy [2.5, -0.01]
  FAIL BL-stand bridge landing {'layer': 32, 'z': 3.92, 'span': 0.363, 'lands': [0.0, 0.0], 'feature': 'Outer wall', 'tool': 2, 'xy': (162.44, 110.03)}
GATE G-WIDTH p4 FAIL (31 fails)
```

### B.2 pre-fallback u9 P4 G-JOINT (B brace aft end on the belly): `gates-pre-fallback/gjoint-try.log`, exit 1 (MEMGUARD), 5 lines (79 NEGATIVE CONTROL lines in the log, not repeated)
```
GATE G-JOINT N-stand  clearance X 0.102 Y 0.103 per side (0.06-0.12; sides X+ 0.002 X- 0.201 Y+ 0.103 Y- 0.104) | insertion free | seat dz -0.025 vs datum CAD placement -0.025 (residual +0.000, +-0.03; INFO land - CAD shoulder -0.100; shoulder stop -0.02 tip stop 0.1 pad stop None, start counts (0, 0, 0)) | tip 0.120 (>=0.10) | engagement 3.40 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.05, rock range 0.00, worst 0.05 deg (<=1.5; support contacts (y, g) [[-0.6429, 0.0027], [0.6429, 0.0017]], edge angles [-0.0453]; INFO old A3 outer hull + asin(proud/1.10) 0.05, centre proud +0.000; INFO worst single level 0.24 at z 17.50, old L/R yaw 0.12, wall range 0.007) free 5.30 (report, cap 6) | station aft +0.002 Y 0.000 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
GATE G-JOINT WR-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.111 Y- 0.066) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.41, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.915, -0.01], [0.7843, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.01 at z 14.90, old L/R yaw 0.25, wall range 0.103) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
GATE G-JOINT WL-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.066 Y- 0.112) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.4, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.7843, -0.01], [0.915, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.01 at z 14.90, old L/R yaw 0.25, wall range 0.102) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
GATE G-JOINT BR-stand clearance X 0.095 Y 0.077 per side (0.06-0.12; sides X+ -0.004 X- 0.195 Y+ 0.062 Y- 0.092) | insertion free | seat dz -0.115 vs datum CAD placement -0.052 (residual -0.063, +-0.03; INFO land - CAD shoulder -0.624; shoulder stop -0.11 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.280 (>=0.10) | engagement 2.45 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.05, rock range 0.00, worst 0.05 deg (<=1.5; support contacts (y, g) [[-0.9, -0.0044], [0.9, -0.0029]], edge angles [0.0472]; INFO old A3 outer hull + asin(proud/1.10) 0.05, centre proud +0.000; INFO worst single level 0.30 at z 8.66, old L/R yaw 19.15, wall range 0.101) free 4.00 (report, cap 6) | station aft -0.004 Y 0.015 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> FAIL
GATE G-JOINT BL-stand clearance X 0.089 Y 0.080 per side (0.06-0.12; sides X+ -0.010 X- 0.188 Y+ 0.096 Y- 0.064) | insertion free | seat dz -0.115 vs datum CAD placement -0.052 (residual -0.063, +-0.03; INFO land - CAD shoulder -0.624; shoulder stop -0.11 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.280 (>=0.10) | engagement 2.45 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.2571, -0.01], [0.9, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.32 at z 10.16, old L/R yaw 19.21, wall range 0.101) free 4.16 (report, cap 6) | station aft -0.010 Y 0.016 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> FAIL
```

### B.3 fb/A (BTA reverted, W brace gap 0.125) G-WIDTH: `fb/A/gwidth.log`, exit 1 (MEMGUARD), 7 lines (10 NEGATIVE CONTROL lines in the log, not repeated)
```
  FAIL WR-stand forward drag brace: min 0.000 at t 0.98 layer 134 xyz [128.21, 175.54, 16.04], missing 3/126, connected False
  FAIL WR-stand: 2 bodies
  FAIL WR-stand isolated start layer 135 z 16.28 area 0.1566 on_support False print xy [-0.01, 0.71]
  FAIL WL-stand forward drag brace: min 0.000 at t 0.98 layer 134 xyz [186.21, 174.46, 16.04], missing 3/126, connected False
  FAIL WL-stand: 2 bodies
  FAIL WL-stand isolated start layer 135 z 16.28 area 0.1484 on_support False print xy [-0.02, -0.71]
GATE G-WIDTH p4 FAIL (6 fails)
```

### B.4 fb/B (BTA and W brace reverted) G-WIDTH: `fb/B/gwidth.log`, exit 0 (MEMGUARD), 1 lines (10 NEGATIVE CONTROL lines in the log, not repeated)
```
GATE G-WIDTH p4 PASS (0 fails)
```

### B.5 fb/C (BTA, W brace and B brace reverted = final) G-JOINT: `fb/C/gjoint.log`, exit 0 (MEMGUARD), 5 lines (79 NEGATIVE CONTROL lines in the log, not repeated)
```
GATE G-JOINT N-stand  clearance X 0.102 Y 0.103 per side (0.06-0.12; sides X+ 0.002 X- 0.201 Y+ 0.103 Y- 0.104) | insertion free | seat dz -0.025 vs datum CAD placement -0.025 (residual +0.000, +-0.03; INFO land - CAD shoulder -0.100; shoulder stop -0.02 tip stop 0.1 pad stop None, start counts (0, 0, 0)) | tip 0.120 (>=0.10) | engagement 3.40 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.05, rock range 0.00, worst 0.05 deg (<=1.5; support contacts (y, g) [[-0.6429, 0.0027], [0.6429, 0.0017]], edge angles [-0.0453]; INFO old A3 outer hull + asin(proud/1.10) 0.05, centre proud +0.000; INFO worst single level 0.24 at z 17.50, old L/R yaw 0.12, wall range 0.007) free 5.30 (report, cap 6) | station aft +0.002 Y 0.000 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
GATE G-JOINT WR-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.111 Y- 0.066) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.41, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.915, -0.01], [0.7843, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.01 at z 14.90, old L/R yaw 0.25, wall range 0.103) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
GATE G-JOINT WL-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.066 Y- 0.111) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.4, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.7843, -0.01], [0.915, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.00 at z 16.80, old L/R yaw 0.24, wall range 0.102) free 4.62 (report, cap 6) | station aft -0.010 Y 0.023 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
GATE G-JOINT BR-stand clearance X 0.095 Y 0.077 per side (0.06-0.12; sides X+ -0.004 X- 0.195 Y+ 0.062 Y- 0.092) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.624; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.01, rock range 0.00, worst 0.01 deg (<=1.5; support contacts (y, g) [[-0.9, -0.0044], [0.3857, -0.0041]], edge angles [0.0104]; INFO old A3 outer hull + asin(proud/1.10) 0.01, centre proud +0.000; INFO worst single level 0.34 at z 8.66, old L/R yaw 11.07, wall range 0.101) free 4.00 (report, cap 6) | station aft -0.004 Y 0.015 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
GATE G-JOINT BL-stand clearance X 0.089 Y 0.080 per side (0.06-0.12; sides X+ -0.010 X- 0.188 Y+ 0.096 Y- 0.064) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.624; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.2571, -0.01], [0.9, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.32 at z 10.16, old L/R yaw 11.42, wall range 0.101) free 4.16 (report, cap 6) | station aft -0.010 Y 0.016 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
```


## A11 re-gate of shipped P4 9160ed9d (helper, 06:25-06:45): VERDICT STOP

Full detail is in `u10/report-u10.md` "## A11 re-gate (shipped P4 9160ed9d)"; outputs are in `u10/a11/`. Geometry was frozen. SHA-256 over 215 files is identical before and after (`851f4497…`, diff empty). Kit-20 is `c4d0b855…` and its P4 `plate_4.gcode` is `9160ed9d…`.

- `GATE R3-P-D v2 shipped(P4 9160ed9d) BR-stand FAIL (max 1.506 member white under the cut edge; host-missing 1; core guard 0 qualifying rays)`; BL FAIL (max 1.401, core 0/0). The u10 gate slice is the same (BL 1.281). **Exit 1.**
  - |C| is BR 5380 / BL 5403; paired 550 / 574; empty 4829 / 4829.
  - INFO literal C (member exclusion on all of C) fails on the core guard only: max 0.404 / 0.416, host-missing 0.
- `NEGATIVE CONTROL R3-P-D v2 L1/L2/L3/L4/L5 -> NEGATIVE CONTROL OK` on both hands, all exit 1. Discrimination is limited because production already fails max and core.
- `NEGATIVE CONTROL G-INSERT-D W forward brace cap +0.22 WR/WL: PASS -> NEGATIVE CONTROL BAD` (exit 0).
  - The mutant is effective: near-end clearance 0.256 -> 0.08.
  - The ruling's +0.22 leaves CAD 0.077, not 0.03, so the control is mis-sized. It was not re-sized.
- `GATE G-V4-D overall PASS; controls all FAIL as required` on both byte sets (exit 0): K-SPUR, K-CUT and K-FLOAT FAIL.
- **Peg:** covered by B0 ("P5/P7 = published N6 P4/P5 …, P4/P6 new … P6 = run5 50516a36: PASS"). P6 is new, not N6-equal; its peg gate is `poststop/peg-kit20.log` (PASS, exit 0).
- README line drafted in `u10/a11/readme-lines.md`: "P4 is pre-sliced; do not re-slice the gear plate. If you re-slice, re-run G-JOINT before gluing."
- **A11 §4 consequence:** N7 is not published, N6 stays live, kit-20 is kept as the named comparison. Lead to rule on the C reading, the empty core guard and the W-cap sizing.


---

# Publish summary: u10, u11 and u11b (appended for the N7 publish)

These three sections summarise the stage reports `u10/report-u10.md`, `u11/report-u11.md` and `u11b/report-u11b.md`. The stage reports remain the record. Only u11b is published.

## u10 (A10): STOP, not published

**Built** (`n7_units_u10.py`):
- the W stay re-aimed to print at 43.5°;
- the B aft brace end cut parallel to the skin at a CAD gap of 0.20;
- the W forward brace end at 0.25, a fallback because 0.20 failed G-WIDTH;
- BTA bore Ø 0.75;
- V2 hinged lip at fallback 2, a vertical cut at |Y| 10.00, 0.30 outside the land.
- The ruled V2 (h 10.05, β 23°) and fallback 1 (h 10.00, β 22°) both failed G-JOINT X− −0.150, because the lip top ran into the P1 belly stock.

**Gates:**
- PASS: G-INSERT-D, G-JOINT, G-WIDTH and G-COLOUR.
- FAIL: **R3-P-D coverage**. Paired rays were BR 553/873 = 63.3 % and BL 571/897 = 63.7 %, against a rule of ≥ 90 %. The max was 0.558 / 0.554 against a cap of 0.60.
- Cause: the slicer drops the thin outer band of the 0.22–0.30 lip, so unpaired rays sit on the lip perimeter. This is not a registration offset.

**Kit-20** (`c4d0b855…`) was built and gated but not published.

**Post-STOP (u10p) and the A11 re-gate of the shipped P4 `9160ed9d`:** STOP. R3-P-D v2 still failed, and the W cap +0.22 negative control was mis-sized. That was a bad control, which A13 later recalibrated to e = +0.302 / +0.31.

## u11 (A12): STOP, not published

**Built** (`n7_units_u11.py`):
- the white Ø 2.05 cylinder about (148.0, ±10.528), extended up to the pre-cut skin − 0.24;
- a clip box removing |Y| ≥ 10.00 below z_as 8.95;
- the inboard seat lip kept, with the seat face identical to u10;
- the B aft brace CAD gap opened to 0.2512, per A12 §1.4.

**Blocker 1: G-WIDTH.**
- The BR/BL drag brace upper measured 0.407 / 0.408 on layer 84, below WMIN 0.45. u10 measured 0.522 on the same layer.
- The attribution runs show the cause is the 0.25 brace end, not the cylinder or the clip.

**Blocker 2: T-CLIP (c).**
- The tenon underside at z 8.235 was exposed below the pre-cut skin: 0.759 mm², 0.182 deep.
- A further 0.060 mm² strip, 0.009 deep, sat under the 8.95 clip plane.

**Diagnostic B-gap sweep** (not a candidate):

| B gap | G-WIDTH | G-INSERT-D |
|---|---|---|
| 0.20 | PASS | FAIL (0.0288 / 0.0263 < 0.030) |
| 0.22 | PASS | PASS, 0.004 margin |
| 0.23 | PASS | PASS (0.1512 / 0.0513) |
| 0.24 | FAIL (0.430) | not run |

**Deviation:** the cylinder extension added 8.76e-5 mm³ inboard of |Y| 10. The fix is to trim it at |Y| ≥ 10.000, which u11b does.

**Not run:**
- R3-S, because the challenger's stock script was not yet on disk;
- SEAT-D/MAP, A1/A2, G-STAND, CAD, end-gap and kit-21.

## u11b (A13): PASS on the builder side; this is the published N7

**Built** (`n7_units_u11b.py`): the u11 env plus `N7_U11B_BGAP=0.23 N7_U11B_FILL=1 N7_U11B_CLIP=plane N7_U11_ZCLIP=8.97 N7_U11B_TRIM=10.000`.
1. B aft brace end gap 0.23, measured 0.2312.
2. Tenon slot filled down to the cylinder top: 1.4710 mm³ per hand.
3. A flat clip plane at Z 8.97.
4. The cylinder extension trimmed at |Y| ≥ 10.000.

The N, WR and WL units are byte-identical to u10.

**Gates.** Every negative control fails on its own predicate.

T-CLIP and lip identity:
- T-CLIP (a) 0.000000 mm³; (b) 98.1 % within 0.24 ± 0.02; (c) 0.0000 mm².
- LIP-ID: strict byte identity with u10 (XOR 0).

End gaps and CAD:
- A10-S2 end gaps: B 0.2312, W stay 0.2012, W forward brace 0.2502.
- CAD gates: PASS with the five disclosed fallbacks (the same rows as u10p).

Print and joint gates, on both the gate P4 and the kit P4:
- G-WIDTH, G-COLOUR and G-V4-D pass.
- G-JOINT passes 5/5. The B engagement is 2.50, quantised as 2.4999… on 0.05 levels.

Seating and insertion:
- SEAT-D and SEAT-MAP pass.
- **G-INSERT-D** (fixed datum, ZC 0.004) passes 5/5 on the gate P4 and on the kit-21 reopened P4. Seat patch first, 17/17 poses.

  | Unit | Min clear_abs (≥ 0.03) |
  |---|---|
  | BR | +0.1418 |
  | BL | +0.0640 |
  | N | +0.1200 |
  | WR | +0.0645 |
  | WL | +0.0805 |

- The B cap (0.2392) and the recalibrated W cap (+0.302 / +0.31) controls FAIL, as required.

**R3-S** (`r3_stock.py --a12`, sha `4ba01098…`, on the kit P4 `f0eaf62e`):
- counted_over_cap is 0;
- 45 filtered single-column points, 0.0005 wide, none continuous with the cylinder;
- the broad-lip control (seats lowered 0.40) counts 17843 with a widest run of 0.1005, so it FAILS as required.
- The A12 extra controls were left to the challenger. **R3-S: A14 v3, BR in-mouth ribbon dispositioned per lead final §1; C3 replaced in-domain** (the lead's final ruling accepts kit-21; evidence in `n7-r3s-v3-*`).

Stand and pose:
- A1/A2, G-STAND, K-BYTES, B0, G-SLOTS, K-PROJ and K-RESLICE pass.
- Views pose: pitch 5.000°, WR/WL world +14.000°, BR/BL world +5.000°. The D15, D8 and sign controls fail, as required.

**Kit-21** (`AirbusA380.gcode.3mf` `eee1ed3838b8cad8e969ad8cb7109ed5d66ef618ce6062be9f5858eabb910af7`):
- 31:05:45, 417.30 g, 500 changes, 4 slots (caps 36:00:00 / 450 g / 4).
- **P4: 2:10:16, 26.28 g, 53 changes** (caps 2:35 / 31.0 g / 64).
- Plates: P1 `db980900`, P2 `eb4d13c3`, P3 `106e8fd7`, P4 `f0eaf62ebf76a73f` (the reopened fixpoint), P5 `c8bb753c` (the N6 table set), P6 `50516a36` (the run5 D5 stand at 5°), P7 `5095ee85` (the N6 legs).
- **Do not re-slice P4.** Re-slicing `u11b/p4` gives different deposits on 20 layers (max symdiff 0.104 mm²). The shipped P4 is the reopened fixpoint, which re-slices to itself (symdiff 0.00000 mm²).

**Disclosures carried into the publish:**
- the N6 table set, body and tail are kept (the t1r2d tail failed);
- brace/stay end gaps 0.20, W forward 0.25 and B brace 0.23;
- the BLG seat collar sits 0.64 mm (160 mm real) below the belly skin;
- the B (ii) margin is 0.002;
- BTA Ø 0.75;
- the hinged lip is 0.30;
- insertion and R3 are measured on sliced stock, not on a physical print.
