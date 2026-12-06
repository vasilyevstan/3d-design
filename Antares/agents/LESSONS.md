# 3d-designer: lessons and code map

The designer's memory. Read it first, every pass; append to it at the end of every pass. Keep entries short, numbered by pass,
and free of maker or model names and photo identifiers.

## Rules I follow

1. `scripts/build.py` is the only source of truth. Back it up before editing, change one group at a time, rebuild and check after each.
2. Numbers, not eyes: probe the built blend at the instruction's stations and compare with the photograph's numbers.
3. A render is not proof. Matched camera, same grid, same reader for photograph and model, or it does not count.
4. A fix that creates a defect gets two bounded attempts, then it is reverted and reported as open.
5. Guards and print floor from `PROTOCOL.md` are not negotiable unless an instruction names the item.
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

## Facts measured on the real car (final mm; lip top = the bonnet's visible front edge; dark shut line = lip top - 0.65)

- The dark shut line is flat (about z 20.8) across the grille, then climbs about 2.3 mm over |y| 8.5-12.5 with the lens's rounded
  inner corner, then is flat over the lamp. The edge is not an arch and not a bowl.
- Lip top z at |y| 0 / 8 / 9 / 10 / 11 / 12 / 13 / 16 / 20 = 21.45 / 21.48 / 21.85 / 22.65 / 23.25 / 23.6 / 23.65 / 23.68 / 23.65.
- The lens's inner end is an inclined, rounded arc, about 1.2 mm further inboard than a vertical wall:
  |y| (z) = 8.9 (19.6), 9.0 (20.0), 9.2 (20.4), 9.45 (20.8), 9.75 (21.2), 10.2 (21.6), 10.8 (22.0), 11.5 (22.4); plateau by |y| about 12.3.
- Grille half-width about 8.55; black surround about 0.43. The fuel flap is on the right side only.
- Best-fit camera for the reference nose view: elevation about 5 degrees, distance 330 mm, rms 0.75 mm (3 degrees was wrong).
- These numbers were applied and the owner still says the bonnet is wrong: treat them as hypotheses and re-measure.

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
