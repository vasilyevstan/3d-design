# Aircraft lessons

These lessons come from earlier aircraft. Each one cost at least one candidate. Add new lessons at the end of the matching section, with the
model, the candidate and the evidence.

## Shape
- **Fit every view, not one.** The 747 nose matched in plan (c20) and was still wrong in side profile. The owner saw the curve at
  once (c21, "not a correct curve of the nose"). Profile the crown, chin, half-breadth and section at each station against the
  manufacturer's side, front and plan views, together.
- **Size a captive pivot from the outside in.** On the 747 c22 trial both head radii exceeded the eye throat radius by
  at least 0.163 mm in the slice, but the eye was 3.02 mm across beside 3.31 mm tyres. Check the visible envelope and sweep the
  actual brake flares with the bogie: the forward flare hit the shoulder at 33.86° instead of the intended 50°.
- **Register the glazing to the corrected skin.** Hold each windscreen pane's corner stations (x) from side photographs and take |y| from the
  skin at that station, so that a narrower nose does not push the panes off the surface (747 c20 P5 ruling).
- **The cockpit must not read as a face.** Separate panes plus a dark "mouth" read as a cartoon. Make the anti-glare and glazing one
  dark shape that abuts the panes, as on the real aircraft (747 c16).
- **The livery changes the perceived shape.** A band edge that converges at the nose tip or steps at a seam reads as a shape error.
  Keep band edges level to the station where the real cheat line turns (747 c15).
- **Hump and upper deck.** Check the hump crown height above the main crown against the manufacturer's data. A 1.5 mm excess at
  1:353 was obvious (747 c16).
- **Tail cone and APU.** A flat pipe face reads as a toy. Taper to a short, real nozzle (747 c20).
- **Engines.** Model the fan as an integral disc with relief ribs and a spinner, anchored to the lip. Never print a loose fan.
- **Separate the projected pose from joint travel.** On the A380 the approach photo showed different wing and body bogie angles. Using the
  wing stop for both missed the body angle by 7.16°. Register the camera on the airframe with held-out landmarks, then project the actual
  hubs at the CAD stop and at first contact in the slice. A short strut highlight is not a precision stop datum.
- **Measure exposed hardware, not just the bore.** The A380 Run 39 bearing caps were 78% wider than the tyre pair and hid the rim.
  Compare the complete installed leg including keepers and links. Mark door-obscured rows as unknown instead of tracing the door as a strut.
- **Spin the visible hub about the shaft.** The A380 Run 165 main recess passed static diameter checks, but its centre
  moved 0.36 mm over half a turn. Compare 0°, 90° and 180° at fixed scale without recentering each crop.
- **Take recess depths from each printed rim.** The A380 Run 171 main wheels appeared to clear 1.55 mm from
  the CAD plane but measured 1.545–1.547 mm from the actual face. Exclude the curved shoulder and measure
  centring at the first closed contour, separately from width at a fixed depth.
- **Exclude hidden outlines before fitting, not just when scoring.** In the first A380 C3 build the side drawing's
  engine outline pulled the belly down 1.64 mm at X62.30. The mesh matched the faulty spline and the single BF1
  check still passed. Vary the hidden drawing samples: the fitted body must not move. Check extrema between landmarks.
- **Check the whole skin at several spacings.** On the A380, three crown turns below 0.4° coexisted with a 12.3°
  nose-flank crease. Compare the same longitudinal and transverse runs on both halves, keeping intentional cuts
  separate. Check the ruler on a known arc: an edge's length is not the distance over which its two faces turn.
- **Compare the same surface.** At X47/Y4 the A380 fairing alone predicted Z10.86 but the actual pressure body
  was at Z6.91. Test the joined envelope through the transition; do not clamp an out-of-range ellipse to its rim.
  A fair curve can have a necessary inflection. Look for extra reversals against the measured end positions and slopes.
- **Check across each patch as well as along it.** Fitting the A380 belly one row at a time reduced longitudinal
  excess turn from 19.29° to 11.63° but increased the transverse turn at X54.05/Y3 from 1.17° to 6.18°.
  Classify hits at cutouts in the cutter's frame: rays through the stand socket measure its roof and wall, not the skin.
- **Locate the defect in the actual assembly.** Cast rays through the suspect pixels before blaming nearby mesh
  failures. The A380 cockpit shadow was on the right; both new intersections were on the left. At an inlay rim,
  identify the exposed neighbour by cancelling only exact reverse pairs across colours. Keep the individual
  meshes' topology checks: a valid exterior angle cannot prove a valid joint.
- **An approach photo is the gear-down reference.** A real A380 lifting off has the body-gear bogie close to level. The N7 attitude
  (5° nose-up, wing gear +14°, body gear +5° to the world) came from a calibrated photo datum, not from a remembered "take-off" pose.
- **Read the gear attitude off camera-solved photographs of the type in that pose.** A380 N10/N11 hung the main bogies rear-low at
  −11.2° on the strength of two photographs: one aircraft was still rolling, the other frame was blurred. The owner doubted it. The
  critic camera-solved take-off photographs (D-AIMA, A6-EOC): wing bogies +4.7° to +11.8° front-low, body bogies −2.4° to +0.6° (projected image-plane axle-line angles, not world-frame hang angles).
  N12 reversed the pads. Before ruling an attitude, solve at least two sharp photographs of the same type at the same pose, and
  report each bogie separately: wing and body gears differ.
- **Compare gear at the tyre plane, the seat and the projected skin separately.** On the 747 C31c the nose and wing
  units both look about 27 mm tall loose. The nose hides 9.17 mm above the chamfer start (3.28 mm of recessed
  shoulder plus 5.90 mm of key); the wing key is only 3.21 mm. Check actual mating faces, not a variable named `SEAT`.
  Check the parked clearance table against the loaded model and the lift-off photos against the unloaded model.
  Shortening a leg cannot lower the wing if the other wheels already support the aircraft.

## Printing (Bambu P2S, 0.4 mm nozzle, AMS)
- Walls and rods must be ≥ 0.45 mm in the print orientation, and engraving ≥ 0.3 mm wide and deep. Thinner features vanish in slicing.
- A bridge or rib must be anchored at both ends, with a measured bead overlap on the layer below (747 c20: 96/96 rib ends anchored).
- The Arachne "negative extrusion width" crash on fine gear came from overhang walls. Fix it with `detect_overhang_wall=0` per object (747 c19).
- Bambu CLI 3MFs need object-level extruder and print settings. With volume-only settings, the file reloads with wrong colours or ignores the supports
  (see `Margaret/scripts/patch3mf.py`).
- Keep the caps explicit: time, grams, colour transitions per plate, stand mass. Count colour transitions; they cost time and purge.
- The **fixed** 747 c21 gear prints on its side with build-plate-only supports and 100% infill. Each unit includes tyres, hubs, brakes and door.
  A single tyre is never a print of its own. For rolling gear, prove the rotating pairs and their retention in the actual print orientation.
- **Check the entire exterior after an internal infill change.** On the A380, a 65% modifier starting at FS 27.5 changed the
  outer wall at FS 3.046 by 0.083 mm. Identical meshes and tool changes were not enough. Compare layer, tool, feature, flow
  and seams against an unchanged repeat. At a short reversal match the directed endpoints, not just the nearest midpoint.
- **Keep slicer variation local.** Unchanged A380 Run 85 repeats produced 13 and 14 nose runs. Match geometry and flow to the
  same reference locally; never let a noisy nose relax a tail check. Compare active archived settings to active settings,
  not to the input project: Bambu changed prime volumes on export. Check the actual preceding course for combined infill.
- **Weld before and after export.** Run 85's 48 four-valent edges per half were present on welding the native vertices.
  The lip and the cut began at the same station. Give the lip a real root, not an epsilon offset or a duplicate-vertex purge.
- **Subtract only from stock that exists.** The A380 Run 115b negative cutter did not create the proposed 0.48 mm jacket
  where the original receiver was already hollow. Measure surviving parent stock, not just the cutter's offset.
- **Check remote seams and new bridges separately.** Adding an A380 socket negative moved a white seam 107 mm with
  byte-identical positive volumes. Even painting all 4,271 starts left a zero-backed bridge. Match moves to the original
  deposits, not just feature counts. A missing old bridge can conceal an unrelated new one.
- **Match the archived plate index, not list order.** An A380 plate-2-only export retains index 2 at position zero.
  Require one matching metadata entry before assigning object labels, slot masses or debits.
- **Undo the whole print transform.** The A380 F4 positive leg printed with bed Z along installed X. Subtracting
  translation alone turned 0.249 mm² of material into an empty wheel-side section. Compare the projected beads
  against a cut of the independently transformed solid on both sides, including rotated parts.
- **Read warnings even after a successful slice.** The A380 Run 146d retainer was connected at the end but
  began at Z 0.32, not 0.20. Check the first real extrusion and every island against its own previous layer.
  A CAD foot, a stationary prime or stock two layers down cannot support an isolated start.
- **Check the corners at actual speed.** A380 Run 147 tyre islands had over 59% backing, yet a curved road
  had none near its end. Measure width overlap along the turn, feed and fan. Conversely the first axle bridge
  was tagged as an outer wall: identify spans geometrically and check both feet.
- **Measure the break section, not the drawn neck.** The A380 Run 156 support control deposited at least
  0.201 mm² through a nominal 0.096 mm² neck. Compare real load-bearing sections on both sides of the break.
  A post with an air gap cannot launch an unsupported part. Check missing CAD islands separately from floating roads.
- **Check whether a local speed setting actually acts locally.** On the A380 Run 156 wing plate, changing
  the tyre's first-layer setting from 25 to 10 mm/s survived reopening but left the same F2701. Changing
  the tyre footprint also altered the untouched truck. Compare the complete emitted paths, including feed.
- **Prove that a height range changes its intended roads.** In the A380 wheel trials, Studio needed an
  explicit layer height in each range and the one-based object order, not the mesh ID. The Classic wall
  generator survived as range metadata but left the G-code byte-identical. Check the output before tuning it.
