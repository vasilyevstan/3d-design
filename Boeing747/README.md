# N473EV — 200 mm Boeing 747-121(SF)

![The four-color 747 climbing on its one-legged takeoff stand](views/cover.png)

This is the **getaway aircraft from *Die Hard 2***: Evergreen's 747-121(A/SF) N473EV, with a short upper deck. It is shown in the takeoff climb: 15° nose-up, with **the landing gear down**, on a one-legged stand whose tapered swan-neck leg keys into a belly socket. Candidate 21 restores five high-detail, whole-unit gear prints; no tyre or other small gear detail is a separate print. Candidate 20 (`5e5e1ed`) remains the gear-up alternative.
- **Nose and flight deck:**
  - a forward nose and shoulders re-lofted to the ACAP plan and front views: plan half-breadths within 0.10 mm of ACAP from x 3 to 23 (candidate 19: 1.28 mm too wide), and upper shoulders pulled in towards the crown;
  - a smooth, seamless radome that runs into the short upper-deck hump, whose crown stands 2.9 mm (about 1.0 m full size) above the main crown, as in Boeing's body data;
  - straight-edged, light alloy-grey windscreen panes: a wraparound No. 1 on each side, meeting at a 0.64 mm centre post, then No. 2 and No. 3. Head and sill lines are level and the porcelain posts run full height;
  - a thin white sill line (0.52 mm) under the panes, then the dark anti-glare visor. The visor runs from a point on the centreline to No. 3's aft corner, and its lower edge rises outward in a U, as on N473EV.
- **Windows:** a continuous main-deck window row in the dark band. There are 72 windows on the port side, where the main-deck cargo door interrupts the row, and 81 on the starboard side. The row continues over the wing root, as on the aircraft. The five passenger doors on each side carry an alloy door window.
- **Doors:** five engraved passenger-door outlines per side, the port cargo-door outline, starboard lower cargo doors, a bulk cargo door, closed engraved body- and wing-gear bay doors, open doors attached to the gear struts, and the closed forward nose-gear door pair.
- **Surface lines:** wing control-surface breaks, the rudder split and the elevator inboard/outboard split.
- **Tail cone:** a smooth cone ending in a dark APU nozzle with a rolled lip around a dark exhaust bore, with no joint ring; the livery bands converge and taper out before it.
- **Wings:** 7° dihedral on the lower surface, four flap-track canoe tabs per wing with the canoe body outlined by a relief groove in the lower wing land.
- **Engines:** four JT9D-style nacelles, 21.0 mm long. Each has an alloy inlet lip, a thrust-reverser seam, a fan-nozzle step, an exposed core cowl with an alloy heat shield along the pylon, an exhaust plug, and an integral dark fan face with an alloy spinner and 12 swept fan ribs anchored at both ends.
- **Landing gear:** five keyed prints: Nose, left/right Body and left/right Wing. Each complete unit prints with its tyres, hubs, struts, braces, links, lights and doors; no tyre, wheel, hub, door or brace is printed separately. All 18 tyres use the same 3.31 × 1.15 mm scaled size. The wing bogies tilt 50° and the body bogies 9° front-axle-up; the vertical nose leg has 0° rake. Some small details are simplified for printability: the upper hub faces are solid and the torque links are webs, not open scissors; the nose aft doors are omitted after their trial panels failed the deposited-G-code checks.

