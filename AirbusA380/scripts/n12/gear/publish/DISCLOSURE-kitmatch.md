# N12 disclosure: what the blend is built from (for README / REVIEW)

Every object in the N12 AirbusA380.blend comes from the kit's print STL (stl-dir), rigidly registered into the body frame. The same
was true from N11 on.

- `scripts/n12/gear/publish/kit_rows.py` does the registration.
- `scripts/n12/gear/publish/kit-rows.txt` holds the deviation of each part from its body-frame reference.
- `kit-match.txt` holds KIT-MATCH, run on the exact kit or print set with its negative controls.

What the N12 release blend is built from: the release kit `kit-n12.gcode.3mf` sha256 `e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0`
(`manifest.json` -> `kit`); all 9 kit plates were matched to their source G-code before the build:

- **Airframe, P1F / P1A / P2.** Byte-identical to kit-b18 (BYTE-ID PASS; `n11/air/a3/stl-b18`, through `kit-b18-handoff.txt`).
- **P3 nacelles.** The N12 charcoal-starter P3 `6f5341ca1eea` (9:19:33 / 127.13 g / 233 changes; P3 cap raised to 9:25 / 128.0 g / 235 by
  amend 1 A1.1). All four starters are charcoal in the blend: 0 white starter pixels at engine-ams and its starboard mirror (N11 control 833 / 831 white).
- **C1 fit and pivot coupons.** The N12 rebuild `34a4aae2afad` carrying the r8 pads (amend 1 A1.3; C1-MATCH v2 run by the challenger, PASS).
- **Gear.**
  - G1W: the kit-b18 bytes (the e1 plate 1 gcode is the same file).
  - G1A: the N12 e1 `sliced.3mf` plate 2, i.e. the r8 alloy bogie pads.
  - P0: the N12 e1 proof plate, which is not a display object.
  - The Stand bogies hang at the deposited hangs (front-low, world W +7.84 / +7.85, B +2.11 / +2.14 at the settled 9.859 deg).
- **Stand.** Stand s4a (Stand-1 of `n12/air/s4/s4a/sliced.3mf`), the plate packed in the kit.

The parts where the print differs from the display reference are the same 8 rows as in N11, and the blend takes the print:

- the engine intake plug on nacelle −1, ×4;
- the outer-pylon tops on Out-3, ×2;
- the wing gear-socket rim on Wing-L / R.

## N11 text (unchanged): N10 display parts vs the printed parts

N10's published blend and renders used display parts that differ from the print in three places:

- display nacelles without the printed intake plug (9.8 × 16.4 mm, 7.3 mm proud);
- outer pylon tops 3.44 mm lower than printed;
- no wing gear-socket rim (≤ 0.55 mm).

The N11 renders show the printed parts.

Measured (n11/publish/kitmatch-classify.md, body frame, 24 owner cameras):

- **Engine intake plug, nacelle −1 ×4 (GP7270-InL/InR/OutL/OutR-1).** The print carries a Ø9.77 × 16.36 mm plug in the intake.
  - Its front face is 0.10 mm ahead of the lip (x 111.10 vs 111.20).
  - It stands 6.5–7.3 mm proud of the display intake surface (max 7.26).
  - Each plug adds +229.5 mm³ and 656.1 mm².
  - It is visible in 598–1192 px per nacelle.
- **Outer pylons, Out-3 ×2 (GP7270-OutL/OutR-3).** The printed tops are 3.44 mm taller than the display pylons (z 30.99 → 34.43).
  - Each adds +46.4 mm³.
  - They are visible in 34694 px (port) and 675 px (starboard).
- **Wing gear socket, Wing-L/R.** The print has the WL/WR leg-upper socket, 1.22 × 1.22 × 4.53 mm, ≤ 0.55 mm off the display skin.
  - The rim shows in 8 px on Wing-L and 0 px on Wing-R.