- **Measure every repeated part after slicing.** Two A380 wheelsets in one object had the right mask roles
  and transforms, but only one got the cut. One object per axle pair with its own masks cut both.
  Check every tread edge, not a representative wheel or a project setting.
- **Check the start and the edge, not just projected contact.** A round extrusion end suggested 0.308 mm of
  axle backing where only 0.005 mm of the starting centreline was supported. Measure the full edge step
  against the immediately preceding layer. At a planned air gap, touching faces can bond at zero common volume.
- **Compare layer grids in the assembled pose.** The A380 inverted nose leg and upright wheel had a half-layer
  mismatch: the two nearest axle seats were 0.060 mm early and 0.060 mm late. Check the split height and
  the wall around its key before changing the bore. For breakaway supports, follow every layer from bed to
  head, then check the retained tips on the actual deposits, not a fresh slice with the supports deleted.
- **Trace a gap in three dimensions.** Eight apparent closed loops per A380 Run 165 wheel pair opened onto
  the bed. Check both end faces and follow connected empty space through adjacent layers. After bridge sag,
  count all openings again: the main hub passed its central diameter check while a second hole appeared.
- **Distinguish a short stroke from a turn.** On the A380 Run 168 replay all 48 exposed tread gaps were at
  free ends, but 1,511 main-wheel gaps were at inner turns between outer walls. Compare mirrored sections
  before changing the profile: the opposite nose tyre covered all four gaps at essentially the same CAD width.
- **Prove support by material and contact.** Two presets with one mapped slot issued no second-tool paths
  on A380 Run 170. After mapping both slots, the interface backed three starts but ordinary PLA still touched
  the leg elsewhere. Check each contact, withdrawal and residue, not just the material name or warning count.
- **A one-layer miss need not be a layer error.** The A380 Run 170 leg and Run 166 axle had matching seat
  heights, but 0.00053 mm of lateral interference stopped travel 0.120 mm early. Check the first overlapping
  pair of deposited sections before shifting a seat. Measure the clearance over the whole slab, not its midpoint.
- **Mesh symmetry does not guarantee toolpath symmetry.** The A380 Run 172 tyres matched under a half-turn,
  including vertex order. All 28 layers still differed away from their seams. Compare both deposited sides.
- **Check precision in the frame that owns the surface.** On the A380 Run 175 nose, converting the uncut
  hull to bed-coordinate float32 alone moved the right cheek by up to 0.00000587 mm. Check the native
  surface in its local frame and independently verify placement, exported topology and sliced coverage.
  Check the signed area of every neighbouring triangle, too. In Run 180 a vertex moved less than the
  allowed distance but crossed the opposite edge of a much thinner triangle and reversed its winding.
  If four faces still meet at an edge, section the two original solids on both sides. In Run 182 each
  solid alone had two faces there. Locally they touched only along a line; float32 hid the adjacent gaps.
- **Re-slice a changed bearing before trusting a rolling prediction.** Clipping the old A380 paths predicted
  0.19151 mm of rise. The Run 177 slice widened the seat and gave 0.20346–0.20355 mm with the same axle.
  Re-seat at every angle using the new paths; a good contact patch at rest can hide the error.

- **Back a floating start with a feature the nozzle can draw.** A Ø0.5 pin under the A380 spinner deposited intermittently
  and created new isolated starts. A Ø0.8 snip-off pin from the bed printed continuously. Tree supports did not reach the
  spinner tips or the canoe tail (12 starts remained), and they would have marked the visible wing. A local ramp or pin is cheaper.
- **Put hidden backing in a colour already printing on those layers.** In charcoal, the A380 engine core backing cost 26 extra
  colour changes and 10.6 g of purge; in alloy, 15 changes and 4.2 g. In the white nacelle colour it cost nothing and saved 0.9 g.
- **At 1:350 a moving gear is below what the nozzle can make.** The owner's 747 C25 print failed: too small, too fragile and not
  moving. It had 0.008 mm pivot clearance per side, single-road eyes and about 0.05 mm² of bond per layer. Before ruling any joint,
  multiply the true-scale part by the 0.4 mm bead. If a strut is only 1–2 beads wide, use a one-piece fixed unit with chunkier struts
  and keep realistic tyre size and track (747 C27).
- **Build swept cutters from convex hulls, then gate the saved file.** For the A380 N2 nose bay, unions of gear and door copies
  at 1° steps gave meshes of up to 4.8M triangles that crossed themselves: 129k and 213k crossings in the door cutters. Every
  body cut with them inherited about 10k crossings and could not be exported. `simplify()` does not repair a crossing mesh, and
  above 1e-4 it creates new crossings. Hulls of consecutive poses, growth with a hull of the piece and an icosphere, an exact
  union and then simplify(1e-4) gave 174k valid triangles. Run `topo` (crossings, bowties, zero faces) on the saved file: one
  cutter that passed in memory showed 18 crossings after its float32 save.
- **Float32 packing can break a valid body where cut surfaces nearly touch.** The A380 fair-08 body had 0 crossings natively and 131
  on the 2⁻¹⁶ mm export grid, all where the two nose-bay openings meet. Collapse only the short edges of faces that flip or cross,
  with bounded travel inside the cut region, and pack again. Accept any residue only as a ruled micro-fold box (here 3 × 8 × 19 µm,
  cap 0.05 mm) with a negative control, and carry the same allowance into the reopened-3MF audit.
- **Ship the gated slice, not a re-slice.** Studio 02.09.01.70 gave different results from identical A380 P1 inputs: one T65535
  export error, then a 0.26 mm² miss at layer 14. Gate one slice and ship those bytes. For printing, pack all plates into an
  object-less `.gcode.3mf` (`c3_sliced.py`); Studio shows it as sliced and does not re-slice it. "Retry until it passes" is not a gate.
- **Engraved lines: print a coupon first, then gate both packed wings.** The A380 N3 lines (0.40 × 0.35 mm) passed on a single right
  wing but closed to 0.207 mm on the packed left wing at the hinge. A mirror or single-wing trial cannot qualify the other wing.
  Gate the lines in the packed plate G-code, mapping each wing into one stencil frame (left: X+112, 168−Y, Z).
- **A one-piece upright body costs colour changes, not fin strength.** The upright 747 fin has no thin neck; the C26 holes came from a
  separate fin printed on its leading edge. C29's one-piece plate 1 measured 15:57 / 236.65 g / 460 changes, against 10:51 / 147 g /
  248 for the C28 halves, because every fin layer carries three colours. Slice the real plate first, before any other work.
- **Prove a slicer setting took effect.** In a height range, Bambu ignored min bead width (byte-identical G-code) and the 0.65 mm
  socket support blockers. Compare the G-code bytes or measure the roads after every settings fix.
- **Archived print bytes sliced on a stand-in shape do not transfer.** The 747 C31 P3 recipe had been archived on scaled C30
  surrogate meshes. On the real C31 wing the engine-key mortise roofs sat lower, and the curl gate failed there. Re-slice on the
  shipped meshes and re-run every plate gate before packing.
- **A Bambu support enforcer supports the whole overhang island it touches.** In normal(manual) mode, none of the C31 P3 support
  lay inside the 8–11 mm² enforcer. It spread under the leading edge and into the key socket. Confine it with a blocker, or accept a
  bounded residual.
- **Gap windows scale with the layer height.** The 0.21 mm backing window came from the 0.20 mm grid and failed every one-layer gap
  at 0.24 mm. Rule it as max(0.21, h + 0.01), with controls showing a one-layer gap passes and a two-layer gap fails.
- **A free print-in-place pivot needs more than two separate meshes.** On the 747 upright trial 0.34 mm in CAD became
  0.20 mm between deposited roads. Reconstruct the closed eye, pin and removable support from those roads. At level,
  the body pin could drop 0.48 mm before a stepped corner touched, not the 0.64 mm suggested by the bounding boxes.
  Find first contact again at each angle and offset. A loose release test does not establish load capacity or gravity travel.
- **Never blanket-block support over overhanging wings.** On the 747 (C34), the fore-body blocker left the inner wings
  sagging despite visible trees at the roots. Check down-facing surfaces against the packed G-code with a sag screen
  calibrated to the print: a 4 mm run more than 1.5 mm from backing, unless straight and anchored at both ends.
  Opening the blocker and supporting the socket rims cut failing courses from ten per wing to zero.
- **Digital support gates are not finish tests.** The 747 C33 showed sagging wing strands. C34 passed the sag
  screen, yet the owner saw ribbed wing undersides and belly ridges. Only 27% of the wing underside had nearby
  interface, with 0.24 mm of air.
  Put large visible surfaces on the bed or print them vertically. Prove the finish with a short coupon before a
  long print. On C35 the root-down right wing is a real part; the belly coupon tests only the section it includes.
- **A brim in the preview does not prove stability.** On the 747 C35, the sliced wing's centre of gravity fell
  9.41–9.42 mm outside the bare root footprint. The nominal 10 mm brim stopped 0.222 mm short of the root.
  Check the deposited gap before crediting a brim. Verify root adhesion, tip sway and clean removal on the first
  wing before printing its mirror.
- **Check every first-skin road, not just the worst one.** On the 747 C36, a keel cap
  backed a 102.64 mm curve but displaced native support under another 174.83 mm. Compare
  each exposed interval at the same XY against the old slice, using each move's own width
  and height. One width per chain falsely added 0.409 mm at Z13.46. Check the gap at the
  actual skin, not just the projected strip. A coupon must match the parent's occupied
  heights: the tailcone sample kept its profile but missed 97 of 100 levels. Inspect that
  surface on the parent instead. Neither digital backing nor brim contact proves finish.
- **Put a shallow belly on top and use the actual part as the proof when a crop changes
  its support.** The 747 C36 print showed open strands where the path check found 102.64 mm
  over air. C37 split the fore body at the colour line, with both cut faces on the bed.
  The crop cut through a fairing and introduced a 26.42 mm fault. The white part itself
  takes 2:01:43. Photograph it in raking light before spending five hours on the upper half.
  Use the aft socket to align both pieces and check both cheeks, including the nose, before glue.
