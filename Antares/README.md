# Antares: 150 mm print-in-place sedan

A personal, non-commercial look-alike of the owner's first car, an early-1990s European executive four-door sedan. Like a game car, it is unbranded: no maker's name, lettering or registration number, there is no badge at the front (the rear badge shape is a plain blank oval until the round-18 rear candidate, c6), and the plates are blank. It is a likeness built from public photos and a photo of the owner's own car, not a copy of factory drawings, and it has been refined over fourteen rounds of photo comparison with review models ([REVIEW.md](REVIEW.md), Steps 8 and 9). The target has no glass, with open window openings; the current study still has dark panes, which go in round 18, candidate c7.

**Current design target:** open [`Exterior-study.blend`](Exterior-study.blend) to review the closed body. Behind the front indicators, [three more specks are gone](views/Closed-wing-stub.png) at the 1 mm near clip. Two dots remain on the right, along with separate upper speckles, the tip crease and the short square corner. At a 0.01 mm clip, some speckling worsens. The outside paint and bonnet did not move. The [painted tabs above the indicators](views/Closed-front-corner.png) remain removed. At the rear, the shorter [tail-lamp ends](views/Closed-rear-lamps.png) and raised [corner trim](views/Closed-rear-trim.png) are retained; the inner left trim spacing remains open. The whole exterior is not signed off. `Antares.blend` remains the separate opening mechanical baseline.

The front indicators are still smooth. In a [rejected surface trial](views/Closed-indicator-trial.png), three shallow bands were too faint in the near-quarter view and changed the far lens outline. The trial is not in the Blender file.

The mechanical baseline is designed to print **already assembled, on one P2S plate in four colours, with no glue**. It has not been physically printed:
- all four doors open to 34° and carry their black window frames;
- the bonnet opens 53° and the boot 52°;
- the four wheels turn on captive axles.

The paint is a satin green so dark it reads almost black. The trim is black, the brightwork, headlamps and wheels are silver, and the tail lamps carry wine-red tiers above and below a black band. Inside are both rows of seats with head restraints, the door cards, the console and gear lever, the instrument binnacle and the steering wheel. Under the bonnet are the V6 with its heads, cam covers and inlet runners, the radiator, the battery and the air cleaner. The boot has a fluted floor.

![Earlier and revised rear window and body, from the same camera](views/Surface-comparison.jpg)

The [photo-angle render](views/Photo-angle.png) uses a camera fitted to the wheel hubs and plate corners, not the rear window. The [straight rear view](views/Rear.png) shows the symmetric opening without the perspective skew. The curved gasket is a single ring. The rear quarters roll from the belt into the deck above the lamps, and the bumper ends follow the wheel arches. The earlier [deck-length comparison](views/Rear-comparison.jpg) is retained for Step 6.

![Selected front-right view, with clean headlamps](views/Selected-front.png)

The Blender file opens at this front-right angle, fitted to the owner's selected photograph. The two headlamps and their indicator returns have **no wiper arms or mounting feet**. The two windscreen wipers remain. The bonnet has a pair of shallow pressed lines leading from the scuttle towards the lamps.

The [right-side view](views/Side-right.png) and [front-left side view](views/Side-front-left.png) match the two designated side references. Use the first to compare wheel spacing, doors, quarterlight and filler flap, and the second for the bonnet and indicator return. The photographs themselves are not included.

![Doors, bonnet and boot open](views/Open.png)

More views: [rear three-quarter](views/Rear-three-quarter.png) · [profile](views/Profile.png) · [front](views/Front.png) · [rear](views/Rear.png) · [plan](views/Plan.png) · [engine bay](views/Engine.png) · [cabin](views/Cabin.png)

