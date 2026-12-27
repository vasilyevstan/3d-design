# 3d-design

3D-printable designs modelled in Blender (built by Python scripts, driven through the Blender MCP) and sliced for a Bambu Lab P2S.

| Project | What it is |
| --- | --- |
| [Margaret](Margaret/) | A 200 mm free-sailing model yacht in the style of a Jeanneau Sun Odyssey 43. It prints in four colours (white, blue, black, teak) on five plates in one Bambu project, has a detachable lead-ballast bulb and paper sails, and comes with a minimalist table stand. |
| [Boeing 747](Boeing747/) | Unbranded 1:160 classic 747-121(A/SF), 441.6 mm. Two fuselage sections with integrated cabin and door windows, four colours and detailed gravity-set main trucks. Table or 15° stand; proof prints pending. |
| [Airbus A380 — MERIDIAN 380](AirbusA380/) | A 1:200 (363.7 mm), four-colour A380-861 in an original livery. One model, two displays with nothing to swap: on a white swan-neck stand at the 10° take-off rotation (tail clear of the runway line) its four main bogies hang free on gravity pivots, the wing bogies front wheels low and the body bogies nearly level, as in take-off photographs of the real aircraft; lifted onto a table they swing flat and all 22 tyres touch. Two-part fuselage with a one-way keyed joint, one glued gear set with dished wheels and brake discs, a detailed tail with rudder and elevator hinge lines, a metal APU nozzle and intake. One sliced P2S print file of nine plates, 54 h and 685 g. Digitally validated; not physically printed. N13 (extended take-off oleos) was built and measured but not shipped (wing-bogie attitude margin); the blend now opens without viewport streaks. N14 (all three legs extended to the photographed lift-off length) was built and measured but not shipped (one hidden 0.342 mm wall layer); it is staged for the owner's choice. |
| [Aircraft experts](aircraft-experts/) | Reusable multi-model agents (lead, challenger, defender, shape critic, builder) and an `aircraft-model` skill for designing printable aircraft that look real, learned from the 747. |
| [Car experts](car-experts/) | Reusable four-reviewer panel (lead, challenger, defender, shape critic) and the binding process for printable car models, learned from the 747 and the first car. |
| [Antares](Antares/) | A 150 mm unbranded look-alike of the owner's first car, an early-1990s executive four-door sedan, in near-black green. Round 19 rebuilds the body from scratch as one shell over an orthographic blueprint. The opening, print-in-place version (doors, bonnet and boot, no glue) comes after the likeness is signed off. |

![Margaret design views](Margaret/Margaret-views.png)

Each project folder has its own README covering printing, assembly and how to rebuild it from the scripts. Its `REVIEW.md` holds the multi-model design review log.

`tools/show-blend.sh FILE.blend` shows a model in the owner's single Blender window. It closes the open Blender GUI window and opens one with the file; it never starts a second Blender app.
