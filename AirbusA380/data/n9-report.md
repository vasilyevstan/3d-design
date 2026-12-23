# N9 report: tail R/n9/r1 (builder)

## Verdict: HOLD per §5. No rung ships. N7 7edf4d4 (N6 P1) stays live. Kit-23 not built.

Ladder: V1b → V2 (protrusion 0.80) → V3 (X_c 281.20) → V4 (tube 0.80, no alloy). P-NOZ fails on every rung (min side 0.297–0.316 against ≥ 0.40, at z 32.44–32.56). The P-NOZ rungs are exhausted. Thresholds unchanged.

| Gate | V1b | V2 | V3 | V4 |
|---|---|---|---|---|
| CAD: Z0, K1, K2, K3, K4, G-ZONE | PASS | PASS | not run (V2 dome) | not run |
| P-COL″, P-BORE, P-SUP, P-PORT | PASS | PASS | PASS | PASS |
| P-ISO′ | PASS | PASS | **FAIL** (z 31.72, X 281.7, 0.41) | PASS |
| P-NOZ | **FAIL** 0.315 | **FAIL** 0.316 | **FAIL** 0.297 | **FAIL** 0.297 |
| P-COST (+5.50 g / +14 / +0:30) | **FAIL** +5.65 g / +16 / +0:26:36 | **FAIL** +5.60 g / +16 / +0:26:14 | PASS +4.94 g / +14 / +0:24:37 | PASS +0.03 g / +0 / +0:02:14 |
| L2′ | **FAIL** (c) | **FAIL** (c) | — | — |

Cost baseline: N6 P1 16h 29m 02s / 230.73 g / 279 colour changes.

## Quoted gate lines

### v1b
    Z0 pre-check t1r2d vs N6 X 268.50-270.50: PASS - max radial |d| -0.0000 at X 270.50 theta 275.6 (<=0.005)
    K1 cone is N6 X 269.50-279.00: PASS - max radial |d| -0.0000 at X 269.55 theta 2.8 (<=0.02)
      control K1 N6 side +0.03 radial bump at X 272 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | max radial |d| -0.0294 at X 271.15 theta 90.0 (<=0.02)
    K2 dome r_N9 (white+alloy): PASS - white+alloy max |r - r_N9| -0.0002 at X 281.375 theta 90.0 (<=0.02)
      control K2 same dome built with r_end 1.33 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | white+alloy max |r - r_N9| 0.0294 at X 281.375 theta 357.2 (<=0.02)
    K3 no creases (F1+F3 skin X 268.50-281.40): PASS - regions: X269.5 plane 0, X279 seam 0, dome X279.05-281.35 0, other 0; outer-skin edges 167626, max dihedral 3.52 deg at X 279.366 Y -0.276 Z 29.633; >5 deg: 0, >6 deg: 0 (<=5 deg, 0 edges)
      control K3 R1-F1 dome (sigma 0) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | regions: X269.5 plane 0, X279 seam 6, dome X279.05-281.35 103, other 0; outer-skin edges 136212, max dihedral 7.54 deg at X 278.998 Y -0.553 Z 36.016; >5 deg: 109, >6 deg: 11 (<=5 deg, 0 edges)
    K4 no shelf: PASS - exposed |nz|>0.98 area off r1.30 cyl outside bore 0.0000 mm2 (0 faces) (=0.00)
      control K4 t1r2d -> FAIL (expected FAIL) NEGATIVE CONTROL OK | exposed |nz|>0.98 area off r1.30 cyl outside bore 2.4711 mm2 (1146 faces, e.g. X 280.819 Z 29.985) (=0.00)
    G-ZONE: PASS - max vertex Hausdorff 0.00000 (Fuselage-3 231.90<=X<269.50 vs t1r2d) (<=0.005)
      control G-ZONE bump 0.02 X 100 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | max vertex Hausdorff 0.01994 (Fuselage-1 X<231.90 vs N6) (<=0.005)
      control G-ZONE bump 0.02 X 268.5 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | max vertex Hausdorff 0.01988 (Fuselage-1 231.90<=X<269.50 vs t1r2d) (<=0.005)
      control G-ZONE bump 0.02 X 275 -> PASS (expected PASS) NEGATIVE CONTROL OK | max vertex Hausdorff 0.00000 (Fuselage-3 231.90<=X<269.50 vs t1r2d) (<=0.005)
    CAD GATES ALL PASS
    P-COL'': PASS - alloy-tool model extrusions with centreline X>=271.60, Z<=40: 345, forward-most centreline X 281.067, segments with centreline X<280.90: 0 (=0)
      control P-COL'' t1r2d slice -> FAIL (expected FAIL) NEGATIVE CONTROL OK | alloy-tool model extrusions with centreline X>=271.60, Z<=40: 896, forward-most centreline X 279.983, segments with centreline X<280.90: 557 (=0)
    P-NOZ: FAIL - tube layers 18 (X 281.45-282.40): min side deposit 0.315 (>=0.40), max ring gap 0.580 (<=0.10), defects 23 [(31.96, 'gap 0.580'), (32.44, 'side +1 0.352'), (32.44, 'side -1 0.352'), (32.56, 'side +1 0.339')]
      control P-NOZ CAD wall 0.30 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | tube layers 18 (X 281.45-282.40): min side deposit 0.300 (>=0.40), max ring gap 0.940 (<=0.10), defects 54 [(32.08, 'gap 0.780'), (32.2, 'gap 0.580'), (32.2, 'gap 0.580'), (32.32, 'side +1 0.375')]
    P-BORE: PASS - deposits of any tool incl. support inside D1.30 X 280.25-282.45: 0 layers [] (=0)
      control P-BORE t1r2d slice -> FAIL (expected FAIL) NEGATIVE CONTROL OK | deposits of any tool incl. support inside D1.30 X 280.25-282.45: 11 layers [(32.44, ['Outer wall']), (32.56, ['Outer wall']), (32.68, ['Outer wall'])] (=0)
    P-SUP: PASS - support-contact cells X>=266.5: 877 vs N6 908 -> new-N6 -1.24 mm2 (<=2.0); contact cells X>=280.90 r<=1.40: 0 [] (=0)
      control P-SUP candidate sliced without P1-Blocker-APU -> FAIL (expected FAIL) NEGATIVE CONTROL OK | support-contact cells X>=266.5: 901 vs N6 908 -> new-N6 -0.28 mm2 (<=2.0); contact cells X>=280.90 r<=1.40: 24 [(np.float64(281.5), np.float64(0.1), 31.72), (np.float64(282.3), np.float64(0.5), 31.84), (np.float64(281.5), np.float64(0.5), 31.84)] (=0)
    P-ISO': PASS - isolated starts X>=266.5: candidate 0 vs N6 0; new non-exempt 0 [] (=0); exempt bottom-lip islands (z<=31.94, X 281.40-exit, |Y|<=0.60, width<=0.60): 0 []
      control P-ISO' tube started 0.12 aft (deposits at X>=281.40 translated +0.12 in every layer, gap X 281.40-281.52) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | isolated starts X>=266.5: candidate 2 vs N6 0; new non-exempt 2 [(31.72, 282.02, 0.0, np.float64(0.506)), (34.36, 281.52, 0.01, np.float64(0.0))] (=0); exempt bottom-lip islands (z<=31.94, X 281.40-exit, |Y|<=0.60, width<=0.60): 0 []
    P-PORT: PASS - port D0.85: layers with chord >=0.45: 5; open to >=0.30 (inset 0.10): 5, span 0.60 (>=0.59); floor at depth 0.50+-0.10 in 3/3 floor layers
      control P-PORT N6 slice (no port) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | port D0.85: layers with chord >=0.45: 5; open to >=0.30 (inset 0.10): 0, span 0.00 (>=0.59); floor at depth 0.50+-0.10 in 0/3 floor layers
    P-COST: FAIL - P1 16h 55m 38s / 236.38 g / 295 changes vs N6 16h 29m 2s / 230.73 g / 279 -> +0:26:36, +5.65 g, +16 changes (caps +0:30:00, +5.50 g, +14)
      control P-COST fixture +5.51 g -> FAIL (expected FAIL) NEGATIVE CONTROL OK | P1 16h 55m 38s / 236.24 g / 295 changes vs N6 16h 29m 2s / 230.73 g / 279 -> +0:26:36, +5.51 g, +16 changes (caps +0:30:00, +5.50 g, +14)
    DEPOSITED N9: FAIL P-NOZ, P-COST
    NEGATIVE CONTROL OK (all deposited controls)

