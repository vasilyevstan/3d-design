# Antares: review log

Coordinates are model mm. The nose points −X: the front bumper is at x = −75, the rear bumper at x = +75, +Y is the car's right side and z = 0 is the ground. Scale is 1:31.63, so the real 4744 mm saloon is 150.0 mm long, and the 1766 mm width is a half-width of 27.9. The real car's height is 1429 mm (45.2 model), its wheelbase 2761 (87.3) and its tracks 1477/1476.

This is a personal, non-commercial look-alike of the owner's first car, a 1990–94 four-door saloon, built like an unbadged game car. It has no maker's oval, no model script and a blank plate. Glass is omitted. It prints in place, without glue, on a Bambu Lab P2S.

Only numbers derived from public photos are recorded here. The photos themselves are not committed. The sources are public Wikimedia Commons photos of the reference car; their file names are left out so that the repository carries no maker or model name.

| Tag | Photo | Used for |
|---|---|---|
| H | Square-on profile, Cambridge | Calibrated square-on profile. Axle-to-axle pixels are fixed to the 87.3 mm wheelbase (0.1193 mm per px), and the roof check gives 45.0 against 45.2. It is the five-door hatchback (Steps 2 and 5), so it is used only for hardpoints shared with the saloon |
| S4 | Saloon, left-rear three-quarter | Seen at ≈ 36°: the glasshouse behind the B-pillar, the rear shut and the C-pillar |
| S2 | Ex-police saloon (1992), straight-on rear | Scaled from the 520 mm plate |
| S3 | Ex-police saloon (1992), right side | Right side of a saloon |
| S1 | Dark-green saloon (1994), front three-quarter | |
| ST | Saloon (1992), rear three-quarter | |
| TX | Taxi saloon (1992), rear three-quarter, elevated | |
| N | White saloon registered November 1991, front three-quarter | The nose: lamps, beak, grille, plate and bumper strip (Step 5) |
| B | Saloon (June 1994), front three-quarter | Nose comparison (Step 5) |
| O | The owner's photo (private) | Rear of the owner's car: tail-band split and lamp colour (Step 5) |

## Step 0: draft 1, mechanics first

Draft 1 solved the print-in-place problem before likeness.

- **Joints** (`joints.py`): captive vertical door pins (R1.10 in a fixed fork, rotor R2.45), bonnet and boot barrels (R2.36 at y = ±12), and four captive wheel races (spindle R1.55, race R4.35). Every joint has hard stops: 34° for the doors, 53° for the bonnet and 52° for the boot.
- **Gates** (`check_motion.py`): every rigid group must be one connected component. There must be no intersection through each sweep, no contact across 100 simultaneous poses, and no sampled closed gap under 0.32 mm. Length must be 150.00 ± 0.04.
- **Print evidence**: Bambu Studio slices of the car and of a nine-piece clearance coupon (0.35, 0.40 and 0.50 mm per side), with numeric support audits.

The likeness review of draft 1 found it read as a generic boxy saloon. It had equal overhangs, a low belt, a short front door, a slab nose and tail, turbine wheel covers and no quarterlight. Step 1 deals with that. The joint contract and gates stay as they are.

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

Plan L2 turned D1–D7 into numbers: section functions, shut lines, the glasshouse, the tail tiers and the print supports. The same three reviewers challenged it. While re-measuring their points, photo H turned out to be the five-door hatchback. Its divider leans about 44° and its rear shut kinks back to x 36.8, where the saloon's shut is vertical. Everything behind the B-pillar above the belt now comes from the saloon photos S4 and S2. H keeps only the hardpoints both bodies share: the axles, arches, belt, A-pillar, B shut, bonnet and nose.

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
- **D9. Arches.** R 12.2 about (axle x, z 9.8), top 22.0. The tub's inner radius is ≈ 11.2.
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