- **Measure skin from the highest deposit, not a slicer label.** At X234.59 on the 747 C37,
  two roads sat above a “top surface” move. Counting down from that move understated the
  solid thickness by 0.16 mm. Use local bead widths and stop at the first missing solid
  layer. Disclose thin spots separately: nine solid layers at X142 still need a print check.
- **Compare wall speeds when sharing a plate.** On the 747 C38, two wings shared the
  minimum layer time. Doubling it from 4 to 8 s still put 26 layers per wing over the
  1.05× median limit. At 10 s neither wing exceeded its single-plate speed above the tails.
  Check brim contact against the original with the same method: reordering one corner
  changed contact by 2 µm without changing the root. Keep an absolute floor and test a
  deleted road. Neither the speed check nor the contact calculation proves stability.

## Gates
- **Measure continuous extrusion across slicer labels.** On the 747 C37 the nozzle kept
  extruding through an Outer wall → Overhang wall change. Splitting there hid a 7.997 mm
  unsupported span under the nose even though every move was counted. Join moves in the
  same family before filtering by length or subtracting backing. Travel, retraction, a Z
  change or an XY discontinuity break the road; comments and feed changes do not. Replay
  with labels inserted and removed. Check the actual layer heights too: Studio kept the
  profile in the project but printed the old second layer in the first trial.
- **Moving a symmetric key off-centre does not make it one-way.** The 747 C31b seam key was first offset 1.5 mm sideways. Its
  octagon is symmetric under a 180° roll, so the rolled half still went in 18.8 mm when it was also shifted 3 mm. Prove a one-way
  key with a roll sweep that lets the part translate freely, report a certified bound between the samples, and check between the
  stations too. Then make the section itself asymmetric: the C31b key has a 12 mm flat top and a pointed underside, and rolled
  180° it stays at least 1.06 mm out at every roll from 20° to 340°.
- **A clearance band on the flats is not a fit check.** The C31b deposited key row measured only the vertical flats, and the CAD
  row sampled vertex x ± 0.002, so a bead on the lower flank, the pocket roof or floor, or a prism apex between the samples would
  have passed. Check the whole section at every station: no common bead material, and the male inside the receiver's void. Also
  section at each exact vertex x and one-sided at ± 1e-4, and give each region a control that must fail. Never move a station
  plane off a vertex: a 1e-5 shift hid a 0.0003 mm prism that intruded to 0.076. Measure the on-plane vertices and edges themselves.
- **Gate overhangs against the bed, not only against the part.** The 747 C27 proof v1 passed the per-unit gates. The repaired
  support-aware gate then found bed-side overhangs under the key and shoulder, so v1 was superseded before the owner printed it.
  Gate every downward-facing face of a gear unit in its print pose, including faces that are only reachable from the bed side.
- **Check the printed opening, not just the pin diameter.** In the 747 c23 snap fork, the slicer left a 0.821 mm
  opening for a 0.785 mm axle. Project the actual bearing layers together and sweep the axle through the mouth.
  A clear exit even with all layers superimposed disproves capture by those lips; a blocked projection alone
  does not prove retention. Check the registered layers, axial travel and tilt before accepting a joint.
- **Test each road against local backing.** Every layer island had a foothold in the 747 c22 slice, yet 3.51 mm of a
  door web had no backing. A convex hull also hid an unsupported shoulder. Use the preceding bead footprints, check
  each bridge end on its own path and reject a missing landing even if the rest of the island is connected.
  Trace continuous extrusion across G-code commands regardless of feature tags. On the 747 c23 level trial,
  an `Outer wall` started with 3.812 mm of unbacked centreline despite all tagged bridges passing.
  Compare with the released part using the same test; check edge overlap separately from centreline support.
- A rib or spoke gate that samples prescribed points passes on a filled annulus. Add separation and gap checks (747 c20 RB-sep).
- Wire gates to the live inputs (the current skin and current stations), not to copied constants (747 c20, NO/NS gates).
- Every gate needs a negative control that fails. Prove "no geometry change" with per-STL SHA-256 after gate- or doc-only fixes.
- **Check imported poses against independent coordinates.** An unevaluated Blender scene put the stowed A380
  nose wheel 13.572 mm too low. Use the installation matrices and reopen against original part vertices.
  A comparison to the same cached transform used for placement can miss the entire error.
- **Separate the bearing poses.** Measure clearance concentric, seat under load for the table roll, then hang under gravity for the extended
  display. A faceted A380 journal passed static balance but lifted the axle 0.577 mm; the round one varied by 0.059 mm.
  Do not make a free wheel resist its own spin statically. Check journal pressure, local contact stress and shaft bending separately.
- **Check the actual swept skin.** A380 C67 found a point crossed in transit but outside the panel when stowed. Removing the obstruction
  would leave a hole. Endpoint sections alone cannot prove the doors close or the mechanism travels.
- **Replay old loads to check the solver, not the new part.** The A380 archived reactions included a retired 95° body-truck command.
  Regenerate from the installed contacts, stops and mass. Check the configuration list and all load families, not a fixed vertex count.
  Use the same limits for support checks. On Run 178 a fork hit a web at 80° but cleared it by at least 0.399 mm
  throughout the current travel including stop reserve. The wheel clearance still failed independently.
- **Check linkage stock against the uncut airframe.** In A380 Run 102b, a whole 6.47 mm³ shaft was outside the aircraft
  during retraction despite the registered wheel poses. A larger pocket cannot hide exposed mechanism.
- **Sweep independent controls independently, with bearing play.** The A380's synchronized wing/body path showed
  3.158 mm where staged operation left 0.024 mm. In Run 111 two permitted journal shifts consumed 0.275 mm of clearance.
  In Run 113 even 0.001 mm of drawer travel defeated a centred pass. Use real guides to bound motion.
- **A level truck does not mean a level axle.** On the A380, the same translations left 0.842 mm with straight
  shafts and 0.114 mm with reachable inclination. Bound spin, lean and shift together using the closed length of
  the journal, not the widest isolated stop. A low clearance bound alone is not a collision witness.
- **Test radial fit, side clearance and thrust separately.** A380 Run 139 cleared the bore but left a 0.368 mm
  eye and too little thrust area. Check pressure on deposited stock at first contact, not the nominal annulus.
  A fork outside the thrust band can still hit a rotating tyre at the end of axial travel.
- **Check the remote end of a short guide.** On the A380 nose drawer a 0.002 mm pin movement lost clearance at
  the panel. Opposing cheeks can restrain side play without restraining pitch or in-plane drift.
- **Use local roof height and independent hands.** A380 Run 148 cleared one roof column but missed the
  next by 0.030 mm. Run 147c gave 552 collisions in 6,084 left/right combinations. Check the real pivot
  and the first physical stop, not the contact patch obtained by forcing a truck to its target angle.
- **Separate a mounting joint from a running surface.** In A380 Run 150, 0.184 mm³ was shared fixed stock,
  while a real 0.226 mm³ strike involved moving skin. Measure free and seated spring reach against the
  working face alone throughout the turn. Opposed normals do not prove contact or a closing force.
- **Locate the shaft from its journals.** The A380 Run 156 nose shaft was 0.030 mm above the tread centre.
  Turning about the tyre instead moved a bed tangency by 4.18° and overstated the allowable support stub by
  0.030 mm. Check the shaft section in both free and loaded poses before measuring rolling or support clearance.
- **Check for inherited holes.** The A380 Run 10.12a retained the old skin but also the old bay cut through
  the upper nose. Compare each cheek with the uncut hull, then test line of sight in the packed toolpaths.
  A pin inside the bay can block a ray without restoring the skin.
- **Follow the same sheet through both poses.** Trimming the A380 Run 96 door for the table would recess
  at least 7.99 mm² of stowed belly. Check the lowest non-rolling part as well as all tyres.
- **Separate slot travel from table rise.** At each angle subtract seated axle displacement from tread
  support height, then take the range. A380 Run 174 needed 0.117 mm of stroke but lifted the nose 0.240 mm.
- **Extend a sweep tool past an open boundary.** The A380 Run 175 wheel clearance stopped just inside
  the clipping box, leaving a sealed cavity and zero clearance at 117.25° despite less than 0.000000001 mm³
  of overlap. Count local void shells and check minimum distance as well as volume.
- **Check both sides of the aircraft envelope.** The A380 C2 wing crank reached 5.719 mm above the
  wing root when deployed. An upward ray alone missed the stowed jaw 5.681 mm below the belly.
  Test against the intact outer skin, then check travel in the cut bay. A ray that misses both cheeks
  where the uncut nose had two hits is a hole, even when the backface count is zero.

- **Compare re-slices by deposits, not moves or bead counts.** Bambu re-plans moves and re-splits identical paths when a
  project is reopened. Gate the delivered G-code, then require equal time and grams and the same per-layer deposits. An area
  cap alone does not scale with bead length: an 11 µm shift along 20 mm of A380 shell gave 0.25 mm². Accept a layer within
  0.01 mm² or within 0.02 mm two-way Hausdorff per feature with equal lengths. A deleted bead or a support moved 0.2 mm must still fail.
- **Compare per feature and tool, and always compare deposits.** A move-count proxy let a count-preserving deletion through, and
  a per-layer check missed a half-width bead and a bead on the wrong tool. A380 kit-09 compares each (feature, tool) by length,
  volume and footprint width; move count is diagnostic only. Align only the prime tower and stationary primes inside it: a
  multi-plate project places the tower elsewhere (P1 y −2.495). Bambu re-slice noise reached 0.0213 mm on a seam (P1 layer 41),
  so the path tolerance is 0.025 mm when length, volume and width all match; a 0.03 mm wall shift, a half-width bead and a
  wrong-tool bead must still fail.
- **A control that cannot act is N/A, not a pass.** Moving a support bead on a plate without supports moves nothing. Record it as
  N/A and keep the controls that do apply.