### v2
    Z0 pre-check t1r2d vs N6 X 268.50-270.50: PASS - max radial |d| -0.0000 at X 270.50 theta 275.6 (<=0.005)
    K1 cone is N6 X 269.50-279.00: PASS - max radial |d| -0.0000 at X 269.55 theta 2.8 (<=0.02)
      control K1 N6 side +0.03 radial bump at X 272 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | max radial |d| -0.0294 at X 271.15 theta 90.0 (<=0.02)
    K2 dome r_N9 (white+alloy): PASS - white+alloy max |r - r_N9| -0.0002 at X 281.375 theta 90.0 (<=0.02)
      control K2 same dome built with r_end 1.33 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | white+alloy max |r - r_N9| 0.0294 at X 281.375 theta 357.2 (<=0.02)
    K3 no creases (F1+F3 skin X 268.50-281.40): PASS - regions: X269.5 plane 0, X279 seam 0, dome X279.05-281.35 0, other 0; outer-skin edges 167626, max dihedral 3.52 deg at X 279.366 Y -0.276 Z 29.633; >5 deg: 0, >6 deg: 0 (<=5 deg, 0 edges)
      control K3 R1-F1 dome (sigma 0) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | regions: X269.5 plane 0, X279 seam 6, dome X279.05-281.35 103, other 0; outer-skin edges 136212, max dihedral 7.54 deg at X 278.998 Y -0.553 Z 36.016; >5 deg: 109, >6 deg: 11 (<=5 deg, 0 edges)
    K4 no shelf: PASS - exposed |nz|>0.98 area off r1.30 cyl outside bore 0.0000 mm2 (0 faces) (=0.00)
      control K4 t1r2d -> FAIL (expected FAIL) NEGATIVE CONTROL OK | exposed |nz|>0.98 area off r1.30 cyl outside bore 2.4711 mm2 (1146 faces, e.g. X 280.819 Z 29.985) (=0.00)
    G-ZONE: PASS - max vertex Hausdorff 0.00000 (Fuselage-3 231.90<=X<269.50 vs t1r2d) (<=0.005)
      control G-ZONE bump 0.02 X 100 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | max vertex Hausdorff 0.01994 (Fuselage-1 X<231.90 vs N6) (<=0.005)
      control G-ZONE bump 0.02 X 268.5 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | max vertex Hausdorff 0.01988 (Fuselage-1 231.90<=X<269.50 vs t1r2d) (<=0.005)
      control G-ZONE bump 0.02 X 275 -> PASS (expected PASS) NEGATIVE CONTROL OK | max vertex Hausdorff 0.00000 (Fuselage-3 231.90<=X<269.50 vs t1r2d) (<=0.005)
    CAD GATES ALL PASS
    P-COL'': PASS - alloy-tool model extrusions with centreline X>=271.60, Z<=40: 353, forward-most centreline X 281.063, segments with centreline X<280.90: 0 (=0)
      control P-COL'' t1r2d slice -> FAIL (expected FAIL) NEGATIVE CONTROL OK | alloy-tool model extrusions with centreline X>=271.60, Z<=40: 896, forward-most centreline X 279.983, segments with centreline X<280.90: 557 (=0)
    P-NOZ: FAIL - tube layers 18 (X 281.45-282.15): min side deposit 0.316 (>=0.40), max ring gap 0.080 (<=0.10), defects 22 [(32.44, 'side +1 0.353'), (32.44, 'side -1 0.353'), (32.56, 'side +1 0.338'), (32.56, 'side -1 0.338')]
      control P-NOZ CAD wall 0.30 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | tube layers 18 (X 281.45-282.15): min side deposit 0.300 (>=0.40), max ring gap 0.690 (<=0.10), defects 54 [(32.08, 'gap 0.690'), (32.2, 'gap 0.580'), (32.2, 'gap 0.580'), (32.32, 'side +1 0.375')]
    P-BORE: PASS - deposits of any tool incl. support inside D1.30 X 280.00-282.20: 0 layers [] (=0)
      control P-BORE t1r2d slice -> FAIL (expected FAIL) NEGATIVE CONTROL OK | deposits of any tool incl. support inside D1.30 X 280.00-282.20: 11 layers [(32.44, ['Outer wall']), (32.56, ['Outer wall']), (32.68, ['Outer wall'])] (=0)
    P-SUP: PASS - support-contact cells X>=266.5: 869 vs N6 908 -> new-N6 -1.56 mm2 (<=2.0); contact cells X>=280.90 r<=1.40: 0 [] (=0)
      control P-SUP candidate sliced without P1-Blocker-APU -> FAIL (expected FAIL) NEGATIVE CONTROL OK | support-contact cells X>=266.5: 916 vs N6 908 -> new-N6 0.32 mm2 (<=2.0); contact cells X>=280.90 r<=1.40: 20 [(np.float64(282.1), np.float64(0.1), 31.84), (np.float64(281.5), np.float64(0.1), 31.72), (np.float64(281.5), np.float64(0.5), 31.84)] (=0)
    P-ISO': PASS - isolated starts X>=266.5: candidate 0 vs N6 0; new non-exempt 0 [] (=0); exempt bottom-lip islands (z<=31.94, X 281.40-exit, |Y|<=0.60, width<=0.60): 0 []
      control P-ISO' tube started 0.12 aft (deposits at X>=281.40 translated +0.12 in every layer, gap X 281.40-281.52) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | isolated starts X>=266.5: candidate 5 vs N6 0; new non-exempt 5 [(31.72, 281.9, 0.0, np.float64(0.382)), (34.36, 281.52, 0.01, np.float64(0.0)), (76.6, 281.54, -0.0, np.float64(0.008)), (76.72, 281.56, -0.0, np.float64(0.024))] (=0); exempt bottom-lip islands (z<=31.94, X 281.40-exit, |Y|<=0.60, width<=0.60): 0 []
    P-PORT: PASS - port D0.85: layers with chord >=0.45: 5; open to >=0.30 (inset 0.10): 5, span 0.60 (>=0.59); floor at depth 0.50+-0.10 in 3/3 floor layers
      control P-PORT N6 slice (no port) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | port D0.85: layers with chord >=0.45: 5; open to >=0.30 (inset 0.10): 0, span 0.00 (>=0.59); floor at depth 0.50+-0.10 in 0/3 floor layers
    P-COST: FAIL - P1 16h 55m 16s / 236.33 g / 295 changes vs N6 16h 29m 2s / 230.73 g / 279 -> +0:26:14, +5.60 g, +16 changes (caps +0:30:00, +5.50 g, +14)
      control P-COST fixture +5.51 g -> FAIL (expected FAIL) NEGATIVE CONTROL OK | P1 16h 55m 16s / 236.24 g / 295 changes vs N6 16h 29m 2s / 230.73 g / 279 -> +0:26:14, +5.51 g, +16 changes (caps +0:30:00, +5.50 g, +14)
    DEPOSITED N9: FAIL P-NOZ, P-COST
    NEGATIVE CONTROL OK (all deposited controls)

