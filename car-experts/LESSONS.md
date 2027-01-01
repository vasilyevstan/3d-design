# Car lessons

These lessons come from the first car (`Antares/`, rounds 1-18). Each one cost at least one round. Add new lessons at the end
of the matching section, with the candidate and the evidence.

## Process
- **Never restart from scratch when a model already resembles the car,** unless its architecture is what stops it
  improving. Round 17 rebuilt the exterior with a new loft; the owner said: "you were closer before you started from
  scratch". Round 19 did restart (see the end), because 400+ separate objects could not converge.
- **Rulings, not scores.** Six judges with 1-10 scores, medians, caps and a calibration gate argued about how bad the model
  was; nobody wrote a binding fix. One lead's numbered ruling, challenged once, then built, is faster.
- **One builder, no relays.** Coordinator -> analysts -> work order -> designer -> judges lost context at every hop. The
  main session builds the final ruling itself.
- **Never paraphrase the owner into a shape.** "Climbs with the lamp's inner arc" was a paraphrase; the owner said "there is
  no curve between the headlamps". Quote him and read the target from his photo.
- **Show only passing candidates in the live Blender**, never half-built states.
- **Check every added part against the owner's exclusions before building it.** A photographed car is not the owner's
  car: c3 read headlamp wipers from the front photograph although the owner's trim sheet says "headlamp wipers: no";
  three candidates carried them until c6 Item 0 removed them. Keep the trim sheet in every brief.
- **A gate pass is not a visible improvement.** c6's T8 passed rows that each moved less than one camera residual, and
  the owner said: "I do not see any marginal even improvement". Rank work by visible error at whole-car distance. End
  every loop in the owner's live Blender with base-against-candidate pairs and a pixel difference at the region's
  whole-car camera, and say plainly whether the change shows (c6, dispute ruling 2 §3).
- **Look at the candidate in the viewport before calling it done.** T10c passed every gate, yet the live view showed a
  bright line from shoulder to sill. The gates cast rays against flat face normals, so they could not see a shading
  fault. Shading rows (1h.normals, 1h.shade-line) now gate it (c6, dispute ruling 4).
