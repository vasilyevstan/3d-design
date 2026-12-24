# B14h escalation: G-INSTALL predicted FAIL below ZL (key tongue), independent of r9e

Reader: work/g_install.py (complete packed P5 N-leg, both tools, vs all packed P1F stock, straight 8.5 deg, step 0.02, axial slab overlap).
Run: a3/inst/I-f137-r9d-8p5.{log,json} = f137 host (dda1d89399ab) + r9d male (kit-b15F P5 280bbf7bafce).

1. Tenon band t 0..4.4: FAIL as expected for the vertical r9d tenon in the 8.5 deg void (seated 53 pairs, 1.269 mm2). r9e fixes this band (it shears the tenon above ZL).
2. Band t 5.32..6.88: FAIL that r9e does NOT touch (both parts are below ZL 19.935, unchanged in f137 and r9e):
   - worst t 6.04: 0.30960 mm2 at body (27.86712, -0.00221, 13.27521); male slab top 19.365 (seated) vs host slab 13.2752.
   - host feature = centreline key tongue: outer wall loop at Y +-0.23, nose X 27.93, aft to X >= 28.44, Z ~13.16..13.64 (probe work/probe_band.py).
   - mechanism: the key is vertical; the leg groove that rides it is vertical; on the 8.5 deg path the groove end (leg Z 19.0..19.85) shifts -X by 0.80..1.02 and lands on the key nose.
   - Same band on b15F (K1v-b15F-8p5): t 5.32..6.88, 0.29850 at t 6.12 -> identical cause; same host feature as the challenger's 0 deg witness (28.012, 0.006, 13.635).
3. Prediction: G-INSTALL(f137 + r9e) = FAIL at t ~5.3..6.9 unless the key tongue below ZL (or the leg groove end) is changed, or F1.
Options for the lead (not taken): (A) shear/trim the key tongue nose along 8.5 deg (host, Z 13..14); (B) gear: open the leg groove fore end by >= 1.05 + 0.02; (C) F1 near-vertical path.