### v3
    P-COL'': PASS - alloy-tool model extrusions with centreline X>=271.60, Z<=40: 297, forward-most centreline X 281.264, segments with centreline X<280.90: 0 (=0)
      control P-COL'' t1r2d slice -> FAIL (expected FAIL) NEGATIVE CONTROL OK | alloy-tool model extrusions with centreline X>=271.60, Z<=40: 896, forward-most centreline X 279.983, segments with centreline X<280.90: 557 (=0)
    P-NOZ: FAIL - tube layers 18 (X 281.45-282.15): min side deposit 0.297 (>=0.40), max ring gap 0.080 (<=0.10), defects 22 [(32.44, 'side +1 0.333'), (32.44, 'side -1 0.333'), (32.56, 'side +1 0.315'), (32.56, 'side -1 0.336')]
      control P-NOZ CAD wall 0.30 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | tube layers 18 (X 281.45-282.15): min side deposit 0.300 (>=0.40), max ring gap 0.690 (<=0.10), defects 54 [(32.08, 'gap 0.690'), (32.2, 'gap 0.580'), (32.2, 'gap 0.580'), (32.32, 'side +1 0.375')]
    P-BORE: PASS - deposits of any tool incl. support inside D1.30 X 280.00-282.20: 0 layers [] (=0)
      control P-BORE t1r2d slice -> FAIL (expected FAIL) NEGATIVE CONTROL OK | deposits of any tool incl. support inside D1.30 X 280.00-282.20: 11 layers [(32.44, ['Outer wall']), (32.56, ['Outer wall']), (32.68, ['Outer wall'])] (=0)
    P-SUP: PASS - support-contact cells X>=266.5: 871 vs N6 908 -> new-N6 -1.48 mm2 (<=2.0); contact cells X>=280.90 r<=1.40: 0 [] (=0)
      control P-SUP candidate sliced without P1-Blocker-APU -> FAIL (expected FAIL) NEGATIVE CONTROL OK | support-contact cells X>=266.5: 904 vs N6 908 -> new-N6 -0.16 mm2 (<=2.0); contact cells X>=280.90 r<=1.40: 20 [(np.float64(282.1), np.float64(0.1), 31.84), (np.float64(281.5), np.float64(0.1), 31.72), (np.float64(281.5), np.float64(0.5), 31.84)] (=0)
    P-ISO': FAIL - isolated starts X>=266.5: candidate 1 vs N6 0; new non-exempt 1 [(31.72, 281.7, 0.0, np.float64(0.41))] (=0); exempt bottom-lip islands (z<=31.94, X 281.40-exit, |Y|<=0.60, width<=0.60): 0 []
      control P-ISO' tube started 0.12 aft (deposits at X>=281.40 translated +0.12 in every layer, gap X 281.40-281.52) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | isolated starts X>=266.5: candidate 2 vs N6 0; new non-exempt 2 [(31.72, 281.32, 0.0, np.float64(0.068)), (31.72, 281.9, 0.0, np.float64(0.342))] (=0); exempt bottom-lip islands (z<=31.94, X 281.40-exit, |Y|<=0.60, width<=0.60): 0 []
    P-PORT: PASS - port D0.85: layers with chord >=0.45: 5; open to >=0.30 (inset 0.10): 5, span 0.60 (>=0.59); floor at depth 0.50+-0.10 in 3/3 floor layers
      control P-PORT N6 slice (no port) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | port D0.85: layers with chord >=0.45: 5; open to >=0.30 (inset 0.10): 0, span 0.00 (>=0.59); floor at depth 0.50+-0.10 in 0/3 floor layers
    P-COST: PASS - P1 16h 53m 39s / 235.67 g / 293 changes vs N6 16h 29m 2s / 230.73 g / 279 -> +0:24:37, +4.94 g, +14 changes (caps +0:30:00, +5.50 g, +14)
      control P-COST fixture +5.51 g -> FAIL (expected FAIL) NEGATIVE CONTROL OK | P1 16h 53m 39s / 236.24 g / 293 changes vs N6 16h 29m 2s / 230.73 g / 279 -> +0:24:37, +5.51 g, +14 changes (caps +0:30:00, +5.50 g, +14)
    DEPOSITED N9: FAIL P-NOZ, P-ISO'
    NEGATIVE CONTROL OK (all deposited controls)