- **Size every gate to what prints and shows.** c7 spent builds T1–T4 and six dispute rulings on rows of 0.001–0.003 mm
  (the ring scan's own cell is 0.002) while the owner saw no change. A row below one scan cell, one camera pixel or the
  nozzle's resolution is recorded as a bounded OPEN with its number, not chased; the next candidate must be visible at
  the matched cameras (c7, dispute ruling 6).
- **Likeness first, print later.** c7 carried print-in-place rows (wall stock, door clearances, cut-start heels, a P2S
  slice of the sill end) into a closed study that is DO NOT PRINT, and they took most of its seven disputes. The owner:
  "first we make the model, then we figure out opening doors, trunk, hood and the printing" (R32). Phase A judges only
  mesh validity, outline, regression and the before/after pairs; every print and opening gate starts in Phase B.

## Shape (this body)
- The bonnet front edge between the lamps is one straight, level line: no ramp, curve or bow (owner: "there is no curve
  between the headlamps"). The lamp tops are measured from the photographs (they stand slightly above it), never forced
  onto the edge; the defect was a wide S-ramp into the lamp's inner arc.
- The nose is a vertical stack of bonnet tip, lamp and bumper, not a beak or wedge.
- The tail is a flat deck with a crisp edge and a vertical face carrying the lamp band; not a rolled cushion.
- Rolled edges with a highlight and a doubled line inside read as toy-like (owner's close-up, round 17).
- Wheels are flat silver discs with five small trapezoid windows and five studs, not spokes or plain domes.
- At 150 mm the wheels need the photographed size, not a safe one: rim lip 14.2 against 14.26 and tyre 19.3 against 19.33,
  with windows open over 0.228 of the face. c4's 12.75 / 18.90 with about 8 % open read as "tiny black wheels" (c5).
- The rear quarter's clean shoulder and the crisp deck-to-tail roll are one change. Without the 0.69 roll, the quarter
  rows collapse (T9: shoulder normal jump 44.9° against 2°). With it, B0's lumpy blotch beside the tail lamp is gone (c6).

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
- **A control must change the thing the rule protects, and the row must compare like with like** (c5 C4, d12
  challenger C01). A "near-floor lift" control moved a vertex the cut creates, and the rule measured distance to the
  opposite *surface*, so all 622 protected c4 vertices could slide inside their plane and still read 0.0. Keep-vertex
  rules match coordinates vertex to vertex; created vertices must lie on the cutter and inside the original stock.
- **Replace a tolerance with the exact surfaces it stands for.** A 0.12 d floor tolerance hid a 0.06 d lift. The two rules
  (c4 vertices more than 0.0002 d over the floor do not move; cut vertices lie on the 720-gon floor polygon within
  1e-4 d) catch it without a band (c5 C4).
- **A misplaced-band control can pass by phase alone** (c5, ruling-c5-d12b). 0.08 layers at z 10-13 shifted every later
  0.12 layer by 0.04, and the window strand read 0.44 against a 0.45 limit. The band's effect is that the strand
  disappears, so the row is "no one-ended component over 0.30 on the band's windows" (F4u), not the old limit.
- **Neck and thinning controls follow the real bottom.** The landing's underside varies 0.47 over any 0.40 square, so a
  flat-floored neck read 0.75 or 1.02; per-ray columns cut to 0.95 of the design thickness over their own bottom read
  exactly 0.969 (c5 L1).
- **Bind every external artifact to its receipt.** B1 accepted a 272-layer coupon as the 387-layer car because only the
  band and its tops were compared, and a dictionary hid a duplicated range id. The car must be named by its vehicle
  slice receipt (target, archive sha256, exact STL set) and range records counted before mapping (c5, d12 challenger C02).
  A receipt can be re-bound to the wrong file, so also check the file's own content (the 3MF's part inventory against
  the vehicle layout) (c5, C02b).
- **Each half of an image pair comes from the blend its label names.** The c4 half of the c5 pairs came from the c2
  guard-base packet (no headlamp wipers); the lead caught it. Take a base panel only from a packet whose `blend_sha256`
  equals the named base, and check it against the last pairs of that base (identical outside the blind tag).
- **Vertex identity is not surface identity.** Same 3594 vertices, but d9 -> d12 face interiors moved up to 0.0039 mm
  after re-triangulation; quote vertex-only checks as such (c5, d12 challenger C05).
- **Anchor-string variants break when a constant changes.** wheel_probe variants patch build.py by string; changing
  `C5_WIN_RC` made three controls error, not fail. Re-run every control after any constant change and treat an error as
  a broken control (c5 d10).
- **Blender's clamp-overlap bevel shrinks the whole object to its tightest spot.** B0's lamp tiers and rolled quarter
  were clamped to about 0.005, so several of B0's "contacts" (lamp seats, coincident caps) were artefacts of the clamp.
  Set explicit small radii (0.006 on the outer tiers) so the result is deterministic, and re-measure the base before
  calling a lost contact a regression (c6, dispute ruling 3).
- **Removing a bevel also removes its hardened normals.** Without the rolled quarter's bevel, a 90° end cap smoothed
  into the flank, putting corner normals 81° off the face (T10c). The lid's unbevelled y-end corners read 122.59°
  (T10d). A live bevel also marks its own 18–22° strip boundaries sharp, so marks on the base mesh are not the marks
  the renderer sees. Set the rule on the final evaluated mesh, before Weighted Normal: an edge is sharp exactly when
  its dihedral is over 30° (a Geometry Nodes step). Gate the end rows' normals at ≤ 12°, with a sharp mark legal only
  over 30°. The fix leaves the geometry hash-equal (c6, T10e).
- **A nearest-point query on a union of hosts can land on an end cap.** At the first lamp station the union tree
  returned the rolled quarter's end cap, leaving a 0.12 notch. Query each host separately, skip end caps, take the
  nearest, and break ties to one named host (c6, T10b).
- **Blender's bevel overlap clamp is global.** One dense station pair anywhere shrinks the tool radius on the whole object
  (the rear door skin went from 0.0143 to 0.0094 and drifted 0.033 on its protected crown). Pin the width with the clamp
  off, and prove there is no overlap by toggling the clamp: the evaluated meshes must be identical (c7 T4).
- **A sheared strip folds a bevel.** Adjacent columns whose rows start from very different floors (sill z 7.2 against the
  arch cut's 10.34, 0.04 apart) make quads narrower across the edge (0.0085) than the tool radius (0.0143), so the bevel
  overshoots the next row and the skin crosses itself. Bevel weight 0 on the strip does not cure it: the crisp edge beside
  bevelled ones leaves a thin fin (heel 0.0008) and moves the fit minimum (0.3133 against 0.32). Remove the jump instead:
  leave the sill on the cut circle's tangent about 5° short of vertical, with stations at most 0.03 apart along it, so
  every row is at least the tool radius from the next (fit 0.3828, heel 1.29, 0 crossings). Gate with an edge/triangle
  self-intersection test on the evaluated mesh; tiny-triangle and clamp checks cannot see it (c7 T4/T4b, ruling 6 §7).
- **x-column grids cannot follow a vertical tangent.** A 0.002 chord error there needs stations 0.008 apart, under the tool
  radius, which folds the bevel or leaves sub-micron faces. Keep a 0.03 station floor where chords only widen a kerf, and
  leave a circle on its tangent line 15° short of vertical (c7 T4).
- **Change a protected skin's low rows by splicing.** Keep the old grid from one fixed row index up (the same index in every
  column), interpolate new columns on the old grid, and re-spread only the rows below. A per-column index sheared a sliver
  into a 39° fold (c7 T4, dispute ruling 4 B1).
- **A global thickness minimum is not stock evidence.** Marches started from faces buried inside other union members read
  internal artefacts (0.337 at a buried sliver foot), and an oblique ray at an exposed convex corner reads near zero
  (0.053 at a 0.029 ledge). Bury part ends inside the same fixed group and prove stock with a local closed section at
  the named site (c7, dispute ruling 6 §5).

## Printing
- **Bambu height ranges key on the model-object ordinal.** `Metadata/layer_config_ranges.xml` written with the 3MF resource
  id (26) was dropped silently by the CLI: the slice ran at 0.12 everywhere with no error. Write the 1-based object order,
  check it against model_settings, and read the layer heights back from the G-code (c5, ruling-c5-d12b).
- **A layer band is the lever for a ceiling strand, not a corner radius.** The window-4 strand stood on the outer-arc
  ceiling (slope 17-24 deg) at 0.46 for R 0.294, 0.392 and 0.48 for 0.490; 0.08 layers over z 13.5-16.5 removed it for
  +4.46 % print time on the car (c5).
- **Run slicer jobs one at a time and re-slice twice.** Support segmentation and the estimate vary between runs (98,818
  against 98,819 s on identical inputs); every F-row pass needs two independent re-slices (c5).
- **Know which file is the print set.** The car 3MF is the frozen mechanical baseline (STLs from 7f24ccf); the exterior
  study is not a print file. A fresh non-shell build carries study parts (the round-16 cowl louvre ledge) that fill the
  bonnet hinge bores (3 gap hits per shaft), so time and identity rows are measured on the frozen STLs (c5, O7).
- **EXACT booleans leave collinear n-gons, duplicate points and true zero-area triangles; the STL exporter fans quads on
  the 0-2 diagonal.** Weld at 1e-6, triangulate n-gons and flat-fan quads, merge any 3-collinear triangle over its long
  edge, then assert no triangle under 1e-10 mm2 (c5 wheel faces).
- **Always pass `--python-exit-code 1` to Blender**: without it a `-P` script error exits 0 and a gate reads as passed.
- **Stage files for the owner's GUI Blender on the internal disk.** Importing a GLB from the external scratch drive in
  the GUI app raised a macOS removable-volume permission prompt; Blender's main thread waited in `open()` and, until
  the owner answered, directory reads on that drive stalled for every process (c5 publish).

## Round 18, c9–c12: rosters and curves

- **Move the neighbours.** A moved part takes every visually aligned neighbour with it, listed in the frozen roster before the build. In c9 the divider moved and its backer stayed, so the window showed two bars and then a dark block (c9, c10).
- **Rule curves as functions, not points.** Point anchors can force a dip that no fit removes. In c11 the slopes reversed between |y| 13, 16.5 and 20, and two builds were lost. The lead rules a convex function with its constants, and self-checks it against the curvature gate before ruling (c12).
- **Look at the zoom before shipping.** A build that passes every number can still read wrong, like the S-wave at the rear corner. The before/after zoom at the photo camera is part of the gate.
- **No photo panels in committed views.** Photo panels show the badge and the plate, so committed views show only the model.
- **Strip edits need a continuity gate.** A chrome strip moved by a faded roll jogs where the fade starts, even when every position row passes (c17 brow roll beside the plate). Any edit to a strip carries a plan/elevation curvature gate (c12 style), and the plate, lamps and strip move as one coupled set.
- **Measure the bands next to a part before moving it.** Three candidates (c17–c19) lowered the lamp stack under a fixed bonnet lip. The black band between them, already 0.51 against the photo's 0.11, only grew. Measuring that band first would have shown the lip was the part to move.
- **Make changes the owner can see.** Five candidates (c23-c27) tuned one or two items by 0.2-1.5 mm each, and four shipped nothing because their gates failed by 0.1-0.2 mm. The outline was already close; the car read as a toy because of lamps, grille, lip and wheels. Rebuild whole regions from detailed catalogues, judge them by eye, and keep millimetre gates for Phase B (c28).

## Round 19: why the aircraft converged and the car did not
- **Find orthographic data before modelling.** The 747 and A380 had the manufacturer's side, plan and front drawings
  with numbers. The car had perspective photos and six overall dimensions for 18 rounds. Free period drawings of the
  same body existed all along, and a two-minute search found them. Search drawing sites (blueprint and outline
  catalogues) first, and check the generation by comparing the drawing's lamps and grille with the owner's photo.
  The 1995 drawings filed under the same name show the later oval-lamp face.
- **Drive one skin from a table.** The 747 body is a station table and one `section(x)`. The car was 400+ objects tuned
  by 290 functions, and every fix moved its neighbours into skew (R34). A car also needs its creases, so the table
  carries crease polylines that the shell keeps as edge loops (round 17's loft smoothed them away).
- **Judge the whole car, every view at once.** Crop gates at one camera passed while the whole car drifted. Use a
  fixed contact sheet of photo pairs and ortho views against the blueprint every iteration.

## Round 19, review37: honest scores (owner)
- **The owner's score is the anchor.** The owner scored iteration 24 at 4/10 and called iteration 37 "not 10/10".
  The panel's 7.3-8.3 for iterations 35-37 were relative A/B thumbnail scores, inflated beside a weaker neighbour, and
  are void as absolute likeness. The panel re-read 37 at L 4.0-5.5 / I 3.0-4.5, worst view L 4.0 / I 3.0.
- **Score likeness and integrity separately, per view, with named misses.** Kinks, floating trim and crossing parts
  read as "toy" to the owner even when the outline matches; one blended number hid them. No means; the worst view is
  the headline.
- **Gates need negative controls that fail.** 22/22 checks passed on a model with 234 self-crossings, 0.8 mm of air
  under a bumper skin and a broken boot shut: deleting the skins, an untagged proxy, an all-flat body or an offset axle
  all passed. Each gate now has a control that must fail it, and the rig itself is validated (null pair ties, bad
  control caught) before any A/B counts.
- **One blind reviewer is noise.** Use two lineages, counterbalanced order, full-resolution triptychs and 1:1 crops,
  a neutral grey geometry pass (no paint, no tub) so colour cannot hide a kink.

## Round 19, packet A: gates that pass a buried line
- **A path gate that measures step, joint and air passes a buried corner.** Every ruled vertex gets a position row,
  every visible line gets a ray-visibility row from the target view, and the previous shape is the negative control.
- **Write relief as "outer face N mm proud, M mm wide"**, never as a bare pair of numbers.
- **Score a change from the pictures, not from gate deltas.** The lead checks each ruled coordinate before freezing
  rows; a gate improvement (joint 0.344 -> 0) hid a visible loss (seam 2.55 -> 2.0 mm).

## Round 20: why round 19 stalled at 4/10 (five-model review, Antares REVIEW.md Step 60)
- **Design before 3D.**
  - The station table's sections were chords, and bonnet and deck camber were never measured.
  - Every design question was answered by a Blender build (37 of them).
  - Finish the curves in 2D against the registered photographs and the factory drawings, then build once.
- **Never fit a cage to traces.**
  - Least-squares passes pulled a 15 × 46 irregular cage (spacing up to 3.2:1) onto hand traces, and the trace noise
    became surface: the belt half-width is a 0.52 mm staircase, with a second difference 0.165 mm rms against
    ≤ 0.03 for a near-straight line.
  - Design low-parameter curves (≤ 10 control points) and loft a regular cage from them.
- **Trim is part of the skin.**
  - Ray-cast strips and lamp patches on another subdivision level, plus Booleans and Solidify, gave 234 crossings,
    1.9 mm of air under the bumper skins and crumpled lenses.
  - Shut lines, strips, lenses and grille are insets of the same skin.
- **Measure at the scale the eye sees.**
  - A 2 mm chord-sag gate passed a bonnet whose 10–30 mm waves read as lumps (0.05 mm over 20 mm is a 0.9° wobble).
  - Use a third difference along grid lines plus a zebra pass, and know that both are render-only at a 0.4 mm nozzle.
- **The silhouette was already right.**
  - From iteration 6 on, the side IoU was 0.96. The owner's 4/10 came from the ends, the surfaces and the joins.
  - Rank work by what the owner sees, not by the metric that is easiest to compute.
- **Relative scores inflate.**
  - Thumbnail A/B against the previous candidate gave 7.3–8.3 while the owner saw 4.
  - The challenger's job includes naming what is still wrong, in mm, on every round, even when the candidate is
    better.
- **Process must not replace shape.**
  - By the end the gate, rig and metrics code matched the modelling code in size, and four commits changed no
    geometry.
  - Two cycles without a visible gain must change the approach, not add a gate.
- **Look for factory material.**
  - A period sales brochure had the factory's four-view dimension drawings and a long-lens studio side profile.
  - Free-licence galleries had five high-resolution views of one car of the same body, enough to triangulate real 3D
    points.
  - The brochure also corrected the rear track (1500 against the 1476 used for 19 rounds).

## Round 20: the first design book's false pass (Antares REVIEW.md Step 62)
- **A pass is only as good as the trace it is measured on.**
  - The rear-door shut was traced along a reflection through the door handle, 5 mm ahead of the real black seam,
    and the line sheet passed at 0.11 mm.
  - The independent challenger found it by re-picking the raw photo pixels, not by re-running the gate.
  - Check every judged trace on a raw crop once, and re-pick it when a reviewer disputes it.
- **Give every judged line a second, independent witness where one exists.**
  - A point triangulated from eight photographs sat 0.46 mm from the corrected shut and 5.6 mm from the wrong one,
    but it had only been judged against the belt.
  - Tie triangulated points to the lines they belong to.
- **Freeze the list of required rows outside the candidate.**
  - The line sheet still passed with the shut curve deleted, its row demoted to "shown only", or its trace missing,
    because the summary took its rows from the candidate.
  - A frozen roster makes each of those fail and names the lost row.
- **No distance cut-off in a score.**
  - The one-sided rule for traces that run on past a model line also dropped model points 3 mm or more off the trace,
    so a 4 mm spur scored 0.0.
  - Cut such a trace at its own corners (a declared span), then score both ways with no censoring.
- **Some misses are the camera, not the shape.**
  - The far headlamp in the owner's front photo sits about 1.4 mm low against a mirror-symmetric model, while the
    near lamp fits at 0.2 mm and the lamp corners triangulated from other cameras fit at ≤ 0.17.
  - Carry such a row to the built surface instead of distorting a mirrored part to one view.
- **A diagnostic command must not change the evidence.**
  - A judge-only `sheets` run returned success on failing sheets and rewrote the receipt.
  - Now it exits non-zero on a failing sheet, and only the run that draws the book writes the receipt.


## Round 20: three builds from the design curves, none shipped (Antares REVIEW.md Step 63)
- **Never interpolate a subdivision cage through generated targets.**
  - Sections built between the design curves jumped at rail ends (1.25 mm across 0.002 mm of width; 2.7 mm within 1 mm).
  - Forcing the limit surface through them amplified every jump: fairness was 0.70 on the bare skin, 25× the limit,
    before any detail was cut.
  - Fit the cage to the designed curves only, with a bending penalty switched off across the declared creases, steps
    and shuts. Let the energy, not invented points, define the surface between the curves.
- **The fair fit is also the sheet's consistency test.**
  - Two contradictions in a design that passed every 2D sheet were invisible on paper: a shut 0.2 mm above the arch
    rim but 0.5 mm inboard of its lip, and an inverted bumper shelf.
  - The fit could not honour them at any bending weight, and it located them in minutes.
  - Run that fit before any full build, and send what it cannot honour back to the sheet.
- **A cheap rejection test before every expensive build.**
  - A one-hour bare-skin test, with pass numbers fixed in advance, rejected an approach in 10 minutes and then
    confirmed the corrected design, instead of burning two more 3-hour builds.
- **Measure a graft's joint before writing graft code.**
  - The old model's face differed from the new body by up to 2.7 mm along the joints, with the sign changing along
    each one: the surfaces differ in shape, not position.
  - No rigid move or groove relocation closes that.
- **Masks are not edges.**
  - Lamp, grille and strip outlines painted as displacement masks on a mesh that does not follow them give saw teeth
    and folds.
  - Cut them as edge loops of the mesh.
- **A gate that passes on an empty set is not a gate.**
  - The strip-split check passed with every strip deleted, and a fairness check returned 0 on an empty sample set.
  - Each gate now names its expected items and fails when one is missing.
- **Perspective hides the length in a side photo.**
  - The bumper ends seen in a long-lens side view are the near-side corners, not the centreline.
  - A camera fitted with "centreline at ±75" and a design ending at 148.2 lie on the same lines of sight.
  - Settle length from features with known size (number plates) or several views, never by scaling.

## Round 20: option A, exact face and tail patches stitched to a refit body (Antares REVIEW.md Step 64)
- **Exact patches do not join a smoothed fit at a corner.**
  - The patches were exact on the designed surface. The body was a fair cage fit.
  - Where a joint turned 90° into a level shelf, every weighting of the fit had a measured cost:
    - joint weight 50 dragged a protected arch row to 0.59 mm;
    - weight 20 left 0.42 mm steps;
    - cage refinement at the corner closed the step but put a 0.19 mm lump in the flank.
  - Prefer methods that cut details into one surface over methods that stitch two surfaces.
- **Measure the stitch before the look.** C2 and C3 passed every patch gate (outlines 0.000, insets within 0.0013 mm)
  and still read worse than the old model at whole-car distance, because of crumples at the zip. Judge whole-car pairs
  at every checkpoint, not only at the end.
- **The tuner and the sheet must judge the same thing.**
  - After the designed surface replaced the ruled bands, the tuner still fitted the raw profile, while the sheet judged
    the surface's silhouette.
  - Three tunes improved their own residual and worsened the sheet (0.56 → 1.10, 0.39 → 0.41) or broke a ruled gate.
  - Always re-judge on the sheet and keep the pre-tune design when it is worse.
- **Rule the gate, not the shape.** "Hold the bumper face vertical to z 8.7" under a forward bulge is an inflection (a
  lump). The gate the ruling actually needed, a fog-lamp face within 20° of forward, was met by a concave face (9.5°)
  with a crease.
- **Hidden generic constraints block legitimate shapes.** A "never past the centreline" penalty pinned an off-centre
  front plate at 4.27 mm. Make such constraints explicit per curve (`cross_centre`), so that a ruled exception is
  visible.
- **A dark car hides frames.** On a black car the grille frame and the opening read as one black area. A silver car
  showed a body-colour frame from lamp to lamp around a narrower opening, and the photo rows confirmed it (0.17 against
  0.39). Check a light-coloured example before a "make it wider" look item.
- **Weld the centreline.** Mirrored halves whose centre column sat 0.0005 mm off y 0 were never merged. That gave 31
  crossings and a torn wedge. Build a band that crosses the centre as one mesh with an exact shared column.
- **Read the colour layout before ruling it.** "Amber top tier" was wrong: the tail lamp splits vertically, amber
  outboard on every tier. A crop of the photo settles it in a minute.

## Round 20: P-1, exact details on the old model's own surface (Antares REVIEW.md Step 65)
- **A detail swap cannot fix the skin under it.** The headlamp, fog lamp and rear plate outlines were exact, but the old surface beneath them was wrong (a crease across the lamp top, a recess on a seam, a face 0.82 mm off the design). Every such item reverted. Check whether the host skin agrees with the design along each outline before planning a transfer.
- **Write the ship rule for the candidates that survive.** "Front and rear both better" blocked a rear-only gain of 0.32 mm once every front item had reverted, although the front was unchanged. The amended rule, "one end better, the other no worse", loosens no limit.
- **One gate can make another unattainable.** "Lens parallel to the skin within 5°" and "neighbouring faces within 8°" cannot both pass on coarse facets: a lens that follows the facets kinks, and a smooth lens departs from them. Mark such a gate OPEN with its evidence rather than pass it or reject every lens on it.
- **Confine an exception by measurement.** The tail lamp's 8.27° faces were accepted only because every one lay within 0.27 mm of the old skin's corner wrap, with 5.20° elsewhere, and moving the wrap 3 mm failed the check.
- **Photograph colours are not material colours.** A colour sampled from a garage-lit photo rendered brown (amber) and grey (red). Set lamp colours by saturation, with the sampled colour as the negative control.
- **Dark trim must be judged for reflection, not base colour.** A near-black panel (linear 0.015) rendered nearly as bright as the paint because its specular reflection mirrored the studio light. Measure the rendered luminance against the photo (panel ÷ adjacent paint) before accepting a black part.

## Round 20: C-A, the owner's own tail (Antares REVIEW.md Step 66)
- **Judge colours on the owner's car, not the best-registered one.** P-1 gave the tail the silver car's amber split,
  because silver was the only judged rear view. The owner's black car, and the grey and white cars of the same
  generation, have red / smoked / red lamps. Before ruling a colour, put the owner's photograph of that part next to
  every other car's.
- **A camera locked on the wheels can be wrong on the body.** The grey car's rear camera fitted its rims to 0.35 mm,
  yet saw the whole tail 1.5 mm higher than the design: lamp, tiers, plate and panel alike. That is ride height.
  Judge lines relative to a nearby feature (the lamp outline) with fail-closed frame limits (scale within 10%, fit
  ≤ 0.60 mm), and keep the absolute rows as info.
- **A fallback can pass by deleting geometry.** An exact Boolean with self-intersection reported 0 crossings because
  it had removed almost the whole body at viewport level. Guard every crossing count with "the geometry outside the
  box is unchanged" (vertex count ±1% and a hash), or the count is INVALID.
- **A seed rebuild loses hand edits and history.** `design.py seed --keep` kept the control points but dropped the
  log and the post-seed edits, and new curves read the seed's raw values. Patch the accepted design directly, and
  hardcode the accepted numbers in the seed block.
- **Do not widen a correct line to fit a wrong part.** The red bands start where the photograph shows them; the 0.7 mm
  gap to the old plate pocket is the pocket's fault (0.8 mm too wide per side), logged for the next cycle.
- **Glossy lenses read light in a bright studio.** Deep red and smoked lenses need low specular and higher roughness
  to read like the photographs; judge them by hue, saturation and value on the owner's views. Even at roughness 0.8
  and specular 0, flat lenses seen at a grazing angle still mirror the studio sky and go pale; face-on cells are the
  real colour check, and grazing rows are logged as open rather than chased with more finish tries.

## Round 20: C-B, the glasshouse (Antares REVIEW.md Step 67)
- **A curve traced in one view has no depth.** Tuning moved the windscreen and rear-screen headers along the camera
  ray and bent them into hooks. Pin each single-view curve to a known surface (the crown, the glass plane) or a fixed
  coordinate before tuning.
- **A judged and a shown-only check must not share a roster key.** The near and far halves of a trace on one line made
  the roster report the judged row as lost. Split them into separate traced lines.
- **Rebuilding a part can delete a cue the old part had.** The new chrome bead dropped the lower rail along the belt,
  about 57 mm of bright line on the owner's side view, and every chrome gate still passed because they measured only
  the new upper bead. Before rebuilding a part, list the cues it carries in the photographs and give each a presence
  count (here: rail columns ≥ 310 of 326).
- **Sum-of-crossings gates hide new defects.** The total fell while the new chrome had 273 self-crossings, because
  hundreds of old embedding hits went away. Count crossings per part and per region, and require zero self-crossings
  in a replaced part.
- **Check what a gate tests, not what it is named.** The B-pillar gate checked the object name, so repainting the post
  body colour still passed. Check the material actually rendered.
- **A flood-fill extractor can fail on a correct model.** Three pixels at the A-pillar foot switched from chrome to
  the (excluded) wiper and the window fill leaked, so a view scored 4.4 mm instead of 1.8. Prove it with the
  three-pixel restore and report both values; never fix the geometry to suit the extractor.
- **A gate set on the old part's size may be unreachable.** "440 of 550 divider pixels" was counted on a 1.34 mm bar;
  the 0.30 mm bar is only about 180 px wide. State visibility as a share of the same part with its occluder hidden.
- **When two reference cars disagree, the owner's car governs.** The white car's C-pillar band is about 1 mm narrower,
  so a no-regression row on the white car fought the owner's band. Say which car governs each feature before the
  build, so a trade-off is not decided after the result is known.
- **Look at 4× crops of every join before shipping.** The A-pillar top and the C-pillar foot passed every number but
  showed a hook, specks and a knob that the owner would see.

## Round 20: C-C, the tail corner (Antares REVIEW.md Step 68)
- **Check that a camera is right in the region you judge, not just overall.** The owner's rear three-quarter camera
  fits well on the near side but misses by 100–150 px at the far tail. There the design's own curves scored
  5.2–6.2 mm, against 0.1–0.5 on the other views. Before a cycle, score the design curves through each binding
  camera. A curve whose own score is over 1 mm makes that view information only for that curve. The front camera has
  the same fault on its far half, 1.0–1.75 mm on every feature, which is why the earlier far fog lamp break could
  never be fixed.
- **Limit kinks per crease, not with one number for the whole region.** A flat 12° limit would have rounded off the
  real lid and quarter creases. Measure each crease against itself just outside the region, add 3°, and judge any
  other peak against the same smooth area on the original model.
- **"Better than before" is not a pass.** The lid corner went from a notch to an S-shaped dent: it measured better,
  but the owner would still see it. A visible defect must meet its own limit, or the region goes back to the original
  model and stays open.
- **No crossings does not mean seated.** The new chrome strip had zero crossings but floated 0.1–0.6 mm off its
  backing, with a raised toe at its end. Check the gap to the part underneath at every station, and look at a crop of
  each end, not only the corner.
- **Dropping an item can leave a check unable to see parts.** When the lamp bezel item was dropped, the lamp lens
  stayed out of the protected-parts check, so a hidden lamp still passed. When an item is dropped, put its parts back
  under protection, then confirm the check fails on a hidden part.
- **Two tracings with the same name can follow different edges.** The silver car's fog-lamp line follows the gap
  round the whole unit; the owner's front photo was traced on the lens frame. No single curve fitted both, and when
  mapped onto the bumper the unit tracing's top fell below the lens top. Say which edge every tracing follows before
  it binds.

## Round 20: C-D, the nose (Antares REVIEW.md Step 69)
- **Check that the design curves agree with each other before fitting to them.** The wing-top line ran straight to
  the front, past where the nose plan had already turned in by 3 mm. Every fit variant, and the old model, failed the
  fit gate's worst point there. Before a cycle, check that each curve lies inside every plan and profile it meets.
- **Count the cage intervals across each turn before asking for a smoothness limit.** One cage interval spanned the
  70° turn over the lamp top, so 13 fits all traded the photo fit against the kink limit. Two or more rows per turn
  are needed; with fewer, rule a construction change first, not after a day of variants.
- **Switch off whole-body smoothing before editing one region.** A Smooth modifier on the inner shell carried any nose
  edit back to the bonnet centre, so the protected-parts check rejected every lamp-top edit before it was built. Zero
  that smoothing over the edit region (plus a margin) as the first step of the cycle.
- **Define "unchanged" in the numbers the file stores.** Blender keeps float32 positions; at 64–128 mm one step is
  7.6e-6 mm, so a 1e-6 limit could never pass. Use a few float steps, and keep controls well above it.
- **A kink finder cannot judge a part thinner than its probe.** On a 1.6 mm spoiler lip the 1 mm-ball finder read 160°
  even on a 6 mm taper. Judge thin ends with a section rule: the height falls to zero over at least 3 mm with no
  vertical face.
- **A falling total can hide a rising pair.** Crossings at the nose fell overall while three grille contacts rose.
  Freeze every visible part in the box and check each pair, including the ones expected to be zero.
- **A construction value is not a gate.** The fog recess was built as the lens outline plus 0.30, and the builder then
  judged it against exactly 0.30; the ruled band was 0.2–1.0. Gates come from the ruling, not from how a part was made.
- **Register every crop to the half being judged.** The fog crop script flipped a sign and showed the far lamp and the
  plate, which hid the near lamp's curled end until the challenger re-cut it.
- **Look at the join a fix creates, not only the fix.** Sinking the spoiler ends passed the section rule, but it
  stopped the dark trim short of the wheel arch and showed a pale strip of body underside.

## Round 20 rethink: smoothing a sculpted mesh, and two sessions on one car (after owner remark R46)
- **A dense sculpted mesh cannot be smoothed panel by panel.** Spline refits of single panels (cycles 1 and 1b) and a
  cage refit (cycle 2) calmed the panel centres. But every join with the kept mesh showed: the seams faded, the lips at
  the lamp corners went ragged, and the wing shading turned angular where positions matched but normals did not.
  One continuous surface over the bonnet and wings removed the joins but softened the swages by 0.02–0.07 mm, the
  fault the blind reviewer had already named.
- **Vertex fairing does not reach the lumps you can see.** On 1.3 M vertices, Taubin fairing only reaches wavelengths
  of about √(iterations) × edge length. 300 iterations changed nothing visible, and 1500 made it worse.
- **Prove a reflection or crease instrument on its own controls before gating on it.** C03 G-R, the A2/A3 crease
  checks, G-R2 and the absolute photo outlines all failed their own controls, and most of a day went into instruments
  instead of shape. Report them, and gate on a control-valid blind check.
- **Blind checks need crops, identical pairs and must-lose controls.** On whole frames, reviewers invented differences
  between identical renders. With crops, two nulls, an erased-line control and a ragged-edge control, about one
  reviewer per run failed a control, and its answers were void.
- **A measured gain the blind reviewer cannot see is not a change the owner will see.** The windscreen corners moved
  0.6–0.9 mm onto the photo targets and tied in all three registered photo comparisons. The rear bumper could move
  only 0.18–0.33 mm. Stop such packets early.
- **Check that the targets fit the construction before building.**
  - The spoiler's ruled R 1.4 roll could not reach a silhouette point below its own face top.
  - The bumper targets lay inside the body. The pointed shoulder in the photo belonged to the trim strip and to the
    bumper's wrap about 12 mm off centre, not to the centreline.
- **One car, one loop.** A second session published bonnet, lamp, spoiler and sill steps while this loop was building
  the same regions. Two of this loop's packets were overtaken before they finished, and none shipped. See PROCESS.md,
  round 20 rule 7.

## Round 20 late cycles: what blocked the last packets (Antares REVIEW.md Steps 158–159, after remarks R55 and R56)
- **Whole-car size decides.** A door-handle highlight and a rub-strip return passed every number and won close-ups,
  but blind reviewers did not prefer them at whole-car size (SAME, or the old version). Forecast the change at whole size (connected
  pixels at |ΔL| > 15) before building, and do not build when the forecast only touches the floor.
- **Admit a shape item only when two registered photographs agree.** The mirror housing matched the side photograph
  and left the front one: each 1 mm forward projected about 16 px outward in the front view. The nose raise matched
  the side outline and slid out of the front one. Both packets spent their saves on a conflict that a two-view check
  would have shown first.
- **Trace the outer contour, not a reflection.** A "nose too high" reading followed the bright return inside the
  bonnet. Picking the first road-to-car boundary in the raw photograph reversed the sign.
- **Find out what owns a visible fault before fairing around it.** The streak above each headlamp lay on the pinned
  bonnet-edge rows, not the free paint. Half of it was shading from marked hard edges, but clearing them bent the
  protected seat normals and changed the streak by only about 7 levels at whole size.
- **A rebuilt region inherits the creases at its join.** The sixth boot rebuild fixed its own lid ripple
  (interpolate between sections at a fixed frame position, not in a span parameter that slides with the join), but
  the old surface's 5° crease just below the join kept the splice above 3°. Budget the join before fitting the
  sections.
- **Void reviewers are replaced once, not shopped.** A reviewer that prefers a must-lose, or calls a whole-size
  must-lose SAME, is void. Replace it with one other model family, and withdraw when valid lineages still disagree.
- **Read-only admissions save builder hours.** Most read-only diagnostics stopped an item before any builder
  started (sunroof, bonnet shut, arch wedge, glazing backing, rear header, wheel facets).

## Round 20, R57: the boot end from a new owner photograph (after remark R57)

- **Check a ruling's targets against its own pins before a builder starts.** The R57 boot packet stopped at the 2D
  stage seven times. Each stop was a target that the frozen deck, lamp collar or stacked lower skins made impossible:
  a 4–7° entry fall into a 1.2 mm roll when the frozen deck already fell 11°; a side-row limit 0.23 mm above a seat
  that was itself 0.21 mm off; a shut depth at the last ring above the skins below it. Draw the section against every
  pinned row and solve it once in the lead's ruling, not one gate at a time in the builder's loop.
- **Two photographs from nearly the same direction do not fix depth.** Both rear-left photographs placed the boot's
  corner edge 0.7–1.3 mm further aft than the side outline allowed. Let the side outline govern fore-aft position,
  and compare the corner's angle and sideways travel on the model's own edge.
- **Map moved vertices along the new section, never onto it.** Pressing the old hook's underside flat onto the new
  face made 11,579 folded edges that no render or ray check saw. Moving each vertex by its position along the curve,
  with the shut's trench walls carried with its core, removed all but the end of each shut. Run the mesh audit
  before the visibility forecast.
- **Studio specular caps how dark a narrow shut can read.** With specular on, a black shut wall renders at about half the
  paint's brightness, not near black, whatever its depth or material; it reaches the photograph's contrast only with specular off. Judge
  shut darkness with the lighting fixed, or widen the shut, and do not block a shape change on it.
- **Read a window edge where the glass's own reflections stop.** On the black car the tree reflections in the
  rear window end at the glass edge; the pale band below them is the sky reflected in the deck. Reading the band
  as glass, or the reflections as paint, put the edge millimetres off. A fresh critic's re-trace in two rear-left
  photographs agreed within 0.4 mm and settled it. Triangulate a corner from three views of the owner's car before
  moving it, and use other cars only as hints about the layout.

## Round 20, R58: blind reviews of the boot end and rear window (after remark R57)

- **A must-lose control must be wrong in every view.** A control that raised the window edge 1.5 mm everywhere
  looked better than the candidate in a view where the candidate overshot, and both reviewers picked it. Build
  controls that move away from the photograph in every camera of the set, such as a sag in the middle of the edge.
- **At grazing angles a 2D trace does not fix the 3D edge.** The rear-left cameras see the deck at about 15°, so a
  traced edge maps to very different 3D points depending on the assumed surface. Move the edge along the deck,
  keep the side outline, and confirm with a second camera before building.
- **Reviewers reward one crisp dark line at an edge.** A crisp lip line beat both a rounder hip and a lip with a
  faint second line beside it. A convex surface cannot render that dark under studio lighting; it needs a face
  turned away from the light, so keep the existing lip and remove only the defect next to it.
- **A glass-coloured sliver reads on a dark car.** Moving the rear window's foot aft left a pale tongue in the side
  view where the photograph shows nothing, because the real dark glass vanishes against black paint. Check every
  camera for a new strip of a different material before blind review.
- **When reviewers split by view, rebuild for the split.** A boot end without its hook won every side view with both
  reviewers but lost the rear-left views on a fainter lid line. Keeping its outline and restoring most of the line's
  strength won both reviews. Decode by view before discarding a candidate.
- **A must-lose control must not improve the judged cue.** A doubled hook also darkened the lid line, and one
  reviewer picked it for its "stronger lip". Build the control so that it is worse in the cue and no better in
  any other, such as a deep hollow under an unchanged lip.
- **Take an edge cue from the photograph, not from the previous model.** A dark line at the rear glass foot was
  copied from an earlier render; both reviewers preferred the light rim the photographs show there.

## Round 20, R59: whole-car catalogue batch (catalogue 65)

- **A broad catalogue finds visible work a strict one misses.** Catalogue 64 admitted only two-view body-contour items and
  found one sub-millimetre change; catalogue 65 listed twenty visible differences, most of them colour, gloss and
  detail, and its first colour-only item (the rear lamps) won both blind reviews in every comparison.
- **Measure colour bands in hand-traced photo rectangles when registration is loose.** Registered masks were off by up
  to 30 px on the lamps; traced rectangles that avoid badges, glare and watermarks gave stable band colours.
- **A control is only wrong where the photograph says so.** A grey bar between the lamps lost against the black car's
  photograph but was picked once against a silver car's, whose panel is lighter. Check each control against each
  photograph's own colours.
- **Keep the blind README free of cue lists.** Naming what changed (lens structure, slat tone) steers the reviewers;
  give view, crop, scale and scope only.

## Round 20, R60: keep the liked part of a lost candidate

- **Split a lost candidate by what the reviewers liked.** The R59 front-lamp candidate (striped headlamp lens,
  body-colour grille slats, fine indicator ribs) lost 2–7, and both reviewers picked a flat-lens and a white-slat
  control over it; their notes praised only the indicator ribs. Rebuilt as the ribs alone, it won 8–0 with both.
- **Controls show the next step.** Both reviewers slightly preferred the coarse-band control over the fine dark lines at
  4×: the photographs' ribs are shaded shelves, not inscribed lines. Record that as the next item rather than
  holding a winning change back.

## Round 20, R59: paint gloss

- **Workbench has no reflections; put the gloss in the paint.** A fixed reflection image indexed by each corner's normal
  gives the photographs' light and dark bands in both the render and the owner's viewport, and won 11–1 with both
  reviewers.
- **Gloss is a ripple detector.** It exposed waves on the wings, bumpers and boot lid that flat paint hid. Ship the
  gloss, list the ripples, and fair them next with the gloss on, rather than keeping the paint flat to hide them.
- **Watch the file size.** A per-corner UV map on 9.4 million corners added 16 MB to the packed file (GitHub refuses
  files over 100 MB). Snapping the values to texel centres and halving the image width took it back to 87 MB with no
  visible change.
- **A step that derives from geometry must be re-runnable.** The gloss script checks only the paint colour, rebuilds its
  own image and UV map, and runs last; a whole-file hash check would have blocked every later step.

## Round 20, R60: shut lines

- **Measure what is actually wrong before widening.** The catalogue read the photo shuts as 0.46 mm wide; measured as
  full width at half depth they were 0.12–0.17 mm, like the model's. The fix was darkness (a thin black ribbon over the
  groove), which won 8–0 and 7–1.
- **Base checks should hash geometry, not every mesh attribute.** The shut script hashed vertices, loops, material
  indices and placement only, so it built unchanged on top of the later paint-gloss step, which had added a UV map.

## Round 20, R60: mirror sail

- **Split again when one part of a pair loses.** The sail plus a wider windscreen header seal went 5–1 and 5–4, with the
  thin-header must-lose picked; the sail alone went 3–0 with both. Rebuilding the liked part alone is cheap and keeps
  the step clean.
- **Black in a photograph is often grey.** Glossy black trim reflects the sky; measure its value against the glass
  beside it rather than painting it pure black.
- **Keep cue words out of the blind scope.** A scope that says "black triangle" tells the reviewer which side is right;
  write "door corner under the mirror".

## Round 20, R61: boot form

- **Rebuild a wrong form from sections; do not nudge it.** Vertex moves under a displacement cap and a local graft both
  failed on the boot end; sweeping new sections (deck, one roll of a measured radius, straight face) and carrying the
  vertices onto them by arc length won 9–0 and 7–3.
- **Judge geometry with the gloss on.** The crumpled band along the lid edge only showed once the paint was glossy; the
  ripple index in the owner's view is a cheap gate for it.
- **A chamfer can only remove material.** A hip cut as a plane chamfer clipped the far corner every time, which looked
  like a conflict between two photographs; it was a construction error. Build such edges outward (hold the surface
  above them up) and gate "add-only".

## Round 20, R61: front plate

- **Check every region a script touches at 3×, not only the one it targets.** The plate fix won both blind reviews,
  but the lip move it carried folded the bumper's side end; the 1× blind pairs could not show it. Crop each moved
  region at 3× before publishing.
- **Render checks with the viewport's clip range.** With the camera clip starting at 0.1 mm a near-coincident skin
  speckled like a defect; at the owner's viewport range (1–2000 mm) it was clean. Use the same range for every
  before/after.
- **Gate a soft edge on the mesh, not the image.** An image outline-contrast measure could not tell a 0.15 mm roll
  from a hard rim; the drop of the paint just outside the outline could. Fit outlines as smooth curves first: rolling
  the raw mesh loop crumpled the lip.

## Round 20, R63: whole-shape first

- **Read the owner's remark at the scale he sees it.** "The trunk is not right" was treated as a millimetre problem at
  one corner (hip angle, far-corner rounding) for twelve hours: four expert rulings, calibrated gates and failed builds,
  and nothing the owner could see changed. Laid side by side at whole-boot size, the photographs showed the real fault at
  once: a domed lid rolling into the lamps where the car has a flat deck, a crisp edge, a rear face and tight corners.
- **Keep every builder on the owner's named part** until he accepts it; catalogue items elsewhere wait.
- **Show the owner a photo-against-model preview every two hours**, before gates or blind reviews, and stop to report if
  two hours bring no visible change.
- **Outward-only edits keep the grooves.** Moving the surface out to a crisp edge carried the shut lines and grooves with
  it; regenerating a patch was only needed at the corner above the lamp.
- **Name the surface type, not only where it goes, and gate it.** "A flat dark facet with a diagonal edge" was built
  first as a hollow (moving the surface along its normals with a soft fade-out dents it) and then as a flat wedge with
  hard edges on every side. What matched was a cut to one plane for the face, the old rolled surface kept for the
  shoulder, and a single crisp edge between them. Gates for flatness, hollowing and fold lines, each using the previous
  wrong try as its control, held it.
- **A shading sawtooth can be a lost sharp-edge mark, not shape.** After a mesh cleanup, the smooth shading of an
  underside spread up a wall until the 90° crease between them was marked sharp again.
- **Ask the owner what "not right" means, then measure the whole part.** His "the bumper and the upper line are
  straight" named the real pillow cue, a 2 mm plan bow of the whole rear end, after a day of corner work.
- **Move rigid parts rigidly.** Warping the rear end sheared the lamps; moving each lamp whole and letting the body
  follow kept them. A part modelled curved cannot be moved onto a straight line whole: it must be rebuilt flat.
- **Regenerate a surface between its boundary curves when its seams move.** Stretching the lid face through the lamp
  and plate seams crumpled it twice; lofting a fine face between the straight edge and the panel did not.
- **One field for neighbouring builders.** The bumper builder's own straight line left a 5 mm shelf under the boot; moving
  the bumper by the boot builder's field kept the ledge. "Straight" in the owner's words was a gentle 1.7 mm bow when
  measured.
- **Measure the photographs' camera angle before tuning paint.** A reflection fitted for a level view (3°) lit a leaning
  face bright where photographs taken 17–18° from above show it black; refitting at the measured angle fixed it and
  brought 41 of 44 regions closer.
- **A truer paint shows facet noise.** Brighter, steeper reflections doubled the ripple on a surface already within
  0.011 mm of fair; smoothing its shading normals to that fit, in the same step, kept the gain without moving the shape.
- **Lay trim as its own strip along a fitted edge.** Recolouring a lamp's existing wall faces as trim also caught the
  tier dividers (a grey tick into the lens) and followed the mesh's steps (a jog); a separate thin strip on a smooth fit
  of the lens edge gave one even band, and a render gate on width and pixels inside the lens proved it.
- **Name the band before measuring a height.** A 1.3 mm "bumper too low" came from matching the photographs' sky-lit
  top of the bumper to the model's chrome strip; matched like for like it was within 0.2 mm, so the build was dropped.
- **Chained local warps converge on the invisible (R65).** Steps 165–174 moved the rear by ≤ 0.8 mm each through eight
  chained scripts and the owner saw no change; collapse such a chain into one region script and change its curves.
- **A darkness threshold on a lit recess measures shading, not its outline.** A wheel build tuned to the photograph's
  dark share squared the windows short of the rim and left a flat ring, because the photograph's lit outer wall reads
  light. Pair every fraction gate with an outline gate and a control that has the right outline but the wrong shading.
- **Split a gate window, never shrink it.** A gate window may be divided between two gates, but dropping the stations a
  candidate made worse hides the regression.
- **A hand-over gate measures against the photograph.** The quarter roll's shut gate used Step 180's door as its
  reference, which was itself wrong; continuity across a boundary must be the photograph's.
- **Admit a shading cue only when two registered photographs agree on it.** The paint gives a surface normal one
  brightness in every camera, so a band that is bright on one black car under sky and plain in three other views cannot
  be matched: a sweep of the face angle from 12.0° to 12.6° passed one camera only by failing another.
- **Check that a highlight has two edges before ruling its height.** A door "band" at a ruled height was the middle of a
  sky reflection cut off by the belt chrome; with the chrome fixed, no fair roll could reach it.
- **A crop whose neighbours are offset is not evidence.** "Mirror 0.7 mm low and 0.4 mm narrow" came from the far mirror
  of a photograph misregistered there (its wiper and frame were offset too); built, it made the mirror too tall and wide.
  Show every control failing before ruling its target.
- **Measure the photograph's own value before ruling a tone gate.** A ±15 L target for the mirror's top contradicted the
  photographs (+30 to +42 L, sky on black paint), so neither control could fail it.
- **Score the blurred photograph against itself before ruling an image-match limit.** A ≤ 30 per-lamp tone target was
  out of reach: the photograph blurred at 30 px scored 29, so only its reflections could pass. Rule such targets as
  improvement over the current step, and test layout with a per-bin symmetry gate, not a mean of differences.

## Round 21, R66: boot skin

- **Measure how far the old surface is from the target before choosing the tool.** The old rear corners were chamfered
  by 4–10 mm; five vertex projections (reach about 3 mm) crumpled at the hip. One new skin from a field that blends a
  target solid with the old body, cut by marching cubes, made the whole move at once (Step 184).
- **Blend a new skin only where the old and new surfaces agree.** Wherever the blend weight stayed below 1, the old
  mesh's faceted distance gradient showed in the shading normals as drapes, although the positions agreed to 0.2 mm.
  Carry the target over whole faces (here the lid's full rear face) and fade only where the surfaces coincide.
- **Remove the old skin a patch covers.** Sinking it under the patch left depth-fight speckle and let spikes of the old
  crumple through; deleting the fully covered faces cleared both.
- **Never take a target's edge from the old mesh.** A deck ray-cast from the old body carried its rippled rear edge into
  the target; fit the deck smoothly short of the edge and let the target's own rounding make the edge.
- **A fading patch edge lies within the render's depth resolution of the old skin** (about 0.03 mm at 700 mm with a
  1 mm clip start), so it shows as a dashed line or dot; place such edges where both surfaces already agree in shading.
- **A shading lobe goes only where the photograph is bright.** A sky lobe on the whole patch also lit the lid's rear
  edge; restricted to the quarter facets (outside the shut lines) it kept the lid's look, and stepped bins showed as
  stripes until the fade-in used 64 smoothstep bins.

## Round 21, R67: rolled boot shoulder

- **A tone check cannot prove a form.** Step 184 was accepted on an evenly bright facet over a dark flank in the owner's
  rear-left photograph; under a broad sky a convex roll gives the same numbers. Gate a shape on its cross-section (ray-cast
  bow at fixed chords and the normal's turn), on registered photo outlines, and on its joins; keep tone as a separate check.
- **Give every gate a negative control that is the wrong shape, not only the old build.** A lifted but still flat shoulder
  matched the outlines as well as the roll; only the section row rejected it.
- **A blended patch's edge shows through its shading normals, not its position.** Step 184's patch met the old body within
  0.1 mm but its own field normals drew a ridge behind the door and an outlined panel on the lid. Fading the patch's normals
  to the old skin's rendered normals where its weight is small, and sinking the old skin under it gradually, cut the worst
  join kink from 34.6 deg to 3.9 deg (Step 185).
- **Report a publish as one cycle, not the end.** The owner asked why the work stopped after Step 184; restart the next
  cycle in the same turn as the publish.
- **Compressing a sloped surface sharpens it.** Moving the deck forward by D over a ramp s(x) squeezes it by c = 1 - D s'(x)
  and raises its curvature by about 1/c^2; a 1.35 mm pull over 58-71 drew a slope wave on the lid. Use the longest ramp the
  zone allows and the smallest pull that clears the outline (Step 186: 1.20 mm over x 58-74).
- **A per-lane lift needs a smooth roll-off into the fixed neighbour.** Levelling the lid's edge to |y| 16 and stopping it by
  |y| 20 dropped it 0.8 mm across three lanes into the unchanged hip, a hook at each corner; a monotone roll over |y| 14-21
  removed it.
- **Moving one surface can expose a hidden one.** The old body's centreline sat 0.005-0.018 mm proud of the new lid skin;
  harmless until the deck moved and the smoothness gate saw it. Probe which object owns each ray before trusting a curvature
  failure, and sink only what lies inside the new patch.
- **A shear that bends across a thin seated part cuts through it.** The bumper's first profile changed by 0.65 mm over the
  strip's 1 mm height; the skin's coarse faces follow the bend only as chords, so they passed about 0.1 mm through a strip
  seated 0.02 mm off them and speckled it. Move a seated part's whole band rigidly and bend only where nothing is seated
  (Step 187).
- **Check an absolute guard on the unchanged baseline before calling it a regression.** The shelf seam (1.1-1.7 mm) and the
  tub's 34 visible rays were already in Step 186; rule such rows as no-growth caps, not as blockers of the step that did not
  touch them.
- **Spread a varying move over the widest window the part allows.** Growing the bumper's forward move by 0.18 mm over
  |y| 8-16 made its coarse skin faces cross the body they already touched in 12 tiny hidden segments (chords across a
  changing field); over |y| 4-17 two remained, over 0-22 none (Step 188). Lowering the amount (0.15) did not help; the
  gradient did.
- **Compare contact pairs by identity, not by count.** An over-wrap control kept the bumper's 108 contacts but swapped two
  for new ones; a count-only gate would have passed it.
- **When the owner's photographs disagree on fitted equipment, show the option; do not choose it.** His green picture and a
  public photograph carry a raised boot wing; his own car's photographs show only a lid lip. Build such a part as a separate,
  removable preview, show it side by side, and add it only on his answer (Step 189).

## Round 21, R69: lid roll

- **A smooth minimum used as a cap also lowers points already under it.** Fading the crest cap over a narrow band
  (|y| 22.6-23.4) cut a new shelf (band ripple 0.05 against 0.02); fading it over the full width (25.0-25.8) did not.
- **A simulator that skips missing data can pass a window the mesh cannot.** `nanmax` hid that Step 189's skin has no
  height at |y| 24 aft of x 69.5; the real build of a taper to x 70 gave NaN. Count missing samples before trusting a window.
- **Measure a skin with its overlays hidden.** The shut-line ribbon read as a false ripple (0.051 at x 54.75) in the
  skin-only grid; hide it for skin gates and gate it separately.
- **Count crossings per object pair.** Lowering the deck by 0.02 mm under the rear window's surround added 230 body-surround
  pairs that the total hid among about 4000 old ones; starting the change later there (x 52.5 inboard of |y| 16.5) removed them.
- **Levelling one edge moves the lines that meet it.** Lifting the lid's edge 0.16 mm at |y| 20.7 moved the shut line's turn
  0.10 mm off the photograph; measure the neighbours of a levelled edge before calling it done.
- **Lowering the surface just ahead of a rounded edge shortens the rounding.** Ten lanes' 25-65 degree arc fell to 0.27-0.29
  mm; an edge-local smooth floor (within 0.10 mm of the old top over x 68-69) restored all lanes (0.335 min).
- **Passing gates is not progress the owner can see.** After many sub-mm steps every numeric gate passed while the owner
  still saw separate humps on the quarters; compare each candidate with the photograph at the owner's views first, and size
  changes in centimetres of the real car.

## Round 21, R94: lamp return

- **Measure the backing before setting a surface or outline limit.** Direct rays at the original vertices showed
  that the straight target crossed the required seat at 614 of 1,806 points, by up to 0.229 mm. Repeat the
  outline check with the lens hidden: the body alone was 0.2192 mm beyond the photograph, so moving only the
  lens could not reach 0.10 mm. Record the body and lens contributions separately.