- **Write gate targets the physics allows.** A click lever of 4.3–4.5 mm inside the A380 wing tyres can give only asin(c/L) ≈ ±1.9–2.6°
  of detent, and the model's weight sets the stow energy budget (about 0.009). Derive the target from the geometry before ruling.
  A target the lever cannot reach is not a fix list.
- **Each gate exemption needs a narrow predicate and an attacking control.** The A380 N3 branch-window and prime-tower exemptions
  first let real defects through (C02, C07). Allow only the exact case, for example a stationary prime of length ≤ 1e-9 and volume
  ≤ 0.001, and add controls that fail just outside it.
- **Run a new gate on the last published plate before trusting it.** The 747 C29 fin connectivity gate (≥ 0.03 overlap) failed every
  colour layer, and it failed the published C28 fin too: AMS colour regions abut. Use full bead width + 0.005 and a road-narrowing
  control. Measure socket contact from the local rim edge, not the rim average, which spread 1.04 mm on a tilted mouth.
- **Every ruled gate runs before the build report.** C29 run33 arrived with six ruled gates missing; once run, four found real
  defects (wing-gear horn, door depth, panel-line depth, socket supports). The conductor checks the gate list against the ruling.
- **Gates exit nonzero and face wrong-reason controls.** C29 G-FIN passed an all-white or wrong-tool stripe, and G-COST exited 0 on an
  over-cap archive. Add those controls and count tool changes from `first_extruder`.
- **A fold sweep includes everything in the path, both hands.** That means every door at its open stop, the brackets, the hull and the
  neighbouring gear. The A380 N3 body-gear fold gate left out the outboard doors, and N4 validation found rotors 2 and 3 cutting the
  open door (up to 0.29 mm³) in a published kit. Keep the doors in every future mechanism sweep, and include the current part as the
  negative control.
- **Measure printed play per direction before ruling a clearance band.** In the A380 N4 bogie pivot, the deposited pin play into the
  bay mouth was 0.294 mm, against the 0.16–0.20 mm assumed. That alone ruled out every seat angle (A3). Rule the band from the measured
  pose and play.
- **A tolerance added after a failed try needs an attacker.** The A380 N4 cockpit seam allowance (0.030 mm) appeared after the second
  failure. It passed a 0.020 mm strip and a 0.014 mm slot cut through a post. The fix: 0.010 mm, measuring the exposed run itself, with
  the counterexamples kept as controls.
- **Check a relief's wall to every face, not only the skin.** The A380 N4 door relief kept 0.466 mm to the outer skin but only 0.194 mm
  to the stop-lug face behind it (0.45 mm required).
- **A size claim covers only what was measured.** The A380 N4 lead's "main gear exact" covered tyres, wheelbase and track, but not the
  strut station (1.68 mm off) or the strut section. Validate proportions as one table: every row with model, manufacturer value, delta
  and verdict.
- **rc 0 must mean PASS.** Two C31 gate scripts exited 0 even when a gate failed, so the case wrapper's return codes proved nothing.
  Make every gate exit non-zero on failure, and have the release gate require the expected result files, each with its own
  success verdict.
- **Bind docs claims about bytes and caps to sealed data.** A C31 REVIEW line said every plate was unchanged after P3 had been
  re-sliced. Wrong cap numbers ("1200 changes", a plate cap quoted as the kit cap) also passed the docs gate. Gate each such
  sentence against the sealed pack values, and use a control for each wrong claim.
- **Check shipped scripts against the sealed code hashes, not a staging folder.** The C31 publish set first shipped a c31case.py
  staged before its last edit, so it was not the code the seal ran. Check every shipped .py against the case's code hashes. Every
  other shipped file must be a sealed input or identical to main.
- **Replay the bed-edge rim on the packed plates.** The C31 P3 brim reached 1.84 mm from the bed edge against the 4 mm rule. The rim
  gate had not been part of the sealed case.
- **One threshold per question.** A12 filtered over-cap stock with a 0.025 mm erosion radius, and A13 also stopped on any filtered
  run wider than 0.020. A 22 µm ribbon passed the first and failed the second, so one ruling pass was spent reconciling them. A
  ruling must not carry two limits for the same measurement, nor targets that contradict each other.
- **Pair a deposit to the surface it is judged against.** Inside a socket mouth, the first P1 bead above the stand's lip is a
  socket-wall step, not the skin. Measured to the wall, the lip read 2.08 mm over a 0.60 cap; measured to the skin, it read 0.40.
- **A negative control must change only the quantity under test, inside the gate's domain.** The lowered-lip control moved the
  whole unit (seat −0.075 → −0.475), so the probe window moved with it. A flange-only drop of 0.80 then read "empty" through a
  0.22 window. The kit-19 control points lay 0.09–0.67 mm outside the ruled domain. Both passed for the wrong reason.
- **Gate on the deposit, not the CAD.** Deposited stock sat 0.04–0.15 mm off CAD at braces, seats and lips. Every fit and overhang
  that decided N7 was measured on the shipped G-code.
- **Check that some geometry can pass a gate before binding it.** N8 bound "no new isolated starts" on a tube sticking out sideways
  with support blocked and no chin. That tube's bottom layer is an island over air at any protrusion, so N8 had to stop. If no
  geometry in the allowed space passes, rule a bounded, disclosed exemption with a control instead.
- **FDM walls end in rounded bead caps: exclude them by rule, never by a silent crop.**
  - P-NOZ read 0.30 mm on every rung, while the barrel was ≥ 0.42. The 0.30 was the chord through a bead's round end at the exit.
  - Later the gap gate read Ø 0.109 corners where the caps meet the exit face.
  - Gate the barrel up to the exit minus one bead radius.
  - Gate the exit band at the corner size of the widest bead (Ø ≤ 0.12 for 0.70 beads), with a missing-bead control.
  - A builder's script that clipped the last 0.05 mm gave a false pass.
- **An enclosed void is not an open gap.** A one-layer void (Ø 0.61) sealed above and below failed a ring-gap gate. Define
  enclosed: distance to every surface, coverage above and below, and a single layer. Then disclose it.
- **Bambu Studio 02.09 is not byte-deterministic.** Re-slicing an identical P1 changed 88 % of the G-code lines and moved the time
  by 8 s. Coverage or area diffs between slices therefore measure noise. Gate fits on the nearest stock per direction, use the
  seated-gap metric (host entry minus male exit), and check only stock the candidate adds.
- **The owner's caps bind, not a ruler's estimate.** A P1 sub-cap of +5.50 g / +14 changes blocked the correct shape by 0.15 g and
  2 changes. Bind the owner's kit caps (36 h, 450 g, 4 slots) plus a frozen count that stops further growth.
- **Gate an assembly path with one continuous trajectory of the complete part.** On N10 kit-b15F, two green readers each checked half
  the nose leg on a different path: the tenon only, vertically, and the leg body only, on the 8.5° stroke. The challenger moved the
  whole deposited leg along the ruled stroke and found it hitting the socket land (1.30 mm²). G-INSTALL now moves every deposited
  slab of the packed part along one straight path against all packed host stock, at a step of 0.02 or less. It needs 0 overlaps and
  a minimum gap of 0.02, with endpoint and witness controls.
- **A ruled stroke must be parallel to every mating feature it passes.** B13 ruled an 8.5° fitting stroke, but the tenon and its
  bore were built vertical (bore lean 1.8°). Then the bay key tongue below the land was hit by the leg's flange band, which the bay
  sweep had never covered. Each fix exposed the next mismatch (B14h, B14i, B14j). Check the tenon, the bore and every key or tongue
  along the swept path in one pass.
- **Report slab-overlap depth separately from lateral penetration.** The first B14h option (a 0.067 mm tip chamfer) was sized from
  0.017 mm of vertical layer overlap. The real lateral cut was 0.485 mm, so that chamfer would have done nothing.
- **Measure a threshold in the width model it was derived in.** The 0.046 mm X+ bore clearance passed in CAD but deposited to
  0.017 mm on the fitting path. The fit band (0.07–0.13) had been derived on deposited beads.
- **Check each negative control's direction against the geometry before ruling it.** B14f's "out" bond control and the stand's
  S-PRINT 55° shear both pointed the wrong way and could not fail.
- **Masks must never hide exterior-facing edges.** The W-SKIN bay mask, inherited from earlier sockets, hid an exposed starboard
  skin patch. A planted 0.17 mm thinning there read 0.0000 and passed. The reader now unmasks any edge on the layer's outer
  boundary that faces outward and not into a designed cavity, and a thinning control inside the mask must fail.
- **A gate's production run must be able to fail.** The land-seat (d) release run omitted `--cad-fill`, so its region was empty
  and it reported step 0.000. Gates now fail closed on an empty scope, and the production run is never labelled as a control.
- **Pack-metadata gates must read the packed records.** `kit_chain` hashed the source recipe but never opened the packed
  `model_settings.config`. A mutated packed filament map (1111 → 4444) still passed. The control has to mutate a *packed* record
  with the source and G-code frozen.
- **Re-read every gate whose host bytes changed before claiming "measured on the shipped G-code".** f139c changed only the nose
  part of the fore body, but the main-leg socket fits had been read on the previous slice. Bambu is not byte-deterministic, so
  carry-over needs either a byte-identity check of the gate's region or a re-read.
- **Run every new clause with the published model as the candidate before ruling it.** In A380 N11 the R1 re-route clause, in its
  absolute form, failed N10 itself (+0.1255), and G-WALL clause 2b failed N10 before WSKIN-7 replaced it with 2b′. A clause the
  accepted baseline fails measures the reader, not the change.
- **Size each negative control to its clause's resolution.** N11's 0.40 mm missing-run control sat below R3's ≈ 0.72 mm limit (a
  0.40 hole leaves every N10 sample within 0.21 of a candidate sample) and could not fail; 0.80 mm does. Work out the smallest
  defect the clause can see, then plant one above it.
- **Tie a gate's scope to the item's real cut depth and shipped stations.** N11's T1/T3 grooves cut 1.018 mm deep while the
  footprint band P was 0.45 mm wide, so reroutes inside the removed volume were judged as skin. The official P2 wall run also took
  an older station list with a withdrawn line and read its merged-stock clause 20.86 mm outboard of the shipped groove. Derive each
  scope from the shipped item list and its depth, and print the scope with the result.
