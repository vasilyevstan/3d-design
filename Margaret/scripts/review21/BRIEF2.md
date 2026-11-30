# Margaret rev 21 — round 2 (built, sliced, audited)

Round 1 adopted: separate glue-on strut (no hull reprint); blades 0.9 mm horizontal; Grok's bore/wall fixes.

Built (prop_v7.py on build v7q; hull, plates 1-4 and stand byte-identical in time/grams):
- Prop D 8.0, 3 helicoidal blades pitch 21, hub D 4.0 x 3.0, through bore D 2.2 (1.75 filament axle).
- Spinner D 3.8 x 3.0, blind bore D 1.85 x 2.2 deep (press + CA on the axle tip).
- Strut: boss D 4.0 x 5.6, blind TEARDROP bore D 2.0 x 4.8 (roof away from the bed), shaft D 1.8, web 0.9 thick,
  saddle pad 0.6 thick x 2.4 wide on a plane fitted to the hull bottom (max gap 0.11 mm), x -66.8 .. -52.3.
- Axle: 10 mm filament, 4.8 in the boss, 3.0 hub + 0.4 end play, 1.8 into the spinner (0.4 margin).
- Clearances: prop tip to hull 1.36 (swept 360 deg); spinner to rudder 1.47; prop to rudder at +/-20 deg 1.47/1.88,
  +/-35 deg 1.74/2.36; strut to rudder 6.8; no strut vertex above the hull skin.
- Stand: lift 3 + slide 27 + lift-off path, 0 penetrations (999,812 vertex checks incl. prop parts); prop closest
  approach to the stand 1.90 mm at the end of the slide; stand unchanged.
- All 6 STLs (assembled + bed) re-import manifold. Plate 5: filament 5 black #1E1E1E (remap to navy at send if
  no black), strut + 2 props + 2 spinners, no supports, 2 min 44 s, 0.26 g; G-code: blades have walls on every
  layer to 2.6 mm; zero extrusion inside both bores.
- Hydro: +0.19 g onboard at x -63; lead 75 -> 74 balls; trim 0.08 -> 0.04 deg bow down; GM 15.97 -> 15.90 mm.

Images: files/diag7/v7q/Margaret-propeller.png (sheet), prop_q.png, prop_side.png, prop_aft.png, plate_5.png.

Question: anything MATERIAL left (fit, print, strength, looks, seaworthiness)? Reply <= 200 words: verdict
(accept / accept-with-changes / reject) + at most 2 concrete changes with numbers. Do not edit files.