| File | Use |
| --- | --- |
| `Exterior-study.blend` | Static, 150 mm closed-body likeness study. Visible panel seams, one frame, no opening animation. Not a print file. |
| `Antares-coupon-P2S.3mf` | Bambu Studio project, **already sliced**: the test coupon. **Print it first.** |
| `Antares-P2S.review.3mf` | Bambu Studio project, already sliced: the whole car on one plate. **Provisional** until the coupon passes (see [Printing](#printing)). |
| `Antares.blend` | Editable assembled model (Blender 5.2, 1 unit = 1 mm, nose towards −X). Each moving part has its own collection and a named pivot. Frame 1 is closed, frame 65 fully open and frame 125 closed again. The `Studio • not for print` collection holds the floor, lights and camera. |
| `views/` | Current closed and open views, the photo-angle render and before/after comparisons. No source photographs are included. |
| `stl/` | Every colour body in **assembled position**, all in one coordinate system: `fixed`, `bonnet`, `boot`, the four doors and the four wheels, each split by colour (`--green`, `--black`, `--silver`, `--red`). `stl/coupon/` holds the coupon. Use the 3MF projects rather than placing the STLs by hand: moving one body breaks the mechanism. |
| `data/` | `geometry.json` (bounds, running gaps, pivots, mesh counts), `motion.json` (motion-gate results) and the two `*.slice.json` files (slice evidence: time, filament per slot, support audit, bearing witnesses and unbacked runs). |
| `scripts/` | `build.py` builds the model and exports the STLs. `joints.py` holds the captive hinges and axles, `check_motion.py` is the motion gate, `check_mesh.py` checks the STLs for holes and degenerate triangles, and `coupon.py` builds the coupon. `slice.py` slices with the installed Bambu Studio and never sends a job. `inspect_slice.py` and `bore_probe.py` audit the G-code, and `render_views.py` renders the views. |
| `REVIEW.md` | Multi-model review log. Step 7 records the first direct photo comparisons. Step 8 records the ten-round likeness loop: its scores, final gates and remaining differences. Step 9 records the stricter loop from round 11, where every reviewer must score the car 10/10. |

## Dimensions

| | Model | Reference car |
| --- | ---: | ---: |
| Scale (by length) | 1:31.63 | |
| Length | **150.0 mm** | 4,744 mm |
| Width (body) | 57.3 mm | 1,766 mm |
| Width over the mirrors | 64.1 mm | |
| Height | 45.0 mm | 1,429 mm |
| Wheelbase | 89.0 mm | 2,761 mm |

Against a strict 1:31.63 scale the body is 2.6 % wider, the wheelbase 2.0 % longer and the roof 0.4 % lower: the proportions were fitted to the owner's photographs, not to the factory dimensions.

## Moving parts

| Part | Hinge | Opens | Running gap |
| --- | --- | ---: | ---: |
| Front doors | Vertical pin at the A-post | 34° | 0.40 mm per side |
| Rear doors | Vertical pin at the B-post | 34° | 0.40 mm |
| Bonnet | Two shafts at the cowl | 53° | 0.40 mm |
| Boot lid | Two shafts below the rear screen | 52° | 0.40 mm |
| Wheels | Captive axles | free | 0.40 mm |

The bonnet and boot rest on **landings** 0.24 mm below them, so their skins print as bridges; you peel them free after printing. The bonnet's front lip and the beak between the headlamps print the same way, over the lamp tops and the nose panel.

A motion gate in Blender samples every moving part through its travel:
- each door and lid on its own in 0.1° steps, and each wheel through a full turn in 1° steps;
- all the parts together at 100 poses;
- each neighbouring pair (the bonnet with a front door, a front door with its rear door) on a 1° grid of independent angles, re-sampled at 0.1° wherever the two could come close.

At every sampled pose, nothing touches except the hinge stops at full opening. This is sampling, not a continuous proof. Closed, each part sits at least 0.32 mm from its neighbours (0.20 from a landing). Measured separately on the STLs, the bonnet lip clears each silver headlamp lens by at least 0.43 mm and sits 0.24–0.25 mm above its landings; where the bonnet nose crosses a lamp-surround corner the nearest distance is 0.31 mm (a 0.24 mm landing seen diagonally). The coupon tests landings, not the lens reveal.

## Printing

- **Printer and settings:** Bambu Lab P2S, 0.4 mm nozzle, Bambu PLA Basic, **Textured PEI plate**. Bambu Studio 02.09.01.70, process `0.12mm High Quality @BBL P2S`, with a prime tower.
- **Support:** for the car, only from the build plate: under the floor, sills and valances (up to z 10.8 under the rear cover) and under the tip of each door mirror (up to z 29.5), all outside the car where you can reach it. None is allowed in the shut lines, hinges, cabin or bays. The coupon needs none.
- **AMS:** slot 1 green `#11251C`, 2 black `#171717`, 3 silver `#B9BEC2`, 4 dark wine red `#561721`. Load matching spools; a preview colour does not change the filament.

### 1. Print the coupon first

`Antares-coupon-P2S.3mf`: **1 h 25 min, 12.5 g**, 161 layers, single colour. Use the spool you'll use for the car, and let the plate cool before you remove it.

- **Hinges** (nine samples): **one, two or three raised bars on the fixed grip mean 0.35, 0.40 or 0.50 mm** clearance per side. The front row is a door hinge, the middle row a lid hinge (bonnet and boot) and the back row a wheel. On a wheel sample, snip the thin link at the outboard post before turning it. Hold the marked grip and work the moving part by its paddle or tyre, not the pin. A sample passes if it frees with gentle finger pressure, swings repeatedly without binding, stays captive and doesn't crack or whiten at the stop.
- **Landings** (fourth row): a plate printed 0.24 mm (one bar) and 0.50 mm (three bars) above a fixed landing. The 0.24 plate passes if it peels off by fingernail from its front overhang, sagging no more than 0.15 mm.

If the 0.40 door, lid and wheel samples and the 0.24 landing all pass, print the car. If one fails, don't drill or force it and don't print the car. Change the model instead (`FIT` in `scripts/build.py` for the hinges), then rebuild, re-check and re-slice (see [Rebuilding](#rebuilding)).

### 2. Print the car

`Antares-P2S.review.3mf`: one plate, **28 h 40 min 30 s**, 387 layers. It takes **359.61 g from the spools** (green 106.86, black 108.78, silver 135.91, wine red 8.06), including supports, purge and the prime tower. These figures apply to the mechanical baseline only.

The car prints at 0.12 mm layers, except for one 0.08 mm band over z 13.50–16.50 mm. That band is where the upper wheel-window ceilings are, and at 0.12 mm a short strand there prints over open air. `slice.py` sets the band once (`LAYER_BANDS`), so the coupon and the car share it. It adds 1 h 13 min 32 s (+4.46 %) and 10.41 g against 0.12 mm everywhere (REVIEW.md, Step 24).

The file stays **provisional** until the coupon has passed **and** you've checked its preview.

**Check the preview in Bambu Studio:**
1. Support appears only under the floor, sills and valances (up to z 10.8 under the rear cover) and under the tip of each door mirror (up to z 29.5), outside the car where you can reach it. There is none in the shut lines, hinges, cabin, bays or along the tapered boot edges.
2. All four wheel print stems are on the first layer.
3. Check the first strands of the roof, window headers and screen seals, the spans across the cabin and boot bay, and the front edge of the boot skin over the hinge. There are no opaque panels behind the window frames to support them.
4. The bonnet's front lip and the beak between the headlamps print as bridges 0.24 mm above the lamp tops and the nose panel, and their layers stay separate from them.
5. Inspect the underside of both black rear window-frame headers and the tapered green boot edges for sag that could impede opening.
6. At the radiator crossmember and the intake plenum, the bonnet's layers stay separate from the landing below.
7. Thin bars (window frames, wipers, grille slats) show as continuous lines.
8. The colours are where you expect them: wine-red tail-lamp tiers above and below a black band, and silver trim, headlamps and wheels.

**Then promote it.** `--approve-exterior` records that you've confirmed every support is reachable from outside the car:

```sh
python3 Antares/scripts/slice.py vehicle --owner-coupon-passed --approve-exterior d5d52552aa33b467a1beb36fa67f7b3d0f38463ed45629ae9286a53ce4720e91
```

This re-checks the same archive against the STLs and renames it `Antares-P2S.3mf`, with its evidence in `data/Antares-P2S.slice.json`. Any rebuild changes the archive and its SHA-256, so re-slice, check the new preview and use the new SHA that `slice.py` prints.

**After printing:**
1. Let the plate cool fully, then flex it to release the car.
2. Remove the support under the floor, sills and valances from outside, slowly, with tweezers or fine pliers. The slice audit couldn't prove a straight way out for every support line, so take care here. Take the supports under the mirror tips off first and the one around the tailpipe last: the pipe (0.66 mm wall) is fixed only by its top edge, buried up to 1.2 mm in the rear cover along about 2.8 mm of its length, and its last 1.5 mm is free, so ease the support away from it rather than pulling on the pipe.
3. Each wheel has a silver print stem just outboard of it. A small nib joins the stem to the fixed axle head at the wheel's centre; the stem never touches the wheel. Snip it off at the nib, then turn each wheel gently until it runs free.
4. Peel the bonnet open from its front edge and the boot from its rear edge.
5. Work each door open gently to its 34° stop.
6. To close the boot, centre the lid and press the middle of its rear edge. Do not force it if a side catches: hinge play and bridge sag have not been tested on a printed lid.

## Rebuilding

For the closed exterior only, run `blender -b --factory-startup --python-exit-code 1 -P Antares/scripts/build.py -- --shell-only` from the repository root. This writes `Antares/Exterior-study.blend` without rebuilding the opening model or its STLs. To keep the saved study untouched, set `ANTARES_OUT` to a separate output directory.

From the repository root, with Blender 5.2 and Bambu Studio installed:

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup --python-exit-code 1 -P Antares/scripts/build.py
python3 Antares/scripts/check_mesh.py
SAL_STEP=0.1 "$B" -b Antares/Antares.blend --python-exit-code 1 -P Antares/scripts/check_motion.py
"$B" -b Antares/Antares.blend --python-exit-code 1 -P Antares/scripts/render_views.py
"$B" -b --factory-startup --python-exit-code 1 -P Antares/scripts/coupon.py
python3 Antares/scripts/slice.py coupon
python3 Antares/scripts/slice.py vehicle
python3 Antares/scripts/inspect_slice.py vehicle --review
```

- `build.py` writes the model, the STLs and `geometry.json`.
- `check_mesh.py` reads every STL and exits 1 if it finds a hole, an edge shared by more than two triangles, a flipped triangle or a zero-area triangle. It runs in about a second.
- The motion gate takes about 75 s and writes `motion.json`. `SAL_STEP=1` runs a quicker 1° pass.
- `slice.py vehicle` exits with code 2 while the car is provisional.
- `inspect_slice.py --review` re-audits the saved car 3MF.
- The model is in millimetres, so the saved file carries a 0.5 mm near clip (far 2000) in every 3D view and in the camera. Blender's stock 0.01 near clip makes thin trim, flaps and lamp shells crackle in the viewport (depth-buffer z-fighting; the surfaces are clean). If you zoom far out and still see speckle on the silver edges, raise **Clip Start** in the View tab of the sidebar (N), and lower it again before going close.

Only change `FIT` in `build.py` after a coupon result, and rerun everything after any change.

## Status

**Digital only; not printed yet.**
- The model is built entirely by scripts in Blender. `check_mesh.py` finds no open edges, no edges shared by more than two triangles, no flipped triangles and no zero-area triangles in any of the 30 STLs (corners within 0.0001 mm welded). Each moving part is one connected piece.
- The motion gate passes at every sampled pose (see [Moving parts](#moving-parts)).
- The car was sliced in Bambu Studio and audited from the G-code:
  - zero support moves hit the 15 protected regions;
  - at 1,056 points across 12 bearings, the running gap is empty, with material on both sides;
  - there are zero geometry release blockers, but exterior support-removal review is still required; the audit does not prove that every support can be extracted;
  - the long unbacked runs are on designed bridges, bearing roofs and the bed.
- Thirteen rounds of likeness work followed the owner's photographs (`REVIEW.md`, Steps 8 and 9). Round 10 passed the original bar (Grok, Sol and Opus each at 8/10), but the owner rejected it, so the bar is now that every reviewer scores similarity, quality and ease of build 10/10 against the real photographs and live-viewport captures. The panels of six scored similarity 7–8, quality 7–10 and ease of build 7–8 in round 11, similarity 7–8, quality 7–10 and ease of build 7–9 in round 12, and similarity 7–9, quality 7–10 and ease of build 8–10 in round 13, so none was ever a 10. Round 14 (a crisper rear shoulder corner, hidden undertray and floor-pan edges faired up to the sill line, an indicator lens that tapers into the wing, deeper headlamp dishes, a framed lens for each fog lamp instead of slits, and a tailpipe raised 0.25 mm with a 0.66 mm wall) is built and passes every gate; the panel has not scored it yet. The owner's judgment and a printed car are both still outstanding; the scores are not a substitute for either. Round 16 (REVIEW.md, Step 19) rebuilt the closed exterior's greenhouse, rear, front and wheels from the owner's sample photographs. Six judges scored it likeness 6–7 and quality 5–7, and the loop continues with the wheels, lamp optics and rear-quarter shoulder. Round 17 rebuilt the exterior from scratch; the owner rejected it, so round 18 (REVIEW.md, Step 20) restored the round-16 study exactly as candidate c1 and now improves it region by region with the four-reviewer panel and binding rulings in [`../car-experts/`](../car-experts/): front face (c2), then, as re-ruled at the c2 validation, front finish (c3: the lamp reflectors and the lamp corners), then, as re-ruled at the c3 validation, the lamp stack (c4), wheels and arches (c5), rear (c6), side and windows (c7), details (c8). Candidate c2 (REVIEW.md, Step 21) makes the bonnet front edge one straight, level line from lamp to lamp, takes the forward lean out of the nose, lowers and smooths the bonnet crown, gives the lamps smooth silver covers with a round inner end, and builds the grille from two printable bars; all four reviewers accepted it with fixes, and the lamps still read as flat grey slabs, which is c3. Candidate c3 (REVIEW.md, Step 22) reads the lamp reflector arc from the front photograph, adds the black headlamp wipers, and removes the notch at each lamp's outer corner; the brow there still reads as a soft rolled flap, and the reflector relief could not be built because there is too little room behind the lens, so the flat lamps go to the lamp stack, c4. All four reviewers accepted c3 with fixes. Candidate c4 (REVIEW.md, Step 23) hardens the review packet and re-reads the left lamp's registration in the front photograph, with no shape change; the room behind the lens could not be built cleanly (the sixth development build passed the stock and topology checks but left print-layer slivers), so it was stopped in development, the flat lamps stay open, and the next candidate is the wheels and arches (c5). Candidate c5 (REVIEW.md, Step 24) gives the study open five-window alloys at the photographed size (rim lip 14.2 mm, tyre 19.3 mm, five studs on a flat cap) and rolls the front arch lip round the wheel. It removes the arch stub and the floating sliver. All four reviewers accepted it, and the owner's "tiny black wheels" and "flat grey discs" remarks read as answered; the wheel face's grey tone is a palette question. Candidate c6 (REVIEW.md, Step 25) works on the tail and rear; its first commit removes the headlamp wipers c3 had added, because the owner excludes them, and the oval badge on the tail panel. Its second commit gives the rear quarter a clean shoulder and the boot lid a crisp deck-to-tail crease (a 0.69 mm roll instead of 2.2). The lumpy pale blotch on the left rear quarter beside the tail lamp is gone, which shows at whole-car distance, and the smaller dent beside the right lamp is smoothed; the other changes are smaller than one camera residual. The outboard tail-lamp edge goes to c8, and the pipe and flap details wait for print admission. Candidate c7 (REVIEW.md, Step 26) first audits the camera registration against independent witnesses, then moves the rear axle 1.75 mm forward (wheelbase 87.30), so the rear wheel sits centred in its arch as in the side photograph, and curves the rear door's lower back corner into the arch instead of stepping; a faint light wedge under that corner in raking light stays open. The owner then reminded us of the agreed order: likeness first, then the openings and the printing. Until he says the likeness is 10/10, the closed study is judged on likeness only, and every candidate must make a change he can see; print, clearance and opening checks start in Phase B. Candidate c8 (REVIEW.md, Step 27) removes the hook in the bright window trim at the foot of the windscreen pillar: the trim now runs down the pillar and into the waist trim in one line, about 9 mm further forward, and the sill line is 1.1 mm higher, as photographed; the windows are built open. Candidate c9 (Step 28) moves the rear door's window divider about 4.4 mm forward to the photographed line, so the rear quarter window is longer; c10 (Step 29) clears the dark block that this left in the rear quarter window opening; c12 (Step 30) brings the tail forward as photographed: rear bumper ends, lower corner and tailpipe 1.5-3 mm forward, one smooth sweep of the chrome strip round the corner; c13 (Step 31) gives the nose its bumper bar, recessed black air dam with the fog lamps, and separate lip; c14 (Step 32) softens the bumper's underside into a roll and ends the dam square at the arch; c15 (Step 33) removes the dark tabs below the sill line; c16 (Step 34) lowers the bright A-pillar trim onto the photographed line with the pillar skin following it; c18 (Step 36) wraps the front indicator round the corner into the wing; c20 (Step 38) puts the rear wheel arch's front edge on the photographed circle; c21 (Step 39) makes the silver parts light satin instead of a dark mirror and moves the rear bumper's lower edge back; c22 (Step 40) gives the headlamps clear lenses. c23 (Step 41) shows the seats and dashboard through the open windows. c27 (Step 42) smooths the cowl between the bonnet and the windscreen; c24 to c26 shipped nothing. From c28 (Step 43) each candidate rebuilds a whole region: c28 rebuilds the face (lamps with reflector bowls and indicator bands, a level lip, a black slatted grille, the strip) and the wheels. c29 (Step 44) rebuilds the glasshouse and flank: the rear door window divider leans as photographed, the window openings are taller, the mirror is full size, and the side strip has its double bright line. c30 (Step 45) rebuilds the tail: framed tail lamps with a smoked middle tier, a crisper boot lid, and the rear bumper's rising underside with the exhaust showing. c31 (Step 46) rebuilds the nose, screen header and A-section: a straight A-pillar trim moved inboard, smooth bonnet corners at the lamps, clear indicator and headlamp lenses, a straight front strip, and the rear underside restored. c32 (Step 47) finishes the flank and tail: a single bright rubbing strip on a body-colour moulding, a sill line, a narrower B-post, a smoked middle tier in the tail lamps, and the plate in its recess. c33 (Step 48) rebuilds the face again (a level bonnet lip, clear lenses, a framed grille, a smooth lower bumper) and makes the body green darker. c34 (Step 49) releases the A-pillar foot so its trim runs straight onto the mirror, paints the roof front green, and gives the rear bumper a clean lower edge. The review packet is `agents/tools/review.sh`; scores are no longer used, and only the owner closes a remark.

Visible compromises include the open windows and silver rather than amber front indicators and wing repeaters in the four-colour print. Known differences from the photographs, which the round 14 panel has not rated yet: the headlamp lens top is flatter than the real arch, and each headlamp is one smooth silver cover (round 18, c2) where the real lamp shows a round reflector behind a clear cover (c3 read the reflector arc but had no room to build the relief, and c4's room behind the lens was stopped in development; still open); the indicator lens top steps down about 0.7 mm under the headlamp brow before its rounded end; a dark undertray shelf shows below the front valance and the bumper top is flat where the real one slopes; a black scuttle band about 4.75 mm wide against about 2.5 mm, and a front-wing moulding cap about 3.2 mm against about 6 mm (both at model scale); tail lamps built as stacked bars, with a black middle band where the real one is ribbed grey; a bare sill; and a small pocket behind the rear-quarter moulding, which is the 0.4 mm print clearance. The rear lamp tiers are solid filament, not translucent lenses. Their visible faces are seated to the measured body surface with a deliberate 0.08 mm stand-off; sampled surface error is 0.10–0.12 mm against a 0.20 mm build threshold. The boot shut remains a visible seam.

Still to prove on the printer:
- the coupon's clearances and landing peel;
- whether the thin bonnet-lip reveals over the headlamp lenses (0.43 mm and up; 0.31 mm at the lamp-surround corners) stay open;
- support removal under the floor;
- sag on the long bridges;
- whether the boot lid catches at its jog.
