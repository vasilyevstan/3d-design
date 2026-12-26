# Builder: lessons and code map

The builder's memory (the main session that implements the panel's final ruling, `car-experts/PROCESS.md`). Read it
first, every candidate; append to it at the end of every candidate. Keep entries short, numbered by pass,
and free of maker or model names and photo identifiers.

## Rules I follow

**Round 18 (these come first; see `car-experts/PROCESS.md`):** no invented shapes: every target comes from a named
photograph. The base is the round-16 closed study rebuilt by `build.py --shell-only`; improve it candidate by candidate,
never restart from scratch (R29). Implement the lead's final ruling exactly; a gate that cannot pass goes back to the
lead as a DISPUTE and is never weakened. The owner's word wins. The round-17 loft (`exterior.py`) and its protocol are
retired (history at `eeec5bb`).

**Do not add (P10, binding until the owner says otherwise):** headlamp wipers; logos, lettering, plates or badges; a fifth
colour; studs or slats below 0.45 mm; chunky lamp flutes (subtle real banding only, printable); a high wing; tow gear;
twin exhaust; generic 5-spoke wheels; roof seams or doubled shut lines; interior or hinges before Phase B; whole-body
restarts, global smoothing or global refits.

**Review packet:** `Antares/agents/tools/review.sh <out-dir> [blend]` (about 4 min) runs `compare.py views` (two-sided
outline at the four photo cameras, line map `ref/line_map.json`; dropped regions print NOT JUDGED), `zebra`, `glance`
(photo pairs plus the `ref/cameras/owner-*.json` owner views), the no-glass diagnostic and G-topology
(`tools/topology.py`: fresh STL export per object, `check_mesh` counts may not grow over `ref/topology_baseline.json`,
length 150.000 +- 0.001, each STL bound to the export by its sha256; `--controls` runs four negative controls). It fails
closed through `tools/packet_check.py`: new output folder, exit codes, views FAILs only from `ref/inherited_fails.json`,
every expected image, the blend unchanged, `packet.json` with the blend's sha256. Run it on the committed blend, never a
copy. The glance palette maps by material name only (the print colour is the slot's); an unknown material stops it.
The photographs stay out of the repository (`ref/photos/` or `$ANTARES_PHOTOS`); compare pairs are never committed.

1. `scripts/build.py` is the only source of truth. Back it up before editing, change one group at a time, rebuild and check after each.
2. Numbers, not eyes: probe the built blend at the instruction's stations and compare with the photograph's numbers.
3. A render is not proof. Matched camera, same grid, same reader for photograph and model, or it does not count.
4. A fix that creates a defect gets two bounded attempts, then it is reverted and reported as open.
5. Gates and the print floor in `car-experts/PROCESS.md` are not negotiable unless the final ruling names the item.
6. "Done" needs the gate output: `check_mesh` 0 defects, motion gate 0 / 0 / 0 / 0, probe within 0.3 mm.

## Repository and commands (run from the repository root)

- Build (about 6 s) writes `Antares/Antares.blend`, 30 files in `Antares/stl/`, `Antares/data/geometry.json`:
  `"$B" -b --factory-startup --python-exit-code 1 -P Antares/scripts/build.py`, with `B=/Applications/Blender.app/Contents/MacOS/Blender`.
- Mesh check: `python3 Antares/scripts/check_mesh.py` (open, multi-use, flipped, zero-area faces; expect 0 defects).
- Motion gate (a few minutes): `SAL_STEP=0.1 "$B" -b Antares/Antares.blend --python-exit-code 1 -P Antares/scripts/check_motion.py`.
  Pass is INTERSECTIONS 0, COMBINED 0, PAIR CONTACTS 0, CLOSED GAPS under 0.32 mm: 0. It writes `data/motion.json` before it raises.
  Pivots: bonnet (-35.67, 0, 27.54) opens +53 degrees; boot (51.03, 0, 28.15) opens -52 degrees (design units).
- Slice and review: `python3 Antares/scripts/slice.py vehicle`, then `python3 Antares/scripts/inspect_slice.py vehicle --review`.
- Renders for the owner: `Antares/scripts/render_views.py`; matched views: `agents/tools/render_wb_batch.py`.

## Coordinates and units

- The car faces -x. Right is +y, left is -y, z is up. `SIDES = ((-1, "L"), (1, "R"))`. Four colour groups (green, black, silver, wine red).
- The blend's objects are in **final mm**; the numbers in `build.py` are **design units**. With S = FIN = 1.02002 (`bake_scale()`):
  `x_final = S * x_design - 1.5018`, `y_final = S * y_design`, `z_final = S * z_design`. The car is exactly 150 mm long.
  Judges' and analytic's numbers are final mm: convert before editing code (divide differences by S).
- Print floor: print-in-place gap 0.40, landing 0.24, closed-gap gate 0.32 (0.20 for parts named "landing"), free walls at least 0.6,
  smallest feature about 0.4-0.5. Fixed parts of the same colour group may overlap (they fuse).

## Code map (search by name)

- Nose constants; tail constants (`lid_hw` is the boot lid half-width taper).
- Wing front corner: `wing_roll`, `wing_end`, `FWROWS` (extra rows at z 17.1-17.7 and 21.9-22.23), the `side(L+" front wing", ...)` call.
- Bonnet skin; boot lid; rolled rear quarter (exact radial normal in its station loop).
- Nose and lens block: `clear`, `LDROP`, `GAP`, `LTE`, `LT`, `ARC_YZ`, `LTF`, `LTL`, `LTLc`, and the `CLR` lambda with `ARCG`.
- `brow_grid` (the slab along the top of the wing beside the bonnet), lamp surround and landing bands, `bake_scale`.

## Void: the old "facts" about the nose (round 17)

Rounds 14-16 recorded a bonnet front edge that "climbs about 2.3 mm with the lens's inner arc" and station tables (lip top
21.45 ... 23.68). They came from medians of perspective-photo readings and are **void**. The owner: "there is no curve
between the headlamps", "it is not a viewing angle effect". The edge is one straight, level line from lamp to lamp. Do not
reuse any number from that table. The fuel flap is on the right side only (still true).

## Pitfalls learned

1. "Holes" and "crackle" seen in renders were near-clip z-fighting. Render at near-clip 0.01 and 1.0 before changing geometry.
2. `clear()` uses only the y-slope. Where the bonnet edge is steep in x (the S over the lens's inner arc) the real normal gap was
   smaller than designed (landing 0.16-0.2 instead of 0.24). `ARCG` fixes it; after any edge change probe the vertical gap between
   landing/surround and the bonnet skin underside along |y| 8.6-13.4 (landing at least 0.27 vertical, surround at least 0.44).
3. Boot lid against the C-pillar foot collided: fixed by the `lid_hw` taper. Rolled-quarter gaps: use the exact radial normal.
4. Wing-front corner (open, visible at close zoom): a blunt vertical tongue at the start of the brow slab; a ragged ledge with
   sliver spikes on the `L front wing` front column where `wing_end` steps forward about 3 mm over z 21.9-22.3 with `wing_roll`
   (radius 0.55) at its top; a hairline dark diagonal on the indicator in the top view. The brow slab alone is clean. Candidate
   fixes: make the forward step smooth and monotone, taper the brow tongue's start, cap the wing's front x at the brow's edge.
5. Accepted residuals unless an instruction says otherwise: 1.7 x 0.4 mm post-foot nub, no mirror housing on the mirror arms,
   tail deck up to 0.5 mm low at z 32 and above, lens plateau 0.15-0.2 low.
6. Blender MCP stalls (add-on on 127.0.0.1:9876): after about 15 minutes in the background the GUI Blender stopped serving the
   add-on's main-thread timer (0 % CPU, main thread parked in the window-surface redraw, every call timing out and then
   "Broken pipe"). Working diagnosis: macOS App Nap. Fix: `defaults write org.blenderfoundation.blender NSAppSleepDisabled -bool YES`
   (undo with `defaults delete org.blenderfoundation.blender NSAppSleepDisabled`), quit that Blender, and relaunch it with
   `open -n -a /Applications/Blender.app --stdout /tmp/blender_gui.log --stderr /tmp/blender_gui.log --args <repo>/Antares/Antares.blend --python <repo>/Antares/agents/tools/open_latest_view.py`.
   Check with `get_addon_status` and `look`; the first failing call had asked `get_scene_info` for `fields=["settings"]`, so keep
   to other fields. AppleScript cannot drive this Blender; use `open -a` to bring it forward. Never kill the MCP client
   processes you did not start. If the link is down, build and render headless and log it as a status line.
7. One Blender window (owner: "do not open a new blender app - reuse or close the previous one"). A publish step that
   ran `open -n -a Blender FILE` each time left a stack of Blender apps. Show a new file with `tools/show-blend.sh FILE`:
   it closes the open GUI window (headless `-b` runs keep going), opens exactly one, and checks it. From a non-GUI shell,
   `open -a` without `-n` does not hand the file to the running Blender (error -600, or a second copy).

## Lessons by pass

(append `- pass N: <what was tried>; <evidence>; <rule>`)

- pass 01 (blocked): unstamped judge images yielded contradictory advisory readings and four judges withheld votes; those readings cannot settle a plan. Have the conductor stamp the current matched packet and verify each receipt before counting votes or editing geometry.
- closed exterior 01: using the indicator rim to lay out the painted edge removed both tabs. Check the adjacent shoulder as well: a correct silhouette can hide a concentrated normal turn. A manifold check on each solid cannot detect coincident exposed faces between solids. At a speckled splice, trace the stable-clip pixels to both surfaces before treating them as holes.
- closed exterior 02: measure the end of each rear optical band from its own inboard jamb. Both independently visible tier breaks showed excess wrap; moving only one would have created a notch. Keep a common end line and inspect the body exposed behind it. For the front shoulder, check overlapping normal samples and physical sections; passing the sampled turn limit does not clear a visible splice.
- closed exterior 03 (front trial rejected): joining the wing into one mesh removed the splice walls and reduced the measured fold, but the new surface changed the existing crest farther aft. Before attempting another surface patch, preserve the crest polyline and the two adjacent rows of vertices that define its tangent. Judge the full transition under grazing light, not just the repaired stations.
- closed exterior 04 (lower painted return, trial rejected): removing the forward wall also hid part of the lamp jamb and produced two dark bands. Before fitting a smooth section through a paint-to-surround join, test whether the proposed slopes can meet the fixed surfaces on both the original and half-step ray grids. Keep the exposed paint, the contrasting surround and the visible horizontal break distinct; a continuous section through a single solid is not evidence of a correct boundary between parts.
- closed exterior 05 (fixed quarter-window rim, no build): two photographs establish a missing bright line, not its mounting section. Before extending trim, section both edges along the proposed path and identify what the tip would cover in the opposite view. Here a deeper reverse could reach the pillar at one station, but nearly 4 mm of the lower rail would still cross open window.
- closed exterior 06: a buried wing wall won the depth test against exterior paint. Label both sides of a suspected partition before cutting it. Removing only the opposed disks whose perimeter matched exactly shortened the dotted line without changing the crest or its corner normals. Report the dots above the cut separately; some faces there are exposed from another angle.
- closed exterior 07 (indicator relief, trial rejected): the relief stayed 0.412 mm from the physical bevel, yet grazing rays hit the far lens where they previously saw background. Check first-hit masks for both the facing and far lenses: the apparent outline follows the viewing tangent, not necessarily the bevel. Three cycles measured in the mesh, but none of 15 near-view sections resolved all three at the required contrast. Compare native trial and baseline images under both neutral and raking light to isolate what the relief actually makes visible.
- closed exterior 08 (lower wing seam): two hidden cap fragments chose the same interior diagonal between shared vertices, leaving four faces on one edge. Exclude a diagonal already used by the opposing fragment. Check true first-hit triangles and normals, then compare native outlier-threshold crossings at both clips: a changed 5×5 median can reclassify a neighbouring pixel whose RGB did not change. Three target dots cleared at the 1 mm clip, but the 0.01 mm comparison was not lossless. Adopted as a limited surface cleanup, not a likeness improvement.

## Round 16, region G (greenhouse rebuild)
- Measure clearance square to a slanted part, never along one axis. A divider leaning dx/dz -0.88 needs dx >= 0.533 for a 0.40 gap. Slab offsets are not 3D distances, so verify every fixed-to-moving pair with a vertex-to-BVH sweep (all door collections against all Fixed parts, z > 27.5) before shipping.
- belt_tuck pulls the moving door faces inboard near the belt. Fixed backers and the B-pillar must sit 0.4 inside the tucked face, not the nominal one. B-pillar rule: hi = -1.3 - belt_tuck - .35*(1-ease), lo = hi - .75.
- A running gap under an eave (roof to door header, 0.44) is a see-through slot from above and from the side. Back it with a fixed dark skirt hanging about 1.3 below the eave foot, rather than closing the gap.
- Narrowing the A-pillar opened a render hole beside the windscreen. Lowering the pillar (tried twice, reverted) broke the door-glass clearance (0.198). The fix that held was a fixed web 0.8-2.0 under each side seal. Run holes.py on every matched render: any slot ray can cross the empty cabin and exit at the tail.
- Duplicate x columns in a slab grid make zero-area faces. Overlapping fixed pieces need face offsets >= 0.15-0.2 to pass the near-coplanar check.
- `--shell-only` does not rewrite the STLs, so check_mesh is not a gate for the closed study; use the per-object defect check on the blend.

## Round 16, regions R, F, W
- A lens or cap that wraps onto a side must fade its outward lift to 0 over the wrap. Otherwise it reads as a bulge (x 67-68). Opus's rule: nothing pushes outward aft of x 60.
- `stitch_closed_wing` and `extend_closed_port` rely on the lens band's nz=11 topology. Build the low-res lens for `closed_return()`, then swap the dense mesh (bowls, flutes) into the same object afterwards (`dense` list + `swap_mesh`). Remove any temporary object from `groups` and from bpy.data.
- Where the bumper corner meets the wing, tuck the end wall (`tuck_wing_end`) instead of capping it. A cap leaves a notch at the stitch.
- To test for "no local minimum" along a lip or edge, compare rays at the same x; rays across x show the plan sweep, not a dip.
- `lathe()` with r=0 profile points plus a weld makes zero-area faces (96 per object). For closed discs and caps, use `solid()`: a closed lathe with centre-vertex fans.
- Moving ARC_Z shifts the rear-door cut step at x 36.839 (`rear_lo`) and opened a 0.16 door/quarter clearance. Keep the door-cut circle on its own fixed centre (9.8); only `arch_top` follows ARC_Z.
- A slab that sits under a swept bonnet edge (the cowl louvre) must follow the edge in plan (edge table + 0.45). A straight front came to 0.01 from the bonnet.
- Wheel sizes: measure them closed-loop on the clean side view, scaled by the wheelbase (1783 px = 89.05 mm, 20.02 px/mm). The visible silver lip reads about Ø14.0, the tyre about 19.4-19.7. Dispute any instruction that is more than 0.5 away from this with that receipt.

## Round 17: critical review (why rounds 1-16 failed where the 747 succeeded)

1. **The 747 had an official general-arrangement drawing and smooth lofts from a few guide curves.** The car had
   perspective photographs only, and proportions fitted to them: width +2.6 %, wheelbase +2.0 % against the factory figures.
2. **Judges measured perspective photographs** with 0.4-0.75 mm camera error, and the median turned noise into shapes:
   the "climbing" bonnet edge, the plan sweep-back (edge x -73.2 at the centre to -66.7 at |y| 22), the tail and quarter
   tables. The owner saw a straight, level edge.
3. **Cameras were fitted to the model under test** (circular), with no roll and a fixed focal length.
4. **Patchwork:** the bonnet was a skin + 9 ribs + lips + landings + rails, and every fix added a piece or a clamp. The
   result was lumps, folds (the deck at x 55), bulges (+0.32 at x 67) and a "crumpled" rear corner.
5. **Opening gaps and lips inside the closed exterior** showed as second lines and ledges the owner rejected.
6. **The rubric made a 10 impossible** ("list three differences; a 10 next to a named difference is void"). The panel
   debated 0.03 mm while the big shapes stayed wrong.
7. **The owner's words were paraphrased into shapes** (R4 "climbs with the lamp's arc"), and every agent then checked the
   paraphrase.
8. **Wrong variants nearly entered the reference pack:** a hatchback drawing, and the later generation with oval lamps.
   Check every reference for body (four-door sedan) and facelift.

Rules that follow: the five rules of the round-17 `PROTOCOL.md` (retired in round 18; history at `eeec5bb`).

## Round 17 Stage 1 (3d-designer): curve network + one lofted skin

1. **Check divider clip signs with a known reference point** before trusting a clipped curve.
2. **Invented sweeps contradict the evidence.** A plan sweep added "for character" pushed the skin off the daylight
   opening. Remove what no view shows.
3. **An x-shift plan deformation folds the skin at the ends.** Scale the sections along the plan rail instead.
4. **Smooth traces with odd-reflection padding**, which holds the end value and slope. Edge padding bends the ends.
5. **Use the MANIFOLD boolean solver with clean, closed cutters.** It is about 100x faster than EXACT: the whole build
   takes 7-8 s.
6. **One groove per physical line.** Split swept cutters at sharp turns (over 25 deg), run each piece past the corner
   by half the width, and give every cutter its own tiny width/depth offset. Otherwise coplanar walls leave zero-area
   slivers and non-manifold edges.
7. **Measure surface lines on the uncut skin.** Model lines for shut-type edges are the groove centrelines.
8. **Placeholder coordinates cause false gate failures.** Derive every y from the evidenced section, never a constant.
9. **Densify a sparse trace in the image (0.3 mm) before lifting it onto a curved surface.** Straight chords between
   corners cut through the skin.
10. **Lift camera traces by casting the locked camera's rays onto the skin.** Projecting along an axis destroys the
    camera constraint. Never move evidence points to "make an edge"; intersect the rays.
11. **Use the mirror plane as a stereo baseline.** Pair a near-side trace with the mirrored far-side trace in the same
    locked camera; their rays triangulate 3D without the skin. The pair gap measures the camera error.
    - It showed the lower-bumper fog lamps at x -70.3..-71.6, |y| 15.9-21.3 (gap 0.4-1.2). The skin-hit lift said
      -72.5..-74 at |y| 18.6-23.8.
    - So the lower bumper corners are about 2.5 mm too far forward (Stage 2).
12. **compare.py `views` uses the symmetric distance.** Partial traces, silhouettes vs centrelines and name/semantic
    mismatches fail even when ref->model is inside the residual. Read both directions and the semantics before
    "fixing" shape.
13. **Do not put in a lateral camera offset by hand.** YS = 0 makes the near-side lifts exact (grille and fog lamp
    0.0 px). Both +1.2 and -1.2 made every near-side face line fail, and neither fixed the far side.
14. **Lamp tops: correct the photo-front bank first, and take depth from the side.** After the bank correction (a
    rigid plate check fits 0.2–0.9 px against 10 px without it) the lamp tops sit at z ≈ 22.45 on the face, and the
    top rises ≈ 0.05 mm per mm outboard over |y| 15–22 on both lamps. The old 21.3–21.7 was the uncorrected near lamp.
    The inner end is one large round (r ≈ 4) that crosses the edge height at |y| ≈ 9.75. Take y_in and r_c only as the
    mean of both lamps on planes. One lamp on the candidate's own face feeds the model's shape back (one side swaps
    r 2.8 ↔ 5.3). Photo-front alone puts the face 1–1.5 mm ahead of the side frame; the side frame governs depth. The
    edge between the lamps stays straight and level.
15. **Test the bonnet edge directly.** Intersect the master-camera rays with the level plane z = Z_E.
    - Quadratic term 0.05 mm over |y| <= 10, straight-fit rms 0.04 mm: there is NO plan bow.
    - The lift is skewed (dx/dy -0.165), i.e. camera roll/yaw. A z error only shifts the line, it does not skew it.
16. **Compare like with like on the edge.** A photograph shows the bonnet's *visible lower boundary* (the lip bottom),
    not the skin's top; on a printable lip they differ by 0.9–1.5 mm. Read the model's edge as the lowest skin point at
    the front and prove it against the rendered mask before judging any photo-derived height.
    - On a leaning face a climbing lip recedes as it climbs; start the plan ease where the edge leaves the level, not
      at the lamp's inner end (L2.3: easing from the inner end held the lip forward and broke the face lean, 1.37).
17. **Zebra wiggles on near-flat panels were not trace noise.** Raising the centreline smoothing sigma from 0.8 to 2-3
    left them unchanged. A sigma of 3 on the bonnet broke the bonnet-nose curvature (centreline max 0.53). A sigma of 3
    on the shoulder broke the boot-edge grooves (non-manifold).
    - Smoothing changes must be checked against the curves gate and the mesh gate, not only by eye.
    - Final values: bonnet 2.0, cabin 2.0, deck 0.8, shoulder 1.5.
18. **A plain loft rounds the tail into a cushion** (owner remark R17). The rear needs a defined boot-lid edge /
    rear-panel break and a crisp tail-lamp corner, sourced from the rear photo. It is the first Stage 2 item.
19. **A grazing camera ray is a weak x source.** The lamp outer end from the master 3/4 lands at x -66.2..-68.7. The
    side photo puts it at -63.7. Forcing x -63.7 onto the master rays gives |y| 25.0-25.3, which is inside the body.
    - The master (locked, 0.28 mm) wins, and the conflict is reported rather than averaged.
20. **Gates must aggregate exit status, and every judged window needs its own injected control** (L2.4 crown).
    - A packet read gate results from the reports by hand, so a failing row could be listed as PASS. Run every gate
      through one runner that records each row's exit code and fails on any row that is not explicitly expected to
      fail (`gates2.sh`: `status.tsv`, `EXPECT`). An expected failure that passes is also a packet failure.
    - A window that is shortened until the reading passes hides its end: the crown read 0.147 over -63..-44 and 0.313
      at -66. Judge the transition (convex, capped) and the roll (monotone) as their own rows, and print the
      full-window reading as a recorded row.
    - A 0.2 mm bump inside the mid-crown passed the lump gate (0.18-0.21 < kappa). Inject a bump control at several
      places in each judged window; a control that does not FAIL shows a blind spot, which is either closed by
      another gate (the mid-crown surf box) or labelled.
    - Run the controls as inverted rows that pass only when the control run exits 1 and its report lists failing rows,
      so a crash never counts as a control FAIL.
21. **Measure sections and depths where the geometry really is** (c2 L2.5 face gates).
    - A cut plane exactly through a vertex column drops the triangle edges that lie in it: the grille bars carry a
      vertex column at y = 0 and that station returned no section. Nudge zero distances (1e-12) and require every
      station to return a section.
    - On a leaning face compare at the same height: the grille pocket read 0.18–0.25 shallow because the bar's min x
      and the grille hit were taken at different z on a nose that leans ~0.65 x per z. Fit the bar front at the opening's
      height (BVH probe: 0.458 against the gate's 0.457).
22. **A face lean moves plan windows.** The lamp band leans along the inboard plan normal, so a term placed at plan |y|
    lands 1.0–1.4 further inboard at the finished top. Place windows in the frame the gate reads, and say which.
23. **Bevel a concave V only if it is wider than the tool.** The surround top dropped 0.65 just before the lens's inner
    climb, a concave corner tighter than the bevel radius, so the evaluated bevel folded over itself (20 overlap pairs,
    14 crossings). Keeping that row crisp restored 5 / 0. Run the self-intersection check on the evaluated mesh: the base
    mesh was clean.
24. **Attribute a dependent change by reversing it.** A lamp-top formula also moved the wing front top. A build with only
    that formula reverted gave the wing bit-identical to the previous candidate in every hashed field, which proves the
    whole wing change comes from it and from nothing else.
25. **Compare sites across blends on a fixed grid, and re-run every control at the close.**
    - Grids anchored at each blend's own minimum sample different x, and a receipt reported a new headlamp show-through
      of 0.079 where the fixed grid measures 0.0161, at one rim site that replaces two old ones. Anchor sample grids at
      fixed multiples of the step; record every site, not only per-part maxima. A nearest-normal penetration depth is
      meaningless on thin shells; measure what shows (top-down: the part's top above the skin).
    - Earlier items move the geometry under recorded controls: the YCS "+1.5 ease" control has passed wrongly since L2.4.
      A control that no longer fails is recorded OPEN, never counted as coverage.
26. **A waiver by name is fail-open** (c2 validation, challenger C01/C02/C11).
    - packet_check accepted the two X_IN rows by name: the same names at +1.11 instead of +0.61, a removed row, exit 0
      with failing rows, or a report from another blend all passed. Bind every accepted failure to its measured value
      (`deferrals` with `max`), the report to the blend sha, the failing list to the measured checks, and the exit code
      to the failing list. Deferrals live apart from the frozen inherited list, which a candidate never grows.
    - "File exists" is not evidence: a zero-byte image passed. Decode every expected image.
    - A row marked "recorded" with `pass: True` hard-coded passed with all 1,008 compared records deleted. A comparison
      that matters is asserted, with its expected count.
    - Run each hardening's controls on clones of the real packet (`cp -c`), one mutation each, and expect exit 1.

## Stage 1.1 (plain body rework), 3d-designer
- Aperture cutters must reach the glass base line. A glass slab that stops short of the aperture end leaves an uncut lip
  that looks like a fin at the cowl and at the rear-screen base. Threshold G > H + 0.1, not + 0.5.
- Where no camera sees a width, use ratios from the rear photo (backlight / cabin 0.95-0.97), not absolute widths.
- Lifting a silhouette bottom from a high camera: the visible lower edge is the near lower edge (|y| ~ 25), not y = 0.
- Plan rails need non-zero width at their ends. A zero point at the nose collapsed the end ring and made the mesh
  non-manifold. Filter |y| > 1 before the pchip.
- Near-lamp and far-lamp traces in the same 3/4 photo can disagree by ~1.4 mm at the lamp inner top. Keep any blend
  between them narrow (|y| 9.3-10.6); a wide blend moved the near lamp off its trace (0.00 -> 0.70 mm).
- A sharp z-band in a lofted ring (valance step 1 mm high) needs >= 3 ring rows inside the band at every station.
  With 1-2 rows, zebra showed a crenellated step: NB 16 -> 32, band 1.6 mm.
- Closure links that no photo shows (door loops closed for printing) are separate curves with their own source note.
  Mixed into a traced line, they fail the symmetric view check (model-to-trace) for the traced line.
- Boolean crossings within ~0.1 um of a skin vertex leave collinear needle triangles. Merge at 2e-4 and collapse the
  shortest edge of zero-area faces after the boolean; the surface does not change.
- Live Blender: `wm.open_mainfile` through the MCP add-on drops the connection; the add-on may then answer from
  another Blender session. Check `bpy.data.filepath` before anything else and do not act on a session that is not yours.

## Owner verdict on Stage 1.1 (R25, R26, R27), conductor
- **Millimetre agreement is not likeness.** The plain body passed most outline gates and three analysts scored it 5-7;
  the owner scored it -5. A body without lamps, grille, bumper trim, real wheels and side trim reads as a blob, whatever
  its outline. Likeness is scored only on glance pairs (photo beside a palette render, same crop) with the glance
  checklist and its caps; the owner's last number anchors every score.
- **A one-sided compare hides model excess.** Trace -> model distances never see geometry that sticks out beyond the
  photo. In the matched side photo the nose and tail ran ~1-1.3 mm beyond the outline and the roof and deck sat high,
  and an analyst explained it as camera shrink. The outline is now compared two-sided; only the camera residual is an
  allowance.
- **Judges are calibrated on the owner's rejections.** Before scoring, every judge and analyst context names the
  problems on the owner's rejected screenshots, blind (`CALIBRATION.md`, retired in round 18). A context that cannot see them does not score.
- **Detail is not deferred.** The face, wheels and trim are what a person recognises first; they are built with the body
  shape, not after it.
- **The side view is a shape, not only a length.** Overall length and wheel positions matched the factory figures
  (length / wheelbase 1.727 against 1.718) while the ends were wrong: a wedge nose and a cushion tail where the car has a
  tall blunt face and a crisp vertical tail. Check the shape of the ends in the side photo, not just the extremes.
- **A judge that has never been tested against the owner is not a judge.** On the owner's rejected screenshots, the first
  blind brief failed all six contexts: some scored a -5 body at 5-7, others missed the drooping bonnet edge. A line check
  (every main line: straight or curved, level or drooping) and the owner's -5 anchor fixed both; two model families
  that still failed were replaced.

## Stage 2a (designer): face, wheels, ends
- A ray cast that starts inside the body hits the inner wall, so every placed face part landed at the wrong end of the car. Start ray origins outside the whole 150 mm body (e.g. -200 along the ray), never at a local offset.
- A convex clip used as an inset chops a non-convex outline: the headlamp lens kept only a 1.4 mm sliver. Inset non-convex outlines along smoothed vertex normals; keep the convex clip only for convex apertures.
- A global `remove_doubles` after the booleans made four non-manifold edges at a groove junction. Weld only the vertices of zero-area faces, and only when there are any. Print the counts before and after.
- MANIFOLD booleans leave empty and cutter material slots on the target. End the build with a palette pass: one material per body, all faces index 0.
- A pipeline step chained with `&&` under `set -e` failed silently (PchipInterpolator rejects repeated x), and the build ran on stale curves for a whole loop. Give each step its own line so `set -e` stops the run. Make tables strictly increasing before pchip.
- compare.py `views` needs `pts` on every curves.json top-level entry, and every model line named in the review line map (e.g. `bumper_rear_top_cut` as a line-only outline).
- A cabin cavity offset along the local gradient (t - WALL*sqrt(1+|grad|^2)) under-cuts convex corners. The cant-rail corner came out 0.54-0.67 thick for a 0.9 design wall, and raising WALL to 1.25 only reached 0.63-0.68. Use a true offset in each section (erode the heightfield with a disc of radius WALL): the B-pillar top and divider are now 1.0, and the groove web 0.78.
- When two locked cameras pull the same coordinate opposite ways (roof: side camera says 1.1-1.4 too high, master front 3/4 says 1.6-1.8 too low at the far rail), stop moving it and report the conflict. The master's roof trace includes the raised sunroof panel, which the model does not have.
- Moving the headlamp side end 1.5 rearward to suit the side photo cleared the side photo (1.55 -> 0.68) but broke the near lamp in the master (0.00 -> 0.73), and the side photo is believed stretched 1-2 % horizontally near the ends. It was reverted (master wins) and reported.