### v4
    P-COL'': PASS - alloy-tool model extrusions with centreline X>=271.60, Z<=40: 0, forward-most centreline X nan, segments with centreline X<280.90: 0 (=0)
      control P-COL'' t1r2d slice -> FAIL (expected FAIL) NEGATIVE CONTROL OK | alloy-tool model extrusions with centreline X>=271.60, Z<=40: 896, forward-most centreline X 279.983, segments with centreline X<280.90: 557 (=0)
    P-NOZ: FAIL - tube layers 18 (X 281.45-282.15): min side deposit 0.297 (>=0.40), max ring gap 0.080 (<=0.10), defects 22 [(32.44, 'side +1 0.333'), (32.44, 'side -1 0.344'), (32.56, 'side +1 0.315'), (32.56, 'side -1 0.321')]
      control P-NOZ CAD wall 0.30 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | tube layers 18 (X 281.45-282.15): min side deposit 0.300 (>=0.40), max ring gap 0.690 (<=0.10), defects 54 [(32.08, 'gap 0.690'), (32.2, 'gap 0.580'), (32.2, 'gap 0.580'), (32.32, 'side +1 0.375')]
    P-BORE: PASS - deposits of any tool incl. support inside D1.30 X 280.00-282.20: 0 layers [] (=0)
      control P-BORE t1r2d slice -> FAIL (expected FAIL) NEGATIVE CONTROL OK | deposits of any tool incl. support inside D1.30 X 280.00-282.20: 11 layers [(32.44, ['Outer wall']), (32.56, ['Outer wall']), (32.68, ['Outer wall'])] (=0)
    P-SUP: PASS - support-contact cells X>=266.5: 878 vs N6 908 -> new-N6 -1.20 mm2 (<=2.0); contact cells X>=280.90 r<=1.40: 0 [] (=0)
      control P-SUP candidate sliced without P1-Blocker-APU -> FAIL (expected FAIL) NEGATIVE CONTROL OK | support-contact cells X>=266.5: 911 vs N6 908 -> new-N6 0.12 mm2 (<=2.0); contact cells X>=280.90 r<=1.40: 20 [(np.float64(282.1), np.float64(0.1), 31.84), (np.float64(281.5), np.float64(0.1), 31.72), (np.float64(281.5), np.float64(0.5), 31.84)] (=0)
    P-ISO': PASS - isolated starts X>=266.5: candidate 0 vs N6 0; new non-exempt 0 [] (=0); exempt bottom-lip islands (z<=31.94, X 281.40-exit, |Y|<=0.60, width<=0.60): 0 []
      control P-ISO' tube started 0.12 aft (deposits at X>=281.40 translated +0.12 in every layer, gap X 281.40-281.52) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | isolated starts X>=266.5: candidate 1 vs N6 0; new non-exempt 1 [(31.72, 281.89, -0.0, np.float64(0.344))] (=0); exempt bottom-lip islands (z<=31.94, X 281.40-exit, |Y|<=0.60, width<=0.60): 0 []
    P-PORT: PASS - port D0.85: layers with chord >=0.45: 5; open to >=0.30 (inset 0.10): 5, span 0.60 (>=0.59); floor at depth 0.50+-0.10 in 3/3 floor layers
      control P-PORT N6 slice (no port) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | port D0.85: layers with chord >=0.45: 5; open to >=0.30 (inset 0.10): 0, span 0.00 (>=0.59); floor at depth 0.50+-0.10 in 0/3 floor layers
    P-COST: PASS - P1 16h 31m 16s / 230.76 g / 279 changes vs N6 16h 29m 2s / 230.73 g / 279 -> +0:02:14, +0.03 g, +0 changes (caps +0:30:00, +5.50 g, +14)
      control P-COST fixture +5.51 g -> FAIL (expected FAIL) NEGATIVE CONTROL OK | P1 16h 31m 16s / 236.24 g / 279 changes vs N6 16h 29m 2s / 230.73 g / 279 -> +0:02:14, +5.51 g, +0 changes (caps +0:30:00, +5.50 g, +14)
    DEPOSITED N9: FAIL P-NOZ
    NEGATIVE CONTROL OK (all deposited controls)

### L2′ (review-N9/l2_probe.py through n9_l2.py)
    L2': FAIL - (a) per-direction wall minimum pass, (b) shoulder first stop/onset pass, (c) witness coverage FAIL
      control L2' N7 NLG +X face encroached 0.050 over the whole engaged band (25 layers): +X wall min N7 0.81124 mutant 0.76124 delta -0.05000 -> FAIL (expected FAIL) NEGATIVE CONTROL OK
  V2: the same result (l2/L2prime_v2.txt).

