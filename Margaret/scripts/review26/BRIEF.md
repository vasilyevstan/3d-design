# Rev 26 brief: is the deck too thin?

## Owner's words

"the upper body of the boat the deck seems thin and fragile check it and consider if needs to be changed"

## Measured on v7t

The thickness measurement (`review26/thick.py`) casts a ray from every exterior face inward. It merges all four colour parts, so teak and ink inlays count as part of the deck.

| Region | Typical thickness | Area under 0.85 mm |
|---|---|---|
| Deck and coachroof (face normal z > 0.6) | 0.80 mm (25th percentile 0.798, median 0.90) | 42 % |
| Topsides (vertical) | median 0.93 mm (25th percentile 0.85) | 33 % |

Design values in `build_v7.py`:
- `DECK = 0.8`: the cavity loft sits 0.8 mm below the deck surface.
- `WALL = 0.85` for the topsides.
- The coachroof cavity is offset 0.9 mm.
- Cockpit soles come from the keep boxes `z0 - 0.9`.
- `BOTTOM_WALL = 1.2` was raised in rev 13, because 0.85 printed "thin and flexible".

Vertical stacks (z, part):
- **Foredeck, x 50 and x 70:** 0.35 mm white under 0.45 mm teak, 0.80 mm in total.
- **Aft cockpit sole, x −80, y 10:** 0.45 mm white under 0.45 mm ink, 0.90 mm in total.

Free spans of thin skin (ceiling more than 4 mm above the seam, skin under 1.3 mm):

| Area | Free span |
|---|---|
| Foredeck | about 27 mm across at x 50; 21 mm at x 70 |
| Aft cockpit sole | about 41 mm at x −80 |
| Side decks | 8 mm (x −40..20); the coachroof side walls bound them |
| Coachroof crown | 1.5–2.6 mm thick at the centreline (hatch and window frames) |

Slicing: 0.16 mm layers, top shell 6 layers / 1.0 mm. So a 0.8 deck is 5 solid layers. Plate 1 prints the upper hull upright with the seam on the bed and normal supports under the deck. Until it is glued to the lower hull it is an open "lid".

Rough plate estimate (clamped round panel, PLA E 3.5 GPa) for the foredeck panel, a = 13.5 mm, t = 0.8:

| Load | Deflection | Stress |
|---|---|---|
| 5 N press | 0.11 mm | about 13 MPa |
| 20 N thumb press | — | about 50 MPa (printed PLA about 45–55 MPa) |

So a firm thumb press can crack it. The cockpit sole (a = 20) is worse.

## Mass and stability levers

From `hydro_check.json` (v7t):
- Lead needed for the design waterline: 11.71 g (74 balls).
- G z −3.32; GM 15.7 mm; AVS 131°; total 64.0 g.
- Each gram added to the deck replaces 1 g of lead at z ≈ −52. G rises about 1.0 mm per gram, and GM falls about 1 mm per gram.

## Proposal

### P1: flat deck 0.8 → 1.12 mm (`DECK = 1.12`, 7 layers)

- Effect: stiffness ×2.74 (t³), stress ×0.51 (t²). The white under the teak grows from 0.35 to 0.67 mm.
- Cost (estimated from about 4,900 mm² of 0.8 mm deck): about +1.6 cm³, about +2.0 g. Lead drops to about 9.7 g (about 61 balls) and GM to about 13.6 mm.

### P2: cockpit soles 0.9 → 1.12 mm

Keep boxes `z0 − 1.12` (the walls keep 0.9). Cost about +0.3 g.

### Kept as they are, with reasons

- **Topsides 0.85:** vertical, two perimeters, loaded in-plane. The bottom was the panel that flexed.
- **Coachroof 0.9:** a curved closed box whose crown is already 1.5–2.6 mm with the hatch and window frames.

### Alternatives considered

- **(a) `DECK = 0.96`** (6 layers): stress ×0.69, stiffness ×1.7, about +1.0 g.
- **(b) Keep 0.8 and add under-deck beams** (0.8 × 2.5 mm: 3 transverse under the foredeck, 2 under the sole), about +0.4 g. These hang in the cavity: they need support while printing upright and make support removal fiddly inside the lid.
- **(c) `DECK = 1.2`** (like the bottom): about +2.5 g, about 58 balls.

### Checks after building

- Rudder bore and counterbore (the sole/passage around x −77.8), mast tube, lugs, rail pockets, cleats and hatch lenses all still fit (`check_v7`).
- Name gates.
- Plate 1 slice: time, supports, mass.
- Hydro and stability: lead, trim, GM, AVS.
- Re-measure thickness.

## Question to reviewers

Is P1 + P2 at 1.12 the right call, or (a), (b) or (c)? Name concrete failures with numbers.
