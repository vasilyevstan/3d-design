# N11 disclosure: N10 display parts vs the printed parts (for README / REVIEW)

N10's published blend/renders used display nacelles without the printed intake plug (9.8×16.4 mm, 7.3 mm proud), outer pylon tops 3.44 mm lower than printed, and the wing gear-socket rim (≤ 0.55); the N11 renders show the printed parts.

Measured (n11/publish/kitmatch-classify.md, body frame, 24 owner cameras):

- **Engine intake plug, nacelle −1 ×4 (GP7270-InL/InR/OutL/OutR-1).** The print carries a Ø9.77 × 16.36 mm plug in the intake. Its front face is 0.10 mm ahead of the lip (x 111.10 vs 111.20) and 6.5–7.3 mm proud of the display intake surface (max 7.26). Each plug adds +229.5 mm³ and 656.1 mm². It is visible in 598–1192 px per nacelle.
- **Outer pylons, Out-3 ×2 (GP7270-OutL/OutR-3).** The printed tops are 3.44 mm taller than the display pylons (z 30.99 → 34.43), +46.4 mm³ each, visible in 34694 px (port) and 675 px (starboard).
- **Wing gear socket, Wing-L/R.** The print has the WL/WR leg-upper socket, 1.22 × 1.22 × 4.53 mm, ≤ 0.55 mm off the display skin. The rim shows in 8 px on Wing-L and 0 px on Wing-R.

From N11 on, every object in AirbusA380.blend comes from the kit's print STL (stl-dir), rigidly registered into the body frame:

- `scripts/n11/gear/publish/kit_rows.py` does the registration.
- `scripts/n11/gear/publish/kit-rows.txt` holds the per-part deviation from the body-frame reference.
- `kit-match.txt` holds KIT-MATCH, which runs on the exact final kit with its negative controls.
