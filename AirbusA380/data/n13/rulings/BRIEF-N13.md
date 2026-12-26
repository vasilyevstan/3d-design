# N13 brief: make the take-off configuration visible

S13 = /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/N13
R13 = /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13 (fresh run root; read N12 inputs from .../n12)
Baseline: published N12, repo commit f0f3782. Kit e62fb58e…, blend cee0dadf….

## Owner's message (25 Dec, 23:35)
"I do not see any changes in the new model." Screenshot: `S13/owner-N13.png`, the owner's viewport of the N12 blend: a low port-side view of the wing, main gear, aft body and tail on the stand.

Earlier owner statements still in force:
- "plane on the stand, takeoff position, rear gear is flex and moving. also I should be able to put the model off the stand on a table"
- "your first attempt was correct with a longer stand and rear gear lowered down"
- "it does not seem that proportions are correct: at landing and takeoff the plane will hit the ground with the tail"
- "the gear also needs detail"; "the tail of a plane requires additional detail"

## Conductor's diagnosis (to be confirmed or refuted by measurement)
The screenshot is N12: the near wing bogie is front-low. Between N11 and N12, the owner's camera shows only:
- a 5° pitch change (15° to 10°);
- a 13–19° change in bogie tilt;
- a charcoal starter colour.

The gear still sits tucked against the belly because the legs are at static (loaded) length.

Board `n12/publish/gear/views/n12/R2.6-1-photo-pairs.png` shows the real bogies at take-off (D-AIMA, A6-EOC) hanging tens of pixels lower than the model's at matched cameras. That is roughly 2–4.5 mm at model scale; the photos show long extended legs with exposed chrome. N12 compared only angles ("compare the angles, not the positions") and disclosed static legs as the largest remaining difference.

## N13 objective
Make the **stand** display read as a real A380 just after lift-off from the owner's own camera:
- main gear visibly **extended**: leg length, exposed piston and bogie drop below the belly and wing, matched to the take-off photographs in millimetres;
- bogie tilt as photographed;
- tail clear of the runway plane.

The **same model** taken off the stand onto a **table** must sit normally: legs at static length, bogies flat, all 22 tyres down. No swapping, no loose parts.

Simple mechanism (owner: "does not have to be complicated"). The default candidate is a gravity-extending sliding oleo: the leg-lower piston slides in the leg-upper gland, hangs extended on its stop when lifted, and is compressed by the aircraft's weight on the table. Alternatives, such as a manual two-position detent, are for the lead to rule.

The change must be **visible**. The acceptance includes:
- a matched before/after at the owner's camera (`owner-N13.png`, re-solved) with the measured bogie drop in mm and px;
- a gate that N12 fails.

## Constraints
- P2S with 0.4 mm nozzle, at most 4 AMS colours.
- Walls and struts at least 0.45 mm in print orientation.
- No glue in sliding or pivoting joints; no tiny separate parts.
- Retain all N12 functions: front-low bogie pivots on stops, table stance, stand lift-off, tail-strike gate.
- Caps per A1.1, unless the lead re-rules them with reasons.
- Digital validation only; never weaken a gate.
- Reuse N12 parts and evidence wherever unchanged.

## Round 1: independent reviews (parallel)
- **Shape critic.** At matched cameras, measure the photos against N12 in mm:
  - TO2 A6-EOC, TO4 D-AIMA, plus any further sharp take-off or approach photographs with the gear visible;
  - per gear: vertical drop of the bogie axle line below the belly or wing, exposed piston (chrome) length, visible leg length and bogie tilt.
  
  Re-solve the owner's camera from `owner-N13.png` and state what changes would be visible there. List every other toy cue in `owner-N13.png` (tail, fin, stabiliser, engines, gear detail), with mm and a fix for each. Write `S13/N13-critic.md`.
- **Challenger.** Assess feasibility at 1:200 of a sliding oleo on the existing leg-upper/leg-lower split:
  - stroke, bore and wall thickness, clearances from bead envelopes;
  - retention against falling out;
  - friction against the weight of bogie plus leg-lower (will gravity extend it?);
  - compression under the table load (about 273 g total; share per gear from N-SHARE);
  - lock and stop loads, print orientation, support-free bores;
  - interaction with the bogie pivot and stop pads.
  
  Assess the alternatives too (manual detent, slightly larger leg diameters). Give each option's failing dimension. Write `S13/N13-chal.md`.
- **Defender.** Weigh the likeness gained at the owner's camera against print and assembly cost and risk. Name what not to add, and the simplest option that makes the change visible. Write `S13/N13-def.md`.
- **Lead.** Review against the photographs and Airbus AC (gear heights and extension). Then write the binding ruling with exact numbers:
  - stroke per gear, mechanism, pitch (it may change once the legs extend), files and functions;
  - gates with negative controls, including a "visible at the owner's camera" gate that N12 fails;
  - ordered fallbacks.
  
  Write `S13/N13-lead-ruling.md` after reading the three reviews.

Every reviewer replies to the conductor in 3 lines and writes the full text to its file.
