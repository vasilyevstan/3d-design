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
| `agents/ref/design.json` | The design: 55 typed curves (profiles, band plans, lines drawn on the bands, lamps, fog lens and recess, grille, plate, front bumper seam, glasshouse headers, C-pillar edge, divider) with their evidence and rules. |
| `agents/ref/design-roster.json` | The required rows of each sheet, frozen by `design.py roster`; a sheet fails when one is missing or demoted to shown-only. |
| `scripts/body.py` | The round-20 body builder (builds 1–3, none shipped). `fit_cage` fits a regular subdivision cage to the design curves with a bending penalty. `Blender -b --factory-startup -P scripts/body.py -- OUTDIR 4 --bare` gives the fitted bare skin and its rejection test; without `--bare` it runs the full build with checks and renders. |
| `scripts/blueprint.py` | The round-19 station table generator, kept to seed the first round-20 design. |
| `scripts/details_p1.py` | P-1: moves exact lamp, plate and panel outlines from the design onto iteration 37's own surface and builds them with gates. `python3 details_p1.py export OUT`, then `Blender -b COPY.blend -P details_p1.py -- build OUT ITEMS --save X.blend`, then `python3 details_p1.py g2 OUT` for the photo rows. |
| `scripts/ca_gates.py` | C-A gates on rendered ray maps: lamp-cell colour (GC1), no bar (GC2), cell visibility (GC3), other objects unchanged (GC6), the band-to-pocket gap and the tail-panel brightness (G8). |
| `scripts/rear_spans.py`, `scripts/rear_metrics.py`, `scripts/landmarks.py` | Rear-view measurements on ray maps: frozen homologous rear spans (lamp, plate, chrome), the per-view photo-match metrics (`rear_metrics.py` loads the legacy `m2views.py` from `$ANTARES_TOOLS`, outside the repository) and photo/render landmark crops. |
| `scripts/details_cb.py` | C-B, the glasshouse on the C-A model: window chrome loop (b1), black B-pillar (b2), divider (b3), C-pillar band and local re-fair (cage). `python3 details_cb.py curves OUT.json` evaluates the design curves for Blender; `Blender -b C-A.blend -P details_cb.py -- build side,b1,b2,b3 OUT.blend` builds (settings via `CB_*` environment variables, the shipped set in REVIEW.md Step 67); `probe`, `hash` and `raymap` produce the gate inputs. |
| `scripts/details_cc.py` | C-C, the tail corner on the C-B model: spoiler lip (cc2), boot-lid corner shut line (cc3), rear chrome strip as one seated sweep (cc4) and plate pocket with its rim (cc5); cc1, the lid-corner roll, is kept but not shipped. `Blender -b C-B.blend -P details_cc.py -- build cc2,cc3,cc4,cc5 OUT.blend` (settings via `CC_*` environment variables, the shipped set in REVIEW.md Step 68); `probe`, `hash` and `raymap` produce the gate inputs. |
| `scripts/details_cd.py` | C-D, the nose on the C-C model: bumper lip and seam (`d2l`, `d2s`); the spoiler ends sunk into the skin (`d2s` with `CD_D2_SINK`) and the lamp-top fit (`d1`) are kept but not shipped; the fog lamps are moved by `details_p1.py` with `P1_FOG_D4=1`. `python3 details_cd.py curves OUT.json` evaluates the design curves; `Blender -b IN.blend -P details_cd.py -- build ITEMS OUT.blend` builds (settings via `CD_*` environment variables, the shipped chain in REVIEW.md Step 69); `probe` and `raymap` produce the gate inputs. |
| `Exterior-study.blend` | Round 20 C-D: iteration 37 (commit e8aba70) with the owner's tail lamps, tail panel and front plate (C-A), the reworked glasshouse (C-B), the tail-corner trim (C-C) and the nose's fog lamps and bumper seam (C-D). |
| `views/` | Renders of the earlier rounds, which the REVIEW.md history refers to (`views/r19/`); round 20 goes in `views/r20/`. |

## Status

**Round 20, C-D shipped: `Exterior-study.blend` is iteration 37 with the owner's own tail (C-A), a reworked glasshouse (C-B), the tail-corner trim (C-C) and the first nose cycle (C-D)** (REVIEW.md Steps 65–69).
- **Nose:** the fog lamps sit on the traced outline, set into a shallow recess in the bumper (0.11 mm from the owner's front photograph, was 1.73); the seam under the bumper follows the lip. Open: the spoiler ends stop short of the wheel arch (a sunk end was tried and reverted), a bulb over each headlamp corner, the headlamps themselves, a lumpy bonnet where the photographs show one smooth panel with two faint swage lines, the fog lens's curled inner end in the silver car's view and a pale flap at the bumper's outer corner (Step 69).
- **Tail corner:** the spoiler is a 0.9 mm lip that fades into the deck; a dark boot-lid shut line runs down the corner to the lamp; the rear chrome strip is one seated sweep with dark edges, as in the photographs; the plate pocket is narrower, with a black gap beside the plate. Open: the lid corner is still square where the photographs show a rolled corner (the rebuilt roll left a visible ripple), the plate surround reads grey against the photographs' black tail panel, and a tiny mark at the strip's centre seam (Step 68).
- **Glasshouse:** one continuous window-chrome loop with the lower rail along the belt, a flush black B-pillar, a thin quarter-light divider and a body-colour C-pillar band on the owner's car. Open: the C-pillar band top, the rear-screen header, the eave and rear-screen rim kinks, a lip at the A-pillar top and the chrome turn at the C-pillar foot (Step 67).
- **Tail lamps:** red / smoked / red by tier, as on the owner's black car, with red bands inboard on the boot lid. Open: the lamp's inner edge and grazing-angle lens sheen (Step 66).
- **Cameras:** the owner's rear three-quarter and front photographs fit well only on their near halves, so their far halves are shown, not judged (Steps 68–69).
- **Design:** round d8Z is the current design (55 curves). C-C is at commit 9d3c8e9, C-B at 1a1438e, C-A at ed0c724, iteration 37 alone at e8aba70.
- **Next:** C-E: the lamp tops and headlamps with the inner shell's smoothing switched off over the nose, the bonnet with its two swage lines, the headlamp glass and the fog-lamp shape. Then the small parts, the glasshouse leftovers and the lid-corner roll.
