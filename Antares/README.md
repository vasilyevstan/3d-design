# Antares: 150 mm sedan

This is a personal, non-commercial look-alike of the owner's first car, an early-1990s European executive four-door sedan. Like a game car, it is unbranded: it carries no maker's name, lettering, badge or registration number.
- **Paint:** satin dark green, almost black.
- **Windows:** open, with no glass.
- **Rear:** a boot spoiler.
- **Headlamps:** no headlamp wipers.

The work runs in two phases:
- **Phase A:** the closed exterior, judged on likeness only until the owner says it is 10/10.
- **Phase B:** opening doors, bonnet and boot, printed already assembled on a Bambu Lab P2S with no glue.

## Round 19: rebuilt from scratch

Rounds 1–18 (REVIEW.md, Steps 0–49) built the car from a large script: about 4,700 lines making more than 400 separate objects, tuned against crops of perspective photographs. It became recognisable but never convincing. At the end the owner said it was getting "more skewed and way worse". That model, its print files and its tools are kept at the git tag [`antares-r18-final`](https://github.com/vasilyevstan/3d-design/tree/antares-r18-final/Antares).

Round 19 starts again with the method that made the [747](../Boeing747/) and the A380 accurate. Those aircraft have one skin driven by a numeric station table, read from the manufacturer's orthographic drawings and checked in every view at once. Five review models agreed on the car's version of that ([REVIEW.md](REVIEW.md), Step 50):

1. **Blueprint and station table.**
   - The car is drawn at 150 mm from the factory dimensions, a free period side drawing of this sedan, and the owner's photographs projected through their registered cameras.
   - The drawing has side, top, front and rear views.
   - For each station along the car, the table gives the heights of the sill, belt, shoulder, window line, roof, bonnet and deck, and their half-widths.
2. **One shell.** The body is one continuous, mirrored subdivision surface. The belt, shoulder, roof, sills and arch lines are edge loops in that surface, placed from the table. It is not hundreds of separate pieces.
3. **One loop.** Each iteration runs:
   - automatic checks: symmetry, dimensions, wheel axis and a closed mesh;
   - a fixed whole-car contact sheet: the photo pairs, straight-on views and the owner's viewpoints;
   - one reviewer, who says better or worse.

   A worse iteration is reverted; a better one is published here and reloaded in the owner's Blender.

## Dimensions (target)

| | Model | Reference car |
| --- | ---: | ---: |
| Scale (by length) | 1:31.63 | |
| Length | **150.0 mm** | 4,744 mm |
| Wheelbase | 87.3 mm | 2,761 mm |
| Width (body) | 55.6 mm | 1,760 mm |
| Height | 45.2 mm | 1,429 mm |
| Front / rear track | 46.7 / 46.7 mm | 1,477 / 1,476 mm |

## Files

| File | Use |
| --- | --- |
| `agents/ref/` | `dimensions.json` (factory dimensions at scale), the registered cameras of the owner's photographs (`cameras/`), the feature lines traced on them (`lines/`) and the measured wheel circles. The photographs themselves are not included. |
| `agents/OWNER_REMARKS.md` | Every remark the owner has made, R1–R36, and the trim sheet. |
| `REVIEW.md` | The review log, Steps 0–53. |
| `scripts/` | Round 19: `blueprint.py` (S1 station table and blueprints), `shell.py` (S2 clay shell from the table), `checks.py`, `sheet.py`, `iter.sh`. |
| `Exterior-study.blend` | The current clay model (round 19 S3, best iteration). |
| `views/` | Renders of the earlier rounds, which the REVIEW.md history refers to. Round-19 views go in `views/r19/`. |

## Status

**Round 19, stage S3 (face and tail) is in progress.** One mirrored subdivision shell is built by script from the S1 station table (`agents/ref/stations.json`), with simple block-outs. See REVIEW.md Steps 51 to 53.
