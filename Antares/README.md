# Antares: 150 mm print-in-place saloon

A personal, non-commercial look-alike of the owner's first car, an early-1990s European executive four-door saloon. Like a game car, it is unbranded: no maker's name, badges, lettering or registration number, and the plates are blank. It is a likeness built from public photos and a photo of the owner's own car, not a copy of factory drawings. There is no glass; the window openings are open.

The car prints **in one piece, already assembled, on one P2S plate in four colours, with no glue**:
- all four doors open to 34° and carry their black window frames;
- the bonnet opens 53° and the boot 52°;
- the four wheels turn on captive axles.

The paint is a satin green so dark it reads almost black. The trim is black, the brightwork, headlamps and wheels are silver, and the tail lamps carry wine-red tiers above and below a black band. Inside are both rows of seats with head restraints, the door cards, the console and gear lever, the instrument binnacle and the steering wheel. Under the bonnet are the V6 with its heads, cam covers and inlet runners, the radiator, the battery and the air cleaner. The boot has a fluted floor.

![Front three-quarter](views/Front-three-quarter.png)

![Doors, bonnet and boot open](views/Open.png)

More views: [rear three-quarter](views/Rear-three-quarter.png) · [profile](views/Profile.png) · [front](views/Front.png) · [rear](views/Rear.png) · [plan](views/Plan.png) · [engine bay](views/Engine.png) · [cabin](views/Cabin.png)

