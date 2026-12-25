# N12 disclosure: what the blend is built from (for README / REVIEW)

Corrected by the conductor after staging: the staged text says the print differs from the display reference in "the same 8 rows
as in N11"; KIT-ROWS (`scripts/n12/gear/publish/kit-rows.txt`) lists 12, because the four charcoal GP7270-<E>-2 parts now carry the
starter. The gear builder's staging manifest (`SHA256SUMS-staged`) lists the staged text; `data/n12/publish-manifest.sha256` lists
this file.

Every object in the N12 AirbusA380.blend comes from the kit's print STL, rigidly registered into the body frame. The same was true
from N11 on.

- `scripts/n12/gear/publish/kit_rows.py` does the registration.
- `scripts/n12/gear/publish/kit-rows.txt` holds the deviation of each part from its body-frame reference.
- `kit-match.txt` holds KIT-MATCH, run on the exact kit with its negative controls: 115/115 objects, 11/11 controls fail.

What the final N12 blend (`cee0dadf…`) is built from: kit-n12 `e62fb58e…`, through the kit-mode print set
`printset/kit-n12-e62fb58e` (every plate taken from exactly the kit's plate sources; KIT-PLATES 9/9).

- **Airframe, P1F / P1A / P2.** Byte-identical to kit-b18 (BYTE-ID).
- **P3 nacelles.** The N12 charcoal-starter P3 (`6f5341ca…`). Each spinner-tip starter (Ø1.455 × 2.600) is part of the charcoal
  GP7270-<E>-2 part; G-STARTER reads 0 white starter pixels at the engine camera and its starboard mirror (charcoal 832 / 828 px;
  the N11 blend reads 833 / 831 white). See `views/n12/engine-ams-N11-vs-N12.png`.
- **Gear.**
  - G1W: the e1 plate 1 G-code, byte-identical to kit-b18.
  - G1A: the e1 plate 2, with the r8 front-low stop pads.
  - C1 (`34a4aae2…`) and P0 (`bdb49cff…`): N12 coupons and proof plate, not display objects.
  - On the Stand scene the bogies hang at the deposited hangs, front-low: world WR +7.84°, WL +7.85°, BR +2.11°, BL +2.14°.
- **Stand.** Stand-1 of `n12/air/s4/s4a/sliced.3mf` (10°), at the settled pitch 9.859°.

Parts where the print differs from the N10 display reference (the blend takes the print):

- the outer-pylon tops on Out-3, ×2 (3.44 mm taller than the N10 display pylons);
- the wing gear-socket rim on Wing-L / R (≤ 0.55 mm, 8 px / 0 px);
- the nacelle −1 and −2 parts, ×4: N12 moves the starter from the white −1 part into the charcoal −2 part (12 rows in all, N11: 8).