- **Anchor exclusion masks to frozen, named cutter volumes.** N11's R3 mask clustered changed CAD triangles; adding a synthetic
  0.15 mm changed-face patch flipped a kept-skin witness into the mask. Export each cutter as a named solid with the item and
  reject any changed-face group that is not one of them.
- **Set groove depth from the wall budget before the first slice.** Depth must be at most the local skin thickness minus two walls,
  or taper to zero. N11 instead patched gate clauses after each failure (ten rulings, WSKIN-3 to 11a); a geometric law ruled at the
  start would have saved most of them.
- **Gate the display pose against the type's tail-strike geometry.** A380 N11 sat at 14.88° on its stand; a runway line tangent to
  the lowest main tyre passed 5.47 mm above the aft body, so the model did not represent wheel-contact rotation on that tyre-tangent runway plane; this diagnostic does not establish a real-aircraft operating limit. The owner saw it in a
  screenshot after two accepted rounds. G-TAILSTRIKE: min z of the external airframe aft of the rearmost tyre point minus the
  tyre plane, over the whole seat-pitch band and the bogie hang tolerance, ≥ +2.00 mm, with the old pose and the band end + 1° as
  failing controls. Compare the model's wheel-contact strike angle with a manufacturer figure only from a primary flight-manual source (the A380's 11.5° compressed / 13.5° extended appear in FCOM-derived training summaries); the airport-planning AC is not that source.
- **A release-critical number needs two independent readers and a tolerance between them.** N12's first tail-strike reader
  ignored its own rear cut and reposed the wrong clouds; the challenger's deposit replay (+2.377) and the final-blend reader
  (+2.43) agree within 0.06. The record is the lower of the two; a gap over 0.20 stops the run.
- **Run every Blender step with `--python-exit-code 1`.** A driver copied before two new gate scripts existed passed its dry run:
  Blender exits 0 when the script file is missing.

## Rendering
- Blender Workbench shadows paint streaks that look like surface defects. Render with `show_shadows=False` and prove the cause with a probe
  before changing geometry (747 c20).
- Match the owner's camera when answering a screenshot, and show the before and after from that angle.
- **Read the physical mesh, not just its display normals.** A380 C2 Run 1 smoothed the highlights
  while all 27 print meshes retained their original hashes and the crown still turned 11.2° at X16.
  Measure the flat mesh between stations and check the corresponding outer wall in the slice.
- **Save the inspection blend in the display attitude.** The A380 N6 blend kept the aircraft level in its body frame and tilted the
  stand −15° under it; the renders hid this by rolling the camera. Opened in Blender, it showed a level aircraft on a tilted stand with
  the take-off bogies 18° toe-down under it, and the owner read it as "the gear is not in the take-off position". Pose the saved scene
  as it stands on a desk (stand base level, aircraft nose-up), give the table stance its own scene, open through the camera in print
  colours, and check one render from a level side camera that is not the rolled presentation camera.
- **Judge an attitude-dependent part in the world frame.** "Bogie angle" means different things in the body frame (18° front axle low) and
  on the 15° stand (3.0° front axle low on the wing gear, 1.5° front axle high on the body gear). Measure it in the posed scene, and compare
  it with a climb photograph at the same attitude, not with a ground photograph.
- **Settle a disputed angle on public-domain photos with a solved camera.** The 747 C31 owner asked why only the wing trucks tilt.
  Solve each photo's camera from rigid airframe points (nose tip, fin top corners, a stabiliser tip, the inboard inlets); leave out
  wingtips and outboard engines, which the flying wing moves by 100 px or more. In an oblique view the far-side gear shifts toward
  the nose, so identify each truck by projecting the model before fitting. Fit the tilt to the four wheel centres with bounded
  offsets (an unbounded fit wandered to −131°), repeat with ±2 px jitter, and render the shipped blend from the same camera for the
  owner. Read the licence from the Commons `extmetadata` before publishing a crop; US Government works (NASA, USAF) are public domain.
- **Gate the saved display file, not the render.** The 747 C31 repeated A380 N6: only the cover render posed the stand, `--save-blend`
  saved the table frame, and the owner had to say three times that the gear lay parallel to the body. Before publishing, open the
  shipped `.blend` in a fresh process and measure in the world frame: stand base on z 0, aircraft pitch, each movable part on its stop
  (tyre-line angle), no overlaps, every vertex inside the camera frame and the viewport looking through the camera.
- **Pose pivots from the shipped meshes.** The C31 truck holes sit 0.05 mm (wing) and 0.125 mm (body) below the c31geo pin datum;
  turning a truck about the datum moved the body stop to 8.68° instead of 7.02°. Fit the hole on the mesh, hang the pin on the bottom
  of its eye in the world-down direction, then sweep with triangle overlap to the first contact.
- **Evaluate a non-active scene before reading its matrices.** In background Blender, `matrix_world` of an object that lives only in
  a non-active scene is stale; a framing check on the 747 Table camera read x −62868..33519. Call `scene.view_layers[0].update()`
  before `world_to_camera_view` or any matrix read. Two builds of one blend saved different bytes, so check a `.blend` by mesh digest
  and poses, not by its SHA.
- **Render the printed parts, not display stand-ins.** A380 N10's blend used display nacelles, which hid a white Ø 1.71 mm print-plug
  stem standing through every spinner. N11 rebuilt the blend from the kit's STLs, matched object by object (115/115), and the stem
  showed at once. Gate the blend against the kit before any likeness review.

## Stand
- Use one leg, white, a large thin base and a slim curved swan-neck. Hold the model by a keyed belly peg in a takeoff-climb pitch. It must not
  hide the aircraft head-on (747 c19/c20).
- Check the CG offset over the base, the tipping angle, peg clearance per side, and lift-off along the peg axis. Stand mass ≤ 18 g for a 200 mm model.
- Cradles that wrap the fuselage hide the shape. A pole into the body is acceptable when it is keyed and hidden at the belly.
- The A380 partial kit consumed 177.09 g but only 51.43 g was airframe. Exclude stand, purge and supports from gear loads. Include the stand
  in display balance and test every base edge with the actual installed XYZ mass distribution in each gear state.
- **Repeatability is not support.** The A380's identical stand slices repeated a completely unsupported shell at Z 10.04. Run 46
  fixed the lip, but even 100% infill left unsupported gap fill. Measure backing along the whole bead, not just at its midpoint.
  At 100% aligned infill, changing only the small-area promotion threshold from 15 mm² to zero removed eight unsupported
  moves in the neck. Check the emitted features and the printed pad tops; the slicer dropped the tips of the sloping lands.
- **Check two balances.** The partial A380 with the flat peg would tip at 50.22° as a rigid unit, yet the aircraft alone
  could not balance on the peg. Verify the aircraft-only load on simultaneous deposited contacts before using the combined CG.
  A clearance-fit shank cannot supply opposing forces until it rocks far enough to touch both sides. Use the actual wall heights,
  not the full peg length; exclude seam risers, shoulders and gapped faces. Then check gravity return against friction.
- **Charge each installed part once.** The A380 Run 72 inspection host included wing roots but cropped the fin. Replacing whole
  fuselage halves with it corrupts both mass and moments. Debit deposited paths only inside the cuts, exclude sacrificial posts
  and shared bond stock, then move the same mass between poses. Transform uncertain positions into the display frame before
  bounding them: a low forward part of the aircraft can sit above the CG when the nose is up.
- **Test diagonal travel on the deposited pair.** A380 Run 85 cleared the axial checks at one height but offered at most
  0.269 mm across opposite diagonals, short of 2 × 0.15 mm even after recentering. Include the stair steps of a sideways
  socket and short positive extrusion moves. For fit, check extrusion quantization before treating a tiny move as a bulge.
- **Identify the first obstruction.** Run 95 had 0.170 mm travel but hit the thin entry lip before the working flats.
  Measure the local underside, wall courses and entry rounding. Never credit the lip or union all heights as a contact plane.
- **Check the bearing surface as well as the layer beneath.** Run 127d backed every road, yet a section
  across the opposed wall strands exposed a 0.47 mm void. Measure the uninterrupted loaded edge and the
  transverse material behind it. Recompute first contact with the entire stand, not just the peg.
- **Use one rigid pose and one height frame.** Intersect free positions across all peg heights at the same axial shift.
  A380 Run 110d then had only 0.285 mm opposite travel. Compare seated CG to seated roof: subtracting the Run 73
  lowering twice understates height by 0.084 mm.
- **Separate insertion from loaded travel.** An entry chamfer can guide a peg without being a bearing. A380 Run 139
  printed both rear lands but left less than 0.011 mm against thin skin at full lateral travel, even after allowing
  recentering. Bound the lip from connected wall courses, then check all seated positions and the actual rock.
- **Load the tips unevenly.** In the A380 Run 150 stand trial a single high tip twisted the shank. The straight
  face was short by at least 0.02289 mm at level. Measure the available lever at the actual stop, without
  borrowing the rounded corner, centre seam or friction.
- **Pose free rotors tread-down and state the frame of every part.** The A380 N2 stance put the nose rotor's 0.10 mm print
  flat on the table, lifting the nose pair 0.104 mm and leaving 0.92 mm of CG margin. Roll free rotors tread-down in the
  digital pose, and record the flat-down gap as a disclosure. Hand gear parts to the pose in the installed (loaded) frame and gate
  the fold in the hanging frame (pins down by the pin fit, 0.15 mm): mixing them placed the nose leg 0.15 mm low.

## Process
- **Preserve the working feature inputs, not just the source surface.** A380 C11 run 2 cleaned up the chin but used the
  generic brow instead of H7's fitted panes. That narrowed the land between panes by 0.100 mm and moved the crown
  0.196 mm against 0.150 mm allowed. Compare the actual cutter inputs and matched views before tuning the loft again.
