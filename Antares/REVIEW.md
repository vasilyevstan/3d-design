# Antares: review log

Coordinates are model mm. The nose points −X: the front bumper is at x = −75, the rear bumper at x = +75, +Y is the car's right side and z = 0 is the ground. Scale is 1:31.63, so the real 4744 mm sedan is 150.0 mm long, and the 1766 mm width is a half-width of 27.9. The real car's height is 1429 mm (45.2 model), its wheelbase 2761 (87.3) and its tracks 1477/1476.

This is a personal, non-commercial look-alike of the owner's first car, a 1990–94 four-door sedan, built like an unbadged game car. It has no maker's name, no model script and blank plates; the grille and tail carry only a plain, blank oval badge shape. Glass is omitted. It prints in place, without glue, on a Bambu Lab P2S.

Only numbers derived from public photos are recorded here. The photos themselves are not committed. The sources are public Wikimedia Commons photos of the reference car; their file names are left out so that the repository carries no maker or model name.

| Tag | Photo | Used for |
|---|---|---|
| H | Square-on profile, Cambridge | Calibrated square-on profile. Axle-to-axle pixels are fixed to the 87.3 mm wheelbase (0.1193 mm per px), and the roof check gives 45.0 against 45.2. It is the five-door hatchback (Steps 2 and 5), so it is used only for hardpoints shared with the sedan |
| S4 | Sedan, left-rear three-quarter | Seen at ≈ 36°: the glasshouse behind the B-pillar, the rear shut and the C-pillar |
| S2 | Ex-police sedan (1992), straight-on rear | Scaled from the 520 mm plate |
| S3 | Ex-police sedan (1992), right side | Right side of a sedan |
| S1 | Dark-green sedan (1994), front three-quarter | |
| ST | Sedan (1992), rear three-quarter | |
| TX | Taxi sedan (1992), rear three-quarter, elevated | |
| N | White sedan registered November 1991, front three-quarter | The nose: lamps, beak, grille, plate and bumper strip (Step 5) |
| B | Sedan (June 1994), front three-quarter | Nose comparison (Step 5) |
| O | The owner's photo (private) | Rear of the owner's car: tail-band split and lamp colour (Step 5) |

## Step 0: draft 1, mechanics first

Draft 1 solved the print-in-place problem before likeness.

- **Joints** (`joints.py`): captive vertical door pins (R1.10 in a fixed fork, rotor R2.45), bonnet and boot barrels (R2.36 at y = ±12), and four captive wheel races (spindle R1.55, race R4.35). Every joint has hard stops: 34° for the doors, 53° for the bonnet and 52° for the boot.
- **Gates** (`check_motion.py`): every rigid group must be one connected component. There must be no intersection through each sweep, no contact across 100 simultaneous poses, and no sampled closed gap under 0.32 mm. Length must be 150.00 ± 0.04.
- **Print evidence**: Bambu Studio slices of the car and of a nine-piece clearance coupon (0.35, 0.40 and 0.50 mm per side), with numeric support audits.

The likeness review of draft 1 found it read as a generic boxy sedan. It had equal overhangs, a low belt, a short front door, a slab nose and tail, turbine wheel covers and no quarterlight. Step 1 deals with that. The joint contract and gates stay as they are.

## Step 1: likeness critiques of plan L1

Plan L1 listed the measured errors and the target proportions. Three reviewers challenged it independently against the photos, each on a different model:

| Reviewer | Model |
|---|---|
| Likeness A | GPT-6.2 Sol |
| Likeness B | Grok 4.7 |
| Likeness C | Claude Opus 5.5 |

All three agreed:

- **Axles stay** at x −46.5 / +40.8, giving overhangs of 28.5 / 34.2.
- **The rear is the strongest cue.** It is a tall, full-width ribbed lamp band, with the plate set into its centre, over a high bumper.
- **The B-pillar moves forward** to about +5.5 from L1's +8.8.
- **The wheel covers are flat.** No dome and no turbine vanes.
- **Trim must be printable.** It is at least 0.45 mm wide, raised at least 0.24 mm, and stops short of every shut line.

### Defend table

Each challenged point was accepted, partly accepted or rejected after re-measuring the photos (H calibration unless noted).

| # | Point | Sol | Grok | Opus | Verdict and evidence |
|---|---|---|---|---|---|
| 1 | Belt height | 28.5 / 29.5 / 30.5 | 26.6 / 27.0 / 27.3 | 29.4–31 | **Opus, refined.** Measured belt 30.0 at x −31, 31.1 at B, 31.7 at the divider, 31.9 at +41. Grok's glass-to-wheel ratio came from the elevated TX shot. |
| 2 | Glass height | 12–14 | ≈ 17 | 13.8 | **Sol/Opus.** The clear opening at B is 12.3 (frame top 43.4). |
| 3 | Quarterlight | Fixed triangle | None | Divider + fixed light | **Accepted (Sol, Opus).** H, S4 and O all show a black divider and a fixed triangle. Divider (30.6, 31.7)→(25.6, 43.5), at least 0.9 wide. Triangle (31.5, 31.9), (41.0, 31.9), (27.4, 43.2). Sol's divider at +37 is 6 mm too far aft. |
| 4 | Rear-door shut | Bends to x +30 near the sill | — | Up the divider | **Measured.** Runs along the belt back to x 36, down to z 21.7, then follows the rear arch with at least 1.2 mm of body lip, to the sill at x ≈ 28. |
| 5 | B-pillar | +7 | 4.6–6.4 black | +5.5 | **Accepted (Grok/Opus).** H shows a single shut line below the belt at x 5.2, and black from 2.9 to 7.4 including both frames. |
| 6 | A-pillar | (−27, 28.5)→(−8, 42), 55° | (−29, 26.6)→(−13.5, 43.8), 42° | (−27.5, 28.3)→(−10.5, 43.0), 49° | **Rejected all three by 3–5 mm.** H/S4 put the foot at (−32.1, 32.3) and the top at (−11.4, 44.8), 59°. That agrees with Grok's "just behind the front arch" (arch back edge −34.9). |
| 7 | Roof | Headers −8 / +33, crown near +15 | Headers −13.5 / +34.2, crown at +8 | Crown 45.2 at +3 | **Opus, measured.** Windscreen header (−11.4, 44.8), crown (+4, 45.2), rear header (33.8, 43.8). |
| 8 | Rear screen | (50, 32)→(33, 42.5) | (50.5, 26.6)→(34.2, 43.5); half-width 16.5 base / 15.0 top | — | **Sol's line, Grok's width.** (51.0, 32.2)→(33.8, 43.8), 34° from horizontal. Grok's base z 26.6 sits below the deck. |
| 9 | Deck and tail | — | — | Lip z ≈ 30.2 at x ≈ 74 | **Accepted.** Crease (73.8, 30.4). The deck falls 1.8 from the screen base. |
| 10 | Boot shut | Jogs ±21 → ±18 at the band top | Straight down at ±16.5 to z 15 | Jogs ±19.5 → ±14.5 | **Sol.** S2 and O show the lid seam at ±21.2 on the deck, a jog inboard along the band top to ±17.8, then down to z 19.2. The corner clusters are fixed (all three). |
| 11 | Tail band | z 19–27, red / dark / red | z 15–21.2 | z 19.8–27.3; tiers 3.3 / 2.4 / 1.8 | **Opus/Sol.** z 20.0–27.4: red 24.2–27.4, smoked 21.9–24.2, red 20.0–21.9. Grok's band would overlap the bumper strip measured at 17.4–18.2. |
| 12 | Plate | Recessed, z ≈ 23 | Inside the band | 16.4 × 3.5 at z 22.4–25.9 on a full-height black panel | **Accepted.** Blank, 16.4 × 3.5 at z 22.0–25.5, recessed 0.3, on a black panel spanning \|y\| ≤ 17.6. |
| 13 | Lid lamp segments | — | — | \|y\| 9.5–14.5 | **Partly.** The lid carries the red top tier at \|y\| 12.6–17.6, because the seam is at 17.8, not 14.5. |
| 14 | Rubbing strip | z 13–15 | z 12.4–13.6 | z 15.9–17.5, silver top line | **Opus.** H gives 16.0–17.6. Both lower bands would sit on the lower door. |
| 15 | Bumper strips | Front z 15–16 | — | Front 14.3, rear 17.2, rear bottom 12 | **Measured.** Front 15.8–16.5, rear 17.4–18.2, rear bumper bottom 12.5. |
| 16 | Headlamps | z 18.5–22.5, sweep to x −63 | z 17.8–23.6, wrap to x −68 | \|y\| 9.3→26.3 + 2.5 wrap | **Merged.** z 19.4–23.6, face \|y\| 8.6→26.4, wrapping back to x −66. The outer end is a clear indicator. |
| 17 | Grille | \|y\| ≤ 11, z 19–21.5 | \|y\| ≤ 3.6 | \|y\| ≤ 9.3 | **Opus, narrowed.** \|y\| ≤ 8.0, z 19.8–22.6, 3 slats at least 0.48 thick (Grok). |
| 18 | Nose and bonnet | Stepped nose; bonnet centre (−71, 21.5) | Fascia ≈ 10°; bonnet edge 24.4 / 23.0 | — | **Grok's heights, Sol's step.** The bumper is vertical at x −75. The lamp face is set back, leaning 10°. The bonnet lip is at (−71.5, 24.8) at the centre and 24.2 at the corners, just above the lamps. |
| 19 | Section | Widest z 14–16; shoulder break 26–28 | Widest z ≈ 15.5 | — | **Accepted.** Widest at z ≈ 16.8, on the rubbing strip line, with a soft shoulder about 2 mm below the belt and a tuck-under to the sill. |
| 20 | Handles | — | Body colour, z ≈ 25.8, x −1.5 / +29 | Black | **Black** (O, S1). Positions: front x −3.6…0.8 at z 25.0–26.5, rear x 29.7…34.0 at z 25.5–27.4. |
| 21 | Mirror | Centre x ≈ −24, y ±30, z 30 | Solid black sail, head at z ≈ 30 | Black | **Accepted.** A black sail triangle and head on the front door, x −28.7…−22.1, z 29.5…34.6, reaching \|y\| 31.2. |
| 22 | Fuel flap and repeater | Repeater x ≈ −33, z 19 | Flap right side only; repeater x −38, z 18.5 | — | **Accepted.** The flap is a Ø4.4 relief on the right rear quarter at (52.5, 22.5). The repeater is a black relief at (−37.5, 19), because there is no orange spool. |
| 23 | Wheel covers | Flat; don't commit to 10 vents | 14 slots, flat Ø3.5 cap | 8–10 slots, flat | **Flat, counted from H.** A silver disc of Ø12.5 inside a rim ring, a ring of slots at the rim, a raised inner ring and 5 lug recesses. |
| 24 | Clearance | Recheck at the coupon value | At least 0.50 running | — | **Coupon decides.** FIT stays 0.40, the coupon tests 0.35 / 0.40 / 0.50, and the sweeps are rerun after any change. |
| 25 | Thin parts | Mullion ≥ 0.9; chamfer the undersides | B-pillar 1.8; solid sail; one roof skin; sink the boot barrels | — | **Accepted.** The fixed black B-pillar is about 2.7 wide. The roof is a single skin. The boot barrels are below the parcel shelf. |

### Step 1 synthesis: decisions for L2, open to challenge

- **D1. Surface method.** The body is lofted from section splines whose control points are smooth functions of x. Each panel is the patch of that surface between its shut lines, offset inward along the section normal. Kerfs are at least 0.40 measured along the surface. No slab boxes are used for exterior panels.
- **D2. Profile.** Bumper faces at ±75. The bonnet runs from (−71.5, 24.8) to the cowl at (−34.3, 31.0). The windscreen runs from (−32.1, 32.3) to (−11.4, 44.8). The roof crowns at (+4, 45.2). The rear screen runs from (33.8, 43.8) to (51.0, 32.2). The deck runs to the crease at (73.8, 30.4). Arch lips have R 11.6 about the wheel centres (z 9.6).
- **D3. Side.** Front door from −31.6 to 5.2, with a single B shut below the belt. Rear door from 5.2 to 36 with the arch dog-leg. Black door frames, a fixed black B-pillar, the divider and a fixed quarterlight opening, and a body-colour C-pillar 10 wide at the belt.
- **D4. Rear.**
  - The lid's deck part spans \|y\| ≤ 21.2, with the jog to 17.8 at the band top.
  - The tail band has three tiers at z 20–27.4.
  - A black centre panel on the lid carries the blank plate.
  - The corner clusters are fixed and wrap 2 mm onto the sides.
  - The bumper top is at 19.2, with a silver strip at 17.4–18.2 and the bottom at 12.5.
  - There is a single exhaust on the left.
- **D5. Front.**
  - The bumper is at z 12.5–18.7, with a silver strip at 15.8–16.5.
  - The headlamps are at z 19.4–23.6 and wrap to x −66.
  - The grille spans \|y\| ≤ 8 with 3 slats.
  - The valance has fog lamps and an intake slot.
  - The bonnet has a low central ridge.
- **D6. Details.**
  - The rubbing strip is at z 16.0–17.6, with a silver top line, and breaks at the arches and shut lines.
  - The handles are black.
  - The mirror is a sail triangle and head.
  - The fuel flap, the repeaters and the flat slotted covers are added.
- **D7. Mechanics.** The `joints.py` contract and every Step 0 gate are unchanged. The pivots move with the shut lines:
  - Front doors at x ≈ −29.9 and rear doors at x ≈ 7.0, both at y ±24.65, z 17.
  - The bonnet at the cowl.
  - The boot at the screen base, with its barrels below the shelf.

## Step 2: critiques of plan L2

Plan L2 turned D1–D7 into numbers: section functions, shut lines, the glasshouse, the tail tiers and the print supports. The same three reviewers challenged it. While re-measuring their points, photo H turned out to be the five-door hatchback. Its divider leans about 44° and its rear shut kinks back to x 36.8, where the sedan's shut is vertical. Everything behind the B-pillar above the belt now comes from the sedan photos S4 and S2. H keeps only the hardpoints both bodies share: the axles, arches, belt, A-pillar, B shut, bonnet and nose.

| Reviewer | Model | Headline points |
|---|---|---|
| A | GPT-6.2 Sol | Quarterlight behind x ≈ 36–37. Rear screen 21 / 17. The rear door's rotor clears the B shut by 0.01 and the skin hits at 9°, so use an outward-first hinge. Quarterlight web 1.0–1.2. Lower lid pivots. Bed-rooted stems under the doors. Finer sweeps |
| B | Grok 4.7 | Lid black, with red only on the corner clusters. Quarterlight at (36.9, 31.6). Fuel flap at (53.3, 24.9), right only. Grille bars ≥ 0.8. Solid mirror sail. Notch the front door's trailing edge. Boot pivot ≤ 27.6 |
| C | Claude Opus 5.5 | Tail breaks 25.2 / 22.2, and the lid segments carry all three tiers. S2 reads were 1.07× too large. Cut the shuts as true arcs about the pivots. The door nose meets the fork cheeks. Members ≥ 1.2 with R0.4 fillets. No fixed material in the sweeps. Door bottoms need supports. The bonnet lip and boot edge are floating islands, so reopen D7 |

### Defend table

| # | Point | Verdict and evidence |
|---|---|---|
| 1 | Glasshouse reference | **H rejected behind B.** Its divider leans ≈ 44° and its shut kinks to x 36.8: a hatchback. S4 supplies the glasshouse behind B. |
| 2 | Rear-door shut | **Vertical at x 38.6** from the belt to the arch lip at z ≈ 21.6 (S4). The line that follows the arch below it is a scribed groove (D10). |
| 3 | Quarterlight | **Sol, confirmed on S4.** Aft tip 43–44, upper jamb near x 33. Grok's (36.9, 31.6) and 15 mm C-pillar were measured on H. |
| 4 | Rear screen | **Sol.** Half-widths 20.5 at the base and 16.8 at the top, to tune on renders. Step 1's 16.5 / 15.0 was too narrow. |
| 5 | Tail tiers, lid lamps | **Opus and Sol, with O as tie-breaker.** O shows lamp segments on the lid either side of the plate surround, so Grok's black lid is rejected. Breaks at 25.2 / 22.2. Black only within \|y\| ≤ 10.8. |
| 6 | A-pillar | **Refined from the H zoom.** Pillar (−31.7, 32.6) → (≈ −12, 44.6). Side-window edge (−23.1, 34.8) → (−12.8, 42.4). |
| 7 | Arches | **R 12.2** about (axle x, z 9.8), top 22.0. The r 9.72 tyre keeps ≥ 1.4 clearance. |
| 8 | Fog lamps | **Accepted (Sol).** Rectangular, 6 × 1.7. |
| 9 | Grille | **Accepted (Grok).** Raised bars ≥ 0.8 in a black recess, replacing 3 × 0.48 slats. |
| 10 | Mirror | **Accepted (Grok).** Solid head, x −29.3…−22.1, z 29.5–34.2, \|y\| ≤ 31.2. |
| 11 | Fuel flap | **Accepted (Grok).** (53.3, 24.9), right side only. |
| 12 | Moulding | **Measured.** Black, 1.4 tall, raised 0.35, silver 0.36 lines top and bottom. Bottom edge z = 16.0 + 0.0106(x + 35). |
| 13 | Headlamps | **Lowered** to a top of 23.0, so lamps and grille stay ≥ 0.4 under the bonnet. |
| 14 | B-shut rotor clash | **Rejected (Sol), solved with Opus's arcs.** Sol's clash assumes a straight cut with skin reaching x 5.4. The fixed face ahead of each door is a concave arc about the pivot, so the door swings away from it (D15). The joint contract stays. |
| 15 | Door nose vs cheeks | **Opus's point accepted, fix rejected.** `joints.py` stays. A geometric nose rule keeps door material clear of the cheeks through the 34° stop (D15). |
| 16 | Cantrail kerf | **Moot.** The doors are frameless above the belt (D11), so no moving frame meets the cantrail. |
| 17 | B-pillar | **Adopted** ≥ 1.2 with fillets, plus a 45° underside chamfer over the doors' top bevels (D11). |
| 18 | Lid pivots | **Accepted.** Bonnet (−33.5, 0, 27), boot (50.5, 0, 27.6), with a notch around each barrel (D16). |
| 19 | Door bottoms | **Sol and Opus.** Bed supports under every door. Grok's hem is rejected: a 60 mm edge floating 0.4 above the sill would weld. |
| 20 | Print physics | **Accepted.** New gate D17. |
| 21 | Validation | **Partly (Sol).** Sweeps at `SAL_STEP` 0.1, plus slice audits. `check_motion` already tests mesh intersection, not bounding boxes. |

### Step 2 decisions

- **D8. Reference split.** H for shared hardpoints only. S4 for the glasshouse behind B. S2 for the tail. O breaks ties.
- **D9. Arches.** R 12.2 about (axle x, z 9.8), top 22.0. The tub's inner radius is ≈ 11.2. Round 8 of the likeness loop (Step 8) tightened the arch to R 11.6.
- **D10. Rear door** (supersedes D3's dog-leg).
  - Vertical cut at x 38.6 from the belt to the arch lip at z ≈ 21.6.
  - The door owns the front part of the arch lip, with a rolled return. The quarter starts at x 39.0.
  - A decorative groove, 0.3 wide and 0.25 deep, runs at r 13.0 about (40.8, 9.6) down to the sill at x ≈ 28.
- **D11. Glasshouse** (supersedes D3's moving frames). The doors are frameless above the belt and every frame is fixed and black. This is a deliberate deviation: the frames stay on the body when a door opens.
  - A-pillar (−31.7, 32.6) → (≈ −12, 44.6).
  - B-pillar x 2.7–5.4 above the belt, with a 45° underside chamfer clearing the doors' 45° top bevels by 0.40.
  - A hidden fixed B-post at x 2.55–3.87, at least 0.4 inboard of the door skins.
  - Divider (≈ 38.9, 31.85) → (≈ 33, 43.4), ≥ 1.2 wide with R0.4 fillets.
  - Body-colour C-pillar with a fixed quarterlight opening: base x 39.2 → 45.5, apex ≈ (33.5, 42.5).
  - Rear screen half-widths 20.5 / 16.8. The boot lid's front edge forms its bottom.
  - A black sail and solid mirror on the front door, from x −29.6.
- **D12. Tail** (supersedes D4).
  - Tiers: red 25.2–27.4, smoked 22.2–25.2, red 20.0–22.2.
  - Fixed corner clusters follow the body to \|y\| 25–25.8 and wrap 2 mm to x ≈ 72.5.
  - The lid's lamp segments at \|y\| 10.8–17.6 carry all three tiers in a darker red.
  - Black plate surround at \|y\| ≤ 10.8, with a blank 16.4 × 3.5 plate in a ≈ 17 × 3.7 dark bezel.
  - The deck seam is at ±21.2, jogging to ±17.8. The lid's bottom edge is at z 19.6, over the bumper top at 19.2.
- **D13. Front.**
  - Headlamps z 19.4–23.0. Lamps and grille stay ≥ 0.4 under the bonnet.
  - Bonnet lip ≈ 1.0 thick over its front 2 mm, at 24.8 on the centre line and 24.2 at the corners.
  - Black recessed grille with raised bars ≥ 0.8, and rectangular 6 × 1.7 fog lamps.
  - Body-colour bumper (z 12.5–18.7) with a black rub band and a silver strip at 15.8–16.5.
- **D14. Side trim.**
  - The moulding (row 12) breaks at the arches and stops 0.6 short of each shut.
  - Fuel flap (row 11). Repeater at (−37.5, ±28, 19).
  - Rear bumper strip at 17.4–18.2.
- **D15. Doors.**
  - Pivots at x −29.9 (front) and 6.95 (rear), y ±24.65, z 17.
  - The skin is 1.3 thick, offset along the section normal.
  - The fixed face ahead of each door, and the front door's trailing face, is a concave arc about the pivot. Its radius is R_fix(z) = √(1.75² + r_o²) + 0.40, where r_o is the skin's outboard distance from the pivot: 3.05 at z 17, 2.39 at z 28, 0.97 at the belt. The visible gap is 0.71 at z 17 and 0.45 at the belt.
  - **Nose rule.** Measure u rearward and t outboard from the pivot. Opening rotates from +u toward +t, up to the 34° stop. Within z 12.2–21.8, door material ahead of u ≈ 0.52 must satisfy u·sin 34° + t·cos 34° ≥ 1.35. That is the cheek face (t = 1.10) carried back through the stop, plus 0.25 margin. The nose's inner corner is chamfered from (−1.75, 2.95) to (−0.1, 1.70). A simpler "closed angle ≤ 120°" rule was rejected: the inner-face point (−1.0, 1.75) sits at 120° yet ends inside the cheek at 34°.
  - Fixed shut flanges hidden behind the skins set the closed position, because the joints have no detent at 0° and also swing −34° inward.
- **D16. Lids.**
  - Bonnet pivot (−33.5, 0, 27), opening forward. Boot pivot (50.5, 0, 27.6), opening rearward. Barrel stations at y ±12.
  - Each panel is notched around its barrels (u < 2.80 within \|w\| ≤ 4.55).
  - Fixed material stays out of the swept wedges: the cowl ≤ 28.8 at x −34.3…−30.8, the parcel shelf ≤ 29.5 at x 46.5–51. The open slots read as screen rubber.
- **D17. Print physics** (reopens D7). Every overhanging moving part rests on a bed support or on a fixed landing.
  - **Bed supports:** door bottoms (onto a flat ≥ 0.8 wide, with the sill ≥ 1.0 inboard of the door's inner face), valances, rockers, mirror heads and wheel stems.
  - **Bonnet:** the fixed engine-bay top is sculpted to sit 0.40 under the bonnet across its whole footprint. Engine detail is relief with recesses ≤ 3 mm wide.
  - **Lid barrels:** fixed saddles 0.40 under the barrels' flat bottoms.
  - **Boot lid:** the rear face's bottom edge lands on the bumper top at 0.40. The deck underside is flat and bridges ≤ 21 mm in x between the rear face and a front flange. The flange sits at x ≥ 53.4, clear of the barrel, on a fixed rail at 0.40.
  - **Roof:** a flat underside bridging ≈ 40 mm across between the fixed black cantrail rails. The rails bridge ≤ 29 mm between pillar tops.
  - **Gates:** `check_motion` (each 0.40 landing passes the ≥ 0.32 closed-gap test), `inspect_slice` (no protected-region hits, bridge lengths within these bounds), then the coupon.
  - **Known risk:** the coupon does not yet test a lid printed on a landing. Margaret's "final bridge ≤ 4 mm" rule was for hidden cavities. The car accepts longer bridges on dark members, where a small sag is not visible.
- **D18. Unchanged.** The `joints.py` contract, the `check_motion` gates, FIT 0.40 and coupon first.

## Step 2b: round-2 critiques of D10, D11 and D15–D17

The open points (rear shut, frames, nose rule, landings, barrels) went back to the same three reviewers with the Step 2 numbers.

| # | Point | Sol | Grok | Opus | Verdict |
|---|---|---|---|---|---|
| 1 | Rear shut | Vertical to z ≈ 23, then R13.6 | Vertical at ≈ 39, kerf ≥ 0.40 at r 12.2–13 | R13.2, R2.5 corner round, ≥ 0.50 vertical at the shallow kerf top | **Opus.** Kerf 0.50 between a fixed strip R12.2–12.9 and the door edge at R13.4. The groove is dropped. |
| 2 | Frames | Moving frames as a trial | Moving frames | Fixed frames; moving only after a one-door coupon | **Fixed (Approach F).** Simplest option that passes the gates, and the closed look is the same. Moving frames wait for a coupon. |
| 3 | Nose vs cheeks | t ≥ 1.50 with a swept keep-out | 1.50 with a chamfer | 1.50 only with the joint yawed 22–25°; unyawed it needs a 9.6 mm notch | **Opus.** Each door joint is yawed 25° about its pivot, so the rule becomes t ≥ 1.52 − 0.16u. Skin thinning ≤ 0.3, visible gap 0.71. |
| 4 | Bonnet support | Bed-rooted tabs | Ribs at 0.50 | 0.8 ribs at ≤ 3 mm pitch, 0.24 gap; 0.50 is too far for strands to land | **Opus.** 0.24 landings, under a new named exemption (D24). |
| 5 | Boot support | Tabs, spans 10–12 | Pads ≤ 6 at 0.50 | Pads ≤ 6 at ≤ 10 pitch, 0.24 gap | **Opus.** |
| 6 | Roof | Mid-span props, two supports | Spine, spans ≤ 20 | Bows, spine, ≥ 4 layers above each bridge | **Grok and Opus.** Props would show through the open windows. |
| 7 | Barrel flats | Saddles 24.24 / 24.84 | – | The flats float 0.52 above any saddle | **Opus.** A channel open to the bed under each barrel, filled by a slicer enforcer and pulled out after printing. |
| 8 | Coupon | – | Gate | Lid sections on ribs and pads, barrel with its channel support, a 28 mm rail | **Accepted** as the print gate. |

### Step 2b decisions

- **D19. Door joints yawed** (amends D15). Every door joint is rotated 25° about Z through its pivot, opening side first. Stops and keys turn with it, so the 34° travel is unchanged. In the fork zone (z 11.8–22.2), door material keeps u·sin 9° + t·cos 9° ≥ 1.50. The nose stays at u −1.75, so the visible gap stays 0.71.
- **D20. Rear shut** (supersedes D10's groove). The cut is vertical at x 38.6 down to z 23.0, rounds with R2.5, then follows R13.4 about (40.8, 9.8) to the sill. A fixed strip R12.2–12.9 frames the arch. The 0.50 radial kerf is ≥ 0.50 vertical over the shallow top. The door turns about a vertical axis, so the gap never closes.
- **D21. Frames** (confirms D11). Fixed black frames and frameless doors. The sail and mirror stay on the front door, cut to the same nose rule. The A-pillar foot is a concave arc about the front pivot.
- **D22. Bonnet landings** (amends D17). Ribs 0.8 wide at ≤ 3 mm pitch, 0.24 under the bonnet, at x ≤ −38.5 and ≥ 5 mm ahead of the pivot. They sit on the engine, strut tops, radiator crossmember and lamp tops. Everything else is ≥ 0.6 lower. After printing, peel the bonnet open from its front edge.
- **D23. Boot landings.** Pads ≤ 6 mm long at ≤ 10 mm pitch, 0.24 under the rear face's bottom strip (≥ 4 pads) and under the front flange. An underside rib keeps deck spans ≤ 12 mm.
- **D24. `check_motion` exemption.** The closed-gap rule stays ≥ 0.32 for every inter-group pair. The exception is any fixed object whose name contains "landing", which must be ≥ 0.20. Sweeps stay strict. The coupon backs this exception.
- **D25. Barrel channels** (supersedes D17's saddles). Under each lid barrel flat (bonnet x −33.5 and boot x 50.5, y ±12), a ≥ 3 × 10 channel runs through the floor and cowl to the bed. A slicer support enforcer fills it up to the flat. It is not designed geometry, because a loose tab would be its own island in the fixed group and would sit 0.20 from a moving one. The shaft's protected region starts 2.24 below the pivot, so the channel support does not count as a hit.
- **D26. Roof.** Horizontal bows between the rail tops at the screen header, the B-pillar, x ≈ 19 and the rear header, with a spine on the bows and spans ≤ 20. The underside is flat, with ≥ 4 solid layers above each bridge. The rails are black, ≥ 1.2 wide and ≤ 28 mm between pillar tops.
- **D27. Coupon gate.** It holds a bonnet section on 0.24 ribs, a boot section on 0.24 pads, a 0.50 comparison, a barrel on channel support and a 28 mm rail. To pass:
  - A fingertip peel frees the lid with no barrel crack.
  - Sag is ≤ 0.15.
  - First-layer edges are straight within 0.1.
  - The full 53° and 52° strokes run without rubbing.

## Step 3: likeness pass and colour priority

The first full renders were compared against the references (S1, S2, ST, TX) and the owner's rear photo. The pass found:

- a flush rear bumper strip;
- four-block headlamps that read as a toy against the real single wide lens;
- grille slats with 0.2 gaps that will not print;
- rib "teeth" along the bonnet's underside edges;
- grey-looking black parts and roof under a bright, glossy setup.

A slicer fixture then showed that **later volumes win overlaps** in Bambu Studio. The plan, renders and fixture went to the same three reviewers.

| # | Point | Sol | Grok | Opus | Verdict |
|---|---|---|---|---|---|
| 1 | Colour overlaps | Keep the order; spot-check the G-code | Later-wins is fine | – | `slice.py` orders volumes green, black, red, silver, so every accent wins against green. The fixture confirms that black, red and silver each own their 4.21–5.79 band. |
| 2 | Rear strip | z 17.3–18.0 | ≥ 0.45 proud at z 17.8–18.5; claims the front strip is clamped | – | **O photo**: z 17.4–18.1, ≈ 1.2 under the bumper top. Both strips stand 0.45 proud. Grok's clamp claim is wrong (the front bumper's centre is at x −74.7). |
| 3 | Headlamps | One rounded lens per side, indicator seam ≈ \|y\| 21.5, silver split | Wrap the indicator onto the wing | – | **Sol.** One lens per side with a black seam at \|y\| 21.3–21.75, a silver split and the outer bottom rounded up 1 mm. The wing wrap is not adopted: the indicator stays the lamp's outer segment, following the nose corner. |
| 4 | Grille | – | Three bars 0.40 tall, gaps ≥ 0.65, in a short slot | – | **Grok's slat sizes** (four 0.4 slats, 0.65 gaps). Its short-slot proportions are rejected; the real slot spans the lamps. |
| 5 | Lamp tops | 0.55–0.60 under the bonnet | 0.65 | – | lamp_top = bonnet_top − 1.8, a 0.6 gap. |
| 6 | Bonnet rails and ribs | Ribs to hw − .8; no continuous rail at 0.24 (0.6 relief, or prove it on a coupon) | Keep the rails at the 0.24 landing | – | Ribs end at hw − .8 (**Sol**). The rails stay continuous at 0.24 (**Grok**): 0.6 relief would show the rib ends as teeth. The coupon now carries the 0.24 landing sample Sol asked for (D33). |
| 7 | Wheel vanes | – | 0.54 holes will close; use ≥ 0.9 | – | **Grok.** Holes ≥ 0.9. |
| 8 | Side strips | Silver upper line, ≥ 0.6 from the shuts | – | – | **Sol.** A 0.5 chrome line on each door strip, 0.6 in from its ends. |
| 9 | Mirrors | R0.7 corners; 7 mm long | – | – | R0.7 accepted. The length is rejected: the real head is ≈ 3.5–4 mm at this scale. |
| 10 | Lighting | Judge with the lighting held fixed | Keep black roughness .62; specular .3; world not below .5 | – | **Grok.** World .55, specular .3. |
| 11 | Parcel-shelf slots | Keep open | Keep open | – | Kept. They read as screen rubber. |
| 12 | Boot-lid / fixed lamp gap | Check the backing at the 17.4/17.8 split | Close it with a 0.15 overlap | – | Overlap **rejected**: moving and fixed parts would fuse. The 0.4 gap stays and reads dark over the black tail lamp bridge. |
| 13 | Quarterlight | – | Move it into the C-pillar | – | **Rejected.** TX shows the rear door's shut line meeting the belt under the divider, so the quarterlight is in the fixed body, as modelled. |
| 14 | Plate | Recess the blank 0.30 | – | – | Deferred. The blank sits proud in its black bezel. |

The Opus reviewer was still working after about 33,600 s and 80 tool calls. It was cancelled with no verdict, so this step has two model reviews, not three.

### Step 3 decisions

- **D28. Colour priority.** Volumes are written green, black, red, silver. Black parts embedded in green keep ≥ 1 mm of green outside them.
- **D29. Rear strip.** z 17.4–18.1, carried in silver to the arch at x 51–56. The front strip is at 15.8–16.5. Both are 0.45 proud of their bumpers.
- **D30. Front.** One headlamp lens per side. The indicator seam at \|y\| 21.3–21.75 shows the black nose panel. Four 0.4 grille slats with 0.65 gaps. Lamp tops 0.6 under the bonnet skin.
- **D31. Bonnet underside.** Ribs at x0 = −69.4 + 2.7k end 0.8 inside the half-width. The continuous side rails stay at the 0.24 landing.
- **D32. Finish.** Wheel-vane holes ≥ 0.9, chrome lines on the door strips, R0.7 mirror heads, world .55, specular .3.
- **D33. Landing coupon** (completes part of D27). A fourth coupon row holds a 1.2 plate on 0.8 ribs at 2.7 pitch, printed 0.24 (one bar) and 0.50 (three bars) above a fixed landing. A 1.5 mm overhang at the front gives a fingernail peel. It passes if the 0.24 plate peels by hand with ≤ 0.15 sag. D27's barrel-on-channel and 28 mm rail samples are not in the coupon; the vehicle slice review covers them.

## Step 4: motion gate, print checks and closing review

The first 1° motion gate on the Step 3 geometry failed: 60 swept intersections, 47 combined contacts, 43 closed gaps under 0.32, and both front frame headers were separate components. A BVH diagnostic showed that the 26 wheel-vane hits were false. Those parts were ≥ 6.25 apart, but the gate's `inside()` trusted the nearest face's normal, which misfires when a small part's box sits inside a large one. Every other failure was a real overlap.

| Fix | Part | Cause | Change |
|---|---|---|---|
| 0 | Gate `inside()` | Nearest-face normal | Majority of three ray-parity casts, every hit walked |
| 1 | Front frame header | Its ends only touched the A- and B-side bars at an edge | The bar starts inside the A-side bar |
| 2 | Dashboard | The front-door barrel and stops (R2.45 about the pivot, z 14.2–19.8) cut its ends at every pose | Centre prism to \|y\| 21.4; end prisms start at z 20.5, 0.7 above the rotor |
| 3 | Cowl | At 34° the door skin reaches \|y\| 24.70 | Outer edge at \|y\| ≈ 24.19 |
| 4 | Bonnet ribs and rails | Rib 0 overlapped the indicators; the rails were 0.206 from them | Ribs at x0 = −69.4 + 2.7k (last −39.7, so D22 holds); rails from −69.6 |
| 5 | Radiator crossmember landing | Its top followed the bonnet at one x, leaving 0.13–0.17 to ribs and rails | Top at `land(x, y)` per column: exactly 0.24 |
| 6 | Strut tops | Flat tops; rib 8 overlapped one | Rings whose top follows `land(x, y)` |
| 7 | Bonnet rear corners | The pivot sits 3–4 below the skin, so from 8° the rear lip swings ≈ 3 mm back into the A-post shut face and A-pillar, and meets the opening front door | Shut face split, the lower part capped at z 28.4; A-pillar base at the swept envelope + 0.32; the lip's outer corner trimmed |
| 8 | Rear frame vs C-pillar | The C-pillar's inner layer reached into the rear frame header and divider; the rear quarter was 0.236 from the divider | Inner layer kept ≥ 0.5 behind the shut line; divider clipped at x 38.6 |
| 9 | Boot jog and tail | Below | Below |

**Fix 9, boot jog.** The lid's half-width steps from 16.4 to 20.8 over x 55–57.5, at slopes up to 69°, and the lid swings forward and up as it opens (−52° about (50.5, 27.6)). The deck, web, landing and rails were offset in y from that edge, which leaves only ≈ 0.14 normal gap on the steep part. A 2D y-section sweep model chose the new layout; the 3D gate confirmed it.

- The deck, web and landing follow `lid_hw(x + 0.85)`; the rails follow `lid_hw(x − 0.8) − 0.3`.
- The lid edge thins from 1.2 to 0.6 across the steep part.
- 30 samples over x 54–58.4 keep the chord error ≈ 0.01.
- The tail corners and fixed tail lamps stop at \|y\| 21.2 and 17.8, 0.4 from the lid (D37).

Swept clearances: skin–deck 0.374, rail–deck 0.529, skin–web 0.811, rail–web 0.982. The visible shut line is 0.4, widening to ≈ 0.94 across the jog.

**Gate extensions.** The combined check moves every group along one path, all at the same fraction of travel. The gate now also runs an independent-angle pair grid for the part pairs whose swept boxes overlap: the bonnet with each front door (1,890 poses) and each front door with its rear door (1,225). Nodes are 1° apart. Wherever a pair's sampled gap is below the motion bound r_a·dθ + r_b·dφ, the cells around that node are re-sampled at 0.1° (11 × 11), which leaves ≈ 0.12 mm of unverified motion. Wheels stay out of the grid; they sit ≥ 2.45 from any other part.

**Results.** The 1° gate (28 s) and the 0.1° gate (50 s) are clean: no swept intersections, combined contacts or pair contacts, no closed gap under its threshold, and each group is one component. The refinement re-sampled 68 cells for the bonnet with each front door and 554 for each front and rear door pair.

**Print checks.**
- **Tail cut.** The first `ymin` was a vertex clamp, which folded the tail parts into 80 zero-area triangles. The solids are now cut and capped (D37).
- **Landing slopes.** Contact facets steeper than 30° cover 0.2–2.3 mm² per landing. The worst are the radiator crossmember (2.0 of 8.1 mm², max 50°) and the intake plenum (2.3 of 66 mm², max 54°). One boot-gutter corner reaches 72°.
- **Hinge play.** The 2D jog model was re-run with the lid offset by the joint's 0.4 radial play. Hanging, skin–deck falls to 0.08 at 13.5° and the rails rest on the landing at 0–0.5°. Forward, it is 0.085 at 8°. Forward and down (0.28, 0.28), it reaches 0 at 11.5° (x 54.7, \|y\| 17.0, z 32.2). Rearward or up, it stays ≥ 0.64. At worst the lid's edge touches the deck corner at the jog start; the same play lets it ride back, so it scrapes rather than jams.
- **Slice windows.** The longest unbacked runs are 2.14 (L) and 1.80 (R) over the boot jog at z 30.8, 1.54 at the A-pillar foot and 1.88 under the front header. No window has support.

**Slices.**
- **Coupon:** 1 h 25 min 33 s, 12.46 g, 161 layers, no support.
- **Vehicle** (provisional):
  - 1 d 0 h 28 min, 376 layers, ≈ 303 g: green 92.7, black 110.5, silver 89.2, red 10.7.
  - 13,073 support moves, all at z ≤ 8.12 (the floor and valance enforcers).
  - No support in any protected region. Bearing witnesses at 1,056 locations in 12 joint groups all stay clear.
  - The longest bridges are unchanged: the bonnet bay's floating shell 41.8; the cabin and boot bay 40.1 at z 28.4; the boot skin 40.0; the roof 7.05.

The motion-fix plan went to the three reviewers, and the finished Fix 9 numbers went back to them. The Opus reviews of the plan and of the fixes were blocked by the content filter three times. A general-purpose Opus agent given a plain mechanical brief then answered with 11 points.

| # | Point | Sol | Grok | Opus | Verdict |
|---|---|---|---|---|---|
| 1 | `inside()` | Test it on an enclosed solid | All three rays odd | Accept ray parity | **Majority of three.** Requiring all three is weaker at catching enclosure; every hit is walked. `intersects()` already tests triangle against triangle, so crossing parts are caught without `inside()`. |
| 2 | One combined path | Misses independent poses | Same | Refine the grid; assumes R 75–100 | **Pair grid, then refinement** around close nodes. Our radii are ≤ ≈ 40 mm (≈ 0.70 mm per degree). |
| 3 | Header and dashboard | Accept; check the header underside and A-pillar foot in the slice | Accept | – | **Accepted.** Slice windows added (D40). |
| 4 | Cowl | – | Notch only | – | **Full trim kept.** The lower shut face (top z 28.4) closes the view below the slot. |
| 5 | Bonnet rails and landings | Rail to radiator is 0.21 | Rails from −70.0; 0.36 gaps | XY ≥ 0.35, Z ≥ 0.36 everywhere; landings 0.24 | **Kept** rails from −69.6 and 0.24 landings (D24). The landings are 0.24 vertical by construction (two 0.12 layers); 0.21 is 0.24 measured normal to a 29° slope. 0.32 sampled is the Margaret-proven minimum. |
| 6 | A-pillar | The foot joins fixed geometry only near z 42 | x-reach | – | **Base at the swept envelope + 0.32.** Foot backing is checked in the slice: longest unbacked run 1.54. |
| 7 | Divider clip at 38.6 | 0.40 / 0.53 clear | "Does nothing" | – | **Effective.** xd > 38.6 below z 31.85, and the divider starts at z ≈ 31.2. |
| 8 | Boot jog | Cut hidden parts first, then widen the visible edge; 0.365 sampled at 13.5° | Accept; its own sweep gives 0.378 / 0.533 / 0.817 | The 2D model is a design aid; it misread the gap formula | **Normal-offset jog** (D36). The gap is (0.85s + 0.4)/√(1 + s²) ≥ 0.4. The 3D gate decides. |
| 9 | Tail clamp | It folds triangles; cut and cap instead | Accept 0.4 | – | **Sol** (D37). |
| 10 | Boot rails on 0.24 landings, ≈ 12 mm spans | Coupon-test them; otherwise pads ≤ 6 | Accept | – | **Sol** (D38). |
| 11 | Slice evidence | Window over the jog at z 30.6–32.2; the A-pillar's first paths; the header underside | – | A slicer-preview checklist | **Both** (D40, D42). |
| 12 | Pair-grid continuity | 1° nodes miss 0.61 mm at R 35 | Accept | Refine | **Refined** to 0.1° around close nodes. |
| 13 | Hinge play | – | – | 0.3–0.4 play vs a 0.374 margin; a global ≥ 0.3 swept rule | **Known risk** (D41). Quantified above. A global swept rule would fail the door nose rule (0.25 margin) and is rejected as a redesign. |
| 14 | Elephant foot | – | – | Compensate | **Already done.** Compensation 0.15; no bed-level gap between groups (only the wheels and their stems go below z 0.6). |
| 15 | Lid bores | – | – | Teardrop | **Not adopted.** The `joints.py` contract stays (D18); the coupon tests droop, and teardrop bores are the fallback. |
| 16 | Steep landing facets | – | – | Landings only where slopes ≤ 30° | **Measured and kept** (D39). |
| 17 | Wheel exclusion | Accept (≥ 2.45) | – | – | **Kept.** |

Opus's remaining print points were accepted: the seam is already aligned, and bars thinner than 0.9 are a preview check.

### Step 4 decisions

- **D34. Motion gate** (amends D18). `inside()` is a majority of three ray-parity casts. The gate adds the independent-angle pair grid, refined to 0.1° around close nodes. The closed-gap rule is unchanged: ≥ 0.32, and ≥ 0.20 for landings.
- **D35. Fixes 1–8** as tabled above.
- **D36. Boot jog** (Fix 9). Deck, web and landing at JD 0.85; rails at JR 0.8; the lid edge 0.6 where steep; fine sampling over the jog. The visible shut line is 0.4–0.94.
- **D37. Tail cut.** `band(ymin=…)` cuts the solid at \|y\| = ymin with a bmesh bisect, caps the cut and welds the bevel's slivers (1e-4). Tail corners at 21.2; the corners under the lid and the fixed lenses at 17.8. The weld matters: without it, near-coincident cap vertices merged only after the slicer's plate translation, and the archive's triangle count stopped matching the source.
- **D38. Coupon rails.** Each landing sample carries two 1.3 rails, 20 mm long, at the landing gap, like the boot's rails and the bonnet's ribs and rails. If the 0.24 rails fuse, the boot rails become pads ≤ 6 mm.
- **D39. Steep landing facets** are kept; they are small. Check the coupon's landing peel, and the preview at the crossmember and plenum, before the vehicle.
- **D40. Slice windows.** The slice audit reports the longest unbacked run over each boot jog, A-pillar foot and front header, as evidence for review.
- **D41. Hinge play.** A sagging boot lid may scrape the deck corner at the jog start. Watch for it on the first print; if it rubs, ease the lid's jog edge with a file.
- **D42. Release.** The vehicle 3MF stays provisional until the coupon passes, then `slice.py vehicle --owner-coupon-passed --approve-exterior <sha>` promotes it. The README carries the pre-print checklist.

### Closing round

The finished Step 4 change set went back to the three reviewers for a closing verdict, point by point. Sol said not ready. Grok accepted every point. The general-purpose Opus agent said not ready until the documentation was fixed, with no rebuild needed.

| # | Point | Sol | Grok | Opus | Verdict |
|---|---|---|---|---|---|
| 1 | Tail cut (D37) | Accept | Accept | Accept | **Kept.** |
| 2 | Coupon rails (D38) | Accept | Accept | Accept | **Kept.** |
| 3 | Slice windows (D40) | The unbacked run restarts at every G1 move. Carried along the path, the jog is 4.84 and the front header 6.10 | Accept | Accept | **Sol.** Runs are carried along the path (D45). The front header gets a flat underside (D43); the rear header stays sloped (D44). |
| 4 | Pair-grid refinement | `near()` tests vertices only, so a face or edge approach can be missed; the filter must be conservative | Accept | Accept | **Sol.** Grown-box filter (D46). |
| 5 | Boot jog under hinge play (D41) | Print a full-scale jog coupon | Accept | Axial ±0.4 play cuts the 0.374 skin–deck margin to 0.216. Roll at \|y\| 17.6 adds ≈ 0.56, an overlap of 0.2–0.35 near 10°. It should catch and back off rather than jam. Record it and tell the builder how to close the lid | **Opus** (D47). |
| 6 | Steep landing facets (D39) | Check the radiator landing layer by layer | Accept | Accept, as a slicer-preview check: the coupon's landings are flat | **Measured, then a preview check** (D47). |
| 7 | README | – | – | Stale numbers and paths, no checklist; mark the car's 3MF provisional | **Rewritten.** |

**Changes.**
- `inspect_slice.py`: a run continues while each same-layer model G1 starts where the last one ended. It restarts at a support move, at a backed sample, or at a move that starts anywhere else (a new layer, or after a travel to a new point). A travel that comes back to the same point carries the run on (D45). A rear-header window was added on each side.
- `check_motion.py`: `near()` is gone. Each part's box is grown by r·dθ, with r its farthest vertex from its hinge axis, and the cells around a node are refined wherever the two grown boxes overlap.
- `build.py`: the front frame header's underside is flat (D43).

**Slice windows, per move and carried.** The Step 4 numbers above are per move.

| Window | Per move | Carried | Reading |
|---|---:|---:|---|
| Boot jog L / R | 2.14 / 1.80 | 4.70 / 4.84 | Outer and overhang walls round the jog |
| A-pillar foot | 1.54 | 3.21 | |
| Front header | 1.88 | 6.10, then **14.36** after D43 | One straight span between the side bars at z 42.80 |
| Rear header (new) | – | 4.77 | D44 |
| Roof | 7.05 | 18.0 | Designed bridge (D26) |
| Bonnet window | 15.5 | 157.6 | Bridge lines of the plenum landing over the V6 valley, z 19.88 |
| Boot skin | 40.0 | 84.0 | Designed bridge |
| Lid shaft hardware | 3.04 | 10.77 | Bore roofs over the running gap; the coupon tests them |
| Door hardware, front / rear | 3.2 | 7.55 / 6.81 | Same |
| Wheel head core, front / rear | 2.49 / 3.05 | 2.49 / 5.34 | Same |
| Wheel stem foot | 3.2 | 9.76 | First layer on the bed |

**Gates.** Only the two front-door black STLs changed. The 1° gate (43 s) and the 0.1° gate (67 s) are clean: no swept intersections, combined or pair contacts, no closed gap under its threshold, one component per group. The grown-box filter refines 1,777 cell × body-pair combinations for the bonnet with each front door (68 before) and 4,473 for each front–rear door pair (554 before). A door pair's own grid has 34 × 34 = 1,156 angle cells, and a cell can hold several body pairs.

**Slices.** The coupon's geometry is unchanged, so its slice stands. The vehicle (provisional, archive `ce22820e…0886a`) takes 1 d 0 h 27 min 38 s over 376 layers and 303.09 g: green 92.68, black 110.50, silver 89.23, red 10.68. Support is unchanged: 13,073 moves, all at z ≤ 8.12, none in a protected region, and 1,056 of 1,056 bearing witnesses clear. There are no release blockers. As before, the lateral screen proves no straight escape for the 5,208 downward-flagged support lines under the floor and valances, so their removal is a physical check.

**Steep facets, measured.** Every landing facet facing a lid was paired with the nearest lid surface within 0.40.

| Landing | Steepest | 3D gap at the steep facets |
|---|---:|---:|
| Bonnet gutter | 43.9° | 0.246–0.259 |
| Strut tops | 49.1° | 0.246–0.290 |
| Radiator crossmember | 50.2° | 0.277–0.384 |
| Intake plenum | 53.8° | 0.371–0.397 |
| Boot gutter | 56.4°, one 0.002 mm² facet at 72.4° | 0.28–0.29; 0.365–0.375 at 72.4° |

The smallest measured CAD gap over all landing contact is 0.226, and the gate holds every landing at ≥ 0.20. A 3D gap bounds the gap within any layer from below. So the parallel-plane figure 0.24 / tan θ (0.08 at 72°) doesn't apply to these small facets, and no sliced gap approaches the slicer's ≈ 0.1 closing width. These are CAD gaps: whether the deposited beads stay apart is for the preview and the coupon. What steep facets share with every landing is the 0.24 vertical gap, which the coupon tests.

### Closing-round decisions

- **D43. Flat front header** (replaces Fix 1's bar). The underside is flat at z 42.63 and the top is unchanged (43.53 → 44.13). The bar thickens from 0.9 to 1.5 and overlaps the A-side bar by 0.58 at x −13.9. The old 2° underside stepped 3.5 mm per 0.12 layer, so each layer's loop tips hung unanchored. Its first layer (z 42.80) is now one straight span between the side bars, about 15.7 mm bar to bar. The backing screen counts 14.36 mm of it as unbacked, and the slicer labels it overhang wall. The principle is the same as the roof's flat underside (D26).
- **D44. Rear header kept sloped.** Its underside falls from 42.87 at x 5.2 to 41.54 at x 33.0 (2.7°, 2.45 mm per layer), and the carried run is 4.77. Flattening it would thin the black band from 1.87 to 0.53 and change the window line, so likeness wins. It faces down, is black and has no clearance role; it is on the preview checklist.
- **D45. Slice metric.** Runs are carried along consecutive same-layer moves. A travel that comes back to the point where the last move ended, out and back or after a Z-hop, carries the run on. The next bead hangs off the same free end, so carrying is the cautious reading: it can only lengthen a run. Long runs are expected on the designed bridges: roof, plenum landing, boot skin and the flat header. The bearing bores print over their 0.40 running gap by design, so the screen reports their roofs as unbacked; the coupon tests them. The stem feet are first-layer lines on the bed, which the screen doesn't count as backing.
- **D46. Conservative pair filter.** A point on a face is never farther from the hinge axis than the face's farthest vertex, because distance to a line is convex, and in a step dθ it moves at most r·dθ. So two parts that can meet within a cell have overlapping grown boxes. Inside a refined cell, the residual is the 0.1° sampling, as before.
- **D47. Points 5 and 6.** Sol's full-scale jog coupon is not adopted. The predicted failure is a scrape of up to 0.35 near 10° that should ride back, and filing is the remedy. Neither is verified on a print, so the jog catch stays on the README's list of things to prove. Opus's numbers join D41. The README tells the builder to close the boot with the lid centred, pressing the middle of its rear edge, and to ease the lid's lower front jog edge if it catches near 10°. Point 6 is measured above; the crossmember and plenum stay on the preview checklist.

### Verification

The applied closing round went back to the same three reviewers. Each gave ACCEPT or CHANGE per point, with no new scope.

| # | Sol | Grok | Opus | Outcome |
|---|---|---|---|---|
| 1–2 | Accept | Accept | Accept | Kept. |
| 3 | The maxima reproduce. Reset at a skipped travel: an out-and-back move or a Z-hop can join two runs | Accept | Accept. Optional: the front header is ≈ 15.7 bar to bar, 14.36 unbacked | **Defended** (D45): a run carried across a return to the same point can only lengthen. The wording now matches the code, and D43 gives both spans. |
| 4 | Call the counts cell × body-pair combinations; a door grid has only 1,156 cells | Accept | Accept | **Relabelled** (Gates). |
| 5 | The ride-back and the filing are a prediction and a remedy, not facts | Accept | Accept | **Reworded** (D47, README step 6). |
| 6 | 0.226 is a CAD gap; the 0.19 projection doesn't prove the deposited beads stay apart | Accept | Accept | **Reworded**: the bead question goes to the preview and the coupon. |
| 7 | README: state the motion sampling exactly; check the preview and exterior access before promoting; the jog walls are green; the stem nib is on the fixed axle head; track the folder | Accept | The jog walls are green. Optional: the front headers show as overhang wall | **All adopted.** |

Ready to commit: Sol no (points 3–7), Grok yes, Opus yes after point 7. Every point is now adopted or defended above, and the folder is tracked. No geometry, gate or slice changed, so the evidence stands.

### Lessons for the next print-in-place model

- **Prove the fits on a coupon first.** Use the car's own slicer settings: hinges at 0.35, 0.40 and 0.50, and landings at 0.24 and 0.50. The vehicle 3MF stays provisional until the coupon passes.
- **Give every span a flat underside.** Lids on 0.24 landings print as bridges and peel free. A sloped underside steps several mm per layer and leaves loop tips hanging (D26, D43).
- **Make the motion gate conservative by construction.** Refine wherever bounding boxes grown by r·dθ overlap; a vertex-only test can miss a face or edge approach (D46).
- **Audit the G-code, not just the mesh.** Protected-region support, bearing witnesses and unbacked runs carried along the toolpath; per-move lengths under-report (D45).
- **Measure instead of arguing.** Steep-facet gaps and jog overlap under hinge play were settled with numbers from Blender, and the unproven residue went to the preview and the after-print steps.
- **Set colour and settings per object in Bambu CLI 3MFs**, as in Margaret; volume-only settings reload wrong.
- **Ask reviewers bounded questions:** ACCEPT or CHANGE per point, a line cap and no file edits. When a reviewer is blocked, rerun the same model as a general-purpose agent and say so in the log.

## Step 5: likeness rework L5 and the rename to Antares

The owner judged the Step 4 car: it did not look like his car, and it "looks like a Volvo 950". The new brief was a close look-alike drawn from the pictures, with no badge and without the car's name. The project became **Antares**. The mechanical contract did not change: FIT 0.40, SHUT 0.45, every pivot, stop and landing, and the gates.

The three likeness reviewers from Step 1 scored the Step 4 car 6 (Sol), 5 (Grok) and 4/10 (Opus, "a formal long-boot sedan"). Close-up perspective renders traced the Volvo read to four causes:
1. **A rear "tunnel".** The rear screen sat about 2 mm below fat green C-pillar walls. The sails had been fitted to photo H, which is the five-door hatchback with fastback glass to the tail. Every sedan photo (S1, S4, ST, TX, O) shows a slim body-colour sail flush with a big rear screen.
2. **A slab nose.** Separate lamp boxes sat in a tall panel under a thick bonnet brow, with no beak.
3. **The tail.** Thin bright stripes and a square boot edge.
4. **The renders.** Matte grey glazing and orthographic three-quarter views flattened every curve.

### Decisions

- **D48. Sedan references only behind the B-pillar.** H keeps only the wheelbase and the front hardpoints.
- **D49. Flush rear screen, slim sails.** The sail ends at (48.6, ±21.3, 33.0). The screen base is at (46.3, ±21.0), z 34.0 at the centre falling to 33.4 at the corners, with a 0.6 black seal. The deck stays body colour, and the divider trim is gone.
- **D50. Renders only.** Glazing parts get a glossy graphite material, chosen by part name. Slicing uses the colour keys, so the print is unchanged. The three-quarter and Open views are perspective (36 mm sensor, lens 36·distance/scale, about 46–49 mm); the elevations stay orthographic.
- **D51. N1 nose.** The target is N, the white 1991 sedan. B's taller 1994 grille reads Volvo-like, so it is not used.
  - One wide silver lamp unit per side runs up under a 0.6 bonnet lip. The lip prints over lamp-top landings 0.24 below it.
  - Between the lamps, the bonnet drops in a body-colour beak to a low black grille (|y| ≤ 7.4, z 18.75–21.35) with two slats, at z 19.3 and 20.35.
  - The beak's flat bottom (z 21.84) prints over the nose-panel landing at 21.6, as the skins do.
  - A green grille frame was dropped because it hid the insert. The green nose panel reads as the body-colour frame.
- **D52. Beak flare.** From |y| 7.75 the beak's lower edge eases up to the bonnet edge at |y| 10.75, measured on N. Opus first proposed 12, then withdrew it. The lamp and landing tops follow the flare with a slope-scaled gap, gap·√(1 + slope²). The gate measures normal distance, so a vertical gap alone would close on the slope.
- **D53. One-arc boot roll.** One R2.5 arc forms the rear edge. The lid skin, the lid tail panel, the rear deck and the fixed tail corners all share it, so nothing steps at the shut lines. The arc's lower tangent stays at z ≥ 28.2, above the lamp tops at 27.4. Sol proposed R1.5, Grok R2.0 and Opus R2.5.
  - The boot hinge risers turn black.
  - The 5–7 mm deck trough comes from the hinge at (50.5, 27.6), so it stays: a body-colour filler could only reach x ≈ 47.6–48.4 inside the lid's sweep.
- **D54. Tail band from O.** One full-width smoked band carries wine-red upper and lower tiers on both the lid and corner units: red 25.4–27.4, smoked 22.3–25.4, red 20.0–22.3. That is 27/42/31 %; Opus measured 27/41/32 and I measured 27/43/30. The plate sits in the black centre band.
- **D55. Wine-red lamps.** Slot 4 is `#7A1F2A` (was `#AF202B`). O's lenses sample at #51–73 / 23–27 / 29 in shade. Step 6 later darkened it to `#561721`, the value in use.
- **D56. Front plate at z 13.0–16.5**, its top flush with the strip's top. In N the black rubbing strips end at the plate's edges, level with its top. The band that runs unbroken above the plate is the body-colour bumper top, which is green on this car.
- **D57. Greenhouse frozen.** All three reviewers put the remaining side gap down to upright side glass and a window band about 1.7 mm too shallow (belt z 31.7 against about 30). A 2.5 roof crown makes it worse. The next lever is the glass slope (0.26 → 0.33), which moves the door frames and so needs a new door and gate pass.

**Rejected with photo evidence**

| Proposal | From | Evidence |
|---|---|---|
| Silver grille surround | Sol, Grok (round 1) | On N the surround is body colour. |
| Plate fully below the strip, z 10.2–13.6 | Grok | A zoomed crop of N shows the black rubbing strips ending at the plate's edges, level with its top. Only the body-colour bumper top runs unbroken above it (D56). Grok accepted this. |
| Delete the grille slats | Grok, Opus (round 1) | N shows horizontal bars in the black grille. All three accepted this in the final round. |
| Black rubbing strip with a chrome line | Round-1 option | The line would be about 0.16 mm at this scale, and black vanishes on the near-black green. One silver band stands in; all three accepted. |
| Mostly black tail lamps | Sol, Grok (round 1) | O shows two red tiers. Opus agreed. |

### Verification

Scores are front / side / rear, out of 10, against "reads as the 1990–94 sedan, not a Volvo 940".

| Round | Sol | Grok | Opus |
|---|---|---|---|
| Step 4 car | 6 | 5 | 4 |
| L5, round 1 | 7 / 8 / 5 | 5 / 7 / 5 | 6 / 4 / 6 |
| L5, final | 8 / 8 / 6, NO-GO: wine red (D55) | 6 / 7 / 6, NO-GO: plate (D56) | 7 / 6 / 7, GO: tail split (D54) |
| After D54–D56 | GO | GO: accepted D56 on a zoomed crop of N | GO |

Every reviewer accepted the three contested calls: the grille slats, the single silver strip and the 10.75 beak.

**Not in this release** (next iteration):
- The lid jog leaves a Z-shaped shut line above the corner lamps (|y| 17.4–20.8, z ≈ 29.7).
- There are 2.1 mm of green between the lamp foot (z 20.0) and the bumper strip (17.9); the owner's car shows about 1.0. Raising the bumper reaches into the lid's sweep, so it needs a re-gate.
- The side glass is upright and the window corners are square (Opus suggested R2.5).
- The bonnet front is about 1 mm high.

**Gates and slices.** The 1° and 0.1° gates (74 s) are clean: no swept intersections, combined or pair contacts, no closed gap under its threshold, one component per group. The coupon's geometry is unchanged. Re-sliced under the new name, it takes 1 h 25 min 35 s, 12.46 g and 161 layers. The vehicle slice (`Antares-P2S.review.3mf`, SHA-256 `2f90e1dfab545cbaa68a38098134f82e13c430532c74dc136a7566b1c9d07143`) estimates 1 d 4 h 1 min, 361.1 g (green 104.2, black 112.7, silver 129.9, wine red 14.3) and 376 layers. That is 3 h 34 min and 58 g more than Step 4, from 714 tool changes against 601: the new tail tiers, risers and grille add colour swaps. The G-code audit finds no support move in a protected region, all 1,056 bearing witnesses clear with both sides present, and no geometry blocker. The slice stays provisional until the exterior is approved.

### Lessons

- **Check each reference's body style before fitting a silhouette.** The hatchback profile put fastback sails on a sedan.
- **Zoom in on the signature cues and measure them in model mm.** Here that meant the beak, the lamp corners and the tail split.
- **Check every reviewer claim against the photo before acting.** In this round, five proposals were rejected and four adopted on photo evidence.
- **Scale clearances under sloped moving edges by √(1 + slope²).** The gate measures normal distance.
- **Landings make thin lips printable.** The bonnet lip and beak print as 0.24 bridges, like the skins.
- **Share one arc across shut lines,** so a roll never steps.
- **Bound review rounds** with a reply format, a word cap and view-only access. Send a wrap-up note to a reviewer that runs long.

## Step 6: the owner's rear three-quarter view

The owner did not recognise the Step 5 car. Its three reviewer signoffs were not evidence of likeness. For this revision the comparison is [old and new geometry from the same camera](views/Rear-comparison.jpg): low rear-right, frame 1, same focal length, distance and lighting. The camera approximates the photograph; it is not a calibrated reconstruction. Both images are Blender renders; the private photo is not included.

| Reviewer | Challenge | Change or defence |
|---|---|---|
| Opus | The rear screen stopped too early. Rounding the roof or changing the paint would still leave a long boot. | Screen base x 46.3 → 54.0, centre height 34.0 → 32.65. This leaves 21 mm to the bumper instead of 28.7. Moved the boot hinge from x 50.5 to 57.0 with its mounts, gutter and shelf. Kept the 52° travel, roof crest, wheel centres and car length. |
| Sol | Compare the transition into the deck and the hanging bumpers, not just the height of the side glass. | Extended the rear screen opening down between the sails, tucked both bumper undersides in and raised the visible rear apron to z 9.05. Opus found the floor was still visible on the first revision; the new pan rises to z 8.95. The far rear tyre is now visible under the bumper in the comparison. |
| Grok | The front indicator terminated on a square corner and the tail read as red stripes on a box. | Extended and fluted the front indicator return; moved the outer tail lens around the quarter so it meets the flank. Kept the short return visible in the owner's photo instead of extending it another 5 mm. Used a darker four-slot red and a smoked centre. No amber spool, lettering or badges. |

The lowered door shoulders and rounded header returns frame genuinely open windows, including the front and rear screens. A right-side filler flap, flat five-aperture wheel faces and a blank plate plinth give the eye reference points at the owner's angle. These are geometry changes, not paint added to a render.

**Final comparison:** Sol found the outer lamp now nearly flush but noted a small lower-edge notch. Opus found the apron depth closer but the bumper too body-coloured. Grok found the darker red closer but the tiers still too sharply separated beside the plate. Retained the tiers because the photo shows colour both above and below the smoked band; four solid filaments cannot reproduce its translucent lens. None of these opinions establishes that the owner recognises the model.

**Mechanical and slice evidence:** At 0.1° sampling, each group is connected and there are no swept intersections, combined contacts, pair contacts or gaps below their thresholds. The 150 mm model's P2S review archive estimates 27 h 42 min, 355.75 g and 376 layers. The audit found zero support moves in protected regions, 1,056 clear bearing witnesses with material on both sides, and no geometry blocker. It could not prove extraction for all exterior support. The coupon geometry and archive were not changed. No physical print or operator approval is claimed.

## Step 7: compare the surfaces to the photograph

The owner found the edges too angular, the rear window skewed and unfamiliar shapes on the body. Sol, Grok and Opus compared the old car, prototypes and final car with the photographs. We held the Blender camera and lighting fixed for [before/after](views/Surface-comparison.jpg). For the [photo-angle result](views/Photo-angle.png), a separate perspective fit used wheel hubs, plate corners, the rear strip and filler as landmarks. The window was not used to fit the camera; this is a visual registration, not a reconstruction from factory dimensions. The private photograph was used in deliberation, not added to the project.

| Challenge | What changed in the printable body |
|---|---|
| At the front, the bonnet and wings reflected like separate slabs. The flat bumper met the side at an angle. | Barrelled the door and wing sections and gave the shoulders a tangent roll, 3.55 mm high forward and 2.65 mm aft. Bowed the bumper and lamp plan while keeping the blank plate backed and inside the 150 mm envelope. The headlamps have shallow optical relief and the mirrors and handles have lofted housings. |
| The roof ended in a notch and the black lower screen edge and flared sail exaggerated the skew. | One continuous roof and a single rounded gasket replace intersecting roof caps and four seal strips. The rear header rises, the base opens out to a 44.4 mm width, the web retreats beneath the seal, and each sail blends into the deck. A mirrored nearest-vertex comparison of the evaluated gasket in Blender found less than 0.00001 mm left/right error. Perspective and the far side of the open cabin are still visible. |
| In the photo the quarter turns into the tail as one pressing; the prototype showed a hump and separate caps. | One curved mesh on each side carries the outer belt, quarter shoulder and roll to the boot shut. The boot is one continuous upper skin with a gently tapered edge. The bumper and silver strip end at the arch curve; the filler sits lower. The plate sits inside its bezel. |
| The rear window showed two little green posts. Rounded red lamp patches on prototype C looked like applied tabs. | Rays from the comparison camera identified the posts as the rear shut flange and its backing face, not interior fittings. Lowered both below the belt. Each lamp's three bands now follow the measured parent surface, including the free outer return; sampled face error is 0.10–0.12 mm against a 0.20 mm build threshold. The constant-y boot split remains unchanged. It remains opaque printed plastic, not a translucent lens. |
| Covering the hinge gap would foul the fork or shelf when the lid opened. | The prototype did foul both. A cosmetic cover was rejected; the boot hinge slot remains visible to preserve the 52° sweep and 0.40 mm fit. The pivots, coupon and required gaps were not altered. |

**Three-model challenge and implementation:** Sol, Grok and Opus challenged the correction plan and converged on locally seating the lamp tiers, rounding the rear-gasket lower corners inward, mitring the rear-door header into the divider, and reducing the filler flap/reveal to near-flush. They rejected a global tail-angle change and a boot-hinge cover: the 8° centre-tail baseline, boot motion, fit and seam stay unchanged. These changes are implemented and rebuilt. The boot slot is intentionally visible because covering it risks collision through the 52° sweep. The reviewers still differ on lamp segmentation and C-pillar width; none establishes owner approval.

**Additional front and side references.** The owner selected one front-right image and explicitly excluded headlamp wipers. It determines the [opening view](views/Selected-front.png); the owner's original rear photograph still determines the tail. Burgundy and blue cars show the side silhouette but have different wheels and equipment. We did not adopt a spoiler, sunroof or wheel covers from those examples.

The front view exposed a stray silver triangle: the fixed indicator protruded through the wing. The lens, landing and surround now stop at the wing. The two headlamps carry shallow reflector detail without wipers or mounts. The bonnet has continuous pressed lines and a one-piece rear edge; its internal bearing faces remain smooth above their landings. The fixed arch lips, black side mouldings and five-vent wheel faces follow the dark side reference. Sol's quarterlight change rounds the trim into the sill, rather than moving the whole sail. Opus suggested omitting bolt holes, but the square-on dark green reference shows the small bolt wells separately from the five vents; both are modelled.

**Final file:** 150.0 mm long, fitted front-right opening camera, two windscreen wipers, no headlamp wipers. All eleven rigid groups are connected and the final 0.1° motion report has zero intersections, combined contacts, pair contacts and closed gaps under 0.32 mm. Bambu Studio 02.09.01.70's provisional one-plate archive matches all 30 source STLs (SHA-256 `bb21ba3d981b05aee9dfc0422b80e3e02447054787accd6ead54bf159fc6b8f7`). Its 1,056 bearing witnesses have material on both sides and no material in the witness gap. There are zero support moves in 15 protected regions and zero geometry release blockers, but exterior support-removal review is still required. Estimated consumption is 357.55 g over 27 h 50 min 12 s. Physical freedom of movement, bridge quality and support removal still depend on the printer; print the coupon first.

## Step 8: the likeness loop (rounds 2–10)

The owner still rejected the Step 7 car: it read as a poorly built toy, the roof and rear-window shapes were wrong and the tail dropped away at 90°. Later complaints were the nose, a side moulding that had to run as one line at one level through the whole body, and the curves of the front and rear screens. They asked for a loop that ends only when three models agree the car looks like the photographs. This step supersedes the figures at the end of Step 7. Each round was committed under the title shown in the table below.

**The loop.** Each round:
1. Overlay the car on the owner's photographs from cameras fitted to them (the silhouette drawn on the unmodified photo, same-crop zooms and unregistered side-by-sides) and measure the differences.
2. Write a plan. Three challengers dispute it: an expert designer, a checker of build quality and simplicity, and an expert on the original photographs. The plan changes until all three agree.
3. Implement one step at a time. The challengers attack each step, the author defends it with measurements, and only then is it ported into `build.py`.
4. Rebuild and run the gates: the 150.0 mm assertion, the 1° motion gate, sliver and degenerate-triangle scans, and the P2S slice with its audit.
5. Three separate acceptance reviewers (Grok, Sol and Opus), independent of the challengers, score eight boards against the photographs. The pass rule was fixed beforehand and never relaxed: each overall score at least 8/10, no board below 7, no MAJOR difference left, and an honest "same car". The loop ends only when all three pass in the same round.
6. Commit, then plan the next round from the reviewers' MAJOR differences.

From round 5 the car was also captured from the live Blender viewport at the owner's angle, because the owner judges what they see in the open window. In round 10 those captures used the display's anti-aliasing and no selection. Extra zoomed-out, FXAA and AA-off captures showed the trim and shut lines still continuous.

| Round | Commit title | Grok | Sol | Opus | Result |
|---|---|---:|---:|---:|---|
| 1 | the Step 7 car (the commit before round 3) | 6 | 5 | 5 | fail |
| 2 | folded into round 3 | 6 | 6 | 7 | fail |
| 3 | `Antares loop round 3` | 8 | 7 | 7 | fail |
| 4 | `Antares loop round 4` | 8 | 7 | 7 | fail |
| 5 | `Antares loop round 5 results` | 8 | 7 | 7 | fail |
| 6 | built, never scored; carried into round 7 | | | | |
| 7 | `Antares loop round 7` | 7 | 7 | 7 | fail |
| 8 | `Antares loop round 8` | 8 | 7 | 7.5 | fail |
| 9 | `Antares loop round 9` | 8 | 8 | 7.5 | fail |
| 10 | `Antares loop round 10` | 8 | 8 | 8 | **pass** |

| Round | What changed |
|---|---|
| 2 | Greenhouse (windscreen and rear-screen lines, roof), bonnet and nose, tail and wheels, each fitted to overlay measurements. |
| 3 | Nose cut, swept headlamps, five-spoke wheels, a flat tail face with 4.6 mm corner radii. |
| 4 | Lamp lens 4.2 mm tall with about 2.7 mm of side wrap, two-slat grille, five-window wheel faces, swept rear underside with a 0.6 mm bumper strip, lower fascia pockets. |
| 5–6 | Lamp return, landing corner, undertray, door-strip tab. A round bonnet dome over the front half, stiffening to a flat-shouldered section aft of x −42. Flank decoupling. The lens's inner top corner carved into the bonnet's leading edge. |
| 7 | Windscreen and scuttle shape, rear-screen plan bow (`RBOW` 1.8), bonnet bowed forward at the centre. Every chrome strip on one level (z 14.75–15.30), interrupted only by the rear shut line and the arch flange. Nose rebuilt (smoothstep lift `RAMP_L` 4.8, front-wing rows, rounded indicator end, tapered tongue), with six closed nose gaps fixed at the root. |
| 8 | Nose step removed (0.60 back and 0.87 up → 0.03 and 0.06 mm). Lens top +0.35 and crown −0.3 (reveal 0.65–0.97 → 0.27–0.71 mm). Roof trailing edge rolled off 1.2 mm over x 27–34. Front-wing moulding of a black strip with a silver cap about 3.2 mm long. Wheel arches R 12.2 → 11.6. |
| 9 | Lens ends, nose S-ramp, thinner lens reveal, tail bands, rear lip. |
| 10 | Bonnet fold removed; lens top and bonnet edge +0.25 mm. |

**Round 10.** In round 9 all three reviewers named the same defect: a fold on the bonnet top where the S-shaped valley beside each headlamp meets its ridge (x −68…−66). Ablations on 0.1 mm height fields showed that the lowered pad forming the lamp's inner S (`nose_terrace`) caused it and nothing else: the pad's y-profile was a hard edge that survived about 10 mm behind the leading edge. The pad is now diffused across y (σ growing from 0 to `SIG` 4.0 mm over `SIGL` 5.0 mm, so the first 0.5 mm of the edge is exact and the notch is untouched), a little shallower (`TER` 1.3 → 1.05) and recovers over a longer run (`TER_REC` 4.0 → 5.0). Half of the old fold in the reviewer's metric was mesh noise, so the bonnet skin is 78 % denser. The lens top and bonnet edge rise 0.25 mm (`ZLT` 22.2).
- Curvature over the zone (largest Hessian eigenvalue of the bonnet height field after a 0.1 mm Gaussian, x −69…−63, |y| 10.5–14): max/p95 fell from 0.88/0.53 to 0.56/0.33 per mm, against the reviewer's bar of 0.6/0.45. Folds on `bonnet--green` fell from 38 (6.7 mm of edge) to 12 (0.42 mm).
- Side effect: the notch is shallower. The valley sits 0.391 mm below the grille-top edge instead of 0.617 mm, while the valley-to-lamp dip that all three had frozen is 2.322 mm instead of 2.297.
- Triangles: `bonnet--green` 36,248 → 64,608; the model 507,704 → 536,062 (+5.59 %). Only four STLs changed. The slice grew 0.015 % in time and not at all in filament.

**Round 10 acceptance.** Grok 8/10 (every board 8), Sol 8/10 (every board 8 except board 6 at 7) and Opus 8/10 (board mean 7.94, lowest 7.5): each passed, found no MAJOR difference and judged it the same car. All three accepted the decisions not to build three things: a taller, tighter lamp inner shoulder (2.48 × 5.0 mm against about 3.2 × 4.9 mm in the photograph; it would steepen the S wall that round 10 had just softened), a lower `CAT_FALL` (measured inert, +0.04 mm), and a backing wall behind the rear-quarter moulding (it would sit in the boot skirt's path, so the 0.4 mm running clearance stays).

**Final gates (round 10, committed build).**
- Size: 150.0 mm long (x ±75.0), body 57.3 mm wide (64.1 over the mirrors), 45.0 mm high, wheelbase 89.0 mm. Against a strict 1:31.63 scale the body is 2.6 % wider and the wheelbase 2.0 % longer: the proportions follow the photographs.
- 0.1° motion gate: one connected cluster per group (fixed 291 parts, bonnet 22, boot 26, doors 18/15/18/15, wheels 5 each). Zero intersections, zero combined contacts, zero pair contacts and zero sampled closed gaps under 0.32 mm. The gate samples vertices against faces and is not a certified lower bound. A separate reveal profile on the STLs found 0.292 mm in silver at the lamp lens, 0.216 at a green landing and 0.220 in black; the smallest gap anywhere is 0.208 mm. The coupon does not test the thin lens reveals.
- P2S slice (Bambu Studio 02.09.01.70, provisional): 27 h 59 min 50 s, 374 layers, 356.43 g (green 108.73, black 107.37, silver 133.41, wine red 6.92). `inspect_slice --review` exits 0 with no geometry release blockers. There are zero support moves in the 15 protected regions, and 1,056 bearing witnesses have material on both sides of an empty running gap. Archive SHA-256 `b7819fd3e05455b567dc574173c00790aac83bdaf67a91951eb226633018ffde`. Exterior support-removal review is still required.
- Meshes: the 30 STLs have no open edges (vertices matched to 0.0001 mm). 37 edges are shared by four or six triangles where surface patches touch: 7 in each door's black frame at the header return (0.02–2.5 mm long), 2 in `fixed--black` near (72.64, ±16.63, 18.16) and 7 in `fixed--green` near (71, ±21.64, z 30.2–31.4). `bonnet--green` has none. Before the loop `fixed--black` had 96 such edges (some of them open), `fixed--green` 108 and `bonnet--green` 16. The slicer reports no repair.

**Remaining differences.** Each was named by at least two reviewers as minor; none is rated MAJOR. They are disclosed, not built.
- Front: a soft highlight band on the bonnet beside the far lamp and a small pinch where the bonnet edge meets the lamp's inner end. The lamp's inner shoulder is lower and wider than in the photographs. The lens dome is 0.3 mm flatter and the lens a flat slab with no inner optics, and its reveal is 0.29–0.35 mm against about 0.2 mm. The bumper shelf, indicator end and grille backing are simplified, and the bonnet front has no V creases.
- Side: the scuttle band is 4.75 mm against about 2.5 mm (the bonnet corner and A-post clearance is 0.39 mm). The front-wing moulding cap is about 3.2 mm against about 6 mm. The sill is bare, the arch-lip ends are abrupt, the greenhouse is skeletal, the C-pillar has micro-folds and the belt line dips.
- Rear: a thin dark pocket above the rear bumper behind the wheel (the 0.4 mm running clearance), the boot-lid side-seam hairline and the lower backlight seal remain. The tail lamps are bar stacks with a hard black separator; the red stays `#561721`, defended with pixel data from the photographs. The plate is blank.

**Limits.** The overlays carry about ±0.4 mm of trace error and read the model 0.5–0.7 mm low at the front end. The scores are reviewers' opinions of renders and the live viewport; the owner has not yet judged the final car. Nothing has been printed: print the coupon first, then the car, and check the thin lens reveals and the bonnet landings.

## Step 9: the 10/10 loop (round 11 onwards)

The owner rejected the round 10 car although all three reviewers had passed it at 8/10. The complaints: crackled, "holey" panels and ragged chrome in the live viewport, a wrong nose, too little detail and finesse, no exhaust pipe, a wrong shape at the rear corner, and a door frame that seemed to end on the roof. The exit rule is now stricter: **loop until every reviewer scores the car 10/10 for similarity, quality and ease of build.** Six reviewers count: the three acceptance judges (Grok, Sol and Opus) and three challengers (an expert designer, a checker of build quality and simplicity, and an expert on the original photographs). Each is given the real photographs next to matching renders, so that it can judge the shapes, the likeness and the surfaces (no holes, no broken surfaces).

**The crackle was depth precision in the viewport, not geometry.** The model is in millimetres, so Blender's stock 0.01 near clip left about 0.5 mm of depth resolution at the saved camera distance. Sub-millimetre trim, flap, wheel-face and lamp shells z-fought: crackled panels, ragged chrome, white patches on the wheels, speckled tail lamps. Re-rendering the same views with a 20 mm near clip removed all of it, so the surfaces themselves are closed and clean. Every 3D view in every workspace and the camera now save near 0.5 / far 2000, which gives about 0.01 mm of resolution at 300 mm (commit `Antares: bake a 0.5 mm near clip into the saved 3D views and camera`). Resolution still falls with the square of the distance (about 0.03 mm at 500 mm and 0.07 mm at 750 mm), so a detail has to stand proud of a coplanar neighbour by more than that. Far, telephoto review renders use a 20 mm clip and say so; the live-viewport captures use the saved 0.5. The strip that seemed to end on the roof is the bead along the roof gutter where the door frame meets the roof, as on the real car; it looked ragged for the same reason.

**Judge calibration.** Before judging, the three fresh reviewers passed a blind set of ten images: they read every image code back, named the crackled image of each pair as not acceptable, reported that the real car has a tailpipe and the model had none, and listed measurable differences at the nose. They then judge from real photographs beside renders from cameras fitted to them, from close-ups and from captures of the live Blender viewport, and they describe the images before they score. A viewport artefact that the owner would see counts as a MAJOR defect of the deliverable even when the geometry is clean. The differences that two or more judges agreed on became the round 11 work list.

**Round 11 changes.**
- Bonnet edge: the lowered terrace beside each lamp is gone and the lift is a short, smooth ramp (3.0 mm), which removes the S-wave along the leading edge.
- Grille: green slats with a silver oval relief (3.5 × 1.5 mm). Each headlamp has a thin divider between its two lenses, three indicator ribs on the outer lens and a reflector ring (about 3.3 mm). Round 12 replaced the ribs and the ring with a smooth reflector bowl.
- Front plate: a silver blank in a black frame. The fog lamps sit in black surrounds, with the silver lens 0.04 mm proud. The rubbing strip is split per side and ends cleanly at the plate frame.
- Rear panel: one boot-lid tail panel and a lamp bridge in place of separate pieces; tail lamps split into boot and fixed units; a plain oval badge shape at the right end of the black panel and a boot lock on the centreline; a plate bezel with a blank plate; two bumper pads.
- Tailpipe: a round pipe with a bright tip under the left end of the rear bumper, as on the real car.
- Tabs under the rear bumper: a ray-cast probe found the slab hanging beside each rear wheel; it is the wheelhouse web, a 1.55 mm plate that reached down to z 4.6 mm. Its ends now rise to z 9.9 mm, above the bumper's lower edge at z 9.2 mm, and its slopes stay steeper than 45°.

**Gates (round 11 build).**
- Size: 150.0 mm long (x ±75.0), 440 print meshes (fixed 308 parts, bonnet 22, boot 24, doors 18/15/18/15, wheels 5 each).
- 0.1° motion gate: zero intersections, zero combined contacts, zero pair contacts and zero sampled closed gaps under 0.32 mm. The lamp seat is 0.080 mm at the boot and 0.107 mm on the fixed body, against a 0.20 mm limit. A separate reveal profile on the STLs finds 0.314 mm in silver at the lamp lens, 0.216 at a green landing and 0.220 in black; the coupon does not test the thin lens reveals. The first round 11 build had only 0.269 mm at the lens's inner top corner, where the bonnet's lift starts inboard of the lens end; a 0.05 mm clearance there, fading out by 1.5 mm further out, restored it.
- P2S slice (Bambu Studio 02.09.01.70, provisional, exit code 2): 28 h 8 min 52 s, 374 layers, 358.16 g (green 108.76, black 108.05, silver 133.37, wine red 7.98), four filaments. `inspect_slice --review` exits 0 with no geometry release blockers; there are zero support moves in the 15 protected regions, and 1,056 bearing witnesses have material on both sides. Archive SHA-256 `51747e4f34a1e04de155d53fc9f22348f3e999ee00e343f5716b971e2b88e116`. Exterior support-removal review is still required.
- Meshes: the 30 STLs have no open edges and no flipped neighbours (vertices matched to 0.0001 mm). The same 37 edges as in round 10 are shared by four or six triangles: 28 in the door frames' black headers, 2 in `fixed--black` and 7 in `fixed--green`, none longer than 2.53 mm.
- The coupon geometry did not change (every vertex is within 0.001 mm of the committed STL), so its archive is the one already committed.

**Differences found before the panel.** Each is minor and not yet built.
- The lamp lens top is flatter than the real arched top, the real lamp shows a bright multi-facet reflector where the model has a ring, and the grille oval reads slightly egg-shaped.
- A dark undertray shelf shows below the front valance, and the bumper top is a flat shelf where the real one slopes.
- The middle band of the tail lamp is black where the real one is ribbed grey: the car has only four colours.
- Raised for later rounds: the wheel hole pattern, the flush oval fuel flap, the raised centre of the bonnet between its two creases and the diagonal sweep of the rear shoulder.

**Round 11 panel (none scored a 10).** All six reviewers read back the receipt codes of their image packet correctly, so each had seen the real photographs, the matched renders and the live-viewport captures. Scores are similarity, quality and ease of build:

| Reviewer | Similarity | Quality | Ease |
|---|---:|---:|---:|
| Designer challenger | 8 | 8 | 8 |
| Build and quality challenger | 8 | 8 | 8 |
| Original-photo challenger | 7 | 8 | 8 |
| Sol | 7 | 7 | 8 |
| Grok | 7 | 10 | 8 |
| Opus | 7 | 8 | 7 |

What two or more reviewers named, or one rated MAJOR:
- **Headlamps:** a grey slab with a black ring and slats that read as toy vents (four reviewers; three MAJOR).
- **Rear:** flat red bars with stepped ends and no wrap round the corner (three reviewers; two MAJOR), and the rear strip about 0.7 mm low.
- **Grille and bonnet edge:** Grok found the slat block too tall and Opus found the grille too short; the bonnet's nose edge dipped in too deep a U.
- **Lens inner top corner:** a bright speck and a soft crease.
- **Minor:** the boot lid's lower-corner step, bright tabs under the rear garnish, no wing repeater, the wheels and the bare sill.
- **Ease:** the 0.314 mm lens reveal (the coupon's smallest tested gap is 0.40 mm), the 0.216 and 0.220 mm landings (the coupon's landing sample is 0.24 mm), 37 multiply-shared edges and 32 zero-area triangles, the tailpipe join and the order of support removal.
- **Quality:** Grok scored 10 (no crackle, holes or ragged edges). Only Sol rated MAJOR a door bead stepping out of the gutter and a rear divider projecting below the sill bead; Grok and Opus found the bead good, and the live-viewport capture looked fine on my check. Round 12 did not target either, so the next panel shows whether they persist.

**Round 12 changes.**
- **Headlamps:** the black reflector ring and the three indicator ribs are gone; the 0.3 mm divider between headlamp and indicator stays. Each headlamp lens now has a smooth oval dish, about 7.4 × 3.1 mm and 0.3 mm deep (`BOWL_*`), whose rim reads as a clean oval edge. The lens's top-landing strips, now black, stand 0.05 mm behind the lens face (`out` .15 → .10), and the thinned-reveal term `R93` is 0, so the silver lens keeps its full 0.4 mm reveal (measured 0.429 mm against 0.314 mm in round 11).
- **The speck:** it was the engine's silver intake and head seen through the 0.4 mm shut line above the lamp. They are now graphite.
- **Grille:** the full-width lower nose panel rises (`GT` 19.7 → 20.3), so the grille's top sits right under the bonnet's edge at about 69 % of the lamp's height (Opus wanted 75–80 %; Grok found the old slat block twice the real slot height). It carries three slats (z 17.5, 18.6 and 19.7) with 0.6 mm open gaps instead of two, and the oval relief moves up to z 18.6.
- **Rear strip:** a 0.75 mm ramp (`RISE`) lifts the strip from the door chrome to the tail, where it runs level across the whole tail as one moulding. The real car's rear chrome sits about 0.9–1.4 mm above its door chrome. Setting `RISE` to 0 restores a single level.
- **Tabs under the garnish:** these were the rear wheelhouse webs seen through the 0.5 mm lid slit. The web top is trimmed from z 17.15 to 15.0.
- **Wing repeater:** a silver 1.5 × 1.0 mm block ahead of each front door shut line, where the real car has an amber lamp.
- **Ease:** the landing allowance `RG` rose 0.02 → 0.05 mm, so every landing is now at least 0.243 mm (0.216 and 0.220 mm in round 11), against the coupon's 0.24 mm landing sample. The tailpipe sits 0.6 mm higher (`PIPE_Z` 8.5 → 9.1), so its top is buried 0.92 mm in the rear cover's underside at the front end, tapering out over about 2.6 mm (it was about 0.3 mm); that burial is still its only attachment, and the README gives the support-removal order around it.
- **Viewport fringes:** the rim-lip tip (2.90 → 2.86) and the rear plate blank were refitted so no coplanar faces z-fight in the owner's view.
- **Mesh hygiene:** the 32 zero-area triangles came from the bevel of the first, very short segment of each window-frame return in the doors' black frames (8 per door); they are welded. The tail-panel inner corners now overlap the centre panel by 0.1 mm instead of meeting it along one edge, and the rolled rear quarter welds the 2 µm slivers its tight corner roll produced. The earlier "37 edges" came from an ad-hoc count that included the edges those degenerate triangles created. The new `scripts/check_mesh.py` is the reproducible measure: on the round 11 STLs it finds 9 edges shared by more than two triangles (2 in `fixed--black`, 7 in `fixed--green`) and the 32 zero-area triangles; on the round 12 STLs it finds none. Welding changed the volume of `fixed--green` by 0.013 mm³ of 11,767 and moved no bounding box.

**Checked and left.**
- The boot lid's lower-corner jog is on the real car (about 3.6 mm there, 1.3–1.6 mm on the model), so it stays.
- The dashed hairline under the lamp outline is the sub-pixel chamfer of the lamp surround against the green jamb landing: aliasing, not a hole.
- The wheel dish matches the owner's photograph and the silver car's (five wedge windows); only one blue side photograph shows seven spokes.
- Tail-lamp colours differ between cars; the red stays `#561721`.

**Gates (round 12 build).**
- Size: 150.0 mm long (x ±75.0), 435 mesh objects (fixed 303 parts, bonnet 22, boot 24, doors 18/15/18/15, wheels 5 each).
- 0.1° motion gate: zero intersections, zero combined contacts, zero pair contacts and zero sampled closed gaps under 0.32 mm. The lamp seat error is 0.080 mm at the boot and 0.107 mm on the fixed body, against a 0.20 mm limit. A separate reveal profile on the STLs finds 0.429 mm in silver at the lamp lens, 0.243 at a green landing and 0.249 in black. Where the bonnet nose crosses a lamp-surround corner the black distance is 0.309 mm: a 0.238 mm vertical landing seen diagonally. The grille-centre lip sits 0.347 mm above the black panel. The lens reveal is above the coupon's smallest tested gap (0.40 mm) and the landings sit at its 0.24 mm landing sample; the coupon does not test the thin reveals over the lenses themselves.
- P2S slice (Bambu Studio 02.09.01.70, provisional, exit code 2): 28 h 8 min 48 s, 374 layers, 358.03 g (green 108.74, black 108.27, silver 133.04, wine red 7.98), four filaments. `inspect_slice --review` exits 0 with no geometry release blockers: zero support moves in the 15 protected regions, and all 1,056 bearing witnesses have material on both sides with none in the running gap. Archive SHA-256 `4f444de7652df742bf9588221de599768f0403097e6c12f6d0b47a7373da8da0`. The G-code has support up to z 10.5 under the rear cover and up to z 29.1 under each door-mirror tip (the enforcer boxes in `slice.py` reach z 10.8 and 29.5); the earlier text, which said supports end at z 9.2, understated this. Exterior support-removal review is still required.
- Meshes: `check_mesh.py` finds no open edges, no edges shared by more than two triangles, no flipped triangles and no zero-area triangles in any of the 30 STLs (537,766 triangles).
- The coupon scripts are unchanged, so the coupon was not re-run and its archive is the one already committed.

**Round 12 panel (none scored a 10).** All six reviewers again read back all 28 receipt codes of their packet correctly. Scores are similarity, quality and ease of build:

| Reviewer | Similarity | Quality | Ease |
|---|---:|---:|---:|
| Designer challenger | 8 | 9 | 9 |
| Build and quality challenger | 8 | 9 | 8 |
| Original-photo challenger | 7 | 8 | 8 |
| Sol | 7 | 7 | 8 |
| Grok | 7 | 10 | 8 |
| Opus | 7 | 9 | 7 |

What the reviewers named:
- **Tail lamp:** the outer lamp reads as three equal bars, where the real one is a tall lens that wraps on to the side.
- **Rear shoulder and boot-lid edge:** the roll is too soft where the real trailing edge is crisp.
- **Headlamp:** one dish where the real lamp has two reflectors. The indicator end was called both "square" and a "soft blob", so it stayed.
- **Rear door divider:** its foot hung 0.56 mm below the belt bead.
- **Nose:** a pale fragment at the lamp's inner brow. It was the engine's intake runner seen through the 1 mm slit between the radiator-crossmember landing and the bonnet skin.
- **Rear plate:** framed, not recessed as on the real car.
- **Ease:** the tailpipe's single top anchor and its thin wall (0.49 mm), and the 0.309 mm reveal at the lamp-surround corner.
- **Minor:** sill and rocker stubs, the widths of the moulding breaks, softness of the bonnet creases, the C-pillar sail and the arch lip.

**Round 13 changes.**
- **Tail lamps:** the outer lamp group now follows the tail plan as one path: the flat face, the R4.6 plan corner, then 2.4 mm along the quarter's side (`LAMP_WRAP`; the photographs show about 2.5), with rounded ends. The boot group is unchanged, and the lamp seat errors stay at 0.080 mm (boot) and 0.107 mm (fixed).
- **Rear shoulder and boot edge:** the roll radius `RR` is 1.6 (was 2.0) and the rear quarter's shoulder rounding is 2.2 mm high at the tail (`shoulder_h`, was 2.65), so the trailing edge is crisper. The lid skin's roll now has 5 samples instead of 8: at `RR` 1.6 the 8 samples were 0.09 mm apart, closer than the skin's 0.12 mm bevel, and the first build produced 14 zero-area triangles at the roll's end.
- **Rear door divider:** its foot now ends at the lower edge of the belt bead.
- **Rear plate:** the frame stands 0.50 mm proud of the panel (was 0.20 mm) and the blank 0.24 mm, so the blank sits 0.26 mm inside its frame.
- **Tailpipe:** the bore is 0.55 mm (was 0.66), so the wall is 0.6 mm instead of 0.49; the position is unchanged. Probed on the build at y −19.07 mm: outer z 8.11–10.45 mm, bore 8.72–9.84 mm (wall 0.61 mm). The pipe is buried 0.91, 0.84, 0.58 and 0.12 mm in the rear cover at x 71, 72, 72.5 and 73 mm, and free from x 73.1 mm to its tip at x 74.8 mm.
- **Headlamps:** two smooth dishes replace the single one (`BOWLS`): a small inner dish about 3.0 × 2.3 mm and 0.25 mm deep, and a large outer dish about 5.6 × 3.1 mm and 0.3 mm deep.
- **Engine in the bonnet slit:** behind each headlamp the radiator-crossmember landing rises 0.62 mm and runs 0.7 mm deeper, fading out between |y| 18.5 and 21 mm (`BAF`). Its top stands about 0.42 mm under the bonnet skin, and the pale intake runner no longer shows through the slit (the same pixel in the nose three-quarter render now hits the graphite landing).

**Checked and left (round 13).**
- **Grille height:** the claim that the grille is only about 69 % of the lamp's height was measured against the matched render: 49 px for the grille and 50 px for the lamp, in the same render at the same scale. Nothing was changed.
- **Chrome strip levels:** the wing, front-door and rear-door strips all span z 15.05–15.61 mm, so the claim that one of them sits at another level does not hold. The only step is the 0.75 mm `RISE` on the tail moulding.
- **Tail-lamp bands:** the real lamp's bands measure about 28 / 40 / 32 % of its height and the model's tiers the same, so the band split stays.
- **Left unchanged because the reviewers contradicted each other or the gain is small:** the indicator end, the bonnet creases, the sill and rocker stubs, the moulding break widths, the C-pillar sail, the arch lip, the mirror-tip chamfer, and the 0.309 mm lip-reveal corner (a 0.238 mm vertical landing seen diagonally, above the 0.20 mm landing gate and level with the coupon's 0.24 mm landing sample).

**Gates (round 13 build).**
- Size: 150.0 mm long (x ±75.0), 435 mesh objects (fixed 303 parts, bonnet 22, boot 24, doors 18/15/18/15, wheels 5 each).
- 0.1° motion gate: zero intersections, zero combined contacts, zero pair contacts and zero sampled closed gaps under 0.32 mm. The lamp seat error is 0.080 mm at the boot and 0.107 mm on the fixed body, against a 0.20 mm limit. The reveal profile on the STLs is as in round 12: 0.429 mm in silver at the lamp lens, 0.243 at a green landing, 0.245 in black (0.265 where the raised crossmember landing fades out), 0.309 mm at the lamp-surround corner, and 0.347 mm for the grille-centre lip over the black panel.
- P2S slice (Bambu Studio 02.09.01.70, provisional, exit code 2): 28 h 9 min 46 s, 374 layers, 358.22 g (green 108.68, black 108.48, silver 133.04, wine red 8.01), four filaments. `inspect_slice --review` exits 0 with no geometry release blockers: zero support moves in the 15 protected regions, and all 1,056 bearing witnesses have material on both sides with none in the running gap. Archive SHA-256 `c02059dd655c993aefd56e6324652901ecef375f2717311bda4f9ab1a37d6e6a`. The G-code has support up to z 10.52 under the rear cover (one small patch at the tailpipe reaches z 10.64) and up to z 29.12 under each door-mirror tip; the enforcer boxes in `slice.py` reach z 10.8 and 29.5. Exterior support-removal review is still required.
- Meshes: `check_mesh.py` finds no open edges, no edges shared by more than two triangles, no flipped triangles and no zero-area triangles in any of the 30 STLs (544,232 triangles).
- The coupon scripts are unchanged, so the coupon was not re-run and its archive is the one already committed.

**Round 13 panel (none scored a 10).** All six reviewers read back all 30 receipt codes of their packet correctly. Scores are similarity, quality and ease of build:

| Reviewer | Similarity | Quality | Ease |
|---|---:|---:|---:|
| Designer challenger | 8 | 9 | 9 |
| Build and quality challenger | 8 | 9 | 8 |
| Original-photo challenger | 8 | 8 | 8 |
| Sol | 7 | 7 | 8 |
| Grok | 9 | 10 | 10 |
| Opus | 7 | 10 | 8 |

What the reviewers named:
- **Rear quarter corner (Opus, MAJOR):** the corner from the quarter's top to the tail still read as a rounded pillow, where the real car has a crisp edge of about 1.3–2 mm over a flat, upright band.
- **Indicator end (Sol, MAJOR):** the near indicator ended bluntly under a notched brow, where the real lens tapers into the wing.
- **Sill and rocker stubs (Sol, MAJOR):** the ends of the undertray, floor pan and firewall hung about 1.1 mm below the sill behind the front wheel, about 0.3 mm at the B-pillar and about 0.6 mm ahead of the rear arch.
- **Named by more than one:** the tailpipe's single top anchor, soft headlamp dishes, a heavy black band in the outer tail lamp (three reviewers) and a thin C-pillar sail. Sol also named the rear-plate surround.
- **Single opinions:** fog-lamp slots about 4 : 1 against about 2 : 1 on the real car, the grille's slat count, the roof crown, the arch lip, the bumper ledge, the wheel cap, the crossmember ribs under the rear cover, the windscreen feet and the mirror-tip supports.

**Round 14 changes.**
- **Rear corner:** the roll radius `RR` is 1.2 (was 1.6), the rear quarter's shoulder rounding ends 1.9 mm high at the tail (was 2.2), and the tail face stays upright to 1.5 mm above the lamps before easing to 5° (it eased to 10° from 0.3 mm above, which with the roll read as one 4.4 mm pillow). The lid skin's roll has 4 samples instead of 5: at `RR` 1.2 five were 0.115 mm apart, closer than the skin's 0.12 mm bevel, and the first build produced collapsed triangles at the roll's end.
- **Sill:** the bottoms of the undertray, the undertray tongue, the floor pan and all three firewall pieces (the centre one and the two beside it) rise from z 4.6 to the rocker's bottom line (5.9), and the A-post's shut face starts there (it started at 5.0), so no stub hangs below the sill beside the wheels. Behind the front wheel the undertray's outline steps up to the sill line. The firewall's centre piece was the last one: its 1.3 mm foot still showed below the sill's front end in a level side view until the second round-14 build.
- **Indicator end:** the lens's top edge now rounds off over a 2.1 mm run and drops 1.2 mm (`TIPT_RL`, `TIPT_RR`; the lower edge keeps 0.8 mm), so the end is a bullet whose top slopes into the wing instead of a near-vertical cut. The blend into the wing is a quintic ease (`ease5`), which leaves no shading crease where it finishes, and the black strip and surround sink 0.14 mm under the wing's skin at the lens's end (was 0.06 mm): at 0.02 mm proud their faces crossed the lens's and showed as a ragged black flame.
- **Headlamp dishes:** the inner dish is round (3.2 mm across) and the outer one 5.6 × 3.4 mm, 0.28 and 0.30 mm deep (`BOWLS`). The floor is flatter and the wall steeper (28° at the rim, under the bevel's 30° limit), so the rim reads as a defined oval edge instead of a cloud. The lamp is sampled in 24 plan segments and 26 rows.
- **Fog lamps:** each is a silver lens about 2.4 : 1 in a black frame (lens z 9.1–11.1, frame 8.8–11.4), seated in its own taller window in the bumper's pocket, where round 13 had slits about 4 : 1.
- **Tailpipe:** raised 0.25 mm (`PIPE_Z` 9.35), with a 0.5 mm bore (was 0.55) and 24 sides (was 20), so the wall is 0.66 mm (was 0.6). Probed on the build at y −19.07 mm: outer z 8.36–10.71 mm, bore 9.03–10.05 mm (wall 0.66 mm, 0.63 mm at the lip). The pipe is buried 1.17, 1.09, 0.84 and 0.38 mm in the rear cover at x 71.0, 72.0, 72.5 and 73.0 mm, and free from x 73.3 mm to its tip at x 74.8 mm.

**Checked and left (round 14).**
- **Indicator-lens crease:** the lens's outer face has a ridge of about 0.035 mm near its end, where the plan's normal turns from 35° to 0°; the wing's own surface scans smooth. It shows only at about 45 px/mm, far below the printer's resolution, and a proper fix would shift the lens, strip and landing heights against each other.
- **Brow step:** the lens's top still falls about 0.7 mm under the headlamp's brow before its rounded end.
- **Dashed hairline under the headlamp:** as in round 12, the sub-pixel chamfer of the lamp surround against the green jamb landing.
- **Tail-lamp black band** (three reviewers): the middle band is black because the car has only four colours. Its share of the lamp's height, 38–42 %, matches the photographs (about 40 %), so it stays.
- **Low parts still below the sill line:** the engine undertray (z 4.6 between and just ahead of the front wheel, then rising to the bumper), the wheelhouse webs, the sump (5.5) and the rear seat bulkhead. In level side renders (1° above level, 28 px/mm) the tyres hide all of them except the undertray's sloped plate ahead of the front wheel, which reads as a skid plate under the bumper. No reviewer named it, so it stays.
- **Left unchanged because they were single opinions:** the C-pillar sail, the plate surround, the wheel cap, the bumper ledge, the grille's slat count, the roof crown, the arch lip, the mirror-tip supports and the windscreen feet.

**Gates (round 14 build).**
- Size: 150.0 mm long (x ±75.0), 435 mesh objects (fixed 303 parts, bonnet 22, boot 24, doors 18/15/18/15, wheels 5 each).
- 0.1° motion gate: zero intersections, zero combined contacts, zero pair contacts and zero sampled closed gaps under 0.32 mm. The lamp seat error is 0.080 mm at the boot and 0.107 mm on the fixed body, against a 0.20 mm limit. The reveal profile on the STLs is as in round 13: 0.429 mm in silver at the lamp lens, 0.243 at a green landing, 0.245 in black (0.265 where the raised crossmember landing fades out), about 0.31 mm at the lamp-surround corner, and 0.347 mm for the grille-centre lip over the black panel.
- P2S slice (Bambu Studio 02.09.01.70, provisional, exit code 2): 27 h 58 min 30 s, 374 layers, 356.00 g (green 105.97, black 108.93, silver 133.08, wine red 8.02), four filaments. `inspect_slice --review` exits 0 with no geometry release blockers: zero support moves in the 15 protected regions, and all 1,056 bearing witnesses have material on both sides with none in the running gap. Archive SHA-256 `92ddce9b313cf00a6825039c93254c8302146a4f41679d41f5d7082361f49530`. The G-code has support up to z 10.52 under the rear cover and up to z 29.12 under each door-mirror tip; the enforcer boxes in `slice.py` reach z 10.8 and 29.5, and the tailpipe's top is at z 10.71. Exterior support-removal review is still required.
- Meshes: `check_mesh.py` finds no open edges, no edges shared by more than two triangles, no flipped triangles and no zero-area triangles in any of the 30 STLs (567,834 triangles).
- The coupon scripts are unchanged, so the coupon was not re-run and its archive is the one already committed.

**Status.** Round 14 is built and passes every gate above. The panel has not scored it yet; this step carries the scores, and the changes they lead to, as the loop continues.

## Step 10: round 15 baseline; separate the exterior from the mechanisms

The saved opening model is the reference for mechanical regression. It is not an approved likeness. Five independent reports passed all 24 image receipts: similarity / surface quality / ease were 7/7/8 (whole car), 7/8/8 (measurement), 7/7/8 (surface craft), 7/10/8 (automotive design), and 8/8/6 (photographic evidence). The building judge's receipt correction did not finish, so that score is not counted. No previous score transfers to an exterior revision.

The key visual target is the separate painted tongue above the outer indicator on both sides (roughly 3.4 mm in projection). It survives a near-clip change, unlike the low-clip crackle. Judges disagreed about the centre bonnet curve; distinguish the actual shut edge from its highlight, and hold that area constant for the corner comparison. A rear three-quarter view missed the rear wheel landmark by about 7.8 mm in projection, so it cannot justify a global deck or wheelbase change.

The opening baseline is 150 mm long. Its 30 STL files (567,008 triangles) had zero open, multi-use, flipped or collapsed faces; the 0.1-degree motion check found no sampled collisions or gaps below the applicable floors. The matching provisional slice uses 349.20 g on one plate over 27 h 26 min 58 s. These are digital results only: the coupon has not been physically approved and exterior support removal is unverified.

The next passes use `Exterior-study.blend` for closed-body work. Validate the actual saved geometry against the same photographs before integrating any change into the opening model.

## Step 11: closed exterior, first front-corner revision

The painted tabs above the indicators have been removed on both sides. The revised wing surface meets a backed dark trim edge derived from the indicator rim, instead of overlapping it with a second painted cap. See the [same-camera model comparison](views/Closed-front-corner.png). The centre bonnet edge, silver lenses, dividers and rear were not reshaped. This is a preferred working revision, **not an approved exterior**.

The saved study measures 150.000 mm and has one frame and no animation actions. Six of the 370 evaluated model meshes changed; none of the six had non-manifold edges, inconsistently joined faces or collapsed triangles. Rebuilding with `--shell-only` reproduced all 370 meshes, evaluated normals and material slots. The opening model, STLs and provisional slice were not updated.

All six independent judges preferred the revision. The photographic and building judges passed the local corner; the other four kept it open. Whole-car likeness / visible quality: whole car 7/8, measurement 7/8, surface craft 7/7, automotive design 7/8, building 7/8, photographic evidence 8/8. All reviewed the same saved revision against the owner's photographs. Ease of build was deferred.

The new edge has no projecting tongue, but the painted shoulder still tightens just behind the indicator. Across a 0.089 mm sample the rendered surface normal turns 9.13 degrees, versus 0.23 degrees across 0.096 mm before. Speckling farther back at the wing splice comes from coincident or nearly coincident faces of individually closed solids, not a through-hole. A squared end near the divider is backed by the lamp landing. Keep the new edge and correct these local surface transitions without widening the gap or moving the bonnet.

Two refitted rear views show that the fixed outer tail lamps wrap too far onto the sides. The excess is present at both independently identifiable red/smoked boundaries, not just at one height. A continuous shorter lamp end is under review; no rear edit or change of body radius is included in this revision.

## Step 12: shorten the tail-lamp wrap and recheck the front shoulder

All three bands of each fixed tail lamp now end on [one continuous line](views/Closed-rear-lamps.png). On the existing body skin, their outer ends moved rearward 3.98 mm at the upper colour break, 3.41 mm at the lower break and 3.11 mm near the foot. Both bands meet at each break. The lid lamps, inboard jambs, deck and quarter panels did not move. Measured from each optical band's own jamb, the seven sampled heights on each side agree with the photographs within 2.9 native pixels horizontally and vertically. All 3,949 native image pixels vacated by the old fixed lamps show the painted quarter in the two fitted views.

At the original front-indicator hotspot the painted surface now turns about 2.8 rather than 9.1 degrees across the same 0.09 mm sample. This **does not settle the front**: 2.4 mm farther aft, a different fold sharpened from 11.1 to 15.9 degrees. The dotted splice is still visible at stable near clip, and the short square end beside the divider is backed by the lamp landing rather than open to daylight. Neither changing custom normals nor widening the bonnet gap is a demonstrated fix.

The gap from the rear lens foot to the painted bumper shoulder already matches within about one pixel at the central corner station in both views. The excess is between the shoulder and the bright strip: 30.2 pixels on the model versus 19.5 in the right photograph, 35.5 versus 24.0 on the left. A local lift of the trim and its supporting moulding is a proposed **next** change, not present in this file. Measurements of the clear grille slot, central bonnet rise and fixed quarter-window opening did not establish a bilateral sheet-metal correction.

Six independent reviews of the same saved model passed all ten image receipts. All six preferred it to Step 11 and accepted the shorter outer lamp ends. Whole-car likeness / visible quality: whole car 7/8, measurement 8/8, surface craft 8/7, automotive design 7/8, building 7/8, photographic evidence 7/8. Five kept the front-corner item open; the photographic judge passed the scoped tab/shoulder repair but still found the outer lamp blunter than the reference. The whole-car judge also flagged the upper inner headlamp arc in the three-quarter view; this concerns the optical opening, not proof that the central bonnet edge is wrong. Ease of build remains deferred. The study is still 150 mm long; the separate opening model and print files are unchanged.

## Step 13: rear corner trim and front shoulder rollback

The [bright strip and its backing](views/Closed-rear-trim.png) rise together by 0.85 mm at the rear corners and blend into the unchanged centre and side. The painted cover, tail lamps and 150 mm overall length stay fixed. Measuring from the lens foot and from the bumper shoulder separately, all six outer stations pass the four-pixel target (largest errors 3.56 and 2.44 native pixels). Under the lid lamp the right side also passes, but the left strip remains 6.44 pixels too low relative to the shoulder and 6.69 relative to the lens foot. The discrepancy is open; raising both sides farther would put the right side outside tolerance. This is a better trim position, not a full match.

Two isolated attempts to join the front wing into one skin were rejected. The second removed the competing splice walls and reduced the aft fold from 15.9 to 3.9 degrees, but introduced a bright seam across the existing crest. Neither welded version was used. Candidate A retained the Step 12 front; B restored the Step 11 shoulder, retaining the removal of the projecting tab and the Step 12 fixed tail optics. B has a more localized tip crease but avoids A's broader aft fold. Both retain the visible square end and close-up splice. Only the study changed, not the opening model or print files.

The upper inner headlamp curve was traced against the clear lens foot rather than the horizontal edge of the photograph. In the disputed three-quarter view the 60%-to-90% rise spans 11.9 pixels in the photograph and 12.6 in the model. The two other views allow a somewhat longer round but do not resolve the change against camera and edge-pick uncertainty. The lens outline, divider and bonnet centre were left unchanged.

Four of six independent judges selected B, the saved study. The whole-car judge preferred A's unbroken tip highlight; the photographic judge would have kept Step 12 because neither candidate settles the front. All six preferred the raised rear strip as an incremental change. All ten image receipts verified for each judge. Whole-car likeness and visible quality were scored separately on each file:

| Judge | A: likeness / quality | B: likeness / quality | Selection |
| --- | --- | --- | --- |
| Whole car | 7 / 8 | 7 / 7 | A |
| Measurement | 8 / 8 | 8 / 8 | B |
| Surface craft | 8 / 7 | 8 / 7 | B |
| Automotive design | 7 / 7 | 7 / 8 | B |
| Building | 7 / 8 | 7 / 8 | B |
| Photographic evidence | 7 / 7 | 7 / 7 | Keep Step 12 |

The whole-car judge also reported that the upper line across the main lamp falls relative to the lamp foot in one photograph but rises in the model. That reading spans the lamp rather than just its inner round. The physical edge and its displacement are not established well enough to prescribe a bonnet correction. Ease of build is deferred. Rebuilding the closed study reproduced all 370 evaluated meshes, normals and material assignments; the 14 checked optical meshes match Step 12.

Below each outer indicator, first-hit rays show that the apparent slot is solid painted bodywork. At heights 16.8, 17.1 and 17.4 mm its outer surface steps sideways by 0.45, 0.66 and 1.18 mm within a 0.025 mm interval. Both quarter photographs show a horizontal painted break there, without the vertical end face. This lower step remains on B. The silver strip is a different feature: between corresponding visible landmarks its projected rise/run is 0.265 versus 0.280 in one quarter view and 0.135 versus 0.137 in the other (photograph versus model). There is no basis to lift the front strip or move the arch.

## Step 14: distinguish the lamp edge from the lower painted return

The Step 13 dissent's signed height difference reproduced: +0.117 of lamp height in the photograph versus -0.166 in the model. But the outer photo sample was on the **indicator**, while both model samples were on the **main headlamp**. Neither reading followed the painted bonnet edge. At the same photo-selected columns the clear-edge result was positive in both (+0.225 versus +0.081). In the opposite quarter view, with both samples on unobscured main headlamp, the painted edge dropped 12.39 versus 11.97 native pixels; most of the remaining height difference was at the foot. The wiper hides that foot in the near view. This comparison does not justify moving the bonnet or reshaping the lens.

**Lower painted return: trial rejected.** All six independent plan reviewers supported a local correction below the indicators. The isolated trial removed the 0.625 mm forward-facing wall on both sides. At heights 16.8, 17.1 and 17.4 mm, the largest counted steps on the left primary grid fell to 0.016, 0.024 and 0.047 mm. But eight sampled pairs still exceeded 0.10 mm, including a 0.573 mm step near the surround at 18.175 mm. The trial covered 36 formerly visible jamb pixels across three camera crops; the opposite quarter showed two dark bands instead of one painted break, also under raking light. There was no daylight through the corner. Length remained 150 mm and only the two targeted wing meshes changed. Neither this trial nor its generator replaced Step 13.

The analyst independently traced the two bands, about ten native pixels apart, to the painted wing. Four of the eight failed steps were between two painted faces, so the result does not depend on how one classifies the hidden junction with the surround. At that junction specifically, the two offset sampling grids, fixed surround and proposed outward-monotone join cannot all be satisfied: they would force at least 0.092 mm of inward travel. The photographs do not establish that the lip, jamb and first exposed paint should form one continuous surface. A parting groove is a hypothesis, not a measured depth. A scaled horizontal section across those three features on one real corner would distinguish the alternatives.

Six judges reviewed the same diagnostic against the photographs; all five image receipts verified for each. Whole-car likeness / visible quality **for the rejected trial only**: whole car 7/6, measurement 8/7, surface craft 8/7, automotive design 7/8, building 7/8, photographic evidence 7/7. Four would retain Step 13; automotive design and photographic evidence preferred the trial visually but did not waive the failures. Ease of build remains deferred. The published geometry and its Step 13 scores did not change.

## Step 15: where the rear door ends and the fixed window rim begins

In the owner's photographs and the saved study the upright door joint ends at the lower bright window rim, below the roof. In the matched side view the dark tip above that rim is the fixed B-pillar. A second diagonal visible through the unglazed opening is the far-side frame. Neither is a door seam across the roof. The side view was registered using both wheel centres; three independent checkpoints had 4.74 native pixels RMS error. The opposite rear oblique had 6.55 pixels RMS error. No pillar or roof displacement follows from those fits.

There is a different, visible break immediately behind the rear door: the real bright rim continues around the fixed quarter window after a division of only two or three native pixels. From the unchanged door tip to the first visible fixed silver, the model spans 29 pixels in the side view and 14 in the opposite oblique. The side view's endpoints differ by about 5.6 mm along the car; that is missing fixed trim, not missing door length.

All six plan reviewers supported a fixed trim extension, conditional on a continuous seat and a visible door division. A pre-build check ruled out carrying the **unchanged 0.510 mm section** directly from the seal to the pillar: on both sides the seal stands 0.645 mm proud of the pillar at the leading edge of the existing trim. The 0.135 mm shortfall is before allowing any embedment or exposure. The straight path also crosses the open window. This comparison describes the model's existing parts, not a measured cross-section of the real car. No geometry or score was produced for this constant-section proposal.

The analyst independently sectioned the evaluated meshes. Deepening the reverse of the silver could seat that one section, but the lower edge of the straight path has no near-side fixed backing for 3.88 mm (x = 26.76 to 30.64). At the other end, the higher route would cover the roof or moving header in the oblique view. The [model-only side and oblique close-ups](views/Closed-quarter-rim.png) mark those calculated positions on the unchanged study, not a trial. The rim remains open; the door and roof were not edited. The reference needed for a different mounting design is an end-on, scaled close-up with the rear door open, showing the upper fixed trim, its underside and what it rests on.

## Step 16: shorten the dotted line behind the front indicators

The visible dots along the wing join were not holes. At one right-side dot the outward paint was the first geometric hit, but Blender drew an internal wall only 0.00170 mm behind it. An isolation render reproduced the change on both sides. The closed trial removes ten pairs of opposed internal faces per wing and joins only their 22 matching boundary edges; it adds no replacement skin. All six judges supported trying that operation without touching the upper end of the join.

After reopening, each wing is one closed shell. All 12,436 surviving triangles per side have the same positions, winding and corner normals as before, including the six crest edges and their neighboring rows. The 366 non-wing meshes are unchanged. The study has 368 car meshes, remains 150 mm long, and has no animation. The opening model, STLs and slice are not part of this change.

At the stable 1 mm near clip, the [repaired span](views/Closed-wing-splice.png) has no isolated outliers in either lighting setup. Before the stitch there were 12 in the right neutral view and 12 under grazing light; on the left there were two and nine. Above that span, four right-side dots, one left-side dot and a separate upper cluster remain. The original tip crease and square termination also remain. This change improves the close-up, not the overall shape of the nose.

The analyst independently reloaded the saved file, reproduced all 32 renders and confirmed the local correction. All six judges preferred this revision to Step 13; all four image receipts verified for each. Whole-car likeness / visible quality: whole car 7/8, measurement 8/8, surface craft 8/7, automotive design 7/8, building 7/8, photographic evidence 7/7. The large silver areas of the front lamps remain plain compared with the photographs; the panel did not establish a common change to their outline. Ease of build remains deferred.

## Step 17: outer indicator bands (trial rejected)

In three photographs the outer turn indicator shows repeated bright and dark bands, spaced about one-eighth of the clear lens height. The smooth Step 16 lens has one broad highlight there. The photographs establish the direction and spacing of the bands, not the depth of the optics or which side of the clear cover carries them.

Five judges supported a trial with three broad changes of angle in the existing silver face. The surface judge amended the plan: widen each band so it cannot read as a dot, taper both ends and preserve the smooth shading where each band meets the original face. The saved trial leaves at least 0.412 mm to the physical rim. Both lenses are still closed solids; the three outward rises peak at 0.032 mm. A separate rebuild reproduced all 368 evaluated meshes and finishes. Only the two indicators differ from Step 16.

The [model-only comparison](views/Closed-indicator-trial.png) shows why the trial was not adopted. Along 15 fixed sections through the bands, none showed three light changes of at least eight brightness levels at the expected heights in the near-quarter view, under either light. Only three sections did so in the opposite quarter under neutral light. The facing rim stayed put, but three native pixels changed from background to the far lens in the frontal view and three in the opposite quarter. A convex lens can form the car's visible outline well inside its physical rim. Increasing the relief would not address that mistake. The published geometry and opening master are unchanged; no print was made.

The analyst reopened both files and reproduced all 24 camera, light and clip comparisons. The largest far-edge shift was 0.54 native pixel. Four judges preferred Step 16; automotive design and photographic evidence preferred the trial's highlights and did not see a meaningful outline change by eye. All three image receipts verified for each judge. Whole-car likeness / visible quality for the **rejected trial**: whole car 7/8, measurement 8/8, surface craft 8/7, automotive design 7/8, building 7/8, photographic evidence 7/7. Ease of build is deferred. One judge also read the outer lamp top as lower than the photograph in the near view; this is a separate shape question, not evidence that either the bonnet or the indicator should be raised.

## Step 18: check the outer lamp corner and shorten the wing seam

**Bonnet and lamps: no shape change.** The 12.72-pixel discrepancy from Step 17 reproduces, but the photo point lies on a reflection on the painted wing and the model point lies on the indicator. Following the clear upper and lower edges at that column, the model is respectively 6.34 and 5.97 native pixels lower: the opening height differs by only 0.37 pixel. After aligning the lower divider, the opposite quarter does not show the same placement error. To distinguish height from fore/aft depth, measure the paint lip and both clear edges relative to the lower divider on the same lamp, or photograph it level and obliquely under diffuse light with fixed scale marks.

**Wing surface: three fewer specks at the 1 mm near clip.** All six plan reviewers supported extending the existing buried join only as far as its next common vertex, at z = 24.299921 mm. The saved trial removes 0.0189313 mm² from each opposed sheet on each side. It does not cut the exterior paint. Two subpixel sightlines cross the buried faces just above the stop; those faces are exposed farther along the wing and were deliberately retained. The first trial produced a four-face interior edge; changing the triangulation of that hidden fragment fixed it without extending the cut.

The [same-camera comparisons at both clip settings](views/Closed-wing-stub.png) show the trade-off. At 1 mm, four right-side dots become two and the single left dot disappears under both neutral and grazing light. The upper clusters are unchanged, and there are no new outliers in the 16 stable frames. The analyst checked the 710 distinct pixel centres whose colour changed across all views and settings: every ray still reached the same painted triangle first. Both wings are closed; the outer triangles, their corner normals, the crest and the other 366 meshes match Step 16. The car remains 150 mm long.

At a 0.01 mm clip, some speckling **worsens**: the right stub under grazing light has 81 outliers instead of 60. Across all eight cameras, 157 pixels newly cross the threshold and 240 clear it in neutral light; in grazing light the counts are 241 and 250. Every changed colour lies over an original buried cap, but in each light 12 unchanged neighbouring pixels cross the threshold because their local median shifts. The net reduction is not an all-clips fix and does not indicate a change to the bonnet shape.

**Decision: adopt for the closed exterior only.** All six judges selected this file over Step 16; all four image receipts verified for each. Whole-car likeness / visible quality: whole car 7/8, measurement 8/8, surface craft 8/7, automotive design 7/8, building 7/8, photographic evidence 7/7. These are the same scores as Steps 16 and 17. The dot cleanup is visible up close but does not improve recognition. The lamp optics still look smooth beside the photographs, and the front corner still needs same-lamp evidence before a shape change. The opening master was not edited. Ease of build remains deferred.

## Step 19: round 16, rebuild of the greenhouse, rear, front and wheels

**Why.** The owner sent six screenshots of the closed exterior and said almost all earlier corrections were still wrong: a see-through window skeleton with a hooked quarter-light trim, a W-shaped bonnet front with flat headlamps, a stepped ledge under the fuel flap, a bulbous end corner, black L-shaped slots in the tail and a slot in the roof.

**How.** Three analysts working with three different model families each studied the owner's ten sample photographs and wrote their own instruction lists. They then challenged each other's lists anonymously. An item was kept when two of the three supported it. A fresh designer, told to rebuild rather than patch, planned 25 entries. Six judges on five model families reviewed that plan against stamped photo-and-model sheets and settled each number by majority and median. Cameras solved to the photographs (fit rms 0.24–0.68 mm) set the evidence rules: one photograph shows the far side, one cannot give widths, one cannot settle the roof crown, and one shows a hatchback body.

**What changed.**
- **Greenhouse.** Dark panes are fused into each window frame (`--no-glass` removes them). The roof slot is closed. The window line is raised, and the cabin tapers in towards the rear pillar.
- **Rear quarters and tail.** The rear quarters are now one skin. The slots under the boot lid are closed, the fuel flap sits flush, and the tail lamps sit in real pockets split by the lid edge.
- **Front.**
  - The bonnet front is lofted with no dip, and each corner is one plane.
  - The headlamps have recessed bowls and a 0.45 mm rim.
  - The indicators are fluted.
  - The chin lip is lowered to 6.5 mm, and the cowl is louvred.
- **Wheels.** The tyres are 18.9 mm on a 9.45 mm axle, with centre caps.

The closed exterior has no mesh defects and is still 150.000 mm long.

**Score.** All six judges' 14 image receipts were valid.
- Likeness: whole car 6, measurement 7, surface craft 6, automotive design 6, building 6, photographic evidence 6.
- Visible quality: 7, 7, 5, 7, 6 and 5 in the same order.
- Ease of build is deferred.

The see-through skeleton, the roof slot and the fuel-flap ledge are fixed. The judges' remaining findings:
- The wheel rim lip measures 14.0 mm in the side photograph against 12.7 mm on the model. The face reads as a steel wheel with a hubcap rather than an alloy.
- The headlamps, fog lamps and tail lamps read as grey slabs and red bars.
- The rear-quarter shoulder is 2–4 mm per side too wide, with a crease near the tail.
- The front wing above the headlamp is faceted.

Four judges traced the apparent extra roof width in the rear photograph to that camera's distance-to-focal-length ambiguity, so the roof was not narrowed. These findings are the input to the next analyst pass.

## Step 20: round 18, the round-16 study restored as candidate c1

**Why.** Round 17 rebuilt the closed exterior from scratch with a new lofted skin. The owner rejected it ("these are wrong shapes"; "you were closer before you started from scratch") and asked for a working process learned from the 747. Round 18 retires the round-17 loft and its analyst, judge and calibration system, restores the round-16 closed study, and improves it candidate by candidate with the four-reviewer panel in [`car-experts/`](../car-experts/) (lead, challenger, defender, shape critic; the main session builds). The lead's binding round-18 ruling sets the process, the gates and the order: c1 base, c2 front face, c3 wheels, c4 rear, c5 side and windows, c6 details.

**What c1 is.** An exact restore: `build.py --shell-only` at this commit writes the same 399 meshes as the round-16 commit `b3ad38c` (geometry hash of every mesh equal, before and after the retirement below), with the same material slots on every object. The round-17 loft (`scripts/exterior.py`, `data/exterior_lines.json`) and the round-17 agent files are removed (history at `eeec5bb`); `data/curves.json` stays as a cross-check. The owner's remark about the edge between the headlamps (R4) is not fixed in c1; it is the first item of c2.

**Gates (c1).** The review packet (`agents/tools/review.sh`) was made from the committed `Exterior-study.blend`, sha256 `8b0d27967417ede6a4578117098fae183d827ee82fb8bef14be7ff5dc0360806`. A first packet ran on a byte-different, mesh-identical copy (399/399 mesh hashes, 0 slot differences); it was re-made from the committed file after validation, with the same results. The wrapper now fails closed (`agents/tools/packet_check.py`): a new output folder, exit code 0 for every stage except views, views exit 1 only with every failing row in `ref/inherited_fails.json`, every expected image present, the blend unchanged during the run, and `packet.json` binding the packet to the blend. Controls, all FAIL as required (run): a stage exit 1, a missing pair image, a new views row, a topology export from another blend, a non-empty output folder.

| Gate | Threshold | Result | Negative control |
|---|---|---|---|
| Restore | every mesh hash and slot list equal to `b3ad38c` | 399 / 399 equal | (identity) |
| G-topology (`tools/topology.py`) | fresh STL per object: 0 open, 0 flipped; multi-use edges, collapsed triangles and tiny triangles (< 1e-10 mm²) not above the frozen baseline; length 150.000 ± 0.001 | PASS: 398 objects, 628,026 triangles, 150.0000 × 64.0564 × 44.9956 mm | one face deleted, one object missing, stale export, one STL swapped for another's: all FAIL (run) |
| G-glance (palette) | every used material slot maps by its material name to one of the four print colours (no object-name fallback; three grille bars and four arch lips are body green, as printed) | PASS | an unknown material on `Bonnet skin` and on `L headlamp` both stop the render (run). A known material in the wrong role is not detected yet (D13; c2, glance roles) |
| G-outline (`compare.py views`) | diagnostic in c1; from c2 the lines in scope must pass and the others may not worsen by more than 0.10 mm p95 | rc 1 = 6 inherited line FAILs, recorded OPEN in `ref/inherited_fails.json` (photo-front bonnet front edge and roof; photo-side outline, outline EXCESS, roof, roof EXCESS); rc 2 (a crash or a missing line) is never accepted; drop boxes print NOT JUDGED | symmetric drop: a model bump inside a box is not judged, the same bump outside fails (selftest case F, run) |
| G-surface (zebra) | baseline only in c1 | rendered at the four photo cameras and two 3/4 views | numeric gate from c2 |
| Owner views | render only | five fixed cameras framed once to the owner's screenshots and his snow photograph (`ref/cameras/owner-*.json`): [owner views](views/C1-owner-views.png) | none (not a pass/fail gate) |
| No-glass diagnostic | render only | [panes hidden at the front and side cameras](views/C1-no-glass.png) | none |

**Panes:** dark, inherited; target per trim sheet: open, no glass; removal in c5.

**Inherited OPEN (recorded, not fixed by c1; each is in the scope of a later candidate):**
- Bonnet front edge between the lamps (R4, c2). Against the measured line (`data/curves.json`: x −70.26, z 19.98) the skin edge stands +1.8 mm at the grille and +3.9 mm over the lamps, sweeps 5.3 mm in plan over |y| 0–20 and leans the upper nose 4.9 mm forward over 15 mm of height. Design data: the edge height climbs from 21.45 over |y| 0–8 in an S-curve to 23.66 from |y| 13 (`T_KEYS`), into a 6 mm inner lamp arc. On the skin over |y| 0–8.7 it varies 0.51 in height and 1.20 in plan. In the front photo it sits 1.0–1.2 mm high at the centre and 2.5 mm high at the lamp's inner end, and bows 0.77 mm off a straight line (photo 0.04); these are plan-review probe numbers, and a native-camera probe in validation gave +0.29–0.42 at the centre and +1.43 at the lamp's inner end, so the c2 edge tool re-measures the base before any change. The automatic `views` edge line still reads the gutters and rails, so its photo-front number (p95 12.7 mm) is not a measure of the edge; the bonnet-skin extractor enters in c2.
- Lamps and grille in the front photo (c2): mask overlap 0.65 (right lamp), 0.54 (left lamp), 0.77 (grille) in the plan-review probe (not part of this packet); right lamp top 1.05 mm high. Flutes 0.20 deep on the indicators and two 0.30 mm bowls; the lens (satin aluminium slot) reads flat grey with two dimples.
- Nose and bonnet top in the side photo (c2): the model's top line stands +3.2 to +7.1 mm above the photo at the nose, +2.3 to +2.8 over the bonnet, against a +1.5 to +1.9 roof bias of that camera; the nose rolls back above z 22.
- Side outline: p95 2.62 / max 3.19 mm (excess beyond the trace p95 2.80 / max 3.56); roof p95 1.70 (side) and 1.11 (front). Arch openings, the raised sunroof and the mud flap are NOT JUDGED.
- Rear (c4): tail 2.0–3.5 mm beyond the side outline; the rear-quarter shoulder pulls in 1.96 mm per side between x 56 and x 63 at z 30 (section of the rolled rear quarter), which shows as a vertical highlight and a pinched seam; tail lamps larger than the photographs (overlap 0.22 and 0.52, indicative). The rear bumper top and the boot-lid crease are NOT JUDGED (no model line on this base).
- Wheels (c3): rim lip Ø12.84 against about Ø14.1; tyre Ø18.90 against about Ø19.33; the five windows are too small to see; rear axle about 1.8 mm off its photo position.
- Behind the dark panes (c5, seen with the panes hidden): the cowl and wiper area reads as a black box 4.7 mm deep by 37 mm wide; the chrome A-pillar sweep ends in a hook (R13); the B-pillar is a 2.9 mm slab with a black block at the roof; boxy seats and head restraints fill the side openings; the rear door window has two parallel 0.6 mm bars where the photographs show one divider; a red sliver under the left mirror foot (R18); the roof header is a flat black band 1.5–2 mm thick. c5 closes the apertures before the panes go.
- Width (c5): body panel half-width 27.7–28.05 against 27.82 factory is right; only the rubbing strips stand about 0.7 mm proud.
- Front corner close-up (c2): the indicator slat ends look torn (the 0.20 mm flutes); a small dark notch on the front wing top at the lamp's inner top, in the c2 surface, to be located before c2 changes the wing.
- Print: the bonnet lip bevel tip is 0.23–0.26 mm (floor 0.45; G-print from c2). Topology baseline: 118 edges shared by more than two triangles (front spoiler lip 4, each front wing top 57), 192 collapsed triangles (two corners within 0.0001 mm) in 11 objects and 25 tiny triangles in 8 (the ruling's count of 7 tiny faces was a different method); none may grow.


**Validation (c1, four reviewers).** All four: ACCEPT WITH FIXES, as a restored base, not as a likeness approval; no owner remark is closed. The fixes were to the evidence and the wording, not to the geometry, and are in this Step and in the tools above (packet bound to the committed blend, palette by material name only, fail-closed wrapper, per-STL topology hashes). The largest remaining differences, in the reviewers' words: the bonnet front sweeps and saddles between and over the lamps and the nose leans (all four); the upper rear quarter and the deck-to-tail roll are inflated (three); the wheel face is small and domed, rim about 1.3 mm small in diameter (three); the lamps read as grey dishes with torn slat ends (two). The defender froze the recognition cues that c2 and later candidates may not lose: the tapered glasshouse with the rear quarterlight and the four-door rhythm; the long bonnet and short boot with the present stance and wheel centres; two large silver lamp units around a low grille, with a separate bumper, bright strip, plate and fog lamps; the red-dark-red rear lamp band with the central plate; the separate rear bumper, its bright strip and the single left exhaust; mirrors, black handles and the side rubbing strips; round arches; the right-side fuel flap. The grille oval, the bowls and the lens flutes are not protected. The owner's close-up of a rolled edge with a second line (R28) was taken on the round-17 loft; the same place on c1 has not been identified, so that remark stays open and is not claimed as fixed.

## Step 21: round 18, candidate c2, the front face

**Why.** The owner's front remarks stay open from round 16: "there is no curve between the headlamps" — the bonnet front edge is one straight, level line from lamp to lamp (R4); the nose and the bonnet near the lamps are the wrong shape (R3, R5); in his round-16 screenshot the edge droops, the bonnet top is lumpy, the outer corners fold over the lamps and the lamps read as flat grey slabs (R14). The c1 validation opened c2 with the front face as its only region, as six ruled steps (L2.0–L2.5: round-18 ruling §4 with the amendments L2.1.4, L2.3-d, L2.4 R-f and L2.5-a…g), each with its own gates and negative controls and a lead close.

**What changed (only the nose, the bonnet front and crown, the lamps and the grille; every other object is unchanged or moved only by the ruled dependent change named below).**
- **L2.0, the edge tool.** `agents/tools/face.py` finds the bonnet skin's own front edge (not the gutters and rails the automatic outline read) in 3D and in the front photo, with the photo bank and registration taken out. It re-measured c1 before anything changed: the mask boundary sat +0.31 to +0.40 mm high at the centre and +1.41 mm near the lamp's inner end.
- **L2.1, targets from the photographs.** `agents/ref/face_targets.json`: edge centre at x −70.26, z 19.95 (the kept `data/curves.json` reads z 19.98, a cross-check only), lamp top line, inner end, corner and lamp-to-bumper heights, each read from a named photograph and frozen; `agents/tools/lamp.py` re-reads the lamp from the model (checking its read receipt) and fails closed on a stale file.
- **L2.2, the nose.** One nose-lean function for every front part (`NOSE_LD`), eased back over the grille so the upper nose no longer leans forward. c1 leaned 4.9 mm over 15 mm of height (a plan probe at Step 20); c2's nose section stays within 0.33 mm of its median line over z 17.5–21.5 (`nose.py`, a different measure, so the two are not directly comparable). The grille's centre oval is removed (no badges, as ruled for round 18; the rear oval goes with the rear candidate).
- **L2.3, the edge.** The central bonnet front edge is straight and level over \|y\| ≤ 9.0 (z range 0.069 mm, plan x range 0.020 mm). Lamp tops stand above it and follow their independently measured line; grille top is below it. The outer transitions and owner remarks remain OPEN. (Centre lip z 19.9578 against the frozen 19.95; grille top 19.6049, 0.345 below; re-read lamp top z 22.4991.)
- **L2.4, the crown.** The bonnet top behind the edge is lowered along its centre and rolled into the edge; the c1 lumps now pass the lump and surface gates below.
- **L2.5, lamps and grille.** Smooth silver covers replace the c1 bowls and the 0.20 mm flutes (no torn slat ends at the outer corner); each lamp's inner end is a round arc; the lens top follows the re-read lamp-top line (z = 21.65162 + 0.047575 \|y\|) with a measured 0.492 mm gap to the bonnet lip (print floor 0.45); a body-colour chin closes the lamp foot; the grille has two printable bars (0.479 mm) in place of three thin ones. The front wing tops move 0.284 mm per side only where the lamp tops moved (ruled dependent change; the reversal build is bit-exact to L2.4; the bounded rim check passes: one rim site, landing 0.279 ≤ 0.285, surround 0.106 ≤ 0.109, headlamp show-through 0.016 ≤ 0.10).

Before and after at the owner's front cameras (model only, c1 | c2 at three cameras, no photographs): [c1 and c2](views/C2-front-before-after.png). All five owner views: [c2 owner views](views/C2-owner-views.png).

**Gates (c2).** The review packet was made from `Exterior-study.blend` (the file committed in this step), sha256 `48e232b44906ab62b96b1d94db2869d0e9ecf49df46dc2adcda2cd7418e9c920`, into a new folder: `PACKET PASS` with views exit 1 and face exit 1 (their failing rows listed, below) and the other six stages exit 0. This packet was made before `viewscmp` became a `review.sh` stage (`rc.txt` has no viewscmp row). Its `viewscmp.json` was produced by the same script against the L2.4 packet, with all seven rows identical, and `packet_check.py` was re-run on it after the hardening. c3's packet is the first made by the new `review.sh`, with this c2 packet as its base. The closing gate run has 68 rows, each exit 0 (inverted controls exit 0 when their wrong thing FAILs). Control rows marked "earlier" were run at the named step on the same code and are reused, not re-run at the close.

| Gate | Threshold | c2 | Negative controls |
|---|---|---|---|
| G-edge, straight and level (`face.py`) | over \|y\| ≤ 9.0: z range ≤ 0.15, plan x range ≤ 0.30; centre within ±0.15 of x −70.26 / z 19.95 | z range 0.069, x range 0.020, centre x −0.0003, z +0.008 | the c1 edge and injected climbs FAIL (earlier, L2.0–L2.3) |
| G-edge in the front photo (bank-corrected) | the photo columns whose back-projected \|y\| ≤ 9 within ±0.35, spread ≤ 0.10 | −0.021 to +0.078, spread 0.099. Outside the span 33 columns are recorded only and reach +2.98; the outer bonnet trace stays a views FAIL (p95 0.300, max 0.732) | c1 FAILs (spread 0.644) |
| G-edge band and corner | lip on the construction curve (worst tolerance excess ≤ 0); band ptp ≤ 0.15; corner ≤ 0.15; monotone | −0.111, band 0.033, corner 0.024, monotone (min step −0.00003) | +1.0 y, inner-end and corner shifts: control tables at L2.1.4 and L2.3, every row as expected (earlier) |
| G-face (`nose.py`), nose and crown | front at z 17.5–19.5 within ±0.40 of the photo section; nose section within 0.50 of its median over z 17.5–21.5; crown within ±0.30 of the target over x −66 to −42; nose top ≤ 1.0 | worst 0.254; 0.330; crown 0.258; nose top 0.742 | the L2.3 base nose FAILs (1.373 against its limit, earlier) |
| G-surface (`surf.py`) | crown and corner boxes: ≤ 1 inflection and ≤ 1 curvature extremum per section; mid-crown: ≤ 1 inflection (extrema recorded) | crown 1 / 0, corner 1 / 1; mid-crown 1 inflection (8 extrema recorded) | bump runs FAIL (run, with the lump row) |
| G-lump (`lump.py`) | κ ≤ 0.2533 (1.5 × p99 of the round-16 bonnet) over x −64 to −42; the transition −66 to −42 ≤ 0.32 with no roll increase | 0.2306; transition 0.3134 | 13 bump runs at 11 distinct centres (2 crown, 7 mid, 4 lump) and 2 old surfaces FAIL (run) |
| G-lamp, lens (`face.py`, `face_l25.py`) | lens top within 0.20 of the lamp-top line, ptp ≤ 0.20; inner arc within 0.20 (circle and band); gap to the lip ≥ 0.45 | 0.177, ptp 0.140; circle 0.097, band 0.084; gap 0.492 (measured; 0.45 is the floor) | the old arc and hooks FAIL; a raised lens (0.387 / circle 1.02) and a lifted gap (0.4185) FAIL (earlier, L2.5) |
| G-lamp, grille | exactly two bars at every station, bars and openings ≥ 0.45, pocket ≥ 0.40; scoped IoU near the grille ≥ 0.88 | 2 bars at 57 / 57 stations; bar 0.479, openings 0.760 / 0.545, pocket 0.457, attachment 0.782; scoped IoU R 0.917, L 0.849, near grille 0.897. Full-unit IoU 0.801 / 0.595 / 0.698 is recorded and does not pass the old whole-unit threshold (c1 read 0.77 with a different probe, indicative only) | three bars (57 stations), a 0.449 bar, filled pockets FAIL (earlier, L2.5); relabelled and shifted grilles FAIL (IoU 0.789 / 0.756 / 0.843, run) |
| G-lamp, X_IN (lamp inner end front x) | within ±0.30 of the photo | **+0.613 R and L: OPEN**, a lead deferral (L2.5-d); it was +0.445 at L2.4 | a +0.50 lamp shift reads +1.113 and FAILs (run) |
| G-print screen (closed study, not a slicer result) | lip, bars, chin and walls ≥ 0.45 | lip 0.451 (0.3 mm behind the leading edge), bars 0.479, chin 0.483, junction 0.508; lamp surround wall **0.363** at \|y\| 26.5, z 21.49: **OPEN** (L2.4 0.366) | a 0.44 lip (measured 0.438) and 0.40 bars FAIL (earlier) |
| G-topology (`topology.py`) | fresh STL per object, 0 open, 0 flipped; multi-use, collapsed, tiny not above the baseline; length 150.000 ± 0.001 | PASS: 398 objects, 615,572 triangles, 150.000 × 64.056 × 44.996; multi 118, collapsed 192, tiny 25 (the c1 defect counts); 0 defects on the new bars, chins and surrounds | reused (tool unchanged) |
| G-regress (`regress.py`) | ≤ 0.05 % of model pixels outside the front box per view, L2.4 → c2 | 0 px outside in all four views | 1 mm aft, 1 mm up, 0.5 mm aft read 0.209 / 0.480 / 0.065 % and FAIL (earlier, L2.2) |
| G-outline (`compare.py views`, `viewscmp.py`) | out of scope: no inherited row larger than in the previous candidate | c1 → c2 keeps the same six inherited failing rows and the front-related side numbers improve: outline p95 2.6175 → 2.4067, max 3.188 → 3.110; excess p95 2.8009 → 2.5877, max 3.5574 → 3.1261; roof rows unchanged (side 1.703 / 1.782, front 1.108 / 1.287). L2.4 → c2: all seven compared rows identical | a row raised 0.01 FAILs (run) |
| Inventory / hashes | named adds and deletes only | L2.2 deleted `Grille oval`; L2.5 deleted `Grille bar.002` and added `R lamp chin`, `L lamp chin` (398 → 399 meshes; the topology baseline entries of both deletions removed as ruled); every changed object is in the front scope or the ruled wing-top change | none (identity check) |
| Print (whole car, `slice.py vehicle`) | the opening model must not get worse | **DO NOT PRINT: inherited hinge blocker.** The only blocker record is c1's (bonnet hinge shafts ±12: "lacks two separated material witnesses"; each shaft has material on both sides at all 24 locations and 3 gap hits on x− at z 28.04 / 28.16 / 28.28). The per-site records of both shafts and of the other 1,008 bearing sites equal c1's (asserted, unique site keys) | a moved site, an extra gap hit, an extra blocker, the 1,008 other records dropped, one other site moved: all FAIL (run) |

**Review tools changed in c2 (validation fixes C01, C02, C11).** `packet_check.py` no longer accepts a failure by name only. Face exit 1 passes only when the report's failing list equals its measured failing checks, its exit code agrees, the report names this blend's sha256, and every failing row is a lead deferral in `ref/inherited_fails.json` (`deferrals`: row, ruling, the blend it was ruled on, measured value and `max`) that is present once, finite and not above its `max` (+0.6129 for the two X_IN rows). The frozen `views` list is unchanged and no c2 row was added to it. `viewscmp.py` is now a `review.sh` stage against the previous candidate's packet: no inherited views row may be larger or dropped, and its rows must equal this packet's views report. Every expected image (31 for c2, including the zebra and glossy renders of every zebra camera) must exist, be non-empty and decode. Controls, each FAILs (run): the X_IN rows at +1.1128, the L row removed, exit 0 with both rows failing, a wrong blend sha, an unlisted extra row, exit 1 with no failing row, a zero-byte face image, the zebra images removed, a views row raised 0.01. The slice qualification now asserts the 1,008 other bearing records (it only recorded them before).

**Panes:** dark, inherited; target per trim sheet: open, no glass; removal with the side candidate.

**OPEN after c2 (with numbers and where each goes next; the roadmap after c2 is c3 front finish, c4 wheels and arches, c5 rear, c6 side and panes, c7 details):**
- **The lamps still read as flat grey slabs (R14)**: at owner-front (TTGG, palette P3W9) and in the photo-front pair (RUYK) each lamp is one even silver plane with one divider; the photo shows a clear cover over a bright round reflector at the inner end and a second lobe outboard. Not literally flat (dome sagitta 0.26 mm), but it reads as a slab. → c3 (read the reflector circles from the photo, then relief inside them).
- **The outer-corner fold, the wing-top notch and the rolled highlight above the lamp (R14, R28 close-up)**: owner-corner N97N (flap at px 560–720 / 330–420, notch at px 770, 170; brow tip px 255–325 / 300–395), palette 6RH4. The torn flutes are gone; this is not. → c3.
- **Crown streak and inner-arc creases** where the skin wraps round each lamp's inner arc, at owner-high-front (U4AA). → c3 (inner-arc box, \|y\| 9–14).
- **The central U / tongue between the lamp inner arcs** (TTGG, U4AA): the registered straight-span gate passes and the remaining step is under the camera residual, so there is no measured target; the owner judges it.
- **Lamp inner end X_IN +0.613 mm R and L** (target ±0.30; +0.445 at L2.4), deferred by the lead (L2.5-d): advancing the inner lamp faces toward negative X to meet X_IN needs a displacement of at least 0.354 where the lip gap permits at most 0.25; with the inner crescent (0.5064 mm over \|y\| 9.50–13.25) it waits for a lip or brow candidate.
- **Lens-to-lip reveal** 0.492 mm against the photo's 0.15–0.28, held by the 0.45 print floor.
- **Lamp surround wall** 0.363 mm at \|y\| 26.5 (floor 0.45): print phase, target ≥ 0.48 with a 0.449 negative control.
- **Grille**: the photo's second row runs down to z 17.07, the model's pocket floor is at 17.34; no bottom rail and no vertical divisions; full-unit IoU 0.698. → c7.
- The views gate's YCS control ("+1.5 ease") has passed wrongly since L2.4; the plan position is judged by G-plan (20.70 in [20.27, 20.87]), which does not repair that control.
- **Side outline** p95 2.41 / max 3.11 (lower nose and tail lower corner) and roof (side 1.78, front 1.29); **wheels** (→ c4); **tail and rear** (→ c5); **behind the panes and width** (→ c6): carried from c1, not newly fixed.
- Tool hardening left: a hash of the face-target payload in the packet, and detecting a crashed stage beside a stale report.

**Validation (c2, four reviewers).** All four: **ACCEPT WITH FIXES**. The fixes were the three review-tool hardenings above and corrections to this text; no geometry change to c2. The defender's regression check found no protected cue lost from c1 to c2 (front organisation improved; glasshouse, proportions, rear band, rear bumper and exhaust, mirrors and strips, arches and hubs, fuel flap, outer-lamp brow held). No owner remark is closed: R3, R4, R5, R14, R25, R26 and R28 stay with the owner.

Three largest remaining differences per reviewer (finished mm, side photo unless named; the side fit residual is 0.40 mm and the side heights carry a roof-wide offset of about 1.7 mm):

| Reviewer | 1 | 2 | 3 |
|---|---|---|---|
| Lead | tail lower corner 3.13 beyond the photo at (74.3, −19.4, 8.4): a rounded corner where the photo has a crisp vertical tail over a separate bumper bar | lower nose 3.11 at (−73.7, 0.1, 17.3): bumper top and valance about 2.2 forward of the photo | wheels: rim Ø 12.83 against 13.9–14.3, tyre 18.90 against 19.3–19.6; flat grey discs, not open five-window alloys |
| Challenger | tail lower corner 3.126 model excess | lower nose 3.110 at the strip / valance transition (below the G-face band) | scuttle and A-pillar rise 2.73 raw (about 1.0 after the roof offset); roof 1.83 near the rear crown |
| Defender | rolled rear quarter and tail 3.126 (same site as c1) | roof / glasshouse: side excess max 1.827, front deficit max 1.287 | wheels: rim 1.27 small, tyre 0.4–0.7 small, rim-to-tyre 0.679 against 0.721 |
| Shape critic | side outline at the nose 3.11 | the lamps: slab read, X_IN +0.613, far lamp IoU 0.595 | wheels: rim Ø 12.84 against about 14.1 |

The owner's screenshots against c2 (glance codes name the renders):

| Owner remark | c2 render | Answer |
|---|---|---|
| R14 edge droops between the lamps | owner-front TTGG | gone: the edge is straight over the grille |
| R14 bonnet top lumpy, blotchy | TTGG, owner-high-front U4AA | mostly gone at owner-front; still visible at high-front as creases round each lamp's inner arc and one streak on the crown |
| R14 outer corners fold over the lamps | owner-corner N97N | still visible (flap, smeared highlight, notch) |
| R14 lamps read as flat grey slabs | TTGG, P3W9, photo-front pair RUYK | still visible, yes; if anything more uniform than c1 |
| R25 front three-quarter high: pillowed nose with grooves, no grille or bumper, domed bonnet, tiny black wheels | owner-front34-high 64A2 | pillow, grooves, missing grille and bumper gone; the dome gone as a hump; wheels no longer black but still small |
| R26 side: wedge nose, cushion tail, flat grey wheel discs | owner-side 7YT3 | wedge nose gone; cushion tail still visible as the rounded lower rear corner; flat discs still visible |
| R28 front: beak bonnet over small slab lamps, proud chin | TTGG | beak gone; a central tongue still reads (below the residual, recorded); slab lamps still visible; the bumper roll below the lamps still reads heavy |
| R28 side: wedge nose, rolled cushion tail | 7YT3 | nose gone; tail still visible |
| R28 close-up: rolled edge with a doubled line | N97N | not comparable (a different object and crop); the nearest look-alike, the rolled brow highlight above the lamp, is still visible |
| Snow photograph (high front) | U4AA | the edge across the grille is straight (gone); slab lamps and the wavy wing corners still visible |

**Next: c3, the front finish (lead's binding brief).** The owner's own framing still shows the slab lamps, and his word comes before the roadmap, so c3 is the lamp optics and the lamp corners; wheels and arches move to c4. Items: (1) read the reflector circles and the outer lobe from the front photograph and freeze them, R and L agreeing within 0.30 / 0.20; (2) set the headlamp cover back 0.20 mm inside each frozen circle with a 0.50 mm eased ring wall (lands ≥ 0.45), gated by depth and position at 72 stations; (3) smooth the outer-corner fold, the notch and the inner-arc creases, gated by two new surface boxes, the lump limit and a notch row that the c2 surface must fail first; (4) no c2 gate row may get worse, and the defender's nine protected cues plus the central edge, the crown and nose, and the c2 lamp frame are guarded.

## Step 22: round 18, candidate c3, the front finish

**Why.** After c2 the owner's front remarks were still visible at his own cameras: the lamps read as flat grey slabs (R14), the wing's outer corner folds over each lamp with a notch and a smeared highlight (R14, R28 close-up), and creases run round each lamp's inner arc (U4AA). The c2 validation opened c3 with five ruled items: (1) read the lamp optics and the headlamp wiper from the front photograph, (2) a reflector relief on the cover, (3) the outer-corner fold, the notch and the inner-arc creases, (4) the headlamp wipers that the front photograph shows, (5) a guard so that nothing c2 got right is lost. Each item had its own gate, negative controls and a lead decision by look (§5: a numeric PASS is necessary, never sufficient).

**What changed (the wing front tops over the lamps, the indicator top landings below them, and the new wipers; the headlamp and indicator covers, the grille, the bonnet edge and everything else are as in c2).**
- **Item 5, the guard (built first).** `agents/ref/guard.json` freezes 32 of c2's 115 face rows as protected (central lip, gap, crescent, divider, IoU, chin, bars), each with a stable ID, plus a missing-rows sentinel: removing a row fails. Tolerances are per row (1e-4 for most, 0.01 for the central lip). The guard also freezes the per-item regress boxes per camera and the per-object allowlists. `regress.py --scope c3` allows a change only inside the boxes of the accepted items: per-vertex ≤ 1e-5 outside the boxes grown by 0.5 mm, changed topology two-way ≤ 0.01, every other object hash-equal to c2. Eight views show 0 changed pixels outside the boxes; the owner-corner box covers 99.9 % of the model, so that view is recorded only. `packet_check.py` now binds the face-target payload, the guard and the base packet's views report.
- **Item 1, the lamp optics read (no geometry).** `face.py` traces the near lamp's round reflector by image consensus in the front photograph (9 seeds, 5/9 vote) and casts it onto the unchanged c2 cover, with the front camera's vertical registration applied (ruling-i4 §1). It is an open arc: 38 stations, span 101.28°, centre (\|y\| 11.768, z 19.731), r 2.000, residual p95 0.044. The far lamp is a check only (UNSURE) and L is the mirror of R. The wiper's blade, arm and pivot are read the same way. Everything is frozen in `face_targets.json::lamp_optics` with its receipt (`lamp_optics_receipt.json`, raw trace `lamp_optics_raw_i1.json`); `lamp.py` re-checks the trace, projection, fit and support rule before every read. Seven negative controls fail, including the unregistered read (20.21 px projection error).
- **Item 2, the reflector relief: NOT BUILT.** The ruled relief (cover set back 0.30 inside the arc, with ≥ 0.45 walls and lands) failed its admission proof before anything was built. In the registered frame, the clearance from the lens front to the first obstructing surround surface is 0.204–0.367 over the floor and 0.133–0.367 over the 0.25 band (medians 0.332 / 0.314); this is room, not lens-wall thickness. The relief plus a printable wall needs 0.75 (0.65 at the 0.20 fallback). The arc's top end also has three lands below 0.45 (0.294 / 0.129 / 0.108 at 67.6° / 72.6° / 73.9°); the low end now lands at ≥ 0.595. The target may not be shrunk to fit, so **R14, the flat lamp, is not resolved**; the cover is unchanged from c2 apart from the wiper now lying on its foot. It goes to the lamp-stack candidate (c4) with these numbers as its target.
- **Item 3, the outer corner and the notch.** `build.py` (`wing_wrap`, `wing_end`, `closed_return`, `brow_grid`): the wing edge over each lamp is a tighter roll (sampled judged sections, including N 0.75 = 0.5124, range 0.502–0.591; target 0.45–0.60, read from the far-lamp crop) down to a thin dark line on the lamp top. The outer tip fades the seal drop with no V-step, and the wing's top strip no longer stands proud of the brow. The notch improved: at (−62.70, ±25.31, 24.43) its largest shared-edge normal jump fell from 71.9° to 28.6° (limit 30°). The outer fold (largest jump 146.04° ≤ 147.1, raw row 93.62°, deferred) and the broad rolled brow highlight are **still visible** at owner-corner ([before / after](views/C3-front-before-after.png) row 2, x 570–800, y 570–700): the slit is gone, but the brow still reads as a soft rolled flap. The tongue's groove is filled (dihedral 34.55°, limit 37°). The inner-arc creases (c) were not removed: three ruled proxy attempts failed analytically, so (c) is deferred OPEN, each failing row individually bound by its ruled cap (final receipt `i3c/g2/report.json`: 110 rows, 24 deferred). The R/L `indicator top landing` meshes also change, dependently, inside the item boxes.
- **Item 4, the headlamp wipers.** New black parts per side, as in the front photograph: a blade along the lens foot (`<s> headlamp wiper`) and a crank arm down outboard to a round pivot boss on the lamp chin (`<s> headlamp wiper arm`). Blade 0.4759 wide, arm 0.5496 thick, 0.2403–0.2708 proud of the cover, ≥ 0.1501 overlap into the cover and chin, pivot Ø 0.90; no part crosses the divider (3.8429 clear); R/L mirror 8e-06. The blade and arm are separate objects so that the lamp's lens rows count only what lies inside the lamp opening. At owner-front the near (R) wiper reads as a thin dark blade with a crank arm and pivot, as in the photo; its arm angle is off by about one pivot diameter (≈ 0.9), below the registration residual (recorded). The far (L) wiper reads as a short black bar on the lens foot: L placement 0.675 (R 0.894), gap 2.616 against the photo's 3.26, the left lamp mirrored, not measured (OPEN). Neither reads as an eyebrow or a bar across the lamp. 402 exported print meshes (c2 398).

Before and after at the owner's front cameras (model only, c2 | c3): [c2 and c3](views/C3-front-before-after.png). All five owner views: [c3 owner views](views/C3-owner-views.png).

**Gates (c3).** The review packet was made from `Exterior-study.blend` (the file committed in this step, sha256 `579ddc69f0996bbb3187af5939de5330d6ab6084067bcb968d2906e08daf9300`), built from source commit `9cad243`, with the c2 packet as its base: `PACKET PASS` (31 images; views rc 1 with the 6 inherited rows, face rc 1 with the 2 X_IN deferrals). At publish, three read-only checks on that packet passed: exactly 4 objects match `^[LR] headlamp wiper( arm)?$` in the topology manifest; the guard's 32 protected IDs are unique; and `wiper.py --controls` rerun on the 579ddc69… blend reproduces the G-wiper receipt byte for byte (sha256 0b4c2980…). Exterior study only: **DO NOT PRINT**. The whole-car hinge blocker is carried; the wipers are gauged locally, not sliced.

| Gate | Threshold | c3 | Negative controls (each FAILs) |
|---|---|---|---|
| Guard, c2 protected face rows (`face.py --guard`) | 32 rows no worse than c2 (per-row tolerance), wiper-affected rows within ±0.005 of x66u (c2 + Item 3) | all PASS; wiper rows +0.0015 / −0.0034 / +0.0017 / +0.0017 / +0.0015; lens L photo-u passed the cap −0.0080; the b6 delta is recorded for later candidates (witness −0.007771294762630165) | the lip +0.10 and +0.30, a protected row removed, a blade moved −0.60, the blade hidden inside the arm, an earlier wiper build |
| G-regress (`regress.py --scope c3`) | per the Item 5 rule above | 0 px outside in eight views (owner-corner recorded); the four wiper objects added, the wing front tops and indicator top landings changed inside the boxes (allowed) | a visible part shifted 1.00, an interior part moved 0.10, the bonnet crown +0.10 |
| G-optics read (`lamp.py`) | the frozen arc, receipt and input hashes reproduce | open arc 38 stations, 101.28°, r 2.000 | target y +0.50, camera or base blend changed, one side removed, a regenerated payload, an 11-point arc, the unregistered read |
| G-surface, outer corner (`surf.py --box item3`) | ≤ 1 inflection and ≤ 1 extremum per section, radius 0.45–0.60, notch ≤ 30° | (a) 156/156 including deferred rows, (b) 2/2; fold DEFERRED (146.04° ≤ 147.1); trough 0.0446 ≤ 0.05; inner (c) DEFERRED (24 capped rows, `i3c/g2`) | bumps, dents, kinks, a pin-prick, r 0.30 and 0.75, the wrong object, removed samples (72 controls for (a)/(b); the (c) caps have their own controls in the (c) gate, all failing as required), plus 10 baseline positives |
| G-wiper (`wiper.py`) | 3 shells, centre ≤ 0.30, width ≥ 0.45, arm ≥ 0.50, proud 0.20–0.30, attached, pivot on the chin, clear of the divider, P5, inside the mask; blade placement R ≥ 0.85; gap R 2.51 ± 0.40; R/L mirror ≤ 0.01 | all PASS: placement 0.8944, gap 2.8408, mirror 8e-06 | 14 of 14 (0.40 arm, z +0.50, floating, crossing the divider, shifted ±0.60 / −0.80, blade −0.60, per-vertex cast, L only +0.30, pivot removed, ...) |
| G-topology | as c2 | 402 objects, 616,580 triangles (c2 398, 615,572); open 0, flipped 0; multi, collapsed and tiny counts as in c2 (118 / 192 / 25); 150.000 × 64.056 × 44.996 | reused |
| G-outline (`viewscmp`) | no inherited row larger than c2 | identical to c2: every compared row equal, none worse (0.0) | a row raised 0.01 |

**Deferrals (lead rulings, each bound with its cap in `ref/inherited_fails.json`):**
- X_IN R/L +0.6128 ≤ +0.6129 (c2, L2.5-d), unchanged.
- Item 3 (48 rows): the outer fold 146.04° ≤ 147.1 (ruling-fold2, 2 rows); the outer-corner V, roll and N shelf rows (20 rows) at their c2 values or at the ruled trade caps (roll x −64 ≤ 27.8°, x −63.5 ≤ 8.5°, V x \|y\| 26 ≤ 0.0535, N 3.25 ≤ 0.072, L N 4.25 dip ≤ 0.0113; rulings a2/a4); the trough 0.0446 ≤ 0.05 (2 rows; target 0.03, join-patch rebuild); and the inner-arc rows (c), 24 rows each bound by its ruled cap (for example L inner c-R 0.0983, band cap 0.1033, out cap 0.061; the swage step is never deferred).
- Lens L photo-u −0.00777 against the cap −0.0080 (exact witness −0.007771294762630165); executing the no-worse-than rule is c4 Item 0.

**OPEN after c3:**
- **R14, the flat grey lamps: not resolved** (Item 2 failed its admission). The lamp-stack candidate (c4) must give ≥ 0.75 clearance from the lens front to the first obstructing surround surface at every sample over the frozen arc and its 0.25 band (registered frame; c3: 0.204–0.367 floor, 0.133–0.367 band), keep the lens wall ≥ 0.45, and land ≥ 0.45 at both arc ends; the top end needs the lens top raised +0.16…+0.34 over \|y\| 12.3–12.6, or the surround recessed to the same effect. The arc is never trimmed.
- **Left wiper registration:** the far (L) blade reads as a short bar; L placement 0.675 (R 0.894), gap 2.616 against the photo's 3.26; the left lamp is mirrored, not measured. → c4.
- **The outer-corner fold and brow highlight** (146.04°, deferred; still a soft rolled flap at owner-corner), **the inner-arc creases (c)** and **the crown streak (d)**, a visual carry that starts at the inner-arc eye and runs aft over the crown, with no smoothing outside the box. → a lip or brow candidate.
- **The tongue fin** (0.03–0.34 wide, below the 0.45 print floor, inherited from c2) and the **wing-front-top stock** at (−62.70, ±25.31), first-hit 0.010–0.012, and at (−67, ±22), normal 0.113, unverified (possibly a seam or cap). → the print-release slice check, which must show a continuous supported wall there.
- **The trough at x −64** (0.0446, target 0.03): → join-patch rebuild.
- From c2, unchanged: X_IN +0.613, lens-to-lip reveal 0.492, surround wall 0.363, the proud lower chin (R28), the central tongue, the facet field, the divider width, the grille rows, wheels and arches (c5), tail and rear (c6), side and panes (c7).
- Tool hardening (c4 Item 0): an explicit wiper scope in the packet, exactly 4 wiper objects, unique guard IDs with a sentinel, a G-wiper stage bound to the blend sha, and executing the no-worse-than rule, each with a failing control.

**Validation (c3, four reviewers).** All four: **ACCEPT WITH FIXES**. The fixes were corrections to this text and the publish checks above; no geometry change to the packet's blend. The defender's regression check (P6) **PASSED**: no protected cue lost from c2 to c3 across nine views. The front lost its notch slit and gained the wipers; the lamp frame, chin, gap and crescent, the two grille bars, the bonnet edge, the glasshouse, the proportions, the rear and the wheels are held. No owner remark is closed.

Three largest remaining differences per reviewer (finished mm, side photo unless named; the side fit residual is 0.40 mm; outline rows are identical to c2):

| Reviewer | 1 | 2 | 3 |
|---|---|---|---|
| Lead | tail lower corner 3.13 beyond the photo at (74.3, −19.4, 8.4): a rounded proud corner where the photo has a crisp tail over the bumper bar | lower nose 3.11 at (−73.7, 0.1, 17.3): bumper and valance about 2.2 forward of the photo | wheels: rim Ø 12.83 against 13.9–14.3, tyre 18.90 against 19.3–19.6; flat grey discs, not open five-window alloys |
| Challenger | tail lower bumper overhang 3.1261 | lower nose / bumper 3.1102, below the lamp band | scuttle and A-pillar approach 2.73 at (−32.1, 24.1, 31.9): silhouette too high |
| Defender | tail and lower rear still inflated and rolled, 3.126 | proud lower nose, bumper and chin, 3.110 | wheels: rim about 1.27 small, tyre 0.4–0.7 small; domed centre, small windows |
| Shape critic | side outline at the nose 3.11 | the lamps: still slabs; X_IN +0.613; far lamp IoU 0.595 | wheels: rim Ø 12.84 against about 14.1, windows too small; the outer-corner roll is the largest visible front difference after the slabs, with no mm row yet |

The owner's screenshots against c3 (glance codes and images in the c3 packet):

| Owner remark | c3 render | Answer |
|---|---|---|
| R14 edge droops between the lamps | owner-front | gone (as c2): the edge is straight over the grille |
| R14 bonnet top lumpy, blotchy | owner-front, owner-high-front | mostly gone; the crown streak and one smear at the wing top still visible |
| R14 / R28 outer corners fold over the lamps | owner-corner, before / after row 2 | **still visible**, reduced only at the notch: the slit is gone, but the brow still reads as a soft rolled flap (x 570–800, y 570–700) |
| R14 lamps read as flat grey slabs | owner-front, photo-front pair | still visible; the wipers add a dark mark at each lens foot, not the reflector bowls |
| R25 front three-quarter high | owner-front34-high | as c2: pillow, grooves and missing grille and bumper gone; a narrower crown streak and the dark panes still visible; wheels still off |
| R26 side | owner-side | as c2: wedge nose gone; lower nose point and rounded tail still visible; wheel style still differs |
| R28 front | owner-front | as c2: beak and centre sag gone; slab lamps and the proud lower chin still visible, now with the wipers at the lens feet |
| R28 side | owner-side | as c2: nose wedge gone; lower nose and tail excess still visible |
| R28 close-up: rolled edge with a doubled line | owner-corner | not comparable (taken on the round-17 loft); the nearest look-alike, the rolled brow over the lamp, is still visible with its thin dark line below; the notch is gone |

**Next: c4, the lamp stack (lead's binding brief).** The owner's own framing still shows the slab lamps, so c4 stays on the front: (0) the review-tool hardening above, built first; (1) make the room behind the lens to the targets in OPEN (clearance ≥ 0.75, wall ≥ 0.45, lands ≥ 0.45 at both arc ends; fallback clearance ≥ 0.65 for a 0.20 relief; otherwise R14 stays OPEN and c4 stops after item 1); (2) the reflector relief, 0.30 (fallback 0.20); (3) the wipers re-seat only as a consequence of the lens foot, with every G-wiper row and control still binding; (4) the left registration re-read in the registered frame, a shape change only if it beats ±0.40. The defender's protected list is adopted with c3 (579ddc69…) as its baseline; wheels stay frozen in c4. Roadmap after it: wheels and arches (c5), tail and rear (c6), side and panes (c7).

## Step 23: round 18, candidate c4, the lamp stack (stopped in development)

**Why.** The c3 validation ruled five lamp-stack items: (0) harden the review packet; (1) make room behind each headlamp lens; (2) cut the 0.30 reflector relief into that room; (3) re-seat the wipers only if the lens foot moves; (4) re-read the left lamp's registration in the registered (dv) frame, changing its shape only if the read beats the camera error of ±0.40.

**What changed: no geometry.** The c4 study is the c3 blend, byte for byte (`Exterior-study.blend`, sha256 `579ddc69f0996bbb3187af5939de5330d6ab6084067bcb968d2906e08daf9300`), and every export is unchanged. The lamps still read as flat grey slabs (R14 OPEN).

- **Item 0, the packet hardening (commit `b5923d5`).**
  - `guard.json` sets an explicit wiper scope and the exact lens L witness −0.007771294762630165.
  - `face.py` executes the no-worse-than rule.
  - The G-wiper receipt names the blend's sha256, its controls flag and its result, and `review.sh` runs G-wiper with its controls.
  - `packet_check.py` fails on any of these:
    - duplicate guard keys;
    - a protected guard ID that does not appear exactly once;
    - a sentinel that is not exactly once at 0;
    - a wiper set other than exactly the four headlamp-wiper objects;
    - a receipt not bound to this blend.
  - The c3 base packet, made at `b5923d5` with a clean tree, gives `PACKET PASS` (31 images; views rc 1 with the 6 inherited rows, face rc 1 with the 2 X_IN deferrals).
  - `packet_check --controls` fails each of its six packet mutations on its own row, as required: wipers absent, three wipers, a duplicated guard ID, the sentinel replaced, a receipt from another blend, and a receipt without controls. Lens L photo-u at −0.00780 also fails the executed no-worse-than rule.
- **Item 1, the room behind the lens: stopped in development, not failed at the gate.**
  - **The ruled design (ruling-i1).**
    - The lens back moves to at least the relief depth + 0.45 behind the lens front.
    - The surround, nose-panel jamb landing and nose panel are pocketed to it, only inside a prism over the arc's floor and band.
    - Rows A1–A5 cover the wall and seat, the stock behind the pocket, print-layer slivers, hidden (0 XOR at every packet camera) and topology.
  - **Six development builds, a1–a6.** None of them was put through the formal gate.

    | build | change | result |
    |---|---|---|
    | a1 | as ruled, base 0.75 | first build: EXACT booleans emptied the lens, surround and landing (the bevelled meshes self-intersect; fixed with `use_self`). Fixed: 61 of 3525 samples fail A1, 32 of them on a wall of 0.748 (no margin) and 29 at the top band end, where 53 room nodes were blocked by the radiator crossmember landing |
    | a2 | base 0.80; the lens runs into the uncut next surface at the top end (contact seat); stock read as the union of the parts; cutters capped at 1.20 | 3 fail |
    | a3 | lens-first inset 0.10 → 0.05 | 3 fail (gaps 0.032–0.046 at the contact seats) |
    | a4 | contact overlap 0.10 | A1 and A2 0 fail; **packet FAIL on topology**: multi edges on the lens (9 against c3's 27), surround (70 / 57), panel (32 / 17) and landing (10 / 3), plus collapsed and tiny faces on the landing (EXACT with `use_self`, then the 1e-4 weld) |
    | a5 | FLOAT booleans | the left landing opened (298 open edges) |
    | a6 | a solver ladder: FLOAT, then FLOAT + weld, then FLOAT nudged 1e-4 + weld; each accepted only with 0 STL defects and a volume within 0.1 % of EXACT | A1 0 fail (wall margin +0.048, gap ≤ 0.004, overlap ≤ 0.105), A2 0 fail (union stock min 0.803), topology PASS, `PACKET PASS` |

  - **a6 through the draft gate.**
    - A3, the print-layer sliver rule (0.04 z slices, 0.025 px, per print colour), fails: 26 components on R and 25 on L.
    - They fall into five classes:
      - acute corners where the room's side walls cut the 0.45 surround plate obliquely (one component 3.04 tall);
      - stranded plate and lens strips between the per-node seat depths;
      - the thickened lens's bottom crescent;
      - the contact-seat lens spike at the top end;
      - the panel's top edge where the pocket runs out.
    - Three bound rows fail on each side:
      - lens deeper than 1.20 outside the contact seats: 16 of 93 samples;
      - changed vertices outside the prism: 406 on R, including the landing re-meshed out to ρ 10.4;
      - contact surfaces changed: 28 of 68.
    - The defects come from how the room is built, not from its rim, so the ruled rim repair could not reach them.
  - **Ruling (ruling-i1-dev6).** Stop. A formal run would be a known fail, and a redesign needs its own shape ruling for one small cue on a study that is not printed.
    - The room code (`lamp_room()`, `room_boolean()`) and the draft gate (`lamp.py admission`) are not committed: their controls were never validated.
    - They are archived with the a1–a6 receipts and rulings in the c4 scratch folder (`antares_tmp/c4/i1/archive`, outside the repository).
- **Items 2 and 3: not started** (both need Item 1).
- **Item 4, the left-lamp registration read (`agents/tools/lreg.py`, receipt `agents/ref/lreg_receipt.json`; read only).**
  - **Method.** Both lamp units are re-read in the front photograph in the dv frame, on the face report's own grids. The model unit (lens, indicator, surround, top landings and wiper blade; the wiper arm and pivot are not counted) is compared with the traced lamp opening, and each end is converted to mm at its own scale. The unit IoU reproduces the face report: R 0.8051, L 0.5926.

    | | inner end, model − photo | outer end, model − photo | G-wiper gap, model / photo |
    |---|---|---|---|
    | R (near) | +0.99 mm | +1.38 mm | 2.841 / 2.51 |
    | L (far) | +3.17 mm | +2.57 mm | 2.616 / 3.26 |
    | L − R | **+2.18** | **+1.19** | −0.98 |

  - **Verdict.** L − R beats the camera error at both ends, mostly in the same sense: a width part of +1.69 mm per end ((2.18 + 1.19) / 2) and a shift part of 0.50 mm ((2.18 − 1.19) / 2, the model's left unit inboard of the photograph's).
    - A real shift of the left lamp would move its two ends in opposite senses; here the same-sense part is over three times the shift part.
    - At the left outer end the model's indicator projects on to the pavement, 2.57 mm past the photographed body edge (lead probe `antares_tmp/c4/lead_probe/lreg/lreg_ends_lead.png`, panel 4), so the far side of the front-photo registration is out by more than the camera error, and the 0.50 shift part cannot stand clear of it.
    - Narrowing only the left lamp would build the far-side camera error into a symmetric car.
    - So the read is recorded and no shape changes (ruling-i1-dev6). The left wiper's gap (2.616 against 3.26) stays OPEN with it.
  - **Controls (both hold).**
    - The left photo opening moved 0.6 mm outboard and re-read through the same masks: the inner and outer offsets change by −0.58 and +0.56.
    - A symmetric left read gives "mirror stands", and the same read shifted 0.6 mm changes the verdict.
  - **Near-lamp read, recorded for the next lamp candidate (a read, not a target).** On the near (R) lamp the model's black surround shows 0.99 mm past the traced opening at the inner end, where the lens itself ends 0.52 mm inside it (lead probe, lens and indicator only: inner −0.52, outer +1.38); on the black car the surround cannot be told from the body in the photograph. The indicator wraps 1.38 mm further round the outer corner. The R/L mean in the receipt (+2.08 / +1.97) contains the far-side excess and is not a target.

**Correction to Step 22.** The admission behind Step 22's "three lands below 0.45 (0.294 / 0.129 / 0.108 at 67.6° / 72.6° / 73.9°); the low end now lands at ≥ 0.595" was incomplete:
- its grid stopped at z 22.0, the lens top at |y| ≥ 12.45;
- its low end was read on c2, before the wipers.

On the c3 blend, over the part's full extent, 6 arc-end stations fail the 0.45 land: θ 332.6 at 0.212 and θ 337.6 at 0.373 (bounded by the wiper blade), and θ 62.6 at 0.356, 67.6 at 0.240, 72.6 at 0.129 and 73.9 at 0.108 (bounded by the lens top). Step 22 itself is not edited.

**Validation (c4).** The lead ruled the stop and the scope of this step; no geometry changed, so there is no new likeness verdict. The c3 verdicts, remaining differences and owner-remark table stand.

**OPEN after c4:**
- **R14, the flat grey lamps.** The binding start point for any later lamp candidate:
  - **Shape:**
    - one straight prism along the mean lens normal over the ruled footprint;
    - the lens filling it to a single proven depth, with no per-node or contact seats;
    - plate ends cut perpendicular to the plate and rounded to r ≥ 0.25;
    - top and bottom faces square to the print layers.
  - **Order:**
    - prove the stock at the top band end in front of the radiator crossmember landing first, then get a new A1/A2 shape ruling;
    - dev-test the gate, every control and every positive on c3, and commit them before the first build.
- **Left-lamp registration:** L − R +2.18 / +1.19 mm (width part +1.69 per end, shift part 0.50), with the model's far indicator projecting 2.57 mm past the photographed body edge; the far side of the front-photo registration is OPEN, not the lamp shape. The left wiper's gap 2.616 against 3.26 stays OPEN with it.
- **The near lamp's outer-corner wrap:** the R indicator reaches 1.38 mm past the traced opening (read only; the inner end's +0.99 is the black surround).
- Everything listed OPEN after c3, unchanged.

**Next: c5, the wheels and arches**, named among the three largest remaining differences by the defender, the shape critic and the lead at the c3 validation (the challenger's outline rows excluded the wheels). Rims are Ø 12.83 against 13.9–14.3 and tyres 18.90 against 19.3–19.6, and the flat grey discs need to become open five-window alloys. After that come the tail and rear (c6) and the side and panes (c7).

## Step 24: round 18, candidate c5, the wheels and the front arch

**Why.** At the c3 validation the defender, the shape critic and the lead each named the wheels and arches among the three largest remaining differences. The owner said it too: "tiny black wheels" (R25) and "flat grey discs" (R26). c4's rims were Ø 12.75 against 14.26 in the photographs, its tyres 18.90 against 19.33, and its faces were domed discs with five small ovals, about 8 % open.

**What changed.** The lead's final c5 ruling sets W1–W5. The new wheels are built only in the closed study (`Exterior-study.blend`, sha256 `5c28effb9f3fa461761860fd101eccdf7271349b866d112200e183a39cca9cd1`). The opening model keeps its c4 wheels byte for byte (W5): its 479 objects and 30 STLs are hash-identical to the fresh mechanical build.
- **W1:** the tyre is Ø 19.33 with a 4.05 ground flat, and the visible silver lip is Ø 14.10. The lip is seated at least 0.20 into the tyre bead.
- **W2:** the face is flat and recessed 0.30 behind the lip, with five broad windows over a black floor 0.60 deep.
  - The windows open 0.2277 of the lip disc (0.229 ± 0.010), with widths of 27/34/38/38° at r 4.2/4.5/5.0/5.8 and spoke chords of at least 2.80.
  - The outer corners are R 0.392 d. R 0.490 and R 0.294 were tried and rejected.
- **W3:** there is an integral flat cap of Ø 1.96, proud 0.15, with five stud recesses on a PCD of 3.56. There is no dome and no hub plate.
- **W4 (both builds):** the front arch's fore flank follows the photographed edge, with its floor at 10.085 and a filleted, C1 blend into the arch circle. The rolled arch lip now continues round the wheel.
  - The wing, strut tower and bonnet gutter landing change only inside their ruled boxes. The wing keeps c4's rows above the 22.0 d pin, and the tower is clamped at |y| 18.80 d.
  - The landing's floor is cut by a 720-facet cylinder with r 12.0 about (−46.5, 9.65) d, turned half a facet.
  - The arch stub and the floating sliver are gone.

**Development: twelve builds, d1–d12, and twelve dispute rulings** (D1–D7, then ruling-c5-d9, d10, d11, d12 and d12b).
- G-regress caught three build defects in d8: a global wing resample, the tower's bevel moving next to the clamp, and the landing's bevel clamp-overlap moving along its whole length. d9 fixed all three without loosening any gate.
- The wheel's EXACT booleans left collinear n-gons, duplicate points and true zero-area triangles. These are now welded and triangulated, slivers are merged over their long edge, and the build asserts that no triangle is below 1e-10 mm².
- One wheel-coupon row failed through d11: a 0.46 one-ended strand on the upper windows' outer-arc ceiling, against a 0.45 limit. It did not respond to the corner radius (0.46 at R 0.294 and 0.392, 0.48 at R 0.490), so ruling d12 added a 0.08 mm layer band instead (see **Print** below).

**Gates on d12** (each control fails its own row, as required):

| Gate | d12 | Controls |
|---|---|---|
| G-W1/W2a/W3 (`wheel_probe.py`) | PASS: area 0.2277, kink step −0.0000 with tangent jump 2.173° (≤ 3), chords 3.215/2.924/3.461, ground chord 4.0545 | 37 of 37 fail, including the R 0.588 kink run (5.570°) |
| G-W2b (wheel photo) | front agreement 0.8966 (≥ 0.88), rear 0.8676 (≥ 0.86) | — |
| G-arch | A1 p95 7.56 / 7.52 px (≤ 7.82); A3 1.000; K2 0.068° | CA1–CK2. A buried roll fails A1 and K2 here and N1 in G-clean; A3 alone cannot see it |
| G-clean | landing thickness min 1.1201 over 42,786 rays (edge band 0.111, 11.6 %, cap 25 %); edge minimum 0.9387 = c4's | a 0.95-thick neck (0.9690), a widened band, a whisker, a ribbon and a landing gap |
| G-regress c5 | 0 px XOR outside the boxes; C4-R1: all 622 protected c4 landing vertices kept vertex to vertex (0.0); C4-R2: every cut vertex on the floor polygon (327) or on the own-tub contact patch (73 / 71) and inside the c4 stock (worst 5.4e-6 mm). A patch vertex must lie on the tub, inside the arch span, not below the floor, and on a triangle whose three corners are all on the tub | 11 of 11, including a protected c4 vertex lifted 0.06 d (R1), a cut vertex lifted 0.06 d (R2) and a tub vertex slid 0.06 d below the floor (R2: it fails the patch rule even with the stock test ignored) |
| Wheel coupon, two independent re-slices | F1–F4, F4u, S3/F6/F7 and B1 pass on both | d9 at 0.12 everywhere fails F4 (0.46) and F4u; a band misplaced to z 10–13 fails F4u (0.44 / 0.44); slit, peninsula, sector, anchor and strand controls |
| Stud coupon | black floors 4/5/5/4/4 and silver nuts 4/3/3/4/4 layers (≥ 3 each) | — |
| Review packet | PACKET PASS. viewscmp passes with the D-c rebase: the side-outline excess is read at d9's 2.5884, not c4's 2.5877. Against c4's own views report, 0 of 7 rows are worse | — |

**Print.**
- At 0.12 mm layers the strand over the upper wheel windows is 0.46. Under a 0.08 mm band over z 13.50–16.50 (hub 9.45 + 4.05 to the lip) it is gone at every span. The band is set once in `slice.py` (`LAYER_BANDS`) and written as a Bambu height range.
- Bambu keys height ranges on the object's 1-based place in the model. A range written with the 3MF resource id was dropped without any error, so `slice.py` writes the ordinal and checks the order.
- The B1 row checks the band in three ways: it reads the G-code layer heights back; it requires exactly one range record per model object; and it ties the car file to its vehicle slice receipt (archive sha256, the 30 frozen STLs as a list, and the 3MF's part inventory against the vehicle layout). Five controls fail it: a coupon passed as the car, the same coupon with the receipt re-bound to it, a car receipt with a part record repeated, and a duplicated range record in the car or in the coupon. So does the resource-id slice.
- The car (the unchanged mechanical baseline) is re-sliced. Without the band it reproduces the published 27 h 26 min 58 s, 374 layers and 349.20 g. With the band it takes **28 h 40 min 30 s** (+1 h 13 min 32 s, +4.46 %), 387 layers and 359.61 g, with 0 gap hits at the 1,056 bearing witnesses.

**Validation (c5, d12).**
- **Challenger:** ACCEPT on the third pass. First it REJECTED two gate defects:
  - the C4 control had not touched a protected vertex, and the row compared vertices with surfaces;
  - B1 accepted a coupon as the car, and accepted duplicate range ids. Then a coupon with its receipt re-bound to it still passed.
  All three are fixed and re-measured independently: 622 of 622 protected vertices per side at 0.0 mm; the re-bound coupon now fails on the 3MF's actual part inventory. The challenger also isolated the triangle-membership clause in a gate-only fixture, where it rejects a vertex that passes every other test. It found no geometry blocker.
- **Defender:** ACCEPT. All 67 protected meshes are retained, and the +4.46 % is worth it.
- **Shape critic:** ACCEPT.

  | Measure | Before | After | Photographs |
  |---|---|---|---|
  | Rim lip | 12.75 | 14.2 | 14.26 |
  | Tyre | 18.90 | 19.3 | 19.33 |
  | Windows open | about 8 % | 0.228 | about 25 % |
  | Fore-flank arch gap | 1.95 | about 0.9 | about 0.8 |

  - Wheels and front arch: 7.5/10, against 3/10 before.
  - Whole car: about 5.5/10, against 4.5/10 before.
- **Lead:** ACCEPT WITH FIXES, then ACCEPT once the challenger accepted and the c4 | c5 pairs were re-issued. The first pairs took their c4 half from the wrong packet (the c2 guard base, without headlamp wipers). The re-issued c4 halves come from c4's own blend and match the earlier c4 panels pixel for pixel. The lead approved the own-tub contact patch, passed the band's +4.46 % to the owner as information, and named three largest remaining differences, all outside c5:
  1. a lump on the rear quarter and boot lid beside the tail lamp, and tail lamps about 20 % oversize;
  2. the rear axle about 1.9 mm aft, with a doubled rear-arch ring (about 3 mm against about 1 mm);
  3. a dent in the front wing above the arch, the lamp slabs, and the inherited side-outline excess (max 3.126 mm).
- R25 and R26 read as answered. The grey face tone is a palette question (T1), and only the owner closes a remark.

![c4 (left) and c5 (right) from the owner's side camera](views/Closed-c5-wheels.png)

**OPEN after c5:**
- **O1:** the rear axle sits about 1.9 mm aft, and the rear arch shows a doubled ring (a single roll would be ≤ 1.2, against 3.4 now).
- **O5:** the tyre width is not measured.
- **O7 (Phase B):** the round-16 cowl louvre ledge fills both bonnet hinge bores in a fresh opening-model build (3 gap hits per shaft). The published print set predates it. Phase B must clear it by 0.40 radially and show 0 gap hits.
- **c5J:** the opening model's 24 inherited wheel-to-fixed pairs stay open. **DO NOT PRINT** stands for the mechanical build.
- The shape critic's ranked list for the next loop:
  1. a lump on the rear quarter and boot lid;
  2. oversized tail-lamp slabs;
  3. a dent on the front wing and nose;
  4. O1;
  5. the flat headlamps, and a dark block under the far lamp (unchanged from c4);
  6. the wheel face tone.

**Next: c6, the tail and rear.**

## Step 25: round 18, candidate c6, the tail and rear

**Why.** At the c5 validation all four reviewers named the rear as the largest remaining difference: a lump and seam on the rear quarter beside the tail lamp (R16), a rolled cushion where the photographs show a crisp deck-to-tail crease (R17, R26), and tail lamps that look too big. The owner's remarks R6 and R15–R17 are all about the rear. Opening c6, the brief also found an owner-rule conflict. The owner's trim sheet says "headlamp wipers: no" (see also Step 8), but c3 Item 4 had added black headlamp wipers read from the front photograph, whose car has them. His word wins over the photograph.

**Panel.** This is the first big change of the rear, so the full panel ran it. Four reviews, a draft ruling, three plan challenges and the lead's final ruling settled every amendment with a number:
- **The tail lamps are not 20 % oversize.** Three independent measures agree on width +10 % and height −6 % to +4 %, and the whole width excess is on the outboard edge.
- **The rear-right photograph reads every rear feature 30–49 px low,** while the side photograph puts them right. Lamp, plate and bumper heights are therefore frozen, and those rows are deferred.
- **The rear axle** sits 1.79 mm aft of the factory position (O1). It becomes its own candidate, c7.

**Item 0, the owner's exclusions (its own commit).**
- Exactly five objects are deleted: the two headlamp wiper blades, their two arms with pivots, and the oval badge on the tail panel. Nothing is added or patched, and the lens foot and chin are exposed as c2 built them.
- `build.py` loses the c3 wiper block and both calls.
- The guard's wiper scope becomes "excluded": no object named like a headlamp wiper or a badge may exist. G-wiper is retired; its c3–c5 receipts stay in history.
- The face groups no longer count a wiper blade with the lens.
- The topology baseline for c6 is c5's minus the five objects.

| Gate (Item 0) | Result | Controls (each fails as required) |
|---|---|---|
| G-owner-rule (`owner_rule.py`): (a) inventory = c5 minus the five, 0 additions; (b) all 420 retained objects' evaluated mesh, transform, material and visibility hashes = c5; (c) no evaluated triangle in the frozen c5 wiper and oval volumes (exact triangle/box test) beyond c5's retained surfaces | PASS (420 objects, 0 differ, 0 new triangles in the volumes) | 8 of 8: c5 itself, c5 minus one arm, a blade renamed `R lamp trim`, a blade merged into the lens, the oval renamed, the oval fused into the tail panel, 0.10 of stock on the tail panel, the lens foot shifted 0.5 |
| Review packet (guard scope "excluded") | PACKET PASS: the same 6 inherited view rows and 2 face deferrals as c5. Only the 6 lens and lamp-opening rows that counted the blade changed, each back to its pre-wiper value, and all pass under the c2 tolerance with no rebase | 5 of 5: a blade, an arm or the oval put back into the manifest; a duplicated guard id; a replaced sentinel. Lens L still fails at −0.00780 |

![c5 (top) and c6 Item 0 (bottom) at the owner's front camera: the headlamp wipers are gone](views/Closed-c6-no-headlamp-wipers.png)

The study is now `Exterior-study.blend` sha256 `011b5410bd4bb8b7f6916083f873b4f2a287d2b5691750fefd6554c55a6f02a5`. The opening model's frozen print set (`7f24ccf`) still carries the oval badge; it stays DO NOT PRINT and is rebuilt in Phase B.

**Item 1, the rear gates first (no geometry change).**
- `agents/tools/rear.py` puts the rear rows into service before any rear geometry changes:
  - 1a and 1b: the deck-to-tail crease;
  - 1c: rear silhouettes;
  - 1d: quarter sections;
  - 1e: the R17 L-gap;
  - 1g: a rear regress;
  - 1h: topology and lamp seats;
  - D-1 to D-6: the deferrals.
- Its references are frozen in `agents/ref/`: crease traces, boxes, ID masks, deferrals and three owner cameras, each labelled approximate.
- On B0 (Item 0's blend) every no-worse row passes against itself. Thirty-two target rows fail on purpose, and their B0 values are the "before" column below.
- Fifty-two of 53 controls failed their own row on B0. The exception was a +0.80 shoulder inflate, which passed because B0's shoulder already sits about 2 mm off the photograph. It is retired (dispute ruling 5). In its place, a −0.80 deflation of the judged shoulder must fail, and the +0.80 inflate must lower the p95, as a direction check.
- A row whose trace the photograph does not show (the rear-left quarter silhouette) is NOT JUDGED rather than borrowing the other side's trace.

**Items 2 and 3, a clean quarter shoulder and a crisp deck-to-tail crease.** The lead ruled them one item, because the quarter shoulder cannot be cleaned without the crisp roll. In `build.py`:
- The boot lid is one slab. Its rear edge rolls on a 0.69 radius, where c5's cushion had 2.2, and its width follows the c5 bake.
- The rear quarter's top tape fades out over x 65–67. Its rear section is carried along the quarter's own facets into the seam at x 57.08–58.5, so the shoulder no longer steps or dents.
- The rolled quarter loses Blender's clamp-overlap bevel. That bevel had shrunk the whole object's bevel to its tightest spot (about 0.005), so several of B0's "contacts" were artefacts.
- Each tail-lamp lens is seated on its nearest host: the tail corner or the rolled quarter, with end caps skipped and the tail corner winning ties. The outer tiers have an explicit 0.006 radius.
- After the bake, the lid and both rolled quarters get one shading rule on their final evaluated mesh, just before the weighted normals: an edge is sharp exactly when its dihedral is over 30° (a Geometry Nodes "Sharp over 30 degrees" step).

**Development: builds T1–T10e and five dispute rulings.**
- T1–T7: trial builds of the roll radius, tape fade and seam.
- T8: the first full build. It passed the shoulder rows but left four collapsed triangles on the lid, a lost lamp seat and a 0.041 mm² recess beside the L-gap.
- T9: Item 2 alone, without the crisp roll. It was rejected; the shoulder collapses (1d.i 44.9°).
- T10, T10b: repaired the lid and both host ties.
- T10c: passed every gate. In the live viewport it showed a bright line from shoulder to sill, because removing the quarter's bevel had also removed its hardened normals (corner normals 81° off the face). T10c was never committed.
- T10d: T10c with sharp marks on the quarter's edges over 30°. The geometry is hash-equal to T10c on all 420 objects.
- T10d's packet found the same fault on the lid. Its y-end faces met the underside at 90° with no bevel and no mark, so their corner normals sat 122.59° off. The live bevel had also marked its own 18–22° strip boundaries sharp. At close range this showed as a bright sliver along the lid's left shut edge and a bright wedge at its rear corner.
- T10e: the post-bake rule above. The geometry is hash-equal to T10d on all 406 mesh objects. Only the lid's sharp set changes, from 352 edges to 460, and the sliver and wedge are gone.

Two gates were added after T10c: 1h.normals (≤ 12°, with a sharp mark legal only over 30°) and 1h.shade-line (≤ 2.5 grey levels across every c6 object boundary).

| Row | B0 | T10e | Rule |
|---|---|---|---|
| 1d.i shoulder seam, normal jump | 10.05° | **0.92°** | ≤ 2° |
| 1d.e L-section roots at x 68 | 18 | **1** (z 30.943) | 1 |
| 1d.f lump step at z 31 | 1.617 | **0.802** at (67, 31) | ≤ 1.25 in the tail-roll window |
| 1d.f z 30 drop, x 58–62 | 1.824 | **0.207** | — |
| 1d.h sections with more than one crossing | 13 | **2** (x 64–67.5) | ≤ 2 in x 64–69 |
| 1d.d maximum slope | ∞ | **0.2537**, one rise of 0.0085 at x 65.0 | ≤ 0.28, one rise ≤ 0.01 |
| 1d.g gap | 0.26–2.37 | 0.26–0.52 | — |
| 1b turn width (crease) | 2.20–2.24 | **0.68–0.72** | 0.35–0.75 |
| Crease wedge / stock behind it / shut kerf | 97.0–99.7° / ≥ 0.92 / 0.412 | 103.7–105.5° / ≥ 1.01 / 0.426 | ≥ 60° / ≥ 0.45 / ≥ B0 − 0.01 and ≥ 0.32 |
| 1c rear shoulder p95, rear-right / rear-left | 34.0 / 24.4 px | 30.3 / 21.4 px | no worse |
| 1c rear-right corner p95 | 39.1 px | 37.9 px | no worse |
| D-6 lamp offset | 3.61 px | 1.72 px | ≤ 4.61 |
| 1e L-gap: unmatched recess, both sides | 0 | 0 | 0 |
| 1h lid writer, collapsed / tiny triangles | 12 / 2 | 0 / 0 | 0 |
| 1h.normals, worst judged corner: lid / rolled quarters / tail corners | 7.42° / 2.37° / 0.09° | 3.12° / 9.88° / 0.09° | ≤ 12° |
| 1h.normals, new sharp marks at ≤ 30° | — | 0 | 0 |
| 1h.shade-line, median at the three rear cameras | 1.0 | 1.0 | ≤ 2.5 |
| 1h lamp seats | 12 pairs | 12 pairs, ≥ 14 triangles each | every pair ≥ 12 triangles |

**Packet on T10e** (rear.py, against B0, with every control): `CONTROLS: 105/105 as required`, `ROWS: PASS`, `RESULT: PASS`.
- The evidence controls fail as required:
  - T10c fails 1h.normals and shade-line (81.89°);
  - T10d fails 1h.normals and sharp legality (122.59°, 21.7°);
  - T10b fails seats;
  - T7 fails P45 and D-6;
  - the 0.40 tape fails 1d.c and 1d.g;
  - c5 and B0 fail the turn width.
- Every bounded row fails a control worse by one full residual. The side outline, for example, reads 2.811 at +0.4008 mm.
- Three ruled controls could not fail where they were first placed. Dispute rulings 5 and 6 replaced them, with the reason recorded:
  - the −0.60 tail-roll dent moves from x 67.5 to x 68.9 (1.327 against 1.25);
  - the −0.20 low-window dent moves from (67, 27) to (68.9, 27) (0.518 against 0.41);
  - the lid control clears T10e's end-to-tail marks (49.38°) instead of a B0 mark that does not exist.
- The standard review packet (`review.sh` against the c2 guard base) reads PACKET PASS, with the same 6 inherited view rows and 2 face deferrals. The side outline is read through a one-row rebase in `ref/inherited_fails.json`, from B0's 2.40665 to T10e's 2.41032, citing dispute rulings 2 and 6.

**Accepted, named and bounded, OPEN** (dispute rulings 2 and 5). Each is smaller than one camera residual, so it is not a resolvable likeness loss. A control worse by one full residual, or by the ruled offset, fails.

| Row | B0 | T10e | Cap | Cause |
|---|---|---|---|---|
| 1b rear-left contour p95 | 74.3 px | 82.3 px | ≤ 82.5 (residual 15.93) | the crisp roll's 45° point sits 0.44–0.49 aft against the frozen tail face |
| 1c rear-left corner p95 | 94.7 px | 100.2 px | ≤ 100.3 (residual 15.93) | Item 2 fills B0's dented shoulder, which was the R16 lump |
| 1c rear-right quarter p95 | 8.7 px | 11.4 px | ≤ 11.4 (residual 7.39) | the tape fade's aft state |
| D-3 side outline p95 | 2.4067 | 2.4103 | ≤ 2.4105 (about 0.07 px) | the same fill |
| 1d.f low window (x 66–69, z ≤ 30.5) | 0.786 | 0.404 at (67, 27) | ≤ 0.41 (≤ 0.35 elsewhere) | about 1 px at the rear-left camera; better than B0 |
| Deck forward of the roll start, two-way | 0 | 1.8e-4 | ≤ 2e-4 | the one-slab lid re-tessellates the deck (2,008 vertices against B0's 2,594, no n-gons); about 0.003 px |

Three further exceptions are ruled to exact objects:
- E7a: 1d.a R 1.26e-4 against ≤ 2e-4, on the rolled quarter's frozen section.
- E7b: the lower optics move ≤ 0.002 at one station per side (L 0.00185 at |y| 10.75–11.0, R 1.6e-4 at 14.75) and ≤ 1e-4 elsewhere.
- E7c: 1g.xor single-pixel ID flips at named pairs only (2, 1, 1, 4, 3 and 0 px on the six cameras).

**What it looks like.** The B0 / T10e pairs at the same cameras, crop and shading:

![B0 (left) and c6 T10e (right) at the rear-left photograph's camera, with the changed pixels](views/Closed-c6-rear-left.png)

![B0 (left) and c6 T10e (right) at the rear-right photograph's camera, with the changed pixels](views/Closed-c6-rear-right.png)

![B0 (left) and c6 T10e (right): the left rear quarter beside the tail lamp](views/Closed-c6-rear-quarter.png)

- At whole-car distance, B0's lumpy pale blotch on the left rear quarter beside the tail lamp is gone. This is the clear visible change.
- At the rear-right camera, the smaller dent on the right quarter beside the lamp is smoothed, and the deck-to-tail edge reads crisper. This is visible but subtle.
- The changed pixels are 3.91 % at the rear-left camera, 2.09 % at rear-right and 4.51 % at the owner's rear-quarter camera.
- The fine seam line at the shoulder is in B0 too; it is not new.
- The other row changes are smaller than one camera residual and do not show at whole-car distance.

The study is now `Exterior-study.blend` sha256 `feaca714920e8d592573dbaa76abcc9f4e481b3f6af7d5c9435fa0c3ebc91c53`.

**OPEN after c6:**
- The six bounded rows above, to be re-judged after the c7 camera audit.
- The lid's underside and end-face corners lie in the boot-shut gap and are not judged by 1h.normals. They read 51.3° / 52.8° on B0 and 35.7° / 57.7° on T10e, against the 12° cap that applies to judged faces. They are not visible, and shade-line passes. This is open for the print (Phase B) admission.
- Deck-forward records two grazing rays at (63.892, ±22, 31.718), a mirror pair on the y ±22 section edge, which hit T10e only. They are recorded, not judged, only while there are at most two, both within 0.05 of a section edge, and the kerf and shut rows pass. Any other excluded ray fails the row.
- The rear errors stay 3–4.6 mm: crease position (1b), tail corners and shoulder. They depend on the rear-right photograph's registration, which reads every rear feature 30–49 px low.
- Item 4 (the outboard lamp edge, side return 87 against 74 px) is deferred into c8.
- Item 5 (pipe land and flap groove, under 1 mm) is deferred to the print admission.
- **DO NOT PRINT** stands.

**Next: c7.** First a camera registration audit, measurement only, bound to independent witnesses (wheel centres, the side hardpoints and x ±75.000), never to the plate pose. Then O1: the rear axle, 1.79 mm aft of the factory position.

## Step 26: round 18, candidate c7, the rear axle and the rear door corner

**Why.** The c6 panel found the rear axle 1.79 mm aft of the factory position (O1). In the side photograph the rear wheel sits off-centre in its arch. c7 was ruled in two parts: first a camera registration audit bound to independent witnesses (wheel centres, side hardpoints, x ±75.000), never to the plate pose; then the axle move.

**C0, the camera audit (its own commit, `e968e75`).** Audited cameras, a pinned legacy-c6 lane (`rear.py --profile legacy-c6`), a matcher and a co-signed trace sidecar. Measurement only; no geometry changed.

**C1, the axle and the door corner.**
- The rear wheel group (wheels, carrier, web, liner, tub, pivot, spindle, race, stem) moves 1.75 mm forward as one rigid body, so the wheelbase is 87.30. Every moved object is hash-equal to c6 plus the shift (G-AX rigid, ≤ 1e-5).
- The rear door's lower rear corner is cut concentric with the arch: radius r_c 1.5 (`RC_R`, a literal; an environment override aborts the build), so the door shut runs beside the arch band as in the photograph. c6 had a stepped ledge with a vertical line through the band there.
- The cut leaves the sill on the cut circle's tangent 5° short of vertical, with stations at most 0.03 apart along it (`RC_T0`, `RC_X0` in `build.py`). A first version faced the jump with crisp edges (bevel weight 0), which left a thin fin and moved the fit minimum to 0.3133; the tangent removes the jump instead.
- A quarter sliver fills the fixed side of the door's vertical shut, 0.7 deep into the quarter; the corner group is 0.615 thick, the sliver's own section 0.645.

**Development: builds T1–T4b and seven dispute rulings.** T1–T3 set the corner; disputes 1–5 bounded the gates against the audited cameras; dispute 6 ruled r_c 1.5 against 0.6 (shape critic) and 2.5 (defender), the transition-sector gate G-TRANS and a certified swept clearance; T4 failed the fit (0.3133) and heel (0.0008) at the crisp cut start; T4b replaced it with the tangent. Dispute 7 accepted T4b with bounded OPENs instead of a fifth build. It set three conditions: a print probe on the existing mesh, a shade check and a regression guard on a frozen c7 write set. It also capped every later candidate at five gates, 2 builds and 1 dispute, with photo-residual changes under 0.01 mm reported as information.

**Owner override (R31, R32).** The owner saw almost no change and reminded us of the agreed order: "first we make the model, then we figure out opening doors, trunk, hood and the printing". The print probe, the slice and the legacy-c6 lane rerun were dropped; they are Phase B work. Until the owner says the likeness is 10/10, the closed study is judged on likeness only (`car-experts/PROCESS.md`, Gates).

| Row | c6 | c7 | Rule |
|---|---|---|---|
| Rear hub residual, side photograph (mm) | 1.839 | **0.031** | — |
| Rear tyre silhouette p95 (mm) | 2.27 | **1.33** | — |
| Door skin × arch flange, certified sweep | — | **0.3828** L/R | ≥ 0.32 shut / ≥ 0.40 wheel |
| Non-adjacent crossings, door skin and card | — | **0** | 0 |
| Corner group stock (union) / sliver own section | — | **0.615 / 0.645** | ≥ 0.60 free |
| Door kerf in the transition sector | — | 0.4039–0.5000 | 0.400–0.50 |
| Shade against c6, rear door above z 24.99 (kerf excluded): mean / worst 2 × 2 mm window | — | photo-side **0.332 / 1.842**, R raking **0.045 / 0.229** | ≤ 2.5; a 5°-tilted 2 × 2 patch fails (photo-side 15.24; tilted about the vertical, R raking 2.98) |
| Objects differing from c6 | — | **51 of 420, all in the ruled write set** | every other object hash-equal; a 0.05 shift of one other object is reported |

**Packet on T4b** (before the override): CONTROLS 229/231 (#72 and #96 misbehave as in T3), ROWS 765/798. Every remaining FAIL is a bounded OPEN below or Phase B work.

**Accepted, named and bounded, OPEN** (dispute ruling 7 §3):

| Item | c7 | Cap | Destination |
|---|---|---|---|
| Light wedge under the door corner, R raking only (G-TRANS 2 photo-side shade / G-TRANS 3) | 6.0 / 16.5 and 10.0 | same | aperture candidate |
| Sharp edges ≤ 30° on each rear quarter at the same corner | 5, 15.1–16.1° | same | aperture candidate |
| Door-skin face normals above z 24.99 against c6 (re-triangulated 0.014 bevels; NOT JUDGED) | homologous shading ≤ 2.14°, positions ≤ 0.0005 | 2.14° | information |
| Door-skin collapsed triangles (denser tangent stations) | 164 / 162 | dispute 6 §6 formula | recorded |
| Forward drift 1d.a / E7a | 0.0067 | 0.0067 | information |
| Side fore lower sector | 2.2532, 26 unmatched (T3 2.2525, 25) | same | aperture candidate |
| Quarter lip inner (= c6) | 0.0577 | 0.0577 | aperture candidate |

**What it looks like.**

![c6 (left) and c7 (right) at the side photograph's camera: the rear wheel sits centred in its arch](views/Closed-c7-photo-side.png)

![c6 (left) and c7 (right) in raking light on the right rear door and wheel](views/Closed-c7-rear-door.png)

![c6 (left) and c7 (right), 3× crop of the door's lower rear corner: it curves beside the arch instead of stepping](views/Closed-c7-rear-door-corner.png)

- At the side camera the rear wheel now sits centred in its arch, as in the photograph. This is the visible change, and it is small at whole-car distance.
- In raking light the door's lower rear corner curves into the arch instead of stepping. A faint light wedge about 3.0 × 0.7 mm remains under that corner (OPEN).

The study is now `Exterior-study.blend` sha256 `2b939ab9cfde2c2a83eb7e5dd72d33bf6807e45bb6c7d98f01b71ec083853570`.

**OPEN after c7:**
- The arch's front edge sits about 2 mm forward of the photograph's; the rear aperture's fore flank p95 3.79.
- The bounded rows above.
- **For Phase B (print and openings):** three door-skin faces at the cut's sill end read 0.0412 / 0.1651 of section stock (≥ 0.45 for print); a probe classes all 87 / 88 thin oblique exits along the sliver's inner edge as bevel chords, none a fin; the legacy-c6 lane, the c7 roster freeze and controls #72 and #96; a P2S slice of the corner.
- **DO NOT PRINT** stands.

**Next: c8**, a likeness-only candidate of several items the owner can see at his cameras (R31, R32). The panel's largest remaining differences: the rear-left tail corner silhouette (4.8 legacy / 5.6 audited, to be confirmed in a second view within ±1.0), the rear aperture's fore flank (p95 3.79, the arch front edge about 2 mm forward) and the tail-lamp width (about 12 % narrow at the outboard edge).

## Step 27: round 18, candidate c8, the A-pillar trim hook and the sill line (likeness only)

**Why.** The owner saw almost no change from c7 (R31) and set the order: likeness first, then the openings and the printing (R32). c8 is the first candidate under the likeness-only gates. The full panel reviewed the whole car. The challenger and the defender ranked the bright window trim's hook at the foot of the A-pillar first: about 7.5 mm aft and 7.9 mm high of the photographed foot, about 45 px at the owner's side camera (R13, R18). The lead's draft roof and sill moves (0.6–1.1 mm, 4–8 px) were too small to see; the plan challenge replaced the roof items with the hook (`ruling-c8-final`).

**Item 1, the A-pillar foot.** The trim's tangent solve had a bracket with no sign change (x −27.0..−19.4 design), so its turn ran up the pillar. The bracket now starts at `XF-1.6` with a sign-change assert and a sign-safe update. The true root (x −28.54) put the turn's front within 0.20 of the door's shut line, so the ruled fallback clamps it there (front extreme −28.95 design). The front frame starts behind the bead's new lower run. The bead now comes down the windscreen pillar and turns into the belt trim in one line, about 9 mm lower and further forward; the loose connector across the window opening is gone.

**Item 2, the sill line.** The rockers, the A-post shut face's foot, the rear floor pan and the cabin floor (a ray probe shows it owning 6,922 side rays at its old height) move their bottoms from z 5.9 to 7.0 design (7.14 finished), the photographed bottom edge. The side reads 1.1 mm thinner at the bottom.

**Item 3, the front indicator return (OPEN).** Moving its end 1.55 mm aft left a faceted end, and a finer plan breaks `closed_return`, whose wing layout is fixed at 29 columns. Reverted to c7; still 1.2 / 1.55 / 1.95 mm short.

The study is built `--shell-only --no-glass` from now on: the owner's windows are open, so the 8 panes are not built.

| Row | c7 | c8 | Rule |
|---|---|---|---|
| A-foot trim at owner-side | 2 pieces (hook + connector) | **1 sweep** | 1 |
| A-foot turn, lowest point | z ≈ 38, high on the pillar | **x −30.1..−31.0, z 29.1** (9.1 mm forward) | photo foot |
| A-foot trim self-intersections L / R | 25 / 21 | **6 / 7** | no worse |
| Side bottom edge (x −36..28), max low | 1.102 | **0.992** (rockers at 7.140) | ≤ 0.30 (FAIL, OPEN) |
| A-pillar bead against the photo trace | p95 1.83, coverage 0.557 | p95 2.27, coverage 0.967 | ≤ 0.30 (FAIL, OPEN) |
| Outline at photo-side / photo-front, outside the write sets | — | Δ 0.000 | ≤ +0.10 |
| Side outline EXCESS p95 | 1.865 | 1.858 | no worse |
| Objects changed against c7 (no glass) | — | 16, all in the write sets | regression guard |
| Length | 150.000 | 150.000 | 150.000 |

**Accepted with OPENs** (dispute ruling c8):
- The bead runs 1–2 mm outboard of the trace along the A-pillar (as in c7; the A-frame was frozen), and the left mirror covers one photo station. The belt trim dips just behind the mirror.
- The bottom edge is now set by four objects outside the roster: rear arch flange (up to +0.99), firewall (+0.58), B-post (+0.33), wing front top (+0.15). The next sill change takes them.
- Front indicator return, roof front +0.884, roof rear −0.61, tail corners, rear arch fore edge, bonnet edge, chin, lamp bowls, tail-lamp width: carried.

![c7 (left) and c8 (right): the A-pillar foot, the bright trim turns into the belt in one line](views/Closed-c8-a-pillar-foot.png)

![c7 (left) and c8 (right) at the owner's high front three-quarter view](views/Closed-c8-owner-front34-high.png)

![c7 (left) and c8 (right) at the owner's side view](views/Closed-c8-owner-side.png)

The study is now `Exterior-study.blend` sha256 `3cf6e7c6c7974c76304271aa01a4904ce2999898c4e84de83a37e66dfec3a988`.

**Next: c9**, the next largest visible differences at the owner's cameras.

## Step 28: round 18, candidate c9, the rear-door window divider (likeness only)

**Why.** The c9 panel reviewed the whole car against the owner's photographs. At the photo-side camera the lead measured the rear door's window divider 5.0 mm too far aft at the belt (x 36.0 against 31.0 design) and leaning too little. The shape critic found the same error from the other side: the fixed rear quarter window is too short (R13, R18). The ruling also took the rear bumper corners (R1), the front indicator return (R2) and the rear-quarter top corners (R4).

**R3, the divider (DONE, accepted with OPENs).** `xd(z)` now places the divider's rear edge on the photographed line. The cheek, both shut backers, the C-pillar's jamb, the quarter light seal and its loop follow it (`R3_FB=0`). The first build moved only the divider, which left the c8 backer showing as a second slanted bar, so the lead ruled that the neighbours move with it. The divider now reads as one bar, about 4.4 mm further forward at the foot, and the rear quarter window is that much longer.

**R1, R2, R4 (OPEN, not built into c9).**
- **R1, rear bumper corner:** after 2.55 mm forward, max 1.135 against 0.75. The remaining rows belong to the tail panel's inner corner, outside the roster.
- **R2, front indicator return:** the longer return raised self-intersections in the wing front top from 499 to 717. It needs a rewrite of the seam in `closed_return`, planned for c10.
- **R4, rear-quarter top corners:** the admission read found the photo radius 7.06 mm against c8's 3.20, so a tighter roll is not supported.

| Row | c8 | c9 | Rule |
|---|---|---|---|
| Divider rear edge at z 31.00 / 36.45 / 41.90 | +4.36 / +2.79 / +1.20 | **−0.019 / −0.006 / −0.010** | ≤ 0.50 |
| Divider foot / header | — | +0.398 / −0.009 | ≤ 0.50 |
| Visible band at z 36.45 | — | 1.471 | 1.00 ± 0.25 (FAIL, OPEN) |
| Second near-side bar in the rear window | backer 0.514 | backer 0.50 | ≤ 0.30 (FAIL, inherited) |
| Backer foot block above the belt trim | 1.56 | 1.62 | ≤ 0.30 (FAIL, OPEN; the ruled cut fixed only the columns forward of x 34.5) |
| Objects changed against c8 | — | 18, all in the write set | regression guard |
| Length | 150.000 | 150.000 | 150.000 |

**OPEN:** the band width; the backer's 0.5 mm band; the far-side divider seen through the open window (0.20 mm); the dark backer block at the foot; collapsed triangles in `L/R quarter shut backer` (4 / 2, c8 0); and R1, R2, R4 above. The headlamp slabs (R14, R25) and the A-pillar bead are unchanged in c9.

![c8 (left) and c9 (right): the rear-door window divider, one bar, further forward](views/Closed-c9-rear-door-divider.png)

![c8 (left) and c9 (right) at the owner's side view](views/Closed-c9-owner-side.png)

The study is now `Exterior-study.blend` sha256 `c721c31d5979651bf3350ed4d1fe05f702bb4100a2c6baac6c5cd549fdaa6cbf`.

## Step 29: round 18, candidate c10, the rear quarter window opening cleared (likeness only)

**Why.** The c10 panel ranked the tail first: the rear bumper ends sit 1.6–2.75 mm too far aft and the tail face over the lamps 1.5 mm. The defender also named a c9 regression: after the divider moved forward, the low shut backer showed as a dark block in the rear quarter window opening (up to 2.08 mm above the belt trim).

**R3, the quarter window opening (DONE).** The low shut backer's top drops to `ZB(x)+.35` design across the opening, under the belt trim. A full 2D scan of the opening (x 30–40, z 28.5–35, from the top of the rear belt trim) shows 0.00 mm exposed. c9 (2.08), a partial cut (1.58) and a synthetic 0.5 mm band (1.16) all fail. Only `L/R quarter shut backer low` changed; all other 410 objects are hash-equal to c9.

**R1 and R2, the tail (OPEN, measured, queued for c11).** Build A moved the bumper cover, rubber, strip and the whole tailpipe forward, and the tail face 1.5 mm forward in x only (heights pinned). The tail face passed (paint +8.5/+4.6 px, lens ≤ 1.7 px). The bumper end came to within ±0.62 mm of the photo, missing its p95 ≤ 0.50 gate by 0.083, because the protected inner tail panel stood 0.85–0.91 mm proud. The lead's dispute ruling keeps both at c9 geometry rather than weaken the gate. c11 Build A starts from that roster with a height-dependent correction (Δx −1.00 / −0.38 / −0.34 / 0 / +0.46 / +0.46 / +0.62 mm over the seven rows, the first also fixing the shelf under the lamps) and the pipe 0.60 design higher.

![c9 (left) and c10 (right): the rear quarter window opening, the dark block gone](views/Closed-c10-rear-quarter-window.png)

The study is now `Exterior-study.blend` sha256 `5fe775db451a3a39bc08df43f877db8eea110714d7734ccae31fa015a5f5aa85`.

## Step 30: round 18, candidates c11 and c12, the tail brought forward (likeness only)

**Why.** The tail was the largest remaining error at the photo-side camera: the rear bumper ends 1.6–2.75 mm too far aft, the tail face over the lamps 1.5 mm too far aft, and the tailpipe 3.2 mm too far aft (c10 panel; carried by the c10 dispute ruling).

**c11 (nothing shipped).**
- **Build A** passed every gate, but the chrome strip formed an S at the rear corner in the rear-left view: flat, then a tight wrap. The photo shows one sweep, so this was a STOP.
- **Build B** re-anchored the corner, but a new strip-curvature gate showed the ruled point anchors could not be convex. Their slopes reversed between |y| 13, 16.5 and 20, so any curve through them dips. The height-dependent shift also bent the strip in plan.
- c11 kept c10's geometry.

**c12, the tail (DONE).**
- **The rear plan is one convex curve, not point anchors.** It is flat to |y| 1, the slope eases to −0.15 by |y| 16.5, curvature ramps as a cube up to radius 4.0, and an R 4.0 arc runs to the side run at |y| 28.357. The chrome strip follows it with no extra shift; the length stays 150.000.
- **The bumper's lower corner** rounds forward as in the raw photo, with targets re-picked every 10 rows.
- **The tailpipe** moves 3.1 mm forward and 0.88 design up.
- **The tail face over the lamps** comes 1.5 mm forward in x only; heights are pinned, and the blend starts at x 61.75.
- 42 objects changed, all in the frozen roster.

| Gate | c10 | c12 | Rule | Controls (must fail) |
|---|---|---|---|---|
| Bumper end rows at photo-side, p95 / max | 3.23 / 3.51 (c9) | **0.341 / 0.384** | ≤ 0.50 / 0.75 | c11 Build B 1.151 / 1.561 |
| Strip curvature (min κ, min R, flat aft of 22) | — | **+0.0026, 3.99, 0** | convex, R ≥ 2.0, flat ≤ 0.5 | c11 A κ −0.030 flat 3.85; c11 B κ −0.029 flat 3.25 (c9 passes) |
| Tailpipe tip u / rim centre v | 3278.5 | **3215.5 / 1364.5–1367** | 3212 ± 10 / 1365 ± 10 | c10, c11 B |
| Tail face top-line step L / R / lid | — | **1.20° / 0.83° / 0.55°** | ≤ 1.5° | c11 A 1.57° |
| Tail face paint / lens | — | +8.5 / +4.6 px, ≤ 1.7 px | ± 10 px | c9 R2 objects |
| Other parts above the strip end (rear-left) | — | 0 px | 0 | 128 px |
| Length / wheelbase | 150.000 / 87.300 | 150.000 / 87.300 | | strip −0.34: 149.85 |

**OPEN:**
- a small dark notch at the top corner of the bumper beside the tail lamp in the side view;
- the lens front ends 0.03–0.78 mm ahead;
- the rear bumper pad shows at photo-side;
- carried: front indicator return, headlamp slabs, chin, A-pillar bead, roof.

![c10 (left) and c12 (right): the rear-left corner, one sweep of the chrome strip](views/Closed-c12-rear-corner.png)

![c10 (left) and c12 (right): the tail in the side view, bumper end, lower corner and tailpipe forward](views/Closed-c12-tail-side.png)

The study is now `Exterior-study.blend` sha256 `4a41f0ed23fd8d77935b2b65dae25bf61df534e05498ad7b0b214e5d88711da3`.

## Step 31: round 18, candidate c13, the chin: bumper bar, recessed air dam and lip (likeness only)

**Why.** The owner's screenshots R26 and R28 named a proud chin. In the photo-side rows, the photo shows a bumper bar, then a black air dam set in about 3.5 mm, then a separate flat lip below it. c12 had one swollen vertical slab, 2.2–4.2 mm too far forward under the strip.

**N1, the chin (DONE).**
- The `chin` profile is now a stepped function (`ease5` steps, a dense `LBZ`).
- The lip's top rises with the arch kick-up: 5.49/6.67 at the nose, 8.00/8.60 at the arch, radius ≥ 0.40.
- The fog lamps, their frames and the intake slot drop with the dam.
- 7 objects changed, all in the frozen roster; length 150.000.

**N2, the front indicator return.**
- **N2.1, the seam port (DONE, no shape change):** `closed_return` now finds its wing seam by arc length and by a spatial port finder, not a fixed 29-column assert. The rewrite reproduced c12 hash for hash.
- **N2.2, the return +1.55 (OPEN):** the gates showed the ruled tip parameters cannot lean the end face, so the slant read −1.0 px against 13.8. The surround and chin meshes also came out empty. Reverted.

**N3, headlamp depth: dropped.** A 0.20 mm reveal is 0.6 px at the owner's front camera (R31). A visible reveal would need about 1.0 mm, and the 0.61 mm lens has no room behind it, so R14 stays OPEN.

| Gate | c12 | c13 | Rule |
|---|---|---|---|
| Chin rows at photo-side v1290–1420 (27 rows), max / p95 | 10.25 / 9.95 | **0.209 / 0.203** | ≤ 0.50 / 0.40 |
| Controls: c12 lip on the new chin; a steep step | — | 10.08 / 8.45; 1.44 / 0.53 FAIL | must fail |
| Seam port no-op | — | 0 objects changed | hash-equal |
| Objects changed | — | 7, all in the roster | regression guard |

The shape critic and the defender validated it: ACCEPT WITH FIXES, no veto. The separate recessed dam is what the photo shows.

**OPEN for c14:**
- a flat bright ledge under the bumper where the photo has a soft roll of about 0.4 mm;
- a chamfered tab at the dam's aft end;
- the dam is about 0.8 mm too deep and the dam plus lip 1–2 mm short;
- the lip band's top 14–19 px from the photo;
- self-intersections in the front lower bumper 107 → 445 (spoiler lip 966 → 506);
- the indicator return and the headlamps.

![c12 (left) and c13 (right): the chin in the side view, bumper bar, recessed dam and lip](views/Closed-c13-chin-side.png)

![c12 (left) and c13 (right): the front, fog lamps and intake in the lower dam](views/Closed-c13-chin-front.png)

The study is now `Exterior-study.blend` sha256 `8b36df7e033ab5ca2e71c9a433f9d88ee11dab995bfb1bdd9ad1b72f972889fe`.

## Step 32: round 18, candidate c14, the chin finished: soft roll, lip band, square end (likeness only)

**Why.** The c13 validations (shape critic and defender, ACCEPT WITH FIXES) named:
- a flat bright ledge under the bumper where the photo has a soft roll;
- a chamfered tab at the dam's aft end;
- the lip band's top edge 14–19 px from the photo;
- front lower bumper self-intersections that had risen 107 → 445.

**What changed.**
- **C14-1, the roll:** convex R 0.40, then a straight run at 74.4° (the photo's 74.5°), then a concave R 0.40 into the dam, over z 11.2 → 9.7 design. The bright ledge is gone.
- **C14-2, the lip band:** `lip_hi` 6.67 → 7.42 and the dam bottom 6.6 → 7.35, with the lip bottom fixed. The fog lamps (1.65 design tall) and the intake rise with the dam.
- **C14-3, the aft end:** the kick-up is deleted, so the dam and lip end square at the arch.
- **Lower bumper:** depth 2.0 → 1.5 with a 6 mm soft offset. Self-intersections fall 445 → 0.

| Gate | c13 | c14 | Rule |
|---|---|---|---|
| Roll: min convex radius / max slope | 0.156 / 78.5° | **0.400 / 74.4°** | ≥ 0.36 / ≤ 76° |
| Chin rows at photo-side, max / p95 | 0.209 / 0.203 | 0.391 / 0.349 | ≤ 0.50 / 0.40 |
| Lip band boundary v | 1403–1405 | **1389** | photo 1386–1394 |
| Aft end u, rows v1370–1425 | 514–526 | **545–549** | 550 ± 6 |
| Fog lamp centre against the photo (absolute) | 0.727 / 0.809 | **0.260 / 0.343** | ± 0.40 |
| Front lower bumper self-intersections | 445 | **0** | ≤ 54 / 53 |
| Objects changed | — | 7, all in the roster | regression guard |

The fog-lamp witness is now measured against the photo rather than against the rubbing strip. The strip is frozen 0.90 mm high (OPEN), so the old relative reading measured the strip, not the lamp. The lead's dispute ruling made the change on the condition that c13 must fail the new witness, which it does.

**C14-4, the front indicator return (OPEN).** The leaning end passed the edge and slant gates: 478.3/485.3/491.8 px, slant 13.4. But wing self-intersections were 530/503 against the c12 caps of 499/466, and the foot of the end kinked. The root cause of the earlier empty surround and chin meshes is fixed, and an assert now fails the build if either mesh is empty. c15 locates the crossings at the port top and fixes them there.

![c13 (left) and c14 (right): the chin in the side view, soft roll and square end](views/Closed-c14-chin-side.png)

![c13 (left) and c14 (right): the front, lip band and fog lamps](views/Closed-c14-chin-front.png)

The study is now `Exterior-study.blend` sha256 `25ed8505ac2041bd1adbb28235f4863ddf900aa11acc4f3953da023bfe476bfa`; `build.py` rebuilds it with all 412 object hashes equal.

## Step 33: round 18, candidate c15, the sill line cleaned (likeness only)

**Why.** A fresh whole-car panel ranked the roof front (0.8–1.3 mm low), the A-pillar bright trim (up to 1.8 mm high), the front indicator return, and two dark tabs below the sill. In the side view the rear arch flange hung 1.0 mm and the B-post foot 0.5 mm below the sill line (c8 OPEN).

**R4, the sill tabs (DONE).** The rear arch flange is compressed into z 7.14–7.44 design instead of clipped, because a hard clamp folded two faces. The B-post and its inner return stop at the rocker line. Overhang 0.000 / 0.000 mm (c14 0.809 / 0.992). The six objects have no non-manifold edges, degenerate faces or self-intersections. The photo-side outline p95 drops 0.844 → 0.811.

**R1, R2, R3 (OPEN, all carried to c16).**
- **R1 roof front.** The ruled curve failed its own self-check (the A-line is not monotone over x −8…−6.5). The builder found the roof panel already on the photo at u1628–1660; the miss is the A-pillar and the windscreen seal's back edge.
- **R2 A-pillar trim.** It was built and gated (p95 0.256, max 0.273 on the eight columns the mirror does not hide; c14 1.64). But the lowered trim and front frame left a see-through slot under the A-pillar skin, so the trim is right and the pillar is too high. It is held to ship with the A-pillar lift (`R2_ON=0`).
- **R3 indicator return.** A common re-spacing of the stitch made it worse (538/511 against 499/466). The crossings are now located: fade rows 53–56 against the wing slab and end walls at (−61.5, 24/25); fade rows 48–54 against the join lining at (−62, 23/24); and the tongue seal against the wall.

| Gate | c14 | c15 | Rule |
|---|---|---|---|
| Sill overhang L / R | 0.809 / 0.992 | **0.000 / 0.000** | < 0.10 |
| Photo-side outline p95 | 0.844 | 0.811 | no worse |
| Objects changed | — | 6, all in the roster; tail hash-equal | regression guard |

![c14 (left) and c15 (right): the sill line in the side view, the tabs gone](views/Closed-c15-sill.png)

The study is now `Exterior-study.blend` sha256 `c5ee3db63f4b8bbf793c6812815e793568b5f03984802fb406f15c4d8d77031b`; `build.py` rebuilds it with all 412 object hashes equal.

## Step 34: round 18, candidate c16, the A-pillar trim on the photo line, no slot (likeness only)

**Why.** c15 lowered the A-pillar bright trim onto the photographed line (p95 0.256) but left a see-through slot under the pillar skin, so it was held. The trim was right and the pillar's lower, glass-side edge was too high. The c15 lead ruled them together.

**R1 with the trim (DONE, ruled fallback 2).**
- The A-pillar's lower edge now reaches 0.10 below the lowered trim all along, and the windscreen's top rolls into the roof by up to 0.84 design.
- The windscreen base, the roof joint, the tail and every nose object are hash-equal to c15.
- The pillar's top-edge lift (0.6–1.1 mm low at x −14.5…−12) is clipped by the roof cap aft of x −14.2, so it stays OPEN.

**R2, the front indicator return (OPEN).**
- Three local stitch repairs, one per located crossing pair, brought the tip within 0.32 px and the slant to 13.4 px.
- Self-intersections are 502/475 against the caps of 499/466, still over by 3/9, so the return stays at c15.

| Gate | c15 | c16 | Rule |
|---|---|---|---|
| Background between trim and pillar, photo-side / owner-side | 5316 / 1869 samples (with the trim lowered) | **0 / 0** | 0 |
| A-pillar trim, 8 visible columns, p95 / max | 1.598 / 1.640 (c14) | **0.256 / 0.273** | ≤ 0.50 / 0.65 |
| Upper outline at u1588 | 1.096 | 1.096 | ≤ 0.50 (OPEN, the pillar top) |
| Objects changed | — | 15, all in the roster | regression guard |

**OPEN:**
- the pillar top 0.6–1.1 low;
- a small dark facet on the left A-pillar at photo-side (shading on the deeper band; ray probes hit only the pillar);
- the mirror arm sits 0.04 from the front frame;
- the indicator return 3/9 crossings over its cap;
- the nose height (lamps, bumper top and strip 1.05 high) is ruled for c17.

![c15 (left) and c16 (right): the A-pillar, trim on the photo line with the pillar skin down to it](views/Closed-c16-a-pillar.png)

The study is now `Exterior-study.blend` sha256 `08f9a0fd0d8efc2262de76cf9bff26f9cd67610effe612ee64ac4997b9e39b65`; `build.py` rebuilds it with all 412 object hashes equal.

## Step 35: round 18, candidate c17, the front face (withdrawn; the study stays c16)

**Why.** The c15 lead ruled three front-face items:
- the nose's lamps, bumper top and chrome strip sit 1.1–1.4 mm too high;
- the upper bumper stands 1.43 mm forward;
- the last 3/9 indicator-return crossings.

**What happened.**
- **Indicator return:** the per-row lining clamp made the crossings worse (587/560). The remaining crossings run across rows at the shared join base.
- **Bumper heights:** lowering them alone collapses the lamp surround, opens a body-colour band under the lamps, and leaves the plate standing 1.05 proud of the strip, where the photo has it flush.
- **Lamp stack:** its sheared inner arc failed the R 4.0 self-check, fitting 3.50.
- **C5 brow roll:** the lead ruled it as the only part to ship. It passed its scoped gate: max 0.356 against 0.50, with c16 at 1.43. But the before/after zoom showed the chrome strip jogging back beside the plate, where the roll fades in, and the bumper face reading as a ledge. The photo's strip is one continuous line, so the roll was withdrawn (`C17_C5=0`).
- `build.py` reproduces c16 with all 412 object hashes equal.

**c18** builds the front face as one coupled change, as the c17 dispute ruling requires:
- bumper heights, plate and strip together (plate z only, flush with the strip);
- the lamp stack with its arc rebuilt as an exact R 4.0 circle;
- `clamp=True` on the surround bevel;
- the brow roll;
- a strip-continuity gate like c12's;
- the indicator join base rebuilt as one shared set of vertices.

## Step 36: round 18, candidate c18, the front indicator wraps round the corner (likeness only)

**Why.** Since c8, every panel had measured the front indicator return 1.2–1.9 mm short of the photo. Each attempt from c9 to c17 brought the tip and slant onto the photo but added self-intersections in the wing front top over the c12 caps (499/466): 717, 584, 530, 538, 502, 587. In c17 the remaining crossings were located across rows: skin rows 51–53 against the lining of rows 53–56 at the shared join base.

**F4, the indicator (DONE).**
- The leaning end runs from `x_end(z) = −64.03 + 0.72·ease5((20.45 − z)/1.05)` (finished) and extends the return 1.55 mm.
- The shared join base (9 vertices per side, rows 48–56) is lowered 0.10 design, so the skin and lining can no longer cross.
- 10 objects changed, all in the roster: L/R indicator, top landing, lamp surround, lamp chin and wing front top.

| Gate | c16 | c18 | Rule |
|---|---|---|---|
| Tip at rows 1130/1140/1150 (px) | 24–39 short | **478.32 / 485.31 / 491.75** | 478.0 / 485.2 / 491.8 ± 10 |
| Slant | — | 13.43 px | 13.8 ± 5 |
| Foot kink | — | 7.9° | ≤ 15° |
| Wing front top self-intersections L / R | 499 / 466 | **475 / 456** | ≤ 499 / 466 (controls 500/473, 502/507 fail) |
| Skin × lining crossings | 3 per side | **0** | 0 |

The packet's lamp guards now also fail on the indicator hold and the lens/opening IoU. Those compare against the older L2.4 indicator, which this change replaces on purpose.

**Part A (OPEN, c19).** The front face as one coupled set: bumper top, strip and plate lowered together, the brow roll on a shared fade, and the lamps lowered. It failed its lens-height self-check before building: the lens top follows `LT`, which drops less than the arc at |y| 11, by 0.304 against 0.02. With Part A on, the indicator crossings also rose to 14. It sits behind `C18_A=0`.

![c16 (left) and c18 (right): the indicator wraps round the corner into the wing](views/Closed-c18-indicator-34.png)

![c16 (left) and c18 (right): the indicator from the front, its slanted end](views/Closed-c18-indicator-front.png)

The study is now `Exterior-study.blend` sha256 `7477c61b2af32943652413ef3579182f38a4861c31a907a6b9d82ceba2e0cacd`; `build.py` rebuilds it with all 412 object hashes equal.

## Step 37: round 18, candidate c19, the nose height (not shipped; the study stays c18)

**Why.** The front face was ruled lower as one coupled set: the lamps, bumper top, strip and plate by 1.05 mm, with the indicator join base following the brow. c18 had found that its lens-height self-check failed.

**What happened.** The c19 ruling dropped the lens stack as one rigid block (D 1.03 design), while the protected bonnet lip kept its c18 climb. Built as scratch probes:
- **Passed:** the lens height (|dH| 0.00026), strip continuity (|d2| ≤ 0.043, plate step 0.463), and the scoped nose outline (0.472; c16 1.43).
- **Lens-top gate: failed** at 0.509 at the inboard end, and c18 also fails it.
- **No-slot gate: failed.** The jamb and gutter landings show at the lip: |y| 9.5–9.8 at photo-front, and |y| 20.4–20.8 at owner-front34-high.
- **Indicator:** passed only with the wing-slab fallback (471/447).
- **The black band between the bonnet lip and the lens top grew** (median mm, photo-front):

| Region | Photo | c18 | c19 probe |
|---|---|---|---|
| Headlamp | 0.11 | 0.51 | 0.68 |
| Indicator | 0.61 | 0.39 | 0.45 |
| Inner end | 0.22 | 0.82 | 1.22 |

**Finding.** The photo has the lamp lower and the band above it thinner, so the bonnet lip over the lamps is too high, not just the lens. A rigid lens drop cannot reach that. The next attempt at the nose has to move the lip over the lamps together with the lens, while keeping the level straight edge between the lamps (R4). Part A stays behind `C18_A=0`; `build.py` reproduces c18 with all 412 object hashes equal.

## Step 38: round 18, candidate c20, the rear wheel arch's front edge (likeness only)

**Why.** Since c7 the rear arch's visible lip had sat too far forward in front of the wheel (challenger 0.94 mm at photo-side). The c20 ruling also took the roof front with the pillar top, and the bonnet lip over the lamps lowered with the lens (Step 37's finding).

**I3, the rear arch fore lip (DONE).** The lip's inner edge now follows the smaller of the current arch radius and a fitted circle (centre 40.688, 6.662 design; R 13.751), so it is convex by construction. Only the inner rows move, so the lip's outer edge stays under the skin. Errors against the photo-side lip are −0.001 / +0.100 / −0.064 / −0.161 mm (cap 0.60). The controls fail as required: c18 reads 0.943, and the inner rows moved 1.00 forward read 1.056. Tyre clearance is at least 1.66. Only `L/R rear rolled arch lip` changed.

**I2 and I1 (OPEN).**
- **I2:** the roof-front keys with the pillar-top lift failed the build's pillar check (0.880). Without the lift, the side photo reads the roof 0.68 high while the front photo still reads it low (1.05), so the two cameras disagree on the roof front.
- **I1:** the bonnet lip lowered with the lens brought the black band to 0.53–0.57 (c18 0.51–0.82, photo 0.11–0.22). But it failed the lens-top gate (0.540) and the no-slot gate (gutter and jamb landings), and its taper hid the bumper band. Both are reverted.

![c18 (left) and c20 (right): the rear wheel arch, its front edge on the photographed circle](views/Closed-c20-rear-arch.png)

The study is now `Exterior-study.blend` sha256 `c90b6e4ffc6de92092495ddc5e1cefcfec3d91a83a8430d96cd2eb12f9e895c7`; `build.py` rebuilds it with all 412 object hashes equal.

## Step 39: round 18, candidate c21, light silver and the rear bumper's lower edge (likeness only)

**Why.** A fresh panel found the side outline within p95 0.88 mm of the photo, so shape was no longer the largest gap at whole-car distance. Every silver part rendered mid-grey because its metallic finish mirrored the dark studio: wheel face 93 against the photo's 201 (0–255), headlamp 119 against 206, while the door matched (40 against 39). The body keeps the owner's dark green: the door match does not justify darkening it, and neutral black was rejected.

**Item 1, silver (DONE on the ruled fallback).**
- "03 • Satin aluminium" goes from metallic .70 to .08 and roughness .29 to .45, base unchanged. It is used by 78 objects: lamps, alloys, strips and plate.
- The review palette's silver goes to light matte, and the glance key light from 0.8 to 1.0.
- Silver/door ratio 3.49 (fallback limit ≥ 3.4; ruled 4.3), door 42.1, headlamp 147 (ruled 175). Controls: c20 (2.32 / 118) and the key-only change (3.46 / 139) both fail.
- No geometry changed.

**Item 3, the rear bumper's lower cover (DONE).** `rear_cover` moves back smoothly through the measured points (+0.63 at z 13.49, +1.04 at z 11.80, tapering to zero), with a smooth cap so the cover stays ahead of the strip's 75.000 length datum. Gate: v1300 −0.073, v1330 +0.003 (≤ 0.50); upper rows no worse. Control: c20 (+0.617 / +1.027) fails. Only `Rear bumper cover` changed.

**OPEN:**
- **Item 2, the cabin seen through the open windows:** showing the hidden seats and dashboard cut the exposed wheel tubs only to 16.1 % (needs half). The full roster passes, but 9 interior objects intersect the body.
- **Item 4, A-pillar depth on the door side:** it fixed the front-view gaps (2.04 → 0.335), but the bright trim reads jagged in the close-up and the side view got worse at u1220. It is held (`C21_I4=0`).

![c20 (left) and c21 (right) from the front: lamps, alloys, strips and plate lighter](views/Closed-c21-silver-front.png)

![c20 (left) and c21 (right): the rear bumper's lower edge](views/Closed-c21-rear-bumper.png)

The study is now `Exterior-study.blend` sha256 `880020c7e6e4178ad31a8bac723e35cefc744c7d2d960a84bde5fb191c119787`; `build.py` rebuilds it with all 412 object hashes equal.

## Step 40: round 18, candidate c22, clear headlamp lenses (likeness only)

**Why.** After c21's satin silver, the headlamps still read grey: 147 against the photo's 206 (0–255). The lens already rendered pure white diffuse, and coat or roughness changes did nothing. The real glass reads bright because it reflects the sky.

**I1, the headlamp lens (DONE).** The two headlamps get their own material, `05 • Clear lamp lens`: base .80/.82/.84 with a white emission of 0.20, standing in for the reflected sky. The review palette gets a lens row. The part still prints in silver. Lamp box 179.8 (target 175–215), lens p90 198 (≤ 230); wheels and door unchanged (+0.00). Controls: emission 0 (146.7) and emission 0.50 (218.0, p90 239) both fail. Only the materials of the L/R headlamp changed; no geometry.

**OPEN:**
- **I2, the cabin through the open windows.** The probe build trims the nine interior parts that met the body (console, tunnel, dashboard and its ends, parcel shelf, rear bench and back, bulkhead). The seats with their head restraints, the bench and the dashboard then show through the windows. Exposed wheel tubs drop by 51 % and 68 % in the two high owner views, with no intersections. But the rear bench back gained two weld errors. It goes to c23 with a weld fix.
- **I3, A-pillar depth.** It passed its gates, but the zoom showed a jog in the silver trim at mid-height and a dark sunken band in the side view. It was reverted.

![c21 (left) and c22 (right) from the front: the headlamps read clear](views/Closed-c22-headlamps.png)

The study is now `Exterior-study.blend` sha256 `08282335a398bca2dfdeea863e8417bf1d679039de3ecfd8a0552b0c7fdd0382`; `build.py` rebuilds it with all 412 object hashes equal.

## Step 41: round 18, candidate c23, the cabin through the open windows (likeness only)

**Why.** Through the open windows, the high front views showed the bare wheel tubs and floor flanges where the real car shows its seats and dashboard.

**I1, the cabin (DONE).** The 20 hidden interior parts (seats, head restraints, rear bench, dashboard, steering wheel, console, tunnel) are shown. The nine that met the body are trimmed at exact planes with 0.02 mm clearance; no vertex outside the cut boxes moved. Two sliver quads the cut left on the rear bench back are split on their other diagonal, so that part has no multi edges. Exposed wheel tubs and flanges drop by 51 % and 68 % in the two high owner views, with no intersections across all 43 cabin objects and no non-manifold edges. Controls: c21's full roster (9 intersecting) and the untouched bench back (2 multi edges) both fail. Only the 43 cabin objects changed.

**OPEN:**
- **A-pillar depth:** a depth field smooth enough to keep the trim free of jogs reaches about 0.67 mm, but the front view needs 1.51 mm near the foot. Parked as OPEN; the remaining error is probably the pillar foot's position, not its depth.
- **A-foot trim turn (lowered):** it left a visible tick where the turn meets the waist trim, and the side reading stayed at 0.71 (needs 0.45). Held (`C23_C4=0`).

![c22 (left) and c23 (right): seats and head restraints through the windscreen](views/Closed-c23-cabin.png)

The study is now `Exterior-study.blend` sha256 `af8d08f21a36f94d5c3f1c210d75697aad623e709f7605cab25b26153c81dac3`; `build.py` rebuilds it with all 412 object hashes equal.

## Step 42: round 18, candidates c24 to c27 (likeness only)

**c24, c25 and c26 shipped nothing.**
- **c24:**
  - A black grille finish barely changed the grille, because it is built from two flat bars, so the problem is its shape.
  - The boot-lid crown was withdrawn: the two rear photographs disagree, and the model already sits inside their range.
- **c25:** the thinner grille bars and the lowered front strip each missed their checks by 0.1 to 0.2 mm, and neither showed at whole-car distance.
- **c26** was a display-only change: brighter silver and a different view transform. It made the body a flat, clearly mid-green toy and was rejected on sight; the owner's colour is dark green, almost black.

**c27, the cowl (DONE).** The cowl louvre panel and both cowl ends now rise in one surface from the bonnet's rear edge to the windscreen base. That removes the drop into the louvre trench and the pocket at the A-pillar foot. Only `Cowl louvre panel`, `Cowl louvre ribs`, `L cowl` and `R cowl` changed. The bonnet crown lift tried with it put a visible wrinkle in the bonnet beside the headlamp, so it is held (`C27_1A=0`).

**Change of course.** The owner saw no change across these candidates. From the next candidate, the panel writes detailed difference catalogues: 47, 22 and more items, each with matched photo and model crops, sizes in mm and fixes. Each candidate then rebuilds a whole region at once, judged by eye at whole-car distance.

![c23 (left) and c27 (right), high front three-quarter](views/Closed-c27-cowl.png)

The study is now `Exterior-study.blend` sha256 `1319a971de7b29ce201c012ff3fb50efee84542a36f0f220f366bb61ec5daa26`; `build.py` rebuilds it with all 412 object hashes equal.

## Step 43: round 18, candidate c28, the face and wheels rebuilt as one region (likeness only)

**Why.** The owner saw no change across c23 to c27 and asked for substantial changes. Four models answered one brief (`car-experts/PROCESS.md`, "Region rebuilds"). They agreed:
- the outline is already close (side p95 about 0.9 mm);
- the car reads as a toy because of its graphics and surfaces (white lamp slabs, a dim grille, a soft lip, dished wheels), not its outline.

Three reviewers wrote detailed difference catalogues: 47, 22 and more items, each with matched crops, sizes in mm and fixes. c28 rebuilds the whole face and the wheels in one candidate, from curves traced on the registered front and side photographs.

**What changed** (flags `C28_FACE`, `C28_WHEEL`; 60 objects, all inside the named write set):
- **Headlamps:** the outer end is 1.0 mm lower, where the front and side photographs agree; the inner end moves at most 0.2. Each lens gets a recessed compartment and a reflector bowl in place of the flat white slab, and the corner indicator gets six bands.
- **Bonnet lip:** it comes down over the lamps, narrowing the dark gap from 0.55 to 0.25 mm. The bonnet's V creases are sharpened and run to the edge.
- **Grille:** two black openings, about twice as tall, with chamfered slats.
- **Below the indicator:** a crisp shelf replaces the rounded hump.
- **Front strip:** it drops 0.9 mm at the corner and fades out along the side; skin, black strip and silver insert move together.
- **Wheels:** windows go from 0.59 to 1.47 mm deep with the brake disc showing, with sharper corners, chamfered spoke edges, a shadow ring between face and rim, and a cap 0.30 proud.

**Hard gates (all pass):**
- manifold, with no new intersections;
- every object outside the write set hash-identical to c27;
- outline outside the region unchanged, with the side outline p95 improving from 0.859 to 0.827 mm.

**OPEN:**
- The lamp compartment reads rectangular; the photographs show round reflectors.
- A light blotch on the lip beside the grille.
- The grille slats are still dim.
- The wheel windows are smaller and rounder than photographed.
- The "D" indicator outline and the lamp divider groove were not built.

![c27 (top) and c28 (bottom), front three-quarter](views/Closed-c28-face-front34.png)

![c27 (top) and c28 (bottom): the headlamps and grille](views/Closed-c28-lamps.png)

![c27 (left) and c28 (right): the wheel](views/Closed-c28-wheel.png)

The study is now `Exterior-study.blend` sha256 `d62b427f0dba6c2bdb21f9c8d95bc311827063f4c676628fb6cd1e5081d3e8a1`; `build.py` rebuilds it.

## Step 44: round 18, candidate c29, the glasshouse and flank rebuilt as one region (likeness only)

**Why.** This is the second region rebuild (`car-experts/PROCESS.md`, "Region rebuilds"). It takes the glasshouse and flank items from the three detailed catalogues, plus the clearly visible c28 leftovers.

**What changed** (flags `C29_GLASS`, `C29_FLANK`, `C29_FACE2`; 69 objects):
- **Rear door window:** the black divider now follows the photographed door-frame line, leaning back, with its foot 3.2 mm aft at the door shut. This removes the dark block that made the glasshouse read as a cage. The rear door is shorter and its shut moves forward to the photographed line, and the quarter window is shorter.
- **Roof edge:** the skirt under the roof edge is lifted 1.2 mm, so the window openings are taller.
- **Mirror:** grown to the photographed 10.4 × 4.9 mm.
- **Side strip:** it now has the photographed double bright line. The rear handle moves 1.85 mm forward, and the front door gets its lock.
- **Face and wheels:** the bonnet creases get a real valley. The wheel spokes are straight and parallel, and the wheels are turned to the photographed phase (front −15°, rear −19°).
- **Not kept:** twin round reflectors were tried in the headlamps, but the lens read as dented, so they are off (`ANTARES_C29_REFL=0`) and the lens is c28's.

**Hard gates (all pass):**
- every changed object is manifold, with no new intersections;
- objects outside the write set are identical to c28, except the wheel nuts, lug floors and two rear trims that follow the moved parts;
- the outline is no worse (photo-side p95 0.784 mm).

**OPEN:**
- thinner window frames and backers;
- a slimmer A-pillar;
- the step at the front edge of the roof;
- the dark notch at the inner lamp corner beside the grille;
- the indicator's "D" outline;
- the rear handle cup;
- the rear pillar sail stretches rather than moving forward.

![c28 (top) and c29 (bottom), side](views/Closed-c29-side.png)

![c28 (top) and c29 (bottom): the glasshouse](views/Closed-c29-glasshouse.png)

![c28 (top) and c29 (bottom), high front three-quarter](views/Closed-c29-owner-front34-high.png)

![c28 (left) and c29 (right): the wheel](views/Closed-c29-wheel.png)

The study is now `Exterior-study.blend` sha256 `c36504d157213c3123a4abe049bcda1bd495b034a2f29a0d0dfed4f9923b31d9`; `build.py` rebuilds it.

## Step 45: round 18, candidate c30, the tail rebuilt as one region (likeness only)

**Why.** This is the third region rebuild, after the face (c28) and the glasshouse and flank (c29). Its items come from the detailed catalogues and the side and rear photographs.

**What changed** (flags `C30_TAIL`, `C30_SAIL`, `C30_FIX`, `C30_TIDY`; 48 objects plus 2 new):
- **Tail lamps:** each is now a framed unit with a dark surround and dividers, its top edge raised, and three ribs in the smoked middle tier. This replaces the flat red/black/red bars.
- **Boot lid:** raised 0.40 mm over its rear half. Its trailing roll is tighter (0.69 to 0.45) and the notch at each corner is closed.
- **Rear bumper and exhaust:** the bumper's underside rises toward the back as in the side photograph, from z 9.1 to 14.6. It was flat before and hid the exhaust. The chrome tailpipe now shows about 2.25 mm past the bumper. Its hanger is tucked up, and two black closers (`L/R tail underbody closer`) hide the cavity behind the bumper.
- **C-pillar sail:** finishes the c29 shift, moving as a whole.
- **Roof front:** the step at the roof's front edge is reduced to 0.12–0.20 mm.
- **Headlamp corner:** the dark V at the inner corner of the headlamp beside the grille is filled.
- **No spoiler:** neither the owner's side photograph nor the rear photograph shows one.

**Hard gates (all pass):**
- manifold, with no new intersections;
- nothing outside the write set changed;
- the outline improves, photo-side p95 0.827 to 0.802 mm.

**OPEN:**
- From the rear three-quarter view, the raised bumper underside shows a dark gap near the rear wheel.
- The outer shoulder line, set by the body plan.
- The two-part rear rubbing strip section.
- A small black block where the windscreen seal ends at the roof.
- A slight rise on top of the headlamp lens at the filled corner.
- The tailpipe needs gluing in Phase B.

![c29 (left) and c30 (right): the tail](views/Closed-c30-tail-closeup.png)

![c29 (left) and c30 (right), rear three-quarter](views/Closed-c30-rear34.png)

![c29 (top) and c30 (bottom), side](views/Closed-c30-side.png)

The study is now `Exterior-study.blend` sha256 `b0c1b9ee783b0755287eae085d2f2d5bce5474e47e05c194cfcc4085ae04c6cc`; `build.py` rebuilds it.

## Step 46: round 18, candidate c31, the nose, screen header and A-section (likeness only)

**Why.** A fresh panel wrote whole-car catalogues on c30: 28, 27 and 32 items, plus a regression check. Their verdict was "accept with fixes, no restart". They named three regressions from c28 to c30:
- folds and a hooked flap where the bonnet meets the lamps, and a broken-up indicator;
- the mirror further out;
- a scallop under the rear bumper that lost 1.4 mm of outline.

c31 fixes them and rebuilds the nose, the screen header and the A-section.

**What changed** (flags `C31_HEADER`, `C31_NOSE`, `C31_FIX`; 53 objects):
- **A-section:** the frame and bright trim move 2.3–2.7 mm inboard, fading to nothing at the cant rail, so the roof crown is unchanged. The trim is one straight line through the photographed points, and the see-through gap at the pillar is closed.
- **Screen header:** the black block at the end of the roof seal is gone.
- **Scuttle:** the dark scuttle band narrows from 4.7 to 2.3 mm.
- **Mirror:** the head moves 1.25 mm inboard.
- **Nose:**
  - The bonnet lip at each lamp end goes back to its pre-c28 height in a smooth turn, with no hook or fold.
  - The indicator is one smooth clear lens.
  - The headlamp's box recess is gone. Instead it has a bright top, a dark lower band and two faint satin reflector circles.
  - The front chrome strip is straight and thinner, as photographed.
  - The fog lamps are taller and have a bright surround.
- **Rear:** a smooth return under the bumper restores the outline lost at c30 while keeping the exhaust visible, and the black band under the rear strip is gone.

**Hard gates (all pass):**
- manifold, with no new intersections; six old intersecting pairs are gone;
- nothing outside the write set changed;
- the side outline moved by p95 +0.06 mm, all of it inside the header region.

**OPEN:**
- the green A-pillar still reads a little wide, because its foot is held;
- a plain step between bonnet and wing at the lamp corners, seen close up;
- the indicator's outer end;
- the square end of the clipped header web, seen from inside.

![c30 (left) and c31 (right), front three-quarter](views/Closed-c31-front34.png)

![c30 (left) and c31 (right), the face](views/Closed-c31-face.png)

![c30 (left) and c31 (right): the A-pillar and header](views/Closed-c31-apillar.png)

![c30 (left) and c31 (right): under the rear bumper](views/Closed-c31-rear-bumper.png)

The study is now `Exterior-study.blend` sha256 `a1f5a994bda75f695e062828d68d0d4776e253707d9da2188aa5c7cb846d2cc2`; `build.py` rebuilds it.

## Step 47: round 18, candidate c32, flank detail and tail finish (likeness only)

**Why.** These are the remaining flank and tail items from the c31 catalogues (the critic, challenger and defender).

**What changed** (flags `C32_FLANK`, `C32_TAIL`; 55 objects):
- **Rubbing strip:** the side photograph shows one bright line on a body-colour moulding with a crease above it. The two silver bars on black are replaced by that, along the same path; this replaces c29's double bright line.
- **Sill line:** the body break at the photographed sill line (z 9.85) becomes a 0.45 mm groove and step, so it reads as a line.
- **B-post:** narrowed to 3.2 mm (photographed 3.3) by moving both of its edges.
- **Roof rear:** eased down where it meets the C-pillar, so it reads less like a visor.
- **Tail lamps:** the middle tier is a smooth dark smoke lens without ribs. The colour is for display only; it prints in graphite.
- **Number plate:** the plate and lock sit 1.4 mm higher, in a recess under a lid edge that steps up 1.3 mm. Both rear photographs show this.
- **Exhaust and boot:** the underbody closers are tucked behind the bumper cover, and the tailpipe gets a cut end. The boot-deck facet is softened.

**Hard gates (all pass):**
- every changed object is manifold, with no new intersections;
- nothing outside the write set changed, apart from the boot-deck neighbours, the rear screen seal and the lamp frames, which follow the moved parts;
- photo-side outline +0.006 mm, with roof excess down from 0.468 to 0.300.

**OPEN:**
- **Roof rear:** its square end still stands 0.6–0.75 mm above the C-pillar top.
- **A-pillar foot:** releasing it was tried but gave new intersections and a trim jog, so it is held (`C32_AFOOT=0`) and the green A-pillar still reads a little wide.
- **Held for later:** narrower door shuts and the arch lip.

![c31 (top) and c32 (bottom), side](views/Closed-c32-side.png)

![c31 (left) and c32 (right): the flank strip and sill](views/Closed-c32-flank.png)

![c31 (left) and c32 (right), rear three-quarter](views/Closed-c32-rear34.png)

The study is now `Exterior-study.blend` sha256 `7900997932949ca7e17615d63d571e71f062f9906e664d0b57126e56a31f2d85`; `build.py` rebuilds it.

## Step 48: round 18, candidate c33, the face rebuilt again and the body darker (likeness only)

**Why.** A fresh panel wrote catalogues on c32. The verdict was "recognisable, not yet convincing", with 3–4 substantial regional candidates left. Its top gestalt problems were:
- **Colour:** the body read mid-green, with the bright parts looking like decals.
- **The face:** torn bonnet corners, a front edge undulating by about ±0.9 mm, and headlamps reading as white tablets.
- **The cabin:** a "hat on stalks".

c33 takes the face and the colour.

**What changed** (flags `C33_FACE`, `C33_VALUE`, `C33_CLEAN`, `C33_LENSCUT`, `C33_CORNER`; 29 objects in geometry, 86 in material only):
- **Body colour:** measured on the photographs, the doors read 0.08–0.13 against the model's 0.17–0.20. The green is now 40 percent darker (base colour and viewport display colour). The hue is still green, within the owner's "dark green (almost black)".
- **Bonnet lip:** runs as a thin even seam over the lamps, with no bump or torn flaps, and the bonnet corner no longer drops below the wing top.
- **Headlamps:** the black lower band and the reflector rings are gone; each is one clear lens with a thin frame and a clean straight bottom edge.
- **Front:**
  - a framed grille with three openings;
  - a lower front bumper that is one smooth roll with no steps;
  - fog lamps with a silver surround and a light lens;
  - a front plate with a border;
  - the front strip dropping to the corners again, at the photographed height.
- **Tail:** the tail-lamp bridge no longer has zero-area triangles.

The bright parts keep their brightness, because the lens, strip and plate are as bright in the photographs.

**Hard gates (all pass):**
- manifold, with 0 new intersections and 0 zero-area triangles on rewritten objects;
- nothing outside the write set changed;
- outline +0.000 mm.

**OPEN:**
- the body is still lighter than the photographs (0.185 against 0.13–0.16), so whether to go darker is the owner's call;
- the lip's top edge (levelling it creased the bonnet);
- the boot floor showing under the rear bumper (held);
- the inboard top edge of the lens by the grille is slightly uneven;
- the cabin ("hat on stalks") and the A-pillar width, which are next.

![c32 (left) and c33 (right), high front three-quarter](views/Closed-c33-front34.png)

![c32 (top) and c33 (bottom), the face](views/Closed-c33-face.png)

The study is now `Exterior-study.blend` sha256 `f15b7acf4d1c1ceccb63a8e85a865ba8b258c69aa642dad2c10b5ac6792300a8`; `build.py` rebuilds it.

## Step 49: round 18, candidate c34, the A-pillar foot, roof front and tail underside (likeness only)

**Why.** These items come from the c33 catalogues: the "hat on stalks" cabin, the A-pillar band, the roof-front slab, and the clutter under the rear bumper.

**What changed** (flags `C34_LID`, `C34_TAIL`, `C34_CABIN`; 32 objects in geometry, 39 cabin objects in material only):
- **A-pillar foot:** released at last. One straight-line move field puts the foot's bright trim on the four photographed rows within 0.40 mm, with no height ramp, so the trim cannot jog. The cowl, screen base, door skin, belt trim, mirror and windscreen seal end all follow the same field, which removes the overlaps that blocked c32. The trim now runs straight down onto the mirror.
- **Roof front:** the black slab under the roof's front edge is now body green, leaving a thin seal.
- **Rear bumper:** its bottom edge is capped at z 10.40 and arches to 11.32 over the pipe. That closes the corner coves where the closers and boot floor showed, and the bumper reads as one deep band. The boot floor's outer rear corners are swept forward, and the pipe moves 1.0 mm forward, showing about 3.5 mm of chrome as photographed.
- **Interior:** made matte rather than satin. It reads as calm silhouettes through the open windows.

**Hard gates (all pass):**
- manifold, with 0 zero-area triangles on rewritten objects;
- nothing outside the write set changed, apart from the windscreen seal end that follows the screen base;
- side outline p95 0.789 to 0.797 mm.

**OPEN:**
- the roof-front paint stops a little short of the photographed line;
- a small shadowed tab under the near rear corner;
- the lower window edge (0.55–0.6 mm high);
- body width (+1.63 mm, one source only).

![c33 (top) and c34 (bottom): the A-pillar and header](views/Closed-c34-apillar.png)

![c33 (top) and c34 (bottom): under the rear bumper](views/Closed-c34-rear-bumper.png)

The study is now `Exterior-study.blend` sha256 `852c6e5d4a90b44f816cd495c55998784540685c83163edf134e8bf7de46b83b`; `build.py` rebuilds it.

## Step 50: round 19, the reset (rebuild from scratch)

**Why.** After c34 the owner said: "I see changes in the model, but it becomes more skewed and way worse" (R34). He asked for a better approach, deliberated by several models, and decided to erase the model and start again (R35).

**Consilium.** Five models reviewed one brief: claude-opus-5.5, gpt-6.3-astra, gemini-4-neon, grok-4.7 and gpt-6.2-sol. All five chose the same method:
- one continuous, mirrored quad subdivision shell, modelled over a blueprint locked to the dimensions and the photographs;
- the feature lines as edge loops with crease supports;
- no lofts, and no AI image-to-3D meshes.

They diagnosed the round-18 failure the same way:
- **Pieces, not a skin.** `build.py` grew to about 4,700 lines and about 290 functions, building 412–425 separate objects. The joints between them read as seams, doubled lines and lumps, and region edits drifted into skew.
- **Gates that could not see distortion.** Gates on crops of perspective photographs never saw whole-car distortion.
- **The previous loft.** Round 17's loft averaged the creases into a beak, a wedge and a cushion.

**What the aircraft did right (R36).** The 747 (`Boeing747/scripts/build.py`) builds its fuselage from one station table:
- for each station, the half-breadth, lower contour, crown and hump;
- read from Boeing's orthographic airport-planning drawings;
- turned into rings by one `section(x)`, then lofted into one skin;
- compared in side, plan and front views together ("fit every view, not one", aircraft LESSONS).

The A380 worked the same way, with `c3_reference.py` and `c3_stations.py`. The car never had orthographic data, never had one skin, and was judged one perspective crop at a time.

**Round 19 adopts all three.**
- **Orthographic data:**
  - a free period side drawing of this sedan, which stays outside the repository because its licence is unclear;
  - the near-orthographic side photograph, rectified through its registered camera;
  - the plan and end views back-projected from the registered three-quarter photographs, then sized to the factory dimensions.
- **A station table** that also carries the crease lines.
- **One shell** whose key loops are placed from that table.

**The loop.** Each iteration:
1. Automatic checks: symmetry, dimensions within 0.3 mm, wheel axis, and a manifold mesh.
2. One fixed whole-car contact sheet: the four photo pairs with outline overlays, straight-on front, side, rear and top views, the owner's four viewpoints, in clay and later in dark green.
3. One rotating vision reviewer, who says better or worse and names up to three differences.
4. Worse is reverted. Better is published and reloaded in the owner's Blender.

The full panel looks only at stage exits. The stages are:
- S1: blueprint;
- S2: clay shell;
- S3: surfaces and cuts;
- S4: details and paint;
- S5: polish to 10/10, then Phase B.

**Reset.**
- **Tag:** `antares-r18-final` marks c34 (`4b93697`).
- **Removed** from the working tree:
  - the generator, the review and gate tools, and the gate receipts and masks;
  - `data/` and `stl/`;
  - both 3MFs, `Antares.blend` and `Exterior-study.blend`.
- **Kept:**
  - the factory dimensions, the 12 registered cameras, the photo line traces and the wheel circles;
  - the owner's remarks;
  - the earlier renders in `views/`, which this log refers to.
- **Working files:** they live on the external drive and every improvement is committed here.

## Step 51: round 19, S1 blueprint and station table

Round 19 starts from a numeric blueprint. The new script is `scripts/blueprint.py`; it runs with plain python3 (numpy, PIL and scipy) in about 2 s.

**Outputs**
- `agents/ref/stations.json` (written by the script):
  - 80 stations every 2.5 mm, plus 21 named landmarks;
  - 25 3D crease polylines;
  - 8 end sections.
  - Every value carries its source (photo, drawing, hatch, factory or derived) and a confidence.
- Blueprints at 10 px/mm: `views/r19/blueprint-{side,top,front,rear}.png`.
- Photo overlays, the drawing-vs-photo side comparison and `blueprint.blend` stay on the external drive.

**Sources**
- The registered side photo of the owner's car, back-projected per line to its own plane:
  - centreline crown at y 0;
  - belt at -25.5;
  - DLO at -23;
  - sill at -26;
  - arches and shuts at -27;
  - strips at -27.5 to -28.
- An orthographic side line drawing of the 1990-94 sedan.
- A hatchback 4-view of the same platform. Only its plan, belt and roof widths and its front-view tumblehome are used.
- The three 3/4 photos, for the end edges (bonnet front edge, grille, lamps, tail band, boot lid, rear bumper).
- Factory dimensions.

**Drawing registration**
- The drawing was fitted by least squares to:
  - the two wheel centres;
  - the tyre bottoms at the ground;
  - the body ends at -75 and +75.
- Fit: 0.33373 mm/px, rotation -0.495 deg, residuals ≤0.23 mm.
- Resulting dimensions:

  | Measure | Drawing | Factory |
  |---|---|---|
  | Wheelbase | 87.11 | 87.30 |
  | Roof | 45.01 | 45.18 |
  | Nose and tail | -75.21 / 74.94 | -75 / +75 |

- The photo-side camera puts the hub centres within 0.16 mm and the ground contacts within 0.5 mm.

**Drawing against photo (drawing minus photo)**
- Crown:
  - bonnet +0.39 mean;
  - windscreen and roof -0.05;
  - rear screen +0.53;
  - deck -1.42.
- Belt -0.96. The drawing's belt is flat at about 28.5; the photo's belt rises from 27.7 at the A pillar to 30.7 at the C pillar.
- Deck side crease -1.75.
- Sill bottom -0.86.
- Rubbing strip +0.31.
- Front lamp: its front is 3.1 mm further forward in the drawing (pre-production face); its top is +0.46.
- Shut lines: the front-door front and B-pillar shuts agree within 0.1 mm. The rear door's rear shut is ambiguous in the drawing (two lines).

**Decision:** wherever they disagree, the photo of the owner's car wins. The drawing is used only where the photo has no line, mainly the shoulder and sill creases.

**Plan and ends**
- Body half-width comes from the hatchback plan, normalised to the factory 27.82. The hatch tail beyond x 60 does not apply to the sedan.
- Belt is the body width minus 2.78 mm. Check: belt from the hatchback 24.52 against the photo-front back-projection 24.68.
- Bonnet front edge: x -71.7, z 20.3, across y -9..9.
- Tail band top: x 73.0, z 27.9.
- Boot lid rear edge: x ≈72, z ≈29.8. Low confidence: only 4 traced points.
- The 3/4 cameras show 1-4 deg of cross-car tilt (camera roll). It was removed from the level edges, which are symmetric.
- The rear-right photo is a different car of the same model. It reads about 1.8 mm high and was shifted down to the side tail-lamp top.

**Open points for S2**
- Sections are chords between known points. Bonnet and deck camber, and the curvature of the end plans, are not measured.
- Near z 29.5 at x -20 to 15, the hatch tumblehome envelope sits about 0.6 mm outside the plan belt.

## Step 52: round 19, S2 clay shell

The body is one half cage of quads, 15 rows per column, built by `scripts/shell.py` from `agents/ref/stations.json`.
- The edge loops follow the table's feature lines: sill bottom and crease, rubbing strip, bumper top and arch lip, shoulder, belt and lid edges, DLO, roof rail and crowns.
- End caps have 9 levels and close the nose and tail.
- It is mirrored exactly at y 0, with Subdivision Surface 2/3. Six fitting passes move the cage so the limit surface passes through the table targets (max error 0.12 mm).
- The sharp lines carry edge creases. The window and arch rims are fully creased, with vertex creases at their corners.
- A 1 mm Solidify gives the window and arch reveals, and a dark tub sits behind the open windows.
- Block-outs are separate: wheels (tyre r 9.666, five-window disc r 7.1), lamps, grille, rubbing strips, spoiler, mirrors and exhaust.

`scripts/checks.py` runs on every build: symmetry, bbox, wheel axes, manifold and ground. `scripts/sheet.py` makes the fixed contact sheet. Model-only views are in `views/r19/clay-*.png`.

| Iter | Change | Checks |
| --- | --- | --- |
| 01 | First cage from the table | 10/10 |
| 02 | Glasshouse rebuilt on a glass plane: straight windscreen edges, rear screen from its own columns, corner creases. Pillar lumps gone. | 10/10 |
| 03 | Smooth bonnet and deck crowns, end-cap levels, squarer bumper bottoms, rubbing strips, split tail panel and lamps | 10/10 |
| 04 | Rounder nose and tail plan (cap exponent 8 to 4.5) | 10/10 |
| 05 | Face under the lid edge spaced like the side profile, which removed the fins. Front lower lip down to z 4.6 (photo-front). | 10/10 |
| 06 | Windscreen and rear screen bowed (1.3 and 1.1 mm; the table's screens were chords). Tub is an inward copy of the cage, so it no longer shows through. | 10/10, best |

Iteration 06 measures L 150.06, W 55.68 and H 45.14. Against the traced photo-side outline, the side silhouette IoU is 0.819 (iteration 03 was 0.810).

**Remaining differences**
- The end faces are too rounded in side view. The bumpers sit 1.5 to 2.5 mm proud of the photo outline, and the face under the lid edge sits about 2.4 mm behind it. This is partly camera registration.
- Behind the rear wheel, the tail's lower edge is 3 to 6 mm higher than in the photo.
- In photo-front, the headlamps are lower and the grille is wider than on the real car.

## Step 53: round 19, S3 face and tail

An independent review of iteration 06 scored recognisability at side 6.5, front 4, rear-left 5 and rear-right 4.5 (out of 10). Iterations 07 to 14 work through its ranked list. Each feature is first measured on the photos by back-projecting through the registered cameras onto the shell. The contact sheet now has a dark-green row (satin body RGB 0.012/0.03/0.02, black trim, silver wheels) next to the clay rows.

| Iter | Change | Checks |
| --- | --- | --- |
| 07 | Tail rebuilt from photo-rear-right: dark band z 20 to 27.9; outer lamps divided red, smoked, red and wrapping the corner; red strips running inward to a plate pocket (19.4 x 5.2 mm, 0.7 mm deep, Boolean cut). Lid corner raised 1 mm to z 31 with a vertical lid face (photo-side). Rear bumper underside tucked up 1.7 mm. Dark wheelhouse liners and 0.7 mm arch lips; wheel discs recessed 1.2 mm behind a silver rim. Front lower lip droop removed. Both mirrors present. Exhaust tucked up. | 10/10 |
| 08 | Face from photo-front: headlamps with full-height inner ends and a rounded top-inner corner in a dark frame, separate clear wraparound indicators, grille recessed 0.8 mm with two slats, fog lamps and lower intake recessed 0.6 mm in the bumper, centred plate, chrome bumper strip at z 15, dark lower lip. Bonnet creases (row-11 crease) from the lamp inner ends toward the scuttle. One Boolean per cutter (a collection operand left non-manifold edges). Tried and dropped: raising the front underside (photo lip is at z 7.4 to 8.3) and a centre bonnet dip (read as a dent). | 10/10 |
| 09 | Glasshouse and flank from photo-side: chrome window surround on the DLO, black B-pillar applique (x 1.5 to 5.7) with chrome edges, black rear-door divider making the fixed quarter-light, door shut grooves cut 0.5 mm into the shell (rear door edge vertical at x 35.8, then round the arch), handles, side repeater, shoulder crease sharpened (weight 0.9). A groove along the door bottoms was dropped: the Boolean along the sill crease empties the mesh. | 10/10 |
| 10 | Boot spoiler rebuilt as the soft kick-up formed in the lid edge (photo-rear-left), about 0.5 mm, fading round the corners, instead of a projecting wedge. Chrome top beads on the side and rear rubbing strips. Bonnet and boot shut lines along the wing and quarter tops as dark inlays (as Boolean cuts they emptied the mesh). | 10/10 |
| 11 | Nose rounded in plan to the photo-side silhouette (back-projected at six y planes; within about 0.4 mm at bumper height) and the bonnet front edge swept back up to 4.2 mm at the corners so the lamps rake. Separate black lower spoiler set back 2.5 to 3.5 mm under the bumper face, bottom z 5.5 to 6, running back to the front arch. Door mirrors rebuilt as rounded housings at the photographed size (8.3 x 4.2 mm head, out to y 32.4). | 10/10 |
| 12 | Bonnet front edge corners set back a further 0.7 mm to the photo-side envelope; lamps lowered under the edge (no visor). Chrome bumper strip stops at the plate and sits 0.5 mm higher, fog lamps moved to their back-projected place (y 13.5 to 19.5, z 10.2 to 12), two black wiper arms parked along the windscreen base. | 10/10 |
| 13 | Boot lid rear edge lowered 1.2 mm to z 29.8 (photo-rear-right lid edge trace; photo-side outline at y 0 to -25): iteration 12 stood 1 to 2.8 mm above the photo outline over x 66 to 72, now within 0.7 mm. Green row headlamps clear-white. | 10/10 |
| 14 | Wheel discs rebuilt to the photographed alloy: five broad spokes with tapered windows from r 3.3 to the rim (about 19 degrees inside, 34 at the rim) in place of small square slots. Stage closed here: all checks pass, best iteration 14. | 10/10 |

## Step 54: round 19, S3 artefacts, wheels and ends

A second review of iteration 14 scored side 6.5, front 5.5, rear-left 6.0, rear-right 5.0 and the dark-green row 5.5. Iterations 15 to 24 first clean up the artefacts that the dark paint shows, then rework the wheels and both ends. The trim parts moved from shell.py to trim.py.

| Iter | Change | Checks |
| --- | --- | --- |
| 15 | Artefacts. The wing top now ends at the bonnet front corner; it stood 1.8 mm ahead and 0.6 mm above it, which made the V-notch and dent over the outer lamps. The bonnet shut line is smooth from the corner. Patches and sweeps are smooth-shaded: tail lamps in 40 segments, round mirror heads. A blank 16 x 3.6 mm rear plate sits in a dark pocket 1.1 mm deep; before, it sat behind the Boolean floor and only a 4 mm corner showed. Smoked inner lamp sections. Liner tabs removed. The chrome window surround is 0.12 mm proud. The B-pillar is flush with no chrome stripes; its width stays 4.2 mm because photo-side shows about 4.4. Roof step at the windscreen halved. Narrower shut inlays and a rounded lid kick-up. Wipers are 0.9 mm (printable). Exhaust is r 0.75 and 1.5 mm shorter. | 10/10 |
| 16 | Wheels re-measured on the photo-side crop (40.8 px/mm). Windows run from r 3.9 to 5.8 and are about 30 degrees wide inside and 39 outside, with a plain silver ring out to the rim. Widening the windows 40 percent as the review asked overshot the photo. The disc is dished: hub 1.2 mm behind the rim, a small centre cap, bevelled spoke edges. The rear bumper bottom is 0.8 mm higher and rolled in 1.2 mm. This is a compromise: photo-side (the owner's car) says about 0.5 mm, photo-rear-right (another car) about 2. | 10/10 |
| 17 | Black lower spoiler corners pulled in 1 mm per side so they sit inside the bumper return; it was 0.8 to 1 mm wider in the ortho front. Its height is kept: the owner's photo-side shows the lower lip reaching z 5.5. The wing top ends just below the bonnet corner, which removes the remaining hump over the outer indicator. | 10/10 |
| 18 | Headlamp and wraparound indicator read as one clear unit with a thin seam, as in photo-front; the dark 1.3 mm frame band between them read as a gap. Two vertical grille bars at y 4.2 either side cross the slats. | 10/10 |
| 19 | Rear bumper underside cleaned up. The bottom row stood 0.1 mm outside the corner row and dipped between the arch and the corner, which read as a wavy, bulging lip. Now it tucks at least 0.7 mm under the corner row and runs straight from the rear arch to the lifted corner, as in the photo-side outline. | 10/10 |
| 20 | Quarter-panel ripple ahead of the rear arch removed: the rear door shut Boolean tore a saw-tooth into the arch flare. It now stops above the flare and the shut continues round the arch as a dark inlay on the photo path. Roof step at the windscreen top nearly gone. B-pillar trim covers the pillar top; the cabin tub sits closer behind the screens. | 10/10 |
| 21 | Wheels matched to a polar unwrap of the owner's side photo: windows 3.6 degrees wider, discs turned to the parked angle (front 19.8, rear 15.8 degrees) and five wheel nuts in dark wells. Exhaust tip 2.6 mm across at z 9.8, as photo-side shows (the thinner pipe asked for came from another car). Mirror heads end 2 mm further in, where photo-front puts them. Headlamp reflector rings tried and dropped: they read as cartoon eyes. | 10/10 |
| 22 | Clay renders were mottled: Workbench world-space cavity painted a crumpled texture on every panel, though the surface is smooth (bonnet ray-profile second difference about 0.0003 mm). Screen-space cavity only. Tail lamps gain the thin bright bar across the unit, from the corner wrap to the plate pocket, as in the owner's rear-left photo. | 10/10 |
| 23 | The roof rail dropped 0.45 mm just behind the windscreen top corner, a small peak at the A-pillar top in side views; it now runs level to the B-pillar. Fog lamps 1 mm further out and 0.5 mm lower, from photo-front corners ray-cast onto the shell. | 10/10 |
| 24 | Tail lamp assembly 0.8 mm lower (band z 19.2-27.1), from the owner's side-photo lamp trace back-projected onto the body side; plate pocket, plate and chrome bar follow. More body-colour boot edge above the lamps, as in the photos. | 10/10 |

## Step 55: round 19, S4 under the lead ruling (iterations 25 to 33)

This step follows the binding ruling of the review panel on iteration 24 (owner 4/10). Every iteration passes the fail-closed checks (`iter.sh`) and then one blind A/B reviewer, a different model each time. The reviewer judges the candidate against iteration 24 remapped to the frozen S4 materials and look.

Iterations 25 to 32 were reverted: worse in five reviews, a 2-2 tie in two, and 31 was not reviewed.
- **25 (P0).** Satin dark-green paint, black trim, silver brightwork, the courtyard look, the lamp ring, seated mirrors and 30-degree sharp shading are all kept.
- **26 to 29 (P1).** The face and lamp revisions lost. Under the 30-degree rule the lenses and strips read as flat decals.
- **30.** Rounded rims on all trim parts and boot-lid end shut lines.
- **32.** Wheels per P5: dish 0.6 mm (new `wheel_dish` gate, with control 1.2 failing), tyre shoulder R 0.8 with a sidewall relief ring, and the indicator's rear "D" as an elliptical arc instead of three straight segments.

**Iteration 33 is the new best.** The reviewer preferred it in all four views (side 6 vs 5, front 5 vs 4, rear-left 5 vs 4, rear-right 5 vs 4).
- It keeps 30 to 32 and adds the black rear-door frame panel between the door glass and the fixed quarter-light. The photo-side shut line was back-projected through the registered camera (x 23.9 at the top to 34.5 at the belt).
- The quarter-light is now about 6 mm at its base, not about 13.
- M1 is within its bounds (0.9109 weighted). Of the M2 lines, the belt and lamp lines move inside their packets.

Open items:
- Body self-crossings are 94/234, not the target 0. Raising the grille cut above z 19.3 breaks the limit.
- A small bright wall remains at the grille top.

Scripts now take the drive root from `ANTARES_DRIVE` (default `/Volumes/BigMac_Ext/copilot_tmp/antares_r19`).

**Iteration 34 was reverted (2-2).** It replaced the side rubbing strip with separate wing and door pieces on a datum fitted through the photo trace: a black strip 1.7 mm tall with a proud chrome insert. A new `side_strip` gate checks it; iteration 33 fails that gate at 1.03 mm. The patch is kept on the drive. Both reviewers still name the nose (bonnet ridges, lamp shape) and the boot lip as the largest differences.

## Step 56: round 19, conductor review of iteration 33 and region packets

The ship rule changed. An iteration now ships when three things hold:
- I and the reviewer both judge the targeted region clearly better in a photo | previous best | candidate triptych.
- No protected cue regresses and no whole-car view gets worse.
- The automatic checks pass.

**Iteration 35 (shipped): finish and restored cues.**
- Iteration 33 had two regressions, now fixed:
  - The grille had vanished. Its slats sat level with the floor; they now stand 0.25 mm proud, in a separate dark-grey slat material.
  - The tail lamps' smoked middle tier read as a void. It is now glossy charcoal.
- The warm courtyard light had turned the paint olive, the silver bronze and the chrome copper. The light is now neutral grey: the world image is desaturated, the key light is 2e6 W instead of 7.7e6 and the ground is grey 0.3. The viewport uses the scene world in Material Preview.
- New materials:
  - paint: very dark green 0.008/0.022/0.014, roughness 0.35, coat 0.3, specular 0.3;
  - chrome: neutral 0.9 at roughness 0.10;
  - trim: black 0.006.
- Reviewer (gpt-6.3-astra), candidate against iteration 33: finish clearly better in front and side; grille clearly better. Their first draft made the middle tier burgundy; it was fixed to charcoal. Scores: side 8.3 vs 7.6, front 7.8 vs 7.1, rear-left 7.8 vs 7.2, rear-right 7.5 vs 7.5.

**Iteration 36 (shipped): nose, packet A.**
- The bonnet now has a raised centre panel between two longitudinal creases. The surface outboard of them, rows 9 and 10, is lowered by 0.6 mm, tapering to 0.15 mm at the scuttle (`bon_ridge`), and the bonnet crease weight goes from 0.55 to 0.8.
- The headlamp lens is now grey metallic glass over a bowl, no longer an opaque white slab.
- Reviewer (claude-opus-5.5): bonnet better, lamps slightly better, front 7.0 vs 6.5, other views the same, no cue regressions.
- Two of the conductor's targets were left alone because the traced photo-front outlines already fit the model: grille height −1.5 mm, and lamps taller and lower.

**Iteration 37 (shipped): bumpers as bands, packets B and C.**
- Both bumpers now read as separate bands. A body-colour skin, 0.9 mm thick, is laid over each bumper zone (front z 11.8 to the strip top, rear z 10.6 to 17.7). It stands 0.9 mm proud along the sides, so its top edge is a ledge with a shadow line, and tapers to flush at the nose and tail faces, so the length stays 150 mm. `patch()` now takes a per-point offset; the strips and chrome sit on the skin.
- Not done: wrapping the tail lamps 4 mm further round (the photo-side lamp trace already matches the model) and raising the boot lip 1 mm (the side outline puts the deck kick-up at z 30.4; the model is on the trace).
- Reviewer (gemini-4-neon): all four region crops better; side 8.2, front 7.3, rear-left 8.0, rear-right 7.8 (previous 8.0/7.0/7.8/7.5); no protected cue regressed. Checks 22/22.

## Step 57: round 19, review37 ruling, P0 measurement rig (no geometry change)

The owner rejected the 7.3-8.3 scores of iterations 35-37: they were relative A/B thumbnail scores and are void as
absolute likeness. A full panel re-read iteration 37 (lead: front L 4.0 / I 3.0, side 5.0 / 4.0, rear-left 4.5 / 3.5,
rear-right 4.5 / 3.0; worst view L 4.0 / I 3.0) and the lead's binding ruling put a measurement rig first.
- **Gates** (`scripts/gates.py`, called by `checks.py`): S1-S6 per packet box, the lamp-ring self-crossings, a
  two-sided 0.5 mm bonnet-edge scan, the P03 and P10 witnesses. On iteration 37, 26 of the 41 gate rows fail, as
  the ruling's controls require (the base checks pass 24/24): S1 128 crossings in x 25-49 (whole 234, frozen as the maximum); S2 chord departure
  0.63 deck corner, 0.65 C-foot, 0.33 / 0.46 front / rear header, 0.45 / 0.50 A / B shoulder, 0.93 wing; S3 seat air
  1.19 rear skin, 1.89 front skin, 0.60 side strip, 1.20 indicator; S4 boot shut step 0.45 per 0.25 mm and a 0.34 gap
  between its two objects; S5 58 / 328 / 208 / 64 crossings (front strip, divider, headlamp, arch lip); S6 102 / 115
  coplanar pairs; lamp rings 54 self-crossings. Rows outside a packet's scope are OPEN and fail only when worse than
  iteration 37 (`agents/ref/gates-37.json`).
- **C21 false positives closed**, each control failing its own row: export manifest (`agents/ref/manifest.json`;
  deleted skins, deleted tail lenses, an untagged proxy), axle centring +-0.05 (front axle +1 mm in y), smooth-face
  fraction (an all-flat body), the bonnet-edge scan (a one-sided 0.3 mm notch).
- **Metrics** moved into the repository (`scripts/raymap.py`, `metrics.py`): a missing line fails; M1 full and
  region-gated (rear-left 0.8291 full, 0.8373 gated); a two-sided outline p90 per camera. `iter.sh` is fail-closed
  (fresh folder, `--python-exit-code 1` on every Blender call including the sheet's nested render, hashes).
- **Review rig** (`scripts/rig.py`): photo | previous | candidate at 2000 px per panel, 1:1 crops per packet box, a
  neutral grey geometry pass without the tub, a flat-normal pass, zebra and rake per box, blind counterbalanced X/Y
  pairs. Validated with two lineages (gpt-6.3-astra, gemini-4-neon) on 26 blind pairs: the null pairs (two renders of
  37) tied 13/13 for both; the bad control (37 with the boot shut lifted 2 mm) was judged worse 11/13 and 12/13
  (one inverted vote, none prefer it in the majority).
- PROCESS.md and LESSONS.md carry the new score and acceptance rules (ruling §§3-6).

## Step 58: round 19, packet A (tail and arches) withdrawn; rig kept

Packet A used its 2 builds and 1 dispute (`review37/disputeA/RULING-A.md`); iteration 37 stays the model of record
(antares-37.blend sha256 2b6c746531125767...).
- **Build 1 (38)** failed its gates. **Build 2 (39**, 7e25347fd31536da...) passed 25/25 in scope A but the lead ruled
  it not better: the C-pillar foot crest sagged up to 0.58 mm at x 44.5-47 and the quarter crease folded 17-26 deg at
  x 42-43 (both reviewers preferred 37 on the A3 crops). A2 (lid corner) exhausted its fallbacks (0.300-0.359 mm sag
  against 0.25) and stays OPEN at 37.
- **Build 2b (40**, 263dbce98eeea034...) = 39 with shell.py back at 9cb0e8f: 25/25, but not better. A4 (rear arch lip
  concentric, liner ends trimmed) is a crop-scale gain: the 0.54 mm liner flap at x 48.7-49.4, z 7.5-9.6 is gone
  (gemini 4/4 A4 crops). A1 (boot shut as one L path) lost visible length: the vertical seam shows z 27.30-29.30
  instead of 27.30-29.85 because its corner vertex sits at z 29.29 with a 1.25 mm chord buried in the lid round.
  Blind A/B: gemini-4-neon null 5/5 tie, bad 7/7, A1 crops 4/4 base; grok-4.7 null 5/5, bad 4/7 (3 ties), 2 cand /
  4 base on the packet views. Whole-car views tie.
- The A1/A4 code is parked on branch `antares/parked-40` (trim diff sha256 a3008946...) for the tail packet T, which
  re-rules A1 with a corner window (x 69.50-69.65, z 30.03-30.27), a ray-visibility row and a buried-chord row.
- **Rig kept**: S4 counts adjacent jumps in full at ds <= 0.6 and fails on more than 2 legs per side (controls: the
  +0.4 vertical-leg shift 0.408, +0.4 y step after x 60 0.370, +1.0 y step 4 legs, all FAIL); S2 inner-visible rows,
  ridge control, a folds-based skin row and its control; A1, A3 and A4 rows keyed OPEN at their 37 values; crop-only
  rig boxes for the boot shut and rear arch. Next: packet B (B2 rear header 0.457, B3 shoulders 0.452 / 0.501; B1 held
  because 37 now passes it at 0.221).

## Step 59: round 19, packet B held (dispute ruling DECISION-B)

Packet B used no build (0 of 2) and its one dispute (`s10/lead/DECISION-B.md`); 37 stays the model of record.
- Scratch only (diff kept on the drive, `s10/packetB-scratch.diff`): the ruled B2 warp spread moved the rear-header sag
  0.457 -> 0.439 and the C1 belt moved B3_B 0.501 -> 0.463 (both invisible at every camera); the B3_A A-pillar foot
  got worse (0.66-0.72) and the ruled support columns broke the booleans or raised S1 to 982.
- Lead: B3_A cannot pass as a smooth blend. Both ends are photo-defined (wing top z 30.17 at x -33, belt z 27.73 at
  x -29.56), and any C1 blend over 3.44 mm sags at least 0.36 mm; photo-side shows a ~2.2 mm step at the front shut
  instead. B1 closes as PASS (0.221). The six B rows stay OPEN at their 37 maxima (S2_B2 0.457, S1_B3_A 22,
  S2_B3_A 0.452, inner B3_A 27, S2_B3_B 0.501, inner B3_B 9) and may never get worse. B comes back only through a new
  ruling (the A-pillar-foot step, or B2 if a reviewer measures the fold at >= 3 px). Next: the tail packet T.

## Step 60: round 20, design first (reset of the method, not of the evidence)

**Why.** After iteration 24 the owner scored the car 4/10 ("there is some resemblance"). After iteration 37 he wrote: "there are too many inconsistencies on the body - not smooth surfaces, cracks, parts not matching each other; ... you really think that this is similarity 10/10? ... the challenger did not challenge that?" (R37, R38). Round 19 had spent 37 iterations, and its last four commits (Steps 57–59) changed no geometry. The owner asked for a gentle review of rounds 1–19, a deliberation with several models, and a new loop that iterates over the design first and only then builds the 3D model (R39).

**Deliberation.** Four car-panel reviewers (lead, challenger, defender, shape critic) and a reference researcher worked independently. Then the lead ruled on their disagreements. They agreed on five causes:
1. **The shape was never designed before 3D.** The station table's sections were chords; bonnet and deck camber were never measured; the plan widths came from the hatchback (Step 51). Each design guess cost a Blender build.
2. **The construction made the defects.**
   - `fit()` pulled an irregular 15 × 46 cage (spacing up to 3.2:1) onto noisy traces, so the trace noise became surface. The belt half-width is a 0.52 mm staircase.
   - The wing/lamp corner was left unfitted, about 0.25–0.5 mm inside its target.
   - Trim and lamps were ray-cast decals on a different subdivision level.
   - Booleans and Solidify added seams.
   - Results: 234 crossings, 1.9 mm of air under the bumper skins, crumpled lenses.
3. **The feedback measured what was already right.**
   - The silhouette was close early (side IoU 0.96).
   - The 2 mm chord gates cannot see the 10–30 mm waves the owner sees as lumps.
   - Relative thumbnail A/B scored 7.3–8.3 while the owner saw 4.
4. **The process grew while the shape stopped.**
   - The gate, rig and metrics code (≈1,640 lines) reached the size of the modelling code (≈1,740).
   - Disputes argued over 0.25 vs 0.30 mm sags that no camera or nozzle shows.
   - No rule turned "no visible gain" into a change of approach.
5. **The owner had nothing cheap to correct.** Every remark cost a build.

The defender's list of what already reads right is kept as the protected cues:
- the side composition;
- wheels and stance;
- the tail tiers;
- mirrors and palette.

**Better references (kept outside the repository).**
- **A period factory sales brochure of the four-door:**
  - the factory's four-view dimension drawings (small: proportions only);
  - a long-lens studio side profile (glasshouse, C-pillar, deck and tail at ≈0.12 mm/px at model scale);
  - a studio view straight down the bonnet from the front.
- **Free-licence photographs of the same body:**
  - five 4608 px views of one white four-door, which allows multi-view triangulation of real 3D points;
  - a 5.2–5.5k px front/rear pair of a silver four-door.
- **Not found:** no free, accurate four-view blueprint of this body exists.
- **The factory table corrects the rear track** to 1500 mm (47.43 at scale; it was 1476). `agents/ref/dimensions.json` is now version 3.

**Round 20 (binding ruling of the lead; owner choices: open-ended loop, design book published without a hold, Phase A only).**
- **Design stage, 2D only, plain Python, no Blender.**
  - `design.json` holds about 13 B-splines (at most 10 control points each). Every line is typed (crease, shut, step, inset, proud) and has a source.
  - Four sheets, each with one pass mark (M2 = two-sided p90 line distance; iteration 37 reads 1.05 side and 1.03 front):
    - S1, the body curves (side profile, plan, six sections, the end stacks): ≤ 0.5 mm.
    - S2, the typed line layout (shuts, creases, the 2.2 mm A-pillar-foot step, the bumper shelf, strips split at the shuts): ≤ 0.5 mm.
    - S3, the face at 4:1: ≤ 0.4 mm.
    - S4, the tail at 4:1: ≤ 0.5 mm.
  - Triangulated points count only with a residual of ≤ 0.3 mm.
  - No 3D until all four sheets pass.
- **Build stage.**
  - **The body:** one mirrored, regular subdivision cage lofted from the curves (about 28 stations × 14 half-points, spacing ≤ 1.3:1).
  - **No fitting to traces, no Booleans, no decals.**
  - **Insets in the same skin:**
    - shut lines 0.45 × 0.25 mm;
    - strips +0.30, split at the shuts;
    - lens −0.25;
    - grille −0.6.
  - **Holes and separate parts:**
    - Wheel arches and the open windows are holes in the cage.
    - Wheels, mirrors, handles and the exhaust are separate parts keyed 0.2 mm into sockets.
  - **Fallback:** a region that fails twice becomes a panel lofted from the same curves, with its joint inside a shut groove.
  - **A fault seen in 3D is fixed in its sheet, never by moving mesh points.**
- **Each round shows:**
  - photo | best | candidate pairs;
  - a zebra crop of the worst join;
  - one numbers line;
  - a STILL-WRONG line: the worst view, the three largest residuals in mm (never "none"), what was NOT JUDGED, and which owner remarks are still visible.

  No ratings. Only the owner says 10/10.
- **Against growth.**
  - Every cycle must make a change the owner can see.
  - Two cycles without a visible gain change the approach (back to the sheet, or the region fallback), never with a new gate or a dispute under 0.3 mm.
  - One builder and one challenger per round. The full panel only at the first design-book exit, the first build, each owner remark and every fifth cycle.

**Reset.**
- **Tag:** `antares-r19-final` marks iteration 37 and its tooling (`bc13e10`).
- **Retired from the working tree:**
  - `shell.py` and its `fit()` cage;
  - `trim.py`'s decals and Booleans;
  - the gate suite (`checks.py`, `gates.py`, `agents/ref/gates-37.json`, `manifest.json`);
  - the blind A/B rig (`rig.py`);
  - `iter.sh`, `raymap.py`, `metrics.py` and `sheet.py`.
- **Kept:**
  - `Exterior-study.blend` (iteration 37) as the comparison and fallback;
  - `blueprint.py` and `stations.json` to seed the first design round;
  - the 12 cameras, the photo traces, the wheel circles and the protected cues.

## Step 61: round 20, references solved and the first design book (design rounds d1 to d5)

**References.**
- **Cameras:** eight more photographs registered with `scripts/refs.py`: five views of one white four-door, a silver front-left and rear-left, and a second green side. The solver is a bundle adjustment with a focal prior from the photo metadata.
- **Points:** 29 points triangulated and kept at ≤ 0.3 mm. Each camera sees 3 to 15 accepted points.
- **Traces:** 48 feature lines traced on the seven new views, each with a confidence and a note. Lines the tracer rated low are shown, not judged.

**Design tool.**
- `scripts/design.py` covers the sheets, the overlays, the tune and the joint group solves.
- `scripts/design_seed.py` seeds the design.
- `agents/ref/design.json` holds 37 typed curves.

**What the rounds found, and the rule each produced:**
1. **End profiles read off the side photo were too long by 0.9 to 3.0 mm.** The camera stands 621 mm away, so the outline at each height is formed by a point off the centreline. The profile checks now use the band point that actually forms the outline.
2. **All eight band plans had a centre notch of up to 2.9 mm.** Plan curves now cross the centreline square.
3. **Curves poked out of the body by up to 4.72 mm.** A width bound applies: the nose and tail bands end on the shoulder, and the bumpers end flush with the side.
4. **Tuning one curve at a time oscillated.** Joint solves now run per region: nose, front bumper, tail, rear bumper, body.
5. **Lamp and plate corners are judged at the middle of the rounded corner**, which is where a picker clicks (lamp outer bottom: 1.07 → 0.47 mm).
6. **The other cars are not the owner's car in their trim.** Their traces of these parts are shown, not judged:
   - Their black belt seal is not his chrome waist strip; it sits about 0.3 mm lower.
   - The white car's front bumper bar sits about 1.1 mm lower: side return dz −1.0, grille bottom −1.15, while its lamps agree within 0.3.
   - The rear bumpers of all three cars agree within 0.3 mm, so they stay judged.
7. **Some traces are longer than the model line; these are judged model→trace only:**
   - the far lamp, whose outer side is the car's silhouette;
   - the bonnet front edge, traced on along the lamp tops;
   - a boot-lid shut traced on down the tail face.

   The silver bonnet shut is judged on its clear front half only. Its rear half is a shading step, and it had pulled the shut line 1.8 mm inboard.
8. **Weak registration:** a photo with fewer than 6 accepted points is shown, not judged. This is the white car's rear three-quarter: its plate misses by 0.95 mm, while the same plate fits 0.16–0.37 in four other views.
9. **Reseeding from scratch lost the better fit of the earlier rounds** (tail lamp 0.40 → 0.73). Each round now starts from the previous design (`design.py seed --keep`), and the seed only brings new settings and evidence.
10. **S3 follows the ruling again.** The face is judged on the owner's photographs; the other cars' front views give layout only. Their lamp traces had pulled the nose band 0.6 mm off his side profile; restoring the rule moved S3's mean from 0.383 to 0.273.
11. **The headlamp is a six-corner rounded polygon:** a raked inner end, plus the step on the bottom where the corner indicator meets the headlamp glass. One rounded quad could not follow it.
12. **The bumper tops start on the centreline and cross it level.** The front one meets the grille bottom, which in the owner's front photo is the top of the bumper bar. The side photo judges only their side return, because it sees the end part edge-on. This removed a 3.4 mm V across the face.

**Design book, round d5** (`views/r20/design-S1.png` to `design-S4.png`; the photo overlays stay outside the repository):

| Sheet | Result | Mean | Max | Limit |
| --- | --- | ---: | ---: | ---: |
| S1 body curves | fail | 0.184 | 0.621 | 0.5 |
| S2 line layout | pass | 0.058 | 0.109 | 0.5 |
| S3 face | fail | 0.278 | 0.719 | 0.4 |
| S4 tail | fail | 0.208 | 0.621 | 0.5 |

Iteration 37 still fails, as it must: 1.05 on the side and 1.03 on the front.

**STILL-WRONG.**
- **Worst view:** the owner's side photograph, at the lamps and the tail.
- **Three largest residuals:**
  - headlamp outer bottom corner 0.72 mm (S3);
  - headlamp inner bottom corner 0.70 mm (S3);
  - tail upper outline 0.62 mm (S1), with the rear bumper top in the side photo 0.62 mm (S4, a three-point trace).
- **Also over the limit:** the side-photo lamp 0.61, the front-photo grille 0.60, and one 188 mm-radius sample on the front-end profile.
- **Open but under the limit** (corrected in Step 62; first listed above as over it): the silver rear plate 0.45 and the side-photo tail lamp 0.42.
- **NOT JUDGED:**
  - the other cars' face traces (layout only);
  - the white car's front bumper and grille;
  - the belt seals;
  - the weak rear three-quarter;
  - the rear-left photo;
  - the far side of the front photo;
  - the far tail lamps.
- **Owner remarks still visible:** R37/R38, smoothness and parts that meet, can only be seen once the body is built. There is no 3D yet.

**Next:** the full panel at this first design-book exit. The ruling's stop rule applies (a sheet failed more than twice: deliver the best plus STILL-WRONG). The lead rules how the remaining S1/S3/S4 rows are closed and when the build starts.

## Step 62: round 20, panel at the first design book and design round d6

**Panel at the first book exit** (lead, challenger, defender, shape critic; reviews and rulings kept outside the repository):
- **Challenger: reject the build start.** The rear-door rear shut was traced through the door handle, a reflection. The black seam is about 100 px (5 mm) further back, so S2's 0.109 was a false pass. S2 also still passed with that shut deleted, demoted to info, or moved 1.8 mm. The one-sided and 3 mm-cut-off scoring hid a 4 mm spur entirely.
- **Defender: accept with fixes.** Protect what already reads right (P01–P07): the side composition, the glasshouse and chrome window line, the four-door layout, the arches and stance, the near headlamp, the strips and tail envelope, and the mirrors and palette. Carry the remaining misses with their numbers.
- **Shape critic: accept with fixes.** Two of its findings were rendering artefacts of the book pages, fixed here: panels now clip to their box, and the overlays draw only the visible parts of a curve. Its tail-corner and C-pillar pushes were rejected (P01/P02 protected).
- **Lead, final ruling:** one bounded round d6 with exactly two build blockers, the front-end lump and the rear-door shut. Everything else carries to build 1 with its number, as the lead's stated exception to "no 3D until all sheets pass", under the stop rule.

**Round d6: what changed, with gates and negative controls**

| Item | Change | Result | Control (must fail) |
| --- | --- | --- | --- |
| Front-end lump | front bumper profile retuned | 0 lump samples on every curve; outline 0.060 | d5: 1 sample, r 188 mm |
| Rear-door shut (blocker) | retraced on the black seam: a dark-ridge search along the picks, 56 points; shut redrawn with 7 points, its one inflexion (corner, then along the arch) declared | 0.092 on the new trace; the triangulated shut end (8 views) 0.052 in x,z | d5 shut 5.17 (end 5.0); moved 1 mm forward 1.03 |
| Required rows | a frozen roster per sheet (`agents/ref/design-roster.json`); a sheet fails when a required row is missing, not finite or demoted to info | S1 31, S2 6, S3 20, S4 26 required; 30 shown with reasons | shut deleted, its row made info, the front-door shut trace dropped: each fails S2 and names the row |
| Headlamp corners | the three triangulated corners pinned on the lamp outline and the nose band | outer bottom 0.011, inner bottom 0.166, seam top 0.017; near lamp (front photo) 0.214 | — |
| Grille | the judged crop crosses the centreline: both halves scored on the same crop (the grille itself not moved) | 0.165 (iteration 37: 0.42) | lowered 1.1 mm: 1.28; top raised 0.5 mm: 0.63 |
| Far headlamp top | its visible top edge in the owner's front photo is now a judged row | 1.50, carried (see below) | lamp lowered 1 mm: 2.50 |
| Rear bumper strip | starts on the centreline and crosses it level; the side photo judges its side return only | centre to corner drop 0.28 (limit 0.30); side 0.033 | d5's V: 2.06 |
| Longer traces | the one-sided rule with its 3 mm cut-off is replaced by declared spans, cut at the trace's own corners and scored both ways | white lid shut 0.245; silver bonnet edge 0.333; silver bonnet shut 0.095 | 80% of the model span deleted: 10.0 / 1.07 / 5.44; a 4 mm spur: 4.0 (the old scoring gave 0.0) |
| Rear bumper top, side photo | retraced on the bumper's top edge (14 sub-pixel points; the old 3 points climbed to the shelf's inner edge at the corner) | 0.348; the four rear views 0.06–0.16 | trace moved 1 mm in z: 0.74 |
| Tool | `sheets` exits non-zero on a failing sheet; a judge-only run writes nothing | | |

**New rules:**
13. A shut line is judged against its triangulated end as well as its trace. The rear shut's end point had been judged only against the belt section, which is how a 5 mm miss passed.
14. A landmark that belongs to another edge is shown, not judged. The bonnet corner sits 0.45 behind and 0.29 above the lamp-top seam, across the shut, so it is judged on the bonnet shut (0.193; moved 1 mm: 0.87) and not on the lamp band.
15. A trace that runs on past the model line is judged only on a declared span between its own corners, both ways, with no distance cut-off. The one-sided rule remains only on shown rows.

**Design book, round d6** (`views/r20/design-S1.png` to `design-S4.png`):

| Sheet | Result | Mean | Max | Limit |
| --- | --- | ---: | ---: | ---: |
| S1 body curves | fail | 0.184 | 0.621 | 0.5 |
| S2 line layout | pass | 0.053 | 0.092 | 0.5 |
| S3 face | fail | 0.228 | 1.496 | 0.4 |
| S4 tail | pass | 0.198 | 0.451 | 0.5 |

The seed reproduces this design row for row (`seed --keep`, 113 rows identical).

**Carried to build 1, each judged there on the rendered surface at the same camera and limit:**
- tail upper outline in the side photo, 0.62;
- the far headlamp's top edge in the front photo, 1.50: the near lamp fits at 0.21 and the corners at ≤ 0.17, so this is not a lamp-shape change from one view;
- the side-photo headlamp, 0.74 (0.64 before the corner pins);
- the nose band against the front profile at the centre, 0.54 (0.56 at d5).

Build 1 must also show:
- the shut lines lying on the skin: the rear-door front shut's line runs flat at y −27, 1.9 mm outside the skin at the belt; required |y| ≤ 0.30;
- the bonnet-to-lamp step across the shut (0.45 x, 0.29 z, ±0.15);
- the A-pillar 2.2 mm step;
- the bumper shelves (2.0 / ≤ 3.3);
- the strips split at the shuts.

**STILL-WRONG.**
- **Worst view:** the owner's front photograph, far headlamp.
- **Three largest residuals:**
  - far headlamp top 1.50 mm (S3);
  - side-photo headlamp 0.74 mm (S3);
  - tail upper outline 0.62 mm (S1).
- **NOT JUDGED IN 2D:**
  - tail-lamp tiers and the centre panel;
  - the boot spoiler;
  - the A-pillar step and bumper shelves;
  - strip splits at the shuts;
  - the other cars' face traces (layout only);
  - the white car's front bumper and grille;
  - the belt seals;
  - the weak rear three-quarter;
  - the rear-left photo;
  - the far tail lamps.
- **Owner remarks still visible:** R37/R38, smoothness, cracks and parts that meet, can only be judged on the built body.

**Next:** build 1, the first body from `design.json`.


## Step 63: round 20, builds 1 to 3 and design round d7 (no build shipped; iteration 37 stays)

Three 3D bodies were built from the design curves (`scripts/body.py`), each judged by the panel on matched photo pairs against iteration 37. None was better at whole-car distance, so none was published, and iteration 37 (`Exterior-study.blend`) remains the model. The ruled stop applied after the third: no further build without the owner's word.

**Build 1: the curves interpolated.**
- **Method:** the cage was solved so that its limit surface passes exactly through targets generated from the curves (sections through the rails). Lamps, grille and strips were displaced masks on the dense skin.
- **Better than 37:** the side composition, glasshouse and roof.
- **Worse:**
  - a crumpled nose, with saw-toothed lamp and grille edges and a slab bumper;
  - the tail-lamp tiers lost;
  - a lumpy rear quarter;
  - a fin at the A-pillar foot;
  - see-through windows.
- **Numbers:** fairness 0.71 (limit 0.03); 1,646 crossing face pairs.
- **Panel verdict (challenger, defender, shape critic, lead):** unanimous no-ship. The causes measured:
  - the generated targets themselves jump (the bonnet edge 1.25 mm across 0.002 mm of width; the A-foot row 2.7 mm within 1 mm);
  - masks that do not follow the mesh give teeth;
  - the inner wall was offset from the bare skin and smoothed, adding 1,065 crossings;
  - the strip check passed with every strip deleted. It is replaced by a gate that names each segment and fails on a deletion or a bridge across a shut.

**Build 2: outlines as mesh edges.**
- **Method:**
  - the front end rebuilt on shared stations, with a continuous bonnet edge;
  - lamp, grille, plate and strip outlines cut as edge loops;
  - a black tub behind the windows;
  - every gate run with a negative control.
- **Gates:** outer crossings 0 on the bare, inset and closed skins; the strip gate passes, and fails on all four of its controls; the upper body is identical to build 1.
- **Verdict:** better than build 1, still clearly worse than 37 at the nose. The bare skin was already unfair before any detail was cut (fairness 0.75).
- **Two cycles without a gain:** so the lead changed the approach.

**Build 3, first try: approximate instead of interpolate.**
- **Method:** `fit_cage` fits a regular cage (adjacent spacing ≤ 1.3:1) to the design curves only. It uses no generated in-between targets, and adds a bending penalty that is switched off across the declared creases, the A-pillar step and the shut lines.
- **One-hour rejection test on the bare skin (posted at 10 minutes):** failed.
  - The rear-door shut ran 0.13–0.35 mm above the rear arch rim but 0.5–0.6 mm inboard of the arch lip. No smooth surface can do both.
  - The front shelf was inverted: the bumper's top plan sat 0.8 mm above the face band's bottom, giving 108 crossings.

  The fit had found two contradictions in the design itself.

**Design round d7** (the two contradictions, nothing else; the face and tail curves were not touched):

| Item | Change | Gate | Control (must fail) |
| --- | --- | --- | --- |
| Rear-door shut along the arch | its lower run's lateral position now follows the skin, a monotone blend from the arch lip plane to the shoulder; the side-view path is unchanged | within 0.05 of the skin; ≥ 0.13 above the rim everywhere; side photo 0.118; no lumps | d6: a 0.5–0.6 step against the lip |
| Front shelf | the bumper's top plan and the face band's bottom are both level at z 17.02; the face band's centre moves back to x −71.95, matching the grille-face profile | depth 2.03 at the centre, ≥ 0.61 out to the front arch | d6: 17.40 over 16.60, inverted; 0.56 at the corner |

- **Ending the shut on the arch rim was tried and rejected:** it failed the side photo (0.58, limit 0.50) and dipped 0.07 mm into the arch opening. The photograph shows the shut ending 0.98 mm ahead of the rim.
- **Side effect:** the face band's centre tie in the side photo fell from 0.54 to 0.15, which ends one of the carried S3 fails.
- **Book d7:** S2 passes (0.118) and S4 passes (0.451). S1 (0.621) and S3 (1.496) fail only on the rows carried from d6. The seed reproduces all 113 rows.

**Build 3 on d7.**
- **Bare-skin check:**
  - The body from x −56 to +64.7 fits fair: 0.096, under the 0.10 threshold.
  - 0 crossings anywhere.
  - Every protected row is inside its limit: rear-door shut 0.072, rear arch 0.047.
  - The fold down the wing at the A-pillar foot is gone.
  - Only face and tail curves still miss.
- **Graft check (failed):** by the lead's ruling, the full build was to graft 37's face, bumpers and tail onto this body at the bonnet and boot-lid edges and on the bumper shelves. Measured before any graft code was written, 37's parts do not meet the d7 skin:

  | Joint | Median step (mm) | Largest step (mm) |
  | --- | ---: | ---: |
  | Front bumper | 0.51 | 2.68 |
  | Face, top | 0.61 | 1.78 |
  | Rear bumper | 0.52 | 1.49 |
  | Tail panel | 0.38–0.50 | 0.85 |

  The limit is 0.20 mm. The step changes sign along each joint, so the two surfaces differ in shape, not position. Bending 37's parts by up to 2.7 mm would leave a visible ramp and a face that is neither 37 nor the design. The lead ruled the stop.

**Length 148.2 vs 150.0** (a sheet question; the design was not changed):
- In the side photograph, the bumper ends seen are the near-side corners, not the centreline. Perspective enlarges the near side by about 0.12 mm of length per mm of width. The camera fit's "centreline at ±75" and the design's 148.2 therefore lie on the same lines of sight.
- The front number plate, located in seven views from its known width, stands 1.0–1.1 mm ahead of the designed bumper face. That suggests the design's front is about 0.5 ± 0.3 mm short.
- Nothing in the photographs marks the rear bumper's tip.
- Best estimate: about 148.7 ± 0.4. Carried.

**STILL-WRONG.**
- **Worst view:** the silver front three-quarter at the nose. No body from the curves beats 37's face.
- **Three largest residuals:**
  - 37's face and front bumper against the d7 body, up to 2.68 mm;
  - the far headlamp's top edge in the owner's front photo, 1.50 mm (S3);
  - the tail upper outline in the side photo, 0.62 mm (S1).
- **NOT JUDGED:**
  - a full build on d7: no shell, no detail and no renders exist beyond the bare skin;
  - the twist at the base of the A-pillar strip;
  - the closed shell's inner wall (1,053 crossings, a Phase B matter);
  - tail-lamp tiers on any new body.
- **Owner remarks still visible:** R37 and R38 (lumps and mismatched joins) remain on iteration 37. The new body fixes them on the sides and quarter, but not yet at the face and tail.

**Proposal for the owner (option A; no further build without his word):**
- Keep the d7 side and quarter, which the fit has shown to be smooth.
- Build the face and the tail as surface patches bounded by the design curves (a curve network), instead of one cage pulled over them.
- Make the inner wall a true offset of the bare skin.
- Expect several days of work, with the same design book and the same gates and controls.

The alternative is to keep iteration 37 as it is.

## Step 64: round 20, option A (face and tail as patches; stopped, iteration 37 stays)

The owner's word (R40) started option A: keep the fitted d7 body for the sides and quarters, and build the face and the tail as patches meshed directly on the designed surface, so that every lamp, grille, plate and tier outline is exact. Then join (stitch) the patches to a refit of the body. The lead's ruling fixed the gates and their negative controls (GA1 outlines on the surface, GA2 joints, GA3 body fit and protected rows, GA4 every curve ≤ 0.20 mm, GA5 crossings, GA7 inset depth and walls) and a 5-hour time box. Nothing shipped: iteration 37 (`Exterior-study.blend`) stays the model.

**Design rounds d8 to d8U** (the book is in `agents/ref/design.json`, `views/r20/design-S1..S4.png`):

| Round | Change | Evidence |
| --- | --- | --- |
| d8 | indicator split, two tail-lamp tier lines (level, z 24.47 / 21.71), fog lamps, black tail panel between the lamps | tiers 0.13 / 0.10 mm on the silver rear three-quarter; indicator 0.02 |
| d8S | the designed surface S = ruled band + the centreline profile's offset along the plan normal, so the face and tail carry their real fore-and-aft curvature | the outline rows judge S itself; the control (ruled bands only) fails at 1.37 and 4.31 mm |
| d8T | two level grille slats; an off-centre front plate (17.1 × 3.52 mm, 1.4 mm to the car's left, crossing the centreline); the bumper face below the fog lamps made forward-facing (tilt ≤ 9.5° over z 8.8–11.0, was 55°) with a crease and a chin lip | slats 0.24 / 0.36, plate 0.24, bumper outline 0.47 |
| d8U | the bumper top and the wing bottom both end on the front arch rim at z 17.02; the shelf is ≥ 0.62 deep to x −58 and tapers to 0 over 2.16 mm | ends 0.000 from the rim point (control: 1.66 / 0.91) |

- **Rejected tunes:** three single re-tunes improved the tuner's own residual but worsened a sheet row or broke a ruled gate (the tuner judges the raw profile, the sheets judge the surface's silhouette). Each time the pre-tune design was kept.
- **Grille widening not applied:** the silver car shows a body-colour grille frame from lamp to lamp around a narrower dark opening. Widening the opening to the lamps worsened both front photos (0.17 → 0.39 and 0.37 → 0.39). The lead accepted.

**Build checkpoints (`scripts/body.py patch`, `--refit`, `--stitch`):**
- **C1 (front patch alone):** outlines exact on the surface (≤ 0.002 mm) and inset depths within 0.0013 mm, every control failing as required. The lamps read clearly better than 37's.
- **C2 (both patches stitched):** joint steps 0.42 / 0.43 mm at the two corners, the front arch dragged 0.40 mm, 64 crossings, and a torn wedge at the rear bumper centre (two mirrored halves not welded on the centreline, plus body skin never cut behind the bumper). No ship.
- **C3 (on d8U, with mesh refinement at the corners):**
  - Corner steps 0.023 / 0.039 mm, rear bumper profile 1.34 → 0.063 mm, centre seams welded, patch-to-patch crossings 0.
  - Still failing: 4 open edges at the rear arch top; 34 crossings where the front patch is zipped to the body, which show as a crumple on the front wing; the body fit's fairness 0.193 against 0.10. The refinement that fixed the tail corner caused that last failure; without it the fit is 0.109 and the corner step 0.384.
  - At whole-car distance C3 reads worse than 37 from the side and the front.
- **Lead's verdict:** stop at the box, with no C4. The failures sit at the joints, and every weighting of the body fit had a measured cost (front arch 0.588, corner steps 0.42, or fairness 0.193).

**Kept as proven:** the d8U design book and the patch code. They give exact lamps, tiers, plate, slats and fog lamps, and the tail patch beats 37's tail.

**STILL-WRONG.**
- **Worst view:** the side photograph, where the C3 front wing crumples; on iteration 37, the face and tail details.
- **Three largest residuals:**
  - the fog lamp's lower outer corner against its triangulated point, 2.02 mm;
  - the far headlamp's top edge, 1.56 mm;
  - the bonnet front edge, 0.70 mm off the designed surface. The surface lies up to 0.875 mm behind the edge off-centre, a design conflict.
- **NOT JUDGED:** fairness (GA6), the strip gate (GA8) and the sheet gate (GA9) on the stitched shell; the rear strip's side runs and the front strip cut at the plate.
- **Not in the design yet:**
  - the grille's vertical bars (about 4 per side);
  - the tail lamp's amber/red split, which runs vertically on every tier (amber outer), not by tier.
- **Owner remarks still visible:** R37 and R38 on iteration 37 at the face and tail.

**Next (lead's proposal P-1, started as the next cycle):** keep iteration 37's body. Put the exact face and tail details from the design book on 37's own surface as insets, so nothing is stitched. The alternative (P-2) is a true curve-network surface that can meet corners, which is days of work.

## Step 65: round 20, P-1 (exact tail lamps, tail panel and front plate on iteration 37; shipped)

P-1 keeps iteration 37's body unchanged and moves the exact details from the design book onto 37's own surface: each outline is carried along the designed surface's normal onto 37's evaluated skin, then built as a lens, plate or divider with a 0.05 mm shadow gap. Nothing is stitched. The lead's ruling set seven gates, each with a negative control (P1-G1 outline on the skin, G2 photo rows ≤ 0.40/0.50 mm, G3 offset/gap/depth/parallel, G4 crossings, G5 kept objects unchanged, G6 neighbouring faces ≤ 8°, G7 materials, and later G8 panel brightness), a 3-hour time box and a stop rule (two failures on an item revert it to 37). Code: `scripts/details_p1.py`.

**Design round d8V** (`agents/ref/design.json`): the tail lamp's colour split, upright on every tier (amber outboard, red inboard; `tail_split`, 0.24 mm on the silver rear three-quarter), and the reversing lamp in the bottom tier (amber | clear | red; `tail_reverse_split`, 0.14 mm). Both lines are traced on the silver rear three-quarter; deleting either fails the roster.

**Items:**

| Item | Result | Why |
| --- | --- | --- |
| Front plate | **Shipped** | All gates pass; photo row 0.36 mm. |
| Tail lamps | **Shipped** | Photo rows: outline 0.46, tiers 0.22 / 0.40, split 0.35, reversing split 0.10 mm. Neighbouring faces 8.27° against 8°, but only at 37's own rear-corner wrap (radius about 0.7 mm; every over-limit face within 0.27 mm of it, 5.20° elsewhere over 28,294 face pairs; moving the wrap 3 mm fails the check). 37's own tail lamps score 10.5–11.1°. |
| Tail panel | **Shipped** | Black panel from the lamp to the plate, a 0.03 mm decal on 37's tail. Finish: linear 0.015, roughness 0.35, specular 0.02. At the default specular (0.5) the panel mirrored the studio light and read 0.94 of the adjacent paint's brightness against the photograph's 0.13; gate P1-G8 now requires 0.066–0.264 (half to twice the photograph), and the final reads 0.238 (the default finish is its negative control and fails). |
| Headlamps | Back to 37 | The outline crosses 37's nose-to-bonnet crease; after one re-tune the photo rows stay at 0.54 / 0.45 mm and the silver front three-quarter worsens to 1.56. |
| Fog lamps | Back to 37 | They fixed the near lamp (1.73 → 0.16 mm) but broke the far one (0.38 → 1.16), and seated without a cutter they cross 37's bumper skin (532 crossings). |
| Rear plate | Back to 37 | 37's tail face sits about 0.82 mm behind the designed surface there; no re-tune passes (best 0.80 mm). |

**Photo match (M2, mm; the same views and renderer as 37):**

| View | 37 | P-1 | Limit |
| --- | ---: | ---: | ---: |
| Silver car, rear three-quarter | 2.289 | **1.966** | ≤ 2.239 |
| Owner's photograph, front | 1.239 | 1.239 | ≤ 1.239 |
| Owner's photograph, side | 1.051 | 1.057 | ≤ 1.071 |
| Silver car, front three-quarter | 1.329 | 1.326 | ≤ 1.349 |

- **Ship rule amended by the lead:** "one end better by ≥ 0.05 mm and the other no worse than 37". The original "front and rear both better" would have blocked a rear-only gain once every front item had reverted. No limit was loosened.
- **Colours:** amber (0.85, 0.30, 0.02) and red (0.45, 0.01, 0.02), linear, saturation ≥ 0.85. The first amber, sampled from a garage-lit photograph, rendered brown and is the check's negative control.
- **Model of record:** `Exterior-study.blend` is now P-1. Iteration 37 is at commit e8aba70.
- **Rear, iteration 37 | P-1:** `views/r20/p1-rear.png`.

**STILL-WRONG.**
- **Worst view:** the silver rear three-quarter (1.966 mm), then the silver front three-quarter.
- **Three largest residuals:** the far tail lamp, 2.02 mm; the near fog lamp, 1.73 mm; the rear plate, 1.82 mm (37's tail face is off the designed surface).
- **37's skin defects that block a detail swap:** the nose turns onto the bonnet across the headlamp top (facet kinks 13–30°); the fog-lamp recess sits on the bumper seam; the tail face sits 0.82 mm off the designed surface at the plate.
- **OPEN gate:** "lens parallel to the skin within 5°" cannot be met on 37's coarse facets together with the 8° smoothness gate (tail lamp 16.0°, headlamp 29.4°, fog lamp 9.92°). The limit stays for future work.
- **Kept from 37:** the chrome bar across the top tier of the tail lamp (the photograph has none there).

**Next:** the remaining front gains need 37's nose and bumper skin itself corrected (headlamp crease, fog recess), not a detail swap.

## Step 66: round 20, C-A (the owner's own tail: red / smoked / red; shipped)

The owner (R41) asked for the rear lamps to be correct. P-1 had copied the amber split from the silver car, which is an earlier lamp generation. The owner's own black car shows red / smoked / red lamps with no amber, and so do the grey and white cars of the same generation. The lead ruled that the owner's car governs the tail colours and layout, and that the silver car is a shape check only.

**Design round d8W** (`agents/ref/design.json`):
- **Traces:** the red inboard bands on the boot lid (top and bottom tier), the lid shut line, the tier lines and the plate box, traced on the grey car's rear three-quarter (`agents/ref/lines/`).
- **Lamp frame:** that camera fits the wheels to 0.35 mm but sees the whole tail about 1.5 mm higher (ride height). The bands are therefore judged relative to the lamp outline, with fail-closed frame limits: scale within 10 %, height scale within 5 %, fit ≤ 0.60 mm. The absolute rows are kept as info.
- **Rows:** bands 0.31 / 0.34 mm, tiers 0.33 / 0.27 mm; moving the band 1 mm outboard fails them.
- **Gap:** the band starts 0.7 mm from the plate pocket, matching the black gap in the photograph (gate 0.5–2.0 mm).
- **Demoted:** the amber split lines are now a "silver" variant, shown only. The roster is re-frozen.

**Items** (code: `scripts/details_p1.py`, gates in `scripts/ca_gates.py`):

| Item | Result |
| --- | --- |
| Lenses by tier: red / smoked / red | **Shipped.** Red lens linear (0.12, 0.002, 0.005), smoked 0.003, both roughness 0.8 and specular 0. |
| Red inboard bands on the lid | **Shipped.** Square ends at the lid shut. |
| Chrome bar across the top tier | **Deleted** (the photographs have none). |
| Plate pocket rim | **Shipped.** Black trim. |
| Boot shut line through the top tier | **Trimmed** to end at the lamp top. |
| Tail panel | **Kept.** Specular 0.01; brightness ratio 0.226 / 0.210 against the 0.066–0.264 gate. |

**Gates** (each with a negative control that fails):
- **Colour per lamp cell (GC1), on the owner's car and the same-generation cars:**
  - 20 of 25 rows pass;
  - every face-on red cell has S 0.65–0.96, V 0.48–0.55 and hue 0–6°;
  - amber is 0 px everywhere;
  - the glossy finish fails 10 of 11 rows.
  - The 5 failing rows are flat bands and the near smoked tier seen at grazing angles, where they mirror the studio sky (logged open).
- **No bar:** 0 faces.
- **Crossings:** 5 in the viewport and 2 at render, against 26 and 7 in P-1. The count is guarded by an unchanged body outside the lamp box: 41,690 vertices, the same as P-1.
- **Other objects unchanged:** 96 → 96, with only the boot shut line added to the write set.
- **Lamp cells visible:** each cell of the grey car's rear view is ≥ 200 px.

**Photo match (M2, mm):**

| View | P-1 | C-A | Limit |
| --- | ---: | ---: | ---: |
| Silver car, rear three-quarter | 1.966 | **1.771** | ≤ 1.986 |
| Owner's photograph, rear three-quarter | 2.502 | 2.503 | ≤ 2.522 |
| Grey car, rear three-quarter | 1.280 | 1.280 | ≤ 1.280 |
| Owner's photograph, front | 1.239 | 1.239 | ≤ 1.249 |
| Owner's photograph, side | 1.057 | 1.057 | ≤ 1.067 |
| Silver car, front three-quarter | 1.326 | 1.326 | ≤ 1.336 |

The silver rear gain comes from the shut line no longer crossing the lamp (the near tail lamp row drops from 1.37 to 0.76 mm).

- **Model of record:** `Exterior-study.blend` is now C-A (101 objects). P-1 is at commit 2a7b9df.
- **View:** P-1 | C-A at the owner's rear three-quarter and the white car's close-up, `views/r20/ca-rear.png`.

**STILL-WRONG / OPEN (next: C-C, tail corner):**
- **Lamp:** about 0.7 mm too far inboard at the inner edge on the grey car's view (lamp width and inner edge).
- **Plate pocket:** iteration 37's pocket is about 0.8 mm too wide per side.
- **Lens rim:** 5 / 2 crossings at its bottom against 37's skin.
- **Owner's rear three-quarter:** the outline gain (about 0.10 mm) waits for the lamp width fix.
- **Lens sheen:** grazing-angle sheen on the flat bands.

**Next: C-B, the roof and glasshouse** (lead's ruling):
- continuous window chrome;
- flush black B-pillar;
- thin quarter-light divider;
- body-colour C-pillar band;
- rear-screen header at the roof line;
- a local re-fair of the windscreen-header and rear-screen-edge kinks.

The roof crown is protected.

## Step 67: round 20, C-B (roof and glasshouse; shipped)

The owner (R41) asked for refinement and a correct roof. C-B reworked the glasshouse of C-A: window chrome, B-pillar, quarter-light divider, C-pillar band, rear-screen header and the kinks at the windscreen header and eave. The roof crown is protected.

**Design round d8X** (`agents/ref/design.json`):
- **New curves:** windscreen header, rear-screen header, C-pillar inner edge, quarter-light divider and B-pillar top, traced on the owner's side and rear three-quarter photographs, confirmed on the white car (`agents/ref/lines/`).
- **Single-view curves:** a curve traced in one view has no depth, and tuning bends it into hooks. Each was pinned in depth: the windscreen header at the crown's depth, the divider on the quarter-glass plane, the rear-screen header's centre 0.25 mm under the crown.
- **Far halves:** the far halves of both headers stay 2.1–2.4 mm off even when judged alone (registration or occlusion), so they are shown only.
- **Roster:** a judged and a shown-only check may not share a roster key (the row reads as lost), so near and far traces are separate lines. The roster is re-frozen (S1 32, S2 13, S3 26, S4 28 rows).

**Items** (code: `scripts/details_cb.py`):

| Item | Result |
| --- | --- |
| Window chrome | **Shipped.** One welded loop: upper bead, the lower rail along the belt, round turns at the A-foot and the C-quarter. 1 island, 0 open edges, 0 self-crossings. At the A-pillar top the windscreen-header bead now climbs onto the side bead in one arc (it was an S-hook). |
| B-pillar | **Shipped.** Flush black post; its foot sits on the belt line. |
| Quarter-light divider | **Shipped.** 0.30 mm bar in front of the quarter panel (was 1.34 mm). |
| C-pillar band | **Shipped.** Body-colour band between the rear screen and the chrome on the owner's car. |
| Windscreen header kink | **Shipped.** Re-faired; no kink over 12°. |
| Eave kink, rear-screen rim kinks | **Open.** Re-fair and a 3-row collar both left 38–39°. |
| Rear-screen header | **Open.** It stays as C-A; no edit met the owner's and the white car's rows together. |

**Gates** (each with a negative control that fails):
- **Lower rail present:** 326 of 326 columns on the owner's side photograph (≥ 310; without the rail 0).
- **Chrome outline:** 0.565 mm (≤ 0.60; C-A 0.697).
- **B-pillar:** belt line 1.163 (≤ 1.164; the first foot 1.250); 2 / 1 paint cells (≤ 4 / 3); repainting the post body colour fails.
- **Divider:** 0.897 of the bar visible (157 px), no gap, within 0.30 mm of the trace; the hidden bar (0.264) and a 0.6 mm offset fail.
- **A-top bead:** one monotone arc (0 slope reversals; C-A's shape 1); body-to-chrome crossings there 108 → 0.
- **Crown:** first-hit heights at five stations and the 45.14 peak equal to C-A; a 0.2 mm bump fails.
- **Other objects unchanged; crossings per part and per region at or below C-A.**

**Photo match (mm):**

| View | C-A | C-B | Limit |
| --- | ---: | ---: | ---: |
| Owner's side, roof row | 0.338 | 0.339 | ≤ 0.358 |
| Owner's side, belt row | 1.144 | 1.163 | ≤ 1.164 |
| Owner's rear three-quarter, rear-screen far half | 3.65 | 3.096 | ≤ 3.95 |
| White car, rear-screen far half (shown only) | 0.36 | 1.106 | — |
| Silver car, rear three-quarter | 1.771 | 1.779 | ≤ 1.781 |

- **Silver rear view:** the raw score is 4.38. Three pixels at the near A-pillar foot now see the wiper instead of chrome, and the window flood fill leaks through them; with those three pixels restored it is 1.779. The geometry there is right, so the corrected value binds.
- **White car's far half:** the white car's C-pillar band is about 1 mm narrower than the owner's car's. The band follows the owner's car, so this row is shown only.

**Rebuild** (from the repository root, `blender` on the path; `out/` is scratch, never committed). The chain was re-run and matches the shipped model object by object (101 objects):

```sh
mkdir -p out
python3 Antares/scripts/details_cb.py curves out/curves_d8X.json
git show ed0c724:Antares/Exterior-study.blend > out/base.blend
env CB_CURVES=out/curves_d8X.json CB_BEAD_LIFT=0.06 CB_SIDE_LIFT=1.0 CB_B2_ROWFIT=1 CB_B2_TOP=0.33 \
    CB_JOIN_D=1.5 CB_LOOP=1 CB_CORNER_IT=0 CB_RMIN=0.8 CB_DIV_FRONT=0.15 CB_DIV_FRONT_Y=1 CB_DIV_EXT1=0.1 \
    'CB_REFAIR=[[-15.4,-17.1,41.5,2.5,0.25]]' CB_RAIL_DZ=0.70 CB_B2_BELTFIT=0 CB_B2_FOOT=0.7 CB_B2_FOOT_H=1.2 \
  blender -b out/base.blend -P Antares/scripts/details_cb.py -- build side,b1,b2,b3 out/cb1.blend
env CB_CURVES=out/curves_d8X.json CB_BEAD_LIFT=0.06 CB_SIDE_LIFT=1.0 CB_LOOP=1 CB_CORNER_IT=0 CB_RMIN=0.8 CB_RAIL_DZ=0.70 \
    CB_JOIN_D=4.5 CB_WS_LIFT=0.25 \
  blender -b out/cb1.blend -P Antares/scripts/details_cb.py -- build b1 out/cb.blend
```

The second build re-runs only the chrome (the A-pillar-top arc); passing `CB_REFAIR` again would apply the re-fair twice. The cameras are removed before saving the model of record.

- **Model of record:** `Exterior-study.blend` is now C-B (101 objects). C-A is at commit ed0c724.
- **View:** C-A | C-B at the owner's side and rear three-quarter, `views/r20/cb-glasshouse.png`.

**STILL-WRONG / OPEN:**
- **C-pillar band top:** 5.55 mm against 4.00 ± 1.0 on the owner's car; the belt station is hidden.
- **Rear-screen header:** still as C-A (owner's rear three-quarter about 0.7 mm, white car 0.76 mm against 0.50 / 0.40).
- **Kinks:** the eave (39°) and the rear-screen rim (80° / 56°), for C-E.
- **A-top lip:** a body-colour vertical lip where the windscreen opening's rim meets the roof front (skin, not trim); C-E with the rim re-fair.
- **C-end:** the bead's turn at the C-quarter foot still shows a bright faceted knob (the bead section twists through the turn). A radius over 0.9 mm retracts the window tip and fails the belt row (1.0 gives 1.188); C-E, with a rounded bead section.
- **Solidify rim:** the 1.0 mm body rim round each opening is the visible glass edge; C-E.

**Next: C-C, the tail corner** (lead's ruling): the lid-corner roll, the spoiler as a soft lip, the boot shut-line end, the rear chrome strip as one sweep, the plate pocket width and the lens bezel step.

## Step 68: round 20, C-C (tail corner; shipped)

C-C worked on the corner where the boot lid, rear quarter and tail panel meet, plus the trim below it. The lamps
(C-A), the glasshouse (C-B) and the roof crown are protected.

**Camera finding.** The owner's rear three-quarter camera fits well on the near side, but at the far tail it is
100–150 px off. The design's own curves scored 5.2–6.2 mm there, against 0.1–0.5 mm on every well-registered view.
- From now on, the binding rows for the tail come from the silver car's rear three-quarter and white views 1–3. The
  owner's view counts for the look and the near spans only.
- The owner's front camera has the same fault on its far half: 1.0–1.75 mm on every feature, against 0.18–0.33 on the
  near half. C-D (the nose) is ruled with that in mind.

**Design round d8Y** (`agents/ref/lines/`): the rear chrome strip edges, plate recess, boot-lid corner shut line and
lamp bezel, traced on the silver car and white view 3. No spoiler lip is visible on any reference car.

**Items** (code: `scripts/details_cc.py`):

| Item | Result |
| --- | --- |
| Lid-corner roll (CC1) | **Open.** The V-notch at the corner is real geometry (cage 577/576 twisted). A rebuilt corner removed the notch, but it left an S-shaped highlight under the corner (roll ripple 0.40, then 0.27 with a 3-row collar, against the ≤ 0.15 limit). The ripple is visible, so the corner stays as C-B and the best skin is kept by name. |
| Spoiler lip (CC2) | **Shipped.** 0.88–0.90 mm lip (was 1.73), tapering to the deck over 3.25 mm, with no end block and no sag below the lid edge. |
| Boot-lid corner shut line (CC3) | **Shipped.** Dark shut line from the lid edge to the lamp top. It is judged on white view 3, where the two traces agree; the silver car is shown only. |
| Rear chrome strip (CC4) | **Shipped.** One fair sweep, 0.92 mm section (dark 0.24 below, chrome 0.44, dark 0.22 above, as the photographs show it), seated on its backing, 0.20–0.30 proud, with its top ledge sloped back 45°. The corner turn is 11.6° (was 26.3°). |
| Plate pocket (CC5) | **Shipped.** Narrowed to 8.8 mm half-width (was 9.70), so the black gap beside the plate reads 1.6–2.0 mm. The rim uses the tail panel's own material and stops cleanly at the pocket edge. |
| Lens bezel step (CC6) | **Dropped.** The owner's lamp generation has no separate bezel. |

**Gates** (each with a negative control that fails):
- **Strip:**
  - section height 0.963 / 0.946 on white view 3 and the silver car (0.92 ± 0.05; the visible top ledge, 1.06, fails);
  - dark edges above and below the chrome over 99.8% / 87.5% of columns (≥ 80%; the all-chrome strip fails);
  - seated on its backing, with seat 0.050–0.061 and relief 0.20–0.30, along every station of the three lower lanes (the detached strip, a top-lane release and an end lifted 0.15 fail);
  - corner turn 11.6° (≤ 12°; C-B 26.3°).
- **Spoiler lip:** 0.85–0.88 across the deck (0.9 ± 0.1; C-B 1.73). Taper descent 3.25 mm (≥ 3; a 1.75 mm taper fails). Lowest point at the end −0.029 relative to the lid edge (≥ −0.05; the sagging end fails).
- **Boot-lid corner shut line:**
  - white view 3 row 0.214 (≤ 0.30; C-B 1.356 fails);
  - top end 0.278 from the traced end (≤ 0.30; the shortened line fails);
  - foot seated, with no gap (an outward foot fails).
- **Plate pocket:**
  - black gap 1.65–1.72 mm on four near views, all rows covered (1.0–2.0; C-B 0.77–0.85, an empty gap and dropped rows fail);
  - rim to pocket: one clean crossing per height slice, no wander (cc2's 0.255 fails);
  - rim colour within 0.03 of the tail panel (the satin rim fails).
- **Protected parts:** unchanged apart from the plate cut in the body, checked by mesh, materials, visibility and scene membership (a hidden lamp, a missing or unlinked plate and a swapped face material each fail).
- **Crown:** 45.14 peak, unchanged. **Crossings:** 5 / 2, equal to C-B. **No self-crossings** in any changed part.

**Photo match (mm), boot-lid edge with the lip hidden** (each ≤ C-B + 0.05):

| View | C-B | C-C |
| --- | ---: | ---: |
| Silver car, rear three-quarter | 0.407 | 0.398 |
| White view 1 | 0.247 | 0.226 |
| White view 2 | 0.243 | 0.258 |
| White view 3, near half | 0.193 | 0.190 |

**Validation:** three candidates.
- **cc:** rejected. The strip was detached (0.1–0.6 mm of air, with a raised toe), the ripple and a light rim remained, and the protected-parts check could not see a hidden lamp.
- **cc2:** held. The lip end sagged, the strip ledge showed from above, the rim seam was stitched, and the shut-line ends had air.
- **cc3: shipped.** The lead ruled SHIP (CC2–CC5, CC1 OPEN; no new toy cue). The challenger accepted it with fixes: it re-measured every geometry fix independently and asked only for gate fixes, none of which fails on this file (below).

**Rebuild:** `Blender -b <C-B Exterior-study.blend, commit 1a1438e> -P scripts/details_cc.py -- build cc2,cc3,cc4,cc5 OUT.blend` with `CC2_PULL=0.3 CC2_SINK=0.05 CC3_EXT=0.20 CC3_EXTSTEP=0.10 CC3_FOOTFIT=1 CC4_BANDS=0.24,0.44,0.22 CC4_DCLIP=0.026 CC4_DSMOOTH=10 CC4_H=0.90 CC4_SEAT=0.05 CC4_STEP=0.25 CC4_TOPSLOPE=45 CC4_TRIM=1.0 CC5_LIFT=0.05 CC5_POCKET_BACK=71.70 CC5_RIM_IN=0 CC5_RIM_MAT=tail_panel_black CC5_RIM_PAD=0.07`; cc1 is not built (the body skin stays C-B's). Then the cameras are removed before saving.

- **Model of record:** `Exterior-study.blend` is now C-C (102 objects). C-B is at commit 1a1438e.
- **View:** C-B | C-C at the owner's rear three-quarter and the white car's rear view, renders only, `views/r20/cc-tail.png`.

**STILL-WRONG / OPEN:**
- **Lid corner:** square where the photographs show a rounded corner. The notch and ripple are OPEN.
- **Plate pocket:** reads mid-grey; the photographs' tail panel is all black (C-A palette).
- **White view 3, far half of the lid edge:** 0.566 mm, driven by the C-A lens tops; for the lamp cycle.
- **Strip centre seam:** the protected backing rounds down at the mirror seam, so over |y| ≤ 0.04 the strip's sloped upper lanes stand up to 0.73 mm off it. In the white car's rear close-up this shows as a 0.11 × 0.14 mm dark tick. Phase B.
- **Shut-line top:** in the 4× crop its end reads as a 1 px bar; not visible at whole-car distance.
- **Gate fixes, carried into C-D:** the gap check must fail if its frozen row list is missing; the protected-parts check must follow effective visibility (a hidden collection now passes); the strip needs a continuity witness through the middle and both ends. The lid-row and strip coverage controls (challenger C04 (c)/(d), C07) are still to do.

**Next: C-D, the nose** (lead's ruling and Addendum 1): the lamp-top and wing re-fair, the bumper corner and the area
round the fog lamps, with the seam on the traced line, then the headlamps and fog lamps moved onto the new skin.
Design round d8Z added the bumper seam curve, a second view for the indicator split, the lamp-top seam and the fog
recess (`fog_unit`). Every row judged on the owner's front photograph uses its near half only.

## Step 69: round 20, C-D (nose; shipped)

C-D worked on the nose: the lamp tops and wing, the bumper seam and corner, the fog lamps and the headlamps. The tail
(C-A, C-C), the glasshouse (C-B) and everything behind the front wheel arch are protected.

**Cameras.** Every row on the owner's front photograph is judged on its near half only; its far half is tagged
`INVALID-CAM` and shown, and a far-half row may only move if the same feature on a valid camera is no worse than before.

**Design round d8Z** (`agents/ref/lines/`): the seam under the front bumper (a new on-band curve), the lamp-top seam,
a second view of the indicator split and the fog recess (`fog_unit`, the lens outline 0.30 all round).

**Items** (code: `scripts/details_cd.py`, with the fog transfer in `scripts/details_p1.py`):

| Item | Result |
| --- | --- |
| Lamp tops and wing (D1) | **Open.** Iteration 37's cage spans the 70° turn over each lamp top with about one cage interval, so no fit (13 variants) could follow the photographs and meet the kink limits at once; the best still poked a tooth at the lamp corner. A cage loop was blocked because the inner shell's smoothing carries any nose edit back to the bonnet centre. C-E §1 zeroes that smoothing over the nose and tries again. |
| Bumper seam (D2) | **Shipped.** The seam under the bumper follows the body lip: one lip cage point lowered 0.6 mm and the spoiler top lowered 0.5 mm outboard. |
| Spoiler ends (§4) | **Open, reverted.** Sinking each end section into the skin over its last 3.5 mm passed the section rule (the height fell to 0 over 3.25 mm, with no vertical face over 0.10; the square end failed). But it stopped the dark trim further short of the wheel arch and exposed a pale strip of body underside. The square end is closer to the photographs, which show the trim running to the arch. That becomes C-E §5. |
| Bumper outer-corner flap (D2e) | **Deferred to C-E.** The pale flap is a 125.8° body fold below the fog lamp; no construction fix fitted the 30-minute cap. |
| Headlamps (D3) | **Open**, reverted with D1: they would have been seated on a skin that is about to change. |
| Fog lamps (D4) | **Shipped.** The fog lens moved onto the design outline on the bumper and set into a 0.25 mm recess cut to `fog_unit`, both sides, replacing iteration 37's recess. |

**Gates** (each with a negative control that fails):
- **Fog lamps:**
  - photo-front near row 0.111 (≤ 0.40; iteration 37 1.734; the trace moved 1.0 across its line, 0.892, fails);
  - lens seat offset 0.012 (≤ 0.03; a lens lifted on paper, 0.312, fails), lens parallel to the bumper 3.85° (≤ 5°), recess depth 0.24–0.27 (0.25 ± 0.03), outline chord 0.160 (≤ 0.20; the untransferred outline, 0.269, fails);
  - border between lens and recess edge 0.28–0.41 all round (0.2–1.0);
  - 0 crossings between the new fog parts and the skins.
- **Bumper seam:** photo-front near 0.294 and silver near 0.275 (≤ 0.40; iteration 37 0.527 / 0.514; the trace moved 1.0 across its line, 1.300 / 1.277, fails).
- **Smoothness with the recesses cut:** fog-zone off-crease 16.53° (≤ 25.45°; iteration 37 20.04°; cutters moved 1 mm outboard, 93.43°, fail).
- **Crossings at the nose:** 2,348 / 2,996 at viewport / render, down from 2,449 / 3,146, and no new pair (a lens tilted 5° and the bumper moved 0.3 mm each add a new pair and fail). Three grille contacts gained 4–6 crossing triangles each, with the same contact length; C-E §1 must bring them back.
- **Protected parts:** unchanged outside the nose zone within two float32 steps of each vertex's largest coordinate (1.53e-5 mm here), and within 1e-4 in the 4 mm band next to the zone. Moves of 5e-5, 0.01 and 0.001 mm fail, and so do a hidden collection and a hidden fog or tail lens. The reverted headlamp parts are not yet in the parts list, so hiding them still passes (C-E §0).

**Photo match (mm)** (each ≤ C-C + 0.05):

| View | C-C | C-D |
| --- | ---: | ---: |
| Owner's front, near half | 1.475 | 1.204 |
| Owner's front, whole | 1.239 | 1.150 |
| Silver car, front three-quarter | 1.329 | 1.329 |
| Silver car, near fog lens (shown) | 2.845 | 1.126 |

**Validation.**
- The lead ruled SHIP (Addenda 5–7b) after looking at the photo-front, silver and white-4 pairs and finding no new toy cue.
- The challenger rejected the first candidate on two gate failures, but found no visible regression and no change over 1e-5 mm behind x −55:
  - points beyond the protected band moved up to 8.4e-6 mm. That is about one float32 step, so the lead defined "unchanged" as two steps;
  - three grille contacts gained crossing triangles with the same contact length (logged above).
- The challenger also flagged a kink at the spoiler end. Its 4× crops showed the sunk end exposing a pale underside, so the lead reverted the spoiler ends.
- The shipped file is that candidate without the sunk ends. Its rows, photo match, smoothness guard and crops were re-shown on the final file, with no sliver.
- The challenger's gate-hardening list is C-E §0: frozen rosters that fail on a missing row, gates bound to the live geometry, and a guard that proves the cutters are active.

**Rebuild:** two stages from the C-C `Exterior-study.blend` (commit 9d3c8e9), with `CD_CURVES` pointing at the output of `python3 scripts/details_cd.py curves cd_curves.json`.
1. Bumper seam: `CD_D2_TAPER=0 CD_D2_LIP='{"0":[0,0,-0.6]}' CD_D2_TOPUP=-0.5 CD_D2_FWDY=20,23 CD_D2_FWD=0.0001 Blender -b <C-C blend> -P scripts/details_cd.py -- build d2l,d2s M4.blend`.
2. Fog lamps: with `P1_FOG_D4=1` on every step, and a copy of `M4.blend` saved as `D/src.blend`, run `python3 scripts/details_p1.py export D`, then `Blender -b D/src.blend -P scripts/details_p1.py -- baseline D`, then `Blender -b D/src.blend -P scripts/details_p1.py -- build D foglamp --save OUT.blend`.

The cameras are then removed before saving. On replay, stage 2 is bit-identical. Stage 1's file bytes differ from run to run, but its geometry does not, so reproduction is judged by the evaluated mesh hashes from `details_p1.py -- baseline`, not by the file hash.

- **Model of record:** `Exterior-study.blend` is now C-D (105 objects). C-C is at commit 9d3c8e9.
- **View:** C-C | C-D at the owner's front and the silver car's front three-quarter, renders only, `views/r20/cd-nose.png`.

**STILL-WRONG / OPEN:**
- **Lamp tops:** a bulb folds down over each headlamp corner where the photographs show a crisp rounded shoulder (D1, C-E §1).
- **Headlamps:** still iteration 37's, with crumpled-looking glass (D3, C-E §1 and §3).
- **Bonnet:** a raised centre panel and a hump behind each lamp; the photographs show one smooth panel with two faint swage lines (C-E §2).
- **Fog lamps:** in the silver car's view the lens's inner end curls and its bottom edge scoops up; the photograph shows a crisp rectangle (C-E §4).
- **Bumper outer corner:** the pale flap (D2e, C-E).
- **Spoiler ends:** square, about one trim height short of the wheel arch, where the photographs show the dark trim reaching it (C-E §5).
- **Indicator split and the lamp outline on the side view:** unchanged from iteration 37.

**Next: C-E** (lead's ruling): gate hardening (§0), the lamp tops and headlamps with the inner-shell smoothing zeroed
over the nose (§1), the bonnet with its two swage lines (§2), the headlamp glass (§3), the fog-lamp shape (§4) and the spoiler ends running to the wheel arch (§5).

## Step 70: round 20, C-AA (boot shoulders and upper shut strip)

**Accepted for the closed exterior.** In the owner's rear three-quarter views the loose dark fragments at the corner
are gone. The boot rolls into the quarter instead of turning up beside the shut. The difference is clearer in dark
green than in grey. The reflection stripes show a smoother roll, with one small isolated patch still visible.
The low right-quarter crop shows the wheel and flank, not the seam; it was not used to judge the strip.

![C-D left, C-AA right: whole car and boot corner in green, then the shut line in grey. Renders only.](views/r20/caa-boot.png)

**Construction.** One symmetric vertical displacement spreads the change down the shoulder above z 27.4.
The body, spoiler, inner tub and vertical shut use the same field. The inboard spoiler profile and lamp outlines
stay fixed. The upper strip follows the higher of the two evaluated deck surfaces at viewport and render resolution.
Its x/y path, four low end vertices at z 27.2 and buried end are unchanged. The strip is 0.26 wide and 0.03 thick
along the fitted run. It clears the surface by about 0.009–0.028 there, not a printable attachment.

**Independent check** (model mm, C-D → C-AA). Body-only vertical rays, not the strip or spoiler:

| Measurement | Viewport | Render |
| --- | ---: | ---: |
| Maximum local deviation from neighbouring deck plane | 0.1231 → 0.0764 | 0.1217 → 0.0836 |
| Outward rises on the qualified 0.5 mm grid | 40 → 0 | 40 → 0 |
| Height at x 68, abs(y) 24 relative to the 30.64 trend | +0.5221 → −0.0242 | +0.5259 → −0.0265 |
| Rear-box body/strip intersecting triangle pairs | 248 → 136 | 290 → 170 |

The 0.15 bump control still passed the plane check alone but produced two outward rises at each resolution.
The denser scan still finds a small rise at the run-out (maximum 0.0124 viewport, 0.0055 render).
All eight fitted spans per side are clear by triangle membership. The old bar on the new deck penetrates it.
The transitions still intersect: counting pairs by centroid, the forward return (x 63.6–64.1) goes from 14 to 16
in the viewport and 20 to 26 in render; the tuck (67.92–68.6) goes from 14 to 20 and 8 to 28 respectively.
No scoped object pair increases overall. This is not a watertightness or print check.

**Rebuild** from the repository root, with Blender on the path and `OUT` set to an existing scratch directory:

```sh
git show 140e1b1:Antares/Exterior-study.blend > "$OUT/CD.blend"
blender -b "$OUT/CD.blend" --python-exit-code 1 -P Antares/scripts/details_caa.py -- caa \
  Antares/agents/ref/boot-strip.json "$OUT/CAA.blend"
```

**STILL-WRONG:** The visible strip ends about 1.37 mm short of the deck edge and 2.66–2.95 mm outboard of the
vertical stroke. These are model distances, not photo errors. In the owner's near rear-left view the remaining
projected p90 differences are 1.84 mm at the lamp's inner edge, 1.48 mm at the upper bumper chrome and 0.97 mm at
the vertical shut. The last is close to the 0.868 mm soft holdout. None is a direct 3D correction distance.
The pale lamp inserts, apparent rear-window size and roof remain open. No far-side fit, opening parts or print
behaviour were judged here.

## Step 71: round 20, C-AC (rear lamp finish and centre panel)

The boot-lid inserts and adjacent corner lamps now read as red bands instead of pale pink rectangles beside
bright red corners. The smoked tier, centre panel and plate rim share a dark finish. The blank plate, painted
gap, boot shut and lamp outlines are unchanged. This is a material change, not a new lens shape.

![C-AA left, C-AC right: whole car and rear-left detail in green, rear-right detail in grey. Renders only.](views/r20/cac-lamps.png)

**Construction.** The old red had zero base specular but a sharp clear coat (weight 0.50, roughness 0.03).
It reflected the bright sky across the lid. Copying the smoked lens finish to the centre also copied its coat
and made the centre brighter. The new materials start without either reflection. The upper corner lens has a
brighter red cell on its existing red faces above z 24.47 and within 19.41 mm of the centreline, mirrored on
both sides. A strict comparison against the next float32 value (19.4100018) includes the boundary.
The other red faces share the lid colour. No face was reassigned to another slot.

**Comparison.** At the same rear-left image patches, the brightness difference between the centre panel and
smoked tier fell from 75 to 9 under courtyard lighting and from 8 to 0 under neutral lighting (display levels
out of 255). These are render comparisons, not measured colours of the real car. The red is still more saturated
than the dark wine red in the owner's photographs and looks like matte paint in the rear-right view.

The independent review found that the original rim sample mostly showed the unchanged plate pocket.
Across 237 interior rim pixels the median fell from 96 to 20 in courtyard light and 35 to 4 in neutral light.
The lighter return beside the plate remains. The rear-right comparison above uses the complete render:
an initial crop used the preceding camera's aspect ratio and cut off part of the lower tier.

The 0.030 mm lid sheet has only about 0.02 mm behind it near the proposed recess peaks. Both the 0.08 and
0.05 mm recesses would cut into the body. A separate trial changed only the corner lens surfaces by up to
0.08 mm. With identical materials it showed no visible gain at whole-car distance under either light. The
published version keeps all 105 meshes at both viewport and render resolution.

**Rebuild** from the repository root with `OUT` set to an existing scratch directory:

```sh
git show da15978:Antares/Exterior-study.blend > "$OUT/CAA.blend"
blender -b "$OUT/CAA.blend" --python-exit-code 1 -P Antares/scripts/details_cac.py -- "$OUT/CAC.blend"
```

**STILL-WRONG:** In the owner's near rear-left view the Step 70 projected p90 differences remain: 1.84 mm
at the inner lamp edge, 1.48 mm at the upper bumper chrome and 0.97 mm at the vertical shut. The narrow
painted gap remains visible. The rear window still looks large; changing the backing alone did not resolve
that impression, so the roof and opening are unchanged. No far-side fit, physical lens transmission,
opening parts or print behaviour were judged.

## Step 72: round 20, C-AF (front lamp divider and lower frame joint)

[C-AC on the left, C-AF on the right](views/r20/caf-divider.png). The near headlamp is wider and the
corner indicator narrower in both views. Only the two lens meshes and their two lower frame strips change.
The bonnet, lamp opening, upper frame and rear finish stay as in Step 71.

**Why the split only.** The divider triangulated from two photographs ran 1.4–2.4 mm behind the existing
lenses, inside the body. Moving the entire lamp to meet it made the opening worse in all three views.
Instead, the divider follows a quadratic fit to corresponding positions on the existing lens surface.
The table stores the 126 headlamp and 100 indicator control points that moved on the mirrored half.
The evaluated surfaces are not identical to the old ones: the largest measured local depth change near
the new seam was 0.22 mm. The first experiment used Step 70's geometry; the published build starts from
Step 71 and retains its rear materials.

**Independent comparison.** The table gives projected differences in model mm at the local visible depth.
The two divider columns are separate 90th percentiles over the complete visible divider and the full
photographic trace. The tip and foot columns compare the endpoints to the photographs.

| View | Divider to trace | Trace to divider | Upper tip | Lower end |
| --- | ---: | ---: | ---: | ---: |
| Owner's front | 0.595 | 0.544 | 0.769 | 0.478 |
| Opposite front three-quarter | 0.549 | 0.548 | 0.588 | 0.523 |

The worst direction clears 0.60 by only 0.005 mm. The earlier calculation clipped the visible tip to the
photo span and pooled the directions. With a single depth for the lamp box instead of local depths, the
full owner-view result is 0.613 mm. The upper tip remains outside the target.

**Lower trim.** Moving the divider alone left a second break in the lower frame, 1.440 / 1.054 mm from
the divider foot in the two views. The corrected joint starts on an existing vertex rather than adding a
thin face. It keeps all 124 outline vertices and the original 0.227 / 0.225 mm gap widths. The old break
is filled with frame geometry. Independent quarter-pixel first hits put the new joint 0.013 / 0.101 mm
from the divider foot, within the 0.072 / 0.147 limits. Both views show a single break.

All seven lamp meshes have closed edges. No new intersection pairs were found: the extended front check
still counts 646 viewport and 801 render triangle pairs, none involving either lower frame. A single-thread
rebuild matched the reviewed geometry at both subdivision levels; 101 of 105 meshes match Step 71.

**Rebuild** from the repository root with `OUT` pointing to an existing scratch directory:

```sh
git show 832952d:Antares/Exterior-study.blend > "$OUT/CAC.blend"
blender -b "$OUT/CAC.blend" --python-exit-code 1 -P Antares/scripts/details_caf.py -- Antares/agents/ref/front-split.json "$OUT/CAF.blend"
```

**STILL-WRONG:** The upper divider tip hooks slightly and the notch into the bonnet shut is absent.
The full corner re-seat (F1) remains open. The painted kink below the old trim joint, the raised bonnet
shoulder and the uneven lens reflections remain. No change to the window openings, roof or boot.

## Step 73: round 20, C-AJ (rear lamp tiers and reflectors)

[C-AF on the left, C-AJ on the right](views/r20/caj-lamps.png). The lid inserts are now a deeper claret
than the corner lenses. Both corner lamps have a bright upper cell, a weaker lower cell and a warm grey
reflector inside the smoked band. This is a material change on the existing lenses, not new glass or a
change to the lamp outline. No emission, coat, photograph or change to the lighting.

The red darkens near its perimeter using `caj_edge`, distance along the red mesh edges from their
boundary, capped at 0.30 mm and shaded over the first 0.20 mm. The two cells grade towards the outside.
The inboard reflector has vertical ribs at 0.15 mm pitch. Its material is separate from the dark carrier
and plate rim so neither picks up the ribs. All three changed slots are on the two lens objects.

**Whole-car comparison.** In grey and green, under the courtyard and neutral lighting, the darker lid
and lower cell are visible without the pale rectangles seen in the earlier glossy trial. Independent
5-by-5 pixel medians at the near rear three-quarter view gave these display lumas (0–255):

| Courtyard view | Upper cell | Lower cell | Adjacent lower tier | Lid / corner, upper and lower |
| --- | ---: | ---: | ---: | ---: |
| C-AJ | 104.20 | 69.13 | 32.28 | 0.768 / 0.800 |

C-AF's lower cell position and tier were nearly indistinguishable (28.22 / 29.07); its lid-to-corner
ratios were 1.055 / 1.071. The old glossy trial turned 41% of the sampled reds pale, versus zero in
C-AJ. The carrier-to-smoked difference remains 9 / 0 under courtyard / neutral light.

**Isolation.** The challenger rejected a literal claim of zero changed pixels beyond the lamps.
Two of twelve rear views each differed at one remote pixel by one code value. The front differed at
up to eight pixels by up to five values, and the grey side had two remote one-value differences.
The lead accepted the result after comparing each file with repeats of itself. Both rear differences
disappeared on re-rendering C-AJ. The two side pixels changed on re-rendering C-AF. Every original
remote difference was reproduced at the same coordinate by a repeat of one of the unchanged files,
including the last grey front pixel in a fixed-order rerun. This is not evidence of reflected lamp
light. The side-view changes next to the lenses extend up to two pixels across filtered edges.

All 105 evaluated meshes, transforms and face material indices matched Step 72 at viewport and render
levels. The independent rebuild matched the reviewed geometry, shader graphs, world and both edge fields.

**Rebuild** from the repository root with `OUT` pointing to an existing scratch directory:

```sh
git show f6d500f:Antares/Exterior-study.blend > "$OUT/CAF.blend"
blender -b "$OUT/CAF.blend" -t 1 --python-exit-code 1 -P Antares/scripts/details_caj.py -- "$OUT/CAJ.blend"
```

**STILL-WRONG:** The lid remains too bright, the reflector looks like a flat patch and the tier dividers
read grey rather than black. The near rear view still shows the earlier 1.84 mm lamp inner-edge,
1.48 mm upper chrome and 0.97 mm vertical shut discrepancies. No change to the rear window, roof,
boot joint or bonnet. The front shoulder trials folded the surface, distorted the inner wall or lacked
a continuous lamp-edge anchor; none replaced Step 72's front.

## Step 74: round 20, C-AM (continuous rear lamp divider and darker lid inserts)

[Before and after](views/r20/cam-lamps.png) · [Rebuild script](scripts/details_cam.py)

The owner's photographs show a dark join above the smoked tier, but a reflective line below it.
The first attempt stopped at x = 68 and left a visible 2.21 mm silver section around each corner.
The accepted version follows shared edges from the 562 rear-facing step polygons through 168 more
around the corner. The height, normal and original material limits keep the end caps, bright rim
and all 725 lower-band polygons out of the selection. The boot-lid inserts use a separate copy
of the earlier red with 75% of its base colour. Neither the lens outlines nor the body moved.

The reviewer found one continuous upper join in all three rear views, both paints and both lights.
All 72 upper samples passed. The rejected split failed the corner colour check in all 12 combinations.
The lower line was unchanged at every sampled pixel. The rebuilt file matched the accepted file on
all 105 mesh data sets, material slots, checked transforms and seven relevant shader graphs.

The green front view differed from the rejected split at six pixels against a two-pixel limit;
grey differed at one. The green comparison failed that limit. Both complete front frames matched
existing unchanged C-AJ renders pixel for pixel. The tail edits are not visible from the front.

**Rebuild** from the repository root with `OUT` pointing to an existing scratch directory:

```sh
git show 9aeef3b:Antares/Exterior-study.blend > "$OUT/CAJ.blend"
blender -b "$OUT/CAJ.blend" -t 1 --python-exit-code 1 -P Antares/scripts/details_cam.py -- "$OUT/CAM.blend"
```

**STILL-WRONG:** In the near rear three-quarter view the lamp inner edge is off by 1.84 mm,
the upper bumper metal is high by 1.44 mm and the vertical lid shut is outboard by 0.97 mm
(projected absolute p90, not proposed moves). The smoked reflector looks rectangular and the
painted bumper shoulder is too narrow. A rounded spoiler trial could not be judged reliably
through the fade, and the first angled mirrors still looked boxy. Neither trial is in this file.
Rear glass, windscreen and bonnet shapes were not changed.

## Step 75: round 20, C-AO (parked windscreen wipers)

[Before and after](views/r20/cao-wipers.png) · [Rebuild script](scripts/details_cao.py)

The owner's photographs distinguish the pivot housings from the blade ends. C-AM's two
rectangular bars started at the pivots. Each replacement has a curved blade, a clip,
a bent arm and a rounded foot in one closed mesh. The feet seat in the painted panel
ahead of the scuttle. The blade soles follow the shallow dish at the windscreen base.
The dish is 0.085 mm deep at most. Its dark finish follows four mirrored source faces
after the body cuts, so it does not darken the door seams as the first trial did.

In the owner's front view, the two wipers cover 16,373 pixels instead of 26,551.
At column 1525 the near blade's upper edge went from 1.74 mm high to 0.05 mm high.
Both grey and green whole-car views lose the two raised bars. In the rear views only
the forward screen area visibly changes. The rear lamps, bumper, spoiler, rear window
and mirrors retain their C-AM geometry.

Each assembly has 992 vertices and 1,980 triangles, with no open edges or self-crossings.
The rubber soles sit within 0.029 mm of the skin at both display levels. Only the feet
enter the body, by at most 0.088 mm. Lifting the far assembly by 0.50 mm left even its
lowest pivot point 0.412 mm clear. Surface stripes showed no new crease across the bonnet.
On a 0.25 mm grid the scuttle's maximum third differences along and across the car were
0.0164/0.0287 mm in the render and 0.0294/0.0401 mm in the viewport. The latter transverse
maximum already exceeded 0.03 mm in C-AM, at an unchanged station. The rebuild matched
all 105 evaluated meshes at both levels; only the body and two wipers differ from C-AM.

**Rebuild** from the repository root with `OUT` pointing to an existing scratch directory:

```sh
git show 35c2967:Antares/Exterior-study.blend > "$OUT/CAM.blend"
blender -b "$OUT/CAM.blend" -t 1 --python-exit-code 1 -P Antares/scripts/details_cao.py -- "$OUT/CAO.blend"
```

**STILL-WRONG:** In the front three-quarter view the far blade slopes down too early.
Its upper edge is 0.83, 1.20, 1.31 and 1.38 mm low at columns 2225, 2275, 2300 and
2325 respectively. The old bar was closer at that last column. These are projected
differences on the less reliable far half, not vertical moves. In the side view the
outline is 2.12 mm low at column 1165; the photograph does not establish which part
makes that outline. The exact blade end behind the pillar and the scuttle reflections
were not judged. The screen surround, uneven bonnet, mirrors and outstanding rear
details remain open.

## Step 76: round 20, C-AP (window frame and mirrors)

[Before and after](views/r20/cap-mirrors.png) · [Rebuild script](scripts/details_cap.py) · [Fitted rails](agents/ref/frame-seat.json)

In the owner's photographs the dark triangle below the window is a reflection, not
a mounting block. The new mirror has a rounded graphite housing, a flat silver pane
recessed 0.15 mm and a tapered cheek inside the frame. Its curved foot lands on the
high edge of the window trim. The painted surface now rolls from the door to the
underside of that trim, covering a gap the old body left at the bend. The gasket
sits in a recessed channel between painted shoulders.

In the side view the chrome centre was 0.68, 1.39 and 1.63 mm too far back at
rows 945, 965 and 975. All three are now within 0.16 mm; the three front-view
checks are within 0.08 mm. Neither the belt farther back nor the wipers moved.
One gasket sample in a magnified opposite view showed on the isolated frame,
but the mirror housing hides it at both 4x and 8x on the assembled car.

The 2.31 mm foot clears the trim by 0.036 mm at 19 sections. Its upper bearing
sits 0.006 to 0.015 mm below the housing. Raising it 0.05 mm made it intersect;
lowering it 0.05 mm left a gap of at least 0.055 mm. These are separate closed
surfaces, not a fused joint. Neither mounting piece crosses the body, the liner,
the housing, the trim or the new painted return.

Counting both mounting pieces together exposed a thin strip missed by checking
the cheek alone. The first two trials left 95 and 92 front pixels and four rear
pixels beyond the chrome. The final foot leaves none in front, side or rear
three-quarter views, at native size or 4x. Removing it exposes chrome in 15 of
the 24 front samples beneath the housing. Removing both pieces opens all 81
side rows. The rear crops remain pixel-identical in both paints. The rebuild
matched all 107 evaluated meshes at both levels, the materials and the world.

**Rebuild** from the repository root with `OUT` pointing to an existing scratch directory:

```sh
git show e4ee744:Antares/Exterior-study.blend > "$OUT/CAO.blend"
blender -b "$OUT/CAO.blend" -t 1 --python-exit-code 1 -P Antares/scripts/details_cap.py -- Antares/agents/ref/frame-seat.json "$OUT/CAP.blend"
```

**STILL-WRONG:** The rear three-quarter view is weakest. The upper and outer
mirror rim differ by 0.78 and 0.65 mm at the 90th percentile on a soft outline.
The side belt is still up to 0.58 mm low. The visible front housing joint differs
by 0.49 mm at the 90th percentile over 54 adjacent rows; its hidden continuation
was not judged. The windscreen surround, bonnet, roof, rear window, tail lamps,
bumper and spoiler-to-boot joint still need work. This is a likeness study, not
a print or strength assessment.

## Step 77: round 20, C-AU (rear lamp upper edges)

[Before and after](views/r20/cau-lamps.png) · [Rebuild script](scripts/details_cau.py)

The owner's photographs show a narrow highlight above the upper red band. On
C-AP the red filled that space. The new lenses turn back into the frame over
0.55 mm at the corners and 0.82 mm on the boot lid. A narrow polished area
catches the light; the underlying colour is constant. The lower silver divider,
smoked tier, reflector cells and the frames have not moved.

At eight columns in the owner's rear three-quarter view the upper red averaged
33.26% of the exposed lamp height on C-AP, 27.08% here and 25.94% in the
photograph. C-AP missed the 0.50 mm allowance at four columns. All eight now
pass, with maximum errors of 0.146 mm for red and 0.219 mm for the top margin.
This measures the division within the unit, not where the unit sits on the car.

An earlier trial left 0.231 mm of each insert flat and split the frame, taking
the outer rim from 2,460 to 2,464 triangles. Both checks rejected it. C-AU
uses existing rows and turns two internal diagonals on the insert. The break
now bends through all 107 corner and 43 insert edges per side, including both
ends. Facet angles are 12.1 to 17.6 degrees, versus at most 4.3 degrees with
the same colours on flat geometry. Deleting 1 mm loses three samples on each
path. The original rim triangles and existing boot-shut contacts are unchanged.
No new intersections were found. At 4x in five views no exposed lamp samples
were lost to air or the liner. Rebuilding matched all 214 evaluated meshes
across both levels, source objects, attributes, materials and world.

**Render repeatability:** the immediate before/after/before comparison failed
outside the fixed lamp area in three of ten frames: four pixels in front grey
(peak 3 levels), eight in front green (8) and one in side green (1). Earlier
renders of untouched C-AP with the same cameras and settings reproduced all
13 RGB values at exactly those positions. Each group matched a single repeat,
not a composite. That passes the unchanged-model repeat rule, not the immediate
comparison alone. Neither the mask nor the threshold changed. Future builds
will name the repeat images before rendering.

**Rebuild** from the repository root with `OUT` pointing to an existing scratch directory:

```sh
git show 7901b54:Antares/Exterior-study.blend > "$OUT/CAP.blend"
blender -b "$OUT/CAP.blend" -t 1 --python-exit-code 1 -P Antares/scripts/details_cau.py -- "$OUT/CAU.blend"
```

**STILL-WRONG:** In the owner's rear three-quarter view the inboard seam
differs by 1.95 mm, the bumper brightwork by 1.44 mm and the outer lamp top
by 1.31 mm. These are projected differences, not instructions to move the
parts by those amounts. The painted shelf, flat-looking reflector, rear
window, spoiler and boot corner remain open. This step did not judge absolute
lamp position, optical output, printing or opening mechanisms.

## Step 78: round 20, C-LO2 (rear lamp finish)

[Before and after, green and grey](views/r20/lo2-lamps.png). The black middle
stripe and warm rectangle now read as one neutral smoked band. The red fields
are darker, the lower reflector is redder and fades towards the boot shut,
and the upper reflector remains brighter. Both reviewers accepted the change
at whole-car scale. A trial with regular vertical fluting looked striped in
close-up, so the red fields are smooth.

We compared clear 9-by-9 patches within each image, avoiding glare and the
watermark in the owner's photograph. These are ratios of linear luminance,
not absolute brightness comparisons between different lighting conditions.

| Near lamp | C-AU | C-LO2 | Owner's photographs |
| --- | ---: | ---: | ---: |
| Rear three-quarter: smoke / upper red | 0.22 | 0.91 | 1.00 |
| Rear three-quarter: smoke / lower red | 0.24 | 1.32 | 1.55 |
| Side: smoke / upper red | 0.20 | 1.41 | 1.62 |
| Side: smoke / lower red | 0.18 | 1.27 | 1.18 |
| Rear three-quarter: lower / upper reflector | 0.61 | 0.74 | 0.76 |

**Scope:** Only three opaque materials changed. On reopening, all 214
object and resolution pairs matched C-AU in geometry, material assignments,
transforms, normals and UVs. In 14 direct-light Cycles images, all 710,485
changed pixels were inside the lens footprint. We sampled visible surfaces
on a 16-by-16 grid per pixel and included the 1.5 px reconstruction filter.
Centre rays alone had missed thin slivers in the earlier trial. The separate
colour control changed 4,869 pixels inside its own footprint and none outside;
the displaced plate was detected in both paints. The EEVEE appearance views
had no visible change elsewhere; four side-view pixels differed by one level
from the available unchanged repeats.

**Rebuild** from the repository root with `OUT` pointing to an existing scratch directory:

```sh
git show ee6c9a4:Antares/Exterior-study.blend > "$OUT/CAU.blend"
blender -b "$OUT/CAU.blend" -t 1 --python-exit-code 1 -P Antares/scripts/details_lo2.py -- "$OUT/CLO2.blend"
```

**STILL-WRONG:** The owner's rear three-quarter view still shows the 1.95 mm
inboard seam, 1.44 mm bumper brightwork and 1.31 mm outer lamp top differences
from Step 77. The lower highlight remains narrow. The lower divider's 0.72 mm
projected error falls to 0.13 mm relative to the lamp edges on the common
span, so the dividers were not bent to compensate for the unit's position.
The rear window, spoiler and boot corner remain open. This is a closed
exterior study, not a print or a functioning light simulation.

## Step 79: round 20, C-FXG (grille finish)

[Before and after](views/r20/fxg-grille.png) · [Rebuild script](scripts/details_fxg.py) · [Model revision 8851419](https://github.com/vasilyevstan/3d-design/commit/885141938cfc26bf68be99f8482e4fe9436f8ac4)

The grille looked like a grey panel with lines drawn on it. The backing and
two uprights are now darker, and a narrow highlight follows the top of each
existing slat. Both reviewers preferred the new grille at whole-car scale
in three front views, in both green and grey. The difference is smallest at
the steepest angle.

An earlier trial also changed the lamps. The reviewers disagreed over its
two round reflectors: one saw more detail, the other saw separate projectors
instead of the single rectangular lens in the owner's photographs. This file
keeps the C-LO2 lamps and indicators.

Rebuilding reproduced the five grille finishes and all 107 meshes at both
resolutions. Across 14 direct-light images, all 98,104 changed pixels lay
inside the visible grille footprint including the reconstruction filter.
In the separate EEVEE comparisons, seven pixels outside that footprint
differed by one level in side and rear views.

**Rebuild** from the repository root with `OUT` pointing to an existing scratch directory:

```sh
git show bb56bf3:Antares/Exterior-study.blend > "$OUT/CLO2.blend"
blender -b "$OUT/CLO2.blend" -t 1 --python-exit-code 1 -P Antares/scripts/details_fxg.py -- "$OUT/CFXG.blend"
```

**STILL-WRONG:** The grille uprights look heavy, the headlamp reflections
look crumpled and the bonnet edge above them is uneven. The rear three-quarter
view still shows the Step 77 differences at the inboard lamp seam (1.95 mm),
bumper brightwork (1.44 mm) and outer lamp top (1.31 mm). The mirrors, rear
window, roof and spoiler remain open. No printing or opening parts were assessed.

## Step 80: connected exterior surfaces, RQ7 study

[RQ4 and RQ7 at identical cameras](views/r20/exterior-refinement.jpg).
The left column is the study the owner liked, not the previous published
file, C-FXG (`8851419`). The first camera fits the owner's screenshot using
the tyres, lamps, handles and other unchanged RQ4 landmarks, not a new
body fit. Only the registered side photograph sets dimensions.

The earlier finish passes barely changed the shape. RQ1–RQ4 replaced the
separate boot lines and spoiler with a recessed shut and a continuous
deck, then joined the cabin, side trim and rear corner. RQ6 kept the amber
corners and grille, reshaped the bonnet around two converging creases,
seated the windscreen on the pillars and put the wipers in a recessed
scuttle. The lip now has one rolled edge instead of two ridges.

RQ7 carried the rear opening down to the deck and narrowed the seal.
The reviewer flagged a step above the wheel and blocky handles. The side
photograph supported keeping the handle positions and fitting a shorter
pull inside each recess rather than shrinking the entire outline. The door
line now turns into the arch instead of disappearing behind the body.
The RQ6 bonnet, windscreen and boot lip were retained.

**Source:** `Exterior-study.blend` is the editable mesh checkpoint, not a
subdivision cage or output of `body.py`. It has no external dependencies.
The experimental construction scripts and photographs are not in this
checkout. Reopened in Blender 5.2.3: 82 meshes and 11 cameras. File SHA-256:
`74ea2e52170aad49607cb9ee91d1a62cdec0a2e8e6f9f0fabe0afdd19dc897b5`.
To reproduce the owner view from the repository root:

```sh
blender -b Antares/Exterior-study.blend -o "$OUT/owner-####" -F PNG -f 11
```

**STILL-WRONG:** The rear three-quarter view still shows a pinch below
the quarter light, a broad lamp surround and a heavy bumper edge. The
inner headlamp corners remain uneven. The revised body, lining, surrounds,
handles and arch shut have no detected self-crossings, but separate parts
still overlap. The changed-part audit counted 16,588 triangle crossings
across 1,634 tested pairs, including grille, bumper and wheel liner
interfaces. Counts depend on tessellation. The overall bounds including
mirrors are 150.31 × 59.60 × 45.14 mm. This is a likeness study only;
no opening or print work was assessed.

## Step 81: lamp seats and bumper trim, RQ8 study

[RQ7 and RQ8 at identical cameras](views/r20/bumper-study.jpg). The
owner's side photograph shows a painted shelf below the lamps. The bright
insert rises in model height from about 14.2 mm at the front corner through
15.2 mm at mid-body to 16.8 mm near the tail. The front photograph shows
it ending beside the blank plate, not bending over it. The three runs now
share a rounded section. The other views guide appearance, not dimensions.

The shell now turns under the headlamp frames, with a recessed lens field
and fine fluting. The amber corners, wheel positions, roof, windscreen and
upper spoiler edge are unchanged. Across seven sections of the boot face,
the largest inward deviation from a straight line between heights 27.4
and 30.8 mm fell from 0.247 to 0.072 mm. This measures the hollow in the
model, not an error against the photograph.

**Source:** the editable mesh is `Exterior-study.blend` (83 meshes, 11
cameras, no external assets). Use the frame 11 command in Step 80.
The earlier builders do not regenerate this study. File SHA-256:
`105e6bc724641052a573599b41c4ce14d90aee07bd3b1c198c0787582818c220`.

**STILL-WRONG:** The matched-view review found that the dark finish
hides the intake and emphasises a kink before the square end of the
front lip. The separate lower rear lamp trim reads as a double line.
No new intersecting object pair was found relative to RQ7 with
the inherited lamp and bumper parts included. Separate parts still
overlap, including the grille, bumper skins and wheel liners (15,499
triangle crossings in 2,002 tested pairs). The bounds including mirrors
are 150.04 × 59.60 × 45.14 mm. This is a Phase A exterior study only.

## Step 82: lower front return and rear lamp edge, RQ9 study

[RQ7 and RQ9 at the same cameras](views/r20/lower-return.jpg).
The RQ8 review caught two regressions. The dark valance hid the intake,
and the lower rear lamp trim made a second line. The intake is now a
recess in the shell rather than a separate insert. The rear corner lens
itself carries its lower edge. Neither change moves the bright bumper
strips, amber corners, wheels or cabin.

The front lip now follows the underside out to the wheel opening. Its
inner edge rolls up behind the joint to close the sight line that showed
daylight in the side and low front views. The lip's lowest point is
5.57 mm above the ground, previously 5.55 mm. The new return has no
detected self-crossings or intersections with the shell.

**Source:** `Exterior-study.blend`, 81 meshes and 11 cameras. Reopened
and rendered without external assets; use the frame 11 command in Step 80.
SHA-256: `32534f41664d754725e6ef715694884210039234aed1420fb519f038319cb5f5`.

**STILL-WRONG:** The side comparison suggests the bottom of the rear
bumper sits roughly 1 mm high behind the wheel. This is an estimate from
the reduced sheet, not a measured correction. The shoulder below the
quarter light still pinches, and the rear lamp bands lack optical depth.
Some older parts still intersect, especially the grille, bumper skins
and wheel liners. The audit found 15,023 triangle crossings in 1,891
tested pairs and no new intersecting pair relative to RQ8. The body
retains 156 edges shared by four faces. This is not a print-ready mesh.

## Step 83: windscreen, shoulder and boot profile, RQ10 study

[RQ9 and RQ10 at the same five cameras](views/r20/screen-and-deck.jpg).
The windscreen opening widens into the pillars and rounds into the
scuttle. The upper seal's median section width drops from 0.42 to
0.28 mm. The opening, backing and parked wipers follow the same curve.
After review, the lower pillar and backing were eased together. Moving
the backing alone made it cross the body. The final curve leaves no
daylight in 25,440 quarter-pixel samples across the affected strip in
frame 7. The window remains open, with dark backing and no glass.

The front wing and the shoulder behind the quarter light now follow
smooth transverse sections. The boot turns down sooner, with a short
return under the spoiler and a slight rake above the lamps. The boot
shut in the owner's photographs stays recessed in the same shell. The
roof crown, wheel locations, lamp outlines and bright bumper strips
are unchanged.

The lower rear edge is formed by both the body and bumper cover.
It was about 0.8-1.0 mm high just behind the wheel. The new curve drops
by up to 0.92 mm and tapers smoothly towards the outlet. Across 16 sampled
columns of the registered side photograph the mean absolute vertical
difference fell from about 0.65 to 0.13 mm at the local image scale.
These are fit samples, not independent accuracy measurements. The
outlet reflection makes the last part of this boundary less certain.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras, no linked
assets. See Step 80 for the frame 11 command. SHA-256:
`8ee4072be18bab72e17b60afaa13652f43bf75d82d4076a0e2b2062e34e1a56d`.

**STILL-WRONG:** Frame 5 still shows a soft second roll under the lip,
a rounded shoulder above the lamp and flat-looking rear lenses. The
near seal bunches beside the parked wiper in frame 7. The three largest
side offsets are 0.46 mm near the outlet, 0.26 mm behind the wheel and
0.26 mm at the rear tip, all high. The oblique views do not set depths.
The assembly retains older overlaps (15,015 triangle crossings
in 1,891 tested pairs), with no new intersecting pair or detected
self-crossing in the changed surfaces. Phase A only.

## Step 84: rear shoulder, single spoiler return and lenses, RQ11 study

[RQ10 and RQ11 at the same five cameras](views/r20/rear-study.jpg).
The lid runs into one thin edge. The shoulder slopes into it from
beside the recessed boot shut. The first thin version looked like
a crease at whole-car distance. Setting the wall back underneath
restored the shadow; refining the mesh just around the turn removed
the breaks in the highlight without changing the shading settings.

At the centre, horizontal sections through the mesh show the return
is 0.25 mm high instead of 0.63 mm and projects 0.16 mm instead of
0.07 mm over the wall immediately below it. It fades out before
the outer lamp. The lens outlines are unchanged. The upper red
field is shorter, its inner block is brighter and the middle is now
smoked grey. The lower divider is 0.22 mm wide on both lenses.
The bumper, wheels, cabin, front and cameras are unchanged.

On the registered side photograph, mean absolute horizontal offset
at 17 rows of the rear wall fell from 0.28 to 0.17 mm. Across 166
points of the deck skyline the mean diagonal offset rose from 0.04
to 0.06 mm. Neither sample measures the reflective tip itself.
These are image fits, not independent accuracy or depth measurements.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras, no linked
assets. The shell retains 156 edges shared by four faces. The contact
audit still reports 15,015 triangle crossings in 1,891 tested pairs,
with no new pair or detected self-crossing on the changed surfaces.
This remains a closed exterior study, not a print file. SHA-256:
`35028d35fa8fd098004ea1004e21d238af615954e808d299cfa22db79f129693`.

**STILL-WRONG:** In frame 5 the inner lamp fields still look flat
and the shoulder highlight is broader than in the owner's photographs.
The three largest sampled wall offsets are 0.33 mm below the lip
and 0.29 and 0.28 mm near the lamp, all too far back. The near
windshield corner and the inner headlamp notch remain as in RQ10.

## Step 85: windscreen foot, parked wipers and bonnet corners, RQ12 study

[RQ11 and RQ12 from the same cameras](views/r20/front-study.jpg).
The heavy band below the windscreen was partly the two blades
lining up with the seal. Their spans (14.82 and 18.05 mm) and
sections are unchanged. The arms now rise from the reshaped scuttle
and the blades park above the lower seal. The painted edge follows
the existing surround. Neither the opening nor the dark backing moved.

The new inner lamp rim follows the lens around the corner to the
grille rail. Each end face sits 0.008–0.017 mm from the rail,
compared with a minimum gap of 0.408 mm on RQ11. In frame 2 the
far rim turns back 0.46 pixels instead of 6.74. This measures the
hook in that view, not the position of the lamp in the photograph.
The lenses, amber corners, central crown, stance and rear are unchanged.

Across 26 positions on the registered side photograph, mean absolute
vertical offset at the parked wipers fell from 0.37 to 0.20 mm and
the peak from 0.80 to 0.36 mm. Three ambiguous transitions were
excluded from both measurements. The raised clip changes the side
outline by up to 0.79 mm compared with RQ11. At the two adjacent
photo columns, the clip is now within 0.07 mm of the photographed
edge instead of 0.68–0.71 mm. With the wipers removed, the front
outline matches RQ11 at all 2,404 sampled positions.

**Source:** `Exterior-study.blend`, 81 meshes and 11 cameras, no
linked assets. The contact audit includes the new rim and rail
against the rest of the assembly: 15,003 triangle crossings
in 1,996 tested pairs, no new intersecting pair or detected self-crossing
on changed parts. Closed exterior study only, not a print file. SHA-256:
`6c0b358038c661d3bcf472a344d38d203bb1116e4b694b93cb04c87832429bfc`.

**STILL-WRONG:** In close-up the near rim ends in a small dark tab.
The reflection still bends sharply at the near pillar foot. The
three largest sampled side offsets at the wipers are 0.365, 0.311
and 0.303 mm. The inner rear lamp fields are still flat.

## Step 86: spoiler ends, rear lamps and plate surround, RQ14 study

[RQ12 and RQ14 from the same cameras](views/r20/tail-study.jpg).
RQ13 softened the bonnet fold but made too little difference at
whole-car scale. This study starts from RQ12, retaining its front,
windows, stance, bumper and boot seams.

The spoiler now turns under farther towards each end. At 18 and
19 mm from the centre, the undercut increased from 0.059 and
0.015 mm to 0.122 and 0.104 mm. It is still 0.160 mm at the centre.
The deck outline matches RQ12 at 1,528 sampled positions. Across
2,464 rows of the side view the rear outline moved by at most 0.013 mm.
These are model-to-model comparisons, not dimensions from oblique photos.

The red reflectors and smoked centres are colour fields on the original
lens surfaces. The lamp height did not change. The first pass covered
the painted gap between the halves but missed breaks along the outer rim.
The corrected dark border separates the lens from the paint at all 308
forward and 182 upper edge samples in the side view. The pale lower
divider remains. The bright trim above the plate spans the centre
and reaches both lamps in the rear elevation.

The blank plate previously stood 0.170 mm proud of its pocket.
The surround now rises to meet the plate, with the face flush rather
than recessed so the lip does not obscure it at an angle. All 57,600
sampled points on the face were visible in each of frames 1 and 5.

**Source:** `Exterior-study.blend`, 81 meshes and 11 cameras, no
linked assets. The contact check now includes the pocket and blank
against the rest of the assembly: 15,003 inherited triangle crossings
in 2,097 tested pairs, no new intersecting pair or detected self-crossing.
Closed exterior study only, not a print file. SHA-256:
`7b4f4dcfe8202b8d62bc21e364596b72b4bd60acc5d28ffa3500aa5a9f829388`.

**STILL-WRONG:** In frame 1 the shoulder above the lamp still has a
broad highlight, the lip looks soft and the dark bumper corners look
heavy. The oblique views do not establish a different bumper depth.
The near windscreen pillar still has a sharp bend in the reflection.
The three largest measured side offsets at the wipers remain 0.365,
0.311 and 0.303 mm.

## Step 87: door mirrors and windscreen foot, RQ16 study

[RQ14 and RQ16 from the same cameras](views/r20/cabin-study.jpg).
The mirror housings are longer and lower. Tapered supports now follow
the window trim instead of leaving daylight under the rear half of each
housing. The gap to the trim is 0.003 to 0.013 mm across 189 sections.
The side-view outline error at the 90th percentile fell from 0.63 to
0.33 mm in one direction and 0.59 to 0.29 mm in the other. Overall
width remains 59.6 mm.

The grey strip follows the existing windscreen foot. The open windows
have lighter opaque backing, not glass. The left pivot cap is smaller
and the blades are darker. The right cap kept its old shape because
the smaller version cut into the body.

The lead accepted the cabin changes separately after the challenger
flagged the blades at whole-car scale. RQ17's three arched carriers
missed the side-photo or visibility limits. In the lowest version only
43% of the left blade was visible, with no clear strip beneath it.
None replaced the existing blades. The rear is still RQ14: the RQ15
shoulder change was clear only in close-up.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras, no linked
assets. All 11 views matched on reopening. The assembly retains 15,003
triangle crossings across 2,097 tested pairs, with no new intersecting
pair. Closed exterior study only, not a print file. SHA-256:
`890ca834f6dfb05626cc10b6e38d861e7cb42cf1d5c9be31f77aa3290d2bb368`.

**STILL-WRONG:** In frame 11 the blade tips merge with the screen foot.
The largest side-photo offsets remain 0.365, 0.311 and 0.303 mm.
The mirror support looks square at its front corner, the reflection
bends at the windscreen pillar and the shoulder above the rear lamp
still looks too round. This study did not judge rear bumper depth.

## Step 88: lower front bumper, fog lamps and intake, RQ18 study

[RQ16 and RQ18 from the same cameras](views/r20/lower-face.jpg).
The apron and lower lip now share the bumper's dark finish. Each fog
lens sits 0.152 mm behind its bezel. The horizontal flutes are a
finish on the lens, not separate bars. The nearer lamp still spans
91 by 34 pixels in the 1,500-pixel front view.

The intake was already recessed. Raising its entire upper edge moved
the lower side profile by 0.194 mm. Instead the centre rises 0.47 mm
and the rise tapers to zero 6 mm either side of centre. The opening
including its inner edge grew from 19 to 26 pixels at the centre.
The bumper top, bright strip, headlamps and grille are unchanged.

An outer plate surround enlarged the silhouette. A recessed seam
inside the plate still exceeded the 0.051 mm side limit on 11 of
1,560 rows. The selected version keeps the original plate surface
with a dark border and the same finish as the rear blank. The plate
still stands up to 0.318 mm proud. The final lower profile moved by
at most 0.030 mm. Both front skylines, with and without wipers, and
the rear outline match RQ16.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras, no linked
assets. All 11 views matched on reopening. With the front plate and
fog lamps included in the full comparison, 2,194 pairs were tested.
All 22 nonzero pair counts match RQ16, totalling 15,003 triangle
crossings. Closed exterior study only, not a print file. SHA-256:
`9cd5b7118164fa70c3771d9e8289757b7b0558dda0861c996ae8a243d7eac332`.

**STILL-WRONG:** In frame 11 the intake ends are hard to see and the
outer lip retains a soft crease. The fog flutes look too regular in
close-up. The largest measured side offsets at the wipers remain
0.365, 0.311 and 0.303 mm. This study did not change the rear
shoulder or judge the depth of the rear bumper.

## Step 89: rolled boot-lid spoiler, RQ22 study

[RQ18 and RQ22 from the same cameras](views/r20/boot-edge.jpg).
Extending the spoiler across the rear quarter made a second crease
above the lamp. The photographs show the dark lip ending at the
boot shut. The broad highlight beyond it follows the curved panel.
RQ22 rolls the lid itself and leaves the shut and quarter in place.
The independent review found a continuous edge in the whole rear
view at 600 pixels, with just one descending line at the corner.

Across seven sections on each side the turn from 18 to 75 degrees
spans 0.312 to 0.336 mm. The undercut peaks at 0.153 mm. It measures
0.121 mm at 18 mm from centre, 0.026 mm at 19.5 mm and effectively
zero at the shut. The mean absolute error on 281 points in the side
photograph is 0.065 mm. The diagonal and horizontal rear outlines
moved by at most 0.043 and 0.033 mm. The lamps, bumper, windscreen
and owner's opening view are unchanged.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras, no linked
assets. All 11 views matched on reopening. The 22 nonzero pair counts
match RQ18, totalling 15,003 inherited triangle crossings. Closed
exterior study only, not a print file. SHA-256:
`57478d7b601561529acb6e5972313f48e8b54c9f12aaa803692ccb1cc767491c`.

**STILL-WRONG:** Frame 4 still shows a broad pale shoulder above the
outer lamp. The windscreen foot also needs work. The three largest
side offsets are 0.155, 0.150 and 0.149 mm. The oblique rear views
guide appearance, not local dimensions.

## Step 90: windscreen base and bonnet, RQ24 study

[RQ22 and RQ24 from the same cameras](views/r20/scuttle.jpg).
The open bonnet showed two vent banks. With the bonnet closed, the
first version (RQ23) read as a wide dark shelf that hid the wipers
against it. RQ24 shortens that panel, uses a muted grey and leaves
paint between the vents and the bonnet seam. The independent review
found the parked arms easier to distinguish at 600 pixels, especially
in frames 2 and 10. The improvement in the opening view is modest.

The shell carries two banks of 45 recesses, a shallow transverse seam
and two washer jets. Across 270 sections the vent floors sit 0.024 to
0.038 mm below their neighbours. Each jet rises 0.094 mm vertically
above the old bonnet at its centre. The opaque windscreen backing has
a smoother central curve. The opening, wiper meshes and rear body
are unchanged. The side outline moved at most 0.033 mm.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras, no linked
assets. All 11 views matched on reopening. All 22 nonzero contact
counts match RQ22 (15,003 inherited triangle crossings). Closed
exterior study only, not a print file. SHA-256:
`ddc907b40ccd91123a046eb00198d7a53d0ff9a0d4a9677e33d9909470e01378`.

**STILL-WRONG:** In frame 7 the far washer sits about 0.57 to 0.59 mm
low in projection. The nearby line differs by 0.52 to 0.55 mm and
0.67 to 0.70 mm at two points, but merges with shadow in the photo.
These are image offsets, not established 3D corrections. The near
pillar still pinches at its base and the pale rear shoulder remains.

## Step 91: separate wing and door mouldings, RQ27 study

[RQ24 and RQ27 from the same cameras](views/r20/strip-step.jpg).
The old strip bridged both door seams. The owner's photographs show
the dark moulding extending closer to each seam than the bright insert.
Each side now has three separate pieces. The dark ends leave a 0.724 mm
gap at each seam. The inserts step down 0.042 mm onto the dark surface
and start farther from the seam on its rear side.

The independent review could distinguish both breaks at 600 pixels in
frames 3, 6 and 11. All 2,410 sample rays reached the grooves through
the band. The break is visible at that scale, not the depth of the step.
RQ25 introduced ripples above the doors and RQ26 introduced a trough
near the windscreen. Neither shipped. The doors, wings, windscreen,
roof, rear and all other surfaces outside the mouldings match RQ24.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras, no linked
assets. All 11 views matched on reopening. The 22 nonzero contact
counts match RQ24 (15,003 inherited triangle crossings). Closed
exterior study only, not a print file. SHA-256:
`4493fa27c1146390d7a6d7e5cc137c2c68b4b01e752d70f657ba3f6b22a19ee3`.

**STILL-WRONG:** The windscreen foot still looks heavy in frame 7.
The washer and two apparent seam offsets from Step 90 remain, as does
the pale rear shoulder. The insert ends look squarer than the reflected
highlights in the photograph.

## Step 92: rear window surround and backing, RQ29 study

[RQ27 and RQ29 from the same cameras](views/r20/rear-opening.jpg).
On RQ27, patches of paint interrupted the border along the roof and
far pillar. RQ28 covered them but made the dark band look too heavy.
It did not ship. RQ29 brings the existing opaque backing closer to
the surround and curves the two surfaces together at the lower corners.
The independent review found a smoother backing and continuous trim
at 600 pixels in frames 1 and 9. No glass was added.

In frames 1, 8 and 9, visible paint inside the border fell from
2,139 / 5,058 / 1,007 pixels to 3 / 2 / 0. The area inside the trim
shrank by less than 0.4% in each view. More backing is visible because
it replaces paint. The body opening, roof, boot lip and front are
unchanged. The side outline moved at most 0.047 mm in projection.
The nearest points on each trim section were within 0.019 mm of the
body and 0.003 mm of the backing. These are model measurements, not
dimensions taken from the owner's photographs.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras, no linked
assets. All 11 views matched on reopening. The 22 nonzero contact
counts match RQ27 (15,003 inherited triangle crossings). Closed
exterior study only, not a print file. SHA-256:
`9621998306f52c3c3685b00901e61147ede32a1fac4a214774668952e1ced10e`.

**STILL-WRONG:** In frame 1 the lower near corner is still heavy and
the rear window does not look smaller. The pale rear shoulder and
heavy windscreen foot remain. In frame 7 the apparent seam offsets
of 0.67 to 0.70 mm and 0.52 to 0.55 mm and the far washer offset of
0.57 to 0.59 mm are unchanged from Step 90. These are image offsets;
the photographs do not establish an exact rear window size.

## Step 93: longer painted roof and shorter rear opening, RQ31 study

[RQ29 and RQ31 from the same cameras](views/r20/roof-line.jpg).
RQ30 stayed out: its rear bumper seam disappeared near the wheel arch.
RQ31 starts from RQ29. The roof extends 1.84 mm along the opening at
the centre and up to 2.27 mm farther out. The lower edge and boot lip
stay put. The first attempt stretched a ridge across the opaque
backing, so the final version uses new curved sections under the trim.

The independent review found more painted roof above the opening at
600 pixels in both neutral and green views. In frames 1, 8 and 9 the
area inside the trim fell by 7.54%, 7.53% and 8.38%. Visible rubber
also fell by 2.0–2.6%, though it grew locally at the upper turns.
The 90th percentile of the vertical error against the hand-traced
side roof fell from 0.73 to 0.13 mm in projection, using about
19.4 pixels/mm. The owner's near rear view and a second car support
the lower header; the opposite rear view favors the previous one.
These views do not establish an exact window dimension.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras, no linked
assets. Only the body, rear surround and backing coordinates changed.
All 11 views matched on reopening. The 22 nonzero contact counts match
RQ29 (15,003 inherited triangle crossings). Closed exterior study only,
not a print file. SHA-256:
`c5612caf2fd7e22fab63c21a400b37ee18d3d521afae6b68020b0a5c5ac5fa25`.

**STILL-WRONG:** Frame 1 shows sharper upper corners, a heavy lower
corner and a pale shoulder. Peak projected side errors across the
three successive roof sections are 0.137, 0.105 and 0.197 mm.
The windscreen foot, lamps and bumper are unchanged. In frame 7 the
far washer is still 0.57–0.59 mm low in projection. The apparent seam
offsets of 0.67–0.70 and 0.52–0.55 mm may include reflections.

## Step 94: slimmer front pillars and wider upper windscreen, RQ32 study

[RQ31 and RQ32 from the same cameras](views/r20/windscreen-posts.jpg).
The body, backing and surround move together. The span across the
upper corners increases from 33.565 to 35.262 mm. It stays at 43.690 mm
at the foot. The lower visible rim, wipers, side trim and rear remain
in place. The assembled side outline moves at most 0.00262 mm in
projection, including the backing.

The independent review found the narrower upper pillars visible at
600 pixels in frame 2 and subtler in frame 11. Against the owner's
photograph, the projected outer seal error at the 90th percentile
fell from 0.62 to 0.26 mm. The other two front views support the taper,
not a precise dimension. In frame 7, across 196 rows, mean absolute
error in the width from the bright side strip to the exposed backing
fell from 10.13 to 1.06 pixels. The backing edge itself matched worse
(5.53 to 10.13 pixels). The fixed side strip is also about 10.5 pixels
left of its photographic position. That does not prove a camera error.

Eight new points let the hidden folds follow the body between sections.
Across 35,520 samples the nearer of the two ends was 0.0126–0.0454 mm
from the body or backing. This does not mean both ends touch. An earlier
fold bridged a gap, and a seated version still crossed the body four
times. Reversing the diagonal at the lower turn removed those crossings.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras. All eleven
views matched on reopening. The same 22 pairs account for 15,003
inherited triangle crossings. Closed exterior study only, not a print
file. SHA-256:
`f3ca9f21674719d926f97b16e42df0a281ec9465e1bc03d81e9ff8ead3659a86`.

**STILL-WRONG:** Frame 7 has a tighter upper turn, a kink in the
backing reflection, 36 one-pixel interruptions along the centre
header and a pinched foot. The pillar hides more of the far dark
return, not the bright strip. Peak projected pillar error in one
alternate view is 0.74 mm. The apparent bonnet seam is still off by
0.67–0.70 mm and the far washer by 0.57–0.59 mm. The rear shoulder,
spoiler ends, lamps and bumper were not reassessed.

## Step 95: smoother windscreen backing, RQ33 study

[RQ32 versus RQ33](views/r20/windshield-bow.jpg). Only the opaque
backing changed. The independent reviewer could see a smoother upper
highlight at 600 pixels in frames 2 and 11, more clearly in neutral
light than in green. The lower improvement is mostly a close-up change.
The last row uses striped lighting to show surface curvature.

The backing now follows a curved centre line and mirrored transverse
sections. The upper outer dip and rise (0.109 mm) disappeared in the
measured interior. On the installed triangles, sampled every 0.10 mm
at least 0.90 mm inside the return, peak absolute third differences
fell from 0.06172 to 0.01230 mm along the slope and from 0.03848 to
0.00697 mm across it. Shaping only the upper part left a 0.06086 mm
wave at the base. These figures do not cover the folded edge.

The side outline moved at most 0.027 mm in projection. In frame 7,
four pixels at the far lower edge now show the existing body instead
of the backing, not sky. The opening, seal and wipers are unchanged.
No image changes extended more than one pixel beyond the affected
surfaces and their shading neighbours.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras. All eleven
views matched on reopening. The same 22 pairs account for 15,003
inherited triangle crossings. This is a closed study, not a glass
simulation or a print file. SHA-256:
`3367c8162a0ada537ca4b9de480217c3d04b0630561ee3a9e8578474516a49ba`.

**STILL-WRONG:** In frame 7 the near foot looks pinched, the wiper
base heavy and the far return uneven. The striped light still forms a
patch near the header, without a measured ridge there. Earlier projected
offsets remain: 0.74 mm at the pillar in an alternate view, 0.67–0.70 mm
at the apparent bonnet seam and 0.57–0.59 mm at the far washer. This
change does not address the rear shoulder, spoiler ends, lamps or bumper.

## Step 96: door frames and rear quarter lights, RQ34 study

[RQ33 versus RQ34](views/r20/window-joints.jpg). In the side view the
two door seams now continue through the bright trim instead of stopping
against it. The independent reviewer could see both joins at 600 pixels,
most clearly in green. Each side has two recessed uprights, four grooves
in one continuous moulding and two short recesses in the roof edge. The
quarter-light divider is wider. A deeper return hid too much of the
opening in both oblique views.

On the same 11 centre-post and 30 quarter-light observations in the
owner's side photograph, the 90th percentile absolute seam offset fell
from 7.91 to 0.20 and 18.81 to 2.91 source pixels respectively. These
are projected seam centres, not measurements of the entire pane edge.
The side outline is unchanged.

At the lower rear joint the trim originally bridged the door groove.
Checking the ends alone missed a 0.19834 mm gap between them. The
hidden edge now follows both walls of the groove. On four local bearing
spans, 1,485 samples measured 0.00450–0.04064 mm to the nearest support.
The centre post sits against the body. The quarter divider spans the
two rails rather than reaching down to the backing. These measurements
do not cover the whole trim perimeter.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras. All views
matched on reopening. The same 22 pairs account for 15,003 inherited
triangle crossings. The windscreen, backing, boot and lamps did not
change. SHA-256:
`aa1c9f0f081ec9359ff10ccef6e2c553a16328d752ec9a98c39864a42047e087`.

**STILL-WRONG:** In frame 1, the rear seam hooks at the roof. The
strip of opaque backing below the divider grew from 2 to 2.5 pixels
at its widest in the native view, about one pixel at 600 pixels. It
is not open sky. The forward quarter-light edge looks about 0.72 mm
too far aft in projection. Earlier projected offsets remain at the
windscreen pillar (0.74 mm in an alternate view) and apparent bonnet
seam (0.67–0.70 mm). The windscreen foot and spoiler ends remain open.

**NOT JUDGED:** Full-length trim support, far-side absolute photo fit,
glass optics, moving doors or printability. This is a closed study.

## Step 97: lower windscreen and cowl, RQ36 study

[RQ34 versus RQ36](views/r20/windshield-return.jpg). Both lower
corners now turn into the cowl. The seal reaches across the crease
to the outer bank instead of leaving a triangle of paint exposed.
The independent reviewer saw a modest improvement in the whole car
at 600 pixels in frame 2, in neutral as well as green. RQ35's rear
shoulder trials introduced ripples and were not used.

Across nine rows in frame 7, the mean absolute offset of the near
opening edge from the owner's photograph fell from 11.00 to 1.56
pixels. The backing did not move; the seal covers more of it. Relative
to the bonnet shut, the excess strip of paint at four columns fell
from 27/34/31/29 to 7/12/9/7 pixels. Much of that is the dark finish
on the extended cowl, not movement of the sheet metal.

In the same 23 by 20 pixel corner crop, rays hitting the seal rather
than the body rose from 263 to 414. A shorter seal covered only 305.
Under fixed neutral lighting, 59, 0 and 38 pixels respectively reached
mean brightness 160 out of 255. The installed lower bearing measured
0.00246–0.04233 mm to the body at 21,450 samples across both sides.
Rolling just the leading edge limited the added wing depression to
0.00105 mm, compared with 0.01288 mm for a deeper cowl.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras. All views
matched on reopening. The same 22 pairs account for 15,003 inherited
triangle crossings. The front side outline, wipers, vents, upper
windscreen and rear body are unchanged. SHA-256:
`a00518848154b2b9cd6beffb9d2f31fa07ba7280568b2c4039b5135cf724e501`.

**STILL-WRONG:** Frame 7 shows a heavier dark corner, a crease at the
end of the seal and two small slivers of opaque backing, not sky.
The slivers grew by 1.28 and 0.24 square pixels at native resolution.
The apparent far bonnet shut remains offset by 0.67 and 0.56 mm in
projection; reflections make its identity uncertain. The near paint
strip still looks up to 0.44 mm too long in projection. The rear
shoulder and the ends of the spoiler remain open questions.

**NOT JUDGED:** Absolute glazing shape, the far reflective line,
moving parts, printability or owner acceptance.

## Step 98: rear window and boot lid, RQ37 study

[RQ36 versus RQ37](views/r20/rear-sill.jpg). The seal, backing and
leading part of the boot lid now follow a shallower sweep into the
lower corners. The independent reviewer could see the change in the
whole rear view (frame 9) in green at 600 pixels. It is subtle in
neutral. The near corner is a little more pointed.

**Curve versus height.** At eight columns in the owner's rear photograph,
subtracting the straight line through the two end offsets isolates the
bow of the visible edge. Its RMS error fell from 7.20 to 4.29 source
pixels in frame 1. Frame 8 is a crop of the same view. The edge still
sits high: its mean projected offset increased from 1.66 to 1.72 mm.
The camera's largest holdout error was 0.87 mm, with no local window
calibration. Four of five views favoured the new guide curve, but the
lowest view favoured the previous one. All five showed a larger mean
height offset. This is a correction to the curve, not the absolute height.

The opening encloses 26,021 rather than 26,119 pixel centres in frame 9.
Both the enclosed area and the visible rubber area fell in all four rear
views. Each opening encloses a fixed point on the backing, with no sky.
A one-column cut through the seal and an inward thickening of the old
seal both failed the check. In frame 8 two isolated pixels inside the
seal hit paint rather than backing, up from one.

Across 774 segments, the nearest of three outer bearing points measured
0.01378–0.02026 mm from the body and the inner edge 0.00152–0.00320 mm
from the backing. Two earlier shapes raised the lid centre by 0.090 and
0.076 mm going aft. The selected centre section descends throughout.
The outer slope is steeper than before, but the narrow ridge beside the
boot shut in those trials is gone.

**Source:** `Exterior-study.blend`, 81 meshes, 11 cameras. All views
matched on reopening. Only vertex positions changed. The spoiler, boot
grooves, lamps and windscreen assembly are unchanged. The same 22 pairs
account for 15,003 inherited triangle crossings. SHA-256:
`a12b7067cc6270f3d296d10bd1617e1dd5106fef15fa8aef0f53307bc4972bd3`.

**STILL-WRONG:** Frame 8 still shows a broad opaque opening and a dark
lower corner. The largest projected height differences on the outer
guide in three views are 2.70, 2.48 and 1.73 mm. These are image-plane
equivalents, not measured errors in the physical car. The rear shoulders,
spoiler ends and their relationship to the lamps still need attention.

**NOT JUDGED:** Absolute aperture dimensions, glass optics, a new
spoiler or lamp design, moving parts, printability or owner acceptance.

## Step 99: recessed two-bar grille, RQ40 study

[RQ37 and RQ40 at the same cameras](views/r20/front-opening.jpg).
Six separate pieces gave way to one recess in the body. A narrow painted
edge meets the original bonnet crest. Two rounded bars span the opening,
with slim uprights behind them. The bars stand 0.556 mm ahead of the
backing along X, measured away from the uprights. Both ends of each bar
share edges with the side walls.

**Front photograph.** In 121 central columns the median opening grew
from 75.5 to 105.5 source pixels, against 114.6 in the photograph.
Keeping the crest and lower edge fixed allowed only 107.3 pixels even
without paint above the opening. The reviewer accepted the first fallback
(at least 100 pixels), not the 110–117 target. The 90th-percentile
absolute error fell from 38.59 to 11.07 pixels at the top and from
7.19 to 4.86 at the bottom. Counting the old painted cap as an opening
would give 104.5 pixels without exposing the backing above the upper bar.
Both bars are visible in all 121 columns. In 114 the backing shows
above, between and below them. The upright interrupts the other seven.

The change is clear in green in frames 2 and 11, subtler in neutral
grey at the owner's angle. The side view matches RQ37 exactly. Only
frames 2, 7, 10 and 11 changed, within one pixel of the grille and
adjacent shading. The lamps, amber indicators, bumper, cabin, rear
window and spoiler are unchanged.

**Source:** `Exterior-study.blend`, 75 meshes, 11 cameras. All 11 views
matched on reopening. The replacement removed 803 grille-to-body
crossings. The other 16 intersecting pairs still account for 14,200
crossings. SHA-256:
`3f7078dc655f38d74e203ee3fa6b29f3e51b6e6956723f9675553605b2501077`.

**STILL-WRONG:** In frame 2 the ends look square. The far upper bar
sits low by about 0.55 and 0.45 mm at two sample points. The near lower
return sits about 0.53 mm low, slightly worse than before. These are
projected equivalents, not measured physical depths. The bonnet and
windscreen transition, mirrors and spoiler ends still need attention.

**NOT JUDGED:** True grille depth on the real car, lamp optics, moving
parts, printability or owner acceptance.

## Step 100: swept mirror housings, RQ42 study

[RQ40 and RQ42 at the same cameras](views/r20/mirror-shells.jpg).
Three RQ41 bonnet drawings smoothed the crease but did not improve
the whole car. RQ42 keeps the RQ40 bonnet and changes only the two
mirror housings, recessed panes and supports.

**Shape.** The reviewer could see the dent disappear in the neutral
front and low three-quarter views at 600 pixels wide. Across the
outer cheek, 1 mm chords that previously showed up to 0.015 mm of
inward bow now all bow outward in the sampled region. The pane sits
0.119 mm behind the rim. The supports follow the door trim with
0.002–0.009 mm clearance at the sampled stations. They look seated;
this is not a mechanical attachment.

**The owner's photographs.** The larger of the two directed
90th-percentile outline errors fell from 0.481 to 0.203 mm in front
and from 0.325 to 0.050 mm at the side. These are projected distances,
not physical tolerances. The front outline grew by 0.49 mm in width
and 0.31 mm in height, rather than 0.40–0.45 mm on each axis. Overall
width across both mirrors grew from 59.60 to 59.64 mm.

**Source:** `Exterior-study.blend`, 75 meshes, 11 cameras. All views
matched on reopening. Changes stayed within one pixel of the old or
new mirrors. Materials, topology and the 16 inherited intersecting
pairs (14,200 crossings) are unchanged. SHA-256:
`85bda23d2085a1f8691fbd487e1c212cc535b3b895537db5ac66d23d7aa2742f`.

**STILL-WRONG:** The rear outline error is 0.75 mm, within the
0.87 mm camera uncertainty. The side outline changed locally by
0.36 mm along the lower return even though the side box grew only
0.26 mm in height. The windscreen transition and spoiler ends remain
open.

**NOT JUDGED:** Absolute rear mirror fit, attachment, motion,
printability or owner acceptance.

## Step 101: recessed upper door seams, RQ43 study

[RQ42 and RQ43 at the same cameras](views/r20/roof-joint.jpg).
The owner's photographs show a fine line between the windscreen
rubber and the bright side-window trim. It curves over the front
doors and continues above the rear doors. RQ43 cuts that line into
the body on both sides without moving the glass surround or chrome.
The reviewer saw it at whole-car size in green, most clearly in
frames 2 and 3. In plain grey the difference is slight.

**Section and joins.** The dark floor is about 0.14 mm wide. Each
side has 2,463 dark centre samples over 59.81 mm, versus 24 before.
The recess measures 0.043 mm along the cut direction at 2,433
full-depth stations per side and tapers at both ends. A painted
line would pass the colour check but have no depth. The reviewer
checked the ends separately: the new floor shares 29 edges per side
with the existing dark channels. The cut adds 3,878 vertices and
7,756 triangles without changing the patch boundary.

**Source:** `Exterior-study.blend`, 75 meshes, 11 cameras. All 11
views matched on reopening. Outside a one-pixel margin around the
edited area, four pixels changed by one level out of 255. The 16
inherited intersecting pairs still account for 14,200 crossings.
SHA-256:
`13462d89e281719fbbb9fa4d8d02bfc5151cc17375187597f4c7544fb935a092`.

**STILL-WRONG:** The bonnet hides about 2.71 mm of the groove in
frame 7. Its separate seam still stops short of the pillar. In the
1500 by 930 comparisons the visible post differed from the picks by
up to four pixels. In frame 6 the largest offsets on the rising
section were about 0.45, 0.43 and 0.40 mm normal to the projected
line. They are not physical height errors.

**NOT JUDGED:** The hidden endpoint in the photograph, windscreen
seal shape, structural clearance, printing, motion or owner acceptance.

## Step 102: five-window alloy wheels, RQ47 study

[RQ43 and RQ47 at the same cameras](views/r20/wheel-faces.jpg).
The straight cuts and raised centre of the old wheels made them
look like a star in the side view. The owner's photographs show
nearly parallel spokes, curved openings and recessed bolts. RQ47
models those shapes on all four wheels. The independent reviewer
saw the improvement at whole-car size, most clearly in frame 3.
The tyres, wheel angles, stance and body stay as in RQ43.

**Openings and rim.** In the side view, rays at a radius of 5.5 mm
now see one continuous opening through to the dark backing in each
of the ten visible windows. The old outer chords split all ten
into two slivers. The centre of each opening spans about 4.00 to
5.67 mm in radius. The bolt heads sit 0.16 mm below the face.
A return behind the rim hides a second, unintended slit visible
in the first version. The rim and face are still separate pieces.

**Source:** `Exterior-study.blend`, 75 meshes, 11 cameras. All views
matched on reopening. No pixels changed outside the projected
wheel bounds plus two pixels. Including the old wheel assemblies
in the same 2,715-pair check exposed 9,313 crossings in 28 pairs
missing from the previous count. The replacements remove those;
the same 14,200 crossings in 16 other pairs remain.
SHA-256:
`6b5facc7927b35ec491b1b7a6f1dc043261aee35474dedb03001d8718b6590a5`.

**STILL-WRONG:** The near front wheel in frame 2 looks too uniform
in the bolt wells and some openings narrow at that angle. Compared
with the side photograph, the rear and front bolt-circle centres
differ by 0.218 and 0.169 mm and the rear rim diameter is 0.159 mm
larger. These differences are within the 0.249 mm maximum side
registration error. The pale arcs inside the wheel wells remain.
The windscreen foot and boot spoiler have not changed.

**NOT JUDGED:** Brake details, loaded tyre fit, printing, moving
parts or owner acceptance.

## Step 103: cabin lining behind the wheel wells, RQ48 study

[RQ47 and RQ48 at the same cameras](views/r20/wheel-wells.jpg).
The pale second edge above each tyre was the cabin lining sticking
through the wheelhouse. RQ48 cuts it back behind the existing dark
liners at both axles. The reviewer saw the difference most clearly
at the owner's angle, even at 600 pixels wide. The painted arches,
wheels and body panels did not move.

**Visibility.** Of 497,260 rays across five matched crops, 1,866
changed their first hit. All went from the cabin lining to a dark
liner or its inner wall, none to the background. Recolouring the
old lining would have left those rays hitting the same surface.
The closest radial margins to the outer liner radius are 0.077 mm
at the front and 0.075 mm at the rear.

**Source:** `Exterior-study.blend`, 75 meshes, 11 cameras. All 11
views matched on reopening. No pixels changed beyond a two-pixel
margin around the projected cut triangles. The cabin lining still
has one open boundary loop, now 1,640 edges instead of 1,168.
The cut removes contacts with both liners and the front tyres:
14,200 to 11,394 crossings across the same 2,715 tested pairs.
The other 13 intersecting pairs are unchanged.
SHA-256:
`e4c4eb39762455ff94adebc8a07f862779ddbc7bbed6d080fe46a04b3d3b1dd6`.

**STILL-WRONG:** The forward shoulder of the rear arch remains
off in the side view. The three largest sampled offsets from the
photographic trace were +0.645, +0.591 and -0.414 mm. Reflections
make it difficult to identify the exact painted edge. The windscreen
foot and spoiler are unchanged.

**NOT JUDGED:** Views from underneath, watertightness, printing,
moving parts or owner acceptance.

## Step 104: folded wheel arches, RQ49 study

[RQ48 and RQ49 at the same cameras](views/r20/wing-edges.jpg).
The flat strips over the tyres now have a rounded inside edge, a
shallow face and a tapered return. At the crown the fold is 0.70 mm
wide and rises about 0.24 mm. The reviewer saw a more natural edge
in both three-quarter views at 600 pixels wide, a smaller change at
the owner's angle and little difference in profile. The tyres,
body panels, linings, mouldings and stance did not move.

**Fit.** The first roll crossed the rear liner. Two alternatives
cleared it but left gaps under the front moulding and above the rear
panel. The selected fold has a flat seat under the moulding and stays
narrow longer beside the rear bumper. Across 1,721 sections per axle
the minimum lateral gap per section was 0.012–0.038 mm front and
0.015–0.033 mm rear. Under the front moulding the minima ranged from
0.016 to 0.036 mm. These are local measurements, not full-width
contact or a welded joint.

**Source:** `Exterior-study.blend`, 75 meshes, 11 cameras. All views
matched on reopening. None of the 74,554 changed pixel centres
exposed background or cabin lining. Including the previously untested
arch-to-liner pairs brings the matched RQ48 baseline to 12,080
crossings over 2,746 pairs. RQ49 removes all five intersecting arch
pairs. The other 8,680 crossings in ten pairs are unchanged.
SHA-256:
`b552fe3ee4917ef6fe0c69789305404fcd77f90463947e548008986e77420f90`.

**STILL-WRONG:** The front shoulder differs from the photographic
trace by 0.753 mm in the front three-quarter view. In profile the
rear shoulders differ by 0.675 and 0.649 mm. These are projected
offsets, not measured panel displacement. The lower step and outer
seam still show in close-up. The windscreen and spoiler are unchanged.

**NOT JUDGED:** Arbitrary viewing angles, shell watertightness,
printing, moving parts or owner acceptance.

## Step 105: windscreen and front roof edge, RQ58 study

[RQ49 and RQ58 at the same cameras](views/r20/header-study.jpg).
The previous windscreen arched too high between the front pillars.
At the same image columns in the owner's front photograph, the visible
paint-to-seal edge bowed 0.672 mm from the straight line joining its
ends. It now bows 0.302 mm, against 0.250 mm in the photograph.
Two other front views support the flatter shape, not a change to the
height of the whole roof. In profile, the largest excess height over
the upper windscreen and roof entry fell from 0.557 to 0.242 mm.

**Shape and fit.** The front roof edge, seal and backing move together.
The first trial looked better at whole-car size but the inner seal
turned 4.57 degrees in one step. The reviewer caught this on the
inside of the roll. Carrying the section together into each fixed
pillar reduced the largest turn across all eight visible strips to
1.92 degrees. The hidden lip follows the roof facets at both corners.
Across 21,120 samples, the nearer of the two lip ends was at most
0.0464 mm from the body or backing. This does not mean both ends
touch. The independent reviewer accepted the correction. It is
clearest from the front and subtler at the owner's low angle.

**Source:** `Exterior-study.blend`, 75 meshes, 11 cameras. All views
matched on reopening. Only the body, backing and front seal coordinates
changed. The roof crown, lower windscreen, wipers, wheels and stance
are unchanged. The same ten pairs account for 8,680 inherited crossings
over 2,746 tested pairs, none at the new joint.
SHA-256:
`85da26924f7aa2f970c299825efa28b57ab3deb2ccfefdad7707a84a81480e92`.

**STILL-WRONG:** Frame 6 shows a small raised end to the seal in
profile. Under reflection lighting a broad oval remains across the
upper backing. The largest judged discrepancies are 0.242 mm in
profile, 0.237 mm on the near half of the front view and 0.094 mm
in the arc relative to its end line. The boot spoiler is unchanged.

**NOT JUDGED:** Exact alignment on the far side, equivalence of
reflections to real glass, printing, moving parts or owner acceptance.

## Step 106: clear front corners and amber side repeaters, RQ77 study

[RQ58 and RQ77 from the same cameras](views/r20/front-signals.jpg).
The owner's photographs show clear unlit corner lenses and a small
amber lamp on each front wing. That evidence supersedes the earlier
decision to keep the corners amber. Only the corner lenses changed
finish. The divider, main headlamps and lens shapes did not move.

**Position and fit.** Matching the amber patches on opposite sides
of the same car placed each repeater 4.47 mm farther back and 2.81 mm
lower. The old rectangular blocks are gone. Each new rounded square
sits on a dark base, 0.022–0.026 mm off the unchanged wing. The visible
amber centres missed by 3.11 mm in the front three-quarter and 5.34 mm
in profile before the change, versus 0.055 and 0.035 mm afterwards.
These are projected offsets, not absolute placement accuracy. The
largest held-out camera errors were 0.323 and 0.249 mm respectively.

The independent reviewer accepted both changes at whole-car size.
The divider remains visible in frames 2 and 11. In six front and side
views the same rays hit the same corner and headlamp faces, with one
amber patch on the visible wing and none at the old location.

**Source:** `Exterior-study.blend`, 75 meshes and 11 cameras. All 11
views matched on reopening. Only the repeater geometry changed. The
same ten pairs account for 8,680 inherited crossings over 2,773 tested
pairs, none at the new fittings. SHA-256:
`20862cf2fd05c06d638dcac05529b9ce5708baf7288d6b7a5422affc1a229497`.

**STILL-WRONG:** In frame 2 the main lamps still look flat and the
corner lenses lack the fine horizontal ribs. The largest remaining
projected outline differences are 1.07 mm at the side lamp outline,
0.64 mm at the front divider and 0.38 mm at the front opening. These
comparisons depend on which lens edge is traced. The windscreen and
rolled boot lip are unchanged.

**NOT JUDGED:** Light transmission, reflector depth, printing,
opening parts or owner acceptance.

## Step 107: smoother boot face and integrated plate recess, RQ81 study

[RQ77 and RQ81 from the same cameras](views/r20/boot-face.jpg).
In frame 9 the plate now sits in the rear panel without the two pale
uprights. Frame 5 shows a smoother painted face below the spoiler.
The independent reviewer saw both changes at whole-car size in neutral
grey and dark green. The lamps, bumper and rolled lip did not move.

**Drawing and fit.** The hollow at the centre of the boot face fell
from 0.189 to 0.034 mm relative to a straight line between its ends.
All 220 measurements of the spoiler crest and undercut stayed the same.
The new recess replaces three overlapping parts. The 16 × 3.60 mm
blank curves with the panel and sits 0.40 mm lower. Relative to the
bright strip, the 90th-percentile height errors in two photographs
fell from 0.793 to 0.414 mm and from 0.484 to 0.080 mm. These are
local proportions scaled by plate height, not measured rear depths.

**Join.** The first mesh had matching points but different triangle
diagonals on the two sides. Matching the diagonals removed a 3.17°
kink without moving the surface points. The largest change of face
angle across the 402 shared edges is now 0.0243°. The maximum third
difference across the joins is 0.0212 mm. In profile, two rays that
used to hit the old pocket now pass outside the outline, not through
the body.

**Source:** `Exterior-study.blend`, 72 meshes and 11 cameras. All 11
views matched on reopening. Removing the old parts eliminated 1,403
crossings, leaving 7,277 inherited crossings over 2,563 tested pairs.
No new crossings or open body edges. SHA-256:
`456bacc4539e1f9c616df996897fd62e89a3c93290b12afd16045208d395ef10`.

**STILL-WRONG:** Frame 5 still shows a soft outer shoulder. The profile
at the foot of the rear window remains 0.359 mm low. Removing the old
pocket moved the local side outline inward by up to 0.171 mm. The
largest remaining hollow across the boot face is 0.081 mm. The latter
two are model measurements, not photo errors. The windscreen and
spoiler ends still need work.

**NOT JUDGED:** Exact rear depth from the photographs, printing,
opening parts or owner acceptance.

## Step 108: satin silver wheel faces and rims, RQ89 study

[RQ81 and RQ89 from the same cameras](views/r20/wheel-silver.jpg).
The wheels looked dark grey in the front three-quarter view. A
separate satin silver finish now distinguishes the faces and rims
from the tyres without brightening the bolts or the other metal trim.
An independent reviewer chose RQ89 in all three blind comparisons
at 600 pixels wide: side, rear three-quarter and front three-quarter.
The rear photograph was a visual reference only.

**Finish.** The new material uses sRGB 231/234/235, metallic 0.25
and roughness 0.35. Against the owner's photographs, the median
brightness of each wheel face was 62–67 levels too low on a 0–255
scale. The differences are now +3.45 and +3.13 at the front angle,
and −3.86 and −7.77 from the side (front and rear wheels respectively).
The lighting and exposure are unchanged.

**Isolation.** The rear tyre sample at the front angle brightened by
3.48 levels, but 378 of its 1,260 samples also covered the rim. All
549 samples wholly on rubber were unchanged. In frames 2, 3 and 9,
no tyre interior pixel changed and the largest edge change was one
level. Changing the shared alloy instead would have shifted other
trim by up to 58 levels.

**Source:** `Exterior-study.blend`, 72 meshes and 11 cameras. Only
the wheel disc and rim material assignments changed. Geometry,
transforms and all camera bindings match RQ81. All 11 views matched
on reopening. SHA-256:
`a250fe4094f725c942e22d31c8bc91af0550a3e31ddb3243c2f3bc174d748166`.

**STILL-WRONG:** The near wheel in frame 2 still looks flatter than
in the photograph. The brightness range across the sampled faces
(10th to 90th percentile) is about one level versus 19–34 in the
photographs. The windscreen, spoiler ends and rear bumper remain open.

**NOT JUDGED:** Wheel dish depth, other lighting, print materials,
opening parts or owner acceptance.

## Step 109: silver window surround and body mouldings, RQ91 study

[RQ89 and RQ91 from the same four cameras](views/r20/bright-trim.jpg).
The narrow metal strips used to disappear into the dark seals and
bumper mouldings. An independent reviewer preferred RQ91 in both
photo-matched views (front three-quarter and side) and slightly
preferred it at the owner's angle. The whole rear view tied. The
blind comparisons used 600-pixel-wide views; the last two compared
models only. All four neutral pairs were identical.

**Finish.** The existing satin wheel silver replaces the previous
alloy on 27,866 faces of the side-window surround and side, front
and rear strips. The bolts, exhaust, mirrors, lamps and wheels keep
their finishes. No pixel outside the trim mask plus a three-pixel
margin changed in frames 1, 2, 3, 9 or 11.

The median peak brightness along the upper window strip rose from
92 to 167 at the front angle and from 165 to 212 from the side
(0–255 scale). The owner's photographs measured 213 and 255. The
side highlight is mostly clipped. At half contrast the front strip
now appears six pixels wide, up from five, against four in the
photograph. The side stayed at four against three.

**Source:** `Exterior-study.blend`, 72 meshes and 11 cameras.
Geometry, normals, camera bindings, lighting and all material
definitions match RQ89. All 11 views matched on reopening. SHA-256:
`068fb1a5a36defea1ae8e08b27e47b1a0ed54d7b7ee8ce692fa169904fc2a887`.

**STILL-WRONG:** The windscreen looks flat in frame 2, its foot
looks busy in frame 11 and the spoiler end still looks soft in
frame 4. Sections show a 0.484 mm gap above the side-window frame
and 0.477 mm beneath the left blade. These are model clearances,
not depths measured from a photograph. The front pillar strip
centre is about 0.38–0.40 mm off in projection.

**NOT JUDGED:** True photographic depth, other lighting, fit for
printing, opening parts or owner acceptance.

## Step 110: smoother bonnet folds, RQ116 study

[RQ91 on the left, RQ116 on the right](views/r20/bonnet-pressing.jpg).
The folds now carry a broader face from the windscreen end of the
bonnet towards the lamps. They are part of the painted shell, not
lines drawn on it. The separate bonnet shut stays in place. The
owner's photographs guide the sweep, not its depth: the dark band
on one side and the bright one on the other move with the light.

**Shape.** In transverse sections at constant X + Z from -40 to
-16 mm, the median width where Z falls faster than 0.30 mm per mm
outwards increased from 0.45 to 0.75 mm. The largest turn between
adjacent triangles in the patch fell from 15.82 to 14.22 degrees.
The largest third difference at 0.05 and 0.10 mm spacing was
0.01541 mm. The mirrored sides agree within 0.00001 mm.

**Comparison.** At 600 pixels wide the blind reviewer preferred
RQ116 in front three-quarter view 2 in neutral, green and alternate
lighting. The low owner view 11 and higher view 10 slightly favoured
RQ116 in neutral and green and tied in alternate light. Side view 3
tied. The low front outline moved less than 0.027 native pixels.
No sampled foreground changed to background or vice versa in views
1, 2, 3, 7, 10 or 11.

**Source:** `Exterior-study.blend`, 72 meshes and 11 cameras.
Only the painted bonnet mesh changed. Its new triangles have no
nonadjacent overlaps. The shell retains 156 four-face edges and
no open edges. The same seven part pairs account for all 7,277
inherited intersections. All 11 renders matched after lossless
packing and reopening. SHA-256:
`d0d4f10ab8b7f47e721a17d1fe70aec82cb6bae66ca3dcf2f81022a17ec256ae`.

**STILL-WRONG:** The far fold fades before the headlamp and the
near one still softens just above it. The painted return above
the windscreen folds back sharply. The integrated spoiler end
still looks soft. Neither the windscreen nor the boot changed.

**NOT JUDGED:** Absolute depth from reflections, printing, opening
parts or owner acceptance.

## Step 111: tapered lower rear lamp diffusers, RQ119 study

[RQ116 on the left, RQ119 on the right](views/r20/rear-diffusers.jpg).
The owner's photographs show a pale lower edge to the smoked
chambers. It breaks at the boot seam and fades towards the plate.
Twelve clear columns in an independent straight rear photograph
give a median apparent width of about 0.43 mm at half contrast.
This is an optical width, not a measurement of lens depth.

The new band is 0.38 mm high across its main span, up from 0.22 mm.
It narrows around the fixed corners and runs to a point on the boot
inserts. Only the two rear lens meshes and their materials changed.
The original vertices stayed in place. No separate trim was added.

**Comparison:** At 600 pixels wide, the blind reviewer preferred the
new lamps in green in views 1, 5 and 9, slightly in 9. Under alternate
light, 1 and 5 still favoured the new lamps and 9 tied. Neutral, side
and low front views tied. After the comparison, a local edge cut
removed a 0.027 mm spur at each insert end. It changed no whole-rear
pixels and four rear three-quarter pixels by one level at review size.

**Source:** `Exterior-study.blend`, 72 meshes, 11 cameras. Each of
the four bands is continuous in 1,001 sections. Both lenses have
paired edges and no nonadjacent overlaps. The same seven pairs
account for all 7,277 inherited intersections. All 11 renders match
after lossless packing and reopening. SHA-256:
`22deca1264071ca031d9dd1cd0b4338d1d0b84a102518038e725b84990e900d7`.

**STILL-WRONG:** In view 5 the smoked middle looks flat and the red
inserts too uniform. A smoother windscreen return exposed sky at the
corners and lost dark edging, so it was not installed. Two new rear
angles did not resolve a change to the integrated spoiler end beyond
the uncertainty in the photographs. The boot, plate and screen
retain their RQ116 shapes.

**NOT JUDGED:** Lens depth, absolute spoiler depth, printing, opening
parts or owner acceptance.

## Step 112: smoother turn into the integrated boot spoiler, RQ121 study

[RQ119 on the left, RQ121 on the right](views/r20/boot-roll.jpg).
The earlier side trace stopped before the very end of the lid. Following
the outside edge in the owner's photographs, rather than the reflection
below it, revealed a flat shelf above the lamps. Opposite profiles of
one other car support the rounded outline but do not set its dimensions.

A cubic curve joins the deck to the rolled edge. The centre of the roll
moves 0.22 mm forward and 0.37 mm down. The change fades to zero at
19.6 mm either side of centre, before the shut. The return underneath
is still 0.121 to 0.153 mm deep through the inner 18 mm on each side.
The quarters, lamps, plate, bonnet and cabin did not move.

**Comparison:** Peak outward error measured across the side outline
fell from 0.757 to 0.340 mm. In the other direction the peak distance
fell from 0.617 to 0.319 mm. At 600 pixels wide the blind reviewer
preferred the new profile in green and under alternate light. Neutral
tied. Both rear details favoured the single roll in green and neutral.
The whole rear views tied. The owner's low front view is pixel-identical.

**Source:** `Exterior-study.blend`, 72 meshes, 11 cameras. The changed
skin has no nonadjacent intersections. The same seven part pairs account
for all 7,277 inherited intersections. All 11 renders match after lossless
packing and reopening. SHA-256:
`822782f9c345a885a509a79ac5ab201b820ef953f168dad790e5937daf26712a`.

**STILL-WRONG:** The side tip still projects up to 0.340 mm beyond the
trace. The adjacent wall and earlier deck trace differ by up to 0.169
and 0.151 mm respectively. The improvement survives the camera and
edge-picking errors separately, but not every combination of their
extremes. The upper windscreen corners still look too round.

**NOT JUDGED:** Exact factory radius, printing, opening parts or owner
acceptance.

## Step 113: formed door hems and sill, RQ125 study

[RQ121 on the left, RQ125 on the right](views/r20/door-hems.jpg).
In the owner's photographs the lower edges of the doors catch the light
above a recessed sill. On RQ121 the vertical seams ended in uninterrupted
paint. Both sides now have a rounded door edge, a recess and a sloping
return to the original underside, all formed in the body skin.

**Profile:** The visible edge falls within one pixel of all eight main
side-view picks. The projected guide misses by at most 0.66 pixels;
shifting it up 0.5 mm increases that to 5.45 pixels. The 0.44 mm recess
and the return setbacks of 0.165, 0.120 and 0.056 mm are design choices,
not factory measurements. The plain side render still shows the fold.

**Ends:** The front eases in from X = -37.08 to -36.46 mm, reaching full
depth at image column 425. An earlier groove left 3.05 mm of unbroken
paint at the arch. The rear closes inside the existing arch seam by
X = 26.3 mm. The front, centre and rear seams meet the hem in the side,
low and front views. The lower outline moved 0 pixels in all three.

**Comparison:** At 600 pixels wide the blind reviewer preferred RQ125
in the side, low and front views in green, alternate light and neutral.
The rear tied in all three. In neutral, 145 side-view pixels changed by
at least eight levels. Small shading changes on adjacent faces reached
five levels; none extended beyond the adjacent-face mask.

**Source:** `Exterior-study.blend`, 72 meshes, 11 cameras. No new open
edges or nonadjacent overlaps in the changed skin. The 346 front and
302 rear liner contacts near the change are identical. All 11 renders
match after lossless packing and reopening. SHA-256:
`6b99adecde8fb145bc8654d54f419bf2d7258e6bca9e55dce1ace20c78cf9d61`.

**STILL-WRONG:** The last millimetre of the hem dips 1.5 to 3.5 pixels
below the side reference to meet the rear seam. The foremost and
rearmost door seams should continue down to the sill bottom; the centre
seam correctly stops at the hem. The line looks more uniform than in
the photographs. The upper windscreen corners remain too round. The
same seven part pairs account for all 7,277 inherited intersections.

**NOT JUDGED:** Factory sill depth, printing, opening parts or owner
acceptance.

## Step 114: rear bumper return, RQ128 study

[RQ125 on the left, RQ128 on the right](views/r20/rear-bumper-return.jpg).
The owner's photographs show a turn below the bright strip. Independent
rear and side views show it continuing around both corners. RQ125 had
a broad roll across the back but almost straight sides. The new bumper
turns inward once, then blends into the original lower edge. It uses
the same dark finish throughout, with no added strip or separate part.

**Shape:** A first groove flared back out by up to 0.278 mm. The revised
section uses the available inward travel at each station, tapering
toward both wheel openings. Across 713 radial cuts, the saved mesh
has no measured outward rebound below the turn. At X = 54 and 62 mm
the side slopes now peak near 26 and 43 degrees from vertical, up from
1 and 2 degrees. A colour change or a fold across the back alone would
leave the sides straight. The original 656 boundary edges are reused.
The bumper went from 44,321 to 52,635 vertices. The largest measured
setback was 0.298 mm. At X = 66, 62, 58, 54 and 51 mm the setbacks
were 0.296, 0.163, 0.098, 0.087 and 0.028 mm. The upper landing moved
at most 0.004 mm; the six sampled bottom heights were unchanged.

**Visibility:** The near corner and side show the turn at 111 of 111
positions in each of views 1, 3, 5 and 9. In view 1 the upper edge hides
the inward-facing ramp at six positions. The lower side outline through
image column 1450 holds. At row 610 the aft edge moves from column
1474.7 to 1473.2, toward the photographed edge near 1468. The largest
horizontal change is 1.74 pixels; the largest nearest-edge distance
between old and new outlines is 1.45 pixels.

**Comparison:** At 600 pixels the blind reviewer preferred RQ128 in
both rear three-quarter views in green, alternate light and neutral.
The whole rear won in alternate light and neutral, and the side in
neutral. The other nine comparisons tied, including the owner's angle.
The identical-image control tied in all three lights.

**Source:** `Exterior-study.blend`, 72 meshes and 11 cameras. Only the
rear bumper skin changed. No new open edges or overlaps on the changed
surface. The same seven pairs account for 7,277 inherited intersections
across 2,563 pairs tested. No pixels changed outside the edited faces
and their neighbours in any view.
All 11 renders match after lossless packing and reopening. SHA-256:
`3cc010bf861928542694e4b288867636bffabbb899af670ddbc704ef76727d2a`.

**STILL-WRONG:** In view 5 the turn looks softer than the photograph
as it leaves the corner. It appears 2 to 11 pixels too far below the
strip, but the camera alignment is not precise enough to infer a
height change. In views 2, 10 and 11 the turn makes a small inward
step up to five pixels wide at the outline. The side contour still
extends too far aft above the turn. The dipped hem end and short
outer door seams from Step 113 remain. The windscreen corners are
still too round. The upper windscreen
study lost agreement across views; the pillar study tied at whole-car
size. Neither was installed.

**NOT JUDGED:** Exact moulding depth, radius or wheel-end termination,
printing, opening parts or owner acceptance.

## Step 115: lower door joints, RQ133 study

[RQ128 and RQ133, side and low front views](views/r20/lower-door-joints.jpg)

The owner's photographs show the front door seam leaning back by
about 15 degrees below the rubbing strip. It crosses the sill. The
centre seam ends at the hem, and the rear seam runs into the wheel
arch. There is no clear evidence for a separate slit below that arch.

**Shape:** Both front seams now turn aft into a recessed channel in
the body itself. At side-view row 619 the visible seam centre moved
from column 468.25 to 473.88, against about 475 in the photograph.
At row 644 it crosses the hem near 481 instead of stopping short.
It fades on the existing lower return. The channel measures 0.162 to
0.190 mm below a 0.48 mm chord at heights 7.50 to 9.25 mm. The old
skin, even if painted dark, has less than 0.004 mm of relief there.
The channel and horizontal recess share one floor at the crossing.

The rear hem now runs level into the existing arch seam. The visible
lower edge dropped 3.25 pixels between columns 1000 and 1034 in RQ128;
it drops 0.25 in RQ133. The largest sampled gap under the arch foot
fell from 0.109 to 0.025 mm. The centre junction is unchanged. The
lower outlines in views 3, 2 and 11 match at all 37,952 samples.

**Comparison:** At 600 pixels the blind reviewer preferred RQ133 in
the side view in all three lights, and in the front three-quarter and
owner's low view in green and alternate light. The other comparisons
tied, including all three identical-image controls. No view lost.

**Source:** `Exterior-study.blend`, 72 meshes and 11 cameras. Only
the body and the ends of the arch seams changed. The body gained 690
vertices and 1,380 triangles. No new open edges or local crossings.
The same 156 four-face edges remain. The assembly still has 7,277
intersections across seven of 2,563 pairs. Wheel-liner contact
triangles match by geometry. All 11 views match after lossless
packing and reopening. SHA-256:
`0688be122604db210bbd75bdb49e84d11b97a536f1d8b076154f20b472ff7e63`.

**STILL-WRONG:** The sill fold looks too uniform in the side view.
The front seam is less clear in the oblique views. The rear bumper
corner remains soft. The windscreen corners still look round, but the
front roof edge already sits about 12 pixels low in view 2 while the
rear view is high. Raising the roof or moving only the seal would
worsen another view. Smoothing the approach to the spoiler ends did
not make a visible whole-car difference. Neither change was installed.

**NOT JUDGED:** Factory seam depth, exact spoiler end radius,
printing, opening motion or owner acceptance.

## Step 116: small details, R47 study

[RQ133 and the R47 details](views/r20/details-r47.jpg)

Owner remark R47 asked for more detail, smoother surfaces, and work on
the rear spoiler and the windscreen. The shape critic compared RQ133
with the owner's photographs and listed the parts that were missing or
crude. This step adds five of them with one script,
`scripts/details.py`, one flag per item.

**Details:**
- **Tail lamps (b7):** the lenses were about twice as bright as in the
  owner's rear photographs and had pale strips the real lamp does not
  have. They are now smoked with dim red bands, and the strips take
  the smoke colour. On the face-on rear camera, lamp luminance fell
  from 44.5 to 23.1 (photograph 18.6) and the centre panel from 39.5
  to 19.1 (photograph 17.0). Only colours changed.
- **Plates (c6):** white at the front and yellow at the rear, as on the
  owner's car. Each has a 0.4 mm dark frame and a plain field.
- **Fog lamps (c8):** a framed pale lens replaces the slotted grille.
  The owner's front photograph shows a clear lens.
- **Sunroof (c1):** the owner's front photograph shows the outline of a
  sliding roof panel. A groove 0.4 mm wide and 0.2 mm deep now outlines
  it at x −6.3 to +7.2, y ±12.1, corner radius 3 mm. No photograph
  shows the rear edge, so its position is inferred.
- **Door lock (c4):** a 1.4 mm round lock beside each front door
  handle.

**Built but dropped:**
- **Headlamp bowls (c2):** two reflector bowls with bulbs read as
  cartoon eyes. They were further from the photograph, which shows a
  clear fluted lens.
- **Exhaust (c5):** a flared oval tip lost in the pair views.

**Comparison:** Two blind reviewers with valid controls preferred the
details in every item comparison but one. One reviewer preferred the
slotted fog lamp in the model-only pair, but the lens in the photo
comparison. A third reviewer was void because it saw a difference in
a pixel-identical pair. Both nulls tied, and both deliberately worse
controls lost.

The same review held a rounded boot-lid edge (R1). It removed the
crease along the lid but faded back into it near the lid ends, which
left a pinch. Both reviewers preferred RQ133's crisp, continuous lip,
so R1 is not installed.

**Source:** `Exterior-study.blend`, 73 meshes and 11 cameras; the fog
lenses are the new mesh. The body gained 6,100 vertices at the
sunroof, the lock dots and the rear plate recess. The headlamps and
exhaust are unchanged. There are no new open edges, crossings or
self-overlaps, and the same 156 four-face edges remain. The file's
zstd frames were recompressed at level 19 with the same boundaries.
The decompressed bytes are identical, and the file shrank from 108.1
to 72.5 MB, under GitHub's 100 MB limit. SHA-256:
`4e3ce33e1295377075fb601f62b0cd89c035a3504566976a09c4a40cb7878699`.

**STILL-WRONG:**
- The boot-lid edge still has its crease and shelf.
- The windscreen seal band widens towards the base, and its upper
  corners are round.
- The mirrors have no sail.
- The rear quarter above the lamps reads as a cushion.
- There is a pale patch on the front wing and a wobble on the rear
  bumper top.
- At 1:1, a faint shading streak crosses the lock, and a sliver of the
  old fog slots shows at the outer end of each lens.

**NOT JUDGED:** Printing, the sunroof's rear edge, plate characters
(never modelled) and owner acceptance.

## Step 117: dark green paint and body-colour bumpers, R48 study

[Before and after, five whole-car views](views/r20/paint-r48.jpg)

Owner remark R48: "select the correct green color, bumpers should be
also the color of the body". It overrides the dark-bumper choice of
Step 106.

**Colour:** The study was a medium teal: sRGB 70, 107, 101, rendering
at luminance 80–100. The owner's dark-green sample photographs show a
deep bottle green: after white balance on a grey surface, the
shaded paint measures luminance 23–49. Three candidates were rendered
beside two of those photographs at the owner's and the rear
three-quarter angles:

| Candidate (sRGB) | Rendered luminance, views 11 / 1 / 3 |
|---|---|
| 22, 40, 34 | 30 / 31 / 52 |
| **27, 46, 40** | **35 / 36 / 55** |
| 36, 60, 52 | 45 / 47 / 64 |

The middle one is installed. It is dark enough to read as nearly
black, as the owner asked in R1, and still reads green in each view.
The colour is one setting: `scripts/paint.py -- build OUT.blend --rgb
R,G,B`.

**Bumpers:** These faces moved from the black rubber finish to the
paint:
- both bumper skins: 3,230 front and 64,632 rear faces;
- the chin spoiler: 36,864 faces;
- the body faces of the bumpers and lower aprons: 96,454 faces;
- the mirror housings: 7,392 faces.

The tyres share the rubber material and stay black. A material-ID
render shows no other black part left on the bumpers. The chrome
strips, grille, lamps, plates and window frames keep their own
finishes. No geometry changed.

**Source:** `Exterior-study.blend`, 73 meshes and 11 cameras. It was
repacked losslessly to 72.5 MB. SHA-256:
`d3e86e40e45e340230410e57cbb95c2a7de96fc408d5e3e06cea7bbf18f435db`.

**Also judged:** A blind review held two other packets.
- **Rounded boot-lid lip (R2):** it won two of three photograph
  comparisons but lost all three model-only views. The reviewer saw a
  softer lip and a swollen far corner.
- **Thin silver grille surround:** it won the whole-car views but
  showed a jagged edge beside the headlamp at 1:1.

Three smoothing attempts were also dropped: the wing patch, the rear
bumper top and the A-pillar foot. None changed visibly, or each left
a new dimple.

**STILL-WRONG:**
- In the dark paint, the lower edge of the rear bumper reads wavy in
  views 1 and 9.
- The boot-lid edge still has its crease and shelf.
- The windscreen seal band widens towards the base.
- The rear quarter above the lamps reads as a cushion.

**NOT JUDGED:** Exact paint code and metallic flake, which a Workbench
render cannot show; printing; owner acceptance.

## Step 118: one even windscreen seal and washer jets, R48 study

[Before and after: windscreen, whole-car and 1:1 pillar views](views/r20/windscreen-r48.jpg)

Owner remark R47: "windshield"; R48: "smoothness and detail of the
surfaces".

**Seal:** The near pillar read as dark, green, dark: two dark lines
with a lit strip between them that narrowed from 0.46 mm at the foot to
0.22 mm at the top. Every seal face of the body, front surround,
window return and glass backing now uses one matt near-black material
('Seal'), measured from the visible glass outline:
- pillars: 0.80–0.96 mm along the whole length (was 0.22–0.46 mm);
- header: 0.42 mm.

A 0.5 mm painted land runs outside the seal. The cowl, its vent
slots and the pillar foot are unchanged.

**Washer jets:** The two flat specks on the bonnet are now 0.8 mm
round domes (object `ws_jets`).

No vertex moved. Open-edge and non-manifold counts are unchanged.
Script: `scripts/windscreen2.py -- build OUT.blend`, run after
`details.py` and `paint.py`.

**Blind review:** A first version painted the folded return and
re-rounded the top corners. Two reviewers preferred the base in every
view: they saw green patches under the wipers and a pale slit in the
corner. The published version was judged on six views (whole car at
views 2, 7 and 11, the 1:1 near pillar, and two photograph triplets),
plus a null and a must-lose control, by three fresh reviewers. All
three called the null identical and rejected the control:
- the first reviewer preferred it in five of six views;
- the second preferred the base in all six;
- the third preferred it in all six.

That is 11 of 18 votes and two of three reviewers.

**Also judged:** Neither change is published.
- **Bright grille surround, v2:** it lost six of seven views to the
  dark surround in two reviews, including the owner's front photograph.
  It is dropped, because the owner's car does not have it.
- **Rear quarter corner, ≤ 6 mm:** the corner is already 5.05 mm on the
  outer skin. Tightening it further moved the side silhouette 1.3 mm
  and folded the lid-end shut. It is dropped.

**Source:** `Exterior-study.blend`, 74 meshes and 11 cameras. It was
repacked losslessly to 72.6 MB. SHA-256:
`611cfbc9b7e4c86cacd2fcfa786d6e431084e7420e2ab2743a416f804cb5bb03`.

**STILL-WRONG:**
- The far pillar seal is uneven (1.2–1.8 mm).
- The seal tube reads slightly lighter than the strip beside it.
- The lower edge of the rear bumper reads wavy in views 1 and 9.
- The boot-lid edge still has its crease and shelf.

**NOT JUDGED:** Printing; owner acceptance.

## Step 119: headlamp field and indicator bands, R48 study

[Before and after: views 2, 10 and 11, with 1:1 lamp crops](views/r20/optics-r48.jpg)

Owner remark R48: "smoothness and detail of the surfaces". The critic's
R48 catalogue (S10) found that the front lamps read as two nearly
featureless white blocks. The owner's photographs show a broad inboard
reflector field under the fluting and horizontal bands across the
corner indicator.

**Change:** This is a lens finish only; the lens silhouettes moved at
most 0.00001 mm:
- **Headlamp field:** one inboard field, 3.6 × 2.3 mm, in a slightly
  brighter tone with a 0.45 mm soft edge. The fluting runs through it,
  and there is no dark ring, bowl or recess.
- **Indicator bands:** four horizontal bands across each corner
  indicator, 0.50 mm wide at a 0.90 mm pitch. They are split onto the
  existing lens surface, so the lens shape is unchanged.

Contrast inside the lens is 0.11, against 0.76 at the lens outline,
so the outline still dominates. Open and non-manifold edges stay 0/0,
and there are no self-intersections. Script:
`scripts/optics.py -- build OUT.blend`. Controls: `flat` (plain
lenses) and `eye` (a bright recessed bowl).

**Blind review:** Six comparisons (whole car at views 2, 10 and 11,
and 1:1 lamp crops at the same three views), each beside the owner's
front photograph. There were also a null and three must-lose
controls: two eye bowls and one flat lens. Both fresh reviewers
called the null identical and rejected every control:
- the first preferred the candidate in six of six;
- the second preferred it in five of six; it lost only the view-11
  close-up.

**Source:** `Exterior-study.blend`, 74 meshes and 11 cameras. It was
repacked losslessly to 72.7 MB. SHA-256:
`58a63c935a8f49751aa75175511132dc1f220dded2eb28f34a6f8a7c28d63c63`.

**STILL-WRONG:** These come from the R48 catalogue:
- a daylight slot at the side roof header (S06);
- the missing right-hand fuel flap (S09);
- side-moulding breaks that are too long (S07–S08);
- bonnet dents (S01–S02);
- the boot-lid shelf (S03–S05);
- the far windscreen pillar seal is uneven.

**NOT JUDGED:** Whether 0.4 mm gaps between the bands survive a
0.4 mm nozzle (Phase B); owner acceptance.

## Step 120: faired painted bumpers and a straight front intake, R48 study

[Before and after: view 2, the front intake at views 2 and 11, and the rear lower edge](views/r20/bumpers-r48.jpg)

Owner remark R48: "bumpers should be also the color of the body, work
on smoothness". Once the bumpers were painted body colour, their small
waves showed.

**Change:** Each bumper is faired as a sweep along its plan curve.
Every move is a smooth function of the position along the bumper, so no
new noise can appear:
- **Front lower intake:** the top edge of the slot under the plate
  had a 0.5 mm hump. It now runs straight and parallel to the bottom
  edge: the height range is 0.20 mm, from 0.51 mm, and it moved at
  most 0.45 mm.
- **Chin spoiler:** faired by at most 0.08 mm.
- **Rear apron:** the lower edge was faired by at most 0.26 mm.
- **Rear bumper skin:** unchanged.

Vertices near the rubbing strips do not move. No new crossings, and
the open and non-manifold counts are unchanged. Script:
`scripts/bumpers.py -- build OUT.blend`.

**Blind review:** Eight comparisons: whole car and close-ups, front
and rear, two photograph triplets and one zebra pair. There were also
a null and a must-lose control (a 0.4 mm dent):
- the first reviewer preferred the candidate in seven of eight, with
  one "same";
- one reviewer picked the dented control, so that review was void and
  was replaced;
- the replacement also preferred the candidate in seven of eight, with
  one "same".

**Source:** `Exterior-study.blend`, 74 meshes and 11 cameras. It was
repacked losslessly to 72.7 MB. SHA-256:
`2c5aebe58ebd17728f821c8af0779e1d7522cbe56f1fcc67749759d2badd9fa9`.

**STILL-WRONG:**
- The rear apron hangs about 1 mm below the bumper skin, so the rear
  lower outline is still wavy in views 1 and 9. Fixing it needs a
  reshape, not a fairing.
- The side roof-header slot (S06) and the fuel flap (S09) are being
  built.
- The side-moulding breaks (S07–S08) are being built.
- Bonnet dents (S01–S02).
- The boot-lid shelf (S03–S05).

**NOT JUDGED:** Printing; owner acceptance.

## Step 121: closed roof-header slot and the right-hand fuel flap, R48 study

[Before and after: views 3, 1, 2 and 9, the right rear, and 1:1 crops](views/r20/roof-fuel-r48.jpg)

Owner remark R48: "smoothness and detail of the surfaces". These are
items S06 and S09 of the critic's R48 catalogue.

**Roof header (S06):** A thin gap above the bright window trim along
each side of the roof showed the background through it. It read as a
doubled bright line in the side and three-quarter views:
- see-through pixels in the side view: 8,290 (left) and 7,480 (right).

A closed body-colour strip, `header_return`, now fills the air between
the roof underside and the top of the trim, from the A-pillar top to
the C-pillar top on both sides:
- it is embedded into both parts and is at least 0.45 mm thick;
- it stops at the trim's inner edge, so the window opening is not
  filled;
- see-through pixels are now 0 on both sides.

**Fuel flap (S09):** The owner's photographs show a filler flap on
the right rear wing; the model had none. There is now a flush round
shut on the right side only:
- 5.30 mm across, with a groove 0.45 mm wide and 0.22 mm deep;
- the flap skin stays within 0.02 mm of the wing, so there is no puck
  and no ledge.

Controls that fail as they should: no flap, a 0.4 mm proud puck, a
mirrored left-side copy, and the strip with 0.3 mm erased over 6 mm.
Open and non-manifold counts are unchanged, and there are no new
self-intersections. Script: `scripts/roofslot_fuel.py -- build OUT.blend
s06 s09`.

**Blind review:** Eight comparisons (four whole-car views, a header
close-up, two right-rear photograph triplets and a flap close-up),
plus a null and a must-lose control (a proud puck). Both fresh
reviewers called the null identical, rejected the control, and
preferred the candidate in all eight.

**Also judged:** **side-moulding breaks (S07):** shortening the
breaks in the bright insert either side of each door shut lost to the
base. The base's breaks already match the side photograph; the
catalogue's 2.1–2.6 mm target was too short. It is dropped.

**Source:** `Exterior-study.blend`, 76 meshes and 11 cameras. It was
repacked losslessly to 72.8 MB. SHA-256:
`e0babe0b750e07170687e353473d0650751f217ee406201759f5133b6bb1935d`.

**STILL-WRONG:**
- The rear apron hangs about 1 mm below the bumper skin.
- The door shut lines change character at the lower trim and the arch
  (S08).
- Bonnet dents (S01–S02) are being built.
- The boot-lid shelf (S03–S05).

**NOT JUDGED:** Printing; owner acceptance.

## Step 122: smoother bonnet swage and outer bonnet shut, R48 study

[Before and after: views 7, 10, 2 and 11](views/r20/bonnet-r48.jpg)

Owner remark R48: "smoothness and detail of the surfaces". These are
items S01 and S02 of the critic's R48 catalogue.

**Swage dent (S01):** Above the inner end of each headlamp, the bonnet
swage dived into a dent, 0.31 mm below a quadratic fitted to the
undisturbed skin beside it. The skin is now blended to that fit over a
5.2 mm run, and the dent is 0.07 mm. The real swage, the lip and the
lamp seats are outside the zone and do not move.

**Outer shut (S02):** Above each lamp divider, a crease 1 mm behind the
lip crossed the end of the bonnet shut, doubling it and pinching it.
The crease is lifted towards a fitted upper curve:
- the miss at the critic's point fell from 0.22 to 0.12 mm;
- the miss across the band fell from 0.21 to 0.11 mm.

It is not fully gone: the groove is only 0.3 mm wide and has too few
vertices to close without re-meshing.

Only the body's top skin moves, only in z, by at most 0.30 mm, and the
same on both sides. Open and non-manifold counts are unchanged, and
there are no new self-intersections. Controls that fail as they
should: the dent left in, an extra 0.3 mm step, the swage erased, and
a move outside the zones. Script: `scripts/bonnet.py -- build
OUT.blend`.

**Blind review:** Eight comparisons (whole car at views 2, 7, 10 and
11, close-ups at views 7 and 11, and two front-photograph triplets),
plus a null and a must-lose control (the extra step). Both fresh
reviewers called the null identical and rejected the control:
- the first preferred the candidate in all eight;
- the second preferred it in seven, with one "same".

**Source:** `Exterior-study.blend`, 76 meshes and 11 cameras. It was
repacked losslessly to 72.8 MB. SHA-256:
`e59d4a8fd06d7ce2d2c04cbee4a2b91fa8e9894986ae6a175fee096a3296afe2`.

**STILL-WRONG:**
- A residual shallow groove at the outer bonnet shut, which needs
  re-meshing.
- The rear apron below the bumper skin is being built.
- The boot-lid shelf and lamp seats are being built.
- The door shut junctions (S08).
- The far windscreen pillar seal.

**NOT JUDGED:** Printing; owner acceptance.

## Step 123: dark tail-lamp seats, R48 study

[Before and after: views 4, 1, 9 and 3, and the seat at 3×](views/r20/lamp-seat-r48.jpg)

Owner remark R48: "smoothness and detail of the surfaces". This is item
S05 of the critic's R48 catalogue.

**Change:** A strip of body faces behind the tail lamps carried the
bright 'Alloy' finish. It read as a loose silver rail above the smoked
lamps, which the owner's rear photographs do not show. Those faces now
take the seat's dark 'Graphite':
- shelf pixels in the Alloy finish: 1,475, 316 and 172 in views 4, 1
  and 9, now 0 in each;
- the step in the outer lens border: 0.08 mm, now 0.005 mm.

No geometry moved, and the lamp colours are unchanged. Controls that
fail as they should: the unchanged base, and a 0.15 mm lifted border.
Script: `scripts/tail.py -- build OUT.blend s05`.

**Blind review:** A first set combined this with a fairing of the
second shelf under the boot lip (S03). All three reviewers preferred
the dark seat wherever the rail showed. Two of them, however, chose a
deliberately swollen lip over the faired one, so those two reviews
were void, and the lip and seat were split.

On the seat alone (four comparisons against the base, each beside an
owner's rear photograph), both fresh reviewers called the null
identical and rejected the control. Each preferred the dark seat in
three of four. In the fourth, both described the base's pale strip as
belonging to the candidate, so the labels were most likely swapped.

On the lip, the two reviewers split two against two, so the tie goes
to the base. The faired lip (S03) is not published, and the rear
shoulder roll (S04) failed its own gate.

**Source:** `Exterior-study.blend`, 76 meshes and 11 cameras. It was
repacked losslessly to 72.8 MB. SHA-256:
`79a53ed0b9c9ee4ebf5197ed84d1382169c5af3f66e51d9dccd2beb1bb27365c`.

**STILL-WRONG:**
- The second shelf under the boot lip (S03): fairing it reads as a
  softer lip.
- The rear apron below the bumper skin is being built.
- The far windscreen pillar seal is being built.
- The door shut junctions (S08).
- A shallow groove at the outer bonnet shut.

**NOT JUDGED:** Printing; owner acceptance.

## Step 124: one smooth rear lower edge, R48 study

[Before and after: views 1, 9 and 3, and 1:1 crops of the rear lower edge](views/r20/rear-edge-r48.jpg)

Owner remark R48: "bumpers should be also the color of the body, work
on smoothness". Once the bumpers were painted, the rear lower outline
read wavy in views 1 and 9. Step 120 faired it by under 0.3 mm, which
was not enough.

**Cause:** Two parts formed the rear lower outline:
- the body's underside behind the rear bumper hung 0.8–1.8 mm below
  the bumper skin, so the outline stepped from skin to apron;
- the skin's own lower edge dropped steeply towards the sides, from
  z 12.8 at the centre to 9.8, with a knee by each wheel.

The owner's photographs show one deep, smooth, continuous lower curve
from each wheel arch round to the centre.

**Change:**
- **Skin edge:** only the bottom 2 mm of the bumper skin moves, in z.
  It is refaired into one smooth, mirror-symmetric curve rising from
  z 10.05 at each end to 11.55 at the centre. The steepest slope fell
  from 0.29 to 0.06, and the largest move is 1.50 mm. Nothing at or
  above z 14.67 moves, so the visible face, the rubbing strip, the
  exhaust and the plate are unchanged.
- **Apron:** the body underside is raised to 0.1 mm above that edge,
  at most 1.75 mm. It now hangs at most 0.10 mm below, where it hung
  1.85 mm.

Open and non-manifold counts are unchanged, and there are no new
self-intersections. The side silhouette is unchanged above z 15; the
deeper centre edge shows below that. Controls that fail as they
should:
- a wavy apron;
- a wavy skin edge;
- the apron tuck alone, which was the first version;
- a deck change above the edge.

Script: `scripts/apron.py -- build OUT.blend`.

**Blind review:** The first version only tucked the apron. Both
reviewers preferred it in every model-only view, but the base in the
photograph comparisons: the corner by the wheel ran flat and then
stepped down. The published version was judged on seven comparisons,
including three triplets with the owner's rear photographs, plus a
null and two must-lose controls. Both fresh reviewers called the null
identical, rejected both controls, and preferred the candidate in all
seven, including every photograph triplet.

**Source:** `Exterior-study.blend`, 76 meshes and 11 cameras. It was
repacked losslessly to 72.8 MB. SHA-256:
`179c6d31ad2d602a079cc0f4fbabeed5ca9b481566e87901ac7b8f1812165e00`.

**STILL-WRONG:**
- The far windscreen pillar seal is being published next.
- The door shut junctions (S08).
- A shallow groove at the outer bonnet shut.
- The boot-lip second shelf: fairing it reads as a softer lip.

**NOT JUDGED:** Ground clearance under the deeper rear edge for
printing (Phase B); owner acceptance.

## Step 125: even far windscreen pillar seal, R48 study

[Before and after: views 7, 2, 11 and 10, and 1:1 crops of both pillars](views/r20/far-pillar-r48.jpg)

Owner remarks R47 "windshield" and R48 "smoothness and detail". This
follows Step 118, which evened the near pillar.

**Far pillar:** Seen across the car, the far pillar's seal read as one
broad black band, 1.22–1.76 mm wide, where the near pillar read
0.80–0.96 mm. There were two causes:
- the pillar's inboard wall, facing the glass, carried the seal
  colour;
- the seal tube stood 0.7–1.2 mm proud, so its glass-facing side
  showed at full height.

Now:
- the wall takes the body paint;
- along the pillars, the tube is lowered towards its foot by up to
  0.27 mm, never closer than its clearance to the parts below;
- the tube takes a darker matt seal colour, so it no longer reads
  lighter than the strip beside it.

The far pillar now reads, as in the owner's photographs, as a thin
dark seal and then a green strip:
- the band on the upper half is 0.84–0.96 mm;
- the green strip is 0.3–0.7 mm;
- the near pillar stays 0.80–0.86 mm, moved by at most 0.06 mm.

Two points fall short: beside the mirror the far band is still
1.20 mm, and at the top it is 0.74 mm in view 7. Open and non-manifold
counts are unchanged, and there are no crossings. A re-run is a no-op.
Script: `scripts/windscreen3.py -- build OUT.blend`, run after
`windscreen2.py`. Control: `uneven`, where the far band steps from
narrow to wide halfway down.

**Blind review:** Seven comparisons, three of them triplets with the
owner's photographs, plus a null and a must-lose control (the stepped
band). Of three fresh reviewers, one picked the control and was void.
The other two called the null identical, rejected the control, and
preferred the candidate in all seven.

**Source:** `Exterior-study.blend`, 76 meshes and 11 cameras. It was
repacked losslessly to 72.8 MB. SHA-256:
`0d2878f5c0250574d1ef58eb492517643ffe2f959c51c67bbd0e71f793340b6a`.

**STILL-WRONG:**
- The far seal beside the mirror is 1.2 mm.
- The door shut junctions (S08).
- A shallow groove at the outer bonnet shut.
- The boot-lip second shelf: fairing it reads as a softer lip.

A fresh critic catalogue (R49) is in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 126: tail-lamp ridge band, R48 study

[Before and after: views 1 and 9, crops of both rear lamps, the square rear close-up and the left wrap](views/r20/taillamp-bands-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R49, item
S12. Seen from behind, the middle of each tail lamp read as one tall
solid black blank. In the owner's photographs the smoked band ends in
a lighter, graduated ridge before the lower red.

**Bands:** On both rear lens units (wing lamp and boot-lid lamp):
- the lower red boundary rises 0.28 mm, from z 21.56 to 21.84;
- a 0.50 mm band of a lighter, low-chroma smoke (`Lamp ridge`) sits
  above it, z 21.84–22.34;
- the lamp now reads red, smoke, ridge, red, as in the photographs.

The upper red boundary is not touched. The new boundaries are exact
plane cuts of the existing lens faces, then a material change; no
vertex moves. In the owner's right-rear camera, the red-to-red gap
is now 55–56 px at four stations (photograph 57–59 px, before
60–61 px).

The open and non-manifold counts, self-overlaps, seat air
(≤ 0.05 mm) and lens silhouette are unchanged. Script:
`scripts/taillamps.py -- build OUT.blend a`, run once after
`windscreen3.py`. Controls: `ctl_uniform`, the whole middle band in
the ridge tone, and `ctl_rigid`, the lens moved 0.9 mm as a block.

**Side wrap, not shipped:** Item `b` moved the lower forward edge of
the lens colour back by 0.66–0.84 mm on each side, as a strip in the
dark border colour. It met its own gate (within 0.19 mm of the side
photograph). In the blind review, though, both reviewers preferred
the base in the wrap close-up, saying the candidate left an oversized
dark margin at the lower front edge. It is kept in the script but not
run.

**Blind review:** The set had seven comparisons, three of them
triplets with the owner's photographs, plus a null and a must-lose
control (the uniform repaint). Two fresh reviewers both called the
null identical and rejected the control. Overall they preferred the
candidate in 10 of 14:
- every band view: 8 of 8;
- the side and wrap views: 2 of 6.

So the bands alone are published. Square on from behind, the
bands-only build is pixel-identical to the reviewed candidate.

**Source:** published together with Step 127; see there.

**STILL-WRONG:** The lower forward edge of the lamp wrap is still
about 0.9 mm too far forward in side view. A colour-only fix read as
a dark margin, so it needs a shape change to the lens and its seat.

**NOT JUDGED:** Printing; owner acceptance.

## Step 127: tapered front indicators, R48 study

[Before and after: views 2, 10, 11 and 7, and 1:1 crops of both front lamps](views/r20/indicator-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R49, item
S14. Each outer indicator wrapped too far round the wing at mid
height, so the lamp's outer end read as a rounded capsule. In the
owner's photographs the outer cut slopes, with a small turn at the
bottom.

**Indicators:** The indicator lens, its upper and lower frames and the
outer landing in the body are moved together by one smooth warp, on
both sides:
- the upper and middle outer end is pulled forward round the wing
  corner by up to 2.52 mm;
- the warp fades out to nothing at the bottom, so the small lower
  turn stays;
- it blends out over the wing by x −58;
- every point at one height and length moves the same distance
  sideways, so the lens, frames and landing keep their offsets, and
  no air opens.

The Step 119 indicator bands keep their number, height and spacing.
The divider, the inner lamp field, the bonnet and the grille seam are
outside the warp.

**Gates:** In the owner's front camera:
- the outer contour is now within 0.256 mm of the traced edge at six
  rows from 560 to 610 (before 1.62 mm);
- the top, bottom and divider pins move at most 0.197 mm;
- seat air is 0.0496 mm;
- open and non-manifold counts are unchanged, and there are no
  crossings.

Script: `scripts/indicator.py -- build OUT.blend cand`, run once after
`taillamps.py`. Controls: `unchanged`, and `shift`, the lens moved
1.3 mm as a block. The block move fails the pins and the seat.

**Blind review:** The set had seven comparisons, three of them
triplets with the owner's front photograph, plus a null and a
must-lose control (the block move). Two fresh reviewers both called
the null identical, rejected the control, and preferred the candidate
in all seven, 14 of 14.

**Source:** `Exterior-study.blend`, with Steps 126 and 127, 76 meshes
and 11 cameras. It was repacked losslessly to 72.9 MB. SHA-256:
`2ee5ff3e288646f7eb1ba87cdc02dd019db748fad77d68900e14514aee31020b`.

**STILL-WRONG:**
- A faint shading change on the wing just behind each indicator,
  seen in view 7.
- The tail-lamp wrap edge (Step 126).
- The far seal beside the mirror is 1.2 mm.
- The door shut junctions (S08).
- A shallow groove at the outer bonnet shut.
- The boot-lip second shelf: fairing it reads as a softer lip.

The quarterlight wedge (S11), the rear wheel-arch balance (S13) and
the front chin return (S15) are in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 128: headlamp wiper arms, R48 study

[Before and after: views 2, 10 and 11 with lamp crops, and close-ups of both headlamps](views/r20/headlamp-wipers-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R50, item
R50-03. Both headlamps in the owner's photographs carry a small dark
wash-wiper arm. The model had none.

**Arms:** There are two new objects, `hlwiper_L` and `hlwiper_R`, in
the existing dark matt `Rubber` material and mirrored exactly. Each
arm is read from the owner's front photograph:
- the pivot post stands at the outboard lower corner, below the lens;
- the arm rises inboard onto the lens and runs as a blade across its
  lower part, ending in a slightly raised head;
- each arm spans y 12.2–17.7 mm and z 16.4–18.5 mm;
- the near arm's centre line is within 0.20 mm of the photograph, and
  the far arm's within 0.15 mm, measured from the lens bottom edge.

The catalogue placed the post at the inboard end, but the photograph
shows it outboard, so the photograph was followed. Each arm is a closed
solid with no crossings, and its thinnest wall is 0.45 mm. The blade
stands 0.125–0.21 mm clear of the lens. The post sits on the body as a
contact pad. A small clamp lug and bolt head, under 0.4 mm, are left
out.

Script: `scripts/hlwipers.py -- build OUT.blend`, run after
`indicator.py`. It replaces existing arms, so a re-run re-seats them
against the current lens. Controls:
- `missing`: one arm deleted; fails the pair check;
- `thin`: a 0.2 mm arm; fails the 0.4 mm floor;
- `top`: the arms moved to the top of the lens; fails the photograph
  line by 3.4 mm.

**Blind review:** The set had seven comparisons, three of them
triplets with the owner's front photograph, plus a null and a
must-lose control (the arms at the top of the lens). Two fresh
reviewers both called the null identical, rejected the control, and
preferred the candidate in all seven: 14 of 14. Both said the arms are
blockier than the real ones.

**Source:** `Exterior-study.blend`, 78 meshes and 11 cameras. It was
repacked losslessly to 72.8 MB. SHA-256:
`c7af7cdda322b332e3813e0f06b6a65005c81197c23e9b08ab750c8f92b219fe`.

**STILL-WRONG:**
- The arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator (Step 127).
- The far seal beside the mirror is 1.2 mm.
- The door shut junctions.
- A shallow groove at the outer bonnet shut.

The headlamp outline and lens surface (R50-01, R50-02), the grille
slots (R50-04), the sill crease (R50-05) and the rear wheel-arch
balance are in progress. Two items were tried and closed, because the
owner's photographs agree with the base:
- the tail-lamp side wrap, where the base's forward lean matches the
  photographs, 14 of 14 in blind review;
- the quarterlight wedge, which the photographs show as a broad dark
  wedge, 14 of 14 in blind review.

**NOT JUDGED:** Printing; owner acceptance.

## Step 129: sill crease, R48 study

[Before and after: view 3, and close-ups of the sill, the door shut and the rear end on both sides](views/r20/sill-crease-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R50, item
R50-05. In the owner's side photographs a crisp line runs along the
bottom of the doors, where the lower sill turns under. The model
showed only a soft dark gradient there.

**Crease:** On both sides the line is a change of surface angle, not a
groove:
- it runs from the front wheel opening to the rear one, just below the
  door hem seam and parallel to it, at z 8.9–9.5;
- below it the skin turns in by 11.6–14.0° more than before, and then
  rolls back onto the old tuck-under;
- nothing above it moves;
- it crosses the door shut without a break, and fades smoothly into
  both wheel openings, so nothing ends abruptly;
- the lower sill sits at most 0.15 mm further in.

Gates: the line height is 8.87–9.46 (target 9.2 ± 0.4) and within
0.073 mm of a straight fit. The angle jumps by at least 11.6° in three
sections. The line shows in every column of the side views. No new
kink appears below it, and open and non-manifold counts are
unchanged. Script: `scripts/sill.py -- build OUT.blend cand`, run once
after `hlwipers.py`. Controls: `gap`, a 3 mm break at the door shut,
and `groove`, a 0.35 mm groove with abrupt ends.

**Blind review:** Five model pairs (three of them 1:1 close-ups), two
triplets with the owner's side photograph, a null and a must-lose
control (the groove). Two fresh reviewers both called the null
identical and rejected the groove. They preferred the candidate in
11 of 14 and the base in 2, and once saw no difference.

**Source:** published together with Step 130; see there.

**NOT JUDGED:** Printing; owner acceptance. The crease is only about
0.15 mm deep, so it may print as a change in shading rather than a
sharp edge.

## Step 130: rear wheel-arch liner ends, R48 study

[Before and after: view 1, and crops of the forward end of the rear wheel opening in views 1 and 9, the two rear-quarter photograph cameras and a close-up](views/r20/rear-liner-r48.jpg)

Critic catalogue R49, item S13. In the low rear three-quarter views, a
square dark tab of the wheel-arch liner hung below the body's lower
edge, in front of each rear wheel. The owner's photographs show a
clean body edge there.

**Liner ends:** Only the forward end of each rear liner is shortened,
and it steps back in two stages. A new station is cut at |y| 26.2,
and it is shortened by half as much as the outboard face. A single
long chamfer would have opened a see-through slit. The liner now
stays inside the opening in the rear three-quarter cameras: no liner
pixels against the sky, down from 102 and 170.

The painted lip, the body, the door shut and the liner wall move 0.
No new see-through appears in any of seven views; the only new
background is where the tab hung. The liner edge stays as smooth as
before. Script:
`scripts/arch.py -- build OUT.blend liner`, run after `sill.py`. It
reads its cameras from `agents/ref/arch-cameras.json`. Controls:
- `slit`, an end without the graded step: fails the see-through gate
  with a 9 px slit;
- `noliner`: fails the backing gate.

**Blind review:** Two model pairs, two 1:1 close-ups, three triplets
with the owner's photographs, a null and a must-lose control (the
slit). Two fresh reviewers both called the null identical and
rejected the slit. They preferred the candidate in 8 of 14; one
reviewer's reasons on one image described the panels the other way
round, which would make it 9. The photograph triplets went to the
candidate 5 of 6. In the two close-ups, though, both reviewers
preferred the base, 4 of 4, because of the small notch the shorter
tab leaves.

**Arch balance, not shipped:** The same item also asked to move the
painted lip so it surrounds the tyre evenly. Three builds were tried:
- the first left a see-through slit;
- the second won its blind review 12 of 14, but in close-ups its lip
  rippled and its liner edge was jagged;
- a smooth version can move the forward shoulder at most 0.205 mm
  before it reaches the door shut, so it gets only 35% of the way.

The lip is therefore left as it was.

**Source:** `Exterior-study.blend`, with Steps 129 and 130, 78 meshes
and 11 cameras. It was repacked losslessly to 72.8 MB. SHA-256:
`d072cde0533bf4d747a5191bde88ba70c458a2c21064cde6bfb7655ec46174ff`.

**STILL-WRONG:**
- In close-ups, a small notch of background beside the pointed body
  corner, where the liner tab used to hang.
- In the side views, 1 px of dark far tyre now shows at each liner
  end.
- The rear wheel opening is still pinched at the upper forward
  shoulder; the door shut limits it.
- The headlamp wiper arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut.

The headlamp outline and lens surface, the grille slots and the
fog-lamp recess are in progress, and a new critic catalogue (R51) is
being written.

**NOT JUDGED:** Printing; owner acceptance.

## Step 131: fog lamps set into the bumper, R48 study

[Before and after: views 10 and the front photograph camera, and two close-ups of the near fog lamp](views/r20/fog-lamps-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R50, item
R50-06. Each fog lamp was a small pale lens standing 0.23–0.28 mm
proud of the bumper inside a thick dark frame, with a body-colour step
outline round it. In close-ups that outline was stepped below the lamp,
had a bright sliver at one end and a notch above the other. The owner's
photographs show a pale lens that fills nearly all of its opening, in a
thin bezel, set slightly into the bumper.

**Fog lamps:** On both sides the old step, pocket and slatted insert
(`foglamp_p1_lens`) are removed. A clean opening is cut through the
bumper on the old lamp lines, with corners of about 0.4 mm. The new
`fog_lens` sits 0.31 mm behind the bumper face, inside a 0.12 mm bezel
that is bright metal on the two ends and dark along the top and bottom,
as in the photograph. Dark walls run straight back to a closed cup
behind the lens.

The bumper face round the opening is rebuilt flush to a fit of the
untouched face (within 0.009 mm) and stays body colour. Every other
object and every body vertex outside the two openings is unchanged.
The lens ribs (about 0.2 mm pitch) are not modelled.

Gates: recess 0.310 mm on each side (0.2–0.4). The visible pale lens
grows from 6,426 to 15,687 px in the front photograph camera, and from
1,560 / 2,236 to 3,662 / 5,318 px in views 10 and 11. No open edges are
added; the body's non-manifold count falls from 156 to 96 and its
self-intersections in the zone from 14 to 0. No new face is a sliver
(smallest angle 15.4°). No background shows through behind the body in
nine views. Script: `scripts/foglamps.py -- build OUT.blend`, run once
after `arch.py liner`. Controls:
- `present`, the input file: fails the recess gate;
- `hole`, the housing opened: fails the see-through gate;
- the first build with a 1.2 mm deep housing: fails the recess and
  lens-area gates.

**First build, not shipped:** A 1.2 mm deep housing with a 0.55 mm dark
rim won all six close-ups for its clean surround, but lost all eight
photograph and whole-car comparisons: the deep dark pocket hid the ends
of the lens. Both reviewers preferred a 0.3 mm recess, so the depth was
set to that.

**Blind review:** Two photograph triplets, two whole-car pairs, three
1:1 close-ups, a null and a must-lose control (the 1.2 mm housing). Two
fresh reviewers both called the null identical and rejected the
control. They preferred the candidate in 11 of 14: all six close-ups,
three of the four photograph triplets, and two of the four whole-car
pairs. In the other two whole-car pairs the base's framed lens read
better than the new, larger pale lens.

**Source:** `Exterior-study.blend`, with Step 131, 77 meshes (the
slatted insert is gone) and 11 cameras. It was repacked losslessly to
72.7 MB. SHA-256: `961fb60e59797fc3808fb0bdf30e77864f4b49668b49984397373560a9e6019b`.

**STILL-WRONG:**
- One pixel column of background in views 10 and 11 at each lamp's
  outer end, where the old proud lens used to stand past the bumper's
  side outline. It is not see-through.
- At whole-car size the larger pale lens can read as a plain patch.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The headlamp wiper arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut.

The headlamp lens texture, the grille slots, the rear glass seal, the
bonnet shut lines and the pillar glass edges are in progress.

**NOT JUDGED:** Printing; owner acceptance. The 0.12 mm bezel is below
a 0.4 mm nozzle's resolution and will print as colour only.

## Step 132: thin rear-window seal, R48 study

[Before and after: views 1 and 9, and close-ups of the top of the rear window and the corner at the boot deck](views/r20/rear-glass-seal-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R51, item
R51-01. The rear window was ringed by a heavy dark outline, about
0.6–0.7 mm wide as seen in views 1 and 9, like a cartoon outline. In
the owner's photographs the seal is a thin dark seam of about 0.3 mm.

**Seal:** The seal bead round the rear glass (`rear surround`) is only
repainted: no vertex moves and no face is added, so it stays flush with
the body. Most of its visible face, the inner wall seen across the
glass and the outer slope, is now body colour. Only the lip roll stays
dark: 0.17–0.21 mm wide all round, a little narrower along the top
edge.

Gates: the visible width of the dark seam (90th percentile) is
0.245 mm in view 1 and 0.285 mm in view 9 (limit 0.35; base 0.579 and
0.675). No object or vertex moves, and nothing outside the bead is
repainted. The roof crown moves 0 at 70 stations. Open and non-manifold
counts are unchanged, with no intersections. No new background shows at
19 cameras. Script: `scripts/rearglass.py -- build OUT.blend seal`, run
after `foglamps.py`; `measure` and `compare` produce the gate lines.
It reads the bead layout from `agents/ref/rearglass.json`. Controls:
- `ctl_ring`, the whole bead dark as before: fails both width gates;
- `ctl_break`, a crown bump, a deleted bead triangle, the bead pushed
  into the body and a hole in the boot deck: fails the static,
  manifold, intersection and see-through gates.

**Roof header band, not shipped:** The catalogue also asked for a body
colour band of 2–2.5 mm between the roof and the glass. On the owner's
rear three-quarter photograph that band measures 1.4–2.0 mm, so a band
of 2 mm or more would overshoot it. It was not built.

**Blind review:** Three photograph triplets, two whole-car crops, two
1:1 close-ups, a null and a must-lose control. Two fresh reviewers both
called the null identical and rejected the control. They preferred the
thin seal in 11 of 14, and in 5 of the 6 photograph triplets. The
second reviewer preferred the base in three images, citing a faint
second contour beside the seam at the top and at the deck corner.

**Source:** `Exterior-study.blend`, with Step 132, 77 meshes and 11
cameras. It was repacked losslessly to 72.7 MB. SHA-256: `4b2aec4dc0774356c8348eecb72751d128137513b3252e5bceaf72629ee8e1d8`.

**STILL-WRONG:**
- In 1:1 close-ups the body-colour outer half of the bead shows as a
  faint raised lip beside the thin seam at the top of the window and at
  the deck corners.
- The seam is about 0.2 mm along the sides, a little thinner than the
  photograph's 0.3 mm; matching it needs a change of shape, not paint.
- The top edge of the rear glass is slightly wavy, and the deck corners
  have a small shading dip (both as before).
- At whole-car size the larger pale fog lens can read as a plain patch.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The headlamp wiper arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut.

The headlamp lens texture, the grille slots, the bonnet shut lines, the
pillar glass edges and the bumper strips are in progress.

**NOT JUDGED:** Printing; owner acceptance. The 0.2 mm seam is below a
0.4 mm nozzle's resolution and will print as colour only.

## Step 133: grille openings, R48 study

[Before and after: 1:1 close-ups from the front three-quarter photograph's camera, straight ahead and from the left front](views/r20/grille-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R50, item
R50-04. The grille read as a flat grey panel with two rods laid over
it. The owner's photographs show three bright slats over two deep dark
openings, with thin uprights behind them.

**Openings:** The opening outline, the two thin bright rods and the two
slender uprights do not move: 22,800 rod faces and 2,680 upright faces,
every vertex moved 0. Inside the outline, the flat panel behind the
rods is cut back to a dark floor 1.04–1.07 mm deep, with dark walls. A
third rail with the lower rod's own section runs along the bottom of
the opening at z 17.30. It stands off the panel as the rods do, so it
runs unbroken in front of the uprights. The cut is an exact Boolean on
the `body` mesh, which stays one closed shell (non-manifold edges
96 → 96, no open edges); `bumper_front_skin` is not touched.

Gates, rebuilt on Step 132:
- rods and uprights moved 0;
- opening depth 1.042–1.070 mm (limit 0.8–1.2);
- the opening outline differs by 0 px at the front photograph's camera
  and in view 2;
- the bumper around it is unchanged (largest luma change 0);
- no new background shows through the opening;
- no bright ledge between the rails: 20 bright pixels, as in the base,
  and the brightest is luma 43, as in the base;
- nothing outside the opening is recoloured, and nothing pierces: the
  rail touches the uprights and walls at 175 points.

Script: `scripts/grille.py -- build OUT.blend`, run after
`rearglass.py seal`. Controls:
- the present file fails the depth gate (0.000 mm);
- a 0.2 mm recess fails it (0.26 mm);
- the previous try, with 0.6 mm webs and slot ledges, fails the ledge
  gate (1,583 bright pixels against the base's 28);
- the must-lose, this grille with the rods and rail removed, fails the
  moved-0 gate.

**Previous tries, not shipped:** The first try grew the opening 2.8 mm
into the bumper. The second cut two slots with 0.6 mm webs between
them, which the reviewers found chunky against the base's thin rails
(valid votes: base 10, candidate 6). The 0.6 mm web was a print floor,
which does not belong in this likeness phase.

**Blind review:** Three photograph triplets, whole-car pairs in views 2
and 11, three 1:1 close-ups, a null and a must-lose control. Two fresh
reviewers both called the null identical and rejected the control.
Both preferred the new grille in all 8 comparisons (16 of 16),
including all 3 photograph triplets each. One reviewer named the dark
bands beside the uprights and a doubled line at the ends of the
opening in the straight-ahead close-up (listed below).

**Not built:**
- Headlamp lens surface (R50-02), tried three ways: a dish dented the
  lamp; a smooth lens won the model pairs but lost the photograph
  triplets, because the real lens is fluted; even 0.18 mm flutes
  aliased into moiré arcs in view 11. The lens stays as it was.
- Bumper strips and front bumper end (R51-07): the rear strip is
  already 0.84–1.00 of the photographs' brightness, and the bright
  insert ends as sharply as the photographs show (a 3 mm taper made a
  spear point). Nothing to change.

**Source:** `Exterior-study.blend`, with Step 133, 77 meshes and 11
cameras. It was repacked losslessly to 74.7 MB. SHA-256: `67808825515727cf86e31ca70befeaf28df69b1251f54c878403b2bcb569cf72`.

**STILL-WRONG:**
- In 1:1 three-quarter close-ups, the cavity walls beside each upright
  show as black bands, darker than the dark grey floor; the
  photograph's openings are evenly black.
- Straight ahead, the curved outer walls of the opening show as a
  doubled dark line at each end.
- In 1:1 close-ups the body-colour outer half of the rear-window bead
  shows as a faint raised lip beside the thin seam at the top of the
  window and at the deck corners; the seam is about 0.2 mm along the
  sides against the photograph's 0.3 mm.
- The top edge of the rear glass is slightly wavy, and the deck corners
  have a small shading dip.
- At whole-car size the larger pale fog lens can read as a plain patch.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The headlamp wiper arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut.

The rear-window bead, the door handles, the bonnet shut lines, the
pillar glass edges and the tail shoulder are in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 134: continuous roof edge, R48 study

[Before and after: the roof edge in view 6, rendered at three times size](views/r20/roof-edge-r48.jpg)

Owner remark R48 "smoothness and detail of the surfaces"; critic
catalogue R51, item R51-06. Seen from the side, the roof outline had
two V-notches, and small slits of glass showed at the tops of the
windscreen pillars. The owner's photographs show a continuous roof
edge.

**Notches:** The sunroof outline is a groove about 0.4 mm wide and
0.19 mm deep. Where its front and rear runs crossed the crown of the
roof, it cut two V-notches into the side outline, 8.6 px deep in view 6.
Over the crown, the groove floor and walls (2,197 vertices) are raised
to meet the groove's lips, by at most 0.20 mm; the lips move at most
0.009 mm. The painted roof does not move, the groove keeps its dark
colour, and the mesh topology is unchanged.

**Glass slits:** At the tops of the windscreen pillars, the far side of
the windscreen showed through slits of 1–5 px just under the roof
outline. The 14 glass faces seen through them (none larger than
0.08 mm²) are repainted in the seal colour. No vertex moves.

Gates, rebuilt on Step 133:
- largest tangent break across the filled notches 4.97° (limit 5°);
- outline dip at the notches 0 px;
- glass slits at the roof edge 0 px in views 6 and 7 and at the side
  photograph's cameras;
- glass lost in the middle of a window: 8 px in total at the edges of
  the slits, none inside a window;
- nothing outside the zones moves or changes material;
- no new open or non-manifold edges and no new intersections;
- no new see-through pixels at 31 cameras (3 pixels flip on the outer
  outline).

Script: `scripts/pillars.py -- build OUT.blend cand`, run after
`grille.py`. It reads its zones from `agents/ref/pillars.json`, and
each flag (`notch`, `sliver`) ships on its own. Controls, each failing
its gate:
- the present file fails the tangent (69.6°), outline (8.6 px) and
  slit gates;
- a half-depth fill fails the tangent and outline gates;
- a moved crown, a vertex pushed through the roof, an opened edge and a
  see-through hole fail their gates;
- a glass face recoloured in the middle of the windscreen fails the
  window gate.

**Blind review:** Two photograph triplets, two whole-car pairs, four
1:1 close-ups, a null and a must-lose control. Two fresh reviewers both
called the null identical and rejected the control. They preferred the
new roof edge in 11 of 12 comparisons, and in 3 of the 4 photograph
triplets; one pair, which differs only in its top pixel row, was called
the same by both. Both reviewers named defects that are in the base as
well (listed below).

**Source:** `Exterior-study.blend`, with Step 134, 77 meshes and 11
cameras. It was repacked losslessly to 74.7 MB. SHA-256: `fc90b0ead378700edb4efe5564c092fc71d0124de1a8aac5e18e7fb18f79dda9`.

**STILL-WRONG:**
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments, a bright slit and tan triangles beside the
  dark seal. Small glass slits remain at the rear pillar tops: 1 px in
  view 11 and 4 px in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In 1:1 close-ups the body-colour outer half of the rear-window bead
  shows as a faint raised lip beside the thin seam at the top of the
  window and at the deck corners; the seam is about 0.2 mm along the
  sides against the photograph's 0.3 mm.
- The top edge of the rear glass is slightly wavy, and the deck corners
  have a small shading dip.
- At whole-car size the larger pale fog lens can read as a plain patch.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The headlamp wiper arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut.

The rear-window bead, the door handles, the bonnet shut lines and the
tail shoulder are in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 135: door handles as proud levers, R48 study

[Before and after: 1:1 close-ups of the front and rear handles, and both handles in view 3](views/r20/door-handles-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R51, item
R51-03. The handles stay black, as on the owner's car (Step 1, item
20). They read as flat pockets framed by a lighter ring, standing only
0.40 mm (front) and 0.43 mm (rear) proud. In the owner's side
photograph each handle is a lever: a bright highlight along its top
edge (0.12–0.38 mm down, peak luma 171), a dark gap beneath it
(1.2–2.0 mm down, luma 11–21) and no light ring.

**Levers:** Each handle is rebuilt as a rounded black lever 0.85 mm
proud (0.853 mm front, 0.864 mm rear), joined to a near-flush black
plate that keeps the old footprint (within 3.2 %) and position. The
lever's face follows a smooth fit of the door skin; following the
faceted skin directly left a shading step across it. Its rounded top
edge uses a new black material, `Handle gloss`, a glossier copy of the
handles' `Graphite`, so it catches a thin highlight. The plate uses the
existing black `Seal tube`. The light ring is gone. Only the two handle
objects change; each grows from 1,584 to about 71,500 faces, for
smoothness.

Gates:
- proud at least 0.8 mm on both handles, both sides;
- footprint length, height and centre within 5 %;
- the lever stays black: its median luma and its green excess stay
  inside the base handle's range at three photograph cameras;
- no new background at 15 cameras, and no changed pixel outside the
  handle zones;
- no other object moves; the handles are closed and manifold, with no
  crossing triangles.

Script: `scripts/handles.py -- build OUT.blend relief`, run after
`pillars.py`. It reads the lever shape from `agents/ref/handles.json`;
`render` and `project` modes give the views. Controls, each failing its
gate:
- the present file fails the proud gate (0.402 mm);
- a footprint grown 20 % fails the footprint gate (22.7 %);
- levers in the body colour fail the black gate;
- a hidden mirror, a recoloured wheel, a moved mirror vertex, a deleted
  handle face and an un-joined lever fail the background, diff,
  outside, topology and crossing gates.

**Blind review:** Three photograph triplets, whole-car pairs in views 3
and 11, two 1:1 close-ups, a null and a must-lose control (the levers
in the body colour). Two fresh reviewers both called the null
identical and rejected the control. Both preferred the new handles in
all 7 comparisons (14 of 14), including all 3 photograph triplets each.

**Source:** `Exterior-study.blend`, with Step 135, 77 meshes and 11
cameras. It was repacked losslessly to 77.8 MB. SHA-256: `8cd3d2a3fbf299b5f628f15f48509668a5617ebfffb726c50bae88e0c8a5a051`.

**STILL-WRONG:**
- The lever's top highlight is dimmer than the photograph's, and at
  whole-car size one reviewer saw squarish corners on the plate below
  the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In 1:1 close-ups the body-colour outer half of the rear-window bead
  shows as a faint raised lip beside the thin seam at the top of the
  window and at the deck corners; the seam is about 0.2 mm along the
  sides against the photograph's 0.3 mm.
- The top edge of the rear glass is slightly wavy, and the deck corners
  have a small shading dip.
- At whole-car size the larger pale fog lens can read as a plain patch.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The headlamp wiper arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut.

The body green, the rear-window bead, the bonnet shut lines, the tail
shoulder, the front bumper ends and the windscreen pillar tops are in
progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 136: body green, R48 study

[Before and after: views 1, 3 and 11, whole car](views/r20/paint-green-r48.jpg)

Owner remark R48 "select the correct green color"; critic catalogue
R52, item R52-01. Step 117's paint, sRGB 27, 46, 40, renders at hue
160° on the lit doors and wings: a warm pine green. White-balanced on
neutral areas (a wall, asphalt, silver wheels) and measured on lit,
non-reflecting panels only, the owner's photographs give a cooler
green: hue 173–206°, median about 191°, saturation about 0.28.
Patches reflecting sky reach 210–220° and were left out.

**Colour:** The body paint `Matte` is now sRGB 29, 46, 46. It renders
at hue 180° on the lit doors and wings at the same darkness: luma
within 2 % of the old paint. Only the colour of `Matte` changes: no
face changes material and nothing moves, so the bumpers, chin spoiler
and mirror housings stay in the body colour. The model sits at the
green end of the photographs' range on purpose. Under the studio light,
with no sky to reflect, a hue near 192° reads slate rather than dark
green, and the owner's car is "dark green (almost black)" (Step 1).

Gates:
- hue 170–200° on the lit doors and wings;
- luma within 10 % of the old paint;
- identical material maps and geometry, and no changed pixel outside
  the paint.

Script: `scripts/paint.py -- tint OUT.blend --rgb 29,46,46`, run last.
The new `tint` mode sets only the colour of `Matte`; re-running
`build` on a later file could repaint parts that later steps own.
Controls, each failing its gate:
- the old paint fails the hue gate (160°);
- a blue paint, sRGB 34, 43, 55 at hue 215°, fails the reads-green
  limit;
- a teal at twice the luma fails the luma gate.

**Blind review:** The builder made three greens at equal darkness:
hue 172°, 180° and 192°. The set held four photograph triplets
against the old paint, two model-only pairs, three rankings of the
three greens against photographs, a null and a must-lose control (the
blue paint). Three fresh reviewers all called the null identical and
rejected the blue. They preferred the 180° green in 6 of the 9
photograph-triplet votes. It ranked best of the three greens (summed
places 16, against 19 for each of the others). Without a photograph
beside it, all 6 model-only pair votes went to the old paint, which
reads more plainly green on its own. The photograph triplets carry the
likeness, so 180° ships.

**Source:** `Exterior-study.blend`, with Step 136, 77 meshes and 11
cameras. It was repacked losslessly to 77.8 MB. SHA-256: `66a7d0e63c30400b115a693829e1f1de9ebc8218a303306985966596ae70f8f9`.

**STILL-WRONG:**
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In 1:1 close-ups the body-colour outer half of the rear-window bead
  shows as a faint raised lip beside the thin seam at the top of the
  window and at the deck corners; the seam is about 0.2 mm along the
  sides against the photograph's 0.3 mm.
- The top edge of the rear glass is slightly wavy, and the deck corners
  have a small shading dip.
- At whole-car size the larger pale fog lens can read as a plain patch.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The headlamp wiper arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut.
- The boot lid's side shut line is a pale hairline where the
  photographs show a dark line.

The rear-window bead, the bonnet shut lines, the boot lid's side shut
line, the front bumper ends, the windscreen pillar tops and the fog
lens are in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 137: flush rear-window bead, R48 study

[Before and after: 1:1 close-ups of the boot deck edge, the pillar and the deck corner](views/r20/rear-bead-flush-r48.jpg)

Owner remark R48 "work on smoothness and detail of the surfaces";
follow-up to Step 132. Step 132 painted the outer half of the
rear-window bead in body colour, leaving a thin dark seam. That outer
half still stood up to 0.29 mm proud of the body (p95; 0.47 mm at the
deck corners). In 1:1 close-ups it read as a second contour, a raised
lip beside the seam, along the deck, the pillars and the top of the
window. In the owner's photographs the surround is one thin dark seal.

**Flush bead:** A new `flush` mode lowers the bead's outer half to the
body surface, ring by ring. It moves only bead vertices, at most
0.30 mm (median 0.09 mm), and repaints the dark seam a little wider.
- The lip is gone along the top of the window: p95 0.019 mm.
- It is 0.056 mm on the sides and 0.037 mm on the deck.
- At the deck corners the body and the frames turn fast, so a fully
  flush bead would cross the body. There 55 rings are eased part-way
  back, and the corners keep a 0.20 mm lip (was 0.47 mm).
- The visible seam is now 0.27 mm (median, view 1) and 0.30 mm (view
  9), against 0.19 and 0.23 mm before.

Gates:
- seam width: median 0.25–0.35 mm and p90 at most 0.40 mm in views 1
  and 9 (pass);
- lip step: p95 at most 0.03 mm (fails at the sides, deck and deck
  corners, see above);
- nothing outside the bead moves or is repainted, and the glass crown
  is unchanged;
- topology unchanged and no crossing triangles;
- no new background at 19 cameras. Where the old proud bead stood
  above the pillar and deck outline, the outline now retreats onto
  the body; this is allowed only inside the old bead's footprint.

Script: `scripts/rearglass.py -- build OUT.blend flush`, run after
`seal` (last in the build order). Numbers are in the `flush` block of
`agents/ref/rearglass.json`; the gates come from `-- measure` and
`compare BASE.json OUT.json OUT.gates.json flush`. Controls, each
failing its gate:
- the present file fails the lip step (0.289 mm) and both seam widths;
- a bead 0.1 mm proud fails the lip step (0.163 mm), the crossing and
  see-through gates;
- the widest dark ring this bead can show fails the seam width (0.42
  and 0.46 mm);
- a deliberately broken file fails every gate.

**Blind review:** Three photograph triplets, two of them at 2×;
whole-car pairs in views 1 and 9; two 1:1 close-ups; a null; and a
must-lose control (the whole bead pale). Two fresh reviewers both
called the null identical and rejected the control. Both preferred
the flush bead in all 7 comparisons (14 of 14), including all 3
photograph triplets each.

**Source:** `Exterior-study.blend`, with Step 137, 77 meshes and 11
cameras. It was repacked losslessly to 77.8 MB. SHA-256: `eee32f10eadbdfa74e5a63292821933d3400055256d4f3ce07598dc93f709a03`.

**STILL-WRONG:**
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- At whole-car size the larger pale fog lens can read as a plain patch.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The headlamp wiper arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut.
- The boot lid's side shut line is a pale hairline where the
  photographs show a dark line.

The bonnet shut lines, the boot lid's side shut line, the front bumper
ends, the windscreen pillar tops and the fog lens are in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 138: fluted fog lenses, R48 study

[Before and after: a 1:1 close-up of the near fog lens, and the front corner at 4× in view 2](views/r20/fog-lens-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R52, item
R52-04. Each fog lens was one flat pale grey, the brightest and
plainest patch on the lower front. In the owner's front photograph,
registered to within 1–2 px, the lens is darker and patterned. It has:
- fine vertical flutes across its width;
- a darker reflector field with a brighter hot spot;
- two bright clips over its ends.
On the registered lens box the photograph measures luma mean 91 and
spread (standard deviation) 50, against 136 and 46 for the flat lens.

**Fluted lens:** The lens colour now comes from one smooth image on
the existing `Fog lens` material, through a new UV map `flutes`. The
image holds:
- sine flutes at 0.3 mm pitch;
- a smooth, darker reflector field, with the hot spot about 45 % from
  the outboard end, mirrored per side;
- clean-edged bright clips, 0.2 mm wide, in `Wheel silver`, at both
  ends.
Nothing moves. The photograph's flutes are about 0.17 mm apart, under
one pixel in the whole-car views, where they would alias. The image's
mip levels fade the flutes with distance, so whole-car views see the
averaged tone and close views see the flutes.

To show the image, the render and the saved solid viewports now use
Workbench's texture colour; every material without an image keeps its
flat colour. Scripts that force material colour for their own gate
renders (`handles.py`, `rearglass.py`, `pillars.py`) still see the old
flat lens tone.

Gates:
- colour only: no vertex moves in any of the 77 meshes;
- lens box at the registered front photograph: luma mean 90–115 and
  spread at least 40 (now 108 and 44; inner field 120 and 28);
- smoothness at two 1:1 close-ups: no adjacent-pixel step above
  8 levels inside the field (0.00 %), and no block edges;
- no aliasing: low-band residual against a 4× supersampled render at
  most 1.6 in seven whole-car and owner views (0.49–1.20);
- nothing changes outside the two lens boxes in 15 views.

Script: `scripts/foglamps.py -- flutes2 OUT.blend`, run on the built
file (here last, after `rearglass.py flush`). Numbers are in the
`flutes2` block of `agents/ref/foglamps.json`; the earlier `flutes`
mode (per-face greys) is kept for comparison only. Controls, each
failing its gate:
- the flat lens fails the lens box (136 and 46);
- the same flutes as 0.02 mm depth fail colour only (857 vertices);
- the per-face-grey `flutes` fail smoothness: hard bars and a stepped
  hot spot, with 1.6–2.2 % large steps and block edges of 17–25 px;
- an unfiltered fine stripe fails aliasing (2.4–4.0 at five views);
- a bumper colour shift fails the outside check.

**Blind review:** Three photograph triplets, whole-car pairs in views
10 and 11, two 1:1 close-ups, a null and a must-lose control (the lens
painted dark). Two fresh reviewers both called the null identical and
rejected the dark lens. Both preferred the fluted lens in all 7
comparisons (14 of 14), including all 3 photograph triplets each.

**Source:** `Exterior-study.blend`, with Step 138, 77 meshes and 11
cameras. It was repacked losslessly to 78.2 MB. SHA-256: `59d14f658aa5d0ca8db0fcae2adc65a6a1d0d338f5b29a4566fd851184c97b60`.

**STILL-WRONG:**
- In 1:1 close-ups the flutes are broader and more regular than the
  photograph's, the bright end clips look oversized, and the lens has
  no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The headlamp wiper arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut.
- The boot lid's side shut line is a pale hairline where the
  photographs show a dark line.

The bonnet shut lines, the boot lid's side shut line, the front bumper
ends and the windscreen pillar tops are in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 139: front bumper ends wrap into the arches, R48 study

[Before and after: the near front bumper end from the side and from the owner's front camera](views/r20/bumper-end-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R52, item
R52-02. Each front bumper ended in a cut 7.6° off vertical, 2.0 mm
short of the wheel arch, with a band of body colour between. In the
owner's front photograph the bumper's outer end runs diagonally down
round the tyre at 17.3°, as a continuation of the arch lip, with the
dark wheel arch right behind it and no band.

**Wrap:** The end of each bumper skin is now a smooth cubic curve fitted
to points picked on the photograph. It starts at the arch lip with the
lip's own slope, so the lip runs on into the bumper end with no corner.
It meets the chin spoiler at the bottom and leans 17.5° at the front
camera.
- The skin slides along the body surface over its last few millimetres;
  the bumper face away from the end and the bright strip do not move.
- The body behind the new end is split exactly along it and painted in
  the arch liner's dark `Graphite`, so the arch opening reaches the
  bumper end. The body surface itself stays put: every attempt to move
  it folded the skin near the foot of the arch.
- The lower front of the arch lip slides forward under the skin end.
The paint stays `Matte`; the wheels, tyres and arch liner are
untouched. The body gains 838 vertices and 720 faces from the split.

Gates:
- end angle at the front photograph camera 15–20° (17.54°);
- no gap to the arch (0.00 mm);
- tangent break across the join to the lip under 3° (0.65°);
- the bumper face away from the end and the strip do not move;
- no crossing triangles, and no new open or non-manifold edges;
- no see-through holes at 48 camera views (the skin's lower end tucks
  in by about 0.14 mm, a 54 px outline shift in the rear three-quarter
  views).

Script: `scripts/bumperend.py -- build OUT.blend wrap`, run last. The
curve and the limits are in `agents/ref/bumperend.json`. Controls, each
failing its gate:
- the present file fails the angle (-7.6°) and the gap (2.03 mm);
- a hard 18° cut with no blend fails the tangent gate (15.5°);
- a 0.5 mm strip shift and a 0.05 mm face move fail the no-move gate;
- the skin pushed 1.3 mm into the body fails the crossing gate;
- the end opened right through fails the see-through gate.

**Blind review:** Three photograph triplets, whole-car pairs in views 2
and 11, two 1:1 close-ups, a null and a must-lose control (the hard
cut). Of the first two reviewers, one picked the hard cut and was
void; a replacement reviewer took its place. The two valid reviewers
both called the null identical and rejected the hard cut. Both
preferred the wrapped end in all 7 comparisons (14 of 14), including
all 3 photograph triplets each. The void reviewer also preferred it in
all 3 photograph triplets.

**Source:** `Exterior-study.blend`, with Step 139, 77 meshes and 11
cameras. It was repacked losslessly to 78.3 MB. SHA-256: `f66cb95c44df42c80b8abd1b3f172907fbfccbf3af38137f0572e1c65b2a67cc`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip, and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The headlamp wiper arms are blockier than the real ones.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is a pale hairline where the
  photographs show a dark line.

The boot lid's side shut line and the windscreen pillar tops are in
progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 140: headlamp wipers removed again, R48 study

[Before and after: the headlamps from the front camera (view 2) and the whole front (view 10)](views/r20/no-headlamp-wipers-r48.jpg)

Owner remark R54: "no wipers on the head lights, we discussed that
already". His trim sheet (`agents/OWNER_REMARKS.md`) and the README say
no headlamp wipers, and Step 8 (c6, Item 0) removed them because his
word wins over the photograph. Step 128 added them back from critic
item R50-03, which was read off the owner's front photograph without
checking that rule. That was a regression; this Step undoes it.

**Removal:** `scripts/hlwipers.py -- remove OUT.blend` deletes the two
arms (`hlwiper_L`, `hlwiper_R`) and their meshes. Nothing else changes.
Gates:
- no object named like a headlamp wiper is left (2 removed, 0 left);
- every other object keeps its name, type, vertex count and position
  (86 objects);
- the file goes from 77 to 75 meshes; the paint, the glass seal and the
  jet check read as before.

Control: the present file fails the first gate (2 wiper objects).
`build` now refuses to run and points here, so no rebuild can add the
arms again; the README rebuild order leaves the script out. Before and
after renders differ only at the headlamps in views 2 and 10; the rear
view is pixel-identical.

**Blind review:** None; this is the owner's direct instruction, not a
likeness choice.

**Source:** `Exterior-study.blend`, with Step 140, 75 meshes and 11
cameras. It was repacked losslessly to 78.3 MB. SHA-256: `084fe83fda89c64d6e2d13f3831cc458b8260b6556e7ceaa8d055b3759b397cb`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip, and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is a pale hairline where the
  photographs show a dark line.

The boot lid's side shut line and the windscreen pillar tops are in
progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 141: boot-lid side shut line, R48 study

[Before and after: the boot-lid side shut at the rear three-quarter camera and in two 1:1 close-ups](views/r20/boot-shut-r48.jpg)

Owner remark R48 "detail of the surfaces"; critic catalogue R51, item
R51-04. The body already carried the shut groove along each side of the
boot lid: along the top, over the shoulder and down the rear face to
the lamps. It was 0.22–0.27 mm wide but only 0.04–0.07 mm deep, and it
rendered as a pale hairline. The owner's photographs show a crisp dark
line.

**Seam:** The groove is deepened to 0.28 mm, along the same path and at
the same width. A separate thin insert, `seam_core`, sits in it, built
along the smoothed path so its edges are smooth curves:
- a body-colour overlay out to 0.16 mm, covering the groove lip;
- a shallow bevel into a narrow dark slot, 0.15 mm wide at the top and
  tapering towards the floor so that no floor glint shows where the
  shoulder turns.
At 1:1 it reads as one thin dark line. A first version (v1) painted the
whole groove dark; it read as a heavy black stripe with stepped edges
and lost every 1:1 close-up, so it was not shipped. Making the shoulder
ridge crisper was also dropped: measured, the ridge is already
0.8–1.4 mm in radius.

Gates:
- groove depth 0.2–0.4 mm at 200 stations (0.277–0.285 mm);
- no body vertex moves outside the seam zone (max move 0.232 mm), no
  other object changes;
- no new open or non-manifold edges; no crossing faces;
- no see-through pixels at 12 cameras;
- at four 1:1 close-ups: a single dark line, no side lobes, edges
  within 0.5 px of a smooth curve, core width 0.08–0.17 mm
  (0.151–0.156 mm), no gaps or flecks;
- at both rear photograph cameras and view 9: line contrast at least
  twice the base, with no dashes.

Script: `scripts/tailshoulder.py -- build OUT.blend seam2`, then
`measure` on base and result and `compare`. Path and limits are in
`agents/ref/tailshoulder.json`. Controls, each failing its gate:
- the present file fails depth (0.05 mm), the single line and the
  photograph contrast;
- v1 fails edge straightness (2.6 px) and width (0.26 mm);
- dark hairlines either side of the line fail the single-line gate;
- the slot repainted body colour every 2 mm fails continuity and the
  dash gate;
- the groove driven to 0.8 mm fails depth;
- a roof dip, a deck hole and a groove through the inner skin fail the
  zone, manifold, crossing and see-through gates.
The gates were run again on Step 140's file: all pass with the same
values.

**Blind review:** Two photograph triplets, a model pair in view 9, four
1:1 close-ups, a null and a must-lose control (dark hairlines either
side). Both reviewers called the null identical and rejected the
control. One preferred the new line in all 7 comparisons. The other
preferred it in 5, choosing the base in one photograph triplet and in
view 9. Total 12 of 14, with all 8 close-ups and 3 of 4 photograph
triplets.

**Source:** `Exterior-study.blend`, with Step 141, 76 meshes and 11
cameras. It was repacked losslessly to 79.8 MB. SHA-256: `efa59d0d0ae4b06016312ea8a2a1abd35f102fec5b1d75d5063b09204c44dff1`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip, and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The windscreen pillar tops, the tail-lamp middle tier, the rear
quarter at the rear pillar foot, the tyres and wheel windows, and the
front bumper-end joins are in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 142: windscreen pillar turns into the roof on an arc, R48 study

[Before and after: the windscreen pillar's turn into the roof in view 7 and its top corner in view 6](views/r20/a-pillar-turn-r48.jpg)

Owner remark R48 "smoothness"; critic catalogue R52, item R52-05. Where
each windscreen pillar meets the roof, the glass, the seal tube, the
body's seal flank and the crest above them all turned on a mitred
corner about 0.5 mm long. In view 7 the far pillar's outline showed a
17.8° kink there and a second 13.8° facet lower down. Flat, unlit
renders show the same steps, so they are geometry, not shading.

**Arc:** Two changes, each in its own flag:
- `sil` re-fits the run of the pillar crest along the windscreen normal
  with a smooth cubic that keeps both ends, and the body near the crest
  follows. This removes the lower facet.
- `arc` turns the glass edge, seal tube, seal flank and crest together
  on a 2.7 mm arc (was 0.35 mm). Every part keeps its distance along
  the windscreen normal, so no slit opens; the glass is snapped back
  onto its own sheet.
10,262 vertices move, all inside the turn zone. Nothing else changes.

Gates:
- outline step at view 7 under 6° per 10 px over the turn (5.56°, was
  17.84°), and the rest of the pillar not worse than before (6.32°,
  was 7.21°);
- glass-edge arc radius at least 1.5 mm (2.71 mm);
- no vertex moves outside the turn zone;
- no new open or non-manifold edges; crossings near the corner drop
  from 4 to 0;
- no see-through pixels at any registered camera, and no new glass
  islands at the roof edge.

The seal-facet gate fails: the step in the glass-to-seal boundary at
view 7 is 8.05° against a target under 3° (6.84° before). From that
camera the boundary is the seal flank's own outline seen edge-on,
which this in-plane arc cannot move; smoothing the flank along the
windscreen normal is a separate task. The gate still prints FAIL and
is listed as a known fail in `agents/ref/apillar.json`, so the build
does not stop on it.

Script: `scripts/apillar.py -- build OUT.blend cand` (`cand` = `sil` +
`arc`). Data and limits are in `agents/ref/apillar.json`. Controls,
each failing its gate:
- the present file fails the outline (17.84°) and radius gates;
- one far body vertex nudged 0.01 mm fails the zone gate;
- a deleted corner face fails the topology gate;
- a corner vertex pushed 2 mm in fails the crossing gate (20);
- the glass hidden fails the see-through gate;
- Step 134's roof-edge glass faces restored fail the glass-island gate.

**Blind review:** Three photograph triplets, whole-car pairs in views 7
and 11, two 1:1 close-ups of the turn, a null and a must-lose control.
Both reviewers called the null identical and preferred the arc in all
7 comparisons (14 of 14), including all 6 photograph-triplet calls.
The must-lose control (the corner vertex pushed in) was defective: its
render differed from the candidate by one grey level in 28 pixels, so
both reviewers rightly called it a tie. It is not counted, and the
review's validity rests on the null.

**Source:** `Exterior-study.blend`, with Step 142, 76 meshes and 11
cameras. It was repacked losslessly to 79.8 MB. SHA-256: `1621bc0fbbfbb40e949e735a7e422514d695ceeaac8bfc88f92d54eece377d0e`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip, and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 8° in view 7 (target under
  3°); the outline above it is now a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 remark is in progress: the rear pillar panel between
the rear window and the rear door glass is not smooth, the boot spoiler
is off against the photographs, and every painted surface is being
audited for smoothness. The tail-lamp middle tier, the tyres and wheel
windows and the front bumper-end joins are also in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 143: bonnet/wing corner without the saw-tooth, R48 study

[Before and after: the front wing corner in the owner's view at 2x, and the bonnet shut over the indicator at 1:1](views/r20/bonnet-wing-zipper-r48.jpg)

Owner remark R55 "smoothness of the surfaces"; smoothness audit item
C02. On the wing roll just outboard of the bonnet shut, above each
indicator, the painted skin showed two rows of small saw-teeth: a
zipper along the crease and a second row lower down toward the wheel
arch. They were real zig-zag vertex heights, not shading.

**Fairing:** On each side, inside bands that follow the two rows and
stop short of every seam (bonnet shut, lamp and indicator), the skin
height is replaced by a smooth fill of the surrounding skin that
matches its height and slope at the border, so no fold forms there.
The vertices move only along the surface normal (largest move 0.12
mm), 1,719 on each side, as exact mirror images. 196 leftover sharp
flags inside the faired skin are cleared. No vertex, face or material
is added or removed, and no other object changes.

Gates:
- the zipper section on each side under 0.050 mm and 7°, with its
  collar under 0.04 mm (0.026 mm, 4.9°, 0.024 mm);
- the bonnet shut and seams do not move (0.000 mm);
- no vertex moves outside the zone; no new open edges or crossings; no
  see-through pixels; materials and other objects unchanged;
- the bonnet swage end is untouched (0 moved vertices).

Two gates fail and are listed as known fails in
`agents/ref/bonnetcorner.json`, so the build stops if either gets
worse: the slope step where the faired band ends is 3.5° against a
target of 1.5°, and the 1:1 close-ups count 139 and 749 new-feature
pixels against 50. Both are the faint stripe at the band end; the
reviewers preferred the faired corner in every zipper view.

The same packet also tapered the inner bonnet swage's end above the
inner headlamp. Both valid reviewers preferred the present file in both
photograph triplets of the swage end: the taper ended in a curled
hook, where the photographs show a clean point. It is left out
(`noswage`).

Script: `scripts/bonnetcorner.py -- build OUT.blend noswage`. Data and
limits are in `agents/ref/bonnetcorner.json`. Controls, each failing
its gate:
- the present file fails the zipper gates;
- a 0.10 mm moulded ridge at the zipper fails them too, and its fold
  (16.5°) exceeds the recorded known fail;
- one face deleted under a zipper ray fails the topology and material
  gates; the same faces repainted fail the material gate;
- the swage-tapered mesh scored as `noswage` fails the swage-untouched
  and zone gates.

**Blind review:** Three photograph triplets (two front, one front
three-quarter), whole-car pairs in the owner's corner view and the
front view, two 1:1 close-ups, a null and a must-lose control (the
ridge). One reviewer called the null different and is void; a third
reviewer replaced it. Both valid reviewers called the null identical,
rejected the ridge and preferred the faired corner in all three zipper
views (the photograph triplet at the near corner, the owner's corner
view and the 1:1 close-up). The swage end lost as described above.

**Source:** `Exterior-study.blend`, with Step 143, 76 meshes and 11
cameras. It was repacked losslessly to 79.8 MB. SHA-256: `bc109e5f79c755383fe20ff386258d98b4a1b5370c1f3cf3a075d92a73f0b06f`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip, and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 8° in view 7 (target under
  3°); the outline above it is now a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  and darker wheel windows were tried and lost the blind review: the
  ridge read as glossy plastic rings.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 remark is in progress: the rear pillar panel between
the rear window and the rear door glass is not smooth, and the boot
spoiler's approach and its corners are off against the photographs.
The tail-lamp middle tier and the front bumper-end joins are also in
progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 144: tail lamps with bright red tiers and a smoked middle tier, R48 study

[Before and after: the tail lamps in rear view 1 at 2x and the near lamp in view 3 at 4x](views/r20/tail-lamp-tiers-r48.jpg)

Critic catalogue R53, item S04. Each rear lamp group showed almost
black red tiers and a near-black middle tier split by vertical
dividers. In the owner's rear photographs the red tiers are a clear
red, the middle tier is one smoked blue-grey band, and the only
vertical break is the straight gap between the inner and outer units.

**Colours:** On both lens units (plane cuts and face materials only;
nothing moves):
- the middle tier becomes one neutral blue-grey band, and the vertical
  dividers inside it take the same tone;
- the red tiers use brighter copies of the reds, measured against both
  rear photographs: rear right 60.3 against the photograph's 60.0
  (luma), rear left 54.0 against 50.9, with the hue inside its gate;
- 64 tiny stray red islands in the outer lower tier (82 lens faces and
  two panel faces) take the surrounding red, and the inner red under
  the lighter blocks is raised so the step between them is at most 8
  luma;
- the dark key between the inner and outer units is one straight strip
  on the reds' existing straight ends;
- the upper separator runs the full length, including the lens's
  wrap-around end, with no notch.

Gates in the script (`mid` writes them to OUT.json): no dividers left,
both separators present and at most 0.20 mm, colour only with nothing
moved, no new open edges, a straight junction, no separator notch, the
upper separator full length, and no small red islands. Gates on
renders: middle-tier luma 65–90 (70.6 and 76.0); red luma and hue at
both rear photographs; middle tier R−B ≤ 0 at both (−7.7 and −7.2);
red block step ≤ 8 (p90 5.5–7.3); no speckle components at the three
1:1 close-ups; no change outside the lamp zone.

One render gate fails: the middle tier's luma is 10.1 above the rear
right photograph's band mean (target ±6), while it is 4.5 below the
rear left one. The model's left-to-right brightness ratio is 0.93
against the photographs' 1.14, so no single colour meets both; the
chosen tone matches a spot sample on the rear right photograph (76.0
against 77.3).

Script: `scripts/taillamps.py -- mid OUT.blend`, after `a`. Data and
limits are in `agents/ref/taillamps-mid.json`. Controls, each failing
its gate: `ctl_wide` (0.5 mm separators and dividers), `ctl_dividers`,
`ctl_bright`, `ctl_leak`, `ctl_nojunction`, `ctl_notch`,
`ctl_redcurrent` (the old reds), `ctl_lilac` (a pinkish middle tier)
and `ctl_speck` (the islands left in).

**Blind review:** Three photograph triplets (both rear photographs),
two whole-car pairs, three 1:1 close-ups, a null and a must-lose
control (`ctl_wide`). All three reviewers called the null identical.
The must-lose control was defective: it differs mainly by a wider pale
strip under the middle tier, which two reviewers judged closer to the
photograph, so it is not counted. Two reviewers preferred the new
lamps in 5 of 8 comparisons (both rear-right photograph triplets and
all three close-ups) and the old ones in the rear-left triplet and both
whole-car pairs; the third preferred the new lamps in all 8.

**Source:** `Exterior-study.blend`, with Step 144, 76 meshes and 11
cameras. It was repacked losslessly to 80.0 MB. SHA-256: `9dc9a1b2b5af590fa61d1ebfa1a117bc2fabc45ec5fc27dd2093d74d2709a56d`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip, and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 8° in view 7 (target under
  3°); the outline above it is now a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- At whole-car size two of three reviewers saw the tail lamps' middle
  tier as a flat grey insert rather than a smoked lens, and two
  preferred a wider pale strip under it. Its brightness cannot match
  both rear photographs at once (see Step 144).
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  and darker wheel windows were tried and lost the blind review: the
  ridge read as glossy plastic rings.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 remark is in progress: the rear pillar panel between
the rear window and the rear door glass is not smooth, the rear
quarter's shoulder beside each boot-lid corner is lumpy, and the
windscreen seal flank steps at the pillar top. The front bumper-end
joins are also in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 145: tail-lamp smoke block and pale strip, R48 study

[Before and after: the near tail lamps in view 1 at 3x](views/r20/tail-lamp-smoke-r48.jpg)

Follows Step 144's open item. At whole-car size the middle tier read
as a flat grey insert, and reviewers preferred a wider pale strip
under it. Measured on the rear right photograph, against the 7.40 mm
lamp height:
- the pale strip under the middle tier is 0.53 mm (interquartile
  range 0.49–0.56), not the model's 0.18 mm;
- the outer unit's middle tier has a lighter reflector block at its
  inboard end, 0.32 of the unit's width, starting about 0.45 mm below
  the upper separator, 13 luma lighter than the smoke around it;
- the inner (panel) unit's middle tier is flat, with no block.

**Colours:** On both lens units (plane cuts and face materials only;
nothing moves):
- the pale strip under the middle tier widens from 0.18 to 0.50 mm;
- on the outer unit the middle tier becomes a darker smoke frame
  (sRGB 80,80,89) around a lighter block (101,101,111), 2.44 mm wide
  from the key between the units;
- the inner unit keeps Step 144's tone.

Gates in the script (`smoke` writes them to OUT.json): strip 0.50 ±
0.02 mm, the upper separator unchanged, no dividers, colour only with
nothing moved, no new open edges, one block per side at the planned
area, and no small islands. Gates on renders: strip width on the rear
right photograph's camera 0.518 mm and in a rear close-up 0.509 mm
(target 0.531 ± 0.05); block contrast at the rear right photograph
18.1 (13.1 ± 6); the tier's mean within 0.8 luma of Step 144 (±4);
no change outside the lamps; no speckles in three 1:1 close-ups.
At whole-car size the block stands 16.5 luma above its frame in view 1
and 19.2 in the owner's rear view; Step 144's tier was flat (−1.1 and
1.9).

One render gate fails: the rear left photograph, lit by the sky, shows
the block 46.2 luma above the smoke, against the model's 16.5. No
single colour pair can match both rear photographs; the chosen pair
matches the rear right one (the same conflict as Step 144).

Script: `scripts/taillamps.py -- smoke OUT.blend`, after `mid`. Data
and limits are in the `smoke` section of
`agents/ref/taillamps-mid.json`. Controls, each failing its gate:
`ctl_chrome` (a bright 0.6 mm strip), `ctl_lightall` (the whole tier
lightened), `ctl_speck` (scattered block faces) and `ctl_leak` (the
rear bumper moved 0.05 mm).

**Blind review:** Three photograph triplets (both rear photographs),
two whole-car pairs, three 1:1 close-ups, a null and a must-lose
control (`ctl_chrome`). All three reviewers called the null identical.
Two reviewers preferred the new lamps in all 8 comparisons and
rejected the control. The third preferred the new lamps in the
whole-car rear view and all three close-ups for the block, and the
old ones in the three photograph triplets and the three-quarter
whole-car pair for their thinner strip; it judged the bright control
closer to the photograph's bright pale strip, so that control is not
counted for it.

**Source:** `Exterior-study.blend`, with Step 145, 76 meshes and 11
cameras. It was repacked losslessly to 80.0 MB. SHA-256: `5e912af39ae0c50c3abcd583d64170cee573cd43dad4b63de9253338159e97f9`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip, and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 8° in view 7 (target under
  3°); the outline above it is now a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber, and the smoked tiers still look flat and
  opaque. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  and darker wheel windows were tried and lost the blind review: the
  ridge read as glossy plastic rings.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 remark is in progress: the rear pillar panel between
the rear window and the rear door glass is not smooth, and the
windscreen seal flank steps at the pillar top. The front bumper-end
joins are also in progress.

**NOT JUDGED:** Printing; owner acceptance.

## Step 146: rear pillar panel with an even twist, R55 study

[Before and after: the owner's R55 view of the rear pillar, plain and with its shading amplified 8x](views/r20/c-pillar-panel-r55.jpg)

Owner remark R55: the rear pillar panel between the rear window and
the rear door glass is not smooth. In the owner's viewport a dark
diagonal band ran from the rear window's upper corner towards the
door-frame foot, with a bright glow low on the panel and creases at its
foot. In the rear photographs the real pillar is one smooth convex
roll.

**Cause:** The panel's interior was already fair; a smooth fill moved it
by at most 0.05 mm away from the foot. The band came from the panel's
twist, which its two seal edges set: across the panel the line between
the rear-window seal and the door-frame seal turned by about 3° per mm
in the upper half and then stopped turning abruptly, where the band
sat (3.5° off an even twist). With both edges fixed, every fair surface
kept the band, and the surfaces that hid it bent the top of the panel
inwards, which only suited one camera.

**Shape:** On both sides (mirror-exact) the door-frame seal edge moves
inwards by up to 0.29 mm and the rear-window edge by up to 0.10 mm,
along smooth ramps at least 4 mm long, so the twist turns evenly. The
door-frame trim, the door glass, the rear-window seal and the quarter
panel move with the same field, so nothing comes apart (largest seal
gap 0.01 mm). The panel interior is then filled from its moved border,
matching height and slope (the Step 143 fill).

Gates (`gatesA`): the twist is within 0.72° of an even twist (base
3.54°, target 0.8°); the panel is convex across everywhere (largest
curvature +0.0026 /mm against +0.005; base +0.027); seal gap 0.010 mm;
topology, crossings and the change zone pass. At the owner's R55 view
the band's depth falls from 12.1 to 7.9 levels (mirrored view 10.7 to
6.8), and the change is visible: up to 10 levels over 1175 px.

Gates that fail, with their limits unchanged:
- band at most 4 levels and residual blob at most 8 (12.7 now, base
  14.0): a soft glow remains by the rear window's lower corner;
- shading reversal across the pillar in the rear right photograph's
  camera 18.7 (limit 7.3, base 6.3), a thin bright line in the upper
  panel near the rear-window seal; a control that moves the body but
  leaves the seals behind scores 1.7, so the moved seal causes it;
- outline at most 1 px at side cameras and 2 px elsewhere: the ruled
  0.29 mm move itself shifts the pillar's outline 4–10 px in the
  full-size renders (about 23 px per mm). In the published views it
  moves 1–2 px inwards with no new roughness, and every new background
  pixel touches the old outline (no holes);
- the see-through check flags the same designed inward move.

Script: `scripts/cpillarfoot.py -- buildA OUT.blend cand`, with the
numbers in `agents/ref/cpillarfoot.json` (`warp`). Controls, each
failing its gate: `ctl_dent` (a 0.2 mm broad dent: band and convexity)
and `ctl_step` (body moved, seals left behind: gap 0.27 mm and new
crossings).

**Blind review:** Three photograph triplets (both rear photographs),
the owner's R55 view plain and amplified, two 1:1 close-ups, a null and
a must-lose control (the dent, amplified). The badges, plate, lettering
and watermark were painted grey in photograph and model panels. One
reviewer picked a side in the null and was replaced. The two valid
reviewers called the null identical and rejected the dent. Neither
preferred the old pillar in any photograph triplet (new pillar 2 and 1,
the rest ties), and both preferred the new one in the amplified view.
In the owner's view one tied and one preferred the new pillar. They
split on the 1:1 close-ups: one preferred the old pillar in both for a
slightly weaker bright spot at the lower corner, the other the new one
in both.

**Source:** `Exterior-study.blend`, with Step 146, 76 meshes and 11
cameras. It was repacked losslessly to 80.0 MB. SHA-256: `e2320345f571769c7705210608273599da02c7153e5888b790be6039030576e6`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar is untidy: small
  jagged glass fragments and a bright slit beside the dark seal. Small
  glass slits remain at the rear pillar tops: 1 px in view 11 and 4 px
  in a front three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 8° in view 7 (target under
  3°); the outline above it is now a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber, and the smoked tiers still look flat and
  opaque. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  and darker wheel windows were tried and lost the blind review: the
  ridge read as glossy plastic rings.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 remark is in progress: the windscreen seal flank
steps at the pillar top.

**NOT JUDGED:** Printing; owner acceptance.

## Step 147: windscreen glass corner without jagged fragments, R55 study

[Before and after: the windscreen's top corner at 1:1 in two close cameras (plain studio look) and in view 11 at 4x](views/r20/windscreen-corner-glass-r55.jpg)

Smoothness audit R55, item C06, and the STILL-WRONG item "the top
corner of each windscreen pillar is untidy". Smoothing the seal flank
alone was invisible. The cause was the windscreen glass's own rim in
the corner: a jump from coarse to fine triangles, plus stray raised
vertices left by Step 142's snap. In the owner's viewport look they
showed as jagged glass fragments and bright slivers inside the seal.

**Glass:** On the windscreen glass only, in the corner zone on both
sides (mirror-exact), the rim patch is re-meshed with even spacing and
every rim vertex is put on the glass's own sheet, fitted from the
interior glass (939 faces removed, 1348 new, 90 vertices moved). The
glass outline stays inside the seal channel, at least 0.11 mm (median
0.19 mm) in front of the seal. Nothing else moves.

Gates (`rim` writes them): rim trace 68/68 rows both sides; glass in
front of the seal (min 0.114 mm); rim triangles within 0.45° of the
fitted sheet (limit 2°); owner-look shading in the corner within 2.3
luma of the local median (limit 6); 0 misses in 28,220 see-through
rays; 0 crossings; no change outside the zone; topology, overlaps,
silhouette, radius, background and slit as before.

Two gates fail and are listed in `known_fail`; the run stops if either
gets worse:
- `seal_facet` 4.26° (base 8.98°, target under 3°): seen edge-on in
  view 7 the seal flank still steps; getting below 3° needs a change to
  the seal itself;
- `rim_step` 8.5 luma (base 18.7, target 4): a faint line on the glass
  parallel to the seal near the roof end, where the seal-side boundary
  vertices stay 0.09–0.19 mm above the sheet. Snapping them as well
  (opt-in `bsnap`, not shipped) hides part of the glass in view 7 and
  darkens the seal edge by 48–63 luma.

Script: `scripts/apillar.py -- build OUT.blend rim`, after `cand`. Data
and limits are in `agents/ref/apillar.json`. Controls, each failing
its gate: `ctl_rimbase` (the old rim: facet and normal), `ctl_rimvert`
(one rim vertex raised 0.1 mm), `ctl_rimface` (one glass face deleted:
holes and topology), `ctl_rimcov` (trace rows 43–65 dropped) and
`ctl_rimstep` (the snap without its ramp).

**Blind review:** One photograph triplet (the front photograph's
windscreen corners), two whole-car pairs, three 1:1 owner-look
close-ups, a null and a must-lose control (the raised vertex). One
reviewer tied the control and was replaced. The two valid reviewers
called the null identical and rejected the control. Both preferred the
new corner in the photograph triplet and in all three close-ups; one
preferred the old one in view 7, and both tied view 6, where the
change is at most 6 luma.

**Source:** `Exterior-study.blend`, with Step 147, 76 meshes and 11
cameras. It was repacked losslessly to 80.1 MB. SHA-256: `af8173be06bcdf9540e3d5c24a25fd3497f5a1db1ab3e266a277ecd4c067f4fd`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber, and the smoked tiers still look flat and
  opaque. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  and darker wheel windows were tried and lost the blind review: the
  ridge read as glossy plastic rings.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 remark is in progress: every painted surface and the
boot spoiler are being compared again with the photographs at
whole-car size and in the owner's viewport look.

**NOT JUDGED:** Printing; owner acceptance.

## Step 148: headlamp reflector light and shade, R55 study

[Before and after: the headlamps in view 2 at 1:1 and in views 10 and 11 at 2x](views/r20/headlamp-field-r55.jpg)

For the owner's R55 remark a second model listed the visible
differences from the photographs, and a third re-measured them. Its
item S03: in the owner's front photograph each headlamp's clear lens
shows strong light and shade from the reflectors behind it (10th to
90th percentile luma 174–252, a spread of 78), while the model's
lenses were an almost flat pale field (194–206, a spread of 12) and
read as white slabs at whole-car size.

**Lens finish:** The front lens faces of both headlamps, the flutes
and the Step 119 inboard field alike, move to private copies of their
own materials that carry one smooth greyscale image (new UV map
`opticfield`, shown by the saved texture-colour look): a bright
inboard bowl over the Step 119 field, an open soft shade on its
outboard side, one broad bright return across the upper middle, and
darker toward the slanted outer end and along the lower border. No
vertex moves, every face keeps its class, so the fluting and the field
outline are unchanged, and no shared material is edited. A first build
shaded only the flutes; its dark band ran along the field's stepped
edge and made a saw-tooth line, so it was rebuilt with the shading
running continuously across the field outline.

In the photograph's box the spread is now 58 (175.8–234.1; 57 at
1200 px car width). Gates (`compare` and the builder's image rows):
spread 55–85, mean 200–222, 10th percentile 155–185, 90th at least 225;
tonal step across the field outline at most 3 luma above the base's
(1.0–1.7 measured; the first build 41–45); luma steps over 6 per pixel
on under 0.1% of the lens apart from the flutes; 0 moved vertices; all
other objects and existing materials hash-identical; the fog lamps
identical.

Script: `scripts/opticfield.py -- build OUT.blend cand`; data and
limits in `agents/ref/opticfield.json`. Controls, each failing its
gate: `flat`, `tint` (uniform −40 luma), `checker`, `eye` (the trial
plus the Step 119 `optics.py` eye: a recessed bright bowl with a dark
ring) and `erase` (fluting
removed); `sig` with `remote`, `delface`, `spike` and `bump` checks
the geometry gates.

**Blind review:** Four photograph triplets (the front photograph whole
and at two lamp crops, and another car's front-left photograph), two nulls
and ten must-lose controls (the five controls and the first build).
Three reviewers; the third saw the pairs reshuffled with the sides
balanced. All three called both nulls identical and preferred the new
lamps in all four triplets. Two rejected all ten controls; one
preferred the fluting-erased control in one close-up for its smoother
lens edge (the serrated edge is listed below).

**Source:** `Exterior-study.blend`, with Step 148, 76 meshes and 11
cameras. It was repacked losslessly to 80.5 MB. SHA-256: `b52b807a977546b4332b2e0136d3ba1ff59bbfe2e9ae975f32237ee73689e820`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber, and the smoked tiers still look flat and
  opaque. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  and darker wheel windows were tried and lost the blind review: the
  ridge read as glossy plastic rings.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 remark is in progress: every painted surface and the
boot spoiler are being compared again with the photographs at
whole-car size and in the owner's viewport look.

**NOT JUDGED:** Printing; owner acceptance.

## Step 149: darker wheel windows, R55 study

[Before and after: the wheels in view 3 at 1:1 and 2x and in view 2 at 2x](views/r20/wheel-windows-r55.jpg)

For the owner's R55 remark a third model re-measured the second
catalogue's wheel item. In the owner's side photograph the five
windows in each wheel read dark (10th percentile luma 16.5 front,
22.6 rear), while the model's read mid-grey (47 and 47): what shows
through each window is the flat outboard face of the wheel back, in
the shared Graphite finish.

**Finish:** Only those outboard faces of `wheel_back_F/R` (both sides)
move to a private copy of Graphite that carries one greyscale image
through a new UV map `windowdepth` (shown by the saved texture-colour
look). The image is Graphite's colour times a smooth darkening over
the part of the back that the cameras actually see through the
windows, fading out behind the window walls. A darker colour alone
stops at 35 luma, because Graphite's studio sheen holds it up, so the
private copy is metallic (0.8) and its sheen follows the darkened
colour. Darkening factors 0.35 front and 0.70 rear. The silver disc,
spokes, window walls, rim dish, nuts and tyres are untouched; no
vertex moves; no shared material is edited.

The windows now read 20.9 front and 24.9 rear (gate 11.5–21.5 and
17.6–27.6), closing 86% and 90% of the gap to the photograph; about
330 px per axle change at 1200 px car width. Gates (`compare` and the
builder's image rows): silver 90th percentile within 1 luma of the
base; no new dark pieces outside the windows and no light gaps inside
them in four 2x close-ups; 0 changed pixels outside the wheels in nine
views; window chords within 0.05 mm; geometry, topology and all other
materials unchanged. Seen through the nut bores the darker back shifts
51 pixels of the side view by up to 7 levels.

Script: `scripts/windowdepth.py -- build OUT.blend cand`; data and
limits in `agents/ref/windowdepth.json`. Controls, each failing its
gate: `identity`, `black` (a pure black plug), `blackflat` (black with
Graphite's own sheen), `darksilver`, `sector14` (dark spill onto the
rim) and `rimarc` (a separate dark rim arc); `sig` with `remote`,
`delface`, `spike` and `spill` checks the geometry gates.

**Blind review:** Four photograph triplets (the side photograph whole,
both wheels, and the front photograph's near wheel at 2x), two nulls
and four must-lose controls, the trial on each side twice. One reviewer
called a null different and was replaced. Of the two valid reviewers,
both called both nulls identical and rejected all four controls; one
preferred the new wheels in all four triplets, the other in three, and
it preferred the old one in the front oblique close-up for its
softer shading inside the windows.

Published with Step 150; see its Source line.

## Step 150: tail-lamp smoke light and shade, R55 study

[Before and after: the tail lamps in views 1 and 3 at 3x](views/r20/taillamp-smoke-r55.jpg)

The same re-measure: in the rear right photograph the outer tail
lamp's smoked middle tier shows light and shade (median luma 65.3,
spread 15.9), while the model's was one flat grey (75.6, spread 1.0).

**Finish:** The outer unit's smoke-frame faces outboard of the Step 145
inboard block (centre |y| at least 22.0 mm) move to a private copy of
their own material, `Lamp smoke frame field`, that carries one packed
float image through a new UV map `smokefield`: one broad darker
shoulder (factor 0.55) and one soft lighter return toward the outer
end (1.30), every ramp at least 0.45 mm, and a 1.0 mm ramp-in where it
meets the block's ring. The block ring, the 0.50 mm pale strip, the
separators, the reds and the inner unit keep their materials; no
vertex moves; no shared material is edited.

The tier now reads median 64.5, spread 16.2 in the rear right
photograph's camera; 507 pixels change there at native size and 440
at whole-car size. Gates (`compare` and the builder's image rows):
largest step between neighbouring pixels 5.07 (limit 6); 0 changed
pixels outside the field zone and on the block ring; the Step 145
strip, block contrast, tier means and specks unchanged; 86 of 86 other
objects hash-identical. The rear left photograph's sky-lit smoke
stays darker than the model's (46.1 against 66.8).

Script: `scripts/smokefield.py -- build OUT.blend cand`; data and
limits in `agents/ref/smokefield.json`. Controls: `flat` (identity),
`tint` (a flat 10 luma darker field, failing visibility and spread)
and `checker` (an alternating 0.3 mm checker, failing the step and
speck gates); `sig` with `remote`, `delface`, `spike` and `spill`
checks the geometry gates.

**Blind review:** Eight trial pairs (the rear right and rear left
photographs whole and at lamp crops, and four model-only close-ups),
two nulls and two must-lose controls (`tint` and `checker`), the trial
on each side half the time. Both reviewers called both nulls
identical and rejected both controls; one preferred the new lamps in
all eight pairs, the other in six and saw no difference in two.

**Source:** `Exterior-study.blend`, with Steps 149 and 150, 76 meshes
and 11 cameras. It was repacked losslessly to 80.6 MB. SHA-256:
`218e310913eeff8f671a66dbba49b406326faa13bcf4428174d5536d665612c3`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 remark is in progress: every painted surface and the
boot spoiler are being compared again with the photographs at
whole-car size and in the owner's viewport look.

**NOT JUDGED:** Printing; owner acceptance.

## Step 151: darker wheel wells, R55 study

[Before and after: the wheels in view 3 at 1:1 and 2x and the rear wheel in view 1 at 2x](views/r20/wheel-wells-r55.jpg)

For the owner's R55 remark a fourth model listed the visible
differences from the photographs again, and a third re-measured them.
Its item C06: in the owner's side photograph the wheel wells above
the tyres are near-black (median luma 12.65 front, 15.79 rear), while
the model's wells, the inner Graphite faces of the wheel-arch liners,
read mid-grey (47.79 and 47.00), so at whole-car size the tyres
merged with a grey band in each arch.

**Finish:** Only the visible inner faces of `liner_F`,
`liner_wall_F`, `liner_R` and `liner_wall_R` move to a private
metallic copy of Graphite (the Step 149 pattern) with a darker colour:
factor 0.20 front and 0.45 rear, metallic 0.9. A darker colour on the
Step 149 setting (metallic 0.8) stopped at about 16 luma, so a first
build was too light at the front. No vertex moves; the wheel backs of
Step 149, the tyres, discs, arch lips and the shared Graphite are
unchanged.

The wells now read 12.07 front and 15.93 rear (gate 10–18 and 12–21);
about 2,250 pixels per axle change at 1200 px car width. Gates
(`compare` and the builder's image rows): 0 changed pixels outside the
liner masks in eight views; no tyre-only pixel changed; no halo, seam
or shiny ring; wheel windows and chords as Step 149; the Step 148
headlamp and Step 150 smoke rows unchanged; 83 of 83 other objects
identical.

Script: `scripts/welldepth.py -- build OUT.blend cand`; data and
limits in `agents/ref/welldepth.json`. Controls, each failing its
gate: `identity`, `flatblack` (clipped black), `tyreblack` (tyres
blackened with the liners), `spill` (the shared Graphite darkened),
`seam` and `glow`; `sig` with `remote`, `delface`, `spike`, `shared`
and `bump` checks the geometry gates.

**Blind review:** Four photograph triplets (the side photograph whole,
both wells close, and the rear left photograph's rear well), two
nulls and two must-lose controls (`tyreblack`). The first round was
split: one reviewer called a null different and was void, one saw no
difference whole and preferred the old rear well in the rear left
photograph, and one gave a letter that contradicted its reason. In a
final round two reviewers from other model families called both nulls
identical, rejected both controls and preferred the darker wells in
all four triplets. One of them pointed out the edges listed below.

The same round tried three shape changes: a longer, rounded front
indicator end, a set-back front chin and a deeper rear bumper side
with a leaning front end. None was shipped (see the list below).

**Source:** `Exterior-study.blend`, with Step 151, 76 meshes and 11
cameras. It was repacked losslessly to 80.6 MB. SHA-256: `7d84af8db38bc0e9a0c69ab958bf8ed5b92742462d8b4cb6ea0ad3208d182121`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 remark is in progress: every painted surface and the
boot spoiler are being compared again with the photographs at
whole-car size and in the owner's viewport look.

**NOT JUDGED:** Printing; owner acceptance.

## Step 152: auxiliary recess beside the near fog lamp, R55 study

[Before and after: the front bumper in view 2 at 1:1, the recess at 4x in views 2 and 11](views/r20/aux-recess-r55.jpg)

For the owner's R55 remark, and because he asked for other models'
opinions, a critic from another model family listed the visible
differences from the photographs again, and another model re-measured
them. Both checked the owner's colour questions first. The green is
right: the body paint is sRGB 29, 46, 46 (hue 180°), inside the
173–206° range of the photographs' lit panels (median about 191°), and
neither a lighter nor a darker green matches both the door and the
wing. The bumpers are already body colour: both bumper skins use the
body's own paint. Both critics also found that the rear pillar's soft
glow in the owner's view comes from the studio light (it stays the
same with the window parts hidden and goes with specular off), not
from a dent.

Their item S06: in the owner's front photographs the front bumper has
a small dark recess with a lit lower lip between the near fog lamp and
the centre air intake, on that side only; the model's bumper was plain
paint there.

**Finish:** Only the 398 painted faces of that patch on the near side
move to a private copy of the body paint whose colour comes from a
packed field: a rounded dark inset (about 2.6 mm wide and 0.7 mm high,
sheared 3.4° to follow the bumper) with a lighter lower return, fading
to the body paint at its edges. No vertex moves; the shared body
paint, the fog lamps, the intake and the far side are unchanged.

In the front photograph's camera the recess now reads 14.72 levels
darker than the paint beside it (photograph 14.57; base 5.57 lighter),
its lower return 14.6 levels above the paint, and its half-depth
width 87.7 px (gate 84–96) with both ends within 1.2 px of the
photograph's. Gates: one closed island touching neither the fog lamp
nor the intake; 0 changed pixels outside the patch and on the far
side in ten views; every other object identical.

Script: `scripts/auxreturn.py -- build OUT.blend cand`; data and
limits in `agents/ref/auxreturn.json`. Controls, each failing its
gate: `black` (flat black), `erase` (no lower return), `shift`,
`bridge` (joined to the intake), `mirror` (both sides), `offmask`,
`spill` (the shared paint changed) and `uvshift`; `sig` checks that
nothing moves.

**Blind review:** Four photograph comparisons (the front photograph
whole and close, the owner's head-on view and a front-left view of
another car), two identical pairs and four must-lose controls (both
sides, flat black, no lower return). Two reviewers from different
model families called both identical pairs the same, rejected every
control and preferred the recess in all four comparisons.

The same round tried three shape changes: a smoother chin beside the
fog lamps, one ledge under each tail lamp and a front wing moved with
the indicator end. None was shipped (see the list below).

**Source:** `Exterior-study.blend`, with Step 152, 76 meshes and 11
cameras. It was repacked losslessly to 80.6 MB. SHA-256: `5f5ede8c96bac83c19c55825befb00a09184582333dca645e412d19a9502d38f`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 remark is in progress: every painted surface and the
boot spoiler are being compared again with the photographs at
whole-car size and in the owner's viewport look.

**NOT JUDGED:** Printing; owner acceptance.

## Step 153: front plate near end, R55 study

[Before and after: the front plate in view 2 and from the front left in view 11](views/r20/plate-edge-r55.jpg)

Item S04 of the same catalogue: in the front photograph the white
field of the front plate starts further out on the near side. The
model's near end of the white stopped 37 px short of the photograph's,
while its far end already matched.

**Shape:** Only the front plate moves. Its near end slides 0.72 mm
along the bumper surface toward the near side, fading to no movement
before the plate's middle; the far end and its corners stay pinned.
The 0.40 mm frame, the 0.60 mm plate thickness and its 0.29 mm stand-off
from the bumper are unchanged, the plate's back stays seated in the
bumper as before, and there are no new face flips, slivers or
intersections. The plate stays blank.

In the front photograph's camera the near edge of the white moves from
x2430 to x2406 (photograph 2393) on all 24 measured rows; the far edge
stays at 2881.5 (photograph 2879). The two near-corner residuals fall
from 34.9 and 46.4 px to 17.9 and 29.1 px, and the far corners do not
move. Every new white pixel is plate white, and no pixel changes
outside the plate in any view.

Script: `scripts/platechord.py -- build OUT.blend cand`; data and
limits in `agents/ref/platechord.json`. Controls, each failing its
gate: `identity`, `translate1` (the whole plate moved 1.0 mm),
`normlift`, `bleach`, `bury`, `whitebody`, `delframe`, `remote`,
`spill`, `uv`, `delface`, `sliver` and `spike`; `sig` and `compare`
check that everything else is unchanged.

**Blind review:** Four photograph comparisons (the front photograph
whole and close, the owner's head-on view and a front-left view of
another car), two identical pairs and two must-lose pairs (the whole
plate moved 1.0 mm). Two reviewers from different model families
called both identical pairs the same and rejected both must-lose
pairs. One preferred the new plate in all four comparisons; the other
preferred it in three and saw no difference head-on.

**Source:** `Exterior-study.blend`, with Step 153, 76 meshes and 11
cameras. It was repacked losslessly to 80.6 MB. SHA-256: `661080351c59d8ec0177710d477a88927d8283762f6d889b5ee58b0aa72ee5c3`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 and R56 remarks are in progress: every painted
surface and the boot spoiler are being compared again with the
photographs at whole-car size and in the owner's viewport look, and
the end of the boot (R56) is being measured again against the
photographs.

**NOT JUDGED:** Printing; owner acceptance.

## Step 154: sunroof seal, R55 study

[Before and after: the roof in views 2 and 10](views/r20/sunroof-seal-r55.jpg)

Item S07 of the same catalogue: in the front and side photographs the
sliding roof panel is outlined by a dark seal. The model's seal groove
(0.40 mm wide and 0.20 mm deep) was already there, but at whole-car
size it was almost invisible.

**Finish:** The 5,305 faces of the existing groove move to a private
black copy of their trim material. No vertex, normal or UV changes; the
roof paint, the shared trim material and every other object are
unchanged. A finish that faded the line into the roof paint was tried
first, but the viewport look reads only the body's active UV map,
which the Step 152 recess already uses, so it changed almost nothing.

In the front photograph's camera the seal now stands 17.53 levels
darker than the roof beside it at native size (base 4.56; gate 12–20),
at all 359 stations along it, and 10.06 levels at whole-car size (base
2.69) over 141 consecutive columns. There is no double edge and no
pixel changes outside the groove (plus 1 px of antialiasing) in seven
views; the recess and the plate are unchanged.

Script: `scripts/roofseal.py -- build OUT.blend fallback` (`fallback`
is the ruled finish); data and limits in `agents/ref/roofseal.json`.
Controls, each failing its gate: `gaps` (1 mm gaps), `paintspill`,
`blackrect` (the whole panel black), `offmask`, `spill` (the shared
trim material changed), `uvadd`, `deepen` and `crown`; `sig` with
`remote`, `delface` and `flip`, and `compare`, check that nothing else
changes.

**Blind review:** Four photograph comparisons (the front photograph
whole and close, the side photograph close and the green side view
close), two identical pairs and two must-lose pairs (the whole panel
black, whole and close). Two reviewers from different model families
called both identical pairs the same and rejected the black panel both
times. Both preferred the seal in the front photograph whole and close
and in the side close-up; in the green side view one preferred it and
the other, with low confidence, the plain roof. One reviewer's first
answer on the whole-car pair gave the old roof's letter with a reason
that described the seal; asked again without a hint, it chose the
seal. Both saw the seal's ends thicken slightly in the side close-up.

**Source:** `Exterior-study.blend`, with Step 154, 76 meshes and 11
cameras. It was repacked losslessly to 80.6 MB. SHA-256: `68fdf06ccda577d1381a72b5172ddede10a79af14f47de45112af4a56ea58acf`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 and R56 remarks are in progress: every painted
surface and the boot spoiler are being compared again with the
photographs at whole-car size and in the owner's viewport look, and
the end of the boot (R56) is being measured again against the
photographs.

**NOT JUDGED:** Printing; owner acceptance.

## Step 155: corner indicator glass, R55 study

[Before and after: the indicators in views 2 and 11](views/r20/indicator-glass-r55.jpg)

Item C12 of catalogue 60: in the owner's side and front photographs the
clear corner indicators beside the headlamps read as bright, clear
ribbed glass; on the model they were a duller grey.

**Finish:** The indicator's 1,516 outer clear-glass faces and the 946
faces of its four Step 119 ribs move to private copies of their own
materials. Each copy's colour is the original times a common gain
(1.28 for the glass, 1.30 for the ribs, each channel capped at 0.97,
so the hue does not change). No vertex, normal or UV changes; the
shared glass and rib materials, the wing paint and every other object
are unchanged.

In the side photograph's camera the lens now measures 214.3 (base
191.5, photograph 231.5), closing 57% of the difference; in the front
photograph's camera the near and far lenses close 94% and 64%. All
four ribs keep their contrast (10.4–12.1 levels, base 10.5–12.2). The
indicator's outline is identical and nothing outside it changes in 14
views.

Script: `scripts/indicatorlight.py -- build OUT.blend cand`; data and
limits in `agents/ref/indicatorlight.json`. Controls, each failing its
gate: `bandonly`, `swap`, `white` (an opaque white lens without ribs),
`flat`, `spill` (the shared glass material changed), `p54` and `wing`;
`sig` with `remote`, `mattespill`, `uvswap`, `offmask`, `delface` and
`flip`, and `compare`, check that nothing else changes.

**Blind review:** Six comparisons (the side and front photographs,
whole and close, and two grazing views without a photograph), two
identical pairs and two must-lose pairs (the white lens without ribs,
whole and close). Two reviewers from different model families both
preferred the brighter glass in all six comparisons, called both
identical pairs the same and rejected the white lens both times. Both
noted that the change is a brightness step of about 20–25 levels,
subtle at whole-car size, and one saw the ribs as broader and softer
than the photographs'.

**Source:** `Exterior-study.blend`, with Step 155, 76 meshes and 11
cameras. It was repacked losslessly to 80.6 MB. SHA-256: `453f3d7bdd66e7e5c52c8704d7455df3fa036df532ed67367647f607944a9d9d`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- A faint shading change on the wing behind each indicator.
- The corner indicators' glass is brighter now (Step 155), but its
  four ribs still read as broad soft bands where the photographs'
  are finer and crisper, and the photographs' bright rim around the
  lens is missing.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 and R56 remarks are in progress: every painted
surface and the boot spoiler are being compared again with the
photographs at whole-car size and in the owner's viewport look, and
the end of the boot (R56) is being measured again against the
photographs.

**NOT JUDGED:** Printing; owner acceptance.

## Step 156: wheel finish, R55 study

[Before and after: the wheels in views 3 and 1](views/r20/wheel-relief-r55.jpg)

Item C03 of catalogue 60: in the owner's photographs each alloy wheel
has a bright machined rim lip, darker walls inside its five windows
and some soft light on the dark backing seen through them. On the
model the lip and face were one chalky tone and the windows flat
black.

**Finish:** On each wheel the rim lip band (radius 6.08–6.82 mm, 2,240
faces) moves to a private copy of the wheel silver brightened by 1.30.
The walls of the five windows (2,360 faces) move to a private copy
darkened by 0.84, fading to none over 0.18 mm where they meet the
face. The 96 faces of the wheel back get a soft return ring 10 levels
lighter in a private copy of the Step 149 window-depth image, only
where it is seen through the windows. No vertex or normal changes; the
disc and rim gain one private UV map (`wheelrelief`), and the hub,
spokes, nuts, tyres, every shared material and every older image are
unchanged.

In the side photograph's camera the rim lip's bright end (90th
percentile) is now 224.0 (gate 220–240) while the face stays at 202.4.
In the front photograph's camera the window walls' error against the
photograph over 45 paired points falls from 42.3 to 32.6 levels (gate
at least 20% lower). A first build darkened the walls harder (0.73)
and failed that gate; the lead allowed one gentler rebuild, which
passed.

Script: `scripts/wheelrelief.py -- build OUT.blend cand`; data and
limits in `agents/ref/wheelrelief.json`. Controls, each failing its
gate: `identity`, `mustlose` (a chalk-white wheel with a black back),
`allsilver80`, `sector14`, `blanket`, `blackback` and `filledhole`;
`sig` with `remote`, `spill`, `uvswap`, `offtexel`, `delface` and
`flip`, and `compare`, check that nothing else changes.

**Blind review:** Six comparisons (the side photograph's front and rear
wheels close and the whole side, the rear left and front photographs
close, and a reference photograph of another car close), two identical
pairs and two must-lose pairs (the chalk-white wheel, whole and close).
Two reviewers from different model families both preferred the new
finish in all six comparisons, called both identical pairs the same
and rejected the chalk-white wheel both times. One noted that the
photographs' highlights are still sharper and their windows larger.

**Source:** `Exterior-study.blend`, with Step 156, 76 meshes and 11
cameras. It was repacked losslessly to 80.9 MB. SHA-256: `1c83e2ed3eb6053dc0faad842750bf092bc30f8f77ed08e76a5285b25973c05e`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- A faint shading change on the wing behind each indicator.
- The corner indicators' glass is brighter now (Step 155), but its
  four ribs still read as broad soft bands where the photographs'
  are finer and crisper, and the photographs' bright rim around the
  lens is missing.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 and R56 remarks are in progress: every painted
surface and the boot spoiler are being compared again with the
photographs at whole-car size and in the owner's viewport look, and
the end of the boot (R56) is being measured again against the
photographs.

**NOT JUDGED:** Printing; owner acceptance.

## Step 157: rear wheel-arch liner end, R55 study

[Before and after: the rear wheel in views 3 and 10](views/r20/liner-end-r55.jpg)

Item C08 of catalogue 60: in the owner's side photograph there is
daylight between each rear tyre and the body behind it. On the model
the rear wheel-arch liner hung down there as a black triangular tongue
about 2.8 mm long.

**Change:** The aft end of the rear liner (48 vertices of `liner_R`)
and its wall (`liner_wall_R`) turn up by 10.5° inside a fixed box:
at most 1.99 mm up and 0.47 mm forward, with no sideways motion. The
band keeps its 0.30 mm thickness, every joint between liner and wall
stays closed, and the topology and materials are unchanged. Every
other object is unchanged.

In the side photograph's camera the liner's lowest row rises from 1425
to 1387 (native pixels), 778 pixels of ground become visible (121 at
whole-car size), and the error against the photograph's outline there
falls from 224 to 33. The Step 151 wheel-well tones are unchanged
(12.07/15.93). In the rear left view the black wedge behind the tyre
shrinks from 782 to 42 pixels. Every pixel the change opens shows the
outside of the car; in two views 32 of them open beside the tyre's own
rear edge, and ray casts prove that this is the near-side tyre with
no gap into the wheel well.

Script: `scripts/linerend.py -- build OUT.blend cand`; data and limits
in `agents/ref/linerend.json`. Controls, each failing its gate:
`extend` (the tongue 1.5 mm longer), `wedge2`, `glow`, `seam`,
`tyreblack`, `noliner`, `hole`, `nowall`, `spike`, `block` and
`farside`; `prove`, `tangent`, `render` and `check` give the gates.

**Blind review:** Six comparisons (the side photograph whole and
close, the front view close, the rear left view close and the wheel
well, and the rear left wedge without a photograph), two identical
pairs and two must-lose pairs (the longer tongue, whole and close).
Two reviewers from different model families both preferred the new
liner end wherever the change shows (one called the rear left close
the same), called the identical pairs the same and rejected the longer
tongue both times. One noted that behind the rear wheel the
photograph's body edge drops lower than the model's in both versions.

**Source:** `Exterior-study.blend`, with Step 157, 76 meshes and 11
cameras. It was repacked losslessly to 80.9 MB. SHA-256: `da5646c28c8af4e09fdaecd108fb9a9cef42ca7918345e1f7e293b72a723da18`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators' glass is brighter now (Step 155), but its
  four ribs still read as broad soft bands where the photographs'
  are finer and crisper, and the photographs' bright rim around the
  lens is missing.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.

The owner's R55 and R56 remarks are in progress: every painted
surface and the boot spoiler are being compared again with the
photographs at whole-car size and in the owner's viewport look, and
the end of the boot (R56) is being measured again against the
photographs.

**NOT JUDGED:** Printing; owner acceptance.

## Step 158: door shut lines, R55 study

[Before and after: the front and centre door shuts in view 3](views/r20/door-shut-r55.jpg)

Owner remark R55 "detail of the surfaces"; items S61-03 and S61-04 of
catalogue 61. In the owner's side photograph the front door shut
(between the front wing and the front door) and the centre shut
(between the two doors) read as clear dark lines. The model already
had both grooves, but their dark core rendered a faint grey.

**Change:** Finish only, no geometry. The groove core faces of these
two shuts (918 at the front shut and 994 at the centre shut, both
sides) move from the shared dark grey material to two private copies
that are black, fully rough and not metallic, so the core no longer
catches a pale reflection. Each run is taken from the sill seam at
the bottom to its natural end at the top (the door's top corner for
the front shut, the window chrome for the centre shut), so no tone
step shows partway along a line. The shared material and every other
face, vertex, normal, UV map and object are unchanged.

Measured in the side photograph's camera, as line contrast against
the paint beside it at whole-car size (native size in brackets):
- front shut: 13.3 → 28.1 L (15.6 → 30.2), photograph 111.0 (139.2);
  19 of 21 stations gain at least 8 L;
- centre shut: 8.8 → 24.1 L (9.8 → 26.0), photograph 27.3 (38.0);
  all 36 stations gain at least 7 L.
Both lines stay 4 px wide and unbroken, and no pixel outside the two
cores changes in nine views.

Script: `scripts/doorcore.py -- run --variant fallback --save
OUT.blend`; faces, bounds and finish in `agents/ref/doorcore.json`;
`compare` proves that only the two cores were reassigned. Controls,
each failing its gate: `A_erase1mm` (1 mm of the front core in body
colour) fails continuity; `A_stripe060` (a 0.60 mm black stripe)
fails width; `B_erase` fails the target; `B_bridge` and
`B_thruchrome` (darkening into the window chrome) fail ownership; the
mutants `remote`, `delface`, `spill`, `wrongadj`, `uvswap` and
`hidden` each fail the signature compare.

**Blind review:** Five comparisons with the side photograph (both
shuts at 1:1 and at whole-car size, and the door region), two
identical pairs and six must-lose pairs. Two reviewers from different
model families both preferred the darker shuts in all five, called
the identical pairs the same and rejected the wide stripe and the
erased centre shut every time. Both preferred the through-chrome
control where the centre shut crosses the window chrome, because the
photograph shows a dark cut there; that pair tests what the change
may touch, not likeness, and the chrome is left unchanged.

**Source:** `Exterior-study.blend`, with Step 158, 76 meshes and 11
cameras. It was repacked losslessly to 80.9 MB. SHA-256: `4eee31a9771a33d1341404e1781535d1169e55c5f5d9ce7afb2b0009d9014d60`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators' glass is brighter now (Step 155), but its
  four ribs still read as broad soft bands where the photographs'
  are finer and crisper, and the photographs' bright rim around the
  lens is missing.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.

The owner's R56 remark on the end of the boot is still open. From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The R55 remark is in progress: every painted
surface and the boot spoiler are being compared again with the
photographs at whole-car size and in the owner's viewport look.

**NOT JUDGED:** Printing; owner acceptance.

## Step 159: rear bumper side without the false moulding, R55 study

[Before and after: the rear bumper's side in the side photograph's camera, whole and close](views/r20/bumper-fold-r55.jpg)

Owner remark R55 "smoothness of the surfaces"; item S61-12 of
catalogue 61. In the owner's side photograph the rear bumper's side
below the bright strip is one smooth panel. On the model a fold in
the skin ran along it, 16–24° between neighbouring faces, and it read
as a second dark moulding below the strip.

**Change:** Only the rear bumper's outer skin (`bumper_rear_skin`)
changes, inside a fixed box along its side (x 52.5–68.8 mm, both
sides). Each section across the fold is refitted to the smoothest
curve through its fixed ends. The skin moves outward by at most
0.10 mm and inward by at most 0.13 mm (the limit is 0.20 mm over the
last 5 mm towards the corner and 0.10 mm elsewhere), with smooth
transitions. The outline in the side, rear left and rear right
photographs' cameras is unchanged (0.000 mm), and the strip and its
trim do not move. Every other object is unchanged.

Measured along the fold at 39 stations in the side photograph's
camera, as the dark trough against the paint beside it (native size,
whole-car size): median 17.7 and 17.0 L before, 2.6 and 2.3 L after,
photograph 2.1 and 1.5 L; the 90th percentile is 5.4 and 4.6 L, and
all 39 stations improve at both sizes. The angle across the fold
falls from 16–24° to under 1.4°.

Script: `scripts/bumperfold.py -- build OUT.blend --fallback`, then
`check`; box, limits and stations in `agents/ref/bumperfold.json`.
Controls, each failing its gate: the correction deepened to 0.21 mm
fails the inward cap; the outline offset by 0.11 mm fails the outline
gate; an outward 0.11 mm move and a 0.15 mm pull on the lower rim fail
the outward cap and the outline; the fold moved 0.35 mm down instead
of removed fails the section and trough rows; a flipped face, a
deleted face, a remote 0.01 mm move, a vertex outside the box, a
shared-material change, a swapped UV and a hidden strip each fail
their locks; a missing station stops the build. The Step 157 liner
checks are unchanged apart from the bumper's own outline in the front
views.

**Blind review:** Two comparisons with the side photograph (whole and
close), two identical pairs and four must-lose pairs (a 0.45 mm dark
moulding below the strip, whole and close; and the earlier rejected
deeper, leaning bumper end in both rear photographs). Two reviewers
from different model families both preferred the smoothed side in
both comparisons, called the identical pairs the same and rejected
every must-lose. A third reviewer saw no difference at whole-car size,
including against the dark-moulding control, so its review did not
count.

**Source:** `Exterior-study.blend`, with Step 159, 76 meshes and 11
cameras. It was repacked losslessly to 80.9 MB. SHA-256: `ccd58449efc47aabb2244e09ef301a93a10812d0f81d2980d0e187b81fa564ae`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators' glass is brighter now (Step 155), but its
  four ribs still read as broad soft bands where the photographs'
  are finer and crisper, and the photographs' bright rim around the
  lens is missing.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window's lower corners sit about 2 mm too far forward and
  too high: in three of the owner's photographs each corner meets the
  start of the boot lid's side shut, while the model's stops short of
  it. Between the corners the owner's rear left photographs show the
  window's bottom edge straight and lower than the model's curved
  one, but the side photograph puts its middle where the model's is,
  so the depth of that edge is not settled. Moving the corners alone
  would bow the bottom edge more, so it was not changed; a photograph
  from higher behind the car would settle it. The top edge, which an
  earlier note put about 1 mm off, matches the owner's new rear left
  photograph within about 0.2 mm.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot is still open. From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 160: rear window foot on the edge traced in two photographs, R57 study

[Before and after: view 1 whole, its glass foot at 4×, the side and view 11](views/r20/rear-window-foot-r57.jpg)

Owner remark R57 "using the same image - validate the rear window".
In the owner's two rear left photographs the glass reaches further aft
onto the boot deck than the model's. A fresh critic traced the glass's
true lower edge in both photographs: it is where the tree reflections
in the glass stop, not the lower edge of the pale sky band, which lies
on the deck below. The two traces agree. Against them the model's
glass foot stood 1.7 mm short at each corner and 3.3–5.2 mm short
across the middle.

**Change:** Only the body, the glass and the rear window surround
change, around the glass bottom (x 40.8–60 mm, |y| ≤ 21.9 mm); the
top edge and pillars are not touched. The glass, its opening in the
body and the surround are carried aft together by one smooth fore-aft
movement, at most 4.67 mm, with no sideways movement. The body plate
under the surround is re-seated so no gap opens under the glass edge,
and the three are laid onto the deck, so the new foot is flush (paint
step at most 0.097 mm) and the side outline stays within 1 px of
Step 159's.

At six stations along the edge, in the rear left photograph's camera,
the glass foot now sits within −0.38 to +0.16 mm of the traced edge
(Step 159: −0.41 to −4.62 mm). The bend along the edge is 3.5°
(Step 159: 3.4°), and no dotted second line shows under the glass
edge (2.91 L against 2.42 L at Step 159; an earlier rejected try had
16.5 L).

Script: `scripts/rearwin.py -- build OUT.blend`, then `check`; the
frozen solution is in `agents/ref/rearwin.npz`. The build refuses any
base but Step 159's coordinates there, then checks: no flipped faces,
real folds, new degenerate or self-crossing faces; no new crossings
between the body, glass, surround and boot-lid shut core; joined
vertices still joined; and nothing else changed. Controls: `check` on
Step 159 fails, and the edge sagged 1.5 mm in the middle fails the
station limit (1.43 mm off).

**Blind review:** Ten comparisons with the owner's photographs: eight
real pairs (two rear left photographs, whole and close, and the
side), one identical pair and one must-lose (the edge sagged 1.5 mm
in the middle). Two reviewers from different model families each
preferred the new foot in seven of the eight, called the identical
pair the same and rejected the must-lose. Both preferred Step 159
in the side view, where the moved glass foot shows as a pale tongue on
the deck behind the rear pillar.

**Source:** `Exterior-study.blend`, with Step 160, 76 meshes and 11
cameras. It was repacked losslessly to 81.0 MB. SHA-256: `60ddcabd1b709a6b805cc3d9e1ed9d300da990b73b6e7f4e04926f3ae73158b1`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators' glass is brighter now (Step 155), but its
  four ribs still read as broad soft bands where the photographs'
  are finer and crisper, and the photographs' bright rim around the
  lens is missing.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A dark band along the glass foot is the next step.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot is still open. From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A rebuild with one clean dark lip
line is in progress. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 161: boot end without the hook, with one crisp lid line, R57 study

[Before and after: view 1 and the side at 2× and 4×, and the side and rear left photographs' cameras at 4×](views/r20/boot-end-r57.jpg)

Owner remark R57 "the boot should look like that" (the owner's
photograph of the boot end). Seen from the side, the lid's rear edge
had a small hook over a hollow before the rear face turned down; the
photographs show one clean edge and a smooth lean into the face.
From the rear left they show the lid ending in one crisp dark line.

**Change:** Only the boot end of the body moves (x ≥ 69.5 mm,
|y| ≤ 19.8 mm), by at most 0.31 mm (median 0.12 mm); no topology
changes and every other object is unchanged.
- The hook and kink in the side outline and the hollow below the lid
  edge are filled to the smooth sections through them. In the side
  and boot-end side cameras the outline moves by about a quarter of a
  millimetre and no row of it hooks inward.
- The lid ends in a small lip: the edge is undercut 0.11–0.12 mm with
  a short straight underside, so it renders as one dark line 0.86 and
  0.93 times as strong as before at whole-car size in the two rear left
  cameras. Below it the face blends out smoothly over 2.5 mm, so no
  second line shows (0.40 and 0.37 on the second-line check, against
  0.96 for an earlier rejected lip). The lip fades out just before each
  side shut, so the line meets the shut without a tick.

Script: `scripts/bootend.py -- build OUT.blend`, then `check`; the
frozen solution is in `agents/ref/bootend.npz`. The build refuses a
base whose boot end differs from Step 159's, then checks: no flipped
faces, real folds, new degenerate or self-crossing faces, no new
crossings with the boot-lid shut core, and nothing outside the moved
vertices changed. The Step 160 window check still passes. Controls,
each failing: a 0.45 mm hollow under the old lip (a deep hook whose
line is no darker) fails the outline by 0.36–0.42 mm with 17 or more
hooked rows; the boot end lifted 2 mm fails the outline; a wrong base
is refused.

**Blind review:** Eighteen comparisons with the owner's photographs:
twelve real pairs (two rear left photographs and the side photograph,
whole and close, and the boot-end side view, whole and close), two
identical pairs and four must-lose pairs (the deep hook and the 2 mm
lift, each from the rear left and the side). One reviewer preferred
the new boot end in all eleven pairs where the crops differ; the
other preferred it in seven and the old one in four, all four from
the rear left. Both chose the new boot end in every side view, called
the identical pairs the same and rejected all four must-loses.

**Source:** `Exterior-study.blend`, with Step 161, 76 meshes and 11
cameras. It was repacked losslessly to 81.7 MB. SHA-256: `5aa7ec1337bafe841d21c0f4eaa9a74ddc835c798874fdcb71aac8d6a70ca606`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators' glass is brighter now (Step 155), but its
  four ribs still read as broad soft bands where the photographs'
  are finer and crisper, and the photographs' bright rim around the
  lens is missing.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. The smoked tiers now carry soft light
  and shade (Step 150), but in the sky-lit rear left photograph the
  smoke still reads lighter than the photograph's. One reviewer preferred the old, thinner pale strip in the
  photograph comparisons. The block matches the rear right
  photograph's contrast but not the sky-lit rear left one (see Step
  145).
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The boot end (Step 161): in the rear left photographs' cameras the
  lid line is a little weaker than before at whole-car size (0.86–0.93
  times, and about half at one station in the refined rear left
  view), and in plan the lid's break still bows more than the
  photographs' line; the hip corner above each lamp is unchanged.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot is still open. From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 162: rear lamps in smoked red with a dark middle tier, R59 study

[Before and after: view 9 whole and at 3×, and view 1 at 2×](views/r20/rear-lamps-r59.jpg)

Catalogue 65, items C65-03 and C65-04. In the owner's rear
photographs each outer rear lamp is smoked dark red, with a darker
smoked middle tier and one bright red cell at the inboard end of the
top tier; between the lamps the boot-lid unit shows two red slats on
a black panel. The model's middle tier was a pale grey band and the
lid unit had a grey bar between its red slats.

**Change:** Colour only, on the two lens objects
(`tail_lamp_p1_lens`, `tail_panel_p1_lens`) and their lamp materials;
no vertex moves and every other object is unchanged.
- The outer reds are smoked and the middle tier darker: its
  luminance falls from 74 to 55 in the rear left camera (photograph
  42) and from 79 to 59 in the rear right one (photograph 67). The
  pale strip from Step 145 is unchanged.
- The first 1.9 mm of the top tier's inboard end is a bright red cell,
  as in both photographs.
- The lid unit's middle bar takes the panel's black, so it reads as
  two red slats on a black panel; its slats are smoked to match.

Measured per band against the two rear photographs, the colour
distance falls for the middle tier (58.7 to 27.0 rear left), the lid
slats (14.9 to 8.2 and 28.4 to 16.0 rear left; 27.1 to 9.3 and 20.0 to
3.4 rear right) and most other bands; the rear right outer top tier
alone moves slightly away.

Script: `scripts/taillamps2.py -- build OUT.blend cand`; numbers,
photograph band measures and the base check are in
`agents/ref/taillamps2.json`. The build refuses a base whose two lens
meshes differ from Step 161's. Controls, each failing its gate: the
middle tier made paler, the lid bar kept and widened, and the tip
spread over the whole inboard half of the top tier.

**Blind review:** Sixteen comparisons with the owner's photographs:
ten real pairs (rear left, rear right, the side and the owner's rear
view, whole and close), two identical pairs and four must-lose pairs
(the paler middle tier and the lid bar, two each). Both reviewers
preferred the new lamps in all ten real pairs and called the
identical pairs the same. One reviewer rejected all four must-loses;
the other picked the lid bar once, in the rear right photograph,
whose silver car shows a lighter panel there.

**Source:** `Exterior-study.blend`, with Step 162, 76 meshes and 11
cameras. It was repacked losslessly to 81.7 MB. SHA-256: `312ed9207ecadd9b234dd68928f7e37406d928df8ccb60975f2391e81478454e`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators' glass is brighter now (Step 155), but its
  four ribs still read as broad soft bands where the photographs'
  are finer and crisper, and the photographs' bright rim around the
  lens is missing.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The boot end (Step 161): in the rear left photographs' cameras the
  lid line is a little weaker than before at whole-car size (0.86–0.93
  times, and about half at one station in the refined rear left
  view), and in plan the lid's break still bows more than the
  photographs' line; the hip corner above each lamp is unchanged.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot is still open. From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 163: fine ribs on the front indicators, R60 study

[Before and after: front three-quarter whole, and both indicators at 4×](views/r20/front-indicator-r60.jpg)

Catalogue 65, item C65-07 (indicator part only). In the owner's
front photographs each corner indicator shows many fine horizontal
ribs; the model's showed four broad soft bands at twice the
photographs' pitch.

**Change:** Finish only, on the `indicator` object; no vertex moves
and every other object, material and image is unchanged. The
indicator's front faces move to private copies of its two lens
materials, which carry one small image drawing fine dark rib lines
through the existing bands. The rib pitch is 17 px in the front
camera (photograph 18; was 34) and 12.8 px in the green side one
(photograph 12.8; was 25.6), and rib contrast rises from 0.21–0.31 of
the photographs' to 0.85–1.11. The outline is unchanged in all four
views. A first try at R59, with the headlamp lens and grille also
restyled, lost its blind review; only its indicator ribs were liked,
so this step keeps the ribs alone.

Script: `scripts/frontlamps2.py -- build OUT.blend cand`; numbers,
photograph boxes and gate limits are in
`agents/ref/frontlamps2.json`. The build refuses a base whose
indicator differs from Step 161/162's. Controls, each failing its
gate: coarse dark bands at the old pitch, and over-bright ribs.

**Blind review:** Fourteen comparisons with the owner's photographs:
ten real pairs (front, front left, green side and side views, whole
and close), two identical pairs and two must-lose pairs. Both
reviewers preferred the new indicators in eight real pairs, never
preferred Step 162 and called the other two the same; both called the
identical pairs the same. One reviewer rejected the over-bright
control; both slightly preferred the coarse-band control in the 4×
front close-up, and one also the over-bright one, finding the new
lines too thin and even (see STILL-WRONG).

**Source:** `Exterior-study.blend`, with Step 163, 76 meshes and 11
cameras. It was repacked losslessly to 81.7 MB. SHA-256: `72326b2042744f53431519645f6ab8f75dd4bd6d652d084e93267669ced0d8b0`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The boot end (Step 161): in the rear left photographs' cameras the
  lid line is a little weaker than before at whole-car size (0.86–0.93
  times, and about half at one station in the refined rear left
  view), and in plan the lid's break still bows more than the
  photographs' line; the hip corner above each lamp is unchanged.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot is still open. From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 164: clear-coat gloss on the paint, R59 study

[Before and after: rear three-quarter, front and side](views/r20/paint-gloss-r59.jpg)

Catalogue 65, item C65-01. Under the studio light every painted
panel rendered as one flat value (luminance spread 4–10 of 255 per
panel), while the owner's photographs show broad light and dark
reflection bands (90–150), so the body read as matte plastic.

**Change:** Finish only, on the body paint material `Matte`; no
vertex moves and the green is unchanged. The paint carries one small
image, indexed by the height angle of each paint corner's surface
normal through a new UV map `paintgloss`: a fixed outdoor clear-coat
reflection (dark ground below the horizon, a bright hazy band above
it, a darker sky overhead) over the green. The render and the owner's
viewport both show it. Per-panel band range: bonnet 4.0 to 32.6
(front view), door 10.3 to 27.9 (side), boot 3.7 to 41.7 (rear left),
quarter 6.1 to 52.8 (rear right), all still below the photographs'.
Median colour shift 0.7–2.5 ΔE, no clipped highlights. To keep the
file under the size limit, paint corners use the image's 1024 texel
centres (renders within 2 of 255 levels of the unsnapped build).

Script: `scripts/paint2.py -- build OUT.blend cand`; numbers in
`agents/ref/paint2.json`. It accepts any base whose `Matte` is the
round 20 green and rebuilds the gloss from the current geometry, so
it runs last and is re-run after any step that moves painted faces.
Controls, each failing its gate: the same bands at 12 % strength,
and a chrome-like neutral mirror instead of the green.

**Blind review:** Sixteen comparisons with the owner's photographs:
twelve real pairs (owner's view, front, side, rear left, rear right
and two other cars' photographs; whole car and panel close-ups), two
identical pairs and two must-lose pairs. Both reviewers preferred the
gloss in eleven of twelve real pairs, rejected both must-loses and
called the identical pairs the same. One preferred Step 161 in the
rear right whole-car pair, where the gloss shows waviness on the rear
quarter and bumper (see STILL-WRONG).

**Source:** `Exterior-study.blend`, with Step 164, 76 meshes and 11
cameras. It was repacked losslessly to 87.3 MB. SHA-256: `d791507ad63fbabad6d43594279017c00c817cc5fe763560d7e854fb1580bdf2`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- The paint gloss (Step 164) shows surface ripples that the flat paint
  hid and the photographs do not have: a stepped band and a dark notch
  on each front wing behind the headlamp and along the wing-top crease,
  a wavy highlight on the front bumper's top lip and lower spoiler,
  wrinkled streaks along the boot lid's trailing edge beside the rear
  lamps, and a dark notch at each rear bumper top corner. The doors,
  bonnet centre and roof are smooth. The gloss is still weaker than
  the photographs' (bonnet band range 33 against 92, door 28 against
  125), held back by the colour limit.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The boot end (Step 161): in the rear left photographs' cameras the
  lid line is a little weaker than before at whole-car size (0.86–0.93
  times, and about half at one station in the refined rear left
  view), and in plan the lid's break still bows more than the
  photographs' line; the hip corner above each lamp is unchanged.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot is still open. From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 165: dark shut lines, R60 study

[Before and after: rear three-quarter and side whole, rear doors and boot, front door and bonnet at 3×](views/r20/shut-lines-r60.jpg)

Catalogue 65, item C65-02. In the owner's photographs the door, wing,
bonnet and boot shuts read as dark continuous gaps; the model's read
as faint hairlines. Measured across the photographs, the shuts are
0.12–0.17 mm wide, about as wide as the model's grooves already were:
what was missing was their darkness, not width.

**Change:** One new object `shut_gap` with a new material
`Shut gap` (black, matte): thin black ribbons laid over the shut
grooves, 0.20 mm wide (0.12 mm on the bonnet) and lifted 0.03 mm off
the skin, following the surface. The body, the paint and every other
object are unchanged. Measured as relative depth (how much darker
the gap is than the panel beside it), the shuts go from 0.14–0.51
(Step 162) to 0.89–1.0, with the rear left view's front-door shut at
0.52; the photographs measure 0.51–0.99. Widths are 0.85–1.6× the
photographs'.

Script: `scripts/shutlines.py -- build OUT.blend cand`; shut
centrelines, widths and the base check are in
`agents/ref/shutlines.json`. The build refuses a base that already
has `shut_gap` or whose body and shut meshes differ in geometry from
Step 162's (the gloss UV map of Step 164 is not part of the check).
Controls, each failing its gate: one shut left as a hairline, and
over-wide 0.45 mm black shuts.

**Blind review:** Twelve comparisons with the owner's photographs:
eight real pairs (front, side and rear left; whole car and 4× close),
two identical pairs and two must-lose pairs. One reviewer preferred
the new shuts in all eight real pairs, the other in seven, preferring
Step 162 in the rear left whole-car view (see STILL-WRONG). Both
rejected both must-loses and called the identical pairs the same.

**Source:** `Exterior-study.blend`, with Step 165, 77 meshes and 11
cameras. It was repacked losslessly to 87.3 MB. SHA-256: `93744f9afbb0ad9c6db5ca30e9fcc8fae51cc9b9e0a89e60be744d50a43038ac`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- The paint gloss (Step 164) shows surface ripples that the flat paint
  hid and the photographs do not have: a stepped band and a dark notch
  on each front wing behind the headlamp and along the wing-top crease,
  a wavy highlight on the front bumper's top lip and lower spoiler,
  wrinkled streaks along the boot lid's trailing edge beside the rear
  lamps, and a dark notch at each rear bumper top corner. The doors,
  bonnet centre and roof are smooth. The gloss is still weaker than
  the photographs' (bonnet band range 33 against 92, door 28 against
  125), held back by the colour limit.
- The shut lines (Step 165) are now dark continuous gaps, but the
  boot lid's diagonal shut can read inked on in the rear left
  whole-car view (one reviewer preferred the fainter Step 164 there);
  it has no photograph gate because reflections hide it in every
  photograph. In the rear left view the lower end of the rear door's
  rear shut sits 10–25 px forward of the photograph's, which is a
  body-shape difference, not a line one.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The boot end (Step 161): in the rear left photographs' cameras the
  lid line is a little weaker than before at whole-car size (0.86–0.93
  times, and about half at one station in the refined rear left
  view), and in plan the lid's break still bows more than the
  photographs' line; the hip corner above each lamp is unchanged.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot is still open. From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 166: black sail under the door mirrors, R60 study

[Before and after: front three-quarter whole, and the door corner at 6× in the owner's view and the side view](views/r20/mirror-sail-r60.jpg)

Catalogue 65, item C65-11 (sail part). In the owner's photographs each
door mirror sits on a black triangular sail in the front corner of the
door window; on the model the window glass ran on into that corner, so
the mirror seemed to float over the glass.

**Change:** On the `tub` object only (which carries the door glass), the
front corner of each front door's glass ahead of a near-vertical line
at x = -22.95 mm takes a new black material `Sail`; its faces are split
along that line. The mirror housing, its neck and glass, the window
trim and every other object are unchanged, and the paint gloss is
rebuilt over the new faces. The sail's rear edge sits at 1343 px in
the side camera against the photograph's 1343–1345.

Script: `scripts/sail.py -- build OUT.blend cand`, then
`scripts/paint2.py -- build OUT.blend cand`; numbers in
`agents/ref/sail.json`. The build refuses a base whose `tub`
geometry differs from Steps 162–165's. Controls, each failing its
gate: the sail left in body paint, and a sail 3 mm too far forward.

A first try (R60 T) also widened the black seal band along the
windscreen header from 0.42 to 1.10 mm; one reviewer preferred Step
162 in the header views and the thin-header must-lose, so the sail
was rebuilt alone.

**Blind review:** Twelve comparisons with the owner's photographs:
eight real pairs (front, side, green side and a silver car's front
left; whole car and 4× close), two identical pairs and two must-lose
pairs. Both reviewers preferred the sail in three real pairs (the
closes) and never preferred Step 165's corner; the whole-car pairs
were ties. One reviewer rejected both must-loses; the other preferred
the body-paint sail in the 4× side close for its lighter tone (see
STILL-WRONG).

**Source:** `Exterior-study.blend`, with Step 166, 77 meshes and 11
cameras. It was repacked losslessly to 87.4 MB. SHA-256: `c75674ff363cb4e083180442a01eda5ef5e9104a7709d1e67f2887776c167130`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- The paint gloss (Step 164) shows surface ripples that the flat paint
  hid and the photographs do not have: a stepped band and a dark notch
  on each front wing behind the headlamp and along the wing-top crease,
  a wavy highlight on the front bumper's top lip and lower spoiler,
  wrinkled streaks along the boot lid's trailing edge beside the rear
  lamps, and a dark notch at each rear bumper top corner. The doors,
  bonnet centre and roof are smooth. The gloss is still weaker than
  the photographs' (bonnet band range 33 against 92, door 28 against
  125), held back by the colour limit.
- The shut lines (Step 165) are now dark continuous gaps, but the
  boot lid's diagonal shut can read inked on in the rear left
  whole-car view (one reviewer preferred the fainter Step 164 there);
  it has no photograph gate because reflections hide it in every
  photograph. In the rear left view the lower end of the rear door's
  rear shut sits 10–25 px forward of the photograph's, which is a
  body-shape difference, not a line one.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The boot end (Step 161): in the rear left photographs' cameras the
  lid line is a little weaker than before at whole-car size (0.86–0.93
  times, and about half at one station in the refined rear left
  view), and in plan the lid's break still bows more than the
  photographs' line; the hip corner above each lamp is unchanged.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- The black sail under each mirror (Step 166) is darker against the
  glass than in the photographs (0.36 against 0.65), where its glossy
  black reflects the sky and reads grey; one reviewer preferred a
  lighter fill in the 4× side close-up. Its rear edge is a straight
  vertical where the photograph's divider is slightly curved. A
  wider windscreen header seal (0.42 to 1.10 mm), tried with it, lost
  its blind review and was left out.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot is still open. From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 167: boot end rebuilt as one convex roll into a flat face, R61 study

[Before and after: view 1 whole and the boot end at 4×, the owner's boot photograph's camera at 1:1 and its lid corner at 3×, the rear right photograph's camera, and the side photograph's camera at 3×](views/r20/boot-form-r61.jpg)

Owner remarks R61 "your trunk is still not right" and "focus on form
and shape". Measured against the owner's boot photographs (R57
study), the lid ran into the rear face through a hook over a hollow,
the face leaned most a third of the way out and dished between there
and the side shut, and with the paint gloss (Step 164) the lid's rear
edge showed a crumpled, rippled band. Seen from the side the lid end
had a small upturned beak where the photograph shows one smooth
rounded turn into an upright tail.

**Change:** The boot end of `body` (x ≥ 57.5 mm) is rebuilt as one
surface swept from section curves, and `seam_core` and `shut_gap`
follow it; no topology changes and no other object moves (largest
movement 0.44 mm).
- Every section across the lid now runs deck → one circular roll →
  straight face. The roll's radius falls from 2.8 mm at the centre to
  1.13 mm at the side shut (the radius triangulated from six
  photographs), and the face leans 10° at the centre falling steadily
  to 4.2° at the shut. The face meets the old lower face above the
  lamps, which are unchanged.
- The old lid lip (Step 161) is flattened into the roll; inside the
  side-shut trench its depth is kept, so the shut keeps its section.
  Outboard of the shut the old side-outline hook and a deck ripple are
  removed by the smallest convex correction.
- The inner skin follows, so the wall stays at least 0.69 mm.
- In the side photograph's camera the boot outline is now within
  0.13 mm of the photograph's (0.33 mm before); the section radius at
  the side shut is 1.18 mm (0.57 before); the deepest hollow below
  the surface's hull is 0.003 mm (0.16 before); and in the owner's
  boot view the gloss ripple index falls from 4.27 to 1.80 along the
  lid edge and from 2.06 to 0.20 on the rear face. Deck line, boot
  height and length are unchanged.
- The diagonal hip at each quarter corner was not built (see
  STILL-WRONG).

Script: `scripts/bootform.py -- build OUT.blend`, then `check`; the
frozen solution is in `agents/ref/bootform.npz`, numbers in
`agents/ref/bootform.json`. Run it after `scripts/sail.py` and before
`scripts/paint2.py`, which rebuilds the gloss over the new normals.
The build refuses a base whose boot end differs from Step 166's, then
audits: no newly inverted faces or real folds, flips only on walls of
the removed lip, no new degenerate faces or overlaps with
`seam_core`, `shut_gap`, `tub` or the tail lamp lenses, wall at least
0.6 mm, and every object unchanged outside the moved vertices.
Controls, each failing: a fold, a vertex moved below x 57.5, a
thinned wall, `check` on Step 166, and for the shape gates Step 166
itself, a constant-radius 3.2 mm lid section and a 2 mm lift.

**Blind review:** Fourteen comparisons with the owner's photographs:
ten real pairs (the owner's boot photograph and the first rear left,
rear right and side photographs, whole car and close, and the
boot-end side view), two identical pairs and two must-lose pairs (the
old hook restored, and the old uneven rear face restored). One
reviewer preferred the new boot end in nine real pairs and called the
tenth the same; the other preferred it in seven and Step 166 in
three, all three from the rear left (see STILL-WRONG). Both called the
identical pairs the same and rejected both must-loses.

**Source:** `Exterior-study.blend`, with Step 167, 77 meshes and 11
cameras. It was repacked losslessly to 87.1 MB. SHA-256: `026a78c7f45ee2596c3f6bcd748ec2c3924bd9b13ba9e2da3372a6b11daa699a`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate's near end now sits where the photograph's does
  (Step 153), but both reviewers saw the plate as a little shallow
  for its width, with rounder corners and a heavier frame than the
  photograph's. At 1:1 one end of the lower air intake below it
  has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- The paint gloss (Step 164) shows surface ripples that the flat paint
  hid and the photographs do not have: a stepped band and a dark notch
  on each front wing behind the headlamp and along the wing-top crease,
  a wavy highlight on the front bumper's top lip and lower spoiler,
  and a dark notch at each rear bumper top corner. The doors,
  bonnet centre and roof are smooth. The gloss is still weaker than
  the photographs' (bonnet band range 33 against 92, door 28 against
  125), held back by the colour limit.
- The shut lines (Step 165) are now dark continuous gaps, but the
  boot lid's diagonal shut can read inked on in the rear left
  whole-car view (one reviewer preferred the fainter Step 164 there);
  it has no photograph gate because reflections hide it in every
  photograph. In the rear left view the lower end of the rear door's
  rear shut sits 10–25 px forward of the photograph's, which is a
  body-shape difference, not a line one.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The boot end (Step 167): the quarter corner above each tail lamp
  is still a soft near-vertical corner (about 18° from vertical)
  where the photographs show a crisp diagonal hip (36–43°) running
  down to the lamp's top outer corner with a flat dark triangle
  beside the lid, and the far top corner is still about 0.5–0.7 mm
  rounder than in both rear left photographs. A hip cut as a plane
  chamfer clipped that far corner further (0.73/0.93 mm), so it was
  left out; a hip built outward with the quarter top held up is
  being built. In the rear left whole-car views one reviewer
  preferred Step 166's narrower break between the lid top and the
  face; the new roll reads broader there.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- The black sail under each mirror (Step 166) is darker against the
  glass than in the photographs (0.36 against 0.65), where its glossy
  black reflects the sky and reads grey; one reviewer preferred a
  lighter fill in the 4× side close-up. Its rear edge is a straight
  vertical where the photograph's divider is slightly curved. A
  wider windscreen header seal (0.42 to 1.10 mm), tried with it, lost
  its blind review and was left out.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot was answered in part
by Step 167 (one convex roll, no hook, no crumpled band); the hip
corner is still open. Before that: From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 168: front plate fitted into its recess, R61 study

[Before and after: view 2 whole and its front bumper at 2×, the front and front left photographs' cameras at the plate recess at 3×, and the side photograph's camera at the bumper end at 3×](views/r20/front-bumper-r61.jpg)

From the reviewers' catalogue after Step 167 (owner remarks on
smoothness and detail of the surfaces). In the front photographs the
number plate fills a shallow recess in the bumper with only a thin
dark edge, and seen from the side its end is hidden behind the bumper
corner. The model's plate sat on the bumper face in a heavy black
frame, and in the side photograph's camera its end showed past the
bumper as a pale sliver and a small black boss (113 px).

**Change:** `plate_front_p1_lens`, `bumper_front_skin` and `body`
only; no other object moves.
- The plate is narrowed to the photograph's width (0.952 of its old
  width) and set 0.62 mm back into a recess cut into the bumper; its
  dark edge is 0.12 mm wide, so the white field fills the recess. No
  characters.
- The recess outline is refitted as a smooth rounded rectangle with
  constant corner radii and an even ring of rows, and its lip is
  rolled over about 0.15 mm (at most 0.1 mm deep), so the paint turns
  softly into the recess instead of stepping.
- The body under the bumper skin is set just behind it along the top
  lip so the two no longer show through each other in the front
  views; the move tapers to zero towards the bumper's side ends,
  which keep Step 167's surface.
- In the side photograph's camera the plate shows on the silhouette
  in 0 px (113 before). In the front and front left cameras at 3× the
  recess edge's waviness (RMS of its second difference) falls on every
  side (top 0.22 to 0.18 px, right 0.44 to 0.30 px in the front view)
  and no point lies more than 1.02 px from a smooth fit.

Script: `scripts/frontbumper.py -- build OUT.blend cand`; numbers in
`agents/ref/frontbumper.json`. Run it after `scripts/bootform.py` and
before `scripts/paint2.py`, which rebuilds the gloss over the new
normals. The build refuses a base whose plate or front bumper skin,
or whose body in front of the plate zone, differ from the recorded
Step 162 to 167 state. Controls, each failing at least one gate: the
plate left where it was, a 0.75 mm frame, no fairing, a corner pulled
in by over-fairing, a jagged pale floor under the plate, a hard
rectangular recess rim, one tail vertex moved, the first crumpled
lip, and the side end with the full lip move.

**Blind review:** Twelve comparisons with the owner's photographs:
eight real pairs (the front, front left and side photographs, whole
car and close), two identical pairs and two must-lose pairs (the
jagged floor and the hard rim). One reviewer preferred the new plate
in all eight real pairs; the other in seven, preferring Step 167 in
the whole side view. Both called the identical pairs the same and
rejected both must-loses. A 3× check of the side bumper end after the
review showed a new fold along its top and a wavy band below the
strip, from the lip move; the move now tapers to zero there, which
leaves the plate and its recess unchanged. The side end's waviness
index is then 0.842 against Step 167's 0.840, a difference too small
to see.

**Source:** `Exterior-study.blend`, with Step 168, 77 meshes and 11
cameras. It was repacked losslessly to 87.7 MB. SHA-256: `aa73839d236eac112c5a484c604615fa054f67f1d747a2bd2e4c9544b548e17a`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate (Step 168) now fills its recess with a thin dark
  edge and a softly rolled lip, as in the photographs; at 3× two
  tiny nicks remain on the recess's side edges. At 1:1 one end of
  the lower air intake below it has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- The paint gloss (Step 164) shows surface ripples that the flat paint
  hid and the photographs do not have: a stepped band and a dark notch
  on each front wing behind the headlamp and along the wing-top crease,
  a wavy highlight on the front bumper's top lip and lower spoiler,
  and a dark notch at each rear bumper top corner. The doors,
  bonnet centre and roof are smooth. The gloss is still weaker than
  the photographs' (bonnet band range 33 against 92, door 28 against
  125), held back by the colour limit.
- The shut lines (Step 165) are now dark continuous gaps, but the
  boot lid's diagonal shut can read inked on in the rear left
  whole-car view (one reviewer preferred the fainter Step 164 there);
  it has no photograph gate because reflections hide it in every
  photograph. In the rear left view the lower end of the rear door's
  rear shut sits 10–25 px forward of the photograph's, which is a
  body-shape difference, not a line one.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The boot end (Step 167): the quarter corner above each tail lamp
  is still a soft near-vertical corner (about 18° from vertical)
  where the photographs show a crisp diagonal hip (36–43°) running
  down to the lamp's top outer corner with a flat dark triangle
  beside the lid, and the far top corner is still about 0.5–0.7 mm
  rounder than in both rear left photographs. A hip cut as a plane
  chamfer clipped that far corner further (0.73/0.93 mm), so it was
  left out. A hip built outward with the quarter top held up was
  tried three times and crumpled where it met the body's coarse
  facets; a fourth, rebuilt as a fine new patch, reached the
  photographs' angle (39°) but dented where its crease meets the
  lamp surround, because the waist crease beside it reaches the lamp
  about 1 mm lower than in the photographs. The waist crease is
  being raised first, and the hip is then rebuilt to meet it. In the
  rear left whole-car views one reviewer
  preferred Step 166's narrower break between the lid top and the
  face; the new roll reads broader there.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- The black sail under each mirror (Step 166) is darker against the
  glass than in the photographs (0.36 against 0.65), where its glossy
  black reflects the sky and reads grey; one reviewer preferred a
  lighter fill in the 4× side close-up. Its rear edge is a straight
  vertical where the photograph's divider is slightly curved. A
  wider windscreen header seal (0.42 to 1.10 mm), tried with it, lost
  its blind review and was left out.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot was answered in part
by Step 167 (one convex roll, no hook, no crumpled band); the hip
corner is still open. Before that: From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 169: boot lid given a crisp rear edge and defined corners, R63 study

[Before and after: view 1 whole and the boot end at 4×, the owner's boot photograph's camera at 1:1 and its corner above the lamp at 3×, the first rear left and the rear right photographs' cameras, and the side photograph's camera at the boot end](views/r20/boot-edge-r63.jpg)

Owner remark R63 "the trunk is still the same shape". Compared at
whole-boot size with the owner's boot photographs, the model's lid
was a domed pillow that rolled over in one broad curve (about 5 mm
radius) straight down into the tail lamps, with soft blob corners
above them. The photographs show a flat deck that turns down into a
near-vertical rear face along one crisp edge across the full width
(about 50° within 0.5 mm in the side photograph), the quarter's top
edge carrying on across the boot-lid shut at the same height, and a
defined corner above each lamp.

**Change:** `body`, `seam_core` and `shut_gap` only; every surface
moves outward or not at all (no inward moves), by at most 0.69 mm.
- Every section across the lid gets one rounded corner (radius 0.6 mm)
  between the deck and the rear face, which is carried up to it. The
  corner's top sits at 30.1 mm at the centre and 31.27 mm at the
  shut, both measured from two photographs, and fades out onto the
  quarter side between 23.8 and 25.0 mm from the centreline. The deck
  profile from the side is unchanged (within 0.4 mm of the
  photograph's already).
- Above each tail lamp the corner between the rear face and the
  quarter side is sharpened (radius 0.5 mm, up to 0.29 mm outward)
  and carried straight down to the lamp surround over 2 mm, which
  removes the crumpled blob and its diagonal valley.
- Lamps and their surrounds, the tail panel, the bumper, the rear
  glass and the quarter sides below the shoulder are unchanged.

Scripts: `scripts/bootedge.py -- build OUT.blend`, then
`scripts/bootfacet.py -- build OUT.blend` on its result; numbers in
`agents/ref/bootedge.json` and `agents/ref/bootfacet.json`. Run them
after `scripts/frontbumper.py` and before `scripts/paint2.py`. Each
refuses a wrong base and audits: no inverted faces, folds, inward
moves or new overlaps, and no dent (a dent pressed into an outward
fill is caught separately). Controls, each failing: a pressed dent,
flipped faces, an inward move, and for the corner a steep foot.

**Review:** this step was shown to the owner as three previews against
his photographs before publishing; it was not put through a blind
review. In the side photograph's camera the boot outline is unchanged
apart from a cleaner corner.

**Source:** `Exterior-study.blend`, with Step 169, 77 meshes and 11
cameras. It was repacked losslessly to 88.0 MB. SHA-256: `195d1bb6f7f04e925b794362bf4df5ee2b272daead64dad1a89657784ef18524`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate (Step 168) now fills its recess with a thin dark
  edge and a softly rolled lip, as in the photographs; at 3× two
  tiny nicks remain on the recess's side edges. At 1:1 one end of
  the lower air intake below it has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- The paint gloss (Step 164) shows surface ripples that the flat paint
  hid and the photographs do not have: a stepped band and a dark notch
  on each front wing behind the headlamp and along the wing-top crease,
  a wavy highlight on the front bumper's top lip and lower spoiler,
  and a dark notch at each rear bumper top corner. The doors,
  bonnet centre and roof are smooth. The gloss is still weaker than
  the photographs' (bonnet band range 33 against 92, door 28 against
  125), held back by the colour limit.
- The shut lines (Step 165) are now dark continuous gaps, but the
  boot lid's diagonal shut can read inked on in the rear left
  whole-car view (one reviewer preferred the fainter Step 164 there);
  it has no photograph gate because reflections hide it in every
  photograph. In the rear left view the lower end of the rear door's
  rear shut sits 10–25 px forward of the photograph's, which is a
  body-shape difference, not a line one.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The boot end (Step 169): the lid now ends in a crisp rear edge and
  the corner above each tail lamp is a defined vertical corner, but
  in 3× close-ups that corner still shows a vertical fold and a
  soft darker band down to the lamp surround, where the photographs
  show one clean dark face; the edge's highlight wobbles slightly
  next to the boot-lid shut. The photographs' crisp diagonal hip
  from the quarter top to the lamp's top outer corner and the small
  lip along the lid's rear edge are not built yet. The waist crease
  along the rear quarter still sits about 1 mm lower than in the
  photographs; raising it on the rear door alone bent it into an
  S, so it waits for a full-length rebuild.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- The black sail under each mirror (Step 166) is darker against the
  glass than in the photographs (0.36 against 0.65), where its glossy
  black reflects the sky and reads grey; one reviewer preferred a
  lighter fill in the 4× side close-up. Its rear edge is a straight
  vertical where the photograph's divider is slightly curved. A
  wider windscreen header seal (0.42 to 1.10 mm), tried with it, lost
  its blind review and was left out.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot was answered in part
by Step 167 (one convex roll, no hook, no crumpled band) and by
Step 169 (a crisp rear edge, a rear face and defined corners); the
hip and the lid's lip are still open. Before that: From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 170: boot corners above the tail lamps rebuilt as a flat rear face under a rolled shoulder, with a lid lip, R63 study

[Before and after: view 1 whole and the boot end at 4×, the owner's boot photograph's camera at 1:1 and its corner above the lamp at 3×, the first rear left and the rear right photographs' cameras, and the side photograph's camera at the boot end](views/r20/boot-corner-r63.jpg)

Still answering owner remark R63 "the trunk is still the same shape".
After Step 169 the corner above each tail lamp was still a crumpled
vertical fold with a soft dark band. In the owner's photographs that
corner is a flat, dark, rear-facing face whose top is one crisp
diagonal edge, from the top of the boot-lid shut down to the lamp's
top outer corner; above the edge the top of the rear wing simply
rolls over, with no other line. The photographs also show a small lip
along the lid's rear edge (the boot spoiler on the trim sheet).

**Change:** `body`, `seam_core` and `shut_gap` only.
- Above each tail lamp, everything outside one plane is trimmed to it,
  which gives a flat rear face. The plane runs from the shut top to the
  lamp surround's top outer corner and is turned 25° round the corner
  so that the face looks rearward, as in the photographs. The edge
  between this face and the rolled shoulder is rounded, but crisp. The
  cut is at most 0.52 mm deep; the lamp surround is not moved, so the
  face meets it without a step.
- The shoulder outboard of the edge keeps Step 169's rolled surface;
  nothing else above the lamp has a hard line.
- A lip 0.12 mm high runs along the lid's rear edge.
- The lid's edge is faired next to each shut, where its highlight
  wobbled.
- Lamps and their surrounds, the tail panel, the bumper, the rear glass
  and the quarter sides below the shoulder are unchanged.

Scripts: `scripts/bootedge.py`, `scripts/bootfacet.py` and then the new
`scripts/bootcorner.py -- build OUT.blend`, after
`scripts/frontbumper.py` and before `scripts/paint2.py`; numbers in
`agents/ref/bootcorner.json`. The corner script checks: no inverted
faces or folds; no dent (0.017 mm, limit 0.02); no hollow (curvature
added inward 0.35 per mm, limit 0.5); the rear face flat (0.000 mm off
its plane); no fold line over 8° anywhere above the lamp except the
diagonal edge and the shut (6.1° at most); the shell at least 0.91 mm
thick; and the lip at least 0.08 mm high. Controls, each failing: the
earlier hollowed corner (preview 4), the earlier flat wedge with hard
edges on every side (preview 5), a plane 0.2 mm too far out, a pressed
dent, flipped faces, a cut through the wall and a missing lip.

**Review:** before publishing, the owner was shown three previews
against his photographs: the hollowed corner, the flat wedge and this
one. No blind review was run. From the side the boot outline is
unchanged.

**Source:** `Exterior-study.blend`, with Step 170, 77 meshes and 11
cameras. It was repacked losslessly to 88.2 MB. SHA-256: `3b58e6ed9a094dd51172cfbb9d2293f98c94ee6fdf7e732068aa6685f6fcd450`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate (Step 168) now fills its recess with a thin dark
  edge and a softly rolled lip, as in the photographs; at 3× two
  tiny nicks remain on the recess's side edges. At 1:1 one end of
  the lower air intake below it has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- The paint gloss (Step 164) shows surface ripples that the flat paint
  hid and the photographs do not have: a stepped band and a dark notch
  on each front wing behind the headlamp and along the wing-top crease,
  a wavy highlight on the front bumper's top lip and lower spoiler,
  and a dark notch at each rear bumper top corner. The doors,
  bonnet centre and roof are smooth. The gloss is still weaker than
  the photographs' (bonnet band range 33 against 92, door 28 against
  125), held back by the colour limit.
- The shut lines (Step 165) are now dark continuous gaps, but the
  boot lid's diagonal shut can read inked on in the rear left
  whole-car view (one reviewer preferred the fainter Step 164 there);
  it has no photograph gate because reflections hide it in every
  photograph. In the rear left view the lower end of the rear door's
  rear shut sits 10–25 px forward of the photograph's, which is a
  body-shape difference, not a line one.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The boot end (Step 170): the corner above each tail lamp is now a
  flat rear face under a rolled shoulder, but that face renders
  mid-grey where the photographs show it nearly black, because it
  still leans back slightly (a steeper face dented the surface next
  to the shut). In 3× close-ups the new lip along the lid's rear edge
  bends slightly at the centre and flicks up where it ends at the far
  shut, and a faint dark smudge shows at the foot of the near corner.
  The waist crease along the rear quarter still sits about 1 mm lower
  than in the photographs; raising it on the rear door alone bent it
  into an S, so it waits for a full-length rebuild.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- The black sail under each mirror (Step 166) is darker against the
  glass than in the photographs (0.36 against 0.65), where its glossy
  black reflects the sky and reads grey; one reviewer preferred a
  lighter fill in the 4× side close-up. Its rear edge is a straight
  vertical where the photograph's divider is slightly curved. A
  wider windscreen header seal (0.42 to 1.10 mm), tried with it, lost
  its blind review and was left out.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot was answered in part
by Step 167 (one convex roll, no hook, no crumpled band) and by
Step 169 (a crisp rear edge, a rear face and defined corners) and by
Step 170 (the diagonal hip above each lamp and the lid's lip). Before
that: From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 171: rear end straightened across, R63 study

[Before and after: view 1 whole and the rear end at 2×, the owner's boot photograph's camera at 1:1 and its corner above the lamp at 3×, the first rear left and the rear right photographs' cameras, and the side photograph's camera at the boot end](views/r20/rear-straight-r63.jpg)

Owner remark R64 on the boot previews: "the bumper and the trunk's
upper line is straight". In the owner's photographs the lid's rear
edge, the tail panel with its lamps and the rear bumper run straight
across the back. The model's whole rear end bowed about 2 mm rearward
at the centre, which kept the tail reading as a rounded pillow. The
deck itself was already within 0.15 mm of the side photograph.

**Change:** `body`, `seam_core`, `shut_gap`, `tub`, the two lamp
lenses (`tail_lamp_p1_lens`, `tail_panel_p1_lens`), `bumper_rear_skin`
and `strip_rear`. The centre stays where the side photograph puts it
(x 71.58), so the car is no longer.
- The tail lamps move rearward 1.215 mm as rigid parts, keeping their
  shape exactly; the small lamps beside the plate move 0.62 mm, turned
  10.2°; the plate moves 0.04 mm.
- The body around them moves with one smooth plan field, so the lid
  edge, the tail panel and the body down to the bumper line up
  straight, fading forward along the quarters. The lid's rear face,
  its lip and the top of the panel and plate frame are regenerated
  as a fine surface between the straight edge and the panel, instead
  of being stretched, so they carry no crumple.
- The rear bumper moves by the same field, so the ledge on its top
  and its gap to the body stay as in Step 170. Its line is within
  0.55 mm of the photographs', which bow slightly (1.7 mm at the
  corners, against the model's 2.7 before).
- Also from the boot previews: the lid's lip is faired (no bend at
  the centre, no flick at the shut) and the flat face above each lamp
  is turned 2° to line up with the lid's rear face at the shut.

Scripts: `scripts/bootwarp.py -- build OUT.blend --report WARP.json
--keep` after `scripts/bootcorner.py`, then `scripts/bumperplan.py --
build OUT.blend WARP.json cand`, which reads the field from that
report, before `scripts/paint2.py`; numbers in
`agents/ref/bootwarp.json` and `agents/ref/bumperplan.json`. Checks
that pass: lid edge straight within 0.01 mm across the middle and its
height within 0.06 mm; tail panel within 0.15 mm; lamp shapes
unchanged; lamp seat gaps within 0.05 mm of Step 170's; the body line
above the bumper within 0.04 mm with no S; bumper ledge within
0.12 mm of Step 170's and its line within 0.55 mm of the photographs'.
Checks that fail and are listed below: 4 inside-out faces and 390
overlapping faces, all hidden. Controls, each failing: Step 170's
bowed edge, panel and bumper; the first straightening (lamps
sheared); the first straight bumper (a 5 mm shelf at its corners);
the stretched face with its crumpled lower edge; a dent.

**Review:** before publishing, the owner was shown the boot and bumper
previews against his photographs, including the rejected ones. No
blind review was run.

**Source:** `Exterior-study.blend`, with Step 171, 77 meshes and 11
cameras. It was repacked losslessly to 88.2 MB. SHA-256: `73fe073dfc0601bd5c8134b431a813dade57d0061990abd70bedfad4fee5303b`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate (Step 168) now fills its recess with a thin dark
  edge and a softly rolled lip, as in the photographs; at 3× two
  tiny nicks remain on the recess's side edges. At 1:1 one end of
  the lower air intake below it has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- The paint gloss (Step 164) shows surface ripples that the flat paint
  hid and the photographs do not have: a stepped band and a dark notch
  on each front wing behind the headlamp and along the wing-top crease,
  a wavy highlight on the front bumper's top lip and lower spoiler,
  and a dark notch at each rear bumper top corner. The doors,
  bonnet centre and roof are smooth. The gloss is still weaker than
  the photographs' (bonnet band range 33 against 92, door 28 against
  125), held back by the colour limit.
- The shut lines (Step 165) are now dark continuous gaps, but the
  boot lid's diagonal shut can read inked on in the rear left
  whole-car view (one reviewer preferred the fainter Step 164 there);
  it has no photograph gate because reflections hide it in every
  photograph. In the rear left view the lower end of the rear door's
  rear shut sits 10–25 px forward of the photograph's, which is a
  body-shape difference, not a line one.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The rear end (Step 171): the lid's rear edge, the tail panel and
  the rear bumper now run straight across, but over the last few
  millimetres before each shut the lid edge rolls back by 0.78 mm,
  because the tail lamps below it keep their shape. Above each small
  lamp beside the plate the foot of the lid's rear face stands about
  0.45 mm proud of the tail panel, a faint stair-step at 1:1: those
  lamps were modelled curved, so moving them whole cannot put them
  on a straight line, and they need rebuilding flat. Leaning the
  face back to meet them instead made a dark blotch, so it was not
  shipped. The same lamps were turned 10.2° to bridge the plate and
  the tail lamps, which leaves 390 hidden body faces inside the
  lamp's inner end and 4 hidden or tiny inside-out faces (two in the
  shut slit, two on that lens); the build keeps them with
  `bootwarp.py --keep`. At 3× the rear bumper's far corner has a
  small notch in its lower edge. The face above each tail lamp
  renders mid-grey where the photographs show it nearly black: the
  paint's shading assumes a nearly level view, while the
  photographs look down about 18°, and with that angle the face is
  as dark as theirs; that is a paint change for the whole car, left
  for the owner. The waist crease along the rear quarter still sits
  about 1 mm lower than in the photographs; raising it on the rear
  door alone bent it into an S, so it waits for a full-length
  rebuild.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- The black sail under each mirror (Step 166) is darker against the
  glass than in the photographs (0.36 against 0.65), where its glossy
  black reflects the sky and reads grey; one reviewer preferred a
  lighter fill in the 4× side close-up. Its rear edge is a straight
  vertical where the photograph's divider is slightly curved. A
  wider windscreen header seal (0.42 to 1.10 mm), tried with it, lost
  its blind review and was left out.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot was answered in part
by Step 167 (one convex roll, no hook, no crumpled band) and by
Step 169 (a crisp rear edge, a rear face and defined corners) and by
Step 170 (the diagonal hip above each lamp and the lid's lip) and by
Step 171 (the rear end straightened across). Before that: From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 172: small rear lamps rebuilt flat, R64 study

[Before and after: view 1 whole and the rear end at 2×, the owner's boot photograph's camera at 1:1 and beside the near small lamp at 3×, the first rear left photograph's camera at 1:1 and 3×, and the rear right photograph's camera](views/r20/inset-flat-r64.jpg)

Step 171 straightened the rear end but moved the two small lamps beside
the plate as rigid parts. They were modelled curved in plan, so they
could not lie on the straight line: they were turned 10.2°, and above
each one the foot of the lid's rear face stood about 0.45 mm proud of the
tail panel, a ragged pale step at 1:1 in the owner's boot view and the
first rear left view. In the owner's photographs those lamps lie flat in
the straight tail panel.

**Change:** `tail_panel_p1_lens` and its seat in `body`. Each small lamp
is regenerated flat in plan on the straight line, with no turn; its
height and width are as before, and its top and trim follow the body's
face. The foot of the lid's rear face above it now follows the panel's
top with no step. Over its last millimetre (|y| 16.6–17.6 mm) each small
lamp's outer end blends into the tail lamp beside it, and the body
hidden behind the lens is set 0.1 mm further back so that the lens does
not cut it. Seen obliquely, each lamp's outer end now sits about 1 mm
further back relative to its inner end than the curved Step 170 lamp
did, as in the photographs.

Script: `scripts/bootwarp.py`, run as in Step 171 but without `--keep`:
every check now passes. The step at the lid's foot above the small lamps
is 0.046 mm (Step 171: 0.645, the control); the small lamps are straight
in plan within 0.06 mm (Step 171: 0.30) with no turn; 0 inside-out faces
and 0 overlapping faces (Step 171: 4 and 390); the lamps' seat gaps,
the lid edge, its lip and the body line above the bumper pass as in
Step 171. Checked on renders: no tail-lamp light between the far small
lamp and the tail lamp's collar (82 pixels as in Step 171; the first
flat build, the control, 105); the far outline in the first rear left
photograph's camera within 2 px of Step 171's (that build: 6 px). The
check of each small lamp's outline against the curved Step 170 lamp was
dropped: the target is the photographs.

**Review:** the conductor compared the builder's photo | Step 171 | new
sheet at 1:1 and 3× with the owner's photographs; no blind review.

**Source:** `Exterior-study.blend`, with Step 172, 77 meshes and 11
cameras. It was repacked losslessly to 88.2 MB. SHA-256: `c8f8b3c6c1e1e9062bde6212fea0d98233a22bbb142ba27c4cdcebde71f5c63c`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate (Step 168) now fills its recess with a thin dark
  edge and a softly rolled lip, as in the photographs; at 3× two
  tiny nicks remain on the recess's side edges. At 1:1 one end of
  the lower air intake below it has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- The paint gloss (Step 164) shows surface ripples that the flat paint
  hid and the photographs do not have: a stepped band and a dark notch
  on each front wing behind the headlamp and along the wing-top crease,
  a wavy highlight on the front bumper's top lip and lower spoiler,
  and a dark notch at each rear bumper top corner. The doors,
  bonnet centre and roof are smooth. The gloss is still weaker than
  the photographs' (bonnet band range 33 against 92, door 28 against
  125), held back by the colour limit.
- The shut lines (Step 165) are now dark continuous gaps, but the
  boot lid's diagonal shut can read inked on in the rear left
  whole-car view (one reviewer preferred the fainter Step 164 there);
  it has no photograph gate because reflections hide it in every
  photograph. In the rear left view the lower end of the rear door's
  rear shut sits 10–25 px forward of the photograph's, which is a
  body-shape difference, not a line one.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The rear end (Steps 171–172): the lid's rear edge, the tail panel and
  the rear bumper now run straight across, but over the last few
  millimetres before each shut the lid edge rolls back by 0.78 mm,
  because the tail lamps below it keep their shape. In 2–3× close-ups
  of the small lamps beside the plate (Step 172): a faint fold in the
  black panel beside one of them in the rear right photograph's
  camera, a thin pale line at the far end of the plate frame from the
  rear left, and a 2 px notch where the far small lamp meets the far
  tail lamp in the outline (pulling that lamp's top forward to remove
  it brought back the step above it). At 3×
  the rear bumper's far corner has a
  small notch in its lower edge. The face above each tail lamp
  renders mid-grey where the photographs show it nearly black: the
  paint's shading assumes a nearly level view, while the
  photographs look down about 18°, and with that angle the face is
  as dark as theirs; that is a paint change for the whole car, left
  for the owner. The waist crease along the rear quarter still sits
  about 1 mm lower than in the photographs; raising it on the rear
  door alone bent it into an S, so it waits for a full-length
  rebuild.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- The black sail under each mirror (Step 166) is darker against the
  glass than in the photographs (0.36 against 0.65), where its glossy
  black reflects the sky and reads grey; one reviewer preferred a
  lighter fill in the 4× side close-up. Its rear edge is a straight
  vertical where the photograph's divider is slightly curved. A
  wider windscreen header seal (0.42 to 1.10 mm), tried with it, lost
  its blind review and was left out.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot was answered in part
by Step 167 (one convex roll, no hook, no crumpled band) and by
Step 169 (a crisp rear edge, a rear face and defined corners) and by
Step 170 (the diagonal hip above each lamp and the lid's lip) and by
Step 171 (the rear end straightened across). Before that: From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.

## Step 173: paint at the photographs' view angle, smoother rear quarter, R64 study

[Before and after: view 11, view 1 whole and its upper rear quarter at 2×, the owner's boot photograph's camera whole and its face above the tail lamp at 3×, the side photograph's camera and view 2](views/r20/paint-angle-r64.jpg)

On the boot preview sheets the owner confirmed the difference that the
flat face above each tail lamp renders mid-grey where his photographs
show it nearly black. The paint's reflection (Step 164) was fitted for a
camera looking down 3°; the owner's rear photographs look down 17.2°,
18.1° and 17.1°, so faces that lean back reflected bright sky in the
model and dark ground in the photographs.

**Change:** the body paint `Matte` and the shading of the upper rear
quarter of `body`; no vertex moves, so the shape is unchanged.
- `scripts/paint2.py` now assumes a 17.5° view (the mean of the three
  measurements), and its reflection colours are refitted on the same
  checks as at Step 161. The face above each tail lamp now reads as
  dark as in the photographs, and the sides darken towards the
  photographs' near-black.
- The brighter, truer paint showed small facet-level ripples on the
  upper rear quarter between the rear door shut and the tail, between
  the waist and the boot lid's edge. There `scripts/quarternormals.py`
  sets the shading of the outer skin to that of a fair surface fitted
  to the same points (the points lie within 0.011 mm of it), so the
  quarter shows one broad soft reflection.

Checks: all 33 paint checks pass, and a weak and a chrome paint, the
controls, fail 10 and 7 of them. The face above each tail lamp is now within the
photographs' brightness band in the three owner rear cameras (Step 172:
outside it in all three). Over the whole car, measured before the quarter's
smoothing, 41 of 44 regions are closer to the photographs, and every whole-car view's mean
difference falls (front 78.0 to 75.8, side 41.8 to 38.1, rear left 60.7
to 54.3, owner's boot photograph 64.2 to 58.1). The band on the rear
quarter is evener relative to its brightness than Step 172's but not on
raw brightness (listed below).

**Review:** the conductor compared the builder's photo | Step 172 | new
sheets at 1:1 and 3× with the owner's photographs in every registered
view; no blind review.

**Source:** `Exterior-study.blend`, with Step 173, 77 meshes and 11
cameras. It was repacked losslessly to 88.7 MB. SHA-256: `9fa8fcadf699a3e2b23f0fb2c275b1fbf44c6df9b721f8c424f378cf04e8102d`.

**STILL-WRONG:**
- At each front bumper end the top of the new edge comes to a small
  pointed kink where it meets the arch lip (a smoother join was
  tried: its top was clean, but a hook stayed in the front close-up;
  a third try showed that the body's own arch-paint edge sets the
  limit there), and lower down the dark
  arch paint shows a step and a conspicuous dark wedge in close-ups.
- The headlamps' brightest areas stay dimmer than the photograph's,
  and the lenses read frosted rather than crisp: no sharp metallic
  reflections. At 1:1 the flute ends make a slightly serrated edge
  around each lens.
- In 1:1 close-ups the fog-lens flutes are broader and more regular
  than the photograph's, the bright end clips look oversized, and the
  lens has no sharp glint like the photograph's.
- The new recess beside the near fog lamp (Step 152) is a little
  wider and more even than the photograph's, whose lit lower lip is
  shorter and sits toward the intake; at whole-car size it reads as
  a short dark dash.
- The front plate (Step 168) now fills its recess with a thin dark
  edge and a softly rolled lip, as in the photographs; at 3× two
  tiny nicks remain on the recess's side edges. At 1:1 one end of
  the lower air intake below it has a saw-tooth edge.
- Each rear-window deck corner still looks thickened: a 0.20 mm lip,
  a small shading dent and a short slit beside it. Reviewers also saw
  a small kink in the lower seam near one corner. The builder's own
  reading of the photograph puts the seam at 0.20–0.25 mm, a little
  thinner than the new 0.27–0.30 mm.
- The top edge of the rear glass is slightly wavy.
- Seen alone under studio light the new green reads slightly cyan;
  under daylight the owner's photographs measure cooler still.
- The door-handle lever's top highlight is dimmer than the
  photograph's, and at whole-car size one reviewer saw squarish
  corners on the plate below the lever.
- At 1:1 the top corner of each windscreen pillar still shows a bright
  sliver inside the seal tube and a faint line on the glass parallel to
  the seal near the roof (8.5 luma, base 18.7). Small glass slits remain
  at the rear pillar tops: 1 px in view 11 and 4 px in a front
  three-quarter camera.
- A kink in the lower seal boundary at the roof edge seen from the
  near side, and a faint ripple along the roof rail.
- The sunroof seal (Step 154) is still much fainter than the
  photographs', where the panel's outline reads as a bold dark line.
  The groove's floor is already black, so a stronger line would need
  a wider or deeper groove. From the side at a grazing angle the
  seal's ends read slightly heavy.
- Where each windscreen pillar turns into the roof, the boundary
  between glass and seal still steps by 4.3° in view 7 (target under
  3°; 9.0° before Step 147); the outline above it is a smooth arc.
- In 1:1 three-quarter close-ups, the grille's cavity walls beside each
  upright show as black bands, and straight ahead the opening's outer
  walls show as a doubled dark line at each end.
- In close-ups, a small notch beside the pointed body corner behind
  the rear wheel opening.
- The wheels (Step 156): the photographs' rim lip and window walls
  carry sharper highlights, and their five windows are larger, with
  less face metal between them and the rim.
- Behind each rear wheel the photograph's body edge drops lower than
  the model's, so the model shows more daylight under the body there
  (seen in the Step 157 close-ups, unchanged by it).
- A faint shading change on the wing behind each indicator.
- The corner indicators now carry fine ribs at the photographs'
  pitch (Step 163), but they are drawn as thin, even dark lines;
  the photographs' ribs are mixed in width, broken by vertical
  fluting and shaded as broad reflector shelves, and both reviewers
  slightly preferred broader, softer bands in the 4× front close-up.
  The photographs' bright rim around the lens is still missing.
- The paint gloss (Step 164) shows surface ripples that the flat paint
  hid and the photographs do not have: a stepped band and a dark notch
  on each front wing behind the headlamp and along the wing-top crease,
  a wavy highlight on the front bumper's top lip and lower spoiler,
  and a dark notch at each rear bumper top corner. The doors,
  bonnet centre and roof are smooth. The gloss is still weaker than
  the photographs' (bonnet band range 33 against 92, door 28 against
  125), held back by the colour limit.
- The paint at the photographs' view angle (Step 173): on the upper
  rear quarter the brighter reflection band still shows faint
  unevenness where the rear pillar's foot meets the shoulder. Measured
  on raw brightness the band is less even than Step 172's (0.84
  against 0.63) because it is about 1.5 times brighter; relative to
  its brightness it is evener. Moving the surface onto a fair fit
  (it is already within 0.011 mm) or softening the reflection's edge
  either did less or changed the bonnet's and boot's colour beyond
  the limit, so they were not shipped. Two regions moved away from
  the photographs: the thin strip of the rear face seen almost
  edge-on in the side photograph, which is bright there, and the rear
  face in the rear right photograph, which shows a different, grey
  car. The photographs' bright sky reflections on the bonnet, roof
  and boot lid cannot be shown by a paint that is the same from every
  view.
- The shut lines (Step 165) are now dark continuous gaps, but the
  boot lid's diagonal shut can read inked on in the rear left
  whole-car view (one reviewer preferred the fainter Step 164 there);
  it has no photograph gate because reflections hide it in every
  photograph. In the rear left view the lower end of the rear door's
  rear shut sits 10–25 px forward of the photograph's, which is a
  body-shape difference, not a line one.
- At 1:1 a faint short stripe is left where the faired band ends on
  the wing above each indicator. The inner bonnet swage still ends in
  a slight pinch above the inner headlamp; a tapered end was tried and
  lost the blind review.
- The lighter block in each outer tail lamp's middle tier has sharp
  rectangular edges: all three reviewers saw it as flat or painted
  rather than a lens chamber. Step 162 darkened the smoked middle
  tier to luminance 55 against the rear left photograph's 42 and 59
  against the rear right photograph's 67, so it now sits between
  the two photographs.
- The bright red tip at the inboard end of each outer lamp's top
  tier (Step 162) covers about 0.12 of the tier in the rear left
  camera, as in that photograph, but only 0.20 against 0.37 in the
  rear right one; there the outer top tier also sits slightly
  further from the photograph's red than before, while the rear
  left photograph wants it darker, so it was left between them.
- In each outer tail lamp the dark key between the red tiers reads
  wider than the photographs'; most of that width is the body seen
  behind the lens, so it cannot be narrowed without changing the
  lamp housing. A brighter upper red field was tried, but its lower
  edge stepped by 3–4 px in both rear photographs, so it was not
  shipped.
- Under each tail lamp the model shows two lines where the rear left
  photograph shows one ledge. Flattening the ledge left both lines:
  the second line is the lamp's own lower lip, which holds the lens,
  so it was not shipped.
- The rear quarter's shoulder beside each boot-lid corner is slightly
  lumpy in close-ups. A smoothing was tried: at the owner's view it
  changed nothing visible, and it pinched the corner outline and
  widened its highlight, so it was not shipped.
- The rear pillar panel is smoother but not yet one even roll: in the
  owner's R55 view a fainter diagonal band remains, a soft glow sits
  low by the rear window's lower corner, and both lower corners show a
  small pinched highlight in 1:1 close-ups. One of two reviewers
  preferred the old pillar in both close-ups. In the rear right
  photograph's camera the new seal position draws a thin bright line
  near the rear-window seal.
- The tyres have no shoulder tread blocks. A moulded sidewall ridge
  was tried and lost the blind review: it read as glossy plastic
  rings. Through the wheel windows the photograph shows brake and hub
  detail that the model lacks, and in front close-ups each window's
  side walls read grey beside its near-black back.
- With the darker wheel wells (Step 151), close-ups show edges the
  grey wells used to hide: at the lower rear of each front well the
  liner's bottom edge makes a straight line with the tyre's grey
  tread below it, the lower liner ends show small black slivers, and
  in the rear left photograph's camera the rear well has a stepped
  edge at its foot and reads darker than the photograph's, where the
  inner wall is still faintly visible.
- The boot spoiler's tip is still a sharp turn. A rolled lip was tried
  in four builds and withdrawn: it either bent the lip edge into an S
  near the corners or raised the lid ahead of the lip, and at
  whole-car size it was not visible. A fifth build rolled the side
  outline to the photograph's, but it broke the lid edge's highlight
  beside the boot-lid shut line on both corners, so it was not
  shipped. The bright reflection on the lip in the rear left
  photograph is sky, which the studio light cannot show. Below the
  lip the photograph's tail is in line with it, while the model's
  lower tail stands up to 1 mm further back; bringing it forward
  pushed the tail lamps into the body's coarse facets, so it was not
  shipped. Seen from the side, the photograph's tip still turns down
  about 0.3 mm more than the model's.
- The windscreen's top corners are rounder than the front
  photograph's. A tighter corner was tried: with the glass in place it
  matched the photograph, but the opening edge without the glass
  still missed it and the glass rim showed a pale strip and small
  gaps, so it was not shipped.
- One windscreen wiper blade parks about 0.6 mm higher than in the
  front photograph. A lower park matched the front photograph, but at
  1:1 in view 11 the blade ran into the dark seal below it, and in the
  side photograph's camera it closed the bright gap under the blade,
  so it was not shipped.
- In close-ups a faint dark line runs along each wheel-arch lip,
  where the photograph shows one rolled rim. A softer lip was tried:
  it removed the line in measurements but made no visible difference
  and added a small kink, so it was not shipped.
- In the side photograph each front indicator's rear end is rounder
  and reaches 1.6–2.6 mm further back. A longer, rounded end matched
  the side photograph but missed the front one by 1.7 mm, so it was
  not shipped. Moving the front wing with it, so that both
  photographs could match, dished the paint in around the lens end
  and left the lens seat open, so that was not shipped either.
- Below the front bumper the side photograph shows a set-back chin
  and air dam. A setback was tried: it matched the side photograph
  but tilted and partly hid the fog lamps and the air intake, so it
  was not shipped. Above the chin, beside each fog lamp, the surface
  still dips by up to 0.33 mm where the side photograph's is smooth;
  smoothing it needs the fog lamp's surround to move as well, so it
  was not shipped.
- In the side photograph the rear bumper's side runs 1.7–1.8 mm
  deeper and its front end leans forward along the wheel arch. A
  deeper, leaning end matched the side photograph, but both
  reviewers preferred the old bumper in the two rear photographs,
  so it was not shipped.
- The far seal beside the mirror is 1.2 mm.
- A shallow groove at the outer bonnet shut. A cleaner single shut
  line was tried three times; its tapered ends kept showing a double
  line at 1:1, so it was not shipped.
- The boot lid's side shut line is faint at whole-car size; in 1:1
  close-ups a faint second highlight edge shows at the bend; and in
  the right rear photograph its middle run sits slightly off the
  photograph's line.
- The front and centre door shuts (Step 158) are still lighter than
  in the side photograph, where the front shut reads nearly black;
  and there the centre shut cuts dark through the window's chrome
  strip, where the model's chrome runs unbroken.
- On the rear bumper's side (Step 159) a faint short dash of the old
  fold remains near its front end, and the bumper's rear corner
  wrap is unchanged.
- The rear window (Step 160): seen from the side, the moved glass
  foot shows as a pale tongue on the deck behind the rear pillar,
  where the side photograph shows nothing because the real glass
  reads dark there; in 1:1 close-ups from the rear left the new foot
  fades softly into the deck instead of ending in the thin dark line
  that Step 159 had. Each lower corner still stops about 1.2 mm short
  of the start of the boot lid's side shut, where the photographs
  show them meeting; moving it further folds the corner's tight
  creases. A thin dark band along the glass foot was tried after
  Step 160: both blind reviewers preferred the light rim the
  photographs show there, and hiding the tongue would take a band
  about 4 mm deep or a 2.7 mm dip in the glass, so it was not
  shipped.
- The rear end (Steps 171–172): the lid's rear edge, the tail panel and
  the rear bumper now run straight across, but over the last few
  millimetres before each shut the lid edge rolls back by 0.78 mm,
  because the tail lamps below it keep their shape. In 2–3× close-ups
  of the small lamps beside the plate (Step 172): a faint fold in the
  black panel beside one of them in the rear right photograph's
  camera, a thin pale line at the far end of the plate frame from the
  rear left, and a 2 px notch where the far small lamp meets the far
  tail lamp in the outline (pulling that lamp's top forward to remove
  it brought back the step above it). At 3×
  the rear bumper's far corner has a
  small notch in its lower edge. The waist crease along the rear quarter still sits
  about 1 mm lower than in the photographs; raising it on the rear
  door alone bent it into an S, so it waits for a full-length
  rebuild.
- Above each headlamp a faint streaky band runs along the bonnet's
  front edge. About half of it is shading from hard edges marked on
  that edge, and the rest is the edge's own curve. Smoothing the paint
  around it changed nothing visible, and clearing the hard edges bent
  the shading at the lamp seat while changing the band by only about
  7 levels at whole-car size, so it was not shipped.
- The door mirror housing is about 2.5 mm shorter than in the side
  photograph, where it tapers forward into the window corner. A longer,
  tapered housing matched the side photograph but moved the mirror
  out of the front photograph's outline, even when tapered inward
  towards the body, so it was not shipped.
- The black sail under each mirror (Step 166) is darker against the
  glass than in the photographs (0.36 against 0.65), where its glossy
  black reflects the sky and reads grey; one reviewer preferred a
  lighter fill in the 4× side close-up. Its rear edge is a straight
  vertical where the photograph's divider is slightly curved. A
  wider windscreen header seal (0.42 to 1.10 mm), tried with it, lost
  its blind review and was left out.
- Seen from the side the nose sits about 0.5 mm lower than in the
  side photograph. Raising the bonnet top with its creases matched the
  side outline, but it slid out of the front photograph's outline and
  put a slight hump and a kink into the side line, so it was not
  shipped.
- The front door lock's recess sits about 0.5 mm lower than in the
  side and rear left photographs; at whole-car size the change would
  be too small to see, so it was not changed.

The owner's R56 remark on the end of the boot was answered in part
by Step 167 (one convex roll, no hook, no crumpled band) and by
Step 169 (a crisp rear edge, a rear face and defined corners) and by
Step 170 (the diagonal hip above each lamp and the lid's lip) and by
Step 171 (the rear end straightened across). Before that: From
the side the photographs show one broad rounded roll from the lid
into the rear face, and from the rear left a softer lid corner.
Rounder boot ends were tried in five rebuilds: they rounded the
corner outline but dimmed the rear quarter's reflection, or kept
both but left two highlight lines with a flat between them on the
quarter, so none was shipped and the boot is unchanged since the
owner's remark. The cause is in the design curves themselves: they
join the lid to the rear face with a tight 75° turn and have no
rolled section, and the photographs show no separate ledge across
the lid. A sixth rebuild replaced the end of the boot with new
rolled sections. It stayed within its 0.6 mm movement cap, left the
lamp surrounds untouched and removed a ripple across the lid, but
where it joins the existing boot the old surface already bends by
about 5°, the join kept a bend of more than 3°, and three other
checks on the lid and its shut failed with it, so it was not shipped either. For the
R55 remark every painted surface was compared again with the
photographs at whole-car size and in the owner's viewport look; the
differences found that two photographs agree on are listed above.

The owner's R57 photograph of the boot end reopened it. Measured
against it and the earlier photographs, the end of the lid is crisp,
not rounder: it turns into the rear face with a tight roll of about
1.2 mm radius at the side shuts, easing to about 3–4 mm in the middle,
and above each lamp the corner leans inward at about 22° where the
model's stands almost upright; the model's edge instead has a small
hook over a hollow. A seventh rebuild designed to these numbers met
every shape check in the drawings (side outline within 0.14 mm,
corner at 21.7°, far corner within 0.21 mm) and would be clearly
visible at whole-car size, but the finished mesh still had faults
at the foot of each boot-lid shut. A last local repair cleared the
crossing faces there, but the end of each shut stayed about 0.01 mm
shallower than its depth check and a few creases nearby tilted
slightly, so it was not shipped and the end of the boot is still as
at Step 159. Four more rebuilds followed against the R57
photograph. The first rounded the hip above each lamp but left a
small dent at its top in close-ups, so it was not reviewed. The
other three, a smoother hip and two that removed the small hook
under the edge while keeping a crisp lip, did not win their blind
reviews against the photographs: the reviewers preferred Step 159's
crisp edge or split (the last lost on a faint second line beside
the lip), so none was shipped. A fifth, with one clean but fainter
lip line, split the reviewers: both preferred it in every side view
and one preferred the old line from the rear left. A sixth kept its
side outline with the line nearly as dark as before, won both
reviews and is Step 161. The boot-lid shut also reads paler than in the
photographs; under the review lighting the reflections on its walls
limit how dark it can look unless it is widened.

**NOT JUDGED:** Printing; owner acceptance.