| File | Use |
| --- | --- |
| `Antares-coupon-P2S.3mf` | Bambu Studio project, **already sliced**: the test coupon. **Print it first.** |
| `Antares-P2S.review.3mf` | Bambu Studio project, already sliced: the whole car on one plate. **Provisional** until the coupon passes (see [Printing](#printing)). |
| `Antares.blend` | Editable assembled model (Blender 5.2, 1 unit = 1 mm, nose towards −X). Each moving part has its own collection and a named pivot. Frame 1 is closed, frame 65 fully open and frame 125 closed again. The `Studio • not for print` collection holds the floor, lights and camera. |
| `views/` | The nine renders above. |
| `stl/` | Every colour body in **assembled position**, all in one coordinate system: `fixed`, `bonnet`, `boot`, the four doors and the four wheels, each split by colour (`--green`, `--black`, `--silver`, `--red`). `stl/coupon/` holds the coupon. Use the 3MF projects rather than placing the STLs by hand: moving one body breaks the mechanism. |
| `data/` | `geometry.json` (bounds, running gaps, pivots, mesh counts), `motion.json` (motion-gate results) and the two `*.slice.json` files (slice evidence: time, filament per slot, support audit, bearing witnesses and unbacked runs). |
| `scripts/` | `build.py` builds the model and exports the STLs. `joints.py` holds the captive hinges and axles, `check_motion.py` is the motion gate and `coupon.py` builds the coupon. `slice.py` slices with the installed Bambu Studio and never sends a job. `inspect_slice.py` and `bore_probe.py` audit the G-code, and `render_views.py` renders the views. |
| `REVIEW.md` | The multi-model challenge-and-defend log (Steps 0–5), with every decision. Step 5 is the likeness rework. |

## Dimensions

| | Model | Reference car |
| --- | ---: | ---: |
| Scale | 1:31.63 | |
| Length | **150.0 mm** | 4,744 mm |
| Width (body) | 55.8 mm | 1,766 mm |
| Width over the mirrors | 62.8 mm | |
| Height | 45.2 mm | 1,429 mm |
| Wheelbase | 87.3 mm | 2,761 mm |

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

At every sampled pose, nothing touches except the hinge stops at full opening. This is sampling, not a continuous proof. Closed, each part sits at least 0.32 mm from its neighbours (0.20 from a landing).

## Printing

- **Printer and settings:** Bambu Lab P2S, 0.4 mm nozzle, Bambu PLA Basic, **Textured PEI plate**. Bambu Studio 02.09.01.70, process `0.12mm High Quality @BBL P2S`, with a prime tower.
- **Support:** for the car, only from the build plate, under the floor and valances, and all of it ends by z 8.2. None is allowed in the shut lines, hinges, cabin or bays. The coupon needs none.
- **AMS:** slot 1 green `#11251C`, 2 black `#171717`, 3 silver `#B9BEC2`, 4 wine red `#7A1F2A`. Load your matching spools; the digital green doesn't match a particular spool.

### 1. Print the coupon first

`Antares-coupon-P2S.3mf`: **1 h 25 min, 12.5 g**, 161 layers, single colour. Use the spool you'll use for the car, and let the plate cool before you remove it.

- **Hinges** (nine samples): **one, two or three raised bars on the fixed grip mean 0.35, 0.40 or 0.50 mm** clearance per side. The front row is a door hinge, the middle row a lid hinge (bonnet and boot) and the back row a wheel. On a wheel sample, snip the thin link at the outboard post before turning it. Hold the marked grip and work the moving part by its paddle or tyre, not the pin. A sample passes if it frees with gentle finger pressure, swings repeatedly without binding, stays captive and doesn't crack or whiten at the stop.
- **Landings** (fourth row): a plate printed 0.24 mm (one bar) and 0.50 mm (three bars) above a fixed landing. The 0.24 plate passes if it peels off by fingernail from its front overhang, sagging no more than 0.15 mm.

If the 0.40 door, lid and wheel samples and the 0.24 landing all pass, print the car. If one fails, don't drill or force it and don't print the car. Change the model instead (`FIT` in `scripts/build.py` for the hinges), then rebuild, re-check and re-slice (see [Rebuilding](#rebuilding)).

### 2. Print the car

`Antares-P2S.review.3mf`: one plate, **1 d 4 h 1 min**, 376 layers of 0.12 mm. It takes **361 g from the spools** (green 104.2, black 112.7, silver 129.9, wine red 14.3), including supports, purge and the prime tower.

The file stays **provisional** until the coupon has passed **and** you've checked its preview.

**Check the preview in Bambu Studio:**
1. Support appears only under the floor and valances, outside the car where you can reach it, ending by z 8.2. There is none in the shut lines, hinges, cabin, bays or the step in the boot lid (the jog).
2. All four wheel print stems are on the first layer.
3. These print as bridges: the roof, the 40 mm spans across the cabin and boot bay at z 28.4, and the boot skin. Each front window-frame header starts as one straight span between its side bars at z 42.8, shown as overhang wall.
4. The bonnet's front lip and the beak between the headlamps print as bridges 0.24 mm above the lamp tops and the nose panel, and their layers stay separate from them.
5. The black rear window-frame headers and the green walls round the boot jog overhang slightly. Both face down and are cosmetic.
6. At the radiator crossmember and the intake plenum, the bonnet's layers stay separate from the landing below.
7. Thin bars (window frames, wipers, grille slats) show as continuous lines.
8. The colours are where you expect them: wine-red tail-lamp tiers above and below a black band, and silver trim, headlamps and wheels.

**Then promote it.** `--approve-exterior` records that you've confirmed every support is reachable from outside the car:

```sh
python3 Antares/scripts/slice.py vehicle --owner-coupon-passed --approve-exterior 2f90e1dfab545cbaa68a38098134f82e13c430532c74dc136a7566b1c9d07143
```

This re-checks the same archive against the STLs and renames it `Antares-P2S.3mf`, with its evidence in `data/Antares-P2S.slice.json`. Any rebuild changes the archive and its SHA-256, so re-slice, check the new preview and use the new SHA that `slice.py` prints.

**After printing:**
1. Let the plate cool fully, then flex it to release the car.
2. Remove the support under the floor and valances from outside, slowly, with tweezers or fine pliers. The slice audit couldn't prove a straight way out for every support line, so take care here.
3. Each wheel has a silver print stem just outboard of it. A small nib joins the stem to the fixed axle head at the wheel's centre; the stem never touches the wheel. Snip it off at the nib, then turn each wheel gently until it runs free.
4. Peel the bonnet open from its front edge and the boot from its rear edge.
5. Work each door open gently to its 34° stop.
6. To close the boot, centre the lid and press the middle of its rear edge. Hinge play may make the lid's jog overlap the deck by up to 0.35 mm about 10° from closed; that is a prediction, not yet seen on a print. If it catches there, ease the lower front edge of the lid's jog with a fine file.

## Rebuilding

From the repository root, with Blender 5.2 and Bambu Studio installed:

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup --python-exit-code 1 -P Antares/scripts/build.py
SAL_STEP=0.1 "$B" -b Antares/Antares.blend --python-exit-code 1 -P Antares/scripts/check_motion.py
"$B" -b Antares/Antares.blend --python-exit-code 1 -P Antares/scripts/render_views.py
"$B" -b --factory-startup --python-exit-code 1 -P Antares/scripts/coupon.py
python3 Antares/scripts/slice.py coupon
python3 Antares/scripts/slice.py vehicle
python3 Antares/scripts/inspect_slice.py vehicle --review
```

- `build.py` writes the model, the STLs and `geometry.json`.
- The motion gate takes about 75 s and writes `motion.json`. `SAL_STEP=1` runs a quicker 1° pass.
- `slice.py vehicle` exits with code 2 while the car is provisional.
- `inspect_slice.py --review` re-audits the saved car 3MF.

Only change `FIT` in `build.py` after a coupon result, and rerun everything after any change.

## Status

**Digital only; not printed yet.**
- The model is built entirely by scripts in Blender. Every exported body is a closed mesh, and each moving part is one connected piece.
- The motion gate passes at every sampled pose (see [Moving parts](#moving-parts)).
- The car was sliced in Bambu Studio and audited from the G-code:
  - there is no support in any protected region;
  - at 1,056 points across 12 bearings, the running gap is empty, with material on both sides;
  - the long unbacked runs are on designed bridges, bearing roofs and the bed.
- Every step was challenged by three models (GPT-6.2 Sol, Grok 4.7 and Claude Opus 5.5) and either defended or changed; see `REVIEW.md`. In the last likeness round they scored the front 6–8, the side 6–8 and the rear 6–7 out of 10, and all three gave a GO after the fixes.

Known likeness gaps (next iteration):
- the side glass is upright and the window band is about 1.7 mm too shallow;
- the window corners are square;
- the lid's jog leaves a Z-shaped shut line above the corner lamps;
- there are about 2.1 mm of green under the tail lamps, against about 1.0 on the owner's car;
- the bonnet front sits about 1 mm high.

Still to prove on the printer:
- the coupon's clearances and landing peel;
- support removal under the floor;
- sag on the long bridges;
- whether the boot lid catches at its jog.