- Four model families review independently. The lead's ruling binds, and the challenger and the shape critic must attack it.
- When a gate cannot pass, find the root cause by probing and rule a buildable fix. Never hold the old shape silently.
- Use a fresh output folder per run. Never publish from a stale export.
- Answer each owner remark with an image from the owner's angle and a measured number.
- A trial pivot box or door reservation is not an aircraft dimension. When a layout fails, preserve the source datums and functional gates,
  but let the designer change hidden geometry. Carry a result forward only while the affected parts, mating parts and poses still match.
- **Lock the physical seam, not a nearby sampled ray.** In A380 H7 the actual seam vertices sat near Y=0.000023 mm while the transverse chart sampled Y=0.0001 mm. Treat the seam vertices as the invariant, keep the sampled ray in the measured rows, and replay the infeasibility certificate with exact arithmetic before making a global claim.
- **Scope an infeasibility certificate to its net, windows, stock and gates.** An exact separating dual proves the tested linearised problem is infeasible; it does not prove every possible redesign is impossible. Do not turn phase-specific primal vectors into a shared deformation field.
- **A lip gauge pass is not a closed section.** In A380 H8, a Z13 gauge-only profile met its local rate target but missed the frozen tip by 0.627 mm and 33.2°. Check both endpoint position and heading, finite stock, wall thickness and C1 taper; a target-only curve is not an installable blend.
- **Bound short transitions by total heading change.** Before fitting a spline, compare the section's required tangent rotation with the available free length and rate cap. The A380 H8 forward lip needed at least 13.2°/mm in about 3.08 mm against a 4°/mm gate, so no profile in that stock could pass.
- **Check a cap against the measured envelope before ruling it.** The A380 R1 cap put the nose-door hinge at |y| ≤ 2.40, but the
  wheel envelope needed ≥ 2.97, so no build could pass. Once the ordered fallbacks are exhausted, apply the pre-ruled fallback and
  disclose it rather than opening another design loop.
- **The conductor keeps work moving.** Use a watchdog table (owner, objective, output folder, first-file and done deadlines, last
  output time, misses) checked every 10 minutes. Give each owner one status line. Time-box rulings to about 10 minutes and builders
  to a first file in 15 minutes. Nudge on the first miss and take the scope over on the second. While waiting, pre-run the downstream
  integration (the A380 kit-06a found two gate-logic bugs before the final run), and take small scopes directly instead of handing them off.
- **A stall can be the machine, not the agent.** In the A380 R5e, a builder sat in disk-wait at load 100+ because the internal disk
  had 132 MB free. Bambu Studio CLI leaves its unpacked projects in `$TMPDIR/bamboo_model` (6.3 GB over three days of slicing), and
  old session run folders added 4.6 GB. Check free space on every watchdog pass, delete dead-PID `bamboo_model` folders, and keep
  scratch on the external drive.