The three likeness reviewers from Step 1 scored the Step 4 car 6 (Sol), 5 (Grok) and 4/10 (Opus, "a formal long-boot saloon"). Close-up perspective renders traced the Volvo read to four causes:
1. **A rear "tunnel".** The rear screen sat about 2 mm below fat green C-pillar walls. The sails had been fitted to photo H, which is the five-door hatchback with fastback glass to the tail. Every saloon photo (S1, S4, ST, TX, O) shows a slim body-colour sail flush with a big rear screen.
2. **A slab nose.** Separate lamp boxes sat in a tall panel under a thick bonnet brow, with no beak.
3. **The tail.** Thin bright stripes and a square boot edge.
4. **The renders.** Matte grey glazing and orthographic three-quarter views flattened every curve.

### Decisions

- **D48. Saloon references only behind the B-pillar.** H keeps only the wheelbase and the front hardpoints.
- **D49. Flush rear screen, slim sails.** The sail ends at (48.6, ±21.3, 33.0). The screen base is at (46.3, ±21.0), z 34.0 at the centre falling to 33.4 at the corners, with a 0.6 black seal. The deck stays body colour, and the divider trim is gone.
- **D50. Renders only.** Glazing parts get a glossy graphite material, chosen by part name. Slicing uses the colour keys, so the print is unchanged. The three-quarter and Open views are perspective (36 mm sensor, lens 36·distance/scale, about 46–49 mm); the elevations stay orthographic.
- **D51. N1 nose.** The target is N, the white 1991 saloon. B's taller 1994 grille reads Volvo-like, so it is not used.
  - One wide silver lamp unit per side runs up under a 0.6 bonnet lip. The lip prints over lamp-top landings 0.24 below it.
  - Between the lamps, the bonnet drops in a body-colour beak to a low black grille (|y| ≤ 7.4, z 18.75–21.35) with two slats, at z 19.3 and 20.35.
  - The beak's flat bottom (z 21.84) prints over the nose-panel landing at 21.6, as the skins do.
  - A green grille frame was dropped because it hid the insert. The green nose panel reads as the body-colour frame.
- **D52. Beak flare.** From |y| 7.75 the beak's lower edge eases up to the bonnet edge at |y| 10.75, measured on N. Opus first proposed 12, then withdrew it. The lamp and landing tops follow the flare with a slope-scaled gap, gap·√(1 + slope²). The gate measures normal distance, so a vertical gap alone would close on the slope.
- **D53. One-arc boot roll.** One R2.5 arc forms the rear edge. The lid skin, the lid tail panel, the rear deck and the fixed tail corners all share it, so nothing steps at the shut lines. The arc's lower tangent stays at z ≥ 28.2, above the lamp tops at 27.4. Sol proposed R1.5, Grok R2.0 and Opus R2.5.
  - The boot hinge risers turn black.
  - The 5–7 mm deck trough comes from the hinge at (50.5, 27.6), so it stays: a body-colour filler could only reach x ≈ 47.6–48.4 inside the lid's sweep.
- **D54. Tail band from O.** One full-width smoked band carries wine-red upper and lower tiers on both the lid and corner units: red 25.4–27.4, smoked 22.3–25.4, red 20.0–22.3. That is 27/42/31 %; Opus measured 27/41/32 and I measured 27/43/30. The plate sits in the black centre band.
- **D55. Wine-red lamps.** Slot 4 is `#7A1F2A` (was `#AF202B`). O's lenses sample at #51–73 / 23–27 / 29 in shade.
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

Scores are front / side / rear, out of 10, against "reads as the 1990–94 saloon, not a Volvo 940".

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

- **Check each reference's body style before fitting a silhouette.** The hatchback profile put fastback sails on a saloon.
- **Zoom in on the signature cues and measure them in model mm.** Here that meant the beak, the lamp corners and the tail split.
- **Check every reviewer claim against the photo before acting.** In this round, five proposals were rejected and four adopted on photo evidence.
- **Scale clearances under sloped moving edges by √(1 + slope²).** The gate measures normal distance.
- **Landings make thin lips printable.** The bonnet lip and beak print as 0.24 bridges, like the skins.
- **Share one arc across shut lines,** so a roll never steps.
- **Bound review rounds** with a reply format, a word cap and view-only access. Send a wrap-up note to a reviewer that runs long.
