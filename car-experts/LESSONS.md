# Car lessons

These lessons come from the first car (`Antares/`, rounds 1-18). Each one cost at least one round. Add new lessons at the end
of the matching section, with the candidate and the evidence.

## Process
- **Never restart from scratch when a model already resembles the car.** Round 17 rebuilt the exterior with a new loft; the
  owner: "you were closer before you started from scratch". Fix region by region on the closest model, with a regression
  guard (the defender's protected list).
- **Rulings, not scores.** Six judges with 1-10 scores, medians, caps and a calibration gate argued about how bad the model
  was; nobody wrote a binding fix. One lead's numbered ruling, challenged once, then built, is faster.
- **One builder, no relays.** Coordinator -> analysts -> work order -> designer -> judges lost context at every hop. The
  main session builds the final ruling itself.
- **Never paraphrase the owner into a shape.** "Climbs with the lamp's inner arc" was a paraphrase; the owner said "there is
  no curve between the headlamps". Quote him and read the target from his photo.
- **Show only passing candidates in the live Blender**, never half-built states.

## Shape (this body)
- The bonnet front edge between the lamps is one straight, level line: no ramp, curve or bow (owner: "there is no curve
  between the headlamps"). The lamp tops are measured from the photographs (they stand slightly above it), never forced
  onto the edge; the defect was a wide S-ramp into the lamp's inner arc.
- The nose is a vertical stack of bonnet tip, lamp and bumper, not a beak or wedge.
- The tail is a flat deck with a crisp edge and a vertical face carrying the lamp band; not a rolled cushion.
- Rolled edges with a highlight and a doubled line inside read as toy-like (owner's close-up, round 17).
- Wheels are flat silver discs with five small trapezoid windows and five studs, not spokes or plain domes.

## Comparison
- Photos are matched by fitting each camera to factory hardpoints, not to the model under test (that is circular).
- Outline comparison must be two-sided: model excess beyond the photo outline counts as much as a deficit.
- Map every material to the print palette before judging a render: an unmapped "aluminium" rendered the wheels green and a
  "lens" rule turned red tail lamps silver (round 18).
- **An offline estimate never sets or justifies a limit; only a gate run on a built object does** (c3 Item 4, ruling-i4d).
  A shell-by-hit reclassification of b5's wiper predicted unit R -0.00039 and lens L -0.00722. The real split-object build
  (b6) read +0.00147 and -0.00777, and the lens L cap set from the estimate held by 0.00023.
- **Every binding row needs a control that it catches on its own.** b6's R gap sits 0.33 above the photo's, so a rigid
  0.60 inboard shift stayed inside the +-0.40 band (2.234). It was caught only by the other rows. A -0.80 shift (2.032)
  now proves the gap row by itself (c3 Item 4, ruling-i4d).
- **Score a part by what the photo shows inside the region.** The photo's own wiper arm and pivot lie outside the lamp
  opening (0/9 and 0/1 read points), so "whole wiper inside the opening" was mis-scoped. Build the parts that belong to
  another region as their own object (`<s> headlamp wiper arm`), so name-anchored groups count only the blade
  (c3 Item 4, ruling-i4c).
- **A boss on a curved host sits on the host's tangent plane at its centre.** Casting each vertex on to the host threw the
  lower third of the pivot ring on to the bumper's nose (15 vertices outside the mask). The tangent-plane disc seats
  0.17 deep and stays in the box (c3 Item 4, ruling-i4c §4).
- **An admission runs on the exact base blend, over the part's full extent plus 0.5, with its sha recorded** (c4 Item 1,
  ruling-i1). c3's room admission stopped its grid at the lens top and read its low end on c2, before the wipers. It
  reported 3 failing land stations; c3 has 6.
- **Cutting a hidden room by boolean: use a solver ladder with a volume check, and check the print-layer sliver rule on a
  development build before freezing a shape** (c4 Item 1, ruling-i1-dev6; one straight prism is the R14 start point, not yet tested).
  - EXACT with `use_self`, followed by the topology weld, left multi, collapsed and tiny faces, and plain FLOAT once
    opened a landing. Accept the first FLOAT / weld / nudge result with 0 STL defects and a volume within 0.1 % of EXACT.
  - Per-node seat depths along per-node normals left staircase slivers, stranded plate strips, oblique acute plate ends
    and a lens spike. These came from the construction, so no rim repair could reach them.