L2′ (c) witness coverage, located with n9_l2cov.py:
- NLG: 5 host columns on a diagonal line, xy (19.60–19.70, −0.93…−1.03). The candidate has land at z 16.06; N7 has none.
- BR: 6 columns at x 148.8, y 10.55–10.68. N7 has land at z 8.62; the candidate has none.

Both are thin single-lattice lines above the shoulder (non-bearing). (a) and (b) pass with Δ 0. P1 geometry near the sockets is byte-identical to N6 (G-ZONE 0.00000), so these columns are slicer output, not a geometry change.
- Determinism: re-slicing the identical V1b P1.3mf (slice/v1b_rs) gives a different plate_1.gcode. 1,929,419 of 2,196,438 lines differ, and the time changes by 8 s. Coverage on the re-slice is the same NLG 5 / BR 6.
- The N8 R1 b2 slice and the challenger's F1 slice both show 0 differing columns.
- This is for the lead to rule. I did not change any threshold.

## Deviations (disclosed, §6)
1. The N6 cut and the dome start at N6's native vertex ring X 278.9985, not 279.00 (−0.0015). At 279.00, a 0.0016 sliver strip made 7 seam creases and failed K3.
2. The dome ring pitch is 0.05 (it was 0.10), and the X 279 seam weld is off. The 0.10 pitch made dome creases at X 281.25–281.35. These two are discretisation fixes only. The σ 3 shape is as ruled, and K2 is 0.0002 against r_N9.
3. 30 zero-volume sheet components on the coincident X 269.50 plane were dropped before the STL write. F1 has 7 shells / genus 6 (not 37 components).
4. K3 scope: F1 plus the F3 alloy tip (centroid X ≥ 280.90). Faces excluded: unchanged THS-root faces on F3, coincident F1/F3 contact faces, and X 281 interface faces (|nx| > 0.99).
5. The P-ISO′ control is a geometric gap shift: deposits at X ≥ 281.40 move +0.12. The earlier segment-shift control was broken; that is fixed, and V1b was re-run with the fixed control.
6. The nozzle tube overlaps the dome by 0.05 so the two weld.
7. The K2 control is a real build with r_end 1.33 (ctl/k2_rt133).

## Diagnosis of P-NOZ (for the lead)
The CAD wall is about 0.60 per side, but Arachne deposits 0.30–0.35 per side at z 32.44–32.56. This sits on the tube flanks, about dz −0.5 below the axis. V2, V3 and V4 do not move it, and N8 failed the same way. The limit is the slicer's thin-wall bead and not the dome geometry. A remedy needs a ruled change to the tube wall/OD or to process settings. Neither is available to me under N9.

## Files
- Scripts: scripts/n9_build.py, n9_gates.py, n9_paths.py, n9_l2.py, n9_l2cov.py, n9_boards.py.
- Builds: v1b/, v2/, v3/, v4/ (stl/, build.json, gates_*.txt); ctl/k2_rt133.
- Slices: slice/{v1b,v1bnb,v2,v2nb,v3,v3nb,v4,v4nb,v1b_rs}/P1-sliced.3mf.
- Boards (informational, HOLD-labelled): boards/board_{owner,r07,r05,r02,r01}.png (photo | N6 | N9 V1b, AMS + grey). Not produced: the rear-3/4 and under macros. No camera definitions exist for them (only critic PNGs), and the candidate is held.

## SHA-256, P1 STLs (not shipped)
```
a954a93343b58f6c5c8e9bc6e5564668932948c5756bf08a75f398919cd45edb  v1b/stl/Fuselage-1.stl
861debbb202529b3546a0958c6d0db6d4d300c7705b44e5724e504ce9dcc3fb4  v1b/stl/Fuselage-2.stl
1b5a743b360a11f3001d7fca24d7b891b64eee7b94db0b1a125170b11abccb25  v1b/stl/Fuselage-3.stl
b943d58e9567488f4866e7bf959c7de8138e13096f92dd93ae7be31406e3fbed  v1b/stl/Fuselage-4.stl
d798ffffb8ab734288f48554f99b0db1c8868cc8926b7eb8da16affcb638b220  v4/stl/Fuselage-1.stl
861debbb202529b3546a0958c6d0db6d4d300c7705b44e5724e504ce9dcc3fb4  v4/stl/Fuselage-2.stl
9d703dc2b1b891e1ae79b5121d1345aa9d4e227ed172dc41fec3ef70c6475638  v4/stl/Fuselage-3.stl
b943d58e9567488f4866e7bf959c7de8138e13096f92dd93ae7be31406e3fbed  v4/stl/Fuselage-4.stl
```
Kit-23 3MF / P1 plate: not built (no rung passes; §5).

## Kit-23 (packaging only, pending the lead's ruling on V1b), 10:40
kit23/AirbusA380-kit23.gcode.3mf = kit-21 (eee1ed38…) with only P1 swapped for slice/v1b/P1-sliced.3mf (blocker slice). No geometry or gate changes.
```
GATE K-BYTES/B0 kit-23: P2-P7 byte-equal to kit-21 plates 2-7, P1 byte-equal to N9 V1b P1 slice: PASS
  P1 sha256 c4ae8e63d3b9dfe9af2e4ea29d44c255cc757726caedb8a99cfb0b05c3965308
  P2 sha256 eb4d13c3d9524e73094ad9e0bb91f866b3216d8f6201b2a166e773c8abdae435
  P3 sha256 106e8fd7e89ba0dcfee924453f582db31765e21dc8f4af40402f06f2a36c807f
  P4 sha256 f0eaf62ebf76a73f36fa2a84b58e741538bd7fc5f5fe4291c2dd0d9d23f2f983
  P5 sha256 c8bb753ccf15809cd00f7fff78df32c9edfc16c363659161eb9498be6cae3a4a
  P6 sha256 50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a
  P7 sha256 5095ee854cbd2789071e03b63e493f31f55732851c44452932f915e3069f3035
NEGATIVE CONTROL OK K-BYTES: one byte flipped in each plate -> FAIL on [1, 2, 3, 4, 5, 6, 7]
  P1 16h 55m 38s 236.38 g
  P2 3h 44m 38s 43.76 g
  P3 6h 5m 53s 83.95 g
  P4 2h 10m 16s 26.28 g
  P5 44m 24s 3.23 g
  P6 1h 39m 39s 28.98 g
  P7 12m 9s 0.37 g
kit-23 total 31h 32m 37s 422.95 g (caps 36 h / 450 g / 4 slots)
kit sha256 3a8cd338272a021801d53cbc3a7176d834fba47664ba06172e77996e1115c28d; P1 plate gcode sha256 c4ae8e63d3b9dfe9af2e4ea29d44c255cc757726caedb8a99cfb0b05c3965308
caps: 31h 32m 37s <= 36 h, 422.95 g <= 450 g, 4 slots (slot check in kit18_sliced passes) -> PASS
P1 delta vs N6 P1: +0:26:36, +5.65 g, +16 changes (P-COST FAIL as reported above)
```