**Use the stand for display.** In this kit the four main bogies are fixed at their takeoff angles. They do not pivot flat for tabletop use. Neither the [original pivot](REVIEW.md#candidate-22--rejected-moving-gear-trial) nor the [slimmer pivots and fixed tabletop study](REVIEW.md#candidate-23--slim-pivot-trials) passed the print checks.

**C28, opt-in experimental gear proof: [C28/](C28/README.md).** This answers the owner's remark that the C27 wheels are white and the gear looks parked even though the aircraft sits on the stand.
- **Airborne gear:** C28 has the in-flight gear pose. The wing trucks tilt 53° nose-up and the body trucks 7°, and the nose gear is straight. The oleos are extended 1.10 mm on the mains and 0.60 mm on the nose, and the tyres are round.
- **Black tyres:** the tyres print black with white Ø1.40 hubs.
- **What changes:** only the gear plate. Plates 1–3 are the C27 plates byte for byte.
- **Print first:** `C28/proof/Boeing747-C28-P4-gear.gcode.3mf` (58 min, 13.6 g, 19 colour changes). Then do the five checks in the C28 README.
- **Caveat:** a few small bed-side overhangs on the wing struts still fail a print check. The lead authorised them for this exact plate only, and they are disclosed. Your physical tests decide.

**C27, opt-in: [C27/](C27/README.md). Digitally validated; physical proof pending.** The owner printed the C25 moving gear and it **failed**: it was too small and fragile, and the pivots did not work.

C27 makes two changes:
- **Gear:** five fixed one-piece gear units with no pivots: struts Ø1.80/1.65, a 1.30 mm beam and Ø1.40 axles.
- **Airframe:** three proportions fixed: the aft keel and tail cone, the mid-wing trailing edge and the tailplane root.

Print order:
1. Print the 24-minute [gear proof v2](C27-gear-proof/README.md) plate first. It holds the five units and a white gauge with the five real keyed seats. Proof v1 is superseded; do not print it.
2. Report the A1.4 checks.

**The default kit stays C21** (`Boeing747-P2S.3mf`, below). C27 or C28 becomes the default only after its physical proof passes.

**Moving main gear (failed on the owner's print): [C25-moving-gear/](C25-moving-gear/).** Candidate 25 is a separate five-plate kit. Its four main gears are a one-piece leg plus a four-wheel truck with a built-in pivot peg. The digital checks passed, but the owner's physical print failed: too small and fragile, and the pivots did not work. Do not use it. See [C27](C27/README.md) and its [gear proof v2](C27-gear-proof/README.md).

**To print, open [Boeing747-P2S.3mf](Boeing747-P2S.3mf) as a project in Bambu Studio.** All three plates are already arranged and sliced. There are 14 named print objects, including the five complete gear units and stand, plus 3 pins cut from 1.75 mm filament. The slicer generates small, bed-linked supports under the gear assemblies; remove them from the open slots after printing. Supports are not separate parts. This kit has been checked **digitally only and has not been physically printed**. Print a test plate before committing a full spool.

| Dimensions | Model |
| --- | ---: |
| Aircraft length / span / height | 200.0 / 168.80 / 56.44 mm (fin top 54.30 mm above the c19 tyre-plane datum; gear is in the takeoff-climb pose) |
| Approximate scale | 1:353 (2.8304 mm per metre) |
| Stand base / post height / pitch | 104 × 88 × 1.4 mm ellipse / 60 mm / 15°, keyed belly peg on a tapered swan-neck leg |
| Displayed on stand (length / span / height) | 202.5 / 168.8 / 102.5 mm |

## Close-ups

The close-ups are original Cycles renders of the printable geometry, in the four print colors. They are not photographs of a print. The technical views are Workbench renders with shadows off; the shadow pass drew diagonal streaks that are not in the geometry.

| | |
| --- | --- |
| ![Main-deck windows, door outlines and wing root](views/photo-cabin.png) | ![Inboard engine with the integral fan face, heat shield and pylon](views/photo-engine.png) |
| ![Belly from below: engraved gear-bay doors and the canoe relief](views/belly-doors.png) | ![Detailed complete landing-gear units](views/photo-gear.png) |
| ![Body and wing landing-gear mechanisms](views/gear-mechanism.png) | ![Wing underside with flap-track canoe tabs](views/photo-wing-underside.png) |
| ![Tail with fin stripes, rudder split and tail cone](views/photo-tail.png) | ![The aircraft seated on the takeoff stand](views/takeoff-stand.png) |
| ![Nose plan x 0–35 with the ACAP plan half-breadths](views/nose-plan.png) | ![Tail cone: side, rear three-quarter, APU exhaust and from below](views/tail-cone.png) |

![The stand from the front: head-on and the two front-low cameras](views/stand-front.png)

![Candidate 20 and c21, matched cameras: nose, gear, stand and overall shape](views/before-after.png)

![Candidate 20 and c21 nose profile from the owner's comparison angle](views/nose-before-after.png)

Other views: [profile](views/profile.png) · [nose profile](views/nose-profile.png) · [plan](views/plan.png) · [front](views/front.png) · [reference stations](views/reference-stations.png) · [flight deck, port](views/flight-deck.png) · [flight deck, starboard](views/flight-deck-starboard.png) · [gear side](views/gear-side.png) · [running gear](views/running-gear.png) · [engines](views/powerplants.png) · [stand alone](views/stand.png) · [stand side](views/stand-side.png) · [peg and socket](views/stand-peg.png) · [whole aircraft on the stand](views/takeoff-stand-full.png) · [assembled](views/assembled.png).

### What is to scale?

**General arrangement.** It comes from [Boeing's classic 747 manual, D6-58326](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/747_123sp.pdf), §2.2.1. The 231 ft 10 in overall length fixes the scale. The 59.64 m span, 6.50 m body width, engine centrelines, gear stations (for the door outlines) and tail span fix the other main landmarks. The manual's door table gives:
- the passenger-door stations, 9.50/18.80/30.61/40.74/55.14 m from the nose;
- the cargo-door positions;
- the flap-track fairing stations.

The nose gear axle is at x 21.935 mm; the wing and body main gear axle stations are x 90.050 and 98.750 mm from the radome. The fin rises above the crown at 149.8 mm.

**Livery.** It follows same-airframe photographs and film stills, with the titles removed for the film:
- a dark upper band carrying the main-deck windows, a white cheatline and a green lower band, all continuous across the radome, over a white belly. The bands run level along the forward fuselage (dark 15.45–17.75 mm, white 14.78–15.45 mm, green 12.30–14.78 mm above the c19 tyre plane) and only sweep up towards the tail aft of x ≈ 166 mm. On the tail cone they converge and taper out: green ends at x 190.8, dark at 192.45 (the white cheatline, the same colour as the cone, runs on to 192.5), ahead of the dark APU nozzle. This ending is a printable interpretation of the same-airframe photographs, not a measurement;
- light windscreen glass on a thin white sill line over a dark anti-glare visor;
- three upper-deck lights per side;
- on the fin, two dark and two green diagonal stripes and a text-free dark ring.

The exact shades are approximate.

**Sources.** [September 1989 aircraft photograph](https://www.jetphotos.com/photo/9703936) · [airframe and engine record](https://www.jetphotos.com/info/747-19657) · [period photo and film identification](https://www.airliners.net/photo/Evergreen-International-Airlines/Boeing-747-121-A-SF/1582563) · [film livery note](https://www.imdb.com/title/tt0099423/trivia/?item=tr1067264). The reference images were compared locally and are not redistributed.

**Printing compromises.** At this scale some details are simplified:
- Engraved lines are at least 0.45 mm wide; color inlays are at least 0.7 mm.
- Each fan is suggested by 12 swept ribs on a dark fan face, not every blade.
- The canoe bodies are suggested by flat tabs and a relief outline; they do not hang below the wing.
- The gear is shown extended for the takeoff climb. Bay doors are represented by engraved outlines; strut doors are integral parts of their complete gear units.
- Louvres, beacons, aerials and the small U.S. flag are deliberately omitted.
- This is not a frame-for-frame reconstruction of the film.


### Print settings

Use the **P2S, 0.4 mm nozzle, Textured PEI plate, Bambu PLA Basic** presets. The project uses:
- 0.12 mm layers, a 0.20 mm first layer;
- Arachne walls, three wall loops, 15% infill and a prime tower;
- no supports on the fuselage, wings, engines or stand; small bed-linked supports are generated under the five gear units.

Some objects override these:
- **Engine bodies:** a 2 mm outer brim.
- **Gear units:** `outer_wall_line_width = 0.46 mm` and `enable_support = 1`.
- **Stand:** the project defaults (three walls, 15% infill). The thin leg is mostly wall.

Do not scale individual objects, auto-arrange, or flatten the colored volumes independently.

| AMS slot | Filament in project | Where it goes |
| --- | --- | --- |
| 1 | Porcelain / warm white `#F3F1E9` | Fuselage, white belly, cheatline, cockpit posts and sill line, fin, engine cowls, gear struts and stand |
| 2 | Evergreen green `#267156` | Lower fuselage band, two fin stripes |
| 3 | Alloy / light gray `#A6ACB0` | Windscreen panes, main-deck and door windows, wings and canoe tabs, gear pistons/hubs, inlet lips, spinners, heat shields and cores |
| 4 | Blue black `#243542` | Upper-deck lights, upper band, anti-glare visor, fin stripes and ring, APU nozzle and exhaust, fan faces and tyres |

| Plate | Named objects and orientation | Estimated time | Filament incl. purge and tower |
| --- | --- | ---: | ---: |
| 1 | `Fuselage_L`, `Fuselage_R` and all five `Gear_*` units. Fuselage halves glue-face down; gear units print on their outboard faces | 10 h 45 m 00 s | 147.80 g |
| 2 | `Wing_L`, `Wing_R` lie on the lower wing land, canoe tabs flat on the bed; the four `Engine_*` stand intake-down on a brim, fan face and spinner integral | 4 h 16 m 53 s | 57.62 g |
| 3 | `Stand`, upright with the base on the bed | 58 m 15 s | 13.28 g |

Total slicer estimate: **16 h 00 m 08 s and 218.70 g from the spools**. This includes 248 / 113 / 0 filament transitions across the three plates. Leave some filament beyond the estimates for the prime tower, purge and supports.

Print the plates separately. Before sending each plate, check the four slot mappings and that the bed is clear.

### Dry fit and assembly

![Numbered exploded assembly showing the named component groups](views/assembly-guide.png)

`L` and `R` are the pilot's left and right when facing the nose. `In` means the engine nearer the fuselage. Identify the plate 1 gear and plate 2 engine parts by their object names **before** removing them. Fan faces, spinners, canoe tabs and tyres are already part of their print objects.

1. **Clean before fitting.**
   - Let the plate cool, and remove the engine brims at the inlet rims.
   - Inspect every key, socket mouth and pin hole for burrs. Do not force a tight fit, and do not drill a blind hole deeper.
   - Cut three pins of **5.0 mm** from 1.75 mm PLA filament with square ends (4.7 mm if a hole proves shallow on the dry fit).
2. **Close the fuselage.**
   - Lay `Fuselage_L` glue face up. Push a pin into each of its three Ø2.05 holes (front, middle, aft), then lower `Fuselage_R` squarely onto all three. Glue the pins.
   - Check that the nose, windshield centre post, bands and fin stripes meet flush.
   - Separate the halves, glue the mating lands and let it cure. Keep glue out of the stand socket.
3. **Wings.** Fit `Wing_L` straight in from the side; the tongue engages about 4.2 mm. Repeat with `Wing_R`. Check symmetry and the 7° dihedral from the front before bonding.
4. **Engines.**
   - In order: `Engine_L_In`, `Engine_L_Out`, `Engine_R_In`, `Engine_R_Out`.
   - Each pylon key goes up into its wing pocket, with the inlet facing the nose. Glue at the pylon, not at the thin wing skin.
   - The outboard engines carry their mounting pad on the pylon top. Glue that flat pad face to the wing underside.
5. **Landing gear.**
   - Break away the bed-linked supports in the open spaces under the truck beams and between the tandem tyres; connected support sections may need to be broken apart. The digital per-bead peel simulation found a maximum individual release shift of 0.36 mm. Do not lever against the tyres or piston. Physical support removal has not yet been tested.
   - Dry-fit each complete `Gear_*` unit into its keyed seat. Keep the nose, body and wing units at their named stations; do not separate the tyres, hubs, braces or doors.
6. **Display.**
   - Put `Stand` on a level surface. Its keyed peg enters the rectangular socket in the belly just aft of the wing-body fairing; the key sets the yaw.
   - Hold the aircraft at the 15° pose and lower it **vertically along the peg axis** (the straight top of the leg), not along the curved leg, until the belly seats on the peg shoulder. To remove it, lift it straight up at least 15 mm before tilting.
   - Leave the stand **unglued**. Keep any glue on the fuselage at least 3 mm forward of the tail tip, so the APU exhaust stays open.

**Parts and pins.** Earlier candidates printed fans, canoes and dowel keys as loose parts. They are now integral or replaced:
- **Fan faces (4):** the engines still print intake-down. The dark fan face is the floor of the intake, bridged from concentric wall loops, with the spinner standing on it. A concealed 0.1 mm flare at the spinner root lands the inner end of each of the 12 ribs, so every rib is anchored at both ends and nothing hangs.
- **Canoes (8):** each wing carries four flat canoe tabs on its bed face, with a relief groove in the lower land outlining the canoe body; no support and no separate part.
- **Dowel keys (3):** replaced by three 1.75 mm filament pins in Ø2.05 × 2.6 mm holes in each fuselage half.
- **Gear (5):** one complete keyed unit each for Nose, left/right Body and left/right Wing. Tyres, hubs, struts, braces, links, lights and doors are integral; no tyre or gear detail is a separate print. Upper hub faces are solid, torque links are webs, and aft nose doors are omitted. Physical fit and support removal remain untested.
- **Stand peg:** it is part of the stand.
- **Outboard engine pad:** it prints as part of each outboard engine, not the wing. Glue its flat top to the wing land.

### What was verified (digitally)

All of these checks are on the exported meshes and the sliced G-code. None of them is a physical print test.

- **Assembly sweep.**
  - The 8 nominal assembly motions (fuselage on its pins, wings, engines, and seating the aircraft on the stand peg) were swept in the order above, in steps of at most 0.12 mm. Each sweep stops 0.035 mm before the intended contact.
  - The 7 keyed joints were also sectioned with +0.08 mm on each key and −0.08 mm on each socket.
  - The outboard engine pads seat 0.08–0.10 mm under the wing on 100% of 120 samples.
  - The nearest gear-to-stand clearance is 1.098 mm. The plane clears the stand after a 15 mm straight withdrawal; only then should it be tilted. Minimum clearance through the tilt sweep is 1.262 mm.
- **Pins.** All 6 pin holes print as Ø1.98–2.00 voids from plane 0.38 to 2.30 with a 2.6 mm roof depth: a 5.0 mm pin leaves 0.2 mm of end space and engages each half 2.4 mm. A Ø1.75 hole (radius 0.839) and a 5.3 mm pin (−0.1 mm) both fail. The holes keep at least 2.05 mm of wall to the skin.
- **Gear doors and supports.** Closed body/wing bay door outlines and the closed nose forward door are engraved; open strut doors are integral to the gear units. Bed-linked supports are digitally checked for tyre clearance, bond depth and modeled peel paths: none is under or bonded to a tyre, the largest bed-side tyre-shoulder contact is 0.20 mm², dk2 overlap is at most 0.041 mm² at 0.030 mm depth, and all grazing support beads have modeled individual release shifts ≤0.360 mm. The connected support may need breaking into sections. A bead along each door groove fails its gate. Physical support removal has not been tested.
- **Door windows.** 10 of 10 alloy door windows print in slot 3, at least 0.77 mm inside their door outline; a 1.0 mm shift and deleted window paths both fail.
- **Fan faces.** Each engine's spinner prints as one connected column from the lip plane with a 1.06 mm² foot (≥0.55). The dark fan face covers 98% of its r 1.0–2.6 annulus on plane 3.14, laid as concentric wall loops anchored to the cowl wall with bridges no longer than 5.0 mm. All 12 ribs print as 12 separate clusters with empty gaps between them on both rib planes of all four engines (a filled annulus scores 1 cluster with 12 of 12 gaps filled; deleting the ribs gives 0). Both ends of all 48 ribs overlap the layer below by at least 0.062 mm inboard and 0.070 mm outboard (≥0.030); without the spinner flare (run 2) the inner ends fell 0.019–0.053 mm short, and clipping each inner foot by 0.12 mm drives all 48 to −0.020 or less.
- **Canoe tabs and relief.** All 8 tabs print on both first planes at least 0.61 mm wide and connected to the wing; deleting the second-layer tab paths or the neck fails. All 32 relief-groove witnesses stay void on the first layer with solid wing beside them and a roof on plane 0.26; filled grooves give 0 of 32. The wing keeps at least 0.70 mm over each groove.
- **Flight deck.**
  - No. 1's outer corners stay at their side-photo stations, sill corner x 12.11 and head corner x 13.53, with their head-on |y| (2.30 / 1.53) taken from the narrower skin. The candidate 19 values (2.75 / 1.90) on this skin would move them 0.77 / 0.48 mm aft and leave No. 2 a 0.07 mm top edge; it keeps 0.64 mm.
  - The visor tip stays at x 8.30 and its lip, at x 10.3, sits 0.248 mm below the tip on the skin (0.10–0.30 allowed: a near-flat visor bottom). The lip is now gated relative to the skin, not at the candidate 19 height, which would put it 0.125 mm above the tip.
  - Each half keeps its 0.32 mm half of the centre post on its first layers.
  - The No. 1/No. 2 post is 0.60 mm wide and the No. 2/No. 3 mullion 0.55 mm; both are checked in the G-code and in 3D. A control narrows each post to 0.40 mm, and the gate then fails.
  - The panes are straight: level head and sill lines, and No. 2 is 1.15 mm tall at both ends, the same as No. 1's outer edge.
  - The 0.52 mm porcelain sill line between the panes and the visor reaches the outer skin: 100% of its 361 midline samples per half have porcelain paths within 0.45 mm, with no gap. Deleting those paths over mid-No. 1 opens a 1.04 mm gap and the check fails.
  - The glazing inlays are at least 0.62 / 0.52 / 0.58 mm deep along the skin normal (No. 1 / No. 2 / No. 3), and the visor tail 0.31 mm (≥0.30).
- **Negative control.** `--suppress-features` removes the paths of the 4 cockpit mullions; every one of them then fails, as it should. Every other G-code gate runs its control on every run.
- **Print cost.** The slice is gated at no more than 281 / 141 / 0 filament changes per plate, 17 h 45 m and 251.05 g. c21 slices at 16 h 00 m 08 s, 218.70 g and 248 / 113 / 0 transitions.
- **Engraved lines.**
  - 350 of 350 gated groove probes have walls inside the groove.
  - The gate covers only probes facing up on the bed (normal z ≥ 0.98) and at least 0.2 mm deep. Lines on curved or steep skin are present in the mesh but are **not proven to survive slicing**, except the gear doors, which have their own gate above.
- **Shape.**
  - Nose plan half-breadths within 0.104 mm of ACAP from x 3 to 23 (candidate 19: 1.280); crown at x 4 / 8 within 0.074 mm; x ≥ 32 unchanged (0.004). Shoulder half-widths at x 16 are 5.41 / 3.51 mm at 5 / 8 mm above the belt (ACAP 5.47 / 3.43 ± 0.35; candidate 19: 6.71 / 4.73; without the shoulder pull-in 6.07 / 4.29).
  - Nacelles 20.95 mm lip to plug tip, fan-cowl step at 8.35 and core/plug step at 16.60 (candidate 19: 16.35 / 9.45 / 13.70).
  - Wing trailing edge within 0.20 mm of the ACAP planform at four stations; tip chord 10.80 mm.
  - Dihedral 7.00° on the lower surface and 4.45° on the upper crest (candidate 19: 4.27° / 1.47°), with the wing root datum 1.5 mm lower; cowl bottoms 3.58 / 5.88 mm. The wing-body fairing moves no more than 0.023 mm, and the shortened wing mortise keeps 0.66 / 0.58 mm walls (the unshortened box: 0.04).
- **Tail cone.**
  - The cone runs straight from x 185 to the tip: largest deviation from a straight chord 0.169 mm (limit 0.20; candidate 18: 0.397), ending at a Ø2.10 station whose flat terminal face, inside the rolled lip, is Ø1.80. The old joint ring is gone (skin deviation 0.005 mm; the ring scored 0.300).
  - The cone end aft of the bore floor is a dark nozzle; its outer edge rolls back over r 0.90–1.06, leaving a 1.97 mm² flat end annulus (2.90 without the roll). The nozzle annulus is at least 95% dark and at most 2.8% white on 14 G-code planes.
  - The APU exhaust is a real Ø0.85 bore floored by a dark plug at x 193.25: all rear rays hit the dark plug. In the G-code the bore stays at least 0.661 mm open at all 28 witness stations on the two seam layers, and the dark floor ends at x 193.22–193.25. A filled bore, a bore filled with dark, a stripped rim or a missing plug each fail.
  - The nozzle wall is at least 0.51 mm at x 194.24.
  - The bands end with deposited outer-wall paths at their tapered ends and no green or dark paths aft of them; an injected green path at x 193 is detected.
- **Wings on the bed.** Each wing lays 1269 / 1265 mm² of first layer (≥700; 967 mm² in the mesh). Every object has at least 60% of its footprint on the first layer.
- **Elevator split.** Engraved with at least 0.613 mm of skin left under it; at least 0.158 mm deep in the G-code at x 189.2, 189.8 and 190.6.
- **Stand (CAD gates passed; physical checks pending).**
  - **One part, keyed, white.** The stand prints in Porcelain (slot 1). The peg enters the belly socket with 0.20 mm clearance per side in the G-code, and the socket roof bridges over it. Lift the model straight up 15 mm along the peg axis before tilting; at that height the measured minimum clearance through the 0–10° tilt sweep is 1.262 mm. The 12 mm early-tilt control fails at 0.759 mm.
  - **Clearances.** Leg to belly 0.626 mm; socket to the nearest pin hole 21.3 mm and to the nearest gear-door groove 1.27 mm.
  - **Front occlusion.** Head-on, the stand hides 2.36% of the aircraft's front view and is 4.875 mm wide at most; from the two front-low cameras at most 2.14% and 5.25 mm. A Ø8.6 straight leg scores at least 3.62% / 8.6 mm.
  - **Leg.** One S-curve, tangent 32.6° (no kink), overhang at most 31.9°. The printed y-width matches the design at four heights (5.84 → 4.40 mm, within 0.25 mm), with 3 wall crossings on each side.
  - **Stability.** The narrower nose moved the CG aft, so the peg moved 0.66 mm aft with it: the aircraft CG is 0.004 mm from the peg axis; base-edge margin 43.7 mm, tip angle 36.4°. Leg stress from the aircraft's weight is 0.50 MPa; a 0.12 N side pull on the nose adds torsion for 1.3 MPa.
  - **Printability.** One part with no floating islands over 569 layers; deleting three leg layers creates one, as the control requires.
  - These are estimates, not tests of adhesion, creep, friction or knocks.

**Check on your first print.** The thin 1.4 mm stand base must lie flat, with no more than 0.3 mm of lift at its unloaded edge. The 0.32 mm centre half-posts, the 0.55 mm No. 2/No. 3 mullions and the 0.52 mm sill line under the windscreen must print as unbroken white lines. On the wing plate, check that each fan face is closed and dark with its spinner standing, and that the canoe tabs are joined to the wing.

Then check:
1. **Pin dry fit.** Each 5.0 mm pin goes fully into both halves by hand and the halves close with no gap; if not, cut 4.7 mm pins.
2. **Spinner foot.** Every spinner stands upright on the fan face with no crack at its base.
3. **Fan face.** Each fan face is a closed dark disc with 12 ribs visible, not loose strands.
4. **Seat and yaw.** The peg goes fully home by hand, and the key holds the aircraft square to the base with no visible yaw.
5. **Pitch.** The aircraft sits at 15° nose-up.
6. **Roll.** Wingtips are level within 1 mm with no rock on the peg.
7. **Nose nudge.** A 12 g (≈0.12 N) sideways pull at the nose tip for 10 s neither turns the aircraft on the peg nor leaves the leg bent.
8. **Tilt-capture.** Tilted by hand, the aircraft returns to the seat; it cannot rock more than about 2°.
9. **Lift-off.** Lift straight up the peg axis with no touch on the belly doors.
10. **Leg flex.** Press the leg sideways by hand: it springs back with no crack or set.
11. **APU bore.** The dark exhaust shows open in its dark nozzle, with no glue or stringing inside.
12. **Wing first layer.** The whole lower wing land is a printed first layer on the bed, not drooped strands, with the canoe relief grooves open.
13. **Outboard pad.** The glue line between each outboard pad and the wing is thin and continuous.

If a stand check fails, see [REVIEW.md](REVIEW.md).

Evidence: [assembly](data/assembly.json), [G-code paths and gates](data/paths.json), [per-object mass](data/mass.json), [plate estimates](data/times.json), [plate layout](data/layout.json), [geometry](data/geometry.json).

### Files and rebuild

| Artifact | Purpose |
| --- | --- |
| [Boeing747.blend](Boeing747.blend) | Editable assembled model with named part collections, print colors and presentation cameras |
| [Boeing747-P2S.3mf](Boeing747-P2S.3mf) | Ready-to-open three-plate project, sliced; the preferred print input |
| [C28/](C28/) | Candidate 28, OPT-IN **experimental gear proof**: airborne gear (wing trucks 53°, body 7°, oleos extended) with black tyres. Only the gear plate changes; plates 1–3 are C27. Print `proof/Boeing747-C28-P4-gear.gcode.3mf` first (58 min, 13.6 g, 19 colour changes); the full kit `Boeing747-C28-all-plates.gcode.3mf` (17h05m, 232.0 g) waits for the proof. The disclosed failed print checks are in its README. C21 stays the default |
| [C27/](C27/) | Candidate 27, OPT-IN ("digitally validated; physical proof pending"): corrected airframe + fixed gear. Print from `Boeing747-C27-all-plates.gcode.3mf` (4 plates, 16h31m, 220.8 g). C21 stays the default |
| [C27-gear-proof/](C27-gear-proof/) | Candidate 27 gear proof **v2**: five fixed gear units + socket gauge, `proof-gear-v2.gcode.3mf` (24 min, 2.37 g plate / 0.57 g gear). Owner test sheet in its README. v1 superseded (in `v1-superseded/`) |
| [C25-moving-gear/](C25-moving-gear/) | Candidate 25: five sliced plates with moving main gear (legs P4, B/C/D trucks P5). Print from `Boeing747-C25-all-plates.gcode.3mf`. Also: assembly guide, two-pose blend, gate log |
| [stl/](stl/) | The 103 colored meshes in assembled aircraft coordinates (mm). They are not pre-oriented for the bed; use the 3MF to print |
| [data/](data/) | Geometry, joints, plate transforms, slice times and masses, G-code gates, stand estimates and assembly evidence |
| [views/](views/) / [REVIEW.md](REVIEW.md) | Original renders and the multi-model challenge, defence and deliberation decisions |

**Which candidate the scripts build.** `Boeing747/scripts/` now builds candidate 28: the C27 airframe with the airborne, black-tyre gear plate. The C28 steps are in [C28/README.md](C28/README.md#rebuild), and `stage28.py` runs the release check `release28.py`. To rebuild C27 exactly, use the scripts from commit `76707f9`. To rebuild the C21 default kit byte-for-byte, use commit `2bd6acd`, for example `git worktree add <dir> 2bd6acd`. The C21 files in this folder were produced by that commit.

**Requirements.** Run from the repository root on macOS, with Blender 5.2, Bambu Studio (tested with 2.9.1.70) and Python 3 with NumPy, SciPy, Shapely and Matplotlib. Use a fresh output directory, so no previous export is mistaken for a deliverable. Every Blender command below runs a **separate background process** and does not touch an open scene.

```bash
OUT="$(mktemp -d)"
B=/Applications/Blender.app/Contents/MacOS/Blender
S=Boeing747/scripts
"$B" -b --factory-startup --python-exit-code 1 -P "$S/build.py" -- "$OUT"
"$B" -b --factory-startup --python-exit-code 1 -P "$S/assembly.py" -- "$OUT"
python3 "$S/slice.py" "$OUT"
python3 "$S/paths.py" "$OUT"                            # all G-code gates
python3 "$S/paths.py" "$OUT" --suppress-features       # negative control; must report NEGATIVE CONTROL OK
# optional: python3 "$S/paths.py" "$OUT" --float-baseline <candidate 18 output dir>   # its floating wings must fail W1
# optional: python3 "$S/paths.py" "$OUT" --rb-baseline <c20 run 2 output dir>   # session evidence, not shipped: its unflared ribs must fail RB-anchor
"$B" -b "$OUT/Boeing747.blend" --python-exit-code 1 -P "$S/present.py" -- "$OUT"
# optional before/after panel: git show 60974d67:Boeing747/Boeing747.blend > <dir>/c19.blend, then
# "$B" -b <dir>/c19.blend --python-exit-code 1 -P "$S/present.py" -- "$OUT" --before
python3 "$S/figures.py" "$OUT"
```

**Coordinates.** `x` runs aft from the radome, `+y` is starboard and `z = 0` retains the candidate 19 static tyre-plane datum; the gear-down takeoff pose has tilted trucks and wheels at different heights. One unit = 1 mm. The generic 3MF naming and G-code accounting helpers are used directly from `Margaret/scripts/`; the yacht geometry is not imported.