- **Survey every well from below before the release gate.** The A380's kit-06 passed every per-unit gate but failed the challenger's
  upward-ray survey: 0.28–0.35 mm wing-door seams, a Ø1.93 mm hole aft of the nose bay (the strut's fold slot) and 0.55–0.77 mm nose
  seams. Run the all-wells survey in the builder's gates, with seam and non-seam caps ruled up front.
- **Drive island removal from the slicer, not from hand probes.** Hand-placed cut boxes missed the A380 nose fill wedge twice: the probe
  window was clipped, and a variant created a new island. Read every isolated start from the G-code, cut a full-depth column over each,
  and re-slice. A ridge needs one cut along its length; columns only march along it.
- **Give every cap a numeric resolution.** Two release rejections were nanometre ties at designed clearances (Ø0.15000590 against
  0.150). Compare caps at 0.001 mm; the negative controls still have to fail by a wide margin.
- **Prove a new mechanism with a 30-minute plate before the kit.** The owner prints a small proof plate first: the gear units plus
  a socket gauge, with a test sheet for fit, rocking, handling and reseats. The README tells the owner to print and check that plate
  first; publish it in the model folder itself, never as a separate candidate folder (747 C27).
- **Rule only numbers the slicer can reach.** The raft gap is quantised to the 0.12 mm layer grid, so a 0.18 mm ruling can only
  print as 0.12 or 0.24. Wall counts are whole numbers, so a strut whose width falls between two counts gets a centre void. Several
  747 C26 loops chased numbers like these. Rule the nearest safe grid value with ordered fallbacks, and stop only on caps, fit or a
  real risk.
- **Dump the failing input once and diagnose offline.** The A380 N2 body export failed five times in a row, each in-pipeline retry
  costing 4–9 minutes, while symptoms were tuned (crumbs, contraction caps, flips). One saved export input showed in seconds that the
  cause was upstream: the cutter itself crossed. Check the inputs' validity before conditioning the output.
- **Read a gate's window before trading geometry against it.** The A380 nose-wheel piston failed G2(b) at 1.20 mm fore-aft, but
  the gate window lay inside the tyre silhouette, where the side view cannot see that width. Judging the visible width (front view)
  kept the likeness and let the printable 1.20 × 0.54 piston through. At a time box, choose the measured smallest fix; a pre-ruled
  fallback that defeats the brief, such as fixed forward doors that block retraction, is not one.
- **Re-slice only what changed.** `c3_kit.py` takes an earlier kit and carries forward any project whose part bytes, slots and settings
  are identical. The A380's final gear fix re-sliced one small project in minutes and kept the verified airframe SHA.
- **Match the gear pose to the display.** A kit shown on a climb stand needs the airborne pose: trucks tilted (747 wing +53°, body
  +7°, front axle up), oleos extended and round tyres. A ground stance with compressed oleos and flat-spotted tyres reads as parked
  even when the model is on the stand. Fix the display pose in the brief (747 C28).
- **An airborne pose makes new bed-side ledges.** Tilted trucks and extended pistons leave short overhangs on the plate-side face of
  each strut. Run the first-course overhang gate (G-R4) on the very first build of a new pose, not after the shape has been
  accepted.
- **Black tyres: keep the hub floor on the bed.** Splitting a tyre into a black tread and a white hub left the hub floor printing in
  the air. Make the hub flush with the bed-side face (and both faces on the nose), and keep the tread 100 % black.
- **End slicer whack-a-mole with a terminal rule.** After two fix rounds that move a residual from one spot to another (Arachne pockets
  between wall loops, support islands around a key), the lead sets a terminal limit. Either the build meets it, or the plate ships with
  named exceptions. The exceptions are named, disclosed in the README and bound to the plate G-code SHA-256, so any
  re-slice voids them. The owner's physical test is the arbiter (747 C28).
- **Put every layer-critical height on the layer grid.** Use one shared variable-layer grid (747 C28: 0.12 to 0.68, 0.16 to 2.60, then
  0.24) and design key tops and seat steps to land exactly on layer tops. A height between layers moves by up to a layer when sliced.
- **Another session can fill the disk.** A concurrent session's 90 GB of memory pushed swap to 52 GB and took the internal disk from
  56 to 23 GiB. Do not kill another session's processes. Report it, keep scratch on the external drive, and recheck free space before
  slicing.
- **One model folder, current model only.** The owner never asked for candidate folders. `Boeing747/C25-moving-gear/`, `C27/`,
  `C27-gear-proof/` and `C28/` beside an older top-level "default" kit made him hunt for the model. Each model folder holds only
  the current model: one sliced print file with all plates (`<Model>.gcode.3mf`), one `.blend`, README and REVIEW, plus `data/`,
  `stl/`, `views/` and `scripts/`. Earlier versions live in git history; REVIEW.md links to them by commit SHA. A new candidate
  replaces the files in place, and the README says which plate to print and check first.
- **Sweep a new moving part against the frozen body before tuning it.** The A380 N3 take-off body bogie met its click targets, then the
  fold sweep found its head 1.75 mm³ inside the frozen one-piece fuselage in the down pose, and three fixes failed. Run the full fold
  against the printed body first, then tune clicks, angles and detents.
- **Time-box every try and announce the fallback first.** Name the number of tries, the floor that ships and the fallback before the
  builder starts (A380 N3: one extra variant, then all four bogies level). Report the request as partly delivered, with the measured
  blocker and the smallest next step.
- **Pair "before" with the last published release and "after" with the shipped bytes.** The A380 N3 pairs first used an intermediate
  candidate as "before", which hid the wing change; others framed the wrong part. View every pair before publishing it, and caption
  what the image actually shows.
- **Check visibility at the owner's camera before calling a likeness fix done.** The A380 N4 nose-gear change moved 894 pixels at the
  published camera, against 38,832 for the cockpit. Report a change that small as partial, and name what would be visible.
- **Take a fallback only after the ruled fix is tried against the changed neighbours.** In A380 N4 the builder twice reached for the
  fallback after testing against unchanged parts (the bogie door relief, the nose door). Both times the conductor's challenge produced
  the real measurement.
- **A restriction on one gear unit changes the others' operating rules.** Once the A380 body gear had to stay DOWN or STOWED, the
  wing gear could fold only with the body gear stowed (the wrong-order control: 0.000 mm at −23.7°). Check the fold-order controls
  before writing new operating steps.
- **Guard memory on whole-body mesh work.** In A380 N5 a builder's body run decomposed 4,700 boolean-dust shells and reached 355 GB of
  memory. Swap took the internal disk from 60 GiB to 351 MiB in ten minutes. The conductor saw it on a watchdog tick and stopped that one
  process. Since then, every heavy step runs under a memory guard (kill above 16 GB RSS or below 15 GiB free disk), and the dust is
  labelled with array connectivity instead of a per-shell decompose.
- **Cap repair loops on a frozen surface after the second miss.** The N5 window and groove re-tune left needle triangles, and b5–b8 each
  "nearly" packed. The conductor made b8 the last try and named the fallback (the known-good body ×K with only the cuts the gear needs,
  and the re-tune disclosed). The fallback's own crossings then needed one more hard stop. Name the last attempt and its fallback before
  the third try, not after the sixth.
- **A gate threshold changed after a failure needs an attacker.** The N5 builder redefined the seat-contact rule mid-check, and the stance
  passed. The challenger then showed that the new rule passed a 0.10 mm early stop and that the nose floated 0.14 mm at the packed-mass
  CG. Send every tolerance or definition change straight to the challenger with an early-stop and a grazing control.
- **Stance needs the as-printed seats and two CG estimates.** CAD seats said 0.020 mm. The deposited lands, the bar/notch joints and the
  packed-mass CG (7 mm aft of CAD) moved the result to a floating nose. Solve stance from the shipped G-code at both the CAD and
  packed CG, and fix a single datum (here nose leg +0.14 mm, wing tenon tips −0.15 mm).
- **Long-lived reviewer agents can die mid-round.** The N5 challenger and defender failed on a skill-reference error after about five
  hours. Keep a self-contained validation packet file, so a fresh agent can take the same role and box in one message.
- **Bigger alone does not make a pivot printable.** At 1:250 the bogie pivot still deposited 0.00–0.04 mm of play against the 0.06 minimum.
  The pin's height quantises to the 0.12 mm layers, and its beads grow. A future pivot must be designed from deposited
  bead geometry (pin axis vertical, or a clearance set by layer multiples), not from a CAD gap.
- **Two gravity-pivot failures are enough: switch to sets.** The A380 N6 retry used the deposited A1 evidence (Ø1.75/1.80 journals,
  narrowed throats), and its test plate still failed the play band on both journals (0.050 minimum, 0.237 maximum, against 0.06–0.20).
  A 0.02 mm friction fit and a snap lug also failed on deposited bead rounding and layer staircases. What shipped was a glue-notch
  clearance fit (0.09–0.11 mm), with a level set and a take-off set of bogies. The owner chooses one set; the joint needs no motion tolerance.
- **A seat solve must cover the whole contact footprint.** The N6 stand gate seated the bar from nine rays at dx ±0.3 under a ±0.70 bar.
  It missed the tilted floor's aft edge, and the gate failed by 0.0005 mm. Solve the contact over a grid of the full projected
  footprint, re-seat at every sideways position, and require an actual contact. Controls: an off-ray floor bump the solver must
  find, and a pose lowered off the seat.
- **Check the method before accepting a gate verdict.** Twice in N6 a builder reported a FAIL that would have ended the round, from a
  measurement that differed from the ruling: a blanket 0.073 mm allowance instead of the contact solve, then a partial seat. Re-run the
  ruled method before triggering a fallback, and send the method change to the challenger.
- **Clean up only after the accept.** A builder's mid-round cleanup deleted the slice an existing negative control read, so the control
  had to be replaced. Keep every file a gate or control reads until the lead accepts the release.
- **Publish from current origin/main and replace the model folder whole.** C31's staged root README was built on an old base and
  would have reverted another model's row. An overlay copy would have left 114 C29 files behind. Change only this model's README
  row, `git rm -r` the folder before copying in, and check the staged index before committing (paths, one row, exact file set).
- **Unanswered owner decisions: proceed digitally, never physically.** With OD1 open for about 18 h under autopilot, the conductor
  assumed the lead's recommended answers for digital work only. The docs say so, and the decision stays blocking before any print.
  The case manifest records the assumption, so a veto voids the archives by hash.
- **Validators write their measurement scripts to disk.** The binding R3 method existed only in the challenger's context. The
  builder had to reimplement it and then rerun it, which cost about an hour. Store the script with a README and reproduce a
  known witness before using it as a gate.
- **Map the feasible window before ruling a value.** The body-gear brace end failed insertion at 0.20 and G-WIDTH at 0.25. One
  diagnostic sweep (0.22 / 0.23 / 0.24) found 0.23 passing both. Ask for the sweep after the first two-sided miss.
- **Count the cost of gate churn.** N7 spent about ten hours across six amendments (A9–A14) on one 2 mm seat region. After the
  second rejection of the same region, the lead should rule the smallest visible fix and a single deposited gate, not a new method.
- **A stop rule does not close the owner's request.** N8 stopped under its own rule, and N7 stayed live, but the owner's tail
  complaint was still open. The conductor opened N9 straight away as a targeted pass on the measured failures:
  - forensics on the failing deposits first;
  - then one ruling with ordered fallbacks;
  - then validators and publish staging in parallel on the same frozen bytes.

  The tail shipped about two hours after the stop.
- **Plate metadata is part of the release.** Restoring kit-21's plate records also restored "P1 body (published N6 P1)" on a new
  P1. When a plate is swapped, check its name. Fix it with a one-member rewrite and a byte-flip control.
- **Fix a reported defect in the deliverable, do not only explain it.** Twice the conductor measured the 747 C31 blend, explained
  that it was saved in the table pose and offered a fix; the owner had to ask a third time ("what did I tell you last time?"). When
  the owner reports something visibly wrong in a shipped file, fix the file, check the saved result and publish in the same turn.
- **Never substitute an owner MUST, and look at the owner's preferred version before ruling a pose.** N5–N9 replaced the moving
  bogies with glued swap sets and a 5° stand. The first N10 rulings then hung the bogies front-low on a short wedge. The owner had
  to point back five times to his first stand (626d075: tall, rear wheels lowest). Before ruling a pose, put the owner's named
  reference beside the candidate at the same camera.
- **The repo blend stays old until publish.** Mid-round, the owner opened the repo's `.blend` and saw N9. Tell the owner where the
  candidate renders are, and don't let the repo file be mistaken for the candidate.
- **Never delete a Bambu temp parent folder.** A builder's cleanup removed `$TMPDIR/bamboo_model/<day>`, which held the working
  folder of the owner's live Bambu Studio. Delete only the exact leaf folder of a dead PID, checked with `lsof`, and never a parent.
- **Helper polls block the builder's main loop.** A gear builder waiting on `g1poll.sh` for log lines did not read messages for
  about an hour. Ask builders to log milestones and stop rather than poll, and send follow-ups to the agent that is free.
- **Get the critic's likeness verdict before accepting a withdrawal.** A380 N11's stop rules withdrew T1, T5 and T6 on margins as
  small as 0.0014 mm, and kit-b16 shipped 24.9 % of the visible tail upgrade. The critic rejected it at the owner's camera; the
  lead reopened the rules (WSKIN-8) and kit-b18 restored the hinge and stabilizer lines. A passing stop rule is not the owner's
  request.
- **Validate on the shipped scope only.** The challenger rejected N11's first final because the wall evidence came from an older
  station list. Before validation, freeze the shipped item list and require every gate log to name it.
- **A pipeline must rerun from the repo, never from scratch folders.** C31 sealed 2975 inputs under 58 roots in two scratch
  folders; when cleanup deleted them, C31b had to regenerate every ship input, rebuild or reclassify 47 control slots
  (D-C31b-CTL) and repoint 21 scripts through `c31paths` before a one-line change could be gated. Keep every input a gate reads
  either in the repo or regenerable by a repo command, and make scratch locations configurable (C31_SCRATCH / C30_SCRATCH).
- **Check the pack spec against the latest amendment before packing.** A380 N12's first kit carried N11's white P3 and N11's
  coupons, because the pack spec predated amendment 1. Keep one spec note listing the amendment each plate source comes from, and
  check it before every pack.
- **On a missed deadline, the conductor takes the step over.** The airframe builder missed two chases (16:20, 16:40) while it ran
  a long search; the conductor re-packed from the builders' checked plates with the same tools and controls in 15 minutes.
- **Plant a negative control at a known witness; do not search for one.** N12's K-NECK control (a bump the lift gate must catch)
  searched for a placement for over two hours across four reader versions. A deterministic plant at the closest measured
  stand-to-gear point proves the same thing in one run: v4d planted it at the S-STAND sweep witness (BR-bogie-B, 4.410 mm) and
  it failed as required (−0.266 mm).
- **Keep the owner's chosen appearance separate from the airframe reference.** The 747 C29 review used a 1989 freighter photo
  to remove the 72 left and 81 right cabin windows and ten door panes requested for the film appearance. The no-window check then
  protected the wrong result. Carry the chosen window layout across scale and fuselage changes, and check each pane and the dark
  gaps in the packed print, using the blank predecessor as a failing control. Check one continuous span on every visible
  course, including rounded ends. Measure minimum width and depth on the middle courses: summing separate runs hid a
  0.24 mm dark stripe, and a median hid a single 0.12 mm deep layer.
- **Recheck gravity-set gear after cosmetic changes.** Rounding the 747 tyres and raising the hubs passed with the short pin
  but left a 1.2944 mm lever at 70.27° with the heavier fallback pin (minimum 1.30). A smaller roll and boss on the moving
  trucks restored 1.3032 mm without flattening the fixed nose tyres or adding parts. Check the sliced mass distribution at
  the extreme stop as well as at nominal angles, with both pin lengths.
- **A session restore kills every background agent; resume from disk, not from memory.** The A380 N13 conductor died at 01:20
  with three builders mid-task; their IDs were gone. What made a same-day resume possible: every brief, ruling, report and
  progress log lived in files (S13 session folder, R13 run root, one `progress.log` line per step), and each new agent was told
  exactly which files hold its predecessor's state and which hand-off it must produce. Keep that discipline on every cycle.
- **A glued pin in a sideways-printed socket tilts about 1°, and that can decide a gravity-set gear.** N13's piston rod is pressed
  into a socket in the fork, which prints on its side; the socket deposited with unevenly tapered walls (−2.4…−4.2° and
  +1.5…+2.6°), so the fork sat 0.79–0.94° off axis. Invisible as position (≤ 0.084 mm at the axle), it still pushed the wing bogie's
  world attitude outside its +5…+12° window and ended the cycle. Print joints that set a hang attitude with their axis vertical,
  or locate them on a printed shoulder, and screen the attitude bands with the as-printed joint error before slicing.
- **Do not set a limit without a source.** The N13 coaxiality limit (0.5° / 0.05 mm) was a guess; it cost four reader rounds
  before the lead replaced it with what it protects (axle move at the owner camera, bogie-attitude gates with the joint error
  applied). Write every new limit with its source (visibility in px, a functional gate, or a measured photo band).
- **Reader definitions at sloped skins loop; settle them once.** A vertical wall band at a 25.4° belly read back
  0.52·cos 25.4° = 0.470 as a "thin wall", then the band edge read back its own width. Define mouth walls along the skin normal,
  exclude the closed band including its boundary, judge the lip by its wedge angle, and prove the reader with controls that fail
  by a real margin (a 0.40 groove, a skin thinned to 0.45), in one ruling.
- **Check the saved viewport clip before chasing z-fighting.** The owner's torn livery streaks were a 0.01 mm viewport clip start
  saved in every screen (Blender's default 0.01 BU in a 1 BU = 1 mm file): 8,013 flicker px at the owner camera against 30 px at
  1 mm. Two geometry tries on the coincident faces failed first. Save every view and camera at clip start 1 mm / end 2000 mm and
  gate it after a reopen with Load UI on.
- **Separate oleo travel from the axle shift between table and stand.** On A380 N14 the gravity swing of the bogie alone moves the
  axle 0.54–0.75 mm, before any oleo travel. Gate the travel (G-DROP) on the oleo itself, and report the table-to-stand axle shift as
  information. Otherwise one gate double-counts the swing and fights the attitude gates.
- **Size printed pins and holes from their deposits, not from CAD.** On N14 try 1 the clearance between a pin and its socket was about 0.
  The socket was Ø0.76 and printed sideways, and its layers quantise to a deposited 0.720. The pin was Ø0.62 and printed upright, and
  it deposits 0.712. Screen every printed fit on the deposit model before slicing the product plates.
- **Set pixel visibility limits at the owner's camera, never below a camera's registration error.** On N14 a 1 px joint limit,
  read at a photo camera whose airframe fit is off by 27 px RMS, failed on noise. The same joint read 0.20–0.25 px at the owner camera
  (10.7 px RMS).
- **Solve a sliding-oleo table stance with the slider free.** On N14 a rigid-stop solver held each unloaded wing leg on its
  compressed stop and reported a 0.045 mm tyre gap. With the slider free under its own weight against friction, all 22 tyres sit
  within 0.008 mm. Model the mechanism you print, and keep the locked-slider case as the negative control.
- **Freeze the exact wall reader before the first product slice, and read path topology before you try a fix.** N14's continuous-boundary
  wall reader arrived after the last slice. It found a one-layer 0.342 mm notch on the left body-gear tube, present since run2.
  - **What the G-code showed.** The cause was an Arachne open outer-wall split where a self-supporting roof chamfer pulls the chamber
    end in. A seam move and a fillet cannot fix that, and both left the G-code byte-identical.
  - **What the slicer-side fix did.** Classic walls closed the corner but opened floor-band voids, which broke the stroke gate.
  - **Lesson.** Read the deposited paths (loops against open polylines) first. Gate walls on the first slice with the frozen reader. If a
    tube's chamber end sits within one bead of its outer wall, give it a CAD margin of at least one bead.
- **A new reader applies to the changed object; unchanged parts are held to no-regression.** In N14 amend5, the solid-run check
  (G-WALL-SOLID) added for the BL try also flagged the untouched BR and W tubes (0.417 / 0.42, backed gaps). The lead classed those as
  disclosed edges and bound the check to the changed object only. Decide that scope when the reader is introduced, not after it fires.

### 747 C32 — captive main gear and wing root

- **Measure the baseline first.** A slope limit inside a fillet rejected the original wing. Gate the change at the same
  stations against the accepted mesh, and keep absolute limits on new surfaces.
- **Build root transitions in the generator.** Warping the cut mesh left cliffs at the leading edge and belly junctions.
  Form the common skin before cutting sockets, lights and seams; check underside sections as well as the front silhouette.
- **Verify slicer settings on the paths.** The Bambu Studio CLI ignored `filter_out_gap_fill` in the wing job.
  Compare deposits with the setting off and exaggerated before relying on it.
- **Match raft counts on a prime-tower plate.** Two raft layers under the wings and none under the engines stopped
  the CLI with exit 205. Check the whole plate before designing around a per-object raft.
- **Split independent changes when one stalls.** The captive trucks worked on the old sockets. Restoring the matching
  leg length and checking the five unchanged plate hashes isolated the gear fix from the unresolved wing root.
- **Prove contact angles converge before calling a margin.** Six cap segments per quadrant and 0.04 mm strips gave the right
  body stop +9.004°; 64 segments and 0.004 mm strips found first contact at +8.998°. Record a refinement step that moves the
  governing angle by less than the needed margin, and a point-section witness just before contact.
- **Hash identity proves inputs, not cached outputs.** A travel cache with the right stream, parser and parameter hashes still
  passed with edited non-governing angles and loaded-eye heights. Recompute the deciding values live from the bound stream and
  compare every cached sample; test same-hash payload edits as negative controls.
- **Re-slicing one object moves the others.** Changing one truck STL made Bambu Studio reorder and nudge roads in untouched
  objects (Hausdorff 0.040 mm, |ΔE| 0.00116 mm). Gate STL identity plus a bounded road drift, and re-run every per-unit
  deposit gate on the new stream instead of inheriting it.

### 747 C33 — lowered wing root

- **Measure a junction on its visible union.** A buried fairing edge suggested a 1.86 mm step. Rays through
  all installed colours found no new air gap and only 0.031 mm of adjacent step. Keep the failed trench as a control.
- **Register a new loft to the released facets.** A nominal section can miss the printed skin. Intersect the
  archived panel at the joint and check both seams, including the heels of tabs that start ahead of the edge.
- **Test the ordinary rule before an exception.** The new tongue support removed the floating gap-fill road.
  Require zero floaters there; exercise the one-road allowance and its controls on the archived defective stream.
- **Base limits on the accepted baseline, not on a measurement or a guess.** A copied measurement (pull ≥ 4.0) and tighter
  provisional margins (hang ≤ 0.40, pull ≥ 0.30) rejected a support tower that met the released C32 criteria and cost two
  amendments. Check every new limit against the accepted plate first. Gate the deposited stock, not its CAD inset:
  a thin 0.92 mm sliver printed 0.13 mm wider than designed.
- **Ship the print file without models.** Bambu Studio uses a 3MF's stored G-code only when the file has no model
  objects (`Plater.cpp`: `load_gcode_files` when `model.objects` is empty). With meshes inside, it re-slices every plate,
  and with the CLI's empty `different_settings_to_system` it first resets the presets to the system profile. The C33
  plate 3 came out at 0.20 mm and 232 layers instead of 0.24 mm and 193. Run `gcode_only.py` on the pack and check that
  the CLI refuses to re-slice the result.

### A380 N15 — main-gear seat relief

- **A removal that meets an outer wall leaves fins under 0.45 mm unless the F12 reader runs on the CAD.** The Amendment 20
  seat relief (0.15 mm down, 0.18 mm sideways under each main-leg shoulder) left 10 fins and grooves, 0.10–0.14 mm wide
  and 0.028–0.072 mm², where the cut met the leg's outer wall, 0.04–0.28 mm below the socket land. The slicer laid no bead
  on them, but F12 on the sliced G1 failed after the last allowed build, so the fix ships with a disclosure. Inside the
  box, add to the removal per course C the residue `C − opening(C, 0.225)` and the grooves `closing(C, 0.15) − C`.
  Then run the F12 reader on the CAD legs before slicing.

### A380 N15 — conductor

- **Carry a finish lesson across models at once.** The 747 C35 wing undersides printed ribbed and unfused although every
  support check passed. The A380 fore-body belly had the same exposure, so it now prints on a removable white cradle 0.24 mm
  below the skin, proved first on a small coupon plate with raking-light photographs before the 21.5 h plate.
- **A reader that has never finished is unproven.** The A6 seat reader had never completed a deposited read (run5 stopped
  after the CAD read). It took 82 min per read because a running footprint union grew with every sample. Profile any read
  at twice its estimate. `(∪S)∩H = ∪(S∩H)` and `dist(∪S, H) = min dist(S, H)` cut about 7 h to 2 min with byte-identical
  gate lines on the regression unit.
- **Run the fit gate on the printed stack, even for inherited parts.** The N12 main-leg shoulders met the wing and belly
  skin 0.35–0.49 mm above the socket land, and the wing tenon sat 0.059 mm outboard. Both were in the CAD since N12 and
  surfaced only when the deposited seat read finally ran.
- **Bisection needs a monotone predicate, and gates need bound inputs.** The challenger reproduced four false passes: a
  seat-height bisection over a non-monotone overlap skipped a transient lip; a two-plane contact projection counted a
  separated pad; a gate read a JSON not bound to the G-code; a transfer check missed a cut on one print/body pair. Sweep for
  the earliest collision, resolve the real contact Z, bind every row to the stream digests and compare each pair.
- **Re-point queued jobs after every amendment.** The stand queue still ran the source and seat reads on the pre-amendment
  gear folder, and its `--stage` step would have put the old truck STLs in the release. Search queue scripts for run and
  layout folders whenever the shipped folder changes.
- **Controls write to their own folders.** A control run through a symlinked folder overwrote the positive `g-finish.json`,
  and the gate summary went stale. Give each control its own output folder and collate gates.log from the positives only.
- **Gate the saved blend's cameras and parts.** The Table scene stored a stale camera matrix, and Amendment 20 changed the
  legs after the N15 blend was built. Gate the reopened file: camera framing per scene, and the saved leg meshes against the
  shipped STLs, with the previous legs as a control.
- **Publish from a retire list, not an overlay.** The staged tree was a delta. Copying it would have left 53 superseded or
  unshipped files and an N10 fore-body STL beside the N15 parts, and the README top image was still the N12 render. List the
  removals, simulate the post-publish tree, link-check it with a retired-path control, and open the README on the new render.
- **macOS swap is sticky.** Swap stayed at 17–19 GB while 50–70 % of memory was free, so a start line at swap < 16 GB would
  have held the seat reads for hours. Start on free memory and disk, keep swap as a cap (20 GB), and pause the newest job first.