# N9 final (N9-lead-final.md §2-3), 10:50

Evidence is the packed kit-23 bytes; nothing was re-sliced and no geometry changed. Kit: `kit23/AirbusA380-kit23.gcode.3mf`, sha256 3a8cd338272a021801d53cbc3a7176d834fba47664ba06172e77996e1115c28d. P1 plate_1.gcode sha256 c4ae8e63d3b9dfe9af2e4ea29d44c255cc757726caedb8a99cfb0b05c3965308.

```
kit-22 vs kit-21 plates 2-7 plate_N.gcode byte-equal: [2, 3, 4, 5, 6, 7] -> kit-23 (kit-21 + V1b P1) == kit-22 with P1 swapped: YES
GATE K-BYTES/B0 kit-23: P2-P7 byte-equal to kit-21 plates 2-7, P1 byte-equal to N9 V1b P1 slice: PASS
NEGATIVE CONTROL OK K-BYTES: one byte flipped in each plate -> FAIL on [1, 2, 3, 4, 5, 6, 7]
```

## §2 gates on the packed P1
```
P-NOZ final on packed P1 plate_1.gcode sha256 c4ae8e63d3b9dfe9af2e4ea29d44c255cc757726caedb8a99cfb0b05c3965308
  ruled tube layers (|z-33.00|<=1.09): 18, z 31.96-34.00
P-NOZ-W (barrel): PASS - min per-side deposited union across the CAD wall 0.41999 at z 31.96 side +1 X 282.025, window X 281.45-282.24 (exit-0.21), 18 layers x 2 sides (>=0.40)
  control P-NOZ-W local barrel shrink (deposits X 281.85-282.05 cut to 0.300 per side) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | min 0.00000 at z 31.96 side -1 X 281.855
P-NOZ-E (exit reach): PASS - aft-most deposited stock in the CAD wall band, worst layer/side X 282.4496 at z 34.00 side -1 (tip stock at X 282.425: 0.719) (>= exit-0.05 = 282.40)
  control P-NOZ-E stock behind X 282.30 removed -> FAIL (expected FAIL) NEGATIVE CONTROL OK | aft-most X 282.3000 at z 31.96 side -1, tip stock 0.000
P-NOZ-G (open gap): PASS - open gaps O>0.10: 0; enclosed voids (disclosed): 1
    enclosed: z 31.96 O0.580 area 0.421 mm2 bounds (281.45, -0.38, 282.03, 0.362), to skin 0.400 bore 9.000 exit 0.420, uncovered above 0.0000 below 0.0017 mm2
  control P-NOZ-G +Y outer bead deleted at z 31.96 over X 281.60-281.90 -> FAIL (expected FAIL) NEGATIVE CONTROL OK | OPEN: z 31.96 O0.580 area 0.547 mm2 bounds (281.45, -0.38, 282.03, 0.78), to skin 0.000 bore 9.000 exit 0.420, uncovered above 0.0001 below 0.0437 mm2

  P1 16h 55m 38s 236.38 g, 295 colour changes
  P2 3h 44m 38s 43.76 g, 0 colour changes
  P3 6h 5m 53s 83.95 g, 168 colour changes
  P4 2h 10m 16s 26.28 g, 53 colour changes
  P5 44m 24s 3.23 g, 0 colour changes
  P6 1h 39m 39s 28.98 g, 0 colour changes
  P7 12m 9s 0.37 g, 0 colour changes
P-COST: PASS - kit-23 31h 32m 37s / 422.95 g / 4 slots, P1 295 colour changes (caps 36:00:00 / 450.00 g / 4 slots, P1 <= 295); margins 4h 27m, 27.05 g
  control P-COST P1 fixture 296 colour changes -> FAIL (expected FAIL) NEGATIVE CONTROL OK | kit-23 31h 32m 37s / 422.95 g / 4 slots, P1 296 colour changes (caps 36:00:00 / 450.00 g / 4 slots, P1 <= 295)
  control P-COST kit +grams fixture (P1 +27.06 g -> kit 450.01 g) -> FAIL (expected FAIL) NEGATIVE CONTROL OK | kit-23 31h 32m 37s / 450.01 g / 4 slots, P1 295 colour changes (caps 36:00:00 / 450.00 g / 4 slots, P1 <= 295)

L2'(c') N7 P1 db98090076dfd7a7 vs candidate P1 c4ae8e63d3b9dfe9
  (c') NLG  dir (-1, 0)                N7 min 0.73360 | candidate-only rays 0, nearest - (>= 0.71360) ok | N7-only rays 0 (INFO)
  (c') NLG  dir (0, -1)                N7 min 1.03621 | candidate-only rays 0, nearest - (>= 1.01621) ok | N7-only rays 0 (INFO)
  (c') NLG  dir (0, 1)                 N7 min 1.19283 | candidate-only rays 0, nearest - (>= 1.17283) ok | N7-only rays 0 (INFO)
  (c') NLG  dir (1, 0)                 N7 min 0.81124 | candidate-only rays 0, nearest - (>= 0.79124) ok | N7-only rays 0 (INFO)
  (c') BR   dir (-1, 0)                N7 min 0.83128 | candidate-only rays 0, nearest - (>= 0.81128) ok | N7-only rays 0 (INFO)
  (c') BR   dir (0, -1)                N7 min 1.13222 | candidate-only rays 0, nearest - (>= 1.11222) ok | N7-only rays 0 (INFO)
  (c') BR   dir (0, 1)                 N7 min 1.15368 | candidate-only rays 0, nearest - (>= 1.13368) ok | N7-only rays 0 (INFO)
  (c') BR   dir (1, 0)                 N7 min 0.79080 | candidate-only rays 0, nearest - (>= 0.77080) ok | N7-only rays 0 (INFO)
  (c') BL   dir (-1, 0)                N7 min 0.84029 | candidate-only rays 0, nearest - (>= 0.82029) ok | N7-only rays 0 (INFO)
  (c') BL   dir (0, -1)                N7 min 1.15545 | candidate-only rays 0, nearest - (>= 1.13545) ok | N7-only rays 0 (INFO)
  (c') BL   dir (0, 1)                 N7 min 1.14099 | candidate-only rays 0, nearest - (>= 1.12099) ok | N7-only rays 0 (INFO)
  (c') BL   dir (1, 0)                 N7 min 0.78977 | candidate-only rays 0, nearest - (>= 0.76977) ok | N7-only rays 0 (INFO)
  (c') peg  dir (-0.966, 0.0, -0.259)  N7 min 4.49400 | candidate-only rays 0, nearest - (>= 4.47400) ok | N7-only rays 0 (INFO)
  (c') peg  dir (0.0, -1.0, 0.0)       N7 min 2.19591 | candidate-only rays 0, nearest - (>= 2.17591) ok | N7-only rays 0 (INFO)
  (c') peg  dir (0.0, 1.0, 0.0)        N7 min 2.18542 | candidate-only rays 0, nearest - (>= 2.16542) ok | N7-only rays 0 (INFO)
  (c') peg  dir (0.683, -0.707, 0.183) N7 min 1.35051 | candidate-only rays 0, nearest - (>= 1.33051) ok | N7-only rays 0 (INFO)
  (c') peg  dir (0.966, 0.0, 0.259)    N7 min 4.47474 | candidate-only rays 0, nearest - (>= 4.45474) ok | N7-only rays 0 (INFO)
L2'(c'): PASS - candidate-only witnesses never nearer than the N7 per-direction minimum - 0.020 (NLG, BR, BL, peg)
  control L2'(c') packed N7 + 0.42 bead on NLG +X NO nan ray: farthest N7 ray used (layer 103 z 19.120 origin [20.4, -0.9]), placed 0.05 nearer than +X min 0.81124: reads 0.76124 -> FAIL (expected FAIL) NEGATIVE CONTROL OK
  (c') NLG* dir (1, 0)                 N7 min 0.81124 | candidate-only rays 1, nearest 0.76124 (>= 0.79124) FAIL | N7-only rays 0 (INFO)
```

