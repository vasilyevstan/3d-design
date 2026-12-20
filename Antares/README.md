# Antares: 150 mm sedan

This is a personal, non-commercial look-alike of the owner's first car, an early-1990s European executive four-door sedan. Like a game car, it is unbranded: it carries no maker's name, lettering, badge or registration number.
- **Paint:** satin dark green, almost black.
- **Windows:** open, with no glass.
- **Rear:** a boot spoiler.
- **Headlamps:** no headlamp wipers.

The work runs in two phases:
- **Phase A:** the closed exterior, judged on likeness only until the owner says it is 10/10.
- **Phase B:** opening doors, bonnet and boot, printed already assembled on a Bambu Lab P2S with no glue.

## Round 20: design first

Rounds 1–18 built the car from a 400-object generator (tag [`antares-r18-final`](https://github.com/vasilyevstan/3d-design/tree/antares-r18-final/Antares)). Round 19 rebuilt it as one subdivision shell fitted to a station table (tag [`antares-r19-final`](https://github.com/vasilyevstan/3d-design/tree/antares-r19-final/Antares)). It became recognisable, about 4/10 in the owner's eye, but its surfaces were lumpy and its parts did not meet. The reason, after a five-model review ([REVIEW.md](REVIEW.md), Step 60): the shape was guessed through Blender builds, never finished on a drawing, and the cage was dragged onto noisy traces with trim stuck on top.

Round 20 separates the two jobs:
1. **Design in 2D (plain Python, no Blender).**
   - About 13 smooth master curves, each typed (crease, shut, step, inset, proud) and sourced.
   - They are drawn over the registered photographs, the factory dimension drawings and points triangulated from several photographs of the same body.
   - Four sheets (body curves, line layout, face, tail) must each pass one number before any 3D starts.
   - The sheets are published as a short design book.
2. **Build in 3D once, from the curves.**
   - One mirrored, regular subdivision cage.
   - Shut lines, strips, lenses and grille pressed into that skin: no Booleans, no decals.
   - Wheels, mirrors, handles and the exhaust as separate keyed parts.
   - A fault seen in 3D is fixed in its sheet.
3. **Loop until the owner says 10/10.**
   - Every cycle must make a change he can see.
   - Each cycle ends with a "still wrong" line: the worst view and the three largest residuals in mm.

## Dimensions (target)

| | Model | Reference car |
| --- | ---: | ---: |
| Scale (by length) | 1:31.63 | |
| Length | **150.0 mm** | 4,744 mm |
| Wheelbase | 87.3 mm | 2,761 mm |
| Width (body) | 55.6 mm | 1,760 mm |
| Height | 45.2 mm | 1,429 mm |
| Front / rear track | 46.7 / 47.4 mm | 1,477 / 1,500 mm |

## Files

| File | Use |
| --- | --- |
| `agents/ref/` | `dimensions.json` (factory dimensions at scale), the registered cameras of the photographs (`cameras/`), the feature lines traced on them (`lines/`), the wheel circles and the protected cues. The photographs and brochure pages themselves are never committed. |
| `agents/OWNER_REMARKS.md` | Every remark the owner has made, R1–R39, and the trim sheet. |
| `REVIEW.md` | The review log, Steps 0–61 onwards. |
| `scripts/refs.py` | Registers the photographs' cameras and triangulates 3D points from several photographs (bundle adjustment); writes `agents/ref/points-solved.json`. |
| `scripts/design.py`, `scripts/design_seed.py` | The round-20 design stage: `seed [--keep design.json]`, `tune <curves> [--group]`, `sheets` (the design book in `views/r20/`, photo overlays outside the repository; exits 1 if a sheet fails; `--no-images` writes nothing), `roster`. |
| `agents/ref/design.json` | The design: 37 typed curves (profiles, band plans, lines drawn on the bands, lamps, grille, plate) with their evidence and rules. |
| `agents/ref/design-roster.json` | The required rows of each sheet, frozen by `design.py roster`; a sheet fails when one is missing or demoted to shown-only. |
| `scripts/body.py` | The round-20 body builder (builds 1–3, none shipped). `fit_cage` fits a regular subdivision cage to the design curves with a bending penalty. `Blender -b --factory-startup -P scripts/body.py -- OUTDIR 4 --bare` gives the fitted bare skin and its rejection test; without `--bare` it runs the full build with checks and renders. |
| `scripts/blueprint.py` | The round-19 station table generator, kept to seed the first round-20 design. |
| `Exterior-study.blend` | Round 19, iteration 37: the comparison and fallback until round 20 ships a body. |
| `views/` | Renders of the earlier rounds, which the REVIEW.md history refers to (`views/r19/`); round 20 goes in `views/r20/`. |

## Status

**Round 20 stopped at the panel's ruled limit: iteration 37 (`Exterior-study.blend`) stays the model, and the next step is the owner's decision.**
- **Design:** round d7 is the current design book. S2 and S4 pass. S1 (tail outline 0.62) and S3 (far headlamp top 1.50, side-photo lamp 0.74) carry their rows from d6.
- **Builds:** three bodies were built from the curves (`scripts/body.py`), and none beat 37 at the face. The last one, a fair fit of the d7 curves, proves the sides and rear quarter smooth with no crossings.
- **Why it stopped:** neither that fit's face and tail nor 37's (which do not meet the new body: steps up to 2.7 mm) gave a shippable car.
- **Proposed next:** build the face and tail as patches bounded by the design curves. The details are in REVIEW.md Step 63.