Kit-23 totals (measured): 31h 32m 37s / 422.95 g / 4 slots; P1 295 colour changes. The lead's estimate, 31:42:49 / 425.19 g, added the V1b delta to kit-22, which already held R1-F1's P1. The measured figure is kit-21 plus the V1b delta.

## Final deviations
- **P1 parsing.** The kit 3MF carries no model objects. The P1 G-code bytes were therefore read from the kit, and `pnoz_probe.parse` / `l2_probe.read` took their registration from the V1b source slice's `3D/3dmodel.model`. K-BYTES shows the G-code is byte-equal (`work/kit23-P1-view.3mf`).
- **P-NOZ-W control.** It cuts each side to the inner 0.300 band ([yi, yi+0.30]) over X 281.85–282.05, so it reads 0.300 in the barrel layers. The reported minimum is 0.000 because at z 31.96 the inner band is the sealed void. The control still fails by a clear margin.
- **P-NOZ-G window.** The window is X 281.45 to exit − 0.05, as in pnoz_probe. Any gap reaching the X1 window edge counts as open under (i). Condition (iv), single layer, is taken as implied by (ii) and (iii). The enclosed void touches the forward window edge at X 281.45; the lead's forward probe covers that side (0.028 mm² unfilled at X 281.00–281.45).
- **L2′(c′) control.** No NLG +X wall ray in packed N7 is without stock. The control therefore adds the 0.42 bead on the farthest N7 +X ray (layer 103, z 19.12) and treats that ray as unpaired, i.e. sets the N7 reading to NaN. It reads 0.76124 against ≥ 0.79124, a FAIL. The candidate has 0 candidate-only wall rays at every site; the NLG 5 / BR 6 differences are host-land columns, not wall rays.
- **P-COST +grams control.** It is a kit-level fixture at 450.01 g. The old P1 +5.51 g fixture would now pass because the P1 grams sub-cap is retired.
- **Macro boards.** They use the tail critic's renders in `n9/r1/critic/` as delivered (n6_/v1b_*_tip_{rear34,under}.png), because no camera definition file exists. The 5-camera boards reuse `n9/r1/renders` (V1b STLs, published Workbench look).

## Boards (`kit23/boards/`)
- `board_{owner,r07,r05,r02,r01}.png`: photo | N6 P1 | N9 V1b kit-23, with AMS and grey rows.
- `board_macro_{rear34,under}.png`: N6 | V1b, with AMS and grey rows.

## Status
Every builder-side ship condition passes: K-BYTES/B0, P-NOZ-W, P-NOZ-E, P-NOZ-G, P-COST and L2′(c′), each with a NEGATIVE CONTROL OK. Shipping still waits on the critic's L-CRIT and the challenger's independent re-run (§0, §3).
SHA256SUMS: `kit23/SHA256SUMS`.

## N9 final2 (N9-lead-final2.md: SHIP V1b; repack + re-gate on the same P1 bytes)

Kit-23b: `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n9/r1/kit23b/AirbusA380-kit23b.gcode.3mf` sha256 `75e00185511375ba6dd1a07b4d4a47624158af496d9fb7182f2f90977bd1c6a9`; P1 plate gcode `c4ae8e63d3b9dfe9af2e4ea29d44c255cc757726caedb8a99cfb0b05c3965308` (unchanged, no re-slice). Repack = kit-23 members with `Metadata/model_settings.config` restored byte-for-byte from kit-21 (only plater_name fields had differed); every other member copied with its ZipInfo. P1 plate name kept as kit-21 per conductor ("published N6 P1 = tail fallback N6-P1-TF5"), so it now mislabels V1b; flag for a doc fix.

Quoted gate and control lines (`gates/final2_gates.txt`):
```
GATE K-BYTES/B0 full plate records kit-23b 75e00185: P1 gcode = V1b c4ae8e63; P2-P7 gcode+md5+json+slice_info plate XML+model_settings plate XML+filament_sequence+PNGs byte-equal kit-21; project_settings equal; model_settings.config byte-equal kit-21 True: PASS
NEGATIVE CONTROL OK K-BYTES: current kit-23 3a8cd338 -> FAIL on model_settings plater_name of plates [2, 3, 4, 5, 6, 7]
NEGATIVE CONTROL OK K-BYTES: one byte flipped per plate -> FAIL on all 7
GATE P-COST kit-23b: 31:32:37 / 422.95 g / 4 slots (<= 36:00:00 / 450 / 4); P1 changes 279->295 between-T (+16), 280->296 with startup (+16), <= baseline+16: PASS
NEGATIVE CONTROL OK P-COST: +17 fixture (296) -> FAIL; NEGATIVE CONTROL OK 450.01 g fixture -> FAIL
GATE P-NOZ-W kit-23b P1: min deposited wall 0.419989 (z 31.96, side +1) over X 281.45-282.24, 36 layer-sides, >= 0.40: PASS
GATE P-NOZ-E kit-23b P1: barrel-connected component (spans X 281.45 and 282.24) reach finite 36/36, min 282.4496 (z 34.00, side -1) >= 282.40: PASS
GATE P-NOZ-G kit-23b P1: full section X 281.40-282.45 unclipped, MIC tol 0.00005; exit band (centre <= 0.35 from exit) max 0.1092 at z 33.64 (X 282.395, Y -1.077) <= 0.12; barrel max non-void 0.0913 <= 0.10; over-limit gaps 1, all enclosed (i)-(iv): [(np.float64(31.96), 0.6078, True)]: PASS
NEGATIVE CONTROL OK P-NOZ-W: z 33.04 wall beads narrowed to 0.30 over X 281.85-282.05 -> 0.300005 < 0.40 FAIL
NEGATIVE CONTROL OK P-NOZ-E detached tip: z 33.04 stock X 282.30-282.36 removed -> connected reach [282.3, 282.3] (raw [282.4555, 282.4557]) < 282.40 FAIL
NEGATIVE CONTROL OK P-NOZ-E fleck fixture: clip 282.30 + two 0.02x0.02 flecks -> connected [282.3, 282.3] (raw [282.425, 282.425]) FAIL
NEGATIVE CONTROL OK P-NOZ-E empty side: z 33.04 +Y stock deleted -> reach None -> finite 35/36 FAIL (not skipped)
NEGATIVE CONTROL OK P-NOZ-G control G: z 32.32 outer -Y bead (w 0.356) cut at X >= 282.25 -> gap 0.2000 at X 282.350 (band True) > 0.12 FAIL; W 0.6862 (pass True), E [282.4501, 282.4501] (pass True) -> isolated to G
NEGATIVE CONTROL OK P-NOZ-G enclosure branch (challenger skin-opening): z 31.96 stock X 281.60-281.90 +Y removed -> [(0.6079, False)] not enclosed FAIL
GATE L2'(c') seated-gap kit-23b vs N7: lateral+shoulder+peg: PASS
  NLG shoulder passes True
  BR shoulder passes True
  BL shoulder passes True
NEGATIVE CONTROL OK L2'(c') BR +X binding control: layer z 8.560165, capsule 0.420x0.070 at (np.float64(148.949589), np.float64(10.785143)) on packed N7; 3 truly unpaired rays (N7 baseline empty: True), min seated gap 0.034437 < limit 0.064437 (N7_ref 0.084437 - 0.020) -> FAIL by 0.030000; paired minima drift 0.0; host-axis reading 0.739589 vs axis limit 0.770799 (axis metric fails)
NEGATIVE CONTROL OK L2'(c') BR -X metric check: layer z 8.560165, capsule 0.420x0.070 at (np.float64(146.975847), np.float64(11.299428)) on packed N7; 3 truly unpaired rays (N7 baseline empty: True), min seated gap -0.043525 < limit 0.073759 (N7_ref 0.093759 - 0.020) -> FAIL by 0.117284; paired minima drift 0.0; host-axis reading 0.814153 vs axis limit 0.811283 (axis metric passes)
INFO L2'(c') specimen: NLG +Z shoulder 5 candidate-only columns seated gap +0.115165 vs N7 min -0.004835 (limit -0.024835) PASS; BR 6 lost columns INFO (+0.302780); BL none; 1057/1057 peg IDs finite both; lateral rays NLG/BR/BL/peg: 0 candidate-only, 0 lost.
INFO P-COL''/BORE/SUP/ISO'/PORT: kit-23b P1 member is byte-identical (sha256 c4ae8e63...) to slice/v1b P1 on which these gates passed (data/n9-v1b-gates-deposited.txt); not re-run.
```

Deviations / notes:
- Control G 'outer −Y bead' = wall segments at Z 32.32 whose centreline Y < −0.765 (midway between the two 0.356 bead centrelines −0.93/−0.60) clipped at X ≥ 282.25; reads 0.2000 at X 282.350 as the lead measured; W 0.6862 and E 282.4501 still pass.
- L2′ BR −X metric check: the ruled ray (Y 11.299428) reads seated 0.070889 < 0.073759 as ruled; the capsule also creates a neighbour ray reading −0.043525, quoted as the min.
- P-COL″/BORE/SUP/ISO′/PORT not re-run: kit-23b P1 member is byte-identical to the slice on which they passed.
- Staged: kit-23b → publish/AirbusA380/AirbusA380.gcode.3mf; data/n9-final2-*; scripts/n9/{kit23b_repack,n9f2_gates,n9f2_l2ctl,n9_final_probe}.py; STAGED.md regenerated (87 files).
